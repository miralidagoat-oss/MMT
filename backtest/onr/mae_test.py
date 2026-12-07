#!/usr/bin/env python3
"""Round 12 (PREREG_R12.md): MAE stops. Measures the maximum adverse excursion (MAE) and favourable excursion (MFE) of
every trade the indicator takes, then tests a stop at the 90th percentile of half A's winners' MAE (in ADR), with the
contracts, target, entry and exit time as built.

usage: ONR_OD_K=0.05 python3 -I mae_test.py FUT_DATA_DIR OUT_DIR
  FUT_DATA_DIR holds NQFUT.npz, NQFUT_V.npz and SPXUSD.npz (README, "Your original MNQ file").
Writes to OUT_DIR:
  mae_profile.csv  per leg and half: winners and losers, MAE and MFE percentiles in ADR and points (as built, no slippage)
  mae_stops.csv    per leg: q80 / q90 / q95 of half A winners' MAE / ADR, and the stop as built
  evals.csv        per version and slippage: the evaluation trade's net $ by half (with trades changed, winners cut,
                   losers saved) and Lucid 25K / 50K evaluations (40% rule) started on every session, each traded alone:
                   started, passed, sessions used, passes per 100 sessions of one evaluation slot, pass rate, sessions to
                   a pass (median), by half; also the evaluations abandoned (cushion under 5% of max loss before a
                   session, so that session is not traded) and passes per 100 sessions counting that untraded session,
                   as round 11 did
  legs.csv         per version and slippage: each funded leg's net $ at 1 MNQ by half, trades changed, winners cut,
                   losers saved
Checks (asserted before anything is written):
  1. MAE, MFE and every exit computed a second way, by a separately written loop over the raw 5-minute bars found by
     their timestamps (round 10's reader), agree on every trade: the evaluation trade of every session and version, every
     distinct evaluation exit in the evaluation runs, and every funded leg trade
  2. with the MAE stop off, the patched evaluation exit equals engine.bracket_exit on every call and every evaluation's
     result equals the unpatched engine's; the funded legs equal r7_accounts.precompute's on every session
  3. at every q the funded legs equal the engine's own functions run with that stop
  4. every evaluation re-derived with Lucid's rules written out separately agrees
"""
import csv
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import account as A  # noqa: E402
import be_test as BT  # noqa: E402  round 10: manage() (= engine.bracket_exit with trig = INF) and the raw-bar reader
import engine as E  # noqa: E402
import r7_accounts as X  # noqa: E402
import research4 as R4  # noqa: E402
from account import COMM_RT, is_half  # noqa: E402
from engine import PV, TK  # noqa: E402

INF = float("inf")
SPLIT = "2022-12-01"
TICK = 0.25
ELEGS, FLEGS = ("on", "od"), ("on", "pyr", "ib")
BUILT_F = {"on": 0.5, "pyr": 0.35, "ib": 0.25}          # funded stops as built, in ADR
G = {"log": None, "chk": 0}


def pct(x, q):
    return float(np.percentile(x, q)) if len(x) else float("nan")


def hand_pct(v, q):
    """Percentile by hand: sort, then interpolate between the two nearest ranks (numpy's default rule)."""
    s = sorted(float(x) for x in v)
    pos = (len(s) - 1) * q / 100.0
    lo = int(pos)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (pos - lo) * (s[hi] - s[lo])


# ------------------------------------------------------------------------------------------------ main implementation
def init(fd):
    D, _ = X.init(fd, 0.0)
    S = D.S
    live, k0 = BT.live_mask(D)
    G.update(D=D, S=S, k0=k0, live=live, idx={int(d): i for i, d in enumerate(D.days)},
             win={id(S.S[d][lg]["w"]): (lg, int(d)) for d in S.days for lg in ELEGS if lg in S.S[d]},
             Q={"on": INF, "od": INF}, orig_bx=A.bracket_exit)
    A.bracket_exit = bx
    return D, S


def bx(w, side, E0, sd, td, slip=0.0):
    """account.bracket_exit with the MAE stop: stop distance min(sd, q x ADR) for the evaluation's leg."""
    lg, d = G["win"][id(w)]
    q = G["Q"][lg]
    sd2 = min(sd, q * G["S"].S[d]["adr"]) if q < INF else sd
    px, why, k = BT.manage(w.o, w.h, w.l, w.c, side, E0, sd2, td, INF, False, slip)
    if q == INF:                                      # check 2: as built, the engine's own exit
        p0, w0 = E.bracket_exit(w, side, E0, sd, td, slip)
        assert abs(p0 - px) < 1e-9 and w0 == why, (d, lg, p0, w0, px, why)
        G["chk"] += 1
    if G["log"] is not None:
        G["log"].append((d, lg, side, E0, sd2, td, slip, px, why, k))
    return px, why


