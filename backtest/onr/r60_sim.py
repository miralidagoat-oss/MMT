#!/usr/bin/env python3
"""Round 60's plan simulator: the whole business (evaluations, funded accounts, payouts, fees, tax, steps, restarts)
written a second time, from the bars, in compiled code. It is the independent check of startbig.py / plan_orb.py /
friend_ladder8.py / account.py (r60_check.py compares every start and every column), and it is about 1,000 times
faster, so round 60 can try account types, plans and synthetic futures.

Only the signals (the S&P score, the average range, the session windows) come from engine.Sessions; every fill, stop,
target, size, payout and purchase is computed here.

A run is given three arrays, one entry per session: rec (which historical session's prices to trade), cal (the calendar
day number, for 30-day bills, 90-day limits and months) and mon (a calendar-month id, for monthly purchase limits).
On history rec = 0, 1, 2 ...; a bootstrap passes a resampled rec with a fresh calendar.
"""
import math
import os
import sys

import numpy as np
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
from holidays import half_day  # noqa: E402

PV, TK = 2.0, 0.25
# ---- account-type table columns
(E_TARGET, E_MLL, E_MAXN, E_CONS, E_PASS, E_LOCK, E_DLL, E_DAYS, E_BOOK, E_RISK, FLAT, MONTHLY, PERMONTH, KEEP,
 F_MLL, F_MAXN, F_QDAY, F_CAP, F_MIN, F_LOCK, F_LOCKPAY, F_MAXPAY, F_BUDGET, F_ABANDON, F_REF, F_SPLIT, F_LIFE,
 F_MODE, F_BUF, F_ORB, F_NEEDPROFIT, E_ROUNDS, F_LEGS, E_NEWS, E_GOLD, E_GN, F_GOLD, F_GN, FAM) = range(39)
NCOL = 39
# round 61, gold's night range breakout: E_GOLD 0 none, 1 gold alone, 2 gold when the overnight trade has no signal; F_GOLD 0 none,
# 1 gold alone, 2 with the book in time order; E_GN / F_GN: micro gold contracts per $1,000 of maximum loss; FAM: the account
# type a trading style belongs to (its monthly limit and the plan's "five open" conditions count every style of the type)


def lucid(size, price, target, mll, evalmax, fundmax, qday, cap, keep, cons=0.4):
    m = mll / 1000.0
    r = np.zeros(NCOL)
    r[[E_TARGET, E_MLL, E_MAXN, E_CONS, E_PASS, E_LOCK, E_DLL, E_DAYS, E_BOOK, E_RISK]] = \
        [target, mll, evalmax, cons, cons, 100.0, 1e18, 1e9, 0, 1.0]
    r[[FLAT, MONTHLY, PERMONTH, KEEP]] = [price, 0.0, 1e9, keep]
    r[[F_MLL, F_MAXN, F_QDAY, F_CAP, F_MIN, F_LOCK, F_LOCKPAY, F_MAXPAY]] = [mll, fundmax, qday, cap, 500.0, 100.0, 100.0, 4]
    r[[F_BUDGET, F_ABANDON, F_REF, F_SPLIT, F_LIFE, F_MODE, F_BUF, F_ORB, F_NEEDPROFIT, E_ROUNDS, F_LEGS, E_NEWS]] = \
        [600.0 * m, 200.0 * m, 350.0 * m, 0.9, 1e18, 0, 0.0, 0, 1000.0, 1, 7, 1]
    return r


def topstep(price, monthly, target, mll, evalmax, fundmax, cap, keep, dll=None, static=False, permonth=1e9, days=1e9,
            qday=150.0, orb=0):
    m = mll / 1000.0
    lock = -mll if static else 0.0
    r = np.zeros(NCOL)
    r[[E_TARGET, E_MLL, E_MAXN, E_CONS, E_PASS, E_LOCK, E_DLL, E_DAYS, E_BOOK, E_RISK]] = \
        [target, mll, evalmax, 0.5, 0.55, lock, 1e18 if dll is None else dll, days, 0, 1.0]
    r[[FLAT, MONTHLY, PERMONTH, KEEP]] = [price, monthly, permonth, keep]
    r[[F_MLL, F_MAXN, F_QDAY, F_CAP, F_MIN, F_LOCK, F_LOCKPAY, F_MAXPAY]] = [mll, fundmax, qday, cap, 500.0, lock, 0.0, 1e9]
    r[[F_BUDGET, F_ABANDON, F_REF, F_SPLIT, F_LIFE, F_MODE, F_BUF, F_ORB, F_NEEDPROFIT, E_ROUNDS, F_LEGS, E_NEWS]] = \
        [600.0 * m if dll is None else min(600.0 * m, dll), 200.0 * m, 350.0 * m, 0.9, 1e18, 0, 0.0, orb, 1000.0, 1, 7, 1]
    return r


def tradeify(price, target, mll, evalmax, fundmax, qday, cap, keep):
    r = lucid(0, price, target, mll, evalmax, fundmax, qday, cap, keep)
    r[F_MIN], r[F_NEEDPROFIT], r[F_MAXPAY] = 250.0, 500.0, 1e9
    return r


# the plan's types, exactly as friend_ladder8.CFG has them (the main edition: Lucid 50K on the 40% rule)
TYPES = {
    "L25f": lucid(25, 50.30, 1250.0, 1000.0, 20, 10, 100.0, 1000.0, 0.0),
    "L50f": lucid(50, 88.20, 3000.0, 2000.0, 40, 20, 150.0, 2000.0, 3000.0),
    "L150f": lucid(150, 226.10, 9000.0, 4500.0, 100, 40, 250.0, 3000.0, 5400.0),
    "T25": topstep(75.0, 0.0, 2000.0, 1000.0, 20, 6, 4000.0, 0.0, dll=500.0, static=True, permonth=5, days=90),
    "T50n": topstep(0.0, 95.0, 3000.0, 2000.0, 50, 6, 2000.0, 3000.0, orb=1),
    "T150n": topstep(0.0, 229.0, 9000.0, 4500.0, 150, 10, 5000.0, 5400.0, orb=1),
    "F25": tradeify(109.0, 1500.0, 1000.0, 10, 10, 100.0, 1250.0, 0.0),
    "F50": tradeify(165.0, 3000.0, 2000.0, 40, 40, 150.0, 2500.0, 3000.0),
    "F150": tradeify(369.0, 9000.0, 4500.0, 120, 120, 250.0, 4500.0, 5400.0),
}


