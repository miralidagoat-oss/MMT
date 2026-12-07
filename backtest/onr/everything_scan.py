#!/usr/bin/env python3
"""Round 14 (PREREG_R14.md): correlations between everything in the book.

Ten tables: the trades of five sets (the evaluation trade overnight and on the drive, a fresh Lucid 25K bracket every
session; the funded overnight, pyramid (1 + 1 MNQ) and IB legs at 1 MNQ), Lucid 25K and 50K evaluations started on
every session, the evaluation trade's dry stretches and losing streaks, and the funded book's dry stretches. Every pair
of measures within a table: Spearman. Screen on half A (before Dec 1 2022): two-sided permutation p < 0.05. Confirm on
half B: one-sided permutation p in the screened direction, Benjamini-Hochberg at 10% across every screened pair that
isn't definitional, and a one-sided circular-shift p < 0.05.

usage: ONR_OD_K=0.05 python3 -I everything_scan.py FUT_DATA_DIR VXN_CSV OUT_DIR
  FUT_DATA_DIR holds NQFUT.npz, NQFUT_V.npz and SPXUSD.npz (README, "Your original MNQ file")
  VXN_CSV is Cboe's VXN_History.csv (not committed)
Writes to OUT_DIR: trades.csv, evals.csv, stretches.csv, streaks.csv (the tables) and pairs.csv (every pair)
Checks (asserted before anything is written):
  1. evaluation trades: exit prices equal round 12's raw-bar loop's; each window is the raw bars after the entry bar;
     the bracket's contracts come out whole and its $ is the bracket's arithmetic
  2. funded legs: $, MAE and MFE equal round 12's funded_trades; $ equal round 12's raw-bar ref_pyr and ref_ib
  3. every trade's exit bar and how it ended equal a separately written walk over the raw bars
  4. every evaluation equals round 12's separately written Lucid rules
  5. stretches and streaks equal a second, vectorised computation
  6. Spearman two ways (own ranks; pandas' ranks and Pearson) and Benjamini-Hochberg two ways
"""
import csv
import math
import os
import sys
import warnings
from bisect import bisect_left

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import account as A  # noqa: E402
import be_test as BT  # noqa: E402
import corr_scan as C  # noqa: E402  round 13: the statistics and VXN
import engine as E  # noqa: E402
import mae_test as M  # noqa: E402  round 12: the trades and their raw-bar checks
import research7 as R7  # noqa: E402
from account import COMM_RT, is_half  # noqa: E402
from engine import PV, TK  # noqa: E402

SPLIT, NPERM, SEED = C.SPLIT, C.NPERM, 20261208
INF = float("inf")
BF = M.BUILT_F
TRADE_SETS = ("eval overnight", "eval drive", "funded overnight", "pyramid", "IB")

# ------------------------------------------------------------------------------------------------ measures
# (name, before "b" / after "a", unit, definitional family)
T_SPEC = [
    ("session number", "b", "", None), ("weekday (Mon 0 to Fri 4)", "b", "", None), ("month", "b", "", None),
    ("day of the month", "b", "", None), ("entry time (min after 18:00)", "b", "", None),
    ("ADR (points)", "b", "", "size"), ("VXN", "b", "", None), ("long", "b", "", None), ("contracts", "b", "", "size"),
    ("stop (points)", "b", "", "size"), ("target (points)", "b", "", "size"), ("previous trade $", "b", "$", "prev"),
    ("previous trade length (min)", "b", "", None), ("previous trade won", "b", "", "prev"),
    ("losses in a row", "b", "", "prev"), ("dry stretch so far (sessions)", "b", "", None),
    ("$ below the high", "b", "$", None), ("score with the trade", "b", "", None),
    ("$", "a", "$", "result"), ("size-free result", "a", "", "result"), ("won", "a", "", "result"),
    ("ended at target", "a", "", "exit"), ("ended at stop", "a", "", "exit"), ("ended at time", "a", "", "exit"),
    ("ended at first stop", "a", "", "exit"), ("ended at moved stop", "a", "", "exit"),
    ("length (min)", "a", "", "len"), ("exit time (min after 18:00)", "a", "", "len"), ("MAE / ADR", "a", "", None),
    ("MFE / ADR", "a", "", None), ("giveback / ADR", "a", "giveback", None), ("added (pyramid)", "a", "", None),
    ("realized range / ADR", "a", "", None), ("realized trend with the trade / ADR", "a", "", None)]
E_SPEC = [
    ("session number", "b", "", None), ("weekday (Mon 0 to Fri 4)", "b", "", None), ("month", "b", "", None),
    ("ADR (points)", "b", "", None), ("VXN", "b", "", None), ("dry stretch so far (sessions)", "b", "", None),
    ("$ below the high", "b", "$", None), ("previous session's evaluation trade $", "b", "$", None),
    ("last 5 sessions' evaluation trade $", "b", "$", None),
    ("passed", "a", "", "end"), ("failed", "a", "", "end"), ("sessions used", "a", "", None), ("trades", "a", "", None),
    ("deepest drop ($)", "a", "$", None), ("best day $", "a", "$", None), ("worst day $", "a", "$", None),
    ("first day $", "a", "$", None), ("first 3 sessions $", "a", "$", None), ("losing days", "a", "", None),
    ("best day's share of the profit", "a", "", None)]
