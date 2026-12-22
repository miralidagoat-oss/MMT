#!/usr/bin/env python3
"""Round 59, part 4: daily and swing rules, calendar rules, sentiment and volatility indexes.

A position decided from data up to a session's end is held through the next session, 18:00 to 16:40, closed there and taken
again at 18:00 while the rule stays in (prop firms allow nothing over the 17:00 break), so every session held pays one round
turn. Daily bars: day-session bars (09:30-16:00) for NQ and ES, as in the SPY / QQQ tests these rules come from; the full
session for gold, silver and the currencies. Index data (VIX and the like) are used from the session after their date.

(a) every chart system of part 1 on daily bars: "daily flip" (own exit or opposite signal) and "daily 5 days" (held 5 sessions)
(b) named daily, swing and calendar rules        (c) sentiment and volatility rules, NQ and ES (and gold where the rule says so)
"""
import csv
import os

import numpy as np
from numba import njit

import r59_ta as T
from r59_book import fomc_days
from r59_engine import NM, dn, hold, minute, win
from r59_sys import L_, SYS, X, nan

EXT = os.environ.get("R59_EXT", "")                             # folder with DIX.csv, vix.csv, vxn.csv, vix3m.csv, vvix.csv, skew.csv, move.json
R = []


def r_(name, fam):
    def d(f):
        R.append((name, fam, f))
        return f
    return d


@njit(cache=True)
def _pos(L, S, xl, xs, keep, rev):
    """position for the NEXT session from signals known at this session's end; keep: longest holding in sessions"""
    n = len(L)
    y = np.zeros(n)
    p = 0
    k = 0
    for i in range(n - 1):
        if p != 0:
            k += 1
        if p > 0 and (xl[i] or (rev and S[i]) or k >= keep):
            p = 0
        elif p < 0 and (xs[i] or (rev and L[i]) or k >= keep):
            p = 0
        if L[i] and not S[i] and p <= 0:
            p, k = 1, 0
        elif S[i] and not L[i] and p >= 0:
            p, k = -1, 0
        elif p != 0 and ((p > 0 and L[i]) or (p < 0 and S[i])) and keep < 10 ** 6:
            k = 0
        y[i + 1] = p
    return y


class DB:
    def __init__(s, n):
        s.I = np.arange(n)


class DX(X):
    """daily bars with the same tools as a chart"""

    def __init__(self, M):
        d = M.name in ("NQ", "ES")
        self.M, self.tf = M, 1440
        self.o, self.h, self.l, self.c = ((M.do, M.dh, M.dl, M.dc) if d else (M.fo, M.fh, M.fl, M.fc))
        self.v = M.W.sum(axis=1)
        self.n = M.n
        self.B = DB(M.n)
        self.hl2, self.tp, self.oc4 = (self.h + self.l) / 2, (self.h + self.l + self.c) / 3, (self.o + self.h + self.l + self.c) / 4
        self.m = {}
        self.sub = {}

    def htf(self, *a):
        raise NotImplementedError

    vwap = htf


class C:
    def __init__(s, M):
        s.M, s.x = M, DX(M)
        s.o, s.h, s.l, s.c = s.x.o, s.x.h, s.x.l, s.x.c
        s.n = M.n
        s.no = np.zeros(M.n, bool)

    def ibs(s):
        return (s.c - s.l) / np.maximum(s.h - s.l, 1e-12)

    def swing(s, L, xl=None, S=None, xs=None, keep=10 ** 9, rev=False):
        z = lambda v: s.no if v is None else np.asarray(v, bool)
        return hold(s.M, _pos(z(L), z(S), z(xl), z(xs), keep, rev))

    def state(s, up, dn_=None):
        """long while up was true at the last close, short while dn_ was"""
        q = np.asarray(up, float) - (0 if dn_ is None else np.asarray(dn_, float))
        return hold(s.M, T.lag(q))


def day(name, fam="daily mean reversion"):
    return r_(name, fam)


# ================================================================================================ mean reversion
def over200(c):
    return c.c > c.x.sma(200)


def ph(c):
    return c.c > L_(c.h)                                         # "close above yesterday's high", the Quantified Strategies exit


def two(c, x, lo, hi, trend=True):
    """oversold in an uptrend / overbought in a downtrend, out at the 5-day average"""
    u = over200(c)
    s5 = c.x.sma(5)
    return c.swing((x < lo) & (u | (not trend)), c.c > s5, (x > hi) & (~u | (not trend)), c.c < s5)


day("RSI(2) under 10 above the 200-day average (Connors)")(lambda c: two(c, c.x.rsi(2), 10, 90))
day("RSI(2) under 5 above the 200-day average (Connors)")(lambda c: two(c, c.x.rsi(2), 5, 95))
day("RSI(2) under 10, long only, out over 80")(lambda c: c.swing(c.x.rsi(2) < 10, c.x.rsi(2) > 80))
day("cumulative RSI(2) under 35 (Connors)")(lambda c: c.swing((c.x.rsi(2) + L_(c.x.rsi(2)) < 35) & over200(c), c.x.rsi(2) > 65))
day("double 7s (Connors)")(lambda c: c.swing((c.c <= T.lowest(c.c, 7)) & over200(c), c.c >= T.highest(c.c, 7)))


