#!/usr/bin/env python3
"""Round 71 (PREREG_R71.md): plans with nothing to do between 7:35 AM and 3:10 PM Pacific, in Lucid 25K accounts.

Somebody looks at the platform at 6:35 and at 7:30 AM and not again before 3:10 PM. Everything else has to run on the platform: stops, targets, trailing stops, a stop that goes to the entry by itself, an
entry order with an expiry time. What is still open at 1:45 PM Pacific is closed by Lucid itself (here at 1:40 PM, the last minute of the data).

usage: ONR_OD_K=0.05 python3 -I r71_free.py R59_DATA_DIR OUT_FILE PART [HISTORIES]
  same             the new engine gives this book's and ONR Morning v1's published days and years again
  judged0-3        one of the four judged cells each (first half full edge, a quarter gone, second half the same)
  old0, old1       information: 2011-13, 2014-19, the years the candidate was chosen on
  days             information: a funded account that starts every day fresh, by year
  cancel0-5        information: when the 7:30 order is cancelled (the four periods, then the judged halves with a quarter of the edge gone)
  low0-5           information: what an almost empty account does at 6:35"""
import os
import sys

import numpy as np
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r60_sim as M  # noqa: E402
import r61_gold as G  # noqa: E402
import r68_simple as R  # noqa: E402
import r69_closer as C  # noqa: E402
import r70_morning as Q  # noqa: E402
from r68_simple import COMM, DAYS, HALVES, PRICE, PV, SLIP, TK  # noqa: E402

NM = 1360                                    # minutes of a session in the data: 18:00 to 16:40 New York
LOOK = 55                                    # 10:30 New York, counted from 9:35: the second look
OLD = Q.OLD
T25 = M.TYPES["L25f"]

# one funded day, distances in average ranges, times in minutes after 9:35 New York
NAMES = ("t635", "n1", "s1", "tr1", "go1", "be1", "tg1", "add", "s2", "tr2", "go2", "link", "until2", "both", "look", "t730", "s3", "tg3", "tr3", "go3", "until3", "out", "flat", "tick", "late", "one")
#   t635    the 6:35 trade (0 no, 1 yes)           n1  its contracts         s1  its first stop          tr1  its trail (0 none)   go1  profit from which the trail runs    be1  profit at which its stop goes to the entry by itself (0 never)
#   tg1     its take-profit (0 none)               add a second contract at this profit (0 none)        s2, tr2, go2  the same for it, s2 from its own entry
#   link    1: the second order is gone when the first contract is out    until2  the second order's expiry    both  1: when the second contract is in, both stops go to the first entry at once (as the book does)
#   look    1: at 7:30 somebody moves the stop(s) to the entry if the second contract is in (or, without one, if the price has been 0.1 ahead) and the price is ahead of the entry; a second order not filled by then is cancelled
#   t730    the 7:30 order: 0 none, 1 one side (the 6:35 trade's, else the half of the first hour the price is in), 2 the 6:35 trade's side, else both (one cancels the other)
#   s3, tg3, tr3, go3  its stop, target, trail       until3  last minute an order may fill    out  the minute everything is closed (385 = 1:00 PM, 425 = 1:40 PM)     flat  1: no 7:30 order while the 6:35 trade is open
#   tick    0: a stop that moves by itself does so at the end of each minute. 1: the worst case, in every minute the price first goes as far ahead as it does, the stop follows at once, and then it comes back
#   one     1: the 6:35 trade's trail is its first stop, also when that had to go closer (a plain trailing stop knows only one distance). 2: a stop that had to go closer stays where it is. 3: then no 6:35 trade
#   late    the 6:35 trade so many minutes late, at the market price, its stop measured from there
BASE = dict(t635=1, n1=1, s1=0.35, tr1=0.25, go1=0, be1=0, tg1=0, add=0.15, s2=0.15, tr2=0.25, go2=0.10, link=1, until2=999, both=1, look=0, t730=2, s3=0.25, tg3=0.5, tr3=0, go3=0, until3=-1, out=385, flat=0, tick=0, late=0, one=0)


def plan(**k):
    assert not set(k) - set(NAMES), set(k) - set(NAMES)
    return np.array([float({**BASE, **k}[n]) for n in NAMES])


def load(gd, last="2026-11-20", now=True):
    """r69_closer's signals and prices, with the minutes until 16:40 New York: the same tuple, its windows now parts of one long row of minutes. now: at today's price level"""
    D, X = C.load(gd, 1) if now else R.prep(C.sessions(gd, 1), now=False)
    z = np.load(os.path.join(gd, "NQ.npz"))
    q = z["days"] <= G.dn(last)
    assert (z["days"][q] == D.day).all()
    o, h, l, c = ((z[k][q] * D.scale[:, None]).ravel() for k in "OHLC")
    end, K = z["end"][q], D.K
    w = np.zeros((K, 4), np.int64)
    a = np.arange(K) * NM
    w[:, 0], w[:, 1] = a + 10, a + 930
    w[:, 2], w[:, 3] = a + 935, a + 1320
    for k in range(K):                       # a session without a window in the signals has none here either
        if X[5][k, 1] <= X[5][k, 0]:
            w[k, 1] = w[k, 0]
        else:
            w[k, 1] = w[k, 0] + X[5][k, 1] - X[5][k, 0]
        w[k, 3] = w[k, 2] + max(0, X[5][k, 3] - X[5][k, 2])
    cmin, cmax = np.empty(len(o)), np.empty(len(o))
    for k in range(K):
        for i, e in ((w[k, 0], w[k, 1]), (w[k, 2], a[k] + NM)):
            cmin[i:e], cmax[i:e] = np.minimum.accumulate(l[i:e]), np.maximum.accumulate(h[i:e])
    return D, X[:5] + (w,) + X[6:9] + (o, h, l, c, cmin, cmax) + X[15:], end


