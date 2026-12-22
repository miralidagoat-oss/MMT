#!/usr/bin/env python3
"""Round 59, part 2: 70 of the most-watched YouTube strategies, by the exact rules written down at traderssecondbrain.com/strategies
(their test: 3 years of prices; here 16 years and seven markets). Same clock times in New York, one contract a trade.
"All hours" rules are flat at 16:35, because Lucid closes everything at 16:45."""
import numpy as np
from numba import njit

import r59_ta as T
from r59_engine import NM, dn, minute, run
from r59_sys import L_, X, chop, cs, nan, stochrsi  # noqa: F401

R = []
NY = dict(w=("09:30", "15:00"), jx="15:55")
ALL = dict(w=("18:15", "15:30"), jx="16:35")


def yt(name, tf):
    def d(f):
        R.append((name, tf, f))
        return f
    return d


# ------------------------------------------------------------------------------------------------ building blocks
def uk_shift(M):
    """minutes to add to 'London = New York + 5 hours' in the weeks when the two change their clocks apart (London is 4 ahead then)"""
    if hasattr(M, "_uk") and len(M._uk) == M.n:
        return M._uk
    y = np.zeros(M.n, np.int64)
    for i in range(M.n):
        d, yr = int(M.days[i]), int(M.year[i])

        def sun(m, k):                                          # k-th Sunday of the month (k = -1: the last)
            if k > 0:
                a = dn(f"{yr}-{m:02d}-01")
                return a + (6 - (a + 3) % 7) % 7 + 7 * (k - 1)
            b = dn(f"{yr}-{m + 1:02d}-01") - 1
            return b - ((b + 3) % 7 + 1) % 7
        us = sun(3, 2) <= d < sun(11, 1)
        uk = sun(3, -1) <= d < sun(10, -1)
        y[i] = 60 if us != uk else 0
    M._uk = y
    return y


def rng_uk(x, a, b):
    """high and low between two London times (given as New York = London - 5), known from b on"""
    M, B = x.M, x.B
    s = uk_shift(M)
    h0, l0 = M.rng(a, b)
    h1, l1 = M.rng(a + 60, b + 60)
    hi, lo = np.where(s > 0, h1, h0), np.where(s > 0, l1, l0)
    late = B.t1 >= b + s[B.I]
    return np.where(late, hi[B.I], nan), np.where(late, lo[B.I], nan)


def t_in(x, a, b, uk=False):
    """bars whose close lies in (a, b]: a signal at that close belongs to the window"""
    a, b = (minute(z) if isinstance(z, str) else z for z in (a, b))
    s = uk_shift(x.M)[x.B.I] if uk else 0
    return (x.B.t1 > a + s) & (x.B.t1 <= b + s)


@njit(cache=True)
def _sess_state(up, dn_, I):
    y = np.zeros(len(up))
    v = 0.0
    for i in range(len(up)):
        if i == 0 or I[i] != I[i - 1]:
            v = 0.0
        if up[i]:
            v = 1.0
        elif dn_[i]:
            v = -1.0
        y[i] = v
    return y


def cross_in(x, lv, up=True):
    """a close beyond the level after a bar of the same session that did not close beyond it"""
    b = (x.c > lv) if up else (x.c < lv)
    same = np.r_[False, x.B.I[1:] == x.B.I[:-1]]
    p = T.lagb(b) & same
    return b & ~p


def orb(x, k, a="09:30"):
    a = minute(a)
    return x.B.rng(a, a + k)


def swing_stops(x, a=2, b=2):
    _, _, h, l, _, _ = x.swings(a, b)
    return l - x.M.tick, h + x.M.tick


def structure(x, a=2, b=2):
    """+1: higher highs and higher lows, -1: lower highs and lower lows"""
    _, _, h, l, h1, l1 = x.swings(a, b)
    return np.where((h > h1) & (l > l1), 1.0, np.where((h < h1) & (l < l1), -1.0, 0.0))


def up_ema(n):
    return lambda y: np.where(y.c > y.ema(n), 1.0, -1.0)


def gaps(x):
    """three-candle gaps: (bullish now, bearish now, top and bottom of the gap)"""
    u, d = x.l > L_(x.h, 2), x.h < L_(x.l, 2)
    return u, d


@njit(cache=True)
def _open_gap(u, d, h, l, c, I, keep):
    """last gap of each side still open (no close beyond its far side), at most keep bars old: bull (top, bottom), bear (top, bottom)"""
    n = len(u)
    bt, bb, st, sb = np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)
    a = b = p = q = np.nan
    ka = kp = 0
    for i in range(n):
        if a == a and (c[i] < b or i - ka > keep):
            a = b = np.nan
        if p == p and (c[i] > p or i - kp > keep):
            p = q = np.nan
        bt[i], bb[i], st[i], sb[i] = a, b, p, q
        if u[i]:
            a, b, ka = l[i], h[i - 2], i
        if d[i]:
            p, q, kp = l[i - 2], h[i], i
    return bt, bb, st, sb


def open_gap(x, keep=20):
    u, d = gaps(x)
    return x.g(("gap", keep), lambda: _open_gap(u, d, x.h, x.l, x.c, x.B.I, keep))


