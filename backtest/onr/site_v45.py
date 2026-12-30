#!/usr/bin/env python3
"""Website v45 (Dec 30 2026): a funded Lucid 25K without the 3:10 PM trade (round 68) on every page that said otherwise, today's numbers after Dec 30, the indicator v2.8.1
with its whole code, and rounds 68 and 69 under Research.

usage: ONR_OD_K=0.05 python3 -I site_v45.py OUT_DIR PAGE_DIR
  OUT_DIR   the new and changed data files (results_mnq_dec2/results_site_v45)
  PAGE_DIR  the page (site_v45): v44's committed index.html, app.js and onr.css with the changes below
The changed parts' words are in site_v45_parts/*.html, with v44's marks ([[x|unit]] bold, {{x|unit}} plain, <!--T:name--> a table).

It starts from the committed site_v44 and its data (site_v44.py itself needs the indicator and the meter of Dec 23). Checks (asserted before anything is written):
  - every old part stands on v44's page exactly once, as site_v44.py expands it, and every old sentence replaced stood there exactly once;
  - each figure is read from a result file; the tables' lines and today's distances equal the README's typed ones;
  - the numbers in the hand-written texts all stand in the README;
  - the names of the inputs and of the panel's rows are the ones in the indicator's code, and the code on the page is that file, character by character;
  - the holidays follow from the calendar's rule and equal the dates typed in pine_panel.py.
"""
import csv
import datetime as dt
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import account as ACC  # noqa: E402
import site_v41 as V41  # noqa: E402
import site_v43 as V43  # noqa: E402
import site_v44 as V44  # noqa: E402
from site_v43 import DO, L, MINUS, N, RES, V, need, num, numbers_known, only, rh, rows, swap, text, usd  # noqa: E402

PARTS, OLDPARTS, OLD = (os.path.join(HERE, x) for x in ("site_v45_parts", "site_v44_parts", "site_v44"))
CODE = V44.CODE
VERSION = "v2.8.1"
WEEK = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def part(name, new=True):
    p = os.path.join(PARTS, name)
    return open(p if new and os.path.exists(p) else os.path.join(OLDPARTS, name), encoding="utf-8").read().rstrip("\n")


