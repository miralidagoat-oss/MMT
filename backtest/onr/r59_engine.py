#!/usr/bin/env python3
"""Round 59 engine: market data with bars of any size, one trade kernel for every intraday rule, and the unit of account.

Unit: average day-session ranges (ADR, the mean of the 14 full day sessions before). A round turn costs a fixed share of the
ADR, today's: (commission + 2 ticks) / the median ADR of 2024-26, in every year, so early years are not punished for the
small contracts of 2011. "bench" is what the same side earns on average over the same clock window in the same four-year
block (the market's drift), so excess = gross - cost - bench is what the rule itself adds.

Kernel ksig: orders are given at bar closes, a long and a short side independently. etype 0 = market at the next minute's
open, 1 = limit (fills only when price trades a tick through), 2 = stop (fills at the level or the gapped open; both
sides live = one cancels the other). Stops are checked before targets inside a minute; in the minute a resting order fills only
the protective stop counts. One position at a time. kL / kS: a trailing stop level read at every bar close (only ever tightened);
mh: longest holding time in minutes.
"""
import copy
import os

import numpy as np
from numba import njit

NM = 1360
LOGS = None                                                     # a list: every run adds its trades (tests)
MARKETS = {  # $ a point, tick, commission a round turn, day session (minutes after 18:00)
    "NQ": dict(pv=2.0, tick=0.25, comm=1.00, day=(930, 1320)),
    "ES": dict(pv=5.0, tick=0.25, comm=1.00, day=(930, 1320)),
    "GC": dict(pv=10.0, tick=0.10, comm=1.60, day=(860, 1170)),
    "SI": dict(pv=1000.0, tick=0.005, comm=3.20, day=(865, 1165)),
    "6E": dict(pv=125000.0, tick=0.00005, comm=4.80, day=(860, 1260)),
    "6B": dict(pv=62500.0, tick=0.0001, comm=4.80, day=(860, 1260)),
    "6J": dict(pv=12500000.0, tick=0.0000005, comm=4.80, day=(860, 1260)),
}
SEGS = (("2011-01-01", "2014-12-31"), ("2015-01-01", "2018-12-31"), ("2019-01-01", "2022-12-31"), ("2023-01-01", "2026-12-31"))


def minute(s):
    h, m = (int(x) for x in s.split(":"))
    return ((h * 60 + m) - 1080) % 1440


def dn(s):
    return int(np.datetime64(s, "D").astype(np.int64))


def shift(x, k=1, fill=np.nan):
    """value k bars ago"""
    y = np.empty(len(x), float if x.dtype != bool else bool)
    y[:k] = fill if x.dtype != bool else False
    y[k:] = x[:-k]
    return y