S_SPEC = [
    ("session number", "b", "", None), ("month", "b", "", None), ("ADR (points)", "b", "", None), ("VXN", "b", "", None),
    ("previous stretch length (sessions)", "b", "", None), ("previous stretch depth ($)", "b", "$", None),
    ("length (sessions)", "a", "", "stretch"), ("trades", "a", "", "stretch"), ("depth ($)", "a", "$", None),
    ("sessions to the low", "a", "", "stretch"), ("sessions from the low to the new high", "a", "", "stretch"),
    ("new high's margin ($)", "a", "$", None)]
K_SPEC = [
    ("session number", "b", "", None), ("month", "b", "", None), ("ADR (points)", "b", "", None), ("VXN", "b", "", None),
    ("winning streak before (trades)", "b", "", None), ("previous losing streak (trades)", "b", "", None),
    ("length (trades)", "a", "", "streak"), ("sessions spanned", "a", "", "streak"), ("$ lost", "a", "$", None),
    ("winning streak after (trades)", "a", "", None)]


def sm_of(tt):
    """Minutes after 18:00 of a bar's open time."""
    return int(((int(tt) % 1440) - 1080) % 1440)


def vxn_at(VX, date):
    vd, vc = VX
    j = bisect_left(vd, date) - 1
    return float(vc[j]) if j >= 0 else np.nan


# ------------------------------------------------------------------------------------------------ the trades
def eval_trades(D, S):
    """Every session's evaluation trade, with its exit bar (check 1)."""
    t = S.S[S.days[0]]["rng"][4]
    o = S.S[S.days[0]]["rng"][0]
    idx = {int(d): i for i, d in enumerate(D.days)}
    out = {"eval overnight": [], "eval drive": []}
    xs = {}
    for k, p, lg, ntr in M.eval_series(0.0):
        xs[k] = float(p)
        if lg is None:
            continue
        d, leg, side, E0, sd, td, slip, px, why, kx = lg
        r = M.ref_eval_exit(d, leg, side, sd, td, 0.0)                          # check 1: round 12's raw-bar loop
        assert abs(r[0] - E0) < 1e-9 and abs(r[1] - px) < 1e-9, (d, leg)
        rec = S.S[d][leg]
        e = int(np.searchsorted(t, rec["t"]))
        w = rec["w"]
        assert t[e] == rec["t"] and kx >= 0 and w.o[kx] == o[e + 1 + kx], (d, leg)   # the window = raw bars after entry
        n = 600.0 / (2.0 * sd + 1.0)
        assert abs(n - round(n)) < 1e-6, (d, n)                               # whole contracts
        n = int(round(n))
        assert abs((px - E0) * side * n * PV - n * COMM_RT - p) < 1e-6, (d, p)
        mae, mfe = M.excursion(w, side, E0, kx)
        out["eval overnight" if leg == "on" else "eval drive"].append(dict(
            i=idx[d], d=d, leg=leg, side=int(side), pnl=float(p), why=why, E0=E0, px=px, n=n, stop=sd, target=td,
            t_in=sm_of(rec["t"]) + 5, t_out=sm_of(t[e + 1 + kx]) + 5, mae=mae, mfe=mfe))
    return out, xs


def pyr_detail(r, side):
    """engine.pyramid as round 12's f_pyr (stop 0.35 ADR, add at +0.15 with the stop to the entry, trail 0.25), with
    the exit bar and how it ended."""
    a, w = r["adr"], r["od"]["w"]
    E1 = r["od"]["E"]
    stp, best, ents, moved = E1 - side * BF["pyr"] * a, E1, [E1], False

    def pnl(px):
        return sum((px - e) * side for e in ents) * PV - len(ents) * COMM_RT

    for j in range(len(w.o)):
        if (side == 1 and w.l[j] <= stp) or (side == -1 and w.h[j] >= stp):
            op = w.o[j]
            px = op if (side == 1 and op <= stp) or (side == -1 and op >= stp) else stp
            return pnl(px), ("moved stop" if moved else "first stop"), j, px, len(ents) > 1, M.excursion(w, side, E1, j)
        fav = w.h[j] if side == 1 else w.l[j]
        if (fav - best) * side > 0:
            best = fav
        if len(ents) == 1 and (best - E1) * side >= 0.15 * a:
            lvl = E1 + side * 0.15 * a
            gap = (side == 1 and w.o[j] > lvl) or (side == -1 and w.o[j] < lvl)
            ents.append(w.o[j] if gap else lvl)
            if (E1 - stp) * side > 0:
                stp, moved = E1, True
        ts = best - side * 0.25 * a
        if (ts - stp) * side > 0:
            stp, moved = ts, True
    k = len(w.o) - 1
    return pnl(w.xc), "time", k, w.xc, len(ents) > 1, M.excursion(w, side, E1, k)


