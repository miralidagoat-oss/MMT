#!/usr/bin/env python3
"""Website v46 (Dec 30 2026, evening): the closer stop of round 69 on a funded Lucid 25K and the indicator v2.9 with its whole code.

usage: ONR_OD_K=0.05 python3 -I site_v46.py OUT_DIR PAGE_DIR
  OUT_DIR   the changed data files (results_mnq_dec2/results_site_v46)
  PAGE_DIR  the page (site_v46): v45's committed index.html, app.js and onr.css with the changes below
The changed parts' words are in site_v46_parts/*.html, with v44's marks ([[x|unit]] bold, {{x|unit}} plain, <!--T:name--> a table).

It starts from the committed site_v45 and its data (site_v45.py itself needs the indicator and the README of its hour). Checks (asserted before anything is written):
  - every old part stands on v45's page exactly once, and every old sentence replaced stood there exactly once;
  - each figure is read from a result file; today's distances and the funded account's figures equal the README's typed ones;
  - the numbers in the hand-written texts all stand in the README;
  - the names of the inputs and of the panel's rows are the ones in the indicator's code, and the code on the page is that file, character by character.
"""
import csv
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import site_v41 as V41  # noqa: E402
import site_v43 as V43  # noqa: E402
import site_v44 as V44  # noqa: E402
import site_v45 as V45  # noqa: E402
from site_v43 import DO, L, RES, need, numbers_known, only, rh, rows, swap, text  # noqa: E402

PARTS, OLDPARTS, OLD = (os.path.join(HERE, x) for x in ("site_v46_parts", "site_v45_parts", "site_v45"))
CODE, VERSION = V44.CODE, "v2.9"
CHANGED_PARTS = ("today.html", "indicator.html", "research_top.html")


def part(name, new=True):
    return open(os.path.join(PARTS if new else OLDPARTS, name), encoding="utf-8").read().rstrip("\n")


# ---------------------------------------------------------------- today: the drive's trigger in ticks, the first hour's stop after a drive, the funded account with the closer stop
def today(nums):
    t = text("results_audit", "today_dec30.txt")
    adr = float(re.search(r"last 14 full sessions is ([\d.]+) points", t)[1])
    first5 = math.ceil(0.05 * adr / 0.25 - 1e-9) * 0.25                     # the smallest move in ticks that is 0.05 of the range
    assert (first5 - 0.25) / adr < 0.05 <= first5 / adr
    drive, normal = 0.35 * adr, 0.25 * adr
    after = (600.0 - 2 * drive - 1.0) / 2                                  # what is left of the $600 after a drive, $1 commission off, 1 MNQ
    assert 19 <= after < normal and max(1, int(350 / adr + 0.5)) == 1
    need(f"| needs {first5:g} points; stop {rh(drive)} points = ${rh(2 * drive)}, add at +{rh(0.15 * adr)}, trail {rh(normal)} |")
    need(f"| stop {rh(normal)} points = ${rh(2 * normal)}, target {rh(0.5 * adr)}; after a drive stop {rh(after)} points = ${rh(2 * after)} |")
    f = text("results_audit", "funded_day_closer.txt")
    G = {}
    for k in ("before", "now"):
        b = f[f.index(f"\n{k}: "):]
        b = b[:b.index("\n\n")]
        G[k] = dict(all=float(re.search(r"^  all: [\d,]+ account-days; ([\d.]+) trades a day", b, flags=re.M)[1]), now=float(re.search(r"^  ADR 500-600: [\d,]+ account-days; ([\d.]+) trades a day", b, flags=re.M)[1]),
                    bad=int(re.search(r"^  ADR 500-600: .*; (\d+)% of the days lose \$300 or more", b, flags=re.M)[1]), worst=int(re.search(r"^  ADR 500-600: .*worst day -(\d+) \$", b, flags=re.M)[1]))
        m = re.search(r"no payout ([\d.]+)%, at least one ([\d.]+)%, all four ([\d.]+)%; [\d.]+ payouts, \$\d+ an account before the split \(\$(\d+) your 90%\); median life (\d+) sessions", b)
        G[k].update(never=float(m[1]), once=float(m[2]), four=float(m[3]), net=int(m[4]), life=int(m[5]))
    a, w = G["now"], G["before"]
    need(f"Over the backtest such an account took {a['all']} trades a day, and {a['now']} with a range of 500-600 points. {rh(a['once'])}% of them pay at least once, {rh(a['never'])}% never do, {rh(a['four'])}% pay all four times. "
         f"On average ${a['net']} is yours, and half are over within {a['life']} sessions.")
    need(f"Without the closer stop, on the same 1-minute bars: {w['all']:.2f} and {w['now']} trades a day, {rh(w['once'])}% paid at least once, {rh(w['four'])}% all four times, ${w['net']}, {w['life']} sessions")
    need(f"with a range of 500-600 points {a['bad']}% of the days lose $300 or more, the worst one ${a['worst']}; without the closer stop none did")
    assert w["bad"] == 0
    d, fd = "results_audit/today_dec30.txt, after the day session of Dec 30 2026: ", "results_audit/funded_day_closer.txt (no overnight trade, the closer stop): "
    was = "results_audit/funded_day_closer.txt (no overnight trade, without the closer stop): "
    new = dict(t_first5=(first5, "count", d + "points the first 5 minutes must move for a drive, in full ticks"),
               t_ib_after=(rh(after), "count", d + "the first hour's stop after a drive, points: what is left of the $600"), t_ib_after_usd=(rh(2 * after), "usd", d + "its risk at 1 MNQ"),
               f_trades_now=(a["now"], "ratio", fd + "trades a day of a funded Lucid 25K at a daily range of 500-600 points"), f_trades_all=(a["all"], "ratio", fd + "the same over the whole backtest"),
               f_trades_was=(w["now"], "ratio", was + "trades a day at 500-600 points"), f_paid=(a["once"], "pct", fd + "funded Lucid 25Ks with at least one payout"), f_paid_was=(w["once"], "pct", was + "with at least one payout"),
               f_never=(a["never"], "pct", fd + "without any"), f_four=(a["four"], "pct", fd + "with all four"), f_net=(a["net"], "usd", fd + "your 90% of the average funded account's payouts"),
               f_net_was=(w["net"], "usd", was + "your 90% of the average funded account's payouts"), f_life=(a["life"], "count", fd + "median life, sessions"))
    out = []
    for r in nums:
        v = new.pop(r["id"], None)
        assert not v or v[1] == r["unit"], r
        out.append(dict(r, value=v[0], note=v[2]) if v else dict(r))
    assert set(new) == {"t_ib_after", "t_ib_after_usd", "f_trades_was", "f_paid_was", "f_net_was"}, new
    return out + [dict(id=k, value=v[0], unit=v[1], note=v[2]) for k, v in new.items()]