# Topstep's newer accounts (help.topstep.com, Topstep Labs / Challenges / Daily Loss Limit articles, read Dec 22 2026)
NEW = {
    # the $250K Freedom Combine: $499 once, 90 days, 5 a month; end-of-day trailing $10,000, daily limit $5,000; payouts of
    # half the balance up to $25,000 after five days of $1,000+
    "T250f": topstep(499.0, 0.0, 15000.0, 10000.0, 250, 10, 25000.0, 5400.0, dll=5000.0, permonth=5, days=90, qday=1000.0),
    # the 150K / 50K Combine with the daily loss limit bought at checkout: $30 / $10 a month less, payout caps doubled
    "T150d": topstep(0.0, 199.0, 9000.0, 4500.0, 150, 10, 10000.0, 5400.0, dll=3000.0, permonth=20, orb=1),
    "T50d": topstep(0.0, 85.0, 3000.0, 2000.0, 50, 6, 4000.0, 3000.0, dll=1000.0, permonth=20, orb=1),
    # static drawdown: the floor never trails (it sits at $0 after the first payout), 90 days, 5 a month of each size
    "T50s": topstep(149.0, 0.0, 4000.0, 2000.0, 40, 6, 8000.0, 3000.0, dll=1000.0, static=True, permonth=5, days=90),
    "T100s": topstep(199.0, 0.0, 8000.0, 4000.0, 100, 10, 10000.0, 5400.0, dll=2000.0, static=True, permonth=5, days=90),
    "T150s": topstep(279.0, 0.0, 12000.0, 6000.0, 150, 10, 12000.0, 5400.0, dll=3000.0, static=True, permonth=5, days=90),
}