# ---------------------------------------------------------------- today: the distances, the last signals, the funded account without the overnight trade, the meter
def today(nums):
    """{id: (value, note)} of the changed single figures, and the last seven signals"""
    t = text("results_audit", "today_dec30.txt")
    adr = float(re.search(r"last 14 full sessions is ([\d.]+) points", t)[1])
    assert "after the session of 2026-12-30" in t and max(1, int(350 / adr + 0.5)) == 1
    pts = {k: rh(v * adr) for k, v in (("on", 0.5), ("dr", 0.35), ("ib", 0.25))}
    risk = {k: rh(v * adr * 2) for k, v in (("on", 0.5), ("dr", 0.35), ("ib", 0.25))}
    first5, add, trail, tgt = (rh(v * adr) for v in (0.05, 0.15, 0.25, 0.5))
    assert f"risk a trade: overnight ${risk['on']}, drive ${risk['dr']}, first hour (IB) ${risk['ib']}" in t
    assert (f"in points: overnight stop {pts['on']}; drive stop {pts['dr']}, second contract at +{add}, trail {trail}; IB stop {pts['ib']}, target {tgt}; "
            f"the drive needs a first 5 minutes of {first5}") in t and "drive + IB 500" in t
    need(f"| needs {first5} points; stop {pts['dr']} points = ${risk['dr']}, add at +{add}, trail {trail} |")
    need(f"| stop {pts['ib']} points = ${risk['ib']}, target {tgt} |")
    en, es, et = ACC.eval_bracket(adr, 1000.0, 0.0, 0.0, 0.4, 1.0, comm_aware=True, comm=1.0, size=25)
    sig = re.findall(r"^  (2026-12-\d\d): score ([+-][\d.]+) -> (BUY|SELL|none)(?:; range \d+, risk \$(\d+) -> (?:fits|does not fit) a fresh funded 25K; "
                     r"made ([+-][\d,.]+) at 1 MNQ \((?:stopped|out at 09:30)(?:, Yahoo)?\))?$", t, flags=re.M)
    assert len(sig) == 7 and sig[-1][0] == "2026-12-30"
    S = []
    for day, score, side, rk, won in sig:
        d = dt.date.fromisoformat(day)
        assert (abs(float(score)) >= 0.7187) == (side != "none")
        e = d + dt.timedelta(days=2) if d.weekday() == 4 else d
        into = e + dt.timedelta(days=1)                                   # the session the trade belongs to
        news = into.weekday() == 3 or into.weekday() == 4 and into.day <= 7
        S.append(dict(id=day, evening=f"{WEEK[e.weekday()]} {e:%b} {e.day}", score=score.replace("-", MINUS), signal=side, risk_usd=rk, made_usd=rh(num(won)) if won else "",
                      funded="no trade" if side == "none" else "skips it, news the next morning" if news else "takes it"))
    f = text("results_audit", "funded_day_skip.txt")
    assert "'legs': ('pyr', 'ib')" in f
    all_day = float(re.search(r"^  all: [\d,]+ account-days; ([\d.]+) trades a day", f, flags=re.M)[1])
    now_day = float(re.search(r"^  ADR 500-600 \(one trade a day fits\): [\d,]+ account-days; ([\d.]+) trades a day", f, flags=re.M)[1])
    m = re.search(r"^the rule: ([\d,]+) finished accounts; no payout ([\d.]+)%, at least one ([\d.]+)%, all four ([\d.]+)%; [\d.]+ payouts, \$(\d+) an account before the split \(\$(\d+) your 90%\); median life (\d+) sessions", f, flags=re.M)
    never, once, four, net, life = float(m[2]), float(m[3]), float(m[4]), int(m[6]), int(m[7])
    need(f"Over the backtest such an account took {all_day} trades a day, and {now_day} with a range of 500-600 points. {rh(once)}% of them pay at least once, {rh(never)}% never do, {rh(four)}% pay all four times. "
         f"On average ${net} is yours, and half are over within {life} sessions.")
    mm = rows("results_monitor", "meter.csv")
    last, tot = mm[-1], sum(float(r["book_adr_units"]) for r in mm)
    d17 = float(only([r for r in mm if r["session"] == "2026-12-17"], "Dec 17")["book_adr_units"])
    assert mm[0]["session"] == "2026-11-23" and last["session"] == "2026-12-30"
    assert f"since 2026-11-23: {len(mm)} sessions, {tot:+.2f} ADR units" in text("results_monitor", "monitor.txt")
    a, fd, mo = "results_audit/today_dec30.txt, after the day session of Dec 30 2026: ", "results_audit/funded_day_skip.txt (no overnight trade): ", "results_monitor/meter.csv: "
    new = dict(t_adr_exact=(adr, a + "average range of the last 14 full sessions, points (the calculator's default)"), t_adr_r=(rh(adr), a + "the same, rounded"), t_adr_usd=(rh(adr * 2), a + "one average daily range at 1 MNQ"),
               t_on_pts=(pts["on"], a + "overnight stop, points"), t_on_usd=(risk["on"], a + "overnight risk at 1 MNQ"), t_first5=(first5, a + "points the first 5 minutes must move for a drive"),
               t_dr_pts=(pts["dr"], a + "drive stop, points"), t_dr_usd=(risk["dr"], a + "drive risk at 1 MNQ"), t_add=(add, a + "points in profit at which the second contract is added"), t_trail=(trail, a + "trailing stop, points"),
               t_ib_pts=(pts["ib"], a + "first-hour stop, points"), t_ib_usd=(risk["ib"], a + "first-hour risk at 1 MNQ"), t_ib_tgt=(tgt, a + "first-hour target, points"),
               t_ev_n=(en, "account.eval_bracket at that range: contracts of a fresh Lucid 25K evaluation (40% rule)"), t_ev_stop=(es, "account.eval_bracket: its stop, points"), t_ev_tgt=(et, "account.eval_bracket: its target, points"),
               f_trades_now=(now_day, fd + "trades a day of a funded Lucid 25K at a daily range of 500-600 points"), f_trades_all=(all_day, fd + "the same over the whole backtest"), f_paid=(once, fd + "funded Lucid 25Ks with at least one payout"),
               f_never=(never, fd + "without any"), f_four=(four, fd + "with all four"), f_net=(net, fd + "your 90% of the average funded account's payouts"), f_life=(life, fd + "median life, sessions"),
               m_now=(f"{float(last['meter']):.3f}", mo + "the broken-meter after Dec 30 2026"), m_line=(f"{float(last['stop_line']):.3f}", mo + "its stop line"), m_sum=(f"{tot:+.2f}", mo + "the book's result since Nov 23, average daily ranges"),
               m_n=(len(mm), mo + "sessions since Nov 23"), m_dec17=(f"{d17:+.2f}", mo + "Dec 17 alone"))
    out = []
    for r in nums:
        v = new.pop(r["id"], None)
        out.append(dict(r, value=v[0], note=v[1]) if v else dict(r))
    assert not new, new
    return out, S


