#!/usr/bin/env python3
"""Indicator v2.7.5 (both editions): every figure v2.7.4 quotes, and its live alarm bands, rebuilt from result folders
computed on your original 5-minute MNQ file and S&P 500 futures file (Dec 2 2026), drive 0.05.

usage: python3 -I make_v275.py OLD_ROOT NEW_ROOT OUT_DIR [V274_DIR]
  OLD_ROOT  the folders v2.7.4 was built from (backtest/onr's *_k05 folders: the rebuild on full-size NQ 1-minute data)
  NEW_ROOT  the same folders rerun on the original files (results_mnq_dec2/)
  OUT_DIR   where onr_book.pine and onr_book_addon50.pine v2.7.5 are written
  V274_DIR  the folder holding v2.7.4's two .pine files (default: the repo's indicators/, which held v2.7.4 until Dec 2
            2026; after that, extract them first: git show 901416f:indicators/onr_book.pine > V274_DIR/onr_book.pine,
            and the same for onr_book_addon50.pine)

How it works: every passage of v2.7.4 that quotes a figure is a template. Filled from OLD_ROOT, each template must give
v2.7.4's text exactly (asserted), which proves every figure's source; only then is it filled from NEW_ROOT. Sentences
that state a result ("it loses at Lucid", "passes rule 5Y at all four sizes") are chosen from the numbers, so they
stay true on the new data. The eval-width and news-skip tooltips, which v2.7.4 left at drive 0.10, take the 0.05
pass rates from options50k.py --mnq (NEW_ROOT/results_options_mnq_k05). Header blocks are re-wrapped at 120 characters.
The 0.10 comparison quoted for the add-on ("at 0.10 it made ... more") comes from backtest/onr/results_live_fee8820*
(original files, Nov 28 2026) in both cases.
"""
import csv
import json
import os
import re
import sys
from decimal import Decimal, ROUND_HALF_UP

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "indicators")
WIDTH = 120
P = "//          "


# ------------------------------------------------------------------------------------------------ formatting
def half(v, nd=0):
    q = Decimal(1).scaleb(-nd)
    return float(Decimal(str(v)).quantize(q, rounding=ROUND_HALF_UP))


def k1(v, sign=False):
    """$73.1k; with sign, +$47.5k; negatives always -$1.2k"""
    x = half(float(v) / 1000, 1)
    s = f"${abs(x):.1f}k"
    if x < 0:
        return "-" + s
    return "+" + s if sign else s


def u(v):
    """$73,075"""
    x = half(float(v), 0)
    return ("-" if x < 0 else "") + f"${abs(x):,.0f}"


def pc(v):
    return f"{half(float(v), 1):.1f}"


def num(v):
    x = float(v)
    return f"{half(x, 1):.1f}" if abs(x - round(x)) > 1e-9 else f"{x:.0f}"


# ------------------------------------------------------------------------------------------------ reading
def rows(*p):
    with open(os.path.join(*p)) as fh:
        return list(csv.DictReader(fh))


def by(path, *key):
    return {(r[key[0]] if len(key) == 1 else tuple(r[k] for k in key)): r for r in rows(path)}


def figs(root, new):
    f = {"new": new}
    ts = by(os.path.join(root, "results_topstep_k05", "topstep.csv"), "id")
    for s in (50, 100, 150):
        r = ts[f"5y-{s}-standard-noact"]
        f[f"ts{s}"], f[f"ts{s}w"] = float(r["net_per_year_usd"]), float(r["worst_full_year_usd"])
        f[f"ts{s}c"] = float(ts[f"5y-{s}-consistency-noact"]["net_per_year_usd"])
    lab = by(os.path.join(root, "results_topstep25k_k05", "labs25k.csv"), "id")
    f["t25s"], f["t25sw"] = float(lab["5y-25-standard"]["net_per_year_usd"]), float(lab["5y-25-standard"]["worst_full_year_usd"])
    f["t25c"], f["t25cw"] = float(lab["5y-25-consistency"]["net_per_year_usd"]), float(lab["5y-25-consistency"]["worst_full_year_usd"])
    sz = by(os.path.join(root, "results_scale_sizes_k05", "sizes.csv"), "id")
    for s in (25, 50, 100, 150):
        for rule, tag in (("addon", "a"), ("40", "f")):
            r = sz[f"5y-{s}-{rule}"]
            f[f"lu{s}{tag}"], f[f"lu{s}{tag}w"] = float(r["net_per_year_usd"]), float(r["worst_full_year_usd"])
            f[f"lu{s}{tag}w12"] = float(r["worst_12_months_usd"])
    f["v"] = {k: {c: (v if c in ("size", "rule_5y") else float(v)) for c, v in r.items()}
              for k, r in by(os.path.join(root, "results_r7_k05", "v27_topstep_sizes.csv"), "size").items()}
    f["acc"] = {k: {c: (v if c in ("variant", "account", "rule_5y") else float(v or 0)) for c, v in r.items()}
                for k, r in by(os.path.join(root, "results_r7_k05", "accounts.csv"), "variant", "account").items()
                if k[0] in ("book", "+F1")}
    f["skip"] = {k: {c: (v if c in ("variant", "account", "rule_5y_vs_book") else float(v or 0)) for c, v in r.items()}
                 for k, r in by(os.path.join(root, "results_r7_k05", "skip_accounts.csv"), "variant", "account").items()}
    f["lu"] = {k: r for k, r in by(os.path.join(root, "results_live_fee8820_addon10_k05", "lucid_5y.csv"), "id").items()}
    f["lu0"] = {k: r for k, r in by(os.path.join(root, "results_live_fee8820_k05", "lucid_5y.csv"), "id").items()}
    for nm, d in (("rep", "results_v23_nqfut_5y_k05"), ("repA", "results_v23_nqfut_5y_addon_k05")):
        j = json.load(open(os.path.join(root, d, "summary.json")))
        f[nm] = dict(pass_pct=j["eval"]["pass_pct"], fp=j["first_payout"]["median_days"])
    plan = by(os.path.join(root, "results_friend_ladder8_k05", "summary.csv"), "scenario")
    f["plan"], f["plan38"], f["planT"] = plan["his order"], plan["his order, 38% tax"], plan["his order, Tradeify year 2"]
    held = [r for r in rows(root, "results_friend_ladder8_k05", "runs.csv") if r["scenario"] == "his order" and r["start"] >= "2022-12-01"]
    f["held_n"] = len(held)
    f["held"] = float(np.median([float(r["made_36"]) for r in held]))
    f["held_broke"] = 100.0 * np.mean([int(r["broke_restarts"]) > 0 for r in held])
    opt = os.path.join(root, "results_options_mnq_k05") if new else os.path.join(HERE, "results_options_mnq")
    f["opt"] = by(os.path.join(opt, "options_pass_rates.csv"), "period", "option")
    f["bands"] = [[float(r[c]) for c in ("median_usd", "p5_yellow_usd", "p1_red_usd")]
                  for r in rows(root, "results_v23_nqfut_5y_k05", "alarm_bands.csv")]
    f["bandsB"] = [[float(r[c]) for c in ("median_usd", "p5_yellow_usd", "p1_red_usd")]
                   for r in rows(root, "results_r7_k05", "v27_alarm_bands.csv")]
    sb = rows(root, "results_r7_k05", "skip_alarm_bands.csv")
    f["bandsN"] = [[float(r[c]) for c in ("median_usd", "p5_yellow_usd", "p1_red_usd")] for r in sb if r["variant"] == "no-on"]
    f["bandsNB"] = [[float(r[c]) for c in ("median_usd", "p5_yellow_usd", "p1_red_usd")] for r in sb if r["variant"] == "on->F1"]
    # the 0.10 add-on comparison (original files, Nov 28): the same in both versions
    l10 = by(os.path.join(HERE, "results_live_fee8820_addon10", "lucid_5y.csv"), "id")
    f["gain10"] = float(l10["B5-addon-stop4"]["net_per_year_usd"]) - float(l10["B5-stop4"]["net_per_year_usd"])
    return f


