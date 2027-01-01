#!/usr/bin/env python3
"""Website v48 (Dec 31 2026): a page for the friend's "ONR Morning v1": every year, month, day and trade since 2011, its accounts, the comparison with this book, its six mistakes and a copy without them.

usage: ONR_OD_K=0.05 python3 -I site_v48.py OUT_DIR PAGE_DIR WORK_DIR FIXED_FILE.pine PRIVATE_DIR
  OUT_DIR      the changed and new data files (results_mnq_dec2/results_site_v48)
  PAGE_DIR     the page (site_v48): v47's committed files with the new page, and index_packed.html, the same page with tighter quotes, which is what is published (a file there may hold 256 KB)
  WORK_DIR     r70_years.py's: am_recent.csv, the last 60 trades with their prices
  PRIVATE_DIR  gets the data files that are only on the website: am_recent (prices) and am_code (the friend's indicator, fixed; not ours to publish)
It starts from the committed site_v47 and its data. Checks (asserted before anything is written): every figure comes from a result file, the numbers in the hand-written texts stand in the README, the tables add up, every old
sentence replaced stood on the page exactly once, nothing else on the page changes, and the code on the page is the file, character by character."""
import csv
import html as H
import json
import os
import re
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import site_v41 as V41  # noqa: E402
import site_v44 as V44  # noqa: E402
import site_v45 as V45  # noqa: E402
import site_v43 as V43  # noqa: E402
from site_v43 import K, N, RES, V, numbers_known, rows, swap, text  # noqa: E402

PARTS, OLDPARTS, OLD = (os.path.join(HERE, x) for x in ("site_v48_parts", "site_v47_parts", "site_v47"))
Y = os.path.join(RES, "results_r70", "years")
V44.TABS.insert(3, ("morning", "ONR Morning"))
LIMIT = 256 * 1024
us = lambda v: "" if v == "" else str(round(float(v)))                       # noqa: E731

