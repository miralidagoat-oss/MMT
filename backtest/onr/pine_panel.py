#!/usr/bin/env python3
"""The indicator's panel against the rules, worked out a second time in plain Python (pine_run.py runs the Pine file itself).

usage: ONR_OD_K=0.05 python3 -I pine_panel.py DATA_DIR PINE_FILE OUT_FILE [q/n]
  sessions real sessions with random accounts at random minutes: the whole 'Next step', and that it only names trades the indicator itself takes that day (v2.8.1)
  clock    every row that depends on the calendar: 'Next step', the evening the score counts for, the late-chart warning (also in the first minutes after the market opens); at many moments of Dec 2026 - Dec 2029 (invented bars on
           the exchange's real opening hours, typed in below by date) and at the real shortened sessions of 2020-26
  account  random accounts of every kind on random real evenings: score, range, size, stops, what fits into a day, cushion, budget, payout, warnings, alarm levels, the plan's row
Every expected text or number comes from this file, r60_sim.py or a results file, never from the Pine code."""
import csv
import os
import re
import sys
from datetime import date, datetime, timedelta

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pine_check as C  # noqa: E402
import pine_run as P  # noqa: E402
import r60_sim as M  # noqa: E402
from holidays import half_day  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
E0 = datetime(1970, 1, 1)
# the exchange's days off and shortened days, by date (index futures at CME)
OFF = """2026-12-25 2027-01-01 2027-03-26 2027-12-24 2028-04-14 2028-12-25 2029-01-01 2029-03-30 2029-12-25
2020-01-01 2020-04-10 2020-12-25 2021-01-01 2021-12-24 2022-04-15 2022-12-26 2023-01-02 2023-12-25 2024-01-01 2024-03-29 2024-12-25 2025-01-01 2025-04-18 2025-12-25 2026-01-01"""
SHORT = """2026-11-26 2026-11-27 2026-12-24 2027-01-18 2027-02-15 2027-05-31 2027-06-18 2027-07-05 2027-09-06 2027-11-25 2027-11-26 2028-01-17 2028-02-21 2028-05-29 2028-06-19 2028-07-03
2028-07-04 2028-09-04 2028-11-23 2028-11-24 2029-01-15 2029-02-19 2029-05-28 2029-06-19 2029-07-03 2029-07-04 2029-09-03 2029-11-22 2029-11-23 2029-12-24
2024-11-28 2024-11-29 2024-12-24 2025-01-20 2025-02-17 2025-05-26 2025-06-19 2025-07-03 2025-07-04 2025-09-01 2025-11-27 2025-11-28 2025-12-24 2026-01-19 2026-02-16 2026-05-25
2026-06-19 2026-07-03 2026-09-07"""
# of these the ones that end at 13:15 ET (the day after Thanksgiving, July 3, Christmas Eve); the holidays themselves end at 13:00
LONGER = """2026-11-27 2026-12-24 2027-11-26 2028-07-03 2028-11-24 2029-07-03 2029-11-23 2029-12-24 2024-11-29 2024-12-24 2025-07-03 2025-11-28 2025-12-24"""
JOBS_GF = "2021-04-02 2023-04-07 2026-04-03"
OFF, SHORT, LONGER, JOBS_GF = ({date.fromisoformat(x) for x in t.split()} for t in (OFF, SHORT, LONGER, JOBS_GF))
assert LONGER <= SHORT and all(half_day(d) for d in SHORT)
WD = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def shut(d):
    return d.weekday() >= 5 or d in OFF


def halt(d):
    """minute of the day at which session d ends"""
    if d in JOBS_GF or not half_day(d):
        return 555 if d in JOBS_GF else 1020
    july3 = (d.month, d.day) == (7, 3) and d.weekday() != 4              # on a Friday July 3 is the holiday itself (July 4 is a Saturday): 13:00
    return 795 if d in LONGER or (d.month, d.day) == (12, 24) or july3 or d.month == 11 and d.weekday() == 4 else 780


def sess(t):
    return t.date() + timedelta(days=1 if t.hour >= 18 else 0)


def next_evening(t):
    d = t.date()
    while True:
        e = datetime(d.year, d.month, d.day, 18, 10)
        if e > t and not shut(d + timedelta(days=1)):
            return e
        d += timedelta(days=1)


def news(e):
    """08:30 news in the session that starts on evening e"""
    d = (e + timedelta(days=1)).date()
    return d.weekday() == 3 or d.weekday() == 4 and d.day <= 7


def when(e):
    return f"{WD[e.weekday()]} {e.month}/{e.day}, 18:10 ET / 3:10 PM PT"


def facts(ph, A, n, cushion, cap, m, side, skip, news_, od, done=False):
    """what an account takes in a session, worked out from the rules. A: average range, n: contracts, cap: the day's budget, m: maximum loss / 1000,
    od: the drive's side, 0 without a signal, None as long as the chart does not have the closed 09:35 bar"""
    ev = ph == "EVAL"
    alive = not done and cushion >= (50.0 if ev else 200.0) * m
    room, one = min(cap, cushion - 10.0 * m), A * 2.0 * n
    fits = lambda *legs: ev or sum(legs) * one <= room + 1e-9                                                              # noqa: E731
    f = dict(ev=ev, alive=alive, done=done)
    f["why_on"] = ("there is no signal" if side == 0 else "08:30 news in the morning" if ev and news_ else "this account skips it" if skip and not ev else
                   "" if alive and fits(0.5) else "the target is reached" if done else "it doesn't fit this account now")
    before = (0.5,) if not f["why_on"] and not ev else ()
    f["why_od"] = ("" if alive and fits(*before, 0.35) else "the target is reached" if done else "it doesn't fit this account now") or ("the first 5 minutes moved too little" if od == 0 else "")
    f["took_od"] = bool(od) and not f["why_od"] and not (ev and not f["why_on"])
    legs = before + ((0.35,) if f["took_od"] else ())
    f["ib"] = not ev and alive and fits(*legs, 0.25)
    f["both"] = bool(f["why_od"]) or fits(*before, 0.6)
    f["od"] = od
    return f


