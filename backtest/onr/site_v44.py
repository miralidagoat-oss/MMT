#!/usr/bin/env python3
"""Website v44 (Dec 23 2026): the new plan (rounds 66 and 67) as the page Your plan, the indicator v2.8 with its whole code, the prop firms (rounds 65 and 66), what
makes more and what costs most (round 64), and the free chart's 10 minutes of delay. The plan and the indicator of Dec 3 stay readable as Old plan; every older page says so.

usage: ONR_OD_K=0.05 python3 -I site_v44.py OUT_DIR PAGE_DIR
  OUT_DIR   the new and changed data files (results_mnq_dec2/results_site_v44)
  PAGE_DIR  the page (site_v44): v43's index.html, app.js and onr.css with the changes below
The new parts' words are in site_v44_parts/*.html, with v43's marks ([[x|unit]] bold, {{x|unit}} plain, <!--T:name--> a table); here x may also be n:id, an id of dec23_numbers.

Every figure is read from a committed result file or from the indicator's own file. Checks (asserted before anything is written):
  - each table's lines equal the README's typed ones where the README has them (need());
  - every figure and table names a data file, a row and a column that exist; every id of dec23_numbers is used;
  - the numbers in the hand-written texts all stand in the README;
  - the names of the inputs and of the panel's rows are the ones in the indicator's code, and the code on the page is that file, character by character;
  - the holidays follow from the calendar's rule and equal the dates typed in pine_panel.py;
  - v43's page and data rebuild unchanged (site_v43.py), and every old sentence replaced stood there exactly once.
"""
import csv
import os
import re
import sys
import tempfile
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import holidays  # noqa: E402
import r64_reminders as REM  # noqa: E402
import site_v41 as V41  # noqa: E402
import site_v43 as V43  # noqa: E402
from site_v43 import DO, L, MINUS, N, OFF, RES, RULES_, V, need, numbers_known, only, rows, swap, text, usd  # noqa: E402

PARTS = os.path.join(HERE, "site_v44_parts")
OLD = os.path.join(HERE, "site_v43")
PINE = os.path.join(HERE, "..", "..", "indicators", "onr_book.pine")
FULL, QUARTER, HALF = "the full edge", "a quarter of the edge gone", "half of the edge gone"
PLAN = "the new plan, money left in"      # round 67's payout rule: the plan now
TODAY = date(2026, 12, 23)
CODE = open(PINE, encoding="utf-8").read()


def f(x):
    return float(x)


def rh(x, nd=0):
    """rounded as the README's tables of rounds 64 to 67 are"""
    return float(f"{f(x):.{nd}f}") if nd else int(f"{f(x):.0f}")


def minus(s):
    return s.replace("-", MINUS)


def mon(x):
    """a month from a result file, or nothing; rounded as the README's tables are"""
    return "" if x in ("", "nan") else f"{f(x):.1f}"


def of100(x):
    """how many of 100 histories, rounded as the README's tables are"""
    return int(f"{100 * f(x):.0f}")


# ---------------------------------------------------------------- your plan
# step, account, price, the README's and the page's words for when; then the rule's numbers: max loss, the payout's cap, where the loss limit stands after a payout, keep the max loss in, smallest share of the cap, a winning day
STEPS = [
    ("1", "Lucid 25K", "$50.30", "now: one every 7 trading days, at most five open", "Now: one every 7 trading days, at most five open", 1000, 1000, 100, False, None, 100),
    ("2", "Topstep static 25K", "$75 once", "five Lucid accounts are open and $575 is there", "Five Lucid accounts are open and $575 is there", 1000, 4000, 0, False, None, 150),
    ("3", "Lucid 50K", "$88.20", "five Topstep accounts are open, $3,000 stays after buying", "Five Topstep accounts are open and $3,000 stays after buying", 2000, 2000, 100, True, 0.75, 150),
    ("4", "Topstep static 100K", "$199 once", "five Lucid 50K are open, $3,000 stays", "Five Lucid 50K are open and $3,000 stays", 4000, 10000, 0, True, 0.4, 150),
    ("5", "Lucid 150K", "$226.10", "five Topstep 100K are open, $5,400 stays", "Five Topstep 100K are open and $5,400 stays", 4500, 3000, 100, True, 0.75, 250),
    ("6", "Topstep static 150K", "$279 once", "five Lucid 150K are open, $5,400 stays", "Five Lucid 150K are open and $5,400 stays", 6000, 12000, 0, True, 0.4, 150),
]


def go_steps():
    out = []
    for s, acc, price, said, when, mll, cap, lock, keep, share, day in STEPS:
        least = share * cap if keep else 500                               # the smallest payout worth asking for
        stays = lock + (mll if keep else 0)
        ask = max(1000, 2 * least, stays + least)                          # a payout is at most half the profit and leaves what has to stay in
        full = max(2 * cap, stays + cap)
        need(f"| {s} | {acc} | {price} | {said} | {usd(ask)} | {usd(least)}, up to {usd(cap)} from {usd(full)} on |")
        numbers_known(when)
        out.append(dict(id=f"s{s}", step=int(s), title=f"{s}. {acc}", account=acc, price=price, buy_when=when, ask_from_usd=int(ask), pays_usd=int(least), cap_usd=cap, full_from_usd=int(full), days=f"5 days of ${day} or more"))
    return out


ROAD = [("First payout: from here on payouts pay first", "The first payout: from here on payouts pay first", "first payout"), ("Your own money is back", "Your own money is back", "own money back"),
        ("Topstep static 25K", "Topstep static 25K", "Topstep joins"), ("Lucid 50K", "Lucid 50K", "Lucid 50K"), ("Topstep static 100K", "Topstep static 100K", "Topstep's middle account"),
        ("Lucid 150K", "Lucid 150K", "Lucid 150K"), ("Topstep static 150K", "Topstep static 150K", "Topstep's top account")] + [
        (f"{m} made", f"**{m}** made", m) for m in ("$1,000", "$5,000", "$10,000", "$30,000", "$50,000", "$100,000")]


def road(histories="all", edge=FULL, plan=PLAN):
    return only([r for r in rows("results_r67", "road.csv") if (r["plan"], r["histories"], r["edge"]) == (plan, histories, edge)], (plan, histories, edge))


def go_road(nums):
    E, out = [road(edge=e) for e in (FULL, QUARTER, HALF)], []
    for i, (words, said, col) in enumerate(ROAD):
        cell = [(mon(e[f"{col}: average month"]), of100(e[f"{col}: share"]), mon(e[f"{col}: typical month"])) for e in E]
        need(f"| {said} | " + " | ".join(f"{a} ({b})" + (f", {c}" if c else "") for a, b, c in cell) + " |")
        when = TODAY + timedelta(round(f(cell[0][0]) * 30.44))
        out.append(dict(id=f"m{i + 1}", kind="Steps" if i < 7 else "Money made, after tax", step=words, full_month=cell[0][0], around=f"{when:%b %Y}", full_of_100=cell[0][1], full_half=cell[0][2] or "never",
                        quarter=f"{cell[1][0]} ({cell[1][1]})", half=f"{cell[2][0]} ({cell[2][1]})"))
        for k, w in (("first payout", "pay"), ("$10,000", "ten")):
            if col == k:
                nums += [dict(id=f"m_{w}", value=cell[0][0], unit="raw", note=f"results_r67/road.csv, the plan now, full edge: average month of the histories that get to: {k}"),
                         dict(id=f"m_{w}_100", value=cell[0][1], unit="count", note=f"results_r67/road.csv, the plan now, full edge: of 100 histories, how many get to: {k}")]
    return out


def go_months(nums):
    B = {(r["edge"], int(r["month"])): r for r in rows("results_r67", "by_month.csv")}
    out = [dict(month=0, full_usd=0, quarter_usd=0, half_usd=0, full_low_usd=0, full_high_usd=0, full_average_usd=0, quarter_average_usd=0, half_average_usd=0)]
    for m in range(1, 37):
        a, q, h = (B[e, m] for e in (FULL, QUARTER, HALF))
        out.append(dict(month=m, full_usd=int(a["typical_usd"]), quarter_usd=int(q["typical_usd"]), half_usd=int(h["typical_usd"]), full_low_usd=int(a["worst_tenth_usd"]), full_high_usd=int(a["best_tenth_usd"]),
                        full_average_usd=int(a["average_usd"]), quarter_average_usd=int(q["average_usd"]), half_average_usd=int(h["average_usd"])))
    nums += [dict(id=f"under{m}", value=float(B[FULL, m]["below_pct"]), unit="pct", note=f"results_r67/by_month.csv, the plan now, full edge: share of the histories below what was put in after {m} months") for m in (6, 12)]
    for w, k in (("Full edge", "full"), ("A quarter gone", "quarter"), ("Half gone", "half")):
        for kind, col in (("average", f"{k}_average_usd"), ("typical", f"{k}_usd")):
            need(f"| {w} | {kind} | " + " | ".join(usd(out[m][col]) for m in (3, 6, 9, 12, 18, 24, 30, 36)) + " |")
    assert len(out) == 37 and len(B) == 108
    return out


def ends(r):
    return dict(average_usd=rh(r["average"]), typical_usd=rh(r["typical"]), worst_tenth_usd=rh(r["worst"]), best_tenth_usd=rh(r["best"]), loses_pct=rh(100 * f(r["loses"]), 1))


def go_expect(nums):
    want = [("full", "The edge of 2019 to 2026", "all", FULL), ("quarter", "A quarter of it gone", "all", QUARTER), ("half", "Half of it gone", "all", HALF),
            ("missed", "Full edge, but you miss one trade in ten", "10% missed", FULL), ("missed-quarter", "A quarter gone, and you miss one in ten", "10% missed", QUARTER),
            ("real", "The 205 real starts, one a week from Dec 2019 to Nov 2023", "real", FULL), ("before", "Built only from Dec 2019 to Nov 2022", "design", FULL),
            ("after", "Built only from Dec 2022 to Nov 2026", "confirmation", FULL)]
    out = [dict(id=i, what=w, **ends(road(h, e))) for i, w, h, e in want]
    d = {x["id"]: x for x in out}
    for i, h, e in (("full", "Dec 2019 - Nov 2026", "full"), ("quarter", "", "a quarter gone"), ("half", "", "half gone"), ("missed", "Dec 2019 - Nov 2026, one trade in ten missed", "full"), ("missed-quarter", "", "a quarter gone"),
                    ("real", "the 205 real starts", "full"), ("before", "Dec 2019 - Nov 2022", "full"), ("after", "Dec 2022 - Nov 2026", "full")):
        x = d[i]
        line = f"| {h} | {e} |"
        assert any(re.sub(r"\s+", " ", z).startswith(re.sub(r"\s+", " ", line)) and f"| {usd(x['average_usd'])} / {usd(x['typical_usd'])} |" in z and z.rstrip().endswith(f"/ {x['loses_pct']}% |") for z in README_LINES), (i, x)
    nums += [dict(id="y3", value=d["full"]["typical_usd"], unit="usd", note="results_r67/road.csv, the plan now, 2,000 histories of all sessions, full edge: typical 3 years after tax, own money taken off"),
             dict(id="y3_loses", value=d["full"]["loses_pct"], unit="pct", note="the same: share of the histories that end with less than was put in"),
             dict(id="y3q", value=d["quarter"]["typical_usd"], unit="usd", note="the same with a quarter of the edge gone: typical"),
             dict(id="y3q_loses", value=d["quarter"]["loses_pct"], unit="pct", note="the same with a quarter of the edge gone: share that ends with a loss")]
    head = CODE[CODE.index('f_row(0, "ONR Book v2.8"'):][:260]
    assert all(z in head for z in (usd(d["full"]["typical_usd"]), f"{d['full']['loses_pct']}%", usd(d["quarter"]["typical_usd"]), f"{d['quarter']['loses_pct']}%")), "the panel's first line has other figures"
    return out