def L(f, i, c):
    return float(f["lu"][i][c])


# ------------------------------------------------------------------------------------------------ phrases chosen by the data
def same_or(a, b, tol=0.03):
    """'about the same as' / 'more than' / 'less than' for a against b"""
    if abs(a - b) <= tol * abs(b):
        return "about the same as"
    return "more than" if a > b else "less than"


def rule5y_sizes(f):
    sizes = ("25K", "50K", "100K", "150K")
    ok = [s for s in sizes if f["v"][s]["rule_5y"] == "PASS"]
    if len(ok) == 4:
        return "passes rule 5Y at all four Topstep sizes"
    if not ok:
        return "fails rule 5Y at every Topstep size"
    no = [s for s in sizes if s not in ok]
    return f"passes rule 5Y at {' and '.join(ok) if len(ok) < 3 else ', '.join(ok[:-1]) + ' and ' + ok[-1]} only (not at {' or '.join(no)})"


def lucid_orb(f):
    """'pass' when the leg passes rule 5Y at both Lucid pools, 'lose' when it makes less in both, else 'fail'"""
    acc = f["acc"]
    if all(acc[("+F1", c)]["rule_5y"] == "PASS" for c in ("lucid40", "lucid_addon")):
        return "pass"
    if all(acc[("+F1", c)]["net_5y"] < acc[("book", c)]["net_5y"] for c in ("lucid40", "lucid_addon")):
        return "lose"
    return "fail"


# ------------------------------------------------------------------------------------------------ the passages
def t_topstep(f):
    return (f"BACKTEST on your MNQ file with the S&P 500 futures input, the last 5 years (Nov 15 2021 - Nov 20 2026), drive "
            f"0.05, 5 XFAs + 5 Combines, Standard payouts, No Activation Fee path: about {k1(f['ts50'])} a year at 50K (worst "
            f"full year {k1(f['ts50w'], 1)}), {k1(f['ts100'])} at 100K ({k1(f['ts100w'], 1)}), {k1(f['ts150'])} at 150K "
            f"({k1(f['ts150w'], 1)}); Consistency payouts {k1(f['ts50c'])} / {k1(f['ts100c'])} / {k1(f['ts150c'])}. A best "
            f"case: the call-up to live is not in it. 25K ($75 Combines, at most 5 a month): Standard payouts {k1(f['t25s'])} "
            f"a year (worst full year {k1(f['t25sw'], 1)}), Consistency {k1(f['t25c'])} ({k1(f['t25cw'], 1)}); Lucid 25K with "
            f"the add-on made {k1(f['lu25a'])} ({k1(f['lu25aw'], 1)}), with the 40% rule {k1(f['lu25f'])} ({k1(f['lu25fw'], 1)}).")


def t_orb(f):
    v = f["v"]
    b = lambda s, c: v[s][c]  # noqa: E731
    a = f["acc"]
    when = "(rerun Dec 1 2026)" if not f["new"] else "(rerun on your MNQ file Dec 2 2026)"
    folder = "(results_r7_k05)" if not f["new"] else "(results_mnq_dec2/results_r7_k05)"
    lo = lucid_orb(f)
    luc = (f"Lucid 50K (5 funded + 5 evals): 40% rule {k1(a[('book', 'lucid40')]['net_5y'])} -> {k1(a[('+F1', 'lucid40')]['net_5y'])} "
           f"(2023-26 {k1(a[('book', 'lucid40')]['net_oos_2023_26'])} -> {k1(a[('+F1', 'lucid40')]['net_oos_2023_26'])}), add-on "
           f"{k1(a[('book', 'lucid_addon')]['net_5y'])} -> {k1(a[('+F1', 'lucid_addon')]['net_5y'])}: "
           + {"lose": "it loses at Lucid, so Auto keeps it off there.",
              "fail": "it fails rule 5Y at Lucid, so Auto keeps it off there.",
              "pass": ("on this input it passes rule 5Y at Lucid too, but Auto keeps it off there: Auto's choice also needs "
                       "the S&P 500 CFD input, not rerun at 0.05 (On turns it on).")}[lo])
    return ("v2.7 ORB LEG (round 7 of the research: 13 published strategy families, 1,556 settings, picked on 2019-2022 and "
            f"judged once on 2023-2026; the 5-minute ORB passed), the same test at drive 0.05 {when}, net a year without -> "
            f"with it: 50K {k1(b('50K', 'book_5y'))} -> {k1(b('50K', 'orb_5y'))} (worst full year {k1(b('50K', 'book_worst_year'), 1)} -> "
            f"{k1(b('50K', 'orb_worst_year'), 1)}; 2023-26 {k1(b('50K', 'book_2023_26'))} -> {k1(b('50K', 'orb_2023_26'))}; 1 tick of "
            f"slippage on every fill {k1(b('50K', 'book_5y_1tick'))} -> {k1(b('50K', 'orb_5y_1tick'))}); 150K {k1(b('150K', 'book_5y'))} -> "
            f"{k1(b('150K', 'orb_5y'))} (worst full year {k1(b('150K', 'book_worst_year'), 1)} -> {k1(b('150K', 'orb_worst_year'), 1)}; "
            f"1 tick {k1(b('150K', 'book_5y_1tick'))} -> {k1(b('150K', 'orb_5y_1tick'))}); 25K {k1(b('25K', 'book_5y'))} -> "
            f"{k1(b('25K', 'orb_5y'))} (1 tick {k1(b('25K', 'book_5y_1tick'))} -> {k1(b('25K', 'orb_5y_1tick'))}); 100K "
            f"{k1(b('100K', 'book_5y'))} -> {k1(b('100K', 'orb_5y'))} (worst full year {k1(b('100K', 'book_worst_year'), 1)} -> "
            f"{k1(b('100K', 'orb_worst_year'), 1)}). At 0.05 the leg's gain {rule5y_sizes(f)} on this input (the S&P 500 CFD "
            f"input was not rerun); Auto still turns it on at 50K and 150K only. {luc} backtest/onr/r7_accounts.py and "
            f"r7_v27.py {folder}.")


