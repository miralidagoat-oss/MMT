#!/usr/bin/env python3
"""Round 59, part 3: day-trading rules from books, ICT / smart-money teaching, Edgeful, Quantified Strategies, papers and forums
that work with levels, ranges and times of day. "The open" is each market's own day-session open (NQ/ES 09:30, gold 08:20,
silver 08:25, currencies 08:20) unless the rule names a clock time. Family "clock" rules claim a drift at a time of day, so
they are judged on their plain result, not on the excess over the market's usual drift."""
import numpy as np

import r59_ta as T
from r59_engine import NM, dn, minute, run, win
from r59_sys import L_, X, nan
from r59_yt import (ASIA, LONDON, NINE, choch, cross_in, engulf, false_break, gap_return, gaps, rng_uk, structure, swept, t_in, uk_shift, up_ema)

R = []


def r_(name, fam):
    def d(f):
        R.append((name, fam, f))
        return f
    return d


class C:
    """what the rules need of one market"""

    def __init__(s, M):
        s.M, s.d0, s.d1, s.k = M, M.d0, M.d1, M.tick
        s.p = M.prev
        s.x = {}
        s.adr = np.nan_to_num(M.adr, nan=1.0)
        s.end = M.d1 - 5

    def X(s, tf):
        if tf not in s.x:
            s.x[tf] = X(s.M, tf)
        return s.x[tf]

    def day(s, x, last=30):
        """bars that close from the open to `last` minutes before the close"""
        return (x.B.t1 >= s.d0) & (x.B.t1 <= s.d1 - last)

    def stop_orders(s, eL, eS, sL=None, sS=None, a=None, b=None, jx=None, tf=5, maxtr=1, **k):
        """resting stop orders for the day session: levels per session or per bar"""
        x = s.X(tf)
        a, b = s.d0 if a is None else a, s.d1 - 30 if b is None else b
        q = (x.B.t1 >= a) & (x.B.t1 < b)
        z = [nan if v is None else (v if np.ndim(v) == 0 or len(v) == x.n else x.B.s(v)) for v in (eL, eS, sL, sS, k.pop("tL", None), k.pop("tS", None))]
        f = lambda v: np.where(q, v, nan)
        return run(x.B, f(z[0]), f(z[1]), etype=2, life=tf, sL=f(z[2]), sS=f(z[3]), tL=f(z[4]), tS=f(z[5]), w=(a, b), jx=s.end if jx is None else jx, maxtr=maxtr, **k)

    def market(s, L, S, x, sL=None, sS=None, a=None, b=None, jx=None, maxtr=1, **k):
        a, b = s.d0 if a is None else a, s.d1 - 30 if b is None else b
        return run(x.B, L, S, sL=sL, sS=sS, w=(a, b), jx=s.end if jx is None else jx, maxtr=maxtr, **k)

    def at(s, x, m):
        """the bar that closes at minute m"""
        return x.B.t1 == m


def low_run(c, x, a=None):
    return x.B.cummin(x.l, c.d0 if a is None else a, NM), x.B.cummax(x.h, c.d0 if a is None else a, NM)


def day_atr(c, n):
    M = c.M
    p = M.prev(M.dc)
    return T.rma(np.where(np.isfinite(p), np.maximum(M.dh, p) - np.minimum(M.dl, p), nan), n)


# ================================================================================================ books
@r_("Raschke 80-20s", "books")
def f(c):
    M, x = c.M, c.X(5)
    po, ph, pl, pc = (c.p(z) for z in (M.do, M.dh, M.dl, M.dc))
    r = ph - pl
    u, d = (po > ph - 0.2 * r) & (pc < pl + 0.2 * r), (po < pl + 0.2 * r) & (pc > ph - 0.2 * r)
    lo, hi = low_run(c, x)
    k = 0.02 * x.B.s(c.adr)
    a, b = x.B.s(pl), x.B.s(ph)
    return c.stop_orders(np.where(x.B.s(u) & (lo < a - k) & (x.c < a), a, nan), np.where(x.B.s(d) & (hi > b + k) & (x.c > b), b, nan), lo - c.k, hi + c.k)


def turtle_soup(c, plus1):
    M, x = c.M, c.X(5)
    n = 20
    lo20, hi20 = T.lowest(M.dl, n), T.highest(M.dh, n)
    age = lambda v, ext, hi: np.array([np.nan if i < n else n - 1 - int((np.argmax if hi else np.argmin)(v[i - n + 1:i + 1][::1])) for i in range(M.n)], float)
    al, ah = age(M.dl, lo20, False), age(M.dh, hi20, True)
    if not plus1:                                               # today makes the new low; the old one is at least 4 sessions back
        a, b = c.p(np.where(al >= 3, lo20, nan)), c.p(np.where(ah >= 3, hi20, nan))
        lo, hi = low_run(c, x)
        A, B_ = x.B.s(a), x.B.s(b)
        k = 0.02 * x.B.s(c.adr)
        return c.stop_orders(np.where((lo < A) & (x.c < A + k), A + k, nan), np.where((hi > B_) & (x.c > B_ - k), B_ - k, nan), lo - c.k, hi + c.k)
    a0, b0 = c.p(np.where(al >= 2, lo20, nan)), c.p(np.where(ah >= 2, hi20, nan))
    u, d = (M.dl < a0) & (M.dc <= a0), (M.dh > b0) & (M.dc >= b0)
    a, b = c.p(np.where(u, a0, nan)), c.p(np.where(d, b0, nan))
    lo, hi = low_run(c, x)
    A, B_ = x.B.s(a), x.B.s(b)
    return c.stop_orders(np.where(x.c < A, A, nan), np.where(x.c > B_, B_, nan), np.fmin(lo, x.B.s(c.p(M.dl))) - c.k, np.fmax(hi, x.B.s(c.p(M.dh))) + c.k)


r_("Turtle Soup", "books")(lambda c: turtle_soup(c, False))
r_("Turtle Soup plus one", "books")(lambda c: turtle_soup(c, True))


@r_("Raschke momentum pinball", "books")
def f(c):
    M, x = c.M, c.X(5)
    r = c.p(T.rsi(np.nan_to_num(np.diff(M.dc, prepend=nan)), 3))
    h, l = M.rng(c.d0, c.d0 + 60)
    return c.stop_orders(np.where(r < 30, h, nan), np.where(r > 70, l, nan), l, h, a=c.d0 + 60)


@r_("Raschke ADX gapper", "books")
def f(c):
    M, x = c.M, c.X(5)
    p, m, a = (c.p(z) for z in (T.dmi(M.dh, M.dl, M.dc, 28)[0], T.dmi(M.dh, M.dl, M.dc, 28)[1], T.dmi(M.dh, M.dl, M.dc, 12)[2]))
    pl, ph = c.p(M.dl), c.p(M.dh)
    lo, hi = low_run(c, x)
    return c.stop_orders(np.where((a > 30) & (p > m) & (M.do < pl), pl, nan), np.where((a > 30) & (m > p) & (M.do > ph), ph, nan), lo - c.k, hi + c.k)


@r_("three-day unfilled gap reversal", "books")
def f(c):
    M, x = c.M, c.X(5)
    pl, ph = c.p(M.dl), c.p(M.dh)
    dn_, up = M.dh < pl, M.dl > ph                               # the whole day stayed beyond the gap
    n = M.n
    eL, eS, sL, sS = (np.full(n, nan) for _ in range(4))
    for k in (3, 2, 1):
        q = np.r_[np.zeros(k, bool), dn_[:-k]]
        eL[q], sL[q] = c.p(M.dh, k)[q], c.p(M.dl, k)[q]
        q = np.r_[np.zeros(k, bool), up[:-k]]
        eS[q], sS[q] = c.p(M.dl, k)[q], c.p(M.dh, k)[q]
    return c.stop_orders(eL, eS, sL, sS)


