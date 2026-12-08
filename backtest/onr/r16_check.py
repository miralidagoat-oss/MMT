#!/usr/bin/env python3
"""Round 16's independent checks (PREREG_R16.md, checks 2 and 4), written apart from r16_sleeves.py.

usage: ONR_OD_K=0.05 python3 -I r16_check.py FUT_DATA_DIR RESULTS_DIR
  2. F9s and B1 per contract, rebuilt from the engine's own session bars (engine.Sessions on NQFUT.npz, not research7's
     arrays), at 0 and 1 tick, equal to legs.json on every session to $0.01 (the same sessions, the same trades).
  4. Every pool's net a year, rebuilt from pool_events.json.gz with cash code written here (calendar dates, Topstep's
     monthly price on the first session on or after every 30 days while a Combine is open, Lucid's flat price, 90% of
     payouts), its mean over the 12 starts equal to stage_p.csv's within $1.
"""
import csv
import gzip
import datetime as dt
import json
import math
import os
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import Sessions, load_npz, sess_cols  # noqa: E402

TICK, POINT_USD, RT = 0.25, 2.0, 1.00
SPLIT_DAY = dt.date(2022, 12, 1)
LUCID_PRICE = {25: 50.30, 50: 88.20}
TOPSTEP_MONTH = {50: 95.0, 150: 229.0}


def day_of(d):
    return dt.date(1970, 1, 1) + dt.timedelta(days=int(d))


def bars(S, d):
    """{minute after 18:00 the bar starts: (open, high, low, close)} of one session."""
    o, h, l, c, t = S.S[d]["rng"]
    a, b = S.S[d]["i0"], S.S[d]["i1"]
    mins, _ = sess_cols(t[a:b])
    return {int(m): (o[a + q], h[a + q], l[a + q], c[a + q]) for q, m in enumerate(mins)}


def hold(bs, side, entry, stop, first_min, exit_open_min):
    """Hold from the bar starting at first_min. Out at a bar's open beyond the stop (gap) or at the stop when touched;
    else at the open of the first bar at or after exit_open_min, or the last bar's close if the session ends first."""
    last = None
    for m in sorted(bs):
        if m < first_min:
            continue
        if m >= exit_open_min:
            return bs[m][0]
        op, hi, lo, cl = bs[m]
        last = cl
        if stop is not None and ((side == 1 and lo <= stop) or (side == -1 and hi >= stop)):
            return op if (side == 1 and op <= stop) or (side == -1 and op >= stop) else stop
    return last if last is not None else entry


def f9s(S, d, slip):
    """Monday: long at the close of the 09:25 bar, stop 0.5 ADR below, out at the close of the last bar before 16:00."""
    if day_of(d).weekday() != 0 or np.isnan(S.S[d]["adr"]):
        return None
    bs = bars(S, d)
    if 925 not in bs:
        return None
    E = bs[925][3] + slip
    stop = E - 0.5 * S.S[d]["adr"]
    out = None
    for m in sorted(bs):
        if m < 930 or m >= 1320:
            continue
        op, hi, lo, cl = bs[m]
        if lo <= stop:
            out = op if op <= stop else stop
            break
        out = cl
    if out is None:
        out = E + slip
    return round((out - slip - E) * POINT_USD - RT, 6)


def sigma_table(S):
    """Per session: (up, down) levels from the 30 sessions before it that have an RTH open and close (engine.rth)."""
    keys = sorted(S.rth)
    lr = {d: math.log(S.rth[d]["c"] / S.rth[d]["o"]) for d in keys}
    out = {}
    for q in range(30, len(keys)):
        w = np.array([lr[d] for d in keys[q - 30:q]])
        s = float(np.std(w, ddof=1))
        ups, dns = w[w > 0], w[w < 0]
        ratio = (-dns.mean()) / ups.mean() if len(ups) and len(dns) else 1.0
        mult = min(1.25, 1.0 + 0.5 * (ratio - 1.0)) if ratio > 1.0 else 1.0
        o = S.rth[keys[q]]["o"]
        out[keys[q]] = (o * math.exp(0.67 * s), o * math.exp(-0.67 * s * mult), o)
    return out