def best(price, target, mll, maxn, keep=0.0):
    """Topstep's "Best" Combine: no daily limit, no consistency rule, the floor never moves, not even after payouts; a payout
    whenever the profit is $125 or more; 80% to the trader; the account closes after $50,000 of payouts."""
    r = topstep(price, 0.0, target, mll, maxn, maxn // 3, 1e9, keep, static=True, permonth=10, days=90)
    r[E_CONS], r[E_PASS] = 1.0, 1e18
    r[F_LOCKPAY], r[F_SPLIT], r[F_LIFE], r[F_MODE], r[F_MIN] = -mll, 0.8, 50000.0, 1, 125.0
    return r


def challenge(price, amount, mll, maxn, keep=0.0):
    """A Topstep Challenge: the target twice (two accounts, 90 days each) from a static loss limit, then a fixed payout, all of
    it yours. F_MODE 9: the second round trades like the first."""
    r = topstep(price, 0.0, amount, mll, maxn, maxn // 3, amount, keep, static=True, permonth=20, days=90)
    r[E_CONS], r[E_PASS] = 1.0, 1e18
    r[F_SPLIT], r[F_MODE] = 1.0, 9
    return r


NEW.update({"B5": best(79.0, 600.0, 300.0, 20), "B10": best(159.0, 1200.0, 600.0, 30), "B20": best(267.0, 2000.0, 1000.0, 40),
            "B25": best(399.0, 3000.0, 1500.0, 40), "B50": best(799.0, 6000.0, 3000.0, 50),
            "C05": challenge(49.0, 500.0, 200.0, 10), "C15": challenge(99.0, 1500.0, 500.0, 20),
            "C30": challenge(199.0, 3000.0, 1000.0, 50), "C60": challenge(399.0, 6000.0, 2000.0, 100),
            "C90": challenge(599.0, 9000.0, 3000.0, 150)})


# ------------------------------------------------------------------------------------------------ prices and signals
@njit(cache=True)
def _walk(o, h, l, c, a, b, side, E0, sd, td, slip):
    """A bracket walked bar by bar over bars a..b-1: a stop fills at the stop, or at the open if the bar opened beyond it;
    a target needs a trade one tick through it; the stop wins a shared bar; otherwise out at the last close."""
    if b <= a:
        return E0, 3, -1
    stop, tgt = E0 - side * sd, E0 + side * td
    for j in range(a, b):
        if (side == 1 and l[j] <= stop) or (side == -1 and h[j] >= stop):
            px = stop
            if (side == 1 and o[j] <= stop) or (side == -1 and o[j] >= stop):
                px = o[j]
            return px - side * slip, 1, j
        if (side == 1 and h[j] >= tgt + TK) or (side == -1 and l[j] <= tgt - TK):
            return tgt, 2, j
    return c[b - 1] - side * slip, 0, b - 1


@njit(cache=True)
def _pyr(o, h, l, c, a, b, side, E0, A, slip, comm):
    """The funded drive: stop 0.35 ADR; a second contract at +0.15 ADR (the stop then sits at the first entry's price at
    least); a trailing stop 0.25 ADR behind the best price; out at the close."""
    stp, best, e2 = E0 - side * 0.35 * A, E0, np.nan
    for j in range(a, b):
        if (side == 1 and l[j] <= stp) or (side == -1 and h[j] >= stp):
            px = stp
            if (side == 1 and o[j] <= stp) or (side == -1 and o[j] >= stp):
                px = o[j]
            px -= side * slip
            tot = (px - E0) * side * PV - comm
            return tot + ((px - e2) * side * PV - comm if not np.isnan(e2) else 0.0)
        best = max(best, h[j]) if side == 1 else min(best, l[j])
        if np.isnan(e2) and (best - E0) * side >= 0.15 * A:
            lvl = E0 + side * 0.15 * A
            e2 = (o[j] if (o[j] - lvl) * side > 0 else lvl) + side * slip
            stp = max(stp, E0) if side == 1 else min(stp, E0)
        t = best - side * 0.25 * A
        stp = max(stp, t) if side == 1 else min(stp, t)
    px = c[b - 1] - side * slip
    tot = (px - E0) * side * PV - comm
    return tot + ((px - e2) * side * PV - comm if not np.isnan(e2) else 0.0)


@njit(cache=True)
def _ib(o, h, l, c, a, e, b, hi, lo, only, A, slip, comm):
    """The first hour's breakout: stop orders a tick outside the range, live on bars a..e, stop 0.25 ADR, target 0.5 ADR,
    out at the close (bar b). Returns (traded, $)."""
    buy, sell = hi + TK, lo - TK
    for j in range(a, e + 1):
        up, dn = h[j] >= buy and only >= 0, l[j] <= sell and only <= 0
        if up and dn:
            return 0, 0.0
        if up or dn:
            s = 1 if up else -1
            E0 = (max(buy, o[j]) if up else min(sell, o[j])) + s * slip
            if (s == 1 and E0 - l[j] >= 0.25 * A) or (s == -1 and h[j] - E0 >= 0.25 * A):
                return 1, -0.25 * A * PV - comm - slip * PV
            px, _, _ = _walk(o, h, l, c, j + 1, b + 1, s, E0, 0.25 * A, 0.5 * A, slip)
            return 1, (px - E0) * s * PV - comm
    return 0, 0.0


GPV, GTK = 10.0, 0.10


def gold_none(K):
    z = np.zeros(K)
    return (np.zeros(K, np.int64), z, z, z, np.zeros((K, 2), np.int64), np.zeros(1), np.zeros(1), np.zeros(1), np.zeros(1), z, z, 0.0)


def gold_data(npz, days, now=None, ticks=2.0, comm=1.60, cut=0.0, m0=65, m1=245, me=900, mx=1015, k=0.01, by=1):
    """Round 61's gold leg for the sessions `days` (day numbers), from 1-minute sessions (18:00 = minute 0, New York).

    High and low of 01:05-04:05 London (m0, m1); a buy stop and a sell stop at them until 15:00 London (me), one trade a day; stop
    k of the level; out at the open of 16:55 London (mx). now: prices are scaled so that every session trades at this level.
    ticks: slippage a side; cut: this share of the average result a contract (percent of price) is taken off by a worse entry price.
    Returns side, raw entry, stop distance, worst price of the entry minute, window, o, c, running low, running high, one
    contract's result with the full stop, cost a contract, slippage."""
    z = np.load(npz)
    gd, O, H, L, C, end = (z[x] for x in ("days", "O", "H", "L", "C", "end"))
    at = {int(d): i for i, d in enumerate(gd)}
    K = len(days)
    side, E, dist, worst = np.zeros(K, np.int64), np.zeros(K), np.zeros(K), np.zeros(K)
    w = np.zeros((K, 2), np.int64)
    oo, hh, ll, cc = [], [], [], []
    n = 0
    lvl = np.ones(K)
    for q, d in enumerate(days):
        i = at.get(int(d))
        if i is None:
            continue
        sh = 0 if _uk_gap(int(d)) == 5 else 60               # New York minutes of the London times
        a, b, c, e = (x - 65 + 125 + sh for x in (m0, m1, me, mx))
        last = int(end[i])
        if last <= b:
            continue
        o, h, l, cl = O[i], H[i], L[i], C[i]
        hi, lo = h[a:b].max(), l[a:b].min()
        t = min(c, last)
        up, dn = np.flatnonzero(h[b:t] >= hi), np.flatnonzero(l[b:t] <= lo)
        ju, jd = (b + up[0] if len(up) else 9999), (b + dn[0] if len(dn) else 9999)
        if min(ju, jd) == 9999:
            continue
        j = min(ju, jd)
        s = 1 if ju < jd else -1
        if ju == jd:
            s = -1 if abs(o[j] - lo) < abs(hi - o[j]) else 1
        px = max(hi, o[j]) if s > 0 else min(lo, o[j])
        f = 1.0 if now is None else now / px
        stop = (hi if s > 0 else lo) * (1 - s * k)
        side[q], E[q], dist[q], worst[q], lvl[q] = s, px * f, abs(px - stop) * f, (l[j] if s > 0 else h[j]) * f, f
        x = np.arange(j + 1, min(e, last))
        out = o[e] if last > e else cl[last - 1]              # the last "bar" is the exit price itself
        for lst, v, last_px in ((oo, o, out), (hh, h, out), (ll, l, out), (cc, cl, out)):
            lst.append(np.r_[v[x], last_px] * f)
        w[q] = n, n + len(x) + 1
        n += len(x) + 1
    o, h, l, c = (np.concatenate(v) if v else np.zeros(1) for v in (oo, hh, ll, cc))
    cmin, cmax = np.empty(len(o)), np.empty(len(o))
    for q in range(K):
        a, b = w[q]
        if b > a:
            cmin[a:b], cmax[a:b] = np.minimum.accumulate(l[a:b]), np.maximum.accumulate(h[a:b])
    slip = ticks * GTK
    leg = np.zeros(K)
    for q in np.flatnonzero(side):
        leg[q] = _gold_trade(side[q], E[q], dist[q], 1e18, worst[q], w[q, 0], w[q, 1], o, c, cmin, cmax, slip)
    cost = np.full(K, comm)
    if cut:                                                  # the same stop level and exits, bought dearer / sold cheaper
        on = np.flatnonzero(side)
        h = cut * np.mean([(leg[q] - comm) / (E[q] * GPV) for q in on]) * E
        E, dist, leg = E + side * h, dist + h, leg - h * GPV
    return side, E, dist, worst, w, o, c, cmin, cmax, cost, leg - cost * (side != 0), slip


def _uk_gap(day):
    import datetime as dt
    from zoneinfo import ZoneInfo
    t = dt.datetime.combine(dt.date(1970, 1, 1) + dt.timedelta(days=day), dt.time(1), tzinfo=ZoneInfo("America/New_York"))
    return round((t.astimezone(ZoneInfo("Europe/London")).replace(tzinfo=None) - t.replace(tzinfo=None)).total_seconds() / 3600)


class Data:
    """Every session's signals, windows and one-contract leg results."""

    def __init__(self, folder, slip, comm=1.0, S=None, scale=None, cut=0.0, per=0.0):
        """scale: per session, what its prices are multiplied by (history replayed at another index level).
        cut x per x the average range is taken off every contract entered (per = the book's average result a contract in ranges):
        cut 0.3 leaves 70% of the edge, 1 leaves none. In a funded account it is a cost; in an evaluation it is a worse entry
        price, so that a target still pays what it was set to pay (as a fee, above the $15 the target leaves for costs, it would
        keep an evaluation from ever reaching its goal)."""
        if S is None:
            S = E.Sessions(E.load_npz(os.path.join(folder, "NQFUT.npz")), E.load_npz(os.path.join(folder, "SPXUSD.npz")), tf=5)
        self.S, self.slip, self.comm = S, slip, comm
        self.gold = None                         # gold_data(...) for round 61
        self.rule = None                         # another Nasdaq rule's trades (r61_rules.py), for funded accounts with F_GOLD 3
        K = len(S.days)
        self.K = K
        self.day = np.array(S.days, np.int64)
        self.mon = np.array([int(str(np.datetime64(int(d), "D"))[:7].replace("-", "")) for d in S.days], np.int64)
        z = np.ones(K) if scale is None else np.asarray(scale, float)
        self.scale = z
        self.adr = np.array([S.S[d]["adr"] for d in S.days], float) * z
        self.haircut = np.where(np.isnan(self.adr), 0.0, cut * per * self.adr)      # in points
        self.cost = comm + self.haircut * PV
        self.half = np.array([bool(half_day(np.datetime64(int(d), "D").astype(object))) for d in S.days])
        self.news = np.array([E.news_night(d) for d in S.days])
        self.on = np.array([S.on_side(d) for d in S.days], np.int64)
        self.od = np.array([S.od_side(d) for d in S.days], np.int64)
        W = {q: [] for q in "ohlc"}
        self.w = np.zeros((K, 6), np.int64)      # overnight a, b; drive a, b
        self.e = np.full((K, 2), np.nan)         # raw entry prices: overnight, drive
        self.leg = np.zeros((K, 4))              # $ of one contract: overnight, drive pyramid, IB, the 5-minute ORB
        self.has = np.zeros((K, 4), bool)
        n = 0
        for k, d in enumerate(S.days):
            r = S.S[d]
            A, zk, cost = self.adr[k], z[k], self.cost[k]
            win = {}
            for q, key in ((0, "on"), (1, "od")):
                if key in r:
                    win[q] = tuple(getattr(r[key]["w"], v) * zk for v in "ohlc")
                    for v, x in zip("ohlc", win[q]):
                        W[v].append(x)
                    m = len(win[q][0])
                    self.w[k, 2 * q], self.w[k, 2 * q + 1] = n, n + m
                    n += m
                    self.e[k, q] = r[key]["E"] * zk
            if np.isnan(A):
                continue
            s = self.on[k]
            if s != 0:
                E0 = self.e[k, 0] + s * slip
                px, _, _ = _walk(*win[0], 0, len(win[0][0]), s, E0, 0.5 * A, 1e18, slip)
                self.leg[k, 0], self.has[k, 0] = (px - E0) * s * PV - cost, True
            s = self.od[k]
            if s != 0:
                E0 = self.e[k, 1] + s * slip
                self.leg[k, 1] = _pyr(*win[1], 0, len(win[1][0]), s, E0, A, slip, cost)
                self.has[k, 1] = True
                px, _, _ = _walk(*win[1], 0, len(win[1][0]), s, E0, 0.10 * A, 1.0 * A, slip)
                self.leg[k, 3], self.has[k, 3] = (px - E0) * s * PV - cost, True
            if "ib" in r:
                ib = r["ib"]
                a, b = ib["arm"] + 1, ib["eod"] + 1
                o, h, l, c = (x[a:b] * zk for x in r["rng"][:4])
                t, v = _ib(o, h, l, c, 0, min(ib["end"] - a, b - a - 1), b - a - 1, ib["H"] * zk, ib["L"] * zk, int(self.od[k]), A, slip, cost)
                self.leg[k, 2], self.has[k, 2] = v, bool(t)
        self.o, self.h, self.l, self.c = (np.concatenate(W[v]) for v in "ohlc")
        # the running low and high of every window, for a fast search of the first touch
        self.cmin, self.cmax = np.empty(n), np.empty(n)
        for k in range(K):
            for q in (0, 1):
                a, b = self.w[k, 2 * q], self.w[k, 2 * q + 1]
                if b > a:
                    self.cmin[a:b] = np.minimum.accumulate(self.l[a:b])
                    self.cmax[a:b] = np.maximum.accumulate(self.h[a:b])

    def tup(self):
        e = self.e + np.c_[self.on, self.od] * self.haircut[:, None]
        return (self.adr, self.half, self.news, self.on, self.od, self.w, e, self.leg, self.has, self.o, self.c,
                self.cmin, self.cmax, np.full(self.K, self.comm), self.gold if self.gold is not None else gold_none(self.K),
                self.rule if self.rule is not None else np.zeros((self.K, 6, 4)))


@njit(cache=True)
def _first_le(x, a, b, v):
    """first index in [a, b) with x <= v (x never rises), else b"""
    lo, hi = a, b
    while lo < hi:
        m = (lo + hi) // 2
        if x[m] <= v:
            hi = m
        else:
            lo = m + 1
    return lo


@njit(cache=True)
def _first_ge(x, a, b, v):
    """first index in [a, b) with x >= v (x never falls), else b"""
    lo, hi = a, b
    while lo < hi:
        m = (lo + hi) // 2
        if x[m] >= v:
            hi = m
        else:
            lo = m + 1
    return lo


@njit(cache=True)
def _gold_trade(s, E, sd, td, worst, a, b, o, c, cmin, cmax, slip):
    """$ of one micro gold contract before commission: in at E with slippage, stop sd and target td from there (a target needs a
    tick more), the rest at the last price of the window. In the entry minute only the stop counts."""
    E0 = E + s * slip
    if (E0 - worst) * s >= sd:
        return (-sd - slip) * GPV
    if s == 1:
        js, jt = _first_le(cmin, a, b, E0 - sd), _first_ge(cmax, a, b, E0 + td + GTK)
    else:
        js, jt = _first_ge(cmax, a, b, E0 + sd), _first_le(cmin, a, b, E0 - td - GTK)
    if js < b and js <= jt:
        px = E0 - s * sd
        if (s == 1 and o[js] <= px) or (s == -1 and o[js] >= px):
            px = o[js]
        return ((px - s * slip) - E0) * s * GPV
    if jt < b:
        return td * GPV
    return ((c[b - 1] - s * slip) - E0) * s * GPV


@njit(cache=True)
def _gold_alone(gold, r, n, risk, tp):
    """n contracts, the stop at the nearer of the rule's own and `risk` dollars, the target at tp dollars (1e18: none)"""
    gs, ge, gd, gx, gw, go, gc, glo, ghi, gcost, gleg, gslip = gold
    if gs[r] == 0:
        return 0, 0.0
    sd = min(gd[r], (risk - n * gcost[r]) / (n * GPV) - gslip)
    if sd <= 0:
        return 0, 0.0
    x = _gold_trade(gs[r], ge[r], sd, tp / (n * GPV) if tp < 1e17 else 1e18, gx[r], gw[r, 0], gw[r, 1], go, gc, glo, ghi, gslip)
    return 1, n * (x - gcost[r])


@njit(cache=True)
def bracket(o, c, cmin, cmax, a, b, side, E0, sd, td, slip):
    """_walk by search; r60_check.py proves the two equal on every window"""
    if b <= a:
        return E0
    if side == 1:
        js, jt = _first_le(cmin, a, b, E0 - sd), _first_ge(cmax, a, b, E0 + td + TK)
    else:
        js, jt = _first_ge(cmax, a, b, E0 + sd), _first_le(cmin, a, b, E0 - td - TK)
    if js < b and js <= jt:
        px = E0 - side * sd
        if (side == 1 and o[js] <= px) or (side == -1 and o[js] >= px):
            px = o[js]
        return px - side * slip
    if jt < b:
        return E0 + side * td
    return c[b - 1] - side * slip


# ------------------------------------------------------------------------------------------------ one account, one session
@njit(cache=True)
def eval_bracket(T, adr, cushion, best, pnl, comm):
    m = T[E_MLL] / 1000.0
    sl = min(min(600.0 * m * T[E_RISK], cushion - 5.0 * m), T[E_DLL])
    need = max(T[E_TARGET], best / T[E_CONS])
    tp = max(20.0 * m, min(T[E_TARGET] * T[E_CONS] * T[E_RISK], max(need - pnl, 0.0) + 15.0 * m))
    n = max(1.0, min(T[E_MAXN], math.floor((sl + tp) / (adr * PV) + 0.5)))
    sl -= n * comm
    return n, sl / (n * PV), tp / (n * PV)


@njit(cache=True)
def book_day(D, r, n, room, legs, ng=0.0):
    """The funded book on session r at n contracts a leg inside the day's budget, in the order overnight, drive, ORB, IB.
    legs: 1 overnight + 2 drive + 4 IB + 8 ORB; ng: micro gold contracts, taken after the overnight trade if the full stop fits.
    Returns (traded, $)."""
    adr, half, news, on, od, w, e, leg, has, o, c, cmin, cmax, cost, gold, rule = D
    used, day, tr = 0.0, 0.0, 0
    A = adr[r] * PV * n
    if legs & 1 and has[r, 0] and used + 0.5 * A <= room:
        day += n * leg[r, 0]
        used += 0.5 * A
        tr = 1
    if ng > 0 and gold[0][r] != 0 and used + ng * gold[2][r] * GPV <= room:
        day += ng * gold[10][r]
        used += ng * gold[2][r] * GPV
        tr = 1
    if not half[r]:
        if legs & 2 and has[r, 1] and used + 0.35 * A <= room:
            day += n * leg[r, 1]
            used += 0.35 * A
            tr = 1
        if legs & 8 and has[r, 3] and used + 0.10 * A <= room:
            day += n * leg[r, 3]
            used += 0.10 * A
            tr = 1
        if legs & 4 and has[r, 2] and used + 0.25 * A <= room:
            day += n * leg[r, 2]
            tr = 1
    return tr, day


@njit(cache=True)
def rule_day(D, r, n, room, legs):
    """The funded book plus another rule's trades (D[15]: entry minute after 18:00, stop in $, result in $ of one contract, used),
    n contracts each, in time order inside the day's budget; the first-hour breakout's resting orders hold their risk from 10:30."""
    adr, half, news, on, od, w, e, leg, has, o, c, cmin, cmax, cost, gold, rule = D
    used, day, tr, q = 0.0, 0.0, 0, 0
    A = adr[r] * PV * n
    for part in range(5):                           # overnight, drive, ORB, IB; the rule's trades between them by their time
        lim = (0, 935, 935, 990, 9999)[part]
        while q < 6 and rule[r, q, 3] > 0 and (rule[r, q, 0] < lim or part == 4):
            if used + n * rule[r, q, 1] <= room:
                day += n * rule[r, q, 2]
                used += n * rule[r, q, 1]
                tr = 1
            q += 1
        if part == 0 and legs & 1 and has[r, 0] and used + 0.5 * A <= room:
            day += n * leg[r, 0]
            used += 0.5 * A
            tr = 1
        if half[r]:
            continue
        if part == 1 and legs & 2 and has[r, 1] and used + 0.35 * A <= room:
            day += n * leg[r, 1]
            used += 0.35 * A
            tr = 1
        if part == 2 and legs & 8 and has[r, 3] and used + 0.10 * A <= room:
            day += n * leg[r, 3]
            used += 0.10 * A
            tr = 1
        if part == 3 and legs & 4 and used + 0.25 * A <= room:
            if has[r, 2]:
                day += n * leg[r, 2]
                tr = 1
            used += 0.25 * A
    return tr, day


@njit(cache=True)
def eval_step(D, T, st, r, age, slip, comm):
    """st = [pnl, peak, best]; returns 0 open, 1 passed, -1 failed (or abandoned), and whether it traded."""
    adr, half, news, on, od, w, e, leg, has, o, c, cmin, cmax, cost, gold, rule = D
    if age >= T[E_DAYS]:
        return -1, 0
    m = T[E_MLL] / 1000.0
    fl = T[E_LOCK] if st[1] >= T[E_MLL] + T[E_LOCK] else st[1] - T[E_MLL]
    cushion = st[0] - fl
    book = T[E_BOOK] > 0
    if cushion < (200.0 if book else 50.0) * m:
        return -1, 0
    day, tr = 0.0, 0
    if not np.isnan(adr[r]) or T[E_GOLD] == 1:
        if book:
            n = max(1.0, min(math.floor(T[E_MAXN] / 3.0), math.floor(T[E_BOOK] * 350.0 * m / adr[r] + 0.5)))
            tr, day = book_day(D, r, n, min(min(600.0 * m, T[E_DLL]), cushion - 10.0 * m), int(T[F_LEGS]))
        else:
            q = -1
            if T[E_GOLD] != 1 and on[r] != 0 and not (T[E_NEWS] > 0 and news[r]):
                q, s = 0, on[r]
            elif T[E_GOLD] > 0 and gold[0][r] != 0:
                sl = min(min(600.0 * m, cushion - 5.0 * m), T[E_DLL])
                need = max(T[E_TARGET], st[2] / T[E_CONS])
                tp = max(20.0 * m, min(T[E_TARGET] * T[E_CONS], max(need - st[0], 0.0) + 15.0 * m))
                tr, day = _gold_alone(gold, r, min(T[E_MAXN], max(1.0, math.floor(T[E_GN] * m + 1e-9))), sl, tp)
            elif T[E_GOLD] != 1 and od[r] != 0 and not half[r]:
                q, s = 1, od[r]
            if q >= 0:
                n, sd, td = eval_bracket(T, adr[r], cushion, st[2], st[0], comm)
                E0 = e[r, q] + s * slip
                px = bracket(o, c, cmin, cmax, w[r, 2 * q], w[r, 2 * q + 1], s, E0, sd, td, slip)
                day = (px - E0) * s * n * PV - n * cost[r]
                tr = 1
    st[0] += day
    if tr:
        st[2] = max(st[2], day)
    if st[0] <= fl:
        return -1, tr
    st[1] = max(st[1], st[0])
    if st[0] >= max(T[E_TARGET], st[2] / T[E_PASS]):
        return 1, tr
    return 0, tr


@njit(cache=True)
def fund_step(D, T, st, r, orb):
    """st = [pnl, peak, npay, qdays, pnl after the last payout, paid so far]; returns (state, gross payout, traded):
    state 0 open, 1 finished (the last payout allowed), -1 lost or abandoned."""
    adr = D[0]
    m = T[F_MLL] / 1000.0
    if st[2] > 0:
        fl = T[F_LOCKPAY]
    else:
        fl = T[F_LOCK] if st[1] >= T[F_MLL] + T[F_LOCK] else st[1] - T[F_MLL]
    cushion = st[0] - fl
    if cushion < T[F_ABANDON]:
        return -1, 0.0, 0
    day, tr = 0.0, 0
    ng = max(1.0, math.floor(T[F_GN] * m + 1e-9)) if T[F_GOLD] > 0 else 0.0
    if T[F_GOLD] == 1:
        tr, day = _gold_alone(D[14], r, ng, min(T[F_BUDGET], cushion - 10.0 * m), 1e18)
    elif not np.isnan(adr[r]):
        n = max(1.0, min(T[F_MAXN], math.floor(T[F_REF] / adr[r] + 0.5)))
        legs = int(T[F_LEGS]) | (8 if orb else 0)
        if T[F_GOLD] == 3:
            tr, day = rule_day(D, r, n, min(T[F_BUDGET], cushion - 10.0 * m), legs)
        else:
            tr, day = book_day(D, r, n, min(T[F_BUDGET], cushion - 10.0 * m), legs, ng)
    st[0] += day
    if st[0] <= fl:
        return -1, 0.0, tr
    st[1] = max(st[1], st[0])
    if day >= T[F_QDAY]:
        st[3] += 1
    amt = 0.0
    if T[F_MODE] == 0:                              # five qualifying days, half the profit
        if st[3] >= 5 and st[0] >= T[F_NEEDPROFIT] and st[0] > st[4]:
            amt = min(T[F_CAP], max(T[F_MIN], 0.5 * st[0]))
    elif T[F_MODE] == 1:                            # a daily payout of what is above the buffer, up to the cap
        x = min(T[F_CAP], st[0] - T[F_BUF])
        if day > 0 and x >= T[F_MIN]:
            amt = x
    elif T[F_MODE] == 2:                            # five qualifying days or the daily way, whichever is ready
        x = min(1500.0, st[0] - T[F_BUF])
        if st[3] >= 5 and st[0] >= T[F_NEEDPROFIT] and st[0] > st[4]:
            amt = min(T[F_CAP], max(T[F_MIN], 0.5 * st[0]))
        if day > 0 and x >= T[F_MIN] and x > amt:
            amt = x
    if amt > 0.0:
        amt = min(amt, T[F_LIFE] - st[5])
        st[0] -= amt
        st[4] = st[0]
        st[2] += 1
        st[3] = 0
        st[5] += amt
        return (1 if st[2] >= T[F_MAXPAY] or st[5] >= T[F_LIFE] - 1e-9 else 0), amt, tr
    return 0, 0.0, tr


# ------------------------------------------------------------------------------------------------ the business
EVALN, READY, FUNDED = 1, 2, 3
MAXA = 64


@njit(cache=True)
def _open_n(state, firm, f, na):
    x = 0
    for i in range(na):
        if state[i] > 0 and firm[i] == f:
            x += 1
    return x


@njit(cache=True)
def _open_type(T, state, firm, typ, f, c, na):
    x = 0
    for i in range(na):
        if state[i] > 0 and firm[i] == f and T[typ[i], FAM] == T[c, FAM]:
            x += 1
    return x


@njit(cache=True)
def _need(T, state, firm, typ, f, c, na, lucid25, topstep25):
    pr = T[c, FLAT] + T[c, MONTHLY]
    for i in range(na):
        if state[i] == EVALN and firm[i] == f:
            pr += T[typ[i], MONTHLY]
    if T[c, KEEP] > 0:
        return pr + T[c, KEEP]
    if T[c, FAM] == T[lucid25, FAM]:
        return max(90.0, pr)
    if T[c, FAM] == T[topstep25, FAM]:
        return max(225.0, pr + 500.0)
    return max(150.0, pr)


@njit(cache=True)
def run_plan(D, T, rec, cal, mon, k0, k1, LV, STEPS, FP, PRM, slip, comm, months, out_spare, when):
    """The business from session k0 to k1.

    LV[f, level] = (account type of firm f at that level, a second trading style of the same type or -1: purchases then go to
    the style with fewer accounts open); level 0 is its starting type. Firms: 0 Lucid, 1 Topstep,
    2 a third firm (Tradeify), 3 Topstep's Challenges (their own five payout-round places).
    STEPS rows: (firm, from level, to level, firm g (or -1), g's level (-1: any), g's open accounts at its own type, cash, slot in
                 `when`, orb switch, firm h (or -1), h's lowest level): both firms' conditions must hold.
    FP[f] = (join day: -1 = when firm 0 has five accounts open, -2 = when firm 0 is past its first level, 1e9 = never; cash needed to join; funded at once; accounts open at
             once before / after the reserve step; lifetime gross payouts at which the firm calls the trader up to a live
             account (1e18: never); days until new funded accounts can start again there (1e6 or more: the firm is gone)).
    PRM: 0 tax, 1 pace (sessions between pocket purchases), 2 pocket until the business has this much after the first
         payout, 3 start cash, 4 start level (0 = the ladder), 5 funded Lucid 25Ks already open at the start, 6 days of the
         pace phase (273 = 9 months), 7 broke below this price, 8 pocket money at most (1e18: no limit), 9 pocket accounts
         open at most in the pocket phase, 10 not used, 11 the firm of the accounts open at the start (0; 1 when firm 0 is
         the other one) and 12 their account type + 1 (0: that firm's starting type) (both for round 62), 13 sessions
         between firm 0's purchases that the business pays (0: as PRM 1), 14 when PRM 8 stops the pocket: 1 = the business buys
         instead if there was a payout and it has the price (the repair of Dec 22 2026, round 63), 0 = nothing is bought.
    months: calendar-day offsets at which the running totals are stored. Returns (row, table, per-type counts)."""
    NF = LV.shape[0]
    tax, pace, latch_at, cash0 = PRM[0], int(PRM[1]), PRM[2], PRM[3]
    pace_biz = int(PRM[13]) if PRM[13] > 0 else pace
    lucid25, topstep25 = LV[0, 0, 0], LV[1, 0, 0]
    state = np.zeros(MAXA, np.int64)
    firm = np.zeros(MAXA, np.int64)
    typ = np.zeros(MAXA, np.int64)
    order = np.zeros(MAXA, np.int64)        # the order of buying (evaluations) or passing (ready), for first in, first out
    born = np.zeros(MAXA, np.int64)
    bills = np.zeros(MAXA, np.int64)
    orb = np.zeros(MAXA, np.int64)
    st = np.zeros((MAXA, 6))
    na = 0
    clock = 0
    level = np.zeros(NF, np.int64)
    onf = np.zeros(NF, np.bool_)            # its accounts are traded
    joined = np.zeros(NF, np.bool_)         # the plan buys there
    gone = np.zeros(NF, np.bool_)
    N = np.zeros(NF, np.int64)
    tot = np.zeros(NF, np.int64)
    life = np.zeros(NF)
    closed_until = np.zeros(NF, np.int64)
    NT = T.shape[0]
    bought_m = np.zeros((NT, 2), np.int64)              # (month id, count)
    cnt = np.zeros((NT, 5))                             # bought, $ spent, passed, payouts, $ paid (gross)
    big = PRM[4] > 0
    own, reserve, latch, orb_on = True, False, False, False
    spare, own_total, gross, ev_total, taxed = cash0, 0.0, 0.0, 0.0, 0.0
    last_lu = -10 ** 9
    first_pay = -1.0
    restarts = broke = called = 0
    maxopen = maxfund = 0
    low_cash = cash0
    tab = np.full((len(months), 5), np.nan)             # spare, own, gross, evaluations, taxed
    onf[0], N[0], tot[0] = True, int(FP[0, 2]), int(FP[0, 3])
    if big:
        for f in range(2):
            level[f], onf[f], N[f], tot[f] = int(PRM[4]), True, int(FP[f, 2]), int(FP[f, 4])
        own, reserve = False, True
        orb_on = PRM[4] >= 2
    joined[:] = onf
    home = int(PRM[11])
    for i in range(int(PRM[5])):
        state[i], firm[i], typ[i], na = FUNDED, home, LV[home, 0, 0] if PRM[12] == 0 else int(PRM[12]) - 1, i + 1
        onf[home], N[home] = True, int(FP[home, 2])
    for k in range(k0, k1):
        r, d, mo = rec[k], cal[k], mon[k]
        dd = d - cal[k0]
        early = dd < PRM[6]                             # the first nine months (the published plan rounds to a tenth)
        for f in range(NF):
            if not onf[f] or gone[f]:
                continue
            # a passed evaluation becomes a funded account when there is room (first passed, first funded)
            while d >= closed_until[f]:
                nf, first = 0, -1
                for i in range(na):
                    if firm[i] == f and state[i] == FUNDED:
                        nf += 1
                    if firm[i] == f and state[i] == READY and (first < 0 or order[i] < order[first]):
                        first = i
                if first < 0 or nf >= N[f]:
                    break
                state[first], born[first] = FUNDED, d
                st[first, :] = 0.0
                orb[first] = 1 if (orb_on and T[typ[first], F_ORB] > 0) else 0
            # one purchase a session at most
            c, pocket = -1, False
            room = tot[f] if not (own and f == 0) else min(tot[f], int(PRM[9]))
            if _open_n(state, firm, f, na) < room:
                w = LV[f, level[f], 0]
                if f == 0 and (own or (early and not big)):
                    if k - last_lu >= min(pace, pace_biz):
                        if own:
                            c, pocket = lucid25, True
                        elif latch and spare >= _need(T, state, firm, typ, f, w, na, lucid25, topstep25):
                            c = w
                        elif latch and level[f] > 0 and spare >= _need(T, state, firm, typ, f, lucid25, na, lucid25, topstep25):
                            c = lucid25
                        elif level[f] == 0 or not latch:
                            c, pocket = lucid25, True
                        if PRM[14] > 0 and pocket and not own and own_total + T[c, FLAT] + T[c, MONTHLY] > PRM[8]:
                            pocket = spare < _need(T, state, firm, typ, f, c, na, lucid25, topstep25)
                        if k - last_lu < (pace if pocket else pace_biz):
                            c = -1
                elif not own:
                    fw = int(T[w, FAM])
                    lim = bought_m[fw, 1] if bought_m[fw, 0] == mo else 0
                    if level[f] == 0 and lim >= T[w, PERMONTH]:
                        c = -1
                    elif lim < T[w, PERMONTH] and spare >= _need(T, state, firm, typ, f, w, na, lucid25, topstep25):
                        c = w
                    elif level[f] > 0:
                        b0 = LV[f, 0, 0]
                        fw = int(T[b0, FAM])
                        lim0 = bought_m[fw, 1] if bought_m[fw, 0] == mo else 0
                        if lim0 < T[b0, PERMONTH] and spare >= _need(T, state, firm, typ, f, b0, na, lucid25, topstep25):
                            c = b0
            if c >= 0:                                  # the second style, when it has fewer accounts open than the first
                for l in range(LV.shape[1]):
                    alt = LV[f, l, 1]
                    if LV[f, l, 0] == c and alt >= 0:
                        x0 = x1 = 0
                        for i in range(na):
                            if state[i] > 0 and firm[i] == f:
                                x0 += T[typ[i], E_GOLD] == T[c, E_GOLD]
                                x1 += T[typ[i], E_GOLD] == T[alt, E_GOLD]
                        if x1 < x0:
                            c = alt
                        break
            if c >= 0 and pocket and own_total + T[c, FLAT] + T[c, MONTHLY] > PRM[8]:
                c = -1
            if c >= 0 and bought_m[int(T[c, FAM]), 0] == mo and bought_m[int(T[c, FAM]), 1] >= T[c, PERMONTH]:
                c = -1
            if c >= 0:
                pr = T[c, FLAT] + T[c, MONTHLY]
                i = 0
                while state[i] != 0:
                    i += 1
                na = max(na, i + 1)
                state[i], firm[i], typ[i], born[i], bills[i], orb[i] = EVALN, f, c, d, 1, 0
                st[i, :] = 0.0
                clock += 1
                order[i] = clock
                if pocket:
                    own_total += pr
                else:
                    spare -= pr
                ev_total += pr
                cnt[c, 0] += 1
                cnt[c, 1] += pr
                if f == 0:
                    last_lu = k
                fw = int(T[c, FAM])
                if bought_m[fw, 0] != mo:
                    bought_m[fw, 0], bought_m[fw, 1] = mo, 0
                bought_m[fw, 1] += 1
            # the funded accounts
            for i in range(na):
                if state[i] == FUNDED and firm[i] == f:
                    if T[typ[i], F_MODE] == 9:          # a Challenge's payout round: the target again, then the fixed payout
                        s, _ = eval_step(D, T[typ[i]], st[i], r, d - born[i], slip, comm)
                        amt = T[typ[i], F_CAP] if s == 1 else 0.0
                    else:
                        s, amt, _ = fund_step(D, T[typ[i]], st[i], r, orb[i])
                    if amt > 0:
                        me = T[typ[i], F_SPLIT] * amt
                        spare += me * (1 - tax)
                        taxed += me * tax
                        gross += amt
                        life[f] += amt
                        cnt[typ[i], 3] += 1
                        cnt[typ[i], 4] += amt
                        if first_pay < 0:
                            first_pay = float(dd)
                        own = False
                    if s != 0:
                        state[i] = 0
            # the evaluations, in the order bought, so that two passing on one day are funded in that order
            while True:
                i, o1 = -1, 0
                for j in range(na):
                    if state[j] == EVALN and firm[j] == f and order[j] > 0 and (i < 0 or order[j] < o1):
                        i, o1 = j, order[j]
                if i < 0:
                    break
                order[i] = -order[i]                    # visited
                mm = T[typ[i], MONTHLY]
                while mm > 0 and d >= born[i] + 30 * bills[i]:
                    if own or (not latch and not big and spare < mm):   # a monthly price while the pocket pays (round 62)
                        if own_total + mm > PRM[8]:
                            state[i] = 0
                            break
                        own_total += mm
                    else:
                        spare -= mm
                    ev_total += mm
                    cnt[typ[i], 1] += mm
                    bills[i] += 1
                if state[i] == 0:
                    continue
                s, _ = eval_step(D, T[typ[i]], st[i], r, d - born[i], slip, comm)
                if s == 1:
                    state[i] = READY
                    cnt[typ[i], 2] += 1
                    clock += 1
                    order[i] = clock
                elif s == -1:
                    state[i] = 0
            for i in range(na):
                if state[i] == EVALN and order[i] < 0:
                    order[i] = -order[i]
            # called up to a live account: every funded account there closes, for nothing (the careful reading)
            if life[f] >= FP[f, 5]:
                called += 1
                life[f] = 0.0
                closed_until[f] = d + int(FP[f, 6])
                gone[f] = FP[f, 6] >= 1e6
                for i in range(na):
                    if firm[i] == f and (state[i] == FUNDED or gone[f]):
                        state[i] = 0
        nf = no = 0
        for i in range(na):
            no += state[i] > 0
            nf += state[i] == FUNDED
        maxopen, maxfund = max(maxopen, no), max(maxfund, nf)
        if first_pay >= 0 and not latch and spare >= latch_at:
            latch = True
            if when[0] < 0:
                when[0] = dd
        low_cash = min(low_cash, spare)
        out_spare[k - k0] = spare
        for q in range(len(months)):
            if dd <= months[q]:
                tab[q, 0], tab[q, 1], tab[q, 2], tab[q, 3], tab[q, 4] = spare, own_total, gross, ev_total, taxed
        if own:
            continue
        # the other firms join
        for f in range(1, NF):
            if joined[f]:
                continue
            if FP[f, 0] == -2:
                j = level[0] >= 1
            elif FP[f, 0] < 0:
                j = level[0] == 0 and _open_type(T, state, firm, typ, 0, LV[0, 0, 0], na) >= 5
            else:
                j = dd >= FP[f, 0]
            if j and spare >= FP[f, 1]:
                onf[f] = joined[f] = True
                N[f], tot[f] = int(FP[f, 2]), int(FP[f, 4] if reserve else FP[f, 3])
                if when[10 + f] < 0:
                    when[10 + f] = dd
        if joined[1] and not reserve and _open_n(state, firm, 1, na) >= 5:
            reserve = True
            for f in range(NF):
                if joined[f]:
                    tot[f] = int(FP[f, 4])
            if when[2] < 0:
                when[2] = dd
        ok = np.zeros(STEPS.shape[0], np.bool_)
        for q in range(STEPS.shape[0]):
            g = int(STEPS[q, 3])
            ok[q] = g < 0 or gone[g] or (joined[g] and (STEPS[q, 4] < 0 or level[g] == int(STEPS[q, 4])) and
                                         _open_type(T, state, firm, typ, g, LV[g, level[g], 0], na) >= STEPS[q, 5])
            g = int(STEPS[q, 9])
            ok[q] = ok[q] and (g < 0 or gone[g] or (joined[g] and level[g] >= int(STEPS[q, 10])))
        for q in range(STEPS.shape[0]):
            f = int(STEPS[q, 0])
            if ok[q] and joined[f] and level[f] == int(STEPS[q, 1]) and spare >= STEPS[q, 6]:
                level[f] = int(STEPS[q, 2])
                if when[int(STEPS[q, 7])] < 0:
                    when[int(STEPS[q, 7])] = dd
                if STEPS[q, 8] > 0:
                    orb_on = True
                    for i in range(na):
                        if state[i] == FUNDED and T[typ[i], F_ORB] > 0:     # only Topstep's 50K and 150K have it
                            orb[i] = 1
        # nothing open and nothing affordable: the ladder starts over from the pocket
        if (dd >= PRM[6] or big) and no == 0:
            can = False
            for f in range(NF):
                if not joined[f] or gone[f]:
                    continue
                w = LV[f, level[f], 0]
                for c in (w, LV[f, 0, 0]):
                    fw = int(T[c, FAM])
                    lim = bought_m[fw, 1] if bought_m[fw, 0] == mo else 0
                    if lim < T[c, PERMONTH] and spare >= _need(T, state, firm, typ, f, c, na, lucid25, topstep25):
                        can = True
            if not can:
                restarts += 1
                if spare < PRM[7]:
                    broke += 1
                for f in range(NF):
                    level[f], onf[f], joined[f], N[f], tot[f] = 0, False, False, 0, 0
                onf[0], joined[0], N[0], tot[0] = True, True, int(FP[0, 2]), int(FP[0, 3])
                own, reserve, big = True, False, False
    row = np.array([spare, own_total, gross, ev_total, taxed, float(restarts), float(broke), low_cash, first_pay, float(called),
                    float(maxopen), float(maxfund)])
    return row, tab, cnt


# ------------------------------------------------------------------------------------------------ setups
NAMES = list(TYPES)
IDX = {n: i for i, n in enumerate(NAMES)}
ALL = dict(TYPES, **NEW)


def table(types=None):
    """(matrix, index by name) of every account type"""
    types = ALL if types is None else types
    T, ix = np.array([types[n] for n in types]), {n: i for i, n in enumerate(types)}
    for n, i in ix.items():
        T[i, FAM] = ix[n.split("/")[0]]                       # "L25f/gold" is a style of "L25f"
    return T, ix


def styled(types, name, eval_gold=0, eval_n=0.0, fund_gold=0, fund_n=0.0):
    """adds the style `name` of every account type in `types` that has none: "L25f/gold", ..."""
    out = dict(types)
    for n, r in types.items():
        if "/" not in n and r[F_MODE] != 9:
            q = r.copy()
            q[[E_GOLD, E_GN, F_GOLD, F_GN]] = eval_gold, eval_n, fund_gold, fund_n
            out[f"{n}/{name}"] = q
    return out


WHEN = ("biz_2000", "", "reserve_evals", "", "lucid_50k", "topstep_50k", "lucid_150k", "topstep_150k",
        "tradeify_50k", "tradeify_150k", "", "topstep_25k", "tradeify_25k", "challenges", "extra_a", "extra_b")
MONTH_DAYS = np.array([m * 30.44 for m in range(1, 37)])
NEVER = 1e9


def base_prm():
    p = np.zeros(15)
    p[0], p[1], p[2], p[6], p[7], p[8], p[9] = 0.30, 7, 2000.0, 272.5, 50.30, 1e18, 5
    return p


def base_plan(ix):
    """The published plan's levels, steps and firms (friend_ladder8.py's order with startbig.BASE's settings). Tradeify
    (firm 2) and the Challenges (firm 3) never join unless FP says so."""
    LV = np.array([[ix["L25f"], ix["L50f"], ix["L150f"]], [ix["T25"], ix["T50n"], ix["T150n"]], [ix["F25"], ix["F50"], ix["F150"]],
                   [ix["C90"], ix["C90"], ix["C90"]]])
    LV = np.stack([LV, np.full(LV.shape, -1)], axis=2)
    S = np.array([(0, 0, 1, 1, 0, 5, 3000.0, 4, 0, -1, 0), (1, 0, 1, 0, 1, 5, 3000.0, 5, 0, -1, 0),
                  (0, 1, 2, 1, 1, 5, 5400.0, 6, 0, -1, 0), (1, 1, 2, 0, 2, 5, 5400.0, 7, 1, -1, 0),
                  (2, 0, 1, 2, 0, 5, 3000.0, 8, 0, 1, 1), (2, 1, 2, 2, 1, 5, 5400.0, 9, 0, 1, 2)], float)
    FP = np.array([(0, 0, 5, 5, 10, 1e18, 0), (-1, -1e18, 5, 5, 10, 1e18, 0), (NEVER, -1e18, 5, 5, 10, 1e18, 0),
                   (NEVER, -1e18, 5, 10, 10, 1e18, 0)], float)
    return LV, S, FP
