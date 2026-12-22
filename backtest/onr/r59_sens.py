#!/usr/bin/env python3
"""Round 59, after the test: routes B (the portfolio) and W (the walk-forward) again without what turned out not to be tradable:
the grids' opposites (they need fills a grid of resting orders does not get) and silver at 18:00-19:00 (a quirk of the spot quotes).
usage: r59_sens.py RUNS_DIR RESULTS_DIR"""
import json
import os
import sys
from math import sqrt

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r59_lib as L  # noqa: E402
import r59_test as T  # noqa: E402

P = json.load(open(os.path.join(T.RES, "picks.json")))
grid = lambda mk, key: "grid" in key[1]                                      # noqa: E731
silver = lambda mk, key: mk == "SI" and ("18:00-19:00" in key[1])            # noqa: E731
gold = lambda mk, key: mk == "GC" and "time range" in key[1]                 # noqa: E731
SETS = (("as tested", None), ("without the grids", grid), ("without the grids and silver 18-19", lambda m, k: grid(m, k) or silver(m, k)),
        ("without the grids, silver 18-19 and gold's time range", lambda m, k: grid(m, k) or silver(m, k) or gold(m, k)),
        ("Nasdaq and S&P only, without the grids", lambda m, k: grid(m, k) or m not in ("NQ", "ES")))
out = []


def say(s=""):
    print(s, flush=True)
    out.append(s)


def yr(x, d):
    return ", ".join(f"{y} {x[L.years(d) == y].sum() / x.std() / sqrt(252):+.2f}" for y in range(2023, 2027))


say("Route B: the portfolio of the 299 rules, 2023-26 (t of the excess over the drift / after costs; by year in standard deviations)")
for nm, ban in SETS:
    pk = [p for p in P["B"] if ban is None or not ban(p["market"], tuple(p["key"]))]
    d, x, n = T.blend(pk, T.A0, T.B0)
    say(f"  {nm:55s} {len(pk):3d} rules: t {float(L.tstat(x)):5.2f} / {float(L.tstat(n)):5.2f};  {yr(n, d)}")
say("\nRoute W: every January the 20 best of the last 4 years, traded for a year")
for nm, ban in SETS:
    W = T.walk(ban=ban)
    x, n = np.concatenate([w[2] for w in W]), np.concatenate([w[3] for w in W])
    y = np.concatenate([np.full(len(w[2]), w[0]) for w in W])
    q = y >= 2023
    say(f"  {nm:55s} 2015-26 t {float(L.tstat(x)):5.2f} / {float(L.tstat(n)):5.2f};  2023-26 t {float(L.tstat(x[q])):5.2f} / {float(L.tstat(n[q])):5.2f};  "
        + ", ".join(f"{w[0]} {float(L.tstat(w[3])):+.2f}" for w in W))
    if ban is not None and nm == SETS[2][0]:
        for w in W[-4:]:
            say(f"      {w[0]}: " + "; ".join(f"{p['market']} {p['key'][1]} [{p['key'][3]}]{'' if p['side'] > 0 else ' OPPOSITE'}" for p in w[4][:8]) + " ...")
open(os.path.join(T.RES, "sensitivity.txt"), "w").write("\n".join(out) + "\n")
