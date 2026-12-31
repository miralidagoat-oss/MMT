#!/usr/bin/env python3
"""Website v47 (Dec 30 2026, night): the numbers after Dec 30 with Dec 14's session in one futures contract (README, "A data error on Dec 14 2026").

usage: ONR_OD_K=0.05 python3 -I site_v47.py OUT_DIR PAGE_DIR
  OUT_DIR   the changed data files (results_mnq_dec2/results_site_v47): dec22_numbers, today_signals, corrections, pictures
  PAGE_DIR  the page (site_v47): v46's committed index.html, app.js and onr.css with the sentences in EDITS
It starts from the committed site_v46 and its data. Checks (asserted before anything is written): every figure is read from a result file and the distances equal the README's typed ones; every old sentence stood on
the page exactly once; the numbers in the hand-written texts stand in the README; nothing else on the page or in the data changes."""
import csv
import datetime as dt
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import account as ACC  # noqa: E402
import site_v41 as V41  # noqa: E402
import site_v43 as V43  # noqa: E402
import site_v44 as V44  # noqa: E402
import site_v45 as V45  # noqa: E402
from site_v43 import MINUS, RES, need, num, numbers_known, only, rh, rows, swap, text  # noqa: E402

PARTS, OLDPARTS, OLD = (os.path.join(HERE, x) for x in ("site_v47_parts", "site_v46_parts", "site_v46"))
WEEK = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def today(nums):
    """the changed single figures, and the last seven signals"""
    t = text("results_audit", "today_dec30.txt")
    adr = float(re.search(r"last 14 full sessions is ([\d.]+) points", t)[1])
    assert "after the session of 2026-12-30" in t and max(1, int(350 / adr + 0.5)) == 1
    first5 = math.ceil(0.05 * adr / 0.25 - 1e-9) * 0.25                     # the smallest move in ticks that is 0.05 of the range
    drive, hour = 0.35 * adr, 0.25 * adr
    after = (600.0 - 2 * drive - 1.0) / 2                                  # what is left of the $600 after a drive, $1 commission off, 1 MNQ
    assert (first5 - 0.25) / adr < 0.05 <= first5 / adr and 19 <= after < hour
    need(f"The numbers are for the average range after Dec 30: {rh(adr)} points, ${rh(2 * adr):,} on one MNQ")
    need(f"| needs {first5:g} points; stop {rh(drive)} points = ${rh(2 * drive)}, add at +{rh(0.15 * adr)}, trail {rh(hour)} |")
    need(f"| stop {rh(hour)} points = ${rh(2 * hour)}, target {rh(0.5 * adr)}; after a drive stop {rh(after)} points = ${rh(2 * after)} |")
    assert f"risk a trade: overnight ${rh(adr)}, drive ${rh(2 * drive)}, first hour (IB) ${rh(2 * hour)}" in t
    en, es, et = ACC.eval_bracket(adr, 1000.0, 0.0, 0.0, 0.4, 1.0, comm_aware=True, comm=1.0, size=25)
    sig = re.findall(r"^  (2026-12-\d\d): score ([+-][\d.]+) -> (BUY|SELL|none)(?:; range \d+, risk \$(\d+) -> (?:fits|does not fit) a fresh funded 25K; "
                     r"made ([+-][\d,.]+) at 1 MNQ \((?:stopped|out at 09:30)(?:, Yahoo)?\))?$", t, flags=re.M)
    assert len(sig) == 7 and sig[-1][0] == "2026-12-30"
    S = []
    for day, score, side, rk, won in sig:                                  # as site_v45.py
        d = dt.date.fromisoformat(day)
        assert (abs(float(score)) >= 0.7187) == (side != "none")
        e = d + dt.timedelta(days=2) if d.weekday() == 4 else d
        into = e + dt.timedelta(days=1)
        news = into.weekday() == 3 or into.weekday() == 4 and into.day <= 7
        S.append(dict(id=day, evening=f"{WEEK[e.weekday()]} {e:%b} {e.day}", score=score.replace("-", MINUS), signal=side, risk_usd=rk, made_usd=rh(num(won)) if won else "",
                      funded="no trade" if side == "none" else "skips it, news the next morning" if news else "takes it"))
    mm = rows("results_monitor", "meter.csv")
    last, tot = mm[-1], sum(float(r["book_adr_units"]) for r in mm)
    d17 = float(only([r for r in mm if r["session"] == "2026-12-17"], "Dec 17")["book_adr_units"])
    assert mm[0]["session"] == "2026-11-23" and last["session"] == "2026-12-30"
    assert f"since 2026-11-23: {len(mm)} sessions, {tot:+.2f} ADR units" in text("results_monitor", "monitor.txt")
    need(f"The book made {tot:+.2f} ADR units: {tot / len(mm):+.3f} a session, against +0.065 in the backtest. {d17:+.2f} of it came on Dec 17.")
    new = dict(t_adr_exact=adr, t_adr_r=rh(adr), t_adr_usd=rh(adr * 2), t_on_pts=rh(0.5 * adr), t_on_usd=rh(adr), t_first5=first5, t_dr_pts=rh(drive), t_dr_usd=rh(2 * drive), t_add=rh(0.15 * adr), t_trail=rh(hour),
               t_ib_pts=rh(hour), t_ib_usd=rh(2 * hour), t_ib_tgt=rh(0.5 * adr), t_ib_after=rh(after), t_ib_after_usd=rh(2 * after), t_ev_n=en, t_ev_stop=es, t_ev_tgt=et,
               m_now=f"{float(last['meter']):.3f}", m_line=f"{float(last['stop_line']):.3f}", m_sum=f"{tot:+.2f}", m_n=len(mm), m_dec17=f"{d17:+.2f}")
    out = [dict(r, value=new.pop(r["id"])) if r["id"] in new else dict(r) for r in nums]
    assert not new, new
    return out, S


