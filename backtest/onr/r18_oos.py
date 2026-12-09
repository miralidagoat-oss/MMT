#!/usr/bin/env python3
"""Round 18 out-of-sample year (PREREG_R18.md): the tier 1 and tier 2 candidates, unchanged, on NQ and ES
Nov 25 2018 - Nov 29 2019 (data_ext, built by prep_ext.py), at 0 and 1 tick.

usage: ONR_OD_K=0.05 python3 -I r18_oos.py DATA_EXT_DIR RESULTS_DIR [JOBS]
Pass: mean daily dollars at 1 tick above 0 with at least 20 trades. Also printed, labelled as context and not part of
the rule: long the 09:30 open to the 15:55 open every session (stop 0.5 ADR), the market's own drift, in each period."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r18_core as C  # noqa: E402
import r18_screen as SC  # noqa: E402

OOS_END = "2019-12-01"


def main(dd, out, jobs=4):
    rows = [ln.split(",") for ln in open(os.path.join(out, "screen.csv")).read().strip().split("\n")]
    h = rows[0]
    rows = [dict(zip(h, r)) for r in rows[1:]]
    cand = [r for r in rows if r["tier1"] == "True" or r["tier2"] == "True"]
    ids = {m["id"]: k for k, m in enumerate(C.MECH)}
    ks = [ids[r["id"]] for r in cand]
    D, x, sess, res = SC.run_all(dd, hi=OOS_END, jobs=int(jobs), ks=ks)
    n = len(sess)
    L = [f"out-of-sample sessions {n} ({x.date[sess[0]]} - {x.date[sess[-1]]})", "",
         "id tier trades $/day_0tick $/day_1tick t_1tick $/year_1tick pass"]
    for r, k in zip(cand, ks):
        d = {0: np.zeros(n), 1: np.zeros(n)}
        pos = {i: c for c, i in enumerate(sess)}
        nt = 0
        for s_, i, tr in res[k]:
            d[s_][pos[i]] += tr[9]
            nt += s_ == 1
        m1 = d[1].mean()
        sd = d[1].std(ddof=1)
        t = m1 / sd * math.sqrt(n) if sd > 0 else float("nan")
        ok = "not testable (<20 trades)" if nt < 20 else ("PASS" if m1 > 0 else "fail")
        L.append(f"{r['id']} {'T1' if r['tier1'] == 'True' else 'T2'} {nt} {d[0].mean():.2f} {m1:.2f} {t:.2f} {m1 * 252:.0f} {ok}")
    # context: the drift
    L.append("")
    for lo, hi, nm in ((None, OOS_END, "out-of-sample year"),):
        tot = []
        for i in sess:
            tot.append(sum(tr[9] for tr in C.simulate(x, i, [C.T(185, 1, 0.5)], 0.25)))
        tot = np.array(tot)
        L.append(f"context, not a rule: long 09:30-15:55 every session, {nm}: ${tot.mean():.2f} a day, t {tot.mean() / tot.std(ddof=1) * math.sqrt(len(tot)):.2f}")
    open(os.path.join(out, "oos.txt"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:4])
