#!/usr/bin/env python3
"""Round 47 follow-up (information, Dec 13 2026): how long did dips like the current one last before?

From round 47's saved results (no new backtest):
- evaluations: once 15 starts in a row had failed, how many more failed before a start passed;
- the trades: once a drawdown was still under its high 13 sessions on, how many more sessions to a new high.

usage: python3 -I r47_wait.py RESULTS_R47_DIR
"""
import csv
import os
import sys

import numpy as np

NAMES = ("CFD 2011-16", "NQ 2017-19", "MNQ 2019-26")
RUN_NOW, SINCE_NOW, FEE = 15, 13, 50.30           # current run of failed starts; sessions since the trades' high; your 25K price


def q(v, p):
    return float(np.percentile(v, p)) if v else float("nan")


def main(d):
    ev = list(csv.DictReader(open(os.path.join(d, "evaluations.csv"))))
    ds = list(csv.DictReader(open(os.path.join(d, "daily_series.csv"))))
    lines = ["Round 47 follow-up (information): how long dips like the current one lasted before", ""]
    extra_all = []
    lines.append(f"Evaluations: runs that reached {RUN_NOW} failed starts in a row, and how many more failed before a start passed")
    for nm in NAMES:
        res = [r["result"] for r in ev if r["period"] == nm and r["result"] != "open"]
        runs, cur = [], 0
        for r in res:
            if r == "fail":
                cur += 1
            else:
                if cur:
                    runs.append(cur)
                cur = 0
        if cur and nm != "MNQ 2019-26":            # the MNQ file's last run is the current one: left out
            runs.append(cur)
        ex = [r - RUN_NOW for r in runs if r >= RUN_NOW]
        extra_all += ex
        lines.append(f"  {nm}: {len(ex)} runs; more failed starts: median {q(ex, 50):.0f}, 75th percentile {q(ex, 75):.0f}, "
                     f"90th {q(ex, 90):.0f}, most {max(ex)}")
    ex = extra_all
    within = {k: sum(e < k for e in ex) / len(ex) for k in (5, 10, 20)}
    lines.append(f"  pooled: {len(ex)} runs; more failed starts: median {q(ex, 50):.0f}, 75th {q(ex, 75):.0f}, 90th "
                 f"{q(ex, 90):.0f}, most {max(ex)}; a passing start came within the next 5 starts in {100 * within[5]:.0f}% "
                 f"of runs, within 10 in {100 * within[10]:.0f}%, within 20 in {100 * within[20]:.0f}%")
    lines.append(f"  at ${FEE:.2f} a 25K evaluation: the {RUN_NOW} failed so far cost ${RUN_NOW * FEE:,.2f}; the median run's "
                 f"more would cost ${q(ex, 50) * FEE:,.2f}, the 90th percentile's ${q(ex, 90) * FEE:,.2f}, the longest's "
                 f"${max(ex) * FEE:,.2f}")
    lines.append("")
    lines.append(f"The trades (book's three legs at 1 MNQ): drawdowns still under their high {SINCE_NOW} sessions on, and "
                 f"how many more sessions to a new high")
    rem_all = []
    for nm in NAMES:
        x = np.array([float(r["all_three"]) for r in ds if r["period"] == nm])
        c = np.concatenate([[0.0], np.cumsum(x)])
        peak, pi, rem = c[0], 0, []
        for i in range(1, len(c)):
            if c[i] >= peak:
                if i - pi > SINCE_NOW:                 # under water at least SINCE_NOW sessions after the high
                    rem.append(i - pi - SINCE_NOW)
                peak, pi = c[i], i
        rem_all += rem
        lines.append(f"  {nm}: {len(rem)} drawdowns; more sessions to a new high: median {q(rem, 50):.0f}, 75th "
                     f"{q(rem, 75):.0f}, 90th {q(rem, 90):.0f}, most {max(rem)}")
    rem = rem_all
    within = {k: sum(e <= k for e in rem) / len(rem) for k in (10, 20, 60)}
    lines.append(f"  pooled: {len(rem)} drawdowns; median {q(rem, 50):.0f}, 75th {q(rem, 75):.0f}, 90th {q(rem, 90):.0f}, "
                 f"most {max(rem)}; a new high within 10 more sessions in {100 * within[10]:.0f}%, within 20 in "
                 f"{100 * within[20]:.0f}%, within 60 in {100 * within[60]:.0f}%")
    lines.append("")
    lines.append("Evaluations, year by year: runs of failed starts in a row by the year they began (10+, 15+, 20+, 30+; the "
                 "longest); the MNQ file's run going on at its end is shown apart")
    for nm in NAMES:
        fin = [(r["start"], r["result"]) for r in ev if r["period"] == nm and r["result"] != "open"]
        runs, cur, first = [], 0, None
        for dd, r in fin:
            if r == "fail":
                first = dd if cur == 0 else first
                cur += 1
            else:
                if cur:
                    runs.append((first, cur))
                cur = 0
        if cur:
            if nm == "MNQ 2019-26":
                lines.append(f"  {nm}: the run going on at the end began {first} ({cur} failed starts so far)")
            else:
                runs.append((first, cur))
        for y in sorted({dd[:4] for dd, _ in fin}):
            rs = [n for f, n in runs if f[:4] == y]
            lines.append(f"  {nm} {y}: {sum(1 for dd, _ in fin if dd[:4] == y)} starts; runs of 10+ {sum(n >= 10 for n in rs)}, "
                         f"15+ {sum(n >= 15 for n in rs)}, 20+ {sum(n >= 20 for n in rs)}, 30+ {sum(n >= 30 for n in rs)}; "
                         f"longest {max(rs) if rs else 0}")
    txt = "\n".join(lines) + "\n"
    open(os.path.join(d, "waiting.txt"), "w").write(txt)
    print(txt, end="")


if __name__ == "__main__":
    main(sys.argv[1])
