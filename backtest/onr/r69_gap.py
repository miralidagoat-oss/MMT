#!/usr/bin/env python3
"""Why the friend's engine and this one differ (Dec 30 2026, information): its start years, its way of counting, bars of 1 and of 5 minutes, and the closer stop.

usage: ONR_OD_K=0.05 python3 -I r69_gap.py R59_DATA_DIR OUT_DIR
Its way of counting: one evaluation on day 1, then one every 10.5 sessions even while five accounts are funded; a passed one waits for one of five funded places; two payouts on a day count once towards
payout 2; every start day with 252 sessions after it, medians; prices at today's level, 0.75 tick, $1.00 a contract. "Full" is this book without the funded overnight trade; "simple" the pasted rules of round 68."""
import os
import sys

import numpy as np
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r61_gold as G  # noqa: E402
import r68_simple as R  # noqa: E402
import r69_closer as C  # noqa: E402

YEARS = ((2011, 2013), (2014, 2020), (2021, 2025))
# evaluation style, funded style (r68_simple's), or a way of round 69 for the whole book
WAYS = [("full, as here: no trade if it doesn't fit", R.FULL, "NOW"), ("full, a closer stop, down to $50", R.FULL, "CLOSER"), ("simple with 6:35", R.SIMDRIVE, None), ("7:30 order only", R.SIMPLE, None)]
FRIEND = {"full": "82 / 74 / 69; $7,140 / $8,980 / $7,206; paid once 54 / 55 / 54%", "simple with 6:35": "85 / 81 / 92; $6,145 / $5,435 / $4,735",
          "7:30 order only": "73 / 135 / 108; $7,032 / $1,882 / $5,611; evaluations 58 / 47 / 47%, paid once 63 / 49 / 53%, payout days 12.2 / 5.2 / 8.4, paid out $9,344 / $4,125 / $7,272"}


@njit(cache=True)
def business(X, rec, style, W, cost):
    """W[0] < 0: the funded account trades like the evaluation (r68_simple), else round 69's way W. Returns payout 2, money, evaluations passed / over, funded accounts, those paid at least once, days with a payout, $ paid out"""
    st, state, got, path, no = np.zeros((60, 5)), np.zeros(60, np.int64), np.zeros(60), np.zeros(1500), np.zeros(3, np.bool_)
    out, due = np.zeros(8), 0.0
    out[0] = 9999.0
    for k in range(len(rec)):
        if k >= due:
            i = int(np.argmin(state))
            state[i], st[i, :], got[i] = 1, 0.0, 0.0
            out[1] -= R.PRICE
            due += 10.5
        paid = False
        for i in range(60):
            if state[i] == 3 and (state == 2).sum() < 5:
                state[i], st[i, :] = 2, 0.0
                out[4] += 1
            if state[i] == 1:
                x = R.ev_step(X, st[i], rec[k], style, no)
                if x != 0:
                    state[i] = 3 if x == 1 else 0
                    out[2] += x == 1
                    out[3] += 1
            elif state[i] == 2:
                x, amt = R.fu_step(X, st[i], rec[k], style, no, True) if W[0] < 0 else C.fund(X, st[i], rec[k], W, cost, path)
                if amt > 0:
                    out[1] += 0.9 * amt
                    out[7] += 0.9 * amt
                    out[5] += got[i] == 0
                    got[i], paid = 1, True
                if x != 0:
                    state[i] = 0
        if paid:
            out[6] += 1
            if out[6] == 2:
                out[0] = k + 1
    return out


def main(gd, out):
    os.makedirs(out, exist_ok=True)
    L = []

    def say(s=""):
        print(s, flush=True)
        L.append(s)
    say("medians of every start day (started 2011-13 / 2014-20 / 2021-25): session of payout 2; money after 252 sessions; then averages")
    for k, v in FRIEND.items():
        say(f"  the friend, {k}: {v}")
    no, only = np.zeros(3, bool), np.array([False, False, True])
    for tf in (5, 1):
        D, X = R.prep(C.sessions(gd, tf))
        year = np.array([int(str(np.datetime64(int(d), "D"))[:4]) for d in D.day])
        ko = np.flatnonzero(~np.isnan(D.adr) & (D.day >= G.dn("2011-03-01")) & (D.day <= G.dn("2026-11-20")))
        y0, c = year[ko[:len(ko) - R.DAYS + 1]], C.cost_of(D, 0.0)
        say(f"\nbars of {tf} minute{'s' if tf > 1 else ''}; $ a trade, 1 MNQ, 2011-13 / 2014-20 / 2021-26:")
        for nm, f in (("7:30 order", lambda k: R.simple_day(X, k, 1.0, 600.0, 500.0, False, no)), ("6:35 trade", lambda k: R.simple_day(X, k, 1.0, 600.0, 500.0, True, only)), ("drive with the add", lambda k: (D.has[k, 1], D.leg[k, 1])),
                      ("first-hour breakout", lambda k: (D.has[k, 2], D.leg[k, 2]))):
            v = [np.array([f(k) for k in ko[(year[ko] >= a) & (year[ko] <= b)]], float) for a, b in ((2011, 2013), (2014, 2020), (2021, 2026))]
            say(f"  {nm:22s}" + " / ".join(f"{x[x[:, 0] > 0, 1].mean():+.1f}" for x in v))
        for nm, style, way in WAYS:
            W = np.array(C.WAYS[way] if way else (-1, 0, 0, 0), float)
            z = [np.array([business(X, ko[i:i + R.DAYS], style, W, c) for i in np.flatnonzero((y0 >= a) & (y0 <= b))]) for a, b in YEARS]
            j = lambda f: " / ".join(f(x) for x in z)                                                                  # noqa: E731
            say(f"  {nm:42s}" + j(lambda x: R.med(x[:, 0])) + "; " + j(lambda x: f"${np.median(x[:, 1]):,.0f}") + "; evaluations pass " + j(lambda x: f"{100 * x[:, 2].sum() / x[:, 3].sum():.0f}") + "%, funded paid once "
                + j(lambda x: f"{100 * x[:, 5].sum() / x[:, 4].sum():.0f}") + "%, payout days " + j(lambda x: f"{x[:, 6].mean():.1f}") + ", paid out " + j(lambda x: f"${x[:, 7].mean():,.0f}"))
    open(os.path.join(out, "gap.txt"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    assert E.OD_K == 0.05
    main(*sys.argv[1:3])