def skip_fails_all(f):
    return all(f["skip"][("no-on", c)]["rule_5y_vs_book"] == "fail" for c in ("topstep", "lucid40", "lucid_addon"))


def skip_orb_loses_all(f):
    """with the ORB leg on, skipping makes less in both windows in every account"""
    s = f["skip"]
    return all(s[("on->F1", c)][w] < s[("+F1", c)][w] for c in ("topstep", "lucid40", "lucid_addon")
               for w in ("net_5y", "net_early"))


def t_checks(f):
    s = f["skip"]
    g = lambda var, acc, c: s[(var, acc)][c]  # noqa: E731
    intro = "v2.7.1 CHECKS of two proposals (another assistant, Nov 27 2026; backtest/onr/check_proposals.py, r7_skip.py):"
    verdict = ("Without the ORB leg it fails rule 5Y in every account" if skip_fails_all(f) else
               "Without the ORB leg it does not pass rule 5Y in every account")
    verdict += (", and with the ORB leg skipping makes less in both windows in every account too" if skip_orb_loses_all(f)
                else "") + ": an option, off by default;"
    b1 = ('- "skip the overnight trade in funded accounts": the overnight leg alone is weak in almost every year '
          "(Nasdaq-100 CFD 2011-2019 $0.79 a trade at 1 MNQ). At drive 0.05, 5 funded + 5 evals, last 5 years, net a year "
          f"keeping -> skipping it: Topstep 50K {k1(g('book', 'topstep', 'net_5y'))} -> {k1(g('no-on', 'topstep', 'net_5y'))} "
          f"(worst full year {k1(g('book', 'topstep', 'worst_year_5y'), 1)} -> {k1(g('no-on', 'topstep', 'worst_year_5y'), 1)}; "
          f"Dec 2019 - Nov 2021 {k1(g('book', 'topstep', 'net_early'))} -> {k1(g('no-on', 'topstep', 'net_early'))}); with the "
          f"ORB leg {k1(g('+F1', 'topstep', 'net_5y'))} -> {k1(g('on->F1', 'topstep', 'net_5y'))} (Dec 2019 - Nov 2021 "
          f"{k1(g('+F1', 'topstep', 'net_early'))} -> {k1(g('on->F1', 'topstep', 'net_early'))}); Lucid 50K 40% rule "
          f"{k1(g('book', 'lucid40', 'net_5y'))} -> {k1(g('no-on', 'lucid40', 'net_5y'))}, add-on "
          f"{k1(g('book', 'lucid_addon', 'net_5y'))} -> {k1(g('no-on', 'lucid_addon', 'net_5y'))}. {verdict}")
    b2 = ('- "the ORB lost before 2021": not this rule on NQ. Nasdaq-100 CFD 2011-2020 +0.33R a trade, t 4.1, 9 of 10 '
          "years up (+0.22R at 1 tick of slippage); real NQ futures Jan 2017 - Jun 2019 +0.29R a trade, t 1.9, 3 of 3 years "
          "up (backtest/onr/nq1719.py); it loses on the S&P 500 CFD after costs. Kept on (Auto).")
    return [intro, b1, b2]


def t_plan(f):
    p, p38, pt = f["plan"], f["plan38"], f["planT"]
    head = ("YOUR PLAN (v2.7.4, Dec 1 2026; backtest/onr/friend_ladder8.py, README \"Your plan\"): your friend's order of steps."
            if not f["new"] else
            "YOUR PLAN (Dec 1 2026; backtest/onr/friend_ladder8.py, README \"Your plan\"): your friend's order of steps.")
    weaker = float(pt["total36_p10"]) < float(p["total36_p10"])
    if weaker and float(pt["broke_pct"]) > float(p["broke_pct"]):
        tf = (f"Tradeify from month 12: {k1(pt['total36_median'])} typical, but a weaker bad tenth ({k1(pt['total36_p10'])}) and "
              f"{pc(pt['broke_pct'])}% broke, so it is left out.")
    else:
        tf = (f"Tradeify from month 12: {k1(pt['total36_median'])} typical (bad tenth {k1(pt['total36_p10'])}), but "
              f"{pc(pt['broke_pct'])}% broke against {pc(p['broke_pct'])}%, so it is left out.")
    return (head + " Months 0-9: one Lucid 25K eval ($50.30, 40% rule) every 7 trading days, paid from your pocket until "
            "the business's spare cash (90% of each payout, 30% of that set aside for tax, minus what the business paid "
            "for evals) first reaches $2,000, then by the business (the pocket only fills a gap under $90). The steps (\"5 "
            "open\" = 5 of that firm's accounts at its current size, evals and funded together): Topstep 25K Combines "
            "($75, at most 5 a month) once Lucid has 5 open; Lucid 50K once Topstep has 5 open and $3,000 is spare; "
            "Topstep 50K once Lucid has 5 open at 50K and $3,000; Lucid 150K once Topstep has 5 open at 50K and $5,400; "
            "Topstep 150K once Lucid has 5 open at 150K and $5,400 (tick the PLAN box then). Each firm runs 5 funded + 5 "
            "evals once Topstep has 5 open: at most 20 accounts at once, 10 funded. At 25K the business buys with $90 "
            "spare (Topstep: $500 left after the price); at 50K / 150K it keeps $3,000 / $5,400 after the price and buys "
            "that firm's 25K when that blocks. Nothing open and nothing affordable: the pocket starts again. Backtest on "
            "your MNQ file with the S&P 500 futures input, drive 0.05, the book's three legs (no ORB leg), 205 starts "
            f"every 5 sessions Dec 2019 - Nov 2023, 36 months each: your pocket typically {u(p['pocket_median'])} (1 start in "
            f"10 above {u(p['pocket_p90'])}), {pc(p['broke_pct'])}% went broke; typical years 1 / 2 / 3 after tax "
            f"{k1(p['y1_median'])} / {k1(p['y2_median'])} / {k1(p['y3_median'])}, {k1(p['total36_median'])} in 3 years (weak "
            f"tenth {k1(p['total36_p10'])}; {k1(p38['total36_median'])} at 38% tax). Spare cash typically reaches $15k / $30k / "
            f"$50k / $100k at months {p['cash_15k_month_median']} / {p['cash_30k_month_median']} / {p['cash_50k_month_median']} / "
            f"{p['cash_100k_month_median']}. The {f['held_n']} held-out starts (Dec 2022 - Nov 2023): {k1(f['held'])}, "
            f"{pc(f['held_broke'])}% broke. {tf}" + ("" if not f["new"] else
            " The funded pause of Dec 1 (README \"Your original MNQ file\") is not in these figures."))


