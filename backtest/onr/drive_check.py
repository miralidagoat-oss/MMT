#!/usr/bin/env python3
"""A second, separate calculation of what the opening drive setting changes (Dec 2 2026), to check drive_sweep.py.

usage: python3 -I drive_check.py FUT_DATA_DIR SWEEP_DIR K [K ...]

Written apart from engine.py and account.py: it reads the 5-minute NQ bars straight from FUT_DATA_DIR's
NQ_futures_5m.parquet (prep_fresh.py's output, before prep_mnq.py turns it into NQFUT.npz), in pandas, and rebuilds by
its own code everything the setting touches:
  - the RTH sessions (09:30-15:55 bars, by calendar date in New York), a full session = 13 half-hours with a bar;
  - ADR = the mean high-low range of the last 14 full sessions before the day;
  - the drive = (09:30 bar's close - 09:30 bar's open) / ADR; a drive day when |drive| >= K;
  - a half day (no pyramid, no IB) = the day's last RTH bar opens before 15:30 (no calendar);
  - the pyramid (enter at the 09:30 bar's close, stop 0.35 ADR, add 1 at +0.15 ADR as a stop order (its open on a gap),
    stop to breakeven after the add, trail 0.25 ADR from the best price, out at the 15:55 bar's close; $1 a contract
    entered; a stop fills at the stop or the bar's open when it gaps through; the stop is checked before anything else
    in a bar);
  - the IB breakout (range 09:30-10:25, stop orders 1 tick outside from the 10:30 bar to the 12:55 bar, only the
    drive's side on drive days; skipped when one bar touches both; stop 0.25 ADR, target 0.5 ADR needing a 1-tick
    trade-through, out at 15:55; a full stop when the fill bar already reaches the stop);
  - sizing round(700 / ADR) MNQ (1-20) and the $1,200 day budget (overnight 0.5 ADR, pyramid 0.35, IB 0.25 of risk,
    in that order) of a fresh Lucid 50K funded account.
The overnight leg does not depend on the setting; its trades are taken from drive_sweep.py's run (the book's "on"
trades), which is the one input shared with the engine. Compares, for each K, the daily book P&L with
SWEEP_DIR/book_k*.json day by day, and prints both nets by period.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

PV, TK = 2.0, 0.25


def sessions(path):
    df = pd.read_parquet(path)
    et = df.time.dt.tz_convert("America/New_York").dt.tz_localize(None)
    df = df.assign(et=et, date=et.dt.normalize(), mins=et.dt.hour * 60 + et.dt.minute)
    rth = df[(df.mins >= 570) & (df.mins < 960)]
    out = {}
    for date, g in rth.groupby("date", sort=True):
        out[date] = dict(m=g.mins.to_numpy(), o=g.open.to_numpy(float), h=g.high.to_numpy(float),
                         l=g.low.to_numpy(float), c=g.close.to_numpy(float))
    return out


def adr_of(S):
    """ADR for any date (with or without its own RTH session): the last 14 full sessions before it."""
    full = [d for d in sorted(S) if len(np.unique(S[d]["m"] // 30)) >= 13]
    rng = np.array([S[d]["h"].max() - S[d]["l"].min() for d in full])
    fd = np.array(full, dtype="datetime64[ns]")

    def f(date):
        fi = int(np.searchsorted(fd, np.datetime64(date), "left"))
        return float(rng[fi - 14:fi].mean()) if fi >= 14 else np.nan
    return f


def pyramid(s, side, A):
    m, o, h, l, c = s["m"], s["o"], s["h"], s["l"], s["c"]
    i0 = np.flatnonzero(m == 570)[0]
    E1 = c[i0]
    stop, best, ents = E1 - side * 0.35 * A, E1, [E1]
    last = len(m) - 1
    for j in range(i0 + 1, last + 1):
        if (side == 1 and l[j] <= stop) or (side == -1 and h[j] >= stop):
            px = o[j] if (side == 1 and o[j] <= stop) or (side == -1 and o[j] >= stop) else stop
            return sum((px - e) * side for e in ents) * PV - len(ents)
        fav = h[j] if side == 1 else l[j]
        if (fav - best) * side > 0:
            best = fav
        if len(ents) == 1 and (best - E1) * side >= 0.15 * A:
            lvl = E1 + side * 0.15 * A
            ents.append(o[j] if (o[j] - lvl) * side > 0 else lvl)
            if (E1 - stop) * side > 0:
                stop = E1
        ts = best - side * 0.25 * A
        if (ts - stop) * side > 0:
            stop = ts
    return sum((c[last] - e) * side for e in ents) * PV - len(ents)


def ib(s, only, A):
    m, o, h, l, c = s["m"], s["o"], s["h"], s["l"], s["c"]
    pre = m < 630
    if not pre.any() or not (m >= 630).any():
        return None
    buy, sell = h[pre].max() + TK, l[pre].min() - TK
    last = len(m) - 1
    for j in np.flatnonzero((m >= 630) & (m <= 775)):
        up = h[j] >= buy and only >= 0
        dn = l[j] <= sell and only <= 0
        if up and dn:
            return None
        if not (up or dn):
            continue
        side = 1 if up else -1
        E = max(buy, o[j]) if up else min(sell, o[j])
        sd, td = 0.25 * A, 0.5 * A
        if (side == 1 and E - l[j] >= sd) or (side == -1 and h[j] - E >= sd):
            return -sd * PV - 1.0
        stp, tgt = E - side * sd, E + side * td
        for q in range(j + 1, last + 1):
            if (side == 1 and l[q] <= stp) or (side == -1 and h[q] >= stp):
                px = o[q] if (side == 1 and o[q] <= stp) or (side == -1 and o[q] >= stp) else stp
                return (px - E) * side * PV - 1.0
            if (side == 1 and h[q] >= tgt + TK) or (side == -1 and l[q] <= tgt - TK):
                return td * PV - 1.0
        return (c[last] - E) * side * PV - 1.0
    return None


def main(fd, sweep, ks):
    S = sessions(os.path.join(fd, "NQ_futures_5m.parquet"))
    ADR = adr_of(S)
    split = np.datetime64("2022-12-01")
    for k in ks:
        ref = json.load(open(os.path.join(sweep, f"book_k{k:.3f}.json")))
        on = {}
        for d, leg, side, p in ref.get("on_trades", []):
            on[d] = (p, side)
        days = np.array(ref["days"])
        mine = np.zeros(len(days))
        nd = 0
        for i, d in enumerate(days):
            date = pd.Timestamp(np.datetime64(int(d), "D"))
            A = ADR(date)
            s = S.get(date)
            day, used = 0.0, 0.0
            if np.isnan(A) and d in on:
                raise AssertionError(("overnight trade without an ADR", date))
            if np.isnan(A):
                continue
            n = int(max(1, min(20, np.floor(700.0 / A + 0.5))))
            if d in on:
                day += on[d][0]
                used += 0.5 * A * PV * n
            if s is None or not (s["m"] == 570).any():
                mine[i] = day
                continue
            half = s["m"][-1] < 930
            dr = (s["c"][s["m"] == 570][0] - s["o"][0]) / A if s["m"][0] == 570 else np.nan
            side = 0 if np.isnan(dr) or abs(dr) < k else (1 if dr > 0 else -1)
            nd += side != 0
            if not half:
                if side != 0 and used + 0.35 * A * PV * n <= 1200.0:
                    day += pyramid(s, side, A) * n
                    used += 0.35 * A * PV * n
                if used + 0.25 * A * PV * n <= 1200.0:
                    x = ib(s, side, A)
                    if x is not None:
                        day += x * n
            mine[i] = day
        eng = np.array(ref["book"]["all"]["daily"])
        diff = np.abs(mine - eng) > 0.01
        tune = days < split.astype(int)
        print(f"k={k:.2f}: drive days {nd} (engine {ref['drive_days']['all']}); net mine {mine.sum():.0f} engine {eng.sum():.0f};"
              f" tuning {mine[tune].sum():.0f} / {eng[tune].sum():.0f}; held out {mine[~tune].sum():.0f} / {eng[~tune].sum():.0f};"
              f" days that differ {int(diff.sum())} (by ${np.abs(mine - eng)[diff].sum():.0f} in all)", flush=True)
        for i in np.flatnonzero(diff)[:8]:
            print("   ", np.datetime64(int(days[i]), "D"), round(mine[i], 2), round(eng[i], 2))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3:]])
