#!/usr/bin/env python3
"""Financing a $40,000 car inside your plan (asked Dec 15 2026: "with a maxed out credit score, how much should i have
to safely finance a 40k car ... ACTUALLY run tests to figure out the best"). Information only.

usage: ONR_OD_K=0.05 python3 -I fin_car.py FUT_DATA_DIR OUT_DIR       (FUT_DATA_DIR: data_es)
Your plan (startbig.py's ladder, 205 starts, 36 months, 0.75 tick) with every evaluation fee deducted from the taxed
payouts (car_c7.py's model). The car is financed at 6% a year (a top credit score): the first session the business's
spare cash reaches the down payment + a required cash level left after it, the down payment is paid; then one payment
every 30.44 days, all out of the spare cash (after tax), so the plan reinvests less. Grid: down $4,000 / $8,000 /
$16,000; 48 / 60 / 72 months; cash left after the down payment $5,400 / $10,000 / $20,000 / $40,000.
Safe = no start where a payment drove the spare cash below $0. Cost = the 3-year business cash less the payments still
owed after month 36, against the same start with no car (the car itself not counted).
Starts like yours: car_c7.py's (first 16 evaluation trades down $2,000 or more).
Check: with no car the runs equal car_c7.py's deducted runs with no car (= startbig.py's ladder with the deduction).
"""
import csv
import gzip
import itertools
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import car_c7 as C7  # noqa: E402

SB, F8 = C7.SB, C7.F8
PRICE, RATE = 40000.0, 0.06
DOWNS, TERMS, LEFT = (4000.0, 8000.0, 16000.0), (48, 60, 72), (5400.0, 10000.0, 20000.0, 40000.0)


def payment(loan, n):
    r = RATE / 12
    return loan * r / (1 - (1 + r) ** -n)


_src = C7._src.replace("def run_c7(args):", "def run_fin(args):")
_rep = [
    ("    bank_ded = 0.0\n", "    bank_ded = 0.0\n    fin_k0 = None\n    fin_paid = fin_short = 0\n    fin_low = float(\"inf\")\n"),
    ("        if P[\"wd\"] and not withdrawn and spare >= P[\"wd\"] + P.get(\"keep\", 5400.0):\n",
     "        FN = P.get(\"fin\")\n"
     "        if FN:\n"
     "            if fin_k0 is None and spare >= FN[0] + FN[3]:\n"
     "                spare -= FN[0]\n"
     "                fin_k0 = k\n"
     "            elif fin_k0 is not None and fin_paid < FN[2] and S.days[k] - S.days[fin_k0] >= 30.44 * (fin_paid + 1):\n"
     "                spare -= FN[1]\n"
     "                fin_paid += 1\n"
     "                fin_short += spare < 0\n"
     "            if fin_k0 is not None:\n"
     "                fin_low = min(fin_low, spare)\n"
     "        if P[\"wd\"] and not withdrawn and spare >= P[\"wd\"] + P.get(\"keep\", 5400.0):\n"),
    ("    row[\"low_after_car\"] = round(low_wd, 2) if withdrawn else \"\"\n",
     "    row[\"low_after_car\"] = round(low_wd, 2) if withdrawn else \"\"\n"
     "    row[\"fin_month\"] = mo_of(fin_k0) if fin_k0 is not None else \"\"\n"
     "    row[\"fin_low\"] = round(fin_low, 2) if fin_k0 is not None else \"\"\n"
     "    row[\"fin_short\"] = fin_short\n    row[\"fin_paid\"] = fin_paid\n"),
]
for old, new in _rep:
    assert _src.count(old) == 1, old
    _src = _src.replace(old, new)
exec(_src, F8.__dict__)

COMBOS = [(dn, n, lf) for dn, n, lf in itertools.product(DOWNS, TERMS, LEFT)]
for dn, n, lf in COMBOS:
    F8.SCEN[f"fin {dn:.0f} {n} {lf:.0f}"] = dict(tf=None, tax=0.30, wd=C7.SC.NEVER, ded=True,
                                                 fin=(dn, payment(PRICE - dn, n), n, lf))
F8.SCEN["fin none"] = dict(tf=None, tax=0.30, wd=C7.SC.NEVER, ded=True)