def t_lucid(f, addon):
    lu = f["lu"]
    c40, cA = L(f, "B5-stop4", "net_per_year_usd"), L(f, "B5-addon-stop4", "net_per_year_usd")
    l40, lA = L(f, "B5", "net_per_year_usd"), L(f, "B5-addon", "net_per_year_usd")
    pos = all(float(lu[i]["losing_full_years"]) == 0 for i in ("B5-stop4", "B5-addon-stop4"))
    w12_40, w12A = L(f, "B5-stop4", "worst_12_months_usd"), L(f, "B5-addon-stop4", "worst_12_months_usd")
    gap40, gapA = num(lu["B5-stop4"]["longest_gap_months"]), num(lu["B5-addon-stop4"]["longest_gap_months"])
    live40, liveA = same_or(l40, c40), same_or(lA, cA)
    live = (f"{live40} closing" if live40 == liveA else f"{live40} closing with the 40% rule, {liveA} closing with the add-on")
    every = "every full year positive, " if pos else ""
    head = ("LUCID BACKTEST at 50K on your MNQ file with the S&P 500 futures input, the last 5 years (Nov 15 2021 - Nov 20 "
            "2026; 5-minute bars, as recorded), drive 0.05, $1.00 commission, after Lucid's 10%, ")
    tail = ("going live rests on this backtest's simple model of a live account. Lucid's risk team decides who goes live "
            "and may move a trader for other reasons, such as total payouts.")
    if not addon:
        pays = "At 0.05 the add-on no longer pays for itself. " if cA < c40 else "At 0.05 the add-on still pays for itself. "
        return (head + "evals at $88.20 (a discount-code price; $98.20 with the add-on's $10): "
                f"{pc(f['rep']['pass_pct'])}% of evals pass ({pc(f['repA']['pass_pct'])}% with the 50% add-on) and the first payout "
                f"comes a median {num(f['rep']['fp'])} days after the first eval ({num(f['repA']['fp'])}). 5 funded + 5 evals, each "
                f"account closed after its 4th payout: about {k1(c40)} a year ({k1(cA)} with the add-on), {every}worst 12 months "
                f"{k1(w12_40, 1)} ({k1(w12A, 1)}), longest payout wait {gap40} months ({gapA}). {pays}Taking 5th payouts and "
                f"going live instead: {k1(l40)} a year ({k1(lA)} with the add-on), {live}; " + tail +
                f" Sizes (closing after the 4th payout, 40% rule / add-on): 25K {k1(f['lu25f'])} / {k1(f['lu25a'])}, 100K "
                f"{k1(f['lu100f'])} / {k1(f['lu100a'])}, 150K {k1(f['lu150f'])} / {k1(f['lu150a'])} (100K and 150K at assumed prices).")
    d05 = cA - c40
    acc = f["acc"]
    dE = acc[("book", "lucid_addon")]["net_early"] - acc[("book", "lucid40")]["net_early"]
    band = acc[("book", "lucid_addon")]["band_5y"]
    noise = "inside the noise" if abs(d05) < band else "beyond the noise"
    return (head + "evals at $98.20 with the add-on (a discount-code price of $88.20 plus the add-on's $10; $88.20 with the 40% "
            f"rule): {pc(f['repA']['pass_pct'])}% of evals pass with the add-on ({pc(f['rep']['pass_pct'])}% with the 40% rule) and "
            f"the first payout comes a median {num(f['repA']['fp'])} days after the first eval ({num(f['rep']['fp'])}). 5 funded + "
            f"5 evals, each account closed after its 4th payout: about {k1(cA)} a year ({k1(c40)} with the 40% rule), {every}"
            f"worst 12 months {k1(w12A, 1)} ({k1(w12_40, 1)}), longest payout wait {gapA} months ({gap40}). Taking 5th payouts "
            f"and going live instead: {k1(lA)} a year ({k1(l40)} with the 40% rule), {live}; " + tail +
            f" At 0.10 the add-on made {k1(f['gain10'])} a year more than the 40% rule over the last 5 years; at 0.05 it makes "
            f"{k1(abs(d05))} a year {'more' if d05 > 0 else 'less'} (Dec 2019 - Nov 2021: {k1(abs(dE))} "
            f"{'more' if dE > 0 else 'less'}), {noise}. Sizes (closing after the 4th payout, add-on / "
            f"40% rule): 25K {k1(f['lu25a'])} / {k1(f['lu25f'])}, 100K {k1(f['lu100a'])} / {k1(f['lu100f'])}, 150K "
            f"{k1(f['lu150a'])} / {k1(f['lu150f'])} (100K and 150K at assumed prices).")


# ------------------------------------------------------------------------------------------------ tooltips and panel
def tt_firm(f):
    return (f"Backtest on your MNQ file with the S&P 500 futures input, last 5 years, drive 0.05, 5 funded + 5 evals: Topstep "
            f"50K with Standard payouts (No Activation Fee path) ~{k1(f['ts50'])} a year vs ~{k1(L(f, 'B5-stop4', 'net_per_year_usd'))} "
            f"for Lucid 50K with the 40% rule ({k1(L(f, 'B5-addon-stop4', 'net_per_year_usd'))} with the add-on), each Lucid "
            "account closed after its 4th payout.")


