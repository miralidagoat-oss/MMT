#!/usr/bin/env python3
"""Round 59, part 5: what a second look over the catalogue found missing. Importing this module adds chart systems to r59_sys.SYS
(so they also run on daily bars) and level / session rules to r59_book.R: Market Profile, volume delta, anchored VWAP, Kalman and
variance-ratio filters, Hoffman, Darvas, Ross, three-line break, sister-market divergence, grids and martingales, relative volume."""
import numpy as np
from numba import njit

import r59_ta as T
from r59_book import C, R as BOOK, low_run, r_, sweep_back, week_levels  # noqa: F401
from r59_engine import NM, minute, run, win
from r59_sys import L_, X, nan, s_
from r59_yt import choch, cross_in

OTHER = {}                                                      # sister markets, filled by the runner
PAIR = {"NQ": "ES", "ES": "NQ", "GC": "SI", "SI": "GC", "6E": "6B", "6B": "6E", "6J": "6E"}


# ================================================================================================ chart systems
@njit(cache=True)
def _kalman(x, q, r):
    """local linear trend; returns the filtered slope"""
    n = len(x)
    y = np.zeros(n)
    lv, sl = x[0], 0.0
    p00, p01, p11 = 1.0, 0.0, 1.0
    for i in range(n):
        lv += sl
        a00, a01, a11 = p00 + 2 * p01 + p11 + q, p01 + p11, p11 + q * 0.01
        s = a00 + r
        k0, k1 = a00 / s, a01 / s
        e = x[i] - lv
        lv += k0 * e
        sl += k1 * e
        p00, p01, p11 = (1 - k0) * a00, (1 - k0) * a01, a11 - k1 * a01
        y[i] = sl
    return y


@s_("Kalman filter slope", "trend followers")
def f(x):
    s = _kalman(np.log(x.c) * 1e3, 0.01, 1.0)
    return T.flips(np.sign(s))


def var_ratio(x, k=8, n=100):
    r = np.nan_to_num(np.log(x.c / L_(x.c)))
    R_ = np.nan_to_num(np.log(x.c / L_(x.c, k)))
    return T.sma(R_ ** 2, n) / np.maximum(k * T.sma(r ** 2, n), 1e-18)


@s_("variance ratio (Hurst) regime: follow or fade the 20-bar extremes", "trend strength")
def f(x):
    v = var_ratio(x)
    u, d = x.c > L_(x.hh(20)), x.c < L_(x.ll(20))
    return (u & (v > 1.1)) | (d & (v < 0.9)), (d & (v > 1.1)) | (u & (v < 0.9))


@s_("mass index 27 / 26.5 reversal bulge", "trend strength")
def f(x):
    e = T.ema(x.h - x.l, 9)
    m = T.sma(np.nan_to_num(e / np.maximum(T.ema(np.nan_to_num(e), 9), 1e-12)), 25) * 25
    a = T.since(m > 27) < T.since(m < 26.5)
    b = T.lagb(a) & (m < 26.5)
    up = x.ema(9) > L_(x.ema(9), 9)
    return b & ~up, b & up


@s_("Chande Kroll stop 10/1/9", "trend followers")
def f(x):
    a = x.atr(10)
    hs, ls = T.highest(np.nan_to_num(x.hh(10) - a), 9), T.lowest(np.nan_to_num(x.ll(10) + a, nan=1e18), 9)
    return T.xup(x.c, np.fmax(hs, ls)), T.xdn(x.c, np.fmin(hs, ls))


@s_("relative volatility index 14 (60 / 40)", "oscillators")
def f(x):
    s = np.nan_to_num(T.stdev(x.c, 10))
    u = x.c > L_(x.c)
    a, b = T.ema(np.where(u, s, 0), 14), T.ema(np.where(~u, s, 0), 14)
    v = 100 * a / np.maximum(a + b, 1e-12)
    return T.xup(v, np.full(x.n, 60.0)), T.xdn(v, np.full(x.n, 40.0))