def gap_return(x, keep=20):
    """price comes back into an open gap and the candle closes back out of it: long, short, long stop, short stop"""
    bt, bb, st, sb = open_gap(x, keep)
    L, S = (x.l <= bt) & (x.c > bt), (x.h >= sb) & (x.c < sb)
    return L, S, bb - x.M.tick, st + x.M.tick


def choch(x, a=2, b=2):
    """first close beyond a swing against the last break"""
    _, _, h, l, _, _ = x.swings(a, b)
    s = _st(T.xup(x.c, h), T.xdn(x.c, l))
    return T.flips(s)


@njit(cache=True)
def _st(up, dn_):
    y = np.zeros(len(up))
    v = 0.0
    for i in range(len(up)):
        if up[i]:
            v = 1.0
        elif dn_[i]:
            v = -1.0
        y[i] = v
    return y


def swept(x, levels, a=360):
    """has a high (low) of one of the ranges been taken since midnight, up to and including this bar? levels: list of (from, to)"""
    hi, lo = np.zeros(x.n, bool), np.zeros(x.n, bool)
    for p, q in levels:
        p, q = minute(p), minute(q)
        h, l = x.M.rng(p, q)
        s = max(q, a)
        runh, runl = x.B.cummax(x.h, s, NM), x.B.cummin(x.l, s, NM)
        hi |= runh > x.B.s(h)
        lo |= runl < x.B.s(l)
    return hi, lo


ASIA, LONDON, NINE = ("20:00", "00:00"), ("02:00", "05:00"), ("09:00", "10:00")


def engulf(x):
    po, pc = L_(x.o), L_(x.c)
    return (x.c > x.o) & (pc < po) & (x.o <= pc) & (x.c >= po), (x.c < x.o) & (pc > po) & (x.o >= pc) & (x.c <= po)


def pins(x):
    q = cs(x)
    r = np.maximum(q["r"], 1e-12)
    ham, inv = (q["bot"] >= 2 * q["b"]) & (q["bot"] >= 0.6 * r), (q["top"] >= 2 * q["b"]) & (q["top"] >= 0.6 * r)
    return ham, inv


def pullback(x, a, b):
    """in a trend (a beyond b) a candle dips into average a and closes back beyond it"""
    return (a > b) & (x.l <= a) & (x.c > a), (a < b) & (x.h >= a) & (x.c < a)


def bar_stops(x):
    return x.l - x.M.tick, x.h + x.M.tick


def go(x, L, S, sL=None, sS=None, rr=2.0, h=NY, **k):
    return run(x.B, L, S, sL=sL, sS=sS, rr=rr, **{**h, **k})


# ------------------------------------------------------------------------------------------------ opening ranges
def orb_close(x, n, rr, L2=True, S2=True, **k):
    hi, lo = orb(x, n)
    return go(x, cross_in(x, hi) & L2, cross_in(x, lo, False) & S2, lo - x.M.tick, hi + x.M.tick, rr, **k)


@yt("15-minute ORB, 1R, VWAP rising (Bull Barbie)", 5)
def f(x):
    w = x.vwap(minute("09:30"))
    return orb_close(x, 15, 1.0, w > L_(w), w < L_(w))


@yt("15-minute ORB, 2R (Jdub Trades, QuantCrawler)", 5)
def f(x):
    return orb_close(x, 15, 2.0)


@yt("15-minute ORB stop orders, 1R, break-even at half (Bull Barbie)", 5)
def f(x):
    hi, lo = orb(x, 15)
    q = t_in(x, "09:40", "15:00")
    r = hi - lo
    return go(x, np.where(q, hi, nan), np.where(q, lo, nan), hi - r, lo + r, 1.0, etype=2, life=5, maxtr=1, be=0.5)


@yt("15-minute ORB on 15-minute closes, 1-hour 50 EMA, 1.5R (The Moving Average)", 15)
def f(x):
    t = x.htf(60, up_ema(50))
    return orb_close(x, 15, 1.5, t > 0, t < 0)


@yt("first 1-minute candle breakout, 2R", 1)
def f(x):
    return orb_close(x, 1, 2.0)


@yt("first 5-minute candle break on 1-minute closes, 2R", 1)
def f(x):
    hi, lo = orb(x, 5)
    return go(x, cross_in(x, hi), cross_in(x, lo, False), *bar_stops(x), 2.0, maxtr=1)


def retest(x, n, how, rr, w=None):
    hi, lo = orb(x, n)
    s = _sess_state(cross_in(x, hi), cross_in(x, lo, False), x.B.I)
    p = T.lag(s)
    L, S = (p > 0) & (x.l <= hi) & (x.c > hi), (p < 0) & (x.h >= lo) & (x.c < lo)
    if how == "reversal":
        (ham, inv), (eu, ed) = pins(x), engulf(x)
        L, S = (p > 0) & (x.l <= hi) & (x.h >= hi) & (ham | inv | eu), (p < 0) & (x.h >= lo) & (x.l <= lo) & (ham | inv | ed)
    return go(x, L, S, *bar_stops(x), rr, maxtr=1, **(dict(w=w) if w else {}))


