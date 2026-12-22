#!/usr/bin/env python3
"""Round 59 data: 1-minute session matrices (18:00 to 16:40 New York time), Nov 2010 - Nov 20 2026, seven markets.

usage: python3 -I r59_data.py HISTDATA_DIR UPLOAD_DIR OUT_DIR
  HISTDATA_DIR: fetch_histdata.py zips for NSXUSD SPXUSD XAUUSD XAGUSD EURUSD GBPUSD USDJPY (2010 - Nov 2026)
  UPLOAD_DIR: the user's 1-minute NASDAQ100 / SP500 futures files (parquet, Nov 21 2018 on)

NQ and ES are the user's real futures from the Nov 26 2018 session on and HistData's index CFDs before it; gold, silver and the
three currencies are HistData spot (currencies in the futures' quote, 6J = 1/USDJPY). Prices are back-adjusted by ratio
at every futures roll and at the CFD-to-futures join, which leaves every move measured in average ranges unchanged.
S&P roll sizes come from rolls_es.json; the Nasdaq's are read from its own 18:00 gap minus 1.2 x the S&P's true move.
Clocks: the CFD labels are New York time (right before 2019, the only part used); spot files get the convention their
Sunday opens fit (r40_fx_prep.py). Checked here: the minute with the biggest jump in activity in each month of the year is 08:30.

Writes OUT_DIR/{NQ,ES,GC,SI,6E,6B,6J}.npz: O H L C V [sessions x 1360 minutes, gaps filled with the last close, V = 0],
end (minutes held), days, and OUT_DIR/data.txt.
"""
import datetime as dt
import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import r40_fx_prep as FX  # noqa: E402
import rebuild_1m as RB  # noqa: E402

NM = 1360
FIRST, LAST = "2010-11-15", "2026-11-20"
JOIN = "2018-11-26"                       # first session from the user's futures files (Nov 23 2018 is a half day)
NQ_LATER = {"2024-12-17": "2024-12-18", "2025-03-18": "2025-03-19", "2025-09-16": "2025-09-17"}   # the Nasdaq file rolled a day later
SPOT = {"GC": ("XAUUSD", False, 18), "SI": ("XAGUSD", False, 18), "6E": ("EURUSD", False, 17), "6B": ("GBPUSD", False, 17),
        "6J": ("USDJPY", True, 17)}


def dn(s):
    return int(np.datetime64(s, "D").astype(np.int64))


def sess(t):
    return ((t % 1440) - 1080) % 1440, (t + 360) // 1440


def index_cfd(src, sym):
    t, c = FX.load(src, sym)
    return t, c["o"], c["h"], c["l"], c["c"], np.zeros(len(t))