@s_("Hoffman inventory retracement bar with the 20 EMA", "recipes")
def f(x):
    r = np.maximum(x.h - x.l, 1e-12)
    up, dn_ = (x.h - np.maximum(x.o, x.c)) >= 0.45 * r, (np.minimum(x.o, x.c) - x.l) >= 0.45 * r
    e, a = x.ema(20), x.atr(14)
    tu, td = (e - L_(e, 10) > 1.0 * a) & (x.c > e), (L_(e, 10) - e > 1.0 * a) & (x.c < e)
    kb, ks = T.since(up & tu), T.since(dn_ & td)
    hb, ls = T.ffill(np.where(up & tu, x.h, nan)), T.ffill(np.where(dn_ & td, x.l, nan))
    return (kb > 0) & (kb <= 5) & T.xup(x.c, hb), (ks > 0) & (ks <= 5) & T.xdn(x.c, ls)


@s_("Ross hook (after a 1-2-3, break of the hook)", "chart patterns")
def f(x):
    _, _, h, l, h1, l1 = x.swings(3, 3)
    up, dn_ = (h > h1) & (l > l1), (h < h1) & (l < l1)
    return up & T.xup(x.c, h), dn_ & T.xdn(x.c, l)


@njit(cache=True)
def _darvas(h, l, c, k):
    """box: a high not exceeded for k bars, then a low not undercut for k bars; a close beyond the box is the signal"""
    n = len(c)
    L, S = np.zeros(n, np.bool_), np.zeros(n, np.bool_)
    top = h[0]
    bot = l[0]
    kt = kb = 0
    st = 0                                                      # 0: looking for the top, 1: for the bottom, 2: box ready
    for i in range(1, n):
        if st == 0:
            if h[i] > top:
                top, kt = h[i], 0
            else:
                kt += 1
                if kt >= k:
                    st, bot, kb = 1, l[i], 0
        elif st == 1:
            if h[i] > top:
                st, top, kt = 0, h[i], 0
            elif l[i] < bot:
                bot, kb = l[i], 0
            else:
                kb += 1
                if kb >= k:
                    st = 2
        else:
            if c[i] > top:
                L[i] = True
                st, top, kt = 0, h[i], 0
            elif c[i] < bot:
                S[i] = True
                st, top, kt = 0, h[i], 0
    return L, S


@s_("Darvas box breakout", "chart patterns")
def f(x):
    return _darvas(x.h, x.l, x.c, 3)


@njit(cache=True)
def _tlb(c):
    """three-line break: a new line above the last one's high, a turn needs a close beyond the last three lines"""
    n = len(c)
    y = np.zeros(n)
    hi, lo = np.zeros(3), np.zeros(3)
    hi[:], lo[:] = c[0], c[0]
    d = 0.0
    for i in range(1, n):
        a, b = max(hi[2], lo[2]), min(hi[2], lo[2])
        t, u = hi.max(), lo.min()
        new = False
        if d >= 0 and c[i] > a:
            new, p, q, d = True, c[i], a, 1.0
        elif d <= 0 and c[i] < b:
            new, p, q, d = True, b, c[i], -1.0
        elif d > 0 and c[i] < u:
            new, p, q, d = True, b, c[i], -1.0
        elif d < 0 and c[i] > t:
            new, p, q, d = True, c[i], a, 1.0
        if new:
            hi[0], hi[1], hi[2] = hi[1], hi[2], p
            lo[0], lo[1], lo[2] = lo[1], lo[2], q
        y[i] = d
    return y


@s_("three-line break turn", "swings and structure")
def f(x):
    return T.flips(_tlb(x.c))


@njit(cache=True)
def _kagi(c, k):
    n = len(c)
    y = np.zeros(n)
    d = 1.0
    e = c[0]
    yang = 0.0
    sh = sl = c[0]                                              # last shoulder and waist
    for i in range(1, n):
        if d > 0:
            if c[i] > e:
                e = c[i]
            elif k[i] == k[i] and c[i] <= e - k[i]:
                sh, d, e = e, -1.0, c[i]
        else:
            if c[i] < e:
                e = c[i]
            elif k[i] == k[i] and c[i] >= e + k[i]:
                sl, d, e = e, 1.0, c[i]
        if d > 0 and e > sh:
            yang = 1.0
        elif d < 0 and e < sl:
            yang = -1.0
        y[i] = yang
    return y


@s_("Kagi: line turns thick / thin (2 ATR)", "swings and structure")
def f(x):
    return T.flips(_kagi(x.c, 2 * x.atr(14)))


def delta(x):
    """volume delta of a bar from its minutes: volume of up minutes minus down minutes"""
    def g():
        M, B = x.M, x.B
        d = (np.sign(M.C - M.O) * M.W).astype(float)
        cs_ = np.c_[np.zeros(M.n), np.cumsum(d, axis=1)]
        return cs_[B.I, np.minimum(B.t1, NM)] - cs_[B.I, B.t0]
    if not hasattr(x.B, "K"):
        raise NotImplementedError
    return x.g("delta", g)


