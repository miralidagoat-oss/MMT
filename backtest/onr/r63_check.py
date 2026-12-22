#!/usr/bin/env python3
"""Round 63, checked a second time: r60_sim.run_plan with the repaired own-money limit, slower and faster paces, fewer accounts open and
"payouts first", against the plain Python business of r62_check.py, on a sample of histories of every plan of PREREG_R63.md. The flaw itself
(nothing bought once the limit is reached) is compared too, on the plan as now.

usage: ONR_OD_K=0.05 python3 -I r63_check.py DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES A PLAN]
       ONR_OD_K=0.05 python3 -I r63_check.py ten DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES A CASE]   (the ten-year run)
       ONR_OD_K=0.05 python3 -I r63_check.py first DATA_DIR R59_DATA_DIR OUT_DIR   (the plan with payouts first: its road map with the day of
           every step, the table of other limits, and round 62's orders of the first purchase)"""
import os
import sys
from multiprocessing import get_context
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_scale as R  # noqa: E402
import r60_sim as M  # noqa: E402
import r61_gold as G  # noqa: E402
import r62_check as C  # noqa: E402
import r62_order as O  # noqa: E402
import r63_thousand as T  # noqa: E402

LADDER = ["T25", "T50n", "T150n"]


def one(a):
    """one plan against the plain Python version: (histories that differ, figures compared, histories at the limit, the first differences)"""
    j, q, waits, n = a
    (pace, cap, pays), D, months = q, R._J["full"], R._J["months"]
    bad = cells = used = 0
    lines = []
    for part in R.PARTS:
        H = R._J[part]
        pick = np.random.default_rng(6300 + j).choice(len(H), n * (4 if waits else 1), replace=False)
        for key, call, limit in (("full", True, 1000.0), ("c25", False, 1000.0), ("c25", True, 300.0)):
            d = R._J[key]
            X, LV, ST, FP, prm = T.plan(q, call, limit)
            p = M.base_prm()
            for k, v in prm.items():
                p[k] = v
            p[14] = 0.0 if waits else 1.0
            for i in pick:
                sp, when = np.zeros(months), np.full(16, -1.0)
                r, tab, cnt = M.run_plan(d.tup(), X, H[i], d.day, d.mon, 0, months, LV, ST, FP, p, d.slip, d.comm, M.MONTH_DAYS, sp, when)
                t, fd, cn = C.business(d, O.REF, H[i], call, limit, mixed=(pace, pace), topstep_ladder=LADDER, open_at_most=cap, waits=waits,
                                       enough_at=0.0 if pays == "payouts" else 2000.0)
                same = np.allclose(tab[:, :4], t, atol=0.01, equal_nan=True) and (r[8] < 0 if fd is None else r[8] == fd) and cnt[:, 0].sum() == cn
                cells += 36 * 4 + 2
                used += r[1] + 50.30 > limit
                if not same:
                    bad += 1
                    w = np.argwhere(~np.isclose(tab[:, :4], t, atol=0.01, equal_nan=True))
                    lines.append(f"DIFF {q} {part} {key} call {call} limit {limit:g} history {i}: first at month {w[0][0] + 1 if len(w) else '-'}, "
                                 f"{tab[35, :4]} against {t[35]}, first payout {r[8]} / {fd}, bought {cnt[:, 0].sum()} / {cn}")
    return bad, cells, int(used), lines[:3]


