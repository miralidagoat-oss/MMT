#!/usr/bin/env python3
"""Round 18: the book's funded daily dollars per contract (on + pyr + ib at 1 MNQ, $1 a round turn, no slippage, as
round 17's components()), for the correlation column of the screen. usage: python3 -I r18_book.py DATA_DIR OUT_CSV"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r17_sleeves as S17  # noqa: E402
from account import is_half  # noqa: E402


def main(dd, out):
    D = S17.init(dd, 0.0)
    lg = S17.G["legs"]
    with open(out, "w") as fh:
        fh.write("day,book_usd\n")
        for i, d in enumerate(D.days):
            rec = lg.get(int(d))
            if rec is None or np.isnan(D.adr[i]):
                continue
            side = D.S.on_side(int(d))
            b = rec["on"][side] if side != 0 else 0.0
            b += sum(x[4] for x in (rec["pyr"], rec["ib"]) if x is not None and not is_half(int(d)))
            fh.write(f"{int(d)},{b:.4f}\n")


if __name__ == "__main__":
    main(*sys.argv[1:3])
