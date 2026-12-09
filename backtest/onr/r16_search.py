#!/usr/bin/env python3
"""Round 16 (PREREG_R16.md): a large search for legs that beat or join the ONR book, on the user's MNQ file.

usage:
  ONR_OD_K=0.05 python3 -I r16_search.py selftest DATA_DIR          # parity with the book's legs, fills, look-ahead
  ONR_OD_K=0.05 python3 -I r16_search.py screen DATA_DIR OUT_DIR    # every configuration, the picks, one OOS look
  DATA_DIR holds NQFUT_V.npz (research7.py prep), NQFUT.npz and SPXUSD.npz.

13 families, about 11,000 configurations (PREREG_R16.md lists every grid). N1-N9 are new legs; N10-N13 are new
versions of the book's overnight trade, IB, 09:35 drive and ORB leg, each grid holding the leg as built. Conventions,
costs and statistics are research7's (strict fills, $1.00 a round turn and 1 tick a market or stop fill, net points /
ADR per session, design Dec 20 2019 - Dec 30 2022, OOS Jan 3 2023 - Nov 20 2026), with stop entries corrected (a bar
opening beyond a stop level fills at its open).
"""
import csv
import datetime as dt
import json
import math
import os
import sys
from statistics import NormalDist

import numpy as np
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import engine as E  # noqa: E402
import research7 as R7  # noqa: E402
from account import COMM_RT  # noqa: E402
from research7 import (NS, PV, RTH0, RTH1, SLIP1, TK, _first_bar, _limit_entry, _manage,  # noqa: E402
                       cslot, slot)

NAN = np.nan
ND = NormalDist()
SEED = 20261209
FAMS = tuple(f"N{k}" for k in range(1, 14))
REPLACE = {"N10": "book_overnight", "N11": "book_ib", "N12": "book_pyramid", "N13": "F1"}
EVENTS = ("fomc", "pre_fomc", "post_fomc", "nfp", "opex", "quad", "tom", "pre_holiday", "post_holiday", "monday",
          "tuesday", "wednesday", "thursday", "friday", "month_end", "month_start")


# ------------------------------------------------------------------------------------------------ inputs
class In:
    """research7's Data plus every input the families read, from bars closed before each decision."""

    def __init__(self, dd, cut_t=None):
        D = R7.load(dd, cut_t)
        self.D = D
        n = D.n
        O, C = D.O, D.C
        prev = np.full(n, -1)
        last = -1
        for i in range(n):
            prev[i] = last
            if D.has_rth[i]:
                last = i
        self.prev = prev
        self.prh = np.array([D.rh[k] + D.cum[i] - D.cum[k] if k >= 0 else NAN for i, k in enumerate(prev)])
        self.prl = np.array([D.rl[k] + D.cum[i] - D.cum[k] if k >= 0 else NAN for i, k in enumerate(prev)])
        self.go = np.full(n, NAN)
        for i in range(n):
            js = np.flatnonzero(np.isfinite(O[i, :3]))
            if len(js):
                self.go[i] = O[i, js[0]]
        self.ro = O[:, RTH0].copy()
        self.pc = D.pc
        on_n = np.isfinite(O[:, :RTH0]).sum(1)
        with np.errstate(all="ignore"):
            self.onh = np.where(on_n >= 150, np.nanmax(np.where(np.isfinite(O[:, :RTH0]), D.H[:, :RTH0], -np.inf), 1), NAN)
            self.onl = np.where(on_n >= 150, np.nanmin(np.where(np.isfinite(O[:, :RTH0]), D.L[:, :RTH0], np.inf), 1), NAN)
        self.rsi2 = rsi_grid(O, C)
        self.on_side = D.on_side.astype(np.int64)
        self.od_side = D.od_side.astype(np.int64)
        self._events(dd)
        self._es(dd, cut_t)
        self.cache = {}

    def _events(self, dd):
        """The N7 event flags, from the full calendar of the bar file (the exchange calendar and the FOMC schedule are
        published in advance, so a data cut must not change them; flags that read the next session, such as the day
        before an FOMC day or a month's last session, would otherwise see the cut)."""
        cal = calendar_flags(dd)
        k = np.searchsorted(cal["days"], self.D.days)
        assert np.array_equal(cal["days"][k], self.D.days)
        self.ev = {e: cal[e][k] for e in EVENTS}

    def _es(self, dd, cut_t):
        """The S&P 500 futures' 09:30 open and its close at each N8 decision time, inside each session (1-minute bars:
        the open of the 09:30 bar; the close of the bar ending at T, or of the last one ending in the 5 minutes before)."""
        z = np.load(os.path.join(dd, "SPXUSD.npz"))
        t, o, c = z["t"], z["o"], z["c"]
        if cut_t is not None:
            keep = t < cut_t
            t, o, c = t[keep], o[keep], c[keep]
        D = self.D
        base = D.days.astype(np.int64) * 1440
        k = np.searchsorted(t, base + 570)
        ok = (k < len(t)) & (t[np.minimum(k, len(t) - 1)] == base + 570)
        self.es0 = np.where(ok, o[np.minimum(k, len(t) - 1)], NAN)
        self.esT = {}
        for T in N8_TIMES:
            tm = base + _mins(T)
            k = np.searchsorted(t, tm, "left") - 1            # the last 1-minute bar starting before T
            kk = np.maximum(k, 0)
            good = (k >= 0) & (t[kk] >= tm - 5)
            self.esT[T] = np.where(good, c[kk], NAN)


def calendar_flags(dd):
    """Event flags for every session of the full bar file: FOMC day (fomc_dates.txt), the trading session before and
    after it, NFP (the first Friday of the month), monthly and quarterly options expiry (the third Friday), turn of the
    month (a month's last trading session and its first 3), pre- and post-holiday (the next / previous weekday is an
    exchange holiday), each weekday, month end and month start. Trading sessions = sessions with RTH bars on a date that
    is not a half-session holiday; holidays = research7's half-session holidays and the weekdays with no session."""
    z = np.load(os.path.join(dd, "NQFUT_V.npz"))
    sm, day = E.sess_cols(z["t"])
    days = np.unique(day).astype(np.int64)
    n = len(days)
    dates = [dt.date(1970, 1, 1) + dt.timedelta(days=int(d)) for d in days]
    rth_days = np.unique(day[(sm >= 930) & (sm < 1320)])
    has_rth = np.isin(days, rth_days)
    half = set()
    for y in range(2019, 2028):
        half |= R7.nyse_holidays(y)
    present = set(dates)
    hol = set(half)
    d = dates[0]
    while d <= dates[-1]:
        if d.weekday() < 5 and d not in present:
            hol.add(d)
        d += dt.timedelta(days=1)
    wd = np.array([x.weekday() for x in dates])

    def step(x, k):
        x += dt.timedelta(days=k)
        while x.weekday() >= 5:
            x += dt.timedelta(days=k)
        return x
    trad = [i for i in range(n) if has_rth[i] and dates[i] not in half]
    tom = np.zeros(n, bool)
    mend = np.zeros(n, bool)
    mstart = np.zeros(n, bool)
    for q, i in enumerate(trad):
        if q + 1 < len(trad) and dates[trad[q + 1]].month != dates[i].month:
            mend[i] = tom[i] = True
        if q == 0 or dates[trad[q - 1]].month != dates[i].month:
            mstart[i] = True
            for r_ in trad[q:q + 3]:
                tom[r_] = True
    fomc_set = set()
    for line in open(os.path.join(HERE, "fomc_dates.txt")):
        line = line.strip()
        if line and not line.startswith("#"):
            fomc_set.add(dt.date.fromisoformat(line))
    fomc = np.array([x in fomc_set for x in dates])
    pos = {i: q for q, i in enumerate(trad)}
    pre_f = np.zeros(n, bool)
    post_f = np.zeros(n, bool)
    for i in range(n):
        q = pos.get(i)
        if q is None:
            continue
        pre_f[i] = q + 1 < len(trad) and fomc[trad[q + 1]]
        post_f[i] = q >= 1 and fomc[trad[q - 1]]
    third = np.array([x.weekday() == 4 and 15 <= x.day <= 21 for x in dates])
    return dict(days=days, fomc=fomc, pre_fomc=pre_f, post_fomc=post_f, nfp=(wd == 4) & np.array([x.day <= 7 for x in dates]),
                opex=third, quad=third & np.isin([x.month for x in dates], [3, 6, 9, 12]), tom=tom,
                pre_holiday=np.array([(step(x, 1) in hol) and (x not in hol) for x in dates]),
                post_holiday=np.array([step(x, -1) in hol for x in dates]), monday=wd == 0, tuesday=wd == 1,
                wednesday=wd == 2, thursday=wd == 3, friday=wd == 4, month_end=mend, month_start=mstart)


def _mins(hhmm):
    h, m = map(int, hhmm.split(":"))
    return h * 60 + m


@njit(cache=True)
def _rsi_session(x, n):
    out = np.full(x.shape[0], np.nan)
    up = 0.0
    dn = 0.0
    for k in range(1, x.shape[0]):
        ch = x[k] - x[k - 1]
        u = ch if ch > 0 else 0.0
        d = -ch if ch < 0 else 0.0
        if k <= n:
            up += u / n
            dn += d / n
            if k == n:
                out[k] = 100.0 if dn == 0 else 100.0 - 100.0 / (1.0 + up / dn)
        else:
            up = (up * (n - 1) + u) / n
            dn = (dn * (n - 1) + d) / n
            out[k] = 100.0 if dn == 0 else 100.0 - 100.0 / (1.0 + up / dn)
    return out


def rsi_grid(O, C):
    """RSI(2) of each session's RTH closes, restarted every session, on the slot grid."""
    g = np.full(O.shape, NAN)
    for i in range(O.shape[0]):
        js = np.flatnonzero(np.isfinite(O[i, RTH0:RTH1])) + RTH0
        if len(js) >= 3:
            g[i, js] = _rsi_session(C[i, js], 2)
    return g


# ------------------------------------------------------------------------------------------------ fills
@njit(cache=True)
def _stop_gap(O, H, L, i, buy, sell, j0, j1):
    """OCO stop orders live on bars j0..j1: a bar opening beyond a level fills at its open; otherwise at the level;
    a bar touching both levels without opening beyond either is no trade. (side, slot, price)."""
    for j in range(j0, j1 + 1):
        if np.isnan(O[i, j]):
            continue
        o = O[i, j]
        bok = not np.isnan(buy)
        sok = not np.isnan(sell)
        if bok and o >= buy:
            return 1, j, o
        if sok and o <= sell:
            return -1, j, o
        hu = bok and H[i, j] >= buy
        hd = sok and L[i, j] <= sell
        if hu and hd:
            return 0, -2, np.nan
        if hu:
            return 1, j, buy
        if hd:
            return -1, j, sell
    return 0, -1, np.nan


