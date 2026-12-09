#!/usr/bin/env python3
"""Round 18, descriptive (PREREG_R18.md, as round 17's: an adopted variant is rerun in the user's plan):
friend_ladder8.py's plan ("his order" and "his order, Tradeify year 2") with the book + RULE in the funded accounts of
the listed types (everything else the book). The book-everywhere run is round 16's (results_fresh_r16/ladder/book).

usage: ONR_OD_K=0.05 python3 -I r18_ladder.py DATA_DIR OUT_DIR RULE TYPE[+TYPE...]
Writes OUT_DIR/funded_<RULE>_<TYPES>/ (runs.csv, summary.csv as friend_ladder8.py).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import friend_ladder8 as F8  # noqa: E402
import r18_pools as P  # noqa: E402

KEEP = ("his order", "his order, Tradeify year 2")


def funded_factory(S, **kw):
    return P.Funded18(S, **kw) if "r7legs" in kw else A.FundedAccount(S, **kw)


def main(dd, out, rule, types):
    P.G["cand"] = (rule,)
    P.init(dd, 0.0)                      # the legs, held by the forked workers
    F8.SCEN = {k: v for k, v in F8.SCEN.items() if k in KEEP}
    F8.FundedAccount = funded_factory
    for typ in types.split("+"):
        F8.CFG[typ]["fk"] = dict(F8.CFG[typ]["fk"], r7legs=P.BOOK_F + (rule,))
    F8.main(dd, os.path.join(out, f"funded_{rule}_{types.replace('+', '_')}"))


if __name__ == "__main__":
    main(*sys.argv[1:5])