def until_close(X, end):
    """the same with everything left until 16:40: the day trades' window ends there"""
    w = X[5].copy()
    full = (w[:, 3] - w[:, 2] == 385) & (end >= NM - 1)
    w[full, 3] = w[full, 2] + 425
    return X[:5] + (w,) + X[6:]


def no_cancel(X):
    """nobody cancels the 7:30 order: it stays until the last minute"""
    ib, w = X[16].copy(), X[5]
    k = ~np.isnan(ib[:, 4])
    ib[k, 4] = (w[:, 3] - w[:, 2] - 1)[k]
    return X[:16] + (ib,)


# ------------------------------------------------------------------------------------------------ one funded day
@njit(cache=True)
def funded_day(X, r, P, room, least, cost, path, slip):
    """-> (result of the day, worst open result of the day, trades); room: what the day may lose, in $. N: this book's size, 350 / range, at least 1 (everything is for one unit until the last line)"""
    adr, half, news, on, od, w, e, leg, has, o, h, l, c, cmin, cmax, worst, ib = X
    a0, b0 = w[r, 2], w[r, 2] + int(P[21])
    A, side, m = adr[r], od[r], b0 - a0
    N = max(1.0, min(10.0, np.floor(350.0 / A + 0.5)))
    room /= N
    path[:m] = 0.0
    day, trades, k = 0.0, 0, int(ib[r, 3]) if not np.isnan(ib[r, 0]) else 9999
    alive_until, trigger = a0 - 1, False
    if P[0] > 0 and side != 0 and has[r, 1]:
        n, sd = P[1], P[2] * A
        if n * sd * PV > room:
            sd = (room - n * COMM) / (n * PV) if P[25] != 3 else 0.0
        if sd >= least:
            trades += 1
            room -= n * sd * PV
            trail = min(P[3] * A, sd) if P[25] == 1 else 1e9 if P[25] == 2 and sd < P[2] * A - 1e-9 else P[3] * A
            i0 = a0 + int(P[24])
            E0 = (e[r, 1] if P[24] == 0 else o[i0] + e[r, 1] - o[a0]) + side * slip
            s1, s2, best, e2, x1, x2 = E0 - side * sd, np.nan, E0, np.nan, np.nan, np.nan
            lvl, tgt = E0 + side * P[7] * A, E0 + side * P[6] * A
            first, second, waiting, alone = True, False, P[7] > 0, False
            alive_until = b0
            for j in range(i0, b0):
                q = j - a0
                if P[23] > 0:                                                 # the worst case: this minute's best price first
                    b2 = max(best, h[j]) if side == 1 else min(best, l[j])
                    u2 = (b2 - E0) * side
                    if first and P[5] > 0 and u2 >= P[5] * A:
                        s1 = max(s1, E0) if side == 1 else min(s1, E0)
                    if first and P[3] > 0 and u2 >= P[4] * A:
                        t = b2 - side * trail
                        s1 = max(s1, t) if side == 1 else min(s1, t)
                    if second and P[9] > 0 and (b2 - lvl) * side >= P[10] * A:
                        t = b2 - side * P[9] * A
                        s2 = max(s2, t) if side == 1 else min(s2, t)
                if first:
                    if (l[j] <= s1) if side == 1 else (h[j] >= s1):
                        x1, first = (o[j] if (o[j] - s1) * side <= 0 else s1) - side * slip, False
                    elif P[6] > 0 and ((h[j] >= tgt + TK) if side == 1 else (l[j] <= tgt - TK)):
                        x1, first = tgt, False
                if second and ((l[j] <= s2) if side == 1 else (h[j] >= s2)):
                    x2, second = (o[j] if (o[j] - s2) * side <= 0 else s2) - side * slip, False
                was = first or second
                if not was and not (waiting and P[11] == 0):
                    alive_until = j
                    break
                best = max(best, h[j]) if side == 1 else min(best, l[j])
                if waiting and P[14] > 0 and q >= LOOK:                       # the second look: an order that has not filled is cancelled
                    waiting = False
                if waiting and q > P[12]:
                    waiting = False
                if waiting and (first or P[11] == 0) and ((h[j] >= lvl) if side == 1 else (l[j] <= lvl)):
                    e2, second, waiting, alone = (o[j] if (o[j] - lvl) * side > 0 else lvl) + side * slip, True, False, not first
                    s2 = lvl - side * P[8] * A
                    if P[13] > 0:
                        s1 = max(s1, E0) if side == 1 else min(s1, E0)
                        s2 = max(s2, E0) if side == 1 else min(s2, E0)
                    if P[23] > 0 and ((l[j] <= s2) if side == 1 else (h[j] >= s2)):      # the worst case: filled on the way out, stopped on the way back
                        x2, second = s2 - side * slip, False
                x = l[j] if side == 1 else h[j]
                path[q] += n * (((x if first else x1) - E0) * side * PV - cost) + ((((x if second else x2) - e2) * side * PV - cost) if not np.isnan(e2) else 0.0)
                up = (best - E0) * side
                if up >= 0.1 * A - 0.000001:
                    trigger = True
                if P[14] > 0 and q == LOOK - 1 and (trigger if P[7] == 0 else second) and (c[j] - E0) * side > 0:        # somebody looks at 7:30
                    s1 = max(s1, E0) if side == 1 else min(s1, E0)
                    if second:
                        s2 = max(s2, E0) if side == 1 else min(s2, E0)
                if P[5] > 0 and up >= P[5] * A:
                    s1 = max(s1, E0) if side == 1 else min(s1, E0)
                if P[3] > 0 and up >= P[4] * A:
                    t = best - side * trail
                    s1 = max(s1, t) if side == 1 else min(s1, t)
                if second and P[9] > 0 and (best - lvl) * side >= P[10] * A:
                    t = best - side * P[9] * A
                    s2 = max(s2, t) if side == 1 else min(s2, t)
            px = c[b0 - 1] - side * slip
            if first:
                x1 = px
            if second:
                x2 = px
            v = n * ((x1 - E0) * side * PV - cost) + (((x2 - e2) * side * PV - cost) if not np.isnan(e2) else 0.0)
            for j in range(alive_until, b0):
                path[j - a0] += v
            day += v
            if alone:                                                        # the second contract came in after the first one was out: its risk comes on top
                room -= P[8] * A * PV
    if P[15] > 0 and k < 9999 and (P[22] == 0 or alive_until <= a0 + k - 1):
        sd = P[16] * A
        if sd * PV > room:
            sd = (room - COMM) / PV
        if sd >= least:
            only = side
            if only == 0 and P[15] == 1:
                only = 1 if ib[r, 2] >= 0.5 * (ib[r, 0] + ib[r, 1]) else -1
            buy, sell = ib[r, 0] + TK, ib[r, 1] - TK
            last = int(ib[r, 4]) if P[20] < 0 else int(P[20])
            for j in range(a0 + k, min(a0 + last, b0 - 1) + 1):
                up_, dn = h[j] >= buy and only >= 0, l[j] <= sell and only <= 0
                if up_ and dn:
                    break
                if up_ or dn:
                    s = 1 if up_ else -1
                    E0 = (max(buy, o[j]) if up_ else min(sell, o[j])) + s * slip
                    trades += 1
                    st, tg, best, v, end = E0 - s * sd, E0 + s * P[17] * A, E0, np.nan, b0
                    if (E0 - (l[j] if s == 1 else h[j])) * s >= sd:
                        v, end = -sd * PV - cost - slip * PV, j
                    else:
                        path[j - a0] += ((l[j] if s == 1 else h[j]) - E0) * s * PV - cost
                        for i in range(j + 1, b0):
                            if P[23] > 0 and P[18] > 0:
                                b2 = max(best, h[i]) if s == 1 else min(best, l[i])
                                if (b2 - E0) * s >= P[19] * A:
                                    t = b2 - s * P[18] * A
                                    st = max(st, t) if s == 1 else min(st, t)
                            if (l[i] <= st) if s == 1 else (h[i] >= st):
                                v, end = ((o[i] if (o[i] - st) * s <= 0 else st) - s * slip - E0) * s * PV - cost, i
                                break
                            if P[17] > 0 and ((h[i] >= tg + TK) if s == 1 else (l[i] <= tg - TK)):
                                v, end = (tg - E0) * s * PV - cost, i
                                break
                            path[i - a0] += ((l[i] if s == 1 else h[i]) - E0) * s * PV - cost
                            best = max(best, h[i]) if s == 1 else min(best, l[i])
                            if P[18] > 0 and (best - E0) * s >= P[19] * A:
                                t = best - s * P[18] * A
                                st = max(st, t) if s == 1 else min(st, t)
                        if np.isnan(v):
                            v = (c[b0 - 1] - s * slip - E0) * s * PV - cost
                    for i in range(end, b0):
                        path[i - a0] += v
                    day += v
                    break
    return N * day, N * min(0.0, path[:m].min()) if m > 0 else 0.0, trades


