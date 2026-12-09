#!/usr/bin/env python3
"""Round 18 (PREREG_R18.md): the catalogue. Each mechanism is one fixed rule: fn(i) -> trade specs for session i, read
only from data closed at its decision bar. Defaults by template (written before any run):
  DAY  a signal known before 09:30 -> entry at the 09:30 open, stop 0.5 ADR, out at the 15:55 open
  ON   an overnight hold -> entry at the session's first bar (18:00), stop 0.5 ADR, out at the 09:30 open
  INTRA an RTH signal -> entry at the next bar's open, stop 0.25 ADR, out at the 15:55 open unless the rule says
  BAR  a bar pattern / 5-minute indicator -> stop 0.2 ADR (indicators 0.25), out after 60 minutes
The engine (r18_core.simulate): one position at a time, at most 3 trades a session, $1.00 a round turn, slippage on
market and stop fills, a target needs a 1-tick trade-through.
"""
import math

import numpy as np

from r18_core import (NAN, T, daily, didx, fin, fo, hi, lc, lo, mech, mv, off, on_range, prior, scan, sgn, compressed,
                      G)

nanmean = np.nanmean


def X():
    return G["x"]


def P2(i):
    """The RTH session before the prior one, in session i's terms: (p2, O, H, L, C) or None."""
    x = X()
    p = x.prev[i]
    if p < 0 or x.prev[p] < 0:
        return None
    q = x.prev[p]
    o = off(i, q)
    return q, x.ro[q] + o, x.rh[q] + o, x.rl[q] + o, x.rc[q] + o


def DAY(side, stop=0.5):
    return T(185, side, stop) if side else None


def ON(side, jx=186, jd=-1):
    return T(jd, side, 0.5, jx=jx) if side else None


def dates():
    return X().date


def gap(i):
    pr = prior(i)
    return NAN if pr is None else X().ro[i] - pr[4]


# ================================================================================================ D: daily structure
FD, SD = "D daily structure -> next RTH", "own idea unless named"


def _clv(i):
    pr = prior(i)
    if pr is None:
        return None
    _, pO, pH, pL, pC = pr
    r = pH - pL
    return None if not r > 0 else ((pC - pL) / r, r, pO, pH, pL, pC)


@mech("D01", FD, "close-location momentum (practice)", "prior close in the top 20% of its range -> long; bottom 20% -> short")
def d01(i):
    c = _clv(i)
    return None if c is None else DAY(1 if c[0] > 0.8 else (-1 if c[0] < 0.2 else 0))


@mech("D02", FD, "IBS reversal (Pagonidis) held in RTH; mirror of D01", "prior close in the top 20% -> short; bottom 20% -> long")
def d02(i):
    c = _clv(i)
    return None if c is None else DAY(-1 if c[0] > 0.8 else (1 if c[0] < 0.2 else 0))


@mech("D03", FD, "outside day (Williams)", "prior range engulfs the one before -> trade the side of the prior close vs its midpoint")
def d03(i):
    a, b = prior(i), P2(i)
    if a is None or b is None:
        return None
    if a[2] > b[2] and a[3] < b[3]:
        return DAY(sgn(a[4] - (a[2] + a[3]) / 2))


@mech("D04", FD, "inside day (Crabel)", "prior day inside the one before -> trade the overnight move's side (09:25 close vs prior close)")
def d04(i):
    a, b = prior(i), P2(i)
    if a is None or b is None:
        return None
    if a[2] < b[2] and a[3] > b[3]:
        return DAY(sgn(on_range(i)[3] - a[4]))


@mech("D05", FD, "wide-range day reversal (practice)", "prior range > 1.5 ADR -> fade the prior day's open-to-close direction")
def d05(i):
    a = prior(i)
    if a is None:
        return None
    if a[2] - a[3] > 1.5 * X().A[i]:
        return DAY(-sgn(a[4] - a[1]))


@mech("D06", FD, "trend-day continuation (practice)", "prior range > 1 ADR and close in its top / bottom 10% -> follow")
def d06(i):
    c = _clv(i)
    if c is None or not c[1] > X().A[i]:
        return None
    return DAY(1 if c[0] > 0.9 else (-1 if c[0] < 0.1 else 0))


def _mom(i, n):
    c = daily(i, n + 1)
    return None if c is None else sgn(c[-1] - c[0])


@mech("D07", FD, "2-day momentum", "sign of the last 2 sessions' close-to-close move -> follow")
def d07(i):
    s = _mom(i, 2)
    return None if s is None else DAY(s)


@mech("D08", FD, "weekly momentum", "sign of the last 5 sessions' close-to-close move -> follow")
def d08(i):
    s = _mom(i, 5)
    return None if s is None else DAY(s)


@mech("D09", FD, "time-series momentum 1 month (Moskowitz, Ooi & Pedersen 2012)", "sign of the 20-session return -> follow")
def d09(i):
    s = _mom(i, 20)
    return None if s is None else DAY(s)


@mech("D10", FD, "time-series momentum 3 months (Moskowitz et al.)", "sign of the 60-session return -> follow")
def d10(i):
    s = _mom(i, 60)
    return None if s is None else DAY(s)


@mech("D11", FD, "time-series momentum 6 months (Moskowitz et al.)", "sign of the 120-session return -> follow")
def d11(i):
    s = _mom(i, 120)
    return None if s is None else DAY(s)


@mech("D12", FD, "short-term reversal (Lehmann 1990; Jegadeesh 1990); mirror of D08", "sign of the 5-session return -> fade")
def d12(i):
    s = _mom(i, 5)
    return None if s is None else DAY(-s)


def _ma(i, n):
    c = daily(i, n)
    return None if c is None else sgn(c[-1] - c.mean())


@mech("D13", FD, "200-day average trend filter (Faber 2007)", "prior close above its 200-session mean -> long, below -> short")
def d13(i):
    s = _ma(i, 200)
    return None if s is None else DAY(s)


@mech("D14", FD, "50-day average trend", "prior close above its 50-session mean -> long, below -> short")
def d14(i):
    s = _ma(i, 50)
    return None if s is None else DAY(s)


@mech("D15", FD, "golden cross (practice)", "50-session mean above the 200-session mean -> long, below -> short")
def d15(i):
    c = daily(i, 200)
    return None if c is None else DAY(sgn(c[-50:].mean() - c.mean()))


@mech("D16", FD, "20-day breakout (Donchian / turtles) held in RTH", "prior close the highest of 20 closes -> long, the lowest -> short")
def d16(i):
    c = daily(i, 20)
    if c is None:
        return None
    return DAY(1 if c[-1] >= c.max() else (-1 if c[-1] <= c.min() else 0))


@mech("D17", FD, "52-week high nearness (George & Hwang 2004)", "prior close within 2% of the 250-session high -> long")
def d17(i):
    c, h = daily(i, 250), daily(i, 250, "rh")
    if c is None:
        return None
    return DAY(1 if c[-1] >= 0.98 * h.max() else 0)


@mech("D18", FD, "three higher highs and lows (practice)", "3 sessions of higher highs and higher lows -> long; lower and lower -> short")
def d18(i):
    h, l_ = daily(i, 4, "rh"), daily(i, 4, "rl")
    if h is None:
        return None
    if (np.diff(h) > 0).all() and (np.diff(l_) > 0).all():
        return DAY(1)
    if (np.diff(h) < 0).all() and (np.diff(l_) < 0).all():
        return DAY(-1)


@mech("D19", FD, "smash day reversal (Williams)", "prior close below the low before it -> first close above the prior high 09:35-12:00 -> long; mirror")
def d19(i):
    a, b = prior(i), P2(i)
    if a is None or b is None:
        return None
    x = X()
    if a[4] < b[3]:
        r = scan(i, 186, 215, lambda j: 1 if x.C[i, j] > a[2] else 0)
    elif a[4] > b[2]:
        r = scan(i, 186, 215, lambda j: -1 if x.C[i, j] < a[3] else 0)
    else:
        return None
    return None if r is None else T(r[0], r[1])


@mech("D20", FD, "key reversal day (practice)", "prior made a lower low and closed above the close before -> long; mirror")
def d20(i):
    a, b = prior(i), P2(i)
    if a is None or b is None:
        return None
    if a[3] < b[3] and a[4] > b[4]:
        return DAY(1)
    if a[2] > b[2] and a[4] < b[4]:
        return DAY(-1)


@mech("D21", FD, "unfilled gap continuation (practice)", "prior session gapped > 0.2 ADR and never filled -> follow the gap")
def d21(i):
    a, b = prior(i), P2(i)
    if a is None or b is None:
        return None
    g = a[1] - b[4]
    if abs(g) <= 0.2 * X().A[i]:
        return None
    if (g > 0 and a[3] > b[4]) or (g < 0 and a[2] < b[4]):
        return DAY(sgn(g))


@mech("D22", FD, "close beyond the prior range (practice)", "prior close above the high before it -> long; below the low -> short")
def d22(i):
    a, b = prior(i), P2(i)
    if a is None or b is None:
        return None
    return DAY(1 if a[4] > b[2] else (-1 if a[4] < b[3] else 0))


@mech("D23", FD, "2-day streak continuation", "2 up closes -> long, 2 down -> short")
def d23(i):
    c = daily(i, 3)
    if c is None:
        return None
    d = np.diff(c)
    return DAY(1 if (d > 0).all() else (-1 if (d < 0).all() else 0))


def _rng(i, n):
    h, l_ = daily(i, n, "rh"), daily(i, n, "rl")
    return None if h is None else h - l_


@mech("D24", FD, "volatility expansion reversal", "5-session mean range > 1.2 x the 20-session mean -> fade the prior day's direction")
def d24(i):
    r, a = _rng(i, 20), prior(i)
    if r is None:
        return None
    if r[-5:].mean() > 1.2 * r.mean():
        return DAY(-sgn(a[4] - a[1]))


@mech("D25", FD, "volatility contraction continuation", "5-session mean range < 0.8 x the 20-session mean -> follow the prior day's direction")
def d25(i):
    r, a = _rng(i, 20), prior(i)
    if r is None:
        return None
    if r[-5:].mean() < 0.8 * r.mean():
        return DAY(sgn(a[4] - a[1]))


@mech("D26", FD, "last-hour carry to the next day", "sign of the prior session's 15:00-16:00 move -> follow next RTH")
def d26(i):
    p = X().prev[i]
    return None if p < 0 else DAY(sgn(mv(p, 252, 263)))


@mech("D27", FD, "close vs VWAP (practice)", "prior RTH close above its final VWAP -> long, below -> short")
def d27(i):
    x = X()
    p = x.prev[i]
    return None if p < 0 else DAY(sgn(x.rc[p] - x.vwapc[p]))


@mech("D28", FD, "NR7 then overnight direction (Crabel)", "prior range the narrowest of 7 -> trade the overnight move's side")
def d28(i):
    r, a = _rng(i, 7), prior(i)
    if r is None or r[-1] > r[:-1].min():
        return None
    return DAY(sgn(on_range(i)[3] - a[4]))


@mech("D29", FD, "doji after a run (practice)", "prior body < 10% of range after a 2-session move > 0.5 ADR -> fade that move")
def d29(i):
    a, c = prior(i), daily(i, 4)
    if c is None or not (a[2] - a[3]) > 0:
        return None
    if abs(a[4] - a[1]) < 0.1 * (a[2] - a[3]):
        run = c[-2] - c[0]
        if abs(run) > 0.5 * X().A[i]:
            return DAY(-sgn(run))


@mech("D30", FD, "weekly range position reversal", "prior close in the top 20% of the 5-session range -> short; bottom 20% -> long")
def d30(i):
    h, l_, c = daily(i, 5, "rh"), daily(i, 5, "rl"), daily(i, 5)
    if h is None or not h.max() > l_.min():
        return None
    pos = (c[-1] - l_.min()) / (h.max() - l_.min())
    return DAY(-1 if pos > 0.8 else (1 if pos < 0.2 else 0))


def _period_hl(i, key):
    """High, low and last close (session i's terms) of the latest whole calendar period (week / month) before the
    prior session's period."""
    x = X()
    p = x.prev[i]
    if p < 0:
        return None
    kp = key(x.date[p])
    idx = [q for q in x.R[max(0, x.kpos[i] - 60):x.kpos[i]] if key(x.date[q]) < kp]
    if not idx:
        return None
    last = key(x.date[idx[-1]])
    idx = [q for q in idx if key(x.date[q]) == last]
    o = [off(i, q) for q in idx]
    return (max(x.rh[q] + oo for q, oo in zip(idx, o)), min(x.rl[q] + oo for q, oo in zip(idx, o)), x.rc[idx[-1]] + o[-1])


def wk(d):
    y, w, _ = d.isocalendar()
    return y * 100 + w


def mo(d):
    return d.year * 100 + d.month


@mech("D31", FD, "weekly breakout (practice)", "prior close above the previous calendar week's high -> long; below its low -> short")
def d31(i):
    r, a = _period_hl(i, wk), prior(i)
    if r is None:
        return None
    return DAY(1 if a[4] > r[0] else (-1 if a[4] < r[1] else 0))


@mech("D32", FD, "monthly breakout (practice)", "prior close above the previous calendar month's high -> long; below its low -> short")
def d32(i):
    r, a = _period_hl(i, mo), prior(i)
    if r is None:
        return None
    return DAY(1 if a[4] > r[0] else (-1 if a[4] < r[1] else 0))


@mech("D33", FD, "2nd-order Markov chain of daily signs (own)", "P(up | last two signs) over 250 sessions > 0.55 -> long, < 0.45 -> short")
def d33(i):
    c = daily(i, 252)
    if c is None:
        return None
    s = np.sign(np.diff(c))
    st = s[:-1][:-1] * 2 + s[1:][:-1]
    nxt = s[2:]
    cur = s[-2] * 2 + s[-1]
    m = st == cur
    if m.sum() < 20:
        return None
    pu = (nxt[m] > 0).mean()
    return DAY(1 if pu > 0.55 else (-1 if pu < 0.45 else 0))


@mech("D34", FD, "weekday seasonality, rolling (own)", "sign of the mean RTH open-to-close of the last 52 same-weekday sessions")
def d34(i):
    x = X()
    wd = x.date[i].weekday()
    idx = [q for q in x.R[max(0, x.kpos[i] - 270):x.kpos[i]] if x.date[q].weekday() == wd][-52:]
    if len(idx) < 40:
        return None
    return DAY(sgn(np.mean([(x.rc[q] - x.ro[q]) / x.ro[q] for q in idx])))


def _tdom(x, q):
    """Trading-day-of-month (1 = the month's first RTH session) from the calendar of sessions."""
    k = x.kpos[q] if not x.has[q] else int(np.searchsorted(x.R, q))
    n = 1
    while k - n >= 0 and mo(x.date[x.R[k - n]]) == mo(x.date[q]):
        n += 1
    return n


@mech("D35", FD, "trading-day-of-month seasonality, rolling (own)", "sign of the mean RTH open-to-close on this trading day of the month over 24 months")
def d35(i):
    x = X()
    t = _tdom(x, i)
    idx = [q for q in x.R[max(0, x.kpos[i] - 520):x.kpos[i]] if _tdom(x, q) == t][-24:]
    if len(idx) < 18:
        return None
    return DAY(sgn(np.mean([(x.rc[q] - x.ro[q]) / x.ro[q] for q in idx])))


def _relvol(i):
    x = X()
    ix = didx(i, 21)
    if ix is None:
        return None
    return x.rv[ix[-1]] / x.rv[ix[:-1]].mean()


@mech("D36", FD, "high-volume day reversal (Campbell, Grossman & Wang 1993)", "prior RTH volume > 1.5 x its 20-session mean -> fade the prior day")
def d36(i):
    r, a = _relvol(i), prior(i)
    if r is None or not r > 1.5:
        return None
    return DAY(-sgn(a[4] - a[1]))


@mech("D37", FD, "low-volume day continuation (Campbell et al.)", "prior RTH volume < 0.7 x its 20-session mean -> follow the prior day")
def d37(i):
    r, a = _relvol(i), prior(i)
    if r is None or not r < 0.7:
        return None
    return DAY(sgn(a[4] - a[1]))


@mech("D38", FD, "20-day range position momentum", "prior close in the top 10% of the 20-session range -> long; bottom 10% -> short")
def d38(i):
    h, l_, c = daily(i, 20, "rh"), daily(i, 20, "rl"), daily(i, 20)
    if h is None or not h.max() > l_.min():
        return None
    pos = (c[-1] - l_.min()) / (h.max() - l_.min())
    return DAY(1 if pos > 0.9 else (-1 if pos < 0.1 else 0))


@mech("D39", FD, "daily RSI(14) trend (Wilder)", "RSI(14) of daily closes > 60 -> long, < 40 -> short")
def d39(i):
    c = daily(i, 80)
    if c is None:
        return None
    d = np.diff(c)
    up, dn = np.where(d > 0, d, 0.0), np.where(d < 0, -d, 0.0)
    au, ad = up[:14].mean(), dn[:14].mean()
    for u, v in zip(up[14:], dn[14:]):
        au, ad = (au * 13 + u) / 14, (ad * 13 + v) / 14
    rsi = 100.0 if ad == 0 else 100 - 100 / (1 + au / ad)
    return DAY(1 if rsi > 60 else (-1 if rsi < 40 else 0))


@mech("D40", FD, "two gaps in a row reversal (practice)", "the last two sessions both gapped up > 0.1 ADR -> short; both down -> long")
def d40(i):
    x = X()
    ix = didx(i, 3)
    if ix is None:
        return None
    g = [(x.ro[ix[k]] - x.rc[ix[k - 1]] - (x.cum[ix[k]] - x.cum[ix[k - 1]]) * 0) / x.A[i] for k in (1, 2)]
    g = [(x.ro[ix[k]] - (x.rc[ix[k - 1]] + off(ix[k], ix[k - 1]))) / x.A[i] for k in (1, 2)]
    return DAY(-1 if min(g) > 0.1 else (1 if max(g) < -0.1 else 0))