def go_year(nums):
    """from road.txt, which rounds the full figures (road.csv has them with one decimal)"""
    out, txt = [], {}
    for block in re.split(r"\n(?=Dec 2019 - Nov 2026, )", "\n" + text("results_r67", "road.txt")):
        head = block.split("\n")[0].removeprefix("Dec 2019 - Nov 2026, ")
        m = re.search(rf"^{re.escape(PLAN)}((?:\s+-?[\d,]+){{6}})\s+after 1, 2, 3 years", block, flags=re.M)
        if m and head in (FULL, QUARTER, HALF):
            txt.setdefault(head, [int(x.replace(",", "")) for x in m[1].split()])
    for i, w, said, e in (("full", "The edge of 2019 to 2026", "The full edge", FULL), ("quarter", "A quarter of it gone", "A quarter gone", QUARTER), ("half", "Half of it gone", "Half gone", HALF)):
        r, v = road(edge=e), txt[e]
        assert all(abs(v[2 * y - 2 + k] - f(r[f"a month in year {y}: {w}"])) <= 1 for y in (1, 2, 3) for k, w in enumerate(("average", "typical"))), (e, v)
        cell = [f"{usd(v[2 * y - 2])} ({usd(v[2 * y - 1])})" for y in (1, 2, 3)]
        need(f"| {said} | " + " | ".join(cell) + " |")
        out.append(dict(id=i, edge=w, year1=cell[0], year2=cell[1], year3=cell[2]))
        if i == "full":
            nums += [dict(id=f"mo{y}", value=v[2 * y - 2], unit="usd", note=f"results_r67/road.txt, the plan now, full edge: an average month in year {y}, after tax and fees") for y in (1, 2, 3)]
    return out


def go_against(nums):
    names = [("old", "The plan until Dec 23", "the plan as it is"), ("r66", "Topstep's static 100K and 150K, paid as soon as allowed", "the new plan"), ("now", "The plan now: the bigger accounts are paid later", PLAN)]
    out, line = [], {FULL: [], QUARTER: []}
    for i, w, p in names:
        d = dict(id=i, plan=w)
        for k, e in (("", FULL), ("quarter_", QUARTER)):
            r = road(edge=e, plan=p)
            d.update({k + "average_usd": rh(r["average"]), k + "typical_usd": rh(r["typical"]), k + "loses_pct": rh(100 * f(r["loses"]), 1)})
            line[e].append((usd(rh(r["average"])), usd(rh(r["typical"])), f"{rh(100 * f(r['loses']), 1)}%"))
        out.append(d)
    for e, w in ((FULL, "Dec 2019 - Nov 2026 | full"), (QUARTER, " | a quarter gone")):
        need(f"| {w} | " + " | ".join(f"{a} / {b}" for a, b, _ in line[e]) + " | " + " / ".join(c for _, _, c in line[e]) + " |")
    nums += [dict(id="old_y3", value=out[0]["typical_usd"], unit="usd", note="results_r67/road.csv, the plan until Dec 23, full edge: typical 3 years")]
    return out


def go_limit():
    out = []
    for r in rows("results_r67", "limits.csv"):
        e = {FULL: "full", QUARTER: "c25", HALF: "c50"}[r["edge"]]
        lim = "none" if r["limit_usd"] == "no limit" else r["limit_usd"]
        out.append(dict(id=f"{e}-{r['every']}-{lim}", edge=r["edge"], every=int(r["every"]), limit=lim, year1_usd=int(r["year1_usd"]), three_years_usd=int(r["typical_usd"]), average_usd=int(r["average_usd"]),
                        worst_tenth_usd=int(r["worst_tenth_usd"]), loses_pct=float(r["loses_pct"]), never_paid_pct=float(r["never_paid_pct"])))
    by = {x["id"]: x for x in out}
    assert len(by) == len(out) == 63
    for lim, w in (("500", "$500"), ("1000", "$1,000"), ("1500", "$1,500"), ("2000", "$2,000"), ("3000", "$3,000"), ("5000", "$5,000"), ("none", "No limit")):
        for e, said in (("full", "As in 2019-26"), ("c25", "A quarter gone"), ("c50", "Half gone")):
            need(f"| {w if e == 'full' else ''} | {said} | " + " | ".join(f"{usd(by[f'{e}-{p}-{lim}']['three_years_usd'])} | {by[f'{e}-{p}-{lim}']['loses_pct']}%" for p in (3, 5, 7)) + " |")
    a, b = by["full-7-1000"], road()
    assert (a["three_years_usd"], a["loses_pct"]) == (rh(b["typical"]), rh(100 * f(b["loses"]), 1)), "the limit table's own plan is the plan"
    return out


WHY = [  # the line in why_3y.txt, the README's words, the page's words
    ("the old calculation: 205 real starts, old rules", "The old calculation ($238,845 on your original MNQ file, this on the file rebuilt in December)", "The old calculation: 205 starts, the rules before December"),
    ("+ today's contract size", "Today's contract size", "Today's contract size"),
    ("+ Topstep's 5 Combines a month (since Dec 16)", "Topstep sells only 5 Combines a month without its daily loss limit (since Dec 16 2026)", "Topstep sells only 5 Combines a month without its daily loss limit (since Dec 16)"),
    ("+ your funded account is there from the start", "Your funded account is there from the start", "Your funded account is there from the start"),
    ("+ 2,000 reshuffled histories, not one path", "2,000 reshuffled histories instead of 205 starts that overlap", "2,000 reshuffled histories instead of 205 starts that overlap"),
    ("+ Topstep's call-up after every $40,000", "Topstep's call-up: after every $40,000 of payouts all funded accounts there close, new ones 14 days later", "Topstep's call-up: after every $40,000 of payouts all funded accounts there close"),
    ("+ at most $1,000 of your own money", "At most $1,000 of your own money", "At most $1,000 of your own money"),
    ("+ payouts first: the plan now", "Payouts first: the plan until Dec 23", "Payouts first: the plan until Dec 23"),
]


def why_less():
    out, t = [], text("results_audit", "why_3y.txt")
    last = None
    for i, (line, said, words) in enumerate(WHY):
        m = only(re.findall(rf"^{re.escape(line)}\s+([\d,]+)\s", t, flags=re.M), line)
        v = int(m.replace(",", ""))
        out.append(dict(id=f"w{i + 1}", change=words, typical_usd=v, difference_usd="" if last is None else v - last, said=said))
        last = v
    for i, (p, said, words) in enumerate((("the new plan", "Topstep's static 100K and 150K instead of its monthly 50K and 150K (*Round 66*)", "Topstep's static 100K and 150K instead of its monthly 50K and 150K (round 66)"),
                                          (PLAN, "The bigger accounts are paid later (*Round 67*): the plan now", "The bigger accounts are paid later: the plan now (round 67)"))):
        v = rh(road(plan=p)["typical"])
        out.append(dict(id=f"w{i + 9}", change=words, typical_usd=v, difference_usd=v - last, said=said))
        last = v
    whys = {x: only(re.findall(rf"^{re.escape(a)}\s+[\d,]+\s+([+-][\d,]+)\s", t, flags=re.M), a) for x, (a, _, _) in zip((o["id"] for o in out[1:8]), WHY[1:])}
    for x in out:
        d = x["difference_usd"]
        if x["id"] in whys:                      # the file's own difference is of the unrounded amounts
            x["difference_usd"] = d = int(whys[x["id"]].replace(",", ""))
        need(f"| {x.pop('said')} | {usd(x['typical_usd'])} | " + ("|" if d == "" else f"{'+' if d > 0 else ''}{usd(d)} |"))
    return out


def tested(r):
    """one half of a test: the average against the reference in percent, the share of losses in points"""
    return minus(f"{f(r['more_pct']):+.1f}%, {f(r['loss_points']):+.1f}")


def go_tests():
    P = {(r["setup"], r["part"], r["edge"]): r for r in rows("results_r67", "payouts.csv")}
    T1, T2 = [], []
    groups = [("the big static accounts", "Topstep's static 100K and 150K"), ("all Topstep accounts", "All Topstep accounts"), ("every account from step 3 on", "Every account from step 3 on"), ("every account", "Every account")]
    for i, (g, w) in enumerate(groups):
        for k, share in (("0.25", "a quarter"), ("0.5", "half"), ("1", "all of it")):
            s = f"{g}: {k} x the maximum loss stays in"
            d = [P.get((s, p, e)) for p, e in (("design", FULL), ("design", QUARTER), ("confirmation", FULL), ("confirmation", QUARTER))]
            c = [tested(x) if x else "not run" for x in d]
            ok = all(d) and all(x["better"] == "yes" for x in d)
            chosen = (g, k) == ("every account from step 3 on", "1")
            need(f"| {'**' + w + '**' if chosen else w} | {share} | " + " | ".join(c) + f" | {'**chosen**' if chosen else 'yes' if ok else 'no'} |")
            T1.append(dict(id=f"t{i + 1}-{k}", accounts=w, stays=share, before=c[0], before_quarter=c[1], after=c[2], after_quarter=c[3], verdict="chosen" if chosen else "passes" if ok else "fails"))
    assert sum(x["verdict"] != "fails" for x in T1) == 8
    need("Eight of the twelve pass. The rule was the highest average on 2019-22 among them.")
    P = {(r["setup"], r["part"], r["edge"]): r for r in rows("results_r67", "least.csv")}
    both = {(r["part"], r["edge"]): r for r in rows("results_r67", "least_together.csv")}
    names = list(dict.fromkeys(k[0] for k in P))
    assert len(names) == 9
    order = ["Lucid 25K at least 75%", "Lucid 25K at least 100%", "Lucid 50K and 150K at least 50%", "Lucid 50K and 150K at least 75%", "Lucid 50K and 150K at least 100%", "Topstep static 25K at least 25%",
             "Topstep static 25K at least 50%", "Topstep static 100K and 150K at least 20%", "Topstep static 100K and 150K at least 40%"]
    for i, w in enumerate(order + ["both"]):
        get = (lambda p, e: both[p, e]) if w == "both" else (lambda p, e, w=w: P.get((w + " of the cap", p, e)))
        d = [get(p, e) for p, e in (("design", FULL), ("design", QUARTER), ("confirmation", FULL), ("confirmation", QUARTER))]
        c = [tested(x) if x else "not run" for x in d]
        ok = all(d) and all(x["better"] == "yes" for x in d)
        said = "**Both together: the rule now**" if w == "both" else w + " of the cap"
        need(f"| {said} | " + " | ".join(c) + f" | {'**chosen**' if w == 'both' else '**yes**' if ok else 'no'} |")
        T2.append(dict(id=f"l{i + 1}", asked="Both that pass, together: the rule now" if w == "both" else said, before=c[0], before_quarter=c[1], after=c[2], after_quarter=c[3], verdict="chosen" if w == "both" else "passes" if ok else "fails"))
    return T1, T2


