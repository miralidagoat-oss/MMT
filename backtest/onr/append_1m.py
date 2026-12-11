#!/usr/bin/env python3
"""Append your NQ 1-minute export as 5-minute bars after the end of a data folder (Dec 11 2026: your
NASDAQ100_futures_1m_2026-12-04_2026-12-14.parquet, Dec 3 18:00 to Dec 10 16:59 New York time).

usage: python3 -I append_1m.py check OLD_1M_PARQUET NQ_NEW_NPZ
       python3 -I append_1m.py append BASE_DIR NEW_1M_PARQUET OUT_DIR

The 1-minute bars (time in UTC) become 5-minute bars on New York's wall clock, each labelled by its first minute
(18:00, 18:05, ...), open of the first minute, high / low over the five, close of the last, volume summed: t = minutes
since 1970 on that clock, as the files' t.
check: builds the 5-minute bars from an earlier 1-minute upload and compares them with the NQ_new.npz made from it
       (every bar, every field), so the method here is the one your earlier upload went through.
append: adds the whole sessions (18:00 to the 16:55 bar) after BASE_DIR's last NQ bar to NQFUT.npz and NQFUT_V.npz
       (SPXUSD.npz is copied unchanged) and writes OUT_DIR. Your data is not committed.
"""
import os
import shutil
import sys

import numpy as np
import pandas as pd


def five_min(path):
    d = pd.read_parquet(path)
    et = pd.to_datetime(d["time"], utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    d = d.assign(et=et.dt.floor("5min"))
    g = d.groupby("et", sort=True)
    b = pd.DataFrame({"o": g["open"].first(), "h": g["high"].max(), "l": g["low"].min(), "c": g["close"].last(),
                      "v": g["volume"].sum()})
    t = ((b.index - pd.Timestamp("1970-01-01")) // pd.Timedelta(minutes=1)).astype(np.int64)
    return np.asarray(t), b


def main():
    mode = sys.argv[1]
    if mode == "check":
        t, b = five_min(sys.argv[2])
        z = np.load(sys.argv[3])
        idx = {int(x): i for i, x in enumerate(t)}
        assert len(z["t"]) == len([x for x in z["t"] if int(x) in idx]), "bars missing"
        worst = 0.0
        for j, x in enumerate(z["t"]):
            i = idx[int(x)]
            for k in "ohlc":
                worst = max(worst, abs(float(z[k][j]) - float(b[k].iloc[i])))
        print(f"check: {len(z['t'])} bars of NQ_new.npz rebuilt from the 1-minute file; largest difference {worst:.6f} "
              f"points; the 1-minute file gives {len(t)} 5-minute bars")
        assert worst < 1e-9
        return
    base, new, out = sys.argv[2], sys.argv[3], sys.argv[4]
    t, b = five_min(new)
    os.makedirs(out, exist_ok=True)
    for fname, has_v in (("NQFUT.npz", False), ("NQFUT_V.npz", True)):
        z = np.load(os.path.join(base, fname))
        last = int(z["t"][-1])
        keep = t > last
        mins = t % 1440
        first = np.where(keep & (mins == 18 * 60))[0]
        lastbar = np.where(keep & (mins == 16 * 60 + 55))[0]
        sel = slice(first[0], lastbar[-1] + 1)
        new_t = np.r_[z["t"], t[sel]]
        assert np.all(np.diff(new_t) > 0)
        arr = {"t": new_t}
        for k in "ohlc":
            arr[k] = np.r_[z[k], b[k].to_numpy()[sel]]
        if has_v:
            arr["v"] = np.r_[z["v"], b["v"].to_numpy()[sel]]
        np.savez(os.path.join(out, fname), **arr)
        f = lambda x: str(pd.Timestamp("1970-01-01") + pd.Timedelta(minutes=int(x)))  # noqa: E731
        print(f"{fname}: appended {sel.stop - sel.start} bars, {f(t[sel][0])} to {f(t[sel][-1])} New York time")
    shutil.copy(os.path.join(base, "SPXUSD.npz"), os.path.join(out, "SPXUSD.npz"))


if __name__ == "__main__":
    main()