@r_("Williams Oops", "books")
def f(c):
    M, x = c.M, c.X(5)
    pl, ph = c.p(M.dl), c.p(M.dh)
    lo, hi = low_run(c, x)
    return c.stop_orders(np.where(M.do < pl, pl, nan), np.where(M.do > ph, ph, nan), lo - c.k, hi + c.k)


@r_("Williams smash day", "books")
def f(c):
    M = c.M
    u, d = c.p(M.dc < c.p(M.dl)) > 0, c.p(M.dc > c.p(M.dh)) > 0
    pl, ph = c.p(M.dl), c.p(M.dh)
    return c.stop_orders(np.where(u, ph, nan), np.where(d, pl, nan), pl, ph)


@r_("Williams hidden smash day", "books")
def f(c):
    M = c.M
    r = M.dh - M.dl
    u = (M.dc > c.p(M.dc)) & (M.dc < M.dl + 0.25 * r) & (M.dc < M.do)
    d = (M.dc < c.p(M.dc)) & (M.dc > M.dh - 0.25 * r) & (M.dc > M.do)
    pl, ph = c.p(M.dl), c.p(M.dh)
    return c.stop_orders(np.where(c.p(u) > 0, ph, nan), np.where(c.p(d) > 0, pl, nan), pl, ph)


def stretch(c):
    M = c.M
    return c.p(T.sma(np.minimum(M.dh - M.do, M.do - M.dl), 10))


@r_("Crabel opening-range breakout by the stretch", "books")
def f(c):
    s = stretch(c)
    return c.stop_orders(c.M.do + s, c.M.do - s, c.M.do - s, c.M.do + s)


@r_("Crabel stretch breakout after NR7 or an inside day", "books")
def f(c):
    M, s = c.M, stretch(c)
    r = M.dh - M.dl
    q = c.p((r <= T.lowest(r, 7)) | ((M.dh < c.p(M.dh)) & (M.dl > c.p(M.dl)))) > 0
    return c.stop_orders(np.where(q, M.do + s, nan), np.where(q, M.do - s, nan), M.do - s, M.do + s)


def dual_thrust(c, k, n=4):
    M = c.M
    r = c.p(np.maximum(T.highest(M.dh, n) - T.lowest(M.dc, n), T.highest(M.dc, n) - T.lowest(M.dl, n)))
    a, b = M.do + k * r, M.do - k * r
    return c.stop_orders(a, b, b, a, maxtr=3)


r_("Dual Thrust 0.5", "books")(lambda c: dual_thrust(c, 0.5))
r_("Dual Thrust 0.7", "books")(lambda c: dual_thrust(c, 0.7))
r_("Dual Thrust 0.3", "books")(lambda c: dual_thrust(c, 0.3))


def r_breaker(c):
    M = c.M
    h, l, p = c.p(M.dh), c.p(M.dl), c.p(M.dc)
    ss, bs = h + 0.35 * (p - l), l - 0.35 * (h - p)
    se, be = 1.07 / 2 * (h + l) - 0.07 * l, 1.07 / 2 * (h + l) - 0.07 * h
    return ss, bs, se, be, ss + 0.25 * (ss - bs), bs - 0.25 * (ss - bs)


@r_("R-Breaker: trend side", "books")
def f(c):
    ss, bs, se, be, bb, sb = r_breaker(c)
    return c.stop_orders(bb, sb, ss, bs)


@r_("R-Breaker: reversal side", "books")
def f(c):
    x = c.X(5)
    ss, bs, se, be, bb, sb = (c.X(5).B.s(z) for z in r_breaker(c))
    lo, hi = low_run(c, x)
    return c.stop_orders(np.where((lo < bs) & (x.c < be), be, nan), np.where((hi > ss) & (x.c > se), se, nan), lo - c.k, hi + c.k)


@r_("Pruitt Super Combo breakout (0.3 / 0.6 ATR)", "books")
def f(c):
    M = c.M
    a = c.p(day_atr(c, 10))
    e = c.p(M.dc) <= c.p(M.dc, 2)
    return c.stop_orders(M.do + np.where(e, 0.3, 0.6) * a, M.do - np.where(e, 0.6, 0.3) * a, M.do - 0.1 * a, M.do + 0.1 * a)


@r_("Pruitt Thermostat, choppy mode", "books")
def f(c):
    M = c.M
    q = c.p(100 * np.abs(M.dc - c.p(M.dc, 29)) / (T.highest(M.dh, 30) - T.lowest(M.dl, 30)))
    a = c.p(day_atr(c, 10))
    key = c.p((M.dh + M.dl + M.dc) / 3)
    e = c.p(M.dc) > key                                         # closed over the key price: selling is easier
    u, d = np.where(e, 0.75, 0.5) * a, np.where(e, 0.5, 0.75) * a
    t = q < 20
    return c.stop_orders(np.where(t, M.do + u, nan), np.where(t, M.do - d, nan), M.do + u - 0.75 * a, M.do - d + 0.75 * a)


def hans(c, a, b):
    M = c.M
    hi, lo = M.rng(minute(a), minute(b))
    k = 0.05 * c.adr
    s = 0.5 * c.adr
    return c.stop_orders(hi + k, lo - k, hi + k - s, lo - k + s, a=minute(b), b=minute("15:00"), tL=hi + k + 0.8 * c.adr, tS=lo - k - 0.8 * c.adr, jx=minute("16:35"))


r_("Hans123, first window (00:00-04:00)", "books")(lambda c: hans(c, "00:00", "04:00"))
r_("Hans123, second window (04:00-08:00)", "books")(lambda c: hans(c, "04:00", "08:00"))


@r_("Cooper 180s", "books")
def f(c):
    M = c.M
    r = np.maximum(M.dh - M.dl, 1e-12)
    q = (M.dc - M.dl) / r
    m1, m2 = T.sma(M.dc, 10), T.sma(M.dc, 50)
    u = (c.p(q) <= 0.25) & (q >= 0.75) & (M.dc > m1) & (M.dc > m2)
    d = (c.p(q) >= 0.75) & (q <= 0.25) & (M.dc < m1) & (M.dc < m2)
    ph, pl = c.p(M.dh), c.p(M.dl)
    s = 0.25 * c.adr
    return c.stop_orders(np.where(c.p(u) > 0, ph, nan), np.where(c.p(d) > 0, pl, nan), ph - s, pl + s)


@r_("Cooper expansion breakout", "books")
def f(c):
    M = c.M
    r = M.dh - M.dl
    w = r >= T.highest(r, 9)
    u, d = w & (M.dh >= T.highest(M.dh, 42)), w & (M.dl <= T.lowest(M.dl, 42))
    ph, pl = c.p(M.dh), c.p(M.dl)
    s = 0.25 * c.adr
    return c.stop_orders(np.where(c.p(u) > 0, ph, nan), np.where(c.p(d) > 0, pl, nan), ph - s, pl + s)


def adx_days(c, u, d):
    M = c.M
    p, m, a = T.dmi(M.dh, M.dl, M.dc, 14)
    ph, pl = c.p(M.dh), c.p(M.dl)
    s = 0.25 * c.adr
    return c.stop_orders(np.where(c.p(u & (a > 30) & (p > m)) > 0, ph, nan), np.where(c.p(d & (a > 30) & (m > p)) > 0, pl, nan), ph - s, pl + s)


