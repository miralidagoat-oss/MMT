#!/usr/bin/env python3
"""Rebuild the engine's data folder from the user's 1-minute NQ and S&P 500 futures exports (first version Dec 17 2026,
after the session moved to a new machine and the earlier data folders were gone; corrected Dec 22 2026).

usage: python3 -I rebuild_1m.py OUT_DIR --nq NQ_PARQUET [...] --es ES_PARQUET [...] [--yahoo YAHOO_DIR] [--to DATE]
       (--to drops the sessions after DATE; the original research data ended with the Nov 20 2026 session)
Each export: time (UTC), open, high, low, close, volume, trades; the front contract in 1-minute bars labelled by the bar's
open. Overlapping files are joined (every shared minute must be identical).

- New York wall-clock minutes from UTC (tz database); 5-minute bars labelled by the bar's open; nothing in the
  17:00-18:00 ET halt.
- NQ starts at the original MNQ file's first bar (Dec 1 2019 18:00 ET) and is kept raw: every roll falls on an 18:00
  open, when the strategy holds nothing (prep_mnq.py's reasoning). It is full-size NQ, not the original MNQ file: the
  prices differ by a tick here and there, which moves a few trades (the comparison in results_audit/data.txt).
- The S&P input is back-adjusted with rolls_es.json. Those sizes were recovered on Dec 22 2026 by matching the
  overnight scores saved from the original files: they reproduce every one of the 597 saved scores to 4 decimals. The
  first version of this file only adjusted rolls of +30 points or more, so its rolls before Dec 2022 stayed in and its
  scores were off by up to 0.15 (10 overnight trades too many, 4 missing).
- --yahoo: sessions after the exports from Yahoo's free 5-minute NQ=F / ES=F bars (NQ_5m.json, ES_5m.json), whole
  sessions only. Yahoo changed both to the March 2027 contract at the Dec 13 2026 18:00 open; the S&P input takes out
  that change (63.75 points: ESH27 - ES=F over the last hour before it).
Writes OUT_DIR/NQFUT.npz, NQFUT_V.npz (with volume), SPXUSD.npz and rebuild.json. Market data is never committed.
"""
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
NY = ZoneInfo("America/New_York")
NQ_FROM = "2019-12-01 18:00"
YROLL = ("2026-12-14", 63.75)                          # session of Yahoo's change to the March contract, ES points