@s_("cumulative volume delta crosses its EMA 20", "volume")
def f(x):
    c = np.cumsum(delta(x))
    e = T.ema(c, 20)
    return T.xup(c, e), T.xdn(c, e)


@s_("cumulative volume delta divergence at a swing", "volume")
def f(x):
    c = np.cumsum(delta(x))
    p, q, _, _, _, _ = x.swings(3, 3)
    kh, kl = np.isfinite(p), np.isfinite(q)
    ch, cl = np.where(kh, T.lag(c, 3), nan), np.where(kl, T.lag(c, 3), nan)
    ph, pl, pch, pcl = T.prev_event(p), T.prev_event(q), T.prev_event(ch), T.prev_event(cl)
    return kl & (q < pl) & (cl > pcl), kh & (p > ph) & (ch < pch)


@s_("absorption: heavy delta, little movement, reversal", "volume")
def f(x):
    d = delta(x)
    z = d / np.maximum(T.stdev(d, 50), 1e-12)
    small = np.abs(x.c - x.o) < 0.25 * x.atr(14)
    return (z < -2) & small, (z > 2) & small


@s_("volume-weighted MACD 12/26/9", "volume")
def f(x):
    a = lambda n: T.ema(x.c * x.v, n) / np.maximum(T.ema(x.v, n), 1e-12)
    m = a(12) - a(26)
    s = T.ema(np.nan_to_num(m), 9)
    return T.xup(m, s), T.xdn(m, s)


@s_("Wyckoff spring / upthrust: false break of the 50-bar range on light volume", "swings and structure")
def f(x):
    lo, hi = L_(x.ll(50)), L_(x.hh(50))
    q = x.v < T.sma(x.v, 20)
    return (x.l < lo) & (x.c > lo) & q, (x.h > hi) & (x.c < hi) & q


@s_("optimal trade entry: structure break, 70.5% pullback (ICT)", "swings and structure")
def f(x):
    u, d = choch(x, 3, 3)
    ku, kd = T.since(u), T.since(d)
    lo, hi = T.ffill(np.where(u, x.ll(20), nan)), T.ffill(np.where(d, x.hh(20), nan))
    top, bot = _since_ext(x.h, u, 1), _since_ext(x.l, d, -1)
    a, b = top - 0.705 * (top - lo), bot + 0.705 * (hi - bot)
    return (ku < kd) & (ku > 1) & (ku < 30) & (x.l <= a) & (x.c > a) & (x.c > lo), (kd < ku) & (kd > 1) & (kd < 30) & (x.h >= b) & (x.c < b) & (x.c < hi)


@njit(cache=True)
def _since_ext(v, ev, s):
    """highest (s = 1) or lowest (s = -1) value since the last event"""
    y = np.full(len(v), np.nan)
    cur = np.nan
    for i in range(len(v)):
        if ev[i]:
            cur = v[i]
        elif cur == cur and (v[i] - cur) * s > 0:
            cur = v[i]
        y[i] = cur
    return y


@s_("unicorn: breaker level and gap together (ICT)", "swings and structure")
def f(x):
    u, d = choch(x, 2, 2)
    gu, gd = x.l > L_(x.h, 2), x.h < L_(x.l, 2)
    h, l = T.ffill(np.where(u, T.ffill(np.where(np.isfinite(x.swings()[0]), x.swings()[0], nan)), nan)), T.ffill(np.where(d, x.swings()[3], nan))
    g1, g2 = T.since(gu), T.since(gd)
    ku, kd = T.since(u), T.since(d)
    return (ku < 20) & (ku > 1) & (g1 < 20) & (x.l <= h) & (x.c > h) & (ku < kd), (kd < 20) & (kd > 1) & (g2 < 20) & (x.h >= l) & (x.c < l) & (kd < ku)


