#!/usr/bin/env python3
"""plan_orb.py's published variant at TICKS of slippage, run on the plain account class (account.FundedAccount, no
r7_accounts.Funded7 at all), compared with plan_orb.py's own published-variant rows at the same slippage (which run on
Funded7 with the book's three legs). At 0 ticks plan_orb.py checks itself against friend_ladder8.py's published runs.

usage: ONR_OD_K=0.05 python3 -I plan_orb_parity.py FUT_DATA_DIR OUT_DIR TICKS PLAN_ORB_RUNS_CSV
"""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plan_orb as P  # noqa: E402

_set_variant = P.set_variant


def plain(name):
    _set_variant(name)
    for c in P.FUNDED:
        P.F8.CFG[c]["fk"].pop("r7legs", None)     # plan_orb.FA then builds account.FundedAccount


P.set_variant = plain
P.VARIANTS = {k: v for k, v in P.VARIANTS.items() if k.startswith("published")}
fd, out, t, ref = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
P.main(fd, out, t)
mine = {r["start"]: r for r in csv.DictReader(open(f"{out}/runs_slip{t:g}.csv"))}
theirs = {r["start"]: r for r in csv.DictReader(open(ref)) if r["variant"].startswith("published")}
assert len(mine) == len(theirs) == 205
bad = sum(mine[s][c] != v for s, r in theirs.items() for c, v in r.items())
print(f"slip {t:g}: plain account class vs Funded7 with the book's legs:",
      "identical in all 205 starts, every column" if bad == 0 else f"{bad} cells differ")
assert bad == 0