def tt_size(f):
    return (f"Backtest on your MNQ file with the S&P 500 futures input, last 5 years, drive 0.05, 5 funded + 5 evals, each "
            f"Lucid account closed after its 4th payout: Lucid with the 40% rule 25K ~{k1(f['lu25f'])} a year, 50K "
            f"~{k1(f['lu50f'])}, 100K ~{k1(f['lu100f'])}, 150K ~{k1(f['lu150f'])} (worst 12 months {k1(f['lu25fw12'], 1)} / "
            f"{k1(f['lu50fw12'], 1)} / {k1(f['lu100fw12'], 1)} / {k1(f['lu150fw12'], 1)}); with the add-on {k1(f['lu25a'])} / "
            f"{k1(f['lu50a'])} / {k1(f['lu100a'])} / {k1(f['lu150a'])} (100K and 150K at assumed prices); Topstep with "
            f"Standard payouts (No Activation Fee path): 25K Static ~{k1(f['t25s'])}, 50K ~{k1(f['ts50'])}, 100K "
            f"~{k1(f['ts100'])}, 150K ~{k1(f['ts150'])}.")


def tt_cons(f):
    c40, cA = L(f, "B5-stop4", "net_per_year_usd"), L(f, "B5-addon-stop4", "net_per_year_usd")
    acc = f["acc"]
    band = acc[("book", "lucid_addon")]["band_5y"]
    pays = ("At 0.05 the add-on does not pay for itself" if cA < c40 else "At 0.05 the add-on still pays for itself")
    noise = "inside the noise" if abs(cA - c40) < band else "beyond the noise"
    return (f"Backtest on your MNQ file with the S&P 500 futures input, last 5 years, drive 0.05: {pc(f['repA']['pass_pct'])}% "
            f"of evals passed with the add-on vs {pc(f['rep']['pass_pct'])}% with the 40% rule (an eval started every session), "
            f"and the first payout came a median {num(f['repA']['fp'])} days after the first eval vs {num(f['rep']['fp'])}. "
            f"Income: 5 funded + 5 evals closing each account after its 4th payout made {u(cA)} a year with the add-on at "
            f"$98.20 an eval vs {u(c40)} at $88.20 ({u(f['lu0']['B5-addon-stop4']['net_per_year_usd'])} with the add-on before "
            f"its own $10); taking 5th payouts and going live, {u(L(f, 'B5-addon', 'net_per_year_usd'))} vs "
            f"{u(L(f, 'B5', 'net_per_year_usd'))}. Dec 2019 - Nov 2021: {u(acc[('book', 'lucid_addon')]['net_early'])} vs "
            f"{u(acc[('book', 'lucid40')]['net_early'])}. {pays} (at 0.10 it made {k1(f['gain10'])} a year more); the "
            f"difference is {noise}.")


def opt_rates(f):
    o = f["opt"]
    per = (("last 5 years", "last 5 years"), ("since 2019-12-20", "since Dec 2019"), ("2019-12-20 - 2021-11-14", "Dec 2019 - Nov 2021"))
    g = lambda p, n: float(o[(p, n)]["pass_pct"])  # noqa: E731
    W, M, T, N = "default (40% rule, wide bracket, news skip)", "medium bracket x0.75", "tight bracket x0.5", "no news skip"
    return per, g, W, M, T, N


def tt_width(f, addon):
    per, g, W, M, T, N = opt_rates(f)
    drive = "drive 0.10 (not rerun at 0.05)" if not f["new"] else "drive 0.05"
    rule = "(40% rule, not re-run with the add-on)" if addon else "(40% rule)"
    s = (f"Backtest pass rate at 50K on your MNQ file with the S&P 500 futures input {rule}, {drive}, last 5 years: wide "
         f"{pc(g(per[0][0], W))}%, medium {pc(g(per[0][0], M))}%, tight {pc(g(per[0][0], T))}%; since Dec 2019: "
         f"{pc(g(per[1][0], W))}%, {pc(g(per[1][0], M))}%, {pc(g(per[1][0], T))}%")
    best_early = max((("wide", g(per[2][0], W)), ("medium", g(per[2][0], M)), ("tight", g(per[2][0], T))), key=lambda x: x[1])
    if best_early[0] != "wide":
        s += f" (in Dec 2019 - Nov 2021 alone {best_early[0]} did best: {pc(best_early[1])}% vs {pc(g(per[2][0], W))}% wide)."
    else:
        s += (f"; Dec 2019 - Nov 2021: {pc(g(per[2][0], W))}%, {pc(g(per[2][0], M))}%, {pc(g(per[2][0], T))}%. Wide passed most "
              "in every window.")
    return s


def tt_news(f, addon):
    per, g, W, M, T, N = opt_rates(f)
    drive = "drive 0.10 (not rerun at 0.05)" if not f["new"] else "drive 0.05"
    rule = "(40% rule, not re-run with the add-on)" if addon else "(40% rule)"
    pairs = [(g(p, W), g(p, N)) for p, _ in per]
    s = (f"Backtest at 50K on your MNQ file with the S&P 500 futures input {rule}, {drive}: pass rate {pc(pairs[0][0])}% with "
         f"the skip vs {pc(pairs[0][1])}% without over the last 5 years, {pc(pairs[1][0])}% vs {pc(pairs[1][1])}% since Dec 2019 "
         f"and {pc(pairs[2][0])}% vs {pc(pairs[2][1])}% in Dec 2019 - Nov 2021: ")
    gaps = [b - a for a, b in pairs]
    if all(x > 0 for x in gaps):
        s += (f"no gain on your file: without it slightly more passed in every window ({pc(min(gaps))} to {pc(max(gaps))} "
              "points); the skip is kept as a risk rule (no overnight eval trade into the 08:30 news).")
    elif all(x < 0 for x in gaps):
        s += "with the skip more passed in every window; the skip stays on (no overnight eval trade into the 08:30 news)."
    else:
        s += "mixed across the windows; the skip is kept as a risk rule (no overnight eval trade into the 08:30 news)."
    return s


def tt_pay(f):
    c40, cA = L(f, "B5-stop4", "net_per_year_usd"), L(f, "B5-addon-stop4", "net_per_year_usd")
    l40, lA = L(f, "B5", "net_per_year_usd"), L(f, "B5-addon", "net_per_year_usd")
    w = lambda i: u(L(f, i, "worst_full_year_usd"))  # noqa: E731
    same = same_or(l40, c40) == "about the same as" and same_or(lA, cA) == "about the same as"
    verdict = ("About the same either way, and going live rests on this backtest's simple model of a live account (each "
               "move also costs the evals in reserve)." if same else
               "Going live rests on this backtest's simple model of a live account (each move also costs the evals in reserve).")
    return (f"Backtest on your MNQ file with the S&P 500 futures input, last 5 years, drive 0.05, 5 funded + 5 evals at $88.20 "
            f"($98.20 with the add-on's $10): closing each funded account right after its 4th payout (a passed eval takes its "
            f"slot) made {u(c40)} a year with the 40% rule and {u(cA)} with the 50% add-on; taking the 5th payout and going live "
            f"made {u(l40)} and {u(lA)}, with worst full years of {w('B5')} and {w('B5-addon')} against {w('B5-stop4')} and "
            f"{w('B5-addon-stop4')} closing. {verdict}")