def ek(size, slip):
    return dict(R4.E_KW, size=size, slip=slip)


def eval_series(slip):
    """Every session's evaluation trade at a fresh Lucid 25K bracket: [(k, $, log entry or None)]."""
    S, out = G["S"], []
    for k in range(G["k0"], len(S.days)):
        G["log"] = []
        a = A.EvalAccount(S, **ek(25, slip))
        a.step(S.days[k])
        out.append((k, a.pnl, G["log"][0] if G["log"] else None, a.trades))
    G["log"] = None
    return out


def run_ev(k, kw):
    """An evaluation started on session k, traded alone: (result, sessions, daily $, abandoned) with run_eval's
    bookkeeping: an evaluation abandoned before a session does not use that session (round 11 counted it)."""
    S = G["S"]
    a = A.EvalAccount(S, **kw)
    xs = []
    for j in range(k, len(S.days)):
        p0 = a.pnl
        r = a.step(S.days[j])
        if r == "dead":
            return "fail", j - k, xs, 1
        xs.append(a.pnl - p0)
        if r is not None:
            return r, j - k + 1, xs, 0
    return "open", len(S.days) - k, xs, 0


def excursion(w, side, E0, k):
    """MAE and MFE (points) on window w from the entry to bar k, the exit bar included (vectorised)."""
    if k < 0:
        return 0.0, 0.0
    lo, hi = float(w.cmin[k]), float(w.cmax[k])
    a, f = (E0 - lo, hi - E0) if side == 1 else (hi - E0, E0 - lo)
    return max(a, 0.0), max(f, 0.0)                   # 0 when price never went that way


def f_on(d, side, q, slip):
    r = G["S"].S[d]
    w, a = r["on"]["w"], r["adr"]
    E0 = r["on"]["E"] + side * slip
    px, why, k = BT.manage(w.o, w.h, w.l, w.c, side, E0, min(BUILT_F["on"], q) * a, INF, INF, False, slip)
    return (px - E0) * side * PV - COMM_RT, excursion(w, side, E0, k)


def f_pyr(d, side, q, slip):
    """engine.pyramid (fix_gap, one add, break-even at the add, trail 0.25) with its first stop min(0.35, q) ADR and
    the exit bar; $ for 1 + 1 MNQ."""
    r = G["S"].S[d]
    a, w = r["adr"], r["od"]["w"]
    E1 = r["od"]["E"] + side * slip
    stp, best, ents = E1 - side * min(BUILT_F["pyr"], q) * a, E1, [E1]

    def pnl(px):
        return sum((px - e) * side for e in ents) * PV - len(ents) * COMM_RT

    for j in range(len(w.o)):
        if (side == 1 and w.l[j] <= stp) or (side == -1 and w.h[j] >= stp):
            op = w.o[j]
            px = op if (side == 1 and op <= stp) or (side == -1 and op >= stp) else stp
            return pnl(px - side * slip), excursion(w, side, E1, j)
        fav = w.h[j] if side == 1 else w.l[j]
        if (fav - best) * side > 0:
            best = fav
        if len(ents) == 1 and (best - E1) * side >= 0.15 * a:
            lvl = E1 + side * 0.15 * a
            gap = (side == 1 and w.o[j] > lvl) or (side == -1 and w.o[j] < lvl)
            ents.append((w.o[j] if gap else lvl) + side * slip)
            if (E1 - stp) * side > 0:
                stp = E1
        ts = best - side * 0.25 * a
        if (ts - stp) * side > 0:
            stp = ts
    return pnl(w.xc - side * slip), excursion(w, side, E1, len(w.o) - 1)