@njit(cache=True)
def _book(O, H, L, C, i, s, E0, stop, tgt, j0, jx, emode, eslip, g, rt, sf, side, es, ep):
    """One trade with absolute stop and target prices (NaN = none). eslip: 1 market/stop entry, 0 limit."""
    px, why, jj = _manage(O, H, L, C, i, s, E0, stop, tgt, j0, jx, emode, 0)
    g[i] += (px - E0) * s
    rt[i] += 1
    sf[i] += eslip + (0 if why == 2 else 1)
    side[i] = s
    es[i] = j0
    ep[i] = E0


# ------------------------------------------------------------------------------------------------ kernels
@njit(cache=True)
def k_sig(O, H, L, C, adr, x, q, mom, jd, jx, stop_k, flip, g, rt, sf, side, es, ep):
    """N1, N6b, N8: a per-session signal x (known before slot jd); |x| >= q -> with it (mom) or against it, market
    entry at slot jd's open, exit at slot jx's open, stop stop_k ADR (0 = none)."""
    for i in range(O.shape[0]):
        A = adr[i]
        v = x[i]
        if np.isnan(A) or np.isnan(v) or v == 0.0 or abs(v) < q:
            continue
        s0 = 1 if v > 0 else -1
        s = s0 if mom else -s0
        if flip:
            s = -s
        j0 = _first_bar(O, i, jd, jx - 1)
        if j0 < 0 or j0 > jd + 2:
            continue
        E0 = O[i, j0]
        stop = E0 - s * stop_k * A if stop_k > 0 else np.nan
        _book(O, H, L, C, i, s, E0, stop, np.nan, j0, jx, 0, 1, g, rt, sf, side, es, ep)


@njit(cache=True)
def k_range(O, H, L, C, adr, ra, rb, ju, jx, brk, smode, stop_k, R, allow, need_all, flip, g, rt, sf, side, es, ep):
    """N2, N6a, N9: the range of bars ra..rb-1; orders live on bars rb..ju-1: breakout (stop orders 1 tick beyond) or
    fade (limits at the edges). smode 0: breakout - the other side 1 tick beyond, fade - the range's width; 1: breakout -
    the middle, fade - half the width; 2: stop_k ADR. Target R x the stop distance (0 = none). allow: 2 both, 1 long,
    -1 short, 0 none. need_all: every range bar present (else 75%)."""
    for i in range(O.shape[0]):
        A = adr[i]
        if np.isnan(A) or allow[i] == 0:
            continue
        hi = -1e18
        lo = 1e18
        nb = 0
        for j in range(ra, rb):
            if not np.isnan(O[i, j]):
                hi = max(hi, H[i, j])
                lo = min(lo, L[i, j])
                nb += 1
        if nb == 0 or (need_all and nb < rb - ra) or (not need_all and nb < 0.75 * (rb - ra)):
            continue
        if brk:
            buy = hi + TK if allow[i] != -1 else np.nan
            sell = lo - TK if allow[i] != 1 else np.nan
            s0, j, px = _stop_gap(O, H, L, i, buy, sell, rb, ju - 1)
            em, esl = 1, 1
        else:
            s0, j, px = _limit_entry(O, H, L, i, hi if allow[i] != 1 else np.nan, lo if allow[i] != -1 else np.nan, rb, ju - 1)
            em, esl = 1, 0
        if s0 == 0:
            continue
        if smode == 0:
            if brk:
                dist = (px - (lo - TK)) if s0 == 1 else ((hi + TK) - px)
            else:
                dist = hi - lo
        elif smode == 1:
            if brk:
                dist = (px - 0.5 * (hi + lo)) if s0 == 1 else (0.5 * (hi + lo) - px)
            else:
                dist = 0.5 * (hi - lo)
        else:
            dist = stop_k * A
        if dist < TK:
            continue
        s = -s0 if flip else s0
        tgt = px + s * R * dist if R > 0 else np.nan
        _book(O, H, L, C, i, s, px, px - s * dist, tgt, j, jx, em, esl, g, rt, sf, side, es, ep)


@njit(cache=True)
def k_lvl(O, H, L, C, adr, up, dn, act, ju, stop_k, R, flip, g, rt, sf, side, es, ep):
    """N3: levels up / dn on the far side of the 09:30 open. act 0 breakout (stop orders 1 tick beyond), 1 fade (limits
    at the levels), 2 failed breakout (a bar trades beyond, a later bar closes back inside: against at the next open)."""
    for i in range(O.shape[0]):
        A = adr[i]
        op = O[i, RTH0]
        if np.isnan(A) or np.isnan(op):
            continue
        u = up[i] if (not np.isnan(up[i])) and op < up[i] else np.nan
        d = dn[i] if (not np.isnan(dn[i])) and op > dn[i] else np.nan
        if np.isnan(u) and np.isnan(d):
            continue
        s0, j, px, em, esl = 0, -1, np.nan, 0, 1
        if act == 0:
            s0, j, px = _stop_gap(O, H, L, i, u + TK, d - TK, RTH0, ju - 1)
            em, esl = 1, 1
        elif act == 1:
            s0, j, px = _limit_entry(O, H, L, i, u, d, RTH0, ju - 1)
            em, esl = 1, 0
        else:
            bu = -1
            bd = -1
            for jj in range(RTH0, ju - 1):
                if np.isnan(O[i, jj]):
                    continue
                if bu >= 0 and jj > bu and C[i, jj] < u:
                    s0 = -1
                elif bd >= 0 and jj > bd and C[i, jj] > d:
                    s0 = 1
                if s0 != 0:
                    j = _first_bar(O, i, jj + 1, ju - 1)
                    if j < 0 or j > jj + 3:
                        s0 = 0
                    else:
                        px = O[i, j]
                    break
                if bu < 0 and (not np.isnan(u)) and H[i, jj] > u:
                    bu = jj
                if bd < 0 and (not np.isnan(d)) and L[i, jj] < d:
                    bd = jj
            em, esl = 0, 1
        if s0 == 0:
            continue
        s = -s0 if flip else s0
        dist = stop_k * A
        tgt = px + s * R * dist if R > 0 else np.nan
        _book(O, H, L, C, i, s, px, px - s * dist, tgt, j, RTH1, em, esl, g, rt, sf, side, es, ep)


@njit(cache=True)
def k_vwpull(O, H, L, C, VW, adr, j0, ju, N, stop_k, R, flip, g, rt, sf, side, es, ep):
    """N4a: on bar j (j0..ju-1), after N closes in a row above (below) their VWAP, a buy (sell) limit at bar j-1's
    VWAP, 1-tick trade-through. One trade a session."""
    for i in range(O.shape[0]):
        A = adr[i]
        if np.isnan(A):
            continue
        for j in range(j0, ju):
            if np.isnan(O[i, j]) or j - N < RTH0:
                continue
            up = True
            dn = True
            for b in range(j - N, j):
                if np.isnan(C[i, b]) or np.isnan(VW[i, b]):
                    up = False
                    dn = False
                    break
                if not C[i, b] > VW[i, b]:
                    up = False
                if not C[i, b] < VW[i, b]:
                    dn = False
            if not (up or dn):
                continue
            lim = VW[i, j - 1]
            s0 = 0
            if up and L[i, j] <= lim - TK:
                s0 = 1
            elif dn and H[i, j] >= lim + TK:
                s0 = -1
            if s0 == 0:
                continue
            s = -s0 if flip else s0
            dist = stop_k * A
            tgt = lim + s * R * dist if R > 0 else np.nan
            _book(O, H, L, C, i, s, lim, lim - s * dist, tgt, j, RTH1, 1, 0, g, rt, sf, side, es, ep)
            break


@njit(cache=True)
def k_vwband(O, H, L, C, VW, adr, jdec0, jdec1, b, stop_k, flip, g, rt, sf, side, es, ep):
    """N4b: the first bar close (bars jdec0..jdec1) at least b ADR beyond the VWAP -> against at the next open, target
    that bar's VWAP, stop stop_k ADR."""
    for i in range(O.shape[0]):
        A = adr[i]
        if np.isnan(A):
            continue
        for j in range(jdec0, jdec1 + 1):
            if np.isnan(C[i, j]) or np.isnan(VW[i, j]):
                continue
            dev = C[i, j] - VW[i, j]
            if dev >= b * A:
                s0 = -1
            elif dev <= -b * A:
                s0 = 1
            else:
                continue
            j1 = _first_bar(O, i, j + 1, RTH1 - 1)
            if j1 < 0 or j1 > j + 3:
                break
            E0 = O[i, j1]
            tdist = (VW[i, j] - E0) * s0
            if tdist <= 0:
                break
            s = -s0 if flip else s0
            _book(O, H, L, C, i, s, E0, E0 - s * stop_k * A, E0 + s * tdist, j1, RTH1, 0, 1, g, rt, sf, side, es, ep)
            break


@njit(cache=True)
def k_bars(O, H, L, C, adr, RSI, trig, p1, p2, fade, jdec0, jdec1, hold, stop_k, flip, g, rt, sf, side, es, ep):
    """N5: the first trigger after a bar closes (bars jdec0..jdec1). trig 0: p1 closes in a row lower / higher;
    1: RSI(2) <= p1 or >= 100 - p1; 2: the move over the last p1 bars >= p2 ADR. Fade (against) or follow, at the next
    open, held `hold` bars, stop stop_k ADR."""
    for i in range(O.shape[0]):
        A = adr[i]
        if np.isnan(A):
            continue
        for j in range(jdec0, jdec1 + 1):
            if np.isnan(C[i, j]):
                continue
            d = 0                                    # +1: the market went up (overbought), -1: down
            if trig == 0:
                N = int(p1)
                if j - N < RTH0:
                    continue
                allup = True
                alldn = True
                for b in range(j - N + 1, j + 1):
                    if np.isnan(C[i, b]) or np.isnan(C[i, b - 1]):
                        allup = False
                        alldn = False
                        break
                    if not C[i, b] > C[i, b - 1]:
                        allup = False
                    if not C[i, b] < C[i, b - 1]:
                        alldn = False
                d = 1 if allup else (-1 if alldn else 0)
            elif trig == 1:
                r_ = RSI[i, j]
                if np.isnan(r_):
                    continue
                d = 1 if r_ >= 100.0 - p1 else (-1 if r_ <= p1 else 0)
            else:
                M = int(p1)
                if j - M < RTH0 or np.isnan(C[i, j - M]):
                    continue
                mv = C[i, j] - C[i, j - M]
                d = 1 if mv >= p2 * A else (-1 if mv <= -p2 * A else 0)
            if d == 0:
                continue
            s0 = -d if fade else d
            j1 = _first_bar(O, i, j + 1, RTH1 - 1)
            if j1 < 0 or j1 > j + 3:
                break
            s = -s0 if flip else s0
            E0 = O[i, j1]
            jx = min(j1 + hold, RTH1)
            _book(O, H, L, C, i, s, E0, E0 - s * stop_k * A, np.nan, j1, jx, 0, 1, g, rt, sf, side, es, ep)
            break