@yt("9:30 candle break and retest, 1-minute, 2R", 1)
def f(x):
    return retest(x, 5, "touch", 2.0)


@yt("9:30 candle break and retest, 5-minute, 2R", 5)
def f(x):
    return retest(x, 5, "touch", 2.0)


@yt("opening-range retest with a reversal candle, 3R (Casper Trading)", 1)
def f(x):
    return retest(x, 5, "reversal", 3.0)


@yt("opening-range retest with a reversal candle to 11:00, 2R", 1)
def f(x):
    return retest(x, 5, "reversal", 2.0, ("09:30", "11:00"))


# ------------------------------------------------------------------------------------------------ gaps and ICT
@yt("ICT Silver Bullet: first gap after 10:00, swept level, 2R (JadeCap)", 5)
def f(x):
    u, d = gaps(x)
    q = t_in(x, "10:10", "11:00") | t_in(x, "14:10", "15:00")
    hi, lo = swept(x, (ASIA, LONDON, NINE))
    L, S = u & q & lo, d & q & hi
    e1, e2 = L_(x.l, 2) - x.M.tick, L_(x.h, 2) + x.M.tick
    return go(x, np.where(L, x.l, nan), np.where(S, x.h, nan), e1, e2, 2.0, etype=1, life=9999, w=("10:00", "15:50"))


@yt("9:30 gap scalp, midpoint, 4R, swing trail (Craig Percoco)", 5)
def f(x):
    u, d = gaps(x)
    t = x.htf(60, up_ema(50))
    cu, cd = choch(x)
    cu, cd = T.since(cu) <= 20, T.since(cd) <= 20
    q = t_in(x, "09:30", "15:00")
    m1, m2 = (x.l + L_(x.h, 2)) / 2, (x.h + L_(x.l, 2)) / 2
    kl, ks = swing_stops(x)
    return go(x, np.where(u & q & (t > 0) & cu, m1, nan), np.where(d & q & (t < 0) & cd, m2, nan), L_(x.l, 2) - x.M.tick, L_(x.h, 2) + x.M.tick, 4.0,
              etype=1, life=9999, maxtr=1, kL=kl, kS=ks, w=("09:30", "15:50"))


@yt("break of structure, then the gap, 2R", 5)
def f(x):
    _, _, h, l, _, _ = x.swings()
    a, b = T.since(T.xup(x.c, h)), T.since(T.xdn(x.c, l))
    L, S, p, q = gap_return(x)
    return go(x, L & (a <= 20) & (a < b), S & (b <= 20) & (b < a), p, q)


@yt("candle range theory: 08:00 hour sweep and gap, 1R", 5)
def f(x):
    hi, lo = x.B.rng(minute("08:00"), minute("09:00"))
    a, b = T.since((x.l < lo) & (x.c > lo)), T.since((x.h > hi) & (x.c < hi))
    L, S, p, q = gap_return(x)
    return go(x, L & (a <= 20) & (a < b), S & (b <= 20) & (b < a), p, q, 1.0, w=("09:00", "15:30"))


@yt("Silver Bullet 3-4 am, prior day's high/low as the target", 15)
def f(x):
    u, d = gaps(x)
    q = t_in(x, "03:00", "04:00")
    ph, pl = x.B.s(x.M.prev(x.M.fh)), x.B.s(x.M.prev(x.M.fl))
    k = 0.03 * x.B.s(x.M.adr)
    return go(x, u & q & (ph > x.c + k), d & q & (pl < x.c - k), L_(x.l) - x.M.tick, L_(x.h) + x.M.tick, None, tL=ph, tS=pl, w=("03:00", "04:30"))


@yt("Silver Bullet 3-4 am, last swing as the target", 5)
def f(x):
    L, S, _, _ = gap_return(x, 200)
    q = t_in(x, "03:00", "04:00")
    _, _, h, l, _, _ = x.swings()
    k = 0.03 * x.B.s(x.M.adr)
    p, r = swing_stops(x)
    return go(x, L & q & (h > x.c + k), S & q & (l < x.c - k), p, r, None, tL=h, tS=l, w=("03:00", "04:30"))


SB3 = (("03:00", "04:00"), ("10:00", "11:00"), ("14:00", "15:00"))


def in3(x):
    q = np.zeros(x.n, bool)
    for a, b in SB3:
        q |= t_in(x, a, b)
    return q


@yt("Silver Bullet: displacement gap, midnight open, 2R", 5)
def f(x):
    u, d = gaps(x)
    m = x.B.at(360)
    hh, ll = L_(x.hh(20)), L_(x.ll(20))
    nh, nl = T.since(x.h > hh) > 20, T.since(x.l < ll) > 20
    return go(x, u & in3(x) & (x.c < m) & nh, d & in3(x) & (x.c > m) & nl, L_(x.l) - x.M.tick, L_(x.h) + x.M.tick, 2.0, w=("03:00", "15:30"))