# ---------------------------------------------------------------- the prop firms
SAID = {"MyFundedFutures": "My Funded Futures"}                               # as the firms write themselves
STEP = ("first funded account", "first payout", "own money back", "$1,000", "$5,000", "$10,000", "$30,000", "$50,000", "$100,000")
COLS = ("funded", "payout", "back", "k1", "k5", "k10", "k30", "k50", "k100")


def name_of(g):
    return SAID.get(g, g)


def account_of(start):
    p = start.replace("static (Labs)", "static").replace("monthly, daily limit", "daily-limit").split(" | ")
    return p[1] if p[1].endswith(" " + p[2]) else " ".join(p[1:])


def group_of():
    return {r["firm"]: r["group"] for r in rows("results_r66", "trust.csv")}


GROUP = {"trusted": "The four you can trust", "second": "Second group: old enough and rated well, but nobody outside counts enough payouts, or too many complaints", "other": "The other 32"}


def firms_trust():
    out = []
    for r in rows("results_r66", "trust.csv"):
        a, b = r["paid_month_pipback"], r["paid_month_pickapropfirm"]
        paid = " and ".join(f"${f(x):.1f}" for x in (a, b) if x) + " million" if a or b else "not counted"
        score = r["trustpilot"] if r["trustpilot"] in ("", "hidden") else f"{r['trustpilot']} from {int(r['reviews']):,}"
        if r["group"] != "other":
            bold = f"**{r['firm']}**" if r["group"] == "trusted" else r["firm"]
            mark = " | ".join(r[k] if r[k] == "yes" else "**no**" for k in "ABCDE")
            cell = " / ".join(f"${f(x):.1f}M" if x else "-" for x in (a, b))
            need(f"| {bold} | {r['since']} | {cell} | {r['complaints_per_1000'] or '-'} | {score} | {mark} | {r['note']} |")
            assert (r["group"] == "trusted") == (r["B"] == r["C"] == "yes" and int(r["yes"]) >= 4)
        out.append(dict(id=r["firm"], firm=name_of(r["firm"]), kind=GROUP[r["group"]], shown="main" if r["group"] != "other" else "rest", since=r["since"] if r["since"] != "?" else "not found", paid=paid,
                        complaints=r["complaints_per_1000"] or "not counted", trustpilot=score or "no page", yes=f"{r['yes']} of 5", note=r["note"] or "Nothing special found."))
    assert [sum(x["kind"] == g for x in out) for g in GROUP.values()] == [4, 8, 32]
    return out


def months_row(r):
    """the README's cell: the average month of the histories that get there (how many of 100 do); never where nobody does"""
    out = []
    for s in STEP:
        p, m = of100(r[f"{s}: share"]), r[f"{s}: average month"]
        out.append("never" if m in ("", "nan") or p < 1 else f"{mon(m)} ({p})")
    return out


def firms_months():
    g, out = group_of(), []
    order = list(g)
    R = [r for r in rows("results_r66", "months.csv") if r["part"] == "confirmation"]
    for pick in ("safest", "highest average"):
        mine = [r for r in R if r["pick"] == pick]
        assert len(mine) == 44
        rank = {"trusted": 0, "second": 1, "other": 2}
        for r in sorted(mine, key=lambda r: (rank[g[r["firm"]]], f(r["loses"]), order.index(r["firm"]))):
            c, avg, lose = months_row(r), rh(r["average"]), rh(100 * f(r["loses"]), 1)
            if pick == "safest":
                said = f"**{r['firm']}**" if g[r["firm"]] == "trusted" else r["firm"]
                need(f"| {said} | {account_of(r['start'])} | {usd(avg)} | {usd(rh(f(r['average']) / 36))} | {lose}% | " + " | ".join(c) + " |")
            out.append(dict(id=f"{pick.split()[0]}:{r['firm']}", pick=pick.split()[0], kind=GROUP[g[r["firm"]]], firm=name_of(r["firm"]), account=account_of(r["start"]), average_usd=avg, month_usd=rh(f(r["average"]) / 36), loses_pct=lose, **dict(zip(COLS, c))))
    return out


def firms_alone():
    """the four trusted ones with a weaker edge"""
    W = {(r["firm"], r["part"], r["edge"]): r for r in rows("results_r66", "weaker.csv") if r["pick"] == "safest"}
    out = []
    for g in ("Lucid", "Tradeify", "Topstep", "MyFundedFutures"):
        c = [f"{usd(rh(W[g, p, e]['average']))}, {rh(100 * f(W[g, p, e]['loses']), 1)}%" for p in ("confirmation", "design") for e in (FULL, QUARTER, HALF)]
        acc = account_of(W[g, "confirmation", FULL]["start"])
        need(f"| **{g}** | {acc} | " + " | ".join(c) + " |")
        out.append(dict(id=g, firm=name_of(g), account=acc, late_full=c[0], late_quarter=c[1], late_half=c[2], early_full=c[3], early_quarter=c[4], early_half=c[5]))
    return out


def firms_gone():
    G = {(r["plan"], r["who"], r["when"], r["edge"]): r for r in rows("results_r66", "gone.csv") if r["part"] == "confirmation"}
    out = []
    for who, when in [("", "never")] + [(w, f"month {m}") for w in ("Lucid", "Topstep") for m in (3, 6, 12, 24)]:
        cell = lambda p, e: f"{usd(rh(G[p, who, when, e]['average']))}, {rh(100 * f(G[p, who, when, e]['loses']), 1)}%" if (p, who, when, e) in G else "-"                        # noqa: E731
        c = [cell(p, e) for p in ("the new plan", "Lucid alone") for e in (FULL, QUARTER)]
        need(f"| {f'{who} in {when}' if who else 'nobody'} | " + " | ".join(c) + " |")
        out.append(dict(id=f"g{len(out)}", who=f"{who}, in {when}" if who else "Nobody", plan=c[0], plan_quarter=c[1], alone=c[2] if c[2] != "-" else "", alone_quarter=c[3] if c[3] != "-" else ""))
    return out


def firms_third():
    T = {(r["reading"], r["part"], r["edge"]): r for r in rows("results_r66", "third_trusted.csv") if r["setup"] == "Tradeify | Select 300K | 300K, $30,000"}
    out = []
    for i, (k, said, words) in enumerate((("careful: called up after 10 payouts in all", "careful: after 10 payouts in all Tradeify closes everything", "Careful: after 10 payouts in all Tradeify closes everything. Count on this row"),
                                          ("as stated", "as its rules read: five payouts an account, and so on", "As its rules read: five payouts an account"),
                                          ("without the overnight trade", "as its rules read, without the overnight trade", "As its rules read, without the overnight trade"))):
        c = [f"{usd(rh(r['average']))} ({f(r['more_pct']):+.0f}%), {minus(format(f(r['loss_points']), '+.1f'))}" for r in (T[k, p, e] for p in ("design", "confirmation") for e in (FULL, QUARTER))]
        need(f"| {said} | " + " | ".join(c) + " |")
        out.append(dict(id=f"h{i + 1}", reading=words, before=c[0], before_quarter=c[1], after=c[2], after_quarter=c[3]))
    return out


# ---------------------------------------------------------------- round 64: being late, missing trades, what makes more
def late(nums):
    A = {int(r["minutes_late"]): r for r in rows("results_r64", "late.csv") if r["period"] == "Dec 2019 - Nov 2026"}
    O = {(r["what"], int(r["minutes_late"])): r for r in rows("results_r64", "late_others.csv")}
    ib, out = "first hour's orders, Dec 2019 - Nov 2026", []
    for m in (0, 1, 5, 10, 15, 30, 60):
        o, i = O["overnight trade", m], O[ib, m]
        v = [rh(x) for x in (o["funded_usd"], o["evaluation_usd"], A[m]["funded_drive_market_usd"], A[m]["evaluation_market_usd"], i["funded_usd"], i["with_a_market_order_usd"])]
        w = "On time" if m == 0 else "1 minute late" if m == 1 else f"{m} minutes late"
        if m == 10:
            need(f"| 3:10 PM, funded / evaluation | $30 / $27 | {usd(v[0])} / {usd(v[1])} (no real difference) |")
            need(f"| 6:35 AM, funded / evaluation | $61 / $32 | {usd(v[2])} / {usd(v[3])} |")
            need(f"| 7:30 AM orders, a day | $31 | {usd(v[5])}, or {usd(v[4])} if what has already gone is left out |")
        else:
            need(f"| {'On time' if m == 0 else '1 minute' if m == 1 else f'{m} minutes'} | " + " | ".join(map(usd, v)) + " |")
        out.append(dict(id=f"l{m}", late=w, night_funded_usd=v[0], night_eval_usd=v[1], drive_funded_usd=v[2], drive_eval_usd=v[3], orders_skipped_usd=v[4], orders_market_usd=v[5]))
    d = {(r["edge"], r["change"]): r for r in rows("results_r64", "levers.csv")}
    for i, e, w in (("late_full", FULL, "33%"), ("late_quarter", QUARTER, "47%")):
        r, p = d[e, "every 6:35 AM trade 10 minutes late"], d[e, "the plan as it is"]
        v = rh(100 * (1 - f(r["average_usd"]) / f(p["average_usd"])))
        assert f"{v}%" == w
        nums.append(dict(id=i, value=f"{v}%", unit="raw", note=f"results_r64/levers.csv, {e}: what every 6:35 AM trade 10 minutes late takes off the average 3 years of the plan until Dec 23"))
    need("Every 6:35 AM trade 10 minutes late takes 33% off the average three years of the old plan, 47% with a quarter of the edge gone")
    return out