# ---------------------------------------------------------------- rounds 68 and 69
HALVES = ("Dec 2019 - Nov 2022", "Dec 2022 - Nov 2026")
YEAR = [("full", "FULL ", "Your whole book, with the 3:10 PM trade when funded", "The whole book (the indicator as set)"),
        ("now", "FULL-ON (no funded overnight)", "The same without it: what you trade now", "The same, no overnight trade in funded accounts"),
        ("one", "SIMPLE ", "One order a day, 7:30 AM", "One order a day, 07:30"),
        ("two", "SIMPLE+DRIVE ", "One order a day and the 6:35 AM trade", "One order a day and the 06:35 trade")]


def dec30_year():
    t, out = text("results_r68", "simple.txt"), []
    G = {}
    for h in HALVES:
        b = t[t.index(f"B. 2,000 histories of {h}"):]
        b = b[b.index("two evaluations a month"):b.index("your pace")]
        for k, name, _, _ in YEAR:
            x = only([x for x in b.split("\n") if x.startswith("  " + name)], (h, name))
            m = re.match(r"\s*(\d+)\s+(\d+)\s+(\d+)%\s+(\d+)%\s+([\d,]+)\s+([\d,]+)\s+(\d+)%", x[36:])
            G[k, h] = [int(v.replace(",", "")) for v in m.groups()]
    for k, _, words, said in YEAR:
        a, b = (G[k, h] for h in HALVES)
        need(f"| {said} | {a[0]} / {b[0]} | {a[1]} / {b[1]} | {usd(a[4])} / {usd(b[4])} | {usd(a[5])} / {usd(b[5])} | {a[6]}% / {b[6]}% |")
        out.append(dict(id=k, what=words, early_days=a[1], early_usd=a[5], early_loses_pct=a[6], late_days=b[1], late_usd=b[5], late_loses_pct=b[6]))
    return out


def dec30_closer():
    t, out = text("results_r69", "judged.txt"), []
    assert re.search(r"^  CLOSER {18}yes yes yes yes   PASSES$", t, flags=re.M)
    for i, h in enumerate(HALVES):
        for j, (e, words, said) in enumerate((("full edge", "", "full"), ("a quarter gone", ", a quarter of the edge gone", "a quarter gone"))):
            b = t[t.index(f"  {h}, {e}, your pace"):]
            b = b[:b.index("\n\n")]
            g = {}
            for w in ("NOW ", "CLOSER "):
                x = only([x for x in b.split("\n") if x.startswith("  " + w)], w)
                g[w] = re.match(r"\s*(\d+)\s+(\d+)\s+([\d,]+)\s+([\d,]+)\s+([\d.]+)%", x[26:]).groups()
            n, c = g["NOW "], g["CLOSER "]
            up = rh(100 * (num(c[3]) / num(n[3]) - 1))
            need(f"| {h if j == 0 else ''} | {said} | {n[1]} → {c[1]}{' sessions' if i == j == 0 else ''} | {usd(int(num(n[3])))} → {usd(int(num(c[3])))} | {n[4]}% → {c[4]}% | +{up}% |")
            out.append(dict(id=f"c{2 * i + j + 1}", years=("2019 to 2022", "2022 to 2026")[i] + words, days=f"{n[1]} → {c[1]}", now_usd=int(num(n[3])), closer_usd=int(num(c[3])), loses=f"{n[4]}% → {c[4]}%", more=f"+{up}%"))
    return out