@yt("Silver Bullet: sweep of the previous hour, 2R", 5)
def f(x):
    q = t_in(x, "10:00", "11:00")
    hh, ll = L_(x.hh(12)), L_(x.ll(12))
    return go(x, q & (x.l < ll) & (x.c > ll) & (x.c > x.o), q & (x.h > hh) & (x.c < hh) & (x.c < x.o), *bar_stops(x), 2.0, w=("10:00", "11:05"))


@yt("Silver Bullet: three windows, first gap, last swing as the target", 5)
def f(x):
    u, d = gaps(x)
    _, _, h, l, _, _ = x.swings()
    k = 0.03 * x.B.s(x.M.adr)
    q = in3(x)
    return go(x, np.where(u & q & (h > x.l + k), x.l, nan), np.where(d & q & (l < x.h - k), x.h, nan), L_(x.l) - x.M.tick, L_(x.h) + x.M.tick, None,
              tL=h, tS=l, etype=1, life=60, w=("03:00", "15:30"))


def sweep_gap(x, L2=True, S2=True, mid=False, rr=2.0, h=ALL, **k):
    _, _, hh, ll, _, _ = x.swings()
    a, b = T.since((x.l < ll) & (x.c > ll)), T.since((x.h > hh) & (x.c < hh))
    if mid:                                                     # limit order at the middle of a gap that forms within 20 bars of the sweep
        u, d = gaps(x)
        m1, m2 = (x.l + L_(x.h, 2)) / 2, (x.h + L_(x.l, 2)) / 2
        return go(x, np.where(u & (a <= 20) & (a < b) & L2, m1, nan), np.where(d & (b <= 20) & (b < a) & S2, m2, nan), L_(x.h, 2) - x.M.tick,
                  L_(x.l, 2) + x.M.tick, rr, h, etype=1, life=20 * x.tf, **k)
    L, S, p, q = gap_return(x)
    return go(x, L & (a <= 20) & (a < b) & L2, S & (b <= 20) & (b < a) & S2, p, q, rr, h, **k)


@yt("liquidity sweep, gap midpoint, 1-hour trend, 2R", 15)
def f(x):
    t = x.htf(60, structure)
    return sweep_gap(x, t > 0, t < 0, True)


@yt("liquidity sweep, order block and gap, 2R", 15)
def f(x):
    return sweep_gap(x)


@yt("Silver Bullet on gold: sweep, change of character, gap, 3R", 1)
def f(x):
    t = x.htf(15, structure)
    q = t_in(x, "03:00", "04:00") | t_in(x, "10:00", "11:00")
    cu, cd = choch(x)
    return sweep_gap(x, (t > 0) & q & (T.since(cu) <= 40), (t < 0) & q & (T.since(cd) <= 40), rr=3.0, h=dict(w=("03:00", "11:05"), jx="15:55"))


@yt("smart-money five rules: killzones, sweep, structure, gap", 5)
def f(x):
    t = x.htf(15, up_ema(50))
    q = t_in(x, "02:00", "05:00") | t_in(x, "07:00", "10:00")
    _, _, h, l, _, _ = x.swings()
    a, b = T.since(T.xup(x.c, h)), T.since(T.xdn(x.c, l))
    cu, cd = choch(x)
    hi, lo = swept(x, (ASIA, LONDON))
    L, S, p, r = gap_return(x)
    return go(x, L & q & (a <= 3) & (t > 0) & (T.since(cu) <= 23) & lo & (h > x.c), S & q & (b <= 3) & (t < 0) & (T.since(cd) <= 23) & hi & (l < x.c), p, r, 2.0,
              dict(w=("02:00", "10:05"), jx="15:55"))


@yt("1-minute displacement and break of structure, 1.5R (FX Replay)", 1)
def f(x):
    _, _, h, l, _, _ = x.swings()
    q = t_in(x, "09:30", "11:00") | t_in(x, "14:00", "15:00")
    b = x.c - x.o
    a = x.atr(14)
    s = 1.0 * a                                                 # their stop: 12.5 / 6.25 / 4.1 points by the ATR's size, about one ATR
    return go(x, T.xup(x.c, h) & q & (b >= a), T.xdn(x.c, l) & q & (-b >= a), x.c - s, x.c + s, 1.5)


# ------------------------------------------------------------------------------------------------ averages
def ema_pull(x, a, b, stops, rr, L2=True, S2=True, h=ALL, **k):
    L, S = pullback(x, x.ema(a), x.ema(b))
    return go(x, L & L2, S & S2, *stops, rr, h, **k)


def rising(x, ns):
    e = [x.ema(n) for n in ns]
    u, d = np.ones(x.n, bool), np.ones(x.n, bool)
    for i, z in enumerate(e):
        u &= z > L_(z)
        d &= z < L_(z)
        if i:
            u &= e[i - 1] > z
            d &= e[i - 1] < z
    return u, d


@yt("20/50 EMA cross, 3-ATR trail, 2R", 60)
def f(x):
    a = 3 * x.atr(14)
    return go(x, T.xup(x.ema(20), x.ema(50)), T.xdn(x.ema(20), x.ema(50)), x.c - a, x.c + a, 2.0, ALL, trl=a)