LEVERS = [("missing trades", ["you miss 5% of the trades", "you miss 10% of the trades", "you miss 20% of the trades", "never there at 3:10 PM", "never there at 6:35 AM", "never there at 7:30-10 AM"]),
          ("being late", ["every 6:35 AM trade 5 minutes late", "every 6:35 AM trade 10 minutes late", "every 6:35 AM trade 30 minutes late"]),
          ("money", ["an evaluation costs $40.24", "$2,000 of your own money at most", "25% of a payout for tax instead of 30%", "the evaluation fees come off your taxable income"])]


def levers():
    d = {(r["edge"], r["change"]): r for r in rows("results_r64", "levers.csv")}
    names = {k for _, k in d}
    out = []
    for kind, xs in LEVERS:
        for x in xs:
            assert x in names, (x, sorted(names))
            a, q, p, pq = d[FULL, x], d[QUARTER, x], d[FULL, "the plan as it is"], d[QUARTER, "the plan as it is"]
            pc = lambda r, p: rh(100 * (f(r["average_usd"]) / f(p["average_usd"]) - 1))                                                                                            # noqa: E731
            said = x[0].upper() + x[1:]
            sg = lambda v: minus(f"{v:+d}%")                                                                                                                                         # noqa: E731
            need(f"| {said} | {usd(int(a['average_usd']))} ({sg(pc(a, p))}) | {usd(int(a['typical_usd']))} | {a['loses_pct']}% | {usd(int(q['average_usd']))} ({sg(pc(q, pq))}) | {usd(int(q['typical_usd']))} | {q['loses_pct']}% |")
            out.append(dict(id=f"v{len(out) + 1}", kind=kind[0].upper() + kind[1:], change=said, average=sg(pc(a, p)), loses_pct=float(a["loses_pct"]), quarter=sg(pc(q, pq)), quarter_loses_pct=float(q["loses_pct"])))
    return out


# ---------------------------------------------------------------- holidays, by the calendar's rule and against the dates typed in pine_panel.py
def closed_days():
    typed = {k: {date.fromisoformat(x) for x in re.findall(r"\d{4}-\d\d-\d\d", re.search(rf'^{k} = """(.*?)"""', open(os.path.join(HERE, "pine_panel.py"), encoding="utf-8").read(), flags=re.S | re.M)[1])}
             for k in ("OFF", "SHORT", "LONGER")}
    why = {(12, 25): "Christmas Day", (1, 1): "New Year's Day", (12, 24): "Christmas Eve"}
    out, d = [], TODAY
    while d < date(2027, 12, 31):
        d += timedelta(1)
        if d.weekday() > 4:
            continue
        shut, half = REM.closed(d), holidays.half_day(d)
        assert (d in typed["OFF"]) == shut and (d in typed["SHORT"]) == (half and not shut), d
        if not shut and not half:
            continue
        thanks = holidays.nth_weekday(d.year, 11, 3, 4)
        word = {holidays.nth_weekday(d.year, 1, 0, 3): "Martin Luther King Day", holidays.nth_weekday(d.year, 2, 0, 3): "Presidents Day", REM.easter(d.year) - timedelta(2): "Good Friday",
                holidays.last_weekday(d.year, 5, 0): "Memorial Day", holidays.observed(date(d.year, 6, 19)): "Juneteenth", holidays.observed(date(d.year, 7, 4)): "Independence Day",
                holidays.nth_weekday(d.year, 9, 0, 1): "Labor Day", thanks: "Thanksgiving", thanks + timedelta(1): "The day after Thanksgiving",
                holidays.observed(date(d.year, 12, 25)): "Christmas Day"}.get(d) or why[d.month, d.day]
        nxt = d + timedelta(1)
        while nxt.weekday() > 4 or REM.closed(nxt):
            nxt += timedelta(1)
        eve = nxt - timedelta(1)
        if shut:
            what = f"Closed, and no session the evening before. Back on {eve:%a} {eve:%b} {eve.day} at 3:00 PM"
            do = "Nothing"
        else:
            what = "Futures close at " + ("10:15 AM" if d in typed["LONGER"] else "10:00 AM")
            do = "Only the overnight trade of the evening before, out at 6:30 AM. No drive, no first hour" + ("" if d.weekday() == 4 or not REM.closed(d + timedelta(1)) else ". No trade that evening either")
        assert (d in typed["LONGER"]) == (word in ("Christmas Eve", "The day after Thanksgiving") or (d.month, d.day) == (7, 3)) or shut
        out.append(dict(id=f"{d:%Y-%m-%d}", year=f"{d:%Y}", day=f"{d:%a}, {d:%b} {d.day}", why=word, what=what, do=do))
    return out


# ---------------------------------------------------------------- the indicator
INPUTS = [  # the title in the code, what a funded Lucid 25K sets, a word on it
    ("Prop firm", "Lucid Flex", "Topstep comes later, with step 2 of your plan"),
    ("Phase", "FUNDED", "EVAL for an evaluation. One chart shows one account: add the indicator again for another one, or change this input"),
    ("Account size", "25K", "At Topstep your plan uses 25K, 100K Static and 150K Static"),
    ("P&L now ($ above the start; funded: after payouts)", "The account's profit now", "Every trading day after 1:00 PM and before 3:10 PM. The balance minus the start balance"),
    ("Highest P&L at the end of a day so far ($)", "0, or the highest one so far", "Only needed if the account was higher on an earlier day than now. The loss limit follows it"),
    ("Best day so far ($)", "0", "Only for evaluations: the best day may be at most 40% of the profit"),
    ("Payouts taken from this account", "0", "One more after each payout"),
    ("FUNDED: qualifying days since the last payout", "Count them", "Days of $100 or more at Lucid 25K. Five are needed"),
    ("FUNDED: P&L right after the last payout ($)", "0", "After a payout: the profit that was left"),
    ("The step you are at", "Start: no payout yet", "After your first payout: 1 Lucid 25K. The same on every chart"),
    ("Trading days since your first funded account of this size", "Count them", "At the weekend. Yours started about Dec 17 2026"),
    ("What one such account's trades made since then ($)", "Your trades' result", "At the weekend. After commission, without evaluation fees and payouts"),
    ("LUCID EVAL: consistency rule you bought", "40% (standard)", "50% only if you pay for that add-on"),
    ("Daily loss limit: bought with it", "On", "Your $50.30 price has it. It costs you nothing, the plan never risks more in a day"),
    ("EVAL: bracket width", "Wide x1.0 (recommended)", "Passed most often in every test window"),
    ("EVAL: no overnight trade into Thursdays and first Fridays", "On", "News at 5:30 AM on those days"),
    ("LUCID FUNDED: payout plan", "Close after the 4th payout (recommended)", "A 5th one would move you to a live account"),
    ("TOPSTEP FUNDED: payout path", "Standard (recommended)", "The one your plan uses"),
    ("Commission per MNQ, in and out ($)", "1.00", "Change it only if your platform charges something else"),
    ("FUNDED: contracts per trade", "Auto (ADR-normalised)", "The panel works them out from the daily range"),
    ("FUNDED / LIVE: skip the overnight trade", "Off", "If it is on, your funded chart never shows the 3:10 PM trade"),
    ("S&P 500 for the stretch score", "CME_MINI:ES1!", "The S&P 500 futures, as in the backtest"),
    ("Show panel", "On", "The table with all the numbers"),
    ("Show stop / target boxes", "On", "Where the stop and the target are"),
    ("Show trade labels", "On", "BUY, SELL and the exits on the chart"),
    ("Show the last 30 trades", "On", "A list of what the signals made"),
    ("Trade list position", "As you like", "The corner that the list is in"),
]
ROWS = [  # the panel's rows, top to bottom, as the code names them
    ("NO NEW PRICES", "Only when no price has come for a long time. Reload the chart, then check your trading platform"),
    ("CHART IS LATE", "Only when the chart is behind. Trade by the clock and read the prices on your trading platform"),
    ("Account", "The account these numbers are for: firm, size, how much is missing to the target, or how many payouts were taken"),
    ("Cushion / day budget", "How far the account is above its loss limit, and how much today's trades may still risk"),
    ("S&P stretch score", "BUY or SELL for 3:10 PM. Final from 1:30 PM on (1:40 on a late chart)"),
    ("NQ ADR (14 RTH days)", "The average daily range in points. Every stop and target is a part of it"),
    ("Size and stops now", "Contracts, stops and targets for the next trades, before they come, and which of them still fit into the day"),
    ("Last instruction", "What the last signal told you to do"),
    ("Open now", "What is open, as the chart sees it"),
    ("Action", "Yellow means: do this now. A payout, a wrong chart, an account to close"),
    ("Today's eval trigger", "Evaluations: whether today's one trade is still free"),
    ("Next payout", "Funded accounts: the balance to ask at, how much, and how many good days are missing"),
    ("Next step", "What comes next and when, with holidays and half days"),
    ("Live alarm", "Green, yellow or red: your live results against the backtest's"),
    ("Your plan: buy", "What to buy next, its price and the next date"),
    ("Skipped overnight signals", "Only when you skip the overnight trade"),
]


def pine_inputs():
    """the inputs' titles and groups in the code, in their order"""
    g = dict(re.findall(r'^(grp\w+) = "([^"]*)"', CODE, flags=re.M)) or dict(re.findall(r'string (grp\w+) = "([^"]*)"', CODE))
    out = []
    for m in re.finditer(r"^\s*(?:\w+ )?(\w+) = input\.(\w+)\((.*)$", CODE, flags=re.M):
        a = m[3]
        title = re.match(r'(?:"[^"]*"|[\w.\-]+), "([^"]*)"', a)
        group = re.search(r"group = (grp\w+)", a)
        assert title and group, m[0][:120]
        out.append((title[1], g[group[1]]))
    return out


def ind_inputs():
    P = pine_inputs()
    assert [a for a, _ in P] == [a for a, _, _ in INPUTS], ([a for a, _ in P], "the indicator's inputs changed")
    for v in ("40% (standard)", "Wide x1.0 (recommended)", "Close after the 4th payout (recommended)", "Standard (recommended)", "Auto (ADR-normalised)", "CME_MINI:ES1!", "Start: no payout yet", "Lucid Flex"):
        assert f'("{v}", ' in CODE or v == "Lucid Flex", v                      # the inputs' own defaults
    return [dict(id=f"i{k + 1}", group=g, input=t, value=v, note=n) for k, ((t, g), (_, v, n)) in enumerate(zip(P, INPUTS))]


