#!/usr/bin/env python3
"""Real S&P 500 futures 5-minute bars from the user's parquet -> the S&P input of the overnight score (SPXUSD.npz).

usage: python3 -I prep_es.py ES_PARQUET CFD_NPZ MNQ_NPZ OUT_DIR
  ES_PARQUET  SP500_futures_5m_2019-11-29_2026-11-28.parquet (time as a UTC timestamp, open, high, low, close, volume,
              trades): the S&P 500 future's front contract, 5-minute bars labelled by the bar's open, Nov 27 2019 18:00
              ET to Nov 27 2026 13:10 ET
  CFD_NPZ     the S&P input until now (HistData's S&P 500 CFD after spx_clock.py and fill_spx.py)
  MNQ_NPZ     the user's MNQ file (prep_mnq.py), the clock reference
Writes OUT_DIR/SPFUT_raw.npz (the export as recorded, prep_mnq.py's conversion and checks), OUT_DIR/SPXUSD.npz (the new
S&P input) and OUT_DIR/SPXUSD.npz.json (every check below).

The overnight trade's signal is the stretch score of the S&P 500 day session before it (engine.score_series): 14
features of the last 60 full 09:30-16:00 sessions (closes against their 5- to 60-session averages and highs, where the
day closed in its range, the opening gap, the overnight low), each divided by the 14-session average range. It needs
every full session, in order, on New York time.

- Conversion and checks as prep_mnq.py's: New York time from UTC with the tz database, times sorted and unique, on the
  5-minute grid, every price on the 0.25 tick, high >= open, close >= low, no bar in the 17:00-18:00 ET halt.
- Clock: week by week, the futures' 5-minute returns correlate best with real MNQ's with no shift, by at least 0.3
  over an hour either way (asserted for every week with enough common bars).
- Rolls: the raw front contract jumps at each quarterly roll by the spread between the two contracts. The score compares
  closes up to 60 sessions apart, so the series is back-adjusted. Every roll falls on a session's 18:00 open; its size
  is the change in the futures' premium over the CFD across that open (the median of futures close - CFD close over the
  last 30 minutes before 16:00 and over the first 60 minutes after 18:00). A roll is a change of at least 3 points that
  persists (at the session's own 15:30-16:00 the premium is still within half the change of its new level) in the 10
  days before a March, June, September or December expiry; asserted: one in each expiry month, and no lasting change
  of 5 points or more anywhere else. Every bar before a roll moves by its size, so the
  latest contract keeps its own prices.
- Before the futures start, the input stays the CFD, moved to the adjusted futures' level (the median of futures - CFD
  over the 5-minute closes of the first 5 full sessions both have): the 60-session lookback then runs across the join,
  and a level shift leaves every feature, and so every score, unchanged.
"""
import datetime as dt
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prep_mnq  # noqa: E402
from engine import load_npz, rth_sessions, score_series, sess_cols  # noqa: E402

EP = dt.datetime(1970, 1, 1)


def iso(m):
    return str(EP + dt.timedelta(minutes=int(m)))


def five(t, c):
    """1-minute closes -> 5-minute closes labelled by the bar's open (the last minute's close)."""
    g = t // 5 * 5
    last = np.r_[g[1:] != g[:-1], True]
    return g[last], c[last]


