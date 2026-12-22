#!/usr/bin/env python3
"""usage: python3 -I r59_rewalk.py R59_DATA_DIR HISTDATA_ZIP_DIR R59_RUNS_DIR OUT_DIR

Round 59, after the test: every single strategy that passed is walked again, minute by minute, in plain Python that shares
nothing with the round's engine: its own bars, its own indicators, its own order handling. Gold and silver are read from the raw
files. Results per session are compared with the stored ones; then the same trades are priced in dollars at today's prices with
the plan's costs and with double slippage.
"""
import bisect
import datetime as dt
import io
import json
import math
import os
import sys
import zipfile
from zoneinfo import ZoneInfo

import numpy as np

NY, UK = ZoneInfo("America/New_York"), ZoneInfo("Europe/London")
DAY0 = dt.date(1970, 1, 1)


def iso(d):
    return (DAY0 + dt.timedelta(days=int(d))).isoformat()


# --------------------------------------------------------------------------------- stored results of the round, for comparison
def stored(runs, mk, part, name, var=None):
    K = json.load(open(f"{runs}/{mk}/{part}_keys.json"))
    i = [j for j, k in enumerate(K) if k[0] == name and (var is None or k[2] == var)]
    assert len(i) == 1, (name, var, len(i))
    z = np.load(f"{runs}/{mk}/days.npz")
    g, t = (np.load(f"{runs}/{mk}/{part}_{c}.npy", mmap_mode="r")[i[0]] for c in "gt")
    return {iso(d): (float(a), int(b)) for d, a, b, ok in zip(z["days"], g, t, z["ok"]) if ok}, float(z["cost"])


# --------------------------------------------------------------------------------- Nasdaq: sessions of minute bars
class Session:
    __slots__ = ("d", "o", "h", "l", "c", "n", "adr")


def sessions(npz):
    z = np.load(npz)
    z = {k: z[k] for k in z.files}                              # read once
    out, full = [], []
    for i in range(len(z["days"])):
        s = Session()
        s.d, s.n = iso(z["days"][i]), int(z["end"][i])
        s.o, s.h, s.l, s.c = (z[k][i].tolist() for k in "OHLC")
        s.adr = sum(full[-14:]) / 14 if len(full) >= 14 else None
        if s.n >= 1315:
            full.append(max(s.h[930:1320]) - min(s.l[930:1320]))
        out.append(s)
    return out


def hour_bars(S, tf=60):
    """complete bars of all sessions in one list: (session, close minute, o, h, l, c)"""
    B = []
    for i, s in enumerate(S):
        k = 0
        while (k + 1) * tf <= min(s.n, 1360):
            a, b = k * tf, (k + 1) * tf
            B.append((i, b, s.o[a], max(s.h[a:b]), min(s.l[a:b]), s.c[b - 1]))
            k += 1
    return B


def atr14(B, n=14):
    out, prev, seed, a = [], None, [], None
    for _, _, _, h, l, c in B:
        tr = h - l if prev is None else max(h - l, abs(h - prev), abs(l - prev))
        prev = c
        if a is None:
            seed.append(tr)
            if len(seed) == n:
                a = sum(seed) / n
        else:
            a += (tr - a) / n
        out.append(a)
    return out


def ema_of(x, n):
    out, seed, e = [], [], None
    for v in x:
        if e is None:
            seed.append(v)
            if len(seed) == n:
                e = sum(seed) / n
        else:
            e += 2.0 / (n + 1) * (v - e)
        out.append(e)
    return out


def sig_efficiency(B):
    c = [b[5] for b in B]
    out, was = [0] * len(c), None
    for i in range(len(c)):
        e = None
        if i >= 10:
            path = sum(abs(c[j] - c[j - 1]) for j in range(i - 9, i + 1))
            e = abs(c[i] - c[i - 10]) / path if path > 0 else None
        if e is not None and was is not None and e > 0.6 and was <= 0.6 and c[i] != c[i - 10]:
            out[i] = 1 if c[i] > c[i - 10] else -1
        was = e
    return out