# ---------------------------------------------------------------- the indicator
CLOSER_INPUT = "FUNDED Lucid 25K: closer stop when the normal one doesn't fit"
ROWS = [  # the panel's rows, top to bottom, as the code names them
    ("NO NEW PRICES", "Only when no price has come for a long time. Reload the chart, then check your trading platform"),
    ("CHART IS LATE", "Only when the chart is behind. Trade by the clock and read the prices on your trading platform. It says how far the price has to move for the drive"),
    ("Next step", "What this account does next and when, with the exact stops, holidays and half days. It only names trades the account really takes"),
    ("Last instruction", "What the last signal of this session told you to do, word for word. WAIT means that the 5 minutes aren't over yet"),
    ("Size and stops now", "Contracts, stops and targets of the next trades in points and dollars, before they come. Also the first hour's stop after a drive"),
    ("Open now", "What is open, as the chart sees it"),
    ("Action", "Yellow means: do this now. A payout, a wrong chart, an account to close"),
    ("Account", "The account these numbers are for: firm, size, how much is missing to the target, or how many payouts were taken"),
    ("Cushion / day's money", "How far the account is above its loss limit, how much all of today's stops may cost, and how much of that is used"),
    ("Today's eval trigger", "Evaluations: whether today's one trade is still free, and which one"),
    ("Next payout", "Funded accounts: the balance to ask at, how much, and how many good days are missing"),
    ("S&P stretch score", "BUY or SELL for 3:10 PM. Final from 1:30 PM on (1:40 on a late chart). A funded 25K doesn't use it"),
    ("NQ ADR (14 RTH days)", "The average daily range in points. Every stop and target is a part of it"),
    ("Live alarm", "Green, yellow or red: your live results against the backtest's"),
    ("Your plan: buy", "What to buy next, its price and the next date"),
]


