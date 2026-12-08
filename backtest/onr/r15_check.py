#!/usr/bin/env python3
"""Round 15's independent check: every net-a-year figure of r15_tests.py's topstep_dll.csv and longs_pools.csv (as
built and funded long only) recomputed from the pools' event lists with cash code written apart from
topstep_sim.cash_flows / summarise_run: calendar dates through datetime, the Topstep Combine's monthly price (No
Activation Fee path, $95 at 50K, $229 at 150K) charged on its first session and on the first session on or after every
30 calendar days while it is open, Lucid's flat $88.20 per evaluation, 90% of every payout; net a year = the window's
cash / its length in years (365.25 days).

usage: ONR_OD_K=0.05 python3 -I r15_check.py FUT_DATA_DIR RESULTS_DIR      (RESULTS_DIR: r15_tests.py's OUT_DIR)
"""
import csv
import datetime as dt
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import r15_tests as R  # noqa: E402  (its settings: the variants' evaluation and funded keyword arguments)
import research4 as R4  # noqa: E402
import topstep_sim as T  # noqa: E402

START = {"5y": dt.date(2021, 11, 15), "all": dt.date(2019, 1, 1)}
PRICE = {50: 95.0, 150: 229.0}


def main(fd, out):
    S = T.load("fut", fd)
    n = len(S.days)
    day = [dt.date(1970, 1, 1) + dt.timedelta(days=int(d)) for d in S.days]

    def net_year(ev, k0, firm, size, window):
        cash, end = {}, {}
        for k, kind, aid, v in ev:
            if kind in ("pass", "fail"):
                end[aid] = k
        for k, kind, aid, v in ev:
            if kind == "payout":
                cash[k] = cash.get(k, 0.0) + 0.9 * v
            elif kind == "buy" and firm == "lucid":
                cash[k] = cash.get(k, 0.0) - 88.20
            elif kind == "buy":
                last = end.get(aid, n - 1)
                j = 0
                while day[k] + dt.timedelta(days=30 * j) <= day[last]:
                    due = day[k] + dt.timedelta(days=30 * j)
                    kc = min(next(i for i in range(k, n) if day[i] >= due), last)
                    cash[kc] = cash.get(kc, 0.0) - PRICE[size]
                    j += 1
        ks = [k for k in range(k0, n) if day[k] >= START[window]]
        inside = set(ks)
        return sum(v for k, v in cash.items() if k in inside) / ((day[ks[-1]] - day[ks[0]]).days / 365.25)

    res = {}
    for firm, size, var in (("ts", 50, "base"), ("ts", 50, "dll"), ("ts", 150, "base"), ("ts", 150, "dll"),
                            ("lucid", 50, "base"), ("lucid", 50, "long_f"), ("ts", 50, "long_f")):
        for window in ("5y", "all"):
            for slip in R.SLIPS:
                ms = []
                for off in T.OFF:
                    k0 = T.start_k(S, window, off)
                    ek, fk, _ = R.kwargs(firm, size, slip, var)
                    ms.append(net_year(R4.sim_pool(S, 5, 10, k0, n, ek, fk), k0, firm, size, window))
                res[(firm, size, var, window, slip)] = float(np.mean(ms))
                print(f"{firm} {size}K {var:>6} {window:>3} {int(slip / R.TICK)} tick: ${res[(firm, size, var, window, slip)]:,.0f} a year",
                      flush=True)
    nchk = 0
    for r in csv.DictReader(open(os.path.join(out, "topstep_dll.csv"))):
        key = ("ts", int(r["size"][:-1]), r["variant"], r["window"], R.TICK * int(r["slip_ticks"]))
        assert abs(round(res[key]) - int(r["net_per_year_usd"])) <= 1, (key, res[key], r["net_per_year_usd"])
        nchk += 1
    for r in csv.DictReader(open(os.path.join(out, "longs_pools.csv"))):
        firm, s = ("lucid" if r["pool"].startswith("Lucid") else "ts"), R.TICK * int(r["slip_ticks"])
        assert abs(round(res[(firm, 50, "base", r["window"], s)]) - int(r["base_net_per_year_usd"])) <= 1
        assert abs(round(res[(firm, 50, "long_f", r["window"], s)]) - int(r["long_funded_net_per_year_usd"])) <= 1
        nchk += 2
    print(f"independent check passed: {nchk} net-a-year figures of topstep_dll.csv and longs_pools.csv equal the "
          f"separately written cash calculation within $1")


if __name__ == "__main__":
    main(*sys.argv[1:3])
