#!/usr/bin/env python3
"""Website v43 (Dec 22 2026): a Today page (when to trade, what fits, a calculator), a Scaling page (round 60), Topstep's
rules since Dec 16, and the Research page with everything checked again, rounds 59 and 61 and one table of every round.
The older pages stay, with the sentences that went out of date corrected.

usage: ONR_OD_K=0.05 python3 -I site_v43.py OUT_DIR PAGE_DIR
  OUT_DIR   the new data files and the corrected topstep_rules.csv (results_mnq_dec2/results_site_v43)
  PAGE_DIR  the page (site_v43): v42's index.html, app.js and onr.css with the changes below
The new parts' words are in site_v43_parts/*.html. In them [[x|unit]] and {{x|unit}} stand for one figure (bold / plain)
from a data file, x being an id of dec22_numbers or dataset:field:id, and <!--T:name--> for the table TABLES[name].

Every figure is read from a committed result file (results_r59, results_r60, results_r61, results_audit,
results_monitor) and nothing is typed in twice. Checks (asserted before anything is written):
  - each table's lines equal the README's typed ones where the README has them (need());
  - every figure and table names a data file, a row and a column that exist; every id of dec22_numbers is used;
  - the numbers in the hand-written texts (corrections, the table of rounds) all stand in the README;
  - v42's page and data rebuild unchanged (site_v42.py), and every old sentence replaced stood there exactly once.
"""
import ast
import csv
import json
import os
import re
import sys
import tempfile
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import account as ACC  # noqa: E402
import site_v41 as V41  # noqa: E402
import site_v42 as V42  # noqa: E402

RES = os.path.join(HERE, "results_mnq_dec2")
PARTS = os.path.join(HERE, "site_v43_parts")
OLD = os.path.join(HERE, "site_v42")
MINUS = "\u2212"
README = re.sub(r"\s+", " ", open(os.path.join(HERE, "README.md"), encoding="utf-8").read())


def need(text):
    assert re.sub(r"\s+", " ", text) in README, f"not in the README as typed: {text!r}"


def rh(x, nd=0):
    v = Decimal(str(x)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP)
    return int(v) if nd == 0 else float(v)


def usd(v):
    return (MINUS if v < 0 else "") + f"${abs(v):,.0f}"


def text(*p):
    return open(os.path.join(RES, *p), encoding="utf-8").read()


def rows(*p):
    return list(csv.DictReader(open(os.path.join(RES, *p), encoding="utf-8")))


def num(s):
    return float(str(s).replace(",", "").replace("+", "").replace("$", "").replace("%", "").strip())


def only(xs, what):
    assert len(xs) == 1, (what, len(xs))
    return xs[0]


# ---------------------------------------------------------------- round 60's tables of plans
def plan_line(line):
    """One line of plans.txt / risk.txt / info.txt B: its 46-character label, then the plan's figures."""
    name = line[:45].strip()
    left, _, right = line[45:].partition("|")
    f = left.split()
    assert len(f) == 9, line
    d = dict(name=name, y1=int(num(f[0])), y2=int(num(f[1])), y3=int(num(f[2])), p10=int(num(f[3])), p90=int(num(f[4])),
             broke=num(f[5]), m150=num(f[6]), pocket=int(num(f[7])), calls=num(f[8]))
    r = right.strip()
    m = re.fullmatch(r"(\d+)%,\s+([+-][\d,]+) (ok|-)", r)
    if m:
        d.update(better=int(m[1]), diff=int(num(m[2])), ok=m[3] == "ok")
    elif r:
        d["loses"] = num(re.fullmatch(r"([\d.]+)%", r)[1])
    return d


def sections(txt, first=1):
    """Blocks separated by blank lines, as {title: [lines after the column line]}."""
    out = {}
    for block in re.split(r"\n\s*\n", txt):
        ls = [x for x in block.split("\n") if x.strip()]
        if len(ls) > first:
            out[ls[0].strip()] = ls[first + 1:] if ls[first].startswith("  ") and "year 1" in ls[first] else ls[first:]
    return out


# the sixteen changes: id, words on the page, the README's words, verdict
CHANGES = [
    ("V5", "A Lucid 25K every 3 trading days", "**A Lucid 25K every 3 sessions**", "passes, and on the real starts too"),
    ("V4", "Every 5 trading days", "Every 5 sessions", "passes"),
    ("V6", "Every 10 trading days", "Every 10 sessions", "worse"),
    ("V1", "Topstep with the daily loss limit", "Topstep with the daily limit", "misses by 0.1 points of broke"),
    ("V14", "The same, with the old payout sizes", "The same, payouts kept at the old sizes", "misses the same way"),
    ("V2", "Topstep's static 50K and 150K", "Topstep's static 50K and 150K", "mixed"),
    ("V3", "With the daily limit, then the 250K Freedom", "With the daily limit, then the 250K Freedom", "misses the same way"),
    ("V15", "Old payout sizes, then the 250K Freedom", "Old payout sizes, then the 250K Freedom", "misses the same way"),
    ("V16", "Topstep's 25K as soon as there is $575", "Topstep's 25K as soon as there is $575", "no difference"),
    ("V12", "Twice the cash kept on hand", None, "no difference"),
    ("V13", "Half the cash kept on hand", None, "no difference, broke more often"),
    ("V7", "Payouts take over at $1,000, not $2,000", "Payouts take over once the business has $1,000, not $2,000", "no difference"),
    ("V8", "From 25K straight to 150K", "From 25K straight to 150K", "no difference"),
    ("V11", "Gold in every other big account", "Gold in every other big account", "worse"),
    ("V9", "Topstep's Challenges on the side", "Topstep's Challenges on the side", "much worse"),
    ("V10", "Tradeify from month 12", "Tradeify from month 12", "no: broke three times as often, and its terms forbid one bot across firms"),
]


def signed(v):
    return "$0" if v == 0 else ("+" if v > 0 else MINUS) + f"${abs(v):,.0f}"


def scale_changes(nums):
    sec = sections(text("results_r60", "plans.txt"))
    des = {x.split()[0]: plan_line(x) for x in sec["Without Topstep's call-up, design"] if x.startswith("V") and "half of gold" not in x}
    con = {x.split()[0]: plan_line(x) for x in sec["Without Topstep's call-up, confirmation"] if x.startswith("V") and "half of gold" not in x}
    now = plan_line(only([x for x in sec["Without Topstep's call-up, confirmation"] if x.startswith("today's plan")], "now"))
    assert set(des) == set(con) == {c[0] for c in CHANGES} and len(CHANGES) == 16
    out = []
    for vid, words, readme, verdict in CHANGES:
        a, b = des[vid], con[vid]
        passes = a["ok"] and b["ok"]
        assert passes == verdict.startswith("passes"), vid
        if "misses" in verdict:   # everything right but "broke" more than 0.5 points over today's plan
            assert a["ok"] and not b["ok"] and b["better"] >= 50 and b["diff"] > 0 and b["broke"] > now["broke"] + 0.5
        if readme:
            bold = readme.startswith("**")
            w = (lambda s: f"**{s}**") if bold else (lambda s: s)
            need(f"| {readme} | {w(signed(a['diff']))} | {w(signed(b['diff']))} | {w('%.1f%%' % b['broke'])} |")
        out.append(dict(id=vid, change=words, design_usd=a["diff"], confirm_usd=b["diff"], broke_confirm_pct=b["broke"], verdict=verdict))
    a, b = (des["V12"], con["V12"]), (des["V13"], con["V13"])
    need(f"| Twice / half the cash kept on hand | {signed(a[0]['diff'])} / {signed(b[0]['diff'])} | {signed(a[1]['diff'])} / {signed(b[1]['diff'])} "
         f"| {a[1]['broke']:.1f}% / {b[1]['broke']:.1f}% |")
    comb = [plan_line(x) for x in sec["The combined plan against today's plan"] if not x.startswith("    halves")]
    real = {d["name"]: d for d in comb}
    r_now, r_fast = real["today's plan, none, 205 real starts"], real["combined, none, 205 real starts"]
    assert r_fast["ok"]
    note = "round 60 (results_r60/plans.txt): "
    nums += [
        dict(id="s_broke_confirm", value=now["broke"], unit="pct", note=note + "today's plan, share of the 2022-26 histories that go broke, no call-ups"),
        dict(id="s_real_fast", value=r_fast["y3"], unit="usd", note=note + "205 real starts, a Lucid evaluation every 3 sessions, typical 3 years, no call-ups"),
        dict(id="s_real_now", value=r_now["y3"], unit="usd", note=note + "205 real starts, today's plan, typical 3 years, no call-ups"),
    ]
    return out


PLANS = (("now", "today's plan", "Every 7 trading days (your pace)"),
         ("fast", "the combined plan", "Every 3 trading days"),
         ("limit", "the combined plan with Topstep's daily limit from 50K on (added afterwards)", "Every 3, with Topstep's daily limit"))
EDGES = (("full", "as tested", "The full edge of 2019 to 2026"), ("quarter", "a quarter of the edge gone", "A quarter of the edge gone"),
         ("half", "half of the edge gone", "Half of the edge gone"), ("none", "no edge at all", "No edge left"))


def risk():
    sec = sections(text("results_r60", "risk.txt"))
    return {pid: {plan_line(x)["name"]: plan_line(x) for x in sec[f"{title}, with Topstep's call-up"]} for pid, title, _ in PLANS}


def scale_expect(rk):
    out = []
    for eid, ename, eword in EDGES:
        for pid, _, pword in PLANS:
            d = rk[pid][ename]
            out.append(dict(id=f"{pid}-{eid}", edge=eword, plan=pword, year1_usd=d["y1"], two_years_usd=d["y2"], three_years_usd=d["y3"],
                            worst_tenth_usd=d["p10"], best_tenth_usd=d["p90"], broke_pct=d["broke"], loses_pct=d["loses"]))
    t = {r["id"]: r for r in out}

    def line(head, r, bold=False):
        b = "**" if bold else ""
        return f"| {head} | " + " | ".join(f"{b}{x}{b}" for x in (usd(r["year1_usd"]), usd(r["two_years_usd"]), usd(r["three_years_usd"]),
                                                              usd(r["worst_tenth_usd"]), usd(r["best_tenth_usd"]), f"{r['loses_pct']:.1f}%")) + " |"
    need(line("As in 2019-26 | As now", t["now-full"]))
    need(line("**Every 3 sessions**", t["fast-full"], True))
    need(line("+ Topstep's daily limit", t["limit-full"]))
    for e, w in (("quarter", "A quarter gone"), ("half", "Half gone")):
        need(line(f"{w} | Every 3 sessions", t[f"fast-{e}"]))
        need(line("+ Topstep's daily limit", t[f"limit-{e}"]))
    need(line("All gone | Every 3 sessions", t["fast-none"]))
    return out


WRONG = [("as-tested", "as tested", "Nothing goes wrong"),
         ("lucid-closes", "Lucid closes all funded after each $100,000", "Lucid closes all funded accounts after each $100,000 it paid"),
         ("topstep-gone", "Topstep gone for good after $50,000 there", "Topstep ends it for good after $50,000"),
         ("lucid-gone", "Lucid gone for good after $50,000 there", "Lucid ends it for good after $50,000"),
         ("half-lucid-gone", "half the edge, Lucid gone at $50,000", "Half of the edge gone, and Lucid ends it at $50,000")]


def seeds(nums, ex):
    """seeds.txt: the same three plans on twelve other sets of random histories, for the note on the luck of the draw"""
    e = {x["id"]: x for x in ex}
    b = {x.split("\n")[0].strip(): x for x in re.split(r"\n\s*\n", text("results_r60", "seeds.txt"))}
    out = {}
    for i, name in (("now", "today's plan"), ("fast", "the combined plan"), ("limit", "the combined plan with Topstep's daily limit from 50K on (added afterwards)")):
        m = re.search(r"^  set 604:\s+([\d,]+)\s+([\d,]+)\s+([\d.]+)%", b[name], flags=re.M)   # the 3-year tables' own set: the same figures
        assert (int(num(m[1])), int(num(m[2])), float(m[3])) == tuple(e[f"{i}-full"][k] for k in ("three_years_usd", "worst_tenth_usd", "loses_pct")), name
        out[i] = [int(num(v)) for v in re.search(r"the twelve other sets: typical from ([\d,]+) to ([\d,]+), average ([\d,]+), standard deviation ([\d,]+)", b[name]).groups()]
    lo, hi = out["fast"][:2]
    need(f"On twelve other sets of 2,000 random histories the typical 3 years of \"every 3\" came out between {usd(lo)} and {usd(hi)}")
    assert "the order of the three plans (today's < combined < combined with the daily limit) is the same in 14 of 14 sets" in text("results_r60", "seeds.txt")
    note = "results_r60/seeds.txt: typical 3 years of a Lucid 25K every 3 sessions (call-ups on) on twelve other sets of 2,000 random histories, the {}"
    nums += [dict(id="s_seed_lo", value=lo, unit="usd", note=note.format("lowest")), dict(id="s_seed_hi", value=hi, unit="usd", note=note.format("highest"))]


def scale_wrong(rk):
    out = []
    for i, name, words in WRONG:
        d = rk["limit"][name]
        out.append(dict(id=i, what=words, three_years_usd=d["y3"], worst_tenth_usd=d["p10"], best_tenth_usd=d["p90"], loses_pct=d["loses"]))
    r = {x["id"]: x for x in out}
    need(f"typical 3 years, {usd(r['as-tested']['three_years_usd'])} without it")
    for i, w in (("lucid-closes", "Lucid closes all funded accounts after each $100,000 paid"), ("topstep-gone", "Topstep ends it for good after $50,000"),
                 ("lucid-gone", "Lucid ends it for good after $50,000"), ("half-lucid-gone", "Half the edge, and Lucid ends it at $50,000")):
        need(f"| {w} | {usd(r[i]['three_years_usd'])} | {usd(r[i]['worst_tenth_usd'])} |")
    return out


def info_line(line):
    """One line of info.txt A, C, D: label, then year 1, 3 years, worst and best tenth, broke, loses, pay | pocket ..."""
    name = line[:45].strip()
    p = line[45:].split("|")
    f = p[0].split()
    assert len(f) == 7 and len(p) == 4, line
    q = [int(num(x)) for part in p[1:] for x in part.split()]
    return dict(name=name, y1=int(num(f[0])), y3=int(num(f[1])), p10=int(num(f[2])), p90=int(num(f[3])), broke=num(f[4]), loses=num(f[5]),
                pay=num(f[6]), pocket6=q[0], pocket6_90=q[1], pocket=q[2], pocket_90=q[3], month=q[4], month_90=q[5])


def info():
    sec = sections(text("results_r60", "info.txt"))
    return {k: [info_line(x) for x in v if x[:1] not in "( " and re.search(r"\d%", x)] for k, v in sec.items() if k[:2] in ("A.", "C.", "D.") or k.startswith("the same with half")}


def scale_pace(inf):
    A = {d["name"].replace("every session", "every 1 sessions").split()[1]: d for d in inf["A. How fast to buy the Lucid 25K evaluations"]}
    H = {d["name"].replace("every session", "every 1 sessions").split()[1]: d for d in inf["the same with half of the edge gone"]}
    assert list(A) == ["1", "2", "3", "4", "5", "7", "10"] and list(H) == ["1", "2", "3", "5", "7"]
    out = []
    for k, d in A.items():
        words = {"1": "Every trading day", "7": "Every 7 (your pace)"}.get(k, f"Every {k}")
        h = H.get(k)
        out.append(dict(id=k, days=int(k), pace=words, dearest_month_usd=d["month"], pocket_usd=d["pocket"], pocket_90_usd=d["pocket_90"], year1_usd=d["y1"],
                        three_years_usd=d["y3"], worst_tenth_usd=d["p10"], broke_pct=d["broke"], half_three_years_usd=h["y3"] if h else ""))
        lab = {"1": "session", "3": "**3 sessions**", "7": "7 sessions (so far)"}.get(k, f"{k} sessions")
        b = "**" if k == "3" else ""
        need(f"| {lab} | {b}{usd(d['month'])}{b} | {b}{usd(d['pocket'])} / {usd(d['pocket_90'])}{b} | {b}{usd(d['y1'])}{b} | {b}{usd(d['y3'])}{b} "
             f"| {b}{usd(d['p10'])}{b} | {b}{d['broke']:.1f}%{b} | {b}{usd(h['y3']) if h else '–'}{b} |")
    return out


