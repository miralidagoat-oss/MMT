#!/usr/bin/env python3
"""Website v41 (Dec 10 2026): v40's 46 files plus 5 for the Research page's Dec 9 tests: round 20 (skipping the day
trades on Fed decision days) and round 19 (a search of 10,707 settings for new trades, and round 18's A09 on the user's
MNQ file).

usage: python3 -I site_v41.py OUT_DIR PAGE_DIR
  OUT_DIR   the 5 CSV files the Research page attaches (results_mnq_dec2/results_site_v41)
  PAGE_DIR  the page (site_v41): v40's index.html with two Dec 9 blocks on the Research page; v40's app.js with two
            more table formats (a percent and a number with 2 decimals); v40's onr.css
Every figure is read from a committed result file: results_r19 (round 19), results_r18_on_mnq and results_fresh_r18
(A09), results_r20 (round 20), fomc_dates.txt and fomc_dates_2017_2018.txt (the Fed days).
Checks (asserted before anything is written):
  - each table a second way: round 19's picks against all_configs.csv and summary.txt; A09 against screen.txt and
    oos.txt; round 20's Fed-day trades against each trade in fed_trades.csv, the pass rates against passed / started
    and decision.txt, the plan against plan_runs.csv;
  - the README's typed figures for rounds 19 and 20 equal these files' values as the README rounds them;
  - every number the page names in dec9_numbers.csv is used by the page, and every one the page uses is there.
"""
import csv
import os
import re
import shutil
import sys
from decimal import ROUND_HALF_UP, Decimal

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results_mnq_dec2")
R19 = os.path.join(RES, "results_r19")
R20 = os.path.join(RES, "results_r20")
README = re.sub(r"\s+", " ", open(os.path.join(HERE, "README.md"), encoding="utf-8").read())

# family: (the site's name, the pick it was written for, the pick in plain words, the README's name)
PICKS = {
    "N1": ("Momentum or reversal at a time of day", "N1|ref:ro|T:15:00|X:15:30|q:0.2|mom|stop:0.0",
           "The day's move from the 09:30 open is 0.2 ADR or more at 15:00: with it to 15:30", "momentum / reversal map"),
    "N2": ("Opening range breakout", "N2|or60|until13:00|stop:0.3adr|tgt2.0R|with_gap",
           "60-minute range, orders until 13:00 on the gap's side, stop 0.3 ADR, target 2R", "ORB with stop orders"),
    "N3": ("Prior highs and lows", "N3|on|failed|until15:00|stop0.1|tgt0.0R",
           "A failed breakout of the overnight high or low, stop 0.1 ADR", "prior levels"),
    "N4": ("VWAP", "N4|pull|from11:00|until15:00|n3|stop0.25|tgt3.0R",
           "A pullback to VWAP after 3 closes beyond it, from 11:00", "VWAP"),
    "N5": ("Bar patterns", "N5|move3b_0.3|follow|from11:00|until12:00|hold6|stop0.25",
           "A 3-bar move of 0.3 ADR or more, followed, 11:00 to 12:00", "bar patterns"),
    "N6": ("Overnight range", "N6|asia18-03|breakout|until06:00|exit09:30|stop:0.15adr|tgt1.0R",
           "A breakout of the 18:00 to 03:00 range until 06:00, out at 09:30", "overnight structure"),
    "N7": ("Calendar and events", "N7|month_start|18:10-09:30|long|stop0.0",
           "Long overnight into a month's first session", "calendar and events"),
    "N8": ("NQ against the S&P 500", "N8|T:10:30|q0.1|follow|X:16:00|stop0.25",
           "NQ ahead of the S&P 500 by 0.1 ADR or more at 10:30: with it to 16:00", "NQ against the S&P 500 futures"),
    "N9": ("Afternoon range", "N9|11:30-13:30|breakout|until15:30|stop:edge|tgt0.0R",
           "A breakout of the 11:30 to 13:30 range until 15:30", "afternoon range"),
    "N10": ("Your overnight trade's timing", "N10|in18:10|out03:00|stop0.0|tgt0.0R",
            "Out at 03:00 instead of 09:30, no stop", "the overnight trade's timing"),
    "N11": ("Your IB trade", "N11|ib60|until13:00|drive|stop:mid|tgt0.35",
            "Stop at the IB's middle, target 0.35 ADR", "the IB"),
    "N12": ("Your 09:35 drive and pyramid", "N12|at09:35|k0.05|stop0.25|add0.15|trail0.5",
            "Stop 0.25 ADR, trail 0.5 ADR", "the drive and pyramid"),
    "N13": ("Your ORB leg", "N13|or5|f0.05|stop0.1|tgt10.0R", "The leg as built", "the ORB leg"),
}
MNQ_WIN, NQ_WIN = "Dec 2019 - Nov 2026", "Jan 2017 - Jun 2019"
PERIODS = {"mnq": "Your MNQ file, Dec 2019 to Nov 2026 (where the idea came from)",
           "nq": "Your NQ futures, Jan 2017 to Jun 2019 (untouched)"}
