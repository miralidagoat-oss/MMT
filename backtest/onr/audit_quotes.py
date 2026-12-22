#!/usr/bin/env python3
"""Numbers quoted to you on Dec 17 2026, counted again on the corrected data (audit, Dec 22 2026). Information only.

usage: ONR_OD_K=0.05 python3 -I audit_quotes.py DATA_DIR OUT_DIR      (DATA_DIR: rebuild_1m.py's folder, corrected rolls)
 - streaks of the evaluation trade (a fresh Lucid 25K Flex bracket each session, 0.75 tick), Dec 2019 - Nov 20 2026
 - how often the funded drive has a day like Dec 17, and what those days bring of its whole profit
 - why funded accounts die: a Lucid 25K funded account started on every session, the plan's settings and day budget
Each count is made twice with separate code (numpy and a plain loop) and must agree.
"""
import os
import sys
from collections import Counter

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import engine as E  # noqa: E402
import funded_day as FD  # noqa: E402
import ladder_search as LS  # noqa: E402
import r31_timing as R31  # noqa: E402
import r44_lit as L44  # noqa: E402
import research7 as R7  # noqa: E402

FIRST, END, DAY = "2019-12-01", "2026-11-20", "2026-12-17"


def streaks(w):
    """lengths of the winning and losing streaks, in order (numpy)"""
    w = np.asarray(w, bool)
    cut = np.flatnonzero(w[1:] != w[:-1]) + 1
    b = np.concatenate([[0], cut, [len(w)]])
    n = np.diff(b)
    return n[w[b[:-1]]], n[~w[b[:-1]]]


def streaks_plain(w):
    win, los, cur, n = [], [], None, 0
    for v in list(w) + [None]:
        if v == cur:
            n += 1
            continue
        if cur is not None:
            (win if cur else los).append(n)
        cur, n = v, 1
    return win, los


def main(dd, out):
    assert E.OD_K == 0.05 and A.COMM_RT == 1.0
    os.makedirs(out, exist_ok=True)
    S = R7.load(dd).S
    iso = np.array([str(np.datetime64(int(d), "D")) for d in S.days])
    T = ["Numbers quoted on Dec 17 2026, counted again on the corrected data", ""]
    # ---- evaluation streaks
    x, wd = [], []
    for d, s in zip(S.days.tolist(), iso):
        if FIRST <= s <= END:
            a = A.EvalAccount(S, **R31.KW)
            a.step(d)
            if a.trades:
                x.append(a.pnl)
                wd.append(s)
    x = np.array(x)
    w = [bool(v > 0) for v in x]
    sw, sl = streaks(w)
    pw, pl = streaks_plain(w)
    assert sw.tolist() == pw and sl.tolist() == pl
    p = float(np.mean(w))
    c = Counter(sw.tolist())
    T += [f"Evaluation trade, {wd[0]} to {wd[-1]}: {len(x):,} trades, won {100 * p:.1f}%, average {x.mean():+.1f} $",
          f"  winning streaks {len(sw)}, average {sw.mean():.2f}, longest {sw.max()}; losing streaks {len(sl)}, average {sl.mean():.2f}, "
          f"longest {sl.max()}",
          "  winning streaks by length: " + ", ".join(f"{k}: {c[k]} ({100 * c[k] / len(sw):.0f}%)" for k in sorted(c)),
          "  a streak that reached n went on to n+1: " + ", ".join(
              f"{k}: {int((sw > k).sum())} of {int((sw >= k).sum())} ({100 * (sw > k).sum() / (sw >= k).sum():.0f}%)" for k in range(1, 7)),
          f"  chance of the first n trades all winning at {100 * p:.1f}%: " + ", ".join(f"{k}: {100 * p ** k:.0f}%" for k in range(1, 5))]
    # ---- big drive days, in units of the day's average range
    dr = L44.book_legs(dd)["book: 09:35 drive (pyramid)"]
    v = {str(np.datetime64(int(d), "D")): float(u) for d, u in dr.items()}
    big = v[DAY]
    h = np.array([u for s, u in sorted(v.items()) if FIRST <= s <= END and u != 0.0])
    yrs = (np.datetime64(END) - np.datetime64("2019-12-20")).astype(int) / 365.25
    T += ["", f"The funded drive (1 MNQ + the add, commission, 1 tick a fill): {len(h):,} trades, {len(h) / yrs:.0f} a year, "
              f"{h.sum():+.1f} units of the average day's range in all; {DAY} made {big:+.3f} units"]
    for lab, k in ((f"as big as {DAY}", 1.0), ("80% of it", 0.8), ("half of it", 0.5)):
        m = h >= k * big
        assert m.sum() == sum(1 for u in h.tolist() if u >= k * big)
        T.append(f"  {lab} ({k * big:+.2f} units or more): {int(m.sum())} days, {m.sum() / yrs:.1f} a year, 1 in {len(h) / m.sum():.0f} drives; "
                 f"{100 * h[m].sum() / h.sum():.0f}% of the drive's whole profit; all other drives together {h[~m].sum():+.1f} units")
    # ---- why funded accounts die
    kw = {k: y for k, y in LS.CFG["L25f"]["fk"].items() if k != "r7legs"}
    kw["slip"] = 0.1875
    starts = [k for k, s in enumerate(iso) if "2020-01-02" <= s <= END]
    rows = [FD.life(S, A.FundedAccount, k, kw) for k in starts]
    ev = Counter(e for e, _, _ in rows)
    dead = [(pay, days) for e, pay, days in rows if e in ("blown", "dead")]
    n0 = [d for pay, d in dead if not pay]
    ln = np.array([len(d) for d in n0])
    day = [[sum(q) for _, _, q in d] for d in n0]
    won = np.array([sum(z > 0 for z in d) for d in day])
    lost = np.array([sum(z < 0 for z in d) for d in day])
    worst = np.array([min(d) for d in day])
    T += ["", f"Funded Lucid 25K started on each of {len(starts):,} sessions, {iso[starts[0]]} to {iso[starts[-1]]}: " + ", ".join(
        f"{k} {n:,}" for k, n in ev.items()) + " (done = closed after the 4th payout; dead = under $200 above the floor, no trade left)",
        f"  ended by losses: {len(dead):,}; before any payout {len(n0):,} = {100 * len(n0) / len(dead):.0f}%",
        f"  those without a payout lived a median {np.median(ln):.0f} sessions (half within {np.median(ln):.0f}, 90% within {np.percentile(ln, 90):.0f}); "
        f"median {np.median(won):.0f} winning and {np.median(lost):.0f} losing days; worst day a median {np.median(worst):,.0f} $",
        f"  worst day under -$600 in {100 * np.mean(worst < -620):.1f}% of them"]
    txt = "\n".join(T) + "\n"
    open(os.path.join(out, "quotes.txt"), "w").write(txt)
    print(txt)


if __name__ == "__main__":
    main(*sys.argv[1:3])