PAY_NOW, PAY_BEFORE = "payouts first", "your own money first"      # who pays from the first payout on: the plan since Dec 22 2026 (the user's choice), and the plan before it


def limit_rows(where, f):
    out = []
    for x in rows(where, f):
        if x["every"] in ("3", "5", "7") and not x["id"].startswith("c100"):
            out.append(dict(id=x["id"], edge=x["edge"], every_days=int(x["every"]), limit_usd=int(x["limit_usd"]) if x["limit_usd"] else "no limit",
                            **{k: int(x[k]) for k in ("year1_usd", "three_years_usd", "worst_tenth_usd", "best_tenth_usd", "own_usd", "own_90_usd", "own_most_usd")},
                            **{k: float(x[k]) for k in ("loses_pct", "never_paid_pct", "at_limit_pct")}))
    assert len(out) == 3 * 3 * 7
    return out


def scale_limit(nums):
    """pocket_cap_first.csv: what each buying pace makes when your own money has a hard limit; pocket_cap.csv is the same with your own money first"""
    out, before = limit_rows("results_r63", "pocket_cap_first.csv"), {r["id"]: r for r in limit_rows("results_r60", "pocket_cap.csv")}
    t = {r["id"]: r for r in out}
    for lim, w in ((500, "$500"), (1000, "$1,000"), (2000, "$2,000"), (3000, "$3,000"), (5000, "$5,000"), ("none", "No limit")):
        for e, head in (("full", "As in 2019-26"), ("c25", "A quarter gone"), ("c50", "Half gone")):
            c = " | ".join(f"{usd(t[f'{e}-{p}-{lim}']['three_years_usd'])} | {t[f'{e}-{p}-{lim}']['loses_pct']:.1f}%" for p in (3, 5, 7))
            need(f"| {w} | {c} |")
    b = before["full-3-none"]
    need(f"at most {usd(b['own_90_usd'])} in 9 of 10 histories, {usd(b['own_most_usd'])} in the worst")
    nums.append(dict(id="p_own_most", value=b["own_most_usd"], unit="usd", note="results_r60/pocket_cap.csv: every 3 trading days, no limit, your own money first: the most of it any of 2,000 histories used"))
    # payouts first is for a small limit; with a big one your own money first makes a little more
    for i, r in t.items():
        assert r["limit_usd"] not in (500, 1000, 1500, 2000, 3000) or r["loses_pct"] <= before[i]["loses_pct"], i
    a, b = t["full-3-5000"], before["full-3-5000"]
    more = rh(100 * (b["three_years_usd"] / a["three_years_usd"] - 1), 1)
    need(f"your own money first makes {more}% more ({usd(b['three_years_usd'])} against {usd(a['three_years_usd'])}) at about the same risk")
    assert abs(a["loses_pct"] - b["loses_pct"]) <= 0.5
    nums.append(dict(id="p_own_first_more", value=more, unit="pct", note="results_r60/pocket_cap.csv against results_r63/pocket_cap_first.csv: every 3 trading days, a limit of $5,000, the full edge, typical 3 years"))
    # the advice under the table: which pace is better than every 7 on both counts, or the middle way
    cell = lambda e, p, lim: (t[f"{e}-{p}-{lim}"]["three_years_usd"], t[f"{e}-{p}-{lim}"]["loses_pct"])      # noqa: E731
    for e in ("full", "c25"):
        assert cell(e, 3, 5000)[0] > cell(e, 5, 5000)[0] > cell(e, 7, 5000)[0], e
        assert cell(e, 3, 3000)[1] > cell(e, 5, 3000)[1] and cell(e, 5, 3000)[0] > cell(e, 7, 3000)[0], e
        for lim in (500, 1000, 1500, 2000):
            assert cell(e, 3, lim)[1] > cell(e, 5, lim)[1] > cell(e, 7, lim)[1], (e, lim)
    return out, before


EDGE4 = (("full", "the full edge", "As in 2019 to 2026", "As in 2019-26"), ("c25", "a quarter of the edge gone", "A quarter gone", "A quarter gone"),
         ("c50", "half of the edge gone", "Half gone", "Half gone"), ("c100", "no edge left", "None left", "None left"))


DAILY = ", with Topstep's daily limit from the 50K step on"


def scale_mine(nums):
    """round 63: $1,000 of your own money, one Lucid 25K every 7 trading days, payouts first from the first payout on; and the same with your own money first"""
    t = {(x["where"], x["edge"], x["call_ups"], x["every"], x["open_at_most"], x["pays"]): x for x in rows("results_r63", "thousand_near.csv")}
    out = []
    for i, e, words, readme in EDGE4:
        a, b = (t["histories of all sessions", e, "yes", "7", "5", w] for w in (PAY_NOW, PAY_BEFORE))
        out.append(dict(id=i, edge=words, three_years_usd=int(a["typical_usd"]), worst_tenth_usd=int(a["worst_tenth_usd"]), best_tenth_usd=int(a["best_tenth_usd"]),
                        never_paid_pct=float(a["never_paid_pct"]), loses_pct=float(a["loses_pct"]), own_first_loses_pct=float(b["loses_pct"])))
        r = out[-1]
        need(f"| {readme} | {usd(int(a['average_usd']))} | {usd(r['three_years_usd'])} | {usd(r['worst_tenth_usd'])} | {usd(r['best_tenth_usd'])} | {r['never_paid_pct']:.1f}% | "
             f"{r['loses_pct']:.1f}% | {r['own_first_loses_pct']:.1f}% |")
    # "less often in every test": the four settings of the test, the four of the later years, the four edges and the real starts
    d = {(x["edge"], x["call_ups"], x["every"], x["open_at_most"], x["pays"]): x for x in rows("results_r63", "thousand.csv") if x["part"] == "design"}
    four = [(e, c) for _, e, _, _ in EDGE4[:2] for c in ("no", "yes")]
    pairs = [(d[e, c, "7", "5", PAY_BEFORE], d[e, c, "7", "5", PAY_NOW]) for e, c in four]
    miss = [100 * (int(b["average_usd"]) / int(a["average_usd"]) - 1) for a, b in pairs]
    assert len([v for v in miss if v < 0]) == 1 and rows("results_r63", "thousand.csv")[0]["part"] == "design"
    pairs += [(x, t[k[:5] + (PAY_NOW,)]) for k, x in t.items() if k[3:] == ("7", "5", PAY_BEFORE)]
    assert len(pairs) == 4 + 4 + 4 + 1 and all(float(b["loses_pct"]) < float(a["loses_pct"]) for a, b in pairs)
    judged = text("results_r63", "thousand.txt")
    assert "better on the design histories in all four settings: 0 of 63" in judged and '"confirmed": false' in text("results_r63", "chosen.json")
    assert "payouts first (its saved table, the design histories): better in all four settings: 0 of 63" in text("results_r63", "first.txt")
    for e, c in four:                                                                # "faster loses more often, slower makes less", with payouts first too
        ref = d[e, c, "7", "5", PAY_NOW]
        assert all(float(d[e, c, p, "5", PAY_NOW]["loses_pct"]) > float(ref["loses_pct"]) for p in ("1", "2", "3", "5")), (e, c)
        assert all(int(d[e, c, p, "5", PAY_NOW]["average_usd"]) < int(ref["average_usd"]) for p in ("10", "14", "21")), (e, c)
    a, b = (t["histories of all sessions", EDGE4[0][1], "yes", "7", "5", w] for w in (PAY_NOW, PAY_BEFORE))
    m = {(x["plan"], x["edge"], x["month"]): x for x in rows("results_r63", "road_months.csv")}
    late = {(x["plan"], x["edge"]): x for x in rows("results_r63", "road_own.csv")}
    src = "results_r63/thousand_near.csv: the middle of 2,000 histories, every 7 trading days, $1,000 of your own money, the full edge"
    nums += [dict(id="m_ways", value=64, unit="count", note="PREREG_R63.md: 8 paces x 4 limits on open accounts x 2 orders of who pays"),
             dict(id="m_own", value=int(b["own_usd"]), unit="usd", note=f"{src}, your own money first until the business has $2,000"),
             dict(id="m_own_pay", value=int(a["own_usd"]), unit="usd", note=f"{src}, payouts first"),
             dict(id="m_miss", value=rh(-min(miss), 1), unit="pct", note="results_r63/thousand.csv: payouts first against your own money first, average money, 2019-22, no call-up, a quarter of the edge gone"),
             dict(id="m_daily", value=int(m[PAY_NOW + DAILY, "the full edge", "36"]["typical"]), unit="usd", note="results_r63/road_months.csv: the same plan with Topstep's daily loss limit from the 50K step on, month 36"),
             dict(id="m_under6", value=float(m[PAY_NOW, "the full edge", "6"]["under_water_pct"]), unit="pct", note="results_r63/road_months.csv: histories below what you put in after 6 months, the full edge"),
             dict(id="m_under12", value=float(m[PAY_NOW, "the full edge", "12"]["under_water_pct"]), unit="pct", note="results_r63/road_months.csv: the same after 12 months"),
             dict(id="m_again", value=float(late[PAY_NOW, "the full edge"]["again_pct"]), unit="pct", note="results_r63/road_own.csv: histories with a payout in which your own money was needed again after it, the full edge"),
             dict(id="m_again_usd", value=int(late[PAY_NOW, "the full edge"]["again_usd"]), unit="usd", note="results_r63/road_own.csv: what it then took, the middle of those histories")]
    assert int(late[PAY_NOW, "the full edge"]["all_usd"]) == int(a["own_usd"]) and int(late[PAY_BEFORE, "the full edge"]["all_usd"]) == int(b["own_usd"])
    assert int(m[PAY_NOW, "the full edge", "36"]["typical"]) == out[0]["three_years_usd"]
    need(f"it used {usd(int(a['own_usd']))} of your own money instead of {usd(int(b['own_usd']))}")
    need(f"in one of them its average was {rh(-min(miss), 1)}% lower")
    need(f"it needed more of it in {rh(late[PAY_NOW, 'the full edge']['again_pct'])}% of the histories, the old way in {rh(late[PAY_BEFORE, 'the full edge']['again_pct'])}%")
    need(f"With the edge of 2019-26 a typical 3 years make {usd(out[0]['three_years_usd'])}, and {out[0]['loses_pct']:.1f}% of the histories end with a loss (your own money first: "
         f"{out[0]['own_first_loses_pct']:.1f}%). With a quarter of the edge gone it is {usd(out[1]['three_years_usd'])} and {out[1]['loses_pct']:.1f}%, with half gone a lost "
         f"{usd(-out[2]['three_years_usd'])} and {out[2]['loses_pct']:.1f}%")
    need(f"after 6 months {rh(m[PAY_NOW, 'the full edge', '6']['under_water_pct'])}% of the full-edge histories are below what was put in, after 12 months "
         f"{rh(m[PAY_NOW, 'the full edge', '12']['under_water_pct'])}%")
    q = [m[PAY_NOW + x, "a quarter of the edge gone", "36"] for x in (DAILY, "")]
    assert int(q[0]["average"]) > int(q[1]["average"]) and int(q[0]["typical"]) < int(q[1]["typical"])
    need(f"With a quarter of the edge gone the average rises too ({usd(int(q[0]['average']))} against {usd(int(q[1]['average']))}), but the middle history falls "
         f"({usd(int(q[0]['typical']))} against {usd(int(q[1]['typical']))})")
    u = {r["id"]: r for r in rows("results_r63", "pocket_cap_first.csv")}
    lose, make = (lambda i: f"{float(u[i]['loses_pct']):.1f}%"), (lambda i: usd(int(u[i]["three_years_usd"])))                    # noqa: E731
    need(f"every 3 instead of every 7 ends with a loss in {lose('full-3-1000')} instead of {lose('full-7-1000')}, and the typical 3 years are {make('full-3-1000')}. "
         f"Every 14 ends with one in {lose('full-14-1000')}, but makes {make('full-14-1000')}")
    need(f"With $1,000 every 10 makes {make('full-10-1000')} ({lose('full-10-1000')} end with a loss) and every 14 {make('full-14-1000')} ({lose('full-14-1000')}); with a quarter of the edge gone "
         f"{make('c25-10-1000')} ({lose('c25-10-1000')}) and {make('c25-14-1000')} ({lose('c25-14-1000')})")
    z = [float(r["loses_pct"]) for i, r in u.items() if i.startswith("c100")]
    need(f"With no edge left the money is lost at every pace: {rh(min(z))}% to {rh(max(z))}% of the histories end with a loss")
    need(f"a typical 3 years make {usd(int(m[PAY_NOW + DAILY, 'the full edge', '36']['typical']))} instead of {usd(out[0]['three_years_usd'])}")
    buying_dates()
    return out


def buying_dates():
    """the dates on the page: every 7 trading days from Dec 22 2026 (closed: Dec 25, Jan 1, Good Friday; the other holidays are half days and count)"""
    closed, d, n, out = {date(2026, 12, 25), date(2027, 1, 1), date(2027, 3, 26)}, date(2026, 12, 22), 0, [date(2026, 12, 22)]
    while len(out) < 19:
        d += timedelta(1)
        if d.weekday() < 5 and d not in closed:
            n += 1
            if n % 7 == 0:
                out.append(d)
    w = [f"{x:%b} {x.day}" for x in out]
    page = open(os.path.join(PARTS, "scaling.html"), encoding="utf-8").read()
    assert f"Bought on {w[0]}, the next ones are due on {w[1]}, {w[2]}, {w[3]} and {w[4]}." in page and f"about June {out[-1].day} {out[-1].year}" in page and out[-1].month == 6, w
    need(f"Bought on {w[0]}, the next ones are due on {w[1]}, {w[2]}, {w[3]} and {w[4]} (half days count)")
    assert 19 * 50.30 <= 1000 < 20 * 50.30


FIRST = [("L25-T25-five", "Lucid 25K every 3 trading days, then Topstep's 25K (the plan's order)", "Lucid 25K every 3 sessions, Topstep 25K static at five open (the plan's order)"),
         ("L25-T50d-pay", "Lucid 25K every 3, Topstep 50K with the daily limit after the first payout", "Lucid 25K every 3, Topstep 50K with the daily limit after the first payout"),
         ("L50-T50d-pay", "Lucid 50K every 5", "Lucid 50K every 5"), ("T25-L25-pay", "Topstep 25K static every 5", "Topstep 25K static every 5"),
         ("T50n-L25-pay", "Topstep 50K without the daily limit every 6", "Topstep 50K without the daily limit every 6"),
         ("T50d-L25-pay", "Topstep 50K with the daily limit every 5", "Topstep 50K with the daily limit every 5"),
         ("T150n-L25-pay", "Topstep 150K without the daily limit every 14", "Topstep 150K without the daily limit every 14")]


