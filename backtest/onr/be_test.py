#!/usr/bin/env python3
"""Round 10 (PREREG_R10.md): move the stop to break-even (the entry price) once a trade is t x its initial risk R in
profit, on every leg and every evaluation trade, on your original MNQ file with the S&P 500 futures input, drive 0.05.

usage: ONR_OD_K=0.05 python3 -I be_test.py FUT_DATA_DIR OUT_DIR [legs | evals | accounts | plan | all]
       ... and the follow-ups (not pre-registered, they decide nothing): [evals150 | eval_speed | plan_extra]
  FUT_DATA_DIR holds NQFUT.npz, NQFUT_V.npz and SPXUSD.npz (README, "Your original MNQ file"). Default: all.

The rule: R is a trade's initial stop distance (overnight 0.5 ADR, IB 0.25 ADR, ORB 0.10 ADR, an evaluation's bracket
stop). When a bar's high (long) / low (short) reaches the entry + t x R, the stop moves to the entry; out there, the
trade loses its commission. t in 0.5 / 1 / 1.5 / 2 / 3; a trigger at or past the target never fires. Bar order:
"next" (main): the break-even stop works from the bar after the trigger bar (a bar opening past it fills at its open);
"same" (check): also in the trigger bar if that bar traded back to the entry. The original stop is checked first, then
the target, then the trigger, as built. The IB's stop-entry fill bar keeps its own rule; its target and the trigger count
from the next bar. The pyramid keeps its own break-even (at its add, +0.15 ADR) in every version; "pyr no lock" drops it.

Writes to OUT_DIR:
  legs.csv          each leg at 1 MNQ a trade, as built and per version: trades, winners, net in half A (Dec 20 2019 -
                    Nov 30 2022), half B (Dec 1 2022 - Nov 20 2026) and all; trades the move changed: winners cut
                    (their $ as built and now) and losers saved; with 1 tick of slippage on every fill (reported)
  legs_years.csv    each leg's net by year per version
  evals.csv         a Topstep 50K Combine and a Lucid 50K evaluation (40% rule) started on every session, each traded
                    alone to its pass or fail: started and passed in half A, half B and all, per version
  accounts.csv      one 50K funded account on every session (monthly_report.py's book: 3 legs, and with the ORB leg)
                    by half, and Topstep 50K 5 XFAs + 5 Combines from Dec 20 2019 (net), per version
  plan_runs.csv     the plan with the indicator's defaults (plan_orb.py's "Lucid 50K 40% + ORB on Auto"), 205 starts,
                    per version; plan_summary.csv its medians as plan_orb.py summarises them
  follow-ups:
  evals_topstep150k.csv   evals.csv for the Topstep 150K Combine (evals150)
  eval_speed.csv          Topstep 50K / 150K Combines and Lucid 50K / 150K evaluations (40% rule) from every session:
                          pass rate, sessions to a pass, sessions per evaluation, passes per 100 sessions of one
                          evaluation slot (eval_speed)
  plan_extra_runs.csv     the plan with the move in the evaluations' trades alone, the funded legs as built;
                          plan_extra_summary.csv its medians (plan_extra)
Checks, asserted before anything is written:
  1. with the move off, the legs here equal r7_accounts.precompute's (the published legs) on every session
  2. a second implementation, a bar-by-bar loop over the raw 5-minute bars found by their timestamps, equals the main
     one on every session, leg, trigger and bar version (and the pyramid without its lock, on the slot grid)
  3. with the move off, the evaluation exit equals engine.bracket_exit on every call; the Combines started on every
     session give monthly_report.py's 664 of 1,786; the Topstep 5+5 run ends at results_topstep_k05/runs.json's
     $601,365.02; the plan reproduces results_plan_orb/runs_slip0.csv start by start, every column
"""
import csv
import functools
import json
import os
import sys
from multiprocessing import get_context

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import account as A  # noqa: E402
import engine as E  # noqa: E402
import r7_accounts as X  # noqa: E402
import research4 as R4  # noqa: E402
import topstep_sim as T  # noqa: E402
from account import COMM_RT, is_half  # noqa: E402
from engine import PV, TK  # noqa: E402

A.funded_on = functools.lru_cache(maxsize=None)(E.funded_on)
A.pyramid = functools.lru_cache(maxsize=None)(E.pyramid)
A.ib_breakout = functools.lru_cache(maxsize=None)(E.ib_breakout)

RES = os.path.join(HERE, "results_mnq_dec2")
TRIG = (0.5, 1.0, 1.5, 2.0, 3.0)
INF = float("inf")
SPLIT = "2022-12-01"
EK, FK = T.ek(50), T.fk(50, "standard")
LUCID_EK = dict(R4.E_KW, size=50)                 # Lucid 50K evaluation, 40% rule (plan_search.CFG["L50f"])
ORB = X.BOOK + ("F1",)
PLAN_VARIANT = "Lucid 50K 40% + ORB on Auto"
VERSIONS = ["as built"] + [f"BE {t:g}R {m}" for t in TRIG for m in ("next", "same")] + ["pyr no lock"]
G = {}


