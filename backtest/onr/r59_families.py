#!/usr/bin/env python3
"""Round 59: the 683 strategies counted by family (results_r59/strategies.csv -> families.csv, families.txt).

usage: python3 r59_families.py results_mnq_dec2/results_r59
The columns are read by position, because two pairs of them share a name."""
import collections
import csv
import os
import sys

out = sys.argv[1]
R = list(csv.reader(open(os.path.join(out, "strategies.csv"))))[1:]
fam = collections.defaultdict(list)
for r in R:
    fam[r[1]].append(r)
num = lambda x: float(x) if x not in ("", "nan") else float("nan")
rows, T = [], [0] * 7
for k, v in sorted(fam.items(), key=lambda z: (-len(z[1]), z[0])):
    a = [num(r[9]) > 0 for r in v]                          # pooled over markets and bar sizes, after costs, 2011-22
    b = [num(r[10]) > 0 for r in v]                         # 2023-26
    x = [num(r[7]) >= 1.65 for r in v]                      # beats holding the same side, 2011-22
    y = [num(r[8]) >= 1.65 for r in v]
    c = [len(v), sum(int(r[2]) for r in v), sum(a), sum(b), sum(p and q for p, q in zip(a, b)), sum(x), sum(y)]
    rows.append([k] + c)
    T = [p + q for p, q in zip(T, c)]
assert T[0] == 683 and T[1] == 24730, T
assert not any(num(r[7]) >= 1.65 and num(r[8]) >= 1.65 for r in R)
head = ["family", "strategies", "versions", "made_money_2011_22", "made_money_2023_26", "made_money_both", "beat_drift_2011_22", "beat_drift_2023_26"]
with open(os.path.join(out, "families.csv"), "w", newline="") as f:
    csv.writer(f).writerows([head] + rows + [["all"] + T])
with open(os.path.join(out, "families.txt"), "w") as f:
    f.write("Round 59 by family: how many strategies made money after costs, each averaged over its markets, bar sizes and best exit;\n"
            "'beat' = t of 1.65 or more against holding the same side as long\n")
    f.write(f"{'family':34s}{'strategies':>11s}{'versions':>9s}{'2011-22':>9s}{'2023-26':>9s}{'both':>6s} | beat 2011-22, 2023-26, both\n")
    for r in rows + [["all"] + T]:
        f.write(f"{r[0]:34s}{r[1]:11d}{r[2]:9,d}{r[3]:9d}{r[4]:9d}{r[5]:6d} | {r[6]:12d}{r[7]:9d}{0:6d}\n")
print(open(os.path.join(out, "families.txt")).read())
