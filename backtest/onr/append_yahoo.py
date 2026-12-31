#!/usr/bin/env python3
"""Append Yahoo's NQ=F / ES=F 5-minute bars after the end of your files (asked Dec 10 2026: "you have data tho", for
the dry-stretch check to today). Your uploaded files end with the Dec 3 2026 session; Yahoo's free chart data
(query1.finance.yahoo.com/v8/finance/chart/{NQ=F,ES=F}?interval=5m&range=1mo) fills the sessions after it.

usage: python3 -I append_yahoo.py BASE_DIR YAHOO_DIR OUT_DIR
       BASE_DIR: NQFUT.npz, NQFUT_V.npz, SPXUSD.npz (t = bar start, minutes since 1970 on New York's wall clock)
       YAHOO_DIR: NQ_5m.json and ES_5m.json as downloaded

Bars are converted to New York time (zoneinfo) and kept only for whole sessions (18:00 to the 16:55 bar) that start
after BASE_DIR's last bar; NQ goes into NQFUT / NQFUT_V (Yahoo's volume), ES into SPXUSD. Before appending, every bar
both share is compared (close against close) and printed, so a mismatch in source or contract shows. Writes OUT_DIR's
three files and prints what was appended. Your market data and Yahoo's bars are not committed.

       python3 -I append_yahoo.py contract DATA_DIR NEXT_5m.json INDEX_5m.json OUT_DIR
       (Dec 30 2026) NQ=F changes to the next contract in the middle of a session: on Dec 14 2026 between 11:15 and 11:30, 283 points higher. That day's range came out at 533.75 points instead of
       762.75, and the average range of the 14 days after it 16 points too small. This takes every such session whole from the next contract's own bars (NEXT_5m.json, NQH27.CME) and then
       compares each new day's range with the Nasdaq-100 index's (INDEX_5m.json); it stops if one is more than 10% and 0.15 of an average day off.
"""
import json
import os
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import numpy as np

NY = ZoneInfo("America/New_York")


