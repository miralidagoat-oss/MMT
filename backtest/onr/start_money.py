#!/usr/bin/env python3
"""Your start plan's $1,000 (asked Dec 1 2026): what it buys before the first payout, start by start.
usage: python3 -I start_money.py FUT_DATA_DIR ["PLAN NAME"]   (ONR_OD_K=0.05 for the drive at 0.05 ADR)
Reruns ladder_search.py's chosen plan on its 205 starts and counts, before the first payout, the evaluations bought and
the money spent from the $1,000, and the month of the first payout.
"""
import sys, inspect, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import ladder_search as L, plan_search as PS
src = inspect.getsource(L.run)
src = src.replace("return dict(plan=plan,", "return dict(evals_before=sum(own_month.values()), pre_low=pre_low, evals_36=n_all, plan=plan,")
src = src.replace("        made = cash - B\n", "        made = cash - B\n        if first_pay is None: pre_low = min(pre_low, made)\n")
src = src.replace("    hist, paused_n = [], 0\n", "    hist, paused_n = [], 0\n    pre_low = 0.0\n    n_all = 0\n")
src = src.replace("                cash -= price(c)\n", "                cash -= price(c)\n                n_all += 1\n")
exec(src, L.__dict__)
fd = sys.argv[1]
PS._init("fut", fd)
S = PS._S["S"]
plan = sys.argv[2] if len(sys.argv) > 2 else "$1000, careful to $2,000, floor $500, Topstep at $3,000"
import engine as _E
print(plan, "| opening drive at", _E.OD_K, "ADR", flush=True)
ks = PS.starts(S, PS.FUT_FIRST, "2023-11", every=5)
R = [L.run((plan, k)) for k in ks]
print(len(R))
ev = np.array([r["evals_before"] for r in R]); lo = np.array([r["pre_low"] for r in R])
fp = [r["first_payout_month"] for r in R]
nop = sum(x == "" for x in fp); fpm = np.array([x for x in fp if x != ""], float)
print("evals before 1st payout: median", np.median(ev), "p75", np.percentile(ev,75), "p90", np.percentile(ev,90), "max", ev.max())
print("spent before 1st payout: median", -np.median(lo), "p90", -np.percentile(lo,10), "max", -lo.min())
print("no payout in 36m:", nop, " months to first payout: median", np.median(fpm), "p75", np.percentile(fpm,75), "p90", np.percentile(fpm,90), "max", fpm.max())
print("lowest overall median", np.median([r["lowest"] for r in R]), "min", min(r["lowest"] for r in R))
print("made36 check median", np.median([r["made_36"] for r in R]), "out", sum(r["out_of_money"] for r in R))