# ================================================================================================ O: overnight -> RTH
FO = "O overnight structure -> RTH"


@mech("O01", FO, "overnight trend continuation (practice)", "09:25 close vs prior RTH close > +0.3 ADR -> long at 09:30, < -0.3 ADR -> short")
def o01(i):
    a = prior(i)
    if a is None:
        return None
    d = on_range(i)[3] - a[4]
    A = X().A[i]
    return DAY(1 if d > 0.3 * A else (-1 if d < -0.3 * A else 0))


@mech("O02", FO, "overnight-intraday tug of war (Lou, Polk & Skouras 2019); mirror of O01", "09:25 close vs prior close > +0.3 ADR -> short, < -0.3 ADR -> long")
def o02(i):
    a = prior(i)
    if a is None:
        return None
    d = on_range(i)[3] - a[4]
    A = X().A[i]
    return DAY(-1 if d > 0.3 * A else (1 if d < -0.3 * A else 0))


@mech("O03", FO, "overnight close location", "09:25 close in the top 20% of the night's range -> long; bottom 20% -> short")
def o03(i):
    h, l_, _, c = on_range(i)
    if not h > l_:
        return None
    p = (c - l_) / (h - l_)
    return DAY(1 if p > 0.8 else (-1 if p < 0.2 else 0))


@mech("O04", FO, "Asia and Europe agree (own)", "18:00-02:00 and 02:00-09:25 moves both > 0.05 ADR the same way -> follow")
def o04(i):
    a, e, A = mv(i, 0, 95), mv(i, 96, 185), X().A[i]
    if abs(a) > 0.05 * A and abs(e) > 0.05 * A and sgn(a) == sgn(e):
        return DAY(sgn(a))


@mech("O05", FO, "London Judas swing (ICT practice)", "02:00-05:00 trades above the Asia high and 09:25 closes back below it -> short; mirror")
def o05(i):
    ah, al, c = hi(i, 0, 95), lo(i, 0, 95), on_range(i)[3]
    up = hi(i, 96, 131) > ah and c < ah
    dn = lo(i, 96, 131) < al and c > al
    if up != dn:
        return DAY(-1 if up else 1)


@mech("O06", FO, "night takes both prior extremes", "the night trades above the prior high and below the prior low -> fade the night's move")
def o06(i):
    a = prior(i)
    if a is None:
        return None
    h, l_, o, c = on_range(i)
    if h > a[2] and l_ < a[3]:
        return DAY(-sgn(c - o))


@mech("O07", FO, "failed overnight breakout (practice)", "night below the prior low, 09:25 back above it -> long; mirror")
def o07(i):
    a = prior(i)
    if a is None:
        return None
    h, l_, o, c = on_range(i)
    up = l_ < a[3] and c > a[3]
    dn = h > a[2] and c < a[2]
    if up != dn:
        return DAY(1 if up else -1)


@mech("O08", FO, "open vs overnight midpoint (practice)", "09:30 open above the night's midpoint -> long at 09:35, below -> short")
def o08(i):
    h, l_, _, _ = on_range(i)
    return T(186, sgn(X().ro[i] - (h + l_) / 2))


@mech("O09", FO, "heavy-volume night continuation", "overnight volume > 1.3 x its 20-session mean -> follow the night (09:25 vs prior close)")
def o09(i):
    x = X()
    ix = didx(i, 20)
    a = prior(i)
    if ix is None or a is None:
        return None
    v = np.nansum(x.V[i, :186])
    if v > 1.3 * np.mean([np.nansum(x.V[q, :186]) for q in ix]):
        return DAY(sgn(on_range(i)[3] - a[4]))


@mech("O10", FO, "08:30 release bar continuation (practice)", "08:30 bar range > 0.15 ADR -> follow its direction 08:35-10:00")
def o10(i):
    x = X()
    if not fin(i, 174) or not (x.H[i, 174] - x.L[i, 174]) > 0.15 * x.A[i]:
        return None
    return T(174, sgn(x.C[i, 174] - x.O[i, 174]), jx=192)


@mech("O11", FO, "08:30 release bar reversal (practice)", "08:30 bar range > 0.15 ADR -> fade its direction 09:30-11:00")
def o11(i):
    x = X()
    if not fin(i, 174) or not (x.H[i, 174] - x.L[i, 174]) > 0.15 * x.A[i]:
        return None
    return T(185, -sgn(x.C[i, 174] - x.O[i, 174]), jx=204)


@mech("O12", FO, "pre-open drift into the open (practice)", "09:00-09:25 move > 0.1 ADR -> follow 09:30-10:00")
def o12(i):
    m = mv(i, 180, 185)
    if abs(m) > 0.1 * X().A[i]:
        return T(185, sgn(m), jx=192)


@mech("O13", FO, "evening gap fade (own)", "18:00 open vs prior RTH close beyond 0.1 ADR -> fade 18:05-20:00")
def o13(i):
    a = prior(i)
    x = X()
    if a is None or not fin(i, 0):
        return None
    g = x.O[i, 0] - a[4]
    if abs(g) > 0.1 * x.A[i]:
        return T(0, -sgn(g), jx=24)


@mech("O14", FO, "evening first-hour continuation (own)", "18:00-19:00 move > 0.1 ADR -> follow to 02:00")
def o14(i):
    m = mv(i, 0, 11)
    if abs(m) > 0.1 * X().A[i]:
        return T(11, sgn(m), jx=96)


@mech("O15", FO, "London opening range breakout (practice)", "first close beyond the 03:00-03:30 range by 06:00 -> follow to 09:25, stop at the other side")
def o15(i):
    x = X()
    h, l_ = hi(i, 108, 113), lo(i, 108, 113)
    r = scan(i, 114, 143, lambda j: 1 if x.C[i, j] > h else (-1 if x.C[i, j] < l_ else 0))
    if r is None:
        return None
    return T(r[0], r[1], stop_px=(l_ if r[1] == 1 else h), jx=186)


@mech("O16", FO, "Tokyo opening drive (own)", "20:00-20:30 direction -> follow to 02:00")
def o16(i):
    m = mv(i, 24, 29)
    return T(29, sgn(m), jx=96) if m == m else None


@mech("O17", FO, "Asia move faded in RTH (own)", "18:00-02:00 move > 0.1 ADR -> fade at 09:30")
def o17(i):
    a = mv(i, 0, 95)
    if abs(a) > 0.1 * X().A[i]:
        return DAY(-sgn(a))


@mech("O18", FO, "Europe move carried into RTH (own)", "02:00-09:25 move > 0.2 ADR -> follow at 09:30")
def o18(i):
    e = mv(i, 96, 185)
    if abs(e) > 0.2 * X().A[i]:
        return DAY(sgn(e))


@mech("O19", FO, "quiet night, failed first break (own)", "night inside the prior range -> fade the first RTH close beyond the prior range by 12:00")
def o19(i):
    a = prior(i)
    if a is None:
        return None
    h, l_, _, _ = on_range(i)
    if not (h <= a[2] and l_ >= a[3]):
        return None
    x = X()
    r = scan(i, 187, 215, lambda j: -1 if x.C[i, j] > a[2] else (1 if x.C[i, j] < a[3] else 0))
    return None if r is None else T(*r)


@mech("O20", FO, "wide night exhaustion (own)", "night range > 0.6 ADR -> fade the night's move (09:25 vs prior close) at 09:30")
def o20(i):
    a = prior(i)
    h, l_, _, c = on_range(i)
    if a is None or not (h - l_) > 0.6 * X().A[i]:
        return None
    return DAY(-sgn(c - a[4]))


# ================================================================================================ P: the open
FP = "P opening dynamics"


@mech("P01", FP, "opening bar overreaction fade (practice)", "09:30 bar range > 0.2 ADR -> fade its direction 09:35-10:30")
def p01(i):
    x = X()
    if fin(i, 186) and (x.H[i, 186] - x.L[i, 186]) > 0.2 * x.A[i]:
        return T(186, -sgn(x.C[i, 186] - x.O[i, 186]), jx=198)


@mech("P02", FP, "three same-colour opening bars (practice)", "09:30, 09:35, 09:40 bars all up -> long at 09:45; all down -> short")
def p02(i):
    x = X()
    if not all(fin(i, j) for j in (186, 187, 188)):
        return None
    s = [sgn(x.C[i, j] - x.O[i, j]) for j in (186, 187, 188)]
    if s[0] != 0 and s.count(s[0]) == 3:
        return T(188, s[0])


@mech("P03", FP, "gap reversal confirmed (practice)", "gap > 0.15 ADR and 09:30-09:45 moves > 0.1 ADR against it -> follow the reversal")
def p03(i):
    g, A = gap(i), X().A[i]
    m = mv(i, 186, 188)
    if abs(g) > 0.15 * A and abs(m) > 0.1 * A and sgn(m) == -sgn(g):
        return T(188, sgn(m))


@mech("P04", FP, "open-test-drive (Dalton)", "gap; the first 15 minutes test the prior close, then 09:45 closes beyond the open in the gap's direction -> follow")
def p04(i):
    a, x = prior(i), X()
    if a is None or not fin(i, 188):
        return None
    g = x.ro[i] - a[4]
    if g > 0 and lo(i, 186, 188) <= a[4] and x.C[i, 188] > x.ro[i]:
        return T(188, 1)
    if g < 0 and hi(i, 186, 188) >= a[4] and x.C[i, 188] < x.ro[i]:
        return T(188, -1)


@mech("P05", FP, "open-rejection-reverse (Dalton)", "first 30 minutes go beyond the night's high and 10:00 closes back inside -> short; mirror")
def p05(i):
    x = X()
    if not fin(i, 191):
        return None
    h, l_, _, _ = on_range(i)
    up = hi(i, 186, 191) > h and x.C[i, 191] < h
    dn = lo(i, 186, 191) < l_ and x.C[i, 191] > l_
    if up != dn:
        return T(191, -1 if up else 1)


@mech("P06", FP, "thin opening drive fade (own)", "09:30-09:45 move > 0.15 ADR on volume below its 20-session mean -> fade to 11:00")
def p06(i):
    x = X()
    ix = didx(i, 20)
    m = mv(i, 186, 188)
    if ix is None or not abs(m) > 0.15 * x.A[i]:
        return None
    v = np.nansum(x.V[i, 186:189])
    if v < np.mean([np.nansum(x.V[q, 186:189]) for q in ix]):
        return T(188, -sgn(m), jx=204)


@mech("P07", FP, "10 o'clock reversal (practice)", "09:30-10:00 move > 0.15 ADR -> fade 10:00-11:00")
def p07(i):
    m = mv(i, 186, 191)
    if abs(m) > 0.15 * X().A[i]:
        return T(191, -sgn(m), jx=204)


@mech("P08", FP, "gap filled, continue (practice)", "the gap fills within 30 minutes -> follow the fill's direction from the bar that fills")
def p08(i):
    a, x = prior(i), X()
    if a is None:
        return None
    g = x.ro[i] - a[4]
    if abs(g) < 0.05 * x.A[i]:
        return None
    r = scan(i, 186, 191, lambda j: (-1 if (g > 0 and x.L[i, j] <= a[4]) else (1 if (g < 0 and x.H[i, j] >= a[4]) else 0)))
    return None if r is None else T(*r)


@mech("P09", FP, "open is the extreme (Dalton open-drive)", "at 10:00 the open is still the day's low -> long; still the high -> short")
def p09(i):
    x = X()
    if not fin(i, 191):
        return None
    lo_, hi_ = x.rlo[i, 191], x.rhi[i, 191]
    up = x.ro[i] <= lo_ + 0.25
    dn = x.ro[i] >= hi_ - 0.25
    if up != dn:
        return T(191, 1 if up else -1)


@mech("P10", FP, "wide opening range fade (own)", "09:30-09:45 range > 0.4 ADR -> fade its move to 11:00")
def p10(i):
    if (hi(i, 186, 188) - lo(i, 186, 188)) > 0.4 * X().A[i]:
        return T(188, -sgn(mv(i, 186, 188)), jx=204)


@mech("P11", FP, "open at the prior day's middle (own)", "open within the middle 20% of the prior range -> fade the first 0.15 ADR move from the open, target the open")
def p11(i):
    a, x = prior(i), X()
    if a is None:
        return None
    ro, A = x.ro[i], x.A[i]
    if abs(ro - (a[2] + a[3]) / 2) >= 0.1 * (a[2] - a[3]):
        return None
    r = scan(i, 187, 215, lambda j: -sgn(x.C[i, j] - ro) if abs(x.C[i, j] - ro) >= 0.15 * A else 0)
    return None if r is None else T(r[0], r[1], tgt=("p", ro))


@mech("P12", FP, "second-bar engulfing (practice)", "09:35 bar opposite in colour to 09:30 and engulfing its body -> follow the 09:35 bar")
def p12(i):
    x = X()
    if not (fin(i, 186) and fin(i, 187)):
        return None
    o1, c1, o2, c2 = x.O[i, 186], x.C[i, 186], x.O[i, 187], x.C[i, 187]
    if sgn(c1 - o1) * sgn(c2 - o2) == -1 and max(o2, c2) >= max(o1, c1) and min(o2, c2) <= min(o1, c1):
        return T(187, sgn(c2 - o2))


# ================================================================================================ M: time of day
FM = "M intraday timing"


@mech("M01", FM, "lunch reversal (practice)", "10:00-11:30 move > 0.2 ADR -> fade 11:30-13:30")
def m01(i):
    m = mv(i, 192, 209)
    if abs(m) > 0.2 * X().A[i]:
        return T(209, -sgn(m), jx=234)


@mech("M02", FM, "afternoon continuation (own)", "09:30-13:30 move > 0.1 ADR -> follow 13:30-15:00")
def m02(i):
    m = mv(i, 186, 233)
    if abs(m) > 0.1 * X().A[i]:
        return T(233, sgn(m), jx=252)


@mech("M03", FM, "14:00 reversal on non-FOMC days (own)", "not an FOMC day: 09:30-14:00 move > 0.3 ADR -> fade 14:00-15:55")
def m03(i):
    if G["meta"]["fomc"][i]:
        return None
    m = mv(i, 186, 239)
    if abs(m) > 0.3 * X().A[i]:
        return T(239, -sgn(m))


@mech("M04", FM, "power hour follows early afternoon (own)", "13:00-15:00 move > 0.05 ADR -> follow 15:00-15:55")
def m04(i):
    m = mv(i, 228, 251)
    if abs(m) > 0.05 * X().A[i]:
        return T(251, sgn(m))


@mech("M05", FM, "trend-day identification at 10:30 (practice)", "at 10:30 range >= 0.3 ADR and |close - open| >= 80% of it -> follow to 15:55")
def m05(i):
    x = X()
    if not fin(i, 197):
        return None
    r = x.rhi[i, 197] - x.rlo[i, 197]
    m = x.C[i, 197] - x.ro[i]
    if r >= 0.3 * x.A[i] and abs(m) >= 0.8 * r:
        return T(197, sgn(m))


def _late_break(i, s):
    x = X()
    r = scan(i, 228, 251, lambda j: (1 if x.C[i, j] > x.rhi[i, j - 1] else (-1 if x.C[i, j] < x.rlo[i, j - 1] else 0)))
    return None if r is None else T(r[0], s * r[1])


@mech("M06", FM, "late-day new extreme continuation (practice)", "first close beyond the day's range after 13:00 -> follow")
def m06(i):
    return _late_break(i, 1)


@mech("M07", FM, "late-day new extreme reversal; mirror of M06", "first close beyond the day's range after 13:00 -> fade")
def m07(i):
    return _late_break(i, -1)


@mech("M08", FM, "failed new extreme (practice)", "a new day high 10:30-14:30 followed within 3 bars by a close back below the old high -> short; mirror")
def m08(i):
    x = X()
    for j in range(198, 247):
        if not fin(i, j) or not fin(i, j - 1) and math.isnan(x.rhi[i, j - 1]):
            continue
        ph, pl = x.rhi[i, j - 1], x.rlo[i, j - 1]
        if x.H[i, j] > ph:
            for q in range(j + 1, min(j + 4, 252)):
                if fin(i, q) and x.C[i, q] < ph:
                    return T(q, -1)
        if x.L[i, j] < pl:
            for q in range(j + 1, min(j + 4, 252)):
                if fin(i, q) and x.C[i, q] > pl:
                    return T(q, 1)
    return None


def _hks(i, a, b):
    x = X()
    ix = didx(i, 20)
    if ix is None:
        return None
    v = [mv(q, a, b - 1) for q in ix]
    v = [u for u in v if u == u]
    if len(v) < 15:
        return None
    return T(a - 1, sgn(np.mean(v)), jx=b)


@mech("M09", FM, "intraday periodicity 10:00-10:30 (Heston, Korajczyk & Sadka 2010)", "sign of the mean 10:00-10:30 move of the last 20 sessions -> trade it today")
def m09(i):
    return _hks(i, 192, 198)


@mech("M10", FM, "intraday periodicity 12:00-12:30 (Heston et al.)", "sign of the mean 12:00-12:30 move of the last 20 sessions -> trade it today")
def m10(i):
    return _hks(i, 216, 222)


@mech("M11", FM, "intraday periodicity 14:30-15:00 (Heston et al.)", "sign of the mean 14:30-15:00 move of the last 20 sessions -> trade it today")
def m11(i):
    return _hks(i, 246, 252)


@mech("M12", FM, "overnight periodicity (Heston et al.)", "sign of the mean 18:00-09:30 move of the last 20 nights -> hold tonight")
def m12(i):
    ix = didx(i, 20)
    if ix is None:
        return None
    v = [mv(q, 0, 185) for q in ix]
    v = [u for u in v if u == u]
    return ON(sgn(np.mean(v))) if len(v) >= 15 else None


@mech("M13", FM, "weekday persistence, short window (own)", "sign of the mean RTH move of the last 8 same-weekday sessions")
def m13(i):
    x = X()
    wd = x.date[i].weekday()
    idx = [q for q in x.R[max(0, x.kpos[i] - 50):x.kpos[i]] if x.date[q].weekday() == wd][-8:]
    if len(idx) < 6:
        return None
    return DAY(sgn(np.mean([x.rc[q] - x.ro[q] for q in idx])))