@day("R3 (Connors)")
def f(c):
    r = c.x.rsi(2)
    return c.swing((r < L_(r)) & (L_(r) < L_(r, 2)) & (L_(r, 2) < L_(r, 3)) & (L_(r, 2) < 60) & (r < 10) & over200(c), r > 70)


@day("%b under 0.2 three days (Connors)")
def f(c):
    b = (c.c - T.sma(c.c, 5) + T.stdev(c.c, 5)) / (2 * np.maximum(T.stdev(c.c, 5), 1e-12))
    return c.swing((b < 0.2) & (L_(b) < 0.2) & (L_(b, 2) < 0.2) & over200(c), b > 0.8)


@day("multiple days down: 4 of 5 (Connors)")
def f(c):
    d = T.sma((c.c < L_(c.c)) * 1.0, 5) * 5
    return c.swing((d >= 3.99) & (c.c < c.x.sma(5)) & over200(c), c.c > c.x.sma(5))


day("4 of the last 5 days down, out above yesterday's high")(lambda c: c.swing(T.sma((c.c < L_(c.c)) * 1.0, 5) * 5 >= 3.99, ph(c)))


@day("three lower highs and lows (Connors)")
def f(c):
    q = (c.h < L_(c.h)) & (c.l < L_(c.l))
    return c.swing(q & T.lagb(q) & T.lagb(q, 2) & (c.c < c.x.sma(5)) & over200(c), c.c > c.x.sma(5))


day("RSI(4) under 25, out over 55 (Connors)")(lambda c: c.swing((c.x.rsi(4) < 25) & over200(c), c.x.rsi(4) > 55, (c.x.rsi(4) > 75) & ~over200(c), c.x.rsi(4) < 45))
day("TPS: RSI(2) under 25 two days (Connors)")(lambda c: c.swing((c.x.rsi(2) < 25) & (L_(c.x.rsi(2)) < 25) & over200(c), c.x.rsi(2) > 70))


@day("Connors RSI under 15, out over 70")
def f(c):
    from r59_sys import connors_rsi
    r = connors_rsi(c.x)
    return c.swing((r < 15) & over200(c), r > 70)


day("internal bar strength under 0.2, out over 0.8")(lambda c: c.swing(c.ibs() < 0.2, c.ibs() > 0.8, c.ibs() > 0.8, c.ibs() < 0.2))
day("internal bar strength under 0.2, one day")(lambda c: c.state(c.ibs() < 0.2, c.ibs() > 0.8))
day("close under the 10-day high minus 2.5 ranges with IBS < 0.3")(
    lambda c: c.swing((c.c < T.highest(c.h, 10) - 2.5 * T.sma(c.h - c.l, 25)) & (c.ibs() < 0.3), ph(c)))
day("Monday after two down closes")(lambda c: c.swing((c.M.wday == 0) & (c.c < L_(c.c)) & (L_(c.c) < L_(c.c, 2)), ph(c)))
day("Turnaround Tuesday: Monday down, long Tuesday")(lambda c: c.state((c.M.wday == 0) & (c.c < L_(c.c))))
day("close under the 5-day low")(lambda c: c.swing(c.c < L_(T.lowest(c.l, 5)), ph(c)))
day("close under the 5-day low with IBS < 0.25")(lambda c: c.swing((c.c < L_(T.lowest(c.l, 5))) & (c.ibs() < 0.25), ph(c)))


@day("DeMarker(5) under 10")
def f(c):
    u, d = np.maximum(c.h - L_(c.h), 0), np.maximum(L_(c.l) - c.l, 0)
    q = 100 * T.sma(u, 5) / np.maximum(T.sma(u, 5) + T.sma(d, 5), 1e-12)
    return c.swing(q < 10, ph(c), q > 90, c.c < L_(c.l))


day("10-day high with IBS < 0.15")(lambda c: c.swing((c.h >= T.highest(c.h, 10)) & (c.ibs() < 0.15), ph(c)))
day("narrowest day of seven, long")(lambda c: c.swing(c.h - c.l <= T.lowest(c.h - c.l, 7), ph(c)))
day("RSI(3) under 20")(lambda c: c.swing(c.x.rsi(3) < 20, ph(c)))
day("RSI(3) under 20 above the 200-day average")(lambda c: c.swing((c.x.rsi(3) < 20) & over200(c), ph(c)))
day("RSI(5) under 30 above the 200-day average, out over 50")(lambda c: c.swing((c.x.rsi(5) < 30) & over200(c), c.x.rsi(5) > 50))
day("RSI(3) under 22 with a rising 100-day EMA, out over 55")(lambda c: c.swing((c.x.rsi(3) < 22) & (c.x.ema(100) > L_(c.x.ema(100))), c.x.rsi(3) > 55))


@day("Cutler RSI(3) under 10, out at the first up close")
def f(c):
    d = c.c - L_(c.c)
    u, v = T.sma(np.maximum(d, 0), 3), T.sma(np.maximum(-d, 0), 3)
    r = 100 * u / np.maximum(u + v, 1e-12)
    return c.swing(r < 10, c.c > L_(c.c))


day("Williams %R(2) under -90, out above yesterday's high")(lambda c: c.swing(T.stoch(c.c, c.h, c.l, 2) < 10, ph(c)))
day("Williams %R(10) under -90, out over -80")(lambda c: c.swing(T.stoch(c.c, c.h, c.l, 10) < 10, T.stoch(c.c, c.h, c.l, 10) > 20))