@r_("Cooper 1-2-3-4 pullback", "books")
def f(c):
    M = c.M
    ll = (M.dl < c.p(M.dl)) | ((M.dl >= c.p(M.dl)) & (M.dh <= c.p(M.dh)))
    hh = (M.dh > c.p(M.dh)) | ((M.dl >= c.p(M.dl)) & (M.dh <= c.p(M.dh)))
    return adx_days(c, ll & T.lagb(ll) & T.lagb(ll, 2), hh & T.lagb(hh) & T.lagb(hh, 2))


@r_("Cooper boomer (two inside days)", "books")
def f(c):
    M = c.M
    i = (M.dl >= c.p(M.dl)) & (M.dh <= c.p(M.dh))
    return adx_days(c, i & T.lagb(i), i & T.lagb(i))


@r_("Cooper Gilligan's island / lizard", "books")
def f(c):
    M = c.M
    r = np.maximum(M.dh - M.dl, 1e-12)
    q, o = (M.dc - M.dl) / r, (M.do - M.dl) / r
    g1 = (M.do < c.p(M.dl)) & (M.dl <= T.lowest(M.dl, 42)) & (q >= 0.5) & (M.dc >= M.do)
    g2 = (M.do > c.p(M.dh)) & (M.dh >= T.highest(M.dh, 42)) & (q <= 0.5) & (M.dc <= M.do)
    l1, l2 = (q >= 0.75) & (o >= 0.75) & (M.dl <= T.lowest(M.dl, 10)), (q <= 0.25) & (o <= 0.25) & (M.dh >= T.highest(M.dh, 10))
    ph, pl = c.p(M.dh), c.p(M.dl)
    s = 0.25 * c.adr
    return c.stop_orders(np.where(c.p(g1 | l1) > 0, ph, nan), np.where(c.p(g2 | l2) > 0, pl, nan), ph - s, pl + s)


@r_("Kevin Davey euro night", "books")
def f(c):
    x = c.X(15)
    a = x.atr(60)
    q = (x.B.t1 <= minute("04:00"))
    lo, hi = T.sma(x.h, 9) - 2.5 * a, T.sma(x.l, 9) + 2.5 * a
    return run(x.B, np.where(q, lo, nan), np.where(q, hi, nan), etype=1, life=15, sL=lo - 3 * a, sS=hi + 3 * a, w=("18:15", "04:00"), jx="07:00", maxtr=2)


@r_("Hikkake on daily bars", "books")
def f(c):
    M = c.M
    i = (M.dh < c.p(M.dh)) & (M.dl > c.p(M.dl))
    up, dn_ = (M.dh > c.p(M.dh)) & (M.dl > c.p(M.dl)), (M.dh < c.p(M.dh)) & (M.dl < c.p(M.dl))
    eL, eS, sL, sS = (np.full(M.n, nan) for _ in range(4))
    for k in (3, 2, 1):                                         # false break k sessions ago, inside day the session before
        a, b = c.p(i, k + 1) > 0, c.p(dn_, k) > 0
        q = a & b
        eL[q], sL[q] = c.p(M.dh, k + 1)[q], c.p(M.dl, k)[q]
        q = a & (c.p(up, k) > 0)
        eS[q], sS[q] = c.p(M.dl, k + 1)[q], c.p(M.dh, k)[q]
    return c.stop_orders(eL, eS, sL, sS)


@r_("previous day's high/low breakout", "books")
def f(c):
    ph, pl = c.p(c.M.dh), c.p(c.M.dl)
    s = 0.35 * c.adr
    return c.stop_orders(ph, pl, ph - s, pl + s)


@r_("previous full session's high/low breakout, all hours", "books")
def f(c):
    ph, pl = c.p(c.M.fh), c.p(c.M.fl)
    s = 0.35 * c.adr
    return c.stop_orders(ph, pl, ph - s, pl + s, a=15, b=minute("15:30"), jx=minute("16:35"))


@r_("Unger: close beyond the open by 0.3 ATR after a counter bar", "books")
def f(c):
    x = c.X(15)
    o, k = x.B.at(c.d0), 0.3 * x.B.s(c.adr)
    u, d = (x.c > o + k) & (L_(x.c) < L_(x.o)), (x.c < o - k) & (L_(x.c) > L_(x.o))
    q = c.day(x)
    return c.market(u & q, d & q, x, x.c - 0.4 * x.B.s(c.adr), x.c + 0.4 * x.B.s(c.adr))


@r_("Unger: 20-bar high, then a pullback to the middle", "books")
def f(c):
    x = c.X(15)
    a, b = T.since(x.h >= x.hh(20)), T.since(x.l <= x.ll(20))
    m = (x.hh(20) + x.ll(20)) / 2
    q = c.day(x)
    s = 0.4 * x.B.s(c.adr)
    return run(x.B, np.where(q & (a <= 3) & (a < b), m, nan), np.where(q & (b <= 3) & (b < a), m, nan), etype=1, life=60, sL=m - s, sS=m + s,
               w=(c.d0, c.d1 - 30), jx=c.end, maxtr=1)


@r_("wtpy: ATR channel around the open", "books")
def f(c):
    a = 0.4 * c.p(day_atr(c, 20))
    return c.stop_orders(c.M.do + a, c.M.do - a, c.M.do, c.M.do)


@r_("Sky Garden: gap open, then the first bar's break", "books")
def f(c):
    M = c.M
    h, l = M.rng(c.d0, c.d0 + 15)
    k = 0.15 * c.adr
    u, d = M.do > c.p(M.dc) + k, M.do < c.p(M.dc) - k
    return c.stop_orders(np.where(u, h, nan), np.where(d, l, nan), l, h, a=c.d0 + 15)


# ================================================================================================ pivots and day levels
def pivots(c, kind):
    M = c.M
    h, l, p, o = c.p(M.fh), c.p(M.fl), c.p(M.fc), M.fo
    r = h - l
    if kind == "floor":
        P = (h + l + p) / 3
        return P, 2 * P - l, 2 * P - h, P + r, P - r
    if kind == "Fibonacci":
        P = (h + l + p) / 3
        return P, P + 0.382 * r, P - 0.382 * r, P + 0.618 * r, P - 0.618 * r
    if kind == "Woodie":
        P = (h + l + 2 * o) / 4
        return P, 2 * P - l, 2 * P - h, P + r, P - r
    if kind == "Camarilla":
        return p, p + r * 1.1 / 4, p - r * 1.1 / 4, p + r * 1.1 / 2, p - r * 1.1 / 2
    X_ = np.where(p < c.p(M.fo), h + 2 * l + p, np.where(p > c.p(M.fo), 2 * h + l + p, h + l + 2 * p))      # DeMark
    return X_ / 4, X_ / 2 - l, X_ / 2 - h, X_ / 2 - l + 0.3 * r, X_ / 2 - h - 0.3 * r


def piv_fade(c, kind):
    P, r1, s1, r2, s2 = pivots(c, kind)
    x = c.X(5)
    q = c.day(x, 60)
    f = lambda v: np.where(q, x.B.s(v), nan)
    return run(x.B, np.where(x.c > x.B.s(s1), f(s1), nan), np.where(x.c < x.B.s(r1), f(r1), nan), etype=1, life=5, sL=x.B.s(s2), sS=x.B.s(r2), tL=x.B.s(P), tS=x.B.s(P),
               w=(c.d0, c.d1 - 60), jx=c.end, maxtr=2)


