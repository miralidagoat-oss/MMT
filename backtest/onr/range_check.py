#!/usr/bin/env python3
"""Every full day's range in the data against the Nasdaq-100 index's own daily high and low (Dec 30 2026): finds days in which two contracts are mixed, or bars are wrong.

usage: python3 -I range_check.py INDEX_DAILY.json OUT.txt DATA_DIR [R59_DATA_DIR]
       INDEX_DAILY.json: Yahoo's chart data of ^NDX, interval=1d; DATA_DIR: NQFUT.npz (5 minutes); R59_DATA_DIR: NQ.npz (1-minute sessions)
A day is named when it is more than 10% and more than 0.15 of an average day off."""
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np

NY, E = ZoneInfo("America/New_York"), dt.date(1970, 1, 1)


def index(path):
    r = json.load(open(path))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    return {(dt.datetime.fromtimestamp(t, NY).date() - E).days: (q["high"][i], q["low"][i], q["close"][i]) for i, t in enumerate(r["timestamp"]) if q["high"][i]}


def five(path):
    z = np.load(path)
    t, h, lo, c = (z[k] for k in "thlc")
    ok = (t % 1440 >= 570) & (t % 1440 < 960)
    d, h, lo, c = t[ok] // 1440, h[ok], lo[ok], c[ok]
    s = np.flatnonzero(np.r_[True, np.diff(d) > 0])
    n = np.diff(np.r_[s, len(d)])
    return {int(a): (float(x - y), float(z_)) for a, x, y, k, z_ in zip(d[s], np.maximum.reduceat(h, s), np.minimum.reduceat(lo, s), n, c[np.r_[s[1:], len(d)] - 1]) if k >= 77}


def one(path):
    z = np.load(path)
    d, n, h, lo, c = (z[k] for k in ("days", "end", "H", "L", "C"))
    return {int(d[i]): (float(h[i][930:1320].max() - lo[i][930:1320].min()), float(c[i][1319])) for i in range(len(d)) if n[i] >= 1320}


def main(idx, out, folder, r59=None):
    ix, lines = index(idx), []
    for name, r in [("5-minute file", five(os.path.join(folder, "NQFUT.npz")))] + ([("1-minute sessions", one(os.path.join(r59, "NQ.npz")))] if r59 else []):
        a = np.array([(d, x, (ix[d][0] - ix[d][1]) * c / ix[d][2]) for d, (x, c) in r.items() if d in ix])
        a = a[a[:, 2] > 0]
        p, avg = a[:, 1] / a[:, 2] - 1, np.convolve(a[:, 2], np.ones(14) / 14, "same")
        bad = (np.abs(a[:, 1] - a[:, 2]) > 0.15 * avg) & (np.abs(p) > 0.10)
        lines.append(f"{name}: {len(a):,} full days, {E + dt.timedelta(days=int(a[0, 0]))} to {E + dt.timedelta(days=int(a[-1, 0]))}; the file's range against the index's: median {np.median(p):+.1%}, "
                     f"98% of the days between {np.percentile(p, 1):+.1%} and {np.percentile(p, 99):+.1%}; {bad.sum()} days off")
        lines += [f"  {E + dt.timedelta(days=int(d))}  file {x:.2f}, index {y:.2f} ({x / y - 1:+.0%})" for (d, x, y), b in zip(a, bad) if b]
    open(out, "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:5])