def scale_first(nums):
    """round 62: order_info.csv at a limit of $3,000 on your own money"""
    t = {x["id"]: x for x in rows("results_r62", "order_info.csv")}
    out = []
    for i, words, readme in FIRST:
        a, q = t[f"{i}-full-3000"], t[f"{i}-c25-3000"]
        out.append(dict(id=i, buys=words, year1_usd=int(a["year1_usd"]), three_years_usd=int(a["three_years_usd"]), loses_pct=float(a["loses_pct"]),
                        quarter_three_years_usd=int(q["three_years_usd"]), quarter_loses_pct=float(q["loses_pct"])))
        r = out[-1]
        need(f"| {readme} | {usd(r['year1_usd'])} | {usd(r['three_years_usd'])} | {r['loses_pct']:.1f}% | {usd(r['quarter_three_years_usd'])} | {r['quarter_loses_pct']:.1f}% |")
    judged = text("results_r62", "order.txt")
    assert judged.rstrip().endswith("the order of the plan stays as it is") and '"passed": false' in text("results_r62", "chosen.json")
    j = {x["id"]: x for x in rows("results_r62", "order.csv") if x["call_ups"] == "yes" and x["part"] == "confirmation"}
    ref, best = float(j["L25-T25-five"]["loses_pct"]), float(j["L25-T50d-pay"]["loses_pct"])
    need(f"{best:.1f}% against {ref:.1f}%")
    nums += [dict(id="f_loses_conf", value=best, unit="pct", note="results_r62/order.csv: 2022-26 histories with call-ups, Topstep 50K after the first payout, share that ends with a loss"),
             dict(id="f_loses_conf_ref", value=ref, unit="pct", note="results_r62/order.csv: the same for the plan's order")]
    mine = {x["id"]: x for x in rows("results_r63", "first.csv") if (x["speed"], x["edge"]) == ("your", EDGE4[0][1])}      # the user's own plan: $1,000, payouts first
    small = {i: float(x["loses_pct"]) for i, x in mine.items()}
    other = [v for i, v in small.items() if not i.startswith("L25")]
    assert len(small) == 20 and set(i for i, _, _ in FIRST) <= set(small) and min(other) > max(v for i, v in small.items() if i.startswith("L25"))
    assert all(f"  {w} speed: 0 of 19 orders" in text("results_r63", "first.txt") for w in ("your", "round 62's"))
    same = only([x for x in rows("results_r63", "road_months.csv") if (x["plan"], x["edge"], x["month"]) == (PAY_NOW + DAILY, EDGE4[0][1], "36")], "month 36")
    assert mine["L25-T25-five"]["three_years_usd"] == same["typical"] and mine["L25-T25-five"]["average_usd"] == same["average"]        # the road map's plan with the daily limit
    need(f"ended with a loss in {min(other):.1f}% to {max(other):.1f}% of the histories, the Lucid 25K in {small['L25-T25-five']:.1f}%")
    note = "results_r63/first.csv: $1,000 of your own money, payouts first, spent about as fast as a Lucid 25K every 7 trading days, full edge, share of 2,000 histories that ends with a loss: "
    near, ref = mine["L25-T50d-pay"], mine["L25-T25-five"]
    z = {x["id"]: float(x["loses_pct"]) for x in rows("results_r63", "first.csv") if (x["speed"], x["edge"]) == ("your", EDGE4[1][1])}
    assert int(near["three_years_usd"]) == max(int(x["three_years_usd"]) for x in mine.values())
    need(f"makes {usd(int(near['three_years_usd']))} instead of {usd(int(ref['three_years_usd']))} in the typical history, but ends with a loss in {near['loses_pct']}% instead of {ref['loses_pct']}% "
         f"(a quarter of the edge gone: {z['L25-T50d-pay']:.1f}% instead of {z['L25-T25-five']:.1f}%)")
    note2 = "results_r63/first.csv: $1,000 of your own money, payouts first, full edge: "
    nums += [dict(id="f_near_usd", value=int(near["three_years_usd"]), unit="usd", note=note2 + "Topstep's 50K with the daily limit right after the first payout, typical 3 years"),
             dict(id="f_ref_usd", value=int(ref["three_years_usd"]), unit="usd", note=note2 + "the plan's order with Topstep's daily limit from the 50K step on, typical 3 years"),
             dict(id="f_near_loses", value=float(near["loses_pct"]), unit="pct", note=note2 + "Topstep's 50K with the daily limit right after the first payout, ends with a loss")]
    nums += [dict(id="f_loses_other_lo", value=min(other), unit="pct", note=note + "the best other first account"),
             dict(id="f_loses_other_hi", value=max(other), unit="pct", note=note + "the worst other first account"),
             dict(id="f_loses_l25", value=small["L25-T25-five"], unit="pct", note=note + "the Lucid 25K")]
    return out


START = [("nothing (every 3 sessions from the pocket)", "Nothing", "nothing, half the edge", "Nothing"),
         ("$1,000 in the business", "$1,000", None, "$1,000"), ("$3,000 in the business", "$3,000", None, "$3,000"),
         ("$5,000, both firms at 50K", "$5,000, both firms at 50K", None, "$5,000, both firms at 50K"),
         ("$10,000, both firms at 50K", "$10,000, both firms at 50K", None, "$10,000, both at 50K"),
         ("$20,000, both firms at 150K", "$20,000, both firms at 150K", None, "$20,000, both at 150K")]


def scale_start(inf):
    C = {d["name"]: d for d in inf["C. Own money at the start (the figures are net of it)"]}
    out = []
    for i, (name, words, half, readme) in enumerate(START):
        a, h = C[name], C[half or f"{name}, half the edge"]
        out.append(dict(id=f"s{i}", start=words, year1_usd=a["y1"], three_years_usd=a["y3"], worst_tenth_usd=a["p10"],
                        half_three_years_usd=h["y3"], half_worst_tenth_usd=h["p10"]))
        need(f"| {readme} | {usd(a['y1'])} | {usd(a['y3'])} | {usd(a['p10'])} | {usd(h['y3'])} | {usd(h['p10'])} |")
    assert len(C) == 12
    return out


def scale_stop(inf):
    D = inf["D. The stop rule: everything stops for good on the session the broken-meter reaches its line"]
    D = {d["name"]: d for d in D if ":" in d["name"] and not d["name"].startswith("the meter")}
    out = []
    for i, key, words, readme in (("full", "full edge", "The full edge", "Full"), ("quarter", "a quarter gone", "A quarter gone", "A quarter gone"),
                                  ("half", "half gone", "Half gone", "Half gone"), ("none", "all gone", "All gone", "All gone")):
        a = D[f"{key}: no stop"]
        b = only([d for n, d in D.items() if n.startswith(f"{key}: stopped")], key)
        m = re.search(r"\((\d+)%, session (\d+)\)", b["name"])
        out.append(dict(id=i, edge=words, never_usd=a["y3"], stopped_usd=b["y3"], trips_pct=int(m[1]), trips_session=int(m[2])))
        need(f"| {readme} | {usd(a['y3'])} | {usd(b['y3'])} | {m[1]}% |")
    return out


ROAD = [("payout", "the first payout", "The first payout: from here on payouts pay first", "A funded account has 5 days of $100 or more"),
        ("t25", "Topstep 25K joins", "Topstep 25K static ($75)", "5 Lucid accounts are open and the business can pay"),
        ("l50", "Lucid 50K", "Lucid 50K", "5 Topstep accounts are open, $3,000 spare"),
        ("t50", "Topstep 50K", "Topstep 50K", "5 Lucid accounts are open at 50K, $3,000 spare"),
        ("l150", "Lucid 150K", "Lucid 150K", "5 Topstep accounts are open at 50K, $5,400 spare"),
        ("t150", "Topstep 150K", "Topstep 150K, and the ORB leg on", "5 Lucid accounts are open at 150K, $5,400 spare")]


def scale_road():
    """round 63's road map: $1,000 of your own money, every 7 trading days, payouts first"""
    x = {(r["edge"], r["step"]): r for r in rows("results_r63", "road_steps.csv") if r["plan"] == PAY_NOW}
    names = {"full": EDGE4[0][1], "quarter": EDGE4[1][1], "half": EDGE4[2][1]}
    cell = lambda k, step: f"{rh(x[names[k], step]['reached_pct'])}%, month {x[names[k], step]['month']}"          # noqa: E731
    out = [dict(id="start", step="Lucid 25K ($50.30) every 7 trading days", starts_when="Now", full="–", quarter="–", half="–", full_month="")]
    for i, name, step, when in ROAD:
        c = {k: cell(k, name) for k in names}
        out.append(dict(id=i, step=step, starts_when=when, **c, full_month=rh(x[names["full"], name]["month"])))
        need(f"| {step} | {when[0].lower() + when[1:]} | {c['full']} | {c['quarter']} | {c['half']} |")
    out.append(dict(id="out", step="Money leaves the business every month", starts_when="It holds more than $20,000", full="–", quarter="–", half="–", full_month=""))
    sec = sections(text("results_r63", "road.txt"), first=0)
    made = {}
    for k, e in names.items():
        line = only([v for v in sec[f"{PAY_NOW}: {e}"] if "made a month" in v], k)
        made[k] = [int(num(v)) for v in re.findall(r"typically (\S+), on average", line)]
        assert len(made[k]) == 3
    for y in range(3):
        out.append(dict(id=f"made{y + 1}", step=f"Made a month in year {y + 1}, after tax", starts_when="The year's total, divided by 12", **{k: usd(made[k][y]) for k in names}, full_month=""))
    need("| *Made a month, after tax: year 1 / 2 / 3* | | " + " | ".join(" / ".join(usd(v) for v in made[k]) for k in names) + " |")
    return out


def scale_months(mine):
    """round 63: the money month by month with $1,000 of your own money, payouts first"""
    m = {(r["edge"], int(r["month"])): r for r in rows("results_r63", "road_months.csv") if r["plan"] == PAY_NOW}
    out = [dict(month=0, full_usd=0, full_low_usd=0, full_high_usd=0, quarter_usd=0, half_usd=0)]
    for k in range(1, 37):
        f, q, h = (m[e[1], k] for e in EDGE4[:3])
        out.append(dict(month=k, full_usd=int(f["typical"]), full_low_usd=int(f["worst_tenth"]), full_high_usd=int(f["best_tenth"]), quarter_usd=int(q["typical"]), half_usd=int(h["typical"])))
    t = {x["id"]: x for x in mine}
    assert (out[36]["full_usd"], out[36]["full_low_usd"], out[36]["full_high_usd"]) == tuple(t["full"][k] for k in ("three_years_usd", "worst_tenth_usd", "best_tenth_usd"))
    assert out[36]["quarter_usd"] == t["c25"]["three_years_usd"] and out[36]["half_usd"] == t["c50"]["three_years_usd"]
    return out


WAYS = [("cash", "kept as cash", "Keep it as cash", "Keep it as cash"),
        ("index", "in an index fund (7% a year)", "Index fund, 7% a year on average", "Index fund, 7% a year on average"),
        ("half", "half index fund, half own account at $20,000", "Half index fund, half own futures account", "**Half index fund, half own futures account**"),
        ("own20", "own account, 1 MNQ a leg per $20,000", "All in the own account, 1 MNQ a trade per $20,000", "All in the own account, 1 MNQ a leg per $20,000"),
        ("own10", "own account, 1 MNQ a leg per $10,000", "The same, 1 MNQ per $10,000", "The same per $10,000")]


def ten_before(nums):
    """round 60's ten years (every 3 trading days, a pocket that can always pay again): the README's table against the files"""
    sec = sections(text("results_r60", "ten_years.txt"), first=0)
    moves = json.loads(text("results_r60", "index_moves.json"))
    out, firms, cells = [], {}, {w[0]: [] for w in WAYS}
    for k, words, title in (("full", "The full edge", "the full edge of 2019-26"), ("quarter", "A quarter of the edge gone", "a quarter of it gone"),
                            ("half", "Half of the edge gone", "half of it gone"), ("none", "No edge left", "all of it gone")):
        ls = sec[f"the combined plan: {title}"]
        firms[k] = [int(num(x)) for x in only([x for x in ls if "alone, typical by year" in x], k).split(":")[1].split()]
        assert len(firms[k]) == 10
        for wid, name, way, _ in WAYS:
            m = only([x for x in moves if x["edge"] == title and x["way"] == name], (title, name))
            x = only([x for x in ls if x.startswith(name)], name)
            left, mid, fall = x[len(name):].split("|")
            f = [tuple(int(num(v)) for v in g) for g in re.findall(r"(-?[\d,]+) \((-?[\d,]+) - (-?[\d,]+)\)", left)]
            if wid in ("cash", "own20", "own10"):   # no index fund in it: the two files say the same
                million = int(re.findall(r"(\d+)%(?:, ([\d.]+) y)?", mid)[1][0])
                assert (m["three_usd"], m["five_usd"], m["ten_usd"], m["ten_worst_tenth_usd"], m["million_pct"], m["fall_pct"]) == \
                    (f[0][0], f[1][0], f[2][0], f[2][1], million, int(num(fall))), (title, name)
            out.append(dict(id=f"{k}-{wid}", edge=words, way=way, three_years_usd=m["three_usd"], five_years_usd=m["five_usd"], ten_years_usd=m["ten_usd"],
                            ten_worst_tenth_usd=m["ten_worst_tenth_usd"], million_pct=m["million_pct"], fall_pct=m["fall_pct"], fall_worst_tenth_pct=m["fall_worst_tenth_pct"]))
            b = "**" if wid == "half" else ""
            cells[wid].append(f"{b}{usd(m['ten_usd'])} ({usd(m['ten_worst_tenth_usd'])}){b}" if k != "none" else f"{b}{usd(m['ten_usd'])}{b}")
        assert out[-5]["ten_years_usd"] == firms[k][-1] and out[-5]["three_years_usd"] == firms[k][2]   # cash = the firms' accounts alone
    for wid, _, _, readme in WAYS:
        need(f"| {readme} | " + " | ".join(cells[wid]) + " |")
    t = {x["id"]: x for x in out}
    need(f"Half and half reaches $1 million in {t['full-half']['million_pct']}% of the full-edge histories and in "
         f"{t['quarter-half']['million_pct']}% with a quarter of the edge gone")
    need("the money outside the firms typically falls " + f"{t['full-half']['fall_pct']}% from its high at some point with half and half, {t['full-index']['fall_pct']}% in the index fund alone, "
         f"{t['full-own20']['fall_pct']}% at 1 MNQ per $20,000 and {t['full-own10']['fall_pct']}% at 1 MNQ per $10,000")
    note = "results_r60/index_moves.json: a Lucid 25K every 3 trading days and no limit on your own money, half index fund and half own account, share that reaches $1 million within ten years, "
    nums += [dict(id="t_always_full", value=t["full-half"]["million_pct"], unit="pct", note=note + "the full edge"),
             dict(id="t_always_quarter", value=t["quarter-half"]["million_pct"], unit="pct", note=note + "a quarter of it gone")]


def scale_ten(nums):
    """round 63: ten years with $1,000 of your own money, every 7 trading days, payouts first"""
    t = {(x["plan"], x["edge"], x["way"]): x for x in rows("results_r63", "ten.csv")}
    f = {(x["plan"], x["edge"], int(x["year"])): int(x["typical_usd"]) for x in rows("results_r63", "ten_firms.csv")}
    assert len(t) == 2 * 4 * 5 and len(f) == 2 * 4 * 10
    out, cells = [], {w[0]: [] for w in WAYS}
    for (_, words, _, _), k, title in zip(EDGE4, ("full", "quarter", "half", "none"), ("The full edge", "A quarter of the edge gone", "Half of the edge gone", "No edge left")):
        for wid, name, way, _ in WAYS:
            x = t[PAY_NOW, words, name]
            if k != "none" or wid == "half":
                out.append(dict(id=f"{k}-{wid}", edge=title, way=way, ten_years_usd=int(x["ten_usd"]), ten_worst_tenth_usd=int(x["ten_worst_tenth_usd"]),
                                ten_best_tenth_usd=int(x["ten_best_tenth_usd"]), million_pct=int(x["million_pct"]), loses_pct=float(x["loses_pct"]), fall_pct=int(x["fall_pct"])))
            else:                                                                                                    # left out of the page's table, so it has to say the same
                assert abs(int(x["ten_usd"]) - int(t[PAY_NOW, words, WAYS[2][1]]["ten_usd"])) < 25 and x["million_pct"] == "0" and float(x["loses_pct"]) >= 97, x
            b = "**" if wid == "half" else ""
            cells[wid].append(f"{b}{usd(int(x['ten_usd']))} ({x['million_pct']}%){b}")
        assert f[PAY_NOW, words, 10] == int(t[PAY_NOW, words, WAYS[0][1]]["ten_usd"])                                        # cash = the firms' accounts alone
    for wid, _, _, readme in WAYS:
        need(f"| {readme} | " + " | ".join(cells[wid]) + " |")
    g = {(p, k): t[p, words, WAYS[2][1]] for p in (PAY_NOW, PAY_BEFORE) for k, words in (("full", EDGE4[0][1]), ("quarter", EDGE4[1][1]))}
    need(f"in {g[PAY_NOW, 'full']['million_pct']}% of the full-edge histories and in {g[PAY_NOW, 'quarter']['million_pct']}% with a quarter of the edge gone")
    need(f"With your own money first it was {g[PAY_BEFORE, 'full']['million_pct']}% and {g[PAY_BEFORE, 'quarter']['million_pct']}%")
    for k in ("full", "quarter"):                                                                                    # "most of the others ran out of money"
        assert float(g[PAY_NOW, k]["loses_pct"]) > (100 - int(g[PAY_NOW, k]["million_pct"])) / 2
    late = (f[PAY_NOW, EDGE4[0][1], 10] - f[PAY_NOW, EDGE4[0][1], 3]) / 7
    assert 70000 <= late <= 80000, late                                                                              # "about $75,000 a year"
    note = "results_r63/ten.csv: $1,000 of your own money, every 7 trading days, your own money first until the business has $2,000, half index fund and half own account, " \
           "share that reaches $1 million within ten years, "
    nums += [dict(id="t_before_full", value=int(g[PAY_BEFORE, "full"]["million_pct"]), unit="pct", note=note + "the full edge"),
             dict(id="t_before_quarter", value=int(g[PAY_BEFORE, "quarter"]["million_pct"]), unit="pct", note=note + "a quarter of it gone")]
    assert all(abs(f[PAY_NOW, EDGE4[2][1], y] - f[PAY_NOW, EDGE4[3][1], y]) < 1000 for y in range(1, 11))                     # one line on the chart, which goes up to more than $600,000
    fr = [dict(year=y, **{f"{k}_usd": f[PAY_NOW, words, y] for (_, words, _, _), k in zip(EDGE4, ("full", "quarter", "half", "none"))}) for y in range(1, 11)]
    return out, fr


