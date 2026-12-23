#!/usr/bin/env python3
"""Website v39 (Dec 3 2026): every CSV file the site attaches, at drive 0.05 on the user's original MNQ and S&P 500
futures files, for indicator v2.7.6 and its plan.

usage: python3 -I site_v39.py OUT_DIR
Built here (the plan tab and the two research tables the site keeps):
  plan_v39.csv        your plan (backtest/onr/plan_orb.py, results_mnq_dec2/results_plan_orb): each of its 13 versions
                      at 0, 0.75 and 1 tick of slippage on every fill, 205 starts every 5 sessions Dec 2019 - Nov 2023,
                      36 months each; the summary_slip*.csv columns and the most pocket money a start needed
  plan_v39_pairs.csv  start-by-start comparisons of two versions (3 years after tax, version a minus version b)
  plan_v39_steps.csv  when each plan step and spare-cash level came (months after the start), both editions' defaults
  v27_sizes.csv       the ORB leg at each Topstep size (r7_v27.py, results_r7_k05; as site_r8.py's)
  alarm_settings.csv  the live alarm bands for each setting (r7_skip.py, results_r7_k05; as site_r8.py's)
Copied unchanged (live_rule with an id column): every other dataset, from the drive-0.05 result folders in SOURCES
(stress_pairs.csv: stress_pairs.py, the 2x-commission + 1-tick stress test on the same 5 start dates at both firms;
ladder8.csv: friend_ladder8.py's summary, the plan as published Dec 1 and its Tradeify / 38% tax / withdrawal versions).
Checks: every published summary figure is recomputed from the runs; the figures indicator v2.7.6 quotes (YOUR PLAN, the
ORB leg's and the PLAN box's tooltips) and its alarm-band arrays are read from both Pine files and must equal these
files' values as the indicator rounds them.
"""
import csv
import io
import os
import re
import shutil
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results_mnq_dec2")
PO = os.path.join(RES, "results_plan_orb")
R7 = os.path.join(RES, "results_r7_k05")
PINE = {e: open(os.path.join(HERE, "..", "..", "indicators", "legacy", f), encoding="utf-8").read()      # v39 shows v2.7.6, retired by v2.8
        for e, f in (("main", "onr_book_v2.7.6.pine"), ("addon", "onr_book_addon50_v2.7.6.pine"))}
SLIPS = (("0", "No slippage"), ("0.75", "0.75 tick on every fill"), ("1", "1 tick on every fill"))