@s_("Bollinger W bottom / M top", "bands and channels")
def f(x):
    p, q, h, l, h1, l1 = x.swings(3, 3)
    b = x.sma(20) - 2 * x.std(20)
    t = x.sma(20) + 2 * x.std(20)
    ob, ot = T.lag(b, 3), T.lag(t, 3)
    u1, d1 = np.where(np.isfinite(q), (q < ob) * 1.0, nan), np.where(np.isfinite(p), (p > ot) * 1.0, nan)
    pu, pd_ = T.prev_event(u1), T.prev_event(d1)
    w = (pu > 0) & (T.ffill(u1) < 1) & (T.since(np.isfinite(q)) < 15)
    m = (pd_ > 0) & (T.ffill(d1) < 1) & (T.since(np.isfinite(p)) < 15)
    return w & T.xup(x.c, h), m & T.xdn(x.c, l)


@s_("anchored VWAP from the last 100-bar high and low (pinch break)", "bands and channels")
def f(x):
    a, b = _avwap(x.h, x.l, x.tp, x.v, 100)
    return T.xup(x.c, a) & (x.c > b), T.xdn(x.c, b) & (x.c < a)


@njit(cache=True)
def _avwap(h, l, p, v, n):
    """VWAP anchored at the highest high and at the lowest low of the last n bars"""
    m = len(p)
    cp, cv = np.zeros(m + 1), np.zeros(m + 1)
    for i in range(m):
        cp[i + 1], cv[i + 1] = cp[i] + p[i] * v[i], cv[i] + v[i]
    a, b = np.full(m, np.nan), np.full(m, np.nan)
    for i in range(n, m):
        ih = i - n + 1
        il = ih
        for k in range(i - n + 1, i + 1):
            if h[k] >= h[ih]:
                ih = k
            if l[k] <= l[il]:
                il = k
        a[i] = (cp[i + 1] - cp[ih]) / max(cv[i + 1] - cv[ih], 1e-12)
        b[i] = (cp[i + 1] - cp[il]) / max(cv[i + 1] - cv[il], 1e-12)
    return a, b


@s_("Bollinger breakout with a volume spike", "bands and channels")
def f(x):
    q = x.v > 1.5 * T.sma(x.v, 20)
    return q & T.xup(x.c, x.sma(20) + 2 * x.std(20)), q & T.xdn(x.c, x.sma(20) - 2 * x.std(20))


# ================================================================================================ Market Profile (time at price)
@njit(cache=True)
def _profile(H, L, d0, d1, end, w):
    """point of control and 70% value area of the day session, from the minutes spent at each price"""
    n = len(H)
    out = np.full((n, 3), np.nan)
    cnt = np.zeros(4000)
    for i in range(n):
        if not w[i] > 0 or end[i] < d1 - 60:
            continue
        e = min(d1, end[i])
        lo, hi = 1e18, -1e18
        for j in range(d0, e):
            lo, hi = min(lo, L[i, j]), max(hi, H[i, j])
        k = int((hi - lo) / w[i]) + 1
        if k > 4000 or k < 3:
            continue
        cnt[:k] = 0
        tot = 0.0
        for j in range(d0, e):
            a, b = int((L[i, j] - lo) / w[i]), int((H[i, j] - lo) / w[i])
            for q in range(a, min(b, k - 1) + 1):
                cnt[q] += 1
                tot += 1
        p = 0
        for q in range(k):
            if cnt[q] > cnt[p] or (cnt[q] == cnt[p] and abs(q - k / 2) < abs(p - k / 2)):
                p = q
        a = b = p
        s = cnt[p]
        while s < 0.7 * tot and (a > 0 or b < k - 1):
            u = cnt[b + 1] if b < k - 1 else -1.0
            d = cnt[a - 1] if a > 0 else -1.0
            if u >= d:
                b += 1
                s += u
            else:
                a -= 1
                s += d
        out[i, 0], out[i, 1], out[i, 2] = lo + (p + 0.5) * w[i], lo + (b + 1) * w[i], lo + a * w[i]
    return out


def profile(c):
    if not hasattr(c.M, "_prof") or len(c.M._prof) != c.M.n:
        w = np.nan_to_num(c.M.adr) / 60
        c.M._prof = _profile(c.M.H, c.M.L, c.d0, c.d1, c.M.end, w)
    z = c.M._prof
    return tuple(c.p(z[:, k]) for k in range(3))                 # yesterday's point of control, value area high, low


@r_("Market Profile 80% rule: back inside value for two half hours", "Market Profile")
def f(c):
    M, x = c.M, c.X(30)
    poc, vh, vl = (x.B.s(z) for z in profile(c))
    o = x.B.s(M.do)
    ins = (x.c < vh) & (x.c > vl) & (x.B.t1 > c.d0)
    two = ins & T.lagb(ins) & (x.B.K > 0)
    k = 0.1 * x.B.s(c.adr)
    return c.market(two & (o < vl), two & (o > vh), x, vl - k, vh + k, tL=vh, tS=vl, a=c.d0 + 30, b=c.d1 - 60)