def ind_rows():
    body = CODE[CODE.index('f_row(0, "ONR Book v2.8"'):CODE.index("// ---------- last 30 trades")]
    named = []
    for m in re.finditer(r"f_row\((\d+), ([^,]+), ", body):
        named += re.findall(r'"([^"]+)"', m[2]) or [m[2]]
    want = ["ONR Book v2.8"] + [a for a, _ in ROWS]
    assert [x if x != "alarmHead" else "Live alarm" for x in named] == want, named
    assert 'string alarmHead = "Live alarm"' in CODE
    return [dict(id=f"p{k + 1}", row=a, says=b) for k, (a, b) in enumerate(ROWS)]


def indicator_code(nums):
    """the whole file, a line a row; the sign in front keeps blanks at a line's start and empty lines whole"""
    ls = CODE.split("\n")
    assert ls[-1] == "" and all(ord(c) < 128 for c in CODE) and "\t" not in CODE and "\r" not in CODE
    ls = ls[:-1]
    assert ls[-1].startswith("// ========== end of ONR Book v2.8.") and ls[0].startswith("//@version=")
    assert not any(x != x.rstrip() for x in ls)
    check = 0                                    # the same sum in the page's script: a copy that isn't this file is not offered
    for c in CODE:
        check = (check * 31 + ord(c)) % 4294967296
    nums += [dict(id="code_lines", value=len(ls), unit="count", note="indicators/onr_book.pine: lines"),
             dict(id="code_chars", value=len(CODE), unit="count", note="indicators/onr_book.pine: characters"),
             dict(id="code_check", value=check, unit="count", note="indicators/onr_book.pine: a check sum over all characters (times 31, plus the character's number, modulo 2^32); the page works it out again")]
    return [dict(id=k + 1, code="|" + x) for k, x in enumerate(ls)]


def alarm_now():
    out = []
    for r in rows("results_ind28", "alarm_bands.csv"):
        out.append(dict(id=f"{r['account']}:{r['trading_days']}", account=f"{r['account']}, one funded account", trading_days=int(r["trading_days"]), typical_usd=int(r["middle"]), yellow_usd=int(r["yellow"]), red_usd=int(r["red"])))
    assert len(out) == 55 and len({x["account"] for x in out}) == 11
    v = [str(x) for r in out for x in (r["typical_usd"], r["yellow_usd"], r["red_usd"])]
    assert all(re.search(rf"(?<![\d.]){re.escape(x)}(?:\.0)?(?![\d])", CODE) for x in v), "the alarm's levels in the code are others"
    return out


# ---------------------------------------------------------------- hand-written tables; every number in them stands in the README
MORE_CORRECTIONS = [
    (DO, "Skip an entry that is minutes late (Dec 17)", "Take it at the market price: up to 15 minutes late in the morning, up to an hour at 3:10 PM, with stop and target from your own fill. After half an hour in the morning skip it"),
    (DO, "Nothing: I never told you that TradingView's free plan shows Nasdaq futures 10 minutes late", "Its signals are late too. Trade by the clock and read the prices on your trading platform. Real time is $7 a month on top of a paid plan"),
    (DO, "Take every payout as soon as the firm allows it", "Only at the two 25K accounts. From Lucid 50K on the whole maximum loss stays in the account: otherwise a static 150K is given up right after a $500 payout"),
    (RULES_, "Topstep's 50K and 150K Combines with the daily loss limit come next in your plan (Dec 22)", "Topstep's static 100K and 150K do: paid once instead of monthly, and better in both halves of the data"),
]
MORE_ROUNDS = [
    ("67", "Dec 23", "When to take a payout: 21 rules in the plan", "The bigger accounts keep their whole maximum loss and ask only for a payout worth it. A typical 3 years make $175,417 instead of $141,077. It is the plan now"),
    ("66", "Dec 23", "Which firm is the best that can also be trusted, and which accounts at Topstep", "Lucid stays first. Topstep's static 100K and 150K replace its monthly 50K and 150K. Tradeify's 300K can come much later"),
    ("65", "Dec 23", "Your strategy at 44 prop firms: 141 plans, 472 account types", "Only Boxcar's Flex 25K beats Lucid as the first purchase, and it opened on Sep 28 2026. Look again at the end of February"),
    ("64", "Dec 23", "What makes more, what costs most, and how late you can be", "Missed trades cost most: one in ten takes 14% off, never being there at 6:35 AM 90%"),
]


def hand_written(nums):
    C0, R0 = V43.CORRECTIONS, V43.ROUNDS
    kinds = [DO, OFF, RULES_]
    C = sorted(MORE_CORRECTIONS + C0, key=lambda x: kinds.index(x[0]))           # the newest first in each group
    C = [dict(id=f"c{i + 1}", kind=k, said=a, right=b) for i, (k, a, b) in enumerate(C)]
    R = [dict(id=f"r{a}", round=a, date=b, what=c, result=d) for a, b, c, d in MORE_ROUNDS + R0]
    for x in C:
        numbers_known(x["said"] + " " + x["right"])
    for x in R:
        numbers_known(x["what"] + " " + x["result"])
    seen = []
    for x in R:
        a = [int(v) for v in x["round"].split("-")]
        seen += list(range(a[0], a[-1] + 1))
    assert sorted(seen) == list(range(1, 68)), "every round once"
    nums.append(dict(id="n_rounds23", value=67, unit="count", note="rounds of research since the first review (README)"))
    return C, R


# ---------------------------------------------------------------- the tables of the new parts
K = "onr-left onr-kind"
TABLES = {  # name: (dataset, heading id, columns (field, format, words, class), options)
    "go_steps": ("go_steps", "go-steps-h", [("title", "text", "Step", N), ("price", "text", "Price", ""), ("buy_when", "text", "Buy it when", V)], dict(pairs=True)),
    "go_pay": ("go_steps", "go-pay-h", [("account", "text", "Account", N), ("ask_from_usd", "usd", "Ask from a profit of", ""), ("pays_usd", "usd", "It then pays", ""), ("cap_usd", "usd", "The most it pays", ""), ("full_from_usd", "usd", "Which needs a profit of", ""),
                                          ("days", "text", "Since the last payout", L)], dict(pairs=True)),
    "go_road": ("go_road", "go-when-h", [("step", "text", "Step", N), ("full_month", "text", "Month, on average", ""), ("around", "text", "That is about", ""), ("full_of_100", "num", "Of 100 histories get there", ""),
                                         ("full_half", "text", "Half of all are there by month", ""), ("quarter", "text", "A quarter of the edge gone", ""), ("half", "text", "Half of it gone", "")], dict(group="kind")),
    "go_year": ("go_year", "go-month-h", [("edge", "text", "The edge", N), ("year1", "text", "Year 1", ""), ("year2", "text", "Year 2", ""), ("year3", "text", "Year 3", "")], dict(strong="full")),
    "go_expect": ("go_expect", "go-expect-h", [("what", "text", "3 years, after tax", N), ("average_usd", "usd", "Average", ""), ("typical_usd", "usd", "Typical", ""), ("worst_tenth_usd", "usd", "1 in 10 below", ""),
                                               ("best_tenth_usd", "usd", "1 in 10 above", ""), ("loses_pct", "pct", "Ends with a loss", "")], dict(strong="full quarter")),
    "go_against": ("go_against", "go-against-h", [("plan", "text", "Plan", N), ("average_usd", "usd", "Average", ""), ("typical_usd", "usd", "Typical", ""), ("loses_pct", "pct", "Ends with a loss", ""),
                                                  ("quarter_average_usd", "usd", "A quarter gone: average", ""), ("quarter_typical_usd", "usd", "Typical", ""), ("quarter_loses_pct", "pct", "Ends with a loss", "")], dict(strong="now")),
    "why_less": ("why_less", "go-why-h", [("change", "text", "One change after another", N), ("typical_usd", "usd", "Typical 3 years", ""), ("difference_usd", "usd", "Difference", "")], dict(strong="w8 w10")),
    "go_stays": ("go_stays", "go-stays-h", [("accounts", "text", "Accounts", N), ("stays", "text", "Of the maximum loss stays in", L), ("before", "text", "2019 to 2022", ""), ("before_quarter", "text", "a quarter gone", ""),
                                            ("after", "text", "2022 to 2026", ""), ("after_quarter", "text", "a quarter gone", ""), ("verdict", "text", "Verdict", L)], dict(strong="t3-1")),
    "go_least": ("go_least", "go-least-h", [("asked", "text", "Asked for only", N), ("before", "text", "2019 to 2022", ""), ("before_quarter", "text", "a quarter gone", ""), ("after", "text", "2022 to 2026", ""),
                                            ("after_quarter", "text", "a quarter gone", ""), ("verdict", "text", "Verdict", L)], dict(strong="l10")),
    "closed_days": ("closed_days", "today-holidays-h", [("day", "text", "Day", K), ("why", "text", "Why", N), ("what", "text", "What happens (PT)", V), ("do", "text", "What you do", V)], dict(group="year", pairs=True)),
    "late": ("late", "ind-late-h", [("late", "text", "Your entry", N), ("night_funded_usd", "usd", "3:10 PM, funded", ""), ("night_eval_usd", "usd", "3:10 PM, evaluation", ""), ("drive_funded_usd", "usd", "6:35 AM, funded", ""),
                                    ("drive_eval_usd", "usd", "6:35 AM, evaluation", ""), ("orders_skipped_usd", "usd", "7:30 AM orders, gone ones left out", ""), ("orders_market_usd", "usd", "7:30 AM orders, gone ones at the market", "")], dict(strong="l10")),
    "levers": ("levers", "research-levers-h", [("change", "text", "Change, one at a time", N), ("average", "text", "Average 3 years", ""), ("loses_pct", "pct", "Ends with a loss", ""), ("quarter", "text", "Average, a quarter gone", ""),
                                               ("quarter_loses_pct", "pct", "Ends with a loss", "")], dict(group="kind")),
    "ind_inputs": ("ind_inputs", "ind-inputs-h", [("input", "text", "Input", N), ("value", "text", "Set it to", K), ("note", "text", "Good to know", V)], dict(group="group", pairs=True)),
    "ind_rows": ("ind_rows", "ind-rows-h", [("row", "text", "Row", N), ("says", "text", "What it tells you", V)], {}),
    "alarm_now": ("alarm_now", "ind-alarm-h", [("trading_days", "num", "Trading days", L), ("typical_usd", "usd", "Typical", ""), ("yellow_usd", "usd", "Yellow below", ""), ("red_usd", "usd", "Red below", "")], dict(group="account", scroll=True)),
    "firms_alone": ("firms_alone", "firms-alone-h", [("firm", "text", "Firm", N), ("account", "text", "Its safest account", K), ("late_full", "text", "2022 to 2026", ""), ("late_quarter", "text", "a quarter gone", ""), ("late_half", "text", "half gone", ""),
                                                     ("early_full", "text", "2019 to 2022", ""), ("early_quarter", "text", "a quarter gone", ""), ("early_half", "text", "half gone", "")], dict(strong="Lucid")),
    "firms_trust": ("firms_trust", "firms-trust-h", [("firm", "text", "Firm", N), ("since", "text", "Since", L), ("paid", "text", "Paid out in a month, two counts", ""), ("complaints", "text", "Complaints per 1,000 payouts", ""),
                                                     ("trustpilot", "text", "Trustpilot", ""), ("yes", "text", "Yes", ""), ("note", "text", "What to know", V)], dict(group="kind", filter="shown=main", pairs=True)),
    "firms_rest": ("firms_trust", "firms-rest-h", [("firm", "text", "Firm", N), ("since", "text", "Since", L), ("paid", "text", "Paid out in a month", ""), ("complaints", "text", "Complaints per 1,000 payouts", ""),
                                                   ("trustpilot", "text", "Trustpilot", ""), ("yes", "text", "Yes", ""), ("note", "text", "What to know", V)], dict(filter="shown=rest", scroll=True, pairs=True)),
    "firms_months": ("firms_months", "firms-months-h", [("firm", "text", "Firm", N), ("account", "text", "Its safest account", K), ("average_usd", "usd", "3 years, average", ""), ("month_usd", "usd", "A month, on average", ""),
                                                        ("loses_pct", "pct", "Ends with a loss", "")] + [(c, "text", w, "") for c, w in zip(COLS, ("First funded", "First payout", "Own money back", "$1,000", "$5,000", "$10,000", "$30,000", "$50,000", "$100,000"))],
                     dict(group="kind", filter="pick=safest", strong="safest:Lucid", scroll=True)),
    "firms_highest": ("firms_months", "firms-highest-h", [("firm", "text", "Firm", N), ("account", "text", "Its account with the highest average", K), ("average_usd", "usd", "3 years, average", ""), ("month_usd", "usd", "A month, on average", ""),
                                                          ("loses_pct", "pct", "Ends with a loss", "")] + [(c, "text", w, "") for c, w in zip(COLS, ("First funded", "First payout", "Own money back", "$1,000", "$5,000", "$10,000", "$30,000", "$50,000", "$100,000"))],
                      dict(group="kind", filter="pick=highest", scroll=True)),
    "firms_gone": ("firms_gone", "firms-gone-h", [("who", "text", "Who disappears", N), ("plan", "text", "Lucid and Topstep", ""), ("plan_quarter", "text", "a quarter gone", ""), ("alone", "text", "Lucid alone", ""), ("alone_quarter", "text", "a quarter gone", "")],
                   dict(strong="g0")),
    "firms_third": ("firms_third", "firms-third-h", [("reading", "text", "Tradeify's rules read", N), ("before", "text", "2019 to 2022", ""), ("before_quarter", "text", "a quarter gone", ""), ("after", "text", "2022 to 2026", ""),
                                                     ("after_quarter", "text", "a quarter gone", "")], dict(strong="h1")),
}