def f_ib(d, only, q, slip):
    """engine.ib_breakout with stop min(0.25, q) ADR: ($, (MAE, MFE), side) | 'skip' | None."""
    r = G["S"].S[d]
    if "ib" not in r:
        return None
    o, h, l, c, t = r["rng"]
    ib, a = r["ib"], r["adr"]
    st = min(BUILT_F["ib"], q) * a
    buy, sell = ib["H"] + TK, ib["L"] - TK
    for j in range(ib["arm"] + 1, ib["end"] + 1):
        hu = h[j] >= buy and only >= 0
        hd = l[j] <= sell and only <= 0
        if hu and hd:
            return "skip"
        if hu or hd:
            s = 1 if hu else -1
            E0 = (max(buy, o[j]) if hu else min(sell, o[j])) + s * slip
            fa, ff = ((E0 - l[j]), (h[j] - E0)) if s == 1 else ((h[j] - E0), (E0 - l[j]))
            if fa >= st:
                return -st * PV - COMM_RT - slip * PV, (fa, max(ff, 0.0)), s
            e = ib["eod"]
            w = E.Win(o[j + 1:e + 1], h[j + 1:e + 1], l[j + 1:e + 1], c[j + 1:e + 1])
            px, why, k = BT.manage(w.o, w.h, w.l, w.c, s, E0, st, 0.5 * a, INF, False, slip)
            mae, mfe = excursion(w, s, E0, k)
            return (px - E0) * s * PV - COMM_RT, (max(fa, mae), max(ff, mfe, 0.0)), s
    return None


def funded_trades(q, slip):
    """{leg: [(session index, $ at 1 MNQ, MAE, MFE, side)]} as the funded accounts take them (round 10's trades_of)."""
    D, S = G["D"], G["S"]
    out = {lg: [] for lg in FLEGS}
    for i in np.flatnonzero(G["live"]):
        d = int(D.days[i])
        if d not in S.S or np.isnan(D.adr[i]):
            continue
        sd = int(D.on_side[i])
        if sd != 0 and "on" in S.S[d]:
            p, (m1, m2) = f_on(d, sd, q["on"], slip)
            out["on"].append((i, p, m1, m2, sd))
        if is_half(d):
            continue
        od = int(D.od_side[i])
        if od != 0:
            p, (m1, m2) = f_pyr(d, od, q["pyr"], slip)
            out["pyr"].append((i, p, m1, m2, od))
        res = f_ib(d, od, q["ib"], slip)
        if isinstance(res, tuple):
            out["ib"].append((i, res[0], res[1][0], res[1][1], res[2]))
    return out


# ------------------------------------------------------------------------------------------------ second implementation
def ref_walk(bars, side, E0, sd, td, slip):
    """Separately written: a plain loop over (o, h, l, c) bars. Stop first, then the target (1 tick through), else out
    at the last close. Returns (exit price, MAE, MFE)."""
    mae = mfe = 0.0
    for o, h, l, c in bars:
        adv = E0 - l if side == 1 else h - E0
        fav = h - E0 if side == 1 else E0 - l
        mae, mfe = max(mae, adv), max(mfe, fav)
        if adv >= sd:
            stop = E0 - side * sd
            px = o if (side == 1 and o <= stop) or (side == -1 and o >= stop) else stop
            return px - side * slip, mae, mfe
        if td < INF and fav >= td + 0.25:
            return E0 + side * td, mae, mfe
    if not bars:
        return E0, 0.0, 0.0
    return bars[-1][3] - side * slip, mae, mfe


def ref_bars(i, leg):
    """(entry close, management bars) of the overnight (18:10 -> 09:30) or the drive (09:35 -> 16:00), from raw bars."""
    sm, bars = BT.ref_session(G["D"], i)
    if leg == "on":
        e = BT.ref_first_close(sm, 10)
        x = BT.ref_first_close(sm, 930)
        x = len(bars) - 1 if x is None else x
        return bars[e][3], bars[e + 1:x + 1]
    e = int(np.flatnonzero(sm == 930)[0])
    return bars[e][3], [b for b, m in zip(bars, sm) if 935 <= m <= 1315]


def ref_eval_exit(d, leg, side, sd, td, slip):
    E0r, bars = ref_bars(G["idx"][d], leg)
    E0 = E0r + side * slip
    return (E0,) + ref_walk(bars, side, E0, sd, td, slip)