def next_step(t, f, skip=False):
    """the panel's 'Next step' at New York time t for an account with these facts()"""
    d, m, ev = sess(t), t.hour * 60 + t.minute, f["ev"]
    e = next_evening(t)
    nxt = f"Next: {when(e)}, overnight check" + ("; evaluations skip it (08:30 news the next morning)." if ev and news(e) else "; this account skips the trade." if skip and not ev else ".")
    evening = m >= 1080
    on, od = not f["why_on"], not f["why_od"]
    if shut(d):
        return "The market is closed. " + nxt
    if evening and m < 1090:
        return nxt
    none = f"No overnight trade: {f['why_on']}. "
    if d in JOBS_GF:
        if not (evening or m < 555):
            return "Good Friday: the market is closed. " + nxt
        return "GOOD FRIDAY: the market closes at 09:15 ET / 6:15 AM PT. " + ("Close the overnight trade by 09:05 ET / 6:05 AM PT. No other trades." if on else none + "No other trades either.")
    if half_day(d):
        end = "13:15 ET / 10:15 AM PT" if halt(d) == 795 else "13:00 ET / 10:00 AM PT"
        if not (evening or m < halt(d)):
            return "Half day: the market is closed. " + nxt
        return f"HALF DAY: the market closes at {end}. " + ("Overnight trade out at 09:30 ET / 6:30 AM PT, no other trades." if on else none + "No other trades either.")
    if m >= 960 and not evening:
        return "Update group 2 of the inputs. " + nxt
    if evening or m < 570:
        out = "Missed the overnight trade? Until 19:10 ET / 4:10 PM PT you can still take it at the market price. " if on and evening and m < 1150 else ""
        out += "09:30 ET / 6:30 AM PT: overnight trade out. " if on else none
        return out + ("09:35 ET / 6:35 AM PT: the drive" + (", only if there was no overnight trade." if ev and on else ".") if od else f"No drive in the morning: {f['why_od']}.")
    out, only = "", " and there was no overnight trade" if ev and on else ""
    if not od:
        out = f"No drive today: {f['why_od']}. " if m < 630 else ""
    elif m < 575:
        out = f"09:35 ET / 6:35 AM PT: the drive, if the first 5 minutes move 0.05 ADR or more{only}. "
    elif m < 590:
        out = ("Missed the drive? Until 09:50 ET / 6:50 AM PT you can still take it at the market price. " if f["took_od"] else
               f"The drive, if the first 5 minutes moved 0.05 ADR or more{only}: until 09:50 ET / 6:50 AM PT still at the market price. ")
    if not ev and 575 <= m < 780:
        two = "a buy stop and a sell stop, one cancels the other"
        orders = {0: two, 1: "only the buy stop, on the drive's side", -1: "only the sell stop, on the drive's side"}[f["od"]] if f["od"] is not None else f"after a drive only on its side, else {two}" if f["both"] else f"only if you took no drive: {two}"
        if not f["ib"]:
            out += "No first-hour orders today: they don't fit into the day's budget. "
        elif m < 630:
            out += f"10:30 ET / 7:30 AM PT: the first-hour orders: {orders}. "
        else:
            out += (f"Late with the first-hour orders ({orders})? If a level has already gone, take that side at the market price. " if m < 645 else "") + "13:00 ET / 10:00 AM PT: cancel the first-hour orders that have not filled. "
    return out + "16:00 ET / 1:00 PM PT: everything out. Then update group 2 of the inputs."


def seen(last, running, t):
    """does the chart, whose last bar starts at `last`, have the closed 09:35 bar of the session in progress at t?"""
    m = last.hour * 60 + last.minute
    return sess(last) == sess(t) and m < 1080 and (m >= 575 or m == 570 and not running)