def piv_break(c, kind):
    P, r1, s1, r2, s2 = pivots(c, kind)
    return c.stop_orders(np.where(c.M.do < r2, r2, nan), np.where(c.M.do > s2, s2, nan), r1, s1)


for _k in ("floor", "Fibonacci", "Woodie", "Camarilla", "DeMark"):
    r_(f"{_k} pivots: fade the first level", "pivots and levels")(lambda c, k=_k: piv_fade(c, k))
    r_(f"{_k} pivots: break of the second level", "pivots and levels")(lambda c, k=_k: piv_break(c, k))


@r_("central pivot range: narrow range, breakout", "pivots and levels")
def f(c):
    M, x = c.M, c.X(5)
    P = (M.fh + M.fl + M.fc) / 3
    b = (M.fh + M.fl) / 2
    t = 2 * P - b
    w = np.abs(t - b) / c.adr
    q = c.p(w <= T.sma(np.nan_to_num(w), 20) * 0.5) > 0
    hi, lo = c.p(np.maximum(t, b)), c.p(np.minimum(t, b))
    y = c.at(x, c.d0 + 15)
    return c.market(y & x.B.s(q) & (x.c > x.B.s(hi)), y & x.B.s(q) & (x.c < x.B.s(lo)), x, x.B.s(lo), x.B.s(hi))


@r_("above or below the pivot at the open, all day", "pivots and levels")
def f(c):
    P = pivots(c, "floor")[0]
    return win(c.M, np.sign(c.M.do - P), c.d0, c.end)


def sweep_back(c, hi, lo, a=None, b=None, jx=None, target="other", tf=5, x=None):
    """the level is taken and a bar closes back inside: in against the sweep, stop beyond its extreme, target the other level or 2R"""
    x = c.X(tf)
    a, b = c.d0 if a is None else a, c.d1 - 60 if b is None else b
    H, L = (x.B.s(z) if len(z) == c.M.n else z for z in (hi, lo))
    rl, rh = x.B.cummin(x.l, a, NM), x.B.cummax(x.h, a, NM)
    q = (x.B.t1 > a) & (x.B.t1 <= b)
    u, d = q & (rl < L) & cross_in(x, L) & (x.c < H), q & (rh > H) & cross_in(x, H, False) & (x.c > L)
    k = dict(tL=H, tS=L) if target == "other" else dict(rr=2.0)
    return run(x.B, u, d, sL=rl - c.k, sS=rh + c.k, w=(a, b + tf), jx=c.end if jx is None else jx, maxtr=1, **k)


r_("previous day's high/low swept and lost (Turtle Soup, ICT)", "pivots and levels")(lambda c: sweep_back(c, c.p(c.M.dh), c.p(c.M.dl)))
r_("previous day's high/low swept, 2R", "pivots and levels")(lambda c: sweep_back(c, c.p(c.M.dh), c.p(c.M.dl), target="2R"))
r_("previous full session swept, all hours, 2R", "pivots and levels")(lambda c: sweep_back(c, c.p(c.M.fh), c.p(c.M.fl), a=0, b=minute("15:00"), jx=minute("16:35"), target="2R"))


def week_levels(c):
    """high, low and close of the last finished week (and the first session of each week)"""
    M = c.M
    wk = (M.days + 3) // 7
    first = np.r_[True, wk[1:] != wk[:-1]]
    h, l, e = (np.full(M.n, nan) for _ in range(3))
    s = 0
    ph = pl = pe = nan
    for i in range(M.n):
        if first[i] and i:
            ph, pl, pe = M.fh[s:i].max(), M.fl[s:i].min(), M.fc[i - 1]
            s = i
        h[i], l[i], e[i] = ph, pl, pe
    return h, l, e, first


r_("previous week's high/low swept, 2R", "pivots and levels")(lambda c: sweep_back(c, week_levels(c)[0], week_levels(c)[1], target="2R"))
r_("previous week's high/low breakout", "pivots and levels")(
    lambda c: (lambda w: c.stop_orders(np.where(c.M.do < w[0], w[0], nan), np.where(c.M.do > w[1], w[1], nan), w[0] - 0.35 * c.adr, w[1] + 0.35 * c.adr))(week_levels(c)))


@r_("break and retest of the previous day's high/low", "pivots and levels")
def f(c):
    x = c.X(5)
    H, L = x.B.s(c.p(c.M.dh)), x.B.s(c.p(c.M.dl))
    a, b = x.B.cummax(np.where(x.c > H + 0.05 * x.B.s(c.adr), 1.0, 0.0), c.d0, NM) > 0, x.B.cummax(np.where(x.c < L - 0.05 * x.B.s(c.adr), 1.0, 0.0), c.d0, NM) > 0
    q = c.day(x, 60)
    s = 0.15 * x.B.s(c.adr)
    return run(x.B, np.where(q & a & (x.c > H), H, nan), np.where(q & b & (x.c < L), L, nan), etype=1, life=5, sL=H - s, sS=L + s, rr=2.0, w=(c.d0, c.d1 - 60), jx=c.end, maxtr=1)


# ================================================================================================ ICT and session play
@r_("Judas swing: London sweeps Asia, back through", "ICT and sessions")
def f(c):
    M, x = c.M, c.X(5)
    hi, lo = M.rng(minute("20:00"), minute("00:00"))
    return sweep_back(c, hi, lo, a=minute("02:00"), b=minute("05:00"), jx=minute("11:00"))


@r_("Judas swing: New York sweeps the pre-market range", "ICT and sessions")
def f(c):
    hi, lo = c.M.rng(minute("07:00"), minute("09:30"))
    return sweep_back(c, hi, lo, a=minute("09:30"), b=minute("10:30"), jx=minute("15:55"))


@r_("London range swept at the New York open", "ICT and sessions")
def f(c):
    hi, lo = c.M.rng(minute("02:00"), minute("05:00"))
    return sweep_back(c, hi, lo, a=minute("09:30"), b=minute("11:30"), jx=minute("15:55"))


@r_("Asian range swept, back through, 2R", "ICT and sessions")
def f(c):
    hi, lo = c.M.rng(minute("20:00"), minute("00:00"))
    return sweep_back(c, hi, lo, a=minute("00:00"), b=minute("11:00"), jx=minute("15:55"), target="2R")


@r_("lunch range swept in the afternoon", "ICT and sessions")
def f(c):
    hi, lo = c.M.rng(minute("12:00"), minute("13:00"))
    return sweep_back(c, hi, lo, a=minute("13:00"), b=minute("15:00"), jx=minute("15:55"))


@r_("midnight open: back toward it from the open", "ICT and sessions")
def f(c):
    M, x = c.M, c.X(5)
    m = M.O[:, 360]
    d = m - M.do
    q = c.at(x, c.d0)
    k = np.abs(d) > 0.05 * c.adr
    return c.market(q & x.B.s(k & (d > 0)), q & x.B.s(k & (d < 0)), x, x.B.s(M.do - np.abs(d)), x.B.s(M.do + np.abs(d)), tL=x.B.s(m), tS=x.B.s(m), a=c.d0 - 5)


@r_("midnight open as the day's bias", "ICT and sessions")
def f(c):
    return win(c.M, np.sign(c.M.do - c.M.O[:, 360]), c.d0, c.end)


@r_("power of three: London took one side of Asia, New York goes the other way", "ICT and sessions")
def f(c):
    M = c.M
    hi, lo = M.rng(minute("20:00"), minute("00:00"))
    h, l = M.rng(minute("02:00"), minute("05:00"))
    u, d = (l < lo) & (h <= hi), (h > hi) & (l >= lo)
    return win(M, u * 1.0 - d * 1.0, "09:30", "15:55")