EXTRA = [f"evals only BE {t:g}R {m}" for t in (0.5, 1.0) for m in ("next", "same")]   # follow-up, reported only


def vspec(v):
    """(trigger, same-bar, pyramid lock) of a version ("evals only ...": the move in evaluation trades alone)."""
    if v == "as built":
        return INF, False, True
    if v == "pyr no lock":
        return INF, False, False
    t, m = v.split()[-2:]
    return float(t[:-1]), m == "same", True


# ------------------------------------------------------------------------------------------------ main implementation
def _first(mask, start=0):
    k = np.flatnonzero(mask[start:])
    return start + int(k[0]) if len(k) else len(mask)


def manage(o, h, l, c, side, E0, sd, td, trig, same, slip):
    """One position over the bars after its entry (arrays without gaps). Returns (exit price, why, bar index).
    Original stop first, then the target (1 tick through), then the trigger; with trig = INF this is
    engine.bracket_exit (checked)."""
    n = len(o)
    if n == 0:
        return E0, "none", -1
    s = side
    adv, fav = (l, h) if s == 1 else (h, l)
    stop0 = E0 - s * sd
    js = _first(s * (adv - stop0) <= 0)
    jt = _first(s * (fav - (E0 + s * (td + TK))) >= 0) if np.isfinite(td) else n
    arm = np.isfinite(trig) and trig * sd < td
    jg = _first(s * (fav - (E0 + s * trig * sd)) >= 0) if arm else n

    def fill(j, lvl):
        return (o[j] if s * (o[j] - lvl) <= 0 else lvl) - s * slip

    if js < n and js <= jt and js <= jg:
        return fill(js, stop0), "stop", js
    if jt < n and jt <= jg:
        return E0 + s * td, "target", jt
    if jg >= n:
        return c[-1] - s * slip, "time", n - 1
    if same and s * (adv[jg] - E0) <= 0:              # the trigger bar traded back to the entry
        return E0 - s * slip, "be", jg
    jb = _first(s * (adv - E0) <= 0, jg + 1)
    if jb < n and jb <= jt:
        return fill(jb, E0), "be", jb
    if jt < n:
        return E0 + s * td, "target", jt
    return c[-1] - s * slip, "time", n - 1


def slot_of(t):
    return int(((t % 1440) - 1080) % 1440) // 5


def leg_on(S, d, side, trig, same, slip):
    r = S.S[d]
    w = r["on"]["w"]
    E0 = r["on"]["E"] + side * slip
    px, why, _ = manage(w.o, w.h, w.l, w.c, side, E0, 0.5 * r["adr"], INF, trig, same, slip)
    return (px - E0) * side * PV - COMM_RT, why


def leg_f1(D, i, trig, same, slip):
    O, H, L, C, a = D.O, D.H, D.L, D.C, D.adr[i]
    if not (np.isfinite(O[i, 186]) and np.isfinite(C[i, 186])):
        return None
    mv = C[i, 186] - O[i, 186]
    if mv == 0 or abs(mv) < 0.05 * a:
        return None
    s = 1 if mv > 0 else -1
    E0 = C[i, 186] + s * slip
    js = np.array([j for j in range(187, 264) if not np.isnan(O[i, j])])
    if len(js) == 0:
        return None
    px, why, k = manage(O[i, js], H[i, js], L[i, js], C[i, js], s, E0, 0.10 * a, 1.0 * a, trig, same, slip)
    xk = js[k] + 0.5 if why in ("stop", "be", "target") else 263.9
    return (186.95, "F1", s, 0.10 * a * PV, (px - E0) * s * PV - COMM_RT, xk), why


def leg_ib(S, d, only_side, trig, same, slip):
    """engine.ib_breakout's entry, with the move after the fill bar. (leg tuple, why) | None | 'skip'."""
    r = S.S[d]
    if "ib" not in r:
        return None
    o, h, l, c, t = r["rng"]
    ib, a = r["ib"], r["adr"]
    buy, sell = ib["H"] + TK, ib["L"] - TK
    for j in range(ib["arm"] + 1, ib["end"] + 1):
        hu = h[j] >= buy and only_side >= 0
        hd = l[j] <= sell and only_side <= 0
        if hu and hd:
            return "skip"
        if hu or hd:
            s = 1 if hu else -1
            E0 = (max(buy, o[j]) if hu else min(sell, o[j])) + s * slip
            key = slot_of(t[j]) + 0.5
            if (s == 1 and E0 - l[j] >= 0.25 * a) or (s == -1 and h[j] - E0 >= 0.25 * a):
                return (key, "ib", s, 0.25 * a * PV, -0.25 * a * PV - COMM_RT - slip * PV, key), "stop-fillbar"
            e = ib["eod"]
            px, why, k = manage(o[j + 1:e + 1], h[j + 1:e + 1], l[j + 1:e + 1], c[j + 1:e + 1], s, E0, 0.25 * a, 0.5 * a,
                                trig, same, slip)
            xk = slot_of(t[j + 1 + k]) + 0.5 if why in ("stop", "be", "target") else 263.9
            return (key, "ib", s, 0.25 * a * PV, (px - E0) * s * PV - COMM_RT, xk), why
    return None