@mech("M14", FM, "early extreme holds (practice)", "the day's high set 09:30-10:00 and not exceeded by 12:00 -> short 12:00-15:55; low -> long")
def m14(i):
    x = X()
    if not fin(i, 215):
        return None
    hh, ll = x.rhi[i, 215], x.rlo[i, 215]
    up = hi(i, 186, 191) >= hh
    dn = lo(i, 186, 191) <= ll
    if up != dn:
        return T(215, -1 if up else 1)


@mech("M15", FM, "noon midpoint side (own)", "at 12:00 the close above the morning range's midpoint (by > 0.05 ADR) -> long to 15:55; below -> short")
def m15(i):
    x = X()
    if not fin(i, 215):
        return None
    d = x.C[i, 215] - (x.rhi[i, 215] + x.rlo[i, 215]) / 2
    if abs(d) > 0.05 * x.A[i]:
        return T(215, sgn(d))


# ================================================================================================ V: volatility
FV = "V volatility state"


@mech("V01", FV, "wide first hour reversal (own)", "first-hour range > 0.6 ADR -> fade the 10:30 move from the open")
def v01(i):
    x = X()
    if fin(i, 197) and (x.rhi[i, 197] - x.rlo[i, 197]) > 0.6 * x.A[i]:
        return T(197, -sgn(x.C[i, 197] - x.ro[i]))


@mech("V02", FV, "narrow first hour continuation (own)", "first-hour range < 0.3 ADR -> follow the 10:30 move from the open")
def v02(i):
    x = X()
    if fin(i, 197) and (x.rhi[i, 197] - x.rlo[i, 197]) < 0.3 * x.A[i]:
        return T(197, sgn(x.C[i, 197] - x.ro[i]))


def _spikes(i, s):
    js, O, H, L, C, V = compressed(i)
    A = X().A[i]
    r = H - L
    out = []
    for k in range(12, len(js)):
        j = js[k]
        if 188 <= j <= 251 and r[k] > 3 * r[k - 12:k].mean() and r[k] > 0.08 * A:
            out.append(T(j, s * sgn(C[k] - O[k]), 0.2, jx=j + 13))
    return out


@mech("V03", FV, "range-spike bar reversal (practice)", "5-minute range > 3 x the last 12 bars' mean (and > 0.08 ADR) -> fade it for 60 minutes")
def v03(i):
    return _spikes(i, -1)


@mech("V04", FV, "range-spike bar continuation; mirror of V03", "5-minute range > 3 x the last 12 bars' mean -> follow it for 60 minutes")
def v04(i):
    return _spikes(i, 1)


@mech("V05", FV, "squeeze breakout (practice)", "6 bars each < half the prior 20 bars' mean range, then a close beyond their range within 6 bars -> follow 60 minutes")
def v05(i):
    js, O, H, L, C, V = compressed(i)
    r = H - L
    out = []
    k = 26
    while k < len(js) - 1:
        if js[k] > 251:
            break
        base = r[k - 26:k - 6].mean()
        if js[k] >= 187 and (r[k - 6:k] < 0.5 * base).all():
            h, l_ = H[k - 6:k].max(), L[k - 6:k].min()
            for q in range(k, min(k + 6, len(js))):
                if js[q] > 251:
                    break
                if C[q] > h or C[q] < l_:
                    out.append(T(js[q], 1 if C[q] > h else -1, stop_px=(l_ if C[q] > h else h), jx=js[q] + 13))
                    k = q
                    break
        k += 1
    return out


@mech("V06", FV, "exhausted range by 13:00 (own)", "day range >= 1.2 ADR at 13:00 -> trade back toward the range's midpoint")
def v06(i):
    x = X()
    if not fin(i, 227):
        return None
    h, l_ = x.rhi[i, 227], x.rlo[i, 227]
    if h - l_ >= 1.2 * x.A[i]:
        mid = (h + l_) / 2
        return T(227, -sgn(x.C[i, 227] - mid), tgt=("p", mid))


@mech("V07", FV, "late expansion of a quiet day (own)", "day range < 0.5 ADR at 13:00 -> follow the first close beyond the day's range")
def v07(i):
    x = X()
    if not fin(i, 227) or not (x.rhi[i, 227] - x.rlo[i, 227]) < 0.5 * x.A[i]:
        return None
    r = scan(i, 228, 251, lambda j: (1 if x.C[i, j] > x.rhi[i, j - 1] else (-1 if x.C[i, j] < x.rlo[i, j - 1] else 0)))
    return None if r is None else T(*r)


def _gk(x, q):
    h, l_, o, c = x.rh[q], x.rl[q], x.ro[q], x.rc[q]
    return 0.5 * math.log(h / l_) ** 2 - (2 * math.log(2) - 1) * math.log(c / o) ** 2


@mech("V08", FV, "gap fade after a volatile day (Garman-Klass)", "prior day's Garman-Klass variance > 1.5 x its 20-session mean -> fade the gap at 09:35, target the prior close")
def v08(i):
    x = X()
    ix = didx(i, 21)
    a = prior(i)
    if ix is None:
        return None
    if _gk(x, ix[-1]) > 1.5 * np.mean([_gk(x, q) for q in ix[:-1]]):
        g = x.ro[i] - a[4]
        if abs(g) > 0.05 * x.A[i]:
            return T(186, -sgn(g), tgt=("p", a[4]))


def _fh_rv(q):
    x = X()
    c = x.C[q, 186:198]
    c = c[np.isfinite(c)]
    return np.std(np.diff(np.log(c))) if len(c) > 5 else NAN


@mech("V09", FV, "first-hour realized volatility shock (own)", "first-hour 5-minute return s.d. > 1.5 x its 20-session mean -> fade the 10:30 move to 12:00")
def v09(i):
    x = X()
    ix = didx(i, 20)
    if ix is None or not fin(i, 197):
        return None
    if _fh_rv(i) > 1.5 * np.nanmean([_fh_rv(q) for q in ix]):
        return T(197, -sgn(x.C[i, 197] - x.ro[i]), jx=216)


# ================================================================================================ U: volume
FU = "U volume and volume profile"


def _vbars(i):
    js, O, H, L, C, V = compressed(i)
    return js, O, H, L, C, V


@mech("U01", FU, "volume climax at the extreme (practice)", "bar volume > 3 x the last 20 bars' mean on a new day high -> short 60 minutes; new low -> long")
def u01(i):
    x = X()
    js, O, H, L, C, V = _vbars(i)
    out = []
    for k in range(20, len(js)):
        j = js[k]
        if not 189 <= j <= 251 or not V[k] > 3 * V[k - 20:k].mean():
            continue
        if H[k] > x.rhi[i, j - 1]:
            out.append(T(j, -1, 0.2, jx=j + 13))
        elif L[k] < x.rlo[i, j - 1]:
            out.append(T(j, 1, 0.2, jx=j + 13))
    return out


@mech("U02", FU, "volume-confirmed breakout (practice)", "close beyond the last 12 bars' range on volume > 2 x the 20-bar mean -> follow 60 minutes")
def u02(i):
    js, O, H, L, C, V = _vbars(i)
    out = []
    for k in range(20, len(js)):
        j = js[k]
        if not 189 <= j <= 251 or not V[k] > 2 * V[k - 20:k].mean():
            continue
        if C[k] > H[k - 12:k].max():
            out.append(T(j, 1, 0.2, jx=j + 13))
        elif C[k] < L[k - 12:k].min():
            out.append(T(j, -1, 0.2, jx=j + 13))
    return out


@mech("U03", FU, "thin new extreme fade (practice)", "a new day high on volume below the 20-bar mean -> short 60 minutes; new low -> long")
def u03(i):
    x = X()
    js, O, H, L, C, V = _vbars(i)
    out = []
    for k in range(20, len(js)):
        j = js[k]
        if not 192 <= j <= 251 or not V[k] < V[k - 20:k].mean():
            continue
        if H[k] > x.rhi[i, j - 1]:
            out.append(T(j, -1, 0.2, jx=j + 13))
        elif L[k] < x.rlo[i, j - 1]:
            out.append(T(j, 1, 0.2, jx=j + 13))
    return out


def _fhv(q):
    return np.nansum(X().V[q, 186:198])


@mech("U04", FU, "heavy first hour = trend day (Dalton)", "first-hour volume > 1.5 x its 20-session mean -> follow the 10:30 move from the open")
def u04(i):
    x = X()
    ix = didx(i, 20)
    if ix is None or not fin(i, 197):
        return None
    if _fhv(i) > 1.5 * np.mean([_fhv(q) for q in ix]):
        return T(197, sgn(x.C[i, 197] - x.ro[i]))


@mech("U05", FU, "light first hour = range day (Dalton)", "first-hour volume < 0.7 x its 20-session mean -> fade the first close beyond the first hour's range")
def u05(i):
    x = X()
    ix = didx(i, 20)
    if ix is None or not fin(i, 197):
        return None
    if _fhv(i) < 0.7 * np.mean([_fhv(q) for q in ix]):
        h, l_ = x.rhi[i, 197], x.rlo[i, 197]
        r = scan(i, 198, 251, lambda j: -1 if x.C[i, j] > h else (1 if x.C[i, j] < l_ else 0))
        return None if r is None else T(*r)


@mech("U06", FU, "price up on falling volume (practice)", "6-bar rise > 0.1 ADR with a falling volume slope -> short 60 minutes; mirror")
def u06(i):
    js, O, H, L, C, V = _vbars(i)
    A = X().A[i]
    out = []
    t = np.arange(6)
    for k in range(6, len(js)):
        j = js[k]
        if not 192 <= j <= 251:
            continue
        d = C[k] - C[k - 6]
        if abs(d) > 0.1 * A and np.polyfit(t, V[k - 5:k + 1], 1)[0] < 0:
            out.append(T(j, -sgn(d), 0.2, jx=j + 13))
    return out


def _delta(i, a, b):
    x = X()
    O, C, V = x.O[i, a:b + 1], x.C[i, a:b + 1], x.V[i, a:b + 1]
    m = np.isfinite(C)
    return float(np.sum(np.sign(C[m] - O[m]) * V[m]))


@mech("U07", FU, "bar-delta proxy of the first hour (own)", "sum of sign(close - open) x volume over 09:30-10:30 > 0 -> long at 10:30; < 0 -> short")
def u07(i):
    if fin(i, 197):
        return T(197, sgn(_delta(i, 186, 197)))


@mech("U08", FU, "delta divergence at a new extreme (own)", "after 11:00 a new day high with cumulative bar-delta below its level at the previous high -> short; mirror")
def u08(i):
    x = X()
    cd, d_at_h, d_at_l = 0.0, None, None
    for j in range(186, 252):
        if not fin(i, j):
            continue
        cd += np.sign(x.C[i, j] - x.O[i, j]) * x.V[i, j]
        newh = j == 186 or x.H[i, j] > x.rhi[i, j - 1]
        newl = j == 186 or x.L[i, j] < x.rlo[i, j - 1]
        if newh:
            if j >= 204 and d_at_h is not None and cd < d_at_h:
                return T(j, -1)
            d_at_h = cd
        if newl:
            if j >= 204 and d_at_l is not None and cd > d_at_l:
                return T(j, 1)
            d_at_l = cd
    return None


def _profile(i):
    """Prior RTH session's volume profile in session i's terms: (POC, VAL, VAH), 5-point buckets of the bars' typical price."""
    x = X()
    key = ("prof", i)
    if key in x.cache:
        return x.cache[key]
    p = x.prev[i]
    res = None
    if p >= 0:
        h, l_, c, v = x.H[p, 186:264], x.L[p, 186:264], x.C[p, 186:264], x.V[p, 186:264]
        m = np.isfinite(c) & (v > 0)
        if m.sum() > 10:
            tp = (h[m] + l_[m] + c[m]) / 3
            b = np.floor(tp / 5.0).astype(np.int64)
            lo_b = b.min()
            vol = np.bincount(b - lo_b, weights=v[m])
            k = int(np.argmax(vol))
            a_, z_ = k, k
            tot, need = vol[k], 0.7 * vol.sum()
            while tot < need:
                up = vol[z_ + 1] if z_ + 1 < len(vol) else -1
                dn = vol[a_ - 1] if a_ - 1 >= 0 else -1
                if up >= dn:
                    z_ += 1
                    tot += up
                else:
                    a_ -= 1
                    tot += dn
            o = off(i, p)
            res = ((lo_b + k) * 5.0 + 2.5 + o, (lo_b + a_) * 5.0 + o, (lo_b + z_ + 1) * 5.0 + o)
    x.cache[key] = res
    return res


@mech("U09", FU, "open vs prior POC (Steidlmayer market profile)", "09:30 open above the prior day's point of control -> long at 09:35; below -> short")
def u09(i):
    pf = _profile(i)
    return None if pf is None else T(186, sgn(X().ro[i] - pf[0]))


@mech("U10", FU, "80% rule (Dalton)", "open outside the prior value area, then two 30-minute closes inside it -> trade to the far edge")
def u10(i):
    pf, x = _profile(i), X()
    if pf is None:
        return None
    poc, val, vah = pf
    ro = x.ro[i]
    if val <= ro <= vah:
        return None
    inside = 0
    for j in range(191, 240, 6):
        if not fin(i, j):
            continue
        inside = inside + 1 if val <= x.C[i, j] <= vah else 0
        if inside == 2:
            return T(j, -1 if ro > vah else 1, tgt=("p", val if ro > vah else vah))
    return None


@mech("U11", FU, "value-area edges fade (Dalton)", "open inside the prior value area -> fade the first close beyond an edge, target the POC")
def u11(i):
    pf, x = _profile(i), X()
    if pf is None:
        return None
    poc, val, vah = pf
    if not val <= x.ro[i] <= vah:
        return None
    r = scan(i, 189, 239, lambda j: -1 if x.C[i, j] > vah else (1 if x.C[i, j] < val else 0))
    return None if r is None else T(r[0], r[1], tgt=("p", poc))


@mech("U12", FU, "acceptance outside value (Dalton)", "open outside the prior value area and the first hour never trades back in -> follow away from value")
def u12(i):
    pf, x = _profile(i), X()
    if pf is None or not fin(i, 197):
        return None
    poc, val, vah = pf
    if x.ro[i] > vah and lo(i, 186, 197) > vah:
        return T(197, 1)
    if x.ro[i] < val and hi(i, 186, 197) < val:
        return T(197, -1)


@mech("U13", FU, "naked POC magnet (practice)", "prior POC untouched by 10:00 and within 0.5 ADR -> trade toward it, target it")
def u13(i):
    pf, x = _profile(i), X()
    if pf is None or not fin(i, 191):
        return None
    poc = pf[0]
    if x.rlo[i, 191] > poc or x.rhi[i, 191] < poc:
        if abs(x.C[i, 191] - poc) < 0.5 * x.A[i]:
            return T(191, sgn(poc - x.C[i, 191]), tgt=("p", poc))


@mech("U14", FU, "closing-imbalance proxy carried overnight (own)", "prior 15:45-15:55 move on volume > 2 x its 20-session mean -> hold its direction 18:00-09:30")
def u14(i):
    x = X()
    p = x.prev[i]
    ix = didx(p, 20) if p >= 0 else None
    if ix is None:
        return None
    v = np.nansum(x.V[p, 261:263])
    if v > 2 * np.mean([np.nansum(x.V[q, 261:263]) for q in ix]):
        return ON(sgn(mv(p, 261, 262)))


@mech("U15", FU, "heavy up day, overnight follow-through (own)", "prior RTH up with volume > 1.3 x its 20-session mean -> long 18:00-09:30")
def u15(i):
    x = X()
    r = _relvol(i)
    p = x.prev[i]
    if r is not None and r > 1.3 and x.rc[p] > x.ro[p]:
        return ON(1)


@mech("U16", FU, "volume share above VWAP (own)", "10:00-12:00: > 70% of volume traded above VWAP -> long 12:00-15:55; < 30% -> short")
def u16(i):
    x = X()
    if not fin(i, 215):
        return None
    c, v, w = x.C[i, 192:216], x.V[i, 192:216], x.vw[i, 192:216]
    m = np.isfinite(c) & np.isfinite(w)
    if not v[m].sum() > 0:
        return None
    sh = v[m][c[m] > w[m]].sum() / v[m].sum()
    return T(215, 1 if sh > 0.7 else (-1 if sh < 0.3 else 0))


# ================================================================================================ X: NQ and ES
FX = "X NQ vs ES"


def _rs(i, j):
    x = X()
    return (x.C[i, j] / x.ro[i] - 1) - (x.EC[i, j] / x.ero[i] - 1)


@mech("X01", FX, "relative-strength persistence (own)", "NQ beats ES by > 0.1% from 09:30 to 10:30 -> long NQ to 15:55; trails by > 0.1% -> short")
def x01(i):
    d = _rs(i, 197)
    return T(197, 1 if d > 0.001 else (-1 if d < -0.001 else 0)) if d == d else None


@mech("X02", FX, "relative-strength reversal; mirror of X01", "NQ beats ES by > 0.1% at 10:30 -> short NQ; trails -> long")
def x02(i):
    d = _rs(i, 197)
    return T(197, -1 if d > 0.001 else (1 if d < -0.001 else 0)) if d == d else None


@mech("X03", FX, "ES leads NQ (lead-lag, Hasbrouck 1995 style)", "ES 5-minute return > 0.1% while NQ's < half of it -> NQ in ES's direction for 30 minutes")
def x03(i):
    x = X()
    out = []
    for j in range(189, 252):
        if not (fin(i, j) and fin(i, j - 1)) or math.isnan(x.EC[i, j]) or math.isnan(x.EC[i, j - 1]):
            continue
        e = x.EC[i, j] / x.EC[i, j - 1] - 1
        n = x.C[i, j] / x.C[i, j - 1] - 1
        if abs(e) > 0.001 and n * sgn(e) < 0.5 * abs(e):
            out.append(T(j, sgn(e), 0.15, jx=j + 7))
    return out