@day("Choppiness(15) under 50 and RSI(2) under 20")
def f(c):
    from r59_sys import chop
    return c.swing((chop(c.x, 15) < 50) & (c.x.rsi(2) < 20), ph(c))


day("Stochastic(2,2) under 20")(lambda c: c.swing(T.sma(T.stoch(c.c, c.h, c.l, 2), 2) < 20, ph(c)))
day("three down closes, one night only")(lambda c: win(c.M, T.lag((_streak(c.c) <= -3) * 1.0), 0, "09:30"))
day("three down closes, one day")(lambda c: c.state(_streak(c.c) <= -3, _streak(c.c) >= 3))
day("three days of lower lows, one day")(lambda c: c.state((c.l < L_(c.l)) & (L_(c.l) < L_(c.l, 2)) & (L_(c.l, 2) < L_(c.l, 3))))
day("3-day pullback in a 22 and 250-day uptrend")(lambda c: c.swing((c.c > L_(c.c, 250)) & (c.c > L_(c.c, 22)) & (c.c < L_(c.c, 3)), c.c > L_(c.c)))
day("Bollinger 20/2 lower band, out at the average")(lambda c: c.swing(c.c < c.x.sma(20) - 2 * c.x.std(20), c.c > c.x.sma(20), c.c > c.x.sma(20) + 2 * c.x.std(20), c.c < c.x.sma(20)))
day("under the Keltner band, out above the typical price")(lambda c: c.swing(c.c < c.x.ema(20) - 1.5 * c.x.atr(10), c.c > T.ema(c.x.tp, 10)))
day("up close in a bear market: short one day")(lambda c: c.state(c.no, (c.c > L_(c.c)) & ~over200(c)))
day("short after a 5-day high in a bear market")(lambda c: c.swing(None, None, (c.c > L_(T.highest(c.h, 5))) & ~over200(c), c.c < L_(c.l)))
day("down 1 ATR in a day, long one day")(lambda c: c.state(c.c < L_(c.c) - c.x.atr(14), c.c > L_(c.c) + c.x.atr(14)))
day("down 1 ATR in a day, long five days")(lambda c: c.swing(c.c < L_(c.c) - c.x.atr(14), None, c.c > L_(c.c) + c.x.atr(14), None, keep=5))
day("20-day low close, long five days")(lambda c: c.swing(c.c <= T.lowest(c.c, 20), None, keep=5))
day("Whiplash (Raschke): gap down, strong close, one day")(
    lambda c: c.state((c.o < L_(c.l)) & (c.c > c.o) & (c.ibs() > 0.5), (c.o > L_(c.h)) & (c.c < c.o) & (c.ibs() < 0.5)))
day("strong close (IBS > 0.8) after a 10-day low, one day")(lambda c: c.state((c.l <= T.lowest(c.l, 10)) & (c.ibs() > 0.8), (c.h >= T.highest(c.h, 10)) & (c.ibs() < 0.2)))


def _streak(x):
    from r59_sys import _streak as s
    return s(x)


# ================================================================================================ trend
def tr_(name):
    return r_(name, "daily trend")


for _n in (20, 50, 100, 150, 200):
    tr_(f"above / below the {_n}-day average")(lambda c, n=_n: c.state(c.c > c.x.sma(n), c.c < c.x.sma(n)))
tr_("above the 200-day average, long only")(lambda c: c.state(over200(c)))
tr_("50 / 200-day averages")(lambda c: c.state(c.x.sma(50) > c.x.sma(200), c.x.sma(50) < c.x.sma(200)))
tr_("20 / 100-day averages")(lambda c: c.state(c.x.sma(20) > c.x.sma(100), c.x.sma(20) < c.x.sma(100)))
tr_("10 / 30-day EMAs")(lambda c: c.state(c.x.ema(10) > c.x.ema(30), c.x.ema(10) < c.x.ema(30)))
tr_("10 / 20 / 50-day averages in line")(
    lambda c: c.state((c.x.sma(10) > c.x.sma(20)) & (c.x.sma(20) > c.x.sma(50)), (c.x.sma(10) < c.x.sma(20)) & (c.x.sma(20) < c.x.sma(50))))
for _n, _t in ((21, "1-month"), (63, "3-month"), (126, "6-month"), (252, "12-month")):
    tr_(f"{_t} momentum (time-series momentum)")(lambda c, n=_n: c.state(c.c > L_(c.c, n), c.c < L_(c.c, n)))
tr_("average of 1, 3 and 12-month momentum")(
    lambda c: c.state(sum(np.sign(c.c - L_(c.c, n)) for n in (21, 63, 252)) > 0, sum(np.sign(c.c - L_(c.c, n)) for n in (21, 63, 252)) < 0))


def month_end(M):
    """last session of its month"""
    return np.r_[M.mon[1:] != M.mon[:-1], False]


def monthly(c, sig):
    """a signal read at month ends, held for the next month"""
    e = month_end(c.M)
    y = T.ffill(np.where(e, np.asarray(sig, float), nan))
    return hold(c.M, T.lag(y))