@njit(cache=True)
def payout(st, day):
    """the account after its day, as r69_closer.fund: (-1 over, 1 closed, 0 open), gross payout"""
    fl = 100.0 if st[2] > 0 or st[1] >= 1100.0 else st[1] - 1000.0
    st[0] += day
    if st[0] <= fl:
        return -1, 0.0
    st[1] = max(st[1], st[0])
    if day >= 100.0:
        st[3] += 1
    if st[3] >= 5 and st[0] >= 1000.0 and st[0] > st[4]:
        amt = min(1000.0, max(500.0, 0.5 * st[0]))
        st[0] -= amt
        st[4], st[3] = st[0], 0
        st[2] += 1
        return (1 if st[2] >= 4 else 0), amt
    return 0, 0.0


@njit(cache=True)
def fund(X, st, r, P, cost, path, slip):
    adr, half, w = X[0], X[1], X[5]
    fl = 100.0 if st[2] > 0 or st[1] >= 1100.0 else st[1] - 1000.0
    cushion, day = st[0] - fl, 0.0
    if cushion < 50.0:
        return -1, 0.0
    if not np.isnan(adr[r]) and not half[r] and w[r, 3] > w[r, 2]:
        day, low, k = funded_day(X, r, P, min(600.0, cushion - 10.0), 19.0, cost, path, slip)
        if cushion + low <= 0.0:
            return -1, 0.0
    return payout(st, day)


