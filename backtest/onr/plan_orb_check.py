#!/usr/bin/env python3
"""Independent check of plan_orb.py's results: recompute every summary column from runs_slip{T}.csv with pandas (not
plan_orb.py's own code) and compare; check that each variant equals its base, start by start, before the plan step
where they differ; and print the start-by-start comparisons the indicator's v2.7.6 texts quote.

usage: python3 -I plan_orb_check.py RESULTS_DIR TICKS...     (e.g. results_mnq_dec2/results_plan_orb 0 0.75 1)
"""
import sys

import pandas as pd

R = sys.argv[1]
PUB = "published: Lucid 50K add-on, no ORB"
L40 = "Lucid 50K 40% rule, no ORB"
EDITIONS = {   # edition: (its defaults, the same plan without the ORB leg, with the range rule, ORB on everywhere)
    "main (40% rule)": ("Lucid 50K 40% + ORB on Auto", L40,
                        "Main edition's defaults: 40% rule + ORB on Auto + range rule",
                        "Lucid 50K 40% + ORB in every funded account from the start"),
    "add-on": ("ORB on Auto (Topstep 50K/150K from the 150K step)", PUB,
               "Add-on edition's defaults: add-on + ORB on Auto + range rule",
               "ORB in every funded account from the start"),
}
ORDER = ["month_biz_2000", "month_topstep_25k", "month_reserve_evals", "month_lucid_50k", "month_topstep_50k",
         "month_lucid_150k", "month_topstep_150k"]
SAME_BEFORE = [("Range rule at the Topstep 150K step, no ORB", PUB, "month_topstep_150k"),
               ("ORB on Auto (Topstep 50K/150K from the 150K step)", PUB, "month_topstep_150k"),
               ("Add-on edition's defaults: add-on + ORB on Auto + range rule", PUB, "month_topstep_150k"),
               ("Lucid 50K 40% + range rule, no ORB", L40, "month_topstep_150k"),
               ("Lucid 50K 40% + ORB on Auto", L40, "month_topstep_150k"),
               ("Main edition's defaults: 40% rule + ORB on Auto + range rule", L40, "month_topstep_150k"),
               ("Lucid 50K 40% + ORB on Auto", "ORB on Auto (Topstep 50K/150K from the 150K step)", "month_lucid_50k"),
               (L40, PUB, "month_lucid_50k")]


def by_start(runs, v):
    g = runs[runs.variant == v].set_index("start")
    assert len(g) == 205 and g.index.is_unique, (v, len(g))
    return g


def change(runs, a, b):
    """Start by start, 3 years after tax: variant a minus variant b."""
    A = by_start(runs, a)
    return A.made_36 - by_start(runs, b).reindex(A.index).made_36


