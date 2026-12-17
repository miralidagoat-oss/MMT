#!/usr/bin/env python3
"""Rebuild the engine's data folder from the user's 1-minute NQ and S&P 500 futures exports (Dec 17 2026, after the
session moved to a new machine and the earlier data folders were gone).

usage: python3 -I rebuild_1m.py OUT_DIR --nq NQ_PARQUET [NQ_PARQUET ...] --es ES_PARQUET [ES_PARQUET ...]
Each export: time (UTC), open, high, low, close, volume, trades; the front contract in 1-minute bars labelled by the bar's
open. Overlapping files are joined, the earlier file keeping its bars.
- New York wall-clock minutes from UTC (tz database), 5-minute bars labelled by the bar's open (prep_mnq.py's grid),
  nothing in the 17:00-18:00 ET halt.
- NQ is kept raw (every roll falls on an 18:00 open, when the strategy holds nothing; prep_mnq.py's reasoning).
- The S&P input is back-adjusted (prep_es.py's reasoning: the score compares closes up to 60 sessions apart). Without
  the CFD that prep_es.py measured the rolls against, a roll here is the largest session-open gap of +30 points or more
  (open minus the last close before 17:00) in each expiry month's roll window (the 14 days up to the third Friday of
  Mar, Jun, Sep, Dec); every bar before it moves by the gap. From Dec 2022 on every quarter has one (+35 to +73 points);
  before, the contract spread was small and is not found by this rule, so those rolls stay in (an approximation).
Writes OUT_DIR/NQFUT.npz, NQFUT_V.npz (with volume), SPXUSD.npz and rebuild.json (rolls and checks). Market data is never
committed.
"""
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np
import pyarrow.parquet as pq

NY = ZoneInfo("America/New_York")


def load(paths):
    parts = []
    for p in sorted(paths):
        t = pq.read_table(p).to_pandas()
        parts.append(t)
    import pandas as pd
    df = pd.concat(parts).drop_duplicates(subset="time", keep="first").sort_values("time")
    ts = df["time"].dt.tz_convert(NY).dt.tz_localize(None)
    t = ((ts - pd.Timestamp("1970-01-01")).dt.total_seconds() // 60).astype(np.int64).to_numpy()
    return t, df["open"].to_numpy(float), df["high"].to_numpy(float), df["low"].to_numpy(float), \
        df["close"].to_numpy(float), df["volume"].to_numpy(float)


def five(t, o, h, l, c, v):
    keep = (((t % 1440) - 1080) % 1440) < 1380                   # nothing 17:00-17:59 ET
    t, o, h, l, c, v = (a[keep] for a in (t, o, h, l, c, v))
    b = (t // 5) * 5
    idx = np.flatnonzero(np.r_[True, b[1:] != b[:-1]])
    end = np.r_[idx[1:] - 1, len(t) - 1]
    return b[idx], o[idx], np.maximum.reduceat(h, idx), np.minimum.reduceat(l, idx), c[end], np.add.reduceat(v, idx)


def gaps(t, o, c):
    """per session open (first bar of a session): open minus the previous bar's close"""
    day = (t + 360) // 1440
    first = np.flatnonzero(np.r_[False, np.diff(day) != 0])
    return {int(day[f]): (int(f), float(o[f] - c[f - 1])) for f in first}


def main(out, nq_paths, es_paths):
    os.makedirs(out, exist_ok=True)
    nq = five(*load(nq_paths))
    es = five(*load(es_paths))
    info = {}
    for nm, (t, o, h, l, c, v) in (("NQ", nq), ("ES", es)):
        assert np.all(np.diff(t) > 0) and np.all(t % 5 == 0)
        assert np.all(h >= np.maximum(o, c) - 1e-9) and np.all(l <= np.minimum(o, c) + 1e-9)
        info[nm] = dict(bars=int(len(t)), first=str(np.datetime64(int(t[0]), "m")), last=str(np.datetime64(int(t[-1]), "m")))
    gq, ge = gaps(nq[0], nq[1], nq[4]), gaps(es[0], es[1], es[4])
    rolls = []
    years = range(int(info["ES"]["first"][:4]), int(info["ES"]["last"][:4]) + 1)
    for y in years:
        for m in (3, 6, 9, 12):
            fri = min(dt.date(y, m, q) for q in range(15, 22) if dt.date(y, m, q).weekday() == 4)
            lo = (fri - dt.date(1970, 1, 1)).days - 14
            hi = (fri - dt.date(1970, 1, 1)).days
            cand = [(d, f, g) for d, (f, g) in ge.items() if lo <= d <= hi and g >= 30.0]
            if not cand:
                continue
            d, f, g = max(cand, key=lambda x: x[2])
            nqg = gq.get(d, (None, 0.0))[1]
            rolls.append(dict(session=str(np.datetime64(d, "D")), es_gap=round(g, 2), nq_gap=round(nqg, 2), bar=f))
    t, o, h, l, c, v = es
    adj = np.zeros(len(t))
    for r in rolls:
        adj[:r["bar"]] += r["es_gap"]
    info["rolls"] = [{k: r[k] for k in ("session", "es_gap", "nq_gap")} for r in rolls]
    np.savez(os.path.join(out, "SPXUSD.npz"), t=t, o=o + adj, h=h + adj, l=l + adj, c=c + adj)
    t, o, h, l, c, v = nq
    np.savez(os.path.join(out, "NQFUT.npz"), t=t, o=o, h=h, l=l, c=c)
    np.savez(os.path.join(out, "NQFUT_V.npz"), t=t, o=o, h=h, l=l, c=c, v=v)
    json.dump(info, open(os.path.join(out, "rebuild.json"), "w"), indent=1)
    print(json.dumps({k: info[k] for k in ("NQ", "ES")}), f"\nrolls: {len(rolls)}", flush=True)
    for r in info["rolls"]:
        print("  ", r)


if __name__ == "__main__":
    a = sys.argv[1:]
    out = a[0]
    i, j = a.index("--nq"), a.index("--es")
    main(out, a[i + 1:j], a[j + 1:])
