#!/usr/bin/env python3
"""What-if (not a strategy test): your plan with the Lucid 25K Flex evaluation at other prices (for example the cheaper
"daily loss limit on" price), everything else as it is.

usage: ONR_OD_K=0.05 python3 -I price_whatif.py MNQ_DIR OUT_DIR
"""
import csv
import gzip
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import startbig as SB  # noqa: E402

F8 = SB.F8
SLIP = 0.75 * 0.25
PRICES = (50.30, 45.50, 40.00, 35.00)
G = {}


def _pjob(a):
    price, k = a
    SB.PO.set_variant(SB.BASE)
    F8.CFG["L25f"]["flat"] = price
    SB.G.update(size=25, cash=0.0)
    row = F8.run_big(("his order", k))
    row.update(way="ladder (your plan now)", start_size=25, start_cash=0.0, variant=SB.BASE, price=price)
    return row


def main(fd, out):
    os.makedirs(out, exist_ok=True)
    SB.PO.X.init(fd, SLIP)
    F8.PS._init("fut", fd)
    F8.FundedAccount = SB.PO.FA
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    SB.PO.G["slip"] = SLIP
    SB.PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    S = F8.PS._S["S"]
    starts = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)
    with get_context("fork").Pool(4) as p:
        rows = p.map(_pjob, [(pr, k) for pr in PRICES for k in starts], chunksize=4)
    here = os.path.dirname(os.path.abspath(__file__))
    ref = {r["start"]: r for r in csv.DictReader(gzip.open(os.path.join(
        here, "results_mnq_dec2", "results_startbig", "runs_slip0.75.csv.gz"), "rt")) if r["way"] == "ladder (your plan now)"}
    bad = sum(1 for r in rows if r["price"] == 50.30 for c, vb in ref[r["start"]].items()
              if not ((str(r.get(c, "")) == vb) or (vb != "" and r.get(c, "") != "" and abs(float(r[c]) - float(vb)) < 1e-6)))
    assert bad == 0, f"{bad} cells differ from startbig.py"
    f = lambda R, c: np.array([float(r[c]) for r in R])  # noqa: E731
    R = {pr: sorted([r for r in rows if r["price"] == pr], key=lambda r: r["start"]) for pr in PRICES}
    made = {pr: f(R[pr], "made_36") - f(R[pr], "own_36") for pr in PRICES}
    lines = ["check: the plan at $50.30 equals startbig.py's ladder in every column"]
    for pr in PRICES:
        d = made[pr] - made[50.30]
        lines.append(f"Lucid 25K at ${pr:.2f}: 3 years typical ${np.median(made[pr]):,.0f}; more than at $50.30 in "
                     f"{int((d > 0).sum())} of 205, median {np.median(d):+,.0f}; year 1 ${np.median(f(R[pr], 'made_12') - f(R[pr], 'own_12')):,.0f}; "
                     f"broke {100 * np.mean(f(R[pr], 'broke_restarts') > 0):.1f}%; you put in "
                     f"${np.median(f(R[pr], 'own_money')):,.0f} typically")
    open(os.path.join(out, "summary.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
