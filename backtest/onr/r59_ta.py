#!/usr/bin/env python3
"""Round 59: indicator library (plain formulas on one-dimensional series, as TradingView's Pine built-ins define them)."""
import math

import numpy as np
from numba import njit

NAN = np.nan


@njit(cache=True)
def sma(x, n):
    y = np.full(len(x), np.nan)
    s = 0.0
    c = 0
    for i in range(len(x)):
        if x[i] != x[i]:
            s = 0.0
            c = 0
            continue
        s += x[i]
        c += 1
        if c > n:
            s -= x[i - n]
            c = n
        if c == n:
            y[i] = s / n
        if i % 100000 == 0 and c == n:                 # stop rounding errors from building up
            s = x[i - n + 1:i + 1].sum()
    return y


@njit(cache=True)
def _exp(x, a, n):
    """exponential average with weight a, started from the simple average of its first n values"""
    y = np.full(len(x), np.nan)
    v = np.nan
    s = 0.0
    c = 0
    for i in range(len(x)):
        if x[i] != x[i]:
            y[i] = v
            continue
        if v != v:
            s += x[i]
            c += 1
            if c == n:
                v = s / n
        else:
            v += a * (x[i] - v)
        y[i] = v
    return y


def ema(x, n):
    return _exp(np.asarray(x, float), 2.0 / (n + 1), int(n))


def rma(x, n):
    return _exp(np.asarray(x, float), 1.0 / n, int(n))


@njit(cache=True)
def wma(x, n):
    y = np.full(len(x), np.nan)
    d = n * (n + 1) / 2
    for i in range(n - 1, len(x)):
        s = 0.0
        for k in range(n):
            s += x[i - k] * (n - k)
        y[i] = s / d
    return y


def hma(x, n):
    return wma(2 * wma(x, n // 2) - wma(x, n), int(round(math.sqrt(n))))


@njit(cache=True)
def highest(x, n):
    y = np.full(len(x), np.nan)
    for i in range(n - 1, len(x)):
        m = x[i]
        for k in range(1, n):
            if x[i - k] > m:
                m = x[i - k]
        y[i] = m
    return y


def lowest(x, n):
    return -highest(-x, n)


@njit(cache=True)
def stdev(x, n):
    y = np.full(len(x), np.nan)
    for i in range(n - 1, len(x)):
        m = 0.0
        for k in range(n):
            m += x[i - k]
        m /= n
        s = 0.0
        for k in range(n):
            s += (x[i - k] - m) ** 2
        y[i] = math.sqrt(s / n)
    return y


@njit(cache=True)
def linreg(x, n):
    """(end value, slope per bar, standard error) of the least-squares line over the last n bars"""
    v, b, e = np.full(len(x), np.nan), np.full(len(x), np.nan), np.full(len(x), np.nan)
    mx = (n - 1) / 2
    sxx = n * (n * n - 1) / 12
    for i in range(n - 1, len(x)):
        my = 0.0
        for k in range(n):
            my += x[i - n + 1 + k]
        my /= n
        sxy = syy = 0.0
        for k in range(n):
            d = x[i - n + 1 + k] - my
            sxy += (k - mx) * d
            syy += d * d
        s = sxy / sxx
        b[i] = s
        v[i] = my + s * mx
        e[i] = math.sqrt(max(syy - s * sxy, 0.0) / max(n - 2, 1))
    return v, b, e


def lag(x, k=1):
    y = np.empty(len(x))
    y[:k] = np.nan
    y[k:] = x[:-k]
    return y


def lagb(x, k=1):
    y = np.zeros(len(x), bool)
    y[k:] = x[:-k]
    return y


def xup(a, b):
    """a crosses above b on this bar"""
    a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))
    y = np.zeros(len(a), bool)
    y[1:] = (a[1:] > b[1:]) & (a[:-1] <= b[:-1])
    return y


def xdn(a, b):
    a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))
    y = np.zeros(len(a), bool)
    y[1:] = (a[1:] < b[1:]) & (a[:-1] >= b[:-1])
    return y


def start(x):
    """a condition that has just become true"""
    return x & ~lagb(x)


def tr(h, l, c):
    p = lag(c)
    return np.where(np.isfinite(p), np.maximum(h - l, np.maximum(np.abs(h - p), np.abs(l - p))), h - l)


def atr(h, l, c, n):
    return rma(tr(h, l, c), n)