TABLES = {
    "am_years": ("am_years", "am-years-h", [("year", "text", "Year", ""), ("funded_usd", "usd", "ONR Morning", ""), ("book_usd", "usd", "Your plan", ""), ("trades", "num", "Trades", ""), ("won", "num", "Won", ""), ("even", "num", "Even", ""), ("lost", "num", "Lost", ""),
                                            ("usd_635", "usd", "6:35 trade", ""), ("usd_730", "usd", "7:30 order", ""), ("deepest_drop_usd", "usd", "Deepest drop", ""), ("eval_usd", "usd", "As an evaluation", ""), ("days", "num", "Days", ""), ("nasdaq", "num", "Nasdaq-100 then", "")],
                 dict(strong="All")),
    "am_accounts": ("am_accounts", "am-accounts-h", [("year", "text", "Started in", ""), ("year_usd", "usd", "A year of buying", ""), ("book_year_usd", "usd", "Your plan", ""), ("year_loss_pct", "pct", "Such years below zero", ""), ("book_year_loss_pct", "pct", "Your plan", ""),
                                                     ("pass_pct", "pct", "Evaluations that pass", ""), ("book_pass_pct", "pct", "Your plan", ""), ("paid_pct", "pct", "Funded that pay", ""), ("book_paid_pct", "pct", "Your plan", ""), ("yours_usd", "usd", "To you from each", ""),
                                                     ("book_yours_usd", "usd", "Your plan", ""), ("pass_days", "num", "Sessions to pass", ""), ("payouts", "dec2", "Payouts of each", "")], dict(strong="All")),
    "am_months": ("am_months", "am-months-h", [("month", "text", "Month", ""), ("funded_usd", "usd", "ONR Morning", ""), ("book_usd", "usd", "Your plan", ""), ("trades", "num", "Trades", ""), ("days", "num", "Days", ""), ("eval_usd", "usd", "As an evaluation", ""),
                                               ("running_usd", "usd", "ONR Morning, running total", ""), ("book_running_usd", "usd", "Your plan, running total", "")], dict(scroll=True)),
    "am_types": ("am_types", "am-types-h", [("ended", "text", "How it ended", N), ("trades", "num", "Trades", ""), ("share_pct", "pct", "Share", ""), ("average_usd", "usd", "Average", ""), ("total_usd", "usd", "In all", "")], dict(group="trade")),
    "am_splits": ("am_splits", "am-splits-h", [("label", "text", "Days or trades", N), ("days", "num", "Days", ""), ("trades", "num", "Trades", ""), ("won_pct", "pct", "Won", ""), ("even_pct", "pct", "Even", ""), ("lost_pct", "pct", "Lost", ""), ("trade_usd", "usd", "Average trade", ""),
                                               ("day_usd", "usd", "Average day", ""), ("bad_days_pct", "pct", "Days that lose $300", ""), ("total_usd", "usd", "In all", "")], dict(group="kind")),
    "am_compare": ("am_compare", "am-compare-h", [("period", "text", "Period", N), ("book_usd", "usd", "Your plan", ""), ("book_loss_pct", "pct", "Ends below zero", ""), ("am_usd", "usd", "ONR Morning v1", ""), ("am_loss_pct", "pct", "Ends below zero", ""),
                                                  ("difference", "text", "Difference", ""), ("only_evals", "text", "Only in the evaluations", ""), ("only_funded", "text", "Only in the funded accounts", "")], {}),
    "am_late": ("am_late", "am-late-h", [("late", "text", "The stop is moved", N), ("am_early_usd", "usd", "ONR Morning, 2019 to 2022", ""), ("am_late_usd", "usd", "2022 to 2026", ""), ("book_early_usd", "usd", "Your plan, 2019 to 2022", ""), ("book_late_usd", "usd", "2022 to 2026", "")], {}),
    "am_mistakes": ("am_mistakes", "am-mistakes-h", [("wrong", "text", "What was wrong", N), ("often", "text", "How often", V), ("now", "text", "In the fixed copy", V)], dict(pairs=True)),
    "am_recent": ("am_recent", "am-recent-h", [("date", "text", "Date", ""), ("trade", "text", "Trade", ""), ("side", "text", "Side", ""), ("usd", "usd", "Result", ""), ("ended", "text", "How it ended", K), ("time_in", "text", "In", ""), ("entry", "text", "Entry", ""),
                                               ("stop", "text", "First stop", ""), ("target", "text", "Take-profit", ""), ("time_out", "text", "Out", ""), ("exit", "text", "Exit", "")], dict(scroll=True)),
}
MISTAKES = [
    ("An alert could get lost: when the stop had to move just before 7:30, the 7:30 message replaced \"MOVE THE STOP TO YOUR ENTRY\"", "18 of 1,268 times on a 5-minute chart, 1 of 1,269 on a 1-minute chart", "Both messages are shown, in the alert and in the panel's top line"),
    ("Words and code said different things: with the price already back behind your entry, the text said leave the stop, the code got out", "117 of 1,498 trades on a 5-minute chart, 19 of 1,497 on a 1-minute chart", "The text says what the code and this backtest do: close the trade at the market price"),
    ("Good Friday was a normal trading day", "Once a year, next on March 26 2027", "It is a closed day"),
    ("It also ran on 2, 3 and 4 minute charts, with other trades", "Another 6:35 signal on 407 of 1,961 days, on a 4-minute chart on 853", "Only 1 and 5 minutes work. On any other chart it says so and shows no trades"),
    ("A balance typed in between the two trades counted the morning's loss twice", "With $700 of room the 7:30 order disappeared on 6 of 22 such days", "Its settings say when to type: after 1:00 PM"),
    ("It didn't notice a late chart", "All the time with TradingView's free data, which is 10 minutes late", "The top line and the alerts say how many minutes"),
]
EDITS = [
    ("the prop firms, and every test behind it. Renewed on Dec 30 2026. Start with", 'your friend\'s <a href="#morning">ONR Morning</a>, the prop firms, and every test behind it. Renewed on Dec 31 2026. Start with'),
    ('<div class="onr-block" id="research-dec30">\n', '<div class="onr-block" id="research-dec31">\n<h3>Dec 31: your friend\'s ONR Morning v1</h3>\n<p>The simple plan of Dec 30 is an indicator now. In a year at your pace it made 22 to 38% less than your plan, '
     'so it misses the rule written down before the run (round 70), and nothing changes. <a href="#morning">Every year, every trade and a fixed copy</a>.</p>\n</div>\n<div class="onr-block" id="research-dec30">\n'),
]
EDITS.append(("taken on Dec 23 2026; Today, Your plan, Indicator and Research again on Dec 30. Click one", "taken on Dec 31 2026. Click one"))
EDITS += [  # the user saved v2.9 in TradingView on Dec 30 without an error
    ("<p><b>One thing I can't test:</b> TradingView's own compiler only runs inside TradingView. If the editor shows a red line, copy its text to me and keep the old version until I have fixed it. It only lacks the closer stop: with it, skip "
     "the 7:30 orders after a drive as before.</p>", "<p><b>TradingView took this version without an error</b> when you saved it on Dec 30. If the editor ever shows a red line, copy its text to me.</p>"),
    ("<li><b>Not checked:</b> TradingView's own compiler.</li>", "<li><b>TradingView's own compiler</b> took it when you saved it on Dec 30.</li>"),
]
ROUND = dict(id="r70", round="70", date="Dec 31", what="Your friend's ONR Morning v1 in Lucid 25Ks", result="It misses the rule: 22 to 38% less in a year than your plan. Every year since 2011 is on its own page")