LIMIT_WORDS = {"published": "As tested, no limit", "5 a month": "5 Combines a month, as soon as possible", "5 a month, spread": "5 a month, spread out",
               "with the daily limit, 20 a month": "With the daily loss limit, 20 a month"}


def ts_limits():
    out = []
    for x in rows("results_r60", "ts_limits.csv"):
        base, _, call = x["rule"].partition(" + call-ups")
        calls = x["rule"].endswith(" + call-ups")
        out.append(dict(id=x["id"], size=f"Topstep {x['size']}", rule=LIMIT_WORDS[base] + (", with call-ups" if calls else ""),
                        net_per_year_usd=int(x["net_per_year_usd"]), worst_full_year_usd=int(x["worst_full_year_usd"]), deepest_drop_usd=int(x["deepest_drop_usd"]),
                        longest_gap_months=float(x["longest_gap_months"]), months_with_payout_pct=float(x["months_with_payout_pct"]),
                        combines_per_year=rh(x["combines_per_year"]), months_over_5_pct=float(x["months_over_5_pct"])))
    t = {x["id"]: x for x in out}
    assert len(out) == 24
    for j, w, b in ((0, "As published, no limit", ""), (1, "5 Combines a month, as soon as possible", ""), (2, "5 a month, spread out", ""),
                    (3, "**With the daily loss limit, 20 a month**", "**"), (7, "The same, with a call-up after every $40,000", "")):
        need(f"| {w} | " + " | ".join(f"{b}{usd(t[f'{s}-{j}']['net_per_year_usd'])} ({usd(t[f'{s}-{j}']['worst_full_year_usd'])}){b}" for s in (50, 100, 150)) + " |")
    need(f"in {rh(t['50-0']['months_over_5_pct'])}% of its months it bought more than the 5 now allowed")
    return out


# ---------------------------------------------------------------- round 59
FAMILY = {
    "YouTube strategies": ("YouTube strategies, by their written rules", "YouTube strategies, by their written rules"),
    "moving averages": ("Moving averages", "Moving averages"), "clock": ("Times of day", "Times of day"),
    "daily mean reversion": ("Daily mean reversion (RSI 2, triple RSI, down days)", "Daily mean reversion (RSI 2, triple RSI, down days)"),
    "first hour and gaps": ("First hour, opening range, gaps", "First hour, opening range, gaps"), "oscillators": ("Oscillators", "Oscillators"),
    "daily trend": ("Daily trend", "Daily trend"), "books": ("Books (Williams, Raschke, Crabel, Pruitt and others)", "Books (Williams, Raschke, Crabel, Pruitt and others)"),
    "candlesticks": ("Candlesticks", "Candlesticks"), "bands and channels": ("Bands and channels", "Bands and channels"),
    "trend followers": ("Trend followers (Supertrend, Turtle and others)", "Trend followers (Supertrend, Turtle and others)"),
    "pivots and levels": ("Pivots and levels", "Pivots and levels"), "swings and structure": ("Swings and market structure", "Swings and market structure"),
    "calendar": ("Calendar", "Calendar"), "ICT and sessions": ("ICT and sessions", "ICT and sessions"),
    "sentiment and volatility": ("VIX, dealer gamma, dark pools", "VIX, dealer gamma, dark pools"), "chart patterns": ("Chart patterns", "Chart patterns"),
    "trend strength": ("Trend strength", "Trend strength"), "volume": ("Volume", "Volume"),
    "papers": ("Academic papers", None), "recipes": ("Popular recipes (two or three indicators together)", None), "Market Profile": ("Market Profile", None),
    "machine learning, walk-forward": ("Machine learning, retrained as it went", None), "Ehlers": ("Ehlers' filters", None),
    "Quantified Strategies": ("Quantified Strategies (the website)", None), "events": ("Fed and jobs days", None), "other markets": ("Signals from other markets", None),
    "grids and martingales": ("Grids and martingales", None), "sister markets": ("Two related markets (SMT and others)", None),
    "machine learning": ("Lorentzian classification", None)}


def web_hunt(nums):
    fam = rows("results_r59", "families.csv")
    raw = list(csv.reader(open(os.path.join(RES, "results_r59", "strategies.csv"), encoding="utf-8")))
    assert raw[0][0] == "strategy" and raw[0][9] == "pooled t after costs 2011-22" and raw[0][7] == "pooled t of the excess 2011-22"
    st = raw[1:]
    assert len(st) == 683 and len({r[0] for r in st}) == 683
    F, small = [], [0, 0]
    for x in fam:
        mine = [r for r in st if x["family"] in ("all", r[1])]
        a = [float(r[9]) > 0 for r in mine]
        b = [float(r[10]) > 0 for r in mine]
        got = (len(mine), sum(int(r[2]) for r in mine), sum(a), sum(b), sum(p and q for p, q in zip(a, b)))
        keys = ("strategies", "versions", "made_money_2011_22", "made_money_2023_26", "made_money_both")
        assert got == tuple(int(x[k]) for k in keys), (x["family"], got)
        all_ = x["family"] == "all"
        F.append(dict(id=x["family"], kind="All of them" if all_ else FAMILY[x["family"]][0], **{k: int(x[k]) for k in keys},
                      beat_drift_2011_22=int(x["beat_drift_2011_22"]), beat_drift_2023_26=int(x["beat_drift_2023_26"])))
        if not all_:
            if FAMILY[x["family"]][1]:
                need(f"| {FAMILY[x['family']][1]} | {got[0]} | {got[4]} |")
            else:
                small[0] += got[0]
                small[1] += got[4]
    need(f"sister markets, grids | {small[0]} | {small[1]} |")
    assert len(F) == 31 and F[-1]["id"] == "all"
    al = F[-1]
    need(f"{al['made_money_both']} of {al['strategies']} strategies made money in both periods. Only {al['beat_drift_2011_22']} clearly beat simply holding")
    order = {f["id"]: i for i, f in enumerate(F)}
    S = []
    for r in sorted(st, key=lambda r: (order[r[1]], -float(r[9]), r[0])):
        both = float(r[9]) > 0 and float(r[10]) > 0
        S.append(dict(id=f"w{len(S) + 1}", family=FAMILY[r[1]][0], strategy=(r[0][0].upper() + r[0][1:]).replace("Rene Balke", "René Balke"), versions=int(r[2]),
                      made_2011_22_pct=rh(float(r[3]) * 100), made_2023_26_pct=rh(float(r[4]) * 100), t_2011_22=float(r[9]), t_2023_26=float(r[10]),
                      trade_2011_22_pct=float(r[14]), trade_2023_26_pct=float(r[15]), both="yes" if both else ""))
    assert sum(x["both"] == "yes" for x in S) == al["made_money_both"]
    des, tst = text("results_r59", "design.txt"), text("results_r59", "test.txt")
    m = re.search(r"([\d]+) tests \((\d+) versions", des)
    tests = int(m[1])
    assert int(m[2]) == al["versions"] and tests == 2 * al["versions"]
    d_pct = int(re.search(r"as published: (\d+)% made money after costs", des)[1])
    m = re.search(r"as published: (\d+)% made money after costs in the test years, (\d+)% in both periods", tst)
    t_pct, b_pct = int(m[1]), int(m[2])
    m = re.search(r"t >= 2: (\d+) tests \(random signs: (\d+) on average", des)
    t2, luck = int(m[1]), int(m[2])
    need(f"As published, {d_pct}% of the versions made money after costs in 2011-22, {t_pct}% in 2023-26, {b_pct}% in both")
    need(f"{t2} of {tests:,} tests reached t 2. Pure chance gives {luck:,}")
    sv = text("results_r59", "survivors.txt")
    fair, careful = re.search(r"NQ 0\.2 x3: as scored: .*?; fair fills: .*?\(t \+([\d.]+)\); cautious fills: .*?\(t \+([\d.]+)\)", sv).groups()
    others_ = re.findall(r"^(\w\w) (0\.\d) x\d: .*; cautious fills: .*? after costs ([+-][\d.]+) \(t ([+-][\d.]+)\)", sv, flags=re.M)
    assert len(others_) == 8 and [x[:2] for x in others_ if float(x[2]) > 0] == [("NQ", "0.2")]
    silver = re.search(r"silver 18:00-19:00, \d+ shared sessions: .*?; futures mean .*?t \+([\d.]+)", sv)[1]
    need(f"only the Nasdaq version with 0.2 ADR steps still makes money (t {careful}; with middling ones {fair})")
    need(f"On silver futures it is gone (t {silver})")
    note = "round 59 (results_r59/{}): {}"
    nums += [
        dict(id="w_tests", value=tests, unit="count", note=note.format("design.txt", "every version and its exact opposite")),
        dict(id="w_design_pct", value=d_pct, unit="pct", note=note.format("design.txt", "versions as published that made money after costs, 2011-22")),
        dict(id="w_test_pct", value=t_pct, unit="pct", note=note.format("test.txt", "the same, 2023-26")),
        dict(id="w_both_pct", value=b_pct, unit="pct", note=note.format("test.txt", "the same, in both periods")),
        dict(id="w_t2", value=t2, unit="count", note=note.format("design.txt", "tests with a t of 2 or more, 2011-22")),
        dict(id="w_t2_luck", value=luck, unit="count", note=note.format("design.txt", "the same with random signs, average")),
        dict(id="w_grid_careful", value=careful, unit="raw", note=note.format("survivors.txt", "the opposite of the grid with 0.2 ADR steps on the Nasdaq, t after costs with the most careful fills, 2023-26")),
        dict(id="w_grid_fair", value=fair, unit="raw", note=note.format("survivors.txt", "the same with middling fills")),
        dict(id="w_silver_t", value=silver, unit="raw", note=note.format("survivors.txt", "silver 18:00-19:00 on futures")),
    ]
    return F, S


MARKET = {"NQ": "Nasdaq", "ES": "S&P", "GC": "Gold", "SI": "Silver"}
RULE = {  # the test's rule names in plain words; the part in [] is the bar size and the exit
    "grid around the open: 0.1 ADR steps, 5 a side": "Opposite of a grid, small steps", "grid around the open: 0.2 ADR steps, 3 a side": "Opposite of a grid, wide steps",
    "long 18:00-19:00 every day": "Long 18:00 to 19:00 every day", "Kalman filter slope": "Kalman filter slope", "price crosses SMA 50": "Price crosses its 50 average",
    "VIX expected move x 0.5: fade the edge": "Opposite of fading half the VIX move", "Kaufman efficiency ratio 10 over 0.6": "Kaufman's efficiency ratio over 0.6",
    "gold time range 01:05-04:05 London, stop orders (Rene Balke)": "Gold's night range (René Balke)", "Twin Range Filter": "Twin Range Filter",
    "gold pattern: long Asia 18:00-03:00": "Long the Asian hours, 18:00 to 3:00", "inside bar breakout": "Inside bar breakout",
    "Choppiness 14 falls under 38.2": "Choppiness falls under 38.2", "Keltner 20/2 breakout": "Keltner breakout", "Donchian 20 breakout, 10 exit": "Donchian 20 breakout",
    "long 06:00-07:00 every day": "Opposite of long 6:00 to 7:00", "Volumatic VIDYA": "Volumatic VIDYA", "long overnight 18:00 to 09:30": "Long overnight, 18:00 to 9:30",
    "first hour by rejection: break of that side only": "First hour, only the side that was rejected", "previous full session swept, all hours, 2R": "Yesterday's range swept, 2R",
    "point and figure (3-box) turn": "Point and figure turn", "DeMark pivots: break of the second level": "DeMark pivots, second level"}
ROUTES = {"A": ("Single tests that beat the luck line", "The opposite of a grid (Nasdaq twice, gold twice) and silver from 18:00 to 19:00"),
          "P": ("One strategy over all its markets", "The opposite of a grid, twice"),
          "R": ("Picked on 2019 to 2022 only", "Nothing"),
          "C": ("The 20 best, one version of each", "Gold's night range, Kaufman's efficiency ratio, Choppiness, Keltner, point and figure, DeMark, the long overnight, a grid opposite, silver"),
          "B": ("299 rules at once as one portfolio", "The portfolio, with a t of 2.59"),
          "W": ("Every January the 20 best of the last 4 years", "The 20 picks, with a t of 2.41 in 2023 to 2026")}


def web_test():
    txt = text("results_r59", "test.txt")
    parts = re.split(r"^ROUTE ([ARPBCW]) ", txt.split("\nHow the past carries over")[0], flags=re.M)
    blocks = dict(zip(parts[1::2], parts[2::2]))
    assert list(blocks) == ["A", "R", "P", "B", "C", "W"]
    R, T = [], []
    pat = re.compile(r"^   t\s+(-?[\d.]+)  net\s+([+-][\d.]+) ADR a year \(([+-]) 2023-24, ([+-]) 2025-26\)  (PASS|fail)  (.+)$", re.M)
    for k in "APRCBW":
        b = blocks[k]
        words, what = ROUTES[k]
        if k == "W":
            assert "2023-26: 2.41 / 2.38; PASS" in b
            R.append(dict(id=k, route=words, tested=1, passed=1, what=what))
            continue
        tested, passed = int(re.search(r"(\d+) tested", b)[1]), int(re.search(r"PASSED: (\d+)", b)[1])
        got = pat.findall(b)
        assert len(got) == tested and sum(g[4] == "PASS" for g in got) == passed, k
        assert (what == "Nothing") == (passed == 0)
        R.append(dict(id=k, route=words, tested=tested, passed=passed, what=what))
        for t, net, y1, y2, verdict, name in got:
            name = re.sub(r"\s+\(design t [-\d.]+\)$", "", name)
            opp = "THE OPPOSITE" in name
            core = re.sub(r"\s*(\[[^\]]*\]|\(as described\))?\s*(-- THE OPPOSITE)?$", "", name)
            mk = core[:2] if core[:2] in MARKET and core[2] == " " else ""
            core = core[3:] if mk else core
            if core == "the portfolio":
                rule = "299 rules together"
            else:
                rule = RULE[core]
                assert opp == rule.startswith("Opposite"), name
            T.append(dict(id=f"{k}{len(T) + 1}", route=words, rule=rule, market=MARKET[mk] if mk else "All of its markets" if k == "P" else "Seven markets", t_test=float(t),
                          a_year=net.replace("-", MINUS), first_half="up" if y1 == "+" else "down", second_half="up" if y2 == "+" else "down", verdict="passed" if verdict == "PASS" else "failed"))
    r = {x["id"]: x for x in R}
    for k, w in (("A", "A: single tests above the luck line"), ("P", "P: one strategy over all markets"), ("R", "R: designed on 2019-22 only"), ("C", "C: the 20 best"),
                 ("B", "B: 299 rules as one portfolio"), ("W", "W: every January the 20 best of the last 4 years")):
        need(f"| {w} | {r[k]['tested']} | {r[k]['passed']} |")
    assert len(T) == 9 + 3 + 2 + 20 + 1
    return R, T