@njit(cache=True)
def k_on(O, H, L, C, side_in, adr, je, jx, stop_k, R, flip, g, rt, sf, side, es, ep):
    """N10: the book's overnight side, entry at the open after the bar ending at the entry time (slot je - 1), exit at
    slot jx's open, stop stop_k ADR (0 none), target R x the stop. As built: je 2, jx 186, stop 0.5, R 0."""
    for i in range(O.shape[0]):
        s0 = side_in[i]
        A = adr[i]
        if s0 == 0 or np.isnan(A):
            continue
        e = _first_bar(O, i, je - 1, NS - 1)
        if e < 0:
            continue
        j0 = _first_bar(O, i, e + 1, NS - 1)
        if j0 < 0 or j0 >= jx:
            continue
        s = -s0 if flip else s0
        E0 = O[i, j0]
        stop = E0 - s * stop_k * A if stop_k > 0 else np.nan
        tgt = E0 + s * R * stop_k * A if (R > 0 and stop_k > 0) else np.nan
        _book(O, H, L, C, i, s, E0, stop, tgt, j0, jx, 0, 1, g, rt, sf, side, es, ep)


@njit(cache=True)
def k_ib(O, H, L, C, adr, only, nb, ju, smode, stop_k, tgt_k, flip, g, rt, sf, side, es, ep):
    """N11: the IB = bars 09:30 .. 09:30 + nb - 1 (its last bar present); stop orders 1 tick beyond, live on bars
    09:30 + nb .. ju - 1, only[i] >= 0 allows the buy, <= 0 the sell. smode 0: stop_k ADR; 1: the other side 1 tick
    beyond; 2: the IB's middle. Target tgt_k ADR (0 none). As built: nb 12, ju 228, only = the drive, 0.25, 0.5."""
    for i in range(O.shape[0]):
        A = adr[i]
        if np.isnan(A) or np.isnan(O[i, RTH0]) or np.isnan(O[i, RTH0 + nb - 1]):
            continue
        hi = -1e18
        lo = 1e18
        for j in range(RTH0, RTH0 + nb):
            if not np.isnan(O[i, j]):
                hi = max(hi, H[i, j])
                lo = min(lo, L[i, j])
        buy = hi + TK if only[i] >= 0 else np.nan
        sell = lo - TK if only[i] <= 0 else np.nan
        s0, j, px = _stop_gap(O, H, L, i, buy, sell, RTH0 + nb, ju - 1)
        if s0 == 0:
            continue
        if smode == 0:
            dist = stop_k * A
        elif smode == 1:
            dist = (px - (lo - TK)) if s0 == 1 else ((hi + TK) - px)
        else:
            dist = (px - 0.5 * (hi + lo)) * s0
        if dist < TK:
            continue
        s = -s0 if flip else s0
        tgt = px + s * tgt_k * A if tgt_k > 0 else np.nan
        _book(O, H, L, C, i, s, px, px - s * dist, tgt, j, RTH1, 1, 1, g, rt, sf, side, es, ep)


@njit(cache=True)
def k_drive(O, H, L, C, adr, jd, k, stop_k, add_k, trail_k, flip, g, rt, sf, side, es, ep):
    """N12: the drive = the close of the bar ending at slot jd minus the 09:30 open, >= k ADR; entry at slot jd's
    open; stop stop_k ADR; one add at add_k ADR (0 none; stop to breakeven, a gapped open fills at the open); trail
    trail_k ADR from the best price (0 none); exit 16:00. As built: jd 187, k 0.05, 0.35, 0.15, 0.25."""
    for i in range(O.shape[0]):
        A = adr[i]
        if np.isnan(A) or np.isnan(O[i, RTH0]) or np.isnan(C[i, jd - 1]):
            continue
        dv = (C[i, jd - 1] - O[i, RTH0]) / A
        if dv == 0.0 or abs(dv) < k:
            continue
        s = 1 if dv > 0 else -1
        if flip:
            s = -s
        j0 = _first_bar(O, i, jd, RTH1 - 1)
        if j0 < 0:
            continue
        E1 = O[i, j0]
        stp = E1 - s * stop_k * A
        best = E1
        n_ent = 1
        E2 = 0.0
        done = False
        last = -1
        for j in range(j0, RTH1):
            if np.isnan(O[i, j]):
                continue
            last = j
            hit = (L[i, j] <= stp) if s == 1 else (H[i, j] >= stp)
            if hit:
                op = O[i, j]
                px = op if ((s == 1 and op <= stp) or (s == -1 and op >= stp)) else stp
                g[i] += (px - E1) * s + ((px - E2) * s if n_ent == 2 else 0.0)
                done = True
                break
            fav = H[i, j] if s == 1 else L[i, j]
            if (fav - best) * s > 0:
                best = fav
            if add_k > 0 and n_ent == 1 and (best - E1) * s >= add_k * A:
                lvl = E1 + s * add_k * A
                gap = (s == 1 and O[i, j] > lvl) or (s == -1 and O[i, j] < lvl)
                E2 = O[i, j] if gap else lvl
                n_ent = 2
                if (E1 - stp) * s > 0:
                    stp = E1
            if trail_k > 0:
                ts = best - s * trail_k * A
                if (ts - stp) * s > 0:
                    stp = ts
        if not done:
            px = np.nan
            for j in range(RTH1, O.shape[1]):
                if not np.isnan(O[i, j]):
                    px = O[i, j]
                    break
            if np.isnan(px):
                px = C[i, last] if last >= 0 else E1
            g[i] += (px - E1) * s + ((px - E2) * s if n_ent == 2 else 0.0)
        rt[i] += n_ent
        sf[i] += 2 * n_ent
        side[i] = s
        es[i] = j0
        ep[i] = E1


@njit(cache=True)
def k_orb(O, H, L, C, adr, nb, f, stop_k, R, flip, g, rt, sf, side, es, ep):
    """N13: research7's k_f1 with the stop in ADR: the first nb bars' direction when |move| >= f ADR, market entry at
    the next open, stop stop_k ADR, target R x the stop (0 none), exit 16:00. As built: nb 1, f 0.05, 0.10, 10."""
    for i in range(O.shape[0]):
        A = adr[i]
        if np.isnan(A):
            continue
        ok = True
        for j in range(RTH0, RTH0 + nb):
            if np.isnan(O[i, j]):
                ok = False
                break
        if not ok:
            continue
        mv = C[i, RTH0 + nb - 1] - O[i, RTH0]
        if mv == 0.0 or abs(mv) < f * A:
            continue
        s0 = 1 if mv > 0 else -1
        j0 = _first_bar(O, i, RTH0 + nb, RTH1 - 1)
        if j0 < 0:
            continue
        E0 = O[i, j0]
        dist = stop_k * A
        if dist < 0.25:
            continue
        s = -s0 if flip else s0
        tgt = E0 + s * R * dist if R > 0 else np.nan
        _book(O, H, L, C, i, s, E0, E0 - s * dist, tgt, j0, RTH1, 0, 1, g, rt, sf, side, es, ep)


# ------------------------------------------------------------------------------------------------ configurations
N1_RTH = ("09:35", "09:45", "10:00", "10:30", "11:00", "11:30", "12:00", "12:30", "13:00", "13:30", "14:00", "14:30",
          "15:00", "15:30")
N1_ON = ("03:00", "06:00", "08:30", "09:00", "09:30")
N8_TIMES = ("10:00", "10:30", "11:00", "12:00", "13:00", "14:00", "15:00")


def _hm(m):
    return f"{(m // 60) % 24:02d}:{m % 60:02d}"


def _after(T, mins):
    """T + mins as 'hh:mm' when not after 16:00, else None."""
    m = _mins(T) + mins
    return _hm(m) if m <= 16 * 60 else None


