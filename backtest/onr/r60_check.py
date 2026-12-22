#!/usr/bin/env python3
"""Round 60's independent check of the plan: r60_sim.py (written again from the bars) against the published code
(engine.py, account.py, r7_accounts.py, plan_orb.py, friend_ladder8.py, startbig.py), on the same data.

usage: ONR_OD_K=0.05 python3 -I r60_check.py DATA_DIR OUT_DIR [START_STEP]     (START_STEP 1: all 205 starts; 5: every fifth)

1. every window: the bracket found by search equals the bracket walked bar by bar, 40 random brackets a window;
2. every session: the four one-contract legs equal engine.funded_on / pyramid / ib_breakout and round 7's ORB leg;
3. the whole business, start by start: the ladder, a $10,000 start at 50K, a $20,000 start at 150K and the ladder with
   Tradeify from month 12: money, pocket, payouts and evaluations at months 12 / 24 / 36, evaluations bought by type,
   restarts, broke, lowest cash, first payout and the month of every step.
"""
import os
import sys
import time
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r42_funded as R42  # noqa: E402
import r60_sim as M  # noqa: E402
import startbig as SB  # noqa: E402

F8, SLIP = SB.F8, R42.SLIP
WAYS = [("ladder", 25, 0.0, SB.BASE, "his order"), ("50K, $10,000", 50, 10000.0, SB.BASE, "his order"),
        ("150K, $20,000", 150, 20000.0, SB.ORB150, "his order"), ("ladder + Tradeify", 25, 0.0, SB.BASE, "his order, Tradeify year 2")]


def old(a):
    i, k = a
    name, size, cash, variant, scen = WAYS[i]
    SB.PO.set_variant(variant)
    SB.G.update(size=size, cash=cash)
    r = F8.run_big((scen, k))
    r.update(way=name, k=k)
    return r


def new(D, S, i, k, written=False):
    """written: Tradeify's 150K step as friend_ladder8.py's text has it (five 50Ks open first); its code also took it from
    the 25K stage on the same day when Topstep was at 150K already, which the comparison has to copy."""
    name, size, cash, variant, scen = WAYS[i]
    T, ix = M.table()
    LV, ST, FP = M.base_plan(ix)
    if not written:
        ST[5, 4] = -1
    P = M.base_prm()
    P[3], P[4] = cash, {25: 0, 50: 1, 150: 2}[size]
    if "Tradeify" in scen:
        FP[2, 0] = 11.95 * 30.44
    k1 = min(D.K, int(np.searchsorted(D.day, D.day[k] + 36 * 30.44)))
    sp, when = np.zeros(k1 - k), np.full(16, -1.0)
    rec = np.arange(D.K)
    row, tab, cnt = M.run_plan(D.tup(), T, rec, D.day, D.mon, k, k1, LV, ST, FP, P, D.slip, D.comm, M.MONTH_DAYS, sp, when)
    return row, tab, cnt[:, 0], cnt[:, 1], when, sp