TUBE = [("gold time range", "Gold's night range breakout (René Balke)", "Gold time range breakout"),
        ("15-minute ORB, 2R", "15-minute opening range, 2R (Jdub Trades)", "15-minute ORB, 2R"),
        ("15-minute ORB, 1R", "15-minute opening range, 1R, VWAP rising (Bull Barbie)", "15-minute ORB, 1R, VWAP rising"),
        ("15-minute ORB on 15", "15-minute opening range, 1-hour average, 1.5R (The Moving Average)", "15-minute ORB, 1-hour EMA, 1.5R"),
        ("CCI back", "CCI pullback, 2R (Trader DNA)", "CCI pullback, 2R"),
        ("10/30 EMA", "10/30 EMA pullback, Heikin-Ashi, 2R (Trader DNA)", "10/30 EMA pullback, Heikin-Ashi"),
        ("9:30 gap", "9:30 gap scalp, 4R (Craig Percoco)", "9:30 gap scalp"),
        ("ICT Silver", "ICT Silver Bullet, 2R (JadeCap)", "ICT Silver Bullet")]


def web_youtube():
    ls = [x for x in text("results_r59", "tsb.txt").split("\n")[2:] if x.strip()]
    assert len(ls) == 8
    out = []

    def cell(s):
        m = re.match(r"\s*([+-][\d.]+)\s+t ([+-][\d.]+)\s+PF ([\d.]+)", s)
        return m[1], m[2], m[3]
    for i, (key, words, readme) in enumerate(TUBE):
        x = only([x for x in ls if x.startswith(key)], key)
        _, a, b = x.split("|")
        a, b = cell(a), cell(b)
        m = lambda s: "0.0" if s == "+0.0" else s.replace("-", MINUS)  # noqa: E731
        out.append(dict(id=f"y{i + 1}", strategy=words, before=m(a[0]), before_t=float(a[1]), before_pf=float(a[2]), during=m(b[0]), during_t=float(b[1]), during_pf=float(b[2])))
        tt = lambda s: s.lstrip("+").replace("-", MINUS)  # noqa: E731
        need(f"| {readme} | {m(a[0])} (t {tt(a[1])}) | {m(b[0])} (t {tt(b[1])}) |")
    return out


# ---------------------------------------------------------------- round 61
GOLD = [("S0", "As now", "**As now**"), ("S2", "Every other account trades gold", "Every other account trades gold"), ("S3", "Gold inside every account", "Gold inside every account"),
        ("S1", "Gold everywhere", "Gold everywhere"), ("S4", "The best mix for each account", "The best style of each account")]


def gold(nums):
    def table(txt, start):
        ls = txt.split("\n")
        i = only([i for i, x in enumerate(ls) if x.startswith(start)], start)
        d = {}
        for x in ls[i:i + 5]:
            f = x[2:].partition("|")[0].split()
            f = f[-8:]
            d[x[:2]] = dict(y3=int(num(f[2])), p10=int(num(f[3])), broke=num(f[5]))
        return d
    plan, shuf = text("results_r61", "plan.txt"), text("results_r61", "shuffled.txt")
    a = table(plan.split("For information")[0], "S0 the plan as now")
    b = table(shuf.split("the ladder, half of gold's edge")[0], "S0 the plan as now")
    out = []
    for i, words, readme in GOLD:
        out.append(dict(id=i, plan=words, real_usd=a[i]["y3"], real_broke_pct=a[i]["broke"], shuffled_usd=b[i]["y3"], shuffled_worst_usd=b[i]["p10"], shuffled_broke_pct=b[i]["broke"]))
        w = (lambda s: f"**{s}**") if i == "S0" else (lambda s: s)
        need(f"| {readme} | {w(usd(a[i]['y3']))} | {w('%.1f%%' % a[i]['broke'])} | {w(usd(b[i]['y3']))} | {w(usd(b[i]['p10']))} | {w('%.1f%%' % b[i]['broke'])} |")
    rules = text("results_r61", "rules.txt")
    er = re.findall(r"^Kaufman efficiency ratio 10 ov .*?\| (\d+) of (\d+), median\s+([+-][\d,]+) ", rules, flags=re.M)
    assert [int(e[1]) for e in er] == [205, 1000]
    real, resh = int(num(er[0][2])), int(num(er[1][2]))
    need(f"it adds {usd(real)} in the middle on the 205 real starts and {usd(resh)} on 1,000 reshuffled histories")
    ch = re.findall(r"^Choppiness 14 falls under .*? ([\d.]+)%\s+[\d.]+\s+[\d.]+ \| (\d+) of (\d+), median\s+([+-][\d,]+) \(.*?\) (PASS|fail)$", rules, flags=re.M)
    assert [(int(c[2]), c[4]) for c in ch] == [(205, "fail"), (1000, "PASS")]
    ch_real, ch_resh = int(num(ch[0][3])), int(num(ch[1][3]))
    need(f"{usd(ch_real)} in the middle and more in {ch[0][1]} of 205 real starts, {usd(ch_resh)} and {ch[1][1]} of 1,000 on the reshuffled histories")
    need(f"goes broke in {ch[0][0]}% of the real starts instead of {a['S0']['broke']}%")
    yrs = re.findall(r"^(20\d\d)\s+([+-][\d.]+)% of price", text("results_r59", "survivors.txt"), flags=re.M)
    up = sum(float(v) > 0 for _, v in yrs)
    assert len(yrs) == 16 and yrs[0][0] == "2011" and yrs[-1][0] == "2026"
    need(f"It made money in {up} of 16 years on spot gold")
    note = "round 61 (results_r61/{}): {}"
    nums += [
        dict(id="g_years_up", value=up, unit="count", note="round 59 (results_r59/survivors.txt): years 2011-2026 in which gold's night range made money after costs, of 16"),
        dict(id="g_er_real", value=real, unit="usd", note=note.format("rules.txt", "the efficiency ratio as a fourth funded trade: median difference over 3 years, 205 real starts")),
        dict(id="g_er_resampled", value=resh, unit="usd", note=note.format("rules.txt", "the same on 1,000 reshuffled histories")),
        dict(id="g_ch_real", value=ch_real, unit="usd", note=note.format("rules.txt", "Choppiness as a fourth funded trade: median difference over 3 years, 205 real starts")),
        dict(id="g_ch_resampled", value=ch_resh, unit="usd", note=note.format("rules.txt", "the same on 1,000 reshuffled histories")),
        dict(id="g_ch_broke", value=float(ch[0][0]), unit="pct", note=note.format("rules.txt", "the same, share of the 205 real starts that goes broke")),
        dict(id="g_now_broke", value=a["S0"]["broke"], unit="pct", note=note.format("plan.txt", "today's plan, share of the 205 real starts that goes broke")),
        dict(id="p_shuffled_y3", value=b["S0"]["y3"], unit="usd", note=note.format("shuffled.txt", "today's plan on 2,000 reshuffled histories, typical 3 years, no call-ups")),
        dict(id="p_shuffled_p10", value=b["S0"]["p10"], unit="usd", note=note.format("shuffled.txt", "the same, worst tenth")),
        dict(id="p_shuffled_broke", value=b["S0"]["broke"], unit="pct", note=note.format("shuffled.txt", "the same, share that goes broke")),
    ]
    return out


# ---------------------------------------------------------------- today
WEEK = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def today(nums):
    import datetime as dt
    t = text("results_audit", "today.txt")
    adr = float(re.search(r"last 14 full sessions is ([\d.]+) points", t)[1])
    assert "after the session of 2026-12-21" in t
    n = max(1, int(350 / adr + 0.5))
    assert n == 1
    legs = {"on": 0.5, "dr": 0.35, "ib": 0.25}
    pts = {k: rh(v * adr) for k, v in legs.items()}
    risk_ = {k: rh(v * adr * 2 * n) for k, v in legs.items()}
    first5, add, trail, tgt = rh(0.05 * adr), rh(0.15 * adr), rh(0.25 * adr), rh(0.5 * adr)
    assert f"risk a trade: overnight ${risk_['on']}, drive ${risk_['dr']}, first hour (IB) ${risk_['ib']}" in t
    assert (f"in points: overnight stop {pts['on']}; drive stop {pts['dr']}, second contract at +{add}, trail {trail}; IB stop {pts['ib']}, target {tgt}; "
            f"the drive needs a first 5 minutes of {first5}") in t
    need(f"stop {pts['on']} points = ${risk_['on']}")
    need(f"stop {pts['dr']} points = ${risk_['dr']}, add at +{add}, trail {trail}")
    need(f"stop {pts['ib']} points = ${risk_['ib']}, target {tgt}")
    big = {k: int(re.search(rf"{re.escape(k)} (\d+)", t.split("largest range")[1])[1]) for k in ("drive + IB", "overnight + IB", "overnight + drive", "all three")}
    assert big["drive + IB"] == 500
    need("Drive + first hour fit once the range is 500 points or less, overnight + first hour at 400, overnight + drive at 352, all three at 272")
    en, es, et = ACC.eval_bracket(adr, 1000.0, 0.0, 0.0, 0.4, 1.0, comm_aware=True, comm=1.0, size=25)
    sig = re.findall(r"^  (2026-12-\d\d): score ([+-][\d.]+) -> (BUY|SELL|none)(?:; range \d+, risk \$(\d+) -> (fits|does not fit) a fresh funded 25K; "
                     r"made ([+-][\d,.]+) at 1 MNQ \((?:stopped|out at 09:30)(?:, Yahoo)?\))?$", t, flags=re.M)
    assert len(sig) == 7
    S = []
    for day, score, side, rk, fit, won in sig:
        d = dt.date.fromisoformat(day)
        assert (abs(float(score)) >= 0.7187) == (side != "none")
        e = d + dt.timedelta(days=2) if d.weekday() == 4 else d
        S.append(dict(id=day, evening=f"{WEEK[e.weekday()]} {e:%b} {e.day}", score=score.replace("-", MINUS), signal=side, risk_usd=rk, made_usd=rh(num(won)) if won else "",
                      funded={"fits": "fits, trade it", "does not fit": "too big for $600", "": "no trade"}[fit]))
    f = text("results_audit", "funded_day.txt")
    all_day = float(re.search(r"^  all: [\d,]+ account-days; ([\d.]+) trades a day", f, flags=re.M)[1])
    now_day = float(re.search(r"^  ADR 500-600 \(one trade a day fits\): [\d,]+ account-days; ([\d.]+) trades a day", f, flags=re.M)[1])
    m = re.search(r"^the rule: ([\d,]+) finished accounts; no payout ([\d.]+)%, at least one ([\d.]+)%, all four ([\d.]+)%; [\d.]+ payouts, \$(\d+) an account before the split \(\$(\d+) your 90%\); median life (\d+) sessions", f, flags=re.M)
    never, once, four, net, life = float(m[2]), float(m[3]), float(m[4]), int(m[6]), int(m[7])
    need(f"It is ${m[5]}, of which ${net} is yours. {rh(once)}% of funded 25Ks pay at least once, {rh(never)}% never do, {rh(four)}% pay all four times")
    need(f"a funded 25K took {all_day} trades a day, and {now_day} with a range of 500-600 points")
    mm = rows("results_monitor", "meter.csv")
    new = [r for r in mm if r["session"] > "2026-11-20"]
    last = new[-1]
    tot = sum(float(r["book_adr_units"]) for r in new)
    d17 = float(only([r for r in new if r["session"] == "2026-12-17"], "Dec 17")["book_adr_units"])
    assert last["session"] == "2026-12-21"
    mt = text("results_monitor", "monitor.txt")
    assert f"since 2026-11-23: {len(new)} sessions, {tot:+.2f} ADR units" in mt and f"meter now {float(last['meter']):.3f} against the stop line {float(last['stop_line']):.3f}" in mt
    need(f"made {tot:+.2f} ADR units in {len(new)} sessions")
    a = "results_audit/today.txt, after the session of Dec 21 2026: "
    fd = "results_audit/funded_day.txt: "
    mo = "results_monitor/meter.csv: "
    nums += [
        dict(id="t_adr_exact", value=adr, unit="count", note=a + "average range of the last 14 full sessions, points (the calculator's default)"),
        dict(id="t_adr_r", value=rh(adr), unit="count", note=a + "the same, rounded"),
        dict(id="t_adr_usd", value=rh(adr * 2), unit="usd", note=a + "one average daily range at 1 MNQ"),
        dict(id="t_on_pts", value=pts["on"], unit="count", note=a + "overnight stop, points"),
        dict(id="t_on_usd", value=risk_["on"], unit="usd", note=a + "overnight risk at 1 MNQ"),
        dict(id="t_first5", value=first5, unit="count", note=a + "points the first 5 minutes must move for a drive"),
        dict(id="t_dr_pts", value=pts["dr"], unit="count", note=a + "drive stop, points"),
        dict(id="t_dr_usd", value=risk_["dr"], unit="usd", note=a + "drive risk at 1 MNQ"),
        dict(id="t_add", value=add, unit="count", note=a + "points in profit at which the second contract is added"),
        dict(id="t_trail", value=trail, unit="count", note=a + "trailing stop, points"),
        dict(id="t_ib_pts", value=pts["ib"], unit="count", note=a + "first-hour stop, points"),
        dict(id="t_ib_usd", value=risk_["ib"], unit="usd", note=a + "first-hour risk at 1 MNQ"),
        dict(id="t_ib_tgt", value=tgt, unit="count", note=a + "first-hour target, points"),
        dict(id="t_ev_n", value=en, unit="count", note="account.eval_bracket at that range: contracts of a fresh Lucid 25K evaluation (40% rule)"),
        dict(id="t_ev_stop", value=es, unit="count", note="account.eval_bracket: its stop, points"),
        dict(id="t_ev_tgt", value=et, unit="count", note="account.eval_bracket: its target, points"),
        dict(id="f_trades_now", value=now_day, unit="ratio", note=fd + "trades a day of a funded Lucid 25K at a daily range of 500-600 points"),
        dict(id="f_trades_all", value=all_day, unit="ratio", note=fd + "the same over the whole backtest"),
        dict(id="f_paid", value=once, unit="pct", note=fd + "funded Lucid 25Ks with at least one payout"),
        dict(id="f_never", value=never, unit="pct", note=fd + "without any"),
        dict(id="f_four", value=four, unit="pct", note=fd + "with all four"),
        dict(id="f_net", value=net, unit="usd", note=fd + "your 90% of the average funded account's payouts"),
        dict(id="f_life", value=life, unit="count", note=fd + "median life, sessions"),
        dict(id="m_now", value=f"{float(last['meter']):.3f}", unit="raw", note=mo + "the broken-meter after Dec 21 2026"),
        dict(id="m_line", value=f"{float(last['stop_line']):.3f}", unit="raw", note=mo + "its stop line"),
        dict(id="m_sum", value=f"{tot:+.2f}", unit="raw", note=mo + "the book's result since Nov 23, average daily ranges"),
        dict(id="m_n", value=len(new), unit="count", note=mo + "sessions since Nov 23"),
        dict(id="m_dec17", value=f"{d17:+.2f}", unit="raw", note=mo + "Dec 17 alone"),
    ]
    return S


def others(nums):
    ev = {x["id"]: x for x in rows("results_site_v40", "eval_sizes.csv")}
    a, b = ev["Lucid 25K|A"], ev["Lucid 25K|B"]
    assert (a["period"], b["period"]) == ("Dec 2019 to Nov 2022", "Dec 2022 to Nov 2026")
    nums += [dict(id=i, value=float(x["passed_pct"]), unit="pct", note=f"results_site_v40/eval_sizes.csv: of {x['evaluations']} Lucid 25K evaluations started {x['period']}, the share that passed")
             for i, x in (("e_pass_now", b), ("e_pass_before", a))]
    m = re.search(r"overnight: .*traded original (\d+), rebuilt (\d+), both (\d+)", text("results_audit", "data.txt"))
    assert m[2] == m[3]
    c = re.search(r"all three: .*daily correlation ([\d.]+)", text("results_audit", "data.txt"))[1]
    need(f"{m[3]} of {m[1]} overnight trades are the same as in your original files")
    h = re.search(r"CFD 2011-16 (\+[\d.]+), NQ 2017-19 (\+[\d.]+), MNQ to Nov 13 2026 (\+[\d.]+)", text("results_r47", "health.txt"))
    need(f"The book's Sharpe was {h[3]} since 2019, but {h[1]} in 2011-16 and {h[2]} in 2017-19")
    hist = int(re.search(r"([\d,]+) histories of 36 months from all sessions", text("results_r60", "risk.txt"))[1].replace(",", ""))
    nums += [
        dict(id="c_same_on", value=int(m[3]), unit="count", note="results_audit/data.txt: overnight trades of the original files that the rebuilt data has too"),
        dict(id="c_all_on", value=int(m[1]), unit="count", note="results_audit/data.txt: overnight trades of the original files, Dec 2019 - Dec 10 2026"),
        dict(id="c_corr", value=f"{float(c):.3f}", unit="raw", note="results_audit/data.txt: correlation of the three trades' daily results, original against rebuilt"),
        dict(id="s_histories", value=hist, unit="count", note="results_r60/risk.txt: histories a plan"),
        dict(id="s_sharpe_now", value=h[3], unit="raw", note="results_r47/health.txt: Sharpe of the three trades, Dec 2019 - Nov 2026"),
        dict(id="s_sharpe_11", value=h[1], unit="raw", note="results_r47/health.txt: the same rules on the Nasdaq CFD, 2011-16"),
        dict(id="s_sharpe_17", value=h[2], unit="raw", note="results_r47/health.txt: the same rules on NQ futures, 2017-19"),
    ]