def table_html(name):
    if name not in TABLES:
        return V43.table_html(name)
    src, label, cols, o = TABLES[name]
    ths = "".join(f'<th data-field="{a}" data-fmt="{fmt}"' + (f' data-cls="{c}" class="onr-left"' if c else "") + f">{w}</th>" for a, fmt, w, c in cols)
    body = '<tbody data-draw="rtab"' + "".join(f' data-{k}="{o[k]}"' for k in ("filter", "group", "strong") if k in o) + "></tbody>"
    wrap = "onr-tablewrap onr-scroll" if o.get("scroll") else "onr-tablewrap"
    return (f'<div class="{wrap}">\n<table class="onr-table onr-sticky1{' onr-pairs' if o.get('pairs') else ''}" data-source="{src}" data-row-key="id" aria-labelledby="{label}">\n'
            f"<thead><tr>{ths}</tr></thead>\n{body}\n</table>\n</div>")


def expand(html, data):
    """v43's marks, with the new tables and n:id for an id of dec23_numbers"""
    for name in sorted(set(re.findall(r"<!--T:(\w+)-->", html))):
        html = html.replace(f"<!--T:{name}-->", table_html(name))

    def fig(m, tag):
        x, _, unit = m[1].rpartition("|")
        p = x.split(":", 2)
        src, field, key = ("dec22_numbers", "value", p[0]) if len(p) == 1 else ("dec23_numbers", "value", p[1]) if len(p) == 2 and p[0] == "n" else p
        r = [r for r in data[src] if str(r["id"]) == key]
        assert len(r) == 1 and str(r[0][field]) != "", (src, field, key)
        assert unit in V43.UNITS and (unit != "raw" or src in ("dec22_numbers", "dec23_numbers")), m[0]
        return f'<{tag} data-draw="kpi" data-source="{src}" data-field="{field}" data-where="id={key}" data-unit="{unit}">—</{tag}>'
    html = re.sub(r"\[\[([^\[\]]+)\]\]", lambda m: fig(m, "b"), html)
    html = re.sub(r"\{\{([^{}]+)\}\}", lambda m: fig(m, "span"), html)
    assert "[[" not in html and "{{" not in html and "<!--T:" not in html
    return html


TABS = [("today", "Today"), ("plan", "Your plan"), ("indicator", "Indicator"), ("firms", "Prop firms"), ("scaling", "Scaling study"), ("research", "Research"), ("overview", "5-year test"), ("topstep", "Topstep"), ("lucid", "Lucid"),
        ("years", "Every year"), ("details", "Details"), ("oldplan", "Old plan"), ("pictures", "Pictures")]
VIEWS = V43.VIEWS
README_LINES = open(os.path.join(HERE, "README.md"), encoding="utf-8").read().split("\n")


# ---------------------------------------------------------------- the page
BANNER = ('\n<div class="onr-panel"><p><b>An older page.</b> It was made with the plan and the indicator of Dec 3 2026 (v2.7.6). What counts now is on <a href="#plan">Your plan</a> and '
          '<a href="#indicator">Indicator</a>.</p></div>')
LEDE = ('What to do each day, your plan, the indicator with its whole code, the prop firms, and every test behind it. Renewed on Dec 23 2026. Start with <a href="#today">Today</a>, and check there first whether '
        "your chart runs 10 minutes late.")


def part(name):
    return open(os.path.join(PARTS, name), encoding="utf-8").read().rstrip("\n")


def cut_id(html, start, end, new=""):
    """from the one place where start stands up to the next end"""
    assert html.count(start) == 1, (html.count(start), start)
    i = html.index(start)
    j = html.index(end, i)
    return html[:i] + new + html[j:]


def older_pages(S):
    """the old plan and the old indicator are named as such; S is {id: section}"""
    def sw(i, *pairs):
        for a, b in pairs:
            S[i] = swap(S[i], a, b)
    # the plan of Dec 3
    s = S.pop("plan")
    s = swap(s, '<section class="onr-page" id="plan" role="tabpanel" aria-labelledby="tab-plan" tabindex="-1" hidden>', '<section class="onr-page" id="oldplan" role="tabpanel" aria-labelledby="tab-oldplan" tabindex="-1" hidden>'
             '\n<div class="onr-panel"><p><b>The plan until Dec 23 2026.</b> It is kept because other pages refer to it. Don\'t trade by it: indicator v2.8 has no PLAN box and no ORB leg any more. What counts now is on '
             '<a href="#plan">Your plan</a>.</p></div>')
    s = swap(s, "<h2>Your plan: how to grow the accounts</h2>", "<h2>The old plan: how to grow the accounts</h2>")
    s = swap(s, 'aria-label="Your plan in six numbers, the main edition\'s defaults"', 'aria-label="The old plan in six numbers, the main edition\'s defaults"')
    s = swap(s, "Bold: your plan with the main edition's defaults.", "Bold: the plan of Dec 3 with the main edition's defaults.")
    m = re.search(r'to expect from where you are now, and ten years ahead are on <a href="#scaling">Scaling</a>', s)
    assert m
    s = swap(s, m[0], 'to expect from where you are now is on <a href="#plan">Your plan</a>, ten years ahead on <a href="#scaling">Scaling study</a>')
    s = swap(s, '(<a href="#scaling">Scaling</a> counts it)', '(<a href="#plan">Your plan</a> counts it)')
    S["oldplan"] = s
    # the 5-year test
    sw("overview", ("<h2>Your plan at Topstep: the last 5 years</h2>", "<h2>Topstep's monthly 50K: the last 5 years</h2>"),
       ("Nov 15 2021 to Nov 20 2026, with your setup: Topstep 50K", "Nov 15 2021 to Nov 20 2026, with the setup of the old plan: Topstep 50K"),
       ('What to expect from here on is on <a href="#scaling">Scaling</a>.', 'What to expect from here on is on <a href="#plan">Your plan</a>.'),
       ("Topstep: 5 XFAs + 5 Combines, your plan</span>", "Topstep: 5 XFAs + 5 Combines, the old plan</span>"),
       ('<td class="onr-left">5 + 5, your plan</td>', '<td class="onr-left">5 + 5, the old plan</td>'),
       ("<p>The indicator's Topstep setting follows these rules: <a href=\"#ts-run-h\">Running the indicator at Topstep</a>.", "<p>How the indicator handles Topstep now: <a href=\"#ts-run-h\">Running the indicator at Topstep</a>."))
    # Topstep
    sw("topstep", ("of your plan's setup is on <a href=\"#years\">", "of the old plan's setup is on <a href=\"#years\">"),
       ("Topstep tiles use the No Activation Fee path, the one you use.", "Topstep tiles use the No Activation Fee path."))
    S["topstep"] = cut_id(S["topstep"], '<h3 id="ts-run-h">Running the indicator at Topstep</h3>', "</div>", TS_RUN)
    # Lucid
    a = S["lucid"]
    i = a.index("<p>Lucid in your plan: 25K evals from the start")
    j = a.index("This page is Lucid Flex 50K", i)
    a = a[:i] + ('<p>In your plan Lucid is the 25K from the start, the 50K once five Topstep accounts are open and $3,000 stays, and later the 150K (<a href="#plan">Your plan</a>). ') + a[j:]
    a = swap(a, "with the 50% add-on, the add-on edition's setup: on the same prices", "with the 50% add-on: on the same prices")
    a = swap(a, "for your Topstep plan (<a href=\"#overview\">", "for the old Topstep plan (<a href=\"#overview\">")
    a = swap(a, "With the 40% rule, the main edition's default, it made", "With the 40% rule, the one you buy, it made")
    a = swap(a, 'This is the indicator\'s default from v2.3 (input "FUNDED: payout plan").', 'This is the indicator\'s default (input "LUCID FUNDED: payout plan").')
    m = re.search(r"The main edition defaults to the 40% rule and the add-on edition to the add-on\. If you buy it,", a)
    assert m
    a = swap(a, m[0], "The indicator is set to the 40% rule. If you buy the add-on,")
    a = swap(a, 'in your plan the median start-by-start difference after 3 years', 'in the old plan the median start-by-start difference after 3 years')
    a = swap(a, '<a href="#plan-orb">your plan</a>', '<a href="#plan-orb">the old plan</a>')
    S["lucid"] = a
    sw("years", ("The accounts here follow your Topstep plan: 50K,", "The accounts here follow the old Topstep plan: 50K,"))
    # Details
    sw("details", ("How your Topstep plan trades, what every figure includes, the data behind it, the indicator's live alarm levels, and the last 5 years in detail.",
                   "How the old Topstep plan traded, what every figure includes, the data behind it, and the last 5 years in detail."),
       ("From your plan's Topstep 150K step the ORB leg adds a 4th trade", "In the old plan the ORB leg added a 4th trade from the Topstep 150K step on"),
       ("behind the pages from Your plan to this one, unless a block says otherwise.", "behind the 5-year test, Topstep, Lucid, Every year, Details and Old plan, unless a block says otherwise."),
       ("Today, Scaling and the tests dated Dec 17 or later run on", "All other pages and the tests dated Dec 17 or later run on"),
       ("from your plan's Topstep 150K step.</dd>", "from the old plan's Topstep 150K step. Not used any more.</dd>"),
       ("<dt>Spare cash</dt><dd>In your plan:", "<dt>Spare cash</dt><dd>In the old plan:"),
       ("<dt>Went broke</dt><dd>In your plan:", "<dt>Went broke</dt><dd>In the old plan:"),
       ("site_v39.py builds this site's files and checks them against the indicator.", "site_v39.py to site_v44.py build this site's files and check them against the indicator."),
       ("<p class=\"onr-muted\">One run of your Topstep plan from Nov 15 2021", "<p class=\"onr-muted\">One run of the old Topstep plan from Nov 15 2021"))
    d = S["details"]
    d = cut_id(d, '<h3>Live alarm bands, one funded 50K account (an XFA)</h3>', '<div class="onr-tablewrap">',
               '<h3>The old live alarm levels, one funded 50K account (an XFA)</h3>\n<p class="onr-muted">The levels of v2.7.6. The new ones, for every kind of account, are on <a href="#ind-alarm">Indicator</a>. 20,000 bootstrap paths of the '
               "account's backtested days on your MNQ file over the last 5 years (Nov 15 2021 to Nov 20 2026), in blocks of 10 sessions. Yellow is the 5th percentile and red the 1st, without the ORB leg and with the overnight trade kept.</p>\n")
    d = swap(d, '<h3 id="rs-bands-h">Live alarm bands for each setting, one funded 50K account</h3>', '<h3 id="rs-bands-h">The old levels for each setting of v2.7.6, one funded 50K account</h3>')
    m = re.search(r"<p>The panel picks the set that matches your settings: the ORB leg on or off, the overnight trade kept or skipped\. The first set is the table above\.</p>", d)
    assert m
    d = swap(d, m[0], "<p>The ORB leg on or off, the overnight trade kept or skipped. The first set is the table above.</p>")
    d = swap(d, "The indicator scales them by account size.</p>", "v2.7.6 scaled them by account size.</p>")
    S["details"] = d
    # Research
    r = S["research"]
    r = swap(r, "The indicator is still v2.7.6.", "The indicator is v2.8 since Dec 23, and in your Lucid accounts its trades are the same as in v2.7.6.")
    S["research"] = r
    for i in ("overview", "topstep", "lucid", "years", "details"):
        head = only(re.findall(rf'<section class="onr-page" id="{i}"[^>]*>', S[i]), i)
        S[i] = swap(S[i], head, head + BANNER)
    return S


