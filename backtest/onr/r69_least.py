#!/usr/bin/env python3
"""Which smallest stop goes into the indicator (v2.9)? Round 69's four judged cells at the user's pace with 10 (the test's), 19, 20 and 30 points. Dec 30 2026, information.

usage: ONR_OD_K=0.05 python3 -I r69_least.py R59_DATA_DIR OUT_FILE CELL        (CELL 0-3; the four files together are least.txt)
19 points because a cushion of $50 gives one MNQ (50 - 10 - 1) / 2 = 19.5: every account that still trades has a stop."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r68_simple as R  # noqa: E402
import r69_closer as C  # noqa: E402

TRY = (("skipped, down to $200", (0, 200, 10, 0)),) + tuple((f"closer, {p} points at least", (1, 50, p, 0)) for p in (10, 19, 20, 30))


def main(gd, out, cell):
    D, X = C.load(gd, 1)
    h, ix, cut = [(h, ix, cut) for h, ix in C.halves(D, C.HALVES).items() for cut in (0.0, 0.25)][int(cell)]
    H, c, base = R.blocks(ix, 2000, C.DAYS, 69), C.cost_of(D, cut), None
    lines = [f"{h}, {'full edge' if not cut else 'a quarter gone'}, one evaluation every 7 sessions, 2,000 histories of a year, 1-minute bars"]
    for nm, W in TRY:
        z = np.array([C.business(X, rec, np.array(W, float), c, 7.0, 19) for rec in H])
        base = z if base is None else base
        lines.append(f"  {nm:29s} average ${z[:, 2].mean():6,.0f} ({100 * (z[:, 2].mean() / base[:, 2].mean() - 1):+.0f}%), below zero {100 * (z[:, 2] < 0).mean():4.1f}%, payout 2 after {np.median(z[:, 1]):.0f} sessions")
    open(out, "w").write("\n".join(lines) + "\n\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:4])