@r_("quarterly theory: London quarter's sweep reversed 06:00-12:00", "ICT and sessions")
def f(c):
    M = c.M
    hi, lo = M.rng(0, 360)
    h, l = M.rng(360, 720)
    u, d = (l < lo) & (h <= hi), (h > hi) & (l >= lo)
    return win(M, u * 1.0 - d * 1.0, 720, 1080)


def crt(c, a):
    """four-hour candle range: the next four hours sweep one side of candle [a, a+240) and close back inside on 15 minutes"""
    hi, lo = c.M.rng(a, a + 240)
    return sweep_back(c, hi, lo, a=a + 240, b=a + 420, jx=min(a + 480, minute("16:35")), tf=15)


r_("candle range theory: 1 am four-hour candle", "ICT and sessions")(lambda c: crt(c, minute("01:00")))
r_("candle range theory: 5 am four-hour candle", "ICT and sessions")(lambda c: crt(c, minute("05:00")))


@r_("new week opening gap fills", "ICT and sessions")
def f(c):
    M, x = c.M, c.X(5)
    p = c.p(M.fc)
    first = week_levels(c)[3]
    d = p - M.fo
    k = first & (np.abs(d) > 0.05 * c.adr)
    q = c.at(x, 5)
    return run(x.B, q & x.B.s(k & (d > 0)), q & x.B.s(k & (d < 0)), tL=x.B.s(p), tS=x.B.s(p), w=(0, 30), jx=minute("16:35"), maxtr=1)


@r_("new day opening gap fills", "ICT and sessions")
def f(c):
    M, x = c.M, c.X(5)
    p = c.p(M.fc)
    first = week_levels(c)[3]
    d = p - M.fo
    k = ~first & (np.abs(d) > 0.02 * c.adr)
    q = c.at(x, 5)
    return run(x.B, q & x.B.s(k & (d > 0)), q & x.B.s(k & (d < 0)), tL=x.B.s(p), tS=x.B.s(p), w=(0, 30), jx=minute("16:35"), maxtr=1)


@r_("first presented gap after the open, 2R", "ICT and sessions")
def f(c):
    x = c.X(1)
    u, d = gaps(x)
    q = (x.B.t1 > c.d0 + 2) & (x.B.t1 <= c.d0 + 30)
    k = 0.01 * x.B.s(c.adr)
    a = q & (u & (x.l - L_(x.h, 2) > k) | d & (L_(x.l, 2) - x.h > k))
    one = a & (x.B.cummax(np.where(T.lagb(a), 1.0, 0.0), c.d0 + 2, NM) < 1)
    return run(x.B, np.where(one & u, x.l, nan), np.where(one & d, x.h, nan), etype=1, life=120, sL=L_(x.h, 2) - k, sS=L_(x.l, 2) + k, rr=2.0,
               w=(c.d0, c.d1 - 60), jx=c.end, maxtr=1)


@r_("inversion gap: a gap that is closed through, 2R", "ICT and sessions")
def f(c):
    from r59_yt import open_gap
    x = c.X(5)
    bt, bb, st, sb = open_gap(x, 40)
    q = c.day(x, 60)
    # a bearish gap closed above its top turns long; the kernel drops a gap on the bar that closes through it, so look one bar back
    pt, pb, qt, qb = (T.lag(z) for z in (st, sb, bt, bb))
    return c.market(q & (x.c > pt) & (L_(x.c) <= pt), q & (x.c < qb) & (L_(x.c) >= qb), x, pb - c.k, qt + c.k, rr=2.0, maxtr=2)


@r_("breaker: sweep, break of structure, retest, 2R", "ICT and sessions")
def f(c):
    x = c.X(5)
    _, _, h, l, h1, l1 = x.swings()
    a, b = T.since((x.l < l1) & np.isfinite(l1)), T.since((x.h > h1) & np.isfinite(h1))
    u, d = choch(x)
    q = c.day(x, 60)
    return run(x.B, np.where(q & u & (a <= 24), h, nan), np.where(q & d & (b <= 24), l, nan), etype=1, life=60, sL=x.ll(24) - c.k, sS=x.hh(24) + c.k, rr=2.0,
               w=(c.d0, c.d1 - 60), jx=c.end, maxtr=2)


@r_("ICT macros: sweep inside the window, reversal", "ICT and sessions")
def f(c):
    x = c.X(1)
    q = np.zeros(x.n, bool)
    for a, b in (("09:50", "10:10"), ("10:50", "11:10"), ("13:10", "13:40"), ("15:15", "15:35")):
        q |= t_in(x, a, b)
    hh, ll = L_(x.hh(20)), L_(x.ll(20))
    return run(x.B, q & (x.l < ll) & (x.c > ll), q & (x.h > hh) & (x.c < hh), sL=x.l - 0.03 * x.B.s(c.adr), sS=x.h + 0.03 * x.B.s(c.adr), mh=20,
               w=("09:50", "15:40"), jx="15:55")


@r_("New York open: 15-minute candle's false break (one-candle strategy)", "ICT and sessions")
def f(c):
    x = c.X(5)
    hi, lo = x.B.rng(c.d0, c.d0 + 15)
    return false_break(x, hi, lo, 2.0, dict(w=(c.d0 + 15, c.d1 - 60), jx=c.end))


@r_("Asian range fade in the Asian session", "ICT and sessions")
def f(c):
    x = c.X(5)
    hi, lo = x.B.rng(0, minute("20:00"))
    q = (x.B.t1 >= minute("20:00")) & (x.B.t1 <= minute("01:00"))
    r = hi - lo
    return run(x.B, np.where(q, lo, nan), np.where(q, hi, nan), etype=1, life=5, sL=lo - r, sS=hi + r, tL=(hi + lo) / 2, tS=(hi + lo) / 2, w=("20:00", "01:00"), jx="03:00", maxtr=2)


@r_("London close reversal: fade the morning from 11:00", "ICT and sessions")
def f(c):
    M = c.M
    d = M.O[:, minute("11:00")] - M.O[:, minute("03:00")]
    return win(M, np.where(np.abs(d) > 0.4 * c.adr, -np.sign(d), 0), "11:00", "15:00")


@r_("London 03:00-04:00 range breakout", "ICT and sessions")
def f(c):
    h, l = c.M.rng(minute("03:00"), minute("04:00"))
    return c.stop_orders(h, l, l, h, a=minute("04:00"), b=minute("08:00"), jx=minute("11:00"))


# ================================================================================================ first hour, opening range, gaps (Edgeful and others)
def ib(c, a, b):
    """range [a, b), which extreme came first, the close of it"""
    M = c.M
    h, l = M.rng(a, b)
    ih, il = M.H[:, a:b].argmax(axis=1), M.L[:, a:b].argmin(axis=1)
    return h, l, np.where(il < ih, 1.0, np.where(ih < il, -1.0, 0.0)), M.C[:, b - 1]


@r_("first hour by rejection: toward the later extreme, to the close", "first hour and gaps")
def f(c):
    h, l, s, e = ib(c, c.d0, c.d0 + 60)
    return win(c.M, s, c.d0 + 60, c.end)


@r_("first hour by rejection: break of that side only", "first hour and gaps")
def f(c):
    h, l, s, e = ib(c, c.d0, c.d0 + 60)
    return c.stop_orders(np.where(s > 0, h, nan), np.where(s < 0, l, nan), (h + l) / 2, (h + l) / 2, a=c.d0 + 60)