def ib_detail(r, only):
    """engine.ib_breakout as round 12's f_ib (stop 0.25 ADR, target 0.5 ADR) with the fill and exit bars."""
    if "ib" not in r:
        return None
    o, h, l, c, t = r["rng"]
    ib, a = r["ib"], r["adr"]
    st = BF["ib"] * a
    buy, sell = ib["H"] + TK, ib["L"] - TK
    for j in range(ib["arm"] + 1, ib["end"] + 1):
        hu = h[j] >= buy and only >= 0
        hd = l[j] <= sell and only <= 0
        if hu and hd:
            return "skip"
        if hu or hd:
            s = 1 if hu else -1
            E0 = max(buy, o[j]) if hu else min(sell, o[j])
            fa, ff = ((E0 - l[j]), (h[j] - E0)) if s == 1 else ((h[j] - E0), (E0 - l[j]))
            if fa >= st:
                return dict(pnl=-st * PV - COMM_RT, why="stop", t_in=sm_of(t[j]), t_out=sm_of(t[j]) + 5, side=s,
                            E0=E0, px=E0 - s * st, mae=fa, mfe=max(ff, 0.0))
            e = ib["eod"]
            w = E.Win(o[j + 1:e + 1], h[j + 1:e + 1], l[j + 1:e + 1], c[j + 1:e + 1])
            px, why, k = BT.manage(w.o, w.h, w.l, w.c, s, E0, st, 0.5 * a, INF, False, 0.0)
            mae, mfe = M.excursion(w, s, E0, k)
            return dict(pnl=(px - E0) * s * PV - COMM_RT, why="time" if why == "none" else why, t_in=sm_of(t[j]),
                        t_out=sm_of(t[j + 1 + k]) + 5, side=s, E0=E0, px=px, mae=max(fa, mae), mfe=max(ff, mfe, 0.0))
    return None


def funded_trades(D, S):
    """The funded legs as the funded accounts take them (round 12's funded_trades), with exit bars (check 2)."""
    t = S.S[S.days[0]]["rng"][4]
    out = {"funded overnight": [], "pyramid": [], "IB": []}
    for i in np.flatnonzero(M.G["live"]):
        d = int(D.days[i])
        if d not in S.S or np.isnan(D.adr[i]):
            continue
        r = S.S[d]
        a = r["adr"]
        sd = int(D.on_side[i])
        if sd != 0 and "on" in r:
            w, E0 = r["on"]["w"], r["on"]["E"]
            px, why, k = BT.manage(w.o, w.h, w.l, w.c, sd, E0, BF["on"] * a, INF, INF, False, 0.0)
            e = int(np.searchsorted(t, r["on"]["t"]))
            mae, mfe = M.excursion(w, sd, E0, k)
            out["funded overnight"].append(dict(
                i=int(i), d=d, side=sd, pnl=(px - E0) * sd * PV - COMM_RT, why="time" if why == "none" else why,
                E0=E0, px=px, stop=BF["on"] * a, t_in=sm_of(r["on"]["t"]) + 5, t_out=sm_of(t[e + 1 + k]) + 5,
                mae=mae, mfe=mfe))
        if is_half(d):
            continue
        od = int(D.od_side[i])
        if od != 0:
            p, why, k, px, added, (mae, mfe) = pyr_detail(r, od)
            e = int(np.searchsorted(t, r["od"]["t"]))
            out["pyramid"].append(dict(i=int(i), d=d, side=od, pnl=p, why=why, E0=r["od"]["E"], px=px, added=added,
                                       stop=BF["pyr"] * a, t_in=sm_of(r["od"]["t"]) + 5,
                                       t_out=sm_of(t[e + 1 + k]) + 5, mae=mae, mfe=mfe))
        res = ib_detail(r, od)
        if isinstance(res, dict):
            res.update(i=int(i), d=d, stop=BF["ib"] * a, target=0.5 * a)
            out["IB"].append(res)
    ref = M.funded_trades(dict(BF), 0.0)                                          # check 2
    for lg, st in (("on", "funded overnight"), ("pyr", "pyramid"), ("ib", "IB")):
        assert len(ref[lg]) == len(out[st]), st
        for (i, p, m1, m2, sd), tr in zip(ref[lg], out[st]):
            assert i == tr["i"] and sd == tr["side"] and abs(p - tr["pnl"]) < 1e-9, (st, D.iso[i])
            assert abs(m1 - tr["mae"]) < 1e-9 and abs(m2 - tr["mfe"]) < 1e-9, (st, D.iso[i])
            if st == "pyramid":
                assert abs(M.ref_pyr(i, sd, BF["pyr"], 0.0)[0] - p) < 1e-6, D.iso[i]
            if st == "IB":
                assert abs(M.ref_ib(i, int(D.od_side[i]), BF["ib"], 0.0)[0] - p) < 1e-6, D.iso[i]
    return out


# ------------------------------------------------------------------------------------------------ check 3: raw walks
def ref_window(D, i, leg):
    """The raw bars managed after the entry (round 12's ref_bars) with their clock times."""
    sm, bars = BT.ref_session(D, i)
    if leg == "on":
        e = BT.ref_first_close(sm, 10)
        x = BT.ref_first_close(sm, 930)
        x = len(bars) - 1 if x is None else x
        js = range(e + 1, x + 1)
    else:
        js = [j for j in range(len(bars)) if 935 <= sm[j] <= 1315]
    return [bars[j] for j in js], [int(sm[j]) for j in js]