tr_("10-month average at month ends (Faber)")(lambda c: monthly(c, c.c > c.x.sma(210)))
tr_("12-month average at month ends, long / short")(lambda c: monthly(c, np.sign(c.c - c.x.sma(252))))


def turtle(c, n, m, stop=None, trend=None):
    """breakout of the n-day range at the close, out at the m-day opposite extreme (and an ATR stop)"""
    hi, lo, xh, xl = L_(T.highest(c.h, n)), L_(T.lowest(c.l, n)), L_(T.highest(c.h, m)), L_(T.lowest(c.l, m))
    L, S = c.c > hi, c.c < lo
    if trend is not None:
        L, S = L & (c.c > c.x.sma(trend)), S & (c.c < c.x.sma(trend))
    return c.swing(L, c.c < xl, S, c.c > xh, rev=True)


for _n, _m in ((20, 10), (55, 20), (75, 75), (50, 40), (100, 50), (10, 5)):
    tr_(f"{_n}-day breakout, {_m}-day exit (Donchian / Turtle)")(lambda c, n=_n, m=_m: turtle(c, n, m))
tr_("55-day breakout on the 200-day average's side")(lambda c: turtle(c, 55, 20, trend=200))


@tr_("Clenow: 50-day breakout, 50/100 EMA, 3-ATR trail")
def f(c):
    a = c.x.atr(100)
    u = c.x.ema(50) > c.x.ema(100)
    hh, ll = _since_entry(c, 3 * a, u)
    return hold(c.M, T.lag(hh))


def _since_entry(c, k, u):
    y = _clenow(c.c, np.nan_to_num(k), u, L_(T.highest(c.c, 50)), L_(T.lowest(c.c, 50)))
    return y, None


@njit(cache=True)
def _clenow(c, k, u, hi, lo):
    y = np.zeros(len(c))
    p = 0
    b = 0.0
    for i in range(1, len(c)):
        if p > 0:
            b = max(b, c[i])
            if c[i] < b - k[i]:
                p = 0
        elif p < 0:
            b = min(b, c[i])
            if c[i] > b + k[i]:
                p = 0
        if p == 0:
            if u[i] and c[i] > hi[i]:
                p, b = 1, c[i]
            elif not u[i] and c[i] < lo[i]:
                p, b = -1, c[i]
        y[i] = p
    return y


tr_("King Keltner (40-day average and ATR)")(
    lambda c: c.swing((c.c > T.sma(c.x.tp, 40) + c.x.atr(40)) & (T.sma(c.x.tp, 40) > L_(T.sma(c.x.tp, 40))), c.c < T.sma(c.x.tp, 40),
                      (c.c < T.sma(c.x.tp, 40) - c.x.atr(40)) & (T.sma(c.x.tp, 40) < L_(T.sma(c.x.tp, 40))), c.c > T.sma(c.x.tp, 40)))
tr_("Aberration (80-day Bollinger breakout)")(
    lambda c: c.swing(c.c > c.x.sma(80) + 2 * c.x.std(80), c.c < c.x.sma(80), c.c < c.x.sma(80) - 2 * c.x.std(80), c.c > c.x.sma(80)))
tr_("100-day Bollinger 1-deviation breakout")(
    lambda c: c.swing(c.c > c.x.sma(100) + c.x.std(100), c.c < c.x.sma(100) - c.x.std(100), c.c < c.x.sma(100) - c.x.std(100), c.c > c.x.sma(100) + c.x.std(100)))


@njit(cache=True)
def _bandit(c, up, dn_, r):
    """Bollinger Bandit: band breakout with rate of change, exit at an average that shortens by a day a day (50 to 10)"""
    n = len(c)
    y = np.zeros(n)
    p = k = 0
    for i in range(60, n):
        if p != 0:
            k = max(k - 1, 10)
            m = c[i - k + 1:i + 1].mean()
            if (p > 0 and c[i] < min(m, up[i])) or (p < 0 and c[i] > max(m, dn_[i])):
                p = 0
        if p == 0:
            if c[i] > up[i] and r[i] > 0:
                p, k = 1, 50
            elif c[i] < dn_[i] and r[i] < 0:
                p, k = -1, 50
        y[i] = p
    return y


tr_("Bollinger Bandit (Pruitt)")(
    lambda c: hold(c.M, T.lag(_bandit(c.c, np.nan_to_num(c.x.sma(50) + 1.25 * c.x.std(50), nan=1e18), np.nan_to_num(c.x.sma(50) - 1.25 * c.x.std(50), nan=-1e18),
                                     np.nan_to_num(c.c - L_(c.c, 30))))))


@njit(cache=True)
def _dyn(h, l, c, sd):
    n = len(c)
    y = np.zeros(n)
    k = 20.0
    p = 0
    for i in range(80, n):
        if sd[i] > 0 and sd[i - 1] > 0:
            k = min(max(k * (1 + (sd[i] - sd[i - 1]) / sd[i]), 20.0), 60.0)
        q = int(round(k))
        z = c[i - q + 1:i + 1]
        m = z.mean()
        s = z.std()
        hi, lo = max(h[i - q:i].max(), m + 2 * s), min(l[i - q:i].min(), m - 2 * s)
        if p > 0 and c[i] < m:
            p = 0
        elif p < 0 and c[i] > m:
            p = 0
        if c[i] > hi:
            p = 1
        elif c[i] < lo:
            p = -1
        y[i] = p
    return y