def rsi(x, n):
    d = np.diff(x, prepend=np.nan)
    u, v = rma(np.where(np.isnan(d), np.nan, np.maximum(d, 0)), n), rma(np.where(np.isnan(d), np.nan, np.maximum(-d, 0)), n)
    with np.errstate(all="ignore"):
        return np.where(v == 0, np.where(u == 0, 50.0, 100.0), 100 - 100 / (1 + u / v))


def stoch(c, h, l, n):
    hh, ll = highest(h, n), lowest(l, n)
    with np.errstate(all="ignore"):
        return np.where(hh > ll, 100 * (c - ll) / (hh - ll), 50.0)


def cci(x, n):
    m = sma(x, n)
    y = np.full(len(x), np.nan)
    _mad(x, m, n, y)
    with np.errstate(all="ignore"):
        return (x - m) / (0.015 * y)


@njit(cache=True)
def _mad(x, m, n, y):
    for i in range(n - 1, len(x)):
        s = 0.0
        for k in range(n):
            s += abs(x[i - k] - m[i])
        y[i] = s / n


def macd(c, f=12, s=26, g=9):
    m = ema(c, f) - ema(c, s)
    q = ema(m, g)
    return m, q, m - q


def dmi(h, l, c, n=14):
    u, d = np.diff(h, prepend=np.nan), -np.diff(l, prepend=np.nan)
    p, m = np.where((u > d) & (u > 0), u, 0.0), np.where((d > u) & (d > 0), d, 0.0)
    a = atr(h, l, c, n)
    with np.errstate(all="ignore"):
        dp, dm = 100 * rma(p, n) / a, 100 * rma(m, n) / a
        dx = np.where(dp + dm > 0, 100 * np.abs(dp - dm) / (dp + dm), 0.0)
    return dp, dm, rma(np.nan_to_num(dx), n)


@njit(cache=True)
def _supertrend(c, up, dn):
    """direction (+1 up, -1 down) and the line"""
    d = np.ones(len(c))
    ln = np.full(len(c), np.nan)
    u = up.copy()
    v = dn.copy()
    for i in range(1, len(c)):
        if up[i - 1] != up[i - 1]:
            continue
        u[i] = max(up[i], u[i - 1]) if c[i - 1] > u[i - 1] else up[i]
        v[i] = min(dn[i], v[i - 1]) if c[i - 1] < v[i - 1] else dn[i]
        d[i] = d[i - 1]
        if d[i - 1] < 0 and c[i] > v[i - 1]:
            d[i] = 1
        elif d[i - 1] > 0 and c[i] < u[i - 1]:
            d[i] = -1
        ln[i] = u[i] if d[i] > 0 else v[i]
    return d, ln


def supertrend(h, l, c, n=10, k=3.0, src=None):
    a = atr(h, l, c, n)
    s = (h + l) / 2 if src is None else src
    return _supertrend(c, s - k * a, s + k * a)


def flips(d):
    """(turned up, turned down) of a +1 / -1 direction"""
    p = lag(np.asarray(d, float))
    return (d > 0) & (p < 0), (d < 0) & (p > 0)


@njit(cache=True)
def psar(h, l, a0=0.02, da=0.02, am=0.2):
    n = len(h)
    y = np.full(n, np.nan)
    d = 1
    sar = l[0]
    ep = h[0]
    a = a0
    dirn = np.ones(n)
    for i in range(1, n):
        sar = sar + a * (ep - sar)
        if d > 0:
            sar = min(sar, l[i - 1], l[max(i - 2, 0)])
            if l[i] < sar:
                d, sar, ep, a = -1, ep, l[i], a0
            elif h[i] > ep:
                ep = h[i]
                a = min(a + da, am)
        else:
            sar = max(sar, h[i - 1], h[max(i - 2, 0)])
            if h[i] > sar:
                d, sar, ep, a = 1, ep, h[i], a0
            elif l[i] < ep:
                ep = l[i]
                a = min(a + da, am)
        y[i] = sar
        dirn[i] = d
    return dirn, y


@njit(cache=True)
def _var(x, a):
    """x smoothed with a weight that changes bar by bar"""
    y = np.full(len(x), np.nan)
    v = np.nan
    for i in range(len(x)):
        if a[i] == a[i] and x[i] == x[i]:
            v = x[i] if v != v else v + a[i] * (x[i] - v)
        y[i] = v
    return y


def kama(x, n=10, f=2, s=30):
    ch = np.abs(x - lag(x, n))
    vol = sma(np.abs(np.diff(x, prepend=np.nan)), n) * n
    with np.errstate(all="ignore"):
        er = np.where(vol > 0, ch / vol, 0.0)
    return _var(x, np.where(np.isfinite(ch), (er * (2 / (f + 1) - 2 / (s + 1)) + 2 / (s + 1)) ** 2, np.nan))