def ref_exit(bars, sml, side, E0, sd, td):
    """Separately written: (exit bar's open, how it ended). Stop first, then the target one tick through, else the
    last bar."""
    for (o, h, l, c), m in zip(bars, sml):
        if (E0 - l if side == 1 else h - E0) >= sd:
            return m, "stop"
        if td < INF and (h - E0 if side == 1 else E0 - l) >= td + 0.25:
            return m, "target"
    return (sml[-1], "time") if bars else (None, "time")


def ref_pyr_exit(D, i, side):
    a = D.adr[i]
    sm, allb = BT.ref_session(D, i)
    E1 = allb[int(np.flatnonzero(sm == 930)[0])][3]
    bars, sml = ref_window(D, i, "od")
    stp, best, adds, moved = E1 - side * BF["pyr"] * a, E1, 0, False
    for (o, h, l, c), m in zip(bars, sml):
        adverse, favour = (l, h) if side == 1 else (h, l)
        if side * (adverse - stp) <= 0:
            return m, "moved stop" if moved else "first stop"
        if side * (favour - best) > 0:
            best = favour
        if adds == 0 and side * (best - E1) >= 0.15 * a:
            adds = 1
            if side * (E1 - stp) > 0:
                stp, moved = E1, True
        if side * (best - side * 0.25 * a - stp) > 0:
            stp, moved = best - side * 0.25 * a, True
    return sml[-1], "time"


def ref_ib_exit(D, i, only):
    sm, bars = BT.ref_session(D, i)
    a = D.adr[i]
    rng = [b for b, m in zip(bars, sm) if 930 <= m < 990]
    arm, end, eod = BT.ref_first_close(sm, 990), BT.ref_first_close(sm, 1140), BT.ref_first_close(sm, 1320)
    eod = len(bars) - 1 if eod is None else eod
    end = eod if end is None else end
    buy, sell = max(b[1] for b in rng) + 0.25, min(b[2] for b in rng) - 0.25
    for j in range(arm + 1, end + 1):
        o, h, l, c = bars[j]
        up, dn = h >= buy and only >= 0, l <= sell and only <= 0
        if not (up or dn):
            continue
        side = 1 if up else -1
        E0 = max(buy, o) if up else min(sell, o)
        if side * (E0 - (l if side == 1 else h)) >= BF["ib"] * a:
            return int(sm[j]), "stop"
        m, kind = ref_exit(bars[j + 1:eod + 1], [int(x) for x in sm[j + 1:eod + 1]], side, E0, BF["ib"] * a, 0.5 * a)
        return (int(sm[j]) if m is None else m), kind
    return None


def check_exits(D, trades):
    n = 0
    for st, tr in trades.items():
        for x in tr:
            i = x["i"]
            if st in ("eval overnight", "eval drive", "funded overnight"):
                leg = "on" if st != "eval drive" else "od"
                bars, sml = ref_window(D, i, leg)
                m, kind = ref_exit(bars, sml, x["side"], x["E0"], x["stop"], x.get("target", INF))
            elif st == "pyramid":
                m, kind = ref_pyr_exit(D, i, x["side"])
            else:
                m, kind = ref_ib_exit(D, i, int(D.od_side[i]))
            m = x["t_in"] - 5 if m is None else m                  # no bar after the entry: out at the entry bar
            assert (m + 5, kind) == (x["t_out"], x["why"]), (st, D.iso[i], m, kind, x["t_out"], x["why"])
            n += 1
    return n


# ------------------------------------------------------------------------------------------------ trade table
def trade_rows(st, tr, D, S, VX):
    rows = []
    cum = high = 0.0
    i_high = None
    prev = None
    run = 0
    R0 = R7.RTH0
    for x in tr:
        i, s = x["i"], x["side"]
        a = float(D.adr[i])
        dd = D.date[i]
        f = {"session number": i, "weekday (Mon 0 to Fri 4)": dd.weekday(), "month": dd.month,
             "day of the month": dd.day, "entry time (min after 18:00)": x["t_in"], "ADR (points)": a,
             "VXN": vxn_at(VX, dd), "long": float(s == 1), "stop (points)": x["stop"],
             "score with the trade": S.S[x["d"]]["score"] * s}
        if "n" in x:
            f["contracts"] = x["n"]
        if "target" in x:
            f["target (points)"] = x["target"]
        if prev is not None:
            f["previous trade $"] = prev["pnl"]
            f["previous trade length (min)"] = prev["t_out"] - prev["t_in"]
            f["previous trade won"] = float(prev["pnl"] > 0)
            f["losses in a row"] = run
            f["dry stretch so far (sessions)"] = i - i_high if i_high is not None else i - tr[0]["i"]
            f["$ below the high"] = high - cum
        # after
        p = x["pnl"]
        f["$"] = p
        if st.startswith("eval"):
            f["size-free result"] = float(np.round(p / 25.0) * 25.0)
        else:
            f["size-free result"] = p / (x["stop"] * PV + COMM_RT)
        f["won"] = float(p > 0)
        kinds = ("first stop", "moved stop", "time") if st == "pyramid" else (
            ("stop", "time") if st == "funded overnight" else ("target", "stop", "time"))
        for kd in kinds:
            f[f"ended at {kd}"] = float(x["why"] == kd)
        f["length (min)"] = x["t_out"] - x["t_in"]
        f["exit time (min after 18:00)"] = x["t_out"]
        f["MAE / ADR"] = x["mae"] / a
        f["MFE / ADR"] = x["mfe"] / a
        f["giveback / ADR"] = (x["mfe"] - (x["px"] - x["E0"]) * s) / a
        if st == "pyramid":
            f["added (pyramid)"] = float(x["added"])
        if st in ("eval overnight", "funded overnight"):
            f["realized range / ADR"] = (np.nanmax(D.H[i, :R0]) - np.nanmin(D.L[i, :R0])) / a
        else:
            f["realized range / ADR"] = (D.rh[i] - D.rl[i]) / a
        f["realized trend with the trade / ADR"] = (D.rc[i] - D.ro[i]) * s / a
        f.update(_i=i, _A=D.iso[i] < SPLIT, _date=D.iso[i], _set=st)
        rows.append(f)
        cum += p
        if cum > high:
            high, i_high = cum, i
        run = 0 if p > 0 else run + 1
        prev = x
    return rows


