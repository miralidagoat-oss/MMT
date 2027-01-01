#!/usr/bin/env python3
"""The live alarm's levels of a funded Lucid 25K on busy days (v3.0, README round 71), made like alarm29.py's: a fresh cushion every day, Nov 15 2021 - Nov 20 2026, the prices of the day, 1-minute bars,
$1.00 commission, 0.75 tick lost on every market and stop fill, 20,000 paths of 10-session blocks.

usage: ONR_OD_K=0.05 python3 -I alarm30.py R59_DATA_DIR OUT_FILE"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alarm28 as A  # noqa: E402
import r61_gold as G  # noqa: E402
import r69_closer as C  # noqa: E402
import r71_free as F  # noqa: E402
from alarm29 import WHEN  # noqa: E402


def main(gd, out):
    D, X, _ = F.load(gd, now=False)
    c, path, v = C.cost_of(D, 0.0), np.zeros(1500), []
    for r in np.flatnonzero((D.day >= G.dn(WHEN[0])) & (D.day <= G.dn(WHEN[1]))):
        st = np.zeros(5)
        F.fund(X, st, r, F.plan(**F.BUSY), c[r], path, F.SLIP)
        v.append(st[0])
    z = A.bands(np.array(v))
    txt = ", ".join(f"{x:.1f}" for q in z for x in np.round(q))
    open(out, "w").write(f"funded Lucid 25K, busy days, {len(v)} sessions, {np.mean(v):.2f} a day: the middle, yellow and red after {', '.join(map(str, A.DAYS))} trading days\n{txt}\n")
    print(open(out).read())


if __name__ == "__main__":
    main(*sys.argv[1:3])