@mech("X04", FX, "NQ/ES spread mean reversion (pairs trading, Gatev et al. 2006)", "20-session NQ-minus-ES RTH return z-score vs 120 sessions > 2 -> short NQ; < -2 -> long")
def x04(i):
    x = X()
    ix = didx(i, 120)
    if ix is None:
        return None
    d = (x.rc[ix] / x.ro[ix] - 1) - (x.erc[ix] / x.ero[ix] - 1)
    if not np.isfinite(d).all():
        return None
    s = np.convolve(d, np.ones(20), "valid")
    z = (s[-1] - s.mean()) / s.std()
    return DAY(-1 if z > 2 else (1 if z < -2 else 0))


@mech("X05", FX, "NQ/ES decoupling (own)", "09:30-11:30 5-minute return correlation < 0.6 -> fade NQ's 09:30-11:30 move")
def x05(i):
    x = X()
    if not fin(i, 209):
        return None
    c, e = x.C[i, 186:210], x.EC[i, 186:210]
    m = np.isfinite(c) & np.isfinite(e)
    if m.sum() < 18:
        return None
    rc, re = np.diff(np.log(c[m])), np.diff(np.log(e[m]))
    if np.std(rc) == 0 or np.std(re) == 0:
        return None
    if np.corrcoef(rc, re)[0, 1] < 0.6:
        return T(209, -sgn(mv(i, 186, 209)))


@mech("X06", FX, "reverse SMT: NQ fails to confirm ES (own)", "after 10:00 ES makes a new RTH high and NQ does not -> short NQ; new low -> long")
def x06(i):
    x = X()
    for j in range(192, 252):
        if not fin(i, j) or math.isnan(x.EH[i, j]):
            continue
        up = x.EH[i, j] > x.erhi[i, j - 1] and not x.H[i, j] > x.rhi[i, j - 1]
        dn = x.EL[i, j] < x.erlo[i, j - 1] and not x.L[i, j] < x.rlo[i, j - 1]
        if up != dn:
            return T(j, -1 if up else 1)
    return None


@mech("X07", FX, "SMT at the prior day's extremes (ICT practice)", "NQ trades above its prior high while ES stays below its own -> short; mirror")
def x07(i):
    x = X()
    a = prior(i)
    p = x.prev[i]
    if a is None or math.isnan(x.erh[p]):
        return None
    for j in range(187, 252):
        if not fin(i, j) or math.isnan(x.erhi[i, j]):
            continue
        up = x.H[i, j] > a[2] and x.erhi[i, j] <= x.erh[p]
        dn = x.L[i, j] < a[3] and x.erlo[i, j] >= x.erl[p]
        if up != dn:
            return T(j, -1 if up else 1)
    return None


@mech("X08", FX, "overnight SMT at the prior extremes (ICT practice)", "night: NQ above its prior high, ES not above its own -> short at 09:30; mirror")
def x08(i):
    x = X()
    a = prior(i)
    p = x.prev[i]
    if a is None or math.isnan(x.erh[p]):
        return None
    h, l_, _, _ = on_range(i)
    eh, el = hi(i, 0, 185, x.EH), lo(i, 0, 185, x.EL)
    up = h > a[2] and eh <= x.erh[p]
    dn = l_ < a[3] and el >= x.erl[p]
    if up != dn:
        return DAY(-1 if up else 1)


@mech("X09", FX, "gap divergence, NQ follows ES (own)", "NQ and ES gap opposite ways (NQ > 0.05 ADR) -> trade NQ in ES's direction at 09:35")
def x09(i):
    x = X()
    a = prior(i)
    p = x.prev[i]
    if a is None or math.isnan(x.erc[p]):
        return None
    gn, ge = x.ro[i] - a[4], x.ero[i] - x.erc[p]
    if abs(gn) > 0.05 * x.A[i] and sgn(gn) * sgn(ge) == -1:
        return T(186, sgn(ge))


@mech("X10", FX, "ES's opening direction for NQ (own)", "ES's 09:30-09:45 move -> trade NQ that way at 09:45")
def x10(i):
    x = X()
    if math.isnan(x.EC[i, 188]):
        return None
    return T(188, sgn(x.EC[i, 188] - x.ero[i]))


@mech("X11", FX, "beta residual reversal (statistical arbitrage, Avellaneda & Lee 2010)", "NQ 09:30-12:00 return minus 20-session beta x ES's beyond 0.3% -> fade to 15:55")
def x11(i):
    x = X()
    ix = didx(i, 20)
    if ix is None or not fin(i, 215) or math.isnan(x.EC[i, 215]):
        return None
    rn, re = x.rc[ix] / x.ro[ix] - 1, x.erc[ix] / x.ero[ix] - 1
    if not (np.isfinite(rn).all() and np.isfinite(re).all()) or re.var() == 0:
        return None
    b = np.cov(rn, re)[0, 1] / re.var(ddof=1)
    res = (x.C[i, 215] / x.ro[i] - 1) - b * (x.EC[i, 215] / x.ero[i] - 1)
    if abs(res) > 0.003:
        return T(215, -sgn(res))


@mech("X12", FX, "ES-led overnight catch-up (own)", "ES's night return beats NQ's by > 0.2% -> long NQ at 09:30; trails by > 0.2% -> short")
def x12(i):
    x = X()
    a = prior(i)
    p = x.prev[i]
    if a is None or math.isnan(x.erc[p]):
        return None
    ec = lc(i, 0, 185)
    if ec[0] is None or math.isnan(x.EC[i, ec[0]]):
        return None
    re = x.EC[i, ec[0]] / x.erc[p] - 1
    rn = on_range(i)[3] / a[4] - 1
    if abs(re) > 0.03:
        return None
    d = re - rn
    return DAY(1 if d > 0.002 else (-1 if d < -0.002 else 0))


# ================================================================================================ A: price action
FA = "A price action"


@mech("A01", FA, "pin bar at the day's extreme (practice)", "new day high (after 10:00) with an upper wick > 2/3 of the bar -> short 60 minutes; mirror")
def a01(i):
    x = X()
    out = []
    for j in range(192, 252):
        if not fin(i, j):
            continue
        o, h, l_, c = x.O[i, j], x.H[i, j], x.L[i, j], x.C[i, j]
        r = h - l_
        if r < 0.03 * x.A[i]:
            continue
        if h > x.rhi[i, j - 1] and h - max(o, c) > 2 / 3 * r:
            out.append(T(j, -1, 0.2, jx=j + 13))
        elif l_ < x.rlo[i, j - 1] and min(o, c) - l_ > 2 / 3 * r:
            out.append(T(j, 1, 0.2, jx=j + 13))
    return out


def _bars30(i, a=186):
    """30-minute bars from slot a: [(end slot, o, h, l, c)]."""
    x = X()
    out = []
    for s in range(a, 258, 6):
        o_ = fo(i, s, s + 5)
        c_ = lc(i, s, s + 5)
        if o_[0] is None:
            continue
        out.append((s + 5, o_[1], hi(i, s, s + 5), lo(i, s, s + 5), c_[1]))
    return out


@mech("A02", FA, "30-minute engulfing at the day's extreme (practice)", "a 30-minute bar engulfing the previous one's body at the day high (bearish) -> short 60 minutes; mirror")
def a02(i):
    x = X()
    b = _bars30(i)
    out = []
    for k in range(1, len(b)):
        e, o, h, l_, c = b[k]
        _, o1, h1, l1, c1 = b[k - 1]
        if e > 251:
            break
        eng = max(o, c) >= max(o1, c1) and min(o, c) <= min(o1, c1) and sgn(c - o) * sgn(c1 - o1) == -1
        if not eng:
            continue
        if c < o and max(h, h1) >= x.rhi[i, e]:
            out.append(T(e, -1, 0.2, jx=e + 13))
        elif c > o and min(l_, l1) <= x.rlo[i, e]:
            out.append(T(e, 1, 0.2, jx=e + 13))
    return out


@mech("A03", FA, "three-bar reversal (practice)", "bar j-1 makes a new day high and bar j closes below bar j-2's low -> short 60 minutes; mirror")
def a03(i):
    x = X()
    out = []
    for j in range(192, 252):
        if not (fin(i, j) and fin(i, j - 1) and fin(i, j - 2)):
            continue
        if x.H[i, j - 1] > x.rhi[i, j - 2] and x.C[i, j] < x.L[i, j - 2]:
            out.append(T(j, -1, 0.2, jx=j + 13))
        elif x.L[i, j - 1] < x.rlo[i, j - 2] and x.C[i, j] > x.H[i, j - 2]:
            out.append(T(j, 1, 0.2, jx=j + 13))
    return out


@mech("A04", FA, "three inside bars breakout (practice)", "3 bars inside a mother bar, then the first close beyond the mother bar within 6 bars -> follow 60 minutes")
def a04(i):
    js, O, H, L, C, V = compressed(i)
    out = []
    k = 0
    while k + 4 < len(js):
        if js[k] < 186:
            k += 1
            continue
        mh, ml = H[k], L[k]
        if all(H[k + q] < mh and L[k + q] > ml for q in (1, 2, 3)):
            for q in range(k + 4, min(k + 10, len(js))):
                if js[q] > 251:
                    break
                if C[q] > mh or C[q] < ml:
                    out.append(T(js[q], 1 if C[q] > mh else -1, 0.2, jx=js[q] + 13))
                    break
            k += 4
        else:
            k += 1
    return out


@mech("A05", FA, "failed 1-hour breakout trap (practice)", "close beyond the last 12 bars' range, then within 3 bars a close back inside -> fade 60 minutes, stop beyond the excursion")
def a05(i):
    js, O, H, L, C, V = compressed(i)
    A = X().A[i]
    out = []
    for k in range(12, len(js) - 1):
        j = js[k]
        if not 192 <= j <= 248:
            continue
        h, l_ = H[k - 12:k].max(), L[k - 12:k].min()
        s = 1 if C[k] > h else (-1 if C[k] < l_ else 0)
        if not s:
            continue
        lev = h if s == 1 else l_
        for q in range(k + 1, min(k + 4, len(js))):
            if (s == 1 and C[q] < lev) or (s == -1 and C[q] > lev):
                ext = H[k:q + 1].max() if s == 1 else L[k:q + 1].min()
                out.append(T(js[q], -s, stop_px=ext + s * 0.02 * A, jx=js[q] + 13))
                break
    return out


@mech("A06", FA, "double top / bottom at the day's extreme (practice)", "a retest within 0.05 ADR of the day high after >= 6 bars and a 0.15 ADR pullback, red bar -> short 60 minutes; mirror")
def a06(i):
    x = X()
    A = x.A[i]
    out = []
    for j in range(195, 252):
        if not fin(i, j):
            continue
        hh, ll = x.rhi[i, j - 1], x.rlo[i, j - 1]
        hs = [q for q in range(186, j) if fin(i, q) and x.H[i, q] == hh]
        ls = [q for q in range(186, j) if fin(i, q) and x.L[i, q] == ll]
        if hs and j - hs[-1] >= 6 and lo(i, hs[-1], j - 1) <= hh - 0.15 * A and abs(x.H[i, j] - hh) <= 0.05 * A and x.C[i, j] < x.O[i, j]:
            out.append(T(j, -1, 0.2, jx=j + 13))
        elif ls and j - ls[-1] >= 6 and hi(i, ls[-1], j - 1) >= ll + 0.15 * A and abs(x.L[i, j] - ll) <= 0.05 * A and x.C[i, j] > x.O[i, j]:
            out.append(T(j, 1, 0.2, jx=j + 13))
    return out


@mech("A07", FA, "higher low then break of the swing high (Dow structure)", "after 11:00, a 3-bar swing low above the day low, then a close above the last swing high -> long; mirror")
def a07(i):
    js, O, H, L, C, V = compressed(i)
    x = X()
    ph = pl = None
    for k in range(2, len(js)):
        j = js[k]
        if j < 187:
            continue
        if L[k - 1] < L[k - 2] and L[k - 1] < L[k]:
            pl = (js[k - 1], L[k - 1])
        if H[k - 1] > H[k - 2] and H[k - 1] > H[k]:
            ph = (js[k - 1], H[k - 1])
        if j < 204 or j > 251 or ph is None or pl is None:
            continue
        if pl[1] > x.rlo[i, j] and pl[0] > ph[0] - 100 and C[k] > ph[1] and C[k - 1] <= ph[1]:
            return T(j, 1)
        if ph[1] < x.rhi[i, j] and C[k] < pl[1] and C[k - 1] >= pl[1]:
            return T(j, -1)
    return None


@mech("A08", FA, "ABC pullback in a morning trend (practice)", "10:30 move > 0.3 ADR; a 38% pullback of the leg; then a close beyond the prior bar's high (low) -> follow")
def a08(i):
    x = X()
    if not fin(i, 197):
        return None
    m = x.C[i, 197] - x.ro[i]
    A = x.A[i]
    if abs(m) <= 0.3 * A:
        return None
    s = sgn(m)
    pulled = False
    for j in range(198, 252):
        if not (fin(i, j) and fin(i, j - 1)):
            continue
        if s == 1:
            leg = x.rhi[i, j] - x.ro[i]
            if x.L[i, j] <= x.rhi[i, j] - 0.382 * leg:
                pulled = True
            elif pulled and x.C[i, j] > x.H[i, j - 1]:
                return T(j, 1)
        else:
            leg = x.ro[i] - x.rlo[i, j]
            if x.H[i, j] >= x.rlo[i, j] + 0.382 * leg:
                pulled = True
            elif pulled and x.C[i, j] < x.L[i, j - 1]:
                return T(j, -1)
    return None


@mech("A09", FA, "fair value gap retrace with the trend (ICT practice)", "a 3-bar gap in the day's direction (10:00-14:00), price trades back into it and closes beyond its far edge -> follow, stop past the gap")
def a09(i):
    x = X()
    A = x.A[i]
    for k in range(194, 241):
        if not (fin(i, k) and fin(i, k - 2)):
            continue
        s = sgn(x.C[i, k] - x.ro[i])
        if s == 1 and x.H[i, k - 2] < x.L[i, k]:
            top, bot = x.L[i, k], x.H[i, k - 2]
        elif s == -1 and x.L[i, k - 2] > x.H[i, k]:
            top, bot = x.H[i, k], x.L[i, k - 2]
        else:
            continue
        for q in range(k + 1, min(k + 25, 252)):
            if not fin(i, q):
                continue
            if (s == 1 and x.L[i, q] <= top and x.C[i, q] > bot) or (s == -1 and x.H[i, q] >= top and x.C[i, q] < bot):
                return T(q, s, stop_px=bot - s * 0.02 * A)
    return None


@mech("A10", FA, "order-block retest (ICT practice)", "a displacement bar (body > 0.15 ADR); its last opposite bar retested and held -> follow, stop past the block")
def a10(i):
    x = X()
    A = x.A[i]
    for d in range(188, 240):
        if not fin(i, d):
            continue
        body = x.C[i, d] - x.O[i, d]
        if abs(body) <= 0.15 * A:
            continue
        s = sgn(body)
        ob = next((q for q in range(d - 1, 185, -1) if fin(i, q) and sgn(x.C[i, q] - x.O[i, q]) == -s), None)
        if ob is None:
            continue
        bh, bl = x.H[i, ob], x.L[i, ob]
        for q in range(d + 2, min(d + 25, 252)):
            if not fin(i, q):
                continue
            if (s == 1 and x.L[i, q] <= bh and x.C[i, q] > bl) or (s == -1 and x.H[i, q] >= bl and x.C[i, q] < bh):
                return T(q, s, stop_px=(bl if s == 1 else bh) - s * 0.02 * A)
    return None


@mech("A11", FA, "equal highs / lows swept (ICT liquidity sweep)", "two 3-bar swing highs within 0.02 ADR, then a bar above both closing below the lower -> short 60 minutes; mirror")
def a11(i):
    js, O, H, L, C, V = compressed(i)
    A = X().A[i]
    sh, sl_ = [], []
    out = []
    for k in range(2, len(js)):
        j = js[k]
        if js[k - 1] >= 186 and H[k - 1] > H[k - 2] and H[k - 1] > H[k]:
            sh.append(H[k - 1])
        if js[k - 1] >= 186 and L[k - 1] < L[k - 2] and L[k - 1] < L[k]:
            sl_.append(L[k - 1])
        if not 192 <= j <= 251:
            continue
        if len(sh) >= 2 and abs(sh[-1] - sh[-2]) <= 0.02 * A and H[k] > max(sh[-2:]) and C[k] < min(sh[-2:]):
            out.append(T(j, -1, 0.2, jx=j + 13))
            sh = []
        elif len(sl_) >= 2 and abs(sl_[-1] - sl_[-2]) <= 0.02 * A and L[k] < min(sl_[-2:]) and C[k] > max(sl_[-2:]):
            out.append(T(j, 1, 0.2, jx=j + 13))
            sl_ = []
    return out


@mech("A12", FA, "first-hour break and retest (practice)", "after a close beyond the first hour's range, a later bar retests the level and closes beyond it -> follow, stop 0.1 ADR past the level")
def a12(i):
    x = X()
    if not fin(i, 197):
        return None
    h, l_ = x.rhi[i, 197], x.rlo[i, 197]
    A = x.A[i]
    s = 0
    for j in range(198, 252):
        if not fin(i, j):
            continue
        if s == 0:
            s = 1 if x.C[i, j] > h else (-1 if x.C[i, j] < l_ else 0)
            continue
        lev = h if s == 1 else l_
        if (s == 1 and x.L[i, j] <= lev and x.C[i, j] > lev) or (s == -1 and x.H[i, j] >= lev and x.C[i, j] < lev):
            return T(j, s, stop_px=lev - s * 0.1 * A)
    return None