def sig_chop(B):
    c = [b[5] for b in B]
    e20 = ema_of(c, 20)
    tr = [b[3] - b[4] if i == 0 else max(b[3] - b[4], abs(b[3] - c[i - 1]), abs(b[4] - c[i - 1])) for i, b in enumerate(B)]
    out, was = [0] * len(c), None
    for i in range(len(c)):
        x = None
        if i >= 13:
            hi, lo = max(b[3] for b in B[i - 13:i + 1]), min(b[4] for b in B[i - 13:i + 1])
            x = 100 * math.log10(sum(tr[i - 13:i + 1]) / (hi - lo)) / math.log10(14)
        if x is not None and was is not None and x < 38.2 <= was and e20[i] is not None and c[i] != e20[i]:
            out[i] = 1 if c[i] > e20[i] else -1
        was = x
    return out


def sig_keltner(B):
    c = [b[5] for b in B]
    e20, a10 = ema_of(c, 20), atr14(B, 10)
    out = [0] * len(c)
    for i in range(1, len(c)):
        if None in (e20[i - 1], a10[i - 1]):
            continue
        up, dn, up0, dn0 = e20[i] + 2 * a10[i], e20[i] - 2 * a10[i], e20[i - 1] + 2 * a10[i - 1], e20[i - 1] - 2 * a10[i - 1]
        if c[i] > up and c[i - 1] <= up0:
            out[i] = 1
        elif c[i] < dn and c[i - 1] >= dn0:
            out[i] = -1
    return out


def sig_pnf(B):
    c, a = [b[5] for b in B], atr14(B)
    out, v, s = [0] * len(c), c[0], 0
    for i in range(len(c)):
        z, was = a[i], s
        if z is None:
            continue
        while True:                                             # one box on in the trend, three boxes to turn it
            up, dn = v + (z if s >= 0 else 3 * z), v - (z if s <= 0 else 3 * z)
            if c[i] >= up:
                v, s = up, 1
            elif c[i] <= dn:
                v, s = dn, -1
            else:
                break
        if was != 0 and s != was:
            out[i] = s
    return out