# ------------------------------------------------------------------------------------------------ the evaluation
# V: which trades, in this order, the first one there is: 3:10 PM, 6:35 AM, the 7:30 AM order (0 never, 1 one side, 2 also both sides when 6:35 had no signal); then the day trades' last minute
@njit(cache=True)
def evaluation(X, st, r, V, cost, slip):
    """r69_closer.evaluation with a choice of trades: one bracket a day. -1 lost, 1 passed, 0 open"""
    adr, half, news, on, od, w, e, leg, has, o, h, l, c, cmin, cmax, worst, ib = X
    fl = 100.0 if st[1] >= 1100.0 else st[1] - 1000.0
    cushion = st[0] - fl
    if cushion < 50.0:
        return -1
    if not np.isnan(adr[r]):
        worse = slip + (cost - COMM) / PV
        q = 0 if V[0] > 0 and on[r] != 0 and not news[r] else 1 if V[1] > 0 and od[r] != 0 and not half[r] else 2 if V[2] > 0 and not half[r] and not np.isnan(ib[r, 0]) else -1
        n, sd, td = M.eval_bracket(T25, adr[r], cushion, st[2], st[0], COMM)
        day = 0.0
        if q == 0 or q == 1:
            s = on[r] if q == 0 else od[r]
            E0 = e[r, q] + s * worse
            b = w[r, 1] if q == 0 else w[r, 2] + int(V[3])
            day = n * ((M.bracket(o, c, cmin, cmax, w[r, 2 * q], b, s, E0, sd, td, slip) - E0) * s * PV - COMM)
        elif q == 2:
            only = od[r]
            if only == 0 and V[2] == 1:
                only = 1 if ib[r, 2] >= 0.5 * (ib[r, 0] + ib[r, 1]) else -1
            buy, sell, a0, b0 = ib[r, 0] + TK, ib[r, 1] - TK, w[r, 2], w[r, 2] + int(V[3])
            for j in range(a0 + int(ib[r, 3]), min(a0 + int(ib[r, 4] if V[4] < 0 else V[4]), b0 - 1) + 1):
                up_, dn = h[j] >= buy and only >= 0, l[j] <= sell and only <= 0
                if up_ and dn:
                    break
                if up_ or dn:
                    s = 1 if up_ else -1
                    E0 = (max(buy, o[j]) if up_ else min(sell, o[j])) + s * worse
                    if (E0 - (l[j] if s == 1 else h[j])) * s >= sd:
                        px = E0 - s * (sd + slip)
                    else:
                        px = M._walk(o, h, l, c, j + 1, b0, s, E0, sd, td, slip)[0]
                    day = n * ((px - E0) * s * PV - COMM)
                    break
        st[0] += day
        st[2] = max(st[2], day)
    if st[0] <= fl:
        return -1
    st[1] = max(st[1], st[0])
    return 1 if st[0] >= max(1250.0, st[2] / 0.4) else 0