@mech("A13", FA, "round-number fade (Osler 2003)", "after 10:00 the first touch of a 100-point level -> fade from the side it came, stop 0.1 ADR, 60 minutes")
def a13(i):
    x = X()
    for j in range(192, 252):
        if not (fin(i, j) and fin(i, j - 1)):
            continue
        lv = math.floor(x.H[i, j] / 100.0) * 100.0
        if x.L[i, j] <= lv <= x.H[i, j] and not (lo(i, 186, j - 1) <= lv <= hi(i, 186, j - 1)):
            return T(j, -1 if x.C[i, j - 1] < lv else 1, 0.1, jx=j + 13)
    return None


@mech("A14", FA, "round-number break (Osler 2003)", "a close through a 100-point level -> follow 60 minutes")
def a14(i):
    x = X()
    out = []
    for j in range(188, 252):
        if not (fin(i, j) and fin(i, j - 1)):
            continue
        a, b = x.C[i, j - 1], x.C[i, j]
        if math.floor(a / 100) != math.floor(b / 100):
            out.append(T(j, sgn(b - a), 0.2, jx=j + 13))
    return out


@mech("A15", FA, "afternoon midpoint reclaim (own)", "after 12:00 the first close crossing the day's midpoint -> follow")
def a15(i):
    x = X()
    for j in range(216, 252):
        if not (fin(i, j) and fin(i, j - 1)):
            continue
        mid = (x.rhi[i, j - 1] + x.rlo[i, j - 1]) / 2
        if x.C[i, j - 1] < mid < x.C[i, j]:
            return T(j, 1)
        if x.C[i, j - 1] > mid > x.C[i, j]:
            return T(j, -1)
    return None


@mech("A16", FA, "30-minute Heikin-Ashi colour change (practice)", "a completed 30-minute Heikin-Ashi bar changes colour -> follow 60 minutes")
def a16(i):
    b = _bars30(i, 0)
    out = []
    ho = hc = None
    prev = 0
    for e, o, h, l_, c in b:
        nc = (o + h + l_ + c) / 4
        no = (o + c) / 2 if ho is None else (ho + hc) / 2
        col = sgn(nc - no)
        if prev and col and col != prev and 189 <= e <= 251:
            out.append(T(e, col, 0.2, jx=e + 13))
        ho, hc = no, nc
        prev = col or prev
    return out


# ================================================================================================ R: intraday reversion
FR = "R intraday mean reversion"


@mech("R01", FR, "stretch from the open, back to it (practice)", "a close >= 0.5 ADR from the 09:30 open (09:45-14:00) -> fade, target the open")
def r01(i):
    x = X()
    r = scan(i, 188, 239, lambda j: -sgn(x.C[i, j] - x.ro[i]) if abs(x.C[i, j] - x.ro[i]) >= 0.5 * x.A[i] else 0)
    return None if r is None else T(r[0], r[1], tgt=("p", x.ro[i]))


@mech("R02", FR, "stretch from the prior close (practice)", "a close >= 1 ADR from the prior RTH close -> fade to 15:55")
def r02(i):
    a, x = prior(i), X()
    if a is None:
        return None
    r = scan(i, 188, 251, lambda j: -sgn(x.C[i, j] - a[4]) if abs(x.C[i, j] - a[4]) >= x.A[i] else 0)
    return None if r is None else T(*r)


def _runs(i, s):
    js, O, H, L, C, V = compressed(i)
    out = []
    for k in range(5, len(js)):
        j = js[k]
        if not 192 <= j <= 251:
            continue
        d = np.sign(np.diff(C[k - 5:k + 1]))
        if (d > 0).all():
            out.append(T(j, -s, 0.2, jx=j + 13))
        elif (d < 0).all():
            out.append(T(j, s, 0.2, jx=j + 13))
    return out


@mech("R03", FR, "five rising closes fade (practice)", "5 rising 5-minute closes in a row -> short 60 minutes; 5 falling -> long")
def r03(i):
    return _runs(i, 1)


@mech("R04", FR, "five rising closes continuation; mirror of R03", "5 rising closes -> long 60 minutes; 5 falling -> short")
def r04(i):
    return _runs(i, -1)


@mech("R05", FR, "big hourly bar reversal (practice)", "a completed hourly bar (from 09:30) with range > 0.4 ADR -> fade it 60 minutes")
def r05(i):
    out = []
    for s in range(186, 252, 12):
        e = s + 11
        if e > 251:
            break
        o, c = fo(i, s, e)[1], lc(i, s, e)[1]
        if (hi(i, s, e) - lo(i, s, e)) > 0.4 * X().A[i]:
            out.append(T(e, -sgn(c - o), 0.25, jx=e + 13))
    return out


@mech("R06", FR, "morning exhaustion (own)", "before 12:00 the close is > 0.75 ADR above the day's low -> short; > 0.75 ADR below the high -> long")
def r06(i):
    x = X()
    A = x.A[i]
    r = scan(i, 189, 215, lambda j: -1 if x.C[i, j] - x.rlo[i, j] > 0.75 * A else (1 if x.rhi[i, j] - x.C[i, j] > 0.75 * A else 0))
    return None if r is None else T(*r)


@mech("R07", FR, "both prior extremes taken (own)", "by 14:00 the day has traded beyond both the prior high and low -> trade toward the day's midpoint")
def r07(i):
    a, x = prior(i), X()
    if a is None:
        return None
    r = scan(i, 187, 239, lambda j: -sgn(x.C[i, j] - (x.rhi[i, j] + x.rlo[i, j]) / 2)
             if (x.rhi[i, j] > a[2] and x.rlo[i, j] < a[3]) else 0)
    return None if r is None else T(*r)


@mech("R08", FR, "neutral day (Dalton)", "after 13:00 the first hour's range has been extended both ways -> trade toward the day's midpoint")
def r08(i):
    x = X()
    if not fin(i, 197):
        return None
    h, l_ = x.rhi[i, 197], x.rlo[i, 197]
    r = scan(i, 228, 251, lambda j: -sgn(x.C[i, j] - (x.rhi[i, j] + x.rlo[i, j]) / 2)
             if (x.rhi[i, j] > h and x.rlo[i, j] < l_) else 0)
    return None if r is None else T(*r)


@mech("R09", FR, "stretch from the night's midpoint (own)", "a close >= 0.6 ADR from the overnight midpoint -> fade, target the midpoint")
def r09(i):
    x = X()
    h, l_, _, _ = on_range(i)
    mid = (h + l_) / 2
    r = scan(i, 188, 251, lambda j: -sgn(x.C[i, j] - mid) if abs(x.C[i, j] - mid) >= 0.6 * x.A[i] else 0)
    return None if r is None else T(r[0], r[1], tgt=("p", mid))


@mech("R10", FR, "2-sigma time-of-day band fade (own)", "|close / open - 1| beyond 2 s.d. of the same time's values over 20 sessions -> fade, target the open")
def r10(i):
    x = X()
    ix = didx(i, 20)
    if ix is None:
        return None
    sd = np.nanstd(x.C[ix, :] / x.ro[ix, None] - 1, axis=0)
    r = scan(i, 189, 251, lambda j: (-sgn(x.C[i, j] / x.ro[i] - 1) if sd[j] > 0 and abs(x.C[i, j] / x.ro[i] - 1) > 2 * sd[j] else 0))
    return None if r is None else T(r[0], r[1], tgt=("p", x.ro[i]))


# ================================================================================================ I: 5-minute indicators
FI = "I 5-minute indicators not in round 7"


def ema(a, n):
    out = np.empty_like(a)
    k = 2.0 / (n + 1)
    out[0] = a[0]
    for t in range(1, len(a)):
        out[t] = out[t - 1] + k * (a[t] - out[t - 1])
    return out


def sma(a, n):
    out = np.full(len(a), NAN)
    if len(a) >= n:
        c = np.cumsum(np.r_[0.0, a])
        out[n - 1:] = (c[n:] - c[:-n]) / n
    return out


def rmax(a, n):
    out = np.full(len(a), NAN)
    for t in range(n - 1, len(a)):
        out[t] = a[t - n + 1:t + 1].max()
    return out


def rmin(a, n):
    out = np.full(len(a), NAN)
    for t in range(n - 1, len(a)):
        out[t] = a[t - n + 1:t + 1].min()
    return out


def wma(a, n):
    out = np.full(len(a), NAN)
    w = np.arange(1, n + 1, dtype=float)
    for t in range(n - 1, len(a)):
        seg = a[t - n + 1:t + 1]
        if np.isfinite(seg).all():
            out[t] = (seg * w).sum() / w.sum()
    return out


def atr(H, L, C, n):
    tr = np.r_[H[0] - L[0], np.maximum(H[1:], C[:-1]) - np.minimum(L[1:], C[:-1])]
    return ema(tr, 2 * n - 1)


def cross(a, b):
    """+1 where a crosses above b at t, -1 below (t-1 -> t)."""
    out = np.zeros(len(a), int)
    for t in range(1, len(a)):
        if a[t - 1] <= b[t - 1] and a[t] > b[t]:
            out[t] = 1
        elif a[t - 1] >= b[t - 1] and a[t] < b[t]:
            out[t] = -1
    return out


def ind(i, sig, stop=0.25):
    """Trades from a signal array over the session's bars present (+1 long, -1 short), entries 09:45-15:00, 60 minutes."""
    js = compressed(i)[0]
    out = []
    for k in range(len(js)):
        j = js[k]
        if 188 <= j <= 251 and sig[k]:
            out.append(T(j, int(sig[k]), stop, jx=j + 13))
    return out


def _bars(i):
    js, O, H, L, C, V = compressed(i)
    return O, H, L, C, V


@mech("I01", FI, "Parabolic SAR (Wilder 1978)", "SAR(0.02, 0.2) flips -> follow")
def i01(i):
    O, H, L, C, V = _bars(i)
    n = len(C)
    if n < 10:
        return []
    up, af, ep, sar = True, 0.02, H[0], L[0]
    sig = np.zeros(n, int)
    for t in range(1, n):
        sar = sar + af * (ep - sar)
        if up:
            sar = min(sar, L[t - 1], L[t - 2] if t > 1 else L[t - 1])
            if L[t] < sar:
                up, sar, ep, af = False, ep, L[t], 0.02
                sig[t] = -1
            elif H[t] > ep:
                ep, af = H[t], min(af + 0.02, 0.2)
        else:
            sar = max(sar, H[t - 1], H[t - 2] if t > 1 else H[t - 1])
            if H[t] > sar:
                up, sar, ep, af = True, ep, H[t], 0.02
                sig[t] = 1
            elif L[t] < ep:
                ep, af = L[t], min(af + 0.02, 0.2)
    return ind(i, sig)


def _cci(H, L, C, n=20):
    tp = (H + L + C) / 3
    m = sma(tp, n)
    md = np.full(len(tp), NAN)
    for t in range(n - 1, len(tp)):
        md[t] = np.abs(tp[t - n + 1:t + 1] - m[t]).mean()
    return (tp - m) / (0.015 * md)


@mech("I02", FI, "CCI(20) trend (Lambert 1980)", "CCI crosses above +100 -> long; below -100 -> short")
def i02(i):
    O, H, L, C, V = _bars(i)
    if len(C) < 25:
        return []
    c = np.nan_to_num(_cci(H, L, C))
    return ind(i, np.where(cross(c, np.full(len(c), 100.0)) == 1, 1, 0) + np.where(cross(c, np.full(len(c), -100.0)) == -1, -1, 0))


@mech("I03", FI, "CCI(20) extreme reversal (Lambert)", "CCI back inside from beyond +200 -> short; from below -200 -> long")
def i03(i):
    O, H, L, C, V = _bars(i)
    if len(C) < 25:
        return []
    c = np.nan_to_num(_cci(H, L, C))
    return ind(i, np.where(cross(c, np.full(len(c), 200.0)) == -1, -1, 0) + np.where(cross(c, np.full(len(c), -200.0)) == 1, 1, 0))


@mech("I04", FI, "Stochastic(14,3) cross in the extremes (Lane)", "%K crosses above %D below 20 -> long; below %D above 80 -> short")
def i04(i):
    O, H, L, C, V = _bars(i)
    if len(C) < 20:
        return []
    hh, ll = rmax(H, 14), rmin(L, 14)
    k = np.nan_to_num(100 * (C - ll) / np.where(hh > ll, hh - ll, 1.0), nan=50.0)
    d = np.nan_to_num(sma(k, 3), nan=50.0)
    x_ = cross(k, d)
    return ind(i, np.where((x_ == 1) & (k < 20), 1, 0) + np.where((x_ == -1) & (k > 80), -1, 0))


@mech("I05", FI, "Aroon(25) (Chande 1995)", "Aroon-up crosses above Aroon-down while above 70 -> long; mirror")
def i05(i):
    O, H, L, C, V = _bars(i)
    n = 25
    if len(C) < n + 2:
        return []
    up, dn = np.full(len(C), 50.0), np.full(len(C), 50.0)
    for t in range(n, len(C)):
        up[t] = 100 * (n - (n - np.argmax(H[t - n:t + 1]))) / n
        dn[t] = 100 * (n - (n - np.argmin(L[t - n:t + 1]))) / n
    x_ = cross(up, dn)
    return ind(i, np.where((x_ == 1) & (up > 70), 1, 0) + np.where((x_ == -1) & (dn > 70), -1, 0))


@mech("I06", FI, "TRIX(15) (Hutson)", "TRIX crosses zero -> follow")
def i06(i):
    O, H, L, C, V = _bars(i)
    if len(C) < 50:
        return []
    e = ema(ema(ema(C, 15), 15), 15)
    tr = np.r_[0.0, np.diff(e) / e[:-1]]
    tr[:45] = 0.0
    return ind(i, cross(tr, np.zeros(len(tr))))


@mech("I07", FI, "Chande momentum oscillator(14) (Chande & Kroll 1994)", "CMO crosses above +50 -> long; below -50 -> short")
def i07(i):
    O, H, L, C, V = _bars(i)
    if len(C) < 20:
        return []
    d = np.r_[0.0, np.diff(C)]
    su, sd = sma(np.where(d > 0, d, 0), 14) * 14, sma(np.where(d < 0, -d, 0), 14) * 14
    cmo = np.nan_to_num(100 * (su - sd) / np.where(su + sd > 0, su + sd, 1.0))
    return ind(i, np.where(cross(cmo, np.full(len(cmo), 50.0)) == 1, 1, 0) + np.where(cross(cmo, np.full(len(cmo), -50.0)) == -1, -1, 0))


@mech("I08", FI, "Money flow index(14) extremes (Quong & Soudack)", "MFI crosses below 20 -> long; above 80 -> short")
def i08(i):
    O, H, L, C, V = _bars(i)
    if len(C) < 20:
        return []
    tp = (H + L + C) / 3
    mf = tp * V
    d = np.r_[0.0, np.diff(tp)]
    pos, neg = sma(np.where(d > 0, mf, 0), 14), sma(np.where(d < 0, mf, 0), 14)
    mfi = np.nan_to_num(100 - 100 / (1 + pos / np.where(neg > 0, neg, 1e-9)), nan=50.0)
    return ind(i, np.where(cross(mfi, np.full(len(mfi), 20.0)) == -1, 1, 0) + np.where(cross(mfi, np.full(len(mfi), 80.0)) == 1, -1, 0))


def _mfm(H, L, C):
    r = H - L
    return np.where(r > 0, ((C - L) - (H - C)) / np.where(r > 0, r, 1.0), 0.0)


@mech("I09", FI, "Chaikin money flow(20)", "CMF crosses above +0.1 -> long; below -0.1 -> short")
def i09(i):
    O, H, L, C, V = _bars(i)
    if len(C) < 25:
        return []
    cmf = np.nan_to_num(sma(_mfm(H, L, C) * V, 20) / np.where(sma(V, 20) > 0, sma(V, 20), 1.0))
    return ind(i, np.where(cross(cmf, np.full(len(cmf), 0.1)) == 1, 1, 0) + np.where(cross(cmf, np.full(len(cmf), -0.1)) == -1, -1, 0))


@mech("I10", FI, "OBV leads price (Granville 1963)", "OBV at a new 20-bar high while price is not -> long; new low -> short")
def i10(i):
    O, H, L, C, V = _bars(i)
    if len(C) < 25:
        return []
    obv = np.cumsum(np.r_[0.0, np.sign(np.diff(C)) * V[1:]])
    sig = np.zeros(len(C), int)
    for t in range(20, len(C)):
        if obv[t] > obv[t - 20:t].max() and C[t] < C[t - 20:t].max():
            sig[t] = 1
        elif obv[t] < obv[t - 20:t].min() and C[t] > C[t - 20:t].min():
            sig[t] = -1
    return ind(i, sig)


@mech("I11", FI, "Force index(13) (Elder 1993)", "EMA(13) of price change x volume crosses zero -> follow")
def i11(i):
    O, H, L, C, V = _bars(i)
    if len(C) < 20:
        return []
    f = ema(np.r_[0.0, np.diff(C) * V[1:]], 13)
    f[:13] = 0.0
    return ind(i, cross(f, np.zeros(len(f))))


@mech("I12", FI, "Hull moving average(20) turn (Hull 2005)", "HMA turns up -> long; turns down -> short")
def i12(i):
    O, H, L, C, V = _bars(i)
    if len(C) < 30:
        return []
    h = wma(2 * wma(C, 10) - wma(C, 20), 4)
    d = np.nan_to_num(np.r_[0.0, np.diff(h)])
    s = np.sign(d)
    sig = np.zeros(len(C), int)
    for t in range(2, len(C)):
        if s[t] != 0 and s[t - 1] != 0 and s[t] != s[t - 1]:
            sig[t] = int(s[t])
    return ind(i, sig)