def main(dd, gd, out, n):
    D = T.load(dd, gd, T.EDGES[:2])
    for part in R.PARTS:
        R._J[part] = R.hist(D, part, 2000, R.N36, 603)
    R._J["months"] = int(np.searchsorted(D.day, D.day[0] + 36 * 30.44))
    jobs = [(j, q, False, n) for j, q in enumerate(T.PLANS)] + [(900, T.REF, True, n)]
    with get_context("fork").Pool(4) as pool:
        done = pool.map(one, jobs, chunksize=1)
    bad, cells, used = (sum(x[k] for x in done) for k in range(3))
    lines = [t for x in done for t in x[3]][:10]
    print("\n".join(lines))
    s = (f"Round 63's check: {len(T.PLANS)} plans x 2 parts x 3 settings x {n} histories, and the unrepaired limit on {4 * n} each; {cells:,} figures (money, own money, "
         f"payouts and fees after every month, first payout, evaluations bought), the limit reached in {used:,} histories: {bad} histories differ from the plain Python version")
    print(s, flush=True)
    open(os.path.join(out, "thousand_check.txt"), "w").write("\n".join(lines + [s]) + "\n")
    assert bad == 0



def decade(a):
    """one history of ten years of r63_thousand.py's `ten` against the plain Python version"""
    key, pays, i = a
    d, (cal, mon) = R._J[key], R._J["cal"]
    X, LV, ST, FP, prm = T.plan((7, 5, pays), True)
    p = M.base_prm()
    for k, v in prm.items():
        p[k] = v
    n, rec = int(np.searchsorted(cal, cal[0] + 3653)), R._J["ten"][i]
    r, tab, cnt = M.run_plan(d.tup(), X, rec, cal, mon, 0, n, LV, ST, FP, p, d.slip, d.comm, R.MONTHS10, np.zeros(n), np.full(16, -1.0))
    long = SimpleNamespace(day=cal, mon=mon, tup=d.tup, slip=d.slip, comm=d.comm)
    t, fd, cn = C.business(long, O.REF, rec, True, 1000.0, months=120, mixed=(7, 7), topstep_ladder=LADDER, enough_at=0.0 if pays == "payouts" else 2000.0)
    return np.allclose(tab[:, :4], t, atol=0.01, equal_nan=True) and (r[8] < 0 if fd is None else r[8] == fd) and cnt[:, 0].sum() == cn, float(tab[-1, 0] - tab[-1, 1])


def ten(dd, gd, out, n):
    D = T.load(dd, gd, T.EDGES[:3])
    R._J["cal"] = R.long_calendar(D, G.dn("2019-12-02"), 11)
    R._J["ten"] = R.hist(D, "all", 2000, 2640, 605)
    jobs = [(key, pays, int(i)) for j, (key, pays) in enumerate((k, w) for k in ("full", "c25", "c50") for w in T.PAYS)
            for i in np.random.default_rng(6350 + j).choice(2000, n, replace=False)]
    with get_context("fork").Pool(4) as pool:
        done = pool.map(decade, jobs, chunksize=1)
    bad = sum(not x[0] for x in done)
    s = (f"Round 63's ten years: 3 sizes of the edge x 2 ways to pay x {n} histories of 120 months; {len(jobs) * (120 * 4 + 2):,} figures (money, own money, payouts and fees after every "
         f"month, first payout, evaluations bought), {sum(x[1] < 0 for x in done)} histories end with a loss: {bad} histories differ from the plain Python version")
    print(s, flush=True)
    open(os.path.join(out, "ten_check.txt"), "w").write(s + "\n")
    assert bad == 0


def case(a):
    """one history of one plan against the plain Python version, with the day of every step: (same, figures compared, end)"""
    key, i, x, q, limit, paces, ladder, enough_at = a
    d, H = R._J[key], R._J["all"]
    X, LV, ST, FP, prm = x
    p = M.base_prm()
    for k, v in prm.items():
        p[k] = v
    n, when = H.shape[1], np.full(16, -1.0)
    go = lambda k, w: M.run_plan(d.tup(), X, H[i], d.day, d.mon, 0, k, LV, ST, FP, p, d.slip, d.comm, M.MONTH_DAYS, np.zeros(n), w)         # noqa: E731
    r, tab, cnt = go(n, when)
    log = {}
    t, fd, cn = C.business(d, q, H[i], True, limit, mixed=paces, topstep_ladder=ladder, enough_at=enough_at, log=log)
    ok = np.allclose(tab[:, :4], t, atol=0.01, equal_nan=True) and (r[8] < 0 if fd is None else r[8] == fd) and cnt[:, 0].sum() == cn
    if q == O.REF:
        top = ladder or ["T25", "T50d", "T150d"]
        for j, w in ((11, "joins"), (4, "L50f"), (5, top[1]), (6, "L150f"), (7, top[2])):
            ok &= when[j] == log.get(w, -1.0)
    if fd is not None:
        ok &= abs(go(int(np.searchsorted(d.day, d.day[0] + fd)) + 1, np.full(16, -1.0))[0][1] - log["own"]) < 0.01
    return bool(ok), 36 * 4 + 2 + (5 if q == O.REF else 0) + (fd is not None), float(tab[-1, 0] - tab[-1, 1])