# version key, plan_orb.py's name, label, Lucid 50K rule, the ORB leg, the 150K / 50K range rule, shown in the page's table
VERSIONS = (
    ("main", "Lucid 50K 40% + ORB on Auto",
     "Your plan, main edition: Lucid 50K on the 40% rule, ORB leg on Auto (v2.7.6 defaults)", "40% rule", "on Auto", "no", 1),
    ("addon", "ORB on Auto (Topstep 50K/150K from the 150K step)",
     "Add-on edition: Lucid 50K with the add-on, ORB leg on Auto (v2.7.6 defaults)", "add-on", "on Auto", "no", 1),
    ("main-noorb", "Lucid 50K 40% rule, no ORB", "40% rule, without the ORB leg", "40% rule", "off", "no", 1),
    ("addon-noorb", "published: Lucid 50K add-on, no ORB", "Add-on, without the ORB leg (the plan as published Dec 1)",
     "add-on", "off", "no", 1),
    ("main-range", "Main edition's defaults: 40% rule + ORB on Auto + range rule",
     "40% rule, ORB on Auto, with v2.7.5's 150K / 50K range rule", "40% rule", "on Auto", "yes", 1),
    ("addon-range", "Add-on edition's defaults: add-on + ORB on Auto + range rule",
     "Add-on, ORB on Auto, with v2.7.5's 150K / 50K range rule", "add-on", "on Auto", "yes", 1),
    ("main-range-noorb", "Lucid 50K 40% + range rule, no ORB", "40% rule, range rule, without the ORB leg", "40% rule",
     "off", "yes", 0),
    ("addon-range-noorb", "Range rule at the Topstep 150K step, no ORB", "Add-on, range rule, without the ORB leg",
     "add-on", "off", "yes", 0),
    ("main-ts", "Lucid 50K 40% + ORB in Topstep 50K/150K from the start",
     "40% rule, ORB in Topstep 50K / 150K XFAs from the start", "40% rule", "Topstep 50K / 150K from the start", "no", 0),
    ("addon-ts", "ORB in Topstep 50K/150K from the start", "Add-on, ORB in Topstep 50K / 150K XFAs from the start",
     "add-on", "Topstep 50K / 150K from the start", "no", 0),
    ("addon-tsall", "ORB in every Topstep XFA from the start", "Add-on, ORB in every Topstep XFA from the start (25K too)",
     "add-on", "every Topstep XFA from the start", "no", 0),
    ("main-all", "Lucid 50K 40% + ORB in every funded account from the start",
     "40% rule, ORB in every funded account from the start", "40% rule", "every funded account from the start", "no", 1),
    ("addon-all", "ORB in every funded account from the start", "Add-on, ORB in every funded account from the start",
     "add-on", "every funded account from the start", "no", 1),
)
NAME = {k: n for k, n, *_ in VERSIONS}
SUMMARY = (  # plan_v39.csv column, summary_slip*.csv column, decimals
    ("made36_median", "3y after tax median", 0), ("made36_p10", "3y after tax p10", 0),
    ("made36_p90", "3y after tax p90", 0), ("y1_median", "y1 median", 0), ("y2_median", "y2 median", 0),
    ("y3_median", "y3 median", 0), ("pre_tax36_median", "3y before tax median", 0), ("broke_pct", "broke pct", 1),
    ("restart_pct", "any restart pct", 1), ("pocket_median", "pocket median", 0), ("pocket_p90", "pocket p90", 0),
    ("first_payout_month_median", "first payout month median", 1), ("m18_median", "month 18 after tax median", 0),
    ("m18_reach35k_pct", "month 18 reach 35k pct", 1), ("heldout_starts", "held-out starts", 0),
    ("heldout_median", "held-out 3y after tax median", 0), ("heldout_broke_pct", "held-out broke pct", 1),
    ("evals36_median", "evals bought 3y median (usd)", 0))