@r_("IB75: quarter pullback after a close near the first extreme (Dan Cooke)", "first hour and gaps")
def f(c):
    M, x = c.M, c.X(5)
    h, l, s, e = ib(c, c.d0, c.d0 + 60)
    r = h - l
    u, d = (s < 0) & (e >= h - 0.25 * r), (s > 0) & (e <= l + 0.25 * r)
    w = x.vwap(0)
    q = c.at(x, c.d0 + 60)
    a, b = x.B.s(h - 0.25 * r), x.B.s(l + 0.25 * r)
    return run(x.B, np.where(q & x.B.s(u) & (w < a), a, nan), np.where(q & x.B.s(d) & (w > b), b, nan), etype=1, life=120, sL=x.B.s(h - 0.55 * r), sS=x.B.s(l + 0.55 * r),
               tL=x.B.s(h), tS=x.B.s(l), w=(c.d0 + 60, c.d1 - 60), jx=c.end, maxtr=1)


@r_("first hour closes in its outer quarter: with it to the close", "first hour and gaps")
def f(c):
    h, l, s, e = ib(c, c.d0, c.d0 + 60)
    q = (e - l) / np.maximum(h - l, 1e-12)
    return win(c.M, (q >= 0.75) * 1.0 - (q <= 0.25) * 1.0, c.d0 + 60, c.end)


@r_("first hour's direction, held to the close", "first hour and gaps")
def f(c):
    return win(c.M, np.sign(c.M.C[:, c.d0 + 59] - c.M.do), c.d0 + 60, c.end)


@r_("first hour breakout, both sides, stop at the middle", "first hour and gaps")
def f(c):
    h, l = c.M.rng(c.d0, c.d0 + 60)
    return c.stop_orders(h, l, (h + l) / 2, (h + l) / 2, a=c.d0 + 60)


@r_("first hour breakout, half-range target, 60% stop (gold algo)", "first hour and gaps")
def f(c):
    h, l = c.M.rng(minute("09:30"), minute("10:30"))
    r = h - l
    return c.stop_orders(h, l, h - 0.6 * r, l + 0.6 * r, a=minute("10:30"), b=minute("15:00"), jx=minute("15:55"), tL=h + 0.5 * r, tS=l - 0.5 * r)


@r_("first hour false break, back to the other side", "first hour and gaps")
def f(c):
    x = c.X(5)
    hi, lo = x.B.rng(c.d0, c.d0 + 60)
    return false_break(x, hi, lo, 2.0, dict(w=(c.d0 + 60, c.d1 - 60), jx=c.end))


@r_("afternoon IB 14:00-15:00 by rejection", "first hour and gaps")
def f(c):
    h, l, s, e = ib(c, minute("14:00"), minute("15:00"))
    return win(c.M, s, "15:00", "15:55")


@r_("5-minute ORB, half-range target, stop at the other side", "first hour and gaps")
def f(c):
    h, l = c.M.rng(c.d0, c.d0 + 5)
    r = h - l
    q = r < 0.55 * c.adr
    return c.stop_orders(np.where(q, h, nan), np.where(q, l, nan), l, h, a=c.d0 + 5, tL=h + 0.5 * r, tS=l - 0.5 * r)


for _n in (5, 15, 30, 60):
    r_(f"{_n}-minute ORB to the close, stop at the other side", "first hour and gaps")(
        lambda c, n=_n: (lambda z: c.stop_orders(z[0], z[1], z[1], z[0], a=c.d0 + n))(c.M.rng(c.d0, c.d0 + n)))


@r_("first 5-minute candle's direction, to the close (Zarattini)", "first hour and gaps")
def f(c):
    M, x = c.M, c.X(5)
    q = c.at(x, c.d0 + 5)
    return c.market(q & (x.c > x.o), q & (x.c < x.o), x, x.l, x.h, a=c.d0)


@r_("first 15 minutes' colour, held to the close", "first hour and gaps")
def f(c):
    return win(c.M, np.sign(c.M.C[:, c.d0 + 14] - c.M.do), c.d0 + 15, c.end)


@r_("first 15 minutes and noon agree: hold to the close", "first hour and gaps")
def f(c):
    M = c.M
    m = (c.d0 + c.d1) // 2 - 45
    a, b = np.sign(M.C[:, c.d0 + 14] - M.do), np.sign(M.C[:, m - 1] - M.do)
    return win(M, np.where(a == b, a, 0), m, c.end)


@r_("London session's colour, New York 11:00 to the close", "first hour and gaps")
def f(c):
    M = c.M
    return win(M, np.sign(M.C[:, minute("08:00") - 1] - M.O[:, minute("03:00")]), "11:00", "15:55")


@r_("overnight move's direction, open to close", "first hour and gaps")
def f(c):
    return win(c.M, np.sign(c.M.do - c.M.fo), c.d0, c.end)


@r_("open outside yesterday's range: back to it", "first hour and gaps")
def f(c):
    M, x = c.M, c.X(5)
    ph, pl = c.p(M.dh), c.p(M.dl)
    q = c.at(x, c.d0)
    s = 0.35 * x.B.s(c.adr)
    u, d = M.do < pl, M.do > ph
    return c.market(q & x.B.s(u), q & x.B.s(d), x, x.B.s(M.do) - s, x.B.s(M.do) + s, tL=x.B.s(pl), tS=x.B.s(ph), a=c.d0 - 5)


@r_("open outside yesterday's range: with it to the close", "first hour and gaps")
def f(c):
    M = c.M
    ph, pl = c.p(M.dh), c.p(M.dl)
    return win(M, (M.do > ph) * 1.0 - (M.do < pl) * 1.0, c.d0, c.end)


def gap_fade(c, lo, hi, stop):
    M, x = c.M, c.X(5)
    p = c.p(M.dc)
    d = p - M.do
    k = (np.abs(d) >= lo * c.adr) & (np.abs(d) < hi * c.adr)
    q = c.at(x, c.d0)
    s = None if stop is None else x.B.s(stop * np.abs(d))
    return c.market(q & x.B.s(k & (d > 0)), q & x.B.s(k & (d < 0)), x, None if s is None else x.B.s(M.do) - s, None if s is None else x.B.s(M.do) + s,
                    tL=x.B.s(p), tS=x.B.s(p), a=c.d0 - 5)


r_("small gap fade to yesterday's close, no stop", "first hour and gaps")(lambda c: gap_fade(c, 0.05, 0.4, None))
r_("small gap fade, stop one gap away", "first hour and gaps")(lambda c: gap_fade(c, 0.05, 0.4, 1.0))
r_("large gap fade, stop half a gap away", "first hour and gaps")(lambda c: gap_fade(c, 0.4, 9.0, 0.5))
r_("large gap and go, open to close", "first hour and gaps")(lambda c: win(c.M, np.where(np.abs(c.M.do - c.p(c.M.dc)) > 0.5 * c.adr, np.sign(c.M.do - c.p(c.M.dc)), 0), c.d0, c.end))


@r_("three aligned reversals: midnight open, outside open, gap (Edgeful)", "first hour and gaps")
def f(c):
    M, x = c.M, c.X(5)
    m, ph, pl, p = M.O[:, 360], c.p(M.dh), c.p(M.dl), c.p(M.dc)
    u, d = (M.do < m) & (M.do < pl) & (M.do < p), (M.do > m) & (M.do > ph) & (M.do > p)
    q = c.at(x, c.d0)
    s = 0.35 * x.B.s(c.adr)
    return c.market(q & x.B.s(u), q & x.B.s(d), x, x.B.s(M.do) - s, x.B.s(M.do) + s, tL=x.B.s(np.fmax(m, pl)), tS=x.B.s(np.fmin(m, ph)), a=c.d0 - 5)