tr_("Dynamic Breakout II (Pruitt)")(lambda c: hold(c.M, T.lag(_dyn(c.h, c.l, c.c, np.nan_to_num(c.x.std(30))))))
tr_("52-week high within 5 days, long")(lambda c: c.state(T.since(c.h >= T.highest(c.h, 252)) <= 5))
tr_("calm market (20-day volatility under its one-year median), long")(
    lambda c: c.state(T.stdev(np.nan_to_num(c.c / L_(c.c) - 1), 20) < _rollmed(T.stdev(np.nan_to_num(c.c / L_(c.c) - 1), 20), 252)))


def _rollmed(x, n):
    y = np.full(len(x), nan)
    for i in range(n, len(x)):
        y[i] = np.nanmedian(x[i - n + 1:i + 1])
    return y


tr_("20% flipper, scaled to 10 ADR")(lambda c: hold(c.M, T.lag(_flip(c.c, 10 * np.nan_to_num(c.M.adr)))))


@njit(cache=True)
def _flip(c, k):
    y = np.zeros(len(c))
    p = 0
    hi = lo = c[0]
    for i in range(len(c)):
        hi, lo = max(hi, c[i]), min(lo, c[i])
        if k[i] > 0:
            if p <= 0 and c[i] >= lo + k[i]:
                p, hi = 1, c[i]
            elif p >= 0 and c[i] <= hi - k[i]:
                p, lo = -1, c[i]
        y[i] = p
    return y


# ================================================================================================ calendar
def cal(name):
    return r_(name, "calendar")


def tdom(M):
    """trading day of the month from the start (1, 2, ...) and to the end (-1 = last), from the exchange calendar known in advance"""
    a, b = np.zeros(M.n, int), np.zeros(M.n, int)
    key = M.year * 12 + M.mon
    for k in np.unique(key):
        i = np.flatnonzero(key == k)
        a[i] = np.arange(1, len(i) + 1)
        b[i] = np.arange(-len(i), 0)
    if M.n:                                                      # the last month of the data is not finished
        b[key == key[-1]] = -99
    return a, b


def today(c, q):
    """a position for the session itself: calendar rules know their days in advance"""
    return hold(c.M, np.asarray(q, float))


cal("turn of the month: 5th last day to the 3rd day")(lambda c: today(c, (lambda a, b: ((b >= -5) & (b < 0)) | (a <= 3))(*tdom(c.M))))
cal("last trading day of the month")(lambda c: today(c, tdom(c.M)[1] == -1))
cal("first trading day of the month")(lambda c: today(c, tdom(c.M)[0] == 1))
cal("first four trading days of the month")(lambda c: today(c, tdom(c.M)[0] <= 4))
cal("mid-month payday, 15th to 18th")(lambda c: today(c, (c.M.dom >= 15) & (c.M.dom <= 18)))
cal("sell in May: long November to April, short after")(lambda c: today(c, np.where((c.M.mon >= 11) | (c.M.mon <= 4), 1.0, -1.0)))
cal("September short")(lambda c: today(c, -1.0 * (c.M.mon == 9)))
cal("October to December long")(lambda c: today(c, c.M.mon >= 10))
cal("Santa Claus: last 5 days of December and first 2 of January")(
    lambda c: today(c, (lambda a, b: ((c.M.mon == 12) & (b >= -5) & (b < 0)) | ((c.M.mon == 1) & (a <= 2)))(*tdom(c.M))))
cal("third Friday of December to the 3rd January day")(
    lambda c: today(c, (lambda a: ((c.M.mon == 12) & (c.M.dom >= 21)) | ((c.M.mon == 1) & (a <= 3)))(tdom(c.M)[0])))
cal("mid-December to mid-January (gold)")(lambda c: today(c, ((c.M.mon == 12) & (c.M.dom > 15)) | ((c.M.mon == 1) & (c.M.dom <= 15))))
cal("gold strong months: January, August, September")(lambda c: today(c, np.isin(c.M.mon, (1, 8, 9))))
cal("options expiration week long")(lambda c: today(c, (c.M.dom - c.M.wday + 4 >= 15) & (c.M.dom - c.M.wday + 4 <= 21)))
cal("week after options expiration short")(lambda c: today(c, -1.0 * ((c.M.dom - c.M.wday + 4 >= 22) & (c.M.dom - c.M.wday + 4 <= 28))))
cal("first trading day of the quarter")(lambda c: today(c, (tdom(c.M)[0] == 1) & (c.M.mon % 3 == 1)))
cal("last week of the quarter")(lambda c: today(c, (tdom(c.M)[1] >= -5) & (tdom(c.M)[1] < 0) & (c.M.mon % 3 == 0)))


@cal("Fed cycle: even weeks since the last meeting (Cieslak and others)")
def f(c):
    d = np.array(fomc_days())
    k = np.searchsorted(d, c.M.days, side="right") - 1
    age = np.where(k >= 0, c.M.days - d[np.maximum(k, 0)], -1)
    w = (age + 1) // 7
    return today(c, (age >= 0) & (w % 2 == 0))


for _d, _n in enumerate(("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")):
    cal(f"long every {_n}")(lambda c, d=_d: today(c, c.M.wday == d))


