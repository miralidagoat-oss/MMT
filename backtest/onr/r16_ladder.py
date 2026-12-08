#!/usr/bin/env python3
"""Round 16, descriptive (PREREG_R16.md: "if a variant is adopted, the user's plan is rerun with it"): friend_ladder8.py's
plan ("his order" and "his order, Tradeify year 2") with the book everywhere, and again with an adopted funded set in
one account type's funded accounts (everything else unchanged).

usage: ONR_OD_K=0.05 python3 -I r16_ladder.py FUT_DATA_DIR OUT_DIR TYPE FUNDED_SET   e.g. T150n on+pyr+ib+F1+F3+B1
Writes OUT_DIR/book/ and OUT_DIR/<TYPE>_<SET>/ (runs.csv, summary.csv as friend_ladder8.py).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import friend_ladder8 as F8  # noqa: E402
import r16_sleeves as Z  # noqa: E402

KEEP = ("his order", "his order, Tradeify year 2")


def funded_factory(S, **kw):
    return Z.Funded16(S, **kw) if "r7legs" in kw else A.FundedAccount(S, **kw)


def main(dd, out, typ, fset):
    Z.init(dd, 0.0)                      # the legs, held by the forked workers
    F8.SCEN = {k: v for k, v in F8.SCEN.items() if k in KEEP}
    F8.FundedAccount = funded_factory
    F8.main(dd, os.path.join(out, "book"))
    F8.CFG[typ]["fk"] = dict(F8.CFG[typ]["fk"], r7legs=tuple(fset.split("+")))
    F8.main(dd, os.path.join(out, f"{typ}_{fset.replace('+', '_')}"))


if __name__ == "__main__":
    main(*sys.argv[1:5])