def leg_pyr(S, d, side, slip, lock=True):
    """engine.pyramid (fix_gap, one add), with its break-even lock at the add optional. Returns $ for 1 + 1 MNQ."""
    r = S.S[d]
    a = r["adr"]
    w = r["od"]["w"]
    E1 = r["od"]["E"] + side * slip
    stp, best, ents = E1 - side * 0.35 * a, E1, [E1]

    def pnl(px):
        return sum((px - e) * side for e in ents) * PV - len(ents) * COMM_RT

    for j in range(len(w.o)):
        if (side == 1 and w.l[j] <= stp) or (side == -1 and w.h[j] >= stp):
            op = w.o[j]
            return pnl((op if (side == 1 and op <= stp) or (side == -1 and op >= stp) else stp) - side * slip)
        fav = w.h[j] if side == 1 else w.l[j]
        if (fav - best) * side > 0:
            best = fav
        if len(ents) == 1 and (best - E1) * side >= 0.15 * a:
            lvl = E1 + side * 0.15 * a
            gap = (side == 1 and w.o[j] > lvl) or (side == -1 and w.o[j] < lvl)
            ents.append((w.o[j] if gap else lvl) + side * slip)
            if lock and (E1 - stp) * side > 0:
                stp = E1
        ts = best - side * 0.25 * a
        if (ts - stp) * side > 0:
            stp = ts
    return pnl(w.xc - side * slip)


def pyr_exit_key(D, i, s, lock=True):
    """r7_accounts._pyr_exit_key with the lock optional (slot grid)."""
    O, H, L, C, a = D.O, D.H, D.L, D.C, D.adr[i]
    E1 = C[i, 186]
    stp, best, n_ent = E1 - s * 0.35 * a, E1, 1
    for j in range(187, 264):
        if np.isnan(O[i, j]):
            continue
        if (s == 1 and L[i, j] <= stp) or (s == -1 and H[i, j] >= stp):
            return j + 0.5
        fav = H[i, j] if s == 1 else L[i, j]
        if (fav - best) * s > 0:
            best = fav
        if n_ent == 1 and (best - E1) * s >= 0.15 * a:
            n_ent = 2
            if lock and (E1 - stp) * s > 0:
                stp = E1
        ts = best - s * 0.25 * a
        if (ts - stp) * s > 0:
            stp = ts
    return 263.9


def build_legs(D, version, slip=0.0):
    """{session day: leg record} in r7_accounts.precompute's format, for a version (and slippage in points)."""
    trig, same, lock = vspec(version)
    S = D.S
    out = {}
    for i, d in enumerate(D.days):
        d = int(d)
        base = X.G["legs"].get(d)
        if base is None:
            continue
        rec = dict(base)
        out[d] = rec
        if np.isnan(D.adr[i]):
            continue
        rec["on"] = {sd: leg_on(S, d, sd, trig, same, slip)[0] for sd in (1, -1) if "on" in S.S[d]}
        sd = int(D.od_side[i])
        if base["pyr"] is not None:
            if lock and slip == 0.0:
                rec["pyr"] = base["pyr"]
            else:
                rec["pyr"] = (186.9, "pyr", sd, 0.35 * D.adr[i] * PV, leg_pyr(S, d, sd, slip, lock), pyr_exit_key(D, i, sd, lock))
        res = leg_ib(S, d, sd, trig, same, slip)
        rec["ib"] = res[0] if isinstance(res, tuple) else None
        f1 = leg_f1(D, i, trig, same, slip)
        rec["F1"] = [f1[0]] if f1 is not None else []
    return out


def make_bx(trig, same, check=False):
    """account.bracket_exit with the move (the evaluations' one trade a day). check: assert it equals the engine's."""
    def bx(w, side, E0, sd, td, slip=0.0):
        px, why, _ = manage(w.o, w.h, w.l, w.c, side, E0, sd, td, trig, same, slip)
        if check:
            p0, w0 = E.bracket_exit(w, side, E0, sd, td, slip)
            assert abs(p0 - px) < 1e-9 and w0 == why, (p0, w0, px, why)
            G["bx_checked"] = G.get("bx_checked", 0) + 1
        return px, why
    return bx