# ---------------------------------------------------------------- hand-written tables; every number in them stands in the README
DO, OFF, RULES_ = "Do this differently", "Numbers that were off", "Rules that changed this month"
CORRECTIONS = [
    (DO, "Put a buy and a sell stop at the first hour's edges every funded day", "Both sides only when there was no drive. After a drive, only the drive's side, and only if it still fits the day's $600"),
    (DO, "The funded account takes the drive on every drive day, and the first hour too", "At today's range (536 points) only one trade a day fits a Lucid 25K: the overnight trade if there is a signal, else the drive, else the first hour"),
    (DO, "The overnight trade is over the $600 budget on most nights", "True until Dec 13, when the range was 629 to 770 points. On the day I said it the risk was $553. Your funded chart should show BUY on Dec 14, 15 and 16 and SELL on Dec 21"),
    (DO, "Leave the drive's second contract in as a stop order", "Fine, but cancel it if the first contract is stopped out. Once it fills, the stop covers both, and the trailing stop counts from the first entry"),
    (OFF, "A funded account brings $830", "$775 on average, and $698 of it is yours. 44% pay at least once, 56% never, 11% all four times"),
    (OFF, "The plan's worst tenth makes about $124,000 in 3 years", "Far too rosy: the 205 start dates overlap. On 2,000 reshuffled histories the worst tenth makes $23,248 and a typical one $186,987"),
    (OFF, "The broken-meter has been drifting down", "I hadn't run it. It stood at 0.505 on Dec 16, fell to 0 on Dec 17 and is at 0.007 of 2.203 now"),
    (OFF, "The plan falls from $271,508 to $66,998 without the pyramid", "$283,950 to $81,435 on the corrected data. Same answer: the pyramid stays"),
    (OFF, "Dec 17's drive is most of the way to a payout", "The money is the easy part. A payout needs 5 separate days of $100 or more"),
    (OFF, "With $1,000 you can lose, a typical 3 years make $114,855 and 23.9% of the histories end with a loss (the Scaling page, earlier on Dec 22)", "$119,977 and 21.8%. The simulated business had stopped buying once your own money was used up, even with a payout in hand. The advice is the same"),
    (OFF, "The 3-year figures on the first Scaling page (the morning of Dec 22)", "They stopped 7 trading days before the 36 months were over, so they were mostly 1 to 3% too low, at most 8%. Rerun in full, every answer is the same"),
    (OFF, "A few small ones", "Funded accounts that never pay live 9 sessions (I said 10). Of the accounts that end by losses, 63% do so before any payout (62%). After 3 wins in a row the 4th wins 57% of the time (58%)"),
    (RULES_, "Five Topstep 50K accounts make $69,077 a year (this website's old front page)", "It can't be bought like that any more: only 5 Combines a month without the daily loss limit, 20 with it"),
    (RULES_, "Topstep's call-up to a live account can't be declined", "Since Dec 17 you choose between a live account, a final payout to a brokerage and a final payout in cash. All funded accounts there still close at once"),
]

ROUNDS = [
    ("63", "Dec 22", "64 ways to use $1,000 of your own money", "None beats one Lucid 25K evaluation every 7 trading days. Letting payouts pay first just missed the rule but loses less often. You chose it, so it is the plan now"),
    ("62", "Dec 22", "What your own money should buy first, and which firm comes second: 20 orders", "None passes. The Lucid 25K stays first and the plan's order stays"),
    ("61", "Dec 22", "Gold's night range breakout and six Nasdaq rules, inside your accounts", "All four gold plans make less, and none of the six rules is worth adding"),
    ("60", "Dec 22", "Sixteen ways to scale the money", "A Lucid evaluation every 3 trading days passes everything, but only with about $5,000 you can lose. Topstep's daily limit is strong on top of it"),
    ("59", "Dec 22", "683 strategies from all over the web, 49,460 tests", "Almost nothing works after costs. The best find is gold's night range"),
    ("58", "Dec 17", "The funded drive as a simple bracket instead of the pyramid", "Much worse: $81,435 instead of $283,950 in 3 years. The pyramid stays"),
    ("57", "Dec 14", "No drive while the S&P is 5% or more below its high", "Fails on the years it hadn't seen"),
    ("56", "Dec 14", "Sorting the trades by signal strength", "Skipping weak signals and sizing by strength both lose money in the plan"),
    ("55", "Dec 14", "126 rules driven by options, positioning, rates, Bitcoin and flows", "Nothing"),
    ("54", "Dec 14", "A factory of 600 mechanisms on 6 markets, 3,600 tests", "Nothing: fewer good results than luck would give"),
    ("53", "Dec 14", "Eight strategy families never coded before, 305 settings", "Nothing"),
    ("52", "Dec 14", "A second book from entirely other strategies, 2,540 settings", "Fails: what it added lost money after 2019"),
    ("51", "Dec 14", "The noise area as a book of its own", "A real edge on the Nasdaq, but it doesn't carry to other markets. Too weak alone"),
    ("50", "Dec 14", "More trades for the noise area's quiet days", "Fails on the older years. The noise area itself (N1) stays in the forward test"),
    ("49", "Dec 14", "Shorter dry stretches, and flipping to the opposite in one", "Both cost money"),
    ("48", "Dec 13", "Exits built from how winners and losers move", "No version qualifies"),
    ("47", "Dec 13", "Is the strategy broken?", "No sign of it. A hot stretch says nothing about the next one"),
    ("45-46", "Dec 12", "Sizing each funded day by the account's state", "Far worse: $13k to $46k instead of $238,845 in 3 years"),
    ("44", "Dec 12", "Seven published strategies, run as their papers state them", "All below a Sharpe of 0.8. Your three trades together make +1.86 in the same years"),
    ("42-43", "Dec 12", "Changes to the funded accounts, and a hunt on 11 markets", "Nothing beats the plan as it is"),
    ("40-41", "Dec 12", "About 7,400 settings on 11 markets, bars of 1 to 60 minutes", "Nothing beats luck and holds"),
    ("24-39", "Dec 11-12", "\"Keep going until something works\": the ORB in evaluations, LucidPro, the add-on, other entries, volume and more", "Two ideas pass the evaluation race, and both make less in the plan. The noise area on quiet days (N1) stays a lead"),
    ("23", "Dec 11", "15 other strategies in the evaluation", "None beats the evaluation trade you have"),
    ("22", "Dec 11", "An evaluation played like a race, from the gambling literature", "Fails on the later years"),
    ("21", "Dec 11", "54 settings of the evaluation", "Whatever passes more often is slower, and the plan needs speed"),
    ("20", "Dec 9", "No day trades on Fed days", "Fails"),
    ("19", "Dec 9", "A grid of 10,707 settings", "Nothing beats or joins the book"),
    ("18", "Dec 8-9", "About 250 mechanisms under a strict guard against luck", "One survivor, A09: only for paper trading"),
    ("17", "Dec 8", "Three new parts, and two evaluation trades a day", "Nothing from the new parts"),
    ("16", "Dec 8", "Extra trades for evaluations and funded accounts", "One pass at Topstep 150K, a coin flip in the plan"),
    ("15", "Dec 8", "Topstep's and Lucid's daily limits, longs only, waiting for weak days", "Topstep's limit yes at 150K (since Dec 16 at 50K too), the rest no"),
    ("14", "Dec 7", "Everything against everything, 2,553 pairs", "One weak finding, nothing to act on"),
    ("13", "Dec 7", "Every trade against what was known before it", "Nothing that says whether a trade wins"),
    ("12", "Dec 7", "Stops from how far winners went against you", "Less money everywhere"),
    ("11", "Dec 6", "A volatility envelope from the VXN", "Describes the day well, improves no trade"),
    ("10", "Dec 3", "The stop to break-even", "Less money. The pyramid keeps its own"),
    ("9", "Nov 28", "Another assistant's blind rebuild of the book", "The overnight trade stays"),
    ("8", "Nov 28", "Charging the overnight trade only its actual loss", "Not adopted"),
    ("7", "Nov 27", "1,556 settings of 13 published strategy families", "The 5-minute ORB leg: adopted for Topstep 50K and 150K"),
    ("6", "Nov 18", "No overnight trade, or the first hour in its place", "Didn't pass"),
    ("3-5", "Nov 17-18", "18 changes to sizes, exits and accounts", "None passed"),
    ("2", "Nov 17", "Payouts and account sizes", "Payouts as big as the firm allows: adopted"),
    ("1", "Nov 17", "The first review of the indicator", "Contracts sized by the daily range, and no opposite trades after a drive: both adopted"),
]


def numbers_known(s):
    """Every number in a hand-written sentence stands in the README (dates and plain small counts aside)."""
    for x in re.findall(r"[$+\u2212]?\d[\d,]*(?:\.\d+)?[k%]?", s):
        x = x.rstrip(",")
        if re.fullmatch(r"\d{1,2}", x):
            continue
        assert re.search(rf"(?<![\d,.]){re.escape(x)}(?!\d)", README), f"{x!r} of {s!r} is not in the README"


def hand_written():
    C = [dict(id=f"c{i + 1}", kind=k, said=a, right=b) for i, (k, a, b) in enumerate(CORRECTIONS)]
    R = [dict(id=f"r{a}", round=a, date=b, what=c, result=d) for a, b, c, d in ROUNDS]
    for x in C:
        numbers_known(x["said"] + " " + x["right"])
    for x in R:
        numbers_known(x["what"] + " " + x["result"])
    seen = []
    for x in R:
        a = [int(v) for v in x["round"].split("-")]
        seen += list(range(a[0], a[-1] + 1))
    assert sorted(seen) == list(range(1, 64)), "every round once"
    return C, R


def topstep_rules():
    r = rows("results_site_v39", "topstep_rules.csv")
    x = only([x for x in r if x["id"] == "max_xfa"], "max_xfa")
    assert x["note"] == "Combines: no limit"
    x["note"] = "Combines at once: no limit. Since Dec 16 2026 a month: 20 with the daily loss limit, 5 without"
    need("Since Dec 16 only 5 Combines a month can be bought without the daily loss limit, 20 with it")
    return r


# ---------------------------------------------------------------- the tables of the new parts
L, N, K, V = "onr-left", "onr-left onr-name", "onr-left onr-kind", "onr-left onr-verdict"
TABLES = {  # name: (dataset, heading id, columns (field, format, words, class), options)
    "corrections": ("corrections", "research-check-h", [("said", "text", "What I said", N), ("right", "text", "What is right", V)], dict(group="kind")),
    "today_signals": ("today_signals", "today-signals-h", [("evening", "text", "Evening", L), ("score", "text", "Score", ""), ("signal", "text", "Signal", L), ("risk_usd", "usd", "Risk, 1 MNQ", ""),
                      ("made_usd", "usd", "It made", ""), ("funded", "text", "Your funded 25K", L)], {}),
    "scale_mine": ("scale_mine", "scale-mine-h", [("edge", "text", "The edge", N), ("three_years_usd", "usd", "3 years, typically", ""), ("worst_tenth_usd", "usd", "1 in 10 below", ""),
                   ("best_tenth_usd", "usd", "1 in 10 above", ""), ("never_paid_pct", "pct", "Never gets a payout", ""), ("loses_pct", "pct", "Ends with a loss", ""),
                   ("own_first_loses_pct", "pct", "Ends with a loss, the old way", "")], dict(strong="full")),
    "scale_pace": ("scale_pace", "scale-pace-h", [("pace", "text", "Trading days between purchases", N), ("dearest_month_usd", "usd", "Your pocket, dearest month", ""), ("pocket_usd", "usd", "Your pocket in all", ""),
                   ("pocket_90_usd", "usd", "In 9 of 10 at most", ""), ("year1_usd", "usd", "Year 1", ""), ("three_years_usd", "usd", "3 years", ""), ("worst_tenth_usd", "usd", "1 in 10 below", ""),
                   ("broke_pct", "pct", "Goes broke", ""), ("half_three_years_usd", "usd", "3 years, half the edge gone", "")], dict(strong="3")),
    "scale_expect": ("scale_expect", "scale-expect-h", [("plan", "text", "Plan", N), ("year1_usd", "usd", "Year 1", ""), ("two_years_usd", "usd", "2 years", ""), ("three_years_usd", "usd", "3 years", ""),
                     ("worst_tenth_usd", "usd", "1 in 10 below", ""), ("best_tenth_usd", "usd", "1 in 10 above", ""), ("broke_pct", "pct", "Goes broke", ""), ("loses_pct", "pct", "Loses money", "")], dict(group="edge")),
    "scale_road": ("scale_road", "scale-road-h", [("step", "text", "Step", N), ("full", "text", "Full edge", ""), ("quarter", "text", "A quarter gone", ""), ("half", "text", "Half gone", ""), ("starts_when", "text", "It starts when", N)], {}),
    "scale_changes": ("scale_changes", "scale-changes-h", [("change", "text", "Change", N), ("design_usd", "usd", "2019 to 2022", ""), ("confirm_usd", "usd", "2022 to 2026", ""),
                      ("broke_confirm_pct", "pct", "Goes broke, 2022 to 2026", ""), ("verdict", "text", "Verdict", N)], dict(strong="V5")),
    "scale_wrong": ("scale_wrong", "scale-wrong-h", [("what", "text", "What happens", N), ("three_years_usd", "usd", "3 years", ""), ("worst_tenth_usd", "usd", "1 in 10 below", ""), ("best_tenth_usd", "usd", "1 in 10 above", ""),
                    ("loses_pct", "pct", "Loses money", "")], {}),
    "scale_ten": ("scale_ten", "scale-ten-ways-h", [("way", "text", "The money that leaves the business", N), ("ten_years_usd", "usd", "10 years", ""), ("million_pct", "pct0", "Reaches $1 million", ""),
                  ("loses_pct", "pct", "Ends with a loss", ""), ("ten_worst_tenth_usd", "usd", "1 in 10 below", ""), ("ten_best_tenth_usd", "usd", "1 in 10 above", "")], dict(group="edge")),
    "scale_first": ("scale_first", "scale-first-h", [("buys", "text", "Your own money buys", N), ("year1_usd", "usd", "Year 1", ""), ("three_years_usd", "usd", "3 years", ""), ("loses_pct", "pct", "Ends with a loss", ""),
                    ("quarter_three_years_usd", "usd", "3 years, a quarter of the edge gone", ""), ("quarter_loses_pct", "pct", "Ends with a loss then", "")], dict(strong="L25-T25-five")),
    "scale_start": ("scale_start", "scale-start-h", [("start", "text", "In the business on day one", N), ("year1_usd", "usd", "Year 1", ""), ("three_years_usd", "usd", "3 years", ""), ("worst_tenth_usd", "usd", "1 in 10 below", ""),
                    ("half_three_years_usd", "usd", "3 years, half the edge gone", ""), ("half_worst_tenth_usd", "usd", "1 in 10 below, half the edge gone", "")], {}),
    "scale_stop": ("scale_stop", "scale-stop-h", [("edge", "text", "The edge", N), ("never_usd", "usd", "3 years, never stopping", ""), ("stopped_usd", "usd", "3 years, stopping for good", ""), ("trips_pct", "pct0", "It trips in", ""),
                   ("trips_session", "num", "Typically at session", "")], {}),
    "ts_limits": ("ts_limits", "topstep-now-h", [("rule", "text", "Rule", N), ("net_per_year_usd", "usd", "Net to you a year", ""), ("worst_full_year_usd", "usd", "Worst full year", ""), ("deepest_drop_usd", "usd", "Deepest drop", ""),
                  ("longest_gap_months", "dec1", "Longest wait, months", ""), ("months_with_payout_pct", "pct", "Months with a payout", ""), ("combines_per_year", "num", "Combines a year", ""),
                  ("months_over_5_pct", "pct", "Months with more than 5", "")], dict(group="size", strong="50-3 100-3 150-3")),
    "web_families": ("web_families", "research-web-families-h", [("kind", "text", "Kind", N), ("strategies", "num", "Strategies", ""), ("versions", "num", "Versions", ""), ("made_money_2011_22", "num", "2011 to 2022", ""),
                     ("made_money_2023_26", "num", "2023 to 2026", ""), ("made_money_both", "num", "Both", ""), ("beat_drift_2011_22", "num", "Beat holding, 2011 to 2022", ""), ("beat_drift_2023_26", "num", "Beat holding, 2023 to 2026", "")], dict(strong="all", scroll=True)),
    "web_routes": ("web_routes", "research-web-test-h", [("route", "text", "What was tested", N), ("tested", "num", "Tested", ""), ("passed", "num", "Passed", ""), ("what", "text", "What passed", V)], {}),
    "web_test": ("web_test", "research-web-tests-h", [("rule", "text", "Rule", N), ("market", "text", "Market", L), ("verdict", "text", "Result", L), ("t_test", "dec2", "t", ""), ("a_year", "text", "A year, in daily ranges", ""),
                 ("first_half", "text", "2023 to 2024", L), ("second_half", "text", "2025 to 2026", L)], dict(group="route", scroll=True)),
    "web_youtube": ("web_youtube", "research-web-youtube-h", [("strategy", "text", "Strategy", N), ("before", "text", "2011 to Nov 2023", ""), ("before_t", "dec2", "t", ""), ("before_pf", "dec2", "PF", ""),
                    ("during", "text", "Dec 2023 to Nov 2026", ""), ("during_t", "dec2", "t", ""), ("during_pf", "dec2", "PF", "")], dict(strong="y1")),
    "web_strategies": ("web_strategies", "research-web-all-h", [("strategy", "text", "Strategy", N), ("versions", "num", "Versions", ""), ("made_2011_22_pct", "pct", "Versions with money, 2011 to 2022", ""),
                       ("made_2023_26_pct", "pct", "2023 to 2026", ""), ("t_2011_22", "dec2", "t, 2011 to 2022", ""), ("t_2023_26", "dec2", "t, 2023 to 2026", ""), ("trade_2011_22_pct", "pct2", "A trade, 2011 to 2022", ""),
                       ("trade_2023_26_pct", "pct2", "A trade, 2023 to 2026", ""), ("both", "text", "Both", L)], dict(group="family", scroll=True, sticky=False)),
    "gold_plans": ("gold_plans", "research-gold-h", [("plan", "text", "Plan", N), ("real_usd", "usd", "3 years, 205 real starts", ""), ("real_broke_pct", "pct", "Goes broke", ""), ("shuffled_usd", "usd", "3 years, reshuffled", ""),
                   ("shuffled_worst_usd", "usd", "1 in 10 below", ""), ("shuffled_broke_pct", "pct", "Goes broke", "")], dict(strong="S0")),
    "rounds": ("rounds", "research-rounds-h", [("round", "text", "Round", L), ("date", "text", "Date", L), ("what", "text", "What was tested", N), ("result", "text", "What came out", N)], dict(scroll=True)),
}