def clock(t, c, mt, mc):
    """Week by week: correlation of 5-minute returns with MNQ's at shifts of -60, 0, +60 minutes."""
    out, bad = [], []
    wk = (t // 1440 + 3) // 7                          # weeks from Monday (1970-01-01 was a Thursday)
    mwk = (mt // 1440 + 3) // 7
    for w in np.unique(wk):
        a = wk == w
        b = mwk == w
        if a.sum() < 300 or b.sum() < 300:
            continue
        ta, ra = t[a][1:], np.diff(np.log(c[a]))
        tb, rb = mt[b][1:], np.diff(np.log(mc[b]))
        cor = {}
        for sh in (-60, 0, 60):
            x, ia, ib = np.intersect1d(ta + sh, tb, return_indices=True)
            cor[sh] = float(np.corrcoef(ra[ia], rb[ib])[0, 1]) if len(x) >= 200 else np.nan
        out.append((iso(w * 7 * 1440 - 3 * 1440), cor))
        if not (cor[0] > 0.5 and cor[0] >= max(cor[-60], cor[60]) + 0.3):
            bad.append((iso(w * 7 * 1440 - 3 * 1440), cor))
    return out, bad


def main(src, cfd_path, mnq_path, out):
    os.makedirs(out, exist_ok=True)
    raw = os.path.join(out, "SPFUT_raw.npz")
    prep_mnq.main(src, raw)                             # conversion and checks, as for MNQ
    t, o, h, l, c = load_npz(raw)
    ct, co, ch, cl, cc = load_npz(cfd_path)
    mt, mo, mh, ml, mc = load_npz(mnq_path)
    info = dict(source=os.path.basename(src), cfd=os.path.basename(cfd_path), bars=int(len(t)), first_et=iso(t[0]), last_et=iso(t[-1]))
    # clock
    weeks, bad = clock(t, c, mt, mc)
    info["clock_weeks_checked"] = len(weeks)
    info["clock_weeks_not_best_at_0"] = bad
    assert not bad, bad[:5]
    c0 = np.array([x[1][0] for x in weeks])
    info["clock_correlation_at_0"] = dict(median=round(float(np.median(c0)), 3), lowest=round(float(c0.min()), 3),
                                          lowest_week=weeks[int(np.argmin(c0))][0],
                                          highest_at_60_either_way=round(float(max(max(x[1][-60], x[1][60]) for x in weeks)), 3))
    print(f"clock: {len(weeks)} weeks, every one best with no shift: correlation with MNQ median {np.median(c0):.3f}, "
          f"lowest {c0.min():.3f}; an hour either way at most {info['clock_correlation_at_0']['highest_at_60_either_way']}", flush=True)
    # the futures' premium over the CFD, 5-minute closes
    c5t, c5c = five(ct, cc)
    k = np.searchsorted(c5t, t)
    ok = (k < len(c5t)) & (c5t[np.minimum(k, len(c5t) - 1)] == t)
    prem = np.full(len(t), np.nan)
    prem[ok] = c[ok] - c5c[k[ok]]
    s, day = sess_cols(t)
    first = np.r_[0, np.flatnonzero(np.diff(day) != 0) + 1]
    last = np.r_[first[1:], len(t)]

    def med(pr, k, lo, hi):
        """median premium of session k's bars with lo <= minutes after 18:00 < hi (None if fewer than 3)"""
        a, b = first[k], last[k]
        x = pr[a:b][(s[a:b] >= lo) & (s[a:b] < hi)]
        x = x[~np.isnan(x)]
        return float(np.median(x)) if len(x) >= 3 else None

    rolls, cands = [], []
    for k in range(1, len(first)):
        before, after = med(prem, k - 1, 1290, 1320), med(prem, k, 0, 60)   # 15:30-16:00 before, 18:00-19:00 after
        if before is None or after is None:
            continue
        jump = after - before
        if abs(jump) < 3.0:
            continue
        nxt = med(prem, k, 1290, 1320)                                    # the same session's 15:30-16:00
        persists = nxt is not None and abs(nxt - after) < 0.5 * abs(jump)     # the new level holds through the next close
        date = dt.date(1970, 1, 1) + dt.timedelta(days=int(day[first[k]]))
        third_fri = min(x for x in (dt.date(date.year, date.month, q) for q in range(15, 22)) if x.weekday() == 4)
        in_window = date.month in (3, 6, 9, 12) and 0 <= (third_fri - date).days <= 10
        cands.append(dict(open_et=iso(t[first[k]]), session=str(date), jump=round(jump, 2), persists=persists, roll_week=in_window))
        if persists and in_window:
            rolls.append((int(first[k]), jump))
    info["roll_candidates"] = cands
    q = sorted({(dt.date(1970, 1, 1) + dt.timedelta(days=int(day[f]))).strftime("%Y-%m") for f, _ in rolls})
    expected = sorted({f"{y}-{m:02d}" for y in range(2019, 2027) for m in (3, 6, 9, 12)
                       if iso(t[0])[:7] <= f"{y}-{m:02d}" <= iso(t[-1])[:7]})
    info["rolls"] = [dict(open_et=iso(t[f]), jump=round(j, 2)) for f, j in rolls]
    assert q == expected, (q, expected)
    other = [x for x in cands if x["persists"] and not x["roll_week"]]
    info["largest_lasting_change_outside_rolls"] = max(other, key=lambda x: abs(x["jump"])) if other else None
    assert all(abs(x["jump"]) < 5.0 for x in other), other                # basis noise, not a contract change
    print(f"rolls: {len(rolls)}, one in each expiry month from {q[0]} to {q[-1]}, at an 18:00 open; sizes "
          f"{min(j for _, j in rolls):+.2f} to {max(j for _, j in rolls):+.2f} points", flush=True)
    # back-adjust: every bar before a roll moves by its size
    adj = np.zeros(len(t))
    for f, j in rolls:
        adj[:f] += j
    oa, ha, la, ca = o + adj, h + adj, l + adj, c + adj
    pa = prem + adj
    # no jump left: the premium across every 18:00 open after adjustment
    left = []
    for k in range(1, len(first)):
        before, after = med(pa, k - 1, 1290, 1320), med(pa, k, 0, 60)
        if before is not None and after is not None:
            left.append(after - before)
    left = np.abs(np.array(left))
    info["premium_change_across_18:00_after_adjustment"] = dict(median=round(float(np.median(left)), 2), p99=round(float(np.percentile(left, 99)), 2),
                                                               max=round(float(left.max()), 2))
    # the join: the CFD before the futures start, moved to the adjusted futures' level
    full = []
    for k in range(len(first)):                               # the first 5 sessions with a full 09:30-16:00 (78 bars)
        a, b = first[k], last[k]
        if np.sum((s[a:b] >= 930) & (s[a:b] < 1320)) >= 78:
            full.append(int(day[a]))
        if len(full) == 5:
            break
    m5 = np.isin(day, full) & (s >= 930) & (s < 1320) & ~np.isnan(pa)
    shift = float(np.median(pa[m5]))
    keep = ct < t[0]
    info["join"] = dict(futures_from=iso(t[0]), cfd_until=iso(ct[keep][-1]), cfd_shift=round(shift, 3), cfd_minutes=int(keep.sum()))
    T = np.r_[ct[keep], t]
    O, H, L, C = (np.r_[x[keep] + shift, y] for x, y in ((co, oa), (ch, ha), (cl, la), (cc, ca)))
    assert np.all(np.diff(T) > 0)
    np.savez_compressed(os.path.join(out, "SPXUSD.npz"), t=T, o=O, h=H, l=L, c=C)
    # scores: the new input against the CFD
    new, _ = score_series(rth_sessions(T, O, H, L, C))
    old, _ = score_series(rth_sessions(ct, co, ch, cl, cc))
    both = sorted(d for d in new if d in old and not np.isnan(new[d]) and not np.isnan(old[d]))
    pre = [d for d in both if d < day[0]]
    assert all(abs(new[d] - old[d]) < 1e-9 for d in pre), "a CFD session's score moved"
    fut = [d for d in both if d >= day[0] + 90]                           # sessions whose 60-session lookback is all futures
    a = np.array([old[d] for d in fut])
    b = np.array([new[d] for d in fut])
    THR, THR_B = 0.7187, 0.8985
    side = lambda x, th: np.where(x >= th, 1, np.where(x <= -th, -1, 0))  # noqa: E731
    cmp = {}
    for name, th in (("as built 0.7187", THR), ("blind 0.8985", THR_B)):
        so, sn = side(a, th), side(b, th)
        cmp[name] = dict(cfd_trades=int((so != 0).sum()), futures_trades=int((sn != 0).sum()), both_same_side=int(((so == sn) & (so != 0)).sum()),
                         only_cfd=int(((so != 0) & (sn == 0)).sum()), only_futures=int(((sn != 0) & (so == 0)).sum()),
                         opposite=int(((so * sn) == -1).sum()))
    info["scores"] = dict(cfd_sessions_unchanged=len(pre), compared=len(fut), first=str(dt.date(1970, 1, 1) + dt.timedelta(days=int(fut[0]))),
                          correlation=round(float(np.corrcoef(a, b)[0, 1]), 4), mean_futures_minus_cfd=round(float((b - a).mean()), 4),
                          sd_difference=round(float((b - a).std()), 4), signals=cmp)
    json.dump(info, open(os.path.join(out, "SPXUSD.npz.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in info.items() if k not in ("roll_candidates", "clock_weeks_not_best_at_0")}, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
