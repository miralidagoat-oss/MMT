#!/usr/bin/env python3
"""Second calculation of startbig.py's summaries, from its runs with pandas, plus three consistency checks.

usage: python3 -I startbig_check.py OUT_DIR [SLIP_TICKS ...]      (default 0.75; reads runs_slip{T}.csv or .csv.gz)

1. Every summary column recomputed from runs_slip{T}.csv with pandas (not startbig.py's numpy code): must match.
2. Year 3 is the same calendar year in every way of a start (all start on the same day). By then the ladder has reached
   its Topstep 150K step (in most starts), so a 150K start's year 3 should be close to the ladder's: start-by-start
   median difference and correlation printed (a large gap would mean the start-up path left something behind).
3. Money never appears from nowhere: in every run the business's cash at month 36 is at most the start cash plus 63% of
   the payouts (90% split x 70% after tax), and the pocket is used only after a restart in the 50K / 150K starts.
"""
import os
import sys

import pandas as pd


def main(out, slips):
    for t in slips:
        rp = f"{out}/runs_slip{t}.csv"
        R = pd.read_csv(rp if os.path.exists(rp) else rp + ".gz")   # committed gzipped (gzip -n)
        S = pd.read_csv(f"{out}/summary_slip{t}.csv")
        n_bad = 0
        for _, s in S.iterrows():
            g = R[R["way"] == s["way"]].copy()
            assert len(g) == 205, (s["way"], len(g))
            cash = float(s["start_cash"])
            for m in (6, 12, 24, 36):
                g[f"m{m}"] = g[f"made_{m}"] - cash - g[f"own_{m}"]
            y1, y2, y3 = g["m12"], g["m24"] - g["m12"], g["m36"] - g["m24"]
            drop = (cash - g["low_cash"]).clip(lower=0)
            mine = {
                "you put in median": (cash + g["own_money"]).quantile(0.5),
                "you put in max": (cash + g["own_money"]).max(),
                "months 1-6 median": g["m6"].quantile(0.5), "months 7-12 median": (g["m12"] - g["m6"]).quantile(0.5),
                "y1 median": y1.quantile(0.5), "y1 p10": y1.quantile(0.1), "y1 p90": y1.quantile(0.9),
                "y2 median": y2.quantile(0.5), "y2 p10": y2.quantile(0.1),
                "y3 median": y3.quantile(0.5), "y3 p10": y3.quantile(0.1),
                "3y median": g["m36"].quantile(0.5), "3y p10": g["m36"].quantile(0.1), "3y worst": g["m36"].min(),
                "3y lost money (starts)": (g["m36"] < 0).sum(), "y1 lost money (starts)": (y1 < 0).sum(),
                "first payout month median": g["first_payout_month"].median(),
                "deepest fall below start cash median": drop.quantile(0.5),
                "deepest fall below start cash p90": drop.quantile(0.9),
                "deepest fall below start cash max": drop.max(),
                "broke pct": 100 * (g["broke_restarts"] > 0).mean(), "any restart pct": 100 * (g["restarts"] > 0).mean(),
            }
            for c, v in mine.items():
                tol = 0.051 if c in ("broke pct", "any restart pct", "first payout month median") else 1.0
                if abs(float(s[c]) - float(v)) > tol:
                    n_bad += 1
                    print("MISMATCH", t, s["way"], c, s[c], v)
            big = g["start_size"] > 25
            assert ((g["restarts"] > 0) | (g["own_money"] == 0) | ~big).all(), s["way"]
            assert (g["made_36"] <= cash + 0.63 * g["gross_36"] + 2).all(), s["way"]
        assert n_bad == 0, f"{n_bad} mismatches at {t}"
        print(f"slip {t}: every summary column of {len(S)} ways matches a pandas recomputation; cash bounds hold")
        lad = R[R["start_size"] == 25].set_index("start")
        y3l = lad["made_36"] - lad["made_24"] - (lad["own_36"] - lad["own_24"])
        at150 = lad["month_topstep_150k"].notna() & (lad["month_topstep_150k"] <= 24)
        for way in [w for w in S["way"] if w.startswith("150K")]:
            b = R[R["way"] == way].set_index("start")
            y3b = b["made_36"] - b["made_24"] - (b["own_36"] - b["own_24"])
            d = (y3b - y3l)[at150]
            print(f"  year 3, {way} vs the ladder (the {int(at150.sum())} starts where the ladder was at Topstep 150K "
                  f"by month 24): median difference {d.median():+,.0f}, correlation {y3b[at150].corr(y3l[at150]):.2f}, "
                  f"typical {y3b[at150].median():,.0f} vs {y3l[at150].median():,.0f}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:] or ["0.75"])