# ------------------------------------------------------------------------------------------------ evaluations
def run_ev(S, k, kw):
    """round 12's run_ev with the trades taken: (result, daily $, trades)."""
    a = A.EvalAccount(S, **kw)
    xs = []
    for j in range(k, len(S.days)):
        p0 = a.pnl
        r = a.step(S.days[j])
        if r == "dead":
            return "fail", xs, a.trades
        xs.append(a.pnl - p0)
        if r is not None:
            return r, xs, a.trades
    return "open", xs, a.trades


def record_state(xs_eval, k0, n):
    """For every session k: the evaluation trade record before it (sessions since its cumulative $ last made a new
    high, $ below that high, the previous session's $, the last 5 sessions' $)."""
    out = {}
    cum = high = 0.0
    k_high = None
    hist = []
    for k in range(k0, n):
        out[k] = dict(dry=(k - 1 - k_high) if k_high is not None else k - k0, below=high - cum,
                      prev=hist[-1] if hist else np.nan, last5=sum(hist[-5:]) if len(hist) >= 5 else np.nan)
        x = xs_eval.get(k, 0.0)
        hist.append(x)
        cum += x
        if cum > high:
            high, k_high = cum, k
    return out


def eval_rows(size, D, S, VX, state):
    rows = []
    k0 = M.G["k0"]
    n_chk = 0
    for k in range(k0, len(S.days)):
        res, xs, ntr = run_ev(S, k, M.ek(size, 0.0))
        more = k + len(xs) < len(S.days)
        assert (res, len(xs)) == M.lucid(xs, size, more), (size, D.iso[k])          # check 4
        n_chk += 1
        if res == "open":
            continue
        dd = D.date[k]
        x = np.array(xs)
        cum = np.cumsum(x)
        f = {"session number": k, "weekday (Mon 0 to Fri 4)": dd.weekday(), "month": dd.month,
             "ADR (points)": float(D.adr[k]), "VXN": vxn_at(VX, dd),
             "dry stretch so far (sessions)": state[k]["dry"], "$ below the high": state[k]["below"],
             "previous session's evaluation trade $": state[k]["prev"],
             "last 5 sessions' evaluation trade $": state[k]["last5"],
             "passed": float(res == "pass"), "failed": float(res == "fail"), "sessions used": len(xs), "trades": ntr}
        if len(x):
            f.update({"deepest drop ($)": float((np.maximum.accumulate(np.r_[0.0, cum])[1:] - cum).max()),
                      "best day $": float(x.max()), "worst day $": float(x.min()), "first day $": float(x[0]),
                      "first 3 sessions $": float(x[:3].sum()), "losing days": int((x < 0).sum())})
            if res == "pass":
                f["best day's share of the profit"] = float(x.max() / cum[-1])
        f.update(_i=k, _A=D.iso[k] < SPLIT, _date=D.iso[k], _set=f"{size}K evaluations")
        rows.append(f)
    return rows, n_chk


# ------------------------------------------------------------------------------------------------ stretches, streaks
def stretch_rows(x, sess, D, VX, name):
    """A stretch: from a session that sets a new high of the cumulative $ (above every earlier value and 0) to the
    first later session above it. Loop version; check 5 recomputes it vectorised."""
    rows = []
    cum, high, p0, prev = 0.0, 0.0, None, None
    cums = []
    for p, xx in enumerate(x):
        cum += xx
        cums.append(cum)
        if cum > high:
            if p0 is not None:
                seg = np.array(cums[p0:p])
                lo = int(np.argmin(seg))
                i1 = sess[p0 + 1]
                dd = D.date[i1]
                f = {"session number": i1, "month": dd.month, "ADR (points)": float(D.adr[i1]), "VXN": vxn_at(VX, dd),
                     "length (sessions)": p - p0, "trades": int(np.count_nonzero(x[p0 + 1:p + 1])),
                     "depth ($)": float(high - seg.min()), "sessions to the low": lo,
                     "sessions from the low to the new high": p - p0 - lo, "new high's margin ($)": float(cum - high),
                     "previous stretch length (sessions)": prev[0] if prev else np.nan,
                     "previous stretch depth ($)": prev[1] if prev else np.nan,
                     "_i": i1, "_A": D.iso[i1] < SPLIT, "_date": D.iso[i1], "_set": name}
                rows.append(f)
                prev = (f["length (sessions)"], f["depth ($)"])
            high, p0 = cum, p
    # check 5: vectorised
    c = np.cumsum(x)
    nh = np.flatnonzero(c > np.maximum.accumulate(np.r_[0.0, c])[:-1])
    s_, e_ = nh[:-1], nh[1:]
    assert [r["length (sessions)"] for r in rows] == list(e_ - s_), name
    assert np.allclose([r["depth ($)"] for r in rows], [c[a] - c[a:b].min() for a, b in zip(s_, e_)]), name
    assert np.allclose([r["new high's margin ($)"] for r in rows], c[e_] - c[s_]), name
    return rows


