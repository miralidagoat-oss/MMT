#!/usr/bin/env python3
"""The tables of r70_years.py (ONR Morning v1, every year since 2011), called by it:  python3 -I r70_years.py tables R59_DATA_DIR DATA_DIR WORK_DIR PARTS OUT_DIR INDEX_DAILY.json INDEX_LAST.json

OUT_DIR (committed): years, accounts, months, days, trades, types, splits, numbers.  WORK_DIR (not committed, prices): am_recent.csv, the last 60 trades as the chart shows them, from the 5-minute file's real prices.
The trades of all years carry no prices: the 1-minute file is back-adjusted (up to 21% above the real prices, a constant factor within each contract, so that moves in percent are right).
INDEX_*: Yahoo's ^NDX, daily closes, for what the index stood at in each year.  "now" everywhere: the Nasdaq at 28,200 every morning, 0.75 tick lost on market and stop fills, $1.00 a contract; an account that starts every day fresh."""
import csv
import datetime as dt
import json
import math
import os
from zoneinfo import ZoneInfo

import numpy as np

EVEN = 15.0                                                              # the indicator's own list calls a trade even below $15 either way
RANGES = ((0, 300, "under 300 points"), (300, 400, "300 to 400"), (400, 500, "400 to 500"), (500, 600, "500 to 600, as now"), (600, 1e9, "over 600"))
WEEK = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")


def name(d):
    return str(np.datetime64(int(d), "D"))


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def drop(v):
    """the deepest fall of the running total from a high before it: $, the day of the high (-1: the start), the day of the low"""
    c = np.r_[0.0, np.cumsum(v)]
    top = np.maximum.accumulate(c)
    i = int(np.argmax(top - c))
    return float((top - c)[i]), int(np.argmax(c[:i + 1])) - 1, i - 1


def closes(*paths):
    """{day: close of the Nasdaq-100 index}"""
    out = {}
    for p in paths:
        r = json.load(open(p))["chart"]["result"][0]
        for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]):
            if c:
                out[(dt.datetime.fromtimestamp(t, ZoneInfo("America/New_York")).date() - dt.date(1970, 1, 1)).days] = c
    return out