# ------------------------------------------------------------------------------------------------ second implementation
def ref_walk(bars, side, E0, R, tgt, trig, same, slip):
    """Bar-by-bar loop (separately written): bars = [(o, h, l, c), ...]. Returns the exit price."""
    sl = E0 - side * R
    armed = trig < INF and trig * R < tgt
    on = False
    for o, h, l, c in bars:
        adverse, favour = (l, h) if side == 1 else (h, l)
        if side * (adverse - sl) <= 0:
            return (o if side * (o - sl) <= 0 else sl) - side * slip
        if tgt < INF and side * (favour - (E0 + side * (tgt + 0.25))) >= 0:
            return E0 + side * tgt
        if armed and not on and side * (favour - (E0 + side * trig * R)) >= 0:
            on, sl = True, E0
            if same and side * (adverse - E0) <= 0:
                return E0 - side * slip
    return bars[-1][3] - side * slip if bars else E0


def ref_session(D, i):
    cache = G.setdefault("ref_cache", {})
    if i not in cache:
        t, o, h, l, c = D.raw
        r = D.S.S[int(D.days[i])]
        i0, i1 = r["i0"], r["i1"]
        sm = ((t[i0:i1] % 1440) - 1080) % 1440        # bar open, minutes after 18:00
        cache[i] = (sm, [tuple(float(x) for x in b) for b in zip(o[i0:i1], h[i0:i1], l[i0:i1], c[i0:i1])])
    return cache[i]


def ref_first_close(sm, m):
    k = np.flatnonzero(sm + 5 >= m)
    return int(k[0]) if len(k) else None


def ref_on(D, i, side, trig, same, slip):
    sm, bars = ref_session(D, i)
    e = ref_first_close(sm, 10)
    if e is None or sm[e] >= 930:
        return None
    x = ref_first_close(sm, 930)
    x = len(bars) - 1 if x is None else x
    E0 = bars[e][3] + side * slip
    return (ref_walk(bars[e + 1:x + 1], side, E0, 0.5 * D.adr[i], INF, trig, same, slip) - E0) * side * PV - COMM_RT


def ref_f1(D, i, trig, same, slip):
    sm, bars = ref_session(D, i)
    e = np.flatnonzero(sm == 930)
    if len(e) == 0:
        return None
    e = int(e[0])
    a = D.adr[i]
    mv = bars[e][3] - bars[e][0]
    if mv == 0 or abs(mv) < 0.05 * a:
        return None
    side = 1 if mv > 0 else -1
    E0 = bars[e][3] + side * slip
    mg = [b for b, m in zip(bars, sm) if 935 <= m <= 1315]
    return (ref_walk(mg, side, E0, 0.10 * a, 1.0 * a, trig, same, slip) - E0) * side * PV - COMM_RT


def ref_ib(D, i, only, trig, same, slip):
    sm, bars = ref_session(D, i)
    a = D.adr[i]
    rng = [b for b, m in zip(bars, sm) if 930 <= m < 990]
    arm, end, eod = ref_first_close(sm, 990), ref_first_close(sm, 1140), ref_first_close(sm, 1320)
    if not rng or arm is None:
        return None
    eod = len(bars) - 1 if eod is None else eod
    end = eod if end is None else end
    buy, sell = max(b[1] for b in rng) + 0.25, min(b[2] for b in rng) - 0.25
    for q in range(arm + 1, end + 1):
        o, h, l, c = bars[q]
        up, dn = h >= buy and only >= 0, l <= sell and only <= 0
        if up and dn:
            return "skip"
        if not (up or dn):
            continue
        side = 1 if up else -1
        E0 = (max(buy, o) if up else min(sell, o)) + side * slip
        if side * (E0 - (l if side == 1 else h)) >= 0.25 * a:
            return -0.25 * a * PV - COMM_RT - slip * PV
        return (ref_walk(bars[q + 1:eod + 1], side, E0, 0.25 * a, 0.5 * a, trig, same, slip) - E0) * side * PV - COMM_RT
    return None


# ------------------------------------------------------------------------------------------------ measures
def live_mask(D):
    k0 = T.first_tradable(D.S)
    return D.days >= int(D.S.days[k0]), k0


def trades_of(D, legs, live):
    """Per leg: list of (session index, $ at 1 MNQ) of the trades the accounts take (overnight on its score side;
    pyramid, IB and ORB not on half days)."""
    out = {"on": [], "pyr": [], "ib": [], "F1": []}
    for i in np.flatnonzero(live):
        d = int(D.days[i])
        lg = legs.get(d)
        if lg is None or np.isnan(D.adr[i]):
            continue
        sd = int(D.on_side[i])
        if sd != 0 and sd in lg["on"]:
            out["on"].append((i, lg["on"][sd]))
        if is_half(d):
            continue
        if lg["pyr"] is not None:
            out["pyr"].append((i, lg["pyr"][4]))
        if lg["ib"] is not None:
            out["ib"].append((i, lg["ib"][4]))
        if lg["F1"]:
            out["F1"].append((i, lg["F1"][0][4]))
    return out