def ind_inputs():
    old = {"FUNDED / LIVE: skip the overnight trade": ("50K and bigger, and LIVE: skip the overnight trade", "Off", "A funded 25K skips the 3:10 PM trade by itself. The bigger accounts take it"),
           "Trading days since your first funded account of this size": ("Trading days since your first funded account of this size", "Count them", "At the weekend. Yours starts on Dec 31 2026")}
    I = [old.get(t, (t, v, n)) for t, v, n in V44.INPUTS] + [(CLOSER_INPUT, "On", "New. A stop that is too big for what is left of the day's $600 goes closer instead of skipping the trade")]  # noqa: E741
    P = V44.pine_inputs()
    assert [a for a, _ in P] == [a for a, _, _ in I], ([a for a, _ in P], "the indicator's inputs changed")
    for v in ("40% (standard)", "Wide x1.0 (recommended)", "Close after the 4th payout (recommended)", "Standard (recommended)", "Auto (ADR-normalised)", "CME_MINI:ES1!", "Start: no payout yet"):
        assert f'("{v}", ' in CODE, v                                      # the inputs' own defaults
    assert 'skipBig = input.bool(false, ' in CODE and f'closerOn = input.bool(true, "{CLOSER_INPUT}"' in CODE
    groups = list(dict.fromkeys(g for _, g in P))                          # TradingView shows a group's inputs together
    z = sorted(zip(P, I), key=lambda x: groups.index(x[0][1]))
    return [dict(id=f"i{k + 1}", group=g, input=t, value=v, note=n) for k, ((t, g), (_, v, n)) in enumerate(z)]


def ind_rows():
    body = CODE[CODE.index(f'f_row(0, "ONR Book {VERSION}"'):CODE.index("// ---------- last 30 trades")]
    named = []
    for m in re.finditer(r"f_row\((\d+), ([^,]+), ", body):
        named += re.findall(r'"([^"]+)"', m[2]) or [m[2]]
    assert [x if x != "alarmHead" else "Live alarm" for x in named] == [f"ONR Book {VERSION}"] + [a for a, _ in ROWS], named
    assert 'string alarmHead = "Live alarm"' in CODE
    return [dict(id=f"p{k + 1}", row=a, says=b) for k, (a, b) in enumerate(ROWS)]


def indicator_code(nums):
    """as site_v44.py: the whole file, a line a row, with a sign in front; and the sum that the page works out again"""
    ls = CODE.split("\n")
    assert ls[-1] == "" and all(ord(c) < 128 for c in CODE) and "\t" not in CODE and "\r" not in CODE
    ls = ls[:-1]
    assert ls[-1].startswith(f"// ========== end of ONR Book {VERSION}. ") and ls[0].startswith("//@version=") and not any(x != x.rstrip() for x in ls)
    check = 0
    for c in CODE:
        check = (check * 31 + ord(c)) % 4294967296
    nums += [dict(id="code_lines", value=len(ls), unit="count", note="indicators/onr_book.pine: lines"),
             dict(id="code_chars", value=len(CODE), unit="count", note="indicators/onr_book.pine: characters"),
             dict(id="code_check", value=check, unit="count", note="indicators/onr_book.pine: a check sum over all characters (times 31, plus the character's number, modulo 2^32); the page works it out again")]
    return [dict(id=k + 1, code="|" + x) for k, x in enumerate(ls)]


def alarm_now():
    out = []
    for r in rows("results_ind29", "alarm_bands.csv"):
        out.append(dict(id=f"{r['account']}:{r['trading_days']}", account=f"{r['account']}, one funded account", trading_days=int(r["trading_days"]), typical_usd=int(r["middle"]), yellow_usd=int(r["yellow"]), red_usd=int(r["red"])))
    assert len(out) == 55 and len({x["account"] for x in out}) == 11
    lv = CODE[CODE.index("f_bands() =>"):CODE.index("// row = 0 the middle")]
    names = {"Lucid 25K": 0, "Topstep 25K Static": 1}
    arrays = re.findall(r"array\.from\(([^)]*)\)", lv)
    for name, k in names.items():                                          # the two new lines are the code's first two
        mine = [r for r in out if r["account"].startswith(name + ",")]
        assert [float(x) for x in arrays[k].split(",")] == [float(r[c]) for c in ("typical_usd", "yellow_usd", "red_usd") for r in mine], name
    assert all(re.search(rf"(?<![\d.]){v}\.0(?!\d)", lv) for r in out for v in (r["typical_usd"], r["yellow_usd"], r["red_usd"])), "the alarm's levels in the code are others"
    return out