@yt("50/100/150 EMA pullback, 1-minute, 2R, break-even at 1R", 1)
def f(x):
    u, d = rising(x, (50, 100, 150))
    return ema_pull(x, 50, 100, swing_stops(x), 2.0, u, d, be=1.0)


@yt("5/13 EMA cross with 8 EMA and Parabolic SAR, 3R", 15)
def f(x):
    p = T.psar(x.h, x.l)[1]
    L, S = T.xup(x.ema(5), x.ema(13)), T.xdn(x.ema(5), x.ema(13))
    return go(x, L & (x.c > x.ema(8)) & (x.c < p), S & (x.c < x.ema(8)) & (x.c > p), *swing_stops(x), 3.0, ALL)


@yt("50/200 EMA first pullback, 1-minute, 1.5R", 1)
def f(x):
    e, s, a = x.ema(50), x.ema(200), 2 * x.atr(14)
    L, S = pullback(x, e, s)
    k = T.since(T.xup(e, s) | T.xdn(e, s))
    n1 = _count_since(x.c < s, T.xup(e, s))
    n2 = _count_since(x.c > s, T.xdn(e, s))
    f1, f2 = _first_since(L, T.xup(e, s)), _first_since(S, T.xdn(e, s))
    return go(x, f1 & (n1 <= 3) & (k < 10 ** 8), f2 & (n2 <= 3) & (k < 10 ** 8), x.l - a, x.h + a, 1.5, ALL)


@njit(cache=True)
def _count_since(x, r):
    y = np.zeros(len(x))
    k = 0
    for i in range(len(x)):
        if r[i]:
            k = 0
        k += x[i]
        y[i] = k
    return y


@njit(cache=True)
def _first_since(x, r):
    y = np.zeros(len(x), np.bool_)
    on = False
    for i in range(len(x)):
        if r[i]:
            on = True
        if x[i] and on:
            y[i], on = True, False
    return y


@yt("50 EMA touch and engulfing candle, 1-hour, 2R", 60)
def f(x):
    u, d = engulf(x)
    e = x.ema(50)
    t1, t2 = (x.l <= e) | T.lagb(x.l <= e), (x.h >= e) | T.lagb(x.h >= e)
    return go(x, u & (x.c > e) & (x.l < L_(x.l)) & t1, d & (x.c < e) & (x.h > L_(x.h)) & t2, *swing_stops(x), 2.0, ALL)


@yt("9/20 EMA cross, 4-hour, 07:00-12:00, 2R", 240)
def f(x):
    return go(x, T.xup(x.ema(9), x.ema(20)), T.xdn(x.ema(9), x.ema(20)), *swing_stops(x), 2.0, dict(w=("07:00", "12:00"), jx="16:35"))


@yt("9/20 EMA pullback, 15-minute, 3R", 15)
def f(x):
    return ema_pull(x, 9, 20, swing_stops(x), 3.0)


@yt("9/20 EMA pullback, both rising, 5-minute, 2R", 5)
def f(x):
    u, d = rising(x, (9, 20))
    return ema_pull(x, 9, 20, swing_stops(x), 2.0, u, d)


@yt("9/21 EMA tap, 1-minute, 2R", 1)
def f(x):
    return ema_pull(x, 9, 21, bar_stops(x), 2.0)


@yt("close beyond the 9 EMA, 5-minute, 1R", 5)
def f(x):
    return go(x, T.xup(x.c, x.ema(9)), T.xdn(x.c, x.ema(9)), *swing_stops(x), 1.0, ALL)


@yt("CCI back through 100 on a 10/30 EMA pullback, 2R (Trader DNA)", 15)
def f(x):
    c = x.cci(20)
    return ema_pull(x, 10, 30, swing_stops(x), 2.0, T.xup(c, -100), T.xdn(c, 100))


@yt("10/30 EMA pullback with Heikin-Ashi, 1-hour trend, 2R (Trader DNA)", 15)
def f(x):
    t = x.htf(60, lambda y: np.where(y.ema(10) > y.ema(30), 1.0, -1.0))
    o, _, _, c = x.ha()
    u, d = T.start(c > o), T.start(c < o)
    return ema_pull(x, 10, 30, swing_stops(x), 2.0, (t > 0) & u, (t < 0) & d)


@yt("20/21 EMA pullback engulfing two candles, 1-hour", 60)
def f(x):
    _, _, h, l, _, _ = x.swings()
    u = (x.c > x.o) & (x.c > np.fmax(L_(x.h), L_(x.h, 2)))
    d = (x.c < x.o) & (x.c < np.fmin(L_(x.l), L_(x.l, 2)))
    L, S = pullback(x, x.ema(20), x.ema(21))
    return go(x, L & u & (h > x.c), S & d & (l < x.c), *bar_stops(x), None, ALL, tL=h, tS=l)


# ------------------------------------------------------------------------------------------------ candles with filters
@yt("engulfing with 200 EMA and RSI 50, 2R", 15)
def f(x):
    u, d = engulf(x)
    e, r = x.ema(200), x.rsi(14)
    return go(x, u & (x.c > e) & (r > 50), d & (x.c < e) & (r < 50), *bar_stops(x), 2.0, ALL)