def tables(gd, data, work, parts, out, *index):
    import r70_check as K
    import r70_years as Y
    parts = int(parts)
    T = Y.All(gd, data)
    z = [np.load(os.path.join(work, f"days_{q}.npz")) for q in range(parts)]
    k, day, res, adr = (np.concatenate([x[f] for x in z]) for f in ("k", "day", "res", "adr"))
    o = np.argsort(k)
    k, day, res, adr = k[o], day[o], res[o], adr[o]
    assert np.array_equal(k, T.full) and np.all(np.diff(day) > 0)
    mine, ev, _, _, book = res.T                                         # $ of the day: the friend's funded account, its evaluation; (both at the file's own prices); this book's funded account
    rows = []
    for q in range(parts):
        rows += list(csv.DictReader(open(os.path.join(work, f"trades_{q}.csv"))))
    rows.sort(key=lambda r: (r["date"], r["trade"]))
    now = [r for r in rows if r["way"] == "now"]
    fund = [r for r in now if r["funded_usd"]]
    usd = np.array([float(r["funded_usd"]) for r in fund])
    tday = np.array([int(np.datetime64(r["date"], "D").astype(int)) for r in fund])
    at = np.searchsorted(day, tday)
    assert np.allclose(np.bincount(at, usd, len(day)), mine, atol=1e-5) and np.allclose(np.bincount(np.searchsorted(day, [int(np.datetime64(r["date"], "D").astype(int)) for r in now if r["eval_usd"]]),
                                                                                                   [float(r["eval_usd"]) for r in now if r["eval_usd"]], len(day)), ev, atol=1e-5)
    early = np.array([r["trade"] == "6:35" for r in fund])
    won, lost = usd >= EVEN, usd <= -EVEN
    yr = np.array([int(name(d)[:4]) for d in day])
    ndx = closes(*index)
    missing = [name(d) for d in day if int(d) not in ndx]
    assert not missing, missing[:5]
    ndx = np.array([ndx[int(d)] for d in day])
    years = []
    for y in list(range(2011, 2027)) + ["All"]:
        d = yr == y if y != "All" else np.ones(len(day), bool)
        t = d[at]
        fall = drop(mine[d])[0]
        years.append(dict(year=y, period=f"{name(day[d][0])} to {name(day[d][-1])}", days=int(d.sum()), trades=int(t.sum()), trades_635=int((t & early).sum()), trades_730=int((t & ~early).sum()), won=int((t & won).sum()), even=int((t & ~won & ~lost).sum()),
                          lost=int((t & lost).sum()), usd_635=round(usd[t & early].sum(), 2), usd_730=round(usd[t & ~early].sum(), 2), funded_usd=round(mine[d].sum(), 2), eval_usd=round(ev[d].sum(), 2), best_day_usd=round(mine[d].max(), 2),
                          worst_day_usd=round(mine[d].min(), 2), deepest_drop_usd=round(fall, 2), book_usd=round(book[d].sum(), 2), book_drop_usd=round(drop(book[d])[0], 2), range_points=round(float(np.median(adr[d])), 1),
                          nasdaq="" if y == "All" else round(float(np.median(ndx[d])), 0)))
    write(os.path.join(out, "years.csv"), years)

    months, run, run2 = [], 0.0, 0.0
    mon = np.array([name(d)[:7] for d in day])
    for m in sorted(set(mon)):
        d = mon == m
        run, run2 = run + mine[d].sum(), run2 + book[d].sum()
        months.append(dict(month=m, days=int(d.sum()), trades=int(d[at].sum()), funded_usd=round(mine[d].sum(), 2), eval_usd=round(ev[d].sum(), 2), running_usd=round(run, 2), book_usd=round(book[d].sum(), 2), book_running_usd=round(run2, 2)))
    write(os.path.join(out, "months.csv"), months)
    c1, c2 = np.cumsum(mine), np.cumsum(book)
    write(os.path.join(out, "days.csv"), [dict(date=name(d), trades=int(n), funded_usd=f"{a:.2f}", eval_usd=f"{b:.2f}", running_usd=f"{r1:.2f}", book_usd=f"{e:.2f}", book_running_usd=f"{r2:.2f}")
                                          for d, n, a, b, r1, e, r2 in zip(day, np.bincount(at, minlength=len(day)), mine, ev, c1, book, c2)])

    types = []
    for tr in ("6:35", "7:30"):
        q = np.array([r["trade"] == tr for r in fund])
        for e in ("take-profit", "stop that followed", "closed at 1:00 PM", "stop at the entry", "stop"):
            p = q & np.array([r["ended"] == e for r in fund])
            if p.any():
                types.append(dict(id=f"{tr} {e}", trade=f"{tr} AM", ended=e, trades=int(p.sum()), share_pct=round(100 * p.sum() / q.sum(), 1), average_usd=round(usd[p].mean(), 2), total_usd=round(usd[p].sum(), 2)))
        types.append(dict(id=f"{tr} all", trade=f"{tr} AM", ended="all of them", trades=int(q.sum()), share_pct=100.0, average_usd=round(usd[q].mean(), 2), total_usd=round(usd[q].sum(), 2)))
    assert sum(x["trades"] for x in types if x["ended"] != "all of them") == len(fund)
    write(os.path.join(out, "types.csv"), types)

    splits = []

    def split(kind, label, d, t):
        """d: days, t: trades of this kind"""
        v = mine[d] if d is not None else None
        splits.append(dict(id=f"{kind}: {label}", kind=kind, label=label, days="" if d is None else int(d.sum()), trades=int(t.sum()), won_pct=round(100 * won[t].mean(), 1), even_pct=round(100 * (~won & ~lost)[t].mean(), 1),
                           lost_pct=round(100 * lost[t].mean(), 1), trade_usd=round(usd[t].mean(), 2), day_usd="" if d is None else round(v.mean(), 2), bad_days_pct="" if d is None else round(100 * (v <= -300).mean(), 1), total_usd=round(usd[t].sum(), 2)))
    wd = np.array([(int(d) + 3) % 7 for d in day])
    for i, w in enumerate(WEEK):
        split("Day of the week", w, wd == i, (wd == i)[at])
    for s, w in (("BUY", "Bought"), ("SELL", "Sold")):
        split("Direction", w, None, np.array([r["side"] == s for r in fund]))
    for a, b, w in RANGES:
        d = (adr >= a) & (adr < b)
        split("Average day range at the time", w, d, d[at])
    first = np.array([(day[i] in set(tday[early])) for i in range(len(day))])
    for q, w in ((first, "with a 6:35 trade"), (~first, "without one")):
        split("Kind of day", w, q, q[at])
    assert all(sum(x["trades"] for x in splits if x["kind"] == g) == len(fund) for g in {x["kind"] for x in splits})
    write(os.path.join(out, "splits.csv"), splits)

    # accounts by the year they were started in
    a = [np.load(os.path.join(work, f"accounts_{q}.npz")) for q in range(parts)]
    ak, ad, av = (np.concatenate([x[f] for x in a]) for f in ("k", "day", "out"))
    o = np.argsort(ak)
    ak, ad, av = ak[o], ad[o], av[o]
    open_ = np.flatnonzero((av[:, :, 0] == 0).any(1) | (av[:, :, 5] == 0).any(1))
    end = int(open_[0])                                                  # the first start of which something isn't decided yet
    accounts = []
    ay = np.array([int(name(d)[:4]) for d in ad])
    for y in list(range(2011, 2027)) + ["All"]:
        q = (ay == y if y != "All" else np.ones(len(ad), bool)) & (np.arange(len(ad)) < end)
        r = dict(year=y, starts=int(q.sum()), until=name(ad[q][-1]))
        b = ((ay == y) if y != "All" else np.ones(len(ad), bool)) & ~np.isnan(av[:, 0, 8])
        whole = y != 2026 and b.any()
        for who, p in ((0, ""), (1, "book_")):
            v, w = av[q, who], av[b, who]
            ok = v[:, 0] == 1
            r.update({p + "pass_pct": round(100 * ok.mean(), 1), p + "pass_days": int(np.median(v[ok, 1])), p + "paid_pct": round(100 * (v[:, 2] > 0).mean(), 1), p + "payouts": round(v[:, 2].mean(), 2), p + "yours_usd": round(0.9 * v[:, 3].mean(), 0),
                      p + "life_days": int(np.median(v[:, 4])), p + "year_usd": round(w[:, 8].mean(), 0) if whole else "", p + "year_middle_usd": round(float(np.median(w[:, 8])), 0) if whole else "",
                      p + "year_loss_pct": round(100 * (w[:, 8] < 0).mean(), 1) if whole else ""})
        r["year_starts"] = int(b.sum()) if whole else ""
        accounts.append(r)
    write(os.path.join(out, "accounts.csv"), accounts)

    cents = lambda v: f"{float(v):.2f}" if v else ""                                                  # noqa: E731
    T_ = [dict(id=i + 1, date=r["date"], trade=r["trade"] + " AM", side=r["side"], time_in=r["time_in"], time_out=r["time_out"], ended=r["ended"] or "no trade", funded_usd=cents(r["funded_usd"]), eval_mnq=r["eval_mnq"], eval_time_out=r["eval_time_out"],
               eval_ended=r["eval_ended"] or "no trade", eval_usd=cents(r["eval_usd"])) for i, r in enumerate(now)]
    write(os.path.join(out, "trades.csv"), T_)

    # the last 60 as a 5-minute chart shows them
    S5, D5, _ = T.parts[1]
    D0 = T.raw[1]
    R_, i = [], len(S5.days) - 1
    while len(R_) < 60:
        class D:
            scale, adr, half, news = {i: 1.0}, D0.adr, D0.half, D0.news
        s, when = Y.Z.Session(S5, D, i, 5), []
        tr, _ = K.plain_day(s, 1000.0, 0.0, 0.0, False, 0.0, K.FEE, when=when)
        for t, w in list(zip(tr, when))[::-1]:
            what, side, n, one, px, _ = t
            R_.append(dict(date=name(S5.days[i]), trade=what + " AM", side="BUY" if side > 0 else "SELL", time_in=Y.clock(w[0]), entry=f"{one:.2f}", stop=f"{one - side * w[2]:.2f}", target=f"{one + side * w[3]:.2f}", time_out=Y.clock(w[1]),
                           exit=f"{px:.2f}", ended=Y.why(t, w), usd=f"{2 * (px - one) * side - K.FEE:.2f}"))
        i -= 1
    write(os.path.join(work, "am_recent.csv"), [dict(id=j + 1, **r) for j, r in enumerate(R_[:60])])

    # single figures
    N = []

    def num(i_, v, unit, note):
        N.append(dict(id=i_, value=v, unit=unit, note=note))
    full = years[:-1]
    best, worst = max(full, key=lambda r: r["funded_usd"]), min(full, key=lambda r: r["funded_usd"])
    bm, wm = max(months, key=lambda r: r["funded_usd"]), min(months, key=lambda r: r["funded_usd"])
    fall, hi, lo = drop(mine)
    back = next((j for j in range(lo + 1, len(mine)) if c1[j] >= (c1[hi] if hi >= 0 else 0.0)), None)
    real = [1 if x else -1 for x, y in zip(won, lost) if x or y]         # won and lost trades in a row, the even ones left out

    def longest(sign):
        b = m = 0
        for x in real:
            b = b + 1 if x == sign else 0
            m = max(m, b)
        return m
    al, src = accounts[-1], "r70_years.py, a fresh funded account every day, 1 MNQ at today's prices: "
    for i_, v, unit, note in (("days", len(day), "count", "full trading days, Jan 3 2011 to Dec 31 2026"), ("trades", len(fund), "count", "trades"), ("per_day", round(len(fund) / len(day), 2), "ratio", "trades a day"),
                              ("won_pct", round(100 * won.mean(), 1), "pct", "trades that won $15 or more"), ("even_pct", round(100 * (~won & ~lost).mean(), 1), "pct", "trades within $15 of nothing"), ("lost_pct", round(100 * lost.mean(), 1), "pct", "trades that lost $15 or more"),
                              ("total", round(mine.sum(), 0), "usd", "all years"), ("a_year", round(mine.sum() / 16, 0), "usd", "an average year"), ("a_day", round(mine.mean(), 2), "usdc", "an average day"), ("a_trade", round(usd.mean(), 2), "usdc", "an average trade"),
                              ("book_total", round(book.sum(), 0), "usd", "this book's funded 25K (v2.9), all years"), ("book_a_year", round(book.sum() / 16, 0), "usd", "this book, an average year"), ("book_a_day", round(book.mean(), 2), "usdc", "this book, an average day"),
                              ("years", 16, "count", "years"), ("years_up", sum(r["funded_usd"] > 0 for r in full), "count", "years that made money"), ("book_years_up", sum(r["book_usd"] > 0 for r in full), "count", "this book: years that made money"),
                              ("years_ahead", sum(r["funded_usd"] > r["book_usd"] for r in full), "count", "years in which it made more than this book"),
                              ("best_year", best["year"], "raw", "the best year"), ("best_year_usd", round(best["funded_usd"], 0), "usd", "what it made"), ("worst_year", worst["year"], "raw", "the worst year"), ("worst_year_usd", round(worst["funded_usd"], 0), "usd", "what it made"),
                              ("months", len(months), "count", "months"), ("months_up_pct", round(100 * np.mean([r["funded_usd"] > 0 for r in months]), 0), "pct", "months that made money"), ("best_month", bm["month"], "raw", "the best month"), ("best_month_usd", round(bm["funded_usd"], 0), "usd", "what it made"),
                              ("worst_month", wm["month"], "raw", "the worst month"), ("worst_month_usd", round(wm["funded_usd"], 0), "usd", "what it made"), ("days_up_pct", round(100 * (mine >= EVEN).mean(), 0), "pct", "days that made $15 or more"),
                              ("days_100_pct", round(100 * (mine >= 100).mean(), 0), "pct", "days that made $100 or more, the ones Lucid counts"), ("days_bad_pct", round(100 * (mine <= -300).mean(), 0), "pct", "days that lost $300 or more"), ("worst_day_usd", round(mine.min(), 0), "usd", "the worst day"),
                              ("best_day_usd", round(mine.max(), 0), "usd", "the best day"), ("drop_usd", round(fall, 0), "usd", "the deepest fall of the running total from a high"), ("drop_from", name(day[hi]) if hi >= 0 else name(day[0]), "raw", "the day of that high"),
                              ("drop_to", name(day[lo]), "raw", "the day of the low"), ("drop_back", name(day[back]) if back is not None else "", "raw", "the day it was made up"), ("lost_row", longest(-1), "count", "most lost trades in a row, even ones left out"),
                              ("won_row", longest(1), "count", "most won trades in a row, even ones left out")):
        num(i_, v, unit, src + note)
    dr = drop(book)[0]
    bw = min(full, key=lambda r: r["book_usd"])
    num("book_worst_year", bw["year"], "raw", src + "this book: its worst year")
    num("book_worst_year_usd", round(bw["book_usd"], 0), "usd", src + "this book: what that year made")
    for i_, y in (("pct_2011", 2011), ("pct_2026", 2026)):
        v = next(r["nasdaq"] for r in years if r["year"] == y)
        num(i_, round(2 * v / 100, 0), "usd", f"what a move of 1% was worth on one MNQ: the Nasdaq-100 index stood at {v:,.0f} on the middle day of {y} (Yahoo, daily closes)")
    num("book_drop_usd", round(dr, 0), "usd", src + "this book: the deepest fall of its running total")
    for i_, f, unit, note in (("pass_pct", "pass_pct", "pct", "evaluations that pass"), ("pass_days", "pass_days", "count", "sessions to pass, the middle one"), ("paid_pct", "paid_pct", "pct", "funded accounts that pay at least once"), ("payouts", "payouts", "ratio", "payouts of a funded account"),
                              ("yours_usd", "yours_usd", "usd", "your 90% of an average funded account's payouts"), ("life_days", "life_days", "count", "sessions a funded account lives, the middle one"), ("year_usd", "year_usd", "usd", "a year with one evaluation every 7 sessions, at most 19: average, before tax"),
                              ("year_loss_pct", "year_loss_pct", "pct", "such years that end below zero")):
        num("acc_" + i_, al[f], unit, f"r70_years.py, started on every session from Jan 3 2011 to {al['until']} (a year: {al['year_starts']} starts): {note}")
        num("book_" + i_, al["book_" + f], unit, f"the same with this book's plan (v2.9): {note}")
    rng = last_range(os.path.join(data, "NQFUT.npz"))
    tick_up, tick_down = (lambda x: math.ceil(x * 4 - 4e-6) / 4), (lambda x: math.floor(x * 4 + 4e-6) / 4)
    st6, st7 = tick_down(0.5 * rng), tick_down(0.25 * rng)
    assert st6 <= 299.25 and rng > 500                                   # one contract, and the 6:35 stop fits into the day's $600
    for i_, v, unit, note in (("range", round(rng, 2), "count", "the average range of the last 14 full days, after Dec 31 2026"), ("trigger", tick_up(0.05 * rng), "count", "points the first five minutes have to move"), ("stop6", st6, "count", "the 6:35 stop, points"), ("stop6_usd", round(2 * st6, 0), "usd", "its risk"),
                              ("even6", tick_up(0.1 * rng), "count", "points ahead at which the stop goes to the entry"), ("target", 250, "count", "the take-profit, points"), ("stop7", st7, "count", "the 7:30 stop, points"), ("stop7_usd", round(2 * st7, 0), "usd", "its risk")):
        num("t_" + i_, v, unit, "at the range after Dec 31 2026, 1 MNQ: " + note)
    write(os.path.join(out, "numbers.csv"), N)
    print(f"{len(years) - 1} years, {len(months)} months, {len(day)} days, {len(fund)} funded trades, {len(T_)} rows of trades, {len(accounts)} rows of accounts (starts until {name(ad[end - 1])}), {len(N)} single figures")


def last_range(path):
    """the average 9:30-16:00 range of the last 14 full days of a file of 5-minute bars, written once more in a few lines"""
    z = np.load(path)
    t, h, lo = z["t"], z["h"], z["l"]
    got = []
    for d in np.unique(t // 1440)[::-1]:
        q = (t // 1440 == d) & (t % 1440 >= 570) & (t % 1440 < 960)
        if q.sum() >= 77:
            got.append(h[q].max() - lo[q].min())
        if len(got) == 14:
            return float(np.mean(got))