# ---------------------------------------------------------------- hand-written tables
CHANGED = {  # corrections of v45 that say something else now
    "Put a buy and a sell stop at the first hour's edges every funded day": "Both sides only when there was no drive. After a drive only the drive's side, in a funded Lucid 25K with a closer stop if the day's $600 is short",
    "The funded account takes the drive on every drive day, and the first hour too": "Both were right for the signals, not for the money: above a range of 500 points only one fitted. Since v2.9 the first hour gets a closer stop instead",
}
MORE_CORRECTIONS = [
    (DO, "In a funded Lucid 25K place the 7:30 orders only without a drive (at a range above 500 points, until Dec 30)", "After a drive too: on its side, with a closer stop, 115 points at the range after Dec 30 (round 69)"),
    (DO, "The panel's trigger for the drive (until v2.8.1): 26.25 points", "26.50 at that range. It was rounded down, and a move of exactly 26.25 is no signal. v2.9 shows the next full tick"),
]
CLOSER_ROUND = "It passes: 10 to 14% more in a year, and fewer histories below zero. In your funded Lucid 25K since v2.9"


def hand_written():
    C = [dict(r) for r in rows("results_site_v45", "corrections.csv")]
    for a, b in CHANGED.items():
        only([r for r in C if r["said"] == a], a)["right"] = b
    C = [dict(kind=k, said=a, right=b) for k, a, b in MORE_CORRECTIONS] + C
    assert [r["kind"] for r in C] == sorted((r["kind"] for r in C), key=(DO, V43.OFF, V43.RULES_).index)
    C = [dict(id=f"c{i + 1}", kind=r["kind"], said=r["said"], right=r["right"]) for i, r in enumerate(C)]
    R = [dict(r) for r in rows("results_site_v45", "rounds.csv")]
    assert R[0]["id"] == "r69" and "it waits for your word" in R[0]["result"]
    R[0]["result"] = CLOSER_ROUND
    for x in C:
        numbers_known(x["said"] + " " + x["right"])
    for x in R:
        numbers_known(x["what"] + " " + x["result"])
    return C, R


# ---------------------------------------------------------------- the page
EDITS = [
    ("The indicator is v2.8.1 since Dec 30, and in your Lucid accounts its trades are the same as in v2.7.6.",
     "The indicator is v2.9 since Dec 30. A funded 25K trades differently with it: no 3:10 PM trade, and at Lucid a closer stop. The other Lucid accounts trade as in v2.7.6."),
    ('Funded accounts still take the 3:10 PM trade in these figures. Without it at the 25K, as you trade since Dec 30, the average is 7 to 13% higher (<a href="#research-dec30">Dec 30</a>).',
     'Funded accounts still take the 3:10 PM trade in these figures, without the closer stop. Without the trade, as your 25K does since Dec 30, the average is 7 to 13% higher (<a href="#research-dec30">Dec 30</a>). '
     "What the closer stop adds over 3 years isn't measured, only over one."),
]


def script():
    js = open(os.path.join(OLD, "app.js"), encoding="utf-8").read()
    k = "L25: { mll: 1000, cap: 600, fmax: 10, target: 1250, cons: 0.4, ecap: 600, emax: 20, skip: 1 }"
    js = swap(js, k, k[:-2] + ", closer: 1 }")                             # a funded Lucid 25K: a stop that doesn't fit goes closer, down to a cushion of $50 (round 69)
    js = swap(js, "var room = cushion < 200 * m ? 0 : Math.min(a.cap, cushion - 10 * m);", "var least = (a.closer ? 50 : 200) * m, room = cushion < least ? 0 : Math.min(a.cap, cushion - 10 * m);")
    js = swap(js, "return { adr: adr, m: m, n: n, room: room, skip: a.skip, en: en,", "return { adr: adr, m: m, n: n, room: room, least: least, skip: a.skip, closer: a.closer, en: en,")
    js = swap(js, "'none, the cushion is under ' + money(200 * f.m)", "'none, the cushion is under ' + money(f.least)")
    js = swap(js, "if (used + g.risk > f.room) return 'no room';\nused += g.risk;\nreturn i < 2 ? 'trade' : drive ? \"the drive's side\" : 'both sides';\n",
              "var what = i < 2 ? 'trade' : drive ? \"the drive's side\" : 'both sides', pts = (f.room - used - f.n) / (2 * f.n);\n"
              "if (used + g.risk <= f.room) { used += g.risk; return what; }\n"
              "if (!f.closer || !(pts >= 19)) return 'no room';\n"
              "used += pts * 2 * f.n;\n"
              "return what + ', stop ' + d3.format(',.0f')(pts);\n")
    return js