SETS = (("od", "Evaluation 09:35 drive (Lucid 25K bracket)", "evaluation 09:35 drive (Lucid 25K bracket)"),
        ("day", "Funded day trades: pyramid, IB and ORB (1 MNQ)", "funded day legs: pyramid + IB + ORB (1 MNQ)"),
        ("on", "Evaluation overnight trade into the day (unchanged)", "evaluation overnight (Lucid 25K bracket)"))
DAY_LEGS = ("09:35 pyramid (1 MNQ)", "IB breakout (1 MNQ)", "ORB leg (1 MNQ)")
EVALS = (("Lucid 25K evaluation (40%)", "Lucid 25K (40% rule)", "L25"), ("Lucid 50K evaluation (40%)", "Lucid 50K (40% rule)", "L50"),
         ("Topstep 50K Combine", "Topstep 50K Combine", "T50"))
PLAN = (("as built", "As built", "built"), ("Fed skip", "Fed skip", "skip"), ("Fed skip: evaluations only", "Skip in the evaluations alone", "skip_evals"),
        ("Fed skip: funded only", "Skip in the funded accounts alone", "skip_funded"))
SITE_PLAN = {"as built": "As built", "Fed skip": "Skipping Fed days", "Fed skip: evaluations only": "Skipping them in evaluations only",
             "Fed skip: funded only": "Skipping them in funded accounts only"}


def need(text):
    """A typed figure: the README must say exactly this."""
    assert re.sub(r"\s+", " ", text) in README, f"not in the README as typed: {text!r}"