def streak_rows(tr, D, VX):
    """Losing streaks of the evaluation trade (a loss: $ <= 0). Loop version; check 5 recomputes it with pandas."""
    rows = []
    n = len(tr)
    win = [x["pnl"] > 0 for x in tr]
    j = 0
    prev_len = np.nan
    while j < n:
        if win[j]:
            j += 1
            continue
        a = j
        while j < n and not win[j]:
            j += 1
        b = j                                                     # the streak is a .. b - 1
        wb = 0
        while a - wb - 1 >= 0 and win[a - wb - 1]:
            wb += 1
        wa = 0
        while b + wa < n and win[b + wa]:
            wa += 1
        i1 = tr[a]["i"]
        dd = D.date[i1]
        rows.append({"session number": i1, "month": dd.month, "ADR (points)": float(D.adr[i1]), "VXN": vxn_at(VX, dd),
                     "winning streak before (trades)": wb if a - wb > 0 else np.nan,
                     "previous losing streak (trades)": prev_len, "length (trades)": b - a,
                     "sessions spanned": tr[b - 1]["i"] - i1 + 1, "$ lost": float(sum(x["pnl"] for x in tr[a:b])),
                     "winning streak after (trades)": wa if b + wa < n else np.nan,
                     "_i": i1, "_A": D.iso[i1] < SPLIT, "_date": D.iso[i1], "_set": "evaluation trade losing streaks"})
        prev_len = b - a
    # check 5: pandas run lengths
    s = pd.Series([not w for w in win])
    g = (s != s.shift()).cumsum()
    runs = s.groupby(g).agg(["first", "size"])
    assert list(runs[runs["first"]]["size"]) == [r["length (trades)"] for r in rows]
    pn = pd.Series([x["pnl"] for x in tr])
    assert np.allclose(pn.groupby(g).sum()[runs["first"]].to_numpy(), [r["$ lost"] for r in rows])
    return rows


# ------------------------------------------------------------------------------------------------ all pairs
def pairs_of(tname, rows, spec, rng):
    """Every eligible pair of measures in one table: Spearman and permutation p's in each half (check 6 inside)."""
    names = [s[0] for s in spec]
    meta = {s[0]: s for s in spec}
    rows = sorted(rows, key=lambda r: r["_i"])
    X = np.array([[float(r.get(nm, np.nan)) for nm in names] for r in rows])
    hA = np.array([bool(r["_A"]) for r in rows])
    halves = {"A": hA, "B": ~hA}
    fin = np.isfinite(X)
    use = [c for c in range(len(names)) if fin[:, c].mean() >= 0.5
           and all(len(np.unique(X[fin[:, c] & halves[h], c])) > 1 for h in "AB")]
    yn = {c: set(np.unique(X[fin[:, c], c])) <= {0.0, 1.0} for c in use}
    st = {}
    n_pd = 0
    for h, hm in halves.items():
        for ai, a in enumerate(use):
            groups = {}
            for b in use[ai + 1:]:
                m = fin[:, a] & fin[:, b] & hm
                groups.setdefault(m.tobytes(), (m, []))[1].append(b)
            for m, bs in groups.values():
                if m.sum() < 30 or len(np.unique(X[m, a])) < 2:
                    continue
                bs = [b for b in bs if len(np.unique(X[m, b])) > 1]
                if not bs:
                    continue
                rho, p2, pu, pdn, ok, Z, zy = C.corr_block(rng, X[m, a], X[m][:, bs])
                for q, b in enumerate(bs):
                    ref = pd.Series(X[m, b]).rank().corr(pd.Series(X[m, a]).rank())       # check 6
                    assert abs(ref - rho[q]) < 1e-10, (tname, names[a], names[b], h)
                    n_pd += 1
                    st[(a, b, h)] = dict(n=int(m.sum()), rho=float(rho[q]), p2=float(p2[q]), pu=float(pu[q]),
                                         pd=float(pdn[q]), m=m)
    out = []
    for ai, a in enumerate(use):
        for b in use[ai + 1:]:
            sa, sb = st.get((a, b, "A")), st.get((a, b, "B"))
            if sa is None or sb is None:
                continue
            ok = True
            for c in (a, b):
                if yn[c]:
                    for s_ in (sa, sb):
                        v = X[s_["m"], c]
                        ok = ok and min((v == 1).sum(), (v == 0).sum()) >= 15
            if not ok:
                continue
            na, nb = names[a], names[b]
            pa, pb = meta[na][1], meta[nb][1]
            cat = {"bb": "context", "aa": "co-occurring"}.get(pa + pb, "predictive")
            fam_a, fam_b = meta[na][3], meta[nb][3]
            sg = 1 if sa["rho"] > 0 else -1
            out.append(dict(table=tname, a=na, b=nb, category=cat,
                            definitional=fam_a is not None and fam_a == fam_b,
                            n_A=sa["n"], rho_A=sa["rho"], p_A=sa["p2"], n_B=sb["n"], rho_B=sb["rho"],
                            p_B_one=sb["pu"] if sg > 0 else sb["pd"], p_B_two=sb["p2"],
                            size_free=meta[nb][2] not in ("$", "giveback") if cat == "predictive" else "",
                            _X=X, _a=a, _b=b, _mB=sb["m"], _mA=sa["m"], _yn=yn[a], _hA=hA))
    return out, n_pd, len(use)