@yt("engulfing with 200 EMA and RSI, stop twice the candle, 2R", 15)
def f(x):
    u, d = engulf(x)
    e, r, k = x.ema(200), x.rsi(14), 2 * (x.h - x.l)
    return go(x, u & (x.c > e) & (r > 50), d & (x.c < e) & (r < 50), x.c - k, x.c + k, 2.0, ALL)


@yt("engulfing, stop order beyond the candle, 200 EMA, 1.5R", 60)
def f(x):
    u, d = engulf(x)
    e, a, k = x.ema(200), x.atr(14), 0.02 * x.B.s(x.M.adr)
    return go(x, np.where(u & (x.c > e), x.h + k, nan), np.where(d & (x.c < e), x.l - k, nan), x.h + k - a, x.l - k + a, 1.5, ALL, etype=2, life=180)


@yt("engulfing alone, 2R", 15)
def f(x):
    return go(x, *engulf(x), *bar_stops(x), 2.0, ALL)


@yt("engulfing or three-line strike, 21/50/200 SMA, London, 2R", 5)
def f(x):
    u, d = engulf(x)
    a, b, c = x.sma(21), x.sma(50), x.sma(200)
    q = cs(x)
    su = T.lagb(q["dn"]) & T.lagb(q["dn"], 2) & T.lagb(q["dn"], 3) & q["up"] & (x.c > L_(x.o, 3))
    sd = T.lagb(q["up"]) & T.lagb(q["up"], 2) & T.lagb(q["up"], 3) & q["dn"] & (x.c < L_(x.o, 3))
    up, dw = (a > b) & (b > c) & (a > L_(a)) & (b > L_(b)) & (c > L_(c)), (a < b) & (b < c) & (a < L_(a)) & (b < L_(b)) & (c < L_(c))
    r, k = x.rsi(14), 2 * (x.h - x.l)
    return go(x, (u | su) & up & (r > 50) & (x.c > c), (d | sd) & dw & (r < 50) & (x.c < c), x.c - k, x.c + k, 2.0, dict(w=("03:00", "11:00"), jx="11:25"))


@yt("break-of-structure retest with an engulfing candle, 1-hour trend, 2R", 5)
def f(x):
    _, _, h, l, _, _ = x.swings()
    a, b = T.xup(x.c, h), T.xdn(x.c, l)
    lu, ld = T.ffill(np.where(a, h, nan)), T.ffill(np.where(b, l, nan))
    u, d = engulf(x)
    t = x.htf(60, structure)
    return go(x, u & (T.since(a) <= 20) & (x.l <= lu) & (x.c > lu) & (t > 0), d & (T.since(b) <= 20) & (x.h >= ld) & (x.c < ld) & (t < 0), *bar_stops(x), 2.0, ALL)


@yt("inside bar, stop order beyond the mother bar, 10 SMA, 2R", 15)
def f(x):
    i = (x.h < L_(x.h)) & (x.l > L_(x.l))
    s = x.sma(10)
    return go(x, np.where(i & (x.c > s), L_(x.h) + x.M.tick, nan), np.where(i & (x.c < s), L_(x.l) - x.M.tick, nan), *bar_stops(x), 2.0, ALL, etype=2, life=45)


@yt("pin bar at a swing level, 1-hour", 60)
def f(x):
    ham, inv = pins(x)
    p, q, h, l, h1, l1 = x.swings(5, 5)
    h2, l2 = T.prev_event(np.where(np.isfinite(p), h1, nan)), T.prev_event(np.where(np.isfinite(q), l1, nan))
    L = np.zeros(x.n, bool)
    S = np.zeros(x.n, bool)
    for z in (l, l1, l2):
        L |= (x.l <= z + x.M.tick) & (x.c > z)
    for z in (h, h1, h2):
        S |= (x.h >= z - x.M.tick) & (x.c < z)
    return go(x, L & ham & (h > x.c), S & inv & (l < x.c), *bar_stops(x), None, ALL, tL=h, tS=l)


@yt("gold US-session pin bar 08:00-09:00, 30-minute trend", 5)
def f(x):
    ham, inv = pins(x)
    t = x.htf(30, up_ema(50))
    q = t_in(x, "08:00", "09:00")
    _, _, h, l, _, _ = x.swings()
    return go(x, ham & q & (t > 0) & (h > x.c), inv & q & (t < 0) & (l < x.c), *bar_stops(x), None, dict(w=("08:00", "09:05"), jx="15:55"), tL=h, tS=l, maxtr=1)


@yt("Heikin-Ashi colour change with RSI 50, 2R", 15)
def f(x):
    o, _, _, c = x.ha()
    r = x.rsi(14)
    return go(x, T.start(c > o) & (r > 50), T.start(c < o) & (r < 50), *bar_stops(x), 2.0, ALL)