def double_break(c, a):
    M, x = c.M, c.X(5)
    a = minute(a)
    h, l = M.rng(a, a + 15)
    H, L = x.B.s(h), x.B.s(l)
    q = (x.B.t1 > a + 15) & (x.B.t1 <= a + 240)
    r = H - L
    # after the first close outside, a limit is not needed: go against the break, target the other side, stop one range away
    return run(x.B, q & cross_in(x, L, False), q & cross_in(x, H), sL=L - r, sS=H + r, tL=H, tS=L, w=(a + 15, a + 245), jx=min(a + 360, minute("16:35")), maxtr=1)


r_("05:45 range: fade the first break", "first hour and gaps")(lambda c: double_break(c, "05:45"))
r_("11:15 range: fade the first break", "first hour and gaps")(lambda c: double_break(c, "11:15"))
for _t, _a, _b, _e in (("05:45", "06:00", "09:00", "11:00"), ("11:15", "11:30", "14:00", "15:55")):
    r_(f"{_t} 15-minute range breakout", "first hour and gaps")(
        lambda c, t=_t, a=_a, b=_b, e=_e: (lambda z: c.stop_orders(z[0], z[1], z[1], z[0], a=minute(a), b=minute(b), jx=minute(e)))(c.M.rng(minute(t), minute(a))))


def engulf_rr(c, tf, rr):
    x = c.X(tf)
    u, d = engulf(x)
    q = c.day(x)
    return c.market(u & q, d & q, x, x.l - c.k, x.h + c.k, rr=rr, maxtr=99)


for _tf in (5, 15):
    for _r in (0.5, 2.0):
        r_(f"engulfing {_tf}-minute, day session, {_r:g}R", "first hour and gaps")(lambda c, t=_tf, r=_r: engulf_rr(c, t, r))


# ================================================================================================ papers and Quantified Strategies, intraday
@r_("noise area (Zarattini, Aziz, Barbon)", "papers")
def f(c):
    M, x = c.M, c.X(5)
    o = M.do
    mv = np.abs(M.C[:, :] / o[:, None] - 1)
    cs_ = np.vstack([np.zeros((1, NM)), np.cumsum(mv, axis=0)])
    sg = np.full((M.n, NM), nan)
    sg[14:] = (cs_[14:-1] - cs_[:-15]) / 14
    s = sg[x.B.I, np.minimum(x.B.t1 - 1, NM - 1)]
    p = c.p(M.dc)
    ub, lb = x.B.s(np.fmax(o, p)) * (1 + s), x.B.s(np.fmin(o, p)) * (1 - s)
    w = x.vwap(c.d0)
    k = (x.B.t1 > c.d0) & ((x.B.t1 - c.d0) % 30 == 0)
    return c.market(k & (x.c > ub), k & (x.c < lb), x, xL=k & (x.c < np.fmax(ub, w)), xS=k & (x.c > np.fmin(lb, w)), rev=True, maxtr=20)


@r_("first half-hour predicts the last half-hour (Gao et al.)", "papers")
def f(c):
    M = c.M
    return win(M, np.sign(M.C[:, c.d0 + 29] - c.p(M.dc)), c.d1 - 30, c.d1 - 1)


@r_("the day so far predicts the last half-hour (Baltussen et al.)", "papers")
def f(c):
    M = c.M
    return win(M, np.sign(M.C[:, c.d1 - 31] - c.p(M.dc)), c.d1 - 30, c.d1 - 1)


@r_("14:30-15:30 direction, held to 16:00", "Quantified Strategies")
def f(c):
    M = c.M
    return win(M, np.sign(M.C[:, minute("15:30") - 1] - M.O[:, minute("14:30")]), "15:30", "15:59")


@r_("yesterday's low or high in its last hour: open to 11:30", "Quantified Strategies")
def f(c):
    M = c.M
    a, b = c.d0, c.d1
    il, ih = M.L[:, a:b].argmin(axis=1), M.H[:, a:b].argmax(axis=1)
    s = (il >= b - a - 60) * 1.0 - (ih >= b - a - 60) * 1.0
    return win(M, c.p(s), c.d0, c.d0 + 120)


@r_("gap down after RSI(5) > 70: 60-minute rebound", "Quantified Strategies")
def f(c):
    M = c.M
    r, a, p = c.p(T.rsi(M.dc, 5)), c.p(day_atr(c, 20)), c.p(M.dc)
    return win(M, ((r > 70) & (M.do < p - 0.2 * a)) * 1.0 - ((r < 30) & (M.do > p + 0.2 * a)) * 1.0, c.d0, c.d0 + 60)


@r_("VWAP rebound: under VWAP by a deviation, out back above it", "Quantified Strategies")
def f(c):
    x = c.X(5)
    w, s = x.vwap(c.d0, True)
    q = c.day(x, 60) & (x.B.t1 >= c.d0 + 30)
    return c.market(q & (x.c < w - 2 * s), q & (x.c > w + 2 * s), x, xL=x.c > w * 1.00025, xS=x.c < w * 0.99975)


def runs_day(c, n):
    M = c.M
    u, d = (M.dh < c.p(M.dh)) & (M.dl < c.p(M.dl)), (M.dh > c.p(M.dh)) & (M.dl > c.p(M.dl))
    a, b = u.copy(), d.copy()
    for k in range(1, n):
        a &= T.lagb(u, k)
        b &= T.lagb(d, k)
    return win(M, c.p(a * 1.0 - b * 1.0), c.d0, c.end)


r_("three days of lower highs and lows: open to close", "Quantified Strategies")(lambda c: runs_day(c, 3))
r_("four days of lower highs and lows: open to close", "Quantified Strategies")(lambda c: runs_day(c, 4))


@r_("big move of the last 15 minutes reversed over the next 30", "papers")
def f(c):
    x = c.X(5)
    m = x.c - L_(x.c, 3)
    k = 0.25 * x.B.s(c.adr)
    q = c.day(x) & (x.B.t1 >= c.d0 + 15)
    return c.market(q & (m < -k), q & (m > k), x, mh=30, maxtr=99)


@r_("big move of the last 15 minutes followed for 30", "papers")
def f(c):
    x = c.X(5)
    m = x.c - L_(x.c, 3)
    k = 0.25 * x.B.s(c.adr)
    q = c.day(x) & (x.B.t1 >= c.d0 + 15)
    return c.market(q & (m > k), q & (m < -k), x, mh=30, maxtr=99)


@r_("day range used up (1 ADR): fade the extreme", "papers")
def f(c):
    x = c.X(5)
    lo, hi = low_run(c, x)
    q = c.day(x, 60) & (hi - lo >= x.B.s(c.adr))
    first = q & ~T.lagb(q)
    return c.market(first & (x.c < (hi + lo) / 2), first & (x.c > (hi + lo) / 2), x, x.c - 0.35 * x.B.s(c.adr), x.c + 0.35 * x.B.s(c.adr))


@r_("trend day at 11:00: outside VWAP and the first hour, to the close", "papers")
def f(c):
    x = c.X(5)
    hi, lo = x.B.rng(c.d0, c.d0 + 60)
    w = x.vwap(c.d0)
    q = c.at(x, c.d0 + 90)
    return c.market(q & (x.c > hi) & (x.c > w), q & (x.c < lo) & (x.c < w), x, w - 0.05 * x.B.s(c.adr), w + 0.05 * x.B.s(c.adr))