for t in sys.argv[2:]:
    runs = pd.read_csv(f"{R}/runs_slip{t}.csv", dtype={"start": str})
    summ = pd.read_csv(f"{R}/summary_slip{t}.csv")
    print(f"\n=== slip {t} ticks: {len(runs)} rows, {runs.variant.nunique()} variants")
    need = ["made_12", "made_24", "made_36", "pre_tax_36", "pre_tax_18", "own_18", "own_money", "broke_restarts",
            "restarts", "evals_36"]
    blanks = {c: int(runs[c].isna().sum()) for c in need}
    assert not any(blanks.values()), blanks
    # 1. every summary column, recomputed
    bad = 0
    for _, s in summ.iterrows():
        g = runs[runs.variant == s["variant"]]
        assert len(g) == 205 and g.start.is_unique, (s["variant"], len(g))
        m36 = g.made_36.astype(float)
        pre18 = g.pre_tax_18 - g.own_18
        m18 = pre18 - 0.3 * pre18.clip(lower=0)
        h = g[g.start >= "2022-12-01"]
        mine = {
            "3y after tax median": m36.median(), "3y after tax p10": m36.quantile(0.1),
            "3y after tax p90": m36.quantile(0.9), "y1 median": g.made_12.median(),
            "y2 median": (g.made_24 - g.made_12).median(), "y3 median": (g.made_36 - g.made_24).median(),
            "3y before tax median": g.pre_tax_36.median(),
            "broke pct": 100 * (g.broke_restarts > 0).mean(), "any restart pct": 100 * (g.restarts > 0).mean(),
            "pocket median": g.own_money.median(), "pocket p90": g.own_money.quantile(0.9),
            "first payout month median": g.first_payout_month.dropna().median(),
            "month 18 after tax median": m18.median(), "month 18 reach 35k pct": 100 * (m18 >= 35000).mean(),
            "held-out starts": len(h), "held-out 3y after tax median": h.made_36.median(),
            "held-out broke pct": 100 * (h.broke_restarts > 0).mean(),
            "evals bought 3y median (usd)": g.evals_36.median(),
        }
        for c, v in mine.items():
            tol = 0.051 if ("pct" in c or "month median" in c) else 0.5
            if abs(float(s[c]) - v) > tol + 1e-9:
                bad += 1
                print("MISMATCH", s["variant"], c, s[c], v)
        d = change(runs, s["variant"], PUB)
        print(f"  {s['variant'][:62]:62s} median ${m36.median():>9,.0f}  p10 ${m36.quantile(0.1):>9,.0f}  broke "
              f"{mine['broke pct']:4.1f}%  vs published: better in {int((d > 0.5).sum()):3d}, worse in "
              f"{int((d < -0.5).sum()):3d}, median change ${d.median():>+8,.0f}")
    print(f"slip {t}: summary columns recomputed independently:", "all match" if bad == 0 else f"{bad} MISMATCHES")
    assert bad == 0
    # 2. a variant that differs from its base only from a plan step on equals it before that step, start by start:
    # the step months up to that step, the cash levels reached before it and every 12/18/24/36-month reading before it
    LV = [c for c in runs.columns if c.startswith("cash_") and c.endswith("_month")]
    for a, b, col in SAME_BEFORE:
        A, B = by_start(runs, a), by_start(runs, b).reindex(by_start(runs, a).index)
        n_cells = bad_starts = 0
        for s in A.index:
            step = float(B.at[s, col])
            chk = ORDER[:ORDER.index(col) + 1] + [c for c in LV if pd.notna(B.at[s, c]) and float(B.at[s, c]) < step]
            for mo in (12, 18, 24, 36):
                if mo < step:
                    chk += [f"made_{mo}", f"pre_tax_{mo}", f"gross_{mo}", f"evals_{mo}", f"own_{mo}"]
            n_cells += len(chk)
            bad_starts += any(str(A.at[s, c]) != str(B.at[s, c]) for c in chk)
        print(f"  '{a[:60]}' = '{b[:45]}' before {col[6:]}: {205 - bad_starts} of 205 starts ({n_cells} cells)")
        assert bad_starts == 0, (a, b)
    # 3. the comparisons the indicator quotes, start by start
    for ed, (E, base, rng, everywhere) in EDITIONS.items():
        d = change(runs, E, base)
        r = change(runs, rng, E)
        up, down = r[r > 0.5], r[r < -0.5]
        bE, bB, bA = (100 * (by_start(runs, v).broke_restarts > 0).mean() for v in (E, base, everywhere))
        print(f"  {ed} edition: ORB leg on Auto vs the same plan without it: better in {int((d > 0.5).sum())} of 205, "
              f"median ${d.median():+,.0f}, mean ${d.mean():+,.0f}; broke {bE:.1f}% vs {bB:.1f}%, ORB in every funded "
              f"account {bA:.1f}%")
        print(f"  {ed} edition: range rule added to its defaults: changed {len(up) + len(down)} of 205 starts, "
              f"{len(up)} up (median ${up.median():+,.0f}), {len(down)} down, {int((r < -10000).sum())} by more than "
              f"$10k (worst ${r.min():+,.0f}, start {r.idxmin()}), {int((r > 10000).sum())} up by more than $10k; "
              f"mean ${r.mean():+,.0f}")
        A = by_start(runs, rng)
        reached = A.index[A.month_topstep_150k.notna()]
        B = by_start(runs, E)
        worst = r.sort_values().index[:4]
        print(f"      {len(reached)} starts reached the 150K step; 150K Combines bought, median a start: "
              f"{A.loc[reached, 'n_T150n'].median():.0f} with the rule, {B.loc[reached, 'n_T150n'].median():.0f} "
              f"without; in the worst four {list(A.loc[worst, 'n_T150n'])} with, {list(B.loc[worst, 'n_T150n'])} without")
    lu = change(runs, "Lucid 50K 40% + ORB on Auto", "ORB on Auto (Topstep 50K/150K from the 150K step)")
    print(f"  Lucid 50K 40% rule vs add-on, both with the ORB leg on Auto: 40% better in {int((lu > 0.5).sum())}, "
          f"add-on better in {int((lu < -0.5).sum())}, median ${lu.median():+,.0f}, mean ${lu.mean():+,.0f}")