# ---------------------------------------------------------------- the indicator
def ind_inputs():
    new = {"FUNDED / LIVE: skip the overnight trade": ("On", "Since Dec 30: a funded 25K made more without the 3:10 PM trade, at Lucid and at Topstep. Off for the bigger accounts. It is off when you add the indicator"),
           "Trading days since your first funded account of this size": ("Count them", "At the weekend. Yours starts on Dec 31 2026")}
    seen = 0
    for i, (t, v, n) in enumerate(V44.INPUTS):
        if t in new:
            V44.INPUTS[i], seen = (t, *new[t]), seen + 1
    assert seen == len(new)
    assert 'skipON = input.bool(false, "FUNDED / LIVE: skip the overnight trade"' in CODE and "ON for a funded 25K, at Lucid and at Topstep" in CODE
    return V44.ind_inputs()


def ind_rows():
    says = {"Today's eval trigger": "Evaluations: whether today's one trade is still free, and which one", "Next step": "What this account does next and when, with holidays and half days. It only names trades the account really takes",
            "Skipped overnight signals": "Only when you skip the overnight trade: what the skipped ones would have made"}
    body = CODE[CODE.index(f'f_row(0, "ONR Book {VERSION}"'):CODE.index("// ---------- last 30 trades")]
    named = []
    for m in re.finditer(r"f_row\((\d+), ([^,]+), ", body):
        named += re.findall(r'"([^"]+)"', m[2]) or [m[2]]
    assert [x if x != "alarmHead" else "Live alarm" for x in named] == [f"ONR Book {VERSION}"] + [a for a, _ in V44.ROWS], named
    assert set(says) <= {a for a, _ in V44.ROWS}
    return [dict(id=f"p{k + 1}", row=a, says=says.get(a, b)) for k, (a, b) in enumerate(V44.ROWS)]


# ---------------------------------------------------------------- hand-written tables
CHANGED = {  # corrections of v44 that say something else now
    "The funded account takes the drive on every drive day, and the first hour too": "Above a range of 500 points only one trade a day fits a Lucid 25K: the drive, else the first hour",
    "The overnight trade is over the $600 budget on most nights": "True until Dec 13, when the range was 629 to 770 points. On the day I said it the risk was $553",
}
MORE_CORRECTIONS = [
    (DO, "Take the 3:10 PM trade on your funded Lucid 25K too (until Dec 30)", "Skip it there: these accounts made more without it (round 68). An evaluation still takes it"),
    (DO, 'The panel\'s "Next step" (v2.8): "Missed the overnight trade?", "Missed the drive?" and first-hour orders, on every day', "Only when the account has that trade. v2.8.1 says so, and why not"),
]
MORE_ROUNDS = [
    ("69", "Dec 30", "A closer stop instead of no trade in a funded Lucid 25K", "It passes: 10 to 14% more in a year, and fewer histories below zero. Not in the indicator yet, it waits for your word"),
    ("68", "Dec 30", "One order a day until the second payout, your friend's idea", "It misses the rule. But a funded 25K does better without the 3:10 PM trade, also in the 3-year plan"),
]