def payouts_first(dd, gd, out):
    D = T.load(dd, gd, T.EDGES[:3])
    R._J["all"] = R.hist(D, "all", 2000, R.N36, 604)
    rng, parts = np.random.default_rng(6363), {}
    some = lambda n: [int(i) for i in rng.choice(2000, n, replace=False)]                                                                       # noqa: E731
    jobs = []
    for _, o, w in T.ROADS:                                                                       # the road map, both orders of who pays
        for key, _, _ in T.EDGES[:3]:
            x = R.plan(o, call=True)
            x[4].update({8: 1000.0, 14: 1.0, **({2: 0.0} if w == "payouts" else {})})
            jobs += [("road map", (key, i, x, O.REF, 1000.0, (7, 7), ["T25", "T50d", "T150d"] if o else LADDER, 0.0 if w == "payouts" else 2000.0)) for i in some(12)]
    for limit in (500.0, 1500.0, 2000.0, 3000.0, 5000.0, 1e18):                                   # other limits, payouts first
        for pace in (3, 5, 7):
            for key, _, _ in T.EDGES[:3]:
                jobs += [("other limits", (key, i, T.plan((pace, 5, "payouts"), True, limit), O.REF, limit, (pace, pace), LADDER, 0.0)) for i in some(4)]
    for q in O.PLANS:                                                                              # another first purchase, payouts first
        for pace in (O.FIRST[q[0]][1], None):
            x = O.plan(q, limit=1000.0, pace=pace or 2 * O.FIRST[q[0]][1])
            x[4][2] = 0.0
            for key, _, _ in T.EDGES[:2]:
                jobs += [("first purchase", (key, i, x, q, 1000.0, (x[4][1],) * 2, None, 0.0)) for i in some(3)]
    with get_context("fork").Pool(4) as pool:
        done = pool.map(case, [j for _, j in jobs], chunksize=4)
    for (w, j), (ok, n, end) in zip(jobs, done):
        a = parts.setdefault(w, [0, 0, 0, 0])
        a[0], a[1], a[2], a[3] = a[0] + 1, a[1] + n, a[2] + (end < 0), a[3] + (not ok)
        if not ok:
            print("DIFF", w, j[0], j[1], j[3:], flush=True)
    s = "Round 63, payouts first, against the plain Python version (money, own money, payouts and fees after every month, first payout, evaluations bought, the day of every step, " \
        "your own money up to the first payout):\n" + "\n".join(f"  {w}: {a[0]} histories of 36 months, {a[1]:,} figures, {a[2]} end with a loss, {a[3]} differ" for w, a in parts.items())
    print(s, flush=True)
    open(os.path.join(out, "first_check.txt"), "w").write(s + "\n")
    assert all(a[3] == 0 for a in parts.values())


if __name__ == "__main__":
    assert E.OD_K == 0.05
    if sys.argv[1] == "first":
        payouts_first(*sys.argv[2:5])
        sys.exit()
    if sys.argv[1] == "ten":
        ten(*sys.argv[2:5], int(sys.argv[5]) if len(sys.argv) > 5 else 20)
        sys.exit()
    os.makedirs(sys.argv[3], exist_ok=True)
    main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 12)
