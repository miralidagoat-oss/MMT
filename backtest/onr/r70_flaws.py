#!/usr/bin/env python3
"""Round 70: suspicious places in the friend's indicator, each one run through its own code (pine_run.py). The friend's file is not in this repository: it isn't ours.

usage: ONR_OD_K=0.05 python3 -I r70_flaws.py chart R59_DATA_DIR FRIENDS_FILE.pine OUT_DIR MINUTES PART/PARTS   lost "move the stop" alerts, exits behind the entry, every trade, on a chart of 1 to 5 minutes since Nov 2018
       ONR_OD_K=0.05 python3 -I r70_flaws.py frames OUT_DIR                                                     the charts of 1 to 5 minutes side by side (after all parts of "chart")
       ONR_OD_K=0.05 python3 -I r70_flaws.py rest R59_DATA_DIR FRIENDS_FILE.pine OUT_DIR DATA_DIR               the calendar, a balance typed between the two trades, a late chart, both plans in one person's accounts
       ONR_OD_K=0.05 python3 -I r70_flaws.py fixed R59_DATA_DIR FIXED_FILE.pine OUT_DIR DATA_DIR PART/PARTS      a copy of it with the six mistakes fixed: every one tried again (1 minute and 5 minutes since Nov 2018)
       ONR_OD_K=0.05 python3 -I r70_flaws.py panel DATA_DIR FILE.pine OUT_DIR PART/PARTS                        what the panel tells six random accounts at 6:35 and at 7:30 on random days, word for word"""
import datetime as dt
import glob
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pine_run as P  # noqa: E402
import r60_sim as M  # noqa: E402
import r70_check as Z  # noqa: E402

D0 = dt.date(1970, 1, 1)


def source(path):
    return open(path, encoding="utf-8").read().replace("\u00a0", " ")


def ny(ms):
    return str(np.datetime64(P.ny_minutes(ms), "m"))


def at(s):
    return P.to_ms(int(np.datetime64(s, "m").astype(int)))


def panel(W):
    return next(t for t in W.tables.values() if t.v["columns"] == 3).v["cells"]