@r_("Market Profile: back to yesterday's point of control", "Market Profile")
def f(c):
    M, x = c.M, c.X(5)
    poc, vh, vl = profile(c)
    d = poc - M.do
    q = c.at(x, c.d0)
    ok = (np.abs(d) > 0.1 * c.adr) & (M.do < vh) & (M.do > vl)
    s = np.abs(d)
    return c.market(q & x.B.s(ok & (d > 0)), q & x.B.s(ok & (d < 0)), x, x.B.s(M.do - s), x.B.s(M.do + s), tL=x.B.s(poc), tS=x.B.s(poc), a=c.d0 - 5)


@r_("Market Profile: value area edges faded to the point of control", "Market Profile")
def f(c):
    M, x = c.M, c.X(5)
    poc, vh, vl = profile(c)
    ok = (M.do < vh) & (M.do > vl)
    q = c.day(x, 60)
    f_ = lambda v: np.where(q, x.B.s(np.where(ok, v, nan)), nan)
    k = 0.2 * x.B.s(c.adr)
    return run(x.B, np.where(x.c > x.B.s(vl), f_(vl), nan), np.where(x.c < x.B.s(vh), f_(vh), nan), etype=1, life=5, sL=x.B.s(vl) - k, sS=x.B.s(vh) + k,
               tL=x.B.s(poc), tS=x.B.s(poc), w=(c.d0, c.d1 - 60), jx=c.end, maxtr=2)


@r_("Market Profile: breakout of yesterday's value area", "Market Profile")
def f(c):
    M = c.M
    poc, vh, vl = profile(c)
    ok = (M.do < vh) & (M.do > vl)
    k = 0.03 * c.adr
    return c.stop_orders(np.where(ok, vh + k, nan), np.where(ok, vl - k, nan), poc, poc)


@r_("Market Profile: open outside value and range, go with it", "Market Profile")
def f(c):
    M = c.M
    poc, vh, vl = profile(c)
    return win(M, (M.do > np.fmax(vh, c.p(M.dh))) * 1.0 - (M.do < np.fmin(vl, c.p(M.dl))) * 1.0, c.d0, c.end)


@r_("Market Profile: open drive (first 30 minutes one way from the open)", "Market Profile")
def f(c):
    M = c.M
    h, l = M.rng(c.d0, c.d0 + 30)
    e = M.C[:, c.d0 + 29]
    r = np.maximum(h - l, 1e-12)
    u, d = (M.do - l < 0.1 * r) & (h - e < 0.25 * r), (h - M.do < 0.1 * r) & (e - l < 0.25 * r)
    return win(M, u * 1.0 - d * 1.0, c.d0 + 30, c.end)


@r_("narrow first hour (under 0.4 ADR): breakout", "Market Profile")
def f(c):
    h, l = c.M.rng(c.d0, c.d0 + 60)
    q = (h - l) < 0.4 * c.adr
    return c.stop_orders(np.where(q, h, nan), np.where(q, l, nan), l, h, a=c.d0 + 60)


@r_("wide first hour (over 0.7 ADR): fade its extremes", "Market Profile")
def f(c):
    x = c.X(5)
    h, l = c.M.rng(c.d0, c.d0 + 60)
    q = (h - l) > 0.7 * c.adr
    y = (x.B.t1 >= c.d0 + 60) & (x.B.t1 <= c.d1 - 60)
    f_ = lambda v: np.where(y, x.B.s(np.where(q, v, nan)), nan)
    k, m = 0.15 * x.B.s(c.adr), x.B.s((h + l) / 2)
    return run(x.B, f_(l), f_(h), etype=1, life=5, sL=x.B.s(l) - k, sS=x.B.s(h) + k, tL=m, tS=m, w=(c.d0 + 60, c.d1 - 60), jx=c.end, maxtr=2)


# ================================================================================================ levels and times
@r_("overnight range breakout from the open", "pivots and levels")
def f(c):
    h, l = c.M.rng(0, c.d0)
    s = 0.35 * c.adr
    return c.stop_orders(np.where(c.M.do < h, h, nan), np.where(c.M.do > l, l, nan), h - s, l + s)