def configs():
    """Every configuration of PREREG_R16, in a fixed order. Each: fam, id, kind ('single' or 'window'), parameters."""
    out = []

    def add(fam, cid, kind, **p):
        out.append(dict(fam=fam, id=f"{fam}|{cid}", kind=kind, **p))

    # N1 momentum / reversal map
    for T in N1_RTH + N1_ON:
        rth = T in N1_RTH
        refs = ("pc", "go", "ro") if rth else ("pc", "go")
        if rth:
            xs = [_after(T, 30), _after(T, 60), _after(T, 120), "16:00"]
        else:
            xs = [_after(T, 30), _after(T, 60), ("09:30" if _mins(T) < _mins("09:30") and _mins(T) >= 0 and T != "09:30" else None), "16:00"]
        xs = list(dict.fromkeys(x for x in xs if x is not None))
        for ref in refs:
            for X in xs:
                for q in (0.0, 0.1, 0.2, 0.35, 0.5):
                    for mom in (True, False):
                        for st in (0.0, 0.25):
                            add("N1", f"ref:{ref}|T:{T}|X:{X}|q:{q}|{'mom' if mom else 'rev'}|stop:{st}", "single",
                                ref=ref, T=T, jd=slot(T), jx=slot(X), q=q, mom=mom, stop=st)
    # N2 ORB with stop orders
    for Lm in (5, 10, 15, 30, 45, 60):
        for U in ("11:00", "13:00", "15:00"):
            for sm, sn, sk in ((0, "other", 0.0), (1, "mid", 0.0), (2, "0.1adr", 0.1), (2, "0.2adr", 0.2), (2, "0.3adr", 0.3)):
                for R in (0.0, 1.0, 1.5, 2.0, 3.0):
                    for flt in ("none", "narrow", "wide", "with_on", "with_gap"):
                        add("N2", f"or{Lm}|until{U}|stop:{sn}|tgt{R}R|{flt}", "single", nb=Lm // 5, ju=slot(U), smode=sm,
                            stop_k=sk, R=R, filt=flt)
    # N3 prior levels
    for lv in ("pd", "on", "pc"):
        for act, an in ((0, "breakout"), (1, "fade"), (2, "failed")):
            for U in ("11:00", "13:00", "15:00"):
                for sk in (0.1, 0.2, 0.3):
                    for R in (0.0, 1.0, 2.0):
                        add("N3", f"{lv}|{an}|until{U}|stop{sk}|tgt{R}R", "single", lv=lv, act=act, ju=slot(U), stop_k=sk, R=R)
    # N4 VWAP
    for T0 in ("10:00", "10:30", "11:00"):
        for U in ("13:00", "15:00"):
            for N in (3, 6, 12):
                for sk in (0.10, 0.15, 0.25):
                    for R in (0.0, 1.0, 2.0, 3.0):
                        add("N4", f"pull|from{T0}|until{U}|n{N}|stop{sk}|tgt{R}R", "single", sub="pull", j0=slot(T0),
                            ju=slot(U), N=N, stop_k=sk, R=R)
    for b in (0.3, 0.4, 0.5, 0.7):
        for sk in (0.15, 0.25, 0.35):
            for T0 in ("10:00", "10:30", "11:00"):
                for U in ("13:00", "15:30"):
                    add("N4", f"band|b{b}|stop{sk}|from{T0}|until{U}", "single", sub="band", b=b, stop_k=sk,
                        jdec0=cslot(T0), jdec1=slot(U) - 2)
    # N5 bar patterns
    trigs = [(0, f"run{N}", float(N), 0.0) for N in (3, 4, 5, 6)] + [(1, f"rsi2_{x}", float(x), 0.0) for x in (5, 10)]
    trigs += [(2, f"move{M}b_{k}", float(M), k) for M in (3, 6, 12) for k in (0.2, 0.3, 0.4)]
    for tg, tn, p1, p2 in trigs:
        for fade in (True, False):
            for T0 in ("09:45", "10:00", "11:00"):
                for U in ("12:00", "15:00"):
                    for hold in (3, 6, 12):
                        for sk in (0.15, 0.25):
                            add("N5", f"{tn}|{'fade' if fade else 'follow'}|from{T0}|until{U}|hold{hold}|stop{sk}", "single",
                                trig=tg, p1=p1, p2=p2, fade=fade, jdec0=cslot(T0), jdec1=slot(U) - 2, hold=hold, stop_k=sk)
    # N6 overnight structure
    for rn, (a, b) in (("18-02", ("18:00", "02:00")), ("20-02", ("20:00", "02:00")), ("18-03", ("18:00", "03:00"))):
        for U in ("06:00", "08:00"):
            for X in ("08:30", "09:30"):
                for sm, sn, sk in ((0, "edge", 0.0), (2, "0.15adr", 0.15), (2, "0.25adr", 0.25)):
                    for R in (0.0, 1.0, 2.0):
                        for brk in (True, False):
                            add("N6", f"asia{rn}|{'breakout' if brk else 'fade'}|until{U}|exit{X}|stop:{sn}|tgt{R}R", "single",
                                sub="asia", ra=slot(a), rb=slot(b), ju=slot(U), jx=slot(X), brk=brk, smode=sm, stop_k=sk, R=R)
    for q in (0.03, 0.06, 0.10):
        for mom in (True, False):
            for X in ("09:00", "09:30", "10:00", "11:00"):
                for sk in (0.10, 0.20):
                    add("N6", f"0830bar|q{q}|{'follow' if mom else 'fade'}|exit{X}|stop{sk}", "single", sub="0830", q=q,
                        mom=mom, jx=slot(X), stop=sk)
    # N7 calendar and events
    wins = (("18:10-09:30", "18:10", "09:30"), ("09:30-16:00", "09:30", "16:00"), ("09:30-12:00", "09:30", "12:00"),
            ("12:00-16:00", "12:00", "16:00"), ("14:00-16:00", "14:00", "16:00"), ("15:00-16:00", "15:00", "16:00"))
    for ev in EVENTS:
        for wn, a, b in wins:
            for sd in (1, -1):
                for st in (0.0, 0.5):
                    add("N7", f"{ev}|{wn}|{'long' if sd == 1 else 'short'}|stop{st}", "window", ev=ev, jin=slot(a),
                        jout=slot(b), sd=sd, stop=st)
    # N8 NQ against the S&P 500 futures
    for T in N8_TIMES:
        for q in (0.05, 0.1, 0.2):
            for mom in (True, False):
                for X in dict.fromkeys((_after(T, 60), "16:00")):     # 15:00 + 60 min is 16:00: one exit
                    for st in (0.0, 0.25):
                        add("N8", f"T:{T}|q{q}|{'follow' if mom else 'fade'}|X:{X}|stop{st}", "single", T=T, q=q, mom=mom,
                            jd=slot(T), jx=slot(X), stop=st)
    # N9 afternoon range
    for rn, (a, b) in (("11:30-13:30", ("11:30", "13:30")), ("12:00-13:30", ("12:00", "13:30")),
                       ("12:00-14:00", ("12:00", "14:00")), ("13:00-14:00", ("13:00", "14:00"))):
        for U in ("15:00", "15:30"):
            for sm, sn, sk in ((0, "edge", 0.0), (1, "mid", 0.0), (2, "0.1adr", 0.1), (2, "0.2adr", 0.2)):
                for R in (0.0, 1.0, 2.0):
                    for brk in (True, False):
                        add("N9", f"{rn}|{'breakout' if brk else 'fade'}|until{U}|stop:{sn}|tgt{R}R", "single",
                            ra=slot(a), rb=slot(b), ju=slot(U), brk=brk, smode=sm, stop_k=sk, R=R)
    # N10 the overnight trade's timing (as built: 18:10 -> 09:30, stop 0.5, no target)
    ent = ("18:10", "19:00", "20:00", "22:00", "00:00", "02:00", "03:00", "06:00")
    exi = ("02:00", "03:00", "06:00", "08:30", "09:30", "10:00", "11:00", "16:00")
    for a in ent:
        for b in exi:
            if slot(b) <= slot(a):
                continue
            for sk in (0.5, 0.35, 0.75, 1.0, 0.0):
                for R in ((0.0,) if sk == 0.0 else (0.0, 1.0, 2.0)):
                    add("N10", f"in{a}|out{b}|stop{sk}|tgt{R}R", "single", je=slot(a), jx=slot(b), stop_k=sk, R=R)
    # N11 the IB (as built: 60 min, until 13:00, the drive's side, 0.25 ADR stop, 0.5 ADR target)
    for Lm in (30, 45, 60, 90):
        for U in ("12:00", "13:00", "15:00"):
            for sdn in ("drive", "both", "against"):
                for sm, sn, sk in ((0, "0.25adr", 0.25), (0, "0.15adr", 0.15), (0, "0.35adr", 0.35), (1, "other", 0.0), (2, "mid", 0.0)):
                    for tk in (0.5, 0.35, 0.75, 1.0, 0.0):
                        add("N11", f"ib{Lm}|until{U}|{sdn}|stop:{sn}|tgt{tk}", "single", nb=Lm // 5, ju=slot(U), sdn=sdn,
                            smode=sm, stop_k=sk, tgt_k=tk)
    # N12 the drive and pyramid (as built: 09:35, k 0.05, stop 0.35, add 0.15, trail 0.25)
    for T in ("09:35", "09:40", "09:45", "10:00"):
        for kk in (0.05, 0.10):
            for sk in (0.35, 0.25, 0.50):
                for ak in (0.15, 0.0, 0.10, 0.25):
                    for tk in (0.25, 0.35, 0.50, 0.0):
                        add("N12", f"at{T}|k{kk}|stop{sk}|add{ak}|trail{tk}", "single", jd=slot(T), k=kk, stop_k=sk, add_k=ak, trail_k=tk)
    # N13 the ORB leg (as built: 5 min, f 0.05, stop 0.10, 10R)
    for Lm in (5, 10, 15):
        for f in (0.0, 0.05, 0.10, 0.15):
            for sk in (0.05, 0.10, 0.15, 0.20):
                for R in (5.0, 10.0, 20.0, 0.0):
                    add("N13", f"or{Lm}|f{f}|stop{sk}|tgt{R}R", "single", nb=Lm // 5, f=f, stop_k=sk, R=R)
    ids = [c["id"] for c in out]
    assert len(ids) == len(set(ids)), ("duplicate configuration ids", sorted({x for x in ids if ids.count(x) > 1})[:8])
    return out


AS_BUILT = {"N10": "N10|in18:10|out09:30|stop0.5|tgt0.0R", "N11": "N11|ib60|until13:00|drive|stop:0.25adr|tgt0.5",
            "N12": "N12|at09:35|k0.05|stop0.35|add0.15|trail0.25", "N13": "N13|or5|f0.05|stop0.1|tgt10.0R"}


# ------------------------------------------------------------------------------------------------ one configuration
def signal(I, key, fn):
    if key not in I.cache:
        I.cache[key] = fn()
    return I.cache[key]


def run(I, c, flip=False, all_days=False):
    """One configuration on every session: research7's result arrays (gross points, round turns, slippage fills,
    side, entry slot, entry price). flip: every trade's opposite side. all_days (N7): the window on every session."""
    D = I.D
    n = D.n
    r = R7.pack(n)
    r["es"] = np.full(n, -1, np.int64)
    r["ep"] = np.full(n, NAN)
    a = (D.O, D.H, D.L, D.C)
    out = (r["g"], r["rt"], r["sf"], r["side"], r["es"], r["ep"])
    f = c["fam"]
    A = D.adr
    if f == "N1":
        ref = {"pc": I.pc, "go": I.go, "ro": I.ro}[c["ref"]]
        x = signal(I, ("N1", c["ref"], c["T"]), lambda: (D.C[:, c["jd"] - 1] - ref) / A)
        k_sig(*a, A, x, c["q"], c["mom"], c["jd"], c["jx"], c["stop"], flip, *out)
    elif f == "N2":
        allow = signal(I, ("N2", c["nb"], c["filt"]), lambda: n2_allow(I, c["nb"], c["filt"]))
        k_range(*a, A, RTH0, RTH0 + c["nb"], c["ju"], RTH1, True, c["smode"], c["stop_k"], c["R"], allow, True, flip, *out)
    elif f == "N3":
        up, dn = {"pd": (I.prh, I.prl), "on": (I.onh, I.onl), "pc": (I.pc, I.pc)}[c["lv"]]
        k_lvl(*a, A, up, dn, c["act"], c["ju"], c["stop_k"], c["R"], flip, *out)
    elif f == "N4":
        if c["sub"] == "pull":
            k_vwpull(*a, D.VW, A, c["j0"], c["ju"], c["N"], c["stop_k"], c["R"], flip, *out)
        else:
            k_vwband(*a, D.VW, A, c["jdec0"], c["jdec1"], c["b"], c["stop_k"], flip, *out)
    elif f == "N5":
        k_bars(*a, A, I.rsi2, c["trig"], c["p1"], c["p2"], c["fade"], c["jdec0"], c["jdec1"], c["hold"], c["stop_k"], flip, *out)
    elif f == "N6":
        if c["sub"] == "asia":
            k_range(*a, A, c["ra"], c["rb"], c["ju"], c["jx"], c["brk"], c["smode"], c["stop_k"], c["R"],
                    np.full(n, 2, np.int64), False, flip, *out)
        else:
            x = signal(I, ("N6b",), lambda: (D.C[:, slot("08:30")] - D.O[:, slot("08:30")]) / A)
            k_sig(*a, A, x, c["q"], c["mom"], slot("08:35"), c["jx"], c["stop"], flip, *out)
    elif f == "N7":
        ev = np.ones(n, bool) if all_days else I.ev[c["ev"]]
        sd = np.full(n, -c["sd"] if flip else c["sd"], np.int64)
        R7.k_window(*a, A, ev, sd, c["jin"], c["jout"], c["stop"], *out)
    elif f == "N8":
        x = signal(I, ("N8", c["T"]), lambda: n8_rs(I, c["T"]))
        k_sig(*a, A, x, c["q"], c["mom"], c["jd"], c["jx"], c["stop"], flip, *out)
    elif f == "N9":
        k_range(*a, A, c["ra"], c["rb"], c["ju"], RTH1, c["brk"], c["smode"], c["stop_k"], c["R"],
                np.full(n, 2, np.int64), True, flip, *out)
    elif f == "N10":
        k_on(*a, I.on_side, A, c["je"], c["jx"], c["stop_k"], c["R"], flip, *out)
    elif f == "N11":
        only = {"drive": I.od_side, "both": np.zeros(n, np.int64), "against": -I.od_side}[c["sdn"]]
        k_ib(*a, A, only, c["nb"], c["ju"], c["smode"], c["stop_k"], c["tgt_k"], flip, *out)
    elif f == "N12":
        k_drive(*a, A, c["jd"], c["k"], c["stop_k"], c["add_k"], c["trail_k"], flip, *out)
    elif f == "N13":
        k_orb(*a, A, c["nb"], c["f"], c["stop_k"], c["R"], flip, *out)
    return r


def n2_allow(I, nb, filt):
    D = I.D
    n = D.n
    if filt == "none":
        return np.full(n, 2, np.int64)
    if filt in ("narrow", "wide"):
        with np.errstate(invalid="ignore"), __import__("warnings").catch_warnings():
            __import__("warnings").simplefilter("ignore", RuntimeWarning)
            w = np.nanmax(D.H[:, RTH0:RTH0 + nb], 1) - np.nanmin(D.L[:, RTH0:RTH0 + nb], 1)
            m = (w <= 0.25 * D.adr) if filt == "narrow" else (w > 0.25 * D.adr)
        return np.where(m, 2, 0).astype(np.int64)
    if filt == "with_on":
        return I.on_side.copy()
    gap = np.sign(np.where(np.isfinite(I.pc) & np.isfinite(I.ro), I.ro - I.pc, 0.0))
    return gap.astype(np.int64)


def n8_rs(I, T):
    D = I.D
    j = slot(T) - 1
    nq0, nqT = D.O[:, RTH0], D.C[:, j]
    with np.errstate(invalid="ignore", divide="ignore"):
        return ((nqT / nq0) - (I.esT[T] / I.es0)) / (D.adr / nq0)


# ------------------------------------------------------------------------------------------------ the measure
def series(D, r, slip=SLIP1):
    """Net ADR per session (0 without a trade), net points, trade mask."""
    return R7.net_adr(r, D.adr, slip), R7.net_pts(r, slip), r["rt"] > 0


def summ(D, x, pts, tr, mask):
    """research7.stats' figures from the per-session series."""
    m = mask & np.isfinite(D.adr)
    xs, ps, ts = x[m], pts[m], tr[m]
    N = len(xs)
    sd = xs.std(ddof=1) if N > 1 else 0.0
    t = xs.mean() / sd * math.sqrt(N) if sd > 0 else 0.0
    nt = int(ts.sum())
    yrs = D.year[m]
    return dict(sessions=N, trades=nt, net_adr=float(xs.sum()), t=float(t),
                per_trade_adr=float(xs[ts].mean()) if nt else 0.0, per_trade_pts=float(ps[ts].mean()) if nt else 0.0,
                win=float((xs[ts] > 0).mean()) if nt else 0.0, usd_1mnq=float(ps.sum() * PV),
                by_year={int(y): float(xs[yrs == y].sum()) for y in np.unique(yrs)})


# ------------------------------------------------------------------------------------------------ independent recomputation
def py_manage(O, H, L, C, i, s, E0, stop, tgt, j0, jx, emode):
    """Written apart from research7._manage: one position from slot j0, exit at slot jx's open. -> (price, how)."""
    last = None
    for j in range(j0, jx):
        o = O[i, j]
        if o != o:
            continue
        last = j
        h, lo = H[i, j], L[i, j]
        st = (stop == stop) and ((lo <= stop) if s > 0 else (h >= stop))
        tg = (tgt == tgt) and ((h >= tgt + TK) if s > 0 else (lo <= tgt - TK)) and not (emode == 1 and j == j0)
        if st:
            if emode == 1 and j == j0:
                return stop, "stop"
            beyond = (o <= stop) if s > 0 else (o >= stop)
            return (o if beyond else stop), "stop"
        if tg:
            return tgt, "target"
    for j in range(jx, NS):
        if O[i, j] == O[i, j]:
            return O[i, j], "time"
    return (C[i, last], "end") if last is not None else (E0, "end")


def py_bars(O, i, j0, j1):
    return [j for j in range(j0, j1 + 1) if O[i, j] == O[i, j]]


def py_stops(O, H, L, i, buy, sell, j0, j1):
    for j in py_bars(O, i, j0, j1):
        o = O[i, j]
        if buy == buy and o >= buy:
            return 1, j, o
        if sell == sell and o <= sell:
            return -1, j, o
        up_, dn_ = buy == buy and H[i, j] >= buy, sell == sell and L[i, j] <= sell
        if up_ and dn_:
            return 0, None, None
        if up_:
            return 1, j, buy
        if dn_:
            return -1, j, sell
    return 0, None, None


def py_limits(O, H, L, i, sell_at, buy_at, j0, j1):
    for j in py_bars(O, i, j0, j1):
        su = sell_at == sell_at and H[i, j] >= sell_at + TK
        bd = buy_at == buy_at and L[i, j] <= buy_at - TK
        if su and bd:
            return 0, None, None
        if su:
            return -1, j, sell_at
        if bd:
            return 1, j, buy_at
    return 0, None, None


def py_run(I, c):
    """Each family's rule written out again in plain Python from the bars (signals and fills): (g, rt, sf) per session."""
    D = I.D
    O, H, L, C, A = D.O, D.H, D.L, D.C, D.adr
    n = D.n
    g, rt, sf = np.zeros(n), np.zeros(n), np.zeros(n)

    def book(i, s, E0, stop, tgt, j0, jx, emode, eslip):
        px, how = py_manage(O, H, L, C, i, s, E0, stop, tgt, j0, jx, emode)
        g[i] += (px - E0) * s
        rt[i] += 1
        sf[i] += eslip + (0 if how == "target" else 1)

    def nxt(i, j, within):
        b = py_bars(O, i, j, NS - 1)
        return b[0] if b and b[0] <= j + within else None

    f = c["fam"]
    for i in range(n):
        a = A[i]
        if a != a:
            continue
        if f in ("N1", "N8") or (f == "N6" and c["sub"] == "0830"):
            jd = c["jd"] if f != "N6" else slot("08:35")
            if f == "N1":
                if c["ref"] == "pc":
                    ref = D.rc[I.prev[i]] + D.cum[i] - D.cum[I.prev[i]] if I.prev[i] >= 0 else NAN
                elif c["ref"] == "go":
                    fb = py_bars(O, i, 0, 2)
                    ref = O[i, fb[0]] if fb else NAN
                else:
                    ref = O[i, RTH0]
                v = (C[i, jd - 1] - ref) / a
            elif f == "N8":
                t0 = int(D.days[i]) * 1440
                es0 = ES_PY.get(t0 + 570, (NAN, NAN))[0]
                Tm = t0 + _mins(c["T"])
                esT = NAN
                for back in range(1, 6):
                    if Tm - back in ES_PY:
                        esT = ES_PY[Tm - back][1]
                        break
                v = ((C[i, jd - 1] / O[i, RTH0]) - (esT / es0)) / (a / O[i, RTH0])
            else:
                v = (C[i, slot("08:30")] - O[i, slot("08:30")]) / a
            if v != v or v == 0 or abs(v) < c["q"]:
                continue
            s = (1 if v > 0 else -1) * (1 if c["mom"] else -1)
            j0 = nxt(i, jd, 2)
            if j0 is None or j0 >= c["jx"]:
                continue
            E0 = O[i, j0]
            book(i, s, E0, E0 - s * c["stop"] * a if c["stop"] > 0 else NAN, NAN, j0, c["jx"], 0, 1)
        elif f in ("N2", "N9") or (f == "N6" and c["sub"] == "asia"):
            if f == "N2":
                ra, rb, ju, jx, brk, need_all = RTH0, RTH0 + c["nb"], c["ju"], RTH1, True, True
                filt = c["filt"]
                hi_, lo_ = np.nanmax(H[i, ra:rb]) if np.isfinite(O[i, ra:rb]).any() else NAN, np.nanmin(L[i, ra:rb]) if np.isfinite(O[i, ra:rb]).any() else NAN
                if filt == "none":
                    allow = 2
                elif filt == "narrow":
                    allow = 2 if (hi_ - lo_) <= 0.25 * a else 0
                elif filt == "wide":
                    allow = 2 if (hi_ - lo_) > 0.25 * a else 0
                elif filt == "with_on":
                    allow = int(D.on_side[i])
                else:
                    pcv = D.rc[I.prev[i]] + D.cum[i] - D.cum[I.prev[i]] if I.prev[i] >= 0 else NAN
                    gp = O[i, RTH0] - pcv
                    allow = 0 if (gp != gp or gp == 0) else (1 if gp > 0 else -1)
            elif f == "N9":
                ra, rb, ju, jx, brk, need_all, allow = c["ra"], c["rb"], c["ju"], RTH1, c["brk"], True, 2
            else:
                ra, rb, ju, jx, brk, need_all, allow = c["ra"], c["rb"], c["ju"], c["jx"], c["brk"], False, 2
            if allow == 0:
                continue
            present = py_bars(O, i, ra, rb - 1)
            if not present or (need_all and len(present) < rb - ra) or (not need_all and len(present) < 0.75 * (rb - ra)):
                continue
            hi = max(H[i, j] for j in present)
            lo = min(L[i, j] for j in present)
            if brk:
                s, j, px = py_stops(O, H, L, i, hi + TK if allow != -1 else NAN, lo - TK if allow != 1 else NAN, rb, ju - 1)
                eslip = 1
            else:
                s, j, px = py_limits(O, H, L, i, hi if allow != 1 else NAN, lo if allow != -1 else NAN, rb, ju - 1)
                eslip = 0
            if s == 0:
                continue
            if c["smode"] == 0:
                dist = ((px - (lo - TK)) if s == 1 else ((hi + TK) - px)) if brk else hi - lo
            elif c["smode"] == 1:
                dist = ((px - (hi + lo) / 2) * s) if brk else (hi - lo) / 2
            else:
                dist = c["stop_k"] * a
            if dist < TK:
                continue
            book(i, s, px, px - s * dist, px + s * c["R"] * dist if c["R"] > 0 else NAN, j, jx, 1, eslip)
        elif f == "N3":
            op = O[i, RTH0]
            if op != op:
                continue
            k = I.prev[i]
            if c["lv"] == "pd":
                up = D.rh[k] + D.cum[i] - D.cum[k] if k >= 0 else NAN
                dn = D.rl[k] + D.cum[i] - D.cum[k] if k >= 0 else NAN
            elif c["lv"] == "pc":
                up = dn = (D.rc[k] + D.cum[i] - D.cum[k]) if k >= 0 else NAN
            else:
                ob = py_bars(O, i, 0, RTH0 - 1)
                up = max(H[i, j] for j in ob) if len(ob) >= 150 else NAN
                dn = min(L[i, j] for j in ob) if len(ob) >= 150 else NAN
            u = up if (up == up and op < up) else NAN
            d = dn if (dn == dn and op > dn) else NAN
            if u != u and d != d:
                continue
            if c["act"] == 0:
                s, j, px = py_stops(O, H, L, i, u + TK, d - TK, RTH0, c["ju"] - 1)
                emode, eslip = 1, 1
            elif c["act"] == 1:
                s, j, px = py_limits(O, H, L, i, u, d, RTH0, c["ju"] - 1)
                emode, eslip = 1, 0
            else:
                s, j, px, emode, eslip = 0, None, None, 0, 1
                bu = bd = None
                for jj in py_bars(O, i, RTH0, c["ju"] - 2):
                    if bu is not None and jj > bu and C[i, jj] < u:
                        s = -1
                    elif bd is not None and jj > bd and C[i, jj] > d:
                        s = 1
                    if s:
                        j = nxt(i, jj + 1, 2)
                        if j is None or j > c["ju"] - 1:
                            s = 0
                        else:
                            px = O[i, j]
                        break
                    if bu is None and u == u and H[i, jj] > u:
                        bu = jj
                    if bd is None and d == d and L[i, jj] < d:
                        bd = jj
            if not s:
                continue
            dist = c["stop_k"] * a
            book(i, s, px, px - s * dist, px + s * c["R"] * dist if c["R"] > 0 else NAN, j, RTH1, emode, eslip)
        elif f == "N4" and c["sub"] == "pull":
            for j in py_bars(O, i, c["j0"], c["ju"] - 1):
                if j - c["N"] < RTH0:
                    continue
                prior = list(range(j - c["N"], j))
                if any(C[i, b] != C[i, b] or D.VW[i, b] != D.VW[i, b] for b in prior):
                    continue
                up = all(C[i, b] > D.VW[i, b] for b in prior)
                dn = all(C[i, b] < D.VW[i, b] for b in prior)
                lim = D.VW[i, j - 1]
                s = 1 if (up and L[i, j] <= lim - TK) else (-1 if (dn and H[i, j] >= lim + TK) else 0)
                if s:
                    dist = c["stop_k"] * a
                    book(i, s, lim, lim - s * dist, lim + s * c["R"] * dist if c["R"] > 0 else NAN, j, RTH1, 1, 0)
                    break
        elif f == "N4":
            for j in py_bars(O, i, c["jdec0"], c["jdec1"]):
                vw = D.VW[i, j]
                if vw != vw:
                    continue
                dev = C[i, j] - vw
                s = -1 if dev >= c["b"] * a else (1 if dev <= -c["b"] * a else 0)
                if not s:
                    continue
                j1 = nxt(i, j + 1, 2)
                if j1 is None or j1 > RTH1 - 1:
                    break
                E0 = O[i, j1]
                if (vw - E0) * s <= 0:
                    break
                book(i, s, E0, E0 - s * c["stop_k"] * a, vw, j1, RTH1, 0, 1)
                break
        elif f == "N5":
            closes = {j: C[i, j] for j in py_bars(O, i, RTH0, RTH1 - 1)}
            rsi = py_rsi2(closes)
            for j in py_bars(O, i, c["jdec0"], c["jdec1"]):
                if c["trig"] == 0:
                    N = int(c["p1"])
                    seq = list(range(j - N, j + 1))
                    if seq[0] < RTH0 or any(b not in closes for b in seq):
                        continue
                    diffs = [closes[b] - closes[b - 1] for b in seq[1:]]
                    d = 1 if all(x > 0 for x in diffs) else (-1 if all(x < 0 for x in diffs) else 0)
                elif c["trig"] == 1:
                    r_ = rsi.get(j)
                    if r_ is None:
                        continue
                    d = 1 if r_ >= 100 - c["p1"] else (-1 if r_ <= c["p1"] else 0)
                else:
                    M = int(c["p1"])
                    if j - M < RTH0 or (j - M) not in closes:
                        continue
                    mv = closes[j] - closes[j - M]
                    d = 1 if mv >= c["p2"] * a else (-1 if mv <= -c["p2"] * a else 0)
                if not d:
                    continue
                j1 = nxt(i, j + 1, 2)
                if j1 is None or j1 > RTH1 - 1:
                    break
                s = -d if c["fade"] else d
                E0 = O[i, j1]
                book(i, s, E0, E0 - s * c["stop_k"] * a, NAN, j1, min(j1 + c["hold"], RTH1), 0, 1)
                break
        elif f == "N7":
            if not I.ev[c["ev"]][i]:
                continue
            j0 = nxt(i, c["jin"], 2)
            if j0 is None or j0 > c["jout"] - 1:
                continue
            E0 = O[i, j0]
            s = c["sd"]
            book(i, s, E0, E0 - s * c["stop"] * a if c["stop"] > 0 else NAN, NAN, j0, c["jout"], 0, 1)
        elif f == "N10":
            s = int(D.on_side[i])
            if s == 0:
                continue
            b = py_bars(O, i, c["je"] - 1, NS - 1)
            if len(b) < 2 or b[1] >= c["jx"]:
                continue
            j0 = b[1]
            E0 = O[i, j0]
            sk, R = c["stop_k"], c["R"]
            book(i, s, E0, E0 - s * sk * a if sk > 0 else NAN, E0 + s * R * sk * a if (R > 0 and sk > 0) else NAN, j0, c["jx"], 0, 1)
        elif f == "N11":
            nb = c["nb"]
            if O[i, RTH0] != O[i, RTH0] or O[i, RTH0 + nb - 1] != O[i, RTH0 + nb - 1]:
                continue
            ib = py_bars(O, i, RTH0, RTH0 + nb - 1)
            hi, lo = max(H[i, j] for j in ib), min(L[i, j] for j in ib)
            dside = int(D.od_side[i])
            only = dside if c["sdn"] == "drive" else (0 if c["sdn"] == "both" else -dside)
            s, j, px = py_stops(O, H, L, i, hi + TK if only >= 0 else NAN, lo - TK if only <= 0 else NAN, RTH0 + nb, c["ju"] - 1)
            if not s:
                continue
            dist = c["stop_k"] * a if c["smode"] == 0 else (((px - (lo - TK)) if s == 1 else ((hi + TK) - px)) if c["smode"] == 1
                                                           else (px - (hi + lo) / 2) * s)
            if dist < TK:
                continue
            book(i, s, px, px - s * dist, px + s * c["tgt_k"] * a if c["tgt_k"] > 0 else NAN, j, RTH1, 1, 1)
        elif f == "N12":
            jd = c["jd"]
            if O[i, RTH0] != O[i, RTH0] or C[i, jd - 1] != C[i, jd - 1]:
                continue
            dv = (C[i, jd - 1] - O[i, RTH0]) / a
            if dv == 0 or abs(dv) < c["k"]:
                continue
            s = 1 if dv > 0 else -1
            bars = py_bars(O, i, jd, RTH1 - 1)
            if not bars:
                continue
            e1 = O[i, bars[0]]
            entries = [e1]
            stp, best, exitpx = e1 - s * c["stop_k"] * a, e1, None
            for j in bars:
                if (L[i, j] <= stp) if s == 1 else (H[i, j] >= stp):
                    exitpx = O[i, j] if ((O[i, j] <= stp) if s == 1 else (O[i, j] >= stp)) else stp
                    break
                best = max(best, H[i, j]) if s == 1 else min(best, L[i, j])
                if c["add_k"] > 0 and len(entries) == 1 and (best - e1) * s >= c["add_k"] * a:
                    lvl = e1 + s * c["add_k"] * a
                    entries.append(O[i, j] if ((O[i, j] > lvl) if s == 1 else (O[i, j] < lvl)) else lvl)
                    stp = max(stp, e1) if s == 1 else min(stp, e1)
                if c["trail_k"] > 0:
                    tr = best - s * c["trail_k"] * a
                    stp = max(stp, tr) if s == 1 else min(stp, tr)
            if exitpx is None:
                after = py_bars(O, i, RTH1, NS - 1)
                exitpx = O[i, after[0]] if after else C[i, bars[-1]]
            g[i] += sum((exitpx - e) * s for e in entries)
            rt[i] += len(entries)
            sf[i] += 2 * len(entries)
        elif f == "N13":
            nb = c["nb"]
            if any(O[i, j] != O[i, j] for j in range(RTH0, RTH0 + nb)):
                continue
            mv = C[i, RTH0 + nb - 1] - O[i, RTH0]
            if mv == 0 or abs(mv) < c["f"] * a:
                continue
            s = 1 if mv > 0 else -1
            bars = py_bars(O, i, RTH0 + nb, RTH1 - 1)
            if not bars or c["stop_k"] * a < 0.25:
                continue
            E0 = O[i, bars[0]]
            dist = c["stop_k"] * a
            book(i, s, E0, E0 - s * dist, E0 + s * c["R"] * dist if c["R"] > 0 else NAN, bars[0], RTH1, 0, 1)
    return g, rt, sf


def py_rsi2(closes):
    ks = sorted(closes)
    out, up, dn = {}, 0.0, 0.0
    for q in range(1, len(ks)):
        ch = closes[ks[q]] - closes[ks[q - 1]]
        u, d = max(ch, 0.0), max(-ch, 0.0)
        if q <= 2:
            up += u / 2
            dn += d / 2
            if q == 2:
                out[ks[q]] = 100.0 if dn == 0 else 100.0 - 100.0 / (1 + up / dn)
        else:
            up, dn = (up + u) / 2, (dn + d) / 2
            out[ks[q]] = 100.0 if dn == 0 else 100.0 - 100.0 / (1 + up / dn)
    return out


ES_PY = {}


def load_es_py(dd):
    """For the independent N8: every S&P 1-minute bar inside 09:25-16:00 as {start minute: (open, close)}."""
    z = np.load(os.path.join(dd, "SPXUSD.npz"))
    t = z["t"]
    tod = t % 1440
    keep = (tod >= 565) & (tod < 960) & (t >= 18200 * 1440)
    for tm, o, c in zip(t[keep], z["o"][keep], z["c"][keep]):
        ES_PY[int(tm)] = (float(o), float(c))


# ------------------------------------------------------------------------------------------------ the screen
class Log:
    def __init__(self, path=None):
        self.lines, self.path = [], path

    def __call__(self, s=""):
        print(s, flush=True)
        self.lines.append(s)

    def save(self):
        if self.path:
            with open(self.path, "w") as f:
                f.write("\n".join(self.lines) + "\n")


def neighbours(cid, fam_ids):
    f0 = cid.split("|")
    return [x for x in fam_ids if x != cid and len(x.split("|")) == len(f0) and sum(a != b for a, b in zip(x.split("|"), f0)) == 1]


def control(I, c, r, rng, ndraw=400, slip=SLIP1):
    """P3: the OOS net against ndraw random copies: each trade's opposite side (single), or random sessions holding the
    same window (N7). -> (observed, 95th percentile, kind)."""
    D = I.D
    m = D.oos & np.isfinite(D.adr)
    x = R7.net_adr(r, D.adr, slip)
    obs = float(x[m].sum())
    if c["kind"] == "window":
        ra = run(I, c, all_days=True)
        xa = R7.net_adr(ra, D.adr, slip)
        pool = np.flatnonzero(m & (ra["rt"] > 0))
        k = int((m & (r["rt"] > 0)).sum())
        if k == 0 or len(pool) < k:
            return obs, NAN, "random sessions"
        sims = np.array([xa[rng.choice(pool, k, replace=False)].sum() for _ in range(ndraw)])
        return obs, float(np.percentile(sims, 95)), "random sessions"
    xf = R7.net_adr(run(I, c, flip=True), D.adr, slip)
    sess = np.flatnonzero(m & (r["rt"] > 0))
    a, b = x[sess], xf[sess]
    sims = np.array([np.where(rng.random(len(sess)) < 0.5, a, b).sum() for _ in range(ndraw)])
    return obs, float(np.percentile(sims, 95)), "random sides"


def bh(p, alpha=0.10):
    """Benjamini-Hochberg step-up: which hypotheses are rejected at FDR alpha."""
    p = np.asarray(p, float)
    m = len(p)
    order = np.argsort(p)
    passed = np.zeros(m, bool)
    kmax = 0
    for rank, q in enumerate(order, 1):
        if p[q] <= alpha * rank / m:
            kmax = rank
    passed[order[:kmax]] = True
    return passed


def screen(dd, out):
    assert E.OD_K == 0.05 and COMM_RT == 1.0, "run with ONR_OD_K=0.05 (and $1.00 commission)"
    os.makedirs(out, exist_ok=True)
    log = Log(os.path.join(out, "summary.txt"))
    I = In(dd)
    D = I.D
    ok = np.isfinite(D.adr)
    cfgs = configs()
    byid = {c["id"]: c for c in cfgs}
    fam_ids = {f: [c["id"] for c in cfgs if c["fam"] == f] for f in FAMS}
    log(f"sessions {D.iso[0]} - {D.iso[-1]}; design to {R7.DESIGN_END}, OOS {R7.OOS_START} - {R7.OOS_END}; "
        f"{len(cfgs)} configurations: " + ", ".join(f"{f} {len(v)}" for f, v in fam_ids.items()))
    # ---- every configuration on the design sessions only
    X1 = np.zeros((len(cfgs), D.n), np.float32)
    design = {}
    for q, c in enumerate(cfgs):
        r = run(I, c)
        x, pts, tr = series(D, r)
        X1[q] = x
        design[c["id"]] = summ(D, x, pts, tr, D.design)
    log("design statistics done")
    # ---- the picks, fixed before any OOS number is computed
    sel = {}
    for f in FAMS:
        mn = 30 if f == "N7" else 60
        cand = [cid for cid in fam_ids[f] if design[cid]["trades"] >= mn]
        cand.sort(key=lambda cid: -design[cid]["t"])          # stable: configuration order breaks ties
        sel[f] = cand[:5]
    json.dump(sel, open(os.path.join(out, "selection.json"), "w"), indent=1)
    log("picks (best design t): " + "; ".join(f"{f} {v[0] if v else None} (t {design[v[0]]['t']:.2f})" for f, v in sel.items() if v))
    # ---- check 4: each pick recomputed by the separately written plain-Python rules, every session
    load_es_py(dd)
    for f in FAMS:
        if not sel[f]:
            continue
        c = byid[sel[f][0]]
        r = run(I, c)
        g, rt, sf = py_run(I, c)
        bad = np.flatnonzero((np.abs(g - r["g"]) > 1e-9) | (rt != r["rt"]) | (sf != r["sf"]))
        assert len(bad) == 0, (c["id"], [(D.iso[i], r["g"][i], g[i], r["rt"][i], rt[i], r["sf"][i], sf[i]) for i in bad[:5]])
    log(f"check 4: the {sum(1 for f in FAMS if sel[f])} picks equal the plain-Python rules on every session")
    # ---- the one OOS look
    rows = []
    for q, c in enumerate(cfgs):
        r = run(I, c)
        x, pts, tr = series(D, r)
        x2 = R7.net_adr(r, D.adr, 2 * SLIP1)
        o = summ(D, x, pts, tr, D.oos)
        o2 = summ(D, x2, pts, tr, D.oos)
        d = design[c["id"]]
        rows.append(dict(id=c["id"], family=c["fam"], design_trades=d["trades"], design_t=round(d["t"], 3),
                         design_per_trade_adr=round(d["per_trade_adr"], 5), design_win=round(d["win"], 4),
                         design_net_adr=round(d["net_adr"], 3), oos_trades=o["trades"], oos_t=round(o["t"], 3),
                         oos_per_trade_adr=round(o["per_trade_adr"], 5), oos_win=round(o["win"], 4),
                         oos_net_adr=round(o["net_adr"], 3), oos_net_adr_2tick=round(o2["net_adr"], 3),
                         oos_usd_1mnq=round(o["usd_1mnq"], 2),
                         **{f"oos_{y}": round(o["by_year"].get(y, 0.0), 3) for y in (2023, 2024, 2025, 2026)}))
    with open(os.path.join(out, "all_configs.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    rowby = {r_["id"]: r_ for r_ in rows}
    # the book's legs (strict, 1 tick) for reference
    refs = R7.book_legs(D, strict=True)
    rx = {k: R7.net_adr(v, D.adr) for k, v in refs.items()}
    f1 = R7.pack(D.n)
    f1["es"], f1["ep"] = np.full(D.n, -1, np.int64), np.full(D.n, NAN)
    R7.k_f1(D.O, D.H, D.L, D.C, D.adr, 1, 1, 10.0, 0.05, False, f1["g"], f1["rt"], f1["sf"], f1["side"], f1["es"], f1["ep"])
    rx["F1"] = R7.net_adr(f1, D.adr)
    book = rx["book_overnight"] + rx["book_pyramid"] + rx["book_ib"]
    for k, v in list(rx.items()) + [("book (3 legs)", book)]:
        tr = (v != 0)
        o = summ(D, v, v * 0, tr, D.oos)
        log(f"reference {k}: OOS t {o['t']:.2f}, net {o['net_adr']:.2f} ADR")
    # ---- decisions
    rng = np.random.default_rng(SEED)
    allsr = X1[:, D.design & ok].astype(float)
    allsr = allsr.mean(1) / np.maximum(allsr.std(1, ddof=1), 1e-12)
    dec = []
    for f in FAMS:
        if not sel[f]:
            dec.append(dict(family=f, pick="(none with enough trades)"))
            continue
        cid = sel[f][0]
        c = byid[cid]
        r = run(I, c)
        x = R7.net_adr(r, D.adr)
        row = rowby[cid]
        yrs = [row[f"oos_{y}"] for y in (2023, 2024, 2025, 2026)]
        famidx = [q for q, x_ in enumerate(cfgs) if x_["fam"] == f]
        Mf = X1[famidx][:, ok].astype(float)
        pbo = R7.pbo_cscv(Mf) if len(famidx) > 2 else (NAN, NAN)
        xd = x[D.design & ok]
        dsr_f = R7.deflated_sharpe(xd, allsr[famidx])
        dsr_r = R7.deflated_sharpe(xd, allsr)
        nb = neighbours(cid, fam_ids[f])
        nb_t = float(np.median([design[z]["t"] for z in nb])) if nb else NAN
        d0 = dict(family=f, pick=cid, design_trades=row["design_trades"], design_t=row["design_t"], oos_trades=row["oos_trades"],
                  oos_t=row["oos_t"], oos_net_adr=row["oos_net_adr"], oos_usd_1mnq=row["oos_usd_1mnq"],
                  oos_2023=yrs[0], oos_2024=yrs[1], oos_2025=yrs[2], oos_2026=yrs[3], oos_net_2tick=row["oos_net_adr_2tick"],
                  pbo=round(pbo[0], 3), dsr_family=round(dsr_f[0], 3), dsr_round=round(dsr_r[0], 3),
                  neighbours_median_design_t=round(nb_t, 2), corr_book_oos=round(float(np.corrcoef(x[D.oos & ok], book[D.oos & ok])[0, 1]), 3))
        if f in REPLACE:
            base = rx[REPLACE[f]]
            if cid == AS_BUILT[f]:
                d0.update(kind="replacement", verdict="the leg as built is the best on 2019-22", p_one=1.0, PASS=False)
            else:
                m = D.oos & ok
                dd_ = (x - base)[m]
                tq = float(dd_.mean() / dd_.std(ddof=1) * math.sqrt(len(dd_))) if dd_.std(ddof=1) > 0 else 0.0
                yr = D.year[m]
                ydiff = [float(dd_[yr == y].sum()) for y in (2023, 2024, 2025, 2026)]
                x2 = R7.net_adr(r, D.adr, 2 * SLIP1)
                base2 = R7.net_adr(refs[REPLACE[f]] if REPLACE[f] in refs else f1, D.adr, 2 * SLIP1)
                diff2 = float((x2 - base2)[m].sum())
                q1, q2, q3, q4 = tq >= 2.0, sum(v > 0 for v in ydiff) >= 3, diff2 > 0, row["oos_trades"] >= 30
                d0.update(kind="replacement", paired_t=round(tq, 2), diff_2023=round(ydiff[0], 2), diff_2024=round(ydiff[1], 2),
                          diff_2025=round(ydiff[2], 2), diff_2026=round(ydiff[3], 2), diff_2tick=round(diff2, 2),
                          Q1=q1, Q2=q2, Q3=q3, Q4=q4, PASS=bool(q1 and q2 and q3 and q4), p_one=1 - ND.cdf(tq), verdict="")
        else:
            ctl = control(I, c, r, rng)
            p1, p2 = row["oos_t"] >= 2.0, sum(v > 0 for v in yrs) >= 3
            p3 = bool(np.isfinite(ctl[1]) and ctl[0] > ctl[1])
            p4, p5 = row["oos_net_adr_2tick"] > 0, row["oos_trades"] >= 30
            d0.update(kind="addition", control=ctl[2], control_p95=round(ctl[1], 3), P1=p1, P2=p2, P3=p3, P4=p4, P5=p5,
                      PASS=bool(p1 and p2 and p3 and p4 and p5), p_one=1 - ND.cdf(row["oos_t"]), verdict="")
        dec.append(d0)
    bh_pass = bh([d_.get("p_one", 1.0) for d_ in dec])
    for d_, b_ in zip(dec, bh_pass):
        d_["bh10"] = bool(b_)
        if not d_.get("verdict"):
            d_["verdict"] = ("SURVIVOR" + (" (strong: passes Benjamini-Hochberg)" if b_ else "")) if d_.get("PASS") else "fails"
        log(f"{d_['family']}: {d_.get('pick')} | design t {d_.get('design_t')} | OOS t {d_.get('oos_t')}, {d_.get('oos_trades')} trades, "
            f"years {[d_.get('oos_2023'), d_.get('oos_2024'), d_.get('oos_2025'), d_.get('oos_2026')]}, 2-tick {d_.get('oos_net_2tick')}"
            + (f", paired t {d_.get('paired_t')}, diff years {[d_.get('diff_2023'), d_.get('diff_2024'), d_.get('diff_2025'), d_.get('diff_2026')]}"
               if d_.get("kind") == "replacement" and "paired_t" in d_ else "")
            + (f", control {d_.get('control_p95')}" if d_.get("kind") == "addition" else "")
            + f" | PBO {d_.get('pbo')} DSR {d_.get('dsr_family')} | -> {d_['verdict']}")
    keys = []
    for d_ in dec:
        keys += [k for k in d_ if k not in keys]
    with open(os.path.join(out, "decisions.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, lineterminator="\n")
        w.writeheader()
        for d_ in dec:
            w.writerow(d_)
    pbo_all = R7.pbo_cscv(X1[:, ok].astype(float))
    log(f"PBO over all {len(cfgs)} configurations: {pbo_all[0]:.3f}")
    log("survivors: " + (", ".join(d_["pick"] for d_ in dec if d_.get("PASS")) or "none"))
    log.save()
    return dec


# ------------------------------------------------------------------------------------------------ self-tests
def unit_tests():
    def grid(rows):
        a = np.full((1, NS), NAN)
        O, H, L, C = a.copy(), a.copy(), a.copy(), a.copy()
        for j, (o, h, l_, c) in rows.items():
            O[0, j], H[0, j], L[0, j], C[0, j] = o, h, l_, c
        return O, H, L, C
    O, H, L, C = grid({200: (102, 103, 101.5, 102.5)})
    assert _stop_gap(O, H, L, 0, 101.25, 99.75, 200, 210) == (1, 200, 102.0)            # opened above the buy stop: the open
    O, H, L, C = grid({200: (100, 101.25, 98.5, 100)})
    assert _stop_gap(O, H, L, 0, 101.25, 98.75, 200, 210)[0] == 0                       # both touched, no gap: no trade
    O, H, L, C = grid({200: (101.5, 101.75, 98.0, 99)})
    assert _stop_gap(O, H, L, 0, 101.25, 98.75, 200, 210) == (1, 200, 101.5)            # opened beyond one, touched both: the open
    O, H, L, C = grid({200: (100, 100.5, 99.0, 100), 201: (100, 101.5, 99.5, 101)})
    assert _stop_gap(O, H, L, 0, 101.25, 98.75, 200, 210) == (1, 201, 101.25)           # touched: the level
    # _book: stop, target with a tick through, time exit, costs
    O, H, L, C = grid({190: (100, 101, 99.5, 100.5), 191: (100.5, 104.25, 100, 104), 264: (104, 104, 104, 104)})
    r = R7.pack(1)
    es, ep = np.full(1, -1, np.int64), np.full(1, NAN)
    _book(O, H, L, C, 0, 1, 100.0, 98.0, 104.0, 190, 264, 0, 1, r["g"], r["rt"], r["sf"], r["side"], es, ep)
    assert r["g"][0] == 4.0 and r["sf"][0] == 1 and r["rt"][0] == 1                     # target: no exit slippage
    # the two trade managers agree on random paths
    rng = np.random.default_rng(1)
    for _ in range(3000):
        base = 100 + np.cumsum(rng.normal(0, 1, NS))
        o = base + rng.normal(0, 0.3, NS)
        c = base + rng.normal(0, 0.3, NS)
        h = np.maximum(o, c) + rng.uniform(0, 1, NS)
        l_ = np.minimum(o, c) - rng.uniform(0, 1, NS)
        miss = rng.random(NS) < 0.1
        for a_ in (o, h, l_, c):
            a_[miss] = NAN
        O, H, L, C = o[None], h[None], l_[None], c[None]
        j0 = int(rng.integers(0, 200))
        if np.isnan(O[0, j0]):
            continue
        s = int(rng.choice([-1, 1]))
        E0 = O[0, j0]
        stop = E0 - s * rng.uniform(0.5, 5) if rng.random() < 0.8 else NAN
        tgt = E0 + s * rng.uniform(0.5, 8) if rng.random() < 0.7 else NAN
        jx = int(rng.integers(j0 + 1, NS + 1))
        em = int(rng.integers(0, 2))
        a1 = _manage(O, H, L, C, 0, s, E0, stop, tgt, j0, jx, em, 0)
        a2 = py_manage(O, H, L, C, 0, s, E0, stop, tgt, j0, jx, em)
        assert abs(a1[0] - a2[0]) < 1e-12 and {0: "time", 1: "stop", 2: "target", 3: "end"}[a1[1]] == a2[1], (a1, a2)
    print("fill unit tests: OK (and research7._manage = the plain-Python manager on 3,000 random paths)", flush=True)


def parity(I):
    """Check 1: the as-built configurations of N10-N13 equal research7's strict book legs and round 7's F1."""
    D = I.D
    byid = {c["id"]: c for c in configs()}
    refs = R7.book_legs(D, strict=True)
    f1 = R7.pack(D.n)
    f1["es"], f1["ep"] = np.full(D.n, -1, np.int64), np.full(D.n, NAN)
    R7.k_f1(D.O, D.H, D.L, D.C, D.adr, 1, 1, 10.0, 0.05, False, f1["g"], f1["rt"], f1["sf"], f1["side"], f1["es"], f1["ep"])
    refs["F1"] = f1
    for fam, leg in REPLACE.items():
        r = run(I, byid[AS_BUILT[fam]])
        ref = refs[leg]
        bad = np.flatnonzero((np.abs(r["g"] - ref["g"]) > 1e-9) | (r["rt"] != ref["rt"]) | (r["sf"] != ref["sf"]))
        assert len(bad) == 0, (fam, [(D.iso[i], r["g"][i], ref["g"][i], r["rt"][i], ref["rt"][i]) for i in bad[:5]])
        print(f"parity {fam} as built = {leg}: {int((ref['rt'] > 0).sum())} trades identical on every session", flush=True)


def lookahead(dd, I):
    """Check 3: research7's 7 cuts; every configuration rerun on the cut data; every entry before a cut, in either run,
    identical in both (slot, side, price)."""
    D = I.D
    cfgs = configs()
    full = {c["id"]: run(I, c) for c in cfgs}
    cuts = [("2020-06-15", "11:00"), ("2021-03-10", "14:00"), ("2022-05-12", "10:15"), ("2023-08-01", "12:30"),
            ("2024-11-06", "15:10"), ("2026-04-07", "09:50"), ("2025-04-09", "03:40")]
    checked = 0
    for day, hm in cuts:
        i = int(np.searchsorted(D.iso, day))
        assert D.iso[i] == day
        js = slot(hm)
        cut_t = int(D.days[i]) * 1440 - 360 + js * 5
        It = In(dd, cut_t)
        Dt = It.D
        assert Dt.iso[-1] == day and np.isnan(Dt.O[i, js:]).all()
        nbad = 0
        for c in cfgs:
            a = full[c["id"]]
            b = run(It, c)
            a_in = 0 <= a["es"][i] < js
            b_in = 0 <= b["es"][i] < js
            if not (a_in or b_in):
                continue
            checked += 1
            if not (a_in and b_in and b["es"][i] == a["es"][i] and b["side"][i] == a["side"][i] and abs(b["ep"][i] - a["ep"][i]) < 1e-9):
                nbad += 1
                if nbad <= 5:
                    print("   LOOK-AHEAD?", day, hm, c["id"], (a["es"][i], a["side"][i], a["ep"][i]), (b["es"][i], b["side"][i], b["ep"][i]))
        print(f"  cut {day} {hm}: entries before the cut identical in every configuration that had one (bad {nbad})", flush=True)
        assert nbad == 0
    print(f"look-ahead test: OK ({checked} entries checked)", flush=True)


def selftest(dd):
    assert E.OD_K == 0.05 and COMM_RT == 1.0, "run with ONR_OD_K=0.05 (and $1.00 commission)"
    cf = configs()
    print(f"{len(cf)} configurations: " + ", ".join(f"{f} {sum(c['fam'] == f for c in cf)}" for f in FAMS), flush=True)
    unit_tests()
    I = In(dd)
    parity(I)
    lookahead(dd, I)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "selftest":
        selftest(sys.argv[2])
    elif cmd == "screen":
        screen(sys.argv[2], sys.argv[3])
    elif cmd == "count":
        cf = configs()
        print(len(cf), {f: sum(c["fam"] == f for c in cf) for f in FAMS})