PAIRS = (  # id, label, version a, version b
    ("orb-main", "ORB leg on Auto against no ORB leg, 40% rule", "main", "main-noorb"),
    ("orb-addon", "ORB leg on Auto against no ORB leg, add-on", "addon", "addon-noorb"),
    ("range-main", "With v2.7.5's range rule against without, 40% rule (ORB on Auto)", "main-range", "main"),
    ("range-addon", "With v2.7.5's range rule against without, add-on (ORB on Auto)", "addon-range", "addon"),
    ("rule40", "40% rule against the add-on, ORB on Auto", "main", "addon"),
    ("all-main", "ORB in every funded account from the start against Auto, 40% rule", "main-all", "main"),
    ("all-addon", "ORB in every funded account from the start against Auto, add-on", "addon-all", "addon"),
)
STEPS = (  # id, label, runs column
    ("first_payout", "First payout", "first_payout_month"),
    ("topstep_25k", "Topstep 25K Combines start (Lucid has 5 open)", "month_topstep_25k"),
    ("biz_2000", "The business has $2,000 spare and pays for the evals from here", "month_biz_2000"),
    ("reserve_evals", "Each firm runs 5 funded + 5 evals (Topstep has 5 open)", "month_reserve_evals"),
    ("lucid_50k", "Lucid 50K", "month_lucid_50k"),
    ("topstep_50k", "Topstep 50K", "month_topstep_50k"),
    ("lucid_150k", "Lucid 150K", "month_lucid_150k"),
    ("topstep_150k", "Topstep 150K: tick the PLAN box (the ORB leg starts on Auto)", "month_topstep_150k"),
    ("cash_15k", "$15,000 of spare cash", "cash_15k_month"),
    ("cash_30k", "$30,000 of spare cash", "cash_30k_month"),
    ("cash_50k", "$50,000 of spare cash", "cash_50k_month"),
    ("cash_100k", "$100,000 of spare cash", "cash_100k_month"),
)
# the datasets copied unchanged: page id -> result file (the same producers as v38's, rerun at drive 0.05)
SOURCES = {
    "accounts_5y": "results_v23_site_k05/accounts_5y.csv", "accounts_table": "results_v23_site_k05/accounts_table.csv",
    "addon_50k": "results_v23_site_k05/addon_summary.csv", "addon_kpis": "results_v23_site_k05/addon_kpis.csv",
    "alarm_bands": "results_v23_nqfut_5y_addon_k05/alarm_bands.csv", "book_days": "results_v23_charts_k05/book_days.csv",
    "costs": "results_v23_charts_k05/costs.csv", "fut_data": "results_v23_site_k05/fut_data.csv",
    "kpis": "results_v23_charts_k05/kpis.csv", "legs": "results_v23_nqfut_5y_addon_k05/legs.csv",
    "lucid_5y": "results_live_fee8820_addon10_k05/lucid_5y.csv",
    "lucid_5y_years": "results_live_fee8820_addon10_k05/lucid_5y_years.csv",
    "lucid_sizes": "results_scale_sizes_k05/sizes.csv", "lucid_sizes_years": "results_scale_sizes_k05/sizes_years.csv",
    "real_kpis": "results_v23_charts_k05/real_kpis.csv", "topstep": "results_topstep_k05/topstep.csv",
    "topstep_cap": "results_topstep_k05/topstep_cap.csv", "topstep_rules": "results_topstep_k05/topstep_rules.csv",
    "topstep_years": "results_topstep_k05/topstep_years.csv", "ts_all_days": "results_topstep_site_k05/ts_all_days.csv",
    "ts_all_trades": "results_topstep_site_k05/ts_all_trades.csv", "ts_costs": "results_topstep_site_k05/ts_costs.csv",
    "ts_distributions": "results_topstep_report_k05/distributions.csv",
    "ts_history": "results_topstep_site_k05/ts_history.csv", "ts_kpis": "results_topstep_report_k05/kpis.csv",
    "ts_months_all": "results_topstep_site_k05/ts_months_all.csv",
    "ts_real_kpis": "results_topstep_site_k05/ts_real_kpis.csv", "ts_sizes": "results_topstep_site_k05/ts_sizes.csv",
    "ts_slot_all": "results_topstep_site_k05/ts_slot_all.csv", "ts_years_all": "results_topstep_site_k05/ts_years_all.csv",
    "years_all": "results_v23_charts_k05/years_all.csv",
    "stress_pairs": "results_stress_pairs_k05/stress_pairs.csv",
    "ladder8": "results_friend_ladder8_k05/summary.csv",
}
LIVE_RULE = "results_live_fee8820_addon10_k05/live_summary.csv"


