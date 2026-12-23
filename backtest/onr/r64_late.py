#!/usr/bin/env python3
"""Round 64, for information: what being late costs at each of the day's three times, minute by minute, on 1-minute Nasdaq bars.

usage: ONR_OD_K=0.05 python3 -I r64_late.py DATA_DIR R59_DATA_DIR OUT_DIR
       ONR_OD_K=0.05 python3 -I r64_late.py DATA_DIR R59_DATA_DIR OUT_DIR check      (the morning trades again on the plan's own 5-minute MNQ bars)

The drive's signal is there at 9:35 New York time (6:35 AM Pacific): the first 5 minutes moved at least 0.05 of the average range (ADR, the last 14
full sessions). Every trade is entered 0 to 60 minutes later, in the same direction and with the same distances from the price it then gets:
  the funded drive (stop 0.35 ADR, a second contract at +0.15 ADR, trail 0.25 ADR, out at 16:00),
  the evaluation's bracket at the size of today's Lucid 25K (stop 0.56 ADR, target 0.47 ADR),
  the ORB leg of the big Topstep accounts (stop 0.10 ADR, target 1 ADR).
The other two times of the day: the overnight trade of 3:10 PM from Dec 2019 on (funded: stop 0.5 ADR; evaluation: the bracket; out at 9:30), entered late,
and the first hour's orders of 7:30 AM (stop 0.25 ADR, target 0.5 ADR) placed late. A level that was touched before is a missed trade that day, or is taken
with a market order in the direction of that first touch.
Late with a market order, or late with a limit order at the price of 9:35 (same stop and target as on time; it counts until 10:30, else no trade).
Results in average ranges a contract, after 0.75 tick a market fill and $1.00 a round turn. 2010-18 (before Nov 26 2018 an index CFD) was never used to choose
a setting of this trade."""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_sim as M  # noqa: E402

A0, OPEN, CLOSE = 935, 930, 1320
LATE = (0, 1, 2, 3, 4, 5, 10, 15, 20, 30, 45, 60)
LATE_ON = (0, 1, 2, 5, 10, 15, 30, 60, 120, 240)
LATE_IB = (0, 1, 2, 5, 10, 15, 30, 60)
SLIP, COMM = 0.1875, 1.0
NOW = 536.0                                                      # points: the average range after Dec 21 2026
PARTS = (("2011-18, never used", "2010-11-15", "2018-12-31"), ("Dec 2019 - Nov 2022", "2019-12-02", "2022-11-30"), ("Dec 2022 - Nov 2026", "2022-12-01", "2026-11-20"),
         ("Dec 2019 - Nov 2026", "2019-12-02", "2026-11-20"))
KINDS = ("funded drive", "evaluation", "ORB leg")


def dn(s):
    return int(np.datetime64(s, "D").astype(int))


def signals(z):
    """per session: average range, the drive's side and its price"""
    O, H, L, C, end, days = (z[k] for k in ("O", "H", "L", "C", "end", "days"))
    half = np.array([bool(M.half_day(np.datetime64(int(d), "D").astype(object))) for d in days])
    full = (end >= CLOSE) & ~half
    rng = H[:, OPEN:CLOSE].max(axis=1) - L[:, OPEN:CLOSE].min(axis=1)
    adr = np.full(len(days), np.nan)
    last = []
    for k in range(len(days)):
        if len(last) >= 14:
            adr[k] = np.mean(last[-14:])
        if full[k]:
            last.append(rng[k])
    E0 = C[:, A0 - 1]
    move = (E0 - O[:, OPEN]) / adr
    side = np.where(np.abs(move) >= 0.05, np.sign(move), 0).astype(int)
    side[~full | np.isnan(adr)] = 0
    return adr, side, E0