def legs_table(D, live, built, built1):
    """legs.csv and legs_years.csv rows."""
    B = D.iso < SPLIT
    rows, yrows = [], []
    base = trades_of(D, built["as built"], live)
    years = sorted({int(D.iso[i][:4]) for i in np.flatnonzero(live)})
    for v in VERSIONS:
        tr = trades_of(D, built[v], live)
        tr1 = trades_of(D, built1[v], live)
        tot = {"A": 0.0, "B": 0.0}
        for leg in ("on", "pyr", "ib", "F1", "on+ib+F1"):
            parts = ("on", "ib", "F1") if leg == "on+ib+F1" else (leg,)
            x = [p for q in parts for p in tr[q]]
            b = [p for q in parts for p in base[q]]
            x1 = [p for q in parts for p in tr1[q]]
            assert [i for i, _ in x] == [i for i, _ in b]
            pa = np.array([p for _, p in x])
            pb = np.array([p for _, p in b])
            ia = np.array([i for i, _ in x], dtype=int)
            inA = B[ia] if len(ia) else np.zeros(0, bool)
            ch = np.abs(pa - pb) > 1e-9
            cut = ch & (pb > 0)
            saved = ch & (pb <= 0)
            row = dict(version=v, leg=leg, trades=len(pa), winners=int((pa > 0).sum()),
                       net_A=round(float(pa[inA].sum()), 2), net_B=round(float(pa[~inA].sum()), 2), net_all=round(float(pa.sum()), 2),
                       change_A=round(float((pa - pb)[inA].sum()), 2), change_B=round(float((pa - pb)[~inA].sum()), 2),
                       changed=int(ch.sum()), winners_cut=int(cut.sum()), winners_cut_was=round(float(pb[cut].sum()), 2),
                       winners_cut_now=round(float(pa[cut].sum()), 2), losers_saved=int(saved.sum()),
                       losers_saved_was=round(float(pb[saved].sum()), 2), losers_saved_now=round(float(pa[saved].sum()), 2),
                       net_all_1tick=round(float(sum(p for _, p in x1)), 2))
            rows.append(row)
            yr = {str(y): round(float(sum(p for i, p in x if int(D.iso[i][:4]) == y)), 2) for y in years}
            yrows.append(dict(version=v, leg=leg, **yr))
    return rows, yrows


def evals_job(a):
    acct, v = a
    trig, same, _ = vspec(v)
    G["bx_checked"] = 0
    A.bracket_exit = make_bx(trig, same, check=(v == "as built"))
    S, k0 = G["D"].S, G["k0"]
    ek = dict({"Topstep 50K Combine": EK, "Lucid 50K evaluation (40%)": LUCID_EK, "Topstep 150K Combine": T.ek(150)}[acct])
    st = {"A": [0, 0], "B": [0, 0]}
    for k in range(k0, len(S.days)):
        r = A.run_eval(S, k, **ek)
        if r["result"] == "open":
            continue
        h = "A" if str(np.datetime64(int(S.days[k]), "D")) < SPLIT else "B"
        st[h][0] += 1
        st[h][1] += r["result"] == "pass"
    return a, st, G.get("bx_checked", 0)


SPEED_ACCTS = {"Topstep 50K Combine": EK, "Topstep 150K Combine": T.ek(150), "Lucid 50K evaluation (40%)": LUCID_EK,
               "Lucid 150K evaluation (40%)": dict(R4.E_KW, size=150)}
SPEED_VERSIONS = ["as built", "BE 0.5R next", "BE 0.5R same", "BE 1R next", "BE 1R same"]


def eval_speed_job(a):
    """Follow-up: an evaluation started on every session, traded alone: (passed, sessions it lasted) each."""
    acct, v = a
    trig, same, _ = vspec(v)
    A.bracket_exit = make_bx(trig, same)
    S, k0 = G["D"].S, G["k0"]
    out = []
    for k in range(k0, len(S.days)):
        r = A.run_eval(S, k, **dict(SPEED_ACCTS[acct]))
        if r["result"] != "open":
            out.append((r["result"] == "pass", r["days"]))
    return a, out


def accounts_job(v):
    trig, same, _ = vspec(v)
    D, k0 = G["D"], G["k0"]
    X.G["legs"] = G["built"][v]
    A.bracket_exit = make_bx(trig, same, check=(v == "as built"))
    import monthly_report as MR
    live = G["live"]
    B = D.iso < SPLIT
    out = {}
    for name, legs in (("book", X.BOOK), ("book+ORB", ORB)):
        p, _, _ = MR.book_loop(D, legs, 6)
        p = p * live
        out[name] = (float(p[B].sum()), float(p[~B].sum()))
    R4.FundedAccount, R4.EvalAccount = X.Funded7, X.Eval7
    ev = R4.sim_pool(D.S, 5, 10, k0, len(D.S.days), dict(EK), dict(FK, r7legs=X.BOOK))
    cash = T.cash_flows(D.S, k0, ev, "noact", 50)
    out["topstep 5+5"] = float(cash.sum())
    out["payouts"] = sum(1 for e in ev if e[1] == "payout")
    return v, out


