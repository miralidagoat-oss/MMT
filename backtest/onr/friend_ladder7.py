#!/usr/bin/env python3
"""Your friend's ladder at his pace (asked Dec 1 2026): before the first payout he buys one Lucid 25K eval every 7
trading days (not K a calendar month), keeps that pace for the plan's first 9 months, and since switching the opening
drive to 0.05 ADR he says about 1% of starts restart, his cost to the first payout averages about $500 and the business
never goes below $0 after it.

usage: ONR_OD_K=0.05 python3 -I friend_ladder7.py FUT_DATA_DIR OUT_DIR [--skip-overnight]

friend_ladder.py's ladder ("thin" reading), with only the pace changed:
  A "7 days, first 9 months": one Lucid 25K every 7 trading days (sessions) while the plan is under 9 months old, also
    after the first payout (paid by the business then, with friend_ladder.py's $90 rule); from month 9, as before.
  B "7 days to first payout": one every 7 trading days from your pocket until the first payout; then as before.
  C "1 a month" (friend_ladder.py's K = 1), for comparison.
Restart as in friend_ladder.py: nothing trading and nothing affordable under the rules, so the ladder starts over from
your pocket. Also counted: the spare cash below $0 after the first payout (his "doesn't go under 0").
--skip-overnight: his funded accounts skip the overnight trade (indicator v2.7.1's switch; evaluations keep it).
Below $0 is counted twice: after the first payout (the pocket money not yet earned back counts), and after the spare cash
has first been back at $0 or more.
Writes runs.csv and summary.csv.
"""
import csv
import inspect
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import friend_ladder as FL  # noqa: E402
import plan_search as PS  # noqa: E402
import engine as E  # noqa: E402

src = inspect.getsource(FL.run)
for old, new in (
        ("    K, reading, k0, *rest = args\n",
         "    K, reading, k0, *rest = args\n    pace, cap9 = (7, K == 'A') if K in ('A', 'B') else (None, False)\n    last_lu = [-10 ** 9]\n    own_total = [0.0]\n    low_up = [0.0]\n"),
        ("            if name == \"lu\" and own_month.get(m, 0) < K:\n",
         "            if name == \"lu\" and (k - last_lu[0] >= pace if pace else own_month.get(m, 0) < K):\n"),
        ("        if held and len(p.funded)",
         "        if name == \"lu\" and cap9 and mo_of(k) < 9 and k - last_lu[0] < pace:\n            return None\n        if held and len(p.funded)"),
        ("                if how == \"own\":\n",
         "                if name == \"lu\":\n                    last_lu[0] = k\n                if how == \"own\":\n                    own_total[0] += CFG[c][\"flat\"] + CFG[c][\"monthly\"]\n"),
        ("            if sp >= 0:\n                back_above = True\n",
         "            if sp >= 0:\n                back_above = True\n            if back_above:\n                low_up[0] = min(low_up[0], sp)\n"),
        ("    return dict(K=K,", "    return dict(own_total=round(own_total[0], 2), low_after_back_to_0=round(low_up[0], 2), restarts_from_month_9=sum(x >= 9 for x in restart_months), K=K,")):
    assert src.count(old) == 1, old
    src = src.replace(old, new)
exec(src, FL.__dict__)


def main(fd, out, skip_on=False):
    if skip_on:   # his funded accounts skip the overnight trade (evaluations still take it)
        for c in ("L25f", "L50a", "L150f", "T25", "T50n", "T150n"):
            PS.CFG[c]["fk"] = dict(PS.CFG[c]["fk"], legs=("pyr", "ib"))
    PS._init("fut", fd)
    S = PS._S["S"]
    ks = PS.starts(S, PS.FUT_FIRST, "2023-11", every=5)
    jobs = [(K, "thin", k) for K in ("A", "B", 1) for k in ks]
    with get_context("fork").Pool(4) as p:
        rows = p.map(FL.run, jobs, chunksize=8)
    os.makedirs(out, exist_ok=True)
    summ = []
    for K in ("A", "B", 1):
        R = [r for r in rows if r["K"] == K]
        own = np.array([r["own_money_before_first_payout"] for r in R])
        tot = np.array([r["own_total"] for r in R])
        low = np.array([r["lowest_after_first_payout"] for r in R])
        t = lambda mo: np.array([r[f"made_{mo}"] for r in R])  # noqa: E731
        y = (t(12), t(24) - t(12), t(36) - t(24))
        row = dict(funded_overnight="skipped" if skip_on else "kept", pace={"A": "7 days, first 9 months", "B": "7 days to first payout", 1: "1 a month"}[K], drive_adr=E.OD_K,
                   starts=len(R), cost_to_first_payout_mean=round(float(own.mean())), cost_p25=round(float(np.percentile(own, 25))),
                   cost_median=round(float(np.median(own))), cost_p75=round(float(np.percentile(own, 75))),
                   cost_p90=round(float(np.percentile(own, 90))), cost_max=round(float(own.max())),
                   own_money_all_restarts_median=round(float(np.median(tot))), own_money_all_restarts_mean=round(float(tot.mean())),
                   below_0_after_payout_pct=round(100 * float(np.mean(low < 0)), 1),
                   below_0_after_back_to_0_pct=round(100 * float(np.mean([r["low_after_back_to_0"] < 0 for r in R])), 1),
                   below_250_after_back_to_0_pct=round(100 * float(np.mean([r["low_after_back_to_0"] < -250 for r in R])), 1),
                   below_250_after_payout_pct=round(100 * float(np.mean(low < -250)), 1),
                   restarted_from_month_9_pct=round(100 * float(np.mean([r["restarts_from_month_9"] > 0 for r in R])), 1),
                   restarted_pct=round(100 * float(np.mean([r["restarts"] > 0 for r in R])), 1),
                   first_payout_month_median=float(np.median([r["first_payout_month"] for r in R if r["first_payout_month"] != ""])))
        for i, v in enumerate(y, 1):
            row.update({f"y{i}_median": round(float(np.median(v))), f"y{i}_p25": round(float(np.percentile(v, 25))),
                        f"y{i}_p75": round(float(np.percentile(v, 75)))})
        T = t(36)
        row.update(total36_median=round(float(np.median(T))), total36_p25=round(float(np.percentile(T, 25))),
                   total36_p10=round(float(np.percentile(T, 10))))
        summ.append(row)
        print(row, flush=True)
    FL.write(os.path.join(out, "runs.csv"), rows)
    FL.write(os.path.join(out, "summary.csv"), summ)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], "--skip-overnight" in sys.argv)
