#!/usr/bin/env python3
"""What-if (not a strategy test): which lever moves your plan most. Your plan (startbig.py's ladder, 205 starts, 36
months) with one thing changed at a time by 10%:
  - the Lucid 25K evaluation 10% cheaper (in cost per pass, the same as passing about 11% more often, without the speed);
  - the 150K evaluations 10% cheaper (Lucid 150K's price, Topstep 150K's monthly fee);
  - every evaluation 10% cheaper;
  - every funded payout 10% bigger (as if each funded account paid out 10% more).

usage: ONR_OD_K=0.05 python3 -I lever_whatif.py MNQ_DIR OUT_DIR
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
EVALS = ("L25f", "L50f", "L150f", "T25", "T50n", "T150n")
LEVERS = {"as now": (), "Lucid 25K evaluation 10% cheaper": ("L25f",),
          "150K evaluations 10% cheaper": ("L150f", "T150n"), "every evaluation 10% cheaper": EVALS,
          "every funded payout 10% bigger": "pay"}
G = {}


def _fa(S, **kw):
    fa = SB.PO.FA(S, **kw)
    if G.get("mult", 1.0) != 1.0:
        step0 = fa.step

        def step(d):
            ev, amt = step0(d)
            return ev, amt * G["mult"]
        fa.step = step
    return fa


def _pjob(a):
    lever, k = a
    SB.PO.set_variant(SB.BASE)
    for c in EVALS:
        for key in ("flat", "monthly"):
            F8.CFG[c][key] = G["base_price"][c][key]
    G["mult"] = 1.0
    what = LEVERS[lever]
    if what == "pay":
        G["mult"] = 1.1
    else:
        for c in what:
            for key in ("flat", "monthly"):
                F8.CFG[c][key] = round(G["base_price"][c][key] * 0.9, 4)
    SB.G.update(size=25, cash=0.0)
    row = F8.run_big(("his order", k))
    row.update(way="ladder (your plan now)", start_size=25, start_cash=0.0, variant=SB.BASE, lever=lever)
    return row


def main(fd, out):
    os.makedirs(out, exist_ok=True)
    SB.PO.X.init(fd, SLIP)
    F8.PS._init("fut", fd)
    F8.FundedAccount = _fa
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    SB.PO.G["slip"] = SLIP
    SB.PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    G["base_price"] = {c: {key: F8.CFG[c][key] for key in ("flat", "monthly")} for c in EVALS}
    S = F8.PS._S["S"]
    starts = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)
    with get_context("fork").Pool(4) as p:
        rows = p.map(_pjob, [(lv, k) for lv in LEVERS for k in starts], chunksize=4)
    here = os.path.dirname(os.path.abspath(__file__))
    ref = {r["start"]: r for r in csv.DictReader(gzip.open(os.path.join(
        here, "results_mnq_dec2", "results_startbig", "runs_slip0.75.csv.gz"), "rt")) if r["way"] == "ladder (your plan now)"}
    bad = sum(1 for r in rows if r["lever"] == "as now" for c, vb in ref[r["start"]].items()
              if not ((str(r.get(c, "")) == vb) or (vb != "" and r.get(c, "") != "" and abs(float(r[c]) - float(vb)) < 1e-6)))
    assert bad == 0, f"{bad} cells differ from startbig.py"
    f = lambda R, c: np.array([float(r[c]) for r in R])  # noqa: E731
    R = {lv: sorted([r for r in rows if r["lever"] == lv], key=lambda r: r["start"]) for lv in LEVERS}
    made = {lv: f(R[lv], "made_36") - f(R[lv], "own_36") for lv in LEVERS}
    base = R["as now"]
    lines = ["check: the plan as now equals startbig.py's ladder in every column",
             f"funnel, as now (typical start, 36 months): funded payouts ${np.median(f(base, 'gross_36')):,.0f}; evaluation "
             f"fees ${np.median(f(base, 'evals_36')):,.0f} (Lucid 25K ${np.median(f(base, 'usd_L25f')):,.0f}, Lucid 150K "
             f"${np.median(f(base, 'usd_L150f')):,.0f}, Topstep 150K ${np.median(f(base, 'usd_T150n')):,.0f}); before tax "
             f"${np.median(f(base, 'pre_tax_36')):,.0f}; yours after tax ${np.median(made['as now']):,.0f}"]
    for lv in list(LEVERS)[1:]:
        d = made[lv] - made["as now"]
        lines.append(f"  {lv}: typical ${np.median(made[lv]):,.0f} ({np.median(d):+,.0f} a start, median; more in "
                     f"{int((d > 0).sum())} of {len(d)}); year 1 ${np.median(f(R[lv], 'made_12') - f(R[lv], 'own_12')):,.0f}; "
                     f"broke {100 * np.mean(f(R[lv], 'broke_restarts') > 0):.1f}%")
    with open(os.path.join(out, "summary.txt"), "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