def plan_init(fd):
    import plan_orb as PO
    F8 = PO.F8
    F8.PS._init("fut", fd)
    F8.FundedAccount = PO.FA
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    PO.G["slip"] = 0.0
    PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in PO.FUNDED}
    PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in PO.FUNDED}
    S = F8.PS._S["S"]
    return PO, F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)


def plan_job(a):
    v, k = a
    PO = G["PO"]
    trig, same, _ = vspec(v)
    X.G["legs"] = G["built"][v if v in G["built"] else "as built"]   # "evals only": the funded legs as built
    A.bracket_exit = make_bx(trig, same, check=(v == "as built" and k == G["plan_ks"][0]))
    PO.set_variant(PLAN_VARIANT)
    row = PO.F8.run_hooked(("his order", k))
    row["variant"] = v
    return row


def plan_summary(rows, versions=None):
    out = []
    for v in versions or VERSIONS:
        R = [r for r in rows if r["variant"] == v]
        if not R:
            continue
        g = lambda c, RR=R: np.array([float(r[c]) for r in RR if r[c] != ""])  # noqa: E731
        Rh = [r for r in R if r["start"] >= "2022-12-01"]
        gh = lambda c: np.array([float(r[c]) for r in Rh])  # noqa: E731
        y = {i: g(f"made_{12 * i}") - (g(f"made_{12 * (i - 1)}") if i > 1 else 0) for i in (1, 2, 3)}
        out.append({
            "version": v, "starts": len(R),
            "3y after tax median": round(float(np.median(g("made_36")))),
            "3y after tax p10": round(float(np.percentile(g("made_36"), 10))),
            "3y after tax p90": round(float(np.percentile(g("made_36"), 90))),
            "y1 median": round(float(np.median(y[1]))), "y2 median": round(float(np.median(y[2]))),
            "y3 median": round(float(np.median(y[3]))),
            "broke pct": round(100 * float(np.mean([r["broke_restarts"] > 0 for r in R])), 1),
            "held-out starts": len(Rh),
            "held-out 3y after tax median": round(float(np.median(gh("made_36")))),
            "held-out broke pct": round(100 * float(np.mean([r["broke_restarts"] > 0 for r in Rh])), 1),
            "first payout month median": round(float(np.median(g("first_payout_month"))), 1),
        })
    return out


def write(path, rows):
    cols = list(rows[0])
    for r in rows:
        cols += [c for c in r if c not in cols]
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


# ------------------------------------------------------------------------------------------------ checks and main
def check_legs(D, built, live):
    """1. move off = published legs; 2. the second implementation = the main one."""
    S, LG = D.S, X.G["legs"]
    n_on = n_ib = n_f1 = n_pyr = 0
    for i, d in enumerate(D.days):
        d = int(d)
        lg = LG.get(d)
        if lg is None or np.isnan(D.adr[i]):
            continue
        mine = built["as built"][d]
        for sd, p in lg["on"].items():
            assert abs(mine["on"][sd] - p) < 1e-9, (d, sd)
            n_on += 1
        assert (mine["ib"] is None) == (lg["ib"] is None), d
        if lg["ib"] is not None:
            assert mine["ib"][0] == lg["ib"][0] and mine["ib"][2] == lg["ib"][2] and abs(mine["ib"][4] - lg["ib"][4]) < 1e-9 \
                and mine["ib"][5] == lg["ib"][5], (d, mine["ib"], lg["ib"])
            n_ib += 1
        assert len(mine["F1"]) == len(lg["F1"]), d
        if lg["F1"]:
            a, b = mine["F1"][0], lg["F1"][0]
            assert a[2] == b[2] and abs(a[4] - b[4]) < 1e-9 and a[5] == b[5], (d, a, b)
            n_f1 += 1
        if lg["pyr"] is not None:
            sd = lg["pyr"][2]
            assert abs(leg_pyr(S, d, sd, 0.0, True) - lg["pyr"][4]) < 1e-9 and pyr_exit_key(D, i, sd, True) == lg["pyr"][5], d
            n_pyr += 1
    print(f"check 1: with the move off the legs equal the published ones on every session: overnight {n_on} "
          f"(both sides), IB {n_ib}, ORB {n_f1}, pyramid {n_pyr}", flush=True)
    n = 0
    for v in VERSIONS:
        trig, same, lock = vspec(v)
        for i, d in enumerate(D.days):
            d = int(d)
            mine = built[v].get(d)
            if mine is None or np.isnan(D.adr[i]):
                continue
            for sd in mine["on"]:
                r = ref_on(D, i, sd, trig, same, 0.0)
                assert r is not None and abs(r - mine["on"][sd]) < 1e-6, (v, d, sd, r, mine["on"][sd])
                n += 1
            r = ref_f1(D, i, trig, same, 0.0)
            assert (r is None) == (not mine["F1"]) and (r is None or abs(r - mine["F1"][0][4]) < 1e-6), (v, d, r, mine["F1"])
            n += r is not None
            if "ib" in S.S[d]:
                r = ref_ib(D, i, int(D.od_side[i]), trig, same, 0.0)
                if mine["ib"] is None:
                    assert r is None or r == "skip", (v, d, r)
                else:
                    assert r is not None and r != "skip" and abs(r - mine["ib"][4]) < 1e-6, (v, d, r, mine["ib"])
                    n += 1
            if not lock and mine["pyr"] is not None:
                n += 1   # the pyramid without its lock: engine-copy (leg_pyr) against the slot-grid loop below
                assert abs(ref_pyr(D, i, mine["pyr"][2]) - mine["pyr"][4]) < 1e-6, (d,)
    print(f"check 2: the bar-by-bar second implementation equals the main one on {n} trades (every leg, trigger and "
          f"bar version)", flush=True)


