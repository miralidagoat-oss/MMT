#!/usr/bin/env python3
"""Round 18 (PREREG_R18.md): the data every mechanism reads, the trade engine, and the registry.

Everything a mechanism reads is computed here from the bar arrays alone (NQ O/H/L/C/V and ES O/H/L/C on the 5-minute
session grid), so the look-ahead test can rebuild it from data cut at any moment. Two inputs come from research7 and are
not rebuilt: the engine's ADR (a mean of earlier sessions' ranges) and the roll offsets (a roll is seen at the new
contract's first bar).
"""
import datetime as dt
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as EN  # noqa: E402
import research7 as R7  # noqa: E402
from account import COMM_RT, is_half  # noqa: E402
from engine import PV  # noqa: E402

NS = R7.NS
NAN = np.nan
MECH = []          # the catalogue, in registration order


def sl(hhmm):
    """Slot of the 5-minute bar that STARTS at hhmm (ET). 09:30 -> 186; the bar closing at T is sl(T) - 1."""
    h, m = divmod(hhmm, 100)
    return (((h * 60 + m) - 1080) % 1440) // 5


def mech(mid, family, source, rule):
    def deco(fn):
        MECH.append(dict(id=mid, family=family, source=source, rule=rule, fn=fn))
        return fn
    return deco


# ------------------------------------------------------------------------------------------------ trade specs
def T(jd, side, stop=0.25, tgt=None, jx=263, stop_px=None, lim=None):
    """A trade: decided on the close of bar jd (jd = -1: before the session's first bar), market entry at the next
    bar's open (no later than lim), stop `stop` x ADR from the entry or at stop_px, target None / ('R', m) / ('p', px),
    out at the open of bar jx."""
    return (int(jd), int(side), stop_px, stop, tgt, int(jx), lim)


# ------------------------------------------------------------------------------------------------ the data
class X:
    pass