def tt_ts(f):
    more = "more" if f["t25c"] > f["t25s"] else "less"
    worse = "a worse" if f["t25cw"] < f["t25sw"] else "a better"
    return (f"Backtest on your MNQ file with the S&P 500 futures input, last 5 years, drive 0.05, 5 XFAs + 5 Combines (No "
            f"Activation Fee path): Standard ~{k1(f['ts50'])} / {k1(f['ts100'])} / {k1(f['ts150'])} a year, Consistency "
            f"~{k1(f['ts50c'])} / {k1(f['ts100c'])} / {k1(f['ts150c'])}: its 40% rule holds payouts back for months. At 25K "
            f"(Labs Static) Consistency made {more} ({k1(f['t25c'])} vs {k1(f['t25s'])}) with {worse} worst full year "
            f"({k1(f['t25cw'], 1)} vs {k1(f['t25sw'], 1)}).")


def tt_orb(f):
    v = f["v"]
    b = lambda s, c: v[s][c]  # noqa: E731
    a = f["acc"]
    luc = {"lose": "At Lucid 50K (5 funded + 5 evals) it loses: ",
           "fail": "At Lucid 50K (5 funded + 5 evals) it fails rule 5Y: ",
           "pass": ("At Lucid 50K (5 funded + 5 evals) it passes rule 5Y on this input, though Auto keeps it off there "
                    "(Auto's choice also needs the S&P 500 CFD input, not rerun at 0.05): ")}[lucid_orb(f)]
    return (f"Backtest on your MNQ file with the S&P 500 futures input, last 5 years, drive 0.05, 5 XFAs + 5 Combines "
            f"(Standard payouts, No Activation Fee path), net a year without -> with it: 50K {k1(b('50K', 'book_5y'))} -> "
            f"{k1(b('50K', 'orb_5y'))} (worst full year {k1(b('50K', 'book_worst_year'), 1)} -> {k1(b('50K', 'orb_worst_year'), 1)}; "
            f"2023-26 {k1(b('50K', 'book_2023_26'))} -> {k1(b('50K', 'orb_2023_26'))}; at 1 tick of slippage on every fill "
            f"{k1(b('50K', 'book_5y_1tick'))} -> {k1(b('50K', 'orb_5y_1tick'))}); 150K {k1(b('150K', 'book_5y'))} -> "
            f"{k1(b('150K', 'orb_5y'))} (worst full year {k1(b('150K', 'book_worst_year'), 1)} -> {k1(b('150K', 'orb_worst_year'), 1)}; "
            f"1 tick {k1(b('150K', 'book_5y_1tick'))} -> {k1(b('150K', 'orb_5y_1tick'))}); 25K {k1(b('25K', 'book_5y'))} -> "
            f"{k1(b('25K', 'orb_5y'))} (1 tick {k1(b('25K', 'book_5y_1tick'))} -> {k1(b('25K', 'orb_5y_1tick'))}); 100K "
            f"{k1(b('100K', 'book_5y'))} -> {k1(b('100K', 'orb_5y'))}. {luc}40% rule {k1(a[('book', 'lucid40')]['net_5y'])} -> "
            f"{k1(a[('+F1', 'lucid40')]['net_5y'])}, add-on {k1(a[('book', 'lucid_addon')]['net_5y'])} -> "
            f"{k1(a[('+F1', 'lucid_addon')]['net_5y'])}.")


def tt_skip(f):
    s = f["skip"]
    g = lambda var, acc, c: s[(var, acc)][c]  # noqa: E731
    verdict = ("Without the ORB leg skipping fails rule 5Y in every account." if skip_fails_all(f) else
               "Without the ORB leg skipping does not pass rule 5Y in every account.")
    if skip_orb_loses_all(f):
        verdict += " With the ORB leg on, skipping makes less in both windows in every account too."
    return (f"Checked on your MNQ file with the S&P 500 futures input, drive 0.05 (5 funded + 5 evals, last 5 years, net a "
            f"year keeping -> skipping): Topstep 50K {k1(g('book', 'topstep', 'net_5y'))} -> {k1(g('no-on', 'topstep', 'net_5y'))} "
            f"(worst full year {k1(g('book', 'topstep', 'worst_year_5y'))} -> {k1(g('no-on', 'topstep', 'worst_year_5y'))}; Dec "
            f"2019 - Nov 2021 {k1(g('book', 'topstep', 'net_early'))} -> {k1(g('no-on', 'topstep', 'net_early'))}); with the ORB "
            f"leg on {k1(g('+F1', 'topstep', 'net_5y'))} -> {k1(g('on->F1', 'topstep', 'net_5y'))} (Dec 2019 - Nov 2021 "
            f"{k1(g('+F1', 'topstep', 'net_early'))} -> {k1(g('on->F1', 'topstep', 'net_early'))}); Lucid 50K 40% rule "
            f"{k1(g('book', 'lucid40', 'net_5y'))} -> {k1(g('no-on', 'lucid40', 'net_5y'))}, add-on "
            f"{k1(g('book', 'lucid_addon', 'net_5y'))} -> {k1(g('no-on', 'lucid_addon', 'net_5y'))}. {verdict}")


def p_orbhead(f):
    v, a = f["v"], f["acc"]
    ts = (f" | ORB leg ON (v2.7), same test at drive 0.05: 50K ~{k1(v['50K']['orb_5y'])}/yr (worst full year "
          f"{k1(v['50K']['orb_worst_year'], 1)}), 150K ~{k1(v['150K']['orb_5y'])}; 25K ~{k1(v['25K']['orb_5y'])}, 100K "
          f"~{k1(v['100K']['orb_5y'])} (worst full year {k1(v['100K']['orb_worst_year'], 1)})")
    la = (f"{k1(a[('+F1', 'lucid_addon')]['net_5y'])}/yr with the add-on vs ~{k1(a[('book', 'lucid_addon')]['net_5y'])} without the "
          f"leg (2023-26 ~{k1(a[('+F1', 'lucid_addon')]['net_oos_2023_26'])} vs ~{k1(a[('book', 'lucid_addon')]['net_oos_2023_26'])})")
    l4 = (f"{k1(a[('+F1', 'lucid40')]['net_5y'])}/yr vs ~{k1(a[('book', 'lucid40')]['net_5y'])} without the leg (2023-26 "
          f"~{k1(a[('+F1', 'lucid40')]['net_oos_2023_26'])} vs ~{k1(a[('book', 'lucid40')]['net_oos_2023_26'])})")
    return ts, la, l4


