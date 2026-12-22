#!/usr/bin/env python3
"""Round 63, checked a second time: r60_sim.run_plan with the repaired own-money limit, slower and faster paces, fewer accounts open and
"payouts first", against the plain Python business of r62_check.py, on a sample of histories of every plan of PREREG_R63.md. The flaw itself
(nothing bought once the limit is reached) is compared too, on the plan as now.

usage: ONR_OD_K=0.05 python3 -I r63_check.py DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES A PLAN]"""
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_scale as R  # noqa: E402
import r60_sim as M  # noqa: E402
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


if __name__ == "__main__":
    assert E.OD_K == 0.05
    os.makedirs(sys.argv[3], exist_ok=True)
    main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 12)