def ref_pyr(i, side, stop_adr, slip):
    """The pyramid on raw bars, written again: first stop stop_adr ADR, add at +0.15 (stop to the entry), trail 0.25."""
    a = G["D"].adr[i]
    E1r, bars = ref_bars(i, "od")
    E1 = E1r + side * slip
    stp, best, ents, mae, mfe = E1 - side * stop_adr * a, E1, [E1], 0.0, 0.0
    for o, h, l, c in bars:
        adverse, favour = (l, h) if side == 1 else (h, l)
        mae, mfe = max(mae, side * (E1 - adverse)), max(mfe, side * (favour - E1))
        if side * (adverse - stp) <= 0:
            px = (o if side * (o - stp) <= 0 else stp) - side * slip
            return sum((px - e) * side for e in ents) * PV - len(ents) * COMM_RT, mae, mfe
        if side * (favour - best) > 0:
            best = favour
        if len(ents) == 1 and side * (best - E1) >= 0.15 * a:
            lvl = E1 + side * 0.15 * a
            ents.append((o if side * (o - lvl) > 0 else lvl) + side * slip)
            if side * (E1 - stp) > 0:
                stp = E1
        if side * (best - side * 0.25 * a - stp) > 0:
            stp = best - side * 0.25 * a
    px = bars[-1][3] - side * slip
    return sum((px - e) * side for e in ents) * PV - len(ents) * COMM_RT, mae, mfe


def ref_ib(i, only, stop_adr, slip):
    """The IB breakout on raw bars, written again (round 10's ref_ib with MAE): ($, MAE, MFE) | 'skip' | None."""
    sm, bars = BT.ref_session(G["D"], i)
    a = G["D"].adr[i]
    rng = [b for b, m in zip(bars, sm) if 930 <= m < 990]
    arm, end, eod = BT.ref_first_close(sm, 990), BT.ref_first_close(sm, 1140), BT.ref_first_close(sm, 1320)
    if not rng or arm is None:
        return None
    eod = len(bars) - 1 if eod is None else eod
    end = eod if end is None else end
    buy, sell = max(b[1] for b in rng) + 0.25, min(b[2] for b in rng) - 0.25
    for j in range(arm + 1, end + 1):
        o, h, l, c = bars[j]
        up, dn = h >= buy and only >= 0, l <= sell and only <= 0
        if up and dn:
            return "skip"
        if not (up or dn):
            continue
        side = 1 if up else -1
        E0 = (max(buy, o) if up else min(sell, o)) + side * slip
        fa = side * (E0 - (l if side == 1 else h))
        ff = max(side * ((h if side == 1 else l) - E0), 0.0)
        if fa >= stop_adr * a:
            return -stop_adr * a * PV - COMM_RT - slip * PV, fa, ff
        px, mae, mfe = ref_walk(bars[j + 1:eod + 1], side, E0, stop_adr * a, 0.5 * a, slip)
        return (px - E0) * side * PV - COMM_RT, max(fa, mae), max(ff, mfe)
    return None


def lucid(xs, size, more):
    """Lucid's evaluation rules written out separately (40% rule): target, trailing end-of-day max loss that stops at
    +$100 once the high is max loss + $100, best day at most 40% of the profit, an account with under $50 per $1,000 of
    max loss abandoned. more: a session followed the last one (so an abandon can be seen)."""
    tgt, mll = {25: (1250.0, 1000.0), 50: (3000.0, 2000.0)}[size]
    bal = high = best = 0.0
    for i, x in enumerate(xs):
        floor = 100.0 if high >= mll + 100.0 else high - mll
        if bal - floor < 0.05 * mll:
            return "fail", i
        bal += x
        best = max(best, x)
        if bal <= floor:
            return "fail", i + 1
        high = max(high, bal)
        if bal >= tgt and best <= 0.4 * bal:
            return "pass", i + 1
    floor = 100.0 if high >= mll + 100.0 else high - mll
    return ("fail" if more and bal - floor < 0.05 * mll else "open"), len(xs)