def p_line(f, addon):
    lu = f["lu"]
    ts = (f"Backtest Nov 2021 - Nov 2026 on your MNQ file (S&P 500 futures input), drive 0.05, Topstep, 5 XFAs + 5 Combines, "
          f"Standard payouts, No Activation Fee path: 50K ~{k1(f['ts50'])}/yr (worst full year {k1(f['ts50w'], 1)}), 100K "
          f"~{k1(f['ts100'])} ({k1(f['ts100w'], 1)}), 150K ~{k1(f['ts150'])} ({k1(f['ts150w'], 1)}); Consistency payouts "
          f"~{k1(f['ts50c'])} / {k1(f['ts100c'])} / {k1(f['ts150c'])}; 25K Static (5 Combines a month): Standard ~{k1(f['t25s'])} "
          f"({k1(f['t25sw'], 1)}), Consistency ~{k1(f['t25c'])} ({k1(f['t25cw'], 1)}) | Topstep's call-up to live is not "
          "modelled: a best case | not live-tested")
    i, j, rep = ("B5-addon-stop4", "B5-addon", f["repA"]) if addon else ("B5-stop4", "B5", f["rep"])
    pos = "every full year positive, " if float(lu[i]["losing_full_years"]) == 0 else ""
    gap = f"{half(float(lu[i]['longest_gap_months']), 0):.0f}"
    what = "50K, 50% add-on, $98.20 evals" if addon else "50K, $88.20 evals"
    lc = (f"Lucid backtest Nov 2021 - Nov 2026 on your MNQ file (S&P 500 futures input, drive 0.05; {what}): eval pass "
          f"{pc(rep['pass_pct'])}%, first payout median {num(rep['fp'])} days; 5 funded + 5 evals closing each account after "
          f"its 4th payout ~{k1(lu[i]['net_per_year_usd'])}/yr ({pos}longest gap ~{gap} mo); taking 5th payouts and going "
          f"live ~{k1(lu[j]['net_per_year_usd'])}/yr | not live-tested")
    return ts, lc


def band_lines(f):
    out = []
    for nm, key in (("AMED", 0), ("AYEL", 1), ("ARED", 2)):
        out.append((nm, f["bands"], key))
    for nm, key in (("AMEDB", 0), ("AYELB", 1), ("AREDB", 2)):
        out.append((nm, f["bandsB"], key))
    for nm, key in (("AMEDN", 0), ("AYELN", 1), ("AREDN", 2)):
        out.append((nm, f["bandsN"], key))
    for nm, key in (("AMEDNB", 0), ("AYELNB", 1), ("AREDNB", 2)):
        out.append((nm, f["bandsNB"], key))
    return {nm: f"var array<float> {nm} = array.from({', '.join(f'{r[k]:.1f}' for r in b)})" for nm, b, k in out}


# ------------------------------------------------------------------------------------------------ editing
def unwrap(lines):
    return " ".join(re.sub(r"^//\s*", "", x).strip() for x in lines)


def wrap(text, first, cont):
    out, line = [], first
    for word in text.split(" "):
        if len(line) + len(word) + (0 if line.endswith(" ") else 1) > WIDTH and line.strip("/ ") != "":
            out.append(line.rstrip())
            line = cont + word
        else:
            line = line + ("" if line.endswith(" ") else " ") + word
    out.append(line.rstrip())
    return out


def find(Ls, prefix, start=0):
    for i in range(start, len(Ls)):
        if Ls[i].lstrip("/ ").startswith(prefix):
            return i
    raise KeyError(prefix)


def replace_block(Ls, start, end, old_text, new_lines):
    i = find(Ls, start)
    j = find(Ls, end, i + 1)
    got = unwrap(Ls[i:j])
    assert got == old_text, f"\nBLOCK {start!r} differs:\nfile: {got}\ntmpl: {old_text}"
    return Ls[:i] + new_lines + Ls[j:]


def sub_once(s, old, new, what):
    n = s.count(old)
    assert n == 1, f"{what}: found {n} times:\n{old}"
    return s.replace(old, new)


def edit(fn, addon, FO, FN):
    Ls = open(os.path.join(SRC, fn)).read().split("\n")
    # header blocks
    Ls = replace_block(Ls, "BACKTEST on your MNQ file", "v2.7 ORB LEG", t_topstep(FO), wrap(t_topstep(FN), P, P))
    Ls = replace_block(Ls, "v2.7 ORB LEG", "v2.7.1 CHECKS", t_orb(FO), wrap(t_orb(FN), P, P))
    old, new = t_checks(FO), t_checks(FN)
    Ls = replace_block(Ls, "v2.7.1 CHECKS", "ADR = average", " ".join(old),
                       wrap(new[0], P, P) + wrap(new[1], P, P + "  ") + wrap(new[2], P, P + "  "))
    Ls = replace_block(Ls, "YOUR PLAN", "LUCID BACKTEST", t_plan(FO), wrap(t_plan(FN), "// ", P))
    Ls = replace_block(Ls, "LUCID BACKTEST", "NOT live-tested", t_lucid(FO, addon), wrap(t_lucid(FN, addon), "// ", P))
    s = "\n".join(Ls)
    # tooltips (each passage must appear exactly once)
    for what, fn_ in (("firm", tt_firm), ("acctSize", tt_size), ("consOpt", tt_cons), ("payPlan", tt_pay),
                      ("tsPath", tt_ts), ("orbOpt", tt_orb), ("skipON", tt_skip)):
        s = sub_once(s, fn_(FO), fn_(FN), what)
    for what, fn_ in (("widthOpt", tt_width), ("newsSkip", tt_news)):
        s = sub_once(s, fn_(FO, addon), fn_(FN, addon), what)
    # panel
    for o, n, what in zip(p_orbhead(FO), p_orbhead(FN), ("orbHead TS", "orbHead add-on", "orbHead 40%")):
        s = sub_once(s, o, n, what)
    for o, n, what in zip(p_line(FO, addon), p_line(FN, addon), ("panel Topstep", "panel Lucid")):
        s = sub_once(s, o, n, what)
    # alarm bands
    bo, bn = band_lines(FO), band_lines(FN)
    for nm in bo:
        s = sub_once(s, bo[nm], bn[nm], nm)
    return s