def cmo(x, n):
    d = np.diff(x, prepend=np.nan)
    u, v = sma(np.maximum(d, 0), n), sma(np.maximum(-d, 0), n)
    with np.errstate(all="ignore"):
        return np.where(u + v > 0, (u - v) / (u + v), 0.0)


def vidya(x, n, m):
    c = cmo(x, m)
    return _var(x, np.abs(c) * 2 / (n + 1))


def t3(x, n, v=0.7):
    e1 = ema(x, n)
    e = [e1]
    for _ in range(5):
        e.append(ema(e[-1], n))
    return -v ** 3 * e[5] + (3 * v * v + 3 * v ** 3) * e[4] + (-6 * v * v - 3 * v - 3 * v ** 3) * e[3] + (1 + 3 * v + v ** 3 + 3 * v * v) * e[2]


def dema(x, n):
    e = ema(x, n)
    return 2 * e - ema(e, n)


def tema(x, n):
    a = ema(x, n)
    b = ema(a, n)
    return 3 * a - 3 * b + ema(b, n)


def zlema(x, n):
    k = (n - 1) // 2
    return ema(x + (x - lag(x, k)), n)


def alma(x, n, off=0.85, sig=6.0):
    m, s = off * (n - 1), n / sig
    w = np.exp(-((np.arange(n) - m) ** 2) / (2 * s * s))
    return fir(x, w[::-1] / w.sum())


@njit(cache=True)
def fir(x, w):
    """sum of w[k] * x[i-k]"""
    y = np.full(len(x), np.nan)
    n = len(w)
    for i in range(n - 1, len(x)):
        s = 0.0
        for k in range(n):
            s += w[k] * x[i - k]
        y[i] = s
    return y


@njit(cache=True)
def mcginley(x, n):
    y = np.full(len(x), np.nan)
    v = x[0]
    for i in range(len(x)):
        v = v + (x[i] - v) / (n * (x[i] / v) ** 4)
        y[i] = v
    return y


@njit(cache=True)
def laguerre_rsi(x, g):
    y = np.full(len(x), np.nan)
    a = b = c = d = x[0]
    for i in range(len(x)):
        a0, b0, c0, d0 = a, b, c, d
        a = (1 - g) * x[i] + g * a0
        b = -g * a + a0 + g * b0
        c = -g * b + b0 + g * c0
        d = -g * c + c0 + g * d0
        u = max(a - b, 0) + max(b - c, 0) + max(c - d, 0)
        w = max(b - a, 0) + max(c - b, 0) + max(d - c, 0)
        y[i] = u / (u + w) if u + w > 0 else 0.5
    return y


@njit(cache=True)
def gauss(x, n, poles):
    """Ehlers' Gaussian filter with 1-4 poles (the Gaussian Channel's filter)"""
    b = (1 - math.cos(2 * math.pi / n)) / (math.sqrt(2) ** (2.0 / poles) - 1)
    a = -b + math.sqrt(b * b + 2 * b)
    y = x.copy()
    for _ in range(poles):
        v = y[0]
        for i in range(len(y)):
            v = a * y[i] + (1 - a) * v
            y[i] = v
    return y


@njit(cache=True)
def supersmoother(x, n):
    a = math.exp(-math.sqrt(2) * math.pi / n)
    b = 2 * a * math.cos(math.sqrt(2) * math.pi / n)
    c3 = -a * a
    c1 = 1 - b - c3
    y = x.copy()
    for i in range(2, len(x)):
        y[i] = c1 * (x[i] + x[i - 1]) / 2 + b * y[i - 1] + c3 * y[i - 2]
    return y


@njit(cache=True)
def highpass(x, n):
    a = (math.cos(math.sqrt(2) * math.pi / n) + math.sin(math.sqrt(2) * math.pi / n) - 1) / math.cos(math.sqrt(2) * math.pi / n)
    y = np.zeros(len(x))
    for i in range(2, len(x)):
        y[i] = (1 - a / 2) ** 2 * (x[i] - 2 * x[i - 1] + x[i - 2]) + 2 * (1 - a) * y[i - 1] - (1 - a) ** 2 * y[i - 2]
    return y