def wr(out, name, rows):
    with open(os.path.join(out, name), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{name}: {len(rows)} rows")


def k(x):
    return f"${x / 1000:,.1f}k"


def usd(x):
    return f"${x:,.0f}"


# the header's comment lines joined into one text (the notes there are wrapped at 120 characters)
FLAT = {e: " ".join(ln[2:].strip() for ln in s.split("\n") if ln.startswith("//")) for e, s in PINE.items()}


def in_pine(text, editions=("main", "addon")):
    for e in editions:
        assert text in PINE[e] or text in FLAT[e], f"not in the {e} edition: {text}"


def quantile(x, q):
    """q-quantile over all 205 starts with numpy's linear rule, a start that never got there counting as later than
    every month; None when the quantile falls on such a start."""
    a = np.sort(np.where(x.isna(), np.inf, x.astype(float)))
    pos = q * (len(a) - 1)
    lo, hi = int(np.floor(pos)), int(np.ceil(pos))
    if np.isinf(a[hi]):
        return None
    return float(a[lo] + (a[hi] - a[lo]) * (pos - lo))


def plan():
    runs = {t: pd.read_csv(os.path.join(PO, f"runs_slip{t}.csv"), dtype={"start": str}) for t, _ in SLIPS}
    summ = {t: pd.read_csv(os.path.join(PO, f"summary_slip{t}.csv")).set_index("variant") for t, _ in SLIPS}
    assert sorted(NAME.values()) == sorted(summ["0"].index) and len(NAME) == len(set(NAME.values())) == 13

    def by_start(t, key):
        g = runs[t][runs[t].variant == NAME[key]].set_index("start")
        assert len(g) == 205 and g.index.is_unique, (t, key, len(g))
        return g

    rows = []
    for t, tl in SLIPS:
        for key, name, label, rule, orb, rng, shown in VERSIONS:
            s, g = summ[t].loc[name], by_start(t, key)
            row = dict(id=f"{key}|{t}", version=key, label=label, lucid_rule=rule, orb=orb, range_rule=rng, slip=t,
                       slip_label=tl, shown=t if shown else "", starts=int(s["starts"]))
            for c, sc, nd in SUMMARY:
                row[c] = int(round(float(s[sc]))) if nd == 0 else round(float(s[sc]), nd)
            row["pocket_max"] = int(round(float(g.own_money.max())))
            # the summary figures, recomputed from the runs (pandas here, not plan_orb.py's code)
            m36, h = g.made_36.astype(float), g[g.index >= "2022-12-01"]
            pre18 = g.pre_tax_18 - g.own_18
            mine = dict(made36_median=m36.median(), made36_p10=m36.quantile(0.1), made36_p90=m36.quantile(0.9),
                        y1_median=g.made_12.median(), y2_median=(g.made_24 - g.made_12).median(),
                        y3_median=(g.made_36 - g.made_24).median(), pre_tax36_median=g.pre_tax_36.median(),
                        broke_pct=100 * (g.broke_restarts > 0).mean(), restart_pct=100 * (g.restarts > 0).mean(),
                        pocket_median=g.own_money.median(), pocket_p90=g.own_money.quantile(0.9),
                        first_payout_month_median=g.first_payout_month.dropna().median(),
                        m18_median=(pre18 - 0.3 * pre18.clip(lower=0)).median(),
                        m18_reach35k_pct=100 * ((pre18 - 0.3 * pre18.clip(lower=0)) >= 35000).mean(),
                        heldout_starts=len(h), heldout_median=h.made_36.median(),
                        heldout_broke_pct=100 * (h.broke_restarts > 0).mean(), evals36_median=g.evals_36.median())
            for c, v in mine.items():
                nd = dict((a, d) for a, _, d in SUMMARY)[c]
                assert abs(row[c] - v) <= (0.5 if nd == 0 else 0.051), (t, key, c, row[c], v)
            rows.append(row)
    x = {r["id"]: r for r in rows}
    # the figures the indicator's YOUR PLAN quotes, as it rounds them, in each edition
    for e, key in (("main", "main"), ("addon", "addon")):
        a0, a1 = x[f"{key}|0"], x[f"{key}|1"]
        g0 = by_start("0", key)
        lv = [float(np.median(g0[f"cash_{v}k_month"].dropna())) for v in (15, 30, 50, 100)]
        txt = " ".join(ln[2:].strip() for ln in PINE[e][PINE[e].index("// YOUR PLAN"):].split("\n// ACCOUNT")[0].split("\n")
                       if ln.startswith("//"))
        for want in (f"your pocket typically {usd(a0['pocket_median'])} (1 start in 10 above {usd(a0['pocket_p90'])})",
                     f"{a0['broke_pct']:.1f}% went broke",
                     f"typical years 1 / 2 / 3 after tax {k(a0['y1_median'])} / {k(a0['y2_median'])} / {k(a0['y3_median'])}",
                     f"{k(a0['made36_median'])} in 3 years (weak tenth {k(a0['made36_p10'])})",
                     "$15k / $30k / $50k / $100k at months " + " / ".join(f"{v:.1f}" for v in lv),
                     f"The 52 held-out starts (Dec 2022 - Nov 2023): {k(a0['heldout_median'])}, {a0['heldout_broke_pct']:.1f}% broke",
                     f"At 1 tick of slippage on every fill: {k(a1['made36_median'])} (weak tenth {k(a1['made36_p10'])}), "
                     f"{a1['broke_pct']:.1f}% broke, held-out {k(a1['heldout_median'])} with {a1['heldout_broke_pct']:.1f}% broke"):
            assert want in txt, (e, want)
        assert a0["heldout_starts"] == 52
    return rows, runs, by_start


def pairs(by_start):
    rows = []
    for t, tl in SLIPS:
        for pid, label, a, b in PAIRS:
            A, B = by_start(t, a), by_start(t, b)
            d = A.made_36 - B.made_36.reindex(A.index)
            up, down = d[d > 0.5], d[d < -0.5]
            rows.append(dict(id=f"{pid}|{t}", pair=pid, label=label, a=a, b=b, slip=t, slip_label=tl,
                             a_better=len(up), b_better=len(down), same=int(len(d) - len(up) - len(down)),
                             median_change=int(round(d.median())), mean_change=int(round(d.mean())),
                             median_gain_when_better=int(round(up.median())) if len(up) else "",
                             worse_by_10k=int((d < -10000).sum()), better_by_10k=int((d > 10000).sum()),
                             worst_change=int(round(d.min())), worst_start=str(d.idxmin()),
                             best_change=int(round(d.max()))))
    x = {r["id"]: r for r in rows}
    # the counts indicator v2.7.6 quotes (the ORB leg's tooltip, the v2.7.6 note, YOUR PLAN, the PLAN box)
    for e, key in (("main", "main"), ("addon", "addon")):
        o0, o1, r0 = x[f"orb-{key}|0"], x[f"orb-{key}|1"], x[f"range-{key}|0"]
        in_pine(f"it made more than the same plan without it in {o0['a_better']} of 205 starts, by a median "
                f"{k(o0['median_change'])} in 3 years ({o1['a_better']} and {k(o1['median_change'])} at 1 tick of slippage)", (e,))
        in_pine(f"It changed {r0['a_better'] + r0['b_better']} of 205 starts: {r0['a_better']} made more (typically "
                f"{usd(r0['median_gain_when_better'])}), {r0['b_better']} made less, {r0['worse_by_10k']} of them more than $10k "
                f"less (up to {k(-r0['worst_change'])}", (e,))
        in_pine(f"in the plan's backtest it cost more than $10k in {r0['worse_by_10k']} of 205 starts", (e,))
    lu = x["rule40|0"]
    in_pine(f"with the ORB leg the add-on was ahead in {lu['b_better']} of 205 starts; the median difference was "
            f"{usd(-lu['median_change'])} in 3 years")
    return rows


def steps(by_start):
    rows = []
    for key in ("main", "addon"):
        g = by_start("0", key)
        for sid, label, col in STEPS:
            v = g[col]
            q = {p: quantile(v, p) for p in (0.1, 0.5, 0.9)}
            rows.append(dict(id=f"{key}|{sid}", version=key, step=sid, label=label, reached=int(v.notna().sum()),
                             median_month=round(q[0.5], 1) if q[0.5] is not None else "",
                             p10_month=round(q[0.1], 1) if q[0.1] is not None else "",
                             p90_month=round(q[0.9], 1) if q[0.9] is not None else "",
                             latest_month=round(float(v.max()), 1)))
    x = {r["id"]: r for r in rows}
    assert all(x[f"main|{s}"]["reached"] == 205 for s, _, _ in STEPS if s != "cash_100k") and x["main|cash_100k"]["reached"] == 204
    assert (x["main|topstep_150k"]["median_month"], x["main|first_payout"]["median_month"]) == (12.2, 2.1)
    return rows


AUTO = {"25K": "off", "50K": "on", "100K": "off", "150K": "on"}  # Auto: Topstep 50K and 150K XFAs, once the PLAN box is ticked


def v27_sizes():
    rows = []
    for r in csv.DictReader(open(os.path.join(R7, "v27_topstep_sizes.csv"))):
        rows.append(dict(size=r["size"], auto=AUTO[r["size"]],
                         **{c: (int(v) if c != "rule_5y" else v) for c, v in r.items() if c != "size"}))
    x = {r["size"]: r for r in rows}
    assert all(r["rule_5y"] == "PASS" for r in rows)
    # the ORB leg's tooltip in both editions quotes these, rounded to $0.1k
    a, b, c, d = x["50K"], x["150K"], x["25K"], x["100K"]
    in_pine(f"50K {k(a['book_5y'])} -> {k(a['orb_5y'])} (worst full year +{k(a['book_worst_year'])} -> "
            f"+{k(a['orb_worst_year'])}; 2023-26 {k(a['book_2023_26'])} -> {k(a['orb_2023_26'])}; at 1 tick of slippage on "
            f"every fill {k(a['book_5y_1tick'])} -> {k(a['orb_5y_1tick'])}); 150K {k(b['book_5y'])} -> {k(b['orb_5y'])} "
            f"(worst full year +{k(b['book_worst_year'])} -> +{k(b['orb_worst_year'])}; 1 tick {k(b['book_5y_1tick'])} -> "
            f"{k(b['orb_5y_1tick'])}); 25K {k(c['book_5y'])} -> {k(c['orb_5y'])} (1 tick {k(c['book_5y_1tick'])} -> "
            f"{k(c['orb_5y_1tick'])}); 100K {k(d['book_5y'])} -> {k(d['orb_5y'])}.")
    assert (a["book_5y"], a["orb_5y"], b["orb_5y"], b["orb_worst_year"]) == (69077, 97463, 208642, 108673)
    return rows


SETTING = {"book": "The book: ORB leg off, overnight trade kept",
           "+F1": "ORB leg on (Auto: Topstep 50K / 150K XFAs, once the PLAN box is ticked at the plan's 150K step)",
           "no-on": "Overnight trade skipped, ORB leg off", "on->F1": "ORB leg on and the overnight trade skipped"}
PINE_SET = {"book": "", "+F1": "B", "no-on": "N", "on->F1": "NB"}   # the indicator's arrays: AMED{x}, AYEL{x}, ARED{x}


def vid(v):
    """A row key without + or > (the page matches rows by it; as site_r8.py)."""
    return v.replace("eval+", "eval-").replace("+", "plus-").replace("->", "-")


def pine_array(name):
    vals = {}
    for e in PINE:
        m = re.search(r"var array<float> " + name + r" = array\.from\(([^)]*)\)", PINE[e])
        assert m, (e, name)
        vals[e] = [float(v) for v in m.group(1).split(",")]
    assert vals["main"] == vals["addon"], name
    return vals["main"]


def alarm():
    rows = []
    for r in csv.DictReader(open(os.path.join(R7, "skip_alarm_bands.csv"))):
        rows.append(dict(id=f"{vid(r['variant'])}-{r['trading_days']}", variant=r["variant"], setting=SETTING[r["variant"]],
                         trading_days=int(r["trading_days"]), median_usd=round(float(r["median_usd"])),
                         p5_yellow_usd=round(float(r["p5_yellow_usd"])), p1_red_usd=round(float(r["p1_red_usd"]))))
    assert pine_array("AX") == [20.0, 40.0, 60.0, 120.0, 250.0]
    for v, sfx in PINE_SET.items():
        got = [r for r in rows if r["variant"] == v]
        assert [r["trading_days"] for r in got] == [20, 40, 60, 120, 250], v
        for col, arr in (("median_usd", "AMED"), ("p5_yellow_usd", "AYEL"), ("p1_red_usd", "ARED")):
            assert [float(r[col]) for r in got] == pine_array(arr + sfx), (v, col)
    v27 = list(csv.DictReader(open(os.path.join(R7, "v27_alarm_bands.csv"))))   # the ORB set = v2.7's own run
    assert [(int(r["trading_days"]), round(float(r["median_usd"])), round(float(r["p5_yellow_usd"])),
             round(float(r["p1_red_usd"]))) for r in v27] == \
        [(r["trading_days"], r["median_usd"], r["p5_yellow_usd"], r["p1_red_usd"]) for r in rows if r["variant"] == "+F1"]
    book = list(csv.DictReader(open(os.path.join(RES, SOURCES["alarm_bands"]))))   # the Details page's table
    assert [(int(r["trading_days"]), round(float(r["median_usd"])), round(float(r["p5_yellow_usd"])),
             round(float(r["p1_red_usd"]))) for r in book] == \
        [(r["trading_days"], r["median_usd"], r["p5_yellow_usd"], r["p1_red_usd"]) for r in rows if r["variant"] == "book"]
    return rows


def live_rule():
    """live_summary.csv with an id column (window|rule|model|live split) for the page to name a row by."""
    rows = list(csv.reader(io.StringIO(open(os.path.join(RES, LIVE_RULE)).read())))
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["id"] + rows[0])
    for r in rows[1:]:
        d = dict(zip(rows[0], r))
        w.writerow([f"{d['window']}|{'40' if d['eval_rule'].startswith('40') else 'addon'}|{d['model']}|{d['live_split_pct']}"] + r)
    return buf.getvalue()