r_("overnight high/low swept after the open, 2R", "pivots and levels")(lambda c: sweep_back(c, *c.M.rng(0, c.d0), target="2R"))


@r_("yesterday's midpoint: bounce to the side it opens on", "pivots and levels")
def f(c):
    M, x = c.M, c.X(5)
    m = (c.p(M.dh) + c.p(M.dl)) / 2
    q = c.day(x, 60)
    s = 0.15 * x.B.s(c.adr)
    a, b = np.where(M.do > m + 0.1 * c.adr, m, nan), np.where(M.do < m - 0.1 * c.adr, m, nan)
    return run(x.B, np.where(q, x.B.s(a), nan), np.where(q, x.B.s(b), nan), etype=1, life=5, sL=x.B.s(m) - s, sS=x.B.s(m) + s, rr=2.0, w=(c.d0, c.d1 - 60), jx=c.end, maxtr=1)


def ext_fade(c, k):
    M, x = c.M, c.X(5)
    q = c.day(x, 60)
    a, b = M.do - k * c.adr, M.do + k * c.adr
    s = 0.3 * x.B.s(c.adr)
    return run(x.B, np.where(q, x.B.s(a), nan), np.where(q, x.B.s(b), nan), etype=1, life=5, sL=x.B.s(a) - s, sS=x.B.s(b) + s, tL=x.B.s(M.do), tS=x.B.s(M.do),
               w=(c.d0, c.d1 - 60), jx=c.end, maxtr=1)


r_("half an ADR from the open: limit order back to the open", "pivots and levels")(lambda c: ext_fade(c, 0.5))
r_("a full ADR from the open: limit order back to the open", "pivots and levels")(lambda c: ext_fade(c, 1.0))


@r_("week's open as the bias, open to close", "pivots and levels")
def f(c):
    M = c.M
    first = week_levels(c)[3]
    w = T.ffill(np.where(first, M.fo, nan))
    return win(M, np.where(first, 0, np.sign(M.do - w)), c.d0, c.end)


@r_("weekly VWAP: above it long, below short, open to close", "pivots and levels")
def f(c):
    M = c.M
    first = week_levels(c)[3]
    p, v = ((M.H + M.L + M.C) / 3 * M.W).sum(axis=1), M.W.sum(axis=1)
    a, b = np.zeros(M.n), np.zeros(M.n)
    x = y = 0.0
    for i in range(M.n):
        if first[i]:
            x = y = 0.0
        a[i], b[i] = x, y                                       # the week so far, up to yesterday
        x, y = x + p[i], y + v[i]
    pre_p, pre_v = ((M.H + M.L + M.C) / 3 * M.W)[:, :c.d0].sum(axis=1), M.W[:, :c.d0].sum(axis=1)
    return win(M, np.sign(M.do - (a + pre_p) / np.maximum(b + pre_v, 1e-12)), c.d0, c.end)


@r_("10:00 reversal: fade the first half hour for an hour", "first hour and gaps")
def f(c):
    M = c.M
    d = M.C[:, c.d0 + 29] - M.do
    return win(M, np.where(np.abs(d) > 0.2 * c.adr, -np.sign(d), 0), c.d0 + 30, c.d0 + 90)


@r_("11:30 reversal: fade the morning until 13:30", "first hour and gaps")
def f(c):
    M = c.M
    d = M.O[:, minute("11:30")] - M.O[:, minute("09:30")]
    return win(M, np.where(np.abs(d) > 0.4 * c.adr, -np.sign(d), 0), "11:30", "13:30")


@r_("power hour: break of the 14:00-15:00 range", "first hour and gaps")
def f(c):
    h, l = c.M.rng(minute("14:00"), minute("15:00"))
    return c.stop_orders(h, l, (h + l) / 2, (h + l) / 2, a=minute("15:00"), b=minute("15:45"), jx=minute("15:58"))


@r_("5-minute ORB only when the first 5 minutes are 1.5x as active as usual", "first hour and gaps")
def f(c):
    M = c.M
    v = M.W[:, c.d0:c.d0 + 5].sum(axis=1)
    q = v > 1.5 * c.p(T.sma(v, 14))
    h, l = M.rng(c.d0, c.d0 + 5)
    u = M.C[:, c.d0 + 4] > M.do
    return c.stop_orders(np.where(q & u, h, nan), np.where(q & ~u, l, nan), h - 0.1 * c.adr, l + 0.1 * c.adr, a=c.d0 + 5)