@njit(cache=True)
def business(X, rec, V, P, cost, gap, most, slip, am=0):
    """am: 0 these plans, 1 ONR Morning v1 as in its code, 2 the same with two looks, no cancelling and closed by Lucid, 3 as 1 in the worst case, 4 as in its code until 8:15, then nobody (its order is cancelled then, Lucid closes the rest). As r70_morning.business: payout 1 and 2 (session), money, evaluations, passed, payouts, funded accounts paid at least once, trading days in funded accounts, lost evaluations, sessions of the passed ones"""
    st, state, got, age, path = np.zeros((5, 5)), np.zeros(5, np.int64), np.zeros(5), np.zeros(5), np.zeros(1500)
    out = np.array([9999.0, 9999.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
    due = 0.0
    am_out, am_until, am_hand = (425, 999, 1) if am == 2 else (425, 99, 100) if am == 4 else (385, -1, 0)
    for k in range(len(rec)):
        r = rec[k]
        if k >= due and out[3] < most:
            for i in range(5):
                if state[i] == 0:
                    state[i], st[i, :], got[i], age[i] = 1, 0.0, 0.0, 0.0
                    out[2] -= PRICE
                    out[3] += 1
                    due += gap
                    break
        for i in range(5):
            if state[i] == 1:
                age[i] += 1
                x = evaluation(X, st[i], r, V, cost[r], slip) if am == 0 else am_eval(X, st[i], r, cost[r], path, slip, am_out, am_until, am_hand, am == 3)
                if x == -1:
                    state[i] = 0
                    out[8] += 1
                elif x == 1:
                    state[i], st[i, :] = 2, 0.0
                    out[4] += 1
                    out[9] += age[i]
            elif state[i] == 2:
                out[7] += 1
                x, amt = fund(X, st[i], r, P, cost[r], path, slip) if am == 0 else am_fund(X, st[i], r, cost[r], path, slip, am_out, am_until, am_hand, am == 3)
                if amt > 0:
                    out[5] += 1
                    out[2] += 0.9 * amt
                    out[6] += got[i] == 0
                    got[i] = 1
                    if out[5] <= 2:
                        out[int(out[5]) - 1] = k + 1
                if x != 0:
                    state[i] = 0
    return out


# ------------------------------------------------------------------------------------------------ ONR Morning v1 with the same two looks
@njit(cache=True)
def am_day(X, r, lim, goal, size, cost, path, slip, out, until, hand, tick):
    """r70_morning.morning (its rules "whole") with hand 1: the stop goes to the entry only at 7:30, if the price has been 0.1 ahead by then and is ahead now; out, until: as in funded_day. hand 0: at once, as in its code; hand 2 or more: at once during the first so many minutes after 6:35, then nobody is there; tick 1: in the worst case inside a minute, as in funded_day"""
    adr, half, news, on, od, w, e, leg, has, o, h, l, c, cmin, cmax, worst, ib = X
    a0, b0 = w[r, 2], w[r, 2] + out
    A, day, over, free, k = adr[r], 0.0, False, a0, 0
    path[:b0 - a0] = 0.0
    side = od[r]
    if side != 0:
        n = max(1.0, min(size, np.floor(lim / (10.0 * PV + Q.CS))))
        sd, td = Q.down(min(0.5 * A, (lim - n * Q.CS) / (n * PV))), Q.up(goal / (n * PV))
        if sd < 10.0 or td <= 0.0:
            over = True
        else:
            E0 = e[r, 1] + side * slip
            stp, tgt, trig, best, be, seen, end = E0 - side * sd, E0 + side * td, Q.up(0.1 * A), E0, False, False, b0
            px = c[b0 - 1] - side * slip
            for j in range(a0, b0):
                if tick > 0 and hand == 0:
                    b2 = max(best, h[j]) if side == 1 else min(best, l[j])
                    if be or (b2 - E0) * side >= trig - 0.000001:
                        stp = max(stp, E0, b2 - 0.5 * A) if side == 1 else min(stp, E0, b2 + 0.5 * A)
                if (side == 1 and l[j] <= stp) or (side == -1 and h[j] >= stp):
                    px, end = (o[j] if (o[j] - stp) * side <= 0 else stp) - side * slip, j
                    break
                if (side == 1 and h[j] >= tgt + TK) or (side == -1 and l[j] <= tgt - TK):
                    px, end, over = tgt, j, True
                    break
                best = max(best, h[j]) if side == 1 else min(best, l[j])
                if (best - E0) * side >= trig - 0.000001:
                    seen = True
                there = hand == 0 or hand > 1 and j - a0 < hand
                if seen and not be and (there or hand == 1 and j - a0 == LOOK - 1 and (c[j] - E0) * side > 0):
                    be, stp = True, E0
                if be and there:
                    t = best - side * 0.5 * A
                    stp = max(stp, t) if side == 1 else min(stp, t)
                path[j - a0] += (((l[j] if side == 1 else h[j]) - E0) * side * PV - cost) * n
            v = ((px - E0) * side * PV - cost) * n
            for j in range(end, b0):
                path[j - a0] += v
            day, free, k = v, end + 1, 1
    if not over and not np.isnan(ib[r, 0]) and free <= a0 + int(ib[r, 3]):
        s = side if side != 0 else (1 if ib[r, 2] >= 0.5 * (ib[r, 0] + ib[r, 1]) else -1)
        lvl = ib[r, 0] + TK if s == 1 else ib[r, 1] - TK
        left = lim + day
        n = max(1.0, min(size, np.floor(left / (10.0 * PV + Q.CS))))
        sd = Q.down(min(0.25 * A, (left - n * Q.CS) / (n * PV)))
        td = min(Q.up((goal - day) / (n * PV)), Q.up(500.0 / (n * PV)), np.floor(0.5 * A / TK + 0.5) * TK)
        if sd >= 10.0 and td > 0.0:
            for j in range(a0 + int(ib[r, 3]), min(a0 + (int(ib[r, 4]) if until < 0 else until), b0 - 1) + 1):
                if (s == 1 and h[j] >= lvl) or (s == -1 and l[j] <= lvl):
                    E0 = (max(lvl, o[j]) if s == 1 else min(lvl, o[j])) + s * slip
                    if (E0 - (l[j] if s == 1 else h[j])) * s >= sd:
                        px, end = E0 - s * (sd + slip), j
                    else:
                        px, why, end = M._walk(o, h, l, c, j + 1, b0, s, E0, sd, td, slip)
                        if why == 3:
                            px, end = c[b0 - 1] - s * slip, b0
                        elif why == 0:
                            end = b0
                        for i in range(j, min(end, b0)):
                            path[i - a0] += (((l[i] if s == 1 else h[i]) - E0) * s * PV - cost) * n
                    v = ((px - E0) * s * PV - cost) * n
                    for i in range(end, b0):
                        path[i - a0] += v
                    day += v
                    k += 1
                    break
    return day, k


@njit(cache=True)
def am_eval(X, st, r, cost, path, slip, out, until, hand, tick):
    adr, half, w = X[0], X[1], X[5]
    fl = 100.0 if st[1] >= 1100.0 else st[1] - 1000.0
    cushion = st[0] - fl
    if cushion < 50.0:
        return -1
    if not np.isnan(adr[r]) and not half[r] and w[r, 3] > w[r, 2]:
        need = max(1250.0, st[2] / 0.4)
        size = max(1.0, min(10.0, np.floor(1500.0 / (adr[r] * PV) + 0.5)))
        day, k = am_day(X, r, min(600.0, cushion - 5.0), max(20.0, min(500.0, max(need - st[0], 0.0) + 15.0)), size, cost, path, slip, out, until, hand, tick)
        if cushion + path[:out].min() <= 0.0:
            return -1
        st[0] += day
        st[2] = max(st[2], day)
    if st[0] <= fl:
        return -1
    st[1] = max(st[1], st[0])
    return 1 if st[0] >= max(1250.0, st[2] / 0.4) else 0


@njit(cache=True)
def am_fund(X, st, r, cost, path, slip, out, until, hand, tick):
    adr, half, w = X[0], X[1], X[5]
    fl = 100.0 if st[2] > 0 or st[1] >= 1100.0 else st[1] - 1000.0
    cushion, day = st[0] - fl, 0.0
    if cushion < 75.0:
        return -1, 0.0
    if not np.isnan(adr[r]) and not half[r] and w[r, 3] > w[r, 2]:
        day, k = am_day(X, r, min(600.0, cushion - 10.0), 500.0, 1.0, cost, path, slip, out, until, hand, tick)
        if cushion + path[:out].min() <= 0.0:
            return -1, 0.0
    return payout(st, day)


NOW_E = np.array((1, 1, 0, 385, -1), float)


FREE_E = np.array((1, 1, 0, 425, -1), float)                                   # the same evaluation, its morning trade left to Lucid's close
LEFT = dict(both=0, link=0, until2=LOOK, out=425)                              # two looks, nothing after that; the 7:30 order cancels itself at 10:00
#            evaluation, funded day, 1-3: ONR Morning v1 (see business)
PLANS = {"MORNING": (NOW_E, {}, 1), "BOOK": (NOW_E, {}, 0),
         "MORNING-ALONE": (NOW_E, {}, 2),
         "ONE-NUMBER": (FREE_E, dict(LEFT, add=0, s1=.25, tr1=.25, t730=1, s3=.25, tr3=.25, tg3=0), 0),
         "BOOK-PLATFORM": (FREE_E, dict(LEFT, look=1, be1=.15), 0),
         "BOOK-PLAIN": (FREE_E, dict(LEFT, look=1, s1=.25, s2=.25, go2=0), 0),
         "TRAIL-AND-TARGET": (FREE_E, dict(LEFT, add=0, s1=.25, tr1=.25, t730=1), 0)}
ONE, TWO = PLANS["ONE-NUMBER"][1], PLANS["TRAIL-AND-TARGET"][1]
NO310 = np.array((0, 1, 0, 425, -1), float)
MORE = {"ONE-NUMBER, 7:30 order never cancelled": (FREE_E, dict(ONE, until3=999), 0), "ONE-NUMBER, closed by hand at 1:00 PM": (FREE_E, dict(ONE, out=385), 0), "ONE-NUMBER, both sides at 7:30": (FREE_E, dict(ONE, t730=2), 0),
        "ONE-NUMBER, only 6:35": (FREE_E, dict(ONE, t730=0), 0), "ONE-NUMBER, only 7:30": (FREE_E, dict(ONE, t635=0), 0),
        "ONE-NUMBER, no 3:10 PM trade": (NO310, ONE, 0),
        **{"TRAIL-AND-TARGET, " + n: (v, dict(TWO, **k), 0) for n, v, k in (("7:30 order never cancelled", FREE_E, dict(until3=999)), ("closed by hand at 1:00 PM", FREE_E, dict(out=385)), ("both sides at 7:30", FREE_E, dict(t730=2)), ("no 3:10 PM trade", NO310, {}),
                                                                            ("6:35 trade 1 minute late", FREE_E, dict(late=1)), ("5 minutes late", FREE_E, dict(late=5)), ("15 minutes late", FREE_E, dict(late=15)))}, **{f"ONE-NUMBER, trail {x}": (FREE_E, dict(ONE, s1=x, tr1=x, s3=x, tr3=x), 0) for x in (.15, .2, .3, .35)}}
# the plan as the indicator trades it since v3.0 (BUSY DAY): the 7:30 order cancelled at 8:15, and a 6:35 stop that has to go closer is a normal one that stays where it is
BUSY = dict(TWO, until3=99, one=2)
# added after the judged run, when it turned out that an order may not be able to cancel itself on a prop firm's account: somebody cancels it at a last look before 10:00
LOOKS = {"cancelled at 7:45": 69, "cancelled at 8:00": 84, "cancelled at 8:15": 99, "cancelled at 8:30": 114, "cancelled at 9:00": 144, "cancels itself at 10:00": -1, "cancelled at 11:00": 264, "never cancelled": 999}
JUDGED = ("ONE-NUMBER", "BOOK-PLATFORM", "BOOK-PLAIN", "TRAIL-AND-TARGET", "MORNING-ALONE")
CELLS = [(h, cut) for h in HALVES for cut in (0.0, 0.25)]


def run(X, H, cost, way, tick=0, slip=SLIP):
    V, k, am = way
    return np.array([business(X, rec, V, plan(**k, tick=tick), cost, 7.0, 19, slip, 3 if am == 1 and tick else am) for rec in H])


def line(z, z0):
    d = z[:, 2] - z0[:, 2]
    return (f"{R.med(z[:, 0]):>7s}{R.med(z[:, 1]):>7s}{np.median(z[:, 2]):9,.0f}{z[:, 2].mean():9,.0f}{100 * (z[:, 2] < 0).mean():7.1f}%{100 * z[:, 4].sum() / (z[:, 4] + z[:, 8]).sum():7.1f}%{100 * z[:, 6].sum() / z[:, 4].sum():9.1f}%{z[:, 5].mean():8.2f}"
            f"{100 * (z[:, 2].mean() / z0[:, 2].mean() - 1):+7.0f}%{d.mean():+8,.0f} (+-{d.std(ddof=1) / len(d) ** 0.5:.0f})")


HEAD = f"  {'':42s}{'pay 1':>7s}{'pay 2':>7s}{'typical':>9s}{'average':>9s}{'loss':>8s}{'passed':>8s}{'paid once':>10s}{'payouts':>8s}   average against MORNING"


def cell(gd, out, part, B):
    D, X, _ = load(gd)
    q = int(part[-1])
    h, cut = CELLS[q] if part[:-1] == "judged" else (list(OLD)[q], 0.0)
    ix = C.halves(D, HALVES if part[:-1] == "judged" else OLD)[h]
    H, cost = R.blocks(ix, B, DAYS, 69), C.cost_of(D, cut)
    L, res = [f"{h}, {'the full edge' if not cut else 'a quarter of the edge gone'}, {len(ix)} sessions, {B:,} histories, 1-minute bars"], {}
    for tick, lab in ((0, "a stop that moves by itself does so at the end of each minute (as in every round before)"), (1, "the worst case inside each minute")):
        L += ["  " + lab, HEAD]
        for w, way in {**PLANS, **(MORE if not cut else {})}.items():
            res[w, tick] = run(X, H, cost, way, tick)
            L.append(f"  {w:42s}" + line(res[w, tick], res["MORNING", tick]))
    if not cut:
        L += ["  every fill of a stop or a market order 0.5 points worse", HEAD]
        z0 = run(X, H, cost, PLANS["MORNING"], 0, SLIP + 0.5)
        for w in ("MORNING", "BOOK", *JUDGED):
            L.append(f"  {w:42s}" + line(run(X, H, cost, PLANS[w], 0, SLIP + 0.5), z0))
    if part[:-1] == "judged":
        for w in JUDGED:
            a, z, a1, z1 = res["MORNING", 0], res[w, 0], res["MORNING", 1], res[w, 1]
            t = (z[:, 2].mean() > a[:, 2].mean(), 100 * ((z[:, 2] < 0).mean() - (a[:, 2] < 0).mean()) <= 0.5, z1[:, 2].mean() > a1[:, 2].mean())
            L.append(f"  judged {w}: average higher {'yes' if t[0] else 'NO'}, losing histories at most 0.5 points more {'yes' if t[1] else 'NO'}, average higher in the worst case {'yes' if t[2] else 'NO'} -> {'passes here' if all(t) else 'fails here'}")
    open(out, "w").write("\n".join(L) + "\n\n")
    print("\n".join(L))


def same(gd, out):
    """the new engine against the old ones: this book's funded day at random cushions, its evaluation, whole years; the longer windows cut at 16:00 change nothing"""
    D, X0 = C.load(gd, 1)
    _, X, end = load(gd)
    L, g = [], np.random.default_rng(71)
    K, w0, w1 = D.K, X0[5], X[5]
    bad = 0
    for k in range(K):
        for q in (0, 1):
            a, b, a1, b1 = w0[k, 2 * q], w0[k, 2 * q + 1], w1[k, 2 * q], w1[k, 2 * q + 1]
            if b > a and not (b - a == b1 - a1 and all(np.array_equal(X0[i][a:b], X[i][a1:b1]) for i in (9, 10, 11, 12, 13, 14))):
                bad += 1
    L.append(f"{K} sessions: the windows' prices in the long rows and in the old arrays, {bad} differ")
    ok = np.flatnonzero(~np.isnan(D.adr))
    cost, path, p2 = C.cost_of(D, 0.1), np.zeros(1500), np.zeros(1500)
    F, bad, n = np.array(Q.CLOSER, float), 0, 0
    for r in np.repeat(ok, 3):
        peak = g.choice([0.0, 400.0, 1100.0, 2000.0])
        fl = 100.0 if peak >= 1100.0 else peak - 1000.0
        st = np.array([fl + g.choice([60.0, 150.0, 333.0, 610.0, 1000.0]), peak, 0.0, float(g.integers(0, 6)), 0.0])
        s2 = st.copy()
        a = C.fund(X0, st, r, F, cost, path)
        b = fund(X, s2, r, plan(), cost[r], p2, SLIP)
        n += 1
        if a[0] != b[0] or abs(a[1] - b[1]) > 1e-9 or abs(st - s2).max() > 1e-6:
            bad += 1
            if bad < 4:
                L.append(f"   {D.day[r]} {a} {b} {st} {s2}")
    L.append(f"this book's funded day, {n} random accounts: {bad} differ from r69_closer.fund")
    bad = 0
    for r in ok:
        st = np.array([g.choice([0.0, 300.0, 800.0, -400.0]), 800.0 if g.random() < 0.3 else 0.0, g.choice([0.0, 350.0]), 0.0, 0.0])
        s2 = st.copy()
        a, b = C.evaluation(X0, st, r, cost), evaluation(X, s2, r, NOW_E, cost[r], SLIP)
        bad += a != b or abs(st - s2).max() > 1e-6
    L.append(f"its evaluation, {len(ok)} days: {bad} differ from r69_closer.evaluation")
    W = np.array(Q.RULES["whole"], np.int64)
    bad, c0 = 0, C.cost_of(D, 0.0)
    for h, ix in C.halves(D, {**HALVES, **OLD}).items():
        for rec in R.blocks(ix, 200, DAYS, 69):
            bad += abs(Q.business(X0, rec, 0, 0, W, F, c0, 7.0, 19) - business(X, rec, NOW_E, plan(), c0, 7.0, 19, SLIP)).max() > 1e-6
            bad += abs(Q.business(X0, rec, 1, 1, W, F, c0, 7.0, 19) - Q.business(X, rec, 1, 1, W, F, c0, 7.0, 19)).max() > 1e-6
            bad += abs(Q.business(X0, rec, 1, 1, W, F, c0, 7.0, 19) - business(X, rec, NOW_E, plan(), c0, 7.0, 19, SLIP, 1)).max() > 1e-6
    L.append(f"800 whole years of this book and 800 of ONR Morning v1 (twice): {bad} differ from r70_morning.business")
    open(out, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def cancel(gd, out, q, B):
    """information: when the 7:30 order is cancelled, one of the four periods, or a judged half with a quarter of the edge gone"""
    D, X, _ = load(gd)
    parts = {**OLD, **HALVES}
    h, cut = (list(parts)[q], 0.0) if q < 4 else (list(HALVES)[q - 4], 0.25)
    H, cost = R.blocks(C.halves(D, parts)[h], B, DAYS, 69), C.cost_of(D, cut)
    z0 = run(X, H, cost, PLANS["MORNING-ALONE"])
    L = [f"{h}, {'the full edge' if not cut else 'a quarter of the edge gone'}, {B:,} histories: TRAIL-AND-TARGET, its 7:30 order ...", HEAD.replace("against MORNING", "against MORNING-ALONE"), f"  {'MORNING-ALONE':42s}" + line(z0, z0)]
    for nm, u in LOOKS.items():
        L.append(f"  {nm:42s}" + line(run(X, H, cost, (FREE_E, dict(TWO, until3=u), 0)), z0))
    L.append(f"  {'(Morning v1, somebody there until 8:15)':42s}" + line(run(X, H, cost, (NOW_E, {}, 4)), z0))
    L.append(f"  {'both sides, never cancelled':42s}" + line(run(X, H, cost, (FREE_E, dict(TWO, t730=2, until3=999), 0)), z0))
    L.append(f"  {'no 7:30 order':42s}" + line(run(X, H, cost, (FREE_E, dict(TWO, t730=0), 0)), z0))
    open(out, "w").write("\n".join(L) + "\n\n")
    print("\n".join(L))


def low(gd, out, q, B):
    """information: what an almost empty account does when 0.25 of the range doesn't fit at 6:35 (a plain trailing stop has one distance only); the 7:30 order cancelled at 8:15"""
    D, X, _ = load(gd)
    parts = {**OLD, **HALVES}
    h, cut = (list(parts)[q], 0.0) if q < 4 else (list(HALVES)[q - 4], 0.25)
    H, cost = R.blocks(C.halves(D, parts)[h], B, DAYS, 69), C.cost_of(D, cut)
    z0 = run(X, H, cost, PLANS["MORNING-ALONE"])
    L = [f"{h}, {'the full edge' if not cut else 'a quarter of the edge gone'}, {B:,} histories: TRAIL-AND-TARGET cancelled at 8:15, a 6:35 stop that has to go closer ...", HEAD.replace("against MORNING", "against MORNING-ALONE")]
    for tick in (0, 1):
        for nm, o in (("keeps the trail of 0.25 (as tested)", 0), ("trails at its own distance", 1), ("stays where it is (BUSY DAY in v3.0)", 2), ("is no trade", 3)):
            L.append(f"  {nm + (', worst case' if tick else ''):49s}" + line(run(X, H, cost, (FREE_E, dict(BUSY, one=o), 0), tick), z0))
    open(out, "w").write("\n".join(L) + "\n\n")
    print("\n".join(L))


def days(gd, out):
    """a funded account that starts every day fresh, by year, every plan; and when its trades end"""
    D, X, _ = load(gd)
    cost, path = C.cost_of(D, 0.0), np.zeros(1500)
    ok = [r for r in np.flatnonzero(~np.isnan(D.adr) & (D.day >= G.dn("2011-01-03"))) if not X[1][r] and X[5][r, 3] > X[5][r, 2]]
    year = np.array([int(str(np.datetime64(int(D.day[r]), "D"))[:4]) for r in ok])
    names = ("TRAIL-AND-TARGET", "BOOK-PLATFORM", "ONE-NUMBER", "MORNING-ALONE", "MORNING", "BOOK")
    V = {}
    for w in names:
        for tick in (0, 1):
            v = np.zeros(len(ok))
            for i, r in enumerate(ok):
                am = PLANS[w][2]
                if am:
                    v[i] = am_day(X, r, 600.0, 500.0, 1.0, cost[r], path, SLIP, 425 if am == 2 else 385, 999 if am == 2 else -1, int(am == 2), tick)[0]
                else:
                    v[i] = funded_day(X, r, plan(**PLANS[w][1], tick=tick), 600.0, 19.0, cost[r], path, SLIP)[0]
            V[w, tick] = v
    L = [f"one funded Lucid 25K that starts every day fresh, {len(ok)} days from Jan 2011 to Nov 20 2026, prices at today's level, after costs; the money of each year", "  " + f"{'year':6s}" + "".join(f"{w:>18s}" for w in names) + "   and TRAIL-AND-TARGET, MORNING in the worst case"]
    for y in sorted(set(year)):
        q = year == y
        L.append("  " + f"{y:<6d}" + "".join(f"{V[w, 0][q].sum():18,.0f}" for w in names) + f"{V['TRAIL-AND-TARGET', 1][q].sum():18,.0f}{V['MORNING', 1][q].sum():12,.0f}")
    L.append("  " + f"{'all':6s}" + "".join(f"{V[w, 0].sum():18,.0f}" for w in names) + f"{V['TRAIL-AND-TARGET', 1].sum():18,.0f}{V['MORNING', 1].sum():12,.0f}")
    L.append("  " + f"{'up':6s}" + "".join(f"{sum(V[w, 0][year == y].sum() > 0 for y in set(year)):15d} of {len(set(year))}" for w in names))
    a, n = V["TRAIL-AND-TARGET", 0], np.array([funded_day(X, r, plan(**TWO), 600.0, 19.0, cost[r], path, SLIP)[2] for r in ok])
    L.append(f"  TRAIL-AND-TARGET: {n.mean():.2f} trades a day ({100 * (n == 0).mean():.0f}% of the days none, {100 * (n == 1).mean():.0f}% one, {100 * (n == 2).mean():.0f}% two); {100 * (a > 15).mean():.0f}% of the days won, {100 * (abs(a) <= 15).mean():.0f}% about even, {100 * (a < -15).mean():.0f}% lost; "
             f"worst day {a.min():,.0f}, best {a.max():,.0f}; $100 or more on {100 * (a >= 100).mean():.0f}%, $300 or more lost on {100 * (a <= -300).mean():.0f}%")
    run_, top, drop = 0.0, 0.0, 0.0
    for x in a:
        run_ += x
        top = max(top, run_)
        drop = max(drop, top - run_)
    L.append(f"  its deepest drop {drop:,.0f}")
    open(out, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    gd_, out_, part_ = sys.argv[1:4]
    if part_ in ("same", "days"):
        {"same": same, "days": days}[part_](gd_, out_)
    elif part_.startswith("low"):
        low(gd_, out_, int(part_[-1]), int(sys.argv[4]) if len(sys.argv) > 4 else 2000)
    elif part_.startswith("cancel"):
        cancel(gd_, out_, int(part_[-1]), int(sys.argv[4]) if len(sys.argv) > 4 else 2000)
    else:
        cell(gd_, out_, part_, int(sys.argv[4]) if len(sys.argv) > 4 else 2000)