def hand_written():
    C = [dict(r) for r in rows("results_site_v44", "corrections.csv")]
    for a, b in CHANGED.items():
        only([r for r in C if r["said"] == a], a)["right"] = b
    C = [dict(kind=k, said=a, right=b) for k, a, b in MORE_CORRECTIONS] + C
    assert [r["kind"] for r in C] == sorted((r["kind"] for r in C), key=(DO, V43.OFF, V43.RULES_).index)
    C = [dict(id=f"c{i + 1}", kind=r["kind"], said=r["said"], right=r["right"]) for i, r in enumerate(C)]
    R = [dict(id=f"r{a}", round=a, date=b, what=c, result=d) for a, b, c, d in MORE_ROUNDS] + [dict(r) for r in rows("results_site_v44", "rounds.csv")]
    for x in C:
        numbers_known(x["said"] + " " + x["right"])
    for x in R:
        numbers_known(x["what"] + " " + x["result"])
    seen = [int(v) for x in R for v in (lambda a: range(int(a[0]), int(a[-1]) + 1))(x["round"].split("-"))]
    assert sorted(seen) == list(range(1, 70)), "every round once"
    return C, R


def closed_days():
    V44.TODAY = dt.date(2026, 12, 30)
    out = V44.closed_days()
    for r in out:
        a = "Only the overnight trade of the evening before, out at 6:30 AM. No drive, no first hour"
        if r["do"].startswith(a):
            d = dt.date.fromisoformat(r["id"])
            r["do"] = ("Nothing. An evaluation skips the evening before a Thursday too" if d.weekday() == 3 or d.weekday() == 4 and d.day <= 7 else
                       "A funded 25K: nothing. An evaluation: only its overnight trade of the evening before, out at 6:30 AM" + r["do"][len(a):])
    assert out[0]["id"] == "2027-01-01" and [r["id"] for r in out if r["do"].startswith("Nothing. ")] == ["2027-11-25"] and sum(r["do"].startswith("A funded 25K") for r in out) == 7
    return out


# ---------------------------------------------------------------- the page
TABLES = {
    "dec30_year": ("dec30_year", "research-dec30-h", [("what", "text", "One year", N), ("early_days", "num", "2019 to 2022: sessions to payout 2", ""), ("early_usd", "usd", "Average", ""), ("early_loses_pct", "pct", "Ends below zero", ""),
                                                      ("late_days", "num", "2022 to 2026: sessions to payout 2", ""), ("late_usd", "usd", "Average", ""), ("late_loses_pct", "pct", "Ends below zero", "")], dict(strong="now")),
    "dec30_closer": ("dec30_closer", "research-closer-h", [("years", "text", "Years", N), ("days", "text", "Sessions to payout 2", ""), ("now_usd", "usd", "Average, no trade", ""), ("closer_usd", "usd", "Average, closer stop", ""),
                                                           ("more", "text", "Difference", ""), ("loses", "text", "Ends below zero", "")], {}),
}
LEDE_OLD, LEDE_NEW = "Renewed on Dec 23 2026.", "Renewed on Dec 30 2026."
EDITS = [
    (LEDE_OLD, LEDE_NEW),
    ("<p>Taken on Dec 23 2026, from the top of each page to the bottom.", "<p>From the top of each page to the bottom, taken on Dec 23 2026; Today, Your plan, Indicator and Research again on Dec 30."),
    ("The indicator is v2.8 since Dec 23, and in your Lucid accounts its trades are the same as in v2.7.6.", "The indicator is v2.8.1 since Dec 30, and in your Lucid accounts its trades are the same as in v2.7.6."),
    ("These are odds, not promises.</p>\n</div>\n<div class=\"onr-tiles\" id=\"go-figures\"", 'These are odds, not promises. Funded accounts still take the 3:10 PM trade in these figures. Without it at the 25K, as you trade since Dec 30, the average is 7 to 13% higher '
     '(<a href="#research-dec30">Dec 30</a>).</p>\n</div>\n<div class="onr-tiles" id="go-figures"'),
]


