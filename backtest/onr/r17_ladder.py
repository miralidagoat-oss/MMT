#!/usr/bin/env python3
"""Round 17, descriptive (PREREG_R17.md: "if a variant is adopted, the user's plan is rerun with it"): friend_ladder8.py's
plan ("his order" and "his order, Tradeify year 2") with an adopted variant in one account type (everything else the book).
The book-everywhere run is round 16's (results_fresh_r16/ladder/book), which this script does not repeat.

usage: ONR_OD_K=0.05 python3 -I r17_ladder.py FUT_DATA_DIR OUT_DIR TYPE EVAL_SET FUNDED_SET   (EVAL_SET "book" = on+od)
Writes OUT_DIR/<TYPE>_<EVAL_SET>_<FUNDED_SET>/ (runs.csv, summary.csv as friend_ladder8.py).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import friend_ladder8 as F8  # noqa: E402
import r17_sleeves as Z  # noqa: E402

KEEP = ("his order", "his order, Tradeify year 2")


def funded_factory(S, **kw):
    return Z.Funded17(S, **kw) if "r7legs" in kw else A.FundedAccount(S, **kw)


def eval_factory(S, **kw):
    return Z.Eval17(S, **kw) if "triggers" in kw else A.EvalAccount(S, **kw)


def main(dd, out, typ, eset, fset):
    Z.init(dd, 0.0)                      # the legs, held by the forked workers
    F8.SCEN = {k: v for k, v in F8.SCEN.items() if k in KEEP}
    F8.FundedAccount, F8.EvalAccount = funded_factory, eval_factory
    F8.CFG[typ]["fk"] = dict(F8.CFG[typ]["fk"], r7legs=tuple(fset.split("+")))
    if eset != "book":
        F8.CFG[typ]["ek"] = dict(F8.CFG[typ]["ek"], triggers=tuple(eset.split("+")))
    F8.main(dd, os.path.join(out, f"{typ}_{eset.replace('+', '_')}_{fset.replace('+', '_')}"))


if __name__ == "__main__":
    main(*sys.argv[1:6])