def bars(t, late=0, days=6, price=26000.0):
    """5-minute bars of the sessions before t, as a chart whose data comes `late` minutes late has them; the last one is still running"""
    end, out = t - timedelta(minutes=late), []
    d = sess(end) - timedelta(days=days)
    while d <= sess(end):
        if not shut(d):
            a = datetime(d.year, d.month, d.day) - timedelta(hours=6)
            b = datetime(d.year, d.month, d.day) + timedelta(minutes=halt(d))
            while a < b and a <= end:
                out.append(int((a - E0).total_seconds() // 60))
                a += timedelta(minutes=5)
        d += timedelta(days=1)
    n = len(out)
    x = price + 20.0 * np.sin(np.arange(n) / 7.0).round(2)
    return P.Bars(out, x, x + 5.0, x - 5.0, x + 1.0, 5)


def flat(s):
    return s.replace("\n", " ")


def trigger(t, half=None):
    """the evaluation's row while no trade was taken: on news days there is no overnight trade; from 16:00 on the next session counts"""
    d, m = sess(t), t.hour * 60 + t.minute
    e = next_evening(t)
    news_ = news(e) if 960 <= m < 1090 else news(datetime.combine(d - timedelta(days=1), datetime.min.time()) + timedelta(hours=18, minutes=10))
    if d in JOBS_GF:
        return "Good Friday: no drive"
    if d in SHORT:
        return "none: a half day, and no overnight trade into it" if news_ else "half day: only the overnight trade"
    return ("free: the drive at 09:35 ET / 6:35 AM PT. No overnight trade before 08:30 news" if news_ else
            "free: overnight at 18:10 ET / 3:10 PM PT, else the drive at 09:35 ET / 6:35 AM PT")


def panel(W):
    c = W.tables[0].v["cells"]
    rows = {}
    for (x, r), (txt, col) in c.items():
        if "NaN" in txt or "nan" in txt:
            raise AssertionError(txt)
        for ln in txt.split("\n"):
            if x == 1 and len(ln) > 74 and " " in ln:
                raise AssertionError(f"a line of {len(ln)} letters: {ln}")
        rows.setdefault(r, [None, None, None])[x] = flat(txt) if x else txt
        if x:
            rows[r][2] = col
    return {v[0]: (v[1], v[2]) for v in rows.values()}


class Count:
    def __init__(self):
        self.n, self.bad, self.seen = {}, [], {}

    def same(self, what, got, want, where=""):
        self.n[what] = self.n.get(what, 0) + 1
        if got != want:
            self.bad.append((what, where, got, want))

    def saw(self, what, txt):
        self.seen.setdefault(what, set()).add(re.sub(r"[-+]?\$?[\d,]*\.?\d+", "#", txt))


# ------------------------------------------------------------------------------------------------ the clock
FUND = {"25K": (1.0, 10), "50K": (2.0, 20), "150K": (4.5, 40)}      # Lucid: the maximum loss in $1,000, the most contracts


def clock(text, folder, sec, q, n, K):
    rng = np.random.default_rng(6800 + q)
    D0 = M.Data(folder, 0.0)
    firsts = []
    d = date(2026, 12, 21)
    while d < date(2029, 12, 31):
        near = any(abs((d - x).days) <= 3 for x in OFF | SHORT)
        if near or rng.random() < 0.10:
            firsts.append(d)
        d += timedelta(days=1)
    mins = [0, 480, 554, 556, 569, 571, 574, 576, 589, 591, 629, 631, 644, 646, 779, 781, 784, 794, 796, 959, 961, 989, 991, 1019, 1021, 1079, 1081, 1083, 1086, 1089, 1090, 1091, 1096, 1149, 1151, 1300, 1439]
    for i, d in enumerate(firsts):
        if i % n != q:
            continue
        for m in rng.choice(mins, 7, replace=False):
            t = datetime(d.year, d.month, d.day) + timedelta(minutes=int(m))
            late = int(rng.choice([10, 10, 60, 240])) if rng.random() < 0.3 else 0
            ph = ("EVAL", "FUNDED")[int(rng.integers(2))]
            skip = bool(ph == "FUNDED" and rng.random() < 0.4)
            one_time(text, bars(t, late), sec, t, ph, skip, late, K, D0, size=str(rng.choice(list(FUND))))
    on = {date(1970, 1, 1) + timedelta(days=int(d)): int(x) for d, x in zip(D0.S.days, D0.on)}
    for g in sorted(JOBS_GF)[q::n]:                                  # Good Fridays with the jobs report, with the real scores of those days
        for m in (-300, 0, 540, 550, 560, 700, 1300):
            t = datetime(g.year, g.month, g.day) + timedelta(minutes=m)
            for ph, skip in (("EVAL", False), ("FUNDED", False), ("FUNDED", True)):
                one_time(text, bars(t), sec, t, ph, skip, 0, K, D0, on)


def one_time(text, b, sec, t, ph, skip, late, K, D0, on=None, size="25K"):
    now = P.to_ms(int((t - E0).total_seconds() // 60)) + 30000
    s = next(x for x in P._META if "skip the overnight trade" in x)
    end, final_ = t - timedelta(minutes=late), E0 + timedelta(minutes=int(b.t[-1]))
    running = final_ + timedelta(minutes=5) > end
    W = P.run(text, b, sec, {"Phase": ph, s: skip, "Account size": size}, now=now, running=running)
    p = panel(W)
    where = f"{t} {ph} {size} skip={skip} late={late}"
    # a fresh account; the session's signal (after the data the last score stands, a BUY), its range (the last 14 full days before it); these made-up bars never have a drive
    g, (m_, most) = (sess(t) - date(1970, 1, 1)).days, FUND[size]
    A = D0.S.adr.get(g, D0.S.adr[max(D0.S.adr)])
    news_ = news(datetime.combine(sess(t) - timedelta(days=1), datetime.min.time()) + timedelta(hours=18, minutes=10))
    f = facts(ph, A, max(1, min(most, int(np.floor(350.0 * m_ / A + 0.5)))), 1000.0 * m_, 600.0 * m_, m_, on.get(sess(t), 0) if on else 1, skip, news_, 0 if seen(final_, running, t) else None)
    K.same("next step", p["Next step"][0], next_step(t, f, skip), where)
    K.saw("Next step", p["Next step"][0])
    if ph == "EVAL" and p["Today's eval trigger"][0] != "used (one trade a day)" and not shut(sess(t)):
        K.same("evaluation's trigger", p["Today's eval trigger"][0], trigger(t), where)
        K.saw("Today's eval trigger", p["Today's eval trigger"][0])
    # the evening the score counts for: the first one after the chart's last bar; final from 16:30 to 18:10 and over closed or short days
    last = E0 + timedelta(minutes=int(b.t[-1]))
    d, lm = sess(last), last.hour * 60 + last.minute
    final = d in SHORT or d in JOBS_GF or 990 <= lm < 1020 or 1080 <= lm < 1090
    e = next_evening(last)
    got = p["S&P stretch score"][0]
    side = on[(e + timedelta(days=1)).date()] if on and final else 1 if not on else None
    word = {1: "BUY", -1: "SELL", 0: "no overnight trade", None: got.split(": ")[1].split(" was")[0]}[side]
    if final:
        want = f": {word} on {when(e)}" + (" (needs 0.72 or -0.72)" if side == 0 else ", but evaluations skip it (08:30 news the next morning)" if ph == "EVAL" and news(e) else ", but this account skips it (setting)" if skip else "")
    else:
        want = f": {word} was the last evening's signal. The next score is final at 16:30 ET / 1:30 PM PT."
    K.same("score's evening", got[got.index(":"):], want, where)
    # late data: only while the market has been open for 2 minutes, from 2 minutes after the last bar's end; after a break the clock starts at 18:00, when trading does
    now_ = t + timedelta(seconds=30)
    is_open = lambda x: not shut(sess(x)) and (x.hour >= 18 or x.hour * 60 + x.minute < halt(sess(x)))                    # noqa: E731
    opened = datetime.combine(sess(now_), datetime.min.time()) - timedelta(hours=6)
    gone = int((now_ - max(last + timedelta(minutes=5), opened)).total_seconds() // 60)
    want = is_open(now_) and is_open(now_ - timedelta(minutes=2)) and gone >= 2
    K.same("late chart", ("CHART IS LATE" in p, "NO NEW PRICES" in p), (want and gone <= 30, want and gone > 30), where)
    if want:
        K.same("late chart, minutes", int(re.search(r"at least (\d+) minutes", p["CHART IS LATE" if gone <= 30 else "NO NEW PRICES"][0])[1]), gone, where)
        if not late:
            K.bad.append(("late chart", where, "a warning", "the data is on time"))


def book(nm, T, ph, pnl, peak, best, npay):
    """(cushion, the day's money, maximum loss / 1000, is the target reached) of an account, from the firms' rules"""
    mll, size, ts, static = T[M.E_MLL], int(re.search(r"(\d+)K", nm)[1]), nm.startswith("Topstep"), "static" in nm
    pk, lock = max(peak, pnl), 0.0 if ts else 100.0
    if static:
        floor = 0.0 if npay and ph != "EVAL" else -mll
    elif ph == "LIVE" and not ts:
        floor = 100.0 if npay or pk >= mll else pk - mll
    else:
        floor = lock if npay and ph != "EVAL" or pk >= mll + lock else pk - mll
    dll = {25: 500.0, 50: 1000.0, 100: 2000.0, 150: 3000.0}[size] if static else {50: 1000.0, 100: 2000.0, 150: 3000.0}[size] if "daily limit" in nm else 1e9
    return pnl - floor, min(0.6 * mll, dll), mll / 1000.0, ph == "EVAL" and pnl >= max(T[M.E_TARGET], best / (0.55 if ts else 0.4))


def sessions(text, nq, sec, folder, q, n, K, B=2400):
    """real sessions, random accounts, a random minute between 18:10 and 17:00 the next day, sometimes 10 minutes late: the whole 'Next step' against facts() and
    next_step(); and against what the indicator itself did in that session: its trades and its first-hour orders on a chart that runs to the session's end"""
    rng = np.random.default_rng(7100 + q)
    D0 = M.Data(folder, 0.0)
    days = [int(d) for d in D0.S.days]
    first = np.searchsorted(nq.t, [d * 1440 - 360 for d in days])
    meta = P._META
    S = C.settings(meta)
    name = lambda k: next(t for t in meta if t.startswith(k))                                                              # noqa: E731
    pn, hi, be, pa, sk = name("P&L now"), name("Highest"), name("Best day"), name("Payouts taken"), next(t for t in meta if "skip the overnight trade" in t)
    for it in range(B):
        if it % n != q:
            continue
        nm, inp, T = S[int(rng.integers(len(S)))]
        ph = ("EVAL", "FUNDED", "FUNDED", "LIVE")[int(rng.integers(4))]
        k = int(rng.integers(40, len(days) - 2))
        mll, target = T[M.E_MLL], T[M.E_TARGET]
        peak = float(round(rng.uniform(0, 1.1 * target if ph == "EVAL" else 3 * mll), 2)) if rng.random() < 0.6 else 0.0
        pnl = float(round(rng.uniform(peak - 1.05 * mll, peak), 2)) if rng.random() < 0.6 else peak
        best, npay = float(round(rng.uniform(0, max(peak, 1.0)), 2)), int(rng.integers(0, 3)) if ph != "EVAL" else 0
        skip = bool(rng.random() < 0.4)
        day = date(1970, 1, 1) + timedelta(days=days[k])
        if day == date(2025, 1, 9) or D0.w[k, 1] <= D0.w[k, 0] or (D0.w[k, 3] <= D0.w[k, 2] and not half_day(day) and day not in JOBS_GF):   # that day the exchange stopped at 09:30, which no calendar knew; or bars are missing
            continue
        x = {**inp, "Phase": ph, pn: pnl, hi: peak, be: best, pa: npay, sk: skip}
        i0 = max(0, int(first[k]) - 300)
        W = P.run(text, nq.cut(i0, int(first[k + 1]) + 1), sec, x)
        mine = [tr for tr in W.trades if C.day_of(tr[0] - 300000) == days[k]]
        did_on = any(tr[2].startswith(("Overnight", "EVAL ON")) for tr in mine)
        did_od = any(tr[2].startswith(("Pyramid", "EVAL OD")) for tr in mine)
        did_ib = any("IB BREAKOUT" in a and C.day_of(ms) == days[k] for ms, a in W.alerts)
        # the moment
        m = int(rng.choice([rng.integers(1090, 1150), rng.integers(1150, 1440), rng.integers(0, 570), rng.integers(570, 592), rng.integers(592, 630), rng.integers(630, 646), rng.integers(646, 1020)], p=[0.1, 0.05, 0.1, 0.3, 0.1, 0.25, 0.1]))
        base = (days[k] - (1 if m >= 1080 else 0)) * 1440 + m
        t = E0 + timedelta(minutes=base)
        late = int(rng.choice([0, 0, 10]))
        i1 = int(np.searchsorted(nq.t, base - late, "right"))
        final_ = E0 + timedelta(minutes=int(nq.t[i1 - 1]))
        running = final_ + timedelta(minutes=5) > t - timedelta(minutes=late)
        # a bar that is still forming shows only its first price
        b = nq.cut(i0, i1)
        if running:
            b.h, b.l, b.c = (np.array(v, float) for v in (b.h, b.l, b.c))
            b.h[-1] = b.l[-1] = b.c[-1] = b.o[-1]
        p = panel(P.run(text, b, sec, x, now=P.to_ms(base) + 30000, running=running))
        txt = p["Next step"][0]
        cushion, cap, m_, done = book(nm, T, ph, pnl, peak, best, npay)
        A = float(D0.adr[k])
        n_ = 1 if ph == "EVAL" else int(max(1, min(T[M.F_MAXN], np.floor(T[M.F_REF] / A + 0.5))))
        knows = seen(final_, running, t)
        f = facts(ph, A, n_, cushion, cap, m_, int(D0.on[k]), skip, bool(D0.news[k]), int(D0.od[k]) if knows else None, done)
        where = f"{nm} {ph} pnl={pnl} peak={peak} best={best} npay={npay} skip={skip} {t} late={late} | {txt}"
        K.same("next step on real sessions", txt, next_step(t, f, skip), where)
        K.saw("Next step on real sessions", txt)
        # what the indicator did
        full = not half_day(day) and day not in JOBS_GF
        if m >= 1090 or m < 570:
            K.same("it names the overnight trade when it took one", "overnight trade out" in txt.lower() or "Close the overnight trade" in txt, did_on, where)
        if full and 575 <= m < 590 and knows:
            K.same("'missed the drive?' when it took one", "Missed the drive?" in txt, did_od, where)
        if full and 575 <= m < 780 and ph != "EVAL" and knows:
            K.same("it names first-hour orders when it placed some", "first-hour orders today: they don't fit" not in txt, did_ib, where)
            two, side = "one cancels the other" in txt, D0.od[k]
            if did_ib and m < 645:
                K.same("both orders without a drive, else its side", (two, "only the buy stop" in txt, "only the sell stop" in txt), (side == 0, side > 0, side < 0), where)
        if full and 570 <= m < 960 and txt.startswith("No drive today") and knows:
            K.same("'no drive today' when it took none", did_od, False, where)


def closings(text, nq, sec, K):
    """the closing time the panel names against the last real bar of every shortened session since 2019, two hours before the close"""
    m, day = nq.t % 1440, nq.t // 1440
    s = np.where(m >= 1080, day + 1, day)
    for d in np.unique(s):
        i = np.flatnonzero(s == d)
        end = int(m[i[-1]]) + 5
        when_ = date(1970, 1, 1) + timedelta(days=int(d))
        if end >= 955 or when_ == date(2025, 1, 9) or i[-1] == len(nq.t) - 1:                # a full day; the day of mourning no calendar knew
            continue
        a = int(np.searchsorted(nq.t, int(d) * 1440 + end - 120))
        W = P.run(text, nq.cut(max(0, a - 300), a), sec, {"Phase": "FUNDED"}, now=P.to_ms(int(d) * 1440 + end - 120))
        got = panel(W)["Next step"][0]
        K.same("closing time of the real short days", re.search(r"closes at (\d\d:\d\d) ET", got)[1], f"{end // 60:02d}:{end % 60:02d}", str(when_))


# ------------------------------------------------------------------------------------------------ the accounts
def usd(x):
    return "$0" if abs(x) < 0.5 else ("-$" if x < 0 else "$") + str(int(np.floor(abs(x) + 0.5)))


def tick(x):
    return f"{np.floor(x / 0.25 + 0.5) * 0.25:.2f}"


def bands():
    out = {}
    for r in csv.DictReader(open(os.path.join(HERE, "results_mnq_dec2", "results_ind28", "alarm_bands.csv"))):
        out.setdefault(r["account"], []).append([float(r[x]) for x in ("trading_days", "middle", "yellow", "red")])
    return out


DATES = []


def plan_dates():
    """19 purchases, every 7 trading days from Dec 22 2026"""
    if not DATES:
        d = date(2026, 12, 22)
        while len(DATES) < 19:
            DATES.append(d)
            k = 0
            while k < 7:
                d += timedelta(days=1)
                k += not shut(d)
    return DATES


FITS = {"All three fit into one day.": ("012", "02", "12", "2"), "Two of the three fit into one day.": ("01", "02", "12", "2"),
        "After an overnight trade only the first hour fits; without one, the drive and the first hour.": ("02", "02", "12", "2"),
        "After an overnight trade nothing else fits; without one, the drive and the first hour.": ("0", "0", "12", "2"), "Only one trade a day fits: the first that comes.": ("0", "0", "1", "2"),
        "The overnight trade does not fit: take the drive, or without one the first hour.": ("1", "2", "1", "2"), "Only the first hour fits.": ("2", "2", "2", "2"), "No trade fits.": ("", "", "", ""),
        "The drive and the first hour both fit into one day.": ("12", "2", "12", "2"), "Only one a day fits: the drive, or without one the first hour.": ("1", "2", "1", "2")}


def taken(room, A, on, od, skip):
    used, out = 0.0, ""
    for q, risk, there in ((0, 0.5, on and not skip), (1, 0.35, od), (2, 0.25, True)):
        if there and used + risk * A <= room:
            used += risk * A
            out += str(q)
    return out


def account(text, nq, sec, folder, q, n, K, B=1500):
    rng = np.random.default_rng(6900 + q)
    D0 = M.Data(folder, 0.0)
    days = [int(d) for d in D0.S.days]
    first = np.searchsorted(nq.t, [d * 1440 - 360 for d in days])
    meta = P._META
    name = lambda k: next(t for t in meta if t.startswith(k))                                                              # noqa: E731
    I = {k: name(k) for k in ("P&L now", "Highest", "Best day", "Payouts taken", "FUNDED: qualifying", "FUNDED: P&L right", "The step", "Trading days", "What one", "LUCID EVAL: cons", "LUCID FUNDED", "TOPSTEP FUNDED")}   # noqa: E741
    skip_ = next(t for t in meta if "skip the overnight trade" in t)
    S = C.settings(meta)
    al = bands()
    steps = meta[I["The step"]]["options"]
    for it in range(B):
        if it % n != q:
            continue
        nm, inp, T = S[int(rng.integers(len(S)))]
        ph = ("EVAL", "FUNDED", "FUNDED", "FUNDED", "LIVE")[int(rng.integers(5))]
        k = int(rng.integers(40, len(days) - 2))
        # the chart ends between 16:30 and 18:05 on the day before session k, or over the weekend before it
        i1 = int(first[k]) + int(rng.choice([-1, -3, 0, 1]))
        b = nq.cut(i1 - 700, i1 + 1)
        ms = b.ms[-1] + 150000
        mll, size, ts, static = T[M.E_MLL], int(re.search(r"(\d+)K", nm)[1]), nm.startswith("Topstep"), "static" in nm
        m = mll / 1000.0
        peak = float(round(rng.uniform(0, 4 * mll), 2)) if rng.random() < 0.9 else 0.0
        pnl = float(round(rng.uniform(peak - 1.2 * mll, peak), 2))
        best = float(round(rng.uniform(0, max(peak, 1.0)), 2))
        npay, qd = int(rng.integers(0, 6)), int(rng.integers(0, 8))
        after = float(round(rng.uniform(0, max(pnl, 1.0)), 2)) if npay else 0.0
        if rng.random() < 0.4:                                       # an account near a payout
            pnl = float(rng.choice([999, 1000, 1001, 3599, 3600, 3601, 6849, 6850, 7999, 8000, 10799, 10800, 20000, 5074, 5075, 7199, 7200, 30000]))
            peak, qd = max(peak, pnl), int(rng.integers(4, 7))
            after = float(rng.choice([0.0, pnl - 1.0, pnl, pnl + 1.0, pnl / 2])) if npay else 0.0
        cons = "50% (paid add-on)" if not ts and rng.random() < 0.3 else "40% (standard)"
        five = bool(not ts and rng.random() < 0.3)
        path = "Consistency" if ts and rng.random() < 0.3 else "Standard (recommended)"
        skip = bool(rng.random() < 0.25)
        step = steps[int(rng.integers(len(steps)))]
        ld = int(rng.choice([0, 1, 7, 19, 20, 33, 40, 59, 60, 100, 120, 200, 250, 400]))
        lp = float(rng.integers(-20000, 60000)) if rng.random() < 0.5 else float(rng.integers(-3000, 3000))
        x = {**inp, "Phase": ph, I["P&L now"]: pnl, I["Highest"]: peak, I["Best day"]: best, I["Payouts taken"]: npay, I["FUNDED: qualifying"]: qd, I["FUNDED: P&L right"]: after, I["The step"]: step,
             I["Trading days"]: ld, I["What one"]: lp, I["LUCID EVAL: cons"]: cons, I["TOPSTEP FUNDED"]: path, skip_: skip}
        if five:
            x[I["LUCID FUNDED"]] = next(o for o in meta[I["LUCID FUNDED"]]["options"] if o.startswith("Take"))
        W = P.run(text, b, sec, x, now=ms)
        p = panel(W)
        where = f"{nm} {ph} pnl={pnl} peak={peak} best={best} npay={npay} qd={qd} after={after} cons={cons[:3]} five={five} path={path[:4]} skip={skip} {np.datetime64(days[k], 'D')}"
        adr, on = D0.adr[k], int(D0.on[k])
        K.same("range", p["NQ ADR (14 RTH days)"][0], f"{np.floor(adr * 100 + 0.5) / 100:.2f}".rstrip("0").rstrip(".") + " points", where)
        sc = p["S&P stretch score"][0]
        K.same("score's side", sc.split(": ")[1].split(" ")[0], {1: "BUY", -1: "SELL", 0: "no"}[on], where)
        if sess(E0 + timedelta(minutes=int(b.t[-1]))) == date(2025, 1, 9) and k == days.index((date(2025, 1, 10) - date(1970, 1, 1)).days):   # the exchange stopped at 09:30 that day, which no calendar knew
            K.same("score's evening on real bars", "was the last evening's signal" in sc, True, where)
        else:
            K.same("score's evening on real bars", re.search(r" on (\w+ \d+/\d+)", sc)[1], (lambda e: f"{WD[e.weekday()]} {e.month}/{e.day}")(E0 + timedelta(days=days[k] - 1)), where)
        # the loss limit, the cushion, the day's money
        pk = max(peak, pnl)
        lock = 0.0 if ts else 100.0
        if static:
            floor = 0.0 if npay and ph != "EVAL" else -mll
        elif ph == "LIVE" and not ts:
            floor = 100.0 if npay or pk >= mll else pk - mll
        else:
            floor = lock if npay and ph != "EVAL" or pk >= mll + lock else pk - mll
        dll = {25: 500.0, 50: 1000.0, 100: 2000.0, 150: 3000.0}[size] if static else {50: 1000.0, 100: 2000.0, 150: 3000.0}[size] if "daily limit" in nm else 1e9
        cap = min(600.0 * m, dll)
        cush = pnl - floor
        room = min(cap, cush - 10.0 * m)
        left, _, used = p["Cushion / day budget"][0].partition(" | used today $")
        K.same("cushion and budget", left, f"{usd(cush)} / {usd(max(room, 0.0))}", where)
        K.same("the risk used never tops the budget", (used == "") == (ph == "EVAL") and float(used or 0) <= max(room, 0.0) + 0.5, True, where)
        share = 0.5 if ts else 0.5 if cons[0] == "5" else 0.4
        passes = 0.55 if ts else share
        target = T[M.E_TARGET]
        need = max(target, best / passes) - pnl
        done = ph == "EVAL" and need <= 0
        row = p["Size and stops now"][0]
        n_ = None
        if ph == "EVAL":
            if done or cush < 50.0 * m:
                K.same("size", row, "-", where)
            else:
                sl = min(cap, cush - 5.0 * m)
                tp = max(20.0 * m, min(target * share, max(max(target, best / share) - pnl, 0.0) + 15.0 * m))
                n_ = int(max(1.0, min(T[M.E_MAXN], np.floor((sl + tp) / (adr * 2.0) + 0.5))))
                if cons[0] == "4" or ts:                             # the simulator's own arithmetic, where it knows the account
                    y = M.eval_bracket(T, adr, cush, best, pnl, 1.0)
                    K.same("size against the simulator", (n_, round((sl - n_) / (n_ * 2.0), 6), round(tp / (n_ * 2.0), 6)), (int(y[0]), round(float(y[1]), 6), round(float(y[2]), 6)), where)
                K.same("size", row, f"{n_} MNQ, stop {tick((sl - n_) / (n_ * 2.0))} points ({usd(sl)}), target {tick(tp / (n_ * 2.0))} points ({usd(tp)}), counted from your fill. The drive needs {tick(0.05 * adr)} points in its first 5 minutes.", where)
        elif cush < 200.0 * m:
            K.same("size", row, "-", where)
        else:
            most = {25: 6, 50: 6, 100: 10, 150: 10}[size] if ts else {25: 10, 50: 20, 100: 30, 150: 40}[size]
            n_ = int(max(1, min(most, np.floor(350.0 * m / adr + 0.5))))
            A = adr * 2.0 * n_
            want = f"{n_} MNQ a trade, points from your fill. " + ("" if skip else f"Overnight: stop {tick(0.5 * adr)} ({usd(0.5 * A)}). ")
            want += f"Drive: if the first 5 minutes move {tick(0.05 * adr)} or more, stop {tick(0.35 * adr)} ({usd(0.35 * A)}), add at +{tick(0.15 * adr)}, trail {tick(0.25 * adr)}. First hour: stop {tick(0.25 * adr)} ({usd(0.25 * A)}), target {tick(0.5 * adr)}. "
            K.same("size", row[:len(want)], want, where)
            says = row[len(want):]
            K.saw("What fits", says)
            if min(abs(room / A - z) for z in (1.1, 0.85, 0.75, 0.6, 0.5, 0.35, 0.25)) > 1e-9:
                K.same("what fits into a day", FITS.get(says), tuple(taken(room, A, a, c, skip) for a, c in ((1, 1), (1, 0), (0, 1), (0, 0))), where)
        # payouts (round 67): a 25K account and Topstep's monthly ones as soon as allowed; the others keep the maximum loss in and ask for 75% (Lucid) or 40% (Topstep static) of the cap
        top = {25: 4000.0, 50: 8000.0, 100: 10000.0, 150: 12000.0}[size] if static else ({50: 3000.0, 100: 4000.0, 150: 6000.0} if path[0] == "C" else {50: 2000.0, 100: 3000.0, 150: 5000.0})[size] if ts else {25: 1000.0, 50: 2000.0, 100: 2500.0, 150: 3000.0}[size]
        waits = size != 25 and (static or not ts)
        keep, least = (mll, (0.4 if ts else 0.75) * top) if waits else (0.0, 500.0)
        amt = min(top, 0.5 * pnl, pnl - lock - keep)
        got_days = (qd >= 3 and best <= 0.4 * (pnl - after)) if path[0] == "C" else qd >= 5
        most_pay = 10 ** 6 if ts else 5 if five else 4
        due = ph == "FUNDED" and npay < most_pay and got_days and amt >= least and pnl > after
        act = p["Action"][0]
        K.saw("Action", act)
        if ph == "FUNDED":
            low = cush < 200.0 * m
            if npay >= most_pay:
                want = ("4 payouts taken: CLOSE this account now. A 5th payout moves you to a live account, and Lucid then closes all your others" if not five else
                        "5 payouts taken: Lucid moves you to a live account and closes all your others. Set Phase to LIVE")
            elif low:
                want = f"Cushion below {usd(200.0 * m)}: stop trading this account and give it up. Your next evaluation that passes takes its place"
            elif due:
                want = f"ASK FOR A PAYOUT OF {usd(np.floor(amt))} NOW" + ((". It is the 4th and last: close the account once it is paid" if not five else ". It is the 5th: Lucid then moves you to a live account") if npay == most_pay - 1 else "")
            else:
                want = "-"
            K.same("action, funded", act, want, where)
            pay = p["Next payout"][0]
            if npay >= most_pay:
                K.same("next payout", pay, "none: close this account", where)
            elif due:
                K.same("next payout", pay, f"now: {usd(np.floor(amt))}, {usd(pnl - np.floor(amt))} stays in", where)
                K.same("a payout leaves the maximum loss in", bool(pnl - np.floor(amt) - lock >= keep - 1e-9), True, where)
            else:
                lowest = {("L", 25): 1000, ("L", 50): 3600, ("L", 100): 4975, ("L", 150): 6850, ("T", 25): 1000, ("T", 50): 6400, ("T", 100): 8000, ("T", 150): 10800}[("T" if ts else "L"), size] if static or not ts else 1000
                at = int(re.search(r"from a P&L of \$(\d+) ", pay)[1])
                K.same("next payout, balance", at, max(lowest, int(np.floor(after + 1.5))), where)
                K.same("next payout, days", int(re.search(r"\(now (\d+)\)", pay)[1]), qd, where)
                qday = 150 if ts else {25: 100, 50: 150, 100: 200, 150: 250}[size]
                K.same("next payout, a day", ("3 traded days" if path[0] == "C" else f"5 days of ${qday} or more") in pay, True, where)
        elif ph == "EVAL":
            want = "-"
            if done:
                want = "No new trades here: the profit target is reached - set Phase to FUNDED once " + ("Topstep" if ts else "Lucid") + " confirms the pass"
            elif cush < 50.0 * m:
                want = f"Cushion below {usd(50.0 * m)}: this {'Combine' if ts else 'evaluation'} can't trade any more. The next one comes as your plan says"
            K.same("action, evaluation", act, want, where)
            K.same("to go", ("target reached" if done else f"{usd(need)} to go") in p["Account"][0], True, where)
        # the alarm's levels
        key = "Topstep 25K Static" if static and size == 25 else f"{'Topstep' if ts else 'Lucid'} {size}K" + (" Static" if static else "")
        X, mid, yel, red = zip(*al[key])
        got = next(((h, v) for h, v in p.items() if h.startswith("Live alarm")))
        if ld == 0:
            K.same("alarm", got[1][0], "for funded accounts: enter the days and the P&L in group 4 of the inputs", where)
        else:
            f = lambda v: float(np.interp(ld, X, v))                                                                     # noqa: E731
            a, y, z = f(mid) if ld >= 20 else mid[0] * ld / 20.0, f(yel), f(red)
            want = f"day {ld}: {usd(lp)}. Typical {usd(a)}, yellow below {usd(y)}, red below {usd(z)}" + (" (levels of day 20)" if ld < 20 else "")
            K.same("alarm", got[1][0], want, where)
            K.same("alarm's colour", got[0], "Live alarm: " + ("RED - STOP" if lp < z else "YELLOW" if lp < y else "GREEN"), where)
        plan_row(p["Your plan: buy"][0], step, E0 + timedelta(minutes=P.ny_minutes(ms)), K, where)
        K.saw("Account", p["Account"][0])
        K.saw("Your plan: buy", p["Your plan: buy"][0])


def warnings(text, nq, sec, K):
    """the 'Action' row: a wrong chart, a wrong timeframe, no overnight bars, accounts that do not exist, live accounts; and the evaluation's row on short days"""
    meta = P._META
    pnl, peak, npay = (next(t for t in meta if t.startswith(x)) for x in ("P&L now", "Highest", "Payouts taken"))
    five = next(t for t in meta if t.startswith("LUCID FUNDED"))
    b = nq.cut(len(nq.t) - 900, len(nq.t))
    ms = b.ms[-1] + 150000
    act = lambda b, **x: panel(W := P.run(text, b, sec, {k: v for k, v in x.items()}, now=ms))["Action"][0]                 # noqa: E731,F841
    K.same("warnings", act(b), "-", "as delivered")
    es = nq.cut(len(nq.t) - 900, len(nq.t))
    es.ticker = "ES1!"
    K.same("warnings", act(es), "Wrong chart: open NQ1! or MNQ1! (Nasdaq-100 futures, CME)", "ES chart")
    es.ticker = "MNQ1!"
    K.same("warnings", act(es), "-", "MNQ chart")
    for m in (15, 30, 60):
        K.same("warnings", act(nq.grouped(m).cut(-400, None)), "Use a 5-minute chart (1 to 5 minutes work)", f"{m} minutes")
    day = np.array([570 <= int(t) % 1440 < 960 for t in nq.t[-9000:]])
    i = np.flatnonzero(day) + len(nq.t) - 9000
    rth = P.Bars(nq.t[i], *(np.asarray(getattr(nq, k))[i] for k in "ohlc"), 5)
    K.same("warnings", act(rth), "No overnight bars: switch this chart to the 24-hour session (ETH)", "day session only")
    for z in ("50K", "100K", "150K"):
        K.same("warnings", act(b, **{"Account size": z + " Static"}), "Lucid has no Static accounts: choose 25K, 50K, 100K or 150K", z)
        for ph in ("EVAL", "FUNDED"):
            K.same("warnings", act(b, **{"Prop firm": "Topstep", "Phase": ph, "Account size": z + " Static"}), "-", z)
    K.same("warnings", act(b, **{"Prop firm": "Topstep", "Phase": "LIVE"}), "Topstep live account: not modelled. The trades are the FUNDED plan; follow Topstep's own drawdown and payout rules", "")
    for z, mll in (("25K", 1000), ("50K", 2000), ("100K", 3000), ("150K", 4500)):                                          # Lucid's live account
        for p_, pk, n, want in ((mll - 1, mll - 1, 0, f"No withdrawal until the live profit reaches ${mll} (an earlier one locks the drawdown at +$100 at once)"),
                                (mll, mll, 0, "-"), (mll + 100, mll + 100, 0, "-"), (mll + 700, mll + 700, 0, f"WITHDRAW $600 (everything above ${mll + 100})"),
                                (mll + 700, mll + 900, 2, f"WITHDRAW $600 (everything above ${mll + 100})"), (100 + mll * 0.2 - 1, mll + 100, 1, f"Cushion below ${mll * 0.2:.0f}: stop trading this account"),
                                (100 + mll * 0.2, mll + 100, 1, "-")):
            K.same("warnings, live", act(b, **{"Phase": "LIVE", "Account size": z, pnl: float(p_), peak: float(pk), npay: n}), want, f"{z} {p_} {pk} {n}")
    # the evaluation's row on a normal day, a half day and a Good Friday with the jobs report
    for d, hm, want in (("2026-11-18", 600, None), ("2025-11-28", 600, "half day: only the overnight trade"), ("2023-04-07", 540, "Good Friday: no drive")):
        t = np.datetime64(d, "D").astype(int) * 1440 + hm
        i = int(np.searchsorted(nq.t, t, "right"))
        W = P.run(text, nq.cut(i - 900, i), sec, {}, now=P.to_ms(int(t)) + 30000)
        row = panel(W)["Today's eval trigger"][0]
        K.same("evaluation's trigger today", row if want else row[:4] in ("used", "free"), want or True, d)


SPARE = {"3": "$3,000", "4": "$3,000", "5": "$5,400", "6": "$5,400"}
PRICE = {"1": "$50.30", "2": "$75", "3": "$88.20", "4": "$199", "5": "$226.10", "6": "$279"}


def plan_row(txt, step, t, K, where):
    pace = "one every 7 trading days" if t.date() <= date(2027, 9, 20) else "one as soon as a place is free"
    if step.startswith("Start"):
        nxt = [(i + 1, d) for i, d in enumerate(plan_dates()) if d >= t.date()]
        want = f"Next date: {nxt[0][1].month}/{nxt[0][1].day} (number {nxt[0][0]} of 19)." if nxt else "Next date: none, all 19 are over."
        K.same("plan, the next date", want in txt and "$50.30" in txt, True, where + txt)
        return
    s = step[0]
    ok = PRICE[s] in txt and pace in txt and step[2:].split(" ")[1] in txt and (s not in SPARE or f"if {SPARE[s]} is left after buying it" in txt)
    K.same("plan, price and pace", ok, True, where + txt)


def dates(text, sec, K):
    """the plan's row over time, for every step"""
    for step in P._META[next(t for t in P._META if t.startswith("The step"))]["options"]:
        d = date(2026, 12, 22)
        while d < date(2027, 12, 20):
            t = datetime(d.year, d.month, d.day, 12, 0)
            b = bars(t, days=1 if not shut(d) else 5)
            W = P.run(text, b, sec, {next(x for x in P._META if x.startswith("The step")): step}, now=P.to_ms(int((t - E0).total_seconds() // 60)))
            plan_row(panel(W)["Your plan: buy"][0], step, t, K, str(d))
            d += timedelta(days=1 if step.startswith("Start") and d < date(2027, 7, 1) else 9)


def main():
    folder, pine, out = sys.argv[1:4]
    q, n = (int(x) for x in sys.argv[4].split("/")) if len(sys.argv) > 4 else (0, 1)
    text = open(pine, encoding="utf-8").read()
    nq, sec = C.feeds(folder)
    P._META = P.run(text, nq.cut(0, 50), sec).meta
    K = Count()
    clock(text, folder, sec, q, n, K)
    sessions(text, nq, sec, folder, q, n, K)
    account(text, nq, sec, folder, q, n, K)
    if q == 0:
        dates(text, sec, K)
        warnings(text, nq, sec, K)
        closings(text, nq, sec, K)
    L = [f"{k:45s}{v:7d} compared, {sum(1 for x in K.bad if x[0] == k)} differ" for k, v in K.n.items()]
    L += [f"   DIFF {x}" for x in K.bad[:12]]
    L += [f"   seen in {k}: {len(v)} kinds of text" for k, v in K.seen.items()]
    print("\n".join(L))
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(L + [f"\n{k}\n" + "\n".join("  " + x for x in sorted(v)) for k, v in K.seen.items()]) + "\n")


if __name__ == "__main__":
    main()