def b1(S, d, lv, slip):
    """The day's B1 trades [(side, $)] per contract."""
    if d not in lv:
        return []
    up, dn, op = lv[d]
    bs = bars(S, d)
    seen, trades, free_from = set(), [], -1
    for m in range(930, 1260, 5):           # 5-minute closes from 09:35 to 15:00
        if m not in bs:
            continue
        x = bs[m][3]
        side = 1 if x > up else -1 if x < dn else 0
        if side == 0 or side in seen:
            continue
        seen.add(side)
        if len(trades) == 2 or m < free_from:
            continue
        nxt = [q for q in sorted(bs) if m < q <= 1260]
        if not nxt:
            continue
        E = bs[nxt[0]][0] + side * slip
        # exit: find it, and the bar it happens in, for the one-at-a-time rule
        xm, out = None, None
        for q in sorted(bs):
            if q < nxt[0]:
                continue
            if q >= 1315:
                xm, out = q, bs[q][0]
                break
            o_, h_, l_, c_ = bs[q]
            if (side == 1 and l_ <= op) or (side == -1 and h_ >= op):
                xm, out = q, (o_ if (side == 1 and o_ <= op) or (side == -1 and o_ >= op) else op)
                break
        if xm is None:
            q = max(bs)
            xm, out = q, bs[q][3]
        out -= side * slip
        trades.append((side, round((out - E) * side * POINT_USD - RT, 6)))
        free_from = xm
    return trades


def check_legs(S, legs):
    lv = sigma_table(S)
    for slip in (0.0, TICK):
        ref = legs[str(slip)]
        n9 = nb = 0
        for d in S.days:
            d = int(d)
            mine9 = f9s(S, d, slip)
            mineb = b1(S, d, lv, slip) if not np.isnan(S.S[d]["adr"]) else []
            r = ref.get(str(d), {})
            r9, rb = r.get("F9s", []), r.get("B1", [])
            if mine9 is None:
                assert not r9, (d, slip, "F9s", r9)
            else:
                assert len(r9) == 1 and abs(r9[0] - mine9) < 0.01, (d, slip, "F9s", r9, mine9)
                n9 += 1
            assert len(rb) == len(mineb) and all(a[0] == b[0] and abs(a[1] - b[1]) < 0.01 for a, b in zip(rb, mineb)), \
                (d, slip, "B1", rb, mineb)
            nb += len(mineb)
        extra = set(ref) - {str(int(d)) for d in S.days}
        assert not extra, extra
        print(f"check 2 ({int(slip / TICK)} tick): F9s on {n9} Mondays and {nb} B1 trades rebuilt from the engine's bars, all equal to $0.01")


def net_year(days, k0, k1, ev, typ):
    size = int(typ[1:-1])
    lucid = typ.startswith("L")
    cash = defaultdict(float)
    ends = {}
    for k, kind, aid, _ in ev:
        if kind in ("pass", "fail"):
            ends[aid] = k
    for k, kind, aid, v in ev:
        if kind == "payout":
            cash[k] += 0.9 * v
        elif kind == "buy":
            if lucid:
                cash[k] -= LUCID_PRICE[size]
            else:
                d0 = day_of(days[k])
                dend = day_of(days[ends.get(aid, len(days) - 1)])
                due = d0
                while due <= dend:
                    kk = next(q for q in range(k, len(days)) if day_of(days[q]) >= due)
                    cash[kk] -= TOPSTEP_MONTH[size]
                    due += dt.timedelta(days=30)
    total = sum(v for k, v in cash.items() if k0 <= k < k1)
    years = (day_of(days[k1 - 1]) - day_of(days[k0])).days / 365.25
    return total / years


def check_pools(S, out):
    days = [int(d) for d in S.days]
    k0 = next(k for k, d in enumerate(days) if not np.isnan(S.S[d]["adr"]) and not np.isnan(S.S[d]["score"]))
    kb = next(k for k, d in enumerate(days) if day_of(d) >= SPLIT_DAY)
    half = {"A": (k0, kb), "B": (kb, len(days))}
    events = json.load(gzip.open(os.path.join(out, "pool_events.json.gz"), "rt"))
    runs = defaultdict(list)
    for key, ev in events.items():
        typ, lab, h, off, sl = key.split("|")
        a, b = half[h]
        runs[(typ, lab, h, sl)].append(net_year(days, a + int(off), b, ev, typ))
    n = 0
    for r in csv.DictReader(open(os.path.join(out, "stage_p.csv"))):
        for sl, col in (("0", "net_year"), ("1", "net_year_1tick")):
            v = runs[(r["type"], r["variant"], r["half"], sl)]
            assert len(v) == 12, (r["type"], r["variant"], r["half"], sl, len(v))
            assert abs(np.mean(v) - float(r[col])) <= 1.0, (r["type"], r["variant"], r["half"], sl, np.mean(v), r[col])
            n += 1
    print(f"check 4: {n} pool means ({len(events)} pools) rebuilt from their events with separate cash code, all within $1")


if __name__ == "__main__":
    dd, out = sys.argv[1], sys.argv[2]
    S = Sessions(load_npz(os.path.join(dd, "NQFUT.npz")), load_npz(os.path.join(dd, "SPXUSD.npz")), tf=5)
    check_legs(S, json.load(open(os.path.join(out, "legs.json"))))
    check_pools(S, out)