VIEWS = ("computer", "dark", "phone")


def pictures():
    """the Pictures page: which picture is which part of which page and where it is stored (made by site_pictures.py)"""
    f = os.path.join(PARTS, "pictures.csv")
    if not os.path.exists(f):   # the first build, from which the pictures are taken
        print("NO PICTURES YET: don't publish this build")
        return [dict(id="none", page="", name="", view="", part=0, parts=0, picture="", small="", width_px=0, height_px=0, taken="")]
    out = list(csv.DictReader(open(f, encoding="utf-8")))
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
    words = open(os.path.join(PARTS, "pictures.html"), encoding="utf-8").read()
    assert [f"Taken on {t}, " in words for t in {r["taken"] for r in out}] == [True], "the page names another day"
    return out


def table_html(name):
    src, label, cols, o = TABLES[name]
    ths = "".join(f'<th data-field="{f}" data-fmt="{fmt}"' + (f' data-cls="{c}" class="onr-left"' if c else "") + f">{w}</th>" for f, fmt, w, c in cols)
    body = '<tbody data-draw="rtab"' + (f' data-group="{o["group"]}"' if "group" in o else "") + (f' data-strong="{o["strong"]}"' if "strong" in o else "") + "></tbody>"
    wrap = "onr-tablewrap onr-scroll" if o.get("scroll") else "onr-tablewrap"
    kind = "onr-table onr-sticky1" if o.get("sticky", True) else "onr-table"   # no sticky cell in hundreds of rows
    return (f'<div class="{wrap}">\n<table class="{kind}" data-source="{src}" data-row-key="id" aria-labelledby="{label}">\n'
            f"<thead><tr>{ths}</tr></thead>\n{body}\n</table>\n</div>")


# ---------------------------------------------------------------- the older pages' sentences that went out of date
NOW = '<a href="#topstep-now">what changed</a>'
EDITS = [
    # the 5-year test (the old front page)
    ('<div class="onr-tiles" id="ts-ov-figures" aria-label="The last 5 years at Topstep in six numbers, with Lucid\'s beside them">',
     '<div class="onr-panel" id="ov-now">\n<h3>You can\'t buy this setup like that any more</h3>\n'
     '<p>Since Dec 16 2026 Topstep sells 20 Combines a month with its daily loss limit, but only 5 without it. This test uses Combines without the limit, and in '
     '[[ts_limits:months_over_5_pct:50-0|pct]] of its months it bought more than 5. Rerun on nearly the same prices, the setup makes [[ts_limits:net_per_year_usd:50-0|usd]] a year without any limit on purchases, '
     '[[ts_limits:net_per_year_usd:50-3|usd]] with the daily loss limit and [[ts_limits:net_per_year_usd:50-1|usd]] with 5 Combines a month. If Topstep calls you up after every $40,000 it paid, the daily-limit version makes '
     '[[ts_limits:net_per_year_usd:50-7|usd]] (' + NOW + ').</p>\n<p>So read the figures below as what the strategy did, not as an offer you can still take. What to expect from here on is on <a href="#scaling">Scaling</a>.</p>\n</div>\n'
     '<div class="onr-tiles" id="ts-ov-figures" aria-label="The last 5 years at Topstep in six numbers, with Lucid\'s beside them">'),
    ("replace a failed Combine the next day. The figures on this page were made that way.</li>",
     "replace a failed Combine the next day. The figures on this page were made that way. Since Dec 16 2026 that needs Combines with the daily loss limit (" + NOW + ").</li>"),
    ("The plan never holds opposite positions across your accounts: the IB breakout only goes the opening drive's way.</li>",
     "The plan never holds opposite positions across your accounts: after an opening drive the IB breakout only goes the drive's way. Without one both its orders wait, and nothing else is open then.</li>"),
    ("<li><b>Not modelled:</b> Topstep can call a trader up to a live account at its discretion, which ends every XFA. The backtest cannot know when that would happen.</li>",
     "<li><b>Not modelled here:</b> Topstep can call a trader up to a live account at its discretion, which closes every XFA. If that came after every $40,000 it paid, this setup would make "
     "[[ts_limits:net_per_year_usd:50-4|usd]] a year instead of [[ts_limits:net_per_year_usd:50-0|usd]] on the rebuilt data (" + NOW + ").</li>"),
    # your plan
    ('<div class="onr-panel" id="plan-steps">\n<h3 id="plan-steps-h">The steps</h3>',
     '<div class="onr-panel" id="plan-now">\n<h3>Read this first</h3>\n<ul class="onr-list">\n'
     '<li><b>The weak tenth above is too rosy.</b> The 205 start dates overlap, so they are really one seven-year path. On [[s_histories|count]] reshuffled histories, at today\'s prices and with Topstep\'s new purchase limits, '
     'a typical 3 years made [[p_shuffled_y3|usd]], the worst tenth [[p_shuffled_p10|usd]], and [[p_shuffled_broke|pctf]] went broke.</li>\n'
     '<li><b>New since Dec 22 2026: payouts pay first,</b> as you chose. It is in the first step below. The figures on this page were made the old way, with your pocket paying until the business had $2,000.</li>\n'
     '<li><b>With your $1,000 the pace stays:</b> one Lucid evaluation every 7 trading days, at most 19 from your own money. Your $1,000 step by step, what to expect from where you are now, and ten years ahead are on <a href="#scaling">Scaling</a>.</li>\n'
     '<li><b>Topstep\'s 50K and 150K Combines:</b> since Dec 16 2026 I\'d buy them with the daily loss limit (' + NOW + '). You decide when you get there.</li>\n</ul>\n</div>\n'
     '<div class="onr-panel" id="plan-steps">\n<h3 id="plan-steps-h">The steps</h3>'),
    ("paid from your pocket until the business's spare cash first reaches $2,000; from then on the business pays, and your pocket only fills a gap at the 25K stage. For the first 9 months",
     "paid from your pocket until the first payout. From then on payouts pay first: the business buys whenever it has $90 or more, and your pocket only fills a gap at the 25K stage, "
     "never beyond your $1,000 in all. For the first 9 months"),
    ("whoever pays and whatever the size. A typical start needed", "whoever pays and whatever the size. The old way a typical start needed"),
    ("your pocket starts again with one Lucid 25K every 7 trading days.</li>", "your pocket starts again with one Lucid 25K every 7 trading days, as long as your $1,000 lasts.</li>"),
    ("so it is left out.</li>", "so it is left out. Its terms also forbid running one bot at several firms.</li>"),
    ("Topstep's call-up to a live account is not modelled; the 6 / 10-micro Topstep leg caps",
     "Topstep's call-up to a live account is not modelled here (<a href=\"#scaling\">Scaling</a> counts it); the 6 / 10-micro Topstep leg caps"),
    # Topstep
    ("The backtest ran 5 XFAs with 5 Combines behind them, buying one new Combine a session,",
     "The backtest ran 5 XFAs with 5 Combines behind them, buying one new Combine a session (since Dec 16 2026 only possible with the daily loss limit),"),
    ("<p class=\"onr-muted\">Topstep's rules were read on its help centre on Nov 20 2026 (<a href=\"#ts-rules-h\">the rules as used</a>).",
     "<p class=\"onr-muted\">These backtests use Topstep's rules as read on its help centre on Nov 20 2026 (<a href=\"#ts-rules-h\">the rules as used</a>); what changed since is just below."),
    ("<p class=\"onr-muted\">From Topstep's help centre, read Nov 20 2026, for the 50K, 100K and 150K accounts.</p>",
     "<p class=\"onr-muted\">From Topstep's help centre, read Nov 20 2026, for the 50K, 100K and 150K accounts. Read again on Dec 22 2026: " + NOW + ".</p>"),
    ("<li><b>Topstep's call-up to a live account:</b> at Topstep's discretion; it closes every XFA and cannot be declined.</li>",
     "<li><b>Topstep's call-up to a live account:</b> at Topstep's discretion, and it closes every XFA. Since Dec 17 2026 you choose between a live account, a final payout to a brokerage and a final payout in cash. "
     "What it would cost is in the table above (" + NOW + ").</li>"),
    ("<li><b>Smaller items:</b> the optional Daily Loss Limit, the monthly reset credit and limited-time offers such as doubled payout caps.</li>",
     "<li><b>The daily loss limit chosen at checkout,</b> which you now need to buy more than 5 Combines a month (" + NOW + ").</li>\n"
     "<li><b>Smaller items:</b> the monthly reset credit and limited-time offers such as doubled payout caps.</li>"),
    ("The prices are your real MNQ futures file (5-minute bars, Dec 2019 to Nov 20 2026), as on every page.",
     "The prices are your real MNQ futures file (5-minute bars, Dec 2019 to Nov 20 2026), except where the text says rebuilt data."),
    # Lucid
    ("for your Topstep plan (<a href=\"#overview\">Overview</a>).", "for your Topstep plan (<a href=\"#overview\">the 5-year test</a>)."),
    ("the plan never takes one (the IB breakout only goes the opening drive's way).</li>",
     "the plan never takes one: after an opening drive the IB breakout only goes the drive's way, and without one nothing else is open when it trades.</li>"),
    # every year: in the dark theme the big months are the bright ones
    ("Profit after commission, darker is bigger</span>", "Profit after commission, stronger is bigger</span>"),
    ("Loss, darker is bigger</span>", "Loss, stronger is bigger</span>"),
    # details
    ("<p>Your file of real MNQ futures 5-minute bars, Dec 1 2019 to Nov 20 2026, is the only price data behind these results. It was used as recorded: nothing was filled, repaired or adjusted.</p>",
     "<p>Your file of real MNQ futures 5-minute bars, Dec 1 2019 to Nov 20 2026, is the only price data behind the pages from Your plan to this one, unless a block says otherwise. It was used as recorded: nothing was "
     "filled, repaired or adjusted. Today, Scaling and the tests dated Dec 17 or later run on the same years rebuilt from your 1-minute files (<a href=\"#research-check\">how close the two are</a>).</p>"),
    ("it adds once, then trails its stop) and the 10:30 IB breakout on the drive's side. Contracts follow",
     "it adds once, then trails its stop) and the 10:30 IB breakout (on the drive's side, or on both sides if there was no drive). Contracts follow"),
    ('<table class="onr-table" data-source="fut_data" data-row-key="id"', '<table class="onr-table onr-longnote" data-source="fut_data" data-row-key="id"'),
    ("the overnight trade kept or skipped. The book's set is the one on the Details page.</p>", "the overnight trade kept or skipped. The first set is the table above.</p>"),
    ("so they differ a little from the Overview, which averages 12 start dates:", "so they differ a little from <a href=\"#overview\">the 5-year test</a>, which averages 12 start dates:"),
    ("whose table could not be read. Topstep's call-up to a live account is not modelled.</li>",
     "whose table could not be read. Topstep's call-up to a live account is not modelled here. Topstep changed several rules on Dec 16 and 17 2026 (" + NOW + ").</li>"),
    ("buying at most one new Combine a day, and assumes a passed Combine can wait for a free XFA.</li>",
     "buying at most one new Combine a day (since Dec 16 2026 only possible with the daily loss limit), and assumes a passed Combine can wait for a free XFA.</li>"),
    # research
    ("<h2>Research since the plan was set</h2>", "<h2>Research</h2>"),
    ("<p class=\"onr-muted\">Every test since the plan was set, Dec 3 to Dec 9 2026, newest first, on your MNQ and S&amp;P 500 futures files unless a block says otherwise. Each was written down before it was run. "
     "None changed the indicator: v2.7.6 is still the version to use.</p>",
     "<p class=\"onr-muted\">First what was wrong, then the web hunt and gold, then <a href=\"#research-rounds\">one table of every round</a>. Below it are the tests of Dec 3 to Dec 9 2026 in full, on your MNQ and S&amp;P 500 "
     "futures files unless a block says otherwise. Every round was written down before it was run. The indicator is still v2.7.6.</p>"),
    ("<li><b>Topstep's daily loss limit, chosen at checkout for its doubled payout caps: yes at 150K, no at 50K.</b>",
     "<li><b>Topstep's daily loss limit, chosen at checkout for its doubled payout caps: yes at 150K, no at 50K.</b> (Out of date since Dec 16 2026: take it at 50K too, because without it only 5 Combines a month are sold; " + NOW + ".)"),
]

EDITS.append(('<th data-field="start" data-fmt="text" class="onr-left">After</th><th data-field="period" data-fmt="text" class="onr-left">Started</th>',
              '<th data-field="start" data-fmt="text" class="onr-left">After</th><th data-field="period" data-fmt="text" data-cls="onr-left" class="onr-left">Started</th>'))