def rh(x, nd):
    """Half-up rounding to nd decimals of the value as written (1.595 -> 1.60, as the README rounds it)."""
    return float(Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


def r0(x):
    return int(Decimal(f"{x:.2f}").quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def sd(v):
    """A README dollar figure with its sign: +$5,071 / -$3,765."""
    return ("+" if v >= 0 else "-") + f"${abs(v):,}"


def write(path, rows):
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def fed_days(first, last):
    out = set()
    for f in ("fomc_dates.txt", "fomc_dates_2017_2018.txt"):
        for line in open(os.path.join(HERE, f)):
            line = line.strip()
            if line and not line.startswith("#") and first <= line <= last:
                out.add(line)
    return out


# ------------------------------------------------------------------------------------------------ round 19
def round19(nums):
    dec = pd.read_csv(os.path.join(R19, "decisions.csv"))
    allc = pd.read_csv(os.path.join(R19, "all_configs.csv")).set_index("id")
    summ = open(os.path.join(R19, "summary.txt")).read()
    head = re.search(r"(\d+) configurations: (.*)", summ)
    counts = {f: int(n) for f, n in re.findall(r"(N\d+) (\d+)", head.group(2))}
    assert int(head.group(1)) == len(allc) == sum(counts.values()) == 10707
    assert allc["family"].value_counts().to_dict() == counts
    rows = []
    for _, d in dec.iterrows():
        f = d["family"]
        name, pick_id, plain, rname = PICKS[f]
        assert d["pick"] == pick_id, (f, d["pick"])
        a = allc.loc[pick_id]
        # the pick a second way: its row among all 10,707 and its line in summary.txt
        assert a["design_t"] == d["design_t"] and a["oos_t"] == d["oos_t"] and a["oos_trades"] == d["oos_trades"]
        assert a["oos_usd_1mnq"] == d["oos_usd_1mnq"]
        m = re.search(re.escape(f"{f}: {pick_id} | design t {d['design_t']} | OOS t {d['oos_t']}, {int(d['oos_trades'])} trades"), summ)
        assert m, f
        t1, t2, usd = rh(d["design_t"], 2), rh(d["oos_t"], 2), r0(d["oos_usd_1mnq"])
        if d["kind"] == "addition":
            failed = [p for p in ("P1", "P2", "P3", "P4", "P5") if not bool(d[p])]
            assert not bool(d["PASS"]) and failed
            verdict = "Fails: only t is below 2" if failed == ["P1"] else "Fails"
        elif str(d["verdict"]).startswith("the leg as built"):
            verdict = "The leg as built is its family's best"
        else:
            assert not bool(d["PASS"])
            verdict = f"Fails: paired t {rh(d['paired_t'], 2):.2f} against the leg as built"
        rows.append(dict(id=f, family=name, settings=counts[f], pick=plain, t_design=f"{t1:.2f}", t_test=f"{t2:.2f}",
                         trades=int(d["oos_trades"]), usd=usd, verdict=verdict))
        need(f"| {f} | {rname} ({counts[f]:,}) |")
        need(f"| {t1:.2f} | {t2:.2f} | {int(d['oos_trades'])} | {sd(usd)} |")
    assert "survivors: none" in summ and not dec["PASS"].astype(bool).any()
    nums += [dict(id="r19_settings", value=len(allc), unit="count", note="round 19: settings searched (all_configs.csv)"),
             dict(id="r19_families", value=len(dec), unit="count", note="round 19: families (decisions.csv)")]
    need(f"a grid search of {len(allc):,} settings")
    n1 = float(rows[0]["t_test"])
    assert rows[0]["id"] == "N1" and rows[0]["verdict"] == "Fails: only t is below 2"
    need(f"missed the fifth by {2 - n1:.2f} (t {n1:.2f})")
    return rows


def a09(nums):
    rr = os.path.join(RES, "results_r18_on_mnq")
    s = pd.read_csv(os.path.join(rr, "screen.csv")).set_index("id").loc["A09"]
    txt = open(os.path.join(rr, "screen.txt")).read()
    hd = re.search(r"rules (\d+); Romano-Wolf step-1 critical t ([\d.]+)", txt)
    rules, crit = int(hd.group(1)), float(hd.group(2))
    top = re.search(r"\n  A09 0 (\d+) ([\d.]+) ([\d.]+) ([\d.]+) ", txt)      # its line in the top 15, a second way
    assert int(top.group(1)) == s["trades"] and float(top.group(2)) == s["usd_day_A_1"]
    assert float(top.group(3)) == s["usd_day_B_1"] and float(top.group(4)) == s["t"]
    oos = open(os.path.join(HERE, "results_fresh_r18", "oos.txt")).read()
    w = re.search(r"out-of-sample sessions (\d+) \((\d{4}-\d\d-\d\d) - (\d{4}-\d\d-\d\d)\)", oos)
    o = re.search(r"\nA09 T1 (\d+) (-?[\d.]+) (-?[\d.]+) (-?[\d.]+) (-?\d+) PASS", oos)
    assert w.group(2) == "2018-12-17" and w.group(3) == "2019-11-27"
    vals = dict(a09_rules=(rules, "count"), a09_t=(rh(s["t"], 2), "ratio"), a09_crit=(rh(crit, 2), "ratio"),
                a09_trades=(int(s["trades"]), "count"), a09_usd_A=(rh(s["usd_day_A_1"], 2), "usd"),
                a09_usd_B=(rh(s["usd_day_B_1"], 2), "usd"), a09_oos_usd=(float(o.group(3)), "usd"),
                a09_oos_t=(float(o.group(4)), "ratio"))
    notes = dict(a09_rules="round 18's screen on the MNQ file: rules screened (screen.txt)",
                 a09_t="A09's t at 1 tick, Dec 2019 - Nov 2026 (screen.csv)",
                 a09_crit="the guard's critical t, Romano-Wolf step 1 (screen.txt)",
                 a09_trades="A09's trades on the MNQ file (screen.csv; r19_a09_check.py matched each one)",
                 a09_usd_A="A09's $ a day per MNQ at 1 tick, Dec 2019 - Nov 2022 (screen.csv)",
                 a09_usd_B="A09's $ a day per MNQ at 1 tick, Dec 2022 - Nov 2026 (screen.csv)",
                 a09_oos_usd="A09's $ a day per MNQ at 1 tick, Dec 17 2018 - Nov 27 2019, the untouched year (results_fresh_r18/oos.txt)",
                 a09_oos_t="A09's t at 1 tick in the untouched year (results_fresh_r18/oos.txt)")
    for k, (v, u) in vals.items():
        nums.append(dict(id=k, value=v, unit=u, note=notes[k]))
    need(f"again the only rule of {rules} past the guard, t {rh(s['t'], 2):.2f} against a critical {rh(crit, 2):.2f}")
    need(f"{int(s['trades']):,} trades, winning 22% of the time; ${rh(s['usd_day_A_1'], 2):.2f} a day per contract in Dec 2019 - Nov 2022 "
         f"and ${rh(s['usd_day_B_1'], 2):.2f} from Dec 2022")
    need(f"A09 +${float(o.group(3)):.2f}/day (t {float(o.group(4)):.2f})")


# ------------------------------------------------------------------------------------------------ round 20
def round20(nums):
    rows = []
    for key, sub, win in (("mnq", "mnq", MNQ_WIN), ("nq", "nq1719", NQ_WIN)):
        t = {r["leg"]: r for r in csv.DictReader(open(os.path.join(R20, sub, "trades.csv"))) if r["window"] == win}
        ft = list(csv.DictReader(open(os.path.join(R20, sub, "fed_trades.csv"))))
        for sid, label, leg in SETS:
            r = t[leg]
            # each set a second way, from its Fed-day trades one by one
            legs = DAY_LEGS if sid == "day" else (leg,)
            usd = [float(x["usd"]) for x in ft if x["leg"] in legs]
            assert len(usd) == int(r["fed_trades"]) and sum(u > 0 for u in usd) == int(r["fed_winners"]), (key, sid)
            # fed_trades.csv rounds each trade to the cent: the sum may differ by half a cent a trade at most
            assert abs(sum(usd) - float(r["fed_net"])) <= 0.005 * len(usd) + 1e-9, (key, sid, sum(usd), r["fed_net"])
            rows.append(dict(id=f"{key}|{sid}", period=PERIODS[key], trade=label, trades=int(r["fed_trades"]),
                             won=int(r["fed_winners"]), net_usd=rh(float(r["fed_net"]), 2),
                             other_usd=rh(float(r["other_per_trade"]), 2)))
        if key == "nq":
            nums.append(dict(id="r20_nq_day_p", value=rh(float(t[SETS[1][2]]["perm_p"]), 2), unit="ratio",
                             note="round 20: share of 10,000 random draws of other-day funded day trades that did as badly, "
                                  "Jan 2017 - Jun 2019 (nq1719/trades.csv perm_p, to 2 decimals)"))
    by = {x["id"]: x for x in rows}
    need(f"{by['mnq|od']['trades']} trades, {by['mnq|od']['won']} won, {sd(r0(by['mnq|od']['net_usd']))} "
         f"(other days +${by['mnq|od']['other_usd']:.2f} a trade)")
    need(f"{by['nq|od']['trades']} trades, {by['nq|od']['won']} won, **{sd(r0(by['nq|od']['net_usd']))}** "
         f"(other days +${by['nq|od']['other_usd']:.2f} a trade), p 0.42")
    need(f"{by['mnq|day']['trades']} trades, {by['mnq|day']['won']} won, {sd(r0(by['mnq|day']['net_usd']))} "
         f"(other days +${by['mnq|day']['other_usd']:.2f} a trade)")
    need(f"{by['nq|day']['trades']} trades, {by['nq|day']['won']} won, {sd(r0(by['nq|day']['net_usd']))} "
         f"(other days +${by['nq|day']['other_usd']:.2f} a trade), p 0.06")
    # the Fed days
    nm, nn = len(fed_days("2019-12-02", "2026-11-20")), len(fed_days("2017-01-03", "2019-06-28"))
    assert (nm, nn) == (55, 20)
    nums += [dict(id="r20_fed_mnq", value=nm, unit="count", note="round 20: FOMC statement days in the MNQ file's sessions, Dec 2 2019 - Nov 20 2026 (fomc_dates.txt)"),
             dict(id="r20_fed_nq", value=nn, unit="count", note="round 20: FOMC statement days, Jan 3 2017 - Jun 28 2019 (fomc_dates_2017_2018.txt, fomc_dates.txt)")]
    need(f"{nm} statement days in the MNQ file's sessions and {nn} in Jan 2017 - Jun 2019")
    need(f"Jan 2017 - Jun 2019 ({nn} FOMC days)")
    # the evaluations
    ev = []
    dtxt = open(os.path.join(R20, "decision.txt")).read()
    em = {(r["account"], r["version"]): r for r in csv.DictReader(open(os.path.join(R20, "mnq", "evals.csv")))}
    en = {(r["account"], r["version"]): r for r in csv.DictReader(open(os.path.join(R20, "nq1719", "evals.csv")))}
    for acct, rname, key in EVALS:
        cells = []
        for h, period in (("A", "Dec 2019 to Nov 2022"), ("B", "Dec 2022 to Nov 2026"), ("all", "Jan 2017 to Jun 2019 (untouched)")):
            src = en if h == "all" else em
            b, s = src[(acct, "as built")], src[(acct, "Fed skip")]
            pb, ps = float(b[f"pass_pct_{h}"]), float(s[f"pass_pct_{h}"])
            # a second way: passed / started
            assert abs(pb - rh(100 * int(b[f"passed_{h}"]) / int(b[f"started_{h}"]), 2)) < 1e-9
            assert abs(ps - rh(100 * int(s[f"passed_{h}"]) / int(s[f"started_{h}"]), 2)) < 1e-9
            if h != "all":
                assert f"{acct}, half {h}: {pb:.2f}% -> {ps:.2f}%" in dtxt, (acct, h)
            ev.append(dict(id=f"{key}|{h}", evaluation=rname, period=period, built_pct=f"{pb:.2f}", skip_pct=f"{ps:.2f}"))
            cells.append(f"{pb:.2f}% → {ps:.2f}%")
        need(f"| {rname} | " + " | ".join(cells) + " |")
    # the plan
    ps_ = {r["version"]: r for r in csv.DictReader(open(os.path.join(R20, "mnq", "plan_summary.csv")))}
    runs = pd.read_csv(os.path.join(R20, "mnq", "plan_runs.csv"))
    plan = []
    for v, rname, key in PLAN:
        r = ps_[v]
        x = runs[runs["variant"] == v]
        h = x[x["start"] >= "2022-12-01"]
        assert len(x) == 205 and len(h) == 52
        # a second way: from the 205 runs
        assert round(float(x["made_36"].median())) == int(r["3y after tax median"])
        assert round(float(np.percentile(x["made_36"], 10))) == int(r["3y after tax p10"])
        assert round(100 * float((x["broke_restarts"] > 0).mean()), 1) == float(r["broke pct"])
        assert round(float(h["made_36"].median())) == int(r["held-out 3y after tax median"])
        assert round(100 * float((h["broke_restarts"] > 0).mean()), 1) == float(r["held-out broke pct"])
        plan.append(dict(id=key, version=SITE_PLAN[v], median_usd=int(r["3y after tax median"]), p10_usd=int(r["3y after tax p10"]),
                         broke_pct=float(r["broke pct"]), ho_median_usd=int(r["held-out 3y after tax median"]),
                         ho_broke_pct=float(r["held-out broke pct"])))
        need(f"| {rname} | ${int(r['3y after tax median']):,} | ${int(r['3y after tax p10']):,} | {float(r['broke pct']):.1f}% | "
             f"${int(r['held-out 3y after tax median']):,} | {float(r['held-out broke pct']):.1f}% |")
    assert "Decision (PREREG_R20.md): NOT recommended" in dtxt
    return rows, ev, plan


# ------------------------------------------------------------------------------------------------ the page
def kpi(src, field, where, unit):
    return (f'<b data-draw="kpi" data-source="{src}" data-field="{field}" data-where="id={where}" data-unit="{unit}">'
            "—</b>")


def n(where, unit):
    return kpi("dec9_numbers", "value", where, unit)


FED_BLOCK = f"""<div class="onr-block" id="research-fed">
<h3 id="research-fed-h">Skipping the day trades on Fed decision days (Dec 9): no</h3>
<p>Your evaluation took a full loss on Dec 9, a Fed decision day. The indicator has never skipped these days: its one news rule skips the evaluation's overnight trade into 08:30 news. The idea tested: on a Fed decision day an evaluation takes no 09:35 drive, and a funded account no pyramid, IB or ORB trade. The {n("r20_fed_mnq", "count")} Fed days on your MNQ file had suggested it, so it was decided on your NQ futures from Jan 2017 to Jun 2019 ({n("r20_fed_nq", "count")} Fed days), which no decision had used.</p>
<h4 id="research-fed-trades-h">Trades on Fed decision days</h4>
<div class="onr-tablewrap">
<table class="onr-table" data-source="r20_fed_trades" data-row-key="id" aria-labelledby="research-fed-trades-h">
<thead><tr><th data-field="trade" data-fmt="text" data-cls="onr-left onr-name" class="onr-left">Trade</th><th data-field="trades" data-fmt="num">Trades</th><th data-field="won" data-fmt="num">Won</th><th data-field="net_usd" data-fmt="usd">Net</th><th data-field="other_usd" data-fmt="usd">Other days, a trade</th></tr></thead>
<tbody data-draw="rtab" data-group="period"></tbody>
</table>
</div>
<p>On the untouched years the drive won {kpi("r20_fed_trades", "won", "nq|od", "count")} of its {kpi("r20_fed_trades", "trades", "nq|od", "count")} Fed-day trades and made {kpi("r20_fed_trades", "net_usd", "nq|od", "usd")}, so its Fed-day losses on your MNQ file did not repeat. The funded day trades lost again ({kpi("r20_fed_trades", "net_usd", "nq|day", "usd")} at 1 MNQ, p = {n("r20_nq_day_p", "ratio")}): a lead to test on the sessions after Nov 20 2026, not a result.</p>
<h4 id="research-fed-evals-h">Evaluations started on every session: passed</h4>
<div class="onr-tablewrap">
<table class="onr-table" data-source="r20_evals" data-row-key="id" aria-labelledby="research-fed-evals-h">
<thead><tr><th data-field="period" data-fmt="text" data-cls="onr-left onr-kind" class="onr-left">Started</th><th data-field="built_pct" data-fmt="pct2">As built</th><th data-field="skip_pct" data-fmt="pct2">Skipping Fed days</th></tr></thead>
<tbody data-draw="rtab" data-group="evaluation"></tbody>
</table>
</div>
<h4 id="research-fed-plan-h">Your plan: 205 starts, 3 years after tax</h4>
<div class="onr-tablewrap">
<table class="onr-table" data-source="r20_plan" data-row-key="id" aria-labelledby="research-fed-plan-h">
<thead><tr><th data-field="version" data-fmt="text" data-cls="onr-left onr-name" class="onr-left">Version</th><th data-field="median_usd" data-fmt="usd">Typical</th><th data-field="p10_usd" data-fmt="usd">1 in 10 below</th><th data-field="broke_pct" data-fmt="pct">Went broke</th><th data-field="ho_median_usd" data-fmt="usd">52 held-out starts: typical</th><th data-field="ho_broke_pct" data-fmt="pct">Held-out went broke</th></tr></thead>
<tbody data-draw="rtab"></tbody>
</table>
</div>
<p class="onr-muted">Of the three rules set before the test, two fail: the untouched years, and the held-out starts, which did worse with the skip. The evaluations' pass rates rose on your MNQ file, the years that suggested the idea. So nothing changes: a Fed-day loss like Dec 9's is part of the trade, and sitting a Fed day out by choice costs or saves little either way.</p>
</div>
<div class="onr-block" id="research-search">
<h3 id="research-search-h">A search for new trades (Dec 9): nothing passed</h3>
<p>{n("r19_settings", "count")} settings in {n("r19_families", "count")} families, fixed before any result: 9 new kinds of trade, and new versions of your overnight trade, IB, 09:35 drive and ORB leg. In each family the setting with the best t on Dec 2019 to Dec 2022 was judged once on Jan 2023 to Nov 20 2026, with strict fills, $1.00 a round turn and 1 tick a fill. To pass, a new trade needed a t of 2 or more, 3 of the 4 years up, a result above 95% of copies with random sides, a profit at 2 ticks and 30 trades; a new version had to beat the leg as built.</p>
<div class="onr-tablewrap">
<table class="onr-table" data-source="r19_families" data-row-key="id" aria-labelledby="research-search-h">
<thead><tr><th data-field="family" data-fmt="text" data-cls="onr-left onr-kind" class="onr-left">Family</th><th data-field="settings" data-fmt="num">Settings</th><th data-field="pick" data-fmt="text" data-cls="onr-left onr-name" class="onr-left">Its pick on 2019 to 2022</th><th data-field="t_design" data-fmt="dec2">t, 2019 to 2022</th><th data-field="t_test" data-fmt="dec2">t, 2023 to 2026</th><th data-field="trades" data-fmt="num">Trades, 2023 to 2026</th><th data-field="usd" data-fmt="usd">At 1 MNQ, 2023 to 2026</th><th data-field="verdict" data-fmt="text" data-cls="onr-left onr-kind" class="onr-left">Verdict</th></tr></thead>
<tbody data-draw="rtab"></tbody>
</table>
</div>
<p>The nearest miss was late-day momentum: it passed four of the five tests and missed the fifth by a hair (t = {kpi("r19_families", "t_test", "N1", "ratio")}). It is on a watch list: the same rule, unchanged, on the sessions after Nov 20 2026. Your ORB leg as built was its own family's best.</p>
<p>Another session's candidate, A09, rerun on your MNQ file: on a trending day, a pullback into a gap the trend left between 10:10 and 14:00, out at 15:55. It was again the only one of {n("a09_rules", "count")} rules past its guard (t = {n("a09_t", "ratio")} against {n("a09_crit", "ratio")}), and separately written code matched all {n("a09_trades", "count")} of its trades: {n("a09_usd_A", "usd")} a day per MNQ in Dec 2019 to Nov 2022 and {n("a09_usd_B", "usd")} from Dec 2022. It was picked on those same years, and in its one untouched year, Dec 2018 to Nov 2019, it made {n("a09_oos_usd", "usd")} a day (t = {n("a09_oos_t", "ratio")}). Paper-trade it before adding it.</p>
</div>
"""

OLD_HEAD = ("<p class=\"onr-muted\">Five more tests on your MNQ and S&amp;P 500 futures files, Dec 3 to Dec 7 2026. Each was "
            "written down before it was run and judged on two periods, Dec 2019 to Nov 2022 and Dec 2022 to Nov 2026. None changed "
            "the indicator: v2.7.6 is still the version to use.</p>")
NEW_HEAD = ("<p class=\"onr-muted\">Tests on your MNQ and S&amp;P 500 futures files since the plan was set, Dec 3 to Dec 9 2026. "
            "Each was written down before it was run. None changed the indicator: v2.7.6 is still the version to use.</p>")
OLD_TESTS = '<div class="onr-block" id="research-tests">\n<h3 id="research-tests-h">The five tests</h3>'
NEW_TESTS = ('<div class="onr-block" id="research-tests">\n<h3 id="research-tests-h">Dec 3 to Dec 7: five tests, each judged on '
             "two periods, Dec 2019 to Nov 2022 and Dec 2022 to Nov 2026</h3>")
OLD_RT = "pct: function (v) { return { text: v === '' || v == null ? '—' : d3.format('.1f')(+v) + '%' }; },\n"
NEW_RT = (OLD_RT + "pct2: function (v) { return { text: v === '' || v == null ? '—' : d3.format('.2f')(+v) + '%' }; },\n"
          "dec2: function (v) { return { text: v === '' || v == null ? '—' : d3.format('.2f')(+v) }; },\n")


def page(out_page):
    src = os.path.join(HERE, "site_v40")
    os.makedirs(out_page, exist_ok=True)
    html = open(os.path.join(src, "index.html"), encoding="utf-8").read()
    for old, new in ((OLD_HEAD, NEW_HEAD), (OLD_TESTS, FED_BLOCK + NEW_TESTS)):
        assert html.count(old) == 1, old[:60]
        html = html.replace(old, new)
    js = open(os.path.join(src, "app.js"), encoding="utf-8").read()
    assert js.count(OLD_RT) == 1
    js = js.replace(OLD_RT, NEW_RT)
    with open(os.path.join(out_page, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(html)
    with open(os.path.join(out_page, "app.js"), "w", encoding="utf-8") as fh:
        fh.write(js)
    shutil.copy(os.path.join(src, "onr.css"), os.path.join(out_page, "onr.css"))
    return html


def main(out, out_page):
    os.makedirs(out, exist_ok=True)
    nums = []
    fam = round19(nums)
    a09(nums)
    fed, ev, plan = round20(nums)
    html = page(out_page)
    # every number named here is on the page, and every dec9_numbers figure on the page is named here
    used = set(re.findall(r'data-source="dec9_numbers" data-field="value" data-where="id=([a-z0-9_A-Z]+)"', html))
    assert used == {x["id"] for x in nums}, (used ^ {x["id"] for x in nums})
    for k, d in (("r20_fed_trades", {x["id"] for x in fed}), ("r19_families", {x["id"] for x in fam})):
        for w in re.findall(rf'data-source="{k}" data-field="[a-z_]+" data-where="id=([^"]+)"', html):
            assert w in d, (k, w)
    write(os.path.join(out, "dec9_numbers.csv"), nums)
    write(os.path.join(out, "r19_families.csv"), fam)
    write(os.path.join(out, "r20_fed_trades.csv"), fed)
    write(os.path.join(out, "r20_evals.csv"), ev)
    write(os.path.join(out, "r20_plan.csv"), plan)
    print(f"wrote 5 files to {out} and the page to {out_page}; {len(nums)} figures, every check passed")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
