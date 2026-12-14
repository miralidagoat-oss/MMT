#!/usr/bin/env python3
"""The indicator's "last 30 trades" line, rebuilt and set against history (asked Dec 14 2026: "on the indicator, it says
its almost down 2100 in the past 5 minute timeframe bars").

usage: ONR_OD_K=0.05 python3 -I last30.py DATA_DIR RESEARCH_DIR OUT_DIR
  DATA_DIR      your MNQ file with the sessions after Nov 20 appended (e.g. data_dec14: Yahoo's bars for Dec 11 and 14,
                provisional; Yahoo has no 18:00 / 18:05 bars on Dec 13, so that night's entry is the 18:10 bar's close)
  RESEARCH_DIR  data_es (the research data, to Nov 20 2026)

The indicator's trade log in the evaluation phase lists the evaluation's trade of each session at your current inputs
(a fresh 25K Flex account: a $500 target and a $600 stop), filled from the chart's bars with commission and no slippage.
Here: account.EvalAccount's first trade from a fresh start on every session (r31_timing.allowed's series), at no
slippage (as the chart) and at 0.75 tick a fill (the research standard).
History: every run of 30 consecutive trades from Dec 2019 to Nov 20 2026, how often it was at least as far down, how
often a stretch like it came per year, and what the next 30 trades made after one.
Checks: the series on DATA_DIR equals the one on RESEARCH_DIR on every session to Nov 20; the window sums and the
percentiles are computed again with plain loops.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import engine as E  # noqa: E402
import r31_timing as R31  # noqa: E402
import research7 as R7  # noqa: E402

END = "2026-11-20"
N = 30
USER = -2100.0


CONFIGS = ("L25f", "L50f", "T25", "T50n", "T150n")   # the indicator's firm + size in the EVAL phase (friend_ladder8.CFG)
NAMES = {"L25f": "Lucid Flex 25K", "L50f": "Lucid Flex 50K", "T25": "Topstep 25K", "T50n": "Topstep 50K (the indicator's "
         "default)", "T150n": "Topstep 150K"}
_D = {}


def series(dd, slip, ek=None):
    if dd not in _D:
        _D[dd] = R7.load(dd)
    D = _D[dd]
    S = D.S
    kw = dict(R31.KW if ek is None else ek, slip=slip)
    days, x, leg = [], [], []
    for d in S.days.tolist():
        a = A.EvalAccount(S, **kw)
        a.step(d)
        days.append(int(d))
        x.append(a.pnl)
        if a.trades == 0:
            leg.append("")
        else:
            on = S.on_side(d) != 0 and not E.news_night(d)
            leg.append("overnight" if on else "09:35 drive")
    return np.array(days), np.array(x), leg


def roll(t, n):
    c = np.concatenate([[0.0], np.cumsum(t)])
    return c[n:] - c[:-n]


def main(dd, dres, out):
    assert E.OD_K == 0.05 and A.COMM_RT == 1.0
    os.makedirs(out, exist_ok=True)
    end = int(np.datetime64(END, "D").astype(np.int64))
    L = []
    res = {}
    for nm, slip in (("no slippage (as the chart)", 0.0), ("0.75 tick a fill", R31.KW["slip"])):
        days, x, leg = series(dd, slip)
        d2, x2, _ = series(dres, slip)
        m = days <= end
        assert np.array_equal(days[m], d2[d2 <= end]) and np.allclose(x[m], x2[d2 <= end], atol=1e-9)
        res[nm] = (days, x, leg)
    L.append(f"check: the series on {os.path.basename(dd.rstrip('/'))} equals the research data's on every session to {END}")
    days, x0, leg = res["no slippage (as the chart)"]
    x1 = res["0.75 tick a fill"][1]
    tr = np.flatnonzero(x0 != 0)
    last = tr[-N:]
    L.append("")
    L.append(f"Your last {N} evaluation trades (a fresh 25K Flex bracket each, 1 MNQ steps of the bracket's size), "
             f"through {np.datetime64(int(days[-1]), 'D')}:")
    for k in last:
        L.append(f"  {np.datetime64(int(days[k]), 'D')}  {leg[k]:12s} {x0[k]:+8.2f}   (0.75 tick: {x1[k]:+8.2f})")
    w = int((x0[last] > 0).sum())
    L.append(f"  net {x0[last].sum():+,.0f} with no slippage, {x1[last].sum():+,.0f} at 0.75 tick; won {w} of {N}")
    L.append("")
    L.append(f"History, Dec 2019 - {END} (your MNQ file), every run of {N} consecutive trades:")
    for nm, xx in (("no slippage", x0), ("0.75 tick", x1)):
        h = np.flatnonzero((xx != 0) & (days <= end))
        t = xx[h]
        s = roll(t, N)
        # plain-loop check of the window sums
        for j in range(0, len(s), 97):
            assert abs(sum(t[j:j + N]) - s[j]) < 1e-6
        now = float(xx[np.flatnonzero(xx != 0)[-N:]].sum())
        for lab, v in ((f"your indicator's {USER:+,.0f}", USER), (f"the rebuilt {now:+,.0f}", now)):
            p = 100.0 * np.mean(s <= v)
            pp = 100.0 * sum(1 for y in s if y <= v) / len(s)
            assert abs(p - pp) < 1e-9
            # separate stretches: a new one starts once the window sum has been above v in between
            ends = np.flatnonzero(s <= v)
            eps = 0 if not len(ends) else 1 + int(np.sum(np.diff(ends) > 1))
            yrs = (int(days[h[-1]]) - int(days[h[0]])) / 365.25
            L.append(f"  {nm}: {lab} or worse in {p:.1f}% of the {len(s):,} windows; {eps} separate stretches, "
                     f"{eps / yrs:.1f} a year")
        nxt = [t[j + N:j + 2 * N].sum() for j in np.flatnonzero(s <= USER) if j + 2 * N <= len(t)]
        allx = [t[j + N:j + 2 * N].sum() for j in range(len(s)) if j + 2 * N <= len(t)]
        L.append(f"  {nm}: typical {N} trades {np.median(s):+,.0f} (middle half {np.percentile(s, 25):+,.0f} to "
                 f"{np.percentile(s, 75):+,.0f}); worst {s.min():+,.0f}; the next {N} after a window at {USER:+,.0f} or "
                 f"worse: average {np.mean(nxt):+,.0f}, up in {100 * np.mean(np.array(nxt) > 0):.0f}% "
                 f"(after any window: {np.mean(allx):+,.0f}, up in {100 * np.mean(np.array(allx) > 0):.0f}%)")
    # the list on your 5-minute chart holds only 16 trades (TradingView's bar limit; you read "16 trades, won 7")
    n16 = 16
    k16 = np.flatnonzero(x0 != 0)[-n16:]
    now16 = float(x0[k16].sum())
    L.append("")
    L.append(f"Your chart's list (Lucid Flex 25K, EVAL): the last {n16} trades, {np.datetime64(int(days[k16[0]]), 'D')} to "
             f"{np.datetime64(int(days[k16[-1]]), 'D')}: won {int((x0[k16] > 0).sum())}, net {now16:+,.0f} with no slippage")
    h = np.flatnonzero((x0 != 0) & (days <= end))
    t = x0[h]
    s16 = roll(t, n16)
    assert all(abs(sum(t[j:j + n16]) - s16[j]) < 1e-6 for j in range(0, len(s16), 89))
    for lab, v in ((f"your panel's {USER:+,.0f}", USER), (f"the rebuilt {now16:+,.0f}", now16)):
        ends = np.flatnonzero(s16 <= v)
        eps = 0 if not len(ends) else 1 + int(np.sum(np.diff(ends) > 1))
        yrs = (int(days[h[-1]]) - int(days[h[0]])) / 365.25
        L.append(f"  {lab} or worse over {n16} trades: {100 * np.mean(s16 <= v):.1f}% of the {len(s16):,} windows from Dec "
                 f"2019 to {END}; {eps} separate stretches, {eps / yrs:.1f} a year")
    nxt = [t[j + n16:j + n16 + N].sum() for j in np.flatnonzero(s16 <= now16) if j + n16 + N <= len(t)]
    allx = [t[j + n16:j + n16 + N].sum() for j in range(len(s16)) if j + n16 + N <= len(t)]
    L.append(f"  typical {n16} trades {np.median(s16):+,.0f}; worst {s16.min():+,.0f}; the next {N} trades after {n16} at "
             f"{now16:+,.0f} or worse: average {np.mean(nxt):+,.0f}, up in {100 * np.mean(np.array(nxt) > 0):.0f}% (after any "
             f"{n16}: {np.mean(allx):+,.0f}, up in {100 * np.mean(np.array(allx) > 0):.0f}%)")
    import friend_ladder8 as F8
    L.append("")
    L.append(f"The same rebuild for each firm and size the indicator offers in the EVAL phase (a fresh account's bracket on "
             f"every trade, no slippage): the last {N} trades through {np.datetime64(int(days[-1]), 'D')}, and how often "
             f"{N} trades were at least that far down from Dec 2019 to {END}")
    for c in CONFIGS:
        ek = dict(F8.CFG[c]["ek"])
        dd_, xx, _ = series(dd, 0.0, ek)
        if c == "L25f":
            assert np.allclose(xx, x0)                   # the Lucid 25K Flex series above
        k = np.flatnonzero(xx != 0)
        now = float(xx[k[-N:]].sum())
        h = np.flatnonzero((xx != 0) & (dd_ <= end))
        s = roll(xx[h], N)
        ends = np.flatnonzero(s <= now)
        eps = 0 if not len(ends) else 1 + int(np.sum(np.diff(ends) > 1))
        yrs = (int(dd_[h[-1]]) - int(dd_[h[0]])) / 365.25
        wins = xx[k[-N:]][xx[k[-N:]] > 0]
        loss = xx[k[-N:]][xx[k[-N:]] < 0]
        L.append(f"  {NAMES[c]}: last {N} net {now:+,.0f} (won {len(wins)}: average win {wins.mean():+,.0f}, average loss "
                 f"{loss.mean():+,.0f}); that or worse in {100 * np.mean(s <= now):.1f}% of the windows, {eps / yrs:.1f} "
                 f"separate stretches a year; typical {np.median(s):+,.0f}, worst {s.min():+,.0f}")
    txt = "\n".join(L) + "\n"
    open(os.path.join(out, "last30.txt"), "w").write(txt)
    print(txt, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