@mech("I13", FI, "Ichimoku cloud break (Hosoda)", "close crosses above the cloud (9/26/52, plotted 26 ahead) -> long; below -> short")
def i13(i):
    O, H, L, C, V = _bars(i)
    n = len(C)
    if n < 80:
        return []
    ten = (rmax(H, 9) + rmin(L, 9)) / 2
    kij = (rmax(H, 26) + rmin(L, 26)) / 2
    sa = (ten + kij) / 2
    sb = (rmax(H, 52) + rmin(L, 52)) / 2
    top, bot = np.full(n, NAN), np.full(n, NAN)
    top[26:], bot[26:] = np.fmax(sa, sb)[:-26], np.fmin(sa, sb)[:-26]
    sig = np.zeros(n, int)
    for t in range(1, n):
        if np.isfinite(top[t]) and np.isfinite(top[t - 1]):
            if C[t - 1] <= top[t - 1] and C[t] > top[t]:
                sig[t] = 1
            elif C[t - 1] >= bot[t - 1] and C[t] < bot[t]:
                sig[t] = -1
    return ind(i, sig)


@mech("I14", FI, "Vortex indicator(14) (Botes & Siepman 2010)", "VI+ crosses above VI- -> long; below -> short")
def i14(i):
    O, H, L, C, V = _bars(i)
    if len(C) < 20:
        return []
    vp = np.r_[0.0, np.abs(H[1:] - L[:-1])]
    vm = np.r_[0.0, np.abs(L[1:] - H[:-1])]
    tr = np.r_[H[0] - L[0], np.maximum(H[1:], C[:-1]) - np.minimum(L[1:], C[:-1])]
    a, b, c = sma(vp, 14), sma(vm, 14), sma(tr, 14)
    vip, vim = np.nan_to_num(a / c), np.nan_to_num(b / c)
    return ind(i, cross(vip, vim))


@mech("I15", FI, "Elder ray (Elder 1989)", "EMA(13) rising and bear power negative but rising -> long; EMA falling and bull power positive but falling -> short")
def i15(i):
    O, H, L, C, V = _bars(i)
    if len(C) < 20:
        return []
    e = ema(C, 13)
    bull, bear = H - e, L - e
    sig = np.zeros(len(C), int)
    for t in range(14, len(C)):
        if e[t] > e[t - 1] and bear[t] < 0 and bear[t] > bear[t - 1] and not (bear[t - 1] > bear[t - 2] and e[t - 1] > e[t - 2] and bear[t - 1] < 0):
            sig[t] = 1
        elif e[t] < e[t - 1] and bull[t] > 0 and bull[t] < bull[t - 1] and not (bull[t - 1] < bull[t - 2] and e[t - 1] < e[t - 2] and bull[t - 1] > 0):
            sig[t] = -1
    return ind(i, sig)


@mech("I16", FI, "KST (Pring)", "KST crosses its 9-bar signal line -> follow")
def i16(i):
    O, H, L, C, V = _bars(i)
    n = len(C)
    if n < 60:
        return []

    def roc(k):
        r = np.zeros(n)
        r[k:] = C[k:] / C[:-k] - 1
        return r
    kst = np.nan_to_num(sma(roc(10), 10) + 2 * sma(roc(15), 10) + 3 * sma(roc(20), 10) + 4 * sma(roc(30), 15))
    sg = np.nan_to_num(sma(kst, 9))
    s = cross(kst, sg)
    s[:50] = 0
    return ind(i, s)


@mech("I17", FI, "linear-regression trend (practice)", "12-bar regression slope with R^2 > 0.7 starts -> follow its sign")
def i17(i):
    O, H, L, C, V = _bars(i)
    n = len(C)
    if n < 15:
        return []
    t_ = np.arange(12)
    on = np.zeros(n, int)
    for t in range(11, n):
        y = C[t - 11:t + 1]
        b, a = np.polyfit(t_, y, 1)
        r2 = 1 - ((y - (a + b * t_)) ** 2).sum() / max(((y - y.mean()) ** 2).sum(), 1e-12)
        on[t] = sgn(b) if r2 > 0.7 else 0
    sig = np.where((on != 0) & (np.r_[0, on[:-1]] != on), on, 0)
    return ind(i, sig)


@mech("I18", FI, "Kaufman efficiency ratio (Kaufman 1995)", "12-bar efficiency ratio rises above 0.6 -> follow the 12-bar direction")
def i18(i):
    O, H, L, C, V = _bars(i)
    n = len(C)
    if n < 15:
        return []
    er = np.zeros(n)
    for t in range(12, n):
        p = np.abs(np.diff(C[t - 12:t + 1])).sum()
        er[t] = abs(C[t] - C[t - 12]) / p if p > 0 else 0
    sig = np.zeros(n, int)
    for t in range(13, n):
        if er[t] > 0.6 >= er[t - 1]:
            sig[t] = sgn(C[t] - C[t - 12])
    return ind(i, sig)


@mech("I19", FI, "accumulation/distribution divergence (Chaikin)", "price at a new 24-bar high while the A/D line is not -> short; mirror")
def i19(i):
    O, H, L, C, V = _bars(i)
    if len(C) < 30:
        return []
    ad = np.cumsum(_mfm(H, L, C) * V)
    sig = np.zeros(len(C), int)
    for t in range(24, len(C)):
        if C[t] > C[t - 24:t].max() and ad[t] < ad[t - 24:t].max():
            sig[t] = -1
        elif C[t] < C[t - 24:t].min() and ad[t] > ad[t - 24:t].min():
            sig[t] = 1
    return ind(i, sig)


@mech("I20", FI, "Ultimate oscillator (Williams 1985)", "UO(7,14,28) crosses below 30 -> long; above 70 -> short")
def i20(i):
    O, H, L, C, V = _bars(i)
    if len(C) < 35:
        return []
    pc = np.r_[C[0], C[:-1]]
    bp = C - np.minimum(L, pc)
    tr = np.maximum(H, pc) - np.minimum(L, pc)
    def av(k):
        return sma(bp, k) / np.where(sma(tr, k) > 0, sma(tr, k), 1.0)
    uo = np.nan_to_num(100 * (4 * av(7) + 2 * av(14) + av(28)) / 7, nan=50.0)
    return ind(i, np.where(cross(uo, np.full(len(uo), 30.0)) == -1, 1, 0) + np.where(cross(uo, np.full(len(uo), 70.0)) == 1, -1, 0))


@mech("I21", FI, "Chaikin oscillator (3,10)", "EMA(3) - EMA(10) of the A/D line crosses zero -> follow")
def i21(i):
    O, H, L, C, V = _bars(i)
    if len(C) < 20:
        return []
    ad = np.cumsum(_mfm(H, L, C) * V)
    co = ema(ad, 3) - ema(ad, 10)
    co[:10] = 0.0
    return ind(i, cross(co, np.zeros(len(co))))


@mech("I22", FI, "Awesome oscillator (Williams)", "SMA(5) - SMA(34) of the bars' midpoints crosses zero -> follow")
def i22(i):
    O, H, L, C, V = _bars(i)
    if len(C) < 40:
        return []
    mp = (H + L) / 2
    ao = np.nan_to_num(sma(mp, 5) - sma(mp, 34))
    return ind(i, cross(ao, np.zeros(len(ao))))


@mech("I23", FI, "Fisher transform(10) (Ehlers 2002)", "Fisher crosses back below +1.5 -> short; above -1.5 -> long")
def i23(i):
    O, H, L, C, V = _bars(i)
    n = len(C)
    if n < 15:
        return []
    mp = (H + L) / 2
    hh, ll = rmax(mp, 10), rmin(mp, 10)
    v, f = 0.0, np.zeros(n)
    for t in range(9, n):
        r = hh[t] - ll[t]
        v = 0.33 * 2 * ((mp[t] - ll[t]) / r - 0.5) + 0.67 * v if r > 0 else 0.67 * v
        v = min(max(v, -0.999), 0.999)
        f[t] = 0.5 * math.log((1 + v) / (1 - v)) + 0.5 * f[t - 1]
    return ind(i, np.where(cross(f, np.full(n, 1.5)) == -1, -1, 0) + np.where(cross(f, np.full(n, -1.5)) == 1, 1, 0))


@mech("I24", FI, "Chandelier exit flip (LeBeau)", "the close crosses the 22-bar, 3-ATR chandelier line -> follow the new side")
def i24(i):
    O, H, L, C, V = _bars(i)
    n = len(C)
    if n < 30:
        return []
    a = atr(H, L, C, 22)
    ls, ss = rmax(H, 22) - 3 * a, rmin(L, 22) + 3 * a
    side = 0
    sig = np.zeros(n, int)
    for t in range(22, n):
        ns = 1 if C[t] > ss[t - 1] else (-1 if C[t] < ls[t - 1] else side)
        if side and ns != side:
            sig[t] = ns
        side = ns
    return ind(i, sig)


@mech("I25", FI, "Mass index reversal bulge (Dorsey 1992)", "mass index rises above 27 then falls below 26.5 -> trade against the 9-bar EMA's direction")
def i25(i):
    O, H, L, C, V = _bars(i)
    n = len(C)
    if n < 60:
        return []
    r = H - L
    e1 = ema(r, 9)
    e2 = ema(e1, 9)
    ratio = e1 / np.where(e2 > 0, e2, 1.0)
    mi = np.zeros(n)
    for t in range(25, n):
        mi[t] = ratio[t - 24:t + 1].sum()
    e9 = ema(C, 9)
    armed = False
    sig = np.zeros(n, int)
    for t in range(26, n):
        if mi[t] > 27:
            armed = True
        elif armed and mi[t] < 26.5:
            sig[t] = -sgn(e9[t] - e9[t - 1])
            armed = False
    return ind(i, sig)


# ================================================================================================ C: calendar and events
FC = "C calendar and scheduled events not in round 7"


def _first_friday(d):
    return d.weekday() == 4 and d.day <= 7


def _sessions_dates():
    return G["meta"]["date"]


@mech("C01", FC, "jobs-report bar continuation (practice)", "first Friday of the month: the 08:30 bar's direction -> follow 08:35-11:00")
def c01(i):
    x = X()
    if _first_friday(x.date[i]) and fin(i, 174):
        return T(174, sgn(x.C[i, 174] - x.O[i, 174]), jx=204)


@mech("C02", FC, "jobs-report move faded in RTH (practice)", "first Friday: 08:30-09:25 move > 0.1 ADR -> fade at 09:30")
def c02(i):
    if _first_friday(X().date[i]):
        m = mv(i, 174, 185)
        if abs(m) > 0.1 * X().A[i]:
            return DAY(-sgn(m))


@mech("C03", FC, "post-FOMC day reversal (practice)", "the session after an FOMC day: fade the FOMC day's 14:00-16:00 move (> 0.1 ADR)")
def c03(i):
    x = X()
    p = x.prev[i]
    if p >= 0 and G["meta"]["fomc"][p]:
        m = mv(p, 240, 263)
        if abs(m) > 0.1 * x.A[i]:
            return DAY(-sgn(m))


@mech("C04", FC, "FOMC first-15-minute continuation (practice)", "FOMC day: the 14:00-14:15 move -> follow 14:15-15:55")
def c04(i):
    if G["meta"]["fomc"][i]:
        m = mv(i, 240, 242)
        return T(242, sgn(m)) if m == m else None


@mech("C05", FC, "FOMC knee-jerk reversal (practice)", "FOMC day: the 14:00-14:30 move -> fade 14:30-15:55")
def c05(i):
    if G["meta"]["fomc"][i]:
        m = mv(i, 240, 245)
        return T(245, -sgn(m)) if m == m else None


def _cal_rank(i, key, last=True):
    """Position of session i in its calendar period by the full session calendar: 1 = last (last=True) or first."""
    dts = _sessions_dates()
    k = key(dts[i])
    n = 1
    step = 1 if last else -1
    q = i + step
    while 0 <= q < len(dts) and key(dts[q]) == k:
        n += 1
        q += step
    return n


def _qtr(d):
    return d.year * 10 + (d.month - 1) // 3


@mech("C06", FC, "quarter-end rebalancing (Harvey et al. 2021, pension rebalancing)", "last 2 sessions of a quarter: trade against the quarter-to-date move")
def c06(i):
    x = X()
    if _cal_rank(i, _qtr) > 2:
        return None
    k = x.kpos[i]
    q0 = next((q for q in x.R[max(0, k - 80):k][::-1] if _qtr(x.date[q]) < _qtr(x.date[i])), None)
    a = prior(i)
    if q0 is None or a is None:
        return None
    return DAY(-sgn(a[4] - (x.rc[q0] + off(i, q0))))


@mech("C07", FC, "month-end rebalancing flow (own)", "last session of a month: trade 15:00-15:55 against the month-to-date move")
def c07(i):
    x = X()
    if _cal_rank(i, mo) != 1 or not fin(i, 251):
        return None
    k = x.kpos[i]
    q0 = next((q for q in x.R[max(0, k - 30):k][::-1] if mo(x.date[q]) < mo(x.date[i])), None)
    if q0 is None:
        return None
    return T(251, -sgn(x.C[i, 251] - (x.rc[q0] + off(i, q0))))


def _opex(d):
    f = d.replace(day=15)
    while f.weekday() != 4:
        f = f.replace(day=f.day + 1)
    return f


@mech("C08", FC, "options-expiry week strength (Stivers & Sun 2013)", "Monday-Thursday of the monthly expiry week -> long RTH")
def c08(i):
    d = X().date[i]
    f = _opex(d)
    if d.weekday() <= 3 and 0 < (f - d).days <= 4:
        return DAY(1)


@mech("C09", FC, "week after expiry weakness (practice)", "the 5 weekdays after the monthly expiry Friday -> short RTH")
def c09(i):
    d = X().date[i]
    f = _opex(d)
    if 3 <= (d - f).days <= 7:
        return DAY(-1)


@mech("C10", FC, "VIX settlement Wednesday (practice)", "the Wednesday 30 days before next month's expiry Friday -> long RTH")
def c10(i):
    import datetime as dt
    d = X().date[i]
    nm = (d.replace(day=1) + dt.timedelta(days=32)).replace(day=1)
    if d == _opex(nm) - dt.timedelta(days=30):
        return DAY(1)


@mech("C11", FC, "after a market holiday (Ariel 1990, the other side)", "the first session after a weekday market holiday -> long RTH")
def c11(i):
    x = X()
    p = x.prev[i]
    if p < 0:
        return None
    gapdays = (x.date[i] - x.date[p]).days
    wd = x.date[i].weekday()
    if (wd == 0 and gapdays > 3) or (wd > 0 and gapdays > 1):
        return DAY(1)


@mech("C12", FC, "Halloween / sell in May (Bouman & Jacobsen 2002)", "November-April -> long RTH every session")
def c12(i):
    if X().date[i].month in (11, 12, 1, 2, 3, 4):
        return DAY(1)


@mech("C13", FC, "Santa Claus rally (Hirsch)", "the last 5 sessions of December and the first 2 of January -> long RTH")
def c13(i):
    d = X().date[i]
    if (d.month == 12 and _cal_rank(i, mo) <= 5) or (d.month == 1 and _cal_rank(i, mo, last=False) <= 2):
        return DAY(1)


@mech("C14", FC, "January's first five days (Hirsch)", "the first 5 sessions of January -> long RTH")
def c14(i):
    d = X().date[i]
    if d.month == 1 and _cal_rank(i, mo, last=False) <= 5:
        return DAY(1)


@mech("C15", FC, "September weakness (practice)", "September -> short RTH every session")
def c15(i):
    if X().date[i].month == 9:
        return DAY(-1)


@mech("C16", FC, "Monday after quarterly expiry (practice)", "the Monday after a March / June / September / December expiry Friday -> long RTH")
def c16(i):
    d = X().date[i]
    if d.weekday() == 0 and d.month in (3, 6, 9, 12) and (d - _opex(d)).days == 3:
        return DAY(1)


@mech("C17", FC, "Friday afternoon reversal (practice)", "Fridays: 09:30-14:00 move > 0.2 ADR -> fade 14:00-15:55")
def c17(i):
    if X().date[i].weekday() == 4:
        m = mv(i, 186, 239)
        if abs(m) > 0.2 * X().A[i]:
            return T(239, -sgn(m))


@mech("C18", FC, "Monday gap fade (practice)", "Mondays: gap > 0.1 ADR -> fade at 09:35, target the prior close")
def c18(i):
    x = X()
    if x.date[i].weekday() != 0:
        return None
    a = prior(i)
    if a is None:
        return None
    g = x.ro[i] - a[4]
    if abs(g) > 0.1 * x.A[i]:
        return T(186, -sgn(g), tgt=("p", a[4]))


@mech("C19", FC, "pre-FOMC drift (Lucca & Moench 2015)", "the session before an FOMC statement day -> long RTH")
def c19(i):
    f = G["meta"]["fomc"]
    if i + 1 < len(f) and f[i + 1]:
        return DAY(1)