def have(name):
    return list(csv.DictReader(open(os.path.join(Y, name + ".csv"), encoding="utf-8")))


def whole(rs, keep=(), drop=()):
    """dollars in whole ones for the tables"""
    return [{k: us(v) if k.endswith("usd") or k.startswith("usd_") and k not in keep else v for k, v in r.items() if k not in drop} for r in rs]


def cell(name, row, field):
    """a figure of round 70's tables: average money or the share of histories below zero"""
    ln = [x for x in text("results_r70", name + ".txt").split("\n") if x.startswith("  " + row.ljust(26))]
    f = ln[0][28:].split()
    return int(f[3].replace(",", "")) if field == "usd" else float(f[4][:-1])


def figures(code):
    F = have("numbers")
    got = {r["id"]: r["value"] for r in F}

    def add(i, v, unit, note):
        F.append(dict(id=i, value=v, unit=unit, note=note))
    add("years_behind", int(got["years"]) - int(got["years_ahead"]), "count", "years in which this book's funded 25K made more")
    for i in ("best_month", "worst_month"):
        add(i + "_name", date.fromisoformat(got[i] + "-01").strftime("%B %Y"), "raw", "that month in words")
    add("no310_early", cell("judged0", "NOW without 3:10 PM", "usd"), "usd", "results_r70/judged0.txt: this book without the 3:10 PM trade, one year, Dec 2019 - Nov 2022")
    add("no310_late", cell("judged2", "NOW without 3:10 PM", "usd"), "usd", "results_r70/judged2.txt: the same, Dec 2022 - Nov 2026")
    check = 0
    for c in code:
        check = (check * 31 + ord(c)) % 4294967296
    add("code_lines", code.count("\n"), "count", "the fixed copy: lines")
    add("code_chars", len(code), "count", "the fixed copy: characters")
    add("code_check", check, "count", "the fixed copy: a check sum over all characters; the page works it out again")
    for r in F:
        if r["unit"] in ("usd", "count") and re.fullmatch(r"-?\d+\.0", str(r["value"])):
            r["value"] = str(r["value"])[:-2]
    return F


def compare():
    out = []
    for name, label in (("judged0", "Dec 2019 to Nov 2022"), ("judged1", "the same, a quarter gone"), ("judged2", "Dec 2022 to Nov 2026"), ("judged3", "the same, a quarter gone"), ("old1", "2014 to Nov 2019"), ("old0", "Mar 2011 to 2013")):
        a = {w: cell(name, w, "usd") for w in ("NOW", "MORNING", "MORNING-E", "MORNING-F")}
        part = lambda w: f"{100 * (a[w] / a['NOW'] - 1):+.0f}%".replace("-", "−")                    # noqa: E731
        out.append(dict(id=name, period=label, book_usd=a["NOW"], book_loss_pct=cell(name, "NOW", "pct"), am_usd=a["MORNING"], am_loss_pct=cell(name, "MORNING", "pct"), difference=part("MORNING"), only_evals=part("MORNING-E"), only_funded=part("MORNING-F")))
    return out


