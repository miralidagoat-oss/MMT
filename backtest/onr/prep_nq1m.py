#!/usr/bin/env python3
"""Real NQ futures 1-minute bars from the user's parquet -> the engine's 5-minute futures file, Dec 2016 - Jun 2019.

usage: python3 -I prep_nq1m.py NQ_PARQUET OUT_NPZ
  NQ_PARQUET  NASDAQ100_futures_1m_2016-12-21_2019-06-28.parquet (time as a UTC timestamp, open, high, low, close,
              volume, trades): NQ's front contract in 1-minute bars labelled by the bar's open, Dec 20 2016 18:00 ET to
              Jun 28 2019 16:59 ET
Writes OUT_NPZ (t in New York wall-clock minutes, 5-minute bars labelled by their open; o, h, l, c, v), OUT_NPZ.json
and, beside it, the minutes as recorded (<OUT>_1m.npz) for checks that need them.

MNQ only started trading in May 2019. NQ is the same index at $20 a point; the backtest trades it as MNQ at $2 a point,
as it trades the MNQ file. The user's MNQ file starts on Dec 1 2019, so nothing covers Jul 1 - Nov 29 2019.
Checks, all asserted, as prep_mnq.py's: New York time from UTC with the tz database (daylight saving included), times
sorted and unique, on the 1-minute grid, every price on the 0.25 tick, high >= open, close >= low, no bar inside the
17:00-18:00 ET halt. The 5-minute bars: the first minute's open, the highest high, the lowest low, the last minute's
close and the summed volume of the minutes that traded; a 5-minute bar exists when any of its minutes did. The series
is the raw front contract: every roll falls on a session's 18:00 open (checked against the next session's prices in
the .json), when the strategy holds nothing.
The .json lists the sessions, the sessions that open at another time than 18:00 ET (halts and holidays) and the RTH
days with fewer than 78 five-minute bars (early closes).
"""
import datetime as dt
import json
import sys

import numpy as np
import pyarrow.parquet as pq

EP = dt.datetime(1970, 1, 1)


def iso(m):
    return str(EP + dt.timedelta(minutes=int(m)))


def main(src, out):
    tb = pq.read_table(src)
    names = tb.schema.names
    assert names[:5] == ["time", "open", "high", "low", "close"] and "volume" in names, names
    df = tb.to_pandas()
    utc = df["time"]
    assert str(utc.dt.tz) == "UTC", utc.dt.tz
    ny = utc.dt.tz_convert("America/New_York").dt.tz_localize(None)
    t = ((ny - EP).dt.total_seconds() // 60).astype(np.int64).to_numpy()
    o, h, l, c, v = (df[k].to_numpy(dtype=float) for k in ("open", "high", "low", "close", "volume"))
    assert np.all(np.diff(utc.astype("int64").to_numpy()) > 0), "UTC times not sorted and unique"
    assert np.all(np.diff(t) > 0), "New York times not increasing"
    px = np.r_[o, h, l, c]
    assert np.all(np.abs(px * 4 - np.round(px * 4)) < 1e-6), "a price off the 0.25 tick"
    assert np.all(h >= np.maximum(o, c) - 1e-9) and np.all(l <= np.minimum(o, c) + 1e-9), "high/low not around open/close"
    tod = t % 1440
    assert not np.any((tod >= 17 * 60) & (tod < 18 * 60)), "a bar inside the 17:00-18:00 ET halt"
    out1 = out[:-4] + "_1m.npz" if out.endswith(".npz") else out + "_1m.npz"
    np.savez_compressed(out1, t=t, o=o, h=h, l=l, c=c, v=v)
    # 5-minute bars labelled by their open
    g = t // 5 * 5
    first = np.r_[True, g[1:] != g[:-1]]
    idx = np.flatnonzero(first)
    t5 = g[idx]
    o5 = o[idx]
    h5 = np.maximum.reduceat(h, idx)
    l5 = np.minimum.reduceat(l, idx)
    c5 = c[np.r_[idx[1:] - 1, len(t) - 1]]
    v5 = np.add.reduceat(v, idx)
    assert np.all(np.diff(t5) > 0) and np.all(t5 % 5 == 0)
    assert np.all(h5 >= np.maximum(o5, c5) - 1e-9) and np.all(l5 <= np.minimum(o5, c5) + 1e-9)
    tod5 = t5 % 1440
    starts = np.r_[0, np.flatnonzero(np.diff(t5) >= 45) + 1]
    day = (t5 + 360) // 1440
    rth = (tod5 >= 570) & (tod5 < 960)
    nrth = {int(d): int(n) for d, n in zip(*np.unique(day[rth], return_counts=True))}
    # the raw front contract's rolls: the gap across each 18:00 open against the next 30 minutes' range
    sfirst = np.r_[0, np.flatnonzero(np.diff(day) != 0) + 1]
    gaps = []
    for k in sfirst[1:]:
        gaps.append((iso(t5[k]), round(float(o5[k] - c5[k - 1]), 2)))
    big = sorted(gaps, key=lambda x: -abs(x[1]))[:16]
    d0 = dt.date(1970, 1, 1)
    info = dict(source=src.split("/")[-1], minutes=int(len(t)), bars_5m=int(len(t5)),
                first_et=iso(t[0]), last_et=iso(t[-1]), sessions=int(len(np.unique(day))),
                sessions_not_opening_at_1800=[iso(t5[i]) for i in starts if t5[i] % 1440 != 18 * 60],
                rth_days_under_78_bars={str(d0 + dt.timedelta(days=k)): n for k, n in sorted(nrth.items()) if n < 78},
                largest_gaps_across_18_00=big)
    np.savez_compressed(out, t=t5, o=o5, h=h5, l=l5, c=c5, v=v5)
    json.dump(info, open(out + ".json", "w"), indent=1)
    print(json.dumps({k: (v_ if not isinstance(v_, (list, dict)) or len(v_) < 20 else f"{len(v_)} entries") for k, v_ in info.items()}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