def pre_holiday(M):
    """the last session before a weekday closure"""
    n = M.n
    y = np.zeros(n, bool)
    for i in range(n - 1):
        gap = M.days[i + 1] - M.days[i]
        y[i] = gap > (3 if M.wday[i] == 4 else 1)
    return y


cal("session before a holiday")(lambda c: today(c, pre_holiday(c.M)))
cal("session after a holiday")(lambda c: today(c, T.lagb(pre_holiday(c.M))))


# ================================================================================================ more daily rules
day("triple RSI: RSI(5) under 30 and falling three days, above the 200-day")(
    lambda c: c.swing((c.x.rsi(5) < 30) & (c.x.rsi(5) < L_(c.x.rsi(5))) & (L_(c.x.rsi(5)) < L_(c.x.rsi(5), 2)) & (L_(c.x.rsi(5), 2) < L_(c.x.rsi(5), 3))
                      & (L_(c.x.rsi(5), 3) < 60) & over200(c), c.x.rsi(5) > 50))
day("big down day (1.5 ATR of the last month), long one day")(lambda c: c.state((c.c - L_(c.c)) < -1.5 * L_(c.x.atr(20)), (c.c - L_(c.c)) > 1.5 * L_(c.x.atr(20))))
day("inside day, then with the close's side of its range")(lambda c: c.state((c.h < L_(c.h)) & (c.l > L_(c.l)) & (c.ibs() > 0.5), (c.h < L_(c.h)) & (c.l > L_(c.l)) & (c.ibs() < 0.5)))
day("five up days in a row: short, five down: long")(lambda c: c.state(_streak(c.c) <= -5, _streak(c.c) >= 5))


def moon(M):
    """age of the moon in days at noon (mean synodic month from the new moon of 2000-01-06 18:14 UT)"""
    return (M.days + 0.75 - (dn("2000-01-06") + 0.76)) % 29.530588


cal("moon: long around the new moon, short around the full moon")(
    lambda c: today(c, np.where((moon(c.M) < 7.38) | (moon(c.M) > 22.15), 1.0, -1.0)))


def hmm(c, k=60):
    """two-state Gaussian hidden Markov model of daily returns, refitted every January on the years before; the calm state's
    filtered probability at each close"""
    r = np.nan_to_num(np.log(c.c / L_(c.c))) * 100
    p = np.full(c.n, nan)
    for y in range(int(c.M.year[0]) + 2, int(c.M.year[-1]) + 1):
        a, b = np.flatnonzero(c.M.year < y), np.flatnonzero(c.M.year == y)
        if len(b) == 0:
            continue
        m, s, A, pi = _fit(r[a], k)
        q = _filter(r[: b[-1] + 1], m, s, A, pi)
        p[b] = q[b, int(np.argmin(s))]
    return p


def _dens(r, m, s):
    return np.exp(-0.5 * ((r[:, None] - m) / s) ** 2) / s


def _filter(r, m, s, A, pi):
    e = _dens(r, m, s) + 1e-300
    q = np.zeros_like(e)
    v = pi * e[0]
    q[0] = v / v.sum()
    for i in range(1, len(r)):
        v = (q[i - 1] @ A) * e[i]
        q[i] = v / v.sum()
    return q


def _fit(r, k):
    m, s = np.array([0.0, 0.0]), np.array([0.6, 1.8]) * r.std()
    A, pi = np.array([[0.97, 0.03], [0.05, 0.95]]), np.array([0.6, 0.4])
    n = len(r)
    for _ in range(k):
        e = _dens(r, m, s) + 1e-300
        al, be, cc = np.zeros((n, 2)), np.ones((n, 2)), np.zeros(n)
        v = pi * e[0]
        cc[0] = v.sum()
        al[0] = v / cc[0]
        for i in range(1, n):
            v = (al[i - 1] @ A) * e[i]
            cc[i] = v.sum()
            al[i] = v / cc[i]
        for i in range(n - 2, -1, -1):
            be[i] = (A @ (e[i + 1] * be[i + 1])) / cc[i + 1]
        g = al * be
        g /= g.sum(axis=1, keepdims=True)
        x = np.einsum("ti,ij,tj->ij", al[:-1] / cc[1:, None], A, e[1:] * be[1:])
        A = x / x.sum(axis=1, keepdims=True)
        pi = g[0]
        w = g.sum(axis=0)
        m = (g * r[:, None]).sum(axis=0) / w
        s = np.sqrt((g * (r[:, None] - m) ** 2).sum(axis=0) / w)
    return m, s, A, pi


tr_("hidden Markov model: long in the calm state, out in the wild one")(lambda c: c.state(hmm(c) > 0.5))


# ================================================================================================ other markets
def ratio(c, other, n, k, side):
    """close-to-close ratio with another market stretched by k deviations of its n-day average"""
    O_ = other
    j = np.searchsorted(O_.days, c.M.days)
    ok = (j < O_.n) & (O_.days[np.minimum(j, O_.n - 1)] == c.M.days)
    r = np.where(ok, np.log(c.M.fc) - np.log(O_.fc[np.minimum(j, O_.n - 1)]), nan)
    r = T.ffill(r)
    z = (r - T.sma(r, n)) / T.stdev(np.nan_to_num(r), n)
    return c.state(z < -k, z > k) if side > 0 else c.state(z > k, z < -k)