LEDE = ('<p class="onr-lede">What to do each day, how to scale the money up, and every test behind it. Corrected on Dec 22 2026, so start with <a href="#today">Today</a>. '
        "Topstep changed its rules that week, and the 5-year Topstep figures can't be bought as tested any more (" + NOW + ").</p>")
TABS = [("today", "Today"), ("scaling", "Scaling"), ("plan", "Your plan"), ("overview", "5-year test"), ("topstep", "Topstep"), ("lucid", "Lucid"), ("years", "Every year"), ("details", "Details"), ("research", "Research"),
        ("pictures", "Pictures")]


def swap(html, old, new):
    assert html.count(old) == 1, (html.count(old), old[:90])
    return html.replace(old, new)


def expand(html, data):
    """The parts' marks: tables first, then the figures."""
    for name in sorted(set(re.findall(r"<!--T:(\w+)-->", html))):
        html = html.replace(f"<!--T:{name}-->", table_html(name))

    def fig(m, tag):
        x, _, unit = m[1].rpartition("|")
        p = [v.replace("%7C", "|") for v in x.split(":", 2)]
        src, field, key = ("dec22_numbers", "value", p[0]) if len(p) == 1 else p
        r = [r for r in data[src] if r["id"] == key]
        assert len(r) == 1 and str(r[0][field]) != "", (src, field, key)
        assert unit in UNITS and (unit != "raw" or src == "dec22_numbers"), m[0]
        return f'<{tag} data-draw="kpi" data-source="{src}" data-field="{field}" data-where="id={key}" data-unit="{unit}">—</{tag}>'
    html = re.sub(r"\[\[([^\[\]]+)\]\]", lambda m: fig(m, "b"), html)
    html = re.sub(r"\{\{([^{}]+)\}\}", lambda m: fig(m, "span"), html)
    assert "[[" not in html and "{{" not in html and "<!--T:" not in html
    return html


UNITS = {"usd", "usdc", "pct", "pctf", "days", "months", "sessions", "count", "ratio", "raw", "date"}


SUM_COLS = ["Setup", "Net a year", "Worst full year", "Losing full years", "Deepest drop", "Worst 12 months", "Longest wait (months)", "Months with a payout",
            "Evals a year", "Most cash out of pocket", "Eval pass rate", "Funded with a payout", "Payouts", "Average payout"]


def heads(html, data):
    """The header rows of the two 5-year Topstep tables stand in the page (v42's script wrote them from outside its drawings, a fault to the site's check)."""
    row = lambda words: "<thead><tr>" + "".join(f'<th{" class=" + chr(34) + "onr-left" + chr(34) if i == 0 else ""}>{w}</th>' for i, w in enumerate(words)) + "</tr></thead>\n"  # noqa: E731
    years = {r["year"]: r["year_label"] for r in data["topstep_years"] if r["window_id"] == "5y"}
    html = swap(html, '<thead><tr></tr></thead>\n<tbody data-draw="ts-rows"', row(SUM_COLS) + '<tbody data-draw="ts-rows"')
    return swap(html, '<thead><tr><th class="onr-left">Setup</th></tr></thead>\n<tbody data-draw="ts-years-rows"', row(["Setup"] + [years[y] for y in sorted(years)]) + '<tbody data-draw="ts-years-rows"')


def index(data):
    html = heads(open(os.path.join(OLD, "index.html"), encoding="utf-8").read(), data)
    part = {f[:-5]: open(os.path.join(PARTS, f), encoding="utf-8").read().strip() for f in sorted(os.listdir(PARTS)) if f.endswith(".html")}
    assert set(part) == {"today", "scaling", "topstep_now", "research_top", "pictures"}
    for old, new in EDITS:
        html = swap(html, old, new)
    m = re.search(r'<p class="onr-lede">.*?</p>', html, flags=re.S)
    html = swap(html, m[0], LEDE)
    # the tabs, in the new order, and the sections in the same order
    nav = re.findall(r'<button type="button" role="tab" class="onr-tab".*?</button>', html)
    assert len(nav) == 7
    tab = lambda i, w, on: (f'<button type="button" role="tab" class="onr-tab" id="tab-{i}" aria-controls="{i}" aria-selected="{"true" if on else "false"}" '  # noqa: E731
                            f'tabindex="{0 if on else -1}">{w}</button>')
    html = swap(html, "\n".join(nav), "\n".join(tab(i, w, i == "today") for i, w in TABS))
    sec = re.findall(r'<section class="onr-page" id="(\w+)".*?</section>', html, flags=re.S)
    assert sec == ["overview", "plan", "topstep", "lucid", "years", "details", "research"]
    body = {i: re.search(rf'<section class="onr-page" id="{i}".*?</section>', html, flags=re.S)[0] for i in sec}
    head, tail = html.split(body["overview"])[0], html.split(body["research"])[1]
    body["overview"] = swap(body["overview"], 'id="overview" role="tabpanel" aria-labelledby="tab-overview" tabindex="-1">', 'id="overview" role="tabpanel" aria-labelledby="tab-overview" tabindex="-1" hidden>')
    body["topstep"] = re.sub(r'(<div class="onr-pagehead">.*?</div>\n)', lambda m: m[1] + part["topstep_now"] + "\n", body["topstep"], count=1, flags=re.S)
    body["research"] = swap(body["research"], '<div class="onr-block" id="research-fed">', part["research_top"] + '\n<div class="onr-block" id="research-fed">')
    body["today"], body["scaling"], body["pictures"] = part["today"], part["scaling"], part["pictures"]
    html = head + "\n\n".join(body[i] for i, _ in TABS) + tail
    html = expand(html, data)
    ids = re.findall(r'\bid="([^"]+)"', html)
    assert len(ids) == len(set(ids)), [i for i in ids if ids.count(i) > 1]
    for h in set(re.findall(r'href="#([^"]+)"', html)) | set(re.findall(r'aria-(?:labelledby|controls)="([^"]+)"', html)) | set(re.findall(r'<label[^>]* for="([^"]+)"', html)):
        assert h in ids, f"link to {h}, which isn't there"
    return html


JS_NEW = open(os.path.join(PARTS, "app_new.js"), encoding="utf-8").read().strip()
CSS_NEW = open(os.path.join(PARTS, "onr_new.css"), encoding="utf-8").read().strip()


def script():
    js = open(os.path.join(OLD, "app.js"), encoding="utf-8").read()
    js = swap(js, ".style('fill', function (r) { return r.y < 0 ? 'var(--color-bad)' : dash.colors[0]; })",
              ".style('fill', function (r) { return r.y < 0 ? 'var(--color-bad)' : o.fill ? o.fill(r) : dash.colors[0]; })")
    js = swap(js, "var all = [].concat.apply([], o.series.map(function (s) { return s.rows; }));\nvar y = d3.scaleLinear()",
              "var all = [].concat.apply([], o.series.map(function (s) { return s.rows; }));\n"
              "(o.areas || []).forEach(function (a) { a.rows.forEach(function (r) { all.push({ y: r.lo }, { y: r.hi }); }); });\nvar y = d3.scaleLinear()")
    js = swap(js, "o.series.forEach(function (s) {\nvar line = d3.line()",
              "(o.areas || []).forEach(function (a) {\n"
              "f.svg.append('path').datum(a.rows).attr('d', d3.area().x(function (r) { return x(r.x); }).y0(function (r) { return y(r.lo); }).y1(function (r) { return y(r.hi); }))\n"
              ".style('fill', a.color).style('fill-opacity', 0.2).style('stroke', 'none');\n});\n"
              "o.series.forEach(function (s) {\nvar line = d3.line()")
    js = swap(js, "dec2: function (v) {", "dec1: function (v) { return { text: v === '' || v == null ? '—' : d3.format('.1f')(+v) }; },\n"
              "pct0: function (v) { return { text: v === '' || v == null ? '—' : d3.format('d')(+v) + '%' }; },\ndec2: function (v) {")
    js = swap(js, "if (strong && r[key] === strong) tr.className = 'onr-strong';", "if (strong && strong.split(' ').indexOf(String(r[key])) > -1) tr.className = 'onr-strong';")
    js = swap(js, "tb.replaceChildren.apply(tb, out);\n});\n})();", "tb.replaceChildren.apply(tb, out);\n});\n" + JS_NEW + "\n})();")
    js = swap(js, "if (!go(start)) show('overview');", "if (!go(start)) show('today');")
    m = re.search(r"var TS_SUM_COLS = (\[.*?\]);\nfunction tsHead\(.*?\n}\n", js, flags=re.S)   # the header rows are in the page now
    assert ast.literal_eval(m[1]) == SUM_COLS
    js = swap(js, m[0], "")
    js = swap(js, "tsHead(tb, TS_SUM_COLS, 0);\n", "")
    js = swap(js, "tsHead(tb, ['Setup'].concat(years.map(function (y) { return label[y]; })), 0);\n", "")
    js = swap(js, "function tsYears(tb, rows) {  // the window's years (sorted) from its rows, written into the table's header\nvar years = [], label = {};\n"
              "rows.forEach(function (r) { if (!(r.year in label)) { years.push(r.year); label[r.year] = r.year_label; } });\nyears.sort();\n",
              "function tsYears(rows) {  // the window's years, sorted: the columns of the table's header\nvar years = [];\n"
              "rows.forEach(function (r) { if (years.indexOf(r.year) < 0) years.push(r.year); });\nyears.sort();\n")
    js = swap(js, "var years = tsYears(tb, mine);", "var years = tsYears(mine);")
    assert "tsHead" not in js and "tsYears(tb" not in js
    # what is folded away is drawn when it is opened: hundreds of rows would slow the tab down
    js = swap(js, "function go(id) {\n", "function fold(d) {   // what is folded away is drawn when it is opened: its hundreds of rows would slow the tab down\n"
              "Array.prototype.forEach.call(d.children, function (c) { if (c.tagName !== 'SUMMARY') c.hidden = !d.open; });\n}\n"
              "document.querySelectorAll('details.onr-details').forEach(function (d) {\nfold(d);\nd.addEventListener('toggle', function () { fold(d); });\n});\nfunction go(id) {\n")
    js = swap(js, "if (d && d !== el) d.open = true;\n", "if (d && d !== el) { d.open = true; fold(d); }\n")
    return js


def style():
    css = open(os.path.join(OLD, "onr.css"), encoding="utf-8").read()
    return swap(css, "@media print {\n", CSS_NEW + "\n@media print {\n")


def main(out, out_page):
    os.makedirs(out, exist_ok=True)
    os.makedirs(out_page, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as t:   # v42's data and page rebuild unchanged
        V42.main(os.path.join(t, "data"), os.path.join(t, "page"))
        for f in os.listdir(os.path.join(t, "data")):
            assert open(os.path.join(t, "data", f)).read() == open(os.path.join(RES, "results_site_v42", f)).read(), f
        for f in ("index.html", "app.js", "onr.css"):
            assert open(os.path.join(t, "page", f), encoding="utf-8").read() == open(os.path.join(OLD, f), encoding="utf-8").read(), f
    nums, D = [], {}
    D["today_signals"] = today(nums)
    others(nums)
    D["scale_changes"] = scale_changes(nums)
    rk, inf = risk(), info()
    D["scale_expect"], D["scale_wrong"] = scale_expect(rk), scale_wrong(rk)
    seeds(nums, D["scale_expect"])
    D["scale_pace"], D["scale_start"], D["scale_stop"] = scale_pace(inf), scale_start(inf), scale_stop(inf)
    D["scale_mine"] = scale_mine(nums)
    D["scale_road"], D["scale_months"] = scale_road(), scale_months(D["scale_mine"])
    ten_before(nums)
    D["scale_ten"], D["scale_firms"] = scale_ten(nums)
    (D["scale_limit"], before), D["scale_first"] = scale_limit(nums), scale_first(nums)
    D["ts_limits"] = ts_limits()
    D["web_families"], D["web_strategies"] = web_hunt(nums)
    D["web_routes"], D["web_test"] = web_test()
    D["web_youtube"], D["gold_plans"] = web_youtube(), gold(nums)
    D["corrections"], D["rounds"] = hand_written()
    D["topstep_rules"] = topstep_rules()
    D["pictures"] = pictures()
    nums.append(dict(id="n_rounds", value=int(ROUNDS[0][0]), unit="count", note="rounds of research since the first review (README, Verdict)"))
    D["dec22_numbers"] = nums
    assert len({x["id"] for x in nums}) == len(nums)
    # the same figure in two tables is the same figure
    e = {x["id"]: x for x in D["scale_expect"]}
    p = {x["id"]: x for x in D["scale_pace"]}
    for a, b in (("now-full", "7"), ("fast-full", "3")):
        assert (e[a]["year1_usd"], e[a]["three_years_usd"], e[a]["worst_tenth_usd"], e[a]["broke_pct"]) == (p[b]["year1_usd"], p[b]["three_years_usd"], p[b]["worst_tenth_usd"], p[b]["broke_pct"])
    u = before                                   # no limit, your own money first: the same plans
    for a, b in (("full-7-none", "now-full"), ("full-3-none", "fast-full"), ("c25-3-none", "fast-quarter"), ("c25-7-none", "now-quarter"), ("c50-3-none", "fast-half"), ("c50-7-none", "now-half")):
        assert all(u[a][k] == e[b][k] for k in ("year1_usd", "three_years_usd", "worst_tenth_usd", "loses_pct")), (a, b)
    assert u["full-5-none"]["three_years_usd"] == p["5"]["three_years_usd"]
    u = {x["id"]: x for x in D["scale_limit"]}
    for x in D["scale_mine"][:3]:                # your $1,000: the same plan, the same histories
        assert all(u[f"{x['id']}-7-1000"][k] == x[k] for k in ("three_years_usd", "worst_tenth_usd", "best_tenth_usd", "loses_pct", "never_paid_pct")), x
    for x in rows("results_r63", "thousand_near.csv"):                  # and with your own money first
        i = {w: k for k, w, _, _ in EDGE4}[x["edge"]]
        if (x["where"], x["every"], x["open_at_most"], x["pays"]) == ("histories of all sessions", "7", "5", PAY_BEFORE) and i != "c100":
            assert (before[f"{i}-7-1000"]["three_years_usd"], before[f"{i}-7-1000"]["loses_pct"]) == (int(x["typical_usd"]), float(x["loses_pct"])), x
    assert e["fast-half"]["three_years_usd"] == p["3"]["half_three_years_usd"] == D["scale_start"][0]["half_three_years_usd"]
    assert [x["never_usd"] for x in D["scale_stop"]] == [e[f"fast-{k}"]["three_years_usd"] for k in ("full", "quarter", "half", "none")]
    old = {}
    for v in ("v39", "v40", "v41", "v42"):
        for f in os.listdir(os.path.join(RES, f"results_site_{v}")):
            old[f[:-4]] = rows(f"results_site_{v}", f)
    data = {**old, **D}
    html = index(data)
    for name, (src, _, cols, o) in TABLES.items():
        assert src in D and all(c[0] in D[src][0] for c in cols), name
        assert o.get("group", cols[0][0]) in D[src][0] and (("strong" not in o) or set(o["strong"].split()) <= {r["id"] for r in D[src]}), name
        assert f'data-source="{src}" data-row-key="id"' in html, name
    used = set(re.findall(r'data-source="dec22_numbers" data-field="value" data-where="id=([^"]+)"', html))
    assert used == {x["id"] for x in nums} - {"t_adr_exact"}, used ^ {x["id"] for x in nums}
    js, css = script(), style()
    assert "t_adr_exact" in js
    named = set(re.findall(r'data-source="(\w+)"', html)) | set(re.findall(r"dash\.data\('(\w+)'\)", js))
    assert named - {"kpis"} <= set(data), named - set(data)
    assert set(D) <= named, set(D) - named
    assert len(html.encode()) < 256 * 1024 and len(js.encode()) < 256 * 1024
    for k, r in D.items():
        V41.write(os.path.join(out, k + ".csv"), r)
    for f, s in (("index.html", html), ("app.js", js), ("onr.css", css)):
        with open(os.path.join(out_page, f), "w", encoding="utf-8") as fh:
            fh.write(s)
    print(f"wrote {len(D)} data files ({len(nums)} single figures, {sum(len(r) for r in D.values()):,} rows) to {out} and the page "
          f"({len(html.encode()):,} bytes) to {out_page}; v42 rebuilt unchanged; every check passed")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