@r_("the same half hour's 20-day average, day session (Heston, Korajczyk, Sadka)", "papers")
def f(c):
    M = c.M
    out = None
    for a in range(c.d0, c.d1 - 29, 30):
        r = np.nan_to_num((M.C[:, a + 29] - M.O[:, a]) / M.adr)
        z = c.p(T.sma(r, 20))
        k = win(M, np.where(np.abs(z) > 0.02, np.sign(z), 0), a, a + 30)
        out = k if out is None else tuple(p + q for p, q in zip(out, k))
    return out


@r_("trend day yesterday (closed at its extreme): with it, open to close", "papers")
def f(c):
    M = c.M
    r = np.maximum(M.dh - M.dl, 1e-12)
    q = (M.dc - M.dl) / r
    big = r > 1.2 * c.adr
    return win(M, c.p((big & (q > 0.8)) * 1.0 - (big & (q < 0.2)) * 1.0), c.d0, c.end)


# ================================================================================================ sister markets
def sis(c, tf):
    """high, low, close of the sister market on this market's bars (NaN on days it did not trade)"""
    M, x = c.M, c.X(tf)
    O_ = OTHER[PAIR[M.name]]
    j = np.searchsorted(O_.days, M.days)
    ok = (j < O_.n) & (O_.days[np.minimum(j, O_.n - 1)] == M.days)
    j = np.minimum(j, O_.n - 1)
    k = NM // tf
    sh = (O_.n, k, tf)
    H, L, Cc = O_.H[:, :k * tf].reshape(sh).max(axis=2), O_.L[:, :k * tf].reshape(sh).min(axis=2), O_.C[:, tf - 1:k * tf:tf]
    g = lambda z: np.where(ok[x.B.I], z[j[x.B.I], x.B.K], nan)
    a = np.where(ok, O_.adr[j], nan)
    return x, g(H), g(L), g(Cc), x.B.s(a)


@r_("sister-market divergence (SMT): one makes a new extreme, the other does not", "sister markets")
def f(c):
    x, h, l, e, a = sis(c, 5)
    lo, hi = L_(x.ll(24)), L_(x.hh(24))
    slo, shi = L_(T.lowest(np.nan_to_num(l, nan=1e18), 24)), L_(T.highest(np.nan_to_num(h, nan=-1e18), 24))
    q = c.day(x, 60) & np.isfinite(e)
    return c.market(q & (x.l < lo) & (l > slo) & (x.c > lo), q & (x.h > hi) & (h < shi) & (x.c < hi), x, x.l - 0.05 * x.B.s(c.adr), x.h + 0.05 * x.B.s(c.adr), rr=2.0, maxtr=3)


@r_("sister market moved first: catch up within 10 minutes", "sister markets")
def f(c):
    x, h, l, e, a = sis(c, 5)
    d = (e - L_(e)) / a - (x.c - L_(x.c)) / x.B.s(c.adr)
    q = c.day(x) & (x.B.K > 0) & np.isfinite(d)
    return c.market(q & (d > 0.06), q & (d < -0.06), x, mh=10, maxtr=99)


@r_("stronger than its sister in the first hour: with it to the close", "sister markets")
def f(c):
    x, h, l, e, a = sis(c, 5)
    M = c.M
    O_ = OTHER[PAIR[M.name]]
    j = np.minimum(np.searchsorted(O_.days, M.days), O_.n - 1)
    ok = O_.days[j] == M.days
    m = c.d0 + 60
    d = (M.C[:, m - 1] - M.do) / M.adr - np.where(ok, (O_.C[j, m - 1] - O_.O[j, c.d0]) / O_.adr[j], nan)
    return win(M, np.where(np.abs(d) > 0.1, np.sign(d), 0), m, c.end)


@r_("weaker overnight than its sister: catch up in the first hour", "sister markets")
def f(c):
    M = c.M
    O_ = OTHER[PAIR[M.name]]
    j = np.minimum(np.searchsorted(O_.days, M.days), O_.n - 1)
    ok = O_.days[j] == M.days
    d = (M.do - M.fo) / M.adr - np.where(ok, (O_.O[j, c.d0] - O_.O[j, 0]) / O_.adr[j], nan)
    return win(M, np.where(np.abs(d) > 0.1, -np.sign(d), 0), c.d0, c.d0 + 60)