def pictures():
    """the Pictures page's list: v45's, with the pages that were taken again (made by site_pictures.py)"""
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
    assert {(r["page"], r["taken"]) for r in out} == {(q, "Dec 30 2026" if q in ("today", "plan", "indicator", "research") else "Dec 23 2026") for q, _ in V44.TABS if q != "pictures"}
    assert len({r["id"] for r in out}) == len({r["picture"] for r in out} | {r["small"] for r in out}) // 2 == len(out)
    return out


def texts_known():
    """the numbers in the changed parts' hand-written words stand in the README"""
    clock = {"2019", "2022", "2026", "2027"}
    lines = [(n, line) for n in CHANGED_PARTS for a, b in [[set(re.sub(r"<[^>]*>", "\n", x).split("\n")) for x in (part(n), part(n, new=False))]] for line in a - b] + [("edit", re.sub(r"<[^>]*>", " ", b)) for _, b in EDITS]
    for n, line in lines:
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
    for v in ("v39", "v40", "v41", "v42", "v43", "v44", "v45"):
        for x in os.listdir(os.path.join(RES, f"results_site_{v}")):
            was[x[:-4]] = rows(f"results_site_{v}", x)
    D, code = {}, []
    D["dec22_numbers"] = today(was["dec22_numbers"])
    D["ind_inputs"], D["ind_rows"], D["indicator_code"], D["alarm_now"] = ind_inputs(), ind_rows(), indicator_code(code), alarm_now()
    D["corrections"], D["rounds"] = hand_written()
    D["dec30_year"] = [dict(r) for r in was["dec30_year"]]
    only([r for r in D["dec30_year"] if r["what"] == "The same without it: what you trade now"], "dec30_year")["what"] = "The same without it: your funded 25K, before the closer stop"
    D["pictures"] = pictures()
    single = {r["id"]: r for r in code}
    D["dec23_numbers"] = [dict(single.pop(r["id"], r)) for r in was["dec23_numbers"]]
    assert not single
    texts_known()
    data = {**was, **D}
    # the page: v45's, part by part, with v45's own tables
    V44.TABLES.update(V45.TABLES)
    cols = V43.TABLES["today_signals"]
    V43.TABLES["today_signals"] = (cols[0], cols[1], cols[2][:-1] + [("funded", "text", "An evaluation", L)], cols[3])
    html = open(os.path.join(OLD, "index.html"), encoding="utf-8").read()
    for n in CHANGED_PARTS:
        html = swap(html, V44.expand(part(n, new=False), was), V44.expand(part(n), data))
    for a, b in EDITS:
        html = swap(html, a, b)
    V45.whole(html)
    js, css = script(), open(os.path.join(OLD, "onr.css"), encoding="utf-8").read()
    for src in ("dec22_numbers", "dec23_numbers"):                         # every single figure on the page exists
        used = set(re.findall(rf'data-source="{src}" data-field="value" data-where="id=([^"]+)"', html))
        assert used <= {str(r["id"]) for r in data[src]}, used
        print(f"{src}: not shown any more: {', '.join(sorted({str(r['id']) for r in data[src]} - used)) or 'none'}")
    named = set(re.findall(r'data-source="(\w+)"', html)) | set(re.findall(r"dash\.data\('(\w+)'\)", js))
    assert named - {"kpis"} <= set(data) and set(D) <= named, (named - set(data), set(D) - named)
    assert len(html.encode()) < 256 * 1024 and len(js.encode()) < 256 * 1024, (len(html.encode()), len(js.encode()))
    for k, r in D.items():
        V41.write(os.path.join(out, k + ".csv"), r)
    back = "\n".join(r["code"][1:] for r in csv.DictReader(open(os.path.join(out, "indicator_code.csv"), encoding="utf-8", newline=""))) + "\n"
    assert back == CODE, "the code on the page isn't the file"
    for x, s in (("index.html", html), ("app.js", js), ("onr.css", css)):
        with open(os.path.join(out_page, x), "w", encoding="utf-8") as fh:
            fh.write(s)
    same = [k for k in D if [{a: str(b) for a, b in r.items()} for r in D[k]] == was[k]]
    print(f"wrote {len(D)} data files ({sum(len(r) for r in D.values()):,} rows) to {out} and the page ({len(html.encode()):,} bytes) to {out_page}; unchanged data: {', '.join(same) or 'none'}; every check passed")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