def spot(src, sym, inv, hour):
    t, c = FX.load(src, sym)
    firsts = np.flatnonzero(np.r_[True, np.diff(t) >= 24 * 60])
    days = t[firsts] // 1440
    dst = FX.is_dst(days)
    mins = t[firsts] % 1440
    summer = np.array([dst[int(d)] for d in days])
    early = np.mean(np.abs(mins[summer] - (hour - 1) * 60) <= 10)
    right = np.mean(np.abs(mins[summer] - hour * 60) <= 10)
    est = early > right
    if est:
        dd = FX.is_dst(t // 1440)
        lut = np.zeros(int(t.max() // 1440) + 1, np.int64)
        for k, v in dd.items():
            lut[k] = 60 if v else 0
        t = t + lut[t // 1440]
    firsts = np.flatnonzero(np.r_[True, np.diff(t) >= 24 * 60])
    ends = np.r_[firsts[1:], len(t)]
    moved = 0
    t = t.copy()
    for a, b in zip(firsts, ends):
        if abs(int(t[a] % 1440) - (hour - 1) * 60) <= 10:
            t[a:b] += 60
            moved += 1
    o, h, l, cl = c["o"], c["h"], c["l"], c["c"]
    if inv:
        o, h, l, cl = 1 / o, 1 / l, 1 / h, 1 / cl
    return (t, o, h, l, cl, np.zeros(len(t))), f"{'fixed EST, converted' if est else 'New York time'}; {moved} weeks moved +60 minutes"


def futures(up, pat):
    return RB.load(sorted(glob.glob(os.path.join(up, pat))))


def cut(x, a=None, b=None):
    d = (x[0] + 360) // 1440
    k = np.ones(len(d), bool)
    if a is not None:
        k &= d >= a
    if b is not None:
        k &= d < b
    return tuple(y[k] for y in x)


def scale(x, day, r):
    """prices before session `day` times r"""
    d = (x[0] + 360) // 1440
    f = np.where(d < day, r, 1.0)
    return (x[0],) + tuple(y * f for y in x[1:5]) + (x[5],)


def edge(x, day):
    """last close before the session `day` and its first open"""
    d = (x[0] + 360) // 1440
    k = int(np.searchsorted(d, day))
    return x[4][k - 1], x[1][k]


def index_pair(src, up, log):
    rolls = {dn(d): v for d, v in json.load(open(os.path.join(HERE, "rolls_es.json")))["rolls"].items()}
    nq, es = futures(up, "*NASDAQ100*.parquet"), futures(up, "*SP500*.parquet")
    rows = []
    for d in sorted(rolls):
        if d <= dn(JOIN) or d > dn(LAST):
            continue
        iso = str(np.datetime64(d, "D"))
        q = dn(NQ_LATER.get(iso, iso))
        re = 1 + rolls[d] / edge(es, d)[0]
        ec, eo = edge(es, q)
        nc, no = edge(nq, q)
        true = (eo / ec) / (re if q == d else 1.0)
        rows.append((iso, q, re - 1, (no / nc) / (1 + 1.2 * (true - 1)) - 1))
    for d, q, re, rn in rows:                             # sizes read from the raw files above, applied here
        es = scale(es, dn(d), 1 + re)
        nq = scale(nq, q, 1 + rn)
    log.append("rolls (S&P size from rolls_es.json, Nasdaq read from its gap): " + ", ".join(f"{d} {100 * a:+.2f}% / {100 * b:+.2f}%" for d, _, a, b in rows))
    out = {}
    for nm, fut, sym in (("NQ", nq, "NSXUSD"), ("ES", es, "SPXUSD")):
        cfd = index_cfd(src, sym)
        # the join: the ratio of closes on the shared minutes of the first five futures sessions
        a, b = cut(fut, dn(JOIN), dn(JOIN) + 5), cut(cfd, dn(JOIN), dn(JOIN) + 5)
        _, i, j = np.intersect1d(a[0], b[0], return_indices=True)
        r = float(np.median(a[4][i] / b[4][j]))
        cor = np.corrcoef(np.diff(np.log(a[4][i])), np.diff(np.log(b[4][j])))[0, 1]
        log.append(f"{nm}: CFD x {r:.4f} joined to your futures at {JOIN} ({len(i):,} shared minutes that week, 1-minute moves correlate {cor:.3f})")
        lo, hi = cut(cfd, None, dn(JOIN)), cut(fut, dn(JOIN))
        lo = (lo[0],) + tuple(y * r for y in lo[1:5]) + (lo[5],)
        out[nm] = tuple(np.r_[p, q] for p, q in zip(lo, hi))
    return out


def matrices(x, name, log):
    t, o, h, l, c, v = x
    s, day = sess(t)
    k = (s < NM) & (day >= dn(FIRST)) & (day <= dn(LAST))
    s, day, o, h, l, c, v = (a[k] for a in (s, day, o, h, l, c, v))
    wd = (day + 3) % 7
    k = wd < 5
    s, day, o, h, l, c, v = (a[k] for a in (s, day, o, h, l, c, v))
    ids = np.unique(day)
    si = np.searchsorted(ids, day)
    n = len(ids)
    A = [np.full((n, NM), np.nan) for _ in range(4)]
    V = np.zeros((n, NM))
    for M, a in zip(A, (o, h, l, c)):
        M[si, s] = a
    V[si, s] = v
    have = np.isfinite(A[3])
    end = NM - np.argmax(have[:, ::-1], axis=1)
    cnt = have.sum(axis=1)
    keep = cnt >= 300                                    # a session with under five hours of bars is dropped
    A = [M[keep] for M in A]
    V, have, end, ids, cnt = V[keep], have[keep], end[keep], ids[keep], cnt[keep]
    # gaps: the last close (before the first bar: the first open)
    idx = np.where(have, np.arange(NM), -1)
    idx = np.maximum.accumulate(idx, axis=1)
    ii = np.arange(len(ids))[:, None]
    last = np.where(idx >= 0, A[3][ii, np.maximum(idx, 0)], A[0][ii, np.argmax(have, axis=1)[:, None]])
    A = [np.where(have, M, last) for M in A]
    assert all(np.isfinite(M).all() for M in A)
    assert (A[1] >= np.maximum(A[0], A[3]) - 1e-9).all() and (A[2] <= np.minimum(A[0], A[3]) + 1e-9).all()
    iso = [str(np.datetime64(int(d), "D")) for d in ids]
    log.append(f"{name}: {len(ids):,} sessions {iso[0]} to {iso[-1]}; median {int(np.median(cnt)):,} of 1,360 minutes have a bar; "
               f"{int((end < 1300).sum())} sessions end before 15:40")
    # the clock: the biggest one-minute jump in activity between 08:00 and 10:30, month by month
    act = (A[1] - A[2]) / A[3]
    mon = np.array([int(x[5:7]) for x in iso])
    yr = np.array([int(x[:4]) for x in iso])
    for lab, sel in (("2011-18", yr <= 2018), ("2019-26", yr >= 2019)):
        pk = []
        for m in range(1, 13):
            p = act[sel & (mon == m)][:, 840:990].mean(axis=0)
            j = int(np.argmax(p[1:] - p[:-1])) + 841
            pk.append(f"{(18 * 60 + j) // 60 % 24:02d}:{j % 60:02d}")
        log.append(f"  {name} {lab}: the biggest jump in activity 08:00-10:30, January to December: " + " ".join(pk))
    return dict(O=A[0], H=A[1], L=A[2], C=A[3], V=V, end=end.astype(np.int64), days=ids.astype(np.int64))


def main(src, up, out):
    os.makedirs(out, exist_ok=True)
    log = []
    for nm, x in index_pair(src, up, log).items():
        np.savez(os.path.join(out, nm + ".npz"), **matrices(x, nm, log))
    for nm, (sym, inv, hour) in SPOT.items():
        x, how = spot(src, sym, inv, hour)
        log.append(f"{nm} ({sym}): labels are {how}")
        np.savez(os.path.join(out, nm + ".npz"), **matrices(x, nm, log))
    txt = "\n".join(log) + "\n"
    open(os.path.join(out, "data.txt"), "w").write(txt)
    print(txt)


if __name__ == "__main__":
    main(*sys.argv[1:4])