# ================================================================================================ grids and martingales
@njit(cache=True)
def _grid(O, H, L, C, end, adr, ok, seg, D, a, b, k, m, tick):
    """from the open: buy one more every k ADR lower (sell every k ADR higher), at most m a side; each is closed one step back;
    the rest at minute b. Orders fill a tick through; a unit is not closed in the minute it fills."""
    n = len(O)
    g, be, t = np.zeros(n), np.zeros(n), np.zeros(n, np.int64)
    at, ent = np.zeros(m), np.zeros(m, np.int64)
    for i in range(n):
        if not ok[i] or end[i] <= a:
            continue
        ref, w = O[i, a], k * adr[i]
        e = min(b, end[i])
        for s in (1, -1):
            open_ = 0
            for j in range(a, e):
                # close one step back
                filled = False
                while open_ < m and ((s > 0 and L[i, j] <= ref - (open_ + 1) * w - tick) or (s < 0 and H[i, j] >= ref + (open_ + 1) * w + tick)):
                    at[open_], ent[open_] = ref - s * (open_ + 1) * w, j
                    open_ += 1
                    t[i] += 1
                    filled = True
                if not filled:
                    while open_ > 0 and ((s > 0 and H[i, j] >= at[open_ - 1] + w + tick) or (s < 0 and L[i, j] <= at[open_ - 1] - w - tick)):
                        open_ -= 1
                        g[i] += w / adr[i]
                        be[i] += s * (D[seg[i], j] - D[seg[i], ent[open_]])
            px = O[i, b] if b < end[i] else C[i, end[i] - 1]
            for q in range(open_):
                g[i] += s * (px - at[q]) / adr[i]
                be[i] += s * (D[seg[i], min(b, end[i])] - D[seg[i], ent[q]])
    return g, be, t


def grid(c, k, m):
    M = c.M
    return _grid(M.O, M.H, M.L, M.C, M.end, np.nan_to_num(M.adr), M.ok, M.seg, M.D, c.d0, c.end, k, m, M.tick)


r_("grid around the open: 0.1 ADR steps, 5 a side", "grids and martingales")(lambda c: grid(c, 0.1, 5))
r_("grid around the open: 0.2 ADR steps, 3 a side", "grids and martingales")(lambda c: grid(c, 0.2, 3))


@njit(cache=True)
def _martin(O, H, L, C, end, adr, ok, seg, D, side, a, b, k, m, tick):
    """a +-k ADR bracket in the day's direction; after a loss twice the size (at most m doublings); done after the first win"""
    n = len(O)
    g, be, t = np.zeros(n), np.zeros(n), np.zeros(n, np.int64)
    for i in range(n):
        if not ok[i] or end[i] <= a or side[i] == 0:
            continue
        s, w = side[i], k * adr[i]
        e = min(b, end[i])
        q = 1
        j = a
        for r in range(m + 1):
            if j >= e:
                break
            E, jE = O[i, j], j
            t[i] += q
            res = 0
            while j < e:
                lose = L[i, j] <= E - w if s > 0 else H[i, j] >= E + w
                gain = H[i, j] >= E + w + tick if s > 0 else L[i, j] <= E - w - tick
                if lose or gain:
                    res = -1 if lose else 1
                    break
                j += 1
            px = E + s * w * res if res != 0 else (O[i, e] if e < end[i] else C[i, end[i] - 1])
            g[i] += q * s * (px - E) / adr[i]
            be[i] += q * s * (D[seg[i], min(j, end[i])] - D[seg[i], jE])
            if res >= 0:
                break
            q *= 2
            j += 1
    return g, be, t


@r_("martingale: 0.1 ADR bracket in the first 5 minutes' direction, doubled after losses", "grids and martingales")
def f(c):
    M = c.M
    s = np.sign(M.C[:, c.d0 + 4] - M.do)
    return _martin(M.O, M.H, M.L, M.C, M.end, np.nan_to_num(M.adr), M.ok, M.seg, M.D, np.nan_to_num(s), c.d0 + 5, c.end, 0.1, 4, M.tick)


@r_("martingale against the first 5 minutes, doubled after losses", "grids and martingales")
def f(c):
    M = c.M
    s = -np.sign(M.C[:, c.d0 + 4] - M.do)
    return _martin(M.O, M.H, M.L, M.C, M.end, np.nan_to_num(M.adr), M.ok, M.seg, M.D, np.nan_to_num(s), c.d0 + 5, c.end, 0.1, 4, M.tick)