def yahoo_bars(path):
    r = json.load(open(path))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    out = []
    for i, ts in enumerate(r["timestamp"]):
        o, h, lo, c, v = q["open"][i], q["high"][i], q["low"][i], q["close"][i], q["volume"][i]
        if None in (o, h, lo, c):
            continue
        et = datetime.fromtimestamp(ts, tz=timezone.utc).astimezone(NY).replace(tzinfo=None)
        out.append((int((et - datetime(1970, 1, 1)).total_seconds() // 60), o, h, lo, c, v or 0.0))
    a = np.array(out, dtype=float)
    a = a[np.argsort(a[:, 0], kind="stable")]
    keep = np.r_[True, np.diff(a[:, 0]) > 0]                     # one bar a timestamp
    return a[keep]


def whole_sessions_after(a, t_last):
    """Bars of whole sessions (18:00 to the 16:55 bar) starting after t_last."""
    a = a[a[:, 0] > t_last]
    if not len(a):
        return a
    mins = a[:, 0].astype(np.int64) % 1440
    starts = np.where(mins == 18 * 60)[0]
    ends = np.where(mins == 16 * 60 + 55)[0]
    if not len(starts) or not len(ends):
        return a[:0]
    first, last = starts[0], ends[ends > starts[0]][-1] if (ends > starts[0]).any() else -1
    return a[first:last + 1] if last >= first else a[:0]


def compare(name, base_t, base_c, a):
    idx = {int(t): i for i, t in enumerate(base_t)}
    d = [abs(base_c[idx[int(t)]] - c) for t, c in zip(a[:, 0], a[:, 4]) if int(t) in idx]
    if d:
        d = np.array(d)
        print(f"{name}: {len(d)} bars in both; close differences median {np.median(d):.2f}, 99% within "
              f"{np.percentile(d, 99):.2f}, largest {d.max():.2f} points")
    else:
        print(f"{name}: no bars in both")


def one_contract(z, nxt):
    """{session day: bars of the next contract} for the sessions in which the front symbol's distance to the next contract falls to nothing"""
    b = {int(r[0]): r for r in nxt}
    swap = {}
    for d in np.unique((z["t"][-6000:] + 360) // 1440):
        i = np.flatnonzero((z["t"] + 360) // 1440 == d)
        far = np.array([b[int(t)][4] - c if int(t) in b else np.nan for t, c in zip(z["t"][i], z["c"][i])])
        far = far[~np.isnan(far)]
        if len(far) > 200 and np.median(np.abs(far[:24])) > 20 and np.median(np.abs(far[-24:])) < 1:
            assert all(int(t) in b for t in z["t"][i]), "the next contract misses bars of that session"
            swap[int(d)] = np.array([b[int(t)] for t in z["t"][i]])
    return swap


def day_range(t, h, lo):
    m, d = t % 1440, t // 1440
    out = {}
    for q in np.unique(d):
        k = (d == q) & (m >= 570) & (m < 960)
        if k.sum() >= 77:
            out[int(q)] = float(h[k].max() - lo[k].min())
    return out


def contract(data, nxt, index, out):
    nxt, ix = yahoo_bars(nxt), yahoo_bars(index)
    os.makedirs(out, exist_ok=True)
    name = lambda d: str(np.datetime64(int(d), "D"))                                                                       # noqa: E731
    for f in ("NQFUT.npz", "NQFUT_V.npz", "SPXUSD.npz"):
        z = np.load(os.path.join(data, f))
        z = {k: z[k].copy() for k in z.files}
        if f != "SPXUSD.npz":
            for d, new in one_contract(z, nxt).items():
                i = np.flatnonzero((z["t"] + 360) // 1440 == d)
                was = day_range(z["t"][i], z["h"][i], z["l"][i])[d]
                for k, j in zip("ohlcv", range(1, 6)):
                    if k in z:
                        z[k][i] = new[:, j]
                print(f"{f}: the session of {name(d)} is the next contract's now; its day range {was:.2f} -> {day_range(z['t'][i], z['h'][i], z['l'][i])[d]:.2f}")
            mine, ind = day_range(z["t"][-20000:], z["h"][-20000:], z["l"][-20000:]), day_range(ix[:, 0].astype(int), ix[:, 2], ix[:, 3])
            days = sorted(set(mine) & set(ind))
            avg = np.mean([mine[d] for d in days])
            off = {name(d): (mine[d], ind[d]) for d in days if abs(mine[d] / ind[d] - 1) > 0.10 and abs(mine[d] - ind[d]) > 0.15 * avg}
            assert not off, off
            print(f"{f}: the ranges of {len(days)} days against the index: {min(mine[d] / ind[d] - 1 for d in days):+.1%} to {max(mine[d] / ind[d] - 1 for d in days):+.1%}")
        np.savez(os.path.join(out, f), **z)


def main(base, ydir, out):
    nq = yahoo_bars(os.path.join(ydir, "NQ_5m.json"))
    es = yahoo_bars(os.path.join(ydir, "ES_5m.json"))
    os.makedirs(out, exist_ok=True)
    for fname, bars, has_v in (("NQFUT.npz", nq, False), ("NQFUT_V.npz", nq, True), ("SPXUSD.npz", es, False)):
        z = np.load(os.path.join(base, fname))
        b = {k: z[k] for k in z.files}
        compare(f"{fname} vs Yahoo", b["t"], b["c"], bars)
        add = whole_sessions_after(bars, int(b["t"][-1]))
        new = {"t": np.r_[b["t"], add[:, 0].astype(np.int64)], "o": np.r_[b["o"], add[:, 1]], "h": np.r_[b["h"], add[:, 2]],
               "l": np.r_[b["l"], add[:, 3]], "c": np.r_[b["c"], add[:, 4]]}
        if has_v:
            new["v"] = np.r_[b["v"], add[:, 5]]
        assert np.all(np.diff(new["t"]) > 0)
        np.savez(os.path.join(out, fname), **new)
        if len(add):
            f = lambda t: str(datetime(1970, 1, 1) + __import__("datetime").timedelta(minutes=int(t)))  # noqa: E731
            print(f"{fname}: appended {len(add)} bars, {f(add[0, 0])} to {f(add[-1, 0])} New York time")
        else:
            print(f"{fname}: nothing to append")


if __name__ == "__main__":
    if sys.argv[1] == "contract":
        contract(*sys.argv[2:6])
    else:
        main(sys.argv[1], sys.argv[2], sys.argv[3])