def ref_pyr(D, i, s):
    """The pyramid without its lock on the slot grid (second implementation)."""
    O, H, L, C, a = D.O, D.H, D.L, D.C, D.adr[i]
    E1 = C[i, 186]
    stp, best, ents = E1 - s * 0.35 * a, E1, [E1]
    last = None
    for j in range(187, 264):
        if np.isnan(O[i, j]):
            continue
        last = j
        adverse = L[i, j] if s == 1 else H[i, j]
        if s * (adverse - stp) <= 0:
            px = O[i, j] if s * (O[i, j] - stp) <= 0 else stp
            return sum((px - e) * s for e in ents) * PV - len(ents) * COMM_RT
        best = max(best, H[i, j]) if s == 1 else min(best, L[i, j])
        if len(ents) == 1 and (best - E1) * s >= 0.15 * a:
            lvl = E1 + s * 0.15 * a
            ents.append(O[i, j] if s * (O[i, j] - lvl) > 0 else lvl)
        if (best - s * 0.25 * a - stp) * s > 0:
            stp = best - s * 0.25 * a
    px = C[i, last]
    return sum((px - e) * s for e in ents) * PV - len(ents) * COMM_RT


def main(fd, out, what="all"):
    assert E.OD_K == 0.05 and COMM_RT == 1.0, "run with ONR_OD_K=0.05 (and $1.00 commission)"
    os.makedirs(out, exist_ok=True)
    D, _ = X.init(fd, 0.0)
    live, k0 = live_mask(D)
    G["D"], G["k0"], G["live"] = D, k0, live
    print(f"sessions {D.iso[live][0]} - {D.iso[live][-1]}; half A before {SPLIT}", flush=True)
    built, built1 = {}, {}
    for v in VERSIONS:
        built[v] = build_legs(D, v)
        built1[v] = build_legs(D, v, slip=0.25)
    G["built"] = built
    check_legs(D, built, live)
    if what in ("legs", "all"):
        rows, yrows = legs_table(D, live, built, built1)
        write(os.path.join(out, "legs.csv"), rows)
        write(os.path.join(out, "legs_years.csv"), yrows)
        for r in rows:
            if r["leg"] in ("on+ib+F1", "pyr") or r["version"] in ("as built",):
                print({k: r[k] for k in ("version", "leg", "trades", "winners", "net_A", "net_B", "net_all", "change_A",
                                          "change_B", "changed", "winners_cut", "losers_saved", "net_all_1tick")}, flush=True)
    if what in ("evals", "all", "evals150"):
        accts = ("Topstep 150K Combine",) if what == "evals150" else ("Topstep 50K Combine", "Lucid 50K evaluation (40%)")
        jobs = [(a, v) for a in accts for v in VERSIONS if v != "pyr no lock"]
        with get_context("fork").Pool(4) as p:
            res = p.map(evals_job, jobs)
        rows = []
        for (a, v), st, nchk in res:
            if v == "as built":
                assert nchk > 0
                print(f"check 3: {a}: the move-off exit equals engine.bracket_exit on {nchk} trades", flush=True)
            if v == "as built" and a == "Topstep 50K Combine":
                assert st["A"][0] + st["B"][0] == 1786 and st["A"][1] + st["B"][1] == 664, st
                print("check 3: Topstep 50K Combines from every session: 664 of 1,786 passed = monthly_report.py", flush=True)
            rows.append(dict(account=a, version=v, started_A=st["A"][0], passed_A=st["A"][1],
                             pass_pct_A=round(100 * st["A"][1] / st["A"][0], 1), started_B=st["B"][0], passed_B=st["B"][1],
                             pass_pct_B=round(100 * st["B"][1] / st["B"][0], 1),
                             pass_pct_all=round(100 * (st["A"][1] + st["B"][1]) / (st["A"][0] + st["B"][0]), 1)))
            print(rows[-1], flush=True)
        # follow-up (not pre-registered): the Topstep 150K Combine, where the plan buys most of its evaluations
        write(os.path.join(out, "evals_topstep150k.csv" if what == "evals150" else "evals.csv"), rows)
    if what == "eval_speed":
        # follow-up: how long an evaluation lasts with the move, and so how many pass per evaluation slot
        with get_context("fork").Pool(4) as p:
            res = p.map(eval_speed_job, [(a, v) for a in SPEED_ACCTS for v in SPEED_VERSIONS])
        rows = []
        for (a, v), o in res:
            ps, dy = np.array([x[0] for x in o]), np.array([x[1] for x in o])
            if v == "as built" and a == "Topstep 50K Combine":
                assert len(o) == 1786 and ps.sum() == 664, (len(o), ps.sum())
            rows.append(dict(account=a, version=v, evals=len(o), passed=int(ps.sum()), pass_pct=round(100 * float(ps.mean()), 1),
                             median_sessions_to_pass=float(np.median(dy[ps])), mean_sessions_per_eval=round(float(dy.mean()), 2),
                             passes_per_100_slot_sessions=round(100 * float(ps.sum()) / float(dy.sum()), 2)))
            print(rows[-1], flush=True)
        write(os.path.join(out, "eval_speed.csv"), rows)
    if what in ("accounts", "all"):
        with get_context("fork").Pool(4) as p:
            res = p.map(accounts_job, VERSIONS)
        rows = []
        for v, o in res:
            if v == "as built":
                ref = json.load(open(os.path.join(RES, "results_topstep_k05", "runs.json")))["fut|all|0|50|standard"]["noact"]["total"]
                assert abs(o["topstep 5+5"] - ref) < 0.01, (o["topstep 5+5"], ref)
                print(f"check 3: the Topstep 5+5 run with the move off ends at ${o['topstep 5+5']:,.2f} = runs.json", flush=True)
            rows.append(dict(version=v, book_A=round(o["book"][0]), book_B=round(o["book"][1]), book_all=round(sum(o["book"])),
                             book_orb_A=round(o["book+ORB"][0]), book_orb_B=round(o["book+ORB"][1]),
                             book_orb_all=round(sum(o["book+ORB"])), topstep_5_5=round(o["topstep 5+5"]), payouts=o["payouts"]))
            print(rows[-1], flush=True)
        write(os.path.join(out, "accounts.csv"), rows)
    if what in ("plan", "all"):
        PO, ks = plan_init(fd)
        G["PO"], G["plan_ks"] = PO, ks
        jobs = [(v, k) for v in VERSIONS for k in ks]
        rows = []
        with get_context("fork").Pool(4) as p:
            for r in p.imap_unordered(plan_job, jobs, chunksize=4):
                rows.append(r)
                if len(rows) % 205 == 0:
                    print(f"plan: {len(rows)} of {len(jobs)} runs", flush=True)
        rows.sort(key=lambda r: (VERSIONS.index(r["variant"]), r["start"]))   # a fixed order whatever the workers' timing
        ref = [r for r in csv.DictReader(open(os.path.join(RES, "results_plan_orb", "runs_slip0.csv"))) if r["variant"] == PLAN_VARIANT]
        mine = sorted([r for r in rows if r["variant"] == "as built"], key=lambda r: r["start"])
        assert len(ref) == len(mine) == 205
        bad = 0
        for a, b in zip(mine, sorted(ref, key=lambda r: r["start"])):
            for c, vb in b.items():
                if c == "variant":
                    continue
                va = a.get(c, "")
                if not ((str(va) == vb) or (vb != "" and va != "" and abs(float(va) - float(vb)) < 1e-6)):
                    bad += 1
        assert bad == 0, f"{bad} plan cells differ"
        print("check 3: the plan with the move off equals results_plan_orb/runs_slip0.csv in all 205 starts, every column",
              flush=True)
        write(os.path.join(out, "plan_runs.csv"), rows)
        summ = plan_summary(rows)
        write(os.path.join(out, "plan_summary.csv"), summ)
        for r in summ:
            print(r, flush=True)
    if what == "plan_extra":
        # follow-up (not pre-registered, decides nothing): the move in the evaluations' trades alone, funded legs as built
        PO, ks = plan_init(fd)
        G["PO"], G["plan_ks"] = PO, ks
        with get_context("fork").Pool(4) as p:
            rows = p.map(plan_job, [(v, k) for v in EXTRA for k in ks], chunksize=4)
        write(os.path.join(out, "plan_extra_runs.csv"), rows)
        summ = plan_summary(rows, EXTRA)
        write(os.path.join(out, "plan_extra_summary.csv"), summ)
        for r in summ:
            print(r, flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "all")