def effect(r):
    """b's mean in a's bottom and top thirds (cut points from half A) or in a's no and yes groups, by half."""
    X, a, b = r["_X"], r["_a"], r["_b"]
    x, y = X[:, a], X[:, b]
    if r["_yn"]:
        lo, hi = x == 0, x == 1
    else:
        xa = x[r["_mA"]]
        c1, c2 = np.quantile(xa, 1 / 3), np.quantile(xa, 2 / 3)
        lo, hi = x <= c1, x > c2
    out = {}
    for h, m in (("A", r["_mA"]), ("B", r["_mB"])):
        for g, gm in (("low", lo), ("high", hi)):
            mm = m & gm
            out[f"{h}_{g}_n"] = int(mm.sum())
            out[f"{h}_{g}_mean"] = round(float(y[mm].mean()), 4) if mm.any() else ""
    return out


# ------------------------------------------------------------------------------------------------ run
def main(fd, vxn_csv, out):
    assert E.OD_K == 0.05 and COMM_RT == 1.0, "run with ONR_OD_K=0.05 (and $1.00 commission)"
    os.makedirs(out, exist_ok=True)
    warnings.simplefilter("ignore", RuntimeWarning)
    D, S = M.init(fd)
    assert np.array_equal(np.asarray(S.days, np.int64), np.asarray(D.days, np.int64))
    VX = C.load_vxn(vxn_csv)
    trades, xs_eval = eval_trades(D, S)
    trades.update(funded_trades(D, S))
    print("check 1-2: " + ", ".join(f"{st} {len(trades[st])}" for st in TRADE_SETS) + " trades equal round 12's",
          flush=True)
    print(f"check 3: {check_exits(D, trades)} exit bars and endings equal the raw-bar walk's", flush=True)

    tables = {st: trade_rows(st, trades[st], D, S, VX) for st in TRADE_SETS}
    state = record_state(xs_eval, M.G["k0"], len(S.days))
    n4 = 0
    for size in (25, 50):
        tables[f"{size}K evaluations"], k = eval_rows(size, D, S, VX, state)
        n4 += k
    print(f"check 4: {n4} evaluations equal the Lucid rules written out separately", flush=True)
    k0 = M.G["k0"]
    ks = list(range(k0, len(S.days)))
    tables["evaluation trade dry stretches"] = stretch_rows(np.array([xs_eval.get(k, 0.0) for k in ks]), ks, D, VX,
                                                            "evaluation trade dry stretches")
    tables["evaluation trade losing streaks"] = streak_rows(
        sorted(trades["eval overnight"] + trades["eval drive"], key=lambda x: x["i"]), D, VX)
    live = list(np.flatnonzero(M.G["live"]))
    book = {i: 0.0 for i in live}
    for st in ("funded overnight", "pyramid", "IB"):
        for x in trades[st]:
            book[x["i"]] += x["pnl"]
    tables["funded book dry stretches"] = stretch_rows(np.array([book[i] for i in live]), live, D, VX,
                                                       "funded book dry stretches")
    print("check 5: stretches and streaks equal the vectorised computation", flush=True)

    spec = {**{st: T_SPEC for st in TRADE_SETS}, "25K evaluations": E_SPEC, "50K evaluations": E_SPEC,
            "evaluation trade dry stretches": S_SPEC, "evaluation trade losing streaks": K_SPEC,
            "funded book dry stretches": S_SPEC}
    rng = np.random.default_rng(SEED)
    allp, n6, info = [], 0, {}
    for tn, rows in tables.items():
        p, k, nm = pairs_of(tn, rows, spec[tn], rng)
        allp += p
        n6 += k
        info[tn] = (len(rows), nm, len(p))
    for r in allp:
        r["screened"] = r["p_A"] < 0.05
    disc = [r for r in allp if r["screened"] and not r["definitional"]]
    pB = [r["p_B_one"] for r in disc]
    rej1, rej2 = C.bh_stepup(pB, 0.10), C.bh_adjusted(pB, 0.10)
    assert np.array_equal(rej1, rej2)                                                    # check 6
    print(f"check 6: Spearman equals pandas' on {n6} (pair, half) correlations; Benjamini-Hochberg two ways agree",
          flush=True)
    for r, rj in zip(disc, rej1):
        X, mB = r["_X"], r["_mB"]
        zx, zy = C.zs(C.ranks(X[mB, r["_a"]])), C.zs(C.ranks(X[mB, r["_b"]]))
        sg = 1 if r["rho_A"] > 0 else -1
        r["bh"] = bool(rj)
        r["p_circ"] = C.circ_p(zx, zy, r["rho_B"], sg)
        r["major"] = bool(rj) and r["p_circ"] < 0.05 and np.sign(r["rho_B"]) == sg
        r["finding"] = r["major"] and r["category"] == "predictive" and r["size_free"] is True
        if r["major"]:
            r.update(effect(r))

    # --- write
    for name, tns in (("trades.csv", TRADE_SETS), ("evals.csv", ("25K evaluations", "50K evaluations")),
                      ("stretches.csv", ("evaluation trade dry stretches", "funded book dry stretches")),
                      ("streaks.csv", ("evaluation trade losing streaks",))):
        cols = ["_set", "_date"]
        for tn in tns:
            for r in tables[tn]:
                cols += [k for k in r if k not in cols and not k.startswith("_")]
        with open(os.path.join(out, name), "w", newline="") as f:
            wr = csv.writer(f)
            wr.writerow(["table", "date"] + cols[2:])
            for tn in tns:
                for r in tables[tn]:
                    wr.writerow([r["_set"], r["_date"]] + [_fmt(r.get(c, "")) for c in cols[2:]])
    keys = ["table", "a", "b", "category", "definitional", "n_A", "rho_A", "p_A", "n_B", "rho_B", "p_B_one",
            "p_B_two", "screened", "bh", "p_circ", "major", "size_free", "finding"]
    for r in allp:
        keys += [k for k in r if k not in keys and not k.startswith("_")]
    with open(os.path.join(out, "pairs.csv"), "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        wr.writeheader()
        for r in allp:
            wr.writerow({k: _fmt(v) for k, v in r.items() if not k.startswith("_")})

    # --- summary
    print("\ntables (rows, usable measures, eligible pairs):")
    for tn, (n, nm, npair) in info.items():
        print(f"  {tn:>32}: {n} rows, {nm} measures, {npair} pairs")
    print(f"\npairs: {len(allp)}; definitional {sum(r['definitional'] for r in allp)}; screened in A (not "
          f"definitional) {len(disc)} (about {0.05 * sum(not r['definitional'] for r in allp):.0f} by chance); "
          f"major {sum(r['major'] for r in disc)}; findings {sum(r['finding'] for r in disc)}")
    for cat in ("predictive", "co-occurring", "context"):
        sub = [r for r in disc if r["category"] == cat]
        print(f"  {cat}: screened {len(sub)}, major {sum(r['major'] for r in sub)}")
    print("\nFINDINGS (predictive, major, size-free outcome):")
    for r in sorted([r for r in disc if r["finding"]], key=lambda r: -abs(r["rho_B"])):
        print(f"  {r['table']:>32} | {r['a'][:38]:<38} -> {r['b'][:34]:<34} | A {r['rho_A']:+.3f} B {r['rho_B']:+.3f}"
              f" (p {r['p_B_one']:.4f}, circ {r['p_circ']:.4f}) | b low/high A {r['A_low_mean']}/{r['A_high_mean']} "
              f"B {r['B_low_mean']}/{r['B_high_mean']} (n B {r['B_low_n']}/{r['B_high_n']})")
    print("\nmajor predictive on $ only (size):")
    for r in sorted([r for r in disc if r["major"] and r["category"] == "predictive" and not r["finding"]],
                    key=lambda r: -abs(r["rho_B"])):
        print(f"  {r['table']:>32} | {r['a'][:38]:<38} -> {r['b'][:34]:<34} | A {r['rho_A']:+.3f} B {r['rho_B']:+.3f}")
    print("\nmajor co-occurring (outcomes that go together):")
    for r in sorted([r for r in disc if r["major"] and r["category"] == "co-occurring"],
                    key=lambda r: -abs(r["rho_B"])):
        print(f"  {r['table']:>32} | {r['a'][:38]:<38} ~ {r['b'][:34]:<34} | A {r['rho_A']:+.3f} B {r['rho_B']:+.3f}")
    print("\nmajor context (before measures together):")
    for r in sorted([r for r in disc if r["major"] and r["category"] == "context"], key=lambda r: -abs(r["rho_B"])):
        print(f"  {r['table']:>32} | {r['a'][:38]:<38} ~ {r['b'][:34]:<34} | A {r['rho_A']:+.3f} B {r['rho_B']:+.3f}")
    print("\nplan sizes: Lucid 25K and 50K evaluations started on every session (descriptive)")
    for tn in ("25K evaluations", "50K evaluations"):
        for h in ("A", "B"):
            rr = [r for r in tables[tn] if r["_A"] == (h == "A")]
            ps = np.array([r["passed"] for r in rr])
            ln = np.array([r["sessions used"] for r in rr])
            print(f"  {tn} {h}: {len(rr)} evaluations, passed {100 * ps.mean():.1f}%, sessions used median "
                  f"{np.median(ln):.0f} (passed {np.median(ln[ps == 1]):.0f}, failed {np.median(ln[ps == 0]):.0f})")


def _fmt(v):
    if isinstance(v, (bool, np.bool_)):
        return bool(v)
    if isinstance(v, (float, np.floating)):
        return "" if not np.isfinite(v) else round(float(v), 6)
    return v


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