TS_RUN = """<h3 id="ts-run-h">Running the indicator at Topstep</h3>
<p>Set "Prop firm" to Topstep. The indicator then follows Topstep's rules for the account size you pick:</p>
<ul class="onr-list">
<li><b>25K, 50K Static, 100K Static and 150K Static</b> are the Labs accounts, paid once. The maximum loss stays where it is and sits at $0 after the first payout. Your plan uses the 25K, the 100K Static and the 150K Static.</li>
<li><b>50K, 100K and 150K</b> without "Static" are the monthly Combines. Your plan doesn't buy them any more. "Daily loss limit: bought with it" matters at the 50K: $1,000 a day instead of $1,200.</li>
<li><b>Payouts:</b> Standard, or Consistency with "TOPSTEP FUNDED: payout path". The panel's row "Next payout" says from which profit on to ask, and how much.</li>
<li><b>Contracts a leg:</b> never more than 6 MNQ at 25K and 50K and 10 at 100K and 150K, the cap the backtest used for Topstep's Scaling Plan (<a href="#ts-cap-h">see below</a>). Check your account's own limit before you trade it.</li>
</ul>
"""


def index(data):
    html = open(os.path.join(OLD, "index.html"), encoding="utf-8").read()
    olds = {n: V43.expand(open(os.path.join(HERE, "site_v43_parts", n), encoding="utf-8").read().rstrip("\n"), OLD_DATA) for n in ("topstep_now.html", "research_top.html")}
    for n, o in olds.items():
        html = swap(html, o, expand(part(n), data))
    html = swap(html, only(re.findall(r'<p class="onr-lede">.*?</p>', html, flags=re.S), "lede"), f'<p class="onr-lede">{LEDE}</p>')
    found = re.findall(r'(<section class="onr-page" id="(\w+)".*?</section>)', html, flags=re.S)
    S = {i: b for b, i in found}
    assert list(S) == ["today", "scaling", "plan", "overview", "topstep", "lucid", "years", "details", "research", "pictures"], list(S)
    first, last = html.index(found[0][0]), html.index(found[-1][0]) + len(found[-1][0])
    head, foot = html[:first], html[last:]
    S = older_pages(S)
    for i in ("today", "plan", "indicator", "firms", "scaling", "pictures"):
        S[i] = expand(part(i + ".html"), data)
    assert set(S) == {i for i, _ in TABS}
    tabs = "\n".join(f'<button type="button" role="tab" class="onr-tab" id="tab-{i}" aria-controls="{i}" aria-selected="{"false" if k else "true"}" tabindex="{-1 if k else 0}">{w}</button>' for k, (i, w) in enumerate(TABS))
    a, b = head.index('<button type="button" role="tab"'), head.index("</nav>")
    head = head[:a] + tabs + "\n" + head[b:]
    for k, (i, _) in enumerate(TABS):
        tag = only(re.findall(rf'<section class="onr-page" id="{i}"[^>]*>', S[i]), i)
        assert (" hidden>" in tag) == (k > 0), tag
    html = head + "\n\n".join(S[i] for i, _ in TABS) + foot
    ids = re.findall(r'\sid="([^"]+)"', html)
    assert len(ids) == len(set(ids)), sorted({x for x in ids if ids.count(x) > 1})
    want = set(re.findall(r'href="#([^"]+)"', html)) | {x for v in re.findall(r'aria-(?:labelledby|controls)="([^"]+)"', html) for x in v.split()} | set(re.findall(r'<label [^>]*for="([^"]+)"', html))
    assert want <= set(ids), sorted(want - set(ids))
    assert html.count("<section") == html.count("</section>") == len(TABS)
    for tag in ("div", "p", "ul", "ol", "li", "details", "figure", "table", "thead", "tbody", "select", "span", "a", "b", "h2", "h3", "h4", "pre", "button", "label", "summary"):
        assert len(re.findall(rf"<{tag}[ >]", html)) == html.count(f"</{tag}>"), tag
    words = re.sub(r"<[^>]+>", " ", html)
    for bad in ("Data is delayed\" in the chart\"s", "TODO", "XXX", "  ,", "—</b>—"):
        assert bad not in words, bad
    return html


JS_CODE = """// the indicator's code: shown, and copied only if every character is there
var codeSaid = '';
function codeText() {
var d = dash.data('indicator_code');
return d.status === 'ok' ? d.data.map(function (r) { return String(r.code).slice(1); }).join('\\n') + '\\n' : '';
}
function codeWhole(s) {   // the number of characters and a sum over all of them, as the file has them
var d = dash.data('dec23_numbers'), want = {}, sum = 0;
if (d.status !== 'ok') return false;
d.data.forEach(function (r) { want[r.id] = +r.value; });
for (var i = 0; i < s.length; i++) sum = (sum * 31 + s.charCodeAt(i)) % 4294967296;
return s.length > 0 && s.length === want.code_chars && sum === want.code_check;
}
dash.draw('code', function (el) { var s = codeText(); if (el.textContent !== s) el.textContent = s; });
dash.draw('code-said', function (el) {
var s = codeText();
el.textContent = codeSaid || (!s ? '—' : codeWhole(s) ? 'All lines are here.' : 'The code did not load completely. Reload the page before you copy it.');
});
document.querySelectorAll('#code-copy').forEach(function (b) {
b.addEventListener('click', function () {
var s = codeText(), say = function (t) { codeSaid = t; dash.draw('code-said'); };
if (!codeWhole(s)) return say('The code did not load completely. Reload the page before you copy it.');
var byHand = function () {
window.getSelection().selectAllChildren(document.getElementById('code-box'));
say('Your browser blocked the copy. The code is selected now: press Cmd+C (Ctrl+C on Windows).');
};
try { navigator.clipboard.writeText(s).then(function () { say('Copied. Paste it into the Pine Editor.'); }, byHand); } catch (e) { byHand(); }
});
});
"""
CSS_CODE = """.onr-code { margin: 0; max-height: 420px; overflow: auto; border: 1px solid var(--color-border-line); border-radius: var(--cds-radius); padding: var(--cds-pad-sm) var(--cds-pad-lg); font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 12px; line-height: 1.45; white-space: pre; tab-size: 4; }
@container (max-width: 600px) {
.onr-pairs thead { display: none; }
.onr-pairs tr { display: grid; gap: var(--cds-gap-xs); padding: var(--cds-pad-sm) 0; border-bottom: 1px solid var(--color-border-line); }
.onr-table.onr-pairs td { display: grid; grid-template-columns: 9em minmax(0, 1fr); gap: var(--cds-gap-sm); align-items: baseline; border: 0; padding: 0; min-width: 0; text-align: left; white-space: normal; }
.onr-pairs td::before { content: attr(data-l); color: var(--color-fg-muted); font-size: var(--cds-font-size-caption); font-weight: 400; }
.onr-table.onr-pairs tr > td:first-child { display: block; position: static; font-weight: var(--cds-font-weight-medium); }
.onr-pairs tr > td:first-child::before { content: none; }
.onr-pairs tr.onr-group { padding: var(--cds-pad-lg) 0 var(--cds-pad-xs); }
.onr-scroll .onr-pairs tr { padding-left: var(--cds-pad-sm); padding-right: var(--cds-pad-sm); }
}
.onr-code:focus-visible { outline: 2px solid var(--color-fg); outline-offset: 2px; }
#code-copy { color: var(--color-fg); background: var(--color-panel); border-color: var(--color-border-line); margin-right: var(--cds-pad-sm); }
"""