# ---------------------------------------------------------------- hand-written
CHANGED = {  # corrections of v46 that say something else now: said -> (said, right)
    "In a funded Lucid 25K place the 7:30 orders only without a drive (at a range above 500 points, until Dec 30)": (None, "After a drive too: on its side, with a closer stop, 109 points at the range after Dec 30 (round 69)"),
    "The panel's trigger for the drive (until v2.8.1): 26.25 points": ("The panel's trigger for the drive, rounded to the nearest tick (until v2.8.1)", "That can be a tick too small. v2.9 shows the next full tick"),
    "The overnight trade is over the $600 budget on most nights": (None, "True until Dec 13, when the range was 629 to 770 points. On the day I said it the risk was $569"),
    "The broken-meter has been drifting down": (None, "I hadn't run it. It stood at 0.452 on Dec 16, fell to 0 on Dec 17 and has stayed near it"),
}
ERROR = (V43.OFF, "The average range is 536 points after Dec 21 and 527 after Dec 30, and the stops that follow from it",
         "553 and 544. On Dec 14 my price data changed to the next futures contract in the middle of the day, and that day looked 229 points too small. Your chart was right all along: your screenshot of Dec 30 showed it")
EDITS = [
    ("<li>The drive's trigger was rounded down: 26.25 points where 26.50 are needed.</li>", "<li>The drive's trigger was rounded to the nearest tick, so it could be a tick too small.</li>"),
    ("Look at the chart's status line: if it says \"Data is delayed\", trade by the clock and not by the signal:</p>", "Yours was on time on Dec 30. If the chart's status line ever says \"Data is delayed\", trade by the clock and not by the signal:</p>"),
    ("The indicator's panel always shows the current ones, and <a href=\"#fit\">the calculator</a> works for any day.</p>", "If the indicator's panel says something else, the panel is right. <a href=\"#fit\">The calculator</a> works for any day.</p>"),
]


def corrections():
    C = [dict(r) for r in rows("results_site_v46", "corrections.csv")]
    for a, (said, right) in CHANGED.items():
        r = only([r for r in C if r["said"] == a], a)
        r["said"], r["right"] = said or a, right
    k = next(i for i, r in enumerate(C) if r["kind"] == V43.OFF)
    C.insert(k, dict(kind=ERROR[0], said=ERROR[1], right=ERROR[2]))
    for r in C:
        numbers_known(r["said"] + " " + r["right"])
    return [dict(id=f"c{i + 1}", kind=r["kind"], said=r["said"], right=r["right"]) for i, r in enumerate(C)]


def pictures():
    p = os.path.join(PARTS, "pictures.csv")
    out = [dict(r) for r in csv.DictReader(open(p if os.path.exists(p) else os.path.join(OLDPARTS, "pictures.csv"), encoding="utf-8"))]
    if not os.path.exists(p):
        print("OLD PICTURES: don't publish this build")
    seen = list(dict.fromkeys((r["view"], r["page"]) for r in out))
    assert seen == [(v, q) for v in V44.VIEWS for q, _ in V44.TABS if q != "pictures"], "a page or a view has no picture"
    for v, q in seen:
        mine = [r for r in out if (r["view"], r["page"]) == (v, q)]
        assert [int(r["part"]) for r in mine] == list(range(1, len(mine) + 1)) and all(int(r["parts"]) == len(mine) and re.fullmatch(r"/_blob/[0-9a-f]{32}", r["picture"]) and re.fullmatch(r"/_blob/[0-9a-f]{32}", r["small"]) for r in mine), (v, q)
    assert len({r["id"] for r in out}) == len({r["picture"] for r in out} | {r["small"] for r in out}) // 2 == len(out)
    return out


def main(out, out_page):
    os.makedirs(out, exist_ok=True)
    os.makedirs(out_page, exist_ok=True)
    was = {}
    for v in ("v39", "v40", "v41", "v42", "v43", "v44", "v45", "v46"):
        for x in os.listdir(os.path.join(RES, f"results_site_{v}")):
            was[x[:-4]] = rows(f"results_site_{v}", x)
    D = {}
    D["dec22_numbers"], D["today_signals"] = today(was["dec22_numbers"])
    D["corrections"], D["pictures"] = corrections(), pictures()
    html = open(os.path.join(OLD, "index.html"), encoding="utf-8").read()
    for a, b in EDITS:
        html = swap(html, a, b)
        numbers_known(re.sub(r"<[^>]*>", " ", b).replace("2026", " "))
    V45.whole(html)
    code = "\n".join(r["code"][1:] for r in was["indicator_code"]) + "\n"
    assert code == V44.CODE, "the code on the page isn't the file"
    for k, r in D.items():
        assert list(r[0]) == list(was[k][0]), k
        V41.write(os.path.join(out, k + ".csv"), r)
    for x, s in (("index.html", html), ("app.js", None), ("onr.css", None)):
        with open(os.path.join(out_page, x), "w", encoding="utf-8") as fh:
            fh.write(s if s is not None else open(os.path.join(OLD, x), encoding="utf-8").read())
    for k in D:
        a, b = was[k], [{x: str(y) for x, y in r.items()} for r in D[k]]
        ch = [r["id"] for r in b if r not in a]
        print(f"{k}: {len(ch)} of {len(b)} rows changed" + (": " + ", ".join(ch) if len(ch) < 40 else ""))
    print(f"wrote {len(D)} data files to {out} and the page to {out_page}; every check passed")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
