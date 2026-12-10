#!/usr/bin/env python3
"""How rough the ride is (asked Dec 10 2026: "is there a lot of emotional turmoil you have to go through for this or
no"): the losing and the waiting inside the saved results, no new simulation.

usage: python3 -I rough_patches.py RESULTS_DIR [SLIP_TICKS]     (RESULTS_DIR: results_mnq_dec2; SLIP_TICKS default 0.75)

1. One 50K funded account, month by month (results_monthly_k05/book_monthly.csv, monthly_report.py): trades won,
   losing months, the longest run of losing months, the worst and best month.
2. Your plan's business, month by month (results_startbig/runs_slip{T}.csv.gz, the ladder: the business's cash after
   tax less your pocket, at each month's end): months it fell, the longest time below its last high, the biggest drop
   from a high; evaluations bought in 3 years.
Prints the figures and writes nothing.
"""
import csv
import gzip
import sys

import numpy as np


def main(rd, slip_ticks=0.75):
    B = list(csv.DictReader(open(f"{rd}/results_monthly_k05/book_monthly.csv")))
    v = np.array([float(r["net_usd"]) for r in B])
    run = best = 0
    for x in v:
        run = run + 1 if x < 0 else 0
        best = max(best, run)
    t, w = sum(int(r["trades"]) for r in B), sum(int(r["wins"]) for r in B)
    print(f"One 50K funded account, {B[0]['month']} to {B[-1]['month']} ({len(v)} months): {w} of {t} trades won "
          f"({100 * w / t:.1f}%); {int((v < 0).sum())} losing months ({100 * (v < 0).mean():.0f}%); the longest run of "
          f"losing months {best}; worst month ${v.min():,.0f}, best ${v.max():,.0f}; net ${v.sum():,.0f}")
    R = [r for r in csv.DictReader(gzip.open(f"{rd}/results_startbig/runs_slip{slip_ticks:g}.csv.gz", "rt"))
         if r["way"] == "ladder (your plan now)"]
    ncols = [c for c in R[0] if c.startswith("n_")]
    down, longest, drop, evals = [], [], [], []
    for r in R:
        m = np.concatenate([[0.0], [float(r[f"made_{i}"]) - float(r[f"own_{i}"]) for i in range(1, 37)]])
        down.append(int((np.diff(m) < 0).sum()))
        peak = np.maximum.accumulate(m)
        run = best = 0
        for u in m < peak - 1.0:
            run = run + 1 if u else 0
            best = max(best, run)
        longest.append(best)
        drop.append(float((peak - m).max()))
        evals.append(sum(int(r[c]) for c in ncols))
    print(f"Your plan's business ({len(R)} starts, {slip_ticks:g} tick, month ends): months its money fell, typical "
          f"{np.median(down):.0f} of 36 (1 start in 10: {np.percentile(down, 90):.0f} or more); the longest time below its "
          f"last high, typical {np.median(longest):.0f} months (1 in 10: {np.percentile(longest, 90):.0f} or more; worst "
          f"{max(longest)}); the biggest drop from a high, typical ${np.median(drop):,.0f} (1 in 10: "
          f"${np.percentile(drop, 90):,.0f} or more; worst ${max(drop):,.0f}); evaluations bought in 3 years, typical "
          f"{np.median(evals):.0f} ({min(evals)} to {max(evals)})")


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 0.75)
