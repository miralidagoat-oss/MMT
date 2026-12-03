#!/usr/bin/env python3
"""ledger_sum.py: month figures rebuilt from ledger_check.py's cash ledger by calendar day (asked Dec 3 2026).

usage: python3 -I ledger_sum.py results_ledger/ledger_blind_off_runs.csv

Before tax at day t = 90% of every payout requested by day t - every eval bought (business and pocket) - every monthly
eval fee. After tax = before tax less 30% when it is above $0. Paid-out cash only: profit still sitting in funded
accounts is shown apart ("funded_open", the sum of the funded accounts' P&L above $0 that day, not yet requested).
"""
import csv
import json
import sys

import numpy as np

SPLIT, TAX = 0.9, 0.30


def cum(led, s0, t):
    pay = ev = own = fee = 0.0
    for d, kind, x in led:
        if d - s0 > t:
            continue
        if kind == "payout":
            pay += x
        elif kind == "biz_eval":
            ev += x
        elif kind == "pocket":
            own += x
        elif kind == "fee":
            fee += x
    return SPLIT * pay - ev - own - fee, own


def main(path):
    csv.field_size_limit(10 ** 9)
    R = list(csv.DictReader(open(path)))
    s0s = [int(np.datetime64(r["start"], "D").astype(int)) for r in R]
    leds = [json.loads(r["ledger"]) for r in R]
    # 1) the ladder's own month 18 (sessions within 547.92 days) against the ledger at 547 days
    diff = [abs(cum(l, s, 547)[0] - (float(r["pre_tax_18"]) - float(r["own_18"]))) for r, l, s in zip(R, leds, s0s)]
    print(f"ledger vs ladder at month 18: {sum(x < 1.5 for x in diff)} of {len(R)} within $1.50, largest gap ${max(diff):,.2f}")
    print("months | before tax median (p10-p90) | after tax median | >= $35k after tax | >= $45k after tax | pocket")
    for label, t in (("12", 365), ("15", 456), ("18 (547 days)", 547), ("Jun 30 2028 from Dec 8 2026 (570 days)", 570),
                     ("21", 639), ("24", 730)):
        v = np.array([cum(l, s, t) for l, s in zip(leds, s0s)])
        pre, own = v[:, 0], v[:, 1]
        aft = pre - TAX * np.maximum(pre, 0.0)
        print(f"{label}: ${np.median(pre):,.0f} (${np.percentile(pre, 10):,.0f}-${np.percentile(pre, 90):,.0f}) | "
              f"${np.median(aft):,.0f} | {100 * np.mean(aft >= 35000):.1f}% | {100 * np.mean(aft >= 45000):.1f}% | "
              f"${np.median(own):,.0f}")
    fo = np.array([json.loads(r["funded_open"]).get("570", np.nan) for r in R], dtype=float)
    v = np.array([cum(l, s, 570)[0] for l, s in zip(leds, s0s)])
    aft = v - TAX * np.maximum(v, 0.0)
    both = aft + 0.9 * (1 - TAX) * np.nan_to_num(fo)
    print(f"day 570: profit sitting in funded accounts, not paid out: median ${np.nanmedian(fo):,.0f}; "
          f"if all of it were paid out (90%, then 30% tax): median ${np.median(both):,.0f}, "
          f">= $35k {100 * np.mean(both >= 35000):.1f}%, >= $45k {100 * np.mean(both >= 45000):.1f}%")
    by = {}
    for r, x in zip(R, aft):
        by.setdefault(r["start"][:7], []).append(x)
    for m in sorted(by):
        x = np.array(by[m])
        print(f"  start {m}: {len(x)} starts, day 570 after tax median ${np.median(x):,.0f}, >= $35k {100 * np.mean(x >= 35000):.0f}%")


if __name__ == "__main__":
    main(sys.argv[1])
