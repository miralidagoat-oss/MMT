#!/usr/bin/env python3
"""Website v42 (Dec 10 2026): v41 with every test since the plan on the Research page. Adds round 15 (four ideas
from the Dec 8 research, on the user's MNQ file) and the other session's rounds 16 to 18 (on its rebuild of the NQ and
S&P 500 data), in one new dataset; v41's 5 datasets and the older 46 stay as they are.

usage: python3 -I site_v42.py OUT_DIR PAGE_DIR
  OUT_DIR   dec8_numbers.csv (results_mnq_dec2/results_site_v42)
  PAGE_DIR  the page (site_v42): v41's index.html with the two Dec 8 blocks and the page head covering every test;
            app.js and onr.css as v41's
Every figure is read from a committed result file: results_mnq_dec2/results_r15 (round 15), results_fresh_r16 and
results_fresh_r17 (rounds 16 and 17, their pools and plan runs).
Checks (asserted before anything is written):
  - round 15's figures from its CSV files equal its summary.txt lines; rounds 16 and 17's pool figures from stage_p.csv
    equal their summary.txt lines, and the plan figures are the "his order" rows of their ladder summaries;
  - the README's typed figures for rounds 15 to 17 equal these values as the README rounds them;
  - v41's datasets rebuild unchanged (site_v41.py), and every number the page names in dec8_numbers.csv is used by
    the page, and every one the page uses is there.
"""
import csv
import os
import re
import shutil
import sys
import tempfile
from decimal import ROUND_HALF_UP, Decimal

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import site_v41 as V41  # noqa: E402

RES = os.path.join(HERE, "results_mnq_dec2")
R15 = os.path.join(RES, "results_r15")
README = re.sub(r"\s+", " ", open(os.path.join(HERE, "README.md"), encoding="utf-8").read())


def need(text):
    assert re.sub(r"\s+", " ", text) in README, f"not in the README as typed: {text!r}"