def main(dd, out, step=1):
    assert E.OD_K == 0.05
    os.makedirs(out, exist_ok=True)
    L = [f"Round 60, step 0: the plan's code checked against a second version written from the bars ({os.path.basename(dd)})", ""]
    SB.PO.X.init(dd, SLIP)
    F8.PS._init("fut", dd)
    F8.FundedAccount = SB.PO.FA
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    SB.PO.G["slip"] = SLIP
    SB.PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    S, legs = SB.PO.X.G["D"].S, SB.PO.X.G["legs"]
    D = M.Data(dd, SLIP)
    # 1
    rng, n, bad = np.random.default_rng(60), 0, 0
    for k in range(D.K):
        for q in (0, 1):
            a, b = D.w[k, 2 * q], D.w[k, 2 * q + 1]
            if b <= a or np.isnan(D.adr[k]):
                continue
            for _ in range(40):
                s = 1 if rng.random() < .5 else -1
                sd, td = D.adr[k] * rng.uniform(.02, 1.2), D.adr[k] * rng.uniform(.02, 1.2)
                E0 = D.e[k, q] + s * SLIP
                x = M.bracket(D.o, D.c, D.cmin, D.cmax, a, b, s, E0, sd, td, SLIP)
                y = M._walk(D.o, D.h, D.l, D.c, a, b, s, E0, sd, td, SLIP)[0]
                n += 1
                bad += abs(x - y) > 1e-9
    L.append(f"1. brackets by search against bar by bar: {n:,} compared, {bad} differ")
    # 2
    cnt, worst = np.zeros(4, int), np.zeros(4)
    miss = 0
    for k, d in enumerate(D.day):
        d = int(d)
        if d not in legs or np.isnan(D.adr[k]):
            continue
        lg = legs[d]
        ref = [lg["on"].get(int(D.on[k])) if D.on[k] != 0 else None, lg["pyr"][4] if lg["pyr"] else None,
               lg["ib"][4] if lg["ib"] else None, lg["F1"][0][4] if lg["F1"] else None]
        for q in range(4):
            if (ref[q] is None) != (not D.has[k, q]):
                miss += 1
            elif ref[q] is not None:
                cnt[q] += 1
                worst[q] = max(worst[q], abs(ref[q] - D.leg[k, q]))
    L.append(f"2. one-contract legs against engine.py / round 7: overnight {cnt[0]}, drive {cnt[1]}, IB {cnt[2]}, ORB {cnt[3]} sessions; "
             f"largest difference ${worst.max():.9f}; present in one version only: {miss}")
    # 3
    ks = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)[::step]
    t0 = time.time()
    with get_context("fork").Pool(4) as p:
        O = p.map(old, [(i, k) for i in range(len(WAYS)) for k in ks], chunksize=2)
    t1 = time.time()
    new(D, S, 0, ks[0])
    t2 = time.time()
    N = {(i, k): new(D, S, i, k) for i in range(len(WAYS)) for k in ks}
    t3 = time.time()
    mo = lambda x: "" if x < 0 else round(float(x / 30.44), 1)  # noqa: E731
    cells = bad = 0
    tot = {}
    for j, r in enumerate(O):
        i, k = j // len(ks), r["k"]
        row, tab, nb, usd, when, sp = N[(i, k)]
        chk = []
        for m in (12, 18, 24, 36):
            t = tab[m - 1]
            chk += [(f"made_{m}", t[0], 1.0), (f"own_{m}", t[1], .02), (f"gross_{m}", t[2], 1.0), (f"evals_{m}", t[3], 1.0),
                    (f"pre_tax_{m}", t[0] + t[4], 1.0)]
        chk += [("restarts", row[5], 0), ("broke_restarts", row[6], 0), ("low_cash", row[7], .02), ("own_money", row[1], .02)]
        chk += [(f"n_{c}", nb[M.IDX[c]], 0) for c in M.NAMES] + [(f"usd_{c}", usd[M.IDX[c]], 1.0) for c in M.NAMES]
        chk += [(f"month_{w}", mo(when[q]), 0) for q, w in enumerate(M.WHEN[:13]) if w]
        chk += [("max_accounts_open", row[10], 0), ("max_funded", row[11], 0)]
        chk += [("first_payout_month", mo(row[8]), 0)]
        for c, v, tol in chk:
            a = r[c]
            same = (a == v) if (a == "" or v == "") else abs(float(a) - float(v)) <= tol + 1e-9
            cells += 1
            if not same:
                bad += 1
                if bad <= 25:
                    print("DIFF", WAYS[i][0], r["start"], c, a, v, flush=True)
        tot.setdefault(i, []).append((float(r["made_36"]) - float(r["own_36"]), tab[35, 0] - tab[35, 1], r["broke_restarts"] > 0, row[6] > 0))
    L.append(f"3. the business, {len(WAYS)} ways x {len(ks)} starts x 36 months: {cells:,} figures compared, {bad} differ "
             f"(old code {t1 - t0:.0f} s on 4 processes, new {t3 - t2:.1f} s on one)")
    for i, w in enumerate(WAYS):
        x = np.array(tot[i], float)
        L.append(f"   {w[0]}: typical 3 years old ${np.median(x[:, 0]):,.0f}, new ${np.median(x[:, 1]):,.0f}; broke old "
                 f"{100 * x[:, 2].mean():.1f}%, new {100 * x[:, 3].mean():.1f}%")
    w = [new(D, S, 3, k, written=True) for k in ks]
    L.append(f"   Tradeify's 150K step as its rule is written (five 50Ks open first; the old code skipped that when Topstep was at "
             f"150K already): typical 3 years ${np.median([x[1][35, 0] - x[1][35, 1] for x in w]):,.0f}. Not part of the user's plan.")
    txt = "\n".join(L) + "\n"
    open(os.path.join(out, "check.txt"), "w").write(txt)
    print(txt, flush=True)
    assert bad == 0 and miss == 0


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 1)