@yt("double top / bottom with the 1-hour trend, last swing as the target", 15)
def f(x):
    p, q, h, l, h1, l1 = x.swings()
    t = x.htf(60, structure)
    z = 0.25 * x.atr(14)
    L = (x.l <= l + z) & (x.l >= l - z) & (x.c > x.o) & (x.c > l) & (h > x.c)
    S = (x.h >= h - z) & (x.h <= h + z) & (x.c < x.o) & (x.c < h) & (l < x.c)
    return go(x, L & (t > 0), S & (t < 0), np.fmin(x.l, l) - x.M.tick, np.fmax(x.h, h) + x.M.tick, None, ALL, tL=h, tS=l)


@yt("fresh supply/demand zone with the 4-hour trend, 2.5R", 60)
def f(x):
    t = x.htf(240, structure)
    zt, zb, st, sb = _zones(x.o, x.h, x.l, x.c, np.nan_to_num(x.atr(14)))
    return go(x, (x.l <= zt) & (x.c > zb) & (t > 0), (x.h >= sb) & (x.c < st) & (t < 0), *bar_stops(x), 2.5, ALL)


@njit(cache=True)
def _zones(o, h, l, c, a):
    """fresh zones: the candle before a run of up to 3 candles that moves 2 ATR; dropped once touched"""
    n = len(o)
    zt, zb, st, sb = np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)
    p = q = r = s = np.nan
    for i in range(4, n):
        zt[i], zb[i], st[i], sb[i] = p, q, r, s
        if p == p and l[i] <= p:
            p = q = np.nan
        if s == s and h[i] >= s:
            r = s = np.nan
        for k in (1, 2, 3):
            b = i - k
            if a[i] > 0 and c[i] - c[b] >= 2 * a[i] and c[i - k + 1] > o[i - k + 1] and c[i] > o[i]:
                t, u = max(o[b], c[b]), l[b]
                if 0 < t - u <= 1.5 * a[i]:
                    p, q = t, u
                break
            if a[i] > 0 and c[b] - c[i] >= 2 * a[i] and c[i - k + 1] < o[i - k + 1] and c[i] < o[i]:
                t, u = h[b], min(o[b], c[b])
                if 0 < t - u <= 1.5 * a[i]:
                    r, s = t, u
                break
    return zt, zb, st, sb


@yt("4-hour trendline bounce, last swing as the target", 240)
def f(x):
    from r59_sys import _line2
    p, q, h, l, h1, l1 = x.swings()
    u, d = _line2(p, q, 2)
    k = 0.02 * x.B.s(x.M.adr)
    return go(x, (l > l1) & (x.l <= d + k) & (x.c > d) & (h > x.c), (h < h1) & (x.h >= u - k) & (x.c < u) & (l < x.c), *bar_stops(x), None, ALL, tL=h, tS=l)


# ------------------------------------------------------------------------------------------------ ranges and London
def false_break(x, hi, lo, rr, h, mid=False):
    a, b = T.lagb(cross_in(x, lo, False)) & (x.c > lo), T.lagb(cross_in(x, hi)) & (x.c < hi)
    p, q = np.fmin(x.l, L_(x.l)) - x.M.tick, np.fmax(x.h, L_(x.h)) + x.M.tick
    if mid:
        m = (hi + lo) / 2
        return go(x, np.where(a, m, nan), np.where(b, m, nan), p, q, rr, h, etype=2, life=9999)
    return go(x, a, b, p, q, rr, h)


@yt("first 4-hour candle, false break, 2R", 5)
def f(x):
    hi, lo = x.B.rng(minute("00:00"), minute("04:00"))
    return false_break(x, hi, lo, 2.0, dict(w=("04:00", "15:30"), jx="15:55"))


@yt("London: false break of the night range, 1.3R", 15)
def f(x):
    hi, lo = rng_uk(x, minute("19:00"), minute("03:00"))
    return false_break(x, hi, lo, 1.3, dict(w=("03:00", "11:00"), jx="11:25"), True)


@yt("gold time range 01:05-04:05 London, stop orders (Rene Balke)", 5)
def f(x):
    hi, lo = rng_uk(x, minute("20:05"), minute("23:05"))
    q = x.B.t1 <= minute("10:00")
    k = 0.01 * x.c
    return go(x, np.where(q, hi, nan), np.where(q, lo, nan), hi - k, lo + k, None, dict(w=("23:05", "10:00"), jx="11:55"), etype=2, life=5, maxtr=1)


@yt("London breakout, limit back at the edge, 20-pip stop, 1.5R", 5)
def f(x):
    hi, lo = rng_uk(x, minute("19:00"), minute("03:00"))
    s = _sess_state(cross_in(x, hi), cross_in(x, lo, False), x.B.I)
    a, b = T.start(s > 0), T.start(s < 0)
    k = 0.35 * x.B.s(x.M.adr)
    return go(x, np.where(a, hi, nan), np.where(b, lo, nan), hi - k, lo + k, 1.5, dict(w=("03:00", "10:00"), jx="11:25"), etype=1, life=9999, maxtr=1)


@yt("London breakout of the Asian range, 1.5R", 5)
def f(x):
    hi, lo = rng_uk(x, minute("19:00"), minute("02:00"))
    return go(x, cross_in(x, hi), cross_in(x, lo, False), *swing_stops(x), 1.5, dict(w=("02:00", "10:00"), jx="11:25"))


