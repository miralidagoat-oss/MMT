#!/usr/bin/env python3
"""Rebuild the futures data folder (data_es) from your fresh 1-minute exports of Nov 30 2026, without the S&P 500 CFD.

usage: python3 -I prep_fresh.py OUT_DIR --nq NQ_1M_PARQUET [...] --es ES_1M_PARQUET [...]

Why: the folder the research ran on (README, Reproduce) lived only in the container of the session that built it, and
your original 5-minute files went with it. You re-exported both markets in 1-minute bars (Nasdaq-100 NQ, the
full-size contract, and S&P 500 ES, both front month as recorded, time in UTC): NQ Nov 21 2018 - Nov 27 2026, ES the
same. The free S&P 500 CFD the old pipeline joined in (HistData, Dukascopy) cannot be downloaded from this container.

What it does:
- Joins each market's parts (asserting every overlapping minute is identical) and makes 5-minute bars labelled by the
  bar's open (open first, high max, low min, close last, volume summed).
- NQ: cut to your original MNQ file's span (2019-12-01 18:00 ET - 2026-11-20 16:55 ET) so every start date is as before;
  converted and checked by prep_mnq.py (NQFUT.npz) and again with volume (NQFUT_V.npz, research7's file). NQ's prices
  are MNQ's (the same index, the same expiries); the backtests trade MNQ at $2 a point, so NQ in place of MNQ changes
  only the volume, which feeds research7's VWAP only (not the book's legs or the ORB leg).
- ES: converted and checked as prep_es.py does (prep_mnq.py's checks; the clock against NQ week by week), then
  back-adjusted at its quarterly rolls without the CFD: a roll's size is the gap across the 1-hour halt into the roll
  session (the first 18:00 bar's open minus the last close before 17:00) at the Sunday or Monday 18:00 open of the
  expiry week (the export rolls there: on Sundays until 2022, on Mondays since), whichever is larger, if at least 2
  points; an expiry month without one (the two contracts that close) is left unadjusted. A Sunday gap over 15 points is
  the weekend's move, not the spread (the Sunday rolls are 2019-2022, when rates were low and the spread small: Jun 14
  2020 -43.5, Jun 12 2022 -35.0), so that roll is left unadjusted too. The gap also holds the
  market's own move across the halt (or the weekend, for a Sunday roll); its size on other opens is printed. The halt gap on other weekdays is printed so its noise can be judged. ES starts in Nov 2018, so the S&P
  score's 60-session lookback before Dec 20 2019 is futures too (no CFD join).
Writes OUT_DIR/NQFUT.npz, NQFUT_V.npz, SPFUT_raw.npz, SPXUSD.npz, prep_fresh.json, and the 5-minute parquets.
"""
import datetime as dt
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prep_es  # noqa: E402
import prep_mnq  # noqa: E402
from engine import load_npz, sess_cols  # noqa: E402

NQ_FROM, NQ_TO = "2019-12-01 18:00", "2026-11-20 16:55"   # ET, your original MNQ file's first and last bar


def join(paths):
    dfs = [pd.read_parquet(p) for p in paths]
    for i in range(len(dfs)):
        for j in range(i + 1, len(dfs)):
            ov = dfs[i].merge(dfs[j], on="time", suffixes=("_a", "_b"))
            for c in ("open", "high", "low", "close", "volume"):
                assert (ov[c + "_a"] == ov[c + "_b"]).all(), (paths[i], paths[j], c)
    df = pd.concat(dfs).drop_duplicates("time").sort_values("time").reset_index(drop=True)
    assert str(df.time.dt.tz) == "UTC" and df.time.is_unique
    r = (df.set_index("time").resample("5min", label="left", closed="left")
         .agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum", "trades": "sum"})
         .dropna(subset=["open"]).reset_index())
    r["trades"] = r["trades"].astype("uint64")
    return r