def script():
    js = open(os.path.join(OLD, "app.js"), encoding="utf-8").read()
    for k in ("L25: { mll: 1000, cap: 600, fmax: 10, target: 1250, cons: 0.4, ecap: 600, emax: 20 }", "T25: { mll: 1000, cap: 500, fmax: 6, target: 2000, cons: 0.5, ecap: 500, emax: 20 }"):
        js = swap(js, k, k[:-2] + ", skip: 1 }")                         # a funded 25K doesn't take the overnight trade
    js = swap(js, "return { adr: adr, m: m, n: n, room: room, en: en,", "return { adr: adr, m: m, n: n, room: room, skip: a.skip, en: en,")
    js = swap(js, "if (i === 0 && !signal || i === 1 && !drive) return '–';\n", "if (i === 0 && !signal || i === 1 && !drive) return '–';\nif (i === 0 && f.skip) return 'skipped';\n")
    return swap(js, "(/^(no room|–)$/.test(c[r.i]) ? ' onr-dim' : '')", "(/^(no room|skipped|–)$/.test(c[r.i]) ? ' onr-dim' : '')")


def whole(html):
    """site_v44's checks of the finished page"""
    ids = re.findall(r'\sid="([^"]+)"', html)
    assert len(ids) == len(set(ids)), sorted({x for x in ids if ids.count(x) > 1})
    want = set(re.findall(r'href="#([^"]+)"', html)) | {x for v in re.findall(r'aria-(?:labelledby|controls)="([^"]+)"', html) for x in v.split()} | set(re.findall(r'<label [^>]*for="([^"]+)"', html))
    assert want <= set(ids), sorted(want - set(ids))
    assert html.count("<section") == html.count("</section>") == len(V44.TABS)
    for tag in ("div", "p", "ul", "ol", "li", "details", "figure", "table", "thead", "tbody", "select", "span", "a", "b", "h2", "h3", "h4", "pre", "button", "label", "summary"):
        assert len(re.findall(rf"<{tag}[ >]", html)) == html.count(f"</{tag}>"), tag
    words = re.sub(r"<[^>]+>", " ", html)
    for bad in ("TODO", "XXX", "  ,", "—</b>—", "[[", "{{", "<!--T:"):
        assert bad not in words, bad


def pictures():
    """the Pictures page's list: v44's, with the pages that were taken again (made by site_pictures.py)"""
    p = os.path.join(PARTS, "pictures.csv")
    out = [dict(r) for r in csv.DictReader(open(p if os.path.exists(p) else os.path.join(OLDPARTS, "pictures.csv"), encoding="utf-8"))]
    if not os.path.exists(p):
        print("OLD PICTURES: don't publish this build")
    names, seen = dict(V44.TABS), []
    for r in out:
        assert names[r["page"]] == r["name"] and re.fullmatch(r"/_blob/[0-9a-f]{32}", r["picture"]) and re.fullmatch(r"/_blob/[0-9a-f]{32}", r["small"]), r
        if (r["view"], r["page"]) not in seen:
            seen.append((r["view"], r["page"]))
    assert seen == [(v, p) for v in V44.VIEWS for p, _ in V44.TABS if p != "pictures"], "a page or a view has no picture"
    for v, q in seen:
        mine = [r for r in out if (r["view"], r["page"]) == (v, q)]
        assert [int(r["part"]) for r in mine] == list(range(1, len(mine) + 1)) and all(int(r["parts"]) == len(mine) for r in mine) and len({r["taken"] for r in mine}) == 1, (v, q)
    if os.path.exists(p):
        assert {(r["page"], r["taken"]) for r in out} == {(q, "Dec 30 2026" if q in ("today", "plan", "indicator", "research") else "Dec 23 2026") for q, _ in V44.TABS if q != "pictures"}
    assert len({r["id"] for r in out}) == len({r["picture"] for r in out} | {r["small"] for r in out}) // 2 == len(out)
    return out