PAIR = {"NQ": "ES", "ES": "NQ", "GC": "SI", "SI": "GC", "6E": "6B", "6B": "6E", "6J": "GC"}
OTHER = {}                                                      # filled by runs()
r_("stretched against its sister market (20 days): back", "other markets")(lambda c: ratio(c, OTHER[PAIR[c.M.name]], 20, 1.5, 1))
r_("stretched against its sister market (60 days): back", "other markets")(lambda c: ratio(c, OTHER[PAIR[c.M.name]], 60, 1.5, 1))
r_("leading its sister market (60 days): with it", "other markets")(lambda c: ratio(c, OTHER[PAIR[c.M.name]], 60, 0.5, -1))


def of(c, name, x):
    """another market's daily series on this market's sessions (last known value)"""
    O_ = OTHER[name]
    j = np.searchsorted(O_.days, c.M.days, side="right") - 1
    return np.where(j >= 0, x[np.maximum(j, 0)], nan)


r_("pound long while the S&P is under its 21-day average and VIX under 40", "other markets")(
    lambda c: c.state((of(c, "ES", OTHER["ES"].dc) < of(c, "ES", T.sma(OTHER["ES"].dc, 21))) & (idx(c, "vix") < 40)) if c.M.name == "6B" else None)
r_("safe haven: long after the S&P fell 1.5 ADR", "other markets")(
    lambda c: c.state(of(c, "ES", (OTHER["ES"].fc - OTHER["ES"].fo) / np.nan_to_num(OTHER["ES"].adr, nan=1e9)) < -1.0) if c.M.name in ("GC", "SI", "6J") else None)


# ================================================================================================ sentiment and volatility indexes
_CSV = {}


def load(name, col):
    if (name, col) not in _CSV:
        d, v = [], []
        with open(os.path.join(EXT, name + ".csv")) as f:
            r = csv.reader(f)
            h = [x.strip().lower() for x in next(r)]
            for row in r:
                try:
                    x = float(row[h.index(col)])
                    t = row[0]
                    d.append(dn(t if "-" in t else f"{t[6:]}-{t[:2]}-{t[3:5]}"))
                    v.append(x)
                except (ValueError, IndexError):
                    pass
        _CSV[name, col] = (np.array(d), np.array(v))
    return _CSV[name, col]


