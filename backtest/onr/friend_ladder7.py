#!/usr/bin/env python3
"""Your friend's ladder at his pace (asked Dec 1 2026): before the first payout he buys one Lucid 25K eval every 7
trading days (not K a calendar month), keeps that pace for the plan's first 9 months, and since switching the opening
drive to 0.05 ADR he says about 1% of starts restart, his cost to the first payout averages about $500 and the business
never goes below $0 after it.

usage: ONR_OD_K=0.05 python3 -I friend_ladder7.py FUT_DATA_DIR OUT_DIR [--skip-overnight] [--fix25]

friend_ladder.py's ladder ("thin" reading), with only the pace changed:
  A "7 days, first 9 months": one Lucid 25K every 7 trading days (sessions) while the plan is under 9 months old, also
    after the first payout (paid by the business then, with friend_ladder.py's $90 rule); from month 9, as before.
  B "7 days to first payout": one every 7 trading days from your pocket until the first payout; then as before.
  C "1 a month" (friend_ladder.py's K = 1), for comparison.
  P "pocket pays 7 days, 9 months" (Dec 1 2026, his reading): for the plan's first 9 months your pocket buys one Lucid
    25K every 7 trading days (about 3 a month) whatever the payouts do; the business buys no Lucid eval then (payouts
    pay only for the ladder's other steps) and cannot restart (the pocket keeps buying). From month 9, as before.
Restart as in friend_ladder.py: nothing trading and nothing affordable under the rules, so the ladder starts over from
your pocket. restarted_broke_pct counts only restarts with less than a Lucid 25K's price ($50.30) in the business: the
others had money the rules would not spend (at 50K and 150K they keep $3,000 / $5,400 on hand). Also counted: the spare cash below $0 after the first payout (his "doesn't go under 0").
--fix25 (Dec 1 2026): at the 50K and 150K stages, when the spare cash is under the $3,000 / $5,400 kept on hand, the
  business buys a 25K under the 25K rules ($90 Lucid; $225 and $500 on hand Topstep) instead of buying nothing, so a
  restart there means really broke. Runs P, A and
  H "business pays 7 days when it can, else pocket, 9 months": as P, but once the business has $90 it pays the 7-day
  Lucid 25K itself; your pocket pays only when it can't (his "$300-600, the rest is covered by the payouts").
--biz-target (with --fix25; Dec 1 2026): runs only
  G2 / G3 "pocket pays 7 days until the business has $2,000 / $3,000, 9 months": as P until the business's spare cash
    first reaches $2,000 / $3,000 after the first payout; from then on as H (the business pays the 7-day Lucid 25K when
    it has $90, the pocket only when it can't).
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
         "    K, reading, k0, *rest = args\n    pace, cap9 = (7, K == 'A') if K in ('A', 'B', 'P', 'H', 'G2', 'G3') else (None, False)\n    pocket9 = K in ('P', 'H', 'G2', 'G3')\n    latch = [False]\n    m2k, m3k = [None], [None]\n    tax_cum = [0.0]\n    pre_at = {}\n    gross, gross_at, ev_at, ev_n, ev_usd = [0.0], {}, {}, {}, {}\n    broke = []\n    own_at_fp = [None]\n    last_lu = [-10 ** 9]\n    own_total = [0.0]\n    low_up = [0.0]\n"),
        ("            if name == \"lu\" and own_month.get(m, 0) < K:\n",
         "            if name == \"lu\" and (k - last_lu[0] >= pace if pace else own_month.get(m, 0) < K):\n"),
        ("        if held and len(p.funded)",
         "        if name == \"lu\" and cap9 and mo_of(k) < 9 and k - last_lu[0] < pace:\n            return None\n        if held and len(p.funded)"),
        ("                if how == \"own\":\n",
         "                if name == \"lu\":\n                    last_lu[0] = k\n                if how == \"own\":\n                    own_total[0] += CFG[c][\"flat\"] + CFG[c][\"monthly\"]\n"),
        ("            if sp >= 0:\n                back_above = True\n",
         "            if sp >= 0:\n                back_above = True\n            if back_above:\n                low_up[0] = min(low_up[0], sp)\n            if sp >= 2000.0 and m2k[0] is None:\n                m2k[0] = mo_of(k)\n            if sp >= 3000.0 and m3k[0] is None:\n                m3k[0] = mo_of(k)\n"),
        ("        if st[\"own\"]:\n            if name",
         "        if pocket9 and name == \"lu\" and mo_of(k) < 9:\n            if k - last_lu[0] < pace:\n                return None\n            if K in BIZ_AT and not st[\"own\"] and st[\"spare\"] >= BIZ_AT[K]:\n                latch[0] = True\n            if (K == 'H' or latch[0]) and not st[\"own\"] and st[\"spare\"] >= max(90.0, CFG[LUCID[25]][\"flat\"] + CFG[LUCID[25]][\"monthly\"]):\n                return \"biz25\"\n            return \"pocket\"\n        if st[\"own\"]:\n            if name"),
        ("                c = p.cfg\n                p.evals.append",
         "                c = LUCID[25] if how == \"pocket\" else ((LUCID[25] if name == \"lu\" else TOPSTEP[25]) if how == \"biz25\" else p.cfg)\n                p.evals.append"),
        ("                st[\"spare\"] -= CFG[c][\"flat\"] + CFG[c][\"monthly\"]\n",
         "                if how == \"pocket\":\n                    own_total[0] += CFG[c][\"flat\"]\n                else:\n                    st[\"spare\"] -= CFG[c][\"flat\"] + CFG[c][\"monthly\"]\n                ev_n[c] = ev_n.get(c, 0) + 1\n                ev_usd[c] = ev_usd.get(c, 0.0) + CFG[c][\"flat\"] + CFG[c][\"monthly\"]\n"),
        ("                    st[\"spare\"] -= mm\n",
         "                    st[\"spare\"] -= mm\n                    ev_usd[c] = ev_usd.get(c, 0.0) + mm\n"),
        ("                    st[\"spare\"] += PS.SPLIT * amt * (1 - PS.TAX)\n",
         "                    st[\"spare\"] += PS.SPLIT * amt * (1 - PS.TAX)\n                    tax_cum[0] += PS.SPLIT * amt * PS.TAX\n                    gross[0] += amt\n"),
        ("                at[mo] = sp\n",
         "                at[mo] = sp\n                pre_at[mo] = sp + tax_cum[0]\n                gross_at[mo] = gross[0]\n                ev_at[mo] = sum(ev_usd.values())\n"),
        ("            if first_pay is None:\n                first_pay = mo_of(k)\n",
         "            if first_pay is None:\n                first_pay = mo_of(k)\n                own_at_fp[0] = own_total[0]\n"),
        ("        if all(p.empty() for p in (lu, ts)) and not (",
         "        if not (pocket9 and mo_of(k) < 9) and all(p.empty() for p in (lu, ts)) and not ("),
        ("            restarts += 1\n",
         "            restarts += 1\n            broke.append(st[\"spare\"] < CFG[LUCID[25]][\"flat\"])\n"),
        ("        return \"biz\" if st[\"spare\"] >= need(name, p, c) else None\n",
         "        if st[\"spare\"] >= need(name, p, c):\n            return \"biz\"\n        if FIX25 and st[\"size\"] > 25:\n            c25 = LUCID[25] if name == \"lu\" else TOPSTEP[25]\n            if c25 == \"T25\" and t25_month.get(m, 0) >= T25.PER_MONTH:\n                return None\n            pr = CFG[c25][\"flat\"] + CFG[c25][\"monthly\"] + sum(CFG[e[1]][\"monthly\"] for e in p.evals)\n            if st[\"spare\"] >= (max(90.0, pr) if name == \"lu\" else max(225.0, pr + 500.0)):\n                return \"biz25\"\n        return None\n"),
        ("    return dict(K=K,", "    return dict(**{f'gross_{mo}': round(gross_at[mo]) for mo in (12, 24, 36)}, **{f'evals_usd_{mo}': round(ev_at[mo]) for mo in (12, 24, 36)}, **{f'n_{c}': ev_n.get(c, 0) for c in ('L25f', 'L50a', 'L150f', 'T25', 'T50n', 'T150n')}, **{f'usd_{c}': round(ev_usd.get(c, 0.0)) for c in ('L25f', 'L50a', 'L150f', 'T25', 'T50n', 'T150n')}, pre_tax_12=round(pre_at[12]), pre_tax_24=round(pre_at[24]), pre_tax_36=round(pre_at[36]), biz_2000_month=m2k[0] if m2k[0] is not None else '', biz_3000_month=m3k[0] if m3k[0] is not None else '', broke_restarts=sum(broke),own_to_first_payout=round(own_at_fp[0] if own_at_fp[0] is not None else own_total[0], 2), own_total=round(own_total[0], 2), low_after_back_to_0=round(low_up[0], 2), restarts_from_month_9=sum(x >= 9 for x in restart_months), K=K,")):
    assert src.count(old) == 1, old
    src = src.replace(old, new)
FL.FIX25 = False
FL.BIZ_AT = {"G2": 2000.0, "G3": 3000.0}
exec(src, FL.__dict__)


def main(fd, out, skip_on=False, fix25=False, biz_target=False):
    FL.FIX25 = fix25
    modes = ("G2", "G3") if biz_target else ("P", "H", "A") if fix25 else ("P", "A", "B", 1)
    if skip_on:   # his funded accounts skip the overnight trade (evaluations still take it)
        for c in ("L25f", "L50a", "L150f", "T25", "T50n", "T150n"):
            PS.CFG[c]["fk"] = dict(PS.CFG[c]["fk"], legs=("pyr", "ib"))
    PS._init("fut", fd)
    S = PS._S["S"]
    ks = PS.starts(S, PS.FUT_FIRST, "2023-11", every=5)
    jobs = [(K, "thin", k) for K in modes for k in ks]
    with get_context("fork").Pool(4) as p:
        rows = p.map(FL.run, jobs, chunksize=8)
    os.makedirs(out, exist_ok=True)
    summ = []
    for K in modes:
        R = [r for r in rows if r["K"] == K]
        own = np.array([r["own_to_first_payout"] for r in R])
        tot = np.array([r["own_total"] for r in R])
        low = np.array([r["lowest_after_first_payout"] for r in R])
        t = lambda mo: np.array([r[f"made_{mo}"] for r in R])  # noqa: E731
        y = (t(12), t(24) - t(12), t(36) - t(24))
        row = dict(fix25=int(fix25), funded_overnight="skipped" if skip_on else "kept", pace={"P": "pocket pays 7 days, 9 months", "H": "business pays 7 days when it can, else pocket, 9 months", "G2": "pocket pays 7 days until the business has $2,000, 9 months", "G3": "pocket pays 7 days until the business has $3,000, 9 months", "A": "7 days, first 9 months", "B": "7 days to first payout", 1: "1 a month"}[K], drive_adr=E.OD_K,
                   starts=len(R), cost_to_first_payout_mean=round(float(own.mean())), cost_p25=round(float(np.percentile(own, 25))),
                   cost_median=round(float(np.median(own))), cost_p75=round(float(np.percentile(own, 75))),
                   cost_p90=round(float(np.percentile(own, 90))), cost_max=round(float(own.max())),
                   own_money_all_restarts_median=round(float(np.median(tot))), own_money_all_restarts_mean=round(float(tot.mean())),
                   own_money_p90=round(float(np.percentile(tot, 90))), own_money_max=round(float(tot.max())),
                   below_0_after_payout_pct=round(100 * float(np.mean(low < 0)), 1),
                   below_0_after_back_to_0_pct=round(100 * float(np.mean([r["low_after_back_to_0"] < 0 for r in R])), 1),
                   below_250_after_back_to_0_pct=round(100 * float(np.mean([r["low_after_back_to_0"] < -250 for r in R])), 1),
                   below_250_after_payout_pct=round(100 * float(np.mean(low < -250)), 1),
                   restarted_from_month_9_pct=round(100 * float(np.mean([r["restarts_from_month_9"] > 0 for r in R])), 1),
                   restarted_broke_pct=round(100 * float(np.mean([r["broke_restarts"] > 0 for r in R])), 1),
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
    main(sys.argv[1], sys.argv[2], "--skip-overnight" in sys.argv, "--fix25" in sys.argv, "--biz-target" in sys.argv)