def news_bar(c, t, n, follow, k=0.15):
    """a strong first bar at a news time: follow it or fade it for an hour"""
    M = c.M
    a = minute(t)
    d = M.C[:, a + n - 1] - M.O[:, a]
    s = np.where(np.abs(d) > k * c.adr, np.sign(d), 0) * (1 if follow else -1)
    return win(M, s, a + n, min(a + n + 60, minute("16:35")))


for _t in ("08:30", "10:00", "14:00"):
    r_(f"strong first 5 minutes at {_t}: follow for an hour", "papers")(lambda c, t=_t: news_bar(c, t, 5, True))


# ================================================================================================ times of day and calendar (judged on the plain result)
def ck(name):
    return r_(name, "clock")


def every(c, s=1.0):
    return np.full(c.M.n, float(s))


for _h in range(23):
    _a = (18 + _h) % 24
    ck(f"long {_a:02d}:00-{(_a + 1) % 24:02d}:00 every day")(lambda c, h=_h: win(c.M, every(c), h * 60, min(h * 60 + 60, NM)))

ck("long overnight 18:00 to 09:30")(lambda c: win(c.M, every(c), 0, "09:30"))
ck("long the day session")(lambda c: win(c.M, every(c), c.d0, c.end))
ck("long 02:00-03:00 after a down day (New York Fed)")(lambda c: win(c.M, (c.p(c.M.dc - c.M.do) < 0) * 1.0, "02:00", "03:00"))
ck("long 23:30-03:30 after a down day (overnight drift)")(lambda c: win(c.M, (c.p(c.M.dc - c.M.do) < 0) * 1.0, "23:30", "03:30"))
ck("gold pattern: long Asia 18:00-03:00")(lambda c: win(c.M, every(c), 0, "03:00"))
ck("gold pattern: short 03:00 to the 10:00 London fix")(lambda c: win(c.M, every(c, -1), "03:00", "10:00"))
ck("gold pattern: short 08:00-10:00")(lambda c: win(c.M, every(c, -1), "08:00", "10:00"))


def fix(c, hour_uk, pre):
    """the two hours before (after) a fixing given in London time as minutes of the session: short the currency before, long after"""
    M = c.M
    s = uk_shift(M)
    side = -1.0 if pre else 1.0
    a, b = (hour_uk - 120, hour_uk) if pre else (hour_uk, hour_uk + 120)
    r0 = win(M, np.where(s == 0, side, 0), a, b)
    r1 = win(M, np.where(s > 0, side, 0), a + 60, b + 60)
    return tuple(x + y for x, y in zip(r0, r1))


for _n, _t in (("ECB fix 14:15 Frankfurt", "08:15"), ("London fix 16:00", "11:00")):
    ck(f"dollar up in the two hours before the {_n}")(lambda c, t=_t: fix(c, minute(t), True))
    ck(f"dollar down in the two hours after the {_n}")(lambda c, t=_t: fix(c, minute(t), False))


def us_dst(M):
    y = np.zeros(M.n, bool)
    for i in range(M.n):
        d, yr = int(M.days[i]), int(M.year[i])
        a, b = dn(f"{yr}-03-01"), dn(f"{yr}-11-01")
        s = a + (6 - (a + 3) % 7) % 7 + 7
        e = b + (6 - (b + 3) % 7) % 7
        y[i] = s < d <= e
    return y


def tokyo(c, pre, gotobi):
    M = c.M
    dst = us_dst(M)
    g = (M.dom % 5 == 0) | ((M.wday == 4) & ((M.dom % 5 == 3) | (M.dom % 5 == 4)))
    on = g if gotobi else np.ones(M.n, bool)
    out = None
    for q, t in ((~dst, minute("19:55")), (dst, minute("20:55"))):
        side = np.where(on & q, -1.0 if pre else 1.0, 0)
        a, b = (5, t) if pre else (t, t + 120)
        r = win(M, side, a, b)
        out = r if out is None else tuple(x + y for x, y in zip(out, r))
    return out


ck("yen: dollar up before the Tokyo fix")(lambda c: tokyo(c, True, False))
ck("yen: dollar up before the Tokyo fix on gotobi days")(lambda c: tokyo(c, True, True))
ck("yen: dollar down after the Tokyo fix")(lambda c: tokyo(c, False, False))
ck("yen: dollar down after the Tokyo fix on gotobi days")(lambda c: tokyo(c, False, True))
ck("European currencies fall in European hours (03:00-11:00)")(lambda c: win(c.M, every(c, -1), "03:00", "11:00"))
ck("European currencies rise in US hours (11:00-16:00)")(lambda c: win(c.M, every(c), "11:00", "16:00"))
ck("yen falls in Tokyo hours (19:00-02:00)")(lambda c: win(c.M, every(c, -1), "19:00", "02:00"))
ck("yen rises in London and New York hours (03:00-16:00)")(lambda c: win(c.M, every(c), "03:00", "16:00"))
for _d, _n in enumerate(("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")):
    ck(f"long the day session on {_n}s")(lambda c, d=_d: win(c.M, (c.M.wday == d) * 1.0, c.d0, c.end))
    ck(f"long the night before {_n}")(lambda c, d=_d: win(c.M, (c.M.wday == d) * 1.0, 0, "09:30"))


def nfp(M):
    return (M.wday == 4) & (M.dom <= 7)


@r_("jobs Friday: first 30 minutes after 08:30 followed to 11:00", "events")
def f(c):
    M = c.M
    d = M.C[:, minute("09:00") - 1] - M.O[:, minute("08:30")]
    return win(M, np.where(nfp(M), np.sign(d), 0), "09:00", "11:00")


@r_("jobs Friday: first 5 minutes faded for an hour", "events")
def f(c):
    M = c.M
    d = M.C[:, minute("08:35") - 1] - M.O[:, minute("08:30")]
    return win(M, np.where(nfp(M), -np.sign(d), 0), "08:35", "09:35")


def fomc_days(first="2011-01-01"):
    import os
    h = os.path.dirname(os.path.abspath(__file__))
    t = [x.split()[0] for f in ("fomc_dates_2011_2018.txt", "fomc_dates.txt") for x in open(os.path.join(h, f)) if x[:2] == "20"]
    return sorted(dn(x) for x in t if x >= first)


def fomc(M):
    """days with a statement at 14:00 (from March 2013; before that the time varied)"""
    return np.isin(M.days, fomc_days("2013-03-20"))


@r_("Fed day: first 15 minutes after 14:00 followed to the close", "events")
def f(c):
    M = c.M
    d = M.C[:, minute("14:15") - 1] - M.O[:, minute("14:00")]
    return win(M, np.where(fomc(M), np.sign(d), 0), "14:15", "15:55")


@r_("Fed day: 14:00-14:30 move reversed at 14:30", "events")
def f(c):
    M = c.M
    d = M.C[:, minute("14:30") - 1] - M.O[:, minute("14:00")]
    return win(M, np.where(fomc(M), -np.sign(d), 0), "14:30", "15:55")


@r_("day after the Fed: the afternoon's move reversed", "events")
def f(c):
    M = c.M
    d = M.fc - M.O[:, minute("14:00")]
    return win(M, np.where(c.p(fomc(M)) > 0, -np.sign(c.p(d)), 0), c.d0, c.end)


ck("long the night before the Fed and to 13:55 (pre-announcement drift)")(lambda c: win(c.M, fomc(c.M) * 1.0, 0, "13:55"))


# ================================================================================================ the runs
def runs(M, only=None):
    c = C(M)
    for name, fam, f in R:
        if only is None or name in only:
            g, b, n = f(c)
            yield (name, fam, "day", g, b * 0 if fam == "clock" else b, n)