def version_text(s, addon, FO, FN):
    """v2.7.4 -> v2.7.5: the title, the header's version note, the panel's title cell, the bands' comment."""
    title_old = "ONR Book v2.7.4 (50% add-on)" if addon else "ONR Book v2.7.4 - "
    title_new = "ONR Book v2.7.5 (50% add-on)" if addon else "ONR Book v2.7.5 - "
    s = sub_once(s, f'indicator("{title_old}', f'indicator("{title_new}', "title")
    cell_old = '"ONR Book v2.7.4 (50%)"' if addon else '"ONR Book v2.7.4"'
    s = sub_once(s, cell_old, cell_old.replace("v2.7.4", "v2.7.5"), "panel title")
    Ls = s.split("\n")
    i = find(Ls, "ONR BOOK v2.7.4")
    j = find(Ls, "ACCOUNT:", i)
    c40, cA = L(FN, "B5-stop4", "net_per_year_usd"), L(FN, "B5-addon-stop4", "net_per_year_usd")
    if addon:
        top = ("ONR BOOK v2.7.5, 50% CONSISTENCY ADD-ON EDITION (2026-12-02). Chart: MNQ1! (or NQ1!), 1-5 minute bars, 24h "
               "(ETH) session. Sizes in MNQ ($2/pt). Same trading logic as onr_book.pine: only \"LUCID EVAL: consistency rule "
               "you bought\" defaults to the 50% add-on, and the Lucid backtest text below leads with the add-on's figures. "
               + (f"At drive 0.05 the add-on does not pay for itself in the backtest (40% rule {k1(c40)} a year at Lucid 50K, "
                  f"add-on {k1(cA)}): use this edition only if you bought the add-on." if cA < c40 else
                  f"At drive 0.05 the add-on pays for itself in the backtest (add-on {k1(cA)} a year at Lucid 50K, 40% rule "
                  f"{k1(c40)})."))
        head = wrap(top, "// ", "// ")
    else:
        head = ["// ONR BOOK v2.7.5 (2026-12-02). Chart: NQ1! or MNQ1!, 1-5 minute bars, 24h (ETH) session. Sizes in MNQ ($2/pt)."]
    note = ("v2.7.5: no rule changed. Every backtest figure below, in the tooltips and the panel, and the live alarm bands "
            "are now from your original 5-minute MNQ file and S&P 500 futures file (v2.7.4's came from a rebuild on "
            f"full-size NQ 1-minute data: Topstep 50K {k1(FO['ts50'])} a year there against {k1(FN['ts50'])} here, Lucid 50K "
            f"{k1(L(FO, 'B5-stop4', 'net_per_year_usd'))} against {k1(c40)}, your plan's 3 years {k1(FO['plan']['total36_median'])} "
            f"against {k1(FN['plan']['total36_median'])}), drive 0.05, the eval-width and "
            "news-skip pass rates included (backtest/onr README, \"Your original MNQ file\"). v2.7.4: the 09:35 opening "
            "drive (eval trigger 2, the funded pyramid and the IB's drive side) fires when the first 5 minutes move at "
            "least 0.05 ADR (0.10 before). YOUR PLAN is the plan of Dec 1 2026.")
    Ls = Ls[:i] + head + wrap(note, "// ", P) + Ls[j:]
    s = "\n".join(Ls)
    old_c = ("// the indicator's trading rules, $1.00 commission; drive 0.05 since v2.7.4, backtest/onr/results_v23_nqfut_5y_k05); "
             "median, 5th pct = yellow, 1st pct = red; scaled by size")
    new_c = ("// the indicator's trading rules, $1.00 commission; drive 0.05 since v2.7.4; your original MNQ file since v2.7.5, "
             "backtest/onr/results_mnq_dec2/results_v23_nqfut_5y_k05); median, 5th pct = yellow, 1st pct = red; scaled by size")
    s = sub_once(s, old_c, new_c, "bands comment")
    s = sub_once(s, "// the same test with the v2.7 ORB leg (backtest/onr/r7_v27.py, results_r7_k05/v27_alarm_bands.csv): used while it is on",
                 "// the same test with the v2.7 ORB leg (backtest/onr/r7_v27.py, results_mnq_dec2/results_r7_k05/v27_alarm_bands.csv): used while it is on",
                 "bands B comment")
    s = sub_once(s, "// v2.7.1: with the overnight trade skipped (backtest/onr/r7_skip.py, results_r7_k05/skip_alarm_bands.csv), without / with the ORB leg",
                 "// v2.7.1: with the overnight trade skipped (backtest/onr/r7_skip.py, results_mnq_dec2/results_r7_k05/skip_alarm_bands.csv), without / with the ORB leg",
                 "bands N comment")
    # the ORB leg's Auto comment: v2.7.4 cited the rebuild's folder for "at 0.05 all four Topstep sizes pass"
    assert rule5y_sizes(FO) == "passes rule 5Y at all four Topstep sizes", "v2.7.4's ORB comment no longer fits OLD_ROOT"
    old_o = ("// both S&P inputs at drive 0.10 (backtest/onr/results_r7/v27_topstep_sizes.csv; at 0.05 all four Topstep sizes pass on\n"
             "// the futures input, results_r7_k05), and only once the PLAN box says the plan has reached its Topstep 150K step")
    new_o = ("v2.7 5-minute ORB leg (funded / live only): Auto = Topstep 50K and 150K, the sizes where its gain passed rule 5Y "
             "on both S&P inputs at drive 0.10 (backtest/onr/results_r7/v27_topstep_sizes.csv; at 0.05 on your original files "
             f"it {rule5y_sizes(FN)}, results_mnq_dec2/results_r7_k05/v27_topstep_sizes.csv), and only once the PLAN box says "
             "the plan has reached its Topstep 150K step")
    head_o = "// v2.7 5-minute ORB leg (funded / live only): Auto = Topstep 50K and 150K, the sizes where its gain passed rule 5Y on\n"
    s = sub_once(s, head_o + old_o, "\n".join(wrap(new_o, "// ", "// ")), "ORB Auto comment")
    return s


def main(old_root, new_root, out, v274=None):
    global SRC
    if v274:
        SRC = v274
    FO, FN = figs(old_root, False), figs(new_root, True)
    os.makedirs(out, exist_ok=True)
    for fn, addon in (("onr_book.pine", False), ("onr_book_addon50.pine", True)):
        s = edit(fn, addon, FO, FN)
        s = version_text(s, addon, FO, FN)
        assert "v2.7.4 (50%)" not in s and 'indicator("ONR Book v2.7.4' not in s
        open(os.path.join(out, fn), "w").write(s)
        print(fn, "written", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:5])