def chart(gd, path, out, tf, part):
    tf, (q, n) = int(tf), map(int, part.split("/"))
    nq, sec = Z.minutes(gd, tf)
    cut = np.linspace(0, len(nq.t), n + 1).astype(int)
    W = P.run(source(path), nq.cut(max(0, cut[q] - 300), cut[q + 1]), sec, {}, last=False)
    moved = {t for t, _, x, _, _ in W.labels if "stop to\nentry" in x}
    lost = sorted(moved - {t for t, m in W.alerts if "MOVE THE STOP TO YOUR ENTRY" in m})
    first = [x for x in W.trades if x[1] == 3 and x[2] == 1]                                       # the user's own fresh funded account
    even = [(x[8] - x[5]) * x[3] for x in first if x[9] == "out at the entry"]
    behind = [v for v in even if v < -0.01]
    L = [f"{tf}-minute chart, part {part}: the stop has to go to the entry {len(moved)} times, {len(lost)} without its alert: {' '.join(ny(t) for t in lost)}",
         f"   6:35 trades {len(first)}, out at the entry {len(even)}, {len(behind)} of them behind it ({np.mean(behind) if behind else 0:.1f} points on average, worst {min(behind) if behind else 0:.1f})"]
    os.makedirs(out, exist_ok=True)
    np.save(os.path.join(out, f"trades_{tf}_{q}.npy"), np.array([((P.ny_minutes(x[0]) + 360 - tf) // 1440, x[2], x[3], ((x[8] - x[5]) * x[3] * 2 - 1.34) * x[4]) for x in W.trades if x[1] == 3], float))
    open(os.path.join(out, f"chart_{tf}_{q}.txt"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def frames(out):
    day = {}
    for tf in (1, 2, 3, 4, 5):
        day[tf] = {}
        for r in np.concatenate([np.load(f) for f in sorted(glob.glob(os.path.join(out, f"trades_{tf}_*.npy")))]):
            day[tf].setdefault(int(r[0]), []).append(r)
    days = sorted(set().union(*day.values()))
    print(f"{len(days)} days with a trade on one of the charts, a fresh funded account every day")
    made = lambda tf, k: sum(r[3] for r in day[tf].get(k, []))                                      # noqa: E731
    side = lambda tf, k: {r[2] for r in day[tf].get(k, []) if r[1] == 1}                            # noqa: E731
    for tf in day:
        print(f"{tf}-minute chart: total ${sum(made(tf, k) for k in days):,.0f}; {100 * np.mean([abs(made(tf, k) - made(1, k)) > 20 for k in days]):.0f}% of the days end more than $20 differently from the 1-minute chart; "
              f"another 6:35 signal on {sum(side(tf, k) != side(1, k) for k in days)} days")


def rest(gd, path, out, folder):
    import pine_check as K
    text = source(path)
    nq, sec = K.feeds(folder)
    print("The panel's next trade (New York time), the chart in a new session")
    i = int(np.searchsorted(nq.t, int(np.datetime64("2026-12-29T19:00", "m").astype(int))))
    for s, why in (("2026-12-31T19:00", "Thursday Dec 31, evening"), ("2027-01-18T08:00", "Martin Luther King Day"), ("2027-03-25T19:00", "evening before Good Friday"), ("2027-03-26T08:00", "Good Friday, closed all day"),
                   ("2027-06-18T08:00", "Juneteenth, observed"), ("2027-07-05T08:00", "July 4, observed"), ("2027-11-26T08:00", "day after Thanksgiving"), ("2027-12-24T08:00", "Christmas, observed"), ("2027-12-31T08:00", "a normal Friday")):
        print(f"   {why:28s}{panel(P.run(text, nq.cut(i - 2500, i), sec, {}, now=at(s)))[2, 0][0]}")
    a, b = ((dt.date(y, m, d) - D0).days for y, m, d in ((2011, 1, 3), (2031, 12, 31)))
    t = np.array([x for d in range(a, b) for x in (d * 1440 - 360, d * 1440 + 570)])
    flat = [np.full(len(t), 100.0)] * 4
    W = P.run(text + '\nif newDay and ok\n    alert((halfDay ? "HALF" : "FULL"), alert.freq_once_per_bar_close)\n', P.Bars(t, *flat, 5), {"CHART": P.Bars(t // 30 * 30, *flat, 30)}, {}, last=False)
    work = [d for d in range(a, b) if (D0 + dt.timedelta(days=d)).weekday() < 5]
    his, mine = {(P.ny_minutes(ms) + 360) // 1440 for ms, m in W.alerts if m == "HALF"}, {d for d in work if M.half_day(D0 + dt.timedelta(days=d))}
    print(f"   half days 2011-2031: {len(his & set(work))} there, {len(mine)} here, {len((his & set(work)) ^ mine)} differ")

    print("The 6:35 bar on a chart that is on time and on one that is 10 minutes late")
    i = int(np.searchsorted(nq.t, int(np.datetime64("2026-12-30T09:35", "m").astype(int))))
    for late in (3, 603):
        c = panel(P.run(text, nq.cut(i - 2500, i), sec, {}, now=P.to_ms(int(nq.t[i - 1])) + 300000 + 1000 * late))
        print(f"   {c[1, 0][0]}: {c[2, 0][0]} | {c[2, 1][0].splitlines()[0]}")

    print("An account with $700 of room: the balance typed after the 6:35 trade, before 7:30")
    acc = lambda bal: {"ACCOUNT 1/Type": "Funded", "ACCOUNT 1/Balance": bal, "ACCOUNT 1/Max loss level": 24000.0, "ACCOUNT 2/Type": "Off"}                                            # noqa: E731
    day = lambda ms: (P.ny_minutes(ms) + 355) // 1440                                               # noqa: E731
    by = {}
    for x in P.run(text, nq, sec, acc(24700.0), last=False).trades:
        if x[1] == 2:
            by.setdefault(day(x[0]), []).append(x)
    both = [(d, v) for d, v in by.items() if len(v) == 2 and v[0][2] == 1 and (v[0][8] - v[0][5]) * v[0][3] < -50]
    gone = []
    for d, v in both:
        loss = (v[0][8] - v[0][5]) * v[0][3] * 2 - 1.34
        i, j = (int(np.searchsorted(nq.t, d * 1440 + m)) for m in (-360, 1000))
        w = [x for x in P.run(text, nq.cut(max(0, i - 300), j), sec, acc(round(24700.0 + loss, 2)), last=False).trades if x[1] == 2 and day(x[0]) == d and x[2] == 2]
        if not w:
            gone.append(f"{np.datetime64(d, 'D')} (loss ${-loss:.0f}, stop {abs(v[1][6] - v[1][5]):.2f} points)")
    print(f"   {len(both)} of {len(by)} days have a lost 6:35 trade and a filled 7:30 order; with the new balance the order is gone on {len(gone)}: {', '.join(gone)}")

    import r69_closer as C
    D = M.Data(None, 0.0, S=C.sessions(gd, 1))
    made, n, no, other, two, opposite = Z.Minutes(D), 0, 0, 0, 0, 0

    def leg(s, bars, side, goal):
        """(minute in, minute out) of a first-hour order on that side"""
        level, one = s.top + 0.25 if side > 0 else s.low - 0.25, None
        for j in bars:
            bad, good = (s.l[j], s.h[j]) if side > 0 else (s.h[j], s.l[j])
            if one is None:
                if not 990 < s.m[j] <= 1140 or (good - level) * side < 0:
                    continue
                one, m = side * max(side * level, side * s.o[j]), s.m[j]
            elif (good - (one + side * goal)) * side >= 0.25:
                return m, s.m[j]
            if (bad - (one - side * 0.25 * s.R)) * side <= 0:
                return m, s.m[j]
        return None if one is None else (m, 1320)
    for k, d in enumerate(D.S.days):
        if d < int(np.datetime64("2018-11-26").astype(int)):
            continue
        s = made[k]
        if math.isnan(s.R) or s.half or s.top is None or s.i935 is None:
            continue
        n += 1
        bars = s.upto(s.i935, 1320)
        mid = [j for j in bars if s.m[j] == 990]
        if s.move or not mid:
            continue
        no += 1
        side = 1 if s.c[mid[0]] >= (s.top + s.low) / 2 else -1
        a, b, c = leg(s, bars, side, min(0.5 * s.R, 250)), leg(s, bars, -side, 0.5 * s.R), leg(s, bars, side, 0.5 * s.R)
        other += b is not None
        two += a is not None and b is not None
        opposite += bool(a and b and (c is None or b[0] < c[0]) and max(a[0], b[0]) < min(a[1], b[1]))       # this book takes the side that fills first
    print(f"Both plans in one person's accounts, {n} full days since Nov 26 2018: {no} without a 6:35 trade; the side the friend doesn't order fills on {other}, both sides on {two}; opposite positions at the same time on {opposite}")


def fixed(gd, path, out, folder, part):
    import pine_check as K
    from r64_reminders import easter
    q, n = map(int, part.split("/"))
    text, L, bad = source(path), [], []

    def say(ok, what):
        L.append(("ok   " if ok else "BAD  ") + what)
        if not ok:
            bad.append(what)
    for tf in (1, 5):
        nq, sec = Z.minutes(gd, tf)
        cut = np.linspace(0, len(nq.t), n + 1).astype(int)
        bars = nq.cut(max(0, cut[q] - 300), cut[q + 1])
        W = P.run(text, bars, sec, {}, last=False)
        moved = {t for t, _, x, _, _ in W.labels if "stop to\nentry" in x}
        said = {t: m for t, m in W.alerts}
        late = {t for t in moved if ny(t)[11:] >= ("15:59" if tf == 1 else "15:55")}                # 1:00 PM: everything is closed, nothing to move
        lost = [t for t in moved - late if "MOVE THE STOP TO YOUR ENTRY" not in said.get(t, "")]
        two = [t for t in moved - late if "ONR 7:30 AM" in said[t] or "ONR 10:00 AM" in said[t]]
        say(not lost, f"{tf}-minute chart, part {part}: the stop goes to the entry {len(moved - late)} times, the alert says so every time; on {len(two)} bars together with the 7:30 or 10:00 message")
        say(not any("Leave the stop" in m for m in said.values()) and all("Price already back behind it? Close the trade at the market price." in said[t] for t in moved - late), f"   the words after it are the new ones, {len(said)} alerts")
        for t in two:                                                    # the panel's top line on that bar
            i = bars.ms.index(t) + 1
            top = panel(P.run(text, bars.cut(max(0, i - 3000 // tf), i), sec, {}, now=t + tf * 60000 + 2000))[2, 0][0]
            say("MOVE THE STOP TO YOUR ENTRY" in top and ("7:30" in top or "10:00" in top), f"   {ny(t)}: the top line has both: {top!r}")
    if q:
        return finish(out, part, L, bad)
    # the calendar, day by day
    a, b = ((dt.date(y, m, d) - D0).days for y, m, d in ((2011, 1, 3), (2031, 12, 31)))
    t = np.array([x for d in range(a, b) for x in (d * 1440 - 360, d * 1440 + 570)])
    flat = [np.full(len(t), 100.0)] * 4
    W = P.run(text + '\nif newDay and ok\n    alert((f_closed(time + 18 * 3600000) ? "SHUT" : "OPEN"), alert.freq_once_per_bar_close)\n', P.Bars(t, *flat, 5), {"CHART": P.Bars(t // 30 * 30, *flat, 30)}, {}, last=False)
    shut = {(P.ny_minutes(ms) + 360) // 1440 for ms, m in W.alerts if m.endswith("SHUT")}
    want = set()
    for d in range(a, b):
        x = D0 + dt.timedelta(days=d)
        new = [dt.date(x.year, 1, 1)] if dt.date(x.year, 1, 1).weekday() < 5 else [dt.date(x.year, 1, 2)] if dt.date(x.year, 1, 1).weekday() == 6 else []
        xmas = dt.date(x.year, 12, 25)
        xmas += dt.timedelta(days={5: -1, 6: 1}.get(xmas.weekday(), 0))
        if x.weekday() > 4 or M.half_day(x) or x == easter(x.year) - dt.timedelta(days=2) or x in new or x == xmas:
            want.add(d)
    say(shut == want, f"{b - a} days 2011 to 2031: {len(want)} without trades (weekends, holidays, half days, {len([1 for y in range(2011, 2032)])} Good Fridays), {len(shut ^ want)} differ from this book's calendar")
    nq, sec = K.feeds(folder)
    i = int(np.searchsorted(nq.t, int(np.datetime64("2026-12-29T19:00", "m").astype(int))))
    for s, w in (("2027-03-25T19:00", "Monday 6:35 AM"), ("2027-03-26T08:00", "Monday 6:35 AM"), ("2026-12-31T19:00", "Monday 6:35 AM"), ("2027-01-04T08:00", "6:35 AM")):
        top = panel(P.run(text, nq.cut(i - 2500, i), sec, {}, now=at(s)))[2, 0][0]
        say(top == "Next trade: " + w, f"   {s}: {top}")
    # other charts
    one, sec1 = Z.minutes(gd, 1, "2026-06-01", "2026-11-20")
    for tf in (2, 3, 4, 10, 15, 30):
        W = P.run(text, one.grouped(tf), sec1, {}, now=at("2026-11-20T15:00"))
        say(not W.trades and not W.alerts and panel(W)[2, 0][0].startswith("Use a 1 or 5 minute chart"), f"{tf}-minute chart: {len(W.trades)} trades, {len(W.alerts)} alerts, the panel says: {panel(W)[2, 0][0]}")
    # a late chart
    i = int(np.searchsorted(nq.t, int(np.datetime64("2026-12-30T09:35", "m").astype(int))))
    end = P.to_ms(int(nq.t[i - 1])) + 300000
    for lag, is_late in ((2, False), (65, False), (125, True), (603, True)):
        W = P.run(text, nq.cut(i - 2500, i), sec, {}, now=end + 1000 * lag)
        top, msg = panel(W)[2, 0][0], W.alerts[-1][1]
        say(("THE CHART IS LATE" in top) == is_late == ("MINUTES LATE" in msg) and "6:35 TRADE: SELL" in top, f"{lag} seconds after 6:35 the bar arrives: {top!r}; the alert ends with {msg.splitlines()[-1][:70]!r}")
    for s, off, is_late in (("2026-12-30T09:37", 0, False), ("2026-12-30T11:02", 0, False), ("2026-12-30T11:02", 600, True), ("2026-12-30T17:30", 0, False), ("2026-12-31T20:00", 0, False), ("2027-01-01T10:00", 0, False), ("2026-11-27T12:00", 0, False)):
        m = int(np.datetime64(s, "m").astype(int))                       # a bar still forming, and times at which nothing trades
        j = int(np.searchsorted(nq.t, m - off // 60, "right"))
        top = panel(P.run(text, nq.cut(j - 2500, j), sec, {}, now=at(s), running=True))[2, 0][0]
        say(("THE CHART IS LATE" in top) == is_late, f"   {s}, prices {off // 60} minutes old: {top.splitlines()[0]!r}")
    say(text.count("Update them after 1:00 PM, never between the 6:35 and the 7:30 trade: a loss would count twice.") == 6, "the six accounts' tooltips say when to type the balances")
    finish(out, part, L, bad)


def words(s, acc, when, shown, typed):
    """the panel's two cells for one account, worked out from the session's bars alone: s r69_check.Session at the prices of the day, without slippage; typed: the max loss level in the settings"""
    ev, pnl, top, best, paid = acc
    balance = 25000.0 + pnl
    pnl = balance - 25000.0                                              # as the panel gets it
    need = max(1250.0, best / 0.4)
    room = balance - max(typed, min(balance - 1000.0, 25100.0))          # a level that wasn't updated can't be lower than the balance allows
    px = lambda x: f"{math.floor(x * 4 + 0.5) / 4:.2f}"                                              # noqa: E731
    pt = lambda x: f"{math.floor(x * 100 + 0.5) / 100:.2f}".rstrip("0").rstrip(".") + " pts"         # noqa: E731
    left = f"room ${math.floor(max(room, 0) + 0.5)}\n" + (f"${math.floor(max(need - pnl, 0) + 0.5)} to pass" if ev else "payout after 5 days of $100+" if pnl >= 1000 else f"${math.floor(1000 - pnl + 0.5)} to payout")
    if ev and pnl >= need:
        return left, "PASSED, don't trade it"
    if room < (50 if ev else 75):
        return left, "NO ROOM LEFT, don't trade it"
    day, goal = min(600.0, room - (5 if ev else 10)), max(20.0, min(500.0, max(need - pnl, 0) + 15)) if ev else 500.0
    most = max(1, min(10, math.floor(750 / s.R + 0.5))) if ev else 1

    def ticket(share, have, want, side, entry, kind):
        n = max(1, min(most, math.floor(have / 21.34)))
        stop, take = Z.lower(min(share * s.R, (have - n * 1.34) / (2 * n))), Z.upper(want / (2 * n))
        if kind == 2:
            take = min(take, Z.upper(500 / (2 * n)), math.floor(2 * s.R + 0.5) / 4)
        if stop < 10 or take <= 0:
            return None
        t = ("BUY" if side > 0 else "SELL") + (" STOP" if kind == 2 else "") + f" {n} MNQ" + (f" at {px(entry)}" if kind == 2 else " now") + f"\nstop {px(entry - side * stop)} ({pt(stop)}), target {px(entry + side * take)} ({pt(take)})"
        if kind == 1:
            far = Z.upper(0.1 * s.R)
            t += f"\nat {px(entry + side * far)} ({pt(far)}) move the stop to your entry"
        return t
    if when == 935:
        t = ticket(0.5, day, goal, s.move, s.c[s.i935], 1) if s.move else None
        return left, "TAKE IT: " + t if t else "Nothing now, next: " + ("order at 7:30 AM" if not s.move else shown)
    w = []
    tr, _ = Z.plain_day(s, room, pnl, best, ev, 0.0, Z.FEE, when=w)
    first = [(a, b) for a, b in zip(tr, w) if a[0] == "6:35"]
    made, free = 0.0, True
    if first:
        a, b = first[0]
        if b[1] > 990:                                                   # still in it at 7:30
            return left, f"IN: {'BUY' if a[1] > 0 else 'SELL'} {a[2]} MNQ from {px(a[3])}"
        made = a[2] * (2 * (a[4] - a[3]) * a[1] - Z.FEE)
        free = a[5] != "target"
    at_ = [j for j in range(len(s.m)) if s.m[j] == 990][0]
    side = s.move or (1 if s.c[at_] >= (s.top + s.low) / 2 else -1)
    small = s.move and not first                                         # the 6:35 stop would have been under 10 points: no more trades that day
    t = ticket(0.25, day + made, goal - made, side, s.top + 0.25 if side > 0 else s.low - 0.25, 2) if free and not small else None
    return left, f"ORDER: {t}\ncancel at 10:00 AM if not filled" if t else ("Done: " + {"target": "target hit"}.get(first[0][0][5], "stop") if first else "Nothing now")


def panel_words(data, path, out, part):
    import pine_check as K
    q, n = map(int, part.split("/"))
    text, rng = source(path), np.random.default_rng(700 + q)
    nq, sec = K.feeds(data)
    D = M.Data(data, 0.0)
    days, made = [i for i, d in enumerate(D.S.days) if not np.isnan(D.adr[i]) and not D.half[i]], K.Days(D)
    L, count, bad, kinds = [], 0, 0, {}
    for _ in range(150):
        i = int(rng.choice(days))
        s = made[i]
        if s.i935 is None or s.top is None or 990 not in s.m:
            continue
        acc = [Z.random_account(rng) for _ in range(6)]
        x, typed = {}, [24000.0 if rng.random() < 0.25 else 25000.0 + Z.level(k[2], k[4]) for k in acc]
        for j, (ev, pnl, top, best, paid) in enumerate(acc, 1):
            x.update({f"ACCOUNT {j}/Type": "Eval" if ev else "Funded", f"ACCOUNT {j}/Name": f"A{j}", f"ACCOUNT {j}/Balance": 25000.0 + pnl, f"ACCOUNT {j}/Max loss level": typed[j - 1], f"ACCOUNT {j}/Best day": best})
        d = int(D.S.days[i])
        for when in (935, 990):
            a, b = np.searchsorted(nq.t, d * 1440 - 360), np.searchsorted(nq.t, d * 1440 - 360 + when)
            c = panel(P.run(text, nq.cut(a, b), sec, x, now=P.to_ms(d * 1440 - 360 + when) + 3000))
            for j, k in enumerate(acc, 1):
                left, right = words(s, k, when, c[2, j][0].split("next: ")[-1], typed[j - 1])
                got = c[2, j][0]
                same = c[1, j][0] == left and c[0, j][0] == f"A{j}" and (got == right if right.startswith(("TAKE", "ORDER", "PASSED", "NO ROOM", "Nothing now, next")) else got.startswith(right) or right.startswith("Done: stop") and got.startswith(("Done: stopped out", "Done: out at the entry", "Done: trailing stop")))
                count += 1
                kinds[right.split(" ")[0].strip(":,")] = kinds.get(right.split(" ")[0].strip(":,"), 0) + 1
                if not same:
                    bad += 1
                    if bad < 5:
                        L.append(f"DIFF {np.datetime64(d, 'D')} {when} {k} range {s.R:.2f}\n  want {left!r} {right!r}\n  got  {c[1, j][0]!r} {got!r}")
    L.append(f"part {part}: {count} accounts on the panel at 6:35 and 7:30, {bad} differ; {kinds}")
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, f"panel_{q}.txt"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def finish(out, part, L, bad):
    os.makedirs(out, exist_ok=True)
    L.append(f"part {part}: {len(bad)} of {len(L)} checks failed")
    open(os.path.join(out, f"fixed_{part.split('/')[0]}.txt"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    {"chart": chart, "frames": frames, "rest": rest, "fixed": fixed, "panel": panel_words}[sys.argv[1]](*sys.argv[2:])