def rh(x, nd):
    return float(Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


def usd(v, cents=False):
    return f"${v:,.2f}" if cents else f"${v:,.0f}"


def round15(nums):
    summ = open(os.path.join(R15, "summary.txt")).read()
    td = pd.read_csv(os.path.join(R15, "topstep_dll.csv"))

    def tsd(size, window, slip, variant, col):
        x = td[(td["size"] == size) & (td["window"] == window) & (td["slip_ticks"] == slip) & (td["variant"] == variant)]
        assert len(x) == 1
        return int(x.iloc[0][col])
    t150 = {v: (tsd("150K", "5y", 1, v, "net_per_year_usd"), tsd("150K", "5y", 1, v, "worst_12_months_usd")) for v in ("base", "dll")}
    t50 = {v: tsd("50K", "all", 0, v, "net_per_year_usd") for v in ("base", "dll")}
    # a second way: summary.txt's lines
    assert (f"test 1 Topstep 150K  5y 1 tick: net a year {usd(t150['base'][0])} -> {usd(t150['dll'][0])} with the DLL; worst 12 months "
            f"{usd(t150['base'][1])} -> {usd(t150['dll'][1])}") in summ
    assert f"test 1 Topstep 50K all 0 tick: net a year {usd(t50['base'])} -> {usd(t50['dll'])} with the DLL" in summ
    need(f"| 150K as published | $177,869 ($3,633) | {usd(t150['base'][0])} ({usd(t150['base'][1])}) |")
    need(f"| 150K with the limit | $194,716 ($28,643) | {usd(t150['dll'][0])} ({usd(t150['dll'][1])}) |")
    need(f"since Dec 2019 the plan makes about $13,000 a year less")
    assert 12500 <= t50["base"] - t50["dll"] < 13500
    dd = pd.read_csv(os.path.join(R15, "dll_days.csv"))
    x = dd[(dd["firm"] == "Lucid") & (dd["size"] == "25K") & (dd["account"] == "funded") & (dd["slip_ticks"] == 0)].iloc[0]
    past, days, most = int(x["days_past_dll"]), int(x["traded_days"]), float(x["most_past_usd"])
    assert (f"test 2 Lucid 25K funded 0 tick: {past} of {days:,} traded account-days past the $600 DLL "
            f"({float(x['per_1000_days']):.2f} per 1,000; ") in summ and f"at most {usd(most, True)})" in summ
    need(f"| 25K funded | {days:,} | {past} ({float(x['per_1000_days']):.2f}) |")
    le = pd.read_csv(os.path.join(R15, "longs_evals.csv"))
    l50 = {}
    for h in ("A", "B"):
        y = le[(le["size"] == "50K") & (le["slip_ticks"] == 0) & (le["half"] == h)].iloc[0]
        l50[h] = (rh(y["base_pass_rate_pct"], 1), rh(y["long_pass_rate_pct"], 1))
        assert f"test 3 eval Lucid 50K 0 tick half {h}: " in summ
        assert f"pass rate {l50[h][0]:.1f}% -> {l50[h][1]:.1f}%" in summ.split(f"test 3 eval Lucid 50K 0 tick half {h}: ")[1].split("\n")[0]
    need(f"| 50K pass rate | {l50['A'][0]:.1f}% → {l50['A'][1]:.1f}% (99) | {l50['B'][0]:.1f}% → {l50['B'][1]:.1f}% (96) |")
    tm = pd.read_csv(os.path.join(R15, "timing.csv"))
    wt = {}
    for h in ("A", "B"):
        a = tm[(tm["slip_ticks"] == 0) & (tm["half"] == h)].set_index("policy")["passes_per_100_sessions"]
        wt[h] = (rh(a["at once"], 2), rh(a["wait for a weak 5 sessions"], 2))
        assert f"test 4 0 tick half {h}: passes per 100 sessions {wt[h][0]:.2f} at once -> {wt[h][1]:.2f} waiting" in summ
    need(f"| passes per 100 sessions | {wt['A'][0]:.2f} → {wt['A'][1]:.2f} | {wt['B'][0]:.2f} → {wt['B'][1]:.2f} |")
    note = "round 15 (results_r15/{}): {}"
    nums += [
        dict(id="r15_t150_base", value=t150["base"][0], unit="usd", note=note.format("topstep_dll.csv", "Topstep 150K pool, net a year, last 5 years, 1 tick, as published")),
        dict(id="r15_t150_dll", value=t150["dll"][0], unit="usd", note=note.format("topstep_dll.csv", "the same with the daily loss limit and its doubled payout cap")),
        dict(id="r15_t150_w_base", value=t150["base"][1], unit="usd", note=note.format("topstep_dll.csv", "Topstep 150K pool, worst 12 months, last 5 years, 1 tick, as published")),
        dict(id="r15_t150_w_dll", value=t150["dll"][1], unit="usd", note=note.format("topstep_dll.csv", "the same with the daily loss limit")),
        dict(id="r15_t50_base", value=t50["base"], unit="usd", note=note.format("topstep_dll.csv", "Topstep 50K pool, net a year since Dec 2019, 0 tick, as published")),
        dict(id="r15_t50_dll", value=t50["dll"], unit="usd", note=note.format("topstep_dll.csv", "the same with the daily loss limit")),
        dict(id="r15_l25_past", value=past, unit="count", note=note.format("dll_days.csv", "Lucid 25K funded account-days past the $600 limit, 0 tick")),
        dict(id="r15_l25_days", value=days, unit="count", note=note.format("dll_days.csv", "Lucid 25K funded traded account-days, 0 tick")),
        dict(id="r15_l25_most", value=most, unit="usd", note=note.format("dll_days.csv", "the most any of them went past the limit")),
        dict(id="r15_l50_A_base", value=l50["A"][0], unit="pct", note=note.format("longs_evals.csv", "Lucid 50K evaluation pass rate, Dec 2019 - Nov 2022, 0 tick, as built")),
        dict(id="r15_l50_A_long", value=l50["A"][1], unit="pct", note=note.format("longs_evals.csv", "the same with the overnight trade long only")),
        dict(id="r15_l50_B_base", value=l50["B"][0], unit="pct", note=note.format("longs_evals.csv", "Lucid 50K evaluation pass rate, Dec 2022 - Nov 2026, 0 tick, as built")),
        dict(id="r15_l50_B_long", value=l50["B"][1], unit="pct", note=note.format("longs_evals.csv", "the same with the overnight trade long only")),
        dict(id="r15_wait_A_now", value=wt["A"][0], unit="ratio", note=note.format("timing.csv", "Lucid 25K passes per 100 sessions of one slot, Dec 2019 - Nov 2022, 0 tick, buying at once")),
        dict(id="r15_wait_A_wait", value=wt["A"][1], unit="ratio", note=note.format("timing.csv", "the same, waiting for a weak 5 sessions")),
        dict(id="r15_wait_B_now", value=wt["B"][0], unit="ratio", note=note.format("timing.csv", "Lucid 25K passes per 100 sessions of one slot, Dec 2022 - Nov 2026, 0 tick, buying at once")),
        dict(id="r15_wait_B_wait", value=wt["B"][1], unit="ratio", note=note.format("timing.csv", "the same, waiting for a weak 5 sessions")),
    ]


def pools(rnd, typ, variant, line_tag):
    """A pool pick's change a year and noise band in each half, from stage_p.csv, checked against summary.txt."""
    d = os.path.join(HERE, f"results_fresh_r{rnd}")
    p = pd.read_csv(os.path.join(d, "stage_p.csv"))
    x = p[(p["type"] == typ) & (p["variant"] == variant)].set_index("half")
    ch = {h: int(x.loc[h, "change"]) for h in ("A", "B")}
    bd = {h: int(x.loc[h, "band"]) for h in ("A", "B")}
    assert set(x["verdict"]) == {"ADOPT"}
    summ = open(os.path.join(d, "summary.txt")).read()
    line = [s for s in summ.splitlines() if s.startswith(line_tag)]
    assert len(line) == 1 and line[0].endswith("-> ADOPT")
    assert f"A +{ch['A']:,} (band {bd['A']:,}," in line[0] and f"B +{ch['B']:,} (band {bd['B']:,}," in line[0]
    return ch, bd


def plan_row(path):
    r = next(x for x in csv.DictReader(open(os.path.join(HERE, path, "summary.csv"))) if x["scenario"] == "his order")
    assert int(r["starts"]) == 205
    return int(r["total36_median"]), int(r.get("total36_p10") or 0)


def rounds16_17(nums):
    c16, b16 = pools(16, "T150n", "funded pick", "T150n funded pick")
    c17, b17 = pools(17, "T50n", "funded pick", "T50n funded pick")
    bm, bp = plan_row("results_fresh_r16/ladder/book")
    pm, pp = plan_row("results_fresh_r16/ladder/T150n_on_pyr_ib_F1_F3_B1")
    qm, _ = plan_row("results_fresh_r17/ladder/T50n_book_on_pyr_ib_F1_F3_MID")
    need(f"| Topstep 150K | **funded pick** | **+{c16['A']:,}** ({b16['A']:,}) | **+{c16['B']:,}** ({b16['B']:,}) |")
    need(f"| his order | {usd(bm)} / {usd(bp)} | {usd(pm)} / {usd(pp)} |")
    need(f"Topstep 50K **adopted** (A +{usd(c17['A'])} vs band {usd(b17['A'])}, B +{usd(c17['B'])} vs {usd(b17['B'])}")
    need(f"his order {usd(bm)} → {usd(qm)} (funded pick)")
    n16, n17 = "round 16 (results_fresh_r16, on the rebuild): ", "round 17 (results_fresh_r17, on the rebuild): "
    nums += [
        dict(id="r16_A", value=c16["A"], unit="usd", note=n16 + "Topstep 150K funded pick, change in net a year vs the book, Dec 2019 - Nov 2022 (stage_p.csv)"),
        dict(id="r16_B", value=c16["B"], unit="usd", note=n16 + "the same, Dec 2022 - Nov 2026"),
        dict(id="r16_band_A", value=b16["A"], unit="usd", note=n16 + "its noise band, Dec 2019 - Nov 2022"),
        dict(id="r16_band_B", value=b16["B"], unit="usd", note=n16 + "its noise band, Dec 2022 - Nov 2026"),
        dict(id="r16_book_med", value=bm, unit="usd", note=n16 + "the plan as built, 205 starts, 36 months after tax: median (ladder/book/summary.csv)"),
        dict(id="r16_book_p10", value=bp, unit="usd", note=n16 + "the same, 10th percentile"),
        dict(id="r16_pick_med", value=pm, unit="usd", note=n16 + "the plan with the Topstep 150K pick: median (ladder/T150n_on_pyr_ib_F1_F3_B1/summary.csv)"),
        dict(id="r16_pick_p10", value=pp, unit="usd", note=n16 + "the same, 10th percentile"),
        dict(id="r17_A", value=c17["A"], unit="usd", note=n17 + "Topstep 50K funded pick, change in net a year vs the book, Dec 2019 - Nov 2022 (stage_p.csv)"),
        dict(id="r17_B", value=c17["B"], unit="usd", note=n17 + "the same, Dec 2022 - Nov 2026"),
        dict(id="r17_band_A", value=b17["A"], unit="usd", note=n17 + "its noise band, Dec 2019 - Nov 2022"),
        dict(id="r17_band_B", value=b17["B"], unit="usd", note=n17 + "its noise band, Dec 2022 - Nov 2026"),
        dict(id="r17_pick_med", value=qm, unit="usd", note=n17 + "the plan with the Topstep 50K pick: median (ladder/T50n_book_on_pyr_ib_F1_F3_MID/summary.csv)"),
    ]


def n(where, unit):
    return V41.kpi("dec8_numbers", "value", where, unit)


DEC8_BLOCK = f"""<div class="onr-block" id="research-others">
<h3 id="research-others-h">Dec 8 to Dec 9: another session's three rounds</h3>
<p>Another Claude session ran these on its own rebuild of the NQ and S&amp;P 500 data, not on your MNQ file, so its dollar figures run higher than the rest of this site. None changes the indicator.</p>
<ol class="onr-list">
<li><b>Extra legs for evaluations and funded accounts (round 16): one pass, a coin flip in your plan.</b> Topstep 150K's funded accounts with three more legs made {n("r16_A", "usd")} and {n("r16_B", "usd")} a year more in the two periods, against noise bands of {n("r16_band_A", "usd")} and {n("r16_band_B", "usd")}. In your plan, on the same rebuild, a typical 3 years after tax went from {n("r16_book_med", "usd")} to {n("r16_pick_med", "usd")}, but the weakest tenth fell from {n("r16_book_p10", "usd")} to {n("r16_pick_p10", "usd")}.</li>
<li><b>Three new parts and two evaluation trades a day (round 17): nothing from the new parts.</b> One Topstep 50K set passed ({n("r17_A", "usd")} and {n("r17_B", "usd")} a year more, against bands of {n("r17_band_A", "usd")} and {n("r17_band_B", "usd")}), but through two opening-momentum legs round 7 had already tested, not the new parts, and your plan barely moved ({n("r16_book_med", "usd")} to {n("r17_pick_med", "usd")}).</li>
<li><b>{V41.kpi("dec9_numbers", "value", "a09_rules", "count")} trading rules under a strict guard against lucky finds (round 18): one survivor, A09.</b> It is rerun on your MNQ file in the search above: paper-trade it before adding it.</li>
</ol>
</div>
<div class="onr-block" id="research-ideas">
<h3 id="research-ideas-h">Dec 8: four ideas from the research</h3>
<ol class="onr-list">
<li><b>Topstep's daily loss limit, chosen at checkout for its doubled payout caps: yes at 150K, no at 50K.</b> At 150K the plan's day risk already fits inside the $3,000 limit, so only the cap changes: over the last 5 years at 1 tick the pool made {n("r15_t150_dll", "usd")} a year against {n("r15_t150_base", "usd")}, and its worst 12 months were {n("r15_t150_w_dll", "usd")} against {n("r15_t150_w_base", "usd")}. At 50K the $1,000 limit is below the plan's day risk and cuts trades: since Dec 2019 the pool made {n("r15_t50_dll", "usd")} a year against {n("r15_t50_base", "usd")}. Only new Combines with the limit chosen at checkout get the doubled cap.</li>
<li><b>Lucid's daily loss limit: keeping it on costs a few dollars, not trades.</b> Funded 25K accounts lost more than the $600 limit on {n("r15_l25_past", "count")} of {n("r15_l25_days", "count")} traded account-days, by at most {n("r15_l25_most", "usd")}. An evaluation's stop loses exactly the limit, so a tick of slippage puts it a few dollars past; the large overshoots came from the limit-down nights of Mar 9 and Mar 16 2020, when the price gapped through every stop.</li>
<li><b>The overnight trade, longs only: no for funded accounts and 25K evaluations; 50K evaluations wait for new sessions.</b> Lucid 50K evaluations passed more often with longs only in both periods ({n("r15_l50_A_base", "pct")} to {n("r15_l50_A_long", "pct")} and {n("r15_l50_B_base", "pct")} to {n("r15_l50_B_long", "pct")} at 0 tick), but the difference between longs and shorts was found in these same years, so it is checked again on a year of new sessions, about Dec 2027.</li>
<li><b>Starting an evaluation only after a weak 5 sessions: no.</b> Waiting for one cut the passes per 100 sessions of one evaluation slot from {n("r15_wait_A_now", "ratio")} to {n("r15_wait_A_wait", "ratio")} in 2019 to 2022 and from {n("r15_wait_B_now", "ratio")} to {n("r15_wait_B_wait", "ratio")} from Dec 2022.</li>
</ol>
</div>
"""

OLD_HEAD = ("<p class=\"onr-muted\">Tests on your MNQ and S&amp;P 500 futures files since the plan was set, Dec 3 to Dec 9 2026. "
            "Each was written down before it was run. None changed the indicator: v2.7.6 is still the version to use.</p>")
NEW_HEAD = ("<p class=\"onr-muted\">Every test since the plan was set, Dec 3 to Dec 9 2026, newest first, on your MNQ and S&amp;P 500 "
            "futures files unless a block says otherwise. Each was written down before it was run. None changed the indicator: "
            "v2.7.6 is still the version to use.</p>")
ANCHOR = '<div class="onr-block" id="research-tests">'


def page(out_page):
    src = os.path.join(HERE, "site_v41")
    os.makedirs(out_page, exist_ok=True)
    html = open(os.path.join(src, "index.html"), encoding="utf-8").read()
    for old, new in ((OLD_HEAD, NEW_HEAD), (ANCHOR, DEC8_BLOCK + ANCHOR)):
        assert html.count(old) == 1, old[:60]
        html = html.replace(old, new)
    with open(os.path.join(out_page, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(html)
    for f in ("app.js", "onr.css"):
        shutil.copy(os.path.join(src, f), os.path.join(out_page, f))
    return html


def main(out, out_page):
    # v41's datasets and page rebuild unchanged
    os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as t:
        V41.main(os.path.join(t, "data"), os.path.join(t, "page"))
        for f in os.listdir(os.path.join(t, "data")):
            assert open(os.path.join(t, "data", f)).read() == open(os.path.join(RES, "results_site_v41", f)).read(), f
        for f in ("index.html", "app.js", "onr.css"):
            assert open(os.path.join(t, "page", f), encoding="utf-8").read() == open(os.path.join(HERE, "site_v41", f), encoding="utf-8").read(), f
    nums = []
    round15(nums)
    rounds16_17(nums)
    html = page(out_page)
    used = set(re.findall(r'data-source="dec8_numbers" data-field="value" data-where="id=([A-Za-z0-9_]+)"', html))
    assert used == {x["id"] for x in nums}, used ^ {x["id"] for x in nums}
    d9 = {r["id"] for r in csv.DictReader(open(os.path.join(RES, "results_site_v41", "dec9_numbers.csv")))}
    assert set(re.findall(r'data-source="dec9_numbers" data-field="value" data-where="id=([A-Za-z0-9_]+)"', html)) <= d9
    V41.write(os.path.join(out, "dec8_numbers.csv"), nums)
    print(f"wrote dec8_numbers.csv ({len(nums)} figures) to {out} and the page to {out_page}; v41 rebuilt unchanged; every check passed")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
