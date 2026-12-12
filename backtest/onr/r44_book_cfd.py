#!/usr/bin/env python3
"""Round 44 follow-up (information): the book's three funded legs at 1 MNQ on the Nasdaq CFD years 2011-16 (round 37's
5-minute file) and on the NQ futures 2017-19, Sharpe after costs in ADR units, and their correlations.

usage: ONR_OD_K=0.05 python3 -I r44_book_cfd.py CFD5_DIR NQ1619_DIR MNQ_DIR OUT_DIR
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r44_lit as L  # noqa: E402


def main(dcfd5, dnq, dmnq, out):
    lines = []
    for lab, dd, per in (("Nasdaq CFD 2011-16", dcfd5, ("2011-01-01", "2016-12-31")), ("NQ futures 2017-19", dnq, ("2017-01-01", "2019-06-30")),
                         ("your MNQ file 2019-26", dmnq, ("2019-12-01", "2026-11-13"))):
        b = L.book_legs(dd)
        parts = []
        for nm, s in b.items():
            x = list(L.in_period(s, per).values())
            parts.append(f"{nm.replace('book: ', '')} {L.sharpe(x):+.2f}")
        days = sorted(L.in_period(b["book: all three"], per))
        X = np.array([[b[k].get(d, 0.0) for d in days] for k in ("book: overnight trade", "book: 09:35 drive (pyramid)", "book: IB breakout")])
        C = np.corrcoef(X)
        lines.append(f"{lab} ({len(days)} sessions): " + "; ".join(parts) + f"; correlations overnight-drive {C[0, 1]:+.2f}, "
                     f"overnight-IB {C[0, 2]:+.2f}, drive-IB {C[1, 2]:+.2f}")
    open(os.path.join(out, "book_by_period.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:5])