def trade(kind, o, h, l, c, a, s, entry, A, zoom, known=None):
    """result in ranges of one contract entered at `entry` (slippage in it) before bar a; zoom: today's points per point of that day, so that costs weigh
    what they weigh today"""
    slip, cost = SLIP / zoom, COMM / zoom
    if kind == 0:
        v = M._pyr(o, h, l, c, a, CLOSE, s, entry, A, slip, cost)
    else:
        sd, td = ((0.56, 0.47), (0.10, 1.00))[kind - 1]
        px, _, _ = M._walk(o, h, l, c, a, CLOSE, s, entry, sd * A, td * A, slip)
        v = (px - entry) * s * 2.0 - cost
    return v / (2.0 * A)


def run(z):
    O, H, L, C = (z[k] for k in "OHLC")
    adr, side, E0 = signals(z)
    ks = np.flatnonzero(side)
    res = np.full((len(ks), len(LATE), 3, 2), 0.0)               # market, limit
    drift, filled = np.zeros((len(ks), len(LATE))), np.zeros((len(ks), len(LATE)), bool)
    for i, k in enumerate(ks):
        o, h, l, c, s, A = O[k], H[k], L[k], C[k], int(side[k]), adr[k]
        zoom = NOW / A
        slip = SLIP / zoom
        for j, m in enumerate(LATE):
            a = A0 + m
            raw = E0[k] if m == 0 else o[a]
            drift[i, j] = (raw - E0[k]) * s / A
            # a limit order at the price of 9:35: filled at once when the market is there or better, else when a bar trades a tick through it
            tick = 0.25 / zoom
            hit = a if (raw - E0[k]) * s <= 0 else next((x for x in range(a, OPEN + 60) if (l[x] <= E0[k] - tick if s > 0 else h[x] >= E0[k] + tick)), None)
            filled[i, j] = hit is not None
            for q in range(3):
                res[i, j, q, 0] = trade(q, o, h, l, c, a, s, raw + s * slip, A, zoom)
                if hit is not None:
                    at_once = hit == a and (raw - E0[k]) * s <= 0
                    res[i, j, q, 1] = trade(q, o, h, l, c, hit, s, raw if at_once else E0[k], A, zoom)
    return z["days"][ks], drift, res, filled


def others(z, dd):
    """the overnight trade and the first hour's orders: minutes late -> results in ranges, one row a signal"""
    O, H, L, C, days = (z[k] for k in ("O", "H", "L", "C", "days"))
    S = E.Sessions(E.load_npz(os.path.join(dd, "NQFUT.npz")), E.load_npz(os.path.join(dd, "SPXUSD.npz")), tf=5)
    where = {int(d): k for k, d in enumerate(days)}
    adr, side, _ = signals(z)
    night, news, ib, ib_days = [], [], [], []
    for d in S.days:
        k, s = where.get(int(d)), S.on_side(int(d))
        if k is None or np.isnan(adr[k]):
            continue
        o, h, l, c, A = O[k], H[k], L[k], C[k], adr[k]
        zoom = NOW / A
        slip, cost = SLIP / zoom, COMM / zoom
        if s != 0:
            v = []
            for m in LATE_ON:
                raw = c[9] if m == 0 else o[10 + m]
                x = raw + s * slip
                v.append([(M._walk(o, h, l, c, 10 + m, OPEN, s, x, sd * A, td * A, slip)[0] - x) * s / A - cost / (2.0 * A) for sd, td in ((0.5, 1e9), (0.56, 0.47))]
                         + [(raw - c[9]) * s / A])
            night.append(v)
            news.append(bool(E.news_night(int(d))))
    for k, d in enumerate(days):
        if z["end"][k] < CLOSE or np.isnan(adr[k]) or M.half_day(np.datetime64(int(d), "D").astype(object)):
            continue
        o, h, l, c, A = O[k], H[k], L[k], C[k], adr[k]
        zoom = NOW / A
        slip, cost = SLIP / zoom, COMM / zoom
        hi, lo, tick = h[OPEN:OPEN + 60].max(), l[OPEN:OPEN + 60].min(), 0.25 / zoom
        only, v = int(side[k]), []
        for m in LATE_IB:
            a, s = OPEN + 60 + m, 0
            for j in range(OPEN + 60, a):                              # was a level touched before the orders were placed?
                up, dn = only >= 0 and h[j] >= hi + tick, only <= 0 and l[j] <= lo - tick
                if up or dn:
                    s = 2 if up and dn else 1 if up else -1            # 2: both in one minute, no trade
                    break
            if s == 0:
                t, x = first_hour(o, h, l, c, a, hi + tick, lo - tick, only, A, slip, cost)
                y = x
            else:
                t, x, y = 0, 0.0, 0.0
                if s != 2:
                    e = o[a] + s * slip
                    y = (M._walk(o, h, l, c, a, CLOSE, s, e, 0.25 * A, 0.5 * A, slip)[0] - e) * s * 2.0 - cost
            v.append([t, x / (2.0 * A), y / (2.0 * A)])
        ib.append(v)
        ib_days.append(int(d))
    return np.array(night), np.array(news), np.array(ib), np.array(ib_days)