def move():
    if "move" not in _CSV:
        import json
        r = json.load(open(os.path.join(EXT, "move.json")))["chart"]["result"][0]
        z = [(int(t // 86400), c) for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c is not None]
        _CSV["move"] = (np.array([a for a, _ in z]), np.array([b for _, b in z]))
    return _CSV["move"]


def idx(c, name, col="close", old=0):
    """the index's value at this session's end (its latest date not after the session's date less `old` days)"""
    d, v = move() if name == "move" else load(name, col)
    j = np.searchsorted(d, c.M.days - old, side="right") - 1
    return np.where(j >= 0, v[np.maximum(j, 0)], nan)


def sent(name, mk=("NQ", "ES")):
    def dd(f):
        R.append((name, "sentiment and volatility", lambda c: f(c) if c.M.name in mk else None))
        return f
    return dd


def st_day(c, up, dn_=None):
    """next day's session only, from 09:30: for numbers that come out in the evening"""
    q = np.asarray(up, float) - (0 if dn_ is None else np.asarray(dn_, float))
    return win(c.M, T.lag(q), c.M.d0, c.M.d1 - 5)


sent("DIX over 45%: long the next day")(lambda c: st_day(c, idx(c, "DIX", "dix") > 0.45, idx(c, "DIX", "dix") < 0.40))
sent("DIX over its 60-day average by a deviation: long 5 days")(
    lambda c: (lambda z: c.swing(L_(z) > L_(T.sma(z, 60)) + L_(T.stdev(np.nan_to_num(z), 60)), None, keep=5))(idx(c, "DIX", "dix")))
sent("gamma exposure negative: long the next day")(lambda c: st_day(c, idx(c, "DIX", "gex") < 0))
sent("gamma exposure in its lowest tenth of a year: long 5 days")(
    lambda c: (lambda z: c.swing(L_(z) <= L_(_rollq(z, 252, 0.1)), None, keep=5))(idx(c, "DIX", "gex")))
sent("DIX high and gamma low together: long 5 days")(
    lambda c: (lambda z, g: c.swing((L_(z) > 0.45) & (L_(g) < L_(_rollq(g, 252, 0.25))), None, keep=5))(idx(c, "DIX", "dix"), idx(c, "DIX", "gex")))


def _rollq(x, n, q):
    y = np.full(len(x), nan)
    for i in range(n, len(x)):
        y[i] = np.nanquantile(x[i - n + 1:i + 1], q)
    return y


@sent("negative gamma: follow the first hour; positive: fade it")
def f(c):
    M = c.M
    g = T.lag(idx(c, "DIX", "gex"))
    q = T.lag(_rollq(idx(c, "DIX", "gex"), 252, 0.3))
    s = np.sign(M.C[:, M.d0 + 59] - M.do)
    return win(M, np.where(g < q, s, -s), M.d0 + 60, M.d1 - 5)


sent("VIX 20-day high with RSI(5) over 75: long")(
    lambda c: c.swing((idx(c, "vix", "high") >= T.highest(idx(c, "vix", "high"), 20)) & (T.rsi(idx(c, "vix"), 5) >= 75), ph(c)))
sent("VIX 5% over its 10-day average, above the 200-day (Connors)")(
    lambda c: c.swing((idx(c, "vix") > 1.05 * T.sma(idx(c, "vix"), 10)) & over200(c), c.x.rsi(2) > 65, (idx(c, "vix") < 0.95 * T.sma(idx(c, "vix"), 10)) & ~over200(c), c.x.rsi(2) < 35))
sent("VIX RSI(2) over 90 with the market's under 30 (Connors)")(
    lambda c: c.swing((T.rsi(idx(c, "vix"), 2) > 90) & (c.x.rsi(2) < 30) & over200(c), c.x.rsi(2) > 65))
sent("VIX over its upper Bollinger band: long")(
    lambda c: c.swing(idx(c, "vix") > T.sma(idx(c, "vix"), 20) + 2 * T.stdev(np.nan_to_num(idx(c, "vix")), 20), ph(c)))
sent("VIX 50% over its one-month average: long six months (JP Morgan)")(lambda c: c.swing(idx(c, "vix") > 1.5 * T.sma(idx(c, "vix"), 21), None, keep=126))
sent("VIX under 15: long, over 25: out")(lambda c: c.state(idx(c, "vix") < 15))
sent("VIX under its 50-day average: long, over: short")(
    lambda c: c.state(idx(c, "vix") < T.sma(idx(c, "vix"), 50), idx(c, "vix") > T.sma(idx(c, "vix"), 50)))
sent("VIX term structure: long in contango, short in backwardation")(lambda c: c.state(idx(c, "vix") / idx(c, "vix3m") < 0.95, idx(c, "vix") / idx(c, "vix3m") > 1.0))
sent("Nasdaq fear over S&P fear (VXN/VIX) stretched: long")(
    lambda c: (lambda z: c.state(z > T.sma(z, 60) + 1.5 * T.stdev(np.nan_to_num(z), 60), z < T.sma(z, 60) - 1.5 * T.stdev(np.nan_to_num(z), 60)))(idx(c, "vxn") / idx(c, "vix")))
sent("bond volatility (MOVE) up a deviation: short", ("NQ", "ES", "GC", "SI", "6E", "6B", "6J"))(
    lambda c: (lambda z: c.state(z < T.sma(z, 20) - T.stdev(np.nan_to_num(z), 20), z > T.sma(z, 20) + T.stdev(np.nan_to_num(z), 20)))(idx(c, "move", old=1)))
sent("volatility risk premium: VIX over realized volatility, long")(
    lambda c: (lambda rv: c.state(idx(c, "vix") > rv + 2, idx(c, "vix") < rv - 2))(T.stdev(np.nan_to_num(np.log(c.c / L_(c.c))), 21) * np.sqrt(252) * 100))


def vix_band(c, k, fade):
    """the day's expected move from the last close of VIX (VXN for the Nasdaq): VIX / 16 percent of the open"""
    from r59_engine import run
    M = c.M
    v = T.lag(idx(c, "vxn" if M.name == "NQ" else "vix"))
    w = k * M.do * v / 1587.0
    B = M.bars(5)
    q = (B.t1 >= M.d0) & (B.t1 <= M.d1 - 60)
    up, dn_ = np.where(q, B.s(M.do + w), nan), np.where(q, B.s(M.do - w), nan)
    W = B.s(w)
    kw = dict(w=(M.d0, M.d1 - 60), jx=M.d1 - 5, maxtr=1, life=5)
    if fade:
        return run(B, np.where(B.c > dn_, dn_, nan), np.where(B.c < up, up, nan), etype=1, sL=dn_ - 0.5 * W, sS=up + 0.5 * W, tL=dn_ + 0.5 * W, tS=up - 0.5 * W, **kw)
    return run(B, up, dn_, etype=2, sL=up - 0.5 * W, sS=dn_ + 0.5 * W, **kw)


for _k in (0.5, 1.0):
    sent(f"VIX expected move x {_k:g}: fade the edge")(lambda c, k=_k: vix_band(c, k, True))
    sent(f"VIX expected move x {_k:g}: breakout")(lambda c, k=_k: vix_band(c, k, False))


# ================================================================================================ the runs
def runs(M, only=None):
    c = C(M)
    x = c.x
    if not OTHER:
        raise SystemExit("r59_daily.OTHER needs all seven markets first")
    for name, fam, f in SYS:
        if only is not None and name not in only:
            continue
        try:
            r = f(x)
        except NotImplementedError:                             # needs an intraday price (VWAP) or a larger chart
            continue
        L, S = np.asarray(r[0], bool), np.asarray(r[1], bool)
        xl, xs = (np.asarray(r[2], bool), np.asarray(r[3], bool)) if len(r) == 4 else (c.no, c.no)
        yield (name, fam, "daily flip") + hold(M, _pos(L, S, xl, xs, 10 ** 9, True))
        yield (name, fam, "daily 5 days") + hold(M, _pos(L, S, c.no, c.no, 5, True))
    for name, fam, f in R:
        if only is not None and name not in only:
            continue
        r = f(c)
        if r is None:
            continue
        g, b, n = r
        yield (name, fam, "daily", g, b * 0 if fam == "calendar" else b, n)