def script():
    js = open(os.path.join(OLD, "app.js"), encoding="utf-8").read()
    js = swap(js, "dash.draw('chart-scale-months'", "dash.draw('chart-go-months'")
    js = swap(js, "dash.data('scale_months')", "dash.data('go_months')")
    js = swap(js, "dash.data('scale_limit')", "dash.data('go_limit')")
    t25 = "T25: { mll: 1000, cap: 500, fmax: 6, target: 2000, cons: 0.5, ecap: 500, emax: 20 },\n"
    js = swap(js, t25, t25 + "T50S: { mll: 2000, cap: 1000, fmax: 6, target: 4000, cons: 0.5, ecap: 1000, emax: 40 },\n"
              "T100S: { mll: 4000, cap: 2000, fmax: 10, target: 8000, cons: 0.5, ecap: 2000, emax: 100 },\n"
              "T150S: { mll: 6000, cap: 3000, fmax: 10, target: 12000, cons: 0.5, ecap: 3000, emax: 150 },\n")
    # on a phone a table with class onr-pairs shows each cell beside its column's name (style())
    js = swap(js, "if (cls) td.className = cls;\ntr.appendChild(td);\n});\nout.push(tr);\n});\ntb.replaceChildren.apply(tb, out);",
              "if (cls) td.className = cls;\nif (table.classList.contains('onr-pairs')) td.setAttribute('data-l', th.textContent);\ntr.appendChild(td);\n});\nout.push(tr);\n});\ntb.replaceChildren.apply(tb, out);")
    i = js.rindex("})();")
    assert js[i:].strip() == "})();"
    return js[:i] + JS_CODE + js[i:]


def style():
    css = open(os.path.join(OLD, "onr.css"), encoding="utf-8").read()
    return swap(css, "@media print {\n", CSS_CODE + "\n@media print {\n")


def pictures():
    """the Pictures page: which picture is which part of which page and where it is stored (made by site_pictures.py)"""
    p = os.path.join(PARTS, "pictures.csv")
    if not os.path.exists(p):   # the first build, from which the pictures are taken
        print("NO PICTURES YET: don't publish this build")
        return [dict(id="none", page="", name="", view="", part=0, parts=0, picture="", small="", width_px=0, height_px=0, taken="")]
    out = list(csv.DictReader(open(p, encoding="utf-8")))
    names = dict(TABS)
    want = [(v, p) for v in VIEWS for p, _ in TABS if p != "pictures"]
    seen = []
    for r in out:
        assert names[r["page"]] == r["name"] and re.fullmatch(r"/_blob/[0-9a-f]{32}", r["picture"]) and re.fullmatch(r"/_blob/[0-9a-f]{32}", r["small"]), r
        if (r["view"], r["page"]) not in seen:
            seen.append((r["view"], r["page"]))
    assert seen == want, "a page or a view has no picture"
    for v, p in want:
        mine = [r for r in out if (r["view"], r["page"]) == (v, p)]
        assert [int(r["part"]) for r in mine] == list(range(1, len(mine) + 1)) and all(int(r["parts"]) == len(mine) for r in mine), (v, p)
    assert len({r["id"] for r in out}) == len({r["picture"] for r in out} | {r["small"] for r in out}) // 2 == len(out)
    words = part("pictures.html")
    assert [f"Taken on {t}, " in words for t in {r["taken"] for r in out}] == [True], "the page names another day"
    return out


def texts_known():
    """the numbers in the new pages' hand-written words stand in the README; the few that don't are named here with their source"""
    other = {"2019", "2022", "2026", "2027", "7:30", "6:30", "3:10", "1:40", "6:35", "3:00", "1:00", "1:30"}
    for n in ("plan.html", "indicator.html", "firms.html"):
        s = re.sub(r"\[\[[^\[\]]+\]\]|\{\{[^{}]+\}\}|<!--.*?-->|<[^>]+>", " ", part(n))
        for w in re.findall(r"(?<![\w.,:])\$?\d[\d,]*(?:\.\d+)?%?(?::\d\d)?", s):
            w = w.rstrip(",.")
            if w.strip("$%") in other or re.fullmatch(r"\d{1,2}", w) or ":" in w:
                continue
            assert re.search(rf"(?<![\d.,]){re.escape(w)}(?![\d%]|,\d|\.\d)", README), (n, w)


def dates_on_page():
    """the plan page's 18 dates after Dec 22 2026: every 7th trading day, half days count"""
    d, n, out = date(2026, 12, 22), 0, []
    while len(out) < 18:
        d += timedelta(1)
        if d.weekday() < 5 and not REM.closed(d):
            n += 1
            if n % 7 == 0:
                out.append(d)
    w = [f"{x:%b} {x.day}" for x in out]
    assert "The dates after Dec 22: " + ", ".join(w[:-1]) + f" and {w[-1]}." in part("plan.html"), w
    assert out[-1].year == 2027 and 19 * 50.30 <= 1000 < 20 * 50.30
    text_in_code = [re.search(rf"\b{x:%b} {x.day}\b", CODE) or re.search(rf"{x.month}, {x.day}\b|{x.month * 100 + x.day}\b", CODE) for x in out]
    assert all(text_in_code), "the indicator has other dates"


def main(out, out_page):
    global OLD_DATA
    os.makedirs(out, exist_ok=True)
    os.makedirs(out_page, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as t:   # v43's data and page rebuild unchanged
        V43.main(os.path.join(t, "data"), os.path.join(t, "page"))
        for x in os.listdir(os.path.join(t, "data")):
            assert open(os.path.join(t, "data", x)).read() == open(os.path.join(RES, "results_site_v43", x)).read(), x
        for x in ("index.html", "app.js", "onr.css"):
            assert open(os.path.join(t, "page", x), encoding="utf-8").read() == open(os.path.join(OLD, x), encoding="utf-8").read(), x
    OLD_DATA = {}
    for v in ("v39", "v40", "v41", "v42", "v43"):
        for x in os.listdir(os.path.join(RES, f"results_site_{v}")):
            OLD_DATA[x[:-4]] = rows(f"results_site_{v}", x)
    nums, D = [], {}
    D["go_steps"], D["go_road"], D["go_months"] = go_steps(), go_road(nums), go_months(nums)
    D["go_expect"], D["go_year"], D["go_against"], D["go_limit"], D["why_less"] = go_expect(nums), go_year(nums), go_against(nums), go_limit(), why_less()
    D["go_stays"], D["go_least"] = go_tests()
    D["firms_trust"], D["firms_months"], D["firms_alone"], D["firms_gone"], D["firms_third"] = firms_trust(), firms_months(), firms_alone(), firms_gone(), firms_third()
    D["late"], D["levers"] = late(nums), levers()
    D["closed_days"] = closed_days()
    D["ind_inputs"], D["ind_rows"], D["alarm_now"], D["indicator_code"] = ind_inputs(), ind_rows(), alarm_now(), indicator_code(nums)
    D["corrections"], D["rounds"] = hand_written(nums)
    D["pictures"] = pictures()
    nums.append(dict(id="firms", value=len(D["firms_trust"]), unit="count", note="futures prop firms compared in rounds 65 and 66"))
    D["dec23_numbers"] = nums
    assert len({x["id"] for x in nums}) == len(nums)
    # the same figure in two tables is the same figure
    e, a, r = {x["id"]: x for x in D["go_expect"]}, {x["id"]: x for x in D["go_against"]}, {x["month"]: x for x in D["go_months"]}
    assert e["full"]["typical_usd"] == a["now"]["typical_usd"] == r[36]["full_usd"] == D["why_less"][-1]["typical_usd"] and a["old"]["typical_usd"] == D["why_less"][7]["typical_usd"]
    assert e["quarter"]["typical_usd"] == a["now"]["quarter_typical_usd"] == r[36]["quarter_usd"] and e["half"]["typical_usd"] == r[36]["half_usd"]
    alone, most = {x["id"]: x for x in D["firms_alone"]}, {x["id"]: x for x in D["firms_months"]}
    for g in alone:
        m = most[f"safest:{g}"]
        assert alone[g]["late_full"] == f"{usd(m['average_usd'])}, {m['loses_pct']}%"
    texts_known()
    dates_on_page()
    data = {**OLD_DATA, **D}
    html = index(data)
    for name, (src, label, cols, o) in TABLES.items():
        assert src in D and all(c[0] in D[src][0] for c in cols), name
        assert o.get("group", cols[0][0]) in D[src][0] and set(o.get("strong", "").split()) <= {str(r["id"]) for r in D[src]}, name
        if "filter" in o:
            k, v = o["filter"].split("=")
            assert any(r[k] == v for r in D[src]), name
        assert html.count(f'data-source="{src}" data-row-key="id" aria-labelledby="{label}"') == 1, name
        assert len({str(r["id"]) for r in D[src]}) == len(D[src]), name
    js, css = script(), style()
    used = set(re.findall(r'data-source="dec23_numbers" data-field="value" data-where="id=([^"]+)"', html))
    assert used | {"code_check"} == {x["id"] for x in nums}, used ^ {x["id"] for x in nums}
    named = set(re.findall(r'data-source="(\w+)"', html)) | set(re.findall(r"dash\.data\('(\w+)'\)", js))
    assert named - {"kpis"} <= set(data), named - set(data)
    assert set(D) <= named, set(D) - named
    assert len(html.encode()) < 256 * 1024 and len(js.encode()) < 256 * 1024, (len(html.encode()), len(js.encode()))
    for k, r in D.items():
        V41.write(os.path.join(out, k + ".csv"), r)
    back = "\n".join(r["code"][1:] for r in csv.DictReader(open(os.path.join(out, "indicator_code.csv"), encoding="utf-8", newline=""))) + "\n"
    assert back == CODE, "the code on the page isn't the file"
    for x, s in (("index.html", html), ("app.js", js), ("onr.css", css)):
        with open(os.path.join(out_page, x), "w", encoding="utf-8") as fh:
            fh.write(s)
    gone = sorted(set(OLD_DATA) - named)
    print(f"wrote {len(D)} data files ({len(nums)} single figures, {sum(len(r) for r in D.values()):,} rows) to {out} and the page ({len(html.encode()):,} bytes) to {out_page}; v43 rebuilt unchanged; "
          f"the page no longer reads {', '.join(gone)}; every check passed")


README = "\n".join(README_LINES)
if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