def main(out):
    os.makedirs(out, exist_ok=True)
    rows, _, by_start = plan()
    wr(out, "plan_v39.csv", rows)
    # the plan as published Dec 1 (friend_ladder8.py) and its Tradeify version, as both editions quote them
    lad = {r["scenario"]: r for r in csv.DictReader(open(os.path.join(RES, SOURCES["ladder8"])))}
    h, tf, t38 = lad["his order"], lad["his order, Tradeify year 2"], lad["his order, 38% tax"]
    assert int(h["total36_median"]) == {r["id"]: r for r in rows}["addon-noorb|0"]["made36_median"]
    in_pine(f"Tradeify from month 12 (without the ORB leg): {k(float(tf['total36_median']))} typical (bad tenth "
            f"{k(float(tf['total36_p10']))}), but {float(tf['broke_pct']):.1f}% broke against {float(h['broke_pct']):.1f}%")
    in_pine(f"{k(float(h['total36_median']))} (weak tenth {k(float(h['total36_p10']))}; "
            f"{k(float(t38['total36_median']))} at 38% tax)")
    wr(out, "plan_v39_pairs.csv", pairs(by_start))
    wr(out, "plan_v39_steps.csv", steps(by_start))
    wr(out, "v27_sizes.csv", v27_sizes())
    wr(out, "alarm_settings.csv", alarm())
    for name, src in SOURCES.items():
        shutil.copyfile(os.path.join(RES, src), os.path.join(out, name + ".csv"))
    with open(os.path.join(out, "live_rule.csv"), "w", newline="") as fh:
        fh.write(live_rule())
    print(f"copied {len(SOURCES) + 1} datasets from {RES}; every check passed")


if __name__ == "__main__":
    main(sys.argv[1])