def texts_known():
    """the numbers in the changed parts' hand-written words stand in the README"""
    clock = {"2019", "2022", "2026", "2027"}
    for n in ("today.html", "indicator.html", "research_top.html"):
        a, b = (set(re.sub(r"<[^>]*>", "\n", x).split("\n")) for x in (part(n), part(n, new=False)))
        for line in a - b:
            s = re.sub(r"\[\[[^\[\]]+\]\]|\{\{[^{}]+\}\}", " ", line)
            for w in re.findall(r"(?<![\w.,:])\$?\d[\d,]*(?:\.\d+)?%?(?::\d\d)?", s):
                w = w.rstrip(",.")
                if w.strip("$%") in clock or re.fullmatch(r"\d{1,2}", w) or ":" in w:
                    continue
                assert re.search(rf"(?<![\d.,]){re.escape(w)}(?![\d%]|,\d|\.\d)", V44.README), (n, w, line)


def main(out, out_page):
    os.makedirs(out, exist_ok=True)
    os.makedirs(out_page, exist_ok=True)
    was = {}
    for v in ("v39", "v40", "v41", "v42", "v43", "v44"):
        for x in os.listdir(os.path.join(RES, f"results_site_{v}")):
            was[x[:-4]] = rows(f"results_site_{v}", x)
    D, code = {}, []
    D["dec22_numbers"], D["today_signals"] = today(was["dec22_numbers"])
    D["dec30_year"], D["dec30_closer"] = dec30_year(), dec30_closer()
    D["ind_inputs"], D["ind_rows"], D["indicator_code"] = ind_inputs(), ind_rows(), V44.indicator_code(code)
    assert D["indicator_code"][-1]["code"].startswith(f"|// ========== end of ONR Book {VERSION}. ")
    D["corrections"], D["rounds"] = hand_written()
    D["closed_days"] = closed_days()
    D["pictures"] = pictures()
    single = {r["id"]: r for r in code} | {"n_rounds23": dict(id="n_rounds23", value=69, unit="count", note="rounds of research since the first review (README)")}
    D["dec23_numbers"] = [dict(single.pop(r["id"], r)) for r in was["dec23_numbers"]]
    assert not single
    texts_known()
    data = {**was, **D}
    # the page: v44's, part by part
    html = open(os.path.join(OLD, "index.html"), encoding="utf-8").read()
    old_parts = {n: V44.expand(part(n, new=False), was) for n in ("today.html", "indicator.html", "research_top.html")}
    V44.TABLES.update(TABLES)
    cols = V43.TABLES["today_signals"]
    assert cols[2][-1] == ("funded", "text", "Your funded 25K", L)
    V43.TABLES["today_signals"] = (cols[0], cols[1], cols[2][:-1] + [("funded", "text", "An evaluation", L)], cols[3])
    for n, o in old_parts.items():
        html = swap(html, o, V44.expand(part(n), data))
    for a, b in EDITS:
        html = swap(html, a, b)
    whole(html)
    js, css = script(), open(os.path.join(OLD, "onr.css"), encoding="utf-8").read()
    for name, (src, label, c, o) in TABLES.items():
        assert all(x[0] in D[src][0] for x in c) and html.count(f'data-source="{src}" data-row-key="id" aria-labelledby="{label}"') == 1, name
        assert set(o.get("strong", "").split()) <= {str(r["id"]) for r in D[src]}, name
    for src in ("dec22_numbers", "dec23_numbers"):                       # every single figure on the page exists
        used = set(re.findall(rf'data-source="{src}" data-field="value" data-where="id=([^"]+)"', html))
        assert used <= {str(r["id"]) for r in data[src]}, used
        print(f"{src}: not shown any more: {', '.join(sorted({str(r['id']) for r in data[src]} - used)) or 'none'}")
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
    same = [k for k in D if k in was and [{a: str(b) for a, b in r.items()} for r in D[k]] == was[k]]
    print(f"wrote {len(D)} data files ({sum(len(r) for r in D.values()):,} rows) to {out} and the page ({len(html.encode()):,} bytes) to {out_page}; unchanged data: {', '.join(same) or 'none'}; every check passed")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