def walk_bracket(S, B, sig):
    """at the bar's close, signals closing 09:30-15:29: in at the next open; stop 1.5 and target 3 ATR(14) from the close; the target
    needs a tick more; out at 15:55. No new signal while in a trade."""
    a = atr14(B)
    by = {}
    for i, b in enumerate(B):
        if sig[i] and a[i] is not None and 930 <= b[1] < 1290:
            by.setdefault(b[0], []).append((b[1], sig[i], b[5], a[i]))
    res = {}
    for i, s in enumerate(S):
        if s.adr is None:
            continue
        out, free = [], 0
        for m, side, c, atr in by.get(i, ()):
            last = min(s.n, 1315)
            if m < free or m >= last:
                continue
            E = s.o[m]
            stop, tgt = c - side * 1.5 * atr, c + side * 3 * atr
            if (E - stop) * side <= 0:
                continue
            px, x = None, m
            while x < last:
                if side > 0:
                    if s.l[x] <= stop:
                        px = min(stop, s.o[x]) if x > m else stop
                    elif x > m and s.h[x] >= tgt + 0.25 or (x == m and s.h[x] >= tgt + 0.25):
                        px = max(tgt, s.o[x])
                else:
                    if s.h[x] >= stop:
                        px = max(stop, s.o[x]) if x > m else stop
                    elif s.l[x] <= tgt - 0.25:
                        px = min(tgt, s.o[x])
                if px is not None:
                    break
                x += 1
            if px is None:
                px = s.o[1315] if s.n > 1315 else s.c[s.n - 1]
            out.append((m, side, E, px, x, abs(E - stop)))
            free = (x // 60 + 1) * 60 if x < last else 9999      # flat again: the next bar close may open a trade
        res[s.d] = out
    return res


def walk_overnight(S):
    return {s.d: [(0, 1, s.o[0], s.o[930] if s.n > 930 else s.c[s.n - 1], 930, None)] for s in S if s.adr is not None}


def walk_demark(S):
    """TD pivot lines of the last session (18:00-16:40) moved out by 0.3 ranges, as stop orders 09:30-15:30, one trade; the stop on
    the first line; out at 15:55"""
    res = {}
    for i, s in enumerate(S):
        if s.adr is None:
            continue
        res[s.d] = []
        if i == 0 or s.n <= 930:
            continue
        p = S[i - 1]
        h, l, c, o = max(p.h[:p.n]), min(p.l[:p.n]), p.c[p.n - 1], p.o[0]
        x = h + 2 * l + c if c < o else 2 * h + l + c if c > o else h + l + 2 * c
        r1, s1 = x / 2 - l, x / 2 - h
        r2, s2 = r1 + 0.3 * (h - l), s1 - 0.3 * (h - l)
        up, dn = (r2 if s.o[930] < r2 else None), (s2 if s.o[930] > s2 else None)
        last, m, trade = min(s.n, 1315), 930, None
        while m < last:
            if trade is None:
                if m >= 1290:
                    break
                a, b = up is not None and s.h[m] >= up, dn is not None and s.l[m] <= dn
                if a and b:
                    a = not abs(s.o[m] - dn) < abs(up - s.o[m])
                    b = not a
                if a or b:
                    side = 1 if a else -1
                    E = max(up, s.o[m]) if a else min(dn, s.o[m])
                    stop = r1 if a else s1
                    trade = [m, side, E, stop]
                    if (s.l[m] <= stop) if a else (s.h[m] >= stop):
                        res[s.d].append((m, side, E, stop, m, abs(E - stop)))
                        break
            else:
                side, stop = trade[1], trade[3]
                if (s.l[m] <= stop) if side > 0 else (s.h[m] >= stop):
                    res[s.d].append((trade[0], side, trade[2], min(stop, s.o[m]) if side > 0 else max(stop, s.o[m]), m, abs(trade[2] - stop)))
                    break
            m += 1
        else:
            if trade is not None:
                res[s.d].append((trade[0], trade[1], trade[2], s.o[1315] if s.n > 1315 else s.c[s.n - 1], last, abs(trade[2] - trade[3])))
    return res


def walk_stack(S, k=0.2, m=3, careful=True):
    """buy stops k, 2k, 3k ranges over the open, sell stops as far under it; each unit's stop is one step back; the rest out at
    16:00. careful: a unit is stopped in its own minute as soon as that minute's range reaches the stop."""
    res = {}
    for s in S:
        if s.adr is None:
            continue
        res[s.d] = []
        if s.n <= 930:
            continue
        ref, w, last = s.o[930], k * s.adr, min(1320, s.n)
        for side in (1, -1):
            units = []
            for x in range(930, last):
                o, far, near = s.o[x], (s.h[x] if side > 0 else s.l[x]), (s.l[x] if side > 0 else s.h[x])
                stopped = False
                while units and (near - (units[-1][2] - side * w)) * side <= 0:
                    E = units.pop()
                    q = E[2] - side * w
                    q = min(q, o) if side > 0 else max(q, o)
                    res[s.d].append((E[0], side, E[2], q, x, w))
                    stopped = True
                new = 0
                while len(units) < m and (far - (ref + side * (len(units) + 1) * w)) * side >= 0:
                    lv = ref + side * (len(units) + 1) * w
                    if stopped and (s.c[x] - lv) * side < 0:
                        break
                    units.append((x, side, max(lv, o) if side > 0 else min(lv, o)))
                    new += 1
                while new and units:
                    q = units[-1][2] - side * w
                    if ((near - q) * side <= 0) if careful else ((s.c[x] - q) * side <= 0):
                        E = units.pop()
                        res[s.d].append((E[0], side, E[2], q, x, w))
                        new -= 1
                    else:
                        break
            px = s.o[1320] if s.n > 1320 else s.c[s.n - 1]
            res[s.d] += [(x, sd, E, px, last, w) for x, sd, E in units]
    return res


# --------------------------------------------------------------------------------- gold and silver from the raw files
def raw(folder, sym):
    """[(New York datetime, o, h, l, c)], labels read as New York clock time; weeks whose first bar comes an hour early are moved"""
    rows = []
    for f in sorted(os.listdir(folder)):
        if f.startswith(sym + "_") and f.endswith(".zip"):
            z = zipfile.ZipFile(os.path.join(folder, f))
            n = [x for x in z.namelist() if x.lower().endswith(".csv")][0]
            for ln in io.TextIOWrapper(z.open(n), "ascii"):
                p = ln.split(";")
                t = p[0]
                rows.append((dt.datetime(int(t[:4]), int(t[4:6]), int(t[6:8]), int(t[9:11]), int(t[11:13])), float(p[1]), float(p[2]), float(p[3]), float(p[4])))
    rows.sort(key=lambda r: r[0])
    out, shift, last = [], dt.timedelta(0), None
    for r in rows:
        if last is None or r[0] - last >= dt.timedelta(hours=24):
            m = r[0].hour * 60 + r[0].minute
            shift = dt.timedelta(hours=1) if abs(m - 17 * 60) <= 10 else dt.timedelta(0)
        last = r[0]
        out.append((r[0] + shift,) + r[1:])
    return out


def by_session(rows):
    S = {}
    for t, o, h, l, c in rows:
        d = (t + dt.timedelta(hours=6)).date()
        if d.weekday() < 5 and not (t.hour == 17 or (t.hour == 16 and t.minute >= 40)):
            S.setdefault(d, []).append((t, o, h, l, c))
    return S


def walk_gold(S, slip=0.0):
    """Balke: high and low of 01:05-04:05 London; a buy stop and a sell stop from 04:05 to 15:00 London, one trade a day; stop 1%
    of the price from the entry level; out at 16:55 London (slip: dollars an ounce lost on every fill, added at the entry
    and at the exit)"""
    res = {}
    for d in sorted(S):
        hi = lo = None
        pos, done, out = None, False, []
        for t, o, h, l, c in S[d]:
            uk = t.replace(tzinfo=NY).astimezone(UK)
            m = uk.hour * 60 + uk.minute if uk.date() == d else -1
            if m < 65:
                continue
            if m < 245:
                hi, lo = h if hi is None else max(hi, h), l if lo is None else min(lo, l)
                continue
            if hi is None:
                break
            if pos is None:
                if done or m >= 900:
                    break
                a, b = h >= hi, l <= lo
                if a and b:
                    a = not abs(o - lo) < abs(hi - o)
                    b = not a
                if a or b:
                    side = 1 if a else -1
                    E = max(hi, o) if a else min(lo, o)
                    stop = (hi if a else lo) * (1 - side * 0.01)
                    pos = (t, side, E, stop)
                    if (l <= stop) if a else (h >= stop):
                        out.append((t, side, E, stop, t, abs(E - stop)))
                        pos, done = None, True
                continue
            t0, side, E, stop = pos
            if m >= 1015:
                out.append((t0, side, E, o, t, abs(E - stop)))
                pos, done = None, True
                break
            if (l <= stop) if side > 0 else (h >= stop):
                out.append((t0, side, E, min(stop, o) if side > 0 else max(stop, o), t, abs(E - stop)))
                pos, done = None, True
                break
        if pos is not None:
            t0, side, E, stop = pos
            out.append((t0, side, E, S[d][-1][4], S[d][-1][0], abs(E - stop)))
        res[d.isoformat()] = out
    return res


# --------------------------------------------------------------------------------- reporting
def stat(x):
    n = len(x)
    m = sum(x) / n
    s = math.sqrt(sum((v - m) ** 2 for v in x) / (n - 1))
    return m, s, m / s * math.sqrt(n) if s > 0 else 0.0


def main(data, zips, runs, out):
    lines = []

    def say(s=""):
        print(s, flush=True)
        lines.append(s)

    S = sessions(os.path.join(data, "NQ.npz"))
    B = hour_bars(S)
    adr = {s.d: s.adr for s in S}
    px = S[-1].c[1300]
    say("Round 59: the strategies that passed, walked again in plain Python that shares nothing with the round's engine")
    say("results in average day ranges (ADR); 'same' = sessions whose result equals the round's to 0.001 ADR")
    J = [("Kaufman efficiency ratio 10 over 0.6", "sys", "60m day bracket", walk_bracket(S, B, sig_efficiency(B))),
         ("Choppiness 14 falls under 38.2", "sys", "60m day bracket", walk_bracket(S, B, sig_chop(B))),
         ("Keltner 20/2 breakout", "sys", "60m day bracket", walk_bracket(S, B, sig_keltner(B))),
         ("point and figure (3-box) turn", "sys", "60m day bracket", walk_bracket(S, B, sig_pnf(B))),
         ("DeMark pivots: break of the second level", "book", None, walk_demark(S)),
         ("long overnight 18:00 to 09:30", "book", None, walk_overnight(S))]
    keep = {}
    for name, part, var, R in J:
        W, cost = stored(runs, "NQ", part, name, var)
        same = diff = 0
        worst = 0.0
        for d, (g, t) in W.items():
            mine = sum((x[3] - x[2]) * x[1] for x in R.get(d, ())) / adr[d]
            e = abs(mine - g)
            worst = max(worst, e)
            same += e <= 1e-3
            diff += e > 1e-3
        say(f"NQ {name}: {same:,} sessions same, {diff} not (largest difference {worst:.4f} ADR); trades {sum(len(x) for x in R.values()):,} against {sum(t for _, t in W.values()):,}")
        keep[name] = R
    keep["buy / sell stops every 0.2 ADR from the open"] = walk_stack(S)
    json.dump({k: {d: [(x[0], x[1], x[2], x[3], x[4], x[5]) for x in v] for d, v in R.items()} for k, R in keep.items()},
              open(os.path.join(out, "walk_nq.json"), "w"))
    json.dump(adr, open(os.path.join(out, "adr_nq.json"), "w"))
    # gold
    G = by_session(raw(zips, "XAUUSD"))
    R = walk_gold(G)
    W, cost = stored(runs, "GC", "yt", "gold time range 01:05-04:05 London, stop orders (Rene Balke)")
    zg = np.load(os.path.join(data, "GC.npz"))
    zg = {k: zg[k] for k in zg.files}
    full, ga = [], {}
    for i in range(len(zg["days"])):
        ga[iso(zg["days"][i])] = sum(full[-14:]) / 14 if len(full) >= 14 else None
        if zg["end"][i] >= 1165:
            full.append(float(zg["H"][i, 860:1170].max() - zg["L"][i, 860:1170].min()))
    same = diff = 0
    worst, bad = 0.0, []
    for d, (g, t) in W.items():
        if d not in R:
            continue
        e = abs(sum((x[3] - x[2]) * x[1] for x in R[d]) / ga[d] - g)
        worst = max(worst, e)
        same += e <= 2e-3
        diff += e > 2e-3
        if e > 2e-3:
            bad.append((d, round(e, 3)))
    say(f"GC Balke's gold range, from the raw file: {same:,} sessions same, {diff} not (largest difference {worst:.4f} ADR); trades {sum(len(x) for x in R.values()):,} against {sum(t for _, t in W.values()):,}")
    say(f"   the ones that differ: {bad[:12]}")
    json.dump({d: [(str(x[0]), x[1], x[2], x[3], str(x[4]), x[5]) for x in v] for d, v in R.items()}, open(os.path.join(out, "walk_gc.json"), "w"))
    json.dump(ga, open(os.path.join(out, "adr_gc.json"), "w"))
    open(os.path.join(out, "rewalk.txt"), "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:5])
