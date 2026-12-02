#!/usr/bin/env python3
"""month18.py: the plan without the pause, read at month 18 (a start now -> about June 2028).

usage: python3 -I month18.py RESULTS_DIR   (reads pause_off_*_off_runs.csv written by pause_off_blind.py / pause_off_orig.py)

"before tax" = the business's cash at month 18 with the tax set-aside added back (90% of payouts minus every eval and
fee the business paid; nothing taken out), minus what your pocket paid for evals by month 18. "after tax" = before tax
less 30% of it when it is above $0 (tax on the profit, evals deducted). "set-aside" = the ladder's own, stricter
reading: 30% of every payout put aside before eval costs (made_18 - own_18).
Checks: month 12 and month 36 match the earlier runs start by start, and every start with $30k+ in hand at month 18 has
a recorded first month at $30k cash on or before month 18.
"""
import csv
import os
import sys

import numpy as np


def load(p):
    with open(p) as f:
        return list(csv.DictReader(f))


def main(rd, old):
    out = []
    for name, fn in (("blind", "pause_off_blind_off_runs.csv"), ("original", "pause_off_orig_off_runs.csv")):
        R = load(os.path.join(rd, fn))
        O = {(r["scenario"], r["start"]): r for r in load(os.path.join(old, fn))}
        same = sum(1 for r in R if (r["scenario"], r["start"]) in O
                   and all(r[k] == O[(r["scenario"], r["start"])][k] for k in ("made_12", "made_36", "pre_tax_36", "own_money")))
        f = lambda k: np.array([float(r[k]) for r in R])  # noqa: E731
        pre = f("pre_tax_18") - f("own_18")
        net = pre - 0.3 * np.maximum(pre, 0.0)
        sa = f("made_18") - f("own_18")
        bad = sum(1 for r, x in zip(R, sa) if x >= 30000 and not (r["cash_30k_month"] and float(r["cash_30k_month"]) <= 18.01))
        row = dict(settings=name, starts=len(R), same_as_before=same,
                   in_hand_median=round(np.median(net)), in_hand_p10=round(np.percentile(net, 10)),
                   in_hand_p90=round(np.percentile(net, 90)),
                   pct_35k=round(100 * np.mean(net >= 35000), 1), pct_45k=round(100 * np.mean(net >= 45000), 1),
                   pct_40k4=round(100 * np.mean(net >= 40400), 1), pct_50k4=round(100 * np.mean(net >= 50400), 1),
                   pre_median=round(np.median(pre)), pre_p10=round(np.percentile(pre, 10)), pre_p90=round(np.percentile(pre, 90)),
                   pre_pct_35k=round(100 * np.mean(pre >= 35000), 1), pre_pct_45k=round(100 * np.mean(pre >= 45000), 1),
                   setaside_median=round(np.median(sa)), setaside_pct_35k=round(100 * np.mean(sa >= 35000), 1),
                   setaside_pct_45k=round(100 * np.mean(sa >= 45000), 1),
                   pocket_by_18_median=round(np.median(f("own_18"))), check_fail=bad)
        print({k: (float(v) if isinstance(v, np.floating) else v) for k, v in row.items()})
        out.append(row)
        by = {}
        for r, x in zip(R, net):  # after tax
            q = r["start"][:4] + " Q" + str((int(r["start"][5:7]) - 1) // 3 + 1)
            by.setdefault(q, []).append(x)
        for q in sorted(by):
            v = np.array(by[q])
            print(f"  {name} {q}: {len(v)} starts, median ${np.median(v):,.0f}, >=35k {100 * np.mean(v >= 35000):.0f}%, "
                  f">=45k {100 * np.mean(v >= 45000):.0f}%, below $0 {100 * np.mean(v < 0):.0f}%")
    with open(os.path.join(rd, "month18_summary.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "results_pause_off")