def late():
    def rows_of(name):
        t = text("results_r70", name + ".txt")
        i = t.index("  this book, both stops")
        g = lambda s, w: int(next(x for x in s.split("\n") if x.startswith("  " + w.ljust(26)))[28:].split()[3].replace(",", ""))                                          # noqa: E731
        return [(g(t[:i], w), g(t[i:], w)) for w in ("at once, only when ahead", "1 minute late", "2 minutes late", "5 minutes late", "10 minutes late", "never moved")]
    return [dict(id=f"l{k}", late=w, am_early_usd=a[0], am_late_usd=b[0], book_early_usd=a[1], book_late_usd=b[1])
            for k, (w, a, b) in enumerate(zip(("at once", "1 minute late", "2 minutes late", "5 minutes late", "10 minutes late", "never"), rows_of("late0"), rows_of("late1")))]


def pictures():
    p = os.path.join(PARTS, "pictures.csv")
    out = [dict(r) for r in csv.DictReader(open(p if os.path.exists(p) else os.path.join(OLDPARTS, "pictures.csv"), encoding="utf-8"))]
    if not os.path.exists(p):
        print("OLD PICTURES: don't publish this build")
        return out
    seen = list(dict.fromkeys((r["view"], r["page"]) for r in out))
    assert seen == [(v, q) for v in V44.VIEWS for q, _ in V44.TABS if q != "pictures"], "a page or a view has no picture"
    names = dict(V44.TABS)
    for v, q in seen:
        mine = [r for r in out if (r["view"], r["page"]) == (v, q)]
        assert [int(r["part"]) for r in mine] == list(range(1, len(mine) + 1)) and all(int(r["parts"]) == len(mine) and r["name"] == names[q] and re.fullmatch(r"/_blob/[0-9a-f]{32}", r["picture"]) and re.fullmatch(r"/_blob/[0-9a-f]{32}", r["small"]) for r in mine), (v, q)
    assert len({r["id"] for r in out}) == len({r["picture"] for r in out} | {r["small"] for r in out}) // 2 == len(out)
    return out


BLOCK = r"/?(?:section|div|h2|h3|h4|p|ul|ol|li|table|thead|tbody|tr|figure|details|summary)\b"


def unbroken(s):
    """without the line breaks between two blocks, where a browser shows nothing"""
    return re.sub(rf"(<{BLOCK}[^<>]*>)\n(?=<{BLOCK})", r"\1", s)


def pack(s):
    """the same page in fewer bytes, because a stored file holds 256 KB at most: no line breaks between blocks, attributes in single quotes or none, and without the end tags that HTML lets a page leave out (th, li, option).
    A browser builds the same page from it: site_v48_same.js"""
    s = unbroken(s)
    s = re.sub(r"</th>(?=<th[ >]|</tr>)|</li>(?=<li[ >]|</[uo]l>)|</option>(?=<option|</select>)", "", s)

    def one(m):
        k, v = m[1], m[2]
        return f"{k}={v}" if re.fullmatch(r"[A-Za-z0-9_\-.:#%,;+()&]+", v) else f"{k}='{v}'" if "'" not in v else m[0]
    return re.sub(r"<[a-zA-Z][^<>]*>", lambda m: re.sub(r'(\s[a-zA-Z_:][-a-zA-Z0-9_:.]*)="([^"]*)"', one, m[0]), s)