@mech("C20", FC, "FOMC cycle even weeks (Cieslak, Morse & Vissing-Jorgensen 2019)", "sessions 0-4, 10-14, 20-24, 30-34 after the last FOMC day -> long RTH")
def c20(i):
    f = G["meta"]["fomc"]
    k = next((q for q in range(i, max(-1, i - 60), -1) if f[q]), None)
    if k is None:
        return None
    n = i - k
    if n < 40 and (n // 5) % 2 == 0:
        return DAY(1)


@mech("C21", FC, "Monday after a down week (practice)", "Monday after a week whose last close is below the previous week's -> long RTH")
def c21(i):
    x = X()
    if x.date[i].weekday() != 0:
        return None
    a = _period_hl(i, wk)
    p = x.prev[i]
    if a is None or p < 0:
        return None
    return DAY(1 if x.rc[p] + off(i, p) < a[2] else 0)


# ================================================================================================ N: overnight holds
FN = "N overnight holds (18:00 -> 09:30)"


@mech("N01", FN, "last-hour momentum carried overnight (own)", "prior 15:00-16:00 move > 0.05 ADR -> hold its direction overnight")
def n01(i):
    p = X().prev[i]
    if p < 0:
        return None
    m = mv(p, 252, 263)
    if abs(m) > 0.05 * X().A[i]:
        return ON(sgn(m))


@mech("N02", FN, "trend day carried overnight (own)", "prior range > 0.8 ADR and close in its top 10% -> long overnight; bottom 10% -> short")
def n02(i):
    c = _clv(i)
    if c is None or not c[1] > 0.8 * X().A[i]:
        return None
    return ON(1 if c[0] > 0.9 else (-1 if c[0] < 0.1 else 0))


@mech("N03", FN, "close at the low, overnight bounce (near the book's overnight trade)", "prior close in the bottom 10% of its range -> long overnight")
def n03(i):
    c = _clv(i)
    if c is not None and c[0] < 0.1:
        return ON(1)


@mech("N04", FN, "heavy-volume day carried overnight (own)", "prior RTH volume > 1.3 x its 20-session mean -> hold the day's direction overnight")
def n04(i):
    r, a = _relvol(i), prior(i)
    if r is not None and r > 1.3:
        return ON(sgn(a[4] - a[1]))


@mech("N05", FN, "overnight drift above the 20-day mean (Boyarchenko et al. 2023, filtered)", "prior close above its 20-session mean -> long overnight")
def n05(i):
    c = daily(i, 20)
    if c is not None and c[-1] > c.mean():
        return ON(1)


@mech("N06", FN, "Asia fades a big RTH day (own)", "prior RTH move > 0.5 ADR -> fade it 18:00-02:00")
def n06(i):
    a = prior(i)
    if a is not None and abs(a[4] - a[1]) > 0.5 * X().A[i]:
        return ON(-sgn(a[4] - a[1]), jx=96)


@mech("N07", FN, "London follows Asia (own)", "18:00-02:00 move > 0.1 ADR -> follow 02:00-09:30")
def n07(i):
    m = mv(i, 0, 95)
    if abs(m) > 0.1 * X().A[i]:
        return ON(sgn(m), jd=95)


@mech("N08", FN, "London fades Asia; mirror of N07", "18:00-02:00 move > 0.1 ADR -> fade 02:00-09:30")
def n08(i):
    m = mv(i, 0, 95)
    if abs(m) > 0.1 * X().A[i]:
        return ON(-sgn(m), jd=95)


@mech("N09", FN, "the night after FOMC (practice)", "after an FOMC day -> long overnight")
def n09(i):
    p = X().prev[i]
    if p >= 0 and G["meta"]["fomc"][p]:
        return ON(1)


@mech("N10", FN, "NQ catches up to ES overnight (own)", "prior RTH: ES beat NQ by > 0.3% -> long NQ overnight; trailed by > 0.3% -> short")
def n10(i):
    x = X()
    p = x.prev[i]
    if p < 0 or math.isnan(x.erc[p]):
        return None
    d = (x.erc[p] / x.ero[p] - 1) - (x.rc[p] / x.ro[p] - 1)
    return ON(1 if d > 0.003 else (-1 if d < -0.003 else 0))


# ================================================================================================ Q: statistical (own)
FQ = "Q statistical and learned (own ideas, walk-forward)"


def _feat(q):
    """Features known at 10:30 and the rest of the day's sign, for session q (cached)."""
    x = X()
    key = ("feat", q)
    if key in x.cache:
        return x.cache[key]
    res = None
    a = prior(q)
    if a is not None and fin(q, 197) and x.A[q] == x.A[q]:
        A = x.A[q]
        ix = didx(q, 20)
        rv = _fhv(q) / np.mean([_fhv(z) for z in ix]) if ix is not None else NAN
        f = np.array([(x.ro[q] - a[4]) / A, (x.C[q, 197] - x.ro[q]) / A, (x.rhi[q, 197] - x.rlo[q, 197]) / A, rv,
                      (on_range(q)[3] - a[4]) / A])
        e = fo(q, 263, 275)
        y = sgn(e[1] - x.C[q, 197]) if e[0] is not None else 0
        if np.isfinite(f).all():
            res = (f, y)
    x.cache[key] = res
    return res


def _train(i, n=250, fn=_feat):
    x = X()
    ix = didx(i, n)
    if ix is None:
        return None
    rows = [fn(q) for q in ix]
    rows = [r for r in rows if r is not None and r[1] != 0]
    if len(rows) < 150:
        return None
    return np.array([r[0] for r in rows]), np.array([r[1] for r in rows])


@mech("Q01", FQ, "adaptive morning-to-afternoon autocorrelation (own)", "corr of 09:30-12:00 vs 12:00-15:55 moves over 20 sessions beyond +-0.2 -> trade 12:00 by sign(corr) x today's morning")
def q01(i):
    x = X()
    ix = didx(i, 20)
    if ix is None or not fin(i, 215):
        return None
    a = np.array([mv(q, 186, 215) for q in ix])
    b = np.array([fo(q, 263, 275)[1] - x.C[q, 215] for q in ix])
    m = np.isfinite(a) & np.isfinite(b)
    if m.sum() < 15 or np.std(a[m]) == 0 or np.std(b[m]) == 0:
        return None
    c = np.corrcoef(a[m], b[m])[0, 1]
    if abs(c) > 0.2:
        return T(215, sgn(c) * sgn(x.C[i, 215] - x.ro[i]))


def _vr(q):
    x = X()
    c = x.C[q, 186:264]
    c = c[np.isfinite(c)]
    if len(c) < 60:
        return None
    r5 = np.diff(np.log(c))
    r30 = np.diff(np.log(c[::6]))
    return r5, r30


@mech("Q02", FQ, "variance-ratio regime (Lo & MacKinlay 1988)", "20-session VR(30m/5m) > 1.1 -> follow the 10:30 move; < 0.9 -> fade it")
def q02(i):
    x = X()
    ix = didx(i, 20)
    if ix is None or not fin(i, 197):
        return None
    r5, r30 = [], []
    for q in ix:
        v = _vr(q)
        if v:
            r5 += list(v[0])
            r30 += list(v[1])
    if len(r5) < 500:
        return None
    vr = np.var(r30) / (6 * np.var(r5))
    s = sgn(x.C[i, 197] - x.ro[i])
    return T(197, s if vr > 1.1 else (-s if vr < 0.9 else 0))


@mech("Q03", FQ, "k-nearest-neighbour day classifier (own, walk-forward)", "5 features at 10:30; the 25 nearest of the last 250 sessions vote the rest of the day's sign -> follow")
def q03(i):
    f = _feat(i)
    tr = _train(i)
    if f is None or tr is None:
        return None
    Xt, y = tr
    mu, sd = Xt.mean(0), Xt.std(0) + 1e-9
    d = (((Xt - mu) / sd - (f[0] - mu) / sd) ** 2).sum(1)
    v = y[np.argsort(d)[:25]].mean()
    return T(197, sgn(v))


@mech("Q04", FQ, "logistic regression day model (own, walk-forward)", "logistic fit on the last 250 sessions' 10:30 features; P(up) > 0.55 -> long, < 0.45 -> short")
def q04(i):
    f = _feat(i)
    tr = _train(i)
    if f is None or tr is None:
        return None
    Xt, y = tr
    mu, sd = Xt.mean(0), Xt.std(0) + 1e-9
    Z = np.c_[np.ones(len(Xt)), (Xt - mu) / sd]
    t = (y > 0).astype(float)
    w = np.zeros(Z.shape[1])
    for _ in range(25):
        p = 1 / (1 + np.exp(-Z @ w))
        g = Z.T @ (p - t) + 1.0 * np.r_[0, w[1:]]
        Hm = (Z * (p * (1 - p))[:, None]).T @ Z + 1.0 * np.diag(np.r_[0, np.ones(len(w) - 1)])
        w -= np.linalg.solve(Hm, g)
    pz = 1 / (1 + np.exp(-(np.r_[1.0, (f[0] - mu) / sd] @ w)))
    return T(197, 1 if pz > 0.55 else (-1 if pz < 0.45 else 0))


def _onfeat(q):
    x = X()
    key = ("onf", q)
    if key in x.cache:
        return x.cache[key]
    res = None
    a = prior(q)
    if a is not None and x.A[q] == x.A[q]:   # (look-ahead fix: no test of whether session q has RTH bars)
        A = x.A[q]
        h, l_, o, c = on_range(q)
        f = np.array([(c - a[4]) / A, (h - l_) / A, mv(q, 0, 95) / A, mv(q, 96, 185) / A, (c - (h + l_) / 2) / A])
        if np.isfinite(f).all():
            res = (f, sgn(x.rc[q] - x.ro[q]))
    x.cache[key] = res
    return res


@mech("Q05", FQ, "Gaussian naive Bayes on the night (own, walk-forward)", "5 overnight features; P(RTH up) from the last 250 sessions > 0.55 -> long at 09:30, < 0.45 -> short")
def q05(i):
    f = _onfeat(i)
    tr = _train(i, fn=_onfeat)
    if f is None or tr is None:
        return None
    Xt, y = tr
    lp = []
    for c in (1, -1):
        Z = Xt[y == c]
        mu, sd = Z.mean(0), Z.std(0) + 1e-9
        lp.append(math.log(len(Z) / len(Xt)) - (np.log(sd) + 0.5 * ((f[0] - mu) / sd) ** 2).sum())
    pu = 1 / (1 + math.exp(lp[1] - lp[0]))
    return DAY(1 if pu > 0.55 else (-1 if pu < 0.45 else 0))


def _path(q):
    x = X()
    key = ("path", q)
    if key not in x.cache:
        c = x.C[q, 186:198]
        x.cache[key] = None if not np.isfinite(c).all() or not x.A[q] == x.A[q] else (c - x.ro[q]) / x.A[q]
    return x.cache[key]


@mech("Q06", FQ, "analogue first hours (own, walk-forward)", "the 20 past first hours (of 250) most correlated with today's -> trade the sign of their mean rest-of-day")
def q06(i):
    x = X()
    pth = _path(i)
    ix = didx(i, 250)
    if pth is None or ix is None or np.std(pth) == 0:
        return None
    cs, ys = [], []
    for q in ix:
        p = _path(q)
        e = fo(q, 263, 275)
        if p is None or e[0] is None or np.std(p) == 0:
            continue
        cs.append(np.corrcoef(p, pth)[0, 1])
        ys.append((e[1] - x.C[q, 197]) / x.A[q])
    if len(cs) < 150:
        return None
    top = np.argsort(cs)[-20:]
    return T(197, sgn(np.mean(np.array(ys)[top])))


def _pe(q):
    x = X()
    c = x.C[q, 186:198]
    if not np.isfinite(c).all():
        return NAN
    r = np.diff(c)
    pats = {}
    for t in range(len(r) - 2):
        k = tuple(np.argsort(r[t:t + 3]))
        pats[k] = pats.get(k, 0) + 1
    p = np.array(list(pats.values())) / sum(pats.values())
    return -(p * np.log(p)).sum() / math.log(6)


@mech("Q07", FQ, "low permutation entropy first hour (Bandt & Pompe 2002)", "first-hour permutation entropy below its 60-session 20th percentile -> follow the 10:30 move")
def q07(i):
    x = X()
    ix = didx(i, 60)
    if ix is None or not fin(i, 197):
        return None
    pe = _pe(i)
    h = np.array([_pe(q) for q in ix])
    h = h[np.isfinite(h)]
    if pe == pe and len(h) >= 40 and pe < np.percentile(h, 20):
        return T(197, sgn(x.C[i, 197] - x.ro[i]))


def _hh(q):
    """Half-hour move signs of session q's RTH (13 half hours)."""
    return [sgn(mv(q, 186 + 6 * k, 191 + 6 * k)) for k in range(13)]


@mech("Q08", FQ, "half-hour Markov persistence (own)", "per half-hour, P(next half hour same sign) over 60 sessions > 0.6 -> follow, < 0.4 -> fade; the first such boundary, 30 minutes")
def q08(i):
    ix = didx(i, 60)
    if ix is None:
        return None
    hs = [_hh(q) for q in ix]
    for k in range(0, 10):
        e = 191 + 6 * k
        if not fin(i, e):
            continue
        pairs = [(h[k], h[k + 1]) for h in hs if h[k] and h[k + 1]]
        if len(pairs) < 40:
            continue
        ps = np.mean([a == b for a, b in pairs])
        s = sgn(mv(i, 186 + 6 * k, e))
        if s and (ps > 0.6 or ps < 0.4):
            return T(e, s if ps > 0.6 else -s, 0.2, jx=e + 7)
    return None


@mech("Q09", FQ, "Kalman local-linear trend at 10:30 (own)", "local linear trend filter on 09:30-10:30 closes; slope > 2 s.e. -> follow")
def q09(i):
    x = X()
    c = x.C[i, 186:198]
    if not np.isfinite(c).all():
        return None
    y = (c - x.ro[i]) / x.A[i]
    F = np.array([[1.0, 1.0], [0.0, 1.0]])
    Q = np.diag([0.01 ** 2, 0.002 ** 2])
    R = 0.03 ** 2
    s = np.array([y[0], 0.0])
    P = np.diag([R, 0.01 ** 2])
    for v in y[1:]:
        s = F @ s
        P = F @ P @ F.T + Q
        K = P[:, 0] / (P[0, 0] + R)
        s = s + K * (v - s[0])
        P = P - np.outer(K, P[0, :])
    if abs(s[1]) > 2 * math.sqrt(P[1, 1]):
        return T(197, sgn(s[1]))


def _hurst(r):
    out = []
    for w in (8, 16, 32, 64, 128):
        rs = []
        for k in range(0, len(r) - w + 1, w):
            s = r[k:k + w]
            z = np.cumsum(s - s.mean())
            sd = s.std()
            if sd > 0:
                rs.append((z.max() - z.min()) / sd)
        if rs:
            out.append((math.log(w), math.log(np.mean(rs))))
    if len(out) < 4:
        return NAN
    a = np.array(out)
    return np.polyfit(a[:, 0], a[:, 1], 1)[0]


@mech("Q10", FQ, "Hurst exponent regime (Hurst; Mandelbrot)", "R/S Hurst of the last 20 sessions' 5-minute returns > 0.55 -> follow the 10:30 move; < 0.45 -> fade it")
def q10(i):
    x = X()
    ix = didx(i, 20)
    if ix is None or not fin(i, 197):
        return None
    r = []
    for q in ix:
        v = _vr(q)
        if v:
            r += list(v[0])
    h = _hurst(np.array(r))
    s = sgn(x.C[i, 197] - x.ro[i])
    return T(197, s if h > 0.55 else (-s if h < 0.45 else 0)) if h == h else None


@mech("Q11", FQ, "extreme gap z-score (own)", "gap z-score vs the last 60 sessions' gaps beyond 2 -> fade at 09:35, target the prior close")
def q11(i):
    x = X()
    ix = didx(i, 60)
    a = prior(i)
    if ix is None or a is None:
        return None
    gs = np.array([gap(q) for q in ix])
    gs = gs[np.isfinite(gs)]
    if len(gs) < 40 or gs.std() == 0:
        return None
    g = x.ro[i] - a[4]
    z = (g - gs.mean()) / gs.std()
    if abs(z) > 2:
        return T(186, -sgn(g), tgt=("p", a[4]))


@mech("Q12", FQ, "negative skew regime (own)", "skewness of the last 20 RTH returns < -0.5 -> long RTH")
def q12(i):
    x = X()
    ix = didx(i, 20)
    if ix is None:
        return None
    r = x.rc[ix] / x.ro[ix] - 1
    s = ((r - r.mean()) ** 3).mean() / (r.std() ** 3 + 1e-18)
    if s < -0.5:
        return DAY(1)


@mech("Q13", FQ, "buy the drawdown regime (own)", "prior close > 10% below the 250-session high -> long RTH")
def q13(i):
    c, h = daily(i, 250), daily(i, 250, "rh")
    if c is not None and c[-1] < 0.9 * h.max():
        return DAY(1)


def _r5(q):
    c = X().C[q, 186:264]
    c = c[np.isfinite(c)]
    return np.diff(c) / c[:-1] if len(c) > 20 else None


@mech("Q14", FQ, "MAX effect (Bali, Cakici & Whitelaw 2011), intraday", "prior session's largest 5-minute gain > 3 x its median |5-minute return| -> short RTH")
def q14(i):
    p = X().prev[i]
    r = _r5(p) if p >= 0 else None
    if r is not None and np.median(np.abs(r)) > 0 and r.max() > 3 * np.median(np.abs(r)):
        return DAY(-1)


@mech("Q15", FQ, "overnight return persistence (Lou, Polk & Skouras 2019)", "mean close-to-09:30 move of the last 20 sessions > 0 -> long overnight; < 0 -> short")
def q15(i):
    x = X()
    ix = didx(i, 20)
    if ix is None:
        return None
    g = np.array([gap(q) for q in ix])
    g = g[np.isfinite(g)]
    return ON(sgn(g.mean())) if len(g) >= 15 else None


@mech("Q16", FQ, "intraday return persistence (Lou, Polk & Skouras 2019)", "mean RTH open-to-close of the last 20 sessions > 0 -> long RTH; < 0 -> short")
def q16(i):
    x = X()
    ix = didx(i, 20)
    if ix is None:
        return None
    return DAY(sgn(np.mean(x.rc[ix] - x.ro[ix])))


@mech("Q17", FQ, "jump-day continuation (own)", "prior session had a 5-minute move > 5 x its median |move| -> follow that move's sign next RTH")
def q17(i):
    p = X().prev[i]
    r = _r5(p) if p >= 0 else None
    if r is None:
        return None
    k = int(np.argmax(np.abs(r)))
    if np.median(np.abs(r)) > 0 and abs(r[k]) > 5 * np.median(np.abs(r)):
        return DAY(sgn(r[k]))


@mech("Q18", FQ, "realized semivariance reversal (Barndorff-Nielsen et al. 2010)", "prior downside semivariance > 1.5 x upside -> long RTH; upside > 1.5 x downside -> short")
def q18(i):
    p = X().prev[i]
    r = _r5(p) if p >= 0 else None
    if r is None:
        return None
    dn, up = (r[r < 0] ** 2).sum(), (r[r > 0] ** 2).sum()
    return DAY(1 if dn > 1.5 * up else (-1 if up > 1.5 * dn else 0))


# ================================================================================================ L: levels
FL = "L levels not in rounds 7-17"


@mech("L01", FL, "prior high / low first-touch fade (practice)", "first touch of the prior high 09:45-14:00 -> short, stop 0.15 ADR above it, 60 minutes; prior low -> long")
def l01(i):
    a, x = prior(i), X()
    if a is None:
        return None
    A = x.A[i]
    for j in range(188, 240):
        if not fin(i, j):
            continue
        if x.H[i, j] >= a[2] and x.rhi[i, j - 1] < a[2]:
            return T(j, -1, stop_px=a[2] + 0.15 * A, jx=j + 13)
        if x.L[i, j] <= a[3] and x.rlo[i, j - 1] > a[3]:
            return T(j, 1, stop_px=a[3] - 0.15 * A, jx=j + 13)
    return None


@mech("L02", FL, "prior-close magnet (practice)", "at 10:00 the prior close untouched and within 0.3 ADR -> trade toward it, target it")
def l02(i):
    a, x = prior(i), X()
    if a is None or not fin(i, 191):
        return None
    if (x.rlo[i, 191] > a[4] or x.rhi[i, 191] < a[4]) and abs(x.C[i, 191] - a[4]) < 0.3 * x.A[i]:
        return T(191, sgn(a[4] - x.C[i, 191]), tgt=("p", a[4]))


def _touch_fade(i, up, dn):
    x = X()
    A = x.A[i]
    for j in range(187, 252):
        if not fin(i, j):
            continue
        if x.H[i, j] >= up and x.rhi[i, j - 1] < up:
            return T(j, -1, stop_px=up + 0.15 * A, jx=j + 13)
        if x.L[i, j] <= dn and x.rlo[i, j - 1] > dn:
            return T(j, 1, stop_px=dn - 0.15 * A, jx=j + 13)
    return None


def _close_break(i, up, dn, a=187):
    x = X()
    r = scan(i, a, 251, lambda j: 1 if x.C[i, j] > up else (-1 if x.C[i, j] < dn else 0))
    return None if r is None else T(*r)


@mech("L03", FL, "floor-trader pivots R1 / S1 fade (practice)", "first touch of R1 = 2P - L -> short; S1 = 2P - H -> long; stop 0.15 ADR past it, 60 minutes")
def l03(i):
    a = prior(i)
    if a is None:
        return None
    P = (a[2] + a[3] + a[4]) / 3
    return _touch_fade(i, 2 * P - a[3], 2 * P - a[2])


@mech("L04", FL, "floor-trader pivots R2 / S2 breakout (practice)", "first close above R2 = P + range -> long; below S2 = P - range -> short")
def l04(i):
    a = prior(i)
    if a is None:
        return None
    P = (a[2] + a[3] + a[4]) / 3
    return _close_break(i, P + (a[2] - a[3]), P - (a[2] - a[3]))


@mech("L05", FL, "Camarilla H3 / L3 fade (Camarilla equation)", "first touch of close +- 1.1 x range / 4 -> fade, stop 0.15 ADR past it, 60 minutes")
def l05(i):
    a = prior(i)
    if a is None:
        return None
    r = a[2] - a[3]
    return _touch_fade(i, a[4] + 1.1 * r / 4, a[4] - 1.1 * r / 4)


@mech("L06", FL, "Camarilla H4 / L4 breakout (Camarilla equation)", "first close beyond close +- 1.1 x range / 2 -> follow")
def l06(i):
    a = prior(i)
    if a is None:
        return None
    r = a[2] - a[3]
    return _close_break(i, a[4] + 1.1 * r / 2, a[4] - 1.1 * r / 2)


@mech("L07", FL, "weekly open magnet (practice)", "at 10:00 the week's first RTH open within 0.5 ADR and untouched today -> trade toward it, target it")
def l07(i):
    x = X()
    if not fin(i, 191):
        return None
    k = x.kpos[i]
    w = [q for q in x.R[max(0, k - 6):k] if wk(x.date[q]) == wk(x.date[i])]
    if not w:
        return None
    lv = x.ro[w[0]] + off(i, w[0])
    if (x.rlo[i, 191] > lv or x.rhi[i, 191] < lv) and abs(x.C[i, 191] - lv) < 0.5 * x.A[i]:
        return T(191, sgn(lv - x.C[i, 191]), tgt=("p", lv))


def _last_period(i, key):
    """High, low, close (session i's terms) of the last whole calendar period before session i's."""
    x = X()
    k = x.kpos[i]
    idx = [q for q in x.R[max(0, k - 50):k] if key(x.date[q]) < key(x.date[i])]
    if not idx:
        return None
    last = key(x.date[idx[-1]])
    idx = [q for q in idx if key(x.date[q]) == last]
    return (max(x.rh[q] + off(i, q) for q in idx), min(x.rl[q] + off(i, q) for q in idx), x.rc[idx[-1]] + off(i, idx[-1]))


@mech("L08", FL, "prior week's high / low intraday breakout (practice)", "first close beyond the previous calendar week's high / low -> follow")
def l08(i):
    r = _last_period(i, wk)
    return None if r is None else _close_break(i, r[0], r[1])


@mech("L09", FL, "prior month's high / low intraday breakout (practice)", "first close beyond the previous calendar month's high / low -> follow")
def l09(i):
    r = _last_period(i, mo)
    return None if r is None else _close_break(i, r[0], r[1])


@mech("L10", FL, "prior week's close cross (practice)", "first close crossing the previous week's last close -> follow")
def l10(i):
    r, x = _last_period(i, wk), X()
    if r is None:
        return None
    for j in range(187, 252):
        if fin(i, j) and fin(i, j - 1) and (x.C[i, j - 1] - r[2]) * (x.C[i, j] - r[2]) < 0:
            return T(j, sgn(x.C[i, j] - r[2]))
    return None


@mech("L11", FL, "prior day's midpoint side at 10:00 (practice)", "10:00 close above the prior range's midpoint -> long; below -> short")
def l11(i):
    a, x = prior(i), X()
    if a is None or not fin(i, 191):
        return None
    return T(191, sgn(x.C[i, 191] - (a[2] + a[3]) / 2))


@mech("L12", FL, "prior day's final VWAP cross (practice)", "first close crossing the prior session's closing VWAP -> follow")
def l12(i):
    x = X()
    p = x.prev[i]
    if p < 0:
        return None
    lv = x.vwapc[p] + off(i, p)
    for j in range(187, 252):
        if fin(i, j) and fin(i, j - 1) and (x.C[i, j - 1] - lv) * (x.C[i, j] - lv) < 0:
            return T(j, sgn(x.C[i, j] - lv))
    return None


@mech("L13", FL, "09:30 open retest (practice)", "after 10:30 a bar dips to the open and closes above it (from above) -> long; mirror")
def l13(i):
    x = X()
    ro = x.ro[i]
    for j in range(198, 252):
        if not (fin(i, j) and fin(i, j - 1)):
            continue
        if x.C[i, j - 1] > ro and x.L[i, j] <= ro < x.C[i, j]:
            return T(j, 1, 0.2)
        if x.C[i, j - 1] < ro and x.H[i, j] >= ro > x.C[i, j]:
            return T(j, -1, 0.2)
    return None


@mech("L14", FL, "gap edge holds (practice)", "open above the prior high: the first bar to test the prior high and close above it -> long, stop 0.1 ADR below; mirror")
def l14(i):
    a, x = prior(i), X()
    if a is None:
        return None
    A = x.A[i]
    if x.ro[i] > a[2]:
        r = scan(i, 187, 227, lambda j: 1 if (x.L[i, j] <= a[2] and x.C[i, j] > a[2]) else 0)
        return None if r is None else T(r[0], 1, stop_px=a[2] - 0.1 * A)
    if x.ro[i] < a[3]:
        r = scan(i, 187, 227, lambda j: -1 if (x.H[i, j] >= a[3] and x.C[i, j] < a[3]) else 0)
        return None if r is None else T(r[0], -1, stop_px=a[3] + 0.1 * A)


# ================================================================================================ Z: more own ideas
FZ = "Z other own ideas"


@mech("Z01", FZ, "range completes 1 ADR (own)", "the bar that first takes the day's range to 1 ADR -> follow its side")
def z01(i):
    x = X()
    for j in range(187, 252):
        if fin(i, j) and x.rhi[i, j] - x.rlo[i, j] >= x.A[i]:
            return T(j, 1 if x.H[i, j] >= x.rhi[i, j] else -1)
    return None


@mech("Z02", FZ, "early half-ADR move continuation (own); competing with R01", "before 12:00 a close >= 0.5 ADR from the open -> follow")
def z02(i):
    x = X()
    r = scan(i, 187, 215, lambda j: sgn(x.C[i, j] - x.ro[i]) if abs(x.C[i, j] - x.ro[i]) >= 0.5 * x.A[i] else 0)
    return None if r is None else T(*r)


@mech("Z03", FZ, "three strong hourly closes (own)", "three hourly bars in a row closing in the top 25% of their range -> long; bottom 25% -> short")
def z03(i):
    hrs = []
    for s in range(186, 252, 12):
        e = s + 11
        if e > 251:
            break
        h, l_, c = hi(i, s, e), lo(i, s, e), lc(i, s, e)[1]
        hrs.append((e, (c - l_) / (h - l_) if h > l_ else 0.5))
        if len(hrs) >= 3:
            v = [p for _, p in hrs[-3:]]
            if min(v) > 0.75:
                return T(e, 1)
            if max(v) < 0.25:
                return T(e, -1)
    return None


@mech("Z04", FZ, "daily distance from the 20-day mean in ADRs (own)", "prior close > 2 ADR above its 20-session mean -> short RTH; below -> long")
def z04(i):
    c = daily(i, 20)
    if c is None:
        return None
    z = (c[-1] - c.mean()) / X().A[i]
    return DAY(-1 if z > 2 else (1 if z < -2 else 0))


@mech("Z05", FZ, "rising opens (own)", "3 RTH opens each above the one before -> long RTH; each below -> short")
def z05(i):
    o = daily(i, 3, "ro")
    if o is None:
        return None
    d = np.diff(o)
    return DAY(1 if (d > 0).all() else (-1 if (d < 0).all() else 0))


@mech("Z06", FZ, "gap with the weekly trend (own)", "gap > 0.1 ADR in the direction of the 5-session move -> follow at 09:35")
def z06(i):
    x = X()
    g = gap(i)
    s = _mom(i, 5)
    if s and abs(g) > 0.1 * x.A[i] and sgn(g) == s:
        return T(186, s)


@mech("Z07", FZ, "gap against the weekly trend (own); competing with Z06", "gap > 0.1 ADR against the 5-session move -> fade it at 09:35")
def z07(i):
    x = X()
    g = gap(i)
    s = _mom(i, 5)
    if s and abs(g) > 0.1 * x.A[i] and sgn(g) == -s:
        return T(186, -sgn(g))


@mech("Z08", FZ, "two-day range breakout by 10:00 (own)", "10:00 close above both prior sessions' highs -> long; below both lows -> short")
def z08(i):
    a, b, x = prior(i), P2(i), X()
    if a is None or b is None or not fin(i, 191):
        return None
    c = x.C[i, 191]
    return T(191, 1 if c > max(a[2], b[2]) else (-1 if c < min(a[3], b[3]) else 0))


@mech("Z09", FZ, "Monday sets the week (practice)", "Tuesday-Friday: trade the side of this week's Monday RTH move")
def z09(i):
    x = X()
    if x.date[i].weekday() == 0:
        return None
    k = x.kpos[i]
    m = [q for q in x.R[max(0, k - 5):k] if wk(x.date[q]) == wk(x.date[i]) and x.date[q].weekday() == 0]
    if m:
        return DAY(sgn(x.rc[m[0]] - x.ro[m[0]]))


@mech("Z10", FZ, "quiet night, faded first move (own)", "night range < 0.25 ADR -> fade the first 0.2 ADR move from the open before 12:00, target the open")
def z10(i):
    x = X()
    h, l_, _, _ = on_range(i)
    if not (h - l_) < 0.25 * x.A[i]:
        return None
    r = scan(i, 187, 215, lambda j: -sgn(x.C[i, j] - x.ro[i]) if abs(x.C[i, j] - x.ro[i]) >= 0.2 * x.A[i] else 0)
    return None if r is None else T(r[0], r[1], tgt=("p", x.ro[i]))


@mech("Z11", FZ, "yesterday's last extreme (own)", "the prior session's high came after its low -> long RTH; low after high -> short")
def z11(i):
    x = X()
    p = x.prev[i]
    if p < 0:
        return None
    h, l_ = x.H[p, 186:264], x.L[p, 186:264]
    if not np.isfinite(h).any():
        return None
    return DAY(sgn(int(np.nanargmax(h)) - int(np.nanargmin(l_))))


@mech("Z12", FZ, "NQ and ES confirm a late extreme (own)", "after 14:00 both NQ and ES make new RTH highs on the same bar -> long; both new lows -> short")
def z12(i):
    x = X()
    for j in range(240, 252):
        if not fin(i, j) or math.isnan(x.EH[i, j]):
            continue
        if x.H[i, j] > x.rhi[i, j - 1] and x.EH[i, j] > x.erhi[i, j - 1]:
            return T(j, 1, 0.2)
        if x.L[i, j] < x.rlo[i, j - 1] and x.EL[i, j] < x.erlo[i, j - 1]:
            return T(j, -1, 0.2)
    return None


@mech("Z13", FZ, "afternoon VWAP reclaim after a one-sided day (own)", "price on one side of VWAP 10:30-13:00, then the first close across it after 13:00 -> follow")
def z13(i):
    x = X()
    c, w = x.C[i, 198:228], x.vw[i, 198:228]
    m = np.isfinite(c) & np.isfinite(w)
    if m.sum() < 25:
        return None
    side = np.sign(c[m] - w[m])
    if not (side == side[0]).all() or side[0] == 0:
        return None
    for j in range(228, 252):
        if fin(i, j) and np.isfinite(x.vw[i, j]) and np.sign(x.C[i, j] - x.vw[i, j]) == -side[0]:
            return T(j, int(-side[0]))
    return None


@mech("Z14", FZ, "down-morning reclaim (own)", "at 12:00 the high came before the low and the close is above the morning midpoint -> long; mirror")
def z14(i):
    x = X()
    if not fin(i, 215):
        return None
    h, l_ = x.H[i, 186:216], x.L[i, 186:216]
    if not np.isfinite(h).any():
        return None
    th, tl = int(np.nanargmax(h)), int(np.nanargmin(l_))
    mid = (x.rhi[i, 215] + x.rlo[i, 215]) / 2
    if th < tl and x.C[i, 215] > mid:
        return T(215, 1)
    if tl < th and x.C[i, 215] < mid:
        return T(215, -1)


# ================================================================================================ the causal rating
# Written with the catalogue, before any screening run (PREREG_R18.md, tier 2). 2 = a named reason someone is forced or
# paid to trade this way that should persist, with published out-of-sample support; 1 = a plausible story but no forced
# flow or weak / stock-level evidence; 0 = a chart pattern, a fitted model or a seasonal with no causal story.
WHY2 = {
    "D02": "short-term liquidity provision: index closes at the extreme of the day revert (IBS; Pagonidis 2013), market makers paid to absorb",
    "D09": "time-series momentum: slow-moving capital and hedgers' underreaction (Moskowitz, Ooi & Pedersen 2012; a century in Hurst, Ooi & Pedersen 2017)",
    "D10": "time-series momentum, 3 months (as D09)",
    "D11": "time-series momentum, 6 months (as D09)",
    "D12": "weekly reversal paid to liquidity providers (Lehmann 1990; Nagel 2012)",
    "D13": "long-term trend following across asset classes (Faber 2007; Hurst, Ooi & Pedersen 2017)",
    "D17": "anchoring to the 52-week high delays the reaction to good news (George & Hwang 2004)",
    "D36": "a heavy-volume move is liquidity demand and reverses (Campbell, Grossman & Wang 1993; Llorente et al. 2002)",
    "D37": "a light-volume move is informed and continues (Campbell, Grossman & Wang 1993; Llorente et al. 2002)",
    "O02": "different clienteles trade at night and by day, so the two legs tug against each other (Lou, Polk & Skouras 2019)",
    "M09": "institutions split orders at the same times each day (Heston, Korajczyk & Sadka 2010)",
    "M10": "as M09",
    "M11": "as M09",
    "M12": "as M09, overnight",
    "X04": "arbitrage capital pulls two indices that share most of their stocks back together (Gatev, Goetzmann & Rouwenhorst 2006)",
    "X11": "as X04, on the beta residual (Avellaneda & Lee 2010)",
    "C06": "pensions and balanced funds must rebalance at quarter end against the quarter's move (Harvey, Mazzoleni & Melone 2021)",
    "C07": "as C06, month end",
    "C08": "dealers' option hedging in expiry week (Ni, Pearson & Poteshman 2005; Stivers & Sun 2013)",
    "C19": "risk resolution before the statement (Lucca & Moench 2015)",
    "C20": "the Fed's intermeeting communication cycle (Cieslak, Morse & Vissing-Jorgensen 2019)",
    "N05": "dealers carry inventory overnight and are paid for it (Boyarchenko, Larsen & Whelan 2023)",
    "Q15": "overnight clientele persistence (Lou, Polk & Skouras 2019)",
    "Q16": "intraday clientele persistence (Lou, Polk & Skouras 2019)",
    "A13": "stop-loss and take-profit orders cluster at round numbers: take-profits stop moves there (Osler 2003)",
    "A14": "stop orders just beyond round numbers make moves through them run (Osler 2003, 2005)",
}
ZERO = set("D33 D34 D35 O05 A09 A10 A16 L03 L04 L05 L06 U09".split()) | {f"I{k:02d}" for k in range(1, 26)} | \
    {f"Q{k:02d}" for k in range(1, 12)}
RATE = {m["id"]: (2 if m["id"] in WHY2 else (0 if m["id"] in ZERO else 1)) for m in __import__("r18_core").MECH}