def minute(s):
    return int((pd.Timestamp(s) - pd.Timestamp("1970-01-01")).total_seconds() // 60)


def dayno(s):
    return int(np.datetime64(s, "D").astype(np.int64))


def load(paths):
    dfs = [pd.read_parquet(p) for p in paths]
    for i in range(len(dfs)):
        for j in range(i + 1, len(dfs)):
            ov = dfs[i].merge(dfs[j], on="time", suffixes=("_a", "_b"))
            for c in ("open", "high", "low", "close"):
                assert (ov[c + "_a"] == ov[c + "_b"]).all(), (paths[i], paths[j], c)
    df = pd.concat(dfs).drop_duplicates("time").sort_values("time")
    ts = df["time"].dt.tz_convert(NY).dt.tz_localize(None)
    t = ((ts - pd.Timestamp("1970-01-01")).dt.total_seconds() // 60).astype(np.int64).to_numpy()
    return (t, *(df[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume")))


def five(t, o, h, l, c, v):
    keep = (((t % 1440) - 1080) % 1440) < 1380                   # nothing 17:00-17:59 ET
    t, o, h, l, c, v = (a[keep] for a in (t, o, h, l, c, v))
    b = (t // 5) * 5
    idx = np.flatnonzero(np.r_[True, b[1:] != b[:-1]])
    end = np.r_[idx[1:] - 1, len(t) - 1]
    return b[idx], o[idx], np.maximum.reduceat(h, idx), np.minimum.reduceat(l, idx), c[end], np.add.reduceat(v, idx)


def yahoo(path):
    r = json.load(open(path))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    rows = []
    for i, ts in enumerate(r["timestamp"]):
        x = [q[k][i] for k in ("open", "high", "low", "close")]
        if ts % 300 or None in x:                                 # the unfinished last bar, empty bars
            continue
        et = dt.datetime.fromtimestamp(ts, NY).replace(tzinfo=None)
        t = int((et - dt.datetime(1970, 1, 1)).total_seconds() // 60)
        if ((t % 1440) - 1080) % 1440 < 1380:
            rows.append((t, *x, q["volume"][i] or 0.0))
    a = np.array(sorted(rows), float)
    a = a[np.r_[True, np.diff(a[:, 0]) > 0]]
    return a[:, 0].astype(np.int64), *(a[:, k] for k in range(1, 6))


def extend(base, yh, to):
    """whole sessions after the base's last session (a session counts when its bars reach 16:55)"""
    dl = (int(base[0][-1]) + 360) // 1440
    day = (yh[0] + 360) // 1440
    s = ((yh[0] % 1440) - 1080) % 1440
    good = [d for d in np.unique(day) if d > dl and s[day == d].max() >= 1375 and (to is None or d <= dayno(to))]
    k = np.isin(day, good)
    ov = np.intersect1d(base[0], yh[0], return_indices=True)
    diff = np.abs(base[4][ov[1]] - yh[4][ov[2]])
    return tuple(np.r_[a, b[k]] for a, b in zip(base, yh)), [str(np.datetime64(int(d), "D")) for d in good], \
        dict(shared_bars=int(len(diff)), identical_closes=int((diff < 1e-6).sum()), largest_close_difference=float(diff.max()) if len(diff) else None)


def main(out, nq_paths, es_paths, ydir=None, to=None):
    os.makedirs(out, exist_ok=True)
    nq, es = five(*load(nq_paths)), five(*load(es_paths))
    k = nq[0] >= minute(NQ_FROM)
    nq = tuple(a[k] for a in nq)
    info = {}
    rolls = {dayno(d): v for d, v in json.load(open(os.path.join(HERE, "rolls_es.json")))["rolls"].items()}
    if ydir:
        nq, a, ca = extend(nq, yahoo(os.path.join(ydir, "NQ_5m.json")), to)
        es, b, cb = extend(es, yahoo(os.path.join(ydir, "ES_5m.json")), to)
        info["yahoo"] = dict(nq_sessions=a, es_sessions=b, nq_shared_with_your_file=ca, es_shared_with_your_file=cb)
        rolls[dayno(YROLL[0])] = YROLL[1]
    if to:
        nq, es = (tuple(a[(x[0] + 360) // 1440 <= dayno(to)] for a in x) for x in (nq, es))
    for nm, (t, o, h, l, c, v) in (("NQ", nq), ("ES", es)):
        assert np.all(np.diff(t) > 0) and np.all(t % 5 == 0)
        assert np.all(h >= np.maximum(o, c) - 1e-9) and np.all(l <= np.minimum(o, c) + 1e-9)
        info[nm] = dict(bars=int(len(t)), first=str(np.datetime64(int(t[0]), "m")), last=str(np.datetime64(int(t[-1]), "m")),
                        sessions=int(len(np.unique((t + 360) // 1440))))
    t, o, h, l, c, v = es
    day = (t + 360) // 1440
    adj = np.zeros(len(t))
    for d, g in rolls.items():
        adj[day < d] += g
    info["rolls"] = {str(np.datetime64(d, "D")): g for d, g in sorted(rolls.items())}
    np.savez(os.path.join(out, "SPXUSD.npz"), t=t, o=o + adj, h=h + adj, l=l + adj, c=c + adj)
    t, o, h, l, c, v = nq
    np.savez(os.path.join(out, "NQFUT.npz"), t=t, o=o, h=h, l=l, c=c)
    np.savez(os.path.join(out, "NQFUT_V.npz"), t=t, o=o, h=h, l=l, c=c, v=v)
    json.dump(info, open(os.path.join(out, "rebuild.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in info.items() if k != "rolls"}, indent=1), f"\nrolls: {len(rolls)}", flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = {k: a.index(k) for k in ("--nq", "--es", "--yahoo", "--to") if k in a}
    order = sorted(opt.values()) + [len(a)]
    part = {k: a[i + 1:min(x for x in order if x > i)] for k, i in opt.items()}
    main(a[0], part["--nq"], part["--es"], part.get("--yahoo", [None])[0], part.get("--to", [None])[0])