def main(out, nq, es):
    os.makedirs(out, exist_ok=True)
    info = {}
    # NQ
    n5 = join(nq)
    ny = n5.time.dt.tz_convert("America/New_York").dt.tz_localize(None)
    n5 = n5[(ny >= NQ_FROM) & (ny <= NQ_TO)].reset_index(drop=True)
    pn = os.path.join(out, "NQ_futures_5m.parquet")
    n5.to_parquet(pn, index=False)
    prep_mnq.main(pn, os.path.join(out, "NQFUT.npz"))
    t, o, h, l, c = load_npz(os.path.join(out, "NQFUT.npz"))
    np.savez_compressed(os.path.join(out, "NQFUT_V.npz"), t=t, o=o, h=h, l=l, c=c, v=n5["volume"].to_numpy(float))
    s, day = sess_cols(t)
    info["nq"] = dict(bars=int(len(t)), sessions=int(len(np.unique(day))), first_et=prep_es.iso(t[0]), last_et=prep_es.iso(t[-1]),
                      original_mnq_file=dict(bars=492923, sessions=1803))
    print("NQ:", info["nq"], flush=True)
    # ES
    e5 = join(es)
    pe = os.path.join(out, "ES_futures_5m.parquet")
    e5.to_parquet(pe, index=False)
    raw = os.path.join(out, "SPFUT_raw.npz")
    prep_mnq.main(pe, raw)
    t, o, h, l, c = load_npz(raw)
    weeks, bad = prep_es.clock(t, c, *[load_npz(os.path.join(out, "NQFUT.npz"))[i] for i in (0, 4)])
    c0 = np.array([x[1][0] for x in weeks])
    info["es_clock"] = dict(weeks=len(weeks), not_best_at_0=bad, corr_median=round(float(np.median(c0)), 3), corr_lowest=round(float(c0.min()), 3))
    assert not bad, bad[:5]
    s, day = sess_cols(t)
    first = np.r_[0, np.flatnonzero(np.diff(day) != 0) + 1]
    gaps = []   # (index of the session's first bar, gap across the halt, date, weekday open?)
    for k in range(1, len(first)):
        a = first[k]
        prev = a - 1                                       # the last bar of the session before
        tod = int(t[a] % 1440)
        if tod != 18 * 60:
            continue
        date = dt.date(1970, 1, 1) + dt.timedelta(days=int(day[a]))
        opened = dt.date(1970, 1, 1) + dt.timedelta(days=int(t[a] // 1440))
        gaps.append((int(a), float(o[a] - c[prev]), date, opened.weekday() != 6, opened))
    rolls, per = [], {}
    for a, g, date, wkday, opened in gaps:
        third = min(x for x in (dt.date(opened.year, opened.month, q) for q in range(15, 22)) if x.weekday() == 4)
        # the roll: the Sunday or Monday 18:00 open of the expiry week (the export rolls there: Sundays until 2022,
        # Mondays since), whichever gap is larger
        if opened.month in (3, 6, 9, 12) and (third - opened).days in (4, 5) and abs(g) >= 2.0 and (wkday or abs(g) <= 15.0):
            key = opened.strftime("%Y-%m")
            if key not in per or abs(g) > abs(per[key][1]):
                per[key] = (a, g, str(opened), wkday)
    expected = sorted({f"{y}-{m:02d}" for y in range(2018, 2027) for m in (3, 6, 9, 12)
                       if prep_es.iso(t[0])[:7] <= f"{y}-{m:02d}" <= prep_es.iso(t[-1])[:7]})
    missing = [m for m in expected if m not in per]
    assert set(per) <= set(expected) and len(missing) <= 6, (sorted(per), missing)
    info["es_roll_months_without_a_gap_of_2_points"] = missing   # the two contracts within 3 points: left unadjusted
    rolls = [(a, g) for a, g, _, _ in per.values()]
    info["es_rolls"] = {k: dict(opened_et=v[2] + " 18:00", gap=round(v[1], 2), weekday_open=v[3]) for k, v in sorted(per.items())}
    roll_at = {a for a, _ in rolls}
    for nm, want in (("es_halt_gap_other_weekdays", True), ("es_weekend_gap_other_sundays", False)):
        other = np.abs([g for a, g, _, wk, _ in gaps if wk == want and a not in roll_at])
        info[nm] = dict(sessions=int(len(other)), median=round(float(np.median(other)), 2),
                        p90=round(float(np.percentile(other, 90)), 2), p99=round(float(np.percentile(other, 99)), 2))
    print("ES rolls:", info["es_rolls"], "\nES gaps on other opens:", info["es_halt_gap_other_weekdays"], info["es_weekend_gap_other_sundays"], flush=True)
    adj = np.zeros(len(t))
    for a, g in rolls:
        adj[:a] += g
    np.savez_compressed(os.path.join(out, "SPXUSD.npz"), t=t, o=o + adj, h=h + adj, l=l + adj, c=c + adj)
    info["es"] = dict(bars=int(len(t)), sessions=int(len(np.unique(day))), first_et=prep_es.iso(t[0]), last_et=prep_es.iso(t[-1]))
    json.dump(info, open(os.path.join(out, "prep_fresh.json"), "w"), indent=1, default=str)
    print("ES:", info["es"], flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    i, j = a.index("--nq"), a.index("--es")
    main(a[0], a[i + 1:j], a[j + 1:])