def main(out, out_page, work, fixed, private):
    for d in (out, out_page, private):
        os.makedirs(d, exist_ok=True)
    was = {}
    for v in ("v39", "v40", "v41", "v42", "v43", "v44", "v45", "v46", "v47"):
        for x in os.listdir(os.path.join(RES, f"results_site_{v}")):
            was[x[:-4]] = rows(f"results_site_{v}", x)
    code = open(fixed, encoding="utf-8").read()
    ls = code.split("\n")
    assert ls[-1] == "" and ls[0] == "//@version=6" and "end of ONR Morning v1 fixed" in ls[-2] and all(ord(c) < 128 for c in code) and "\t" not in code and not any(x != x.rstrip() for x in ls)
    D, P = {}, {}
    D["am_numbers"] = figures(code)
    yr, ac, mo = have("years"), have("accounts"), have("months")
    D["am_years"] = [dict(id=r["year"], **r) for r in whole(yr, drop=("period",))]
    D["am_accounts"] = [dict(id=r["year"], **r) for r in whole(ac)]
    D["am_months"] = [dict(id=r["month"], **r) for r in whole(mo)]
    called = {"6:35 AM": "6:35 trade", "7:30 AM": "7:30 order"}
    D["am_days"] = [dict(date=r["date"], funded_usd=us(r["funded_usd"]), running_usd=us(r["running_usd"]), book_usd=us(r["book_usd"]), book_running_usd=us(r["book_running_usd"])) for r in have("days")]
    D["am_trades"] = [dict(r, trade=called[r["trade"]]) for r in have("trades")]
    D["am_types"], D["am_splits"] = [dict(r, trade=called[r["trade"]]) for r in whole(have("types"))], whole(have("splits"))
    D["am_compare"], D["am_late"] = compare(), late()
    D["am_mistakes"] = [dict(id=f"m{k + 1}", wrong=a, often=b, now=c) for k, (a, b, c) in enumerate(MISTAKES)]
    P["am_recent"] = [dict(r, trade=called[r["trade"]]) for r in csv.DictReader(open(os.path.join(work, "am_recent.csv"), encoding="utf-8"))]
    P["am_code"] = [dict(id=k + 1, code="|" + x) for k, x in enumerate(ls[:-1])]
    D["rounds"] = [ROUND] + [dict(r) for r in was["rounds"]]
    D["pictures"] = pictures()
    # the tables add up, and the parts are all there
    n = lambda rs, k: sum(float(r[k]) for r in rs)                            # noqa: E731
    assert len(yr) == 17 and yr[-1]["year"] == "All" and len(mo) == 192 and len(P["am_recent"]) == 60 and len(D["am_days"]) == int(yr[-1]["days"]) and len(D["am_trades"]) == int(yr[-1]["trades"])
    for k in ("days", "trades", "won", "even", "lost", "usd_635", "usd_730", "funded_usd", "eval_usd", "book_usd"):
        assert abs(n(yr[:-1], k) - float(yr[-1][k])) < 0.2, k
    for r in yr[:-1]:
        m, t = [x for x in mo if x["month"][:4] == r["year"]], [x for x in D["am_trades"] if x["date"][:4] == r["year"]]
        assert abs(n(m, "funded_usd") - float(r["funded_usd"])) < 0.2 and abs(n(m, "book_usd") - float(r["book_usd"])) < 0.2 and len(t) == int(r["trades"]) == int(r["won"]) + int(r["even"]) + int(r["lost"]) == int(r["trades_635"]) + int(r["trades_730"]), r["year"]
        assert abs(sum(float(x["funded_usd"] or 0) for x in t) - float(r["funded_usd"])) < 0.006 * len(t) and abs(float(r["usd_635"]) + float(r["usd_730"]) - float(r["funded_usd"])) < 0.02, r["year"]
    # the page
    V44.TABLES.update(TABLES)
    data = {**was, **D, **P}
    sec = open(os.path.join(PARTS, "morning.html"), encoding="utf-8").read().rstrip("\n")
    words = re.sub(r"\[\[[^\[\]]+\]\]|\{\{[^{}]+\}\}|<!--T:\w+-->", " ", sec)
    for s in re.sub(r"<[^>]*>", "\n", words).split("\n") + [x for r in MISTAKES for x in r] + [ROUND["what"], ROUND["result"]] + [re.sub(r"<[^>]*>", " ", b) for _, b in EDITS]:
        numbers_known(re.sub(r"\b(?:20[12]\d|\d{1,2}:\d\d)\b", " ", s))
    sec = swap(sec, "@YEARS@", "".join(f"<option>{y}</option>" for y in range(2026, 2010, -1)))
    figs = {r["id"] for r in D["am_numbers"]}
    for i, u in re.findall(r"[\[{]{2}a:(\w+)\|(\w+)[\]}]{2}", sec):
        assert i in figs and u in set(V43.UNITS) | {"raw", "date", "pctf"}, (i, u)
    sec = re.sub(r"([\[{])\1a:(\w+)\|(\w+)[\]}]{2}", lambda m: f'<{"b" if m[1] == "[" else "span"} data-draw="kpi" data-source="am_numbers" data-field="value" data-where="id={m[2]}" data-unit="{m[3]}">—</{"b" if m[1] == "[" else "span"}>', sec)
    sec = swap(V44.expand(sec, data), 'class="onr-table onr-sticky1" data-source="am_accounts"', 'class="onr-table onr-sticky1 onr-wraphead" data-source="am_accounts"')
    page = open(os.path.join(OLD, "index.html"), encoding="utf-8").read()
    for a, b in EDITS:
        page = swap(page, a, b)
    tab = '<button type="button" role="tab" class="onr-tab" id="tab-firms"'
    page = swap(page, tab, '<button type="button" role="tab" class="onr-tab" id="tab-morning" aria-controls="morning" aria-selected="false" tabindex="-1">ONR Morning</button>\n' + tab)
    nxt = '<section class="onr-page" id="firms"'
    page = swap(page, nxt, sec + "\n\n" + nxt)
    V45.whole(page)
    js = open(os.path.join(OLD, "app.js"), encoding="utf-8").read()
    js = swap(js, "})();\n// the tabs, links into other pages", open(os.path.join(PARTS, "morning.js"), encoding="utf-8").read() + "})();\n// the tabs, links into other pages")
    i, j = js.index("// the indicator's code: shown, and copied only if every character is there"), js.rindex("})();")
    js = js[:i] + open(os.path.join(PARTS, "code.js"), encoding="utf-8").read() + js[j:]
    css = swap(open(os.path.join(OLD, "onr.css"), encoding="utf-8").read(), "#code-copy {", "#code-copy, #am-code-copy {")
    css = swap(css, ".onr-longnote td:first-child", ".onr-wraphead th { white-space: normal; vertical-align: bottom; }\n.onr-longnote td:first-child")
    used = set(re.findall(r'data-source="am_numbers" data-field="value" data-where="id=([^"]+)"', page))
    assert used <= figs
    print("figures not on the page: " + ", ".join(sorted(figs - used)))
    named = set(re.findall(r'data-source="(\w+)"', page)) | set(re.findall(r"dash\.data\('(\w+)'\)", js))
    assert named - {"kpis"} <= set(data) and set(D) | set(P) <= named, (named - set(data), (set(D) | set(P)) - named)
    for a, b in re.findall(r'<table [^>]*data-source="(\w+)"[^>]*>(.*?)</thead>', page, flags=re.S):
        if a in D or a in P:
            assert set(re.findall(r'data-field="(\w+)"', b)) <= set(data[a][0]), a
    tight = pack(page)
    size = lambda s: len(json.dumps(dict(text=s), ensure_ascii=False).encode())                           # noqa: E731
    assert size(tight) < LIMIT - 600 and size(js) < LIMIT and H.unescape(re.sub(r"<[^>]*>", "", tight)) == H.unescape(re.sub(r"<[^>]*>", "", unbroken(page))), size(tight)
    for k, r in {**D, **P}.items():
        V41.write(os.path.join(private if k in P else out, k + ".csv"), r)
    back = "\n".join(r["code"][1:] for r in csv.DictReader(open(os.path.join(private, "am_code.csv"), encoding="utf-8", newline=""))) + "\n"
    assert back == code, "the code on the page isn't the file"
    for x, s in (("index.html", page), ("index_packed.html", tight), ("app.js", js), ("onr.css", css)):
        with open(os.path.join(out_page, x), "w", encoding="utf-8") as fh:
            fh.write(s)
    print(f"wrote {len(D)} data files to {out}, {len(P)} to {private}, and the page to {out_page}: {size(tight):,} of {LIMIT:,} bytes stored ({size(page):,} before packing); every check passed")


if __name__ == "__main__":
    main(*sys.argv[1:6])
