#!/usr/bin/env python3
"""Round 17's independent checks (PREREG_R17.md, checks 2 and 4), written apart from r17_sleeves.py.

usage: ONR_OD_K=0.05 python3 -I r17_check.py FUT_DATA_DIR RESULTS_DIR
  2. SMT, PDL and MID per contract, rebuilt from the engine's own session bars (engine.Sessions on NQFUT.npz; ES read
     straight from SPXUSD.npz by bar start time; prior RTH levels from engine.rth_sessions), at 0 and 1 tick, equal to
     legs.json on every session to $0.01.
  4. Every pool's net a year from pool_events.json.gz by round 16's separate cash code (r16_check.check_pools), within $1.
"""
import datetime as dt
import json
import os
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import Sessions, load_npz, rth_sessions, sess_cols  # noqa: E402
from r16_check import TICK, POINT_USD, RT, bars, check_pools, day_of  # noqa: E402


def es_bars(dd):
    """{session: {minute after 18:00 the bar starts: (high, low)}} for ES."""
    t, o, h, l, c = load_npz(os.path.join(dd, "SPXUSD.npz"))
    mins, day = sess_cols(t)
    out = defaultdict(dict)
    for m, d, hi, lo in zip(mins, day, h, l):
        out[int(d)][int(m)] = (hi, lo)
    return out


def quarter_skip():
    out = set()
    for y in range(2005, 2030):
        for mo in (3, 6, 9, 12):
            f = dt.date(y, mo, 15)
            while f.weekday() != 4:
                f += dt.timedelta(days=1)
            out |= {f - dt.timedelta(days=3), f - dt.timedelta(days=2)}
    return out


def run(bs, side, start, E, stop, slip):
    """Hold from the bar starting `start` to the 15:55 bar's open; the stop at `stop` or the gapped open.
    Returns (exit minute, $ per contract)."""
    for q in sorted(bs):
        if q < start:
            continue
        if q >= 1315:
            out, xm = bs[q][0], q
            break
        o_, h_, l_, c_ = bs[q]
        if (side == 1 and l_ <= stop) or (side == -1 and h_ >= stop):
            out, xm = (o_ if (side == 1 and o_ <= stop) or (side == -1 and o_ >= stop) else stop), q
            break
    else:
        xm = max(bs)
        out = bs[xm][3]
    out -= side * slip
    return xm, round((out - E) * side * POINT_USD - RT, 6)


def nxt_bar(bs, m):
    q = [x for x in sorted(bs) if m < x <= 1260]
    return q[0] if q else None


def smt(S, es, d, slip):
    bs, eb = bars(S, d), es.get(d, {})
    adr = S.S[d]["adr"]
    hi = lo = ehi = elo = None
    for m in range(930, 1260, 5):
        if m not in bs:
            continue
        h, l = bs[m][1], bs[m][2]
        got = []
        if m >= 960 and m in eb and hi is not None and ehi is not None:
            if h > hi and eb[m][0] <= ehi:
                got.append((-1, h))
            if l < lo and eb[m][1] >= elo:
                got.append((1, l))
        hi, lo = (h, l) if hi is None else (max(hi, h), min(lo, l))
        if m in eb:
            ehi, elo = (eb[m][0], eb[m][1]) if ehi is None else (max(ehi, eb[m][0]), min(elo, eb[m][1]))
        if len(got) == 1:
            side, x = got[0]
            q = nxt_bar(bs, m)
            if q is None:
                return []
            E = bs[q][0] + side * slip
            return [(side, run(bs, side, q, E, x - side * 0.1 * adr, slip)[1])]
    return []


def pdl(S, rth, d, slip):
    prior = [x for x in rth if x < d]
    if not prior or day_of(d) in SKIP:
        return []
    ph, pl = rth[max(prior)]["h"], rth[max(prior)]["l"]
    bs = bars(S, d)
    adr = S.S[d]["adr"]
    seen, trades, free_from = set(), [], -1
    for m in range(930, 1260, 5):
        if m not in bs:
            continue
        x = bs[m][3]
        side = 1 if x > ph else -1 if x < pl else 0
        if side == 0 or side in seen:
            continue
        seen.add(side)
        if len(trades) == 2 or m < free_from:
            continue
        q = nxt_bar(bs, m)
        if q is None:
            continue
        E = bs[q][0] + side * slip
        xm, usd = run(bs, side, q, E, E - side * 0.25 * adr, slip)
        trades.append((side, usd))
        free_from = xm
    return trades


def mid(S, d, slip):
    bs = bars(S, d)
    rng = [bs[m] for m in range(1050, 1170, 5) if m in bs]
    if not rng:
        return []
    hi, lo = max(b[1] for b in rng), min(b[2] for b in rng)
    for m in range(1170, 1260, 5):
        if m not in bs:
            continue
        x = bs[m][3]
        side = 1 if x > hi else -1 if x < lo else 0
        if side:
            q = nxt_bar(bs, m)
            if q is None:
                return []
            E = bs[q][0] + side * slip
            return [(side, run(bs, side, q, E, 0.5 * (hi + lo), slip)[1])]
    return []


SKIP = quarter_skip()


def check_legs(S, es, rth, legs):
    for slip in (0.0, TICK):
        ref = legs[str(slip)]
        n = defaultdict(int)
        for d in S.days:
            d = int(d)
            if np.isnan(S.S[d]["adr"]):
                mine = {}
            else:
                mine = {"SMT": smt(S, es, d, slip), "PDL": pdl(S, rth, d, slip), "MID": mid(S, d, slip)}
            r = ref.get(str(d), {})
            for nm in ("SMT", "PDL", "MID"):
                a, b = r.get(nm, []), mine.get(nm, [])
                assert len(a) == len(b) and all(x[0] == y[0] and abs(x[1] - y[1]) < 0.01 for x, y in zip(a, b)), (d, slip, nm, a, b)
                n[nm] += len(b)
        assert not set(ref) - {str(int(d)) for d in S.days}
        print(f"check 2 ({int(slip / TICK)} tick): {n['SMT']} SMT, {n['PDL']} PDL and {n['MID']} MID trades rebuilt from the engine's bars, all equal to $0.01", flush=True)


if __name__ == "__main__":
    dd, out = sys.argv[1], sys.argv[2]
    nq = load_npz(os.path.join(dd, "NQFUT.npz"))
    S = Sessions(nq, load_npz(os.path.join(dd, "SPXUSD.npz")), tf=5)
    check_legs(S, es_bars(dd), rth_sessions(*nq), json.load(open(os.path.join(out, "legs.json"))))
    check_pools(S, out)