@yt("London open: stop orders 3 pips beyond the night range, 1R", 5)
def f(x):
    hi, lo = rng_uk(x, minute("18:00"), minute("03:00"))
    k = 0.04 * x.B.s(x.M.adr)
    q = x.B.t1 <= minute("10:00")
    return go(x, np.where(q, hi + k, nan), np.where(q, lo - k, nan), lo, hi, 1.0, dict(w=("03:00", "10:00"), jx="11:55"), etype=2, life=5, maxtr=1)


@yt("gold: Asian level swept, then a break of structure at London", 5)
def f(x):
    _, _, h, l, _, _ = x.swings()
    hi, lo = swept(x, (ASIA,))
    q = t_in(x, minute("03:00"), minute("04:00"), True)
    return go(x, T.xup(x.c, h) & q & lo, T.xdn(x.c, l) & q & hi, *swing_stops(x), 2.0, dict(w=("03:00", "05:05"), jx="11:25"))


# ------------------------------------------------------------------------------------------------ MACD, Donchian, Supertrend, Stochastic, fractals
def macd_trend(x, n, stops, rr, zero=False, h=ALL):
    m, s, _ = x.macd()
    e = x.ema(n)
    L, S = T.xup(m, s) & (x.c > e), T.xdn(m, s) & (x.c < e)
    if zero:
        L, S = L & (m < 0), S & (m > 0)
    if stops == "ema":
        stops = (e - x.M.tick, e + x.M.tick)
    return go(x, L, S, *stops, rr, h)


@yt("MACD cross with the 100 EMA, 1.5R", 15)
def f(x):
    return macd_trend(x, 100, swing_stops(x), 1.5)


@yt("MACD cross with the 20 EMA, 2R", 15)
def f(x):
    return macd_trend(x, 20, bar_stops(x), 2.0)


@yt("MACD cross with the 200 EMA, stop at the EMA, 1.5R (\"86% win rate\")", 15)
def f(x):
    return macd_trend(x, 200, "ema", 1.5)


@yt("MACD cross with the 200 EMA, 1-hour, 5R", 60)
def f(x):
    return macd_trend(x, 200, bar_stops(x), 5.0)


@yt("MACD cross below zero with the 200 EMA, 30-minute, 2R", 30)
def f(x):
    a = 2 * x.atr(14)
    return macd_trend(x, 200, (x.c - a, x.c + a), 2.0, True)


@yt("MACD cross with the 200 EMA, 30-minute, 2R", 30)
def f(x):
    return macd_trend(x, 200, "ema", 2.0)


@yt("MACD cross with the 200 EMA (tested 100 times), 2R", 15)
def f(x):
    return macd_trend(x, 200, swing_stops(x), 2.0)


@yt("Donchian breakout with the 200 SMA (tested 100 times), 2R", 15)
def f(x):
    s = x.sma(200)
    return go(x, T.xup(x.c, L_(x.hh(20))) & (x.c > s), T.xdn(x.c, L_(x.ll(20))) & (x.c < s), *bar_stops(x), 2.0, ALL)


@yt("Supertrend flip with the 200 SMA (tested 100 times), 1.5R", 15)
def f(x):
    u, d = T.flips(x.st()[0])
    s = x.sma(200)
    return go(x, u & (x.c > s), d & (x.c < s), *bar_stops(x), 1.5, ALL)


@yt("Stochastic pullback with the 200 EMA, 2R", 15)
def f(x):
    k, _ = x.stoch()
    e = x.ema(200)
    return go(x, T.xup(k, 20) & (x.c > e), T.xdn(k, 80) & (x.c < e), *swing_stops(x), 2.0, ALL)


@yt("Williams fractal with 20/50/100 EMA, 1-minute, 1.5R", 1)
def f(x):
    p, q, _, _, _, _ = x.swings()
    a, b, c = x.ema(20), x.ema(50), x.ema(100)
    t1, t2 = T.since(x.l <= a) <= 5, T.since(x.h >= a) <= 5
    return go(x, np.isfinite(q) & (a > b) & (b > c) & t1, np.isfinite(p) & (a < b) & (b < c) & t2, b - x.M.tick, b + x.M.tick, 1.5, ALL)


@yt("Williams fractal with 20/50/100 EMA and Alligator, 30-minute, 1.5R", 30)
def f(x):
    p, q, h, l, _, _ = x.swings()
    a, b, c = x.ema(20), x.ema(50), x.ema(100)
    j, t, k = L_(T.rma(x.hl2, 13), 8), L_(T.rma(x.hl2, 8), 5), L_(T.rma(x.hl2, 5), 3)
    return go(x, np.isfinite(q) & (a > b) & (b > c) & (k > t) & (t > j), np.isfinite(p) & (a < b) & (b < c) & (k < t) & (t < j), l - x.M.tick, h + x.M.tick, 1.5, ALL)


def runs(M, only=None):
    for tf in (1, 5, 15, 30, 60, 240):
        x = X(M, tf)
        for name, t, f in R:
            if t == tf and (only is None or name in only):
                yield (name, "YouTube strategies", f"{tf}m") + f(x)
        x.m.clear()
        x.sub.clear()