class Bars:
    """tf-minute bars of all sessions in one line, as on a 23-hour chart; I = session, K = bar number in the session."""

    def __init__(self, M, tf):
        n, k = M.n, NM // tf
        sh = (n, k, tf)
        c = k * tf
        O, C = M.O[:, :c].reshape(sh)[:, :, 0], M.C[:, :c].reshape(sh)[:, :, -1]
        H, L = M.H[:, :c].reshape(sh).max(axis=2), M.L[:, :c].reshape(sh).min(axis=2)
        V = M.W[:, :c].reshape(sh).sum(axis=2)
        nb = np.minimum(M.end // tf, k)                             # complete bars only
        ok = np.arange(k)[None, :] < nb[:, None]
        self.M, self.tf, self.ok = M, tf, ok
        self.o, self.h, self.l, self.c, self.v = (A[ok] for A in (O, H, L, C, V))
        self.I, self.K = (a.astype(np.int64) for a in np.nonzero(ok))
        self.first = np.r_[0, np.cumsum(nb)][:-1].astype(np.int64)
        self.last = np.cumsum(nb).astype(np.int64)
        self.n = len(self.c)
        self.t1 = (self.K + 1) * tf                                  # minute the bar closes
        self.t0 = self.K * tf

    def s(self, x):
        """a per-session array on the bars"""
        return np.asarray(x)[self.I]

    def cummax(self, x, a, b):
        """running max of x inside the session over bars that start in [a, b), NaN before the first"""
        return _run(x, self.I, self.t0, a, b, 1)

    def cummin(self, x, a, b):
        return -_run(-x, self.I, self.t0, a, b, 1)

    def rng(self, a, b):
        """high and low of minutes [a, b) of the bar's own session, NaN on bars that close before b"""
        hi, lo = self.M.rng(a, b)
        late = self.t1 >= b
        return np.where(late, hi[self.I], np.nan), np.where(late, lo[self.I], np.nan)

    def at(self, a):
        """open of minute a of the session, NaN on bars that close at or before a"""
        return np.where(self.t1 > a, self.M.O[self.I, min(a, NM - 1)], np.nan)


@njit(cache=True)
def _run(x, I, t0, a, b, s):
    y = np.full(len(x), np.nan)
    cur = np.nan
    si = -1
    for i in range(len(x)):
        if I[i] != si:
            si = I[i]
            cur = np.nan
        if a <= t0[i] < b and (cur != cur or x[i] > cur):
            cur = x[i]
        y[i] = cur
    return y


class Market:
    def __init__(self, name, dd):
        m = MARKETS[name]
        self.name, self.pv, self.tick, self.comm = name, m["pv"], m["tick"], m["comm"]
        self.d0, self.d1 = m["day"]
        z = np.load(os.path.join(dd, name + ".npz"))
        self.O, self.H, self.L, self.C, self.V = (z[k] for k in "OHLCV")
        self.end, self.days = z["end"], z["days"]
        self.setup()

    def setup(self):
        m = MARKETS[self.name]
        n = self.n = len(self.days)
        self.iso = np.array([str(np.datetime64(int(d), "D")) for d in self.days])
        self.year = np.array([int(x[:4]) for x in self.iso])
        self.mon = np.array([int(x[5:7]) for x in self.iso])
        self.dom = np.array([int(x[8:]) for x in self.iso])
        self.wday = (self.days + 3) % 7
        self.seg = np.full(n, -1, np.int64)
        for k, (a, b) in enumerate(SEGS):
            self.seg[(self.days >= dn(a)) & (self.days <= dn(b))] = k
        d0, d1 = self.d0, self.d1
        self.full = self.end >= d1 - 5
        self.dh, self.dl = self.H[:, d0:d1].max(axis=1), self.L[:, d0:d1].min(axis=1)
        self.do, self.dc = self.O[:, d0], self.C[:, d1 - 1]
        self.dc = np.where(self.full, self.dc, self.C[np.arange(n), self.end - 1])
        rng = self.dh - self.dl
        self.adr = np.full(n, np.nan)
        hist = []
        for i in range(n):
            if len(hist) >= 14:
                self.adr[i] = float(np.mean(hist[-14:]))
            if self.full[i]:
                hist.append(rng[i])
        rec = self.adr[(self.days >= dn("2024-01-01"))]
        px = self.C[self.days >= dn("2024-01-01"), 1300]
        # prices are ratio back-adjusted, so today's ADR in real points = ADR/price x the last price
        self.cost = (m["comm"] / m["pv"] + 2 * m["tick"]) / float(np.nanmedian(rec / px) * self.C[-1, 1300])
        # full-session daily bars (18:00-16:40)
        ii = np.arange(n)
        self.fo, self.fc = self.O[:, 0], self.C[ii, self.end - 1]
        self.fh, self.fl = self.H.max(axis=1), self.L.min(axis=1)
        # volume: the futures' real volume; where there is none (CFD and spot years) the minute's own price range stands in
        # for it (in 2018-22 its log correlates 0.77 with the real volume a minute, 0.78 over 5 to 60 minutes)
        w = self.V.copy()
        have = w.sum(axis=1) > 0
        w[~have] = (self.H - self.L)[~have] + 1e-7 * self.C[~have]
        self.W = w
        self.hasvol = have
        # drift curves, one per four-year block, in ADR units
        self.D = np.zeros((len(SEGS), NM + 1))
        for k in range(len(SEGS)):
            s = (self.seg == k) & np.isfinite(self.adr) & (self.end >= 1300)
            if s.any():
                x = (self.O[s] - self.O[s][:, :1]) / self.adr[s][:, None]
                self.D[k, :NM] = x.mean(axis=0)
                self.D[k, NM] = ((self.fc[s] - self.fo[s]) / self.adr[s]).mean()
        self.ok = np.isfinite(self.adr) & (self.seg >= 0)
        self._bars = {}

    def bars(self, tf):
        if tf not in self._bars:
            self._bars[tf] = Bars(self, tf)
        return self._bars[tf]

    def rng(self, a, b):
        return self.H[:, a:b].max(axis=1), self.L[:, a:b].min(axis=1)

    def prev(self, x, k=1):
        """per-session value k sessions back"""
        y = np.full(self.n, np.nan)
        y[k:] = np.asarray(x, float)[:-k]
        return y


@njit(cache=True)
def _put(log, k, i, s, jE, E, stop, tgt, j, px, why):
    if k < log.shape[0]:
        log[k, 0], log[k, 1], log[k, 2], log[k, 3], log[k, 4] = i, s, jE, E, stop
        log[k, 5], log[k, 6], log[k, 7], log[k, 8] = tgt, j, px, why
        return k + 1
    return k


@njit(cache=True)
def ksig(O, H, L, C, end, adr, ok, seg, D, first, last, K, tf, etype, life, eL, eS, sL, sS, tL, tS, rr, trl, be, xL, xS, rev,
         kL, kS, mh, w0, w1, jx, maxtr, tick, g, bn, nt, log):
    nlog = 0
    for i in range(len(end)):
        if not ok[i]:
            continue
        e = min(end[i], NM)
        jxx = min(jx, e)
        pos = 0
        ntr = 0
        E = stop = tgt = tr = best = R = np.nan
        jE = 0
        pl = ps = np.nan
        pls = plt = plr = pss = pst = psr = np.nan
        xpl = xps = 0
        gi = bi = 0.0
        a = adr[i]
        sg = seg[i]
        for b in range(first[i], last[i]):
            ja = K[b] * tf
            jb = min(ja + tf, e)
            live = (pl == pl or ps == ps)
            if pos != 0 or live:
                for j in range(ja, jb):
                    if j >= jxx:
                        break
                    if pos == 0:
                        if pl == pl and j >= xpl:
                            pl = np.nan
                        if ps == ps and j >= xps:
                            ps = np.nan
                        if not (pl == pl or ps == ps):
                            break
                        if j < w0 or j >= w1 or ntr >= maxtr:
                            continue
                        s = 0
                        if etype == 2:
                            hu = pl == pl and H[i, j] >= pl
                            hd = ps == ps and L[i, j] <= ps
                            if hu and hd:
                                if abs(O[i, j] - ps) < abs(pl - O[i, j]):
                                    hu = False
                                else:
                                    hd = False
                            if hu:
                                s, E = 1, max(pl, O[i, j])
                            elif hd:
                                s, E = -1, min(ps, O[i, j])
                        else:
                            if pl == pl and L[i, j] <= pl - tick:
                                s, E = 1, min(pl, O[i, j])
                            elif ps == ps and H[i, j] >= ps + tick:
                                s, E = -1, max(ps, O[i, j])
                        if s == 0:
                            continue
                        pos, jE, best = s, j, E
                        stop, tgt, tr = (pls, plt, plr) if s > 0 else (pss, pst, psr)
                        if stop == stop and (E - stop) * s <= 0:       # filled beyond its own stop: out at once
                            stop = E
                        R = (E - stop) * s
                        if rr == rr and R == R:
                            tgt = E + s * rr * R
                        pl = ps = np.nan
                        ntr += 1
                        if stop == stop and ((s > 0 and L[i, j] <= stop) or (s < 0 and H[i, j] >= stop)):
                            gi += (stop - E) * s / a
                            bi += s * (D[sg, j] - D[sg, jE])
                            nlog = _put(log, nlog, i, s, jE, E, stop, tgt, j, stop, 1)
                            pos = 0
                        continue
                    # in a position
                    px = np.nan
                    why = 0
                    if j - jE >= mh:
                        px, why = O[i, j], 5
                    elif pos > 0:
                        if stop == stop and L[i, j] <= stop:
                            px, why = min(stop, O[i, j]), 1
                        elif tgt == tgt and H[i, j] >= tgt + tick:
                            px, why = max(tgt, O[i, j]), 2
                    else:
                        if stop == stop and H[i, j] >= stop:
                            px, why = max(stop, O[i, j]), 1
                        elif tgt == tgt and L[i, j] <= tgt - tick:
                            px, why = min(tgt, O[i, j]), 2
                    if why:
                        gi += (px - E) * pos / a
                        bi += pos * (D[sg, j] - D[sg, jE])
                        nlog = _put(log, nlog, i, pos, jE, E, stop, tgt, j, px, why)
                        pos = 0
                        continue
                    if pos > 0:
                        best = max(best, H[i, j])
                    else:
                        best = min(best, L[i, j])
                    if tr == tr:
                        q = best - pos * tr
                        if stop != stop or (q - stop) * pos > 0:
                            stop = q
                    if be == be and R == R and (best - E) * pos >= be * R and (E - stop) * pos > 0:
                        stop = E
            if jb >= jxx or jb < ja + tf:
                break
            nl = eL[b] == eL[b]
            ns = eS[b] == eS[b]
            if pos != 0:
                out = (pos > 0 and (xL[b] or (rev and ns))) or (pos < 0 and (xS[b] or (rev and nl)))
                if out:
                    px = O[i, jb]
                    gi += (px - E) * pos / a
                    bi += pos * (D[sg, jb] - D[sg, jE])
                    nlog = _put(log, nlog, i, pos, jE, E, stop, tgt, jb, px, 3)
                    pos = 0
                elif pos > 0 and kL[b] == kL[b] and not (stop >= kL[b]):
                    stop = kL[b]
                elif pos < 0 and kS[b] == kS[b] and not (stop <= kS[b]):
                    stop = kS[b]
            if pos == 0 and (nl or ns) and ntr < maxtr and jb < w1:
                if etype == 0:
                    if jb >= w0 and nl != ns:
                        s = 1 if nl else -1
                        E = O[i, jb]
                        stop, tgt, tr = (sL[b], tL[b], trl[b]) if s > 0 else (sS[b], tS[b], trl[b])
                        if stop == stop and (E - stop) * s <= 0:       # opened beyond the stop: no trade
                            continue
                        pos, jE, best = s, jb, E
                        R = (E - stop) * s
                        if rr == rr and R == R:
                            tgt = E + s * rr * R
                        ntr += 1
                else:
                    if nl:
                        pl, pls, plt, plr, xpl = eL[b], sL[b], tL[b], trl[b], jb + life
                    if ns:
                        ps, pss, pst, psr, xps = eS[b], sS[b], tS[b], trl[b], jb + life
        if pos != 0:
            if jxx < e:
                px, j = O[i, jxx], jxx
            else:
                px, j = C[i, e - 1], NM if e == NM else e
            gi += (px - E) * pos / a
            bi += pos * (D[sg, min(j, NM)] - D[sg, jE])
            nlog = _put(log, nlog, i, pos, jE, E, stop, tgt, j, px, 4)
        g[i] = gi
        bn[i] = bi
        nt[i] = ntr
    return nlog


NOLOG = np.zeros((0, 9))


def run(B, eL, eS, etype=0, life=9999, sL=None, sS=None, tL=None, tS=None, rr=None, trl=None, be=None, xL=None, xS=None, rev=False,
        kL=None, kS=None, mh=99999, w=("09:30", "15:30"), jx="15:55", maxtr=99, only=None, log=None):
    """(gross, bench, trades) per session in ADR units. eL / eS: NaN = no order; for market orders any number or a boolean."""
    M = B.M
    N = B.n
    nanv = np.full(N, np.nan)

    def f(x):
        if x is None:
            return nanv
        x = np.asarray(x)
        if x.dtype == bool:
            return np.where(x, 1.0, np.nan)
        return x.astype(float)

    def bo(x):
        return np.zeros(N, bool) if x is None else np.asarray(x, bool)
    g, b, nt = np.zeros(M.n), np.zeros(M.n), np.zeros(M.n, np.int64)
    ok = M.ok if only is None else (M.ok & only)
    if LOGS is not None and log is None:
        log = np.zeros((M.n * 30, 9))
    w0, w1 = (minute(x) if isinstance(x, str) else x for x in w)
    j = minute(jx) if isinstance(jx, str) else jx
    k = ksig(M.O, M.H, M.L, M.C, M.end, M.adr, ok, M.seg, M.D, B.first, B.last, B.K, B.tf, etype, int(life), f(eL), f(eS), f(sL), f(sS),
             f(tL), f(tS), np.nan if rr is None else float(rr), f(trl), np.nan if be is None else float(be), bo(xL), bo(xS), rev,
             f(kL), f(kS), int(mh), w0, w1,
             j, int(maxtr), M.tick, g, b, nt, NOLOG if log is None else log)
    if LOGS is not None:
        LOGS.append(log[:k, :4].copy())
        return g, b, nt
    if log is not None:
        return g, b, nt, k
    return g, b, nt


def hold(M, pos):
    """daily positions: pos[i] (-1, 0, 1) is held for the whole session i, 18:00 to the session's end; flat 16:40-18:00"""
    pos = np.where(M.ok, np.nan_to_num(np.asarray(pos, float)), 0.0)
    if LOGS is not None:
        q = np.flatnonzero(pos)
        LOGS.append(np.c_[q, pos[q], np.zeros(len(q)), M.fo[q]])
    r = np.where(M.ok, (M.fc - M.fo) / M.adr, 0.0)
    b = M.D[np.maximum(M.seg, 0), NM]
    return pos * r, pos * b, (pos != 0).astype(np.int64)


def win(M, side, a, b):
    """side per session, in at the open of minute a, out at the open of minute b (the last close if the session ends before)"""
    a, b = (minute(x) if isinstance(x, str) else x for x in (a, b))
    side = np.where(M.ok & (M.end > a), np.nan_to_num(np.asarray(side, float)), 0.0)
    if LOGS is not None:
        q = np.flatnonzero(side)
        LOGS.append(np.c_[q, side[q], np.full(len(q), a), M.O[q, a]])
    q = np.minimum(b, NM - 1)
    px = np.where(M.end > b, M.O[:, q], M.C[np.arange(M.n), M.end - 1]) if b < NM else M.fc
    sg = np.maximum(M.seg, 0)
    be = np.where(M.end > b, min(b, NM), M.end)
    return np.where(M.ok, side * (px - M.O[:, a]) / M.adr, 0.0), side * (M.D[sg, be] - M.D[sg, a]), (side != 0).astype(np.int64)


def cut(M, a, b, scramble=None, rng=None):
    """sessions a..b-1 as a market of their own (for tests). scramble=(k, j): prices and volume are random from minute j of its
    session k on; everything before is untouched, so no entry up to that minute may change."""
    N = copy.copy(M)
    for x in "OHLCV":
        setattr(N, x, getattr(M, x)[a:b].copy())
    N.end, N.days = M.end[a:b].copy(), M.days[a:b].copy()
    if scramble is not None:
        k, j = scramble
        f = np.exp(np.cumsum(rng.normal(0, 5e-4, (b - a - k, NM)).ravel()).reshape(-1, NM))
        f[0, j:] /= f[0, j]
        f[0, :j] = 1.0
        for x in "OHLC":
            getattr(N, x)[k:] *= f
        u = rng.uniform(0.3, 3.0, f.shape)
        u[0, :j] = 1.0
        N.V[k:] *= u
    N.setup()
    return N