# ------------------------------------------------------------------------------------------------ run
def main(fd, out):
    assert E.OD_K == 0.05 and COMM_RT == 1.0, "run with ONR_OD_K=0.05 (and $1.00 commission)"
    os.makedirs(out, exist_ok=True)
    D, S = init(fd)
    k0, N = G["k0"], len(S.days)
    iso = lambda k: str(np.datetime64(int(S.days[k]), "D"))
    print(f"sessions {iso(k0)} - {iso(N - 1)}; half A before {SPLIT}", flush=True)

    # --- MAE as built (no slippage)
    ser0 = eval_series(0.0)
    prof, ev_mae = [], {lg: [] for lg in ELEGS}      # (half A?, win?, MAE/ADR, MAE pts, MFE/ADR, MFE pts, full stop?)
    n_ref = 0
    for k, p, lg, _ in ser0:
        if lg is None:
            continue
        d, leg, side, E0, sd, td, slip, px, why, kx = lg
        w, a = S.S[d][leg]["w"], S.S[d]["adr"]
        mae, mfe = excursion(w, side, E0, kx)
        r = ref_eval_exit(d, leg, side, sd, td, 0.0)                     # check 1
        assert abs(r[0] - E0) < 1e-9 and abs(r[1] - px) < 1e-9 and abs(r[2] - mae) < 1e-9 and abs(r[3] - mfe) < 1e-9, (d, leg, r, px, mae, mfe)
        n_ref += 1
        ev_mae[leg].append((iso(k) < SPLIT, p > 0, mae / a, mae, mfe / a, mfe, why == "stop"))
    ft0 = funded_trades(dict(BUILT_F), 0.0)
    f_mae = {lg: [(D.iso[i] < SPLIT, p > 0, m1 / D.adr[i], m1, m2 / D.adr[i], m2, None) for i, p, m1, m2, _ in ft0[lg]]
             for lg in FLEGS}
    # check 2 (funded): as built = r7_accounts.precompute's legs, taken as round 10's trades_of takes them
    pub, n2 = BT.trades_of(D, X.G["legs"], G["live"]), 0
    for lg in FLEGS:
        assert [t[0] for t in ft0[lg]] == [i for i, _ in pub[lg]], lg
        for (i, p, m1, m2, sd), (_, ref) in zip(ft0[lg], pub[lg]):
            assert abs(ref - p) < 1e-9, (lg, D.iso[i], ref, p)
            n2 += 1
    print(f"check 2: funded legs as built equal r7_accounts.precompute's on {n2} trades", flush=True)

    rows_p, stops = [], {}
    names = {"on": "evaluation overnight", "od": "evaluation drive"}
    for src, lgs in ((ev_mae, ELEGS), (f_mae, FLEGS)):
        for lg in lgs:
            nm = names[lg] if src is ev_mae else f"funded {dict(on='overnight', pyr='pyramid', ib='IB')[lg]}"
            x = np.array([t[:6] for t in src[lg]], float)
            fs = np.array([bool(t[6]) for t in src[lg]]) if src is ev_mae else None
            for h, hm in (("A", x[:, 0] == 1), ("B", x[:, 0] == 0)):
                for grp, gm in (("winners", x[:, 1] == 1), ("losers", x[:, 1] == 0)):
                    y = x[hm & gm]
                    row = dict(leg=nm, half=h, group=grp, trades=len(y),
                               **{f"mae_adr_p{q}": round(pct(y[:, 2], q), 3) for q in (50, 75, 90, 95)},
                               **{f"mae_pts_p{q}": round(pct(y[:, 3], q), 1) for q in (50, 90)},
                               **{f"mfe_adr_p{q}": round(pct(y[:, 4], q), 3) for q in (50, 90)},
                               full_stop_share=round(float(fs[hm & gm].mean()), 3) if fs is not None and len(y) else "")
                    rows_p.append(row)
            wa = x[(x[:, 0] == 1) & (x[:, 1] == 1), 2]
            st = {f"q{q}": pct(wa, q) for q in (80, 90, 95)}
            assert all(abs(st[f"q{q}"] - hand_pct(wa, q)) < 1e-12 for q in (80, 90, 95))   # the percentile a second way
            stops[(src is ev_mae, lg)] = st
    print(f"check 1: evaluation trades' exits, MAE and MFE equal the raw-bar loop's on {n_ref} trades", flush=True)

    # --- versions
    qE = {v: {lg: (INF if v == "as built" else stops[(True, lg)][v]) for lg in ELEGS} for v in ("as built", "q80", "q90", "q95")}
    qE["q90 overnight only"] = {"on": stops[(True, "on")]["q90"], "od": INF}
    qE["q90 drive only"] = {"on": INF, "od": stops[(True, "od")]["q90"]}
    qF = {v: ({lg: BUILT_F[lg] for lg in FLEGS} if v == "as built" else {lg: stops[(False, lg)][v] for lg in FLEGS})
          for v in ("as built", "q80", "q90", "q95")}
    with open(os.path.join(out, "mae_stops.csv"), "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["leg", "stop as built", "q80 (ADR)", "q90 (ADR)", "q95 (ADR)"])
        for (ev, lg), st in stops.items():
            nm = (names[lg] if ev else "funded " + dict(on="overnight", pyr="pyramid", ib="IB")[lg])
            wr.writerow([nm, "$600 with commission (299.5 points at 1 MNQ)" if ev else f"{BUILT_F[lg]} ADR"] +
                        [round(st[q], 4) for q in ("q80", "q90", "q95")])

    # --- evaluations
    erows, ref_cache, n_ref2, n_lucid, n_same = [], {}, 0, 0, 0
    base_series = {}
    for slip in (0.0, TICK):
        for v, q in qE.items():
            G["Q"] = dict(q)
            ser = ser0 if (slip == 0.0 and v == "as built") else eval_series(slip)
            if v == "as built":
                base_series[slip] = ser
            b = base_series[slip]
            assert [s[0] for s in ser] == [s[0] for s in b]
            pa, pb = np.array([s[1] for s in ser]), np.array([s[1] for s in b])
            hA = np.array([iso(s[0]) < SPLIT for s in ser])
            for s in ser:                                               # check 1 for every version's evaluation trade
                if s[2] is None:
                    continue
                d, leg, side, E0, sd, td, sl, px, why, kx = s[2]
                r = ref_eval_exit(d, leg, side, sd, td, sl)
                assert abs(r[1] - px) < 1e-9, (v, d, leg, r, px)
                n_ref += 1
            ch = np.abs(pa - pb) > 1e-9
            row = dict(version=v, slip_ticks=int(round(slip / TICK)), measure="evaluation trade (25K bracket, every session)",
                       net_A=round(float(pa[hA].sum()), 2), net_B=round(float(pa[~hA].sum()), 2),
                       trades=int(sum(s[3] for s in ser)), changed=int(ch.sum()),
                       winners_cut=int((ch & (pb > 0)).sum()), winners_cut_was=round(float(pb[ch & (pb > 0)].sum()), 2),
                       winners_cut_now=round(float(pa[ch & (pb > 0)].sum()), 2), losers_saved=int((ch & (pb <= 0)).sum()),
                       losers_saved_was=round(float(pb[ch & (pb <= 0)].sum()), 2),
                       losers_saved_now=round(float(pa[ch & (pb <= 0)].sum()), 2))
            erows.append(row)
            for size in (25, 50):
                st = {h: [0, 0, 0, 0, [], 0] for h in "AB"}  # started, passed, finished, sessions, days to pass, abandoned
                G["log"] = []
                for k in range(k0, N):
                    res, days, xs, ab = run_ev(k, ek(size, slip))
                    if v == "as built" and slip == 0.0:                 # check 2: the unpatched engine
                        A.bracket_exit = G["orig_bx"]
                        r0 = A.run_eval(S, k, **ek(size, slip))
                        A.bracket_exit = bx
                        assert (r0["result"], r0["days"]) == (res, days), (size, k, r0, res, days)
                        n_same += 1
                    lr = lucid(xs, size, res != "open")                  # check 4
                    assert lr == (res, days), (v, size, iso(k), lr, res, days)
                    n_lucid += 1
                    h = st["A" if iso(k) < SPLIT else "B"]
                    h[0] += 1
                    h[1] += res == "pass"
                    h[2] += res != "open"
                    h[3] += days
                    h[5] += ab
                    if res == "pass":
                        h[4].append(days)
                for e_ in G["log"]:                                      # check 1 for every distinct evaluation exit
                    key = e_[:7]
                    if key not in ref_cache:
                        d, leg, side, E0, sd, td, sl = key
                        r = ref_eval_exit(d, leg, side, sd, td, sl)
                        assert abs(r[0] - E0) < 1e-9, (key, r)
                        ref_cache[key] = r[1]
                        n_ref2 += 1
                    assert abs(ref_cache[key] - e_[7]) < 1e-9, (key, ref_cache[key], e_[7])
                G["log"] = None
                for h in ("A", "B"):
                    s0, ps, fin, ses, dp, ab = st[h]
                    erows.append(dict(version=v, slip_ticks=int(round(slip / TICK)), measure=f"Lucid {size}K evaluation (40%)",
                                      half=h, started=s0, passed=ps, finished=fin, sessions_used=ses,
                                      passes_per_100_sessions=round(100.0 * ps / ses, 3), pass_rate=round(ps / fin, 4),
                                      sessions_to_pass_median=float(np.median(dp)) if dp else "", abandoned=ab,
                                      passes_per_100_sessions_round11_count=round(100.0 * ps / (ses + ab), 3)))
            print(f"  evaluations: {v}, {int(round(slip / TICK))} tick done", flush=True)
    print(f"check 2: as built, {G['chk']} evaluation exits equal engine.bracket_exit and {n_same} evaluations equal the "
          f"unpatched engine's", flush=True)
    print(f"check 1: {n_ref} evaluation trades and {n_ref2} distinct evaluation exits equal the raw-bar loop's", flush=True)
    print(f"check 4: {n_lucid} evaluations re-derived with Lucid's rules agree", flush=True)

    # --- funded legs
    lrows, n3, n_ref3 = [], 0, 0
    for slip in (0.0, TICK):
        base = funded_trades(dict(BUILT_F), slip)
        for v, q in qF.items():
            tr = base if v == "as built" else funded_trades(q, slip)
            for lg in FLEGS:
                x, b = tr[lg], base[lg]
                assert [t[0] for t in x] == [t[0] for t in b]
                for i, p, m1, m2, sd in x:                              # checks 3 and 1
                    d = int(D.days[i])
                    if lg == "on":
                        eng = E.funded_on(S, d, sd, slip, min(BUILT_F["on"], q["on"]), n=1, comm=COMM_RT)[0]
                        E0r, bars = ref_bars(i, "on")
                        E0 = E0r + sd * slip
                        px, rm1, rm2 = ref_walk(bars, sd, E0, min(BUILT_F["on"], q["on"]) * D.adr[i], INF, slip)
                        ref = ((px - E0) * sd * PV - COMM_RT, rm1, rm2)
                    elif lg == "pyr":
                        eng = E.pyramid(S, d, sd, slip, stop=min(BUILT_F["pyr"], q["pyr"]), n=1, comm=COMM_RT, fix_gap=True)[0]
                        ref = ref_pyr(i, sd, min(BUILT_F["pyr"], q["pyr"]), slip)
                    else:
                        eng = E.ib_breakout(S, d, slip, stop=min(BUILT_F["ib"], q["ib"]), n=1, comm=COMM_RT,
                                            only_side=int(D.od_side[i]))[0]
                        ref = ref_ib(i, int(D.od_side[i]), min(BUILT_F["ib"], q["ib"]), slip)
                    assert abs(eng - p) < 1e-9, (v, lg, D.iso[i], eng, p)
                    assert isinstance(ref, tuple) and abs(ref[0] - p) < 1e-6 and abs(ref[1] - m1) < 1e-9 and abs(ref[2] - m2) < 1e-9, \
                        (v, lg, D.iso[i], ref, p, m1, m2)
                    n3 += 1
                    n_ref3 += 1
                pa, pb = np.array([t[1] for t in x]), np.array([t[1] for t in b])
                hA = np.array([D.iso[t[0]] < SPLIT for t in x])
                ch = np.abs(pa - pb) > 1e-9
                lrows.append(dict(version=v, slip_ticks=int(round(slip / TICK)),
                                  leg=dict(on="overnight", pyr="pyramid (1 + 1 MNQ)", ib="IB")[lg],
                                  stop_adr=round(min(BUILT_F[lg], q[lg]), 4), trades=len(pa), winners=int((pa > 0).sum()),
                                  net_A=round(float(pa[hA].sum()), 2), net_B=round(float(pa[~hA].sum()), 2),
                                  change_A=round(float((pa - pb)[hA].sum()), 2), change_B=round(float((pa - pb)[~hA].sum()), 2),
                                  changed=int(ch.sum()), winners_cut=int((ch & (pb > 0)).sum()),
                                  winners_cut_was=round(float(pb[ch & (pb > 0)].sum()), 2),
                                  winners_cut_now=round(float(pa[ch & (pb > 0)].sum()), 2),
                                  losers_saved=int((ch & (pb <= 0)).sum()),
                                  losers_saved_was=round(float(pb[ch & (pb <= 0)].sum()), 2),
                                  losers_saved_now=round(float(pa[ch & (pb <= 0)].sum()), 2)))
    print(f"check 3: {n3} funded leg trades equal the engine's functions at their stop; check 1: {n_ref3} equal the "
          f"raw-bar loop's (exit, MAE, MFE)", flush=True)

    for name, rows in (("mae_profile.csv", rows_p), ("evals.csv", erows), ("legs.csv", lrows)):
        keys = []
        for r in rows:
            keys += [k for k in r if k not in keys]
        with open(os.path.join(out, name), "w", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=keys)
            wr.writeheader()
            wr.writerows(rows)

    # --- summary and the decision
    print("\nMAE as built (no slippage), half A | half B:")
    for r in rows_p:
        print(f"  {r['leg']:>20} {r['half']} {r['group']:>7}: {r['trades']:4d} trades | MAE/ADR median {r['mae_adr_p50']:.3f}, "
              f"90% {r['mae_adr_p90']:.3f} | MAE points median {r['mae_pts_p50']:.0f}, 90% {r['mae_pts_p90']:.0f} | MFE/ADR "
              f"median {r['mfe_adr_p50']:.3f} | full stop {r['full_stop_share']}")
    print("stops (ADR):", {(("eval " if ev else "funded ") + lg): {q: round(x, 3) for q, x in st.items()} for (ev, lg), st in stops.items()})
    ok_e = True
    for slip in (0, 1):
        b = {(r["measure"], r.get("half")): r for r in erows if r["version"] == "as built" and r["slip_ticks"] == slip}
        for v in qE:
            if v == "as built":
                continue
            m = {(r["measure"], r.get("half")): r for r in erows if r["version"] == v and r["slip_ticks"] == slip}
            et = m[("evaluation trade (25K bracket, every session)", None)]
            et0 = b[("evaluation trade (25K bracket, every session)", None)]
            line = (f"  {v:>18}, {slip} tick: eval trade A ${et['net_A'] - et0['net_A']:+,.0f} B ${et['net_B'] - et0['net_B']:+,.0f}"
                    f" | changed {et['changed']}: winners cut {et['winners_cut']} (${et['winners_cut_was']:,.0f} -> "
                    f"${et['winners_cut_now']:,.0f}), losers saved {et['losers_saved']} (${et['losers_saved_was']:,.0f} -> "
                    f"${et['losers_saved_now']:,.0f})")
            for size in (25, 50):
                for h in ("A", "B"):
                    x, x0 = m[(f"Lucid {size}K evaluation (40%)", h)], b[(f"Lucid {size}K evaluation (40%)", h)]
                    line += (f" | {size}K {h}: {x0['passes_per_100_sessions']:.2f} -> {x['passes_per_100_sessions']:.2f} per 100 "
                             f"(round 11's count {x0['passes_per_100_sessions_round11_count']:.2f} -> "
                             f"{x['passes_per_100_sessions_round11_count']:.2f}), "
                             f"pass {100 * x0['pass_rate']:.1f} -> {100 * x['pass_rate']:.1f}%, to pass "
                             f"{x0['sessions_to_pass_median']} -> {x['sessions_to_pass_median']}")
            print(line)
            if v == "q90":
                for h in ("A", "B"):
                    for col in ("passes_per_100_sessions", "passes_per_100_sessions_round11_count"):
                        ok_e &= m[("Lucid 25K evaluation (40%)", h)][col] > b[("Lucid 25K evaluation (40%)", h)][col]
                ok_e &= et["net_A"] > et0["net_A"] and et["net_B"] > et0["net_B"]
    print(f"DECISION, evaluations (q90, both halves, 0 and 1 tick, either session count): {'PASSES' if ok_e else 'fails'}")
    for lg in ("overnight", "pyramid (1 + 1 MNQ)", "IB"):
        ok = all(r["change_A"] > 0 and r["change_B"] > 0 for r in lrows if r["leg"] == lg and r["version"] == "q90")
        for r in lrows:
            if r["leg"] == lg and r["version"] != "as built":
                print(f"  funded {lg:>19} {r['version']} ({r['stop_adr']} ADR), {r['slip_ticks']} tick: A ${r['change_A']:+,.0f}, "
                      f"B ${r['change_B']:+,.0f} | changed {r['changed']}: winners cut {r['winners_cut']} "
                      f"(${r['winners_cut_was']:,.0f} -> ${r['winners_cut_now']:,.0f}), losers saved {r['losers_saved']} "
                      f"(${r['losers_saved_was']:,.0f} -> ${r['losers_saved_now']:,.0f})")
        print(f"DECISION, funded {lg} (q90): {'goes on to an account test' if ok else 'fails'}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