def job(a):
    scen, k = a
    name, size, cash, variant = SB.WAYS[0]
    SB.PO.set_variant(variant)
    SB.G.update(size=size, cash=cash)
    row = F8.run_fin((scen, k))
    row.update(scen=scen)
    return row


def main(fd, out):
    os.makedirs(out, exist_ok=True)
    slip = 0.75
    SB.PO.X.init(fd, slip * 0.25)
    F8.PS._init("fut", fd)
    F8.FundedAccount = SB.PO.FA
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    SB.PO.G["slip"] = slip * 0.25
    SB.PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    S = F8.PS._S["S"]
    starts = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)
    scens = ["fin none"] + [f"fin {dn:.0f} {n} {lf:.0f}" for dn, n, lf in COMBOS]
    with get_context("fork").Pool(4) as pool:
        rows = pool.map(job, [(s_, k) for s_ in scens for k in starts], chunksize=8)
    ref = {r["start"]: r for r in csv.DictReader(gzip.open(os.path.join(out, "..", "results_car_c7", "runs.csv.gz"), "rt"))
           if r["scenario"] == f"c7 {C7.SC.NEVER:.0f} keep 5400 ded 1"}
    base = {r["start"]: r for r in rows if r["scen"] == "fin none"}
    bad = sum(1 for s_, r in base.items() for c in ("made_12", "made_24", "made_36", "gross_36", "evals_36")
              if abs(float(r[c]) - float(ref[s_][c])) > 1e-6)
    assert bad == 0, bad
    f16 = C7.first16(S)
    like = {str(np.datetime64(int(S.days[k]), "D")) for k in starts if f16[k] and f16[k][0] <= -2000.0}
    L = ["Financing a $40,000 car at 6% inside your plan (fees deducted; information only)",
         "check: with no car the runs equal car_c7.py's deducted runs with no car (205 starts)",
         f"starts like yours: {len(like)}", "",
         "down / months / cash left after the down payment: monthly payment; starts where a payment took the cash below $0 "
         "(all 205 / like yours); month the car is bought, typical (like yours); lowest cash after buying (like yours); "
         "3-year cost vs no car, typical (like yours)"]
    res = []
    for dn, n, lf in COMBOS:
        s_ = f"fin {dn:.0f} {n} {lf:.0f}"
        pay = payment(PRICE - dn, n)
        R = [r for r in rows if r["scen"] == s_]
        Rl = [r for r in R if r["start"] in like]
        short = sum(r["fin_short"] > 0 for r in R)
        short_l = sum(r["fin_short"] > 0 for r in Rl)
        mo_l = np.array([float(r["fin_month"]) for r in Rl if r["fin_month"] != ""])
        low_l = min(float(r["fin_low"]) for r in Rl if r["fin_low"] != "")
        cost = lambda RR: np.array([float(base[r["start"]]["made_36"]) - (float(r["made_36"]) - (n - r["fin_paid"]) * pay)  # noqa: E731
                                    for r in RR])
        c_all, c_l = cost(R), cost(Rl)
        res.append((short, short_l, np.median(mo_l), dn, n, lf, pay, low_l, np.median(c_all), np.median(c_l)))
        L.append(f"  ${dn:,.0f} / {n} / ${lf:,.0f}: ${pay:,.0f}; short {short} / {short_l}; bought month {np.median(mo_l):.1f} "
                 f"({C7.cal(np.median(mo_l))}); lowest cash ${low_l:,.0f}; cost ${np.median(c_all):,.0f} (${np.median(c_l):,.0f})")
    safe = sorted([x for x in res if x[0] == 0], key=lambda x: (x[2], x[8]))
    L.append("")
    L.append("safe in every start (no payment ever took the cash below $0), earliest car for starts like yours first:")
    for x in safe[:8]:
        L.append(f"  ${x[3]:,.0f} down, {x[4]} months, ${x[5]:,.0f} left: ${x[6]:,.0f}/month, car typically month {x[2]:.1f} "
                 f"({C7.cal(x[2])}); needs ${x[3] + x[5]:,.0f} of spare cash; lowest cash after ${x[7]:,.0f}; "
                 f"3-year cost ${x[8]:,.0f} (like yours ${x[9]:,.0f})")
    txt = "\n".join(L) + "\n"
    open(os.path.join(out, "fin.txt"), "w").write(txt)
    print(txt, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:3])
