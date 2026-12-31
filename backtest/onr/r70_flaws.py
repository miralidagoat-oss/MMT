#!/usr/bin/env python3
"""Round 70: suspicious places in the friend's indicator, each one run through its own code (pine_run.py). The friend's file is not in this repository: it isn't ours.

usage: ONR_OD_K=0.05 python3 -I r70_flaws.py chart R59_DATA_DIR FRIENDS_FILE.pine OUT_DIR MINUTES PART/PARTS   lost "move the stop" alerts, exits behind the entry, every trade, on a chart of 1 to 5 minutes since Nov 2018
       ONR_OD_K=0.05 python3 -I r70_flaws.py frames OUT_DIR                                                     the charts of 1 to 5 minutes side by side (after all parts of "chart")
       ONR_OD_K=0.05 python3 -I r70_flaws.py rest R59_DATA_DIR FRIENDS_FILE.pine OUT_DIR DATA_DIR               the calendar, a balance typed between the two trades, a late chart, both plans in one person's accounts"""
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


if __name__ == "__main__":
    {"chart": chart, "frames": frames, "rest": rest}[sys.argv[1]](*sys.argv[2:])
