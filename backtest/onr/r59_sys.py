#!/usr/bin/env python3
"""Round 59, part 1: chart systems with their published default settings (TradingView scripts, textbooks, blogs, YouTube).

Every system gives long and short signals at bar closes (and, where its rules have them, exit signals). Each one is run the
same way everywhere: 5, 15 and 60-minute bars in the market's day session and 15 and 60-minute bars around the clock, with
two exits: "flip" (its own exit or the opposite signal, flat at the session's end) and "bracket" (stop 1.5 ATR(14), target 3 ATR).
"""
import numpy as np
from numba import njit

import r59_ta as T
from r59_engine import NM, minute, run

SYS = []                                                        # (name, family, function)
nan = np.nan


def s_(name, fam):
    def d(f):
        SYS.append((name, fam, f))
        return f
    return d


def add(name, fam, f):
    SYS.append((name, fam, f))


class X:
    """one market on one timeframe, with remembered indicators"""

    def __init__(self, M, tf):
        B = M.bars(tf)
        self.M, self.B, self.tf = M, B, tf
        self.o, self.h, self.l, self.c, self.v, self.n = B.o, B.h, B.l, B.c, B.v, B.n
        self.hl2, self.tp, self.oc4 = (B.h + B.l) / 2, (B.h + B.l + B.c) / 3, (B.o + B.h + B.l + B.c) / 4
        self.m = {}
        self.sub = {}

    def g(self, key, f):
        if key not in self.m:
            self.m[key] = f()
        return self.m[key]

    def ema(self, n):
        return self.g(("ema", n), lambda: T.ema(self.c, n))

    def sma(self, n):
        return self.g(("sma", n), lambda: T.sma(self.c, n))

    def atr(self, n=14):
        return self.g(("atr", n), lambda: T.atr(self.h, self.l, self.c, n))

    def rsi(self, n=14):
        return self.g(("rsi", n), lambda: T.rsi(self.c, n))

    def std(self, n=20):
        return self.g(("std", n), lambda: T.stdev(self.c, n))

    def hh(self, n):
        return self.g(("hh", n), lambda: T.highest(self.h, n))

    def ll(self, n):
        return self.g(("ll", n), lambda: T.lowest(self.l, n))

    def macd(self):
        return self.g("macd", lambda: T.macd(self.c))

    def dmi(self, n=14):
        return self.g(("dmi", n), lambda: T.dmi(self.h, self.l, self.c, n))

    def cci(self, n=20):
        return self.g(("cci", n), lambda: T.cci(self.tp, n))

    def stoch(self, n=14, k=3, d=3):
        def f():
            q = T.sma(T.stoch(self.c, self.h, self.l, n), k)
            return q, T.sma(q, d)
        return self.g(("stoch", n, k, d), f)

    def st(self, n=10, k=3.0):
        return self.g(("st", n, k), lambda: T.supertrend(self.h, self.l, self.c, n, k))

    def ha(self):
        return self.g("ha", lambda: T.heikin(self.o, self.h, self.l, self.c))

    def mfi(self, n=14):
        def f():
            p = T.lag(self.tp)
            a, b = np.where(self.tp > p, self.tp * self.v, 0.0), np.where(self.tp < p, self.tp * self.v, 0.0)
            a, b = T.sma(a, n), T.sma(b, n)
            with np.errstate(all="ignore"):
                return np.where(b > 0, 100 - 100 / (1 + a / b), 100.0)
        return self.g(("mfi", n), f)

    def swings(self, a=2, b=2):
        """(confirmed swing high now, swing low now, last swing high, last swing low, the one before each)"""
        def f():
            p, q = T.pivots(self.h, self.l, a, b)
            return p, q, T.ffill(p), T.ffill(q), T.prev_event(p), T.prev_event(q)
        return self.g(("sw", a, b), f)

    def vwap(self, a=0, sd=False):
        """volume-weighted price from minute a of the session on (and its standard deviation)"""
        def f():
            use = self.B.t0 >= a
            w = np.where(use, self.v, 0.0)
            f0 = self.B.first[self.B.I]
            pv, vv, p2 = (np.r_[0.0, np.cumsum(z)] for z in (self.tp * w, w, self.tp ** 2 * w))
            i = np.arange(self.n) + 1
            with np.errstate(all="ignore"):
                s = vv[i] - vv[f0]
                m = np.where(s > 0, (pv[i] - pv[f0]) / s, nan)
                q = np.where(s > 0, (p2[i] - p2[f0]) / s - m * m, nan)
            return m, np.sqrt(np.maximum(q, 0))
        r = self.g(("vwap", a), f)
        return r if sd else r[0]

    def htf(self, tf2, f):
        """f on the larger chart, read at its last finished bar"""
        if tf2 not in self.sub:
            self.sub[tf2] = X(self.M, tf2)
        Y = self.sub[tf2]
        a = np.asarray(f(Y))
        B, F = self.B, Y.B.first[self.B.I]
        j = F + np.minimum(B.t1 // tf2, Y.B.last[B.I] - F) - 1
        r = a[np.maximum(j, 0)]
        return np.where(j >= 0, r, nan) if a.dtype != bool else (r & (j >= 0))


def L_(a, k=1):
    return T.lag(np.asarray(a, float), k)


# ---------------------------------------------------------------------------------------------- moving averages
def vwma(x, n):
    with np.errstate(all="ignore"):
        return T.sma(x.c * x.v, n) / T.sma(x.v, n)


MA = {
    "SMA": lambda x, n: x.sma(n), "EMA": lambda x, n: x.ema(n), "WMA": lambda x, n: T.wma(x.c, n), "Hull MA": lambda x, n: T.hma(x.c, n),
    "Smoothed MA": lambda x, n: T.rma(x.c, n), "DEMA": lambda x, n: T.dema(x.c, n), "TEMA": lambda x, n: T.tema(x.c, n),
    "Zero-lag EMA": lambda x, n: T.zlema(x.c, n), "ALMA": lambda x, n: T.alma(x.c, n), "Least-squares MA": lambda x, n: T.linreg(x.c, n)[0],
    "KAMA": lambda x, n: T.kama(x.c, n), "VIDYA": lambda x, n: T.vidya(x.c, n, 9), "T3": lambda x, n: T.t3(x.c, n),
    "McGinley": lambda x, n: T.mcginley(x.c, n), "Volume-weighted MA": lambda x, n: vwma(x, n),
}
for _k, _f in MA.items():
    add(f"{_k} 9/21 cross", "moving averages", lambda x, f=_f: (T.xup(f(x, 9), f(x, 21)), T.xdn(f(x, 9), f(x, 21))))
    add(f"{_k} 20/50 cross", "moving averages", lambda x, f=_f: (T.xup(f(x, 20), f(x, 50)), T.xdn(f(x, 20), f(x, 50))))
    add(f"price crosses {_k} 50", "moving averages", lambda x, f=_f: (T.xup(x.c, f(x, 50)), T.xdn(x.c, f(x, 50))))
add("EMA 5/13 cross", "moving averages", lambda x: (T.xup(x.ema(5), x.ema(13)), T.xdn(x.ema(5), x.ema(13))))
add("EMA 8/21 cross", "moving averages", lambda x: (T.xup(x.ema(8), x.ema(21)), T.xdn(x.ema(8), x.ema(21))))
add("EMA 12/26 cross", "moving averages", lambda x: (T.xup(x.ema(12), x.ema(26)), T.xdn(x.ema(12), x.ema(26))))
add("golden cross 50/200 SMA", "moving averages", lambda x: (T.xup(x.sma(50), x.sma(200)), T.xdn(x.sma(50), x.sma(200))))
add("EMA 50/200 cross", "moving averages", lambda x: (T.xup(x.ema(50), x.ema(200)), T.xdn(x.ema(50), x.ema(200))))


@s_("EMA ribbon 8/13/21/55 lines up", "moving averages")
def f(x):
    a, b, c, d = (x.ema(n) for n in (8, 13, 21, 55))
    u, v = (a > b) & (b > c) & (c > d), (a < b) & (b < c) & (c < d)
    return T.start(u), T.start(v), ~u, ~v


@s_("Guppy multiple averages cross", "moving averages")
def f(x):
    a = sum(x.ema(n) for n in (3, 5, 8, 10, 12, 15)) / 6
    b = sum(x.ema(n) for n in (30, 35, 40, 45, 50, 60)) / 6
    return T.xup(a, b), T.xdn(a, b)


@s_("Vegas tunnel (EMA 12, 144/169, 576/676)", "moving averages")
def f(x):
    hi, lo, e = np.maximum(x.ema(144), x.ema(169)), np.minimum(x.ema(144), x.ema(169)), x.ema(12)
    b1, b2 = np.maximum(x.ema(576), x.ema(676)), np.minimum(x.ema(576), x.ema(676))
    u, d = (x.c > hi) & (e > hi) & (lo > b1), (x.c < lo) & (e < lo) & (hi < b2)
    return T.start(u), T.start(d), x.c < lo, x.c > hi


@s_("three EMAs 9/21/55 pullback", "moving averages")
def f(x):
    a, b, c = x.ema(9), x.ema(21), x.ema(55)
    return (a > b) & (b > c) & (x.l <= b) & (x.c > a), (a < b) & (b < c) & (x.h >= b) & (x.c < a), x.c < c, x.c > c


@s_("bounce off the 200 EMA", "moving averages")
def f(x):
    e = x.ema(200)
    return (x.l <= e) & (x.c > e) & (L_(x.c) > L_(e)), (x.h >= e) & (x.c < e) & (L_(x.c) < L_(e)), x.c < e, x.c > e


@s_("Hull Suite 55 colour", "moving averages")
def f(x):
    h = T.hma(x.c, 55)
    d = np.where(h > L_(h, 2), 1.0, -1.0)
    return T.flips(d)


@s_("T3 8 slope", "moving averages")
def f(x):
    t = T.t3(x.c, 8)
    return T.flips(np.where(t > L_(t), 1.0, -1.0))


# ---------------------------------------------------------------------------------------------- trend followers
add("Supertrend 10/3", "trend followers", lambda x: T.flips(x.st()[0]))
add("Parabolic SAR", "trend followers", lambda x: T.flips(T.psar(x.h, x.l)[0]))


@njit(cache=True)
def _ut(c, nl):
    t = np.zeros(len(c))
    for i in range(1, len(c)):
        if nl[i] != nl[i]:
            t[i] = c[i]
            continue
        p = t[i - 1]
        if c[i] > p and c[i - 1] > p:
            t[i] = max(p, c[i] - nl[i])
        elif c[i] < p and c[i - 1] < p:
            t[i] = min(p, c[i] + nl[i])
        else:
            t[i] = c[i] - nl[i] if c[i] > p else c[i] + nl[i]
    return t


def utbot(x, key, n):
    return x.g(("ut", key, n), lambda: _ut(x.c, key * x.atr(n)))


add("UT Bot (1, 10)", "trend followers", lambda x: (T.xup(x.c, utbot(x, 1, 10)), T.xdn(x.c, utbot(x, 1, 10))))
add("UT Bot (2, 1) / (2, 300)", "trend followers", lambda x: (T.xup(x.c, utbot(x, 2, 300)), T.xdn(x.c, utbot(x, 2, 1))))


@njit(cache=True)
def _stoch_nan(y, n):
    r = np.full(len(y), np.nan)
    last = np.nan
    for i in range(n - 1, len(y)):
        a = b = y[i]
        for k in range(1, n):
            v = y[i - k]
            if v != v:
                a = np.nan
                break
            if v > a:
                a = v
            if v < b:
                b = v
        if a == a:
            last = 100 * (y[i] - b) / (a - b) if a > b else last
            r[i] = last
    return r


@njit(cache=True)
def _half(x):
    y = np.full(len(x), np.nan)
    v = np.nan
    for i in range(len(x)):
        if x[i] == x[i]:
            v = x[i] if v != v else v + 0.5 * (x[i] - v)
        y[i] = v
    return y


def stc(x, f=23, s=50, n=10):
    def g():
        m = x.ema(f) - x.ema(s)
        a = _half(_stoch_nan(m, n))
        return _half(_stoch_nan(a, n))
    return x.g(("stc", f, s, n), g)


@s_("UT Bot + Schaff trend cycle", "trend followers")
def f(x):
    s = stc(x, 27, 50, 80)
    return T.xup(x.c, utbot(x, 2, 300)) & (s > L_(s)) & (s < 25), T.xdn(x.c, utbot(x, 2, 1)) & (s < L_(s)) & (s > 75)


@s_("UT Bot + linear-regression candles", "trend followers")
def f(x):
    a, b = (T.linreg(z, 11)[0] for z in (x.o, x.c))
    g = T.sma(b, 7)
    return T.xup(x.c, utbot(x, 2, 300)) & (b > g) & (b > a), T.xdn(x.c, utbot(x, 2, 1)) & (b < g) & (b < a)


@njit(cache=True)
def _state(up, dn):
    """+1 after up, -1 after dn, kept in between"""
    y = np.zeros(len(up))
    v = 0.0
    for i in range(len(up)):
        if up[i]:
            v = 1.0
        elif dn[i]:
            v = -1.0
        y[i] = v
    return y


def ssl(x, n=10):
    return x.g(("ssl", n), lambda: _state(x.c > T.sma(x.h, n), x.c < T.sma(x.l, n)))


add("SSL channel 10", "trend followers", lambda x: T.flips(ssl(x)))
add("Gann HiLo activator 3", "trend followers", lambda x: T.flips(_state(x.c > L_(T.sma(x.h, 3)), x.c < L_(T.sma(x.l, 3)))))


@njit(cache=True)
def _halftrend(h, l, c, hh, ll, mh, ml):
    n = len(c)
    d = np.zeros(n)
    trend = nxt = 0
    mx, mn = l[0], h[0]
    for i in range(1, n):
        if mh[i] != mh[i]:
            continue
        if nxt == 1:
            mx = max(ll[i], mx)
            if mh[i] < mx and c[i] < l[i - 1]:
                trend, nxt, mn = 1, 0, hh[i]
        else:
            mn = min(hh[i], mn)
            if ml[i] > mn and c[i] > h[i - 1]:
                trend, nxt, mx = 0, 1, ll[i]
        d[i] = 1.0 if trend == 0 else -1.0
    return d


@s_("HalfTrend 2", "trend followers")
def f(x):
    # hh = the high at the highest bar of the last two, ll = the low at the lowest; mh / ml = averages of highs and lows
    return T.flips(_halftrend(x.h, x.l, x.c, x.hh(2), x.ll(2), T.sma(x.h, 2), T.sma(x.l, 2)))


@njit(cache=True)
def _rngfilt(c, r):
    f = np.full(len(c), np.nan)
    v = np.nan
    for i in range(len(c)):
        if r[i] == r[i]:
            if v != v:
                v = c[i]
            elif c[i] > v:
                v = max(v, c[i] - r[i])
            else:
                v = min(v, c[i] + r[i])
        f[i] = v
    return f


def _smooth(x, n, k):
    return T.ema(T.ema(np.abs(x.c - L_(x.c)), n), 2 * n - 1) * k


def _rf(x, r):
    f = _rngfilt(x.c, r)
    d = _state(f > L_(f), f < L_(f))
    s = _state((x.c > f) & (d > 0), (x.c < f) & (d < 0))
    return T.flips(s)


add("Range Filter 100/3", "trend followers", lambda x: _rf(x, _smooth(x, 100, 3.0)))
add("Twin Range Filter", "trend followers", lambda x: _rf(x, (_smooth(x, 27, 1.6) + _smooth(x, 55, 2.0)) / 2))


@s_("Chandelier exit 22/3", "trend followers")
def f(x):
    a = 3 * x.atr(22)
    return T.flips(T._supertrend(x.c, T.highest(x.c, 22) - a, T.lowest(x.c, 22) + a)[0])


@s_("ZLSMA 32 + chandelier exit 1/2", "trend followers")
def f(x):
    ho, hh, hl, hc = x.ha()
    a = 2 * T.atr(hh, hl, hc, 1)
    u, d = T.flips(T._supertrend(hc, T.highest(hc, 1) - a, T.lowest(hc, 1) + a)[0])
    e = T.linreg(x.c, 32)[0]
    z = 2 * e - T.linreg(np.nan_to_num(e, nan=x.c[0]), 32)[0]
    return u & (hc > z), d & (hc < z), hc < z, hc > z


@s_("Trend Magic (CCI 20, ATR 5)", "trend followers")
def f(x):
    a = T.sma(T.tr(x.h, x.l, x.c), 5)
    c = T.cci(x.c, 20)
    m = _magic(c, x.l - a, x.h + a)
    return T.xup(x.c, m), T.xdn(x.c, m)


@njit(cache=True)
def _magic(c, up, dn):
    y = np.zeros(len(c))
    v = np.nan
    for i in range(len(c)):
        if c[i] == c[i] and up[i] == up[i]:
            v = (up[i] if v != v or up[i] > v else v) if c[i] >= 0 else (dn[i] if v != v or dn[i] < v else v)
        y[i] = v
    return y


@s_("Follow Line (BB 21/1, ATR 5)", "trend followers")
def f(x):
    m, s, a = x.sma(21), x.std(21), x.atr(5)
    y = _follow(x.c > m + s, x.c < m - s, x.l - a, x.h + a)
    return T.flips(_state(y > L_(y), y < L_(y)))


@njit(cache=True)
def _follow(up, dn, a, b):
    y = np.zeros(len(a))
    v = np.nan
    for i in range(len(a)):
        if up[i] and a[i] == a[i]:
            v = a[i] if v != v else max(v, a[i])
        elif dn[i] and b[i] == b[i]:
            v = b[i] if v != v else min(v, b[i])
        y[i] = v
    return y


@s_("PMax (EMA 10, ATR 10/3)", "trend followers")
def f(x):
    e, a = x.ema(10), 3 * x.atr(10)
    d, ln = T._supertrend(e, e - a, e + a)
    return T.flips(d)


@njit(cache=True)
def _ott(m, p):
    ls = ss = np.nan
    d = 1
    y = np.full(len(m), np.nan)
    for i in range(len(m)):
        if m[i] != m[i]:
            continue
        f = m[i] * p * 0.01
        a, b = m[i] - f, m[i] + f
        if ls != ls:
            ls, ss = a, b
        pl, ps = ls, ss
        ls = max(a, pl) if m[i] > pl else a
        ss = min(b, ps) if m[i] < ps else b
        if d == -1 and m[i] > ps:
            d = 1
        elif d == 1 and m[i] < pl:
            d = -1
        q = ls if d == 1 else ss
        y[i] = q * (200 + p) / 200 if m[i] > q else q * (200 - p) / 200
    return y


@s_("OTT (VIDYA 2, 1.4%)", "trend followers")
def f(x):
    m = T.vidya(x.c, 2, 9)
    o = L_(_ott(m, 1.4), 2)
    return T.xup(m, o), T.xdn(m, o)


@s_("AlphaTrend (14, 1)", "trend followers")
def f(x):
    a = T.sma(T.tr(x.h, x.l, x.c), 14)
    y = _magic(np.nan_to_num(x.mfi(14), nan=50.0) - 50, x.l - a, x.h + a)
    return T.xup(y, L_(y, 2)), T.xdn(y, L_(y, 2))


@s_("Volumatic VIDYA", "trend followers")
def f(x):
    v = T.sma(T.vidya(x.c, 10, 20), 15)
    a = 2 * x.atr(200)
    d = _state(T.xup(x.c, v + a), T.xdn(x.c, v - a))
    return T.flips(d)


@s_("Smoothed Heikin-Ashi 10/10", "trend followers")
def f(x):
    o, h, l, c = (T.ema(z, 10) for z in (x.o, x.h, x.l, x.c))
    k = np.flatnonzero(np.isfinite(o))[0]
    ho, hh, hl, hc = T.heikin(o[k:], h[k:], l[k:], c[k:])
    a, b = T.ema(ho, 10), T.ema(hc, 10)
    d = np.r_[np.zeros(k), np.where(b > a, 1.0, -1.0)]
    return T.flips(d)


add("Heikin-Ashi colour change", "trend followers", lambda x: T.flips(np.where(x.ha()[3] > x.ha()[0], 1.0, -1.0)))


@s_("triple Supertrend + 200 EMA + StochRSI", "trend followers")
def f(x):
    d = x.st(12, 3.0)[0] + x.st(11, 2.0)[0] + x.st(10, 1.0)[0]
    k, q = stochrsi(x)
    e = x.ema(200)
    return (d >= 1) & (x.c > e) & T.xup(k, q) & (k < 20), (d <= -1) & (x.c < e) & T.xdn(k, q) & (k > 80), d < 0, d > 0


def stochrsi(x):
    def f():
        r = x.rsi(14)
        k = T.sma(_stoch_nan(r, 14), 3)
        return k, T.sma(k, 3)
    return x.g("stochrsi", f)


@s_("Supertrend + 200 EMA", "trend followers")
def f(x):
    u, d = T.flips(x.st()[0])
    return u & (x.c > x.ema(200)), d & (x.c < x.ema(200)), d, u


@s_("Parabolic SAR + 200 EMA + MACD", "trend followers")
def f(x):
    p = T.psar(x.h, x.l)[0]
    h = x.macd()[2]
    u, d = (p > 0) & (x.c > x.ema(200)) & (h > 0), (p < 0) & (x.c < x.ema(200)) & (h < 0)
    return T.start(u), T.start(d), p < 0, p > 0


# ---------------------------------------------------------------------------------------------- oscillators
def re_enter(a, lo, hi):
    """long when it climbs back over lo, short when it falls back under hi"""
    return T.xup(a, lo), T.xdn(a, hi)


add("RSI 14 back through 30/70", "oscillators", lambda x: re_enter(x.rsi(14), 30, 70))
add("RSI 14 crosses 50", "oscillators", lambda x: (T.xup(x.rsi(14), 50), T.xdn(x.rsi(14), 50)))
add("RSI 2 under 10 / over 90", "oscillators", lambda x: (T.xdn(x.rsi(2), 10), T.xup(x.rsi(2), 90), x.c > x.sma(5), x.c < x.sma(5)))
add("RSI 2 with the 200 SMA", "oscillators", lambda x: (T.xdn(x.rsi(2), 10) & (x.c > x.sma(200)), T.xup(x.rsi(2), 90) & (x.c < x.sma(200)), x.c > x.sma(5), x.c < x.sma(5)))
add("MACD signal cross", "oscillators", lambda x: (T.xup(x.macd()[0], x.macd()[1]), T.xdn(x.macd()[0], x.macd()[1])))
add("MACD zero cross", "oscillators", lambda x: (T.xup(x.macd()[0], 0), T.xdn(x.macd()[0], 0)))


@s_("Stochastic 14/3/3 cross in the zones", "oscillators")
def f(x):
    k, d = x.stoch()
    return T.xup(k, d) & (k < 20), T.xdn(k, d) & (k > 80)


add("CCI 20 through +100/-100 (trend)", "oscillators", lambda x: (T.xup(x.cci(), 100), T.xdn(x.cci(), -100), T.xdn(x.cci(), 0), T.xup(x.cci(), 0)))
add("CCI 20 back through -100/+100", "oscillators", lambda x: re_enter(x.cci(), -100, 100))
add("Schaff trend cycle 23/50/10", "oscillators", lambda x: re_enter(stc(x), 25, 75))


@s_("Stochastic RSI cross in the zones", "oscillators")
def f(x):
    k, d = stochrsi(x)
    return T.xup(k, d) & (k < 20), T.xdn(k, d) & (k > 80)


add("Williams %R 14 back through -80/-20", "oscillators", lambda x: re_enter(T.stoch(x.c, x.h, x.l, 14) - 100, -80, -20))


@s_("True strength index 25/13/13", "oscillators")
def f(x):
    m = np.diff(x.c, prepend=nan)
    t = 100 * T.ema(T.ema(m, 25), 13) / T.ema(T.ema(np.abs(m), 25), 13)
    s = T.ema(t, 13)
    return T.xup(t, s), T.xdn(t, s)


@s_("Coppock curve", "oscillators")
def f(x):
    with np.errstate(all="ignore"):
        r = 100 * (x.c / L_(x.c, 14) - 1) + 100 * (x.c / L_(x.c, 11) - 1)
    k = T.wma(np.nan_to_num(r), 10)
    return (k > L_(k)) & (L_(k) <= L_(k, 2)) & (k < 0), (k < L_(k)) & (L_(k) >= L_(k, 2)) & (k > 0)


@s_("Stochastic momentum index 10/3/3", "oscillators")
def f(x):
    hh, ll = x.hh(10), x.ll(10)
    a, b = T.ema(T.ema(x.c - (hh + ll) / 2, 3), 3), T.ema(T.ema(hh - ll, 3), 3)
    with np.errstate(all="ignore"):
        s = 200 * a / b
    g = T.ema(s, 3)
    return T.xup(s, g) & (s < -40), T.xdn(s, g) & (s > 40)


def wavetrend(x, n1=10, n2=21, m=4):
    def f():
        e = T.ema(x.tp, n1)
        d = T.ema(np.abs(x.tp - e), n1)
        with np.errstate(all="ignore"):
            a = T.ema((x.tp - e) / (0.015 * d), n2)
        return a, T.sma(a, m)
    return x.g(("wt", n1, n2, m), f)


@s_("WaveTrend 10/21 cross beyond 53", "oscillators")
def f(x):
    a, b = wavetrend(x)
    return T.xup(a, b) & (a < -53), T.xdn(a, b) & (a > 53)


@s_("WaveTrend 10/21 every cross", "oscillators")
def f(x):
    a, b = wavetrend(x)
    return T.xup(a, b), T.xdn(a, b)


@s_("VuManChu Cipher B", "oscillators")
def f(x):
    a, b = wavetrend(x, 9, 12, 3)
    with np.errstate(all="ignore"):
        q = np.where(x.h > x.l, (x.c - x.o) / (x.h - x.l) * 150, 0.0)
    m = T.sma(q, 60) - 2.5
    return T.xup(a, b) & (b <= -53) & (m > 0), T.xdn(a, b) & (b >= 53) & (m < 0)


def qqe(x, n, sf, k):
    """(smoothed RSI, trailing line)"""
    def f():
        r = T.ema(x.rsi(n), sf)
        w = 2 * n - 1
        d = T.ema(T.ema(np.abs(L_(r) - r), w), w) * k
        return r, _qqe(r, d)
    return x.g(("qqe", n, sf, k), f)


@njit(cache=True)
def _qqe(r, d):
    y = np.full(len(r), np.nan)
    lb = sb = np.nan
    t = 1
    p = np.nan
    for i in range(len(r)):
        if d[i] != d[i] or r[i] != r[i]:
            p = r[i]
            continue
        a, b = r[i] - d[i], r[i] + d[i]
        if lb != lb:
            lb, sb = a, b
        l0, s0 = lb, sb
        lb = max(l0, a) if p > l0 and r[i] > l0 else a
        sb = min(s0, b) if p < s0 and r[i] < s0 else b
        if p <= s0 and r[i] > s0:
            t = 1
        elif p >= l0 and r[i] < l0:
            t = -1
        y[i] = lb if t == 1 else sb
        p = r[i]
    return y


add("QQE 14/5/4.236", "oscillators", lambda x: (T.xup(*qqe(x, 14, 5, 4.236)), T.xdn(*qqe(x, 14, 5, 4.236))))


def qqemod(x):
    def f():
        r, t = qqe(x, 6, 5, 3.0)
        m, s = T.sma(t - 50, 50), T.stdev(np.nan_to_num(t - 50), 50)
        u, d = (r - 50 > 3) & (r - 50 > m + 0.35 * s), (r - 50 < -3) & (r - 50 < m - 0.35 * s)
        return u, d
    return x.g("qqemod", f)


add("QQE Mod colour", "oscillators", lambda x: (T.start(qqemod(x)[0]), T.start(qqemod(x)[1]), ~qqemod(x)[0], ~qqemod(x)[1]))


@s_("SSL Hybrid + QQE Mod + Waddah Attar", "trend followers")
def f(x):
    b, r = T.hma(x.c, 60), T.ema(T.tr(x.h, x.l, x.c), 60) * 0.2
    m = T.ema(x.c, 20) - T.ema(x.c, 40)
    t = (m - L_(m)) * 150
    e = 4 * x.std(20)
    q = T.rma(T.tr(x.h, x.l, x.c), 100) * 3.7
    u = (x.c > b + r) & qqemod(x)[0] & (t > e) & (t > q)
    d = (x.c < b - r) & qqemod(x)[1] & (-t > e) & (-t > q)
    return T.start(u), T.start(d), x.c < b, x.c > b


@s_("Laguerre RSI 0.7", "oscillators")
def f(x):
    return re_enter(T.laguerre_rsi(x.c, 0.7), 0.2, 0.8)


@s_("Fisher transform 9", "oscillators")
def f(x):
    y = _fisher(x.hl2, T.highest(x.hl2, 9), T.lowest(x.hl2, 9))
    return T.xup(y, L_(y)) & (y < -1.5), T.xdn(y, L_(y)) & (y > 1.5)


@njit(cache=True)
def _fisher(p, hh, ll):
    y = np.zeros(len(p))
    v = f = 0.0
    for i in range(len(p)):
        if hh[i] == hh[i] and hh[i] > ll[i]:
            v = 0.66 * ((p[i] - ll[i]) / (hh[i] - ll[i]) - 0.5) + 0.67 * v
            v = min(max(v, -0.999), 0.999)
        f = 0.5 * np.log((1 + v) / (1 - v)) + 0.5 * f
        y[i] = f
    return y


@s_("Inverse Fisher RSI 5/9", "oscillators")
def f(x):
    v = T.wma(np.nan_to_num(0.1 * (x.rsi(5) - 50)), 9)
    y = np.tanh(v)
    return T.xup(y, -0.5), T.xdn(y, 0.5)


def connors_rsi(x):
    def f():
        s = _streak(x.c)
        with np.errstate(all="ignore"):
            r = 100 * (x.c / L_(x.c) - 1)
        return (x.rsi(3) + T.rsi(s, 2) + _prank(np.nan_to_num(r), 100)) / 3
    return x.g("crsi", f)


@njit(cache=True)
def _streak(c):
    y = np.zeros(len(c))
    for i in range(1, len(c)):
        if c[i] > c[i - 1]:
            y[i] = max(y[i - 1], 0) + 1
        elif c[i] < c[i - 1]:
            y[i] = min(y[i - 1], 0) - 1
    return y


@njit(cache=True)
def _prank(r, n):
    y = np.full(len(r), np.nan)
    for i in range(n, len(r)):
        k = 0
        for j in range(1, n + 1):
            k += r[i - j] < r[i]
        y[i] = 100.0 * k / n
    return y


add("Connors RSI under 10 / over 90", "oscillators", lambda x: (T.xdn(connors_rsi(x), 10), T.xup(connors_rsi(x), 90), x.c > x.sma(5), x.c < x.sma(5)))


@s_("Relative vigor index 10", "oscillators")
def f(x):
    def w(z):
        return (z + 2 * L_(z) + 2 * L_(z, 2) + L_(z, 3)) / 6
    with np.errstate(all="ignore"):
        r = T.sma(w(x.c - x.o), 10) / T.sma(w(x.h - x.l), 10)
    s = w(r)
    return T.xup(r, s), T.xdn(r, s)


add("Awesome oscillator zero cross", "oscillators", lambda x: (T.xup(T.sma(x.hl2, 5) - T.sma(x.hl2, 34), 0), T.xdn(T.sma(x.hl2, 5) - T.sma(x.hl2, 34), 0)))
add("Momentum 10 zero cross", "oscillators", lambda x: (T.xup(x.c, L_(x.c, 10)), T.xdn(x.c, L_(x.c, 10))))
add("Chande momentum 14 back through 50", "oscillators", lambda x: re_enter(T.cmo(x.c, 14), -0.5, 0.5))


@s_("TRIX 15/9", "oscillators")
def f(x):
    e = T.ema(T.ema(T.ema(np.log(x.c), 15), 15), 15)
    t = e - L_(e)
    s = T.ema(t, 9)
    return T.xup(t, s), T.xdn(t, s)


@s_("Detrended price oscillator 21", "oscillators")
def f(x):
    d = x.c - L_(x.sma(21), 11)
    return T.xup(d, 0), T.xdn(d, 0)


add("Qstick 8", "oscillators", lambda x: (T.xup(T.sma(x.c - x.o, 8), 0), T.xdn(T.sma(x.c - x.o, 8), 0)))


@s_("Balance of power 14", "oscillators")
def f(x):
    with np.errstate(all="ignore"):
        b = T.sma(np.where(x.h > x.l, (x.c - x.o) / (x.h - x.l), 0.0), 14)
    return T.xup(b, 0), T.xdn(b, 0)


@s_("Polarized fractal efficiency 10/5", "oscillators")
def f(x):
    d = (x.c - L_(x.c, 9)) / x.atr(14)
    s = T.sma(np.sqrt((np.diff(x.c, prepend=nan) / x.atr(14)) ** 2 + 1), 9) * 9
    p = T.ema(np.sign(d) * 100 * np.sqrt(d ** 2 + 81) / s, 5)
    return T.xup(p, 50), T.xdn(p, -50), T.xdn(p, 0), T.xup(p, 0)


@s_("Ultimate oscillator 7/14/28", "oscillators")
def f(x):
    p = L_(x.c)
    bp, tr = x.c - np.fmin(x.l, p), np.fmax(x.h, p) - np.fmin(x.l, p)
    a = [T.sma(bp, n) / T.sma(tr, n) for n in (7, 14, 28)]
    return re_enter(100 * (4 * a[0] + 2 * a[1] + a[2]) / 7, 30, 70)


@s_("Know Sure Thing signal cross", "oscillators")
def f(x):
    k = sum(w * T.sma(np.nan_to_num(x.c / L_(x.c, n) - 1), m) for w, n, m in ((1, 10, 10), (2, 15, 10), (3, 20, 10), (4, 30, 15)))
    s = T.sma(k, 9)
    return T.xup(k, s), T.xdn(k, s)


# ---------------------------------------------------------------------------------------------- trend strength
@s_("Aroon 14 cross", "trend strength")
def f(x):
    u, d = _aroon(x.h, x.l, 14)
    return T.xup(u, d), T.xdn(u, d)


@njit(cache=True)
def _aroon(h, l, n):
    u, d = np.full(len(h), np.nan), np.full(len(h), np.nan)
    for i in range(n, len(h)):
        a = b = 0
        for k in range(1, n + 1):
            if h[i - k] > h[i - a]:
                a = k
            if l[i - k] < l[i - b]:
                b = k
        u[i], d[i] = 100 * (n - a) / n, 100 * (n - b) / n
    return u, d


@s_("DMI cross with ADX over 25", "trend strength")
def f(x):
    p, m, a = x.dmi()
    return T.xup(p, m) & (a > 25), T.xdn(p, m) & (a > 25), T.xdn(p, m), T.xup(p, m)


@s_("ADX rises through 25", "trend strength")
def f(x):
    p, m, a = x.dmi()
    q = T.xup(a, 25)
    return q & (p > m), q & (m > p), m > p, p > m


@s_("Vortex 14 cross", "trend strength")
def f(x):
    t = T.sma(T.tr(x.h, x.l, x.c), 14)
    p, m = T.sma(np.abs(x.h - L_(x.l)), 14) / t, T.sma(np.abs(x.l - L_(x.h)), 14) / t
    return T.xup(p, m), T.xdn(p, m)


@s_("Random walk index 14", "trend strength")
def f(x):
    a = x.atr(14) * np.sqrt(14)
    u, d = (x.h - L_(x.l, 14)) / a, (L_(x.h, 14) - x.l) / a
    return T.xup(u, 1) & (u > d), T.xup(d, 1) & (d > u), u < 1, d < 1


@s_("Trend intensity index 30/60", "trend strength")
def f(x):
    d = x.c - x.sma(60)
    u, v = T.sma(np.where(np.isnan(d), nan, np.maximum(d, 0)), 30), T.sma(np.where(np.isnan(d), nan, np.maximum(-d, 0)), 30)
    with np.errstate(all="ignore"):
        t = 100 * u / (u + v)
    return T.xup(t, 80), T.xdn(t, 20), T.xdn(t, 50), T.xup(t, 50)


@s_("Vertical horizontal filter 28 + SMA 20", "trend strength")
def f(x):
    v = (T.highest(x.c, 28) - T.lowest(x.c, 28)) / (T.sma(np.abs(np.diff(x.c, prepend=nan)), 28) * 28)
    q = T.xup(v, 0.35)
    return q & (x.c > x.sma(20)), q & (x.c < x.sma(20)), x.c < x.sma(20), x.c > x.sma(20)


def chop(x, n=14):
    return x.g(("chop", n), lambda: 100 * np.log10(T.sma(T.tr(x.h, x.l, x.c), n) * n / (x.hh(n) - x.ll(n))) / np.log10(n))


@s_("Choppiness 14 falls under 38.2", "trend strength")
def f(x):
    q = T.xdn(chop(x), 38.2)
    return q & (x.c > x.ema(20)), q & (x.c < x.ema(20)), x.c < x.ema(20), x.c > x.ema(20)


@s_("Choppiness over 61.8: fade the band", "trend strength")
def f(x):
    q = chop(x) > 61.8
    m, s = x.sma(20), x.std(20)
    return q & T.xdn(x.c, m - 2 * s), q & T.xup(x.c, m + 2 * s), x.c > m, x.c < m


@s_("linear regression slope 20", "trend strength")
def f(x):
    b = T.linreg(x.c, 20)[1]
    return T.xup(b, 0), T.xdn(b, 0)


@s_("Kaufman efficiency ratio 10 over 0.6", "trend strength")
def f(x):
    e = np.abs(x.c - L_(x.c, 10)) / (T.sma(np.abs(np.diff(x.c, prepend=nan)), 10) * 10)
    q = T.xup(e, 0.6)
    return q & (x.c > L_(x.c, 10)), q & (x.c < L_(x.c, 10)), x.c < x.ema(10), x.c > x.ema(10)


@s_("Elder Impulse", "trend strength")
def f(x):
    e, h = x.ema(13), x.macd()[2]
    u, d = (e > L_(e)) & (h > L_(h)), (e < L_(e)) & (h < L_(h))
    return T.start(u), T.start(d), d, u


@s_("Elder-ray 13", "trend strength")
def f(x):
    e = x.ema(13)
    b, a = x.l - e, x.h - e
    return (e > L_(e)) & (b < 0) & (b > L_(b)), (e < L_(e)) & (a > 0) & (a < L_(a)), e < L_(e), e > L_(e)


@s_("Elder triple screen", "trend strength")
def f(x):
    t = x.htf(min(x.tf * 4, 240), lambda y: np.sign(y.macd()[2] - L_(y.macd()[2])))
    f2 = T.ema((x.c - L_(x.c)) * x.v, 2)
    return (t > 0) & T.xup(f2, 0), (t < 0) & T.xdn(f2, 0), t < 0, t > 0


# ---------------------------------------------------------------------------------------------- bands and channels
@s_("Bollinger 20/2 fade", "bands and channels")
def f(x):
    m, s = x.sma(20), x.std(20)
    return T.xup(x.c, m - 2 * s), T.xdn(x.c, m + 2 * s), x.c > m, x.c < m


@s_("Bollinger 20/2 breakout", "bands and channels")
def f(x):
    m, s = x.sma(20), x.std(20)
    return T.xup(x.c, m + 2 * s), T.xdn(x.c, m - 2 * s), x.c < m, x.c > m


@s_("Bollinger + RSI 30/70 fade", "bands and channels")
def f(x):
    m, s, r = x.sma(20), x.std(20), x.rsi(14)
    return T.start((x.c < m - 2 * s) & (r < 30)), T.start((x.c > m + 2 * s) & (r > 70)), x.c > m, x.c < m


@s_("Bollinger + Stochastic fade", "bands and channels")
def f(x):
    m, s, (k, d) = x.sma(20), x.std(20), x.stoch()
    return (x.l < m - 2 * s) & T.xup(k, d) & (k < 25), (x.h > m + 2 * s) & T.xdn(k, d) & (k > 75), x.c > m, x.c < m


@s_("Bollinger %B with money flow", "bands and channels")
def f(x):
    m, s, q = x.sma(20), x.std(20), x.mfi(10)
    b = (x.c - m + 2 * s) / (4 * s)
    return T.start((b > 0.8) & (q > 80)), T.start((b < 0.2) & (q < 20)), x.c < m, x.c > m


def squeeze(x):
    def f():
        m, s, r = x.sma(20), x.std(20), T.sma(T.tr(x.h, x.l, x.c), 20)
        on = (2 * s < 1.5 * r)
        z = x.c - ((x.hh(20) + x.ll(20)) / 2 + m) / 2
        return on, T.linreg(np.nan_to_num(z), 20)[0]
    return x.g("sqz", f)


@s_("Squeeze Momentum (LazyBear)", "bands and channels")
def f(x):
    on, v = squeeze(x)
    r = T.lagb(on) & ~on
    return r & (v > 0) & (v > L_(v)), r & (v < 0) & (v < L_(v)), v < L_(v), v > L_(v)


@s_("TTM Squeeze, out after two weaker bars", "bands and channels")
def f(x):
    on, v = squeeze(x)
    r = T.lagb(on) & ~on
    a, b = v < L_(v), v > L_(v)
    return r & (v > 0), r & (v < 0), a & T.lagb(a), b & T.lagb(b)


@s_("Bollinger squeeze (narrowest of 125) breakout", "bands and channels")
def f(x):
    m, s = x.sma(20), x.std(20)
    w = s / m
    q = T.since(w <= T.lowest(np.nan_to_num(w, nan=1.0), 125)) <= 10
    return q & T.xup(x.c, m + 2 * s), q & T.xdn(x.c, m - 2 * s), x.c < m, x.c > m


@s_("Keltner 20/2 breakout", "bands and channels")
def f(x):
    e, a = x.ema(20), 2 * x.atr(10)
    return T.xup(x.c, e + a), T.xdn(x.c, e - a), x.c < e, x.c > e


@s_("Keltner 20/2 fade", "bands and channels")
def f(x):
    e, a = x.ema(20), 2 * x.atr(10)
    return T.xup(x.c, e - a), T.xdn(x.c, e + a), x.c > e, x.c < e


@s_("Donchian 20 breakout, 10 exit", "bands and channels")
def f(x):
    a, b, p, q = L_(x.hh(20)), L_(x.ll(20)), L_(x.hh(10)), L_(x.ll(10))
    return T.start(x.c > a), T.start(x.c < b), x.c < q, x.c > p


@s_("Donchian 55 breakout, 20 exit", "bands and channels")
def f(x):
    a, b, p, q = L_(x.hh(55)), L_(x.ll(55)), L_(x.hh(20)), L_(x.ll(20))
    return T.start(x.c > a), T.start(x.c < b), x.c < q, x.c > p


@s_("STARC bands 6/15/2 fade", "bands and channels")
def f(x):
    m, a = x.sma(6), 2 * x.atr(15)
    return T.xdn(x.l, m - a), T.xup(x.h, m + a), x.c > m, x.c < m


@s_("standard-error bands 21 breakout", "bands and channels")
def f(x):
    v, b, e = T.linreg(x.c, 21)
    v, e = T.sma(v, 3), T.sma(e, 3)
    return T.xup(x.c, v + 2 * e), T.xdn(x.c, v - 2 * e), x.c < v, x.c > v


@s_("regression channel 100/2 fade", "bands and channels")
def f(x):
    v, b, e = T.linreg(x.c, 100)
    return T.xup(x.c, v - 2 * e), T.xdn(x.c, v + 2 * e), x.c > v, x.c < v


@s_("Nadaraya-Watson envelope 8/3 (no repaint)", "bands and channels")
def f(x):
    w = np.exp(-(np.arange(100) ** 2) / 128.0)
    y = T.fir(x.c, w / w.sum())
    a = 3 * T.sma(np.abs(x.c - y), 499)
    return T.xdn(x.c, y - a), T.xup(x.c, y + a), x.c > y, x.c < y


@s_("rational quadratic kernel (8, 8)", "bands and channels")
def f(x):
    w = (1 + np.arange(26) ** 2 / (2.0 * 8 * 64)) ** -8.0
    y = T.fir(x.c, w / w.sum())
    return T.flips(np.where(y > L_(y), 1.0, -1.0))


@s_("Gaussian channel 144/4", "bands and channels")
def f(x):
    y, a = T.gauss(x.tp, 144, 4), T.gauss(np.nan_to_num(T.tr(x.h, x.l, x.c)), 144, 4) * 1.414
    return T.xup(x.c, y + a) & (y > L_(y)), T.xdn(x.c, y - a) & (y < L_(y)), T.xdn(x.c, y + a), T.xup(x.c, y - a)


@s_("Ichimoku cross above/below the cloud", "bands and channels")
def f(x):
    a, b = (x.hh(9) + x.ll(9)) / 2, (x.hh(26) + x.ll(26)) / 2
    s1, s2 = L_((a + b) / 2, 25), L_((x.hh(52) + x.ll(52)) / 2, 25)
    return T.xup(a, b) & (x.c > np.fmax(s1, s2)), T.xdn(a, b) & (x.c < np.fmin(s1, s2)), T.xdn(a, b), T.xup(a, b)


@s_("Ichimoku cloud breakout", "bands and channels")
def f(x):
    a, b = (x.hh(9) + x.ll(9)) / 2, (x.hh(26) + x.ll(26)) / 2
    s1, s2 = L_((a + b) / 2, 25), L_((x.hh(52) + x.ll(52)) / 2, 25)
    return T.xup(x.c, np.maximum(s1, s2)), T.xdn(x.c, np.minimum(s1, s2)), x.c < b, x.c > b


@s_("VWAP cross", "bands and channels")
def f(x):
    w = x.vwap(0)
    return T.xup(x.c, w), T.xdn(x.c, w)


@s_("9 EMA crosses VWAP", "bands and channels")
def f(x):
    w = x.vwap(0)
    return T.xup(x.ema(9), w), T.xdn(x.ema(9), w)


@s_("VWAP 2-deviation fade", "bands and channels")
def f(x):
    w, s = x.vwap(0, True)
    return T.xup(x.c, w - 2 * s), T.xdn(x.c, w + 2 * s), x.c > w, x.c < w


@s_("VWAP 1-deviation trend", "bands and channels")
def f(x):
    w, s = x.vwap(0, True)
    return T.xup(x.c, w + s), T.xdn(x.c, w - s), x.c < w, x.c > w


@s_("VWAP pullback in the trend", "bands and channels")
def f(x):
    w, e, g = x.vwap(0), x.ema(20), x.ema(50)
    return (x.l <= w) & (x.c > w) & (e > g) & (L_(x.c) > L_(w)), (x.h >= w) & (x.c < w) & (e < g) & (L_(x.c) < L_(w)), x.c < w, x.c > w


# ---------------------------------------------------------------------------------------------- Ehlers and machine learning
@s_("MAMA/FAMA cross", "Ehlers")
def f(x):
    a, b = x.g("mama", lambda: T.mama(x.hl2))
    return T.xup(a, b), T.xdn(a, b)


add("super smoother 10/48 cross", "Ehlers", lambda x: (T.xup(T.supersmoother(x.c, 10), T.supersmoother(x.c, 48)), T.xdn(T.supersmoother(x.c, 10), T.supersmoother(x.c, 48))))


@s_("simple decycler 125 cross", "Ehlers")
def f(x):
    d = x.c - T.highpass(x.c, 125)
    return T.xup(x.c, d * 1.0), T.xdn(x.c, d * 1.0)


@njit(cache=True)
def _itrend(p, a):
    y = p.copy()
    for i in range(6, len(p)):
        y[i] = (a - a * a / 4) * p[i] + 0.5 * a * a * p[i - 1] - (a - 0.75 * a * a) * p[i - 2] + 2 * (1 - a) * y[i - 1] - (1 - a) ** 2 * y[i - 2]
    return y


@s_("instantaneous trendline 0.07", "Ehlers")
def f(x):
    y = _itrend(x.hl2, 0.07)
    t = 2 * y - L_(y, 2)
    return T.xup(t, y), T.xdn(t, y)


@njit(cache=True)
def _cyber(p, a):
    s = p.copy()
    y = np.zeros(len(p))
    for i in range(6, len(p)):
        s[i] = (p[i] + 2 * p[i - 1] + 2 * p[i - 2] + p[i - 3]) / 6
        y[i] = (1 - 0.5 * a) ** 2 * (s[i] - 2 * s[i - 1] + s[i - 2]) + 2 * (1 - a) * y[i - 1] - (1 - a) ** 2 * y[i - 2]
    return y


@s_("Cyber cycle 0.07", "Ehlers")
def f(x):
    y = _cyber(x.hl2, 0.07)
    return T.xup(y, L_(y)), T.xdn(y, L_(y))


@s_("center of gravity 10", "Ehlers")
def f(x):
    w = np.arange(1, 11.0)
    g = -T.fir(x.hl2, w) / (T.sma(x.hl2, 10) * 10)
    return T.xup(g, L_(g)), T.xdn(g, L_(g))


@njit(cache=True)
def _knn(F, c, start, back, k):
    """Lorentzian-distance vote of the k nearest past bars (every 4th), each voting with its next 4 bars' direction"""
    n = len(c)
    y = np.zeros(n)
    m = F.shape[1]
    G = F
    for i in range(start, n):
        dist = np.full(k, 1e18)
        vote = np.zeros(k)
        far = 1e18
        for j in range(4, back, 4):
            p = i - j
            d = 0.0
            for q in range(m):
                d += np.log1p(abs(G[i, q] - G[p, q]))
                if d >= far:
                    break
            if d < far:
                a = 0
                for q in range(k):
                    if dist[q] > dist[a]:
                        a = q
                dist[a] = d
                vote[a] = 1.0 if c[p + 4] > c[p] else (-1.0 if c[p + 4] < c[p] else 0.0)
                far = dist.max()
        y[i] = vote.sum()
    return y


@s_("Lorentzian classification (8 neighbours)", "machine learning")
def f(x):
    a, b = wavetrend(x, 10, 11, 4)
    F = np.c_[x.rsi(14) / 100, np.tanh(a / 60) / 2, np.tanh(x.cci(20) / 150) / 2, x.dmi(20)[2] / 100, x.rsi(9) / 100]
    p = _knn(np.nan_to_num(F), x.c, 2200, 2000, 8)
    s = _state(p > 0, p < 0)
    return T.flips(s)


# ---------------------------------------------------------------------------------------------- volume
@s_("OBV crosses its EMA 20", "volume")
def f(x):
    d = np.sign(np.nan_to_num(np.diff(x.c, prepend=x.c[0])))
    q = np.cumsum(d * x.v)
    e = T.ema(q, 20)
    return T.xup(q, e), T.xdn(q, e)


def mfv(x):
    with np.errstate(all="ignore"):
        return np.where(x.h > x.l, ((x.c - x.l) - (x.h - x.c)) / (x.h - x.l), 0.0) * x.v


@s_("Chaikin money flow 20", "volume")
def f(x):
    q = T.sma(mfv(x), 20) / T.sma(x.v, 20)
    return T.xup(q, 0.05), T.xdn(q, -0.05), T.xdn(q, 0), T.xup(q, 0)


@s_("Chaikin oscillator 3/10", "volume")
def f(x):
    a = np.cumsum(mfv(x))
    q = T.ema(a, 3) - T.ema(a, 10)
    return T.xup(q, 0), T.xdn(q, 0)


add("money flow index 14 back through 20/80", "volume", lambda x: re_enter(x.mfi(14), 20, 80))


@s_("Force index 13", "volume")
def f(x):
    q = T.ema((x.c - L_(x.c)) * x.v, 13)
    return T.xup(q, 0), T.xdn(q, 0)


@s_("Klinger 34/55/13", "volume")
def f(x):
    t = np.where(x.tp > L_(x.tp), 1.0, -1.0)
    q = T.ema(t * x.v, 34) - T.ema(t * x.v, 55)
    s = T.ema(q, 13)
    return T.xup(q, s), T.xdn(q, s)


@s_("ease of movement 14", "volume")
def f(x):
    with np.errstate(all="ignore"):
        q = np.where(x.v > 0, (x.hl2 - L_(x.hl2)) * (x.h - x.l) / x.v, 0.0)
    q = T.sma(np.nan_to_num(q), 14)
    return T.xup(q, 0), T.xdn(q, 0)


@s_("volume price trend crosses its EMA 20", "volume")
def f(x):
    with np.errstate(all="ignore"):
        q = np.cumsum(np.nan_to_num(x.c / L_(x.c) - 1) * x.v)
    e = T.ema(q, 20)
    return T.xup(q, e), T.xdn(q, e)


@s_("volume zone oscillator 14", "volume")
def f(x):
    q = 100 * T.ema(np.where(x.c > L_(x.c), x.v, -x.v), 14) / T.ema(x.v, 14)
    return T.xup(q, -40), T.xdn(q, 40)


@s_("volume spike with the bar (2x average)", "volume")
def f(x):
    q = x.v > 2 * L_(T.sma(x.v, 20))
    return q & (x.c > x.o) & (x.c > L_(x.hh(10))), q & (x.c < x.o) & (x.c < L_(x.ll(10)))


@s_("volume climax reversal (3x average)", "volume")
def f(x):
    q = x.v > 3 * L_(T.sma(x.v, 20))
    with np.errstate(all="ignore"):
        p = np.where(x.h > x.l, (x.c - x.l) / (x.h - x.l), 0.5)
    return q & (x.l < L_(x.ll(20))) & (p > 0.5), q & (x.h > L_(x.hh(20))) & (p < 0.5)


@s_("VSA: no supply / no demand", "volume")
def f(x):
    q = (x.v < L_(x.v)) & (x.v < L_(x.v, 2)) & (x.h - x.l < x.atr(14))
    return q & (x.c < L_(x.c)) & (x.c > x.ema(50)), q & (x.c > L_(x.c)) & (x.c < x.ema(50)), x.c < x.ema(50), x.c > x.ema(50)


# ---------------------------------------------------------------------------------------------- swings, divergences, structure
def divergence(x, y, hidden=False):
    """price against oscillator y at swing points (5 bars each side)"""
    p, q = T.pivots(x.h, x.l, 5, 5)
    hi, lo = np.isfinite(p), np.isfinite(q)
    y5 = L_(y, 5)
    a, b = np.where(hi, y5, nan), np.where(lo, y5, nan)
    ph, pl, oh, ol = T.prev_event(p), T.prev_event(q), T.prev_event(a), T.prev_event(b)
    if hidden:
        return lo & (q > pl) & (b < ol), hi & (p < ph) & (a > oh)
    return lo & (q < pl) & (b > ol), hi & (p > ph) & (a < oh)


add("RSI divergence", "swings and structure", lambda x: divergence(x, x.rsi(14)))
add("RSI hidden divergence", "swings and structure", lambda x: divergence(x, x.rsi(14), True))
add("MACD divergence", "swings and structure", lambda x: divergence(x, x.macd()[2]))
add("OBV divergence", "swings and structure", lambda x: divergence(x, np.cumsum(np.sign(np.nan_to_num(np.diff(x.c, prepend=x.c[0]))) * x.v)))


@s_("support/resistance break with volume (15/15)", "swings and structure")
def f(x):
    _, _, r, s, _, _ = x.swings(15, 15)
    o = 100 * (T.ema(x.v, 5) - T.ema(x.v, 10)) / T.ema(x.v, 10)
    return T.xup(x.c, r) & (o > 20), T.xdn(x.c, s) & (o > 20)


@njit(cache=True)
def _tl(c, p, q, sl):
    """LuxAlgo trendlines with breaks: lines from the last swings, falling / rising by sl a bar"""
    n = len(c)
    u, d = np.full(n, np.nan), np.full(n, np.nan)
    a = b = sa = sb = np.nan
    for i in range(n):
        if p[i] == p[i]:
            a, sa = p[i], sl[i]
        else:
            a -= sa
        if q[i] == q[i]:
            b, sb = q[i], sl[i]
        else:
            b += sb
        u[i], d[i] = a, b
    return u, d


@s_("trendlines with breaks (14, 1)", "swings and structure")
def f(x):
    p, q = T.pivots(x.h, x.l, 14, 14)
    s = x.atr(14) / 14
    u, d = _tl(x.c, np.where(np.isfinite(p), p - 14 * s, nan), np.where(np.isfinite(q), q + 14 * s, nan), s)
    return T.xup(x.c, u), T.xdn(x.c, d)


@njit(cache=True)
def _line2(p, q, b):
    """lines through the last two swing highs / lows (confirmed b bars late), extended"""
    n = len(p)
    u, d = np.full(n, np.nan), np.full(n, np.nan)
    i1 = i2 = j1 = j2 = -1
    a1 = a2 = b1 = b2 = np.nan
    for i in range(n):
        if p[i] == p[i]:
            i1, a1, i2, a2 = i2, a2, i - b, p[i]
        if q[i] == q[i]:
            j1, b1, j2, b2 = j2, b2, i - b, q[i]
        if i1 >= 0:
            u[i] = a2 + (a2 - a1) / (i2 - i1) * (i - i2)
        if j1 >= 0:
            d[i] = b2 + (b2 - b1) / (j2 - j1) * (i - j2)
    return u, d


@s_("trendline break (last two swings)", "swings and structure")
def f(x):
    p, q, h, l, h1, l1 = x.swings(5, 5)
    u, d = _line2(p, q, 5)
    return T.xup(x.c, u) & (h < h1), T.xdn(x.c, d) & (l > l1)


@s_("trendline bounce", "swings and structure")
def f(x):
    p, q, h, l, h1, l1 = x.swings(5, 5)
    u, d = _line2(p, q, 5)
    return (l > l1) & (x.l <= d) & (x.c > d) & (L_(x.c) > L_(d)), (h < h1) & (x.h >= u) & (x.c < u) & (L_(x.c) < L_(u))


@s_("break of structure (swings 5/5)", "swings and structure")
def f(x):
    _, _, h, l, _, _ = x.swings(5, 5)
    return T.xup(x.c, h), T.xdn(x.c, l)


@s_("change of character (first break against the trend)", "swings and structure")
def f(x):
    _, _, h, l, _, _ = x.swings(5, 5)
    return T.flips(_state(T.xup(x.c, h), T.xdn(x.c, l)))


@s_("swing failure (sweep and close back)", "swings and structure")
def f(x):
    _, _, h, l, _, _ = x.swings(5, 5)
    return (x.l < l) & (x.c > l) & (L_(x.c) > l), (x.h > h) & (x.c < h) & (L_(x.c) < h)


@s_("Williams Alligator with fractals", "swings and structure")
def f(x):
    j, t, l = L_(T.rma(x.hl2, 13), 8), L_(T.rma(x.hl2, 8), 5), L_(T.rma(x.hl2, 5), 3)
    _, _, h, q, _, _ = x.swings(2, 2)
    u, d = (l > t) & (t > j), (l < t) & (t < j)
    return u & T.xup(x.c, h) & (h > t), d & T.xdn(x.c, q) & (q < t), x.c < j, x.c > j


@s_("Alligator lines open", "swings and structure")
def f(x):
    j, t, l = L_(T.rma(x.hl2, 13), 8), L_(T.rma(x.hl2, 8), 5), L_(T.rma(x.hl2, 5), 3)
    u, d = (l > t) & (t > j), (l < t) & (t < j)
    return T.start(u), T.start(d), ~u, ~d


@s_("Bill Williams: awesome saucer with fractal", "swings and structure")
def f(x):
    a = T.sma(x.hl2, 5) - T.sma(x.hl2, 34)
    u = (a > 0) & (a > L_(a)) & (L_(a) < L_(a, 2)) & (L_(a, 2) < L_(a, 3))
    d = (a < 0) & (a < L_(a)) & (L_(a) > L_(a, 2)) & (L_(a, 2) > L_(a, 3))
    return u, d, a < 0, a > 0


@njit(cache=True)
def _td(c):
    """TD setup count: +n closes below the close 4 bars before (buy setup), -n above"""
    y = np.zeros(len(c))
    for i in range(4, len(c)):
        if c[i] < c[i - 4]:
            y[i] = y[i - 1] + 1 if y[i - 1] > 0 else 1
        elif c[i] > c[i - 4]:
            y[i] = y[i - 1] - 1 if y[i - 1] < 0 else -1
    return y


add("TD Sequential setup 9", "swings and structure", lambda x: (_td(x.c) == 9, _td(x.c) == -9))


@njit(cache=True)
def _td13(c, h, l, s):
    u, d = np.zeros(len(c), np.bool_), np.zeros(len(c), np.bool_)
    nb = ns = 0
    ab = as_ = False
    for i in range(4, len(c)):
        if s[i] == 9:
            ab, nb, as_ = True, 0, False
        elif s[i] == -9:
            as_, ns, ab = True, 0, False
        if ab and c[i] <= l[i - 2]:
            nb += 1
            if nb == 13:
                u[i], ab = True, False
        if as_ and c[i] >= h[i - 2]:
            ns += 1
            if ns == 13:
                d[i], as_ = True, False
    return u, d


add("TD Sequential countdown 13", "swings and structure", lambda x: _td13(x.c, x.h, x.l, _td(x.c)))


@njit(cache=True)
def _renko(c, h, l, size, rev):
    """direction of ATR bricks built on closes; a reversal needs rev bricks"""
    d = np.zeros(len(c))
    v = c[0]
    s = 0
    for i in range(len(c)):
        z = size[i]
        if z != z or z <= 0:
            continue
        while True:
            if s >= 0 and c[i] >= v + z:
                v, s = v + z, 1
            elif s <= 0 and c[i] <= v - z:
                v, s = v - z, -1
            elif s > 0 and c[i] <= v - rev * z:
                v, s = v - rev * z, -1
            elif s < 0 and c[i] >= v + rev * z:
                v, s = v + rev * z, 1
            else:
                break
        d[i] = s
    return d


add("Renko (ATR 14 bricks) turn", "swings and structure", lambda x: T.flips(_renko(x.c, x.h, x.l, x.atr(14), 2)))
add("point and figure (3-box) turn", "swings and structure", lambda x: T.flips(_renko(x.c, x.h, x.l, x.atr(14), 3)))


# ---------------------------------------------------------------------------------------------- multi-indicator recipes
@s_("Stochastic, then RSI > 50, then MACD cross", "recipes")
def f(x):
    k, d = x.stoch()
    a = T.since((k < 20) & (d < 20)) < T.since((k > 80) & (d > 80))
    r = x.rsi(14)
    m, s, _ = x.macd()
    return a & (r > 50) & T.xup(m, s), ~a & (r < 50) & T.xdn(m, s), k > 80, k < 20


@s_("Heikin-Ashi + 200 EMA + StochRSI", "recipes")
def f(x):
    o, h, l, c = x.ha()
    k, d = stochrsi(x)
    e = x.ema(200)
    q = T.since(T.xup(k, d) & (k < 20)) <= 5
    r = T.since(T.xdn(k, d) & (k > 80)) <= 5
    u, v = (c > o) & (np.abs(l - o) < 0.05 * (h - l + 1e-12)), (c < o) & (np.abs(h - o) < 0.05 * (h - l + 1e-12))
    return T.start(u & q & (x.c > e)), T.start(v & r & (x.c < e)), c < o, c > o


@s_("9/21 EMA + VWAP + RSI 50", "recipes")
def f(x):
    w, r = x.vwap(0), x.rsi(14)
    return T.xup(x.ema(9), x.ema(21)) & (x.c > w) & (r > 50), T.xdn(x.ema(9), x.ema(21)) & (x.c < w) & (r < 50), x.ema(9) < x.ema(21), x.ema(9) > x.ema(21)


@s_("MACD cross on the VWAP side", "recipes")
def f(x):
    w = x.vwap(0)
    m, s, _ = x.macd()
    return T.xup(m, s) & (x.c > w), T.xdn(m, s) & (x.c < w), T.xdn(m, s), T.xup(m, s)


@s_("5 EMA: break of the bar that left it (Power of Stocks)", "recipes")
def f(x):
    e = x.ema(5)
    u, d = x.h < e, x.l > e
    return T.lagb(u) & (x.c > L_(x.h)), T.lagb(d) & (x.c < L_(x.l))


@s_("Williams Vix Fix 22", "recipes")
def f(x):
    a, b = T.highest(x.c, 22), T.lowest(x.c, 22)
    w, z = (a - x.l) / a * 100, (x.h - b) / b * 100

    def q(v):
        v = np.nan_to_num(v)
        return (v >= T.sma(v, 20) + 2 * T.stdev(v, 20)) | (v >= 0.85 * T.highest(v, 50))
    p, r = q(w), q(z)
    return T.lagb(p) & ~p, T.lagb(r) & ~r


@s_("RSI 50 + 20/50 EMA + ADX 20", "recipes")
def f(x):
    a = x.dmi()[2]
    u = (x.ema(20) > x.ema(50)) & (a > 20) & T.xup(x.rsi(14), 50)
    d = (x.ema(20) < x.ema(50)) & (a > 20) & T.xdn(x.rsi(14), 50)
    return u, d, x.ema(20) < x.ema(50), x.ema(20) > x.ema(50)


@s_("Raschke Holy Grail (ADX 14 > 30, 20 EMA touch)", "recipes")
def f(x):
    p, m, a = x.dmi()
    e = x.ema(20)
    q = (a > 30) & (a > L_(a))
    t, r = T.lagb(q & (p > m) & (x.l <= e)), T.lagb(q & (m > p) & (x.h >= e))
    return t & (x.c > L_(x.h)), r & (x.c < L_(x.l)), x.c < L_(x.ll(5)), x.c > L_(x.hh(5))


@s_("Raschke Anti (Stochastic 7/4/10 hook)", "recipes")
def f(x):
    k = T.sma(T.stoch(x.c, x.h, x.l, 7), 4)
    d = T.sma(k, 10)
    u = (d > L_(d)) & (k > L_(k)) & (L_(k) < L_(k, 2)) & (L_(k, 2) < L_(k, 3))
    v = (d < L_(d)) & (k < L_(k)) & (L_(k) > L_(k, 2)) & (L_(k, 2) > L_(k, 3))
    return u, v


@s_("Raschke 3/10 oscillator zero cross pullback", "recipes")
def f(x):
    m = x.sma(3) - x.sma(10)
    s = T.sma(m, 16)
    return (s > 0) & T.xup(m, 0), (s < 0) & T.xdn(m, 0), s < 0, s > 0


@s_("Al Brooks: second entry (high 2 / low 2)", "recipes")
def f(x):
    e = x.ema(20)
    a, b = _second(x.h, x.l, x.c, e)
    return a, b


@njit(cache=True)
def _second(h, l, c, e):
    n = len(h)
    u, d = np.zeros(n, np.bool_), np.zeros(n, np.bool_)
    a = b = 0
    da = db = False
    for i in range(1, n):
        if h[i] < h[i - 1]:
            da = True
        if da and h[i] > h[i - 1]:
            a += 1
            da = False
            if a == 2:
                u[i] = c[i] > e[i] and c[i] > h[i - 1]
        if h[i] >= max(h[i - 1], h[max(i - 2, 0)], h[max(i - 10, 0)]) and a >= 2:
            a = 0
        if l[i] > l[i - 1]:
            db = True
        if db and l[i] < l[i - 1]:
            b += 1
            db = False
            if b == 2:
                d[i] = c[i] < e[i] and c[i] < l[i - 1]
        if l[i] <= min(l[i - 1], l[max(i - 2, 0)], l[max(i - 10, 0)]) and b >= 2:
            b = 0
    return u, d


# ---------------------------------------------------------------------------------------------- candlestick patterns
def cs(x):
    """bodies, wicks and the 10-bar trend before the pattern"""
    def f():
        b, r = np.abs(x.c - x.o), x.h - x.l
        top, bot = x.h - np.maximum(x.c, x.o), np.minimum(x.c, x.o) - x.l
        a = T.sma(b, 10)
        m = x.sma(10)
        return dict(b=b, r=r, top=top, bot=bot, a=L_(a), up=x.c > x.o, dn=x.c < x.o, tu=L_(x.c) > L_(m), td=L_(x.c) < L_(m))
    return x.g("cs", f)


def pat(name):
    def d(f):
        SYS.append((name, "candlesticks", lambda x: f(x, cs(x))))
        return f
    return d


@pat("hammer / shooting star")
def f(x, q):
    return q["td"] & (q["bot"] >= 2 * q["b"]) & (q["top"] <= 0.1 * q["r"]) & (q["r"] > 0), q["tu"] & (q["top"] >= 2 * q["b"]) & (q["bot"] <= 0.1 * q["r"]) & (q["r"] > 0)


@pat("inverted hammer / hanging man")
def f(x, q):
    return q["td"] & (q["top"] >= 2 * q["b"]) & (q["bot"] <= 0.1 * q["r"]) & (q["r"] > 0), q["tu"] & (q["bot"] >= 2 * q["b"]) & (q["top"] <= 0.1 * q["r"]) & (q["r"] > 0)


@pat("engulfing")
def f(x, q):
    po, pc = L_(x.o), L_(x.c)
    return q["td"] & q["up"] & (pc < po) & (x.c >= po) & (x.o <= pc) & (q["b"] > L_(q["b"])), q["tu"] & q["dn"] & (pc > po) & (x.c <= po) & (x.o >= pc) & (q["b"] > L_(q["b"]))


@pat("harami")
def f(x, q):
    po, pc, lb = L_(x.o), L_(x.c), T.lagb(q["b"] > q["a"])
    return q["td"] & lb & (pc < po) & q["up"] & (x.c < po) & (x.o > pc), q["tu"] & lb & (pc > po) & q["dn"] & (x.c > po) & (x.o < pc)


@pat("piercing line / dark cloud")
def f(x, q):
    po, pc = L_(x.o), L_(x.c)
    m = (po + pc) / 2
    return q["td"] & T.lagb(q["b"] > q["a"]) & (pc < po) & (x.o <= pc) & (x.c > m) & (x.c < po), q["tu"] & T.lagb(q["b"] > q["a"]) & (pc > po) & (x.o >= pc) & (x.c < m) & (x.c > po)


@pat("morning star / evening star")
def f(x, q):
    b1, s = T.lagb(q["b"] > q["a"], 2), T.lagb(q["b"] < 0.5 * q["a"])
    m = (L_(x.o, 2) + L_(x.c, 2)) / 2
    return b1 & s & T.lagb(q["dn"], 2) & T.lagb(q["td"], 2) & q["up"] & (x.c > m), b1 & s & T.lagb(q["up"], 2) & T.lagb(q["tu"], 2) & q["dn"] & (x.c < m)


@pat("three white soldiers / black crows")
def f(x, q):
    u, d = q["up"] & (q["b"] > 0.7 * q["a"]), q["dn"] & (q["b"] > 0.7 * q["a"])
    return u & T.lagb(u) & T.lagb(u, 2) & (x.c > L_(x.c)) & (L_(x.c) > L_(x.c, 2)), d & T.lagb(d) & T.lagb(d, 2) & (x.c < L_(x.c)) & (L_(x.c) < L_(x.c, 2))


@pat("three inside up / down")
def f(x, q):
    po, pc = L_(x.o, 2), L_(x.c, 2)
    i = T.lagb(q["b"] > q["a"], 2)
    return i & (pc < po) & (L_(x.c) < po) & (L_(x.o) > pc) & T.lagb(q["up"]) & q["up"] & (x.c > po), i & (pc > po) & (L_(x.c) > po) & (L_(x.o) < pc) & T.lagb(q["dn"]) & q["dn"] & (x.c < po)


@pat("three outside up / down")
def f(x, q):
    po, pc = L_(x.o, 2), L_(x.c, 2)
    return (pc < po) & (L_(x.c) > po) & (L_(x.o) <= pc) & q["up"] & (x.c > L_(x.c)) & T.lagb(q["td"]), (pc > po) & (L_(x.c) < po) & (L_(x.o) >= pc) & q["dn"] & (x.c < L_(x.c)) & T.lagb(q["tu"])


@pat("tweezer bottom / top")
def f(x, q):
    e = 0.05 * x.atr(14)
    return q["td"] & (np.abs(x.l - L_(x.l)) <= e) & T.lagb(q["dn"]) & q["up"], q["tu"] & (np.abs(x.h - L_(x.h)) <= e) & T.lagb(q["up"]) & q["dn"]


@pat("marubozu")
def f(x, q):
    m = (q["b"] >= 0.95 * q["r"]) & (q["b"] > 1.5 * q["a"])
    return m & q["up"], m & q["dn"]


@pat("belt hold")
def f(x, q):
    return q["td"] & q["up"] & (q["bot"] <= 0.02 * q["r"]) & (q["b"] > 1.3 * q["a"]), q["tu"] & q["dn"] & (q["top"] <= 0.02 * q["r"]) & (q["b"] > 1.3 * q["a"])


@pat("dragonfly / gravestone doji")
def f(x, q):
    d = (q["b"] <= 0.1 * q["r"]) & (q["r"] > 0.7 * x.atr(14))
    return q["td"] & d & (q["top"] <= 0.1 * q["r"]), q["tu"] & d & (q["bot"] <= 0.1 * q["r"])


@pat("doji, then the next bar's direction")
def f(x, q):
    d = T.lagb((q["b"] <= 0.1 * q["r"]) & (q["r"] > 0))
    return d & T.lagb(q["td"]) & (x.c > L_(x.h)), d & T.lagb(q["tu"]) & (x.c < L_(x.l))


@pat("three-line strike")
def f(x, q):
    d3 = T.lagb(q["dn"]) & T.lagb(q["dn"], 2) & T.lagb(q["dn"], 3)
    u3 = T.lagb(q["up"]) & T.lagb(q["up"], 2) & T.lagb(q["up"], 3)
    return d3 & q["up"] & (x.c > L_(x.o, 3)), u3 & q["dn"] & (x.c < L_(x.o, 3))


@pat("rising / falling three methods")
def f(x, q):
    big = T.lagb(q["b"] > 1.2 * q["a"], 4)
    hi, lo = L_(x.h, 4), L_(x.l, 4)
    ins = np.ones(x.n, bool)
    for k in (1, 2, 3):
        ins &= (L_(x.h, k) < hi) & (L_(x.l, k) > lo)
    return big & T.lagb(q["up"], 4) & ins & (x.c > hi), big & T.lagb(q["dn"], 4) & ins & (x.c < lo)


@pat("pin bar (wick two thirds)")
def f(x, q):
    return (q["bot"] >= 0.66 * q["r"]) & (q["r"] > x.atr(14)), (q["top"] >= 0.66 * q["r"]) & (q["r"] > x.atr(14))


@pat("railroad tracks")
def f(x, q):
    e = (q["b"] > 1.5 * q["a"]) & T.lagb(q["b"] > 1.5 * q["a"]) & (np.abs(x.c - L_(x.o)) < 0.25 * q["b"])
    return e & q["up"] & T.lagb(q["dn"]), e & q["dn"] & T.lagb(q["up"])


@pat("inside bar breakout")
def f(x, q):
    i = (L_(x.h) < L_(x.h, 2)) & (L_(x.l) > L_(x.l, 2))
    return i & (x.c > L_(x.h, 2)), i & (x.c < L_(x.l, 2))


@pat("outside bar")
def f(x, q):
    o = (x.h > L_(x.h)) & (x.l < L_(x.l))
    return o & (x.c > L_(x.h)), o & (x.c < L_(x.l))


@pat("key reversal bar")
def f(x, q):
    return (x.l < L_(x.ll(10))) & (x.c > L_(x.h)), (x.h > L_(x.hh(10))) & (x.c < L_(x.l))


@pat("three-bar play")
def f(x, q):
    big = T.lagb(q["r"] > 1.5 * x.atr(14), 1)
    m = (L_(x.h) + L_(x.l)) / 2
    return big & T.lagb(q["up"]) & (x.l > m) & (x.h > L_(x.h)) & (x.c > L_(x.h)), big & T.lagb(q["dn"]) & (x.h < m) & (x.l < L_(x.l)) & (x.c < L_(x.l))


@pat("four-bar momentum fade")
def f(x, q):
    u, d = q["up"], q["dn"]
    return d & T.lagb(d) & T.lagb(d, 2) & T.lagb(d, 3), u & T.lagb(u) & T.lagb(u, 2) & T.lagb(u, 3)


@pat("narrowest bar of 7, then the break")
def f(x, q):
    n = T.lagb(q["r"] <= T.lowest(q["r"], 7))
    return n & (x.c > L_(x.h)), n & (x.c < L_(x.l))


@pat("The Strat 2-1-2 continuation")
def f(x, q):
    h1, l1, h2, l2, h3, l3 = (L_(z, k) for k in (1, 2, 3) for z in (x.h, x.l))
    ins, two_u, two_d = (h1 <= h2) & (l1 >= l2), (h2 > h3) & (l2 >= l3), (l2 < l3) & (h2 <= h3)
    return ins & two_u & (x.c > h1), ins & two_d & (x.c < l1)


@pat("The Strat 2-1-2 reversal")
def f(x, q):
    h1, l1, h2, l2, h3, l3 = (L_(z, k) for k in (1, 2, 3) for z in (x.h, x.l))
    ins, two_u, two_d = (h1 <= h2) & (l1 >= l2), (h2 > h3) & (l2 >= l3), (l2 < l3) & (h2 <= h3)
    return ins & two_d & (x.c > h1), ins & two_u & (x.c < l1)


@pat("The Strat 3-1-2")
def f(x, q):
    h1, l1, h2, l2, h3, l3 = (L_(z, k) for k in (1, 2, 3) for z in (x.h, x.l))
    ins, three = (h1 <= h2) & (l1 >= l2), (h2 > h3) & (l2 < l3)
    return ins & three & (x.c > h1), ins & three & (x.c < l1)


@pat("The Strat 2-2 reversal")
def f(x, q):
    h1, l1, h2, l2 = (L_(z, k) for k in (1, 2) for z in (x.h, x.l))
    return (l1 < l2) & (h1 <= h2) & (x.c > h1), (h1 > h2) & (l1 >= l2) & (x.c < l1)


@pat("Hikkake")
def f(x, q):
    a, b = np.zeros(x.n, bool), np.zeros(x.n, bool)
    for k in (2, 3, 4):                                         # inside bar k bars ago, a false break right after it, the turn within 3 bars
        ins = (L_(x.h, k) < L_(x.h, k + 1)) & (L_(x.l, k) > L_(x.l, k + 1))
        dn_ = (L_(x.h, k - 1) < L_(x.h, k)) & (L_(x.l, k - 1) < L_(x.l, k))
        up_ = (L_(x.h, k - 1) > L_(x.h, k)) & (L_(x.l, k - 1) > L_(x.l, k))
        a |= ins & dn_ & (x.c > L_(x.h, k)) & (L_(x.c) <= L_(x.h, k))
        b |= ins & up_ & (x.c < L_(x.l, k)) & (L_(x.c) >= L_(x.l, k))
    return a, b


# ---------------------------------------------------------------------------------------------- chart patterns from swing points
def zz(x, n=5):
    """the last five alternating swing points as (price, is_high, bar) with 1 = newest, known once confirmed"""
    p, q = T.pivots(x.h, x.l, n, n)
    return x.g(("zz", n), lambda: _zz(p, q, n))


@njit(cache=True)
def _zz(p, q, b):
    n = len(p)
    P = np.full((6, n), np.nan)
    I = np.zeros((6, n), np.int64)
    S = np.zeros(n)                                             # +1: the newest swing is a high
    N = np.zeros(n, np.bool_)                                   # a swing was confirmed or moved on this bar
    v = np.full(6, np.nan)
    ix = np.zeros(6, np.int64)
    s = 0
    for i in range(n):
        for t, z in ((1, p[i]), (-1, q[i])):
            if z == z:
                if s == t:
                    if (z - v[0]) * t > 0:
                        v[0], ix[0] = z, i - b
                        N[i] = True
                else:
                    v[1:] = v[:-1].copy()
                    ix[1:] = ix[:-1].copy()
                    v[0], ix[0], s = z, i - b, t
                    N[i] = True
        P[:, i] = v
        I[:, i] = ix
        S[i] = s
    return P, I, S, N


def harmonic(b0, b1, c0, c1, d0, d1):
    """XABCD: AB/XA in [b0, b1], BC/AB in [c0, c1], AD/XA in [d0, d1]"""
    def f(x):
        P, I, S, N = zz(x)
        d, c, b, a, X0 = P[0], P[1], P[2], P[3], P[4]
        xa, ab, bc, ad = np.abs(a - X0), np.abs(b - a), np.abs(c - b), np.abs(d - a)
        with np.errstate(all="ignore"):
            k = N & (ab / xa >= b0) & (ab / xa <= b1) & (bc / ab >= c0) & (bc / ab <= c1) & (ad / xa >= d0) & (ad / xa <= d1)
        return k & (S < 0), k & (S > 0)
    return f


add("Gartley", "chart patterns", harmonic(0.55, 0.69, 0.382, 0.886, 0.72, 0.85))
add("Bat", "chart patterns", harmonic(0.382, 0.5, 0.382, 0.886, 0.82, 0.95))
add("Butterfly", "chart patterns", harmonic(0.72, 0.85, 0.382, 0.886, 1.2, 1.7))
add("Crab", "chart patterns", harmonic(0.382, 0.618, 0.382, 0.886, 1.5, 1.75))


@s_("AB=CD", "chart patterns")
def f(x):
    P, I, S, N = zz(x)
    d, c, b, a = P[0], P[1], P[2], P[3]
    with np.errstate(all="ignore"):
        k = N & (np.abs(c - b) / np.abs(b - a) >= 0.5) & (np.abs(c - b) / np.abs(b - a) <= 0.8) & (np.abs(np.abs(d - c) / np.abs(b - a) - 1) <= 0.1)
    return k & (S < 0), k & (S > 0)


@s_("three drives", "chart patterns")
def f(x):
    P, I, S, N = zz(x)
    with np.errstate(all="ignore"):
        r = np.abs(P[0] - P[2]) / np.abs(P[2] - P[4])
    k = N & (r > 0.7) & (r < 1.4)
    return k & (S < 0) & (P[0] < P[2]) & (P[2] < P[4]), k & (S > 0) & (P[0] > P[2]) & (P[2] > P[4])


@s_("head and shoulders", "chart patterns")
def f(x):
    P, I, S, N = zz(x)
    a = x.atr(14)
    q = np.abs(P[0] - P[4]) < 1.0 * a
    top = q & (S > 0) & (P[2] > P[0] + 0.5 * a) & (P[2] > P[4] + 0.5 * a)
    bot = q & (S < 0) & (P[2] < P[0] - 0.5 * a) & (P[2] < P[4] - 0.5 * a)
    neck = (P[1] + P[3]) / 2
    return bot & T.xup(x.c, neck), top & T.xdn(x.c, neck)


@s_("double top / bottom neckline break", "chart patterns")
def f(x):
    P, I, S, N = zz(x)
    q = np.abs(P[0] - P[2]) < 0.5 * x.atr(14)
    return q & (S < 0) & T.xup(x.c, P[1]), q & (S > 0) & T.xdn(x.c, P[1])


@s_("triple top / bottom break", "chart patterns")
def f(x):
    P, I, S, N = zz(x)
    a = 0.6 * x.atr(14)
    q = (np.abs(P[0] - P[2]) < a) & (np.abs(P[2] - P[4]) < a)
    return q & (S < 0) & T.xup(x.c, np.fmax(P[1], P[3])), q & (S > 0) & T.xdn(x.c, np.fmin(P[1], P[3]))


@s_("triangle breakout (lower highs, higher lows)", "chart patterns")
def f(x):
    P, I, S, N = zz(x)
    hi, hi2, lo, lo2 = np.where(S > 0, P[0], P[1]), np.where(S > 0, P[2], P[3]), np.where(S > 0, P[1], P[0]), np.where(S > 0, P[3], P[2])
    q = (hi < hi2) & (lo > lo2)
    return q & T.xup(x.c, hi), q & T.xdn(x.c, lo)


@s_("flag: impulse, then break of the pause", "chart patterns")
def f(x):
    a = x.atr(14)
    up, dn_ = L_(x.c, 5) - L_(x.c, 10) > 2.5 * L_(a, 5), L_(x.c, 10) - L_(x.c, 5) > 2.5 * L_(a, 5)
    h, l = L_(x.hh(5)), L_(x.ll(5))
    small = (h - l) < 1.5 * a
    return up & small & (x.c > h), dn_ & small & (x.c < l)


@s_("Wolfe wave", "chart patterns")
def f(x):
    P, I, S, N = zz(x)
    p5, p4, p3, p2, p1 = P[0], P[1], P[2], P[3], P[4]
    k = N & np.isfinite(p1)
    with np.errstate(all="ignore"):
        ln = p1 + (p3 - p1) / np.maximum(I[2] - I[4], 1) * (I[0] - I[4])
    bull = (S < 0) & (p3 < p1) & (p5 < ln) & (p4 > p1) & (p4 < p2)
    bear = (S > 0) & (p3 > p1) & (p5 > ln) & (p4 < p1) & (p4 > p2)
    return k & bull, k & bear


@s_("1-2-3 reversal (break of point 2)", "chart patterns")
def f(x):
    P, I, S, N = zz(x)
    return (S < 0) & (P[0] > P[2]) & (P[1] < P[3]) & T.xup(x.c, P[1]), (S > 0) & (P[0] < P[2]) & (P[1] > P[3]) & T.xdn(x.c, P[1])


@s_("Fibonacci 61.8% pullback", "chart patterns")
def f(x):
    P, I, S, N = zz(x, 10)
    a, b = P[0], P[1]                                           # newest swing a, the one before it b
    f6 = a - 0.618 * (a - b)
    big = np.abs(a - b) > 3 * x.atr(14)
    return big & (S > 0) & (x.l <= f6) & (x.c > f6) & (L_(x.c) > f6), big & (S < 0) & (x.h >= f6) & (x.c < f6) & (L_(x.c) < f6)


@s_("Fibonacci golden pocket with the 200 EMA", "chart patterns")
def f(x):
    P, I, S, N = zz(x, 10)
    a, b, e = P[0], P[1], x.ema(200)
    f5 = a - 0.65 * (a - b)
    return (S > 0) & (x.c > e) & (x.l <= f5) & (x.c > x.o) & (x.c > b), (S < 0) & (x.c < e) & (x.h >= f5) & (x.c < x.o) & (x.c < b)


# ---------------------------------------------------------------------------------------------- the runs
def windows(M):
    d0, d1 = M.d0, M.d1
    return {"day": ((d0, d1 - 30), d1 - 5), "all": ((minute("18:15"), minute("15:30")), minute("16:35"))}


PLAN = ((5, "day"), (15, "day"), (60, "day"), (15, "all"), (60, "all"))


def runs(M, only=None):
    """yields (name, family, variant, gross, bench, trades)"""
    W = windows(M)
    for tf in (5, 15, 60):
        x = X(M, tf)
        a = x.atr(14)
        for name, fam, f in SYS:
            if only and name not in only:
                continue
            r = f(x)
            L, S = r[0], r[1]
            xl, xs = (r[2], r[3]) if len(r) == 4 else (None, None)
            for t, w in PLAN:
                if t != tf:
                    continue
                ww, jx = W[w]
                yield (name, fam, f"{tf}m {w} flip") + run(x.B, L, S, xL=xl, xS=xs, rev=True, w=ww, jx=jx)
                yield (name, fam, f"{tf}m {w} bracket") + run(x.B, L, S, sL=x.c - 1.5 * a, sS=x.c + 1.5 * a, tL=x.c + 3 * a, tS=x.c - 3 * a, w=ww, jx=jx)
        x.m.clear()
        x.sub.clear()
