#!/usr/bin/env python3
"""Round 40 stage 2 data: HistData 1-minute currencies and silver -> Lucid's contracts, New York wall clock.

usage: python3 -I r40_fx_prep.py DOWNLOAD_DIR OUT_DIR
  DOWNLOAD_DIR: fetch_histdata.py zips for EURUSD USDJPY GBPUSD AUDUSD USDCAD USDCHF XAGUSD
Writes OUT_DIR/{6E,6J,6B,6A,6C,6S,SIL}.npz (t = bar start, minutes since 1970 on New York's wall clock; prices in the
futures' quote: 6J = 1/USDJPY, 6C = 1/USDCAD, 6S = 1/USDCHF) and OUT_DIR/clock.txt.

The clock: HistData says its files are in fixed EST (UTC-5, no daylight saving). That is checked here from the data
itself: spot currencies open on Sunday at 17:00 New York time, so in fixed EST the week's first bar sits at 17:00 in
winter and at 16:00 in summer; in New York wall-clock labels it sits at 17:00 all year. Each file's convention is the one
its Sunday opens fit, and it is converted to the wall clock accordingly.
"""
import datetime as dt
import glob
import io
import os
import sys
import zipfile
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

NY = ZoneInfo("America/New_York")
MAP = {"EURUSD": ("6E", False), "USDJPY": ("6J", True), "GBPUSD": ("6B", False), "AUDUSD": ("6A", False),
       "USDCAD": ("6C", True), "USDCHF": ("6S", True), "XAGUSD": ("SIL", False)}


def load(src, sym):
    frames = []
    for fn in sorted(glob.glob(os.path.join(src, f"{sym}_*.zip"))):
        with zipfile.ZipFile(fn) as z:
            name = [n for n in z.namelist() if n.lower().endswith(".csv")][0]
            frames.append(pd.read_csv(io.BytesIO(z.read(name)), sep=";", header=None,
                                      names=["dt", "o", "h", "l", "c", "v"], dtype={"dt": str}))
    df = pd.concat(frames, ignore_index=True)
    t = pd.to_datetime(df["dt"], format="%Y%m%d %H%M%S").to_numpy().astype("datetime64[m]").astype("int64")
    order = np.argsort(t, kind="stable")
    t = t[order]
    keep = np.r_[True, np.diff(t) > 0]
    return t[keep], {k: df[k].to_numpy(float)[order][keep] for k in "ohlc"}


def is_dst(day_numbers):
    out = {}
    for d in np.unique(day_numbers):
        x = dt.datetime(1970, 1, 1) + dt.timedelta(days=int(d), hours=12)
        out[int(d)] = bool(x.replace(tzinfo=NY).dst())
    return out


def main(src, out):
    os.makedirs(out, exist_ok=True)
    lines = []
    for sym, (name, inv) in MAP.items():
        t, c = load(src, sym)
        # the week's first bar: after a gap of at least 24 hours
        firsts = np.flatnonzero(np.r_[True, np.diff(t) >= 24 * 60])
        days = t[firsts] // 1440
        dst = is_dst(days)
        mins = t[firsts] % 1440
        summer = np.array([dst[int(d)] for d in days])
        w17 = np.mean(np.abs(mins[~summer] - 17 * 60) <= 10)
        s16 = np.mean(np.abs(mins[summer] - 16 * 60) <= 10)
        s17 = np.mean(np.abs(mins[summer] - 17 * 60) <= 10)
        fixed_est = s16 > s17
        if fixed_est:                          # EST labels: add an hour while New York is on daylight saving time
            dd = is_dst(t // 1440)
            t = t + np.array([60 if dd[int(x)] else 0 for x in t // 1440], np.int64)
        # weeks that open an hour early (the daylight-saving mismatch weeks, as the index CFDs): shifted +60 minutes
        expect = 17 * 60 if name != "SIL" else 18 * 60
        firsts = np.flatnonzero(np.r_[True, np.diff(t) >= 24 * 60])
        ends = np.r_[firsts[1:], len(t)]
        early = 0
        add = np.zeros(len(t), np.int64)
        for a, b in zip(firsts, ends):
            if abs(int(t[a] % 1440) - (expect - 60)) <= 10:
                add[a:b] = 60
                early += 1
        t = t + add
        lines.append(f"  {name}: {early} weeks opened an hour early and were moved +60 minutes")
        if early:
            np.save(os.path.join(out, f"{name}_shifted_mask.npy"), add > 0)
        lines.append(f"{sym} -> {name}: {len(t):,} bars {np.datetime64(int(t[0]), 'm')} to {np.datetime64(int(t[-1]), 'm')}; "
                     f"week opens at 17:00 in {w17:.0%} of winter weeks; in summer at 16:00 {s16:.0%} / 17:00 {s17:.0%} -> "
                     f"{'fixed EST, converted' if fixed_est else 'already New York time'}")
        o, h, l, cl = c["o"], c["h"], c["l"], c["c"]
        if inv:
            o, h, l, cl = 1 / o, 1 / l, 1 / h, 1 / cl
        np.savez_compressed(os.path.join(out, f"{name}.npz"), t=t, o=o, h=h, l=l, c=cl)
    open(os.path.join(out, "clock.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