def es_grid(dd, days):
    z = np.load(os.path.join(dd, "SPXUSD.npz"))
    t = z["t"].astype(np.int64)
    s, day = EN.sess_cols(t)
    k = np.searchsorted(days, day)
    n = len(days)
    ok = (k < n) & (days[np.minimum(k, n - 1)] == day) & (s // 5 < NS)
    out = []
    for f in ("o", "h", "l", "c"):
        a = np.full((n, NS), NAN)
        a[k[ok], s[ok] // 5] = z[f][ok]
        out.append(a)
    return out


def build(arr, meta):
    """arr: dict of [n, NS] arrays O H L C V EO EH EL EC (may hold NaN from a cut); meta: days, date, adr, cum, ratio."""
    x = X()
    x.O, x.H, x.L, x.C, x.V = arr["O"], arr["H"], arr["L"], arr["C"], arr["V"]
    x.EO, x.EH, x.EL, x.EC = arr["EO"], arr["EH"], arr["EL"], arr["EC"]
    x.days, x.date, x.A, x.cum, x.ratio = meta["days"], meta["date"], meta["adr"], meta["cum"], meta["ratio"]
    n = x.n = len(x.days)
    O, H, L, C, V = x.O, x.H, x.L, x.C, x.V
    r0, r1 = 186, 264
    x.has = np.isfinite(O[:, r0:r1]).any(axis=1)
    x.half = np.array([is_half(int(d)) for d in x.days])
    # RTH stats (raw)
    x.ro, x.rh, x.rl, x.rc, x.rv = (np.full(n, NAN) for _ in range(5))
    x.vwapc = np.full(n, NAN)
    x.vw = np.full((n, NS), NAN)
    for i in range(n):
        js = np.flatnonzero(np.isfinite(O[i, r0:r1])) + r0
        if len(js):
            x.ro[i], x.rc[i] = O[i, js[0]], C[i, js[-1]]
            x.rh[i], x.rl[i] = H[i, js].max(), L[i, js].min()
            x.rv[i] = V[i, js].sum()
            tp = (H[i, js] + L[i, js] + C[i, js]) / 3.0
            cv = np.cumsum(V[i, js])
            cp = np.cumsum(tp * V[i, js])
            vv = np.where(cv > 0, cp / np.where(cv > 0, cv, 1.0), tp)
            x.vw[i, js] = vv
            x.vwapc[i] = vv[-1]
    # previous RTH session and the RTH sessions list
    x.prev = np.full(n, -1)
    last = -1
    for i in range(n):
        x.prev[i] = last
        if x.has[i]:
            last = i
    x.R = np.flatnonzero(x.has)
    x.kpos = np.searchsorted(x.R, np.arange(n))        # R[:kpos[i]] = RTH sessions before i
    # running RTH high / low (inclusive of the slot)
    x.rhi = np.full((n, NS), NAN)
    x.rlo = np.full((n, NS), NAN)
    x.rhi[:, r0:] = np.fmax.accumulate(H[:, r0:], axis=1)
    x.rlo[:, r0:] = np.fmin.accumulate(L[:, r0:], axis=1)
    x.erhi = np.full((n, NS), NAN)
    x.erlo = np.full((n, NS), NAN)
    x.erhi[:, r0:] = np.fmax.accumulate(x.EH[:, r0:], axis=1)
    x.erlo[:, r0:] = np.fmin.accumulate(x.EL[:, r0:], axis=1)
    # ES RTH stats
    x.ero, x.erc, x.erh, x.erl = (np.full(n, NAN) for _ in range(4))
    for i in range(n):
        js = np.flatnonzero(np.isfinite(x.EO[i, r0:r1])) + r0
        if len(js):
            x.ero[i], x.erc[i] = x.EO[i, js[0]], x.EC[i, js[-1]]
            x.erh[i], x.erl[i] = x.EH[i, js].max(), x.EL[i, js].min()
    x.cache = {}
    return x


def load(dd):
    D = R7.load(dd)
    EO, EH, EL, EC = es_grid(dd, D.days)
    arr = dict(O=D.O, H=D.H, L=D.L, C=D.C, V=D.V, EO=EO, EH=EH, EL=EL, EC=EC)
    meta = dict(days=D.days, date=D.date, adr=D.adr, cum=D.cum, ratio=D._ratio(), fomc=np.asarray(D.fomc))
    return D, arr, meta


# ------------------------------------------------------------------------------------------------ helpers on X
G = {}


def x_():
    return G["x"]


def fo(i, a, b):
    """(slot, open) of the first bar in a..b, or (None, nan)."""
    O = G["x"].O[i, a:b + 1]
    q = np.flatnonzero(np.isfinite(O))
    return (a + q[0], O[q[0]]) if len(q) else (None, NAN)


def lc(i, a, b):
    C = G["x"].C[i, a:b + 1]
    q = np.flatnonzero(np.isfinite(C))
    return (a + q[-1], C[q[-1]]) if len(q) else (None, NAN)


def hi(i, a, b, arr=None):
    a_ = (G["x"].H if arr is None else arr)[i, a:b + 1]
    return np.nanmax(a_) if np.isfinite(a_).any() else NAN


def lo(i, a, b, arr=None):
    a_ = (G["x"].L if arr is None else arr)[i, a:b + 1]
    return np.nanmin(a_) if np.isfinite(a_).any() else NAN


def mv(i, a, b):
    """close of the last bar in a..b minus the open of the first."""
    return lc(i, a, b)[1] - fo(i, a, b)[1]


def fin(i, j):
    return not math.isnan(G["x"].C[i, j])


def off(i, q):
    """Add to a raw price of session q to put it in session i's contract terms."""
    x = G["x"]
    return x.cum[i] - x.cum[q]


def prior(i):
    """(p, O, H, L, C) of the prior RTH session in session i's terms, or None."""
    x = G["x"]
    p = x.prev[i]
    if p < 0:
        return None
    o = off(i, p)
    return p, x.ro[p] + o, x.rh[p] + o, x.rl[p] + o, x.rc[p] + o


def daily(i, n, field="rc"):
    """The last n RTH sessions before i: the field, ratio-adjusted to session i's terms (returns preserved), oldest first."""
    x = G["x"]
    k = x.kpos[i]
    if k < n:
        return None
    idx = x.R[k - n:k]
    return getattr(x, field)[idx] * x.ratio[idx] / x.ratio[i]


def didx(i, n):
    x = G["x"]
    k = x.kpos[i]
    return None if k < n else x.R[k - n:k]


def sgn(v):
    return 1 if v > 0 else (-1 if v < 0 else 0)


def on_range(i):
    """Overnight (18:00-09:25 bars) high, low, first open, last close."""
    return hi(i, 0, 185), lo(i, 0, 185), fo(i, 0, 185)[1], lc(i, 0, 185)[1]


def scan(i, a, b, f):
    """The first bar j in a..b (bars present) where f(j) gives a side; (j, side) or None."""
    C = G["x"].C
    for j in range(a, b + 1):
        if math.isnan(C[i, j]):
            continue
        s = f(j)
        if s:
            return j, s
    return None


def compressed(i):
    """The session's bars present (all of 18:00-16:55): slots, O, H, L, C, V."""
    x = G["x"]
    key = ("cmp", i)
    if key not in x.cache:
        js = np.flatnonzero(np.isfinite(x.C[i]))
        x.cache[key] = (js, x.O[i, js], x.H[i, js], x.L[i, js], x.C[i, js], x.V[i, js])
    return x.cache[key]


# ------------------------------------------------------------------------------------------------ the engine
def simulate(x, i, specs, slip):
    """Trades of one session from its specs: one position at a time, at most 3, in decision order.
    Returns [(jd, side, e, E0, stop, tgt, exit_px, why, exit_slot, usd)]."""
    O, H, L, C = x.O, x.H, x.L, x.C
    A = x.A[i]
    out, busy = [], -1
    for jd, side, stop_px, stop, tgt, jx, lim in sorted(specs, key=lambda s: s[0]):
        if len(out) >= 3:
            break
        if jd < busy or side == 0:
            continue
        lim_ = (min(jx - 1, 252) if jd >= 185 else jx - 1) if lim is None else lim
        e = None
        for q in range(jd + 1, lim_ + 1):
            if not math.isnan(O[i, q]):
                e = q
                break
        if e is None:
            continue
        E0 = O[i, e] + side * slip
        st = stop_px if stop_px is not None else E0 - side * stop * A
        if tgt is None:
            tg = NAN
        elif tgt[0] == "R":
            tg = E0 + side * tgt[1] * abs(E0 - st)
        else:
            tg = tgt[1]
            if (tg - E0) * side <= 0:
                tg = NAN
        ex, why, jj = R7._manage(O, H, L, C, i, side, E0, float(st), float(tg), e, jx, 0, 0)
        px = ex if why == 2 else ex - side * slip
        out.append((jd, side, e, E0, float(st), float(tg), px, int(why), int(jj), (px - E0) * side * PV - COMM_RT))
        busy = jj
    return out


def specs_of(m, i):
    try:
        r = m["fn"](i)
    except (IndexError, ValueError, ZeroDivisionError, FloatingPointError):
        raise
    return [] if r is None else ([r] if isinstance(r, tuple) else list(r))