@njit(cache=True)
def mama(x, fast=0.5, slow=0.05):
    """Ehlers' MESA adaptive moving average: (MAMA, FAMA)"""
    n = len(x)
    sm, det, q1, i1, ji, jq = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    i2, q2, re, im, per, ph = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    m, f = x.copy(), x.copy()
    for i in range(6, n):
        sm[i] = (4 * x[i] + 3 * x[i - 1] + 2 * x[i - 2] + x[i - 3]) / 10
        adj = 0.075 * per[i - 1] + 0.54
        det[i] = (0.0962 * sm[i] + 0.5769 * sm[i - 2] - 0.5769 * sm[i - 4] - 0.0962 * sm[i - 6]) * adj
        q1[i] = (0.0962 * det[i] + 0.5769 * det[i - 2] - 0.5769 * det[i - 4] - 0.0962 * det[i - 6]) * adj
        i1[i] = det[i - 3]
        ji[i] = (0.0962 * i1[i] + 0.5769 * i1[i - 2] - 0.5769 * i1[i - 4] - 0.0962 * i1[i - 6]) * adj
        jq[i] = (0.0962 * q1[i] + 0.5769 * q1[i - 2] - 0.5769 * q1[i - 4] - 0.0962 * q1[i - 6]) * adj
        i2[i] = 0.2 * (i1[i] - jq[i]) + 0.8 * i2[i - 1]
        q2[i] = 0.2 * (q1[i] + ji[i]) + 0.8 * q2[i - 1]
        re[i] = 0.2 * (i2[i] * i2[i - 1] + q2[i] * q2[i - 1]) + 0.8 * re[i - 1]
        im[i] = 0.2 * (i2[i] * q2[i - 1] - q2[i] * i2[i - 1]) + 0.8 * im[i - 1]
        p = per[i - 1]
        if im[i] != 0 and re[i] != 0:
            q = math.atan(im[i] / re[i])
            p = 2 * math.pi / q if q != 0 else p
        p = min(max(p, 0.67 * per[i - 1]), 1.5 * per[i - 1]) if per[i - 1] > 0 else p
        p = min(max(p, 6.0), 50.0)
        per[i] = 0.2 * p + 0.8 * per[i - 1]
        ph[i] = math.degrees(math.atan(q1[i] / i1[i])) if i1[i] != 0 else ph[i - 1]
        dp = max(ph[i - 1] - ph[i], 1.0)
        a = min(max(fast / dp, slow), fast)
        m[i] = a * x[i] + (1 - a) * m[i - 1]
        f[i] = 0.5 * a * m[i] + (1 - 0.5 * a) * f[i - 1]
    return m, f


def pivots(h, l, a, b):
    """confirmed swing points: ph[i] = the high a pivot (a bars left, b bars right) that is confirmed at bar i, else NaN"""
    return _piv(h, a, b), -_piv(-l, a, b)


@njit(cache=True)
def _piv(h, a, b):
    y = np.full(len(h), np.nan)
    for i in range(a + b, len(h)):
        p = i - b
        ok = True
        for k in range(1, a + 1):
            if h[p - k] > h[p]:
                ok = False
                break
        if ok:
            for k in range(1, b + 1):
                if h[p + k] >= h[p]:
                    ok = False
                    break
        if ok:
            y[i] = h[p]
    return y


@njit(cache=True)
def ffill(x):
    y = x.copy()
    for i in range(1, len(y)):
        if y[i] != y[i]:
            y[i] = y[i - 1]
    return y


@njit(cache=True)
def prev_event(x):
    """the event value before the latest one (x = NaN between events)"""
    y = np.full(len(x), np.nan)
    a = b = np.nan
    for i in range(len(x)):
        if x[i] == x[i]:
            b = a
            a = x[i]
        y[i] = b
    return y


@njit(cache=True)
def since(x):
    """bars since the condition was last true (0 = now), a large number before the first"""
    y = np.full(len(x), 10 ** 9, np.int64)
    k = 10 ** 9
    for i in range(len(x)):
        k = 0 if x[i] else min(k + 1, 10 ** 9)
        y[i] = k
    return y


def heikin(o, h, l, c):
    hc = (o + h + l + c) / 4
    ho = _haopen(o, c, hc)
    return ho, np.maximum(h, np.maximum(ho, hc)), np.minimum(l, np.minimum(ho, hc)), hc


@njit(cache=True)
def _haopen(o, c, hc):
    y = np.empty(len(o))
    y[0] = (o[0] + c[0]) / 2
    for i in range(1, len(o)):
        y[i] = (y[i - 1] + hc[i - 1]) / 2
    return y