def first_hour(o, h, l, c, a, buy, sell, only, A, slip, cost):
    """stop orders at buy and sell until 13:00, then a bracket of 0.25 / 0.5 ranges until 16:00; both in one minute: no trade"""
    for j in range(a, 1140):
        up, dn = only >= 0 and h[j] >= buy, only <= 0 and l[j] <= sell
        if up and dn:
            return 0, 0.0
        if up or dn:
            s = 1 if up else -1
            x = (max(buy, o[j]) if up else min(sell, o[j])) + s * slip
            stop, goal = x - s * 0.25 * A, x + s * 0.5 * A
            if (l[j] <= stop) if up else (h[j] >= stop):               # the minute of the fill: only its stop counts
                return 1, (stop - s * slip - x) * s * 2.0 - cost
            px = M._walk(o, h, l, c, j + 1, CLOSE, s, x, 0.25 * A, 0.5 * A, slip)[0]
            return 1, (px - x) * s * 2.0 - cost
    return 0, 0.0


def mt(x):
    return x.mean(), x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))


def main(dd, gd, out):
    z = {k: v for k, v in np.load(os.path.join(gd, "NQ.npz")).items()}
    days, drift, res, filled = run(z)
    usd = 2.0 * NOW
    lines, rows = [], []
    say = lambda s="": (print(s, flush=True), lines.append(s))    # noqa: E731
    say("Round 64, for information: the 6:35 AM trade entered late (1-minute Nasdaq bars). Averages a trade in $ of one MNQ at today's range of 536 points ($1,072);")
    say("in brackets: against on time, and its t-value (beyond 2 is hard to call luck)")
    for nm, a, b in PARTS:
        q = (days >= dn(a)) & (days <= dn(b))
        say(f"\n{nm}: {q.sum():,} drives")
        say(f"{'late':>6s} {'price moved away':>22s} | " + " | ".join(f"{k + ', market order':>36s}" for k in KINDS) + " | " + " | ".join(f"{k + ', limit':>28s}" for k in KINDS[:2]) + " | filled")
        for j, m in enumerate(LATE):
            v, t = mt(drift[q, j]) if m else (0.0, 0.0)
            s = f"{m:3d} min {v * NOW:+7.1f} pts (t {t:+5.1f}) | "
            row = dict(period=nm, minutes_late=m, drives=int(q.sum()), moved_away_points=round(v * NOW, 2), t_moved=round(t, 2))
            parts = []
            for how, word in ((0, "market"), (1, "limit")):
                for kind in range(3 if how == 0 else 2):
                    x, base = res[q, j, kind, how], res[q, 0, kind, 0]
                    d, td = (0.0, 0.0) if m == 0 and how == 0 else mt(x - base)
                    parts.append(f"{x.mean() * usd:+7.1f} ({d * usd:+6.1f}, t {td:+4.1f})" + (f" {100 * (x > 0).mean():4.0f}% win" if how == 0 else ""))
                    row[f"{KINDS[kind].replace(' ', '_')}_{word}_usd"] = round(x.mean() * usd, 2)
                    row[f"{KINDS[kind].replace(' ', '_')}_{word}_t_against_on_time"] = round(td, 2)
            say(s + " | ".join(parts) + f" | {100 * filled[q, j].mean():3.0f}%")
            row["limit_filled_pct"] = round(100 * filled[q, j].mean(), 1)
            rows.append(row)
    night, news, ib, ib_days = others(z, dd)
    more = []
    say(f"\nThe overnight trade (3:10 PM), Dec 2019 - Nov 2026: {len(night):,} nights ({(~news).sum():,} for the evaluation, which skips the nights before news)")
    say(f"{'late':>7s} {'price moved away':>22s} | {'funded':>30s} | {'evaluation':>30s}")
    for j, m in enumerate(LATE_ON):
        a, b, g = night[:, j, 0], night[~news, j, 1], night[:, j, 2]
        (da, ta), (db, tb), (v, t) = [(0.0, 0.0) if m == 0 else mt(x) for x in (a - night[:, 0, 0], b - night[~news, 0, 1], g)]
        say(f"{m:4d} min {v * NOW:+7.1f} pts (t {t:+5.1f}) | {a.mean() * usd:+8.1f} ({da * usd:+6.1f}, t {ta:+4.1f}) | {b.mean() * usd:+8.1f} ({db * usd:+6.1f}, t {tb:+4.1f})")
        more.append(dict(what="overnight trade", minutes_late=m, signals=len(night), moved_away_points=round(v * NOW, 2), funded_usd=round(a.mean() * usd, 2),
                         funded_t_against_on_time=round(ta, 2), evaluation_usd=round(b.mean() * usd, 2), evaluation_t_against_on_time=round(tb, 2), missed_pct="", missed_made_usd="", with_a_market_order_usd=""))
    for nm, d0, d1 in PARTS:
        x = ib[(ib_days >= dn(d0)) & (ib_days <= dn(d1))]
        say(f"\nThe first hour's orders (7:30 AM), {nm}: {len(x):,} days, a trade on {100 * x[:, 0, 0].mean():.0f}% of them")
        say(f"{'late':>7s} | {'share of the trades missed':>27s} {'what those made':>16s} | {'average a day, missed = none':>32s} | {'average a day, missed = market order':>37s}")
        for j, m in enumerate(LATE_IB):
            base, miss = x[:, 0, 1], (x[:, 0, 0] > 0) & (x[:, j, 0] == 0)
            (d, t), (g, u) = ((0.0, 0.0), (0.0, 0.0)) if m == 0 else (mt(x[:, j, 1] - base), mt(x[:, j, 2] - base))
            share = 100 * miss.sum() / (x[:, 0, 0] > 0).sum()
            say(f"{m:4d} min | {share:26.0f}% {(base[miss].mean() * usd if miss.any() else 0.0):+16.1f} | {x[:, j, 1].mean() * usd:+11.1f} ({d * usd:+6.1f}, t {t:+4.1f}) "
                f"   | {x[:, j, 2].mean() * usd:+16.1f} ({g * usd:+6.1f}, t {u:+4.1f})")
            more.append(dict(what=f"first hour's orders, {nm}", minutes_late=m, signals=len(x), moved_away_points="", funded_usd=round(x[:, j, 1].mean() * usd, 2),
                             funded_t_against_on_time=round(t, 2), evaluation_usd="", evaluation_t_against_on_time="", missed_pct=round(share, 1),
                             missed_made_usd=round(base[miss].mean() * usd, 2) if miss.any() else "", with_a_market_order_usd=round(x[:, j, 2].mean() * usd, 2)))
    with open(os.path.join(out, "late_others.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, more[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(more)
    open(os.path.join(out, "late.txt"), "w").write("\n".join(lines) + "\n")
    with open(os.path.join(out, "late.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def check(dd, gd, out):
    """the drive (r64_levers.py's late trades, which the plan runs on) and the first hour's orders (written separately) on 5-minute MNQ bars"""
    import r60_scale as R
    import r63_thousand as T
    import r64_levers as V
    T.load(dd, gd, T.EDGES[:1])
    D = R._J["full"]
    f = lambda v, v0: (v.mean() * 2.0 * NOW, 0.0 if np.array_equal(v, v0) else mt(v - v0)[1])      # noqa: E731
    s = [f"The morning trades entered late, on the plan's 5-minute MNQ bars ({np.datetime64(int(D.day[0]), 'D')} to {np.datetime64(int(D.day[-1]), 'D')}); $ of one MNQ at a range of {NOW:.0f} points (t against on time)"]
    ok = D.has[:, 1]
    legs = {x: (D if x == 0 else V.late(D, x)).leg[ok] / (2.0 * D.adr[ok])[:, None] for x in (0,) + V.LATE}
    for x, v in legs.items():
        s.append(f"6:35 AM trade {5 * x:3d} min late: " + ", ".join(f"{w} {a:+6.1f} (t {t:+.1f})" for w, (a, t) in (("funded drive", f(v[:, 1], legs[0][:, 1])), ("ORB leg", f(v[:, 3], legs[0][:, 3])))))
    rows, own = [], 0.0
    for k, d in enumerate(D.S.days):
        r, A, z = D.S.S[d], D.adr[k], D.scale[k]
        if "ib" not in r or np.isnan(A) or D.half[k]:
            continue
        ib, od = r["ib"], int(D.od[k])
        a, b = ib["arm"] + 1, ib["eod"] + 1
        o, h, l, c = (x[a:b] * z for x in r["rng"][:4])
        n, buy, sell, row = b - a, ib["H"] * z + 0.25, ib["L"] * z - 0.25, []
        for x in (0,) + V.LATE:
            hit = [(od >= 0 and h[q] >= buy, od <= 0 and l[q] <= sell) for q in range(x)]
            first = next((v for v in hit if v[0] or v[1]), None)
            if first is None:
                t, v1 = M._ib(o, h, l, c, x, min(ib["end"] - a, n - 1), n - 1, ib["H"] * z, ib["L"] * z, od, A, D.slip, D.cost[k])
                v2 = v1
            else:
                t, v1, v2 = 0, 0.0, 0.0
                if first[0] != first[1]:
                    g = 1 if first[0] else -1
                    e = o[x] + g * D.slip
                    stop, goal, px = e - g * 0.25 * A, e + g * 0.5 * A, c[-1] - g * D.slip
                    for q in range(x, n):
                        if (l[q] <= stop) if g > 0 else (h[q] >= stop):
                            px = (min(stop, o[q]) if g > 0 else max(stop, o[q])) - g * D.slip
                            break
                        if (h[q] >= goal + 0.25) if g > 0 else (l[q] <= goal - 0.25):
                            px = goal
                            break
                    v2 = (px - e) * g * 2.0 - D.cost[k]
            row.append((t, v1 / (2.0 * A), v2 / (2.0 * A)))
        own = max(own, abs(row[0][1] * 2.0 * A - D.leg[k, 2]))
        rows.append(row)
    x = np.array(rows)
    assert own < 1e-9                                                                              # on time it is the plan's own leg
    for j, m in enumerate((0,) + V.LATE):
        miss = 100 * ((x[:, 0, 0] > 0) & (x[:, j, 0] == 0)).sum() / (x[:, 0, 0] > 0).sum()
        (a, t), (b, u) = f(x[:, j, 1], x[:, 0, 1]), f(x[:, j, 2], x[:, 0, 2])
        s.append(f"7:30 AM orders {5 * m:3d} min late ({len(x):,} days): {miss:3.0f}% of the trades missed; a day {a:+6.1f} (t {t:+.1f}), with a market order for the missed ones {b:+6.1f} (t {u:+.1f})")
    print("\n".join(s))
    open(os.path.join(out, "late_check.txt"), "w").write("\n".join(s) + "\n")


if __name__ == "__main__":
    (check if len(sys.argv) > 4 else main)(*sys.argv[1:4])
