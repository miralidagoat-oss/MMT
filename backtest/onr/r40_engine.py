#!/usr/bin/env python3
"""Round 40 (PREREG_R40.md) trade engine on 1-minute session matrices (r40_data.Market), and its plain-Python check.

Minutes are counted from 18:00 New York (0 .. 1359; everything is out by 16:40). One micro contract a trade.
Fills: market orders at the next 1-minute bar's open + 1 tick; stop orders at the level or the gapped open + 1 tick
(inside that fill bar only the protective stop counts); targets (limits) when a bar trades 1 tick through, at the
target, no slippage; stops are checked before targets inside a bar; time exits at the open of the first bar at or after
the exit minute - 1 tick, or at the last bar's close - 1 tick when no bar is left before 16:40.
Every kernel returns per session: points won after slippage (pts) and trades (ntr); dollars = pts x $/point - trades
x commission. With log=True each trade is written to a row: session, side, entry type, entry minute, raw entry price,
fill, stop, target, exit minute asked, exit price, exit minute, why, fill-bar mode.
"""
import math

import numpy as np
from numba import njit

NM = 1360
STOP, TGT, TIME, END = 1, 2, 3, 4
LOGW = 13


@njit(cache=True)
def first_bar(O, i, j0, j1):
    for j in range(max(j0, 0), min(j1, NM)):
        if O[i, j] == O[i, j]:
            return j
    return -1


@njit(cache=True)
def last_bar(O, i, j0, j1):
    for j in range(min(j1, NM) - 1, max(j0, 0) - 1, -1):
        if O[i, j] == O[i, j]:
            return j
    return -1


@njit(cache=True)
def manage(O, H, L, C, i, s, E, stop, tgt, j0, jx, mode, slip, tick):
    """Exit (price, minute, why) of a position opened at minute j0 at fill E. mode 1: j0 is a stop-order fill bar."""
    for j in range(j0, min(jx, NM)):
        if O[i, j] != O[i, j]:
            continue
        fill_bar = mode == 1 and j == j0
        if s > 0:
            if stop == stop and L[i, j] <= stop:
                px = stop if fill_bar else min(O[i, j], stop)
                return px - slip, j, STOP
            if (not fill_bar) and tgt == tgt and H[i, j] >= tgt + tick:
                return tgt, j, TGT
        else:
            if stop == stop and H[i, j] >= stop:
                px = stop if fill_bar else max(O[i, j], stop)
                return px + slip, j, STOP
            if (not fill_bar) and tgt == tgt and L[i, j] <= tgt - tick:
                return tgt, j, TGT
    if jx < NM:
        j = first_bar(O, i, jx, NM)
        if j >= 0:
            return O[i, j] - s * slip, j, TIME
    j = last_bar(O, i, j0, NM)
    if j >= 0:
        return C[i, j] - s * slip, j, END
    return E, j0, END


@njit(cache=True)
def oco(O, H, L, i, up, dn, ja, jb):
    """Stop orders at up (buy) and dn (sell) from minute ja to jb: (side, minute, raw fill); a bar through both = none."""
    for j in range(max(ja, 0), min(jb, NM)):
        if O[i, j] != O[i, j]:
            continue
        hu = up == up and H[i, j] >= up
        hd = dn == dn and L[i, j] <= dn
        if hu and hd:
            return 0, -1, np.nan
        if hu:
            return 1, j, max(up, O[i, j])
        if hd:
            return -1, j, min(dn, O[i, j])
    return 0, -1, np.nan


@njit(cache=True)
def _write(log, k, row):
    if k < log.shape[0]:
        for q in range(LOGW):
            log[k, q] = row[q]
    return k + 1


@njit(cache=True)
def k_single(O, H, L, C, ok, etype, side, ja, jb, up, dn, smode, sd, s_lo, s_hi, tgt_r, jx, slip, tick, log):
    """One trade a session from a spec. etype 0: market order at the first bar from ja (before jb) on `side`; 1: stop
    orders at up / dn from ja to jb. smode 0: no stop; 1: sd points from the fill; 2: at s_lo (longs) / s_hi (shorts).
    Target: tgt_r x the stop's distance (tgt_r 0 = none)."""
    n = O.shape[0]
    pts = np.zeros(n)
    ntr = np.zeros(n, np.int64)
    k = 0
    row = np.zeros(LOGW)
    for i in range(n):
        if not ok[i] or etype[i] < 0:
            continue
        if etype[i] == 0:
            j = first_bar(O, i, ja[i], jb[i])
            if j < 0:
                continue
            s = side[i]
            raw = O[i, j]
            mode = 0
        else:
            s, j, raw = oco(O, H, L, i, up[i], dn[i], ja[i], jb[i])
            if s == 0:
                continue
            mode = 1
        E = raw + s * slip
        if smode == 0:
            stop = np.nan
        elif smode == 1:
            stop = E - s * sd[i]
        else:
            stop = s_lo[i] if s > 0 else s_hi[i]
        tgt = E + s * tgt_r * abs(E - stop) if (tgt_r > 0 and stop == stop) else np.nan
        px, je, why = manage(O, H, L, C, i, s, E, stop, tgt, j, jx[i], mode, slip, tick)
        pts[i] = (px - E) * s
        ntr[i] = 1
        if log.shape[0] > 0:
            row[0], row[1], row[2], row[3], row[4], row[5] = i, s, etype[i], j, raw, E
            row[6], row[7], row[8], row[9], row[10], row[11], row[12] = stop, tgt, jx[i], px, je, why, mode
            k = _write(log, k, row)
    return pts, ntr, k


@njit(cache=True)
def k_failed(O, H, L, C, Hb, Lb, Cb, ok, up, dn, d0, cut, d1, sd, tgt_r, slip, tick, log):
    """Prior-day level failed breakout on 5-minute closes: a 5-minute bar trades beyond up (dn), a later 5-minute bar
    closes back below up (above dn): faded at the next 1-minute open; the first signal only; until `cut`."""
    n = O.shape[0]
    pts = np.zeros(n)
    ntr = np.zeros(n, np.int64)
    k = 0
    row = np.zeros(LOGW)
    nb = Cb.shape[1]
    for i in range(n):
        if not ok[i]:
            continue
        bu, bd, s, jdec = False, False, 0, -1
        for b in range(d0 // 5, nb):
            if (b + 1) * 5 > cut:
                break
            if Cb[i, b] != Cb[i, b]:
                continue
            if bu and Cb[i, b] < up[i]:
                s, jdec = -1, (b + 1) * 5
                break
            if bd and Cb[i, b] > dn[i]:
                s, jdec = 1, (b + 1) * 5
                break
            if up[i] == up[i] and Hb[i, b] > up[i]:
                bu = True
            if dn[i] == dn[i] and Lb[i, b] < dn[i]:
                bd = True
        if s == 0:
            continue
        j = first_bar(O, i, jdec, min(jdec + 15, d1))
        if j < 0:
            continue
        raw = O[i, j]
        E = raw + s * slip
        stop = E - s * sd[i]
        tgt = E + s * tgt_r * sd[i] if tgt_r > 0 else np.nan
        px, je, why = manage(O, H, L, C, i, s, E, stop, tgt, j, d1, 0, slip, tick)
        pts[i] = (px - E) * s
        ntr[i] = 1
        if log.shape[0] > 0:
            row[0], row[1], row[2], row[3], row[4], row[5] = i, s, 3, j, raw, E
            row[6], row[7], row[8], row[9], row[10], row[11], row[12] = stop, tgt, d1, px, je, why, 0
            k = _write(log, k, row)
    return pts, ntr, k


@njit(cache=True)
def k_meanrev(O, H, L, C, Cb, ok, adr, tf, N, kz, hold, d0, d1, slip, tick, log):
    """Fade closes at least kz standard deviations from the mean of the last N tf-bar closes (a continuous chart: the
    window runs back across earlier sessions); signals on bars closing inside the day session; target the mean at
    entry, stop 0.25 ADR, out after `hold` bars or at the day close; up to 3 trades a day, one at a time."""
    n = O.shape[0]
    pts = np.zeros(n)
    ntr = np.zeros(n, np.int64)
    k = 0
    row = np.zeros(LOGW)
    nb = Cb.shape[1]
    buf = np.zeros(N)
    cnt = 0
    for i in range(n):
        trades, free = 0, 0
        for b in range(nb):
            c = Cb[i, b]
            if c != c:
                continue
            buf[cnt % N] = c
            cnt += 1
            jdec = (b + 1) * tf
            if (not ok[i]) or cnt < N or jdec <= d0 or jdec >= d1 or trades >= 3 or jdec < free:
                continue
            m = 0.0
            for q in range(N):
                m += buf[q]
            m /= N
            v = 0.0
            for q in range(N):
                v += (buf[q] - m) ** 2
            sdv = math.sqrt(v / (N - 1))
            if sdv <= 0:
                continue
            z = (c - m) / sdv
            if abs(z) < kz:
                continue
            s = -1 if z > 0 else 1
            j = first_bar(O, i, jdec, d1)
            if j < 0:
                continue
            raw = O[i, j]
            E = raw + s * slip
            stop = E - s * 0.25 * adr[i]
            tgt = m if (m - E) * s > 0 else np.nan
            jx = min(j + hold * tf, d1)
            px, je, why = manage(O, H, L, C, i, s, E, stop, tgt, j, jx, 0, slip, tick)
            pts[i] += (px - E) * s
            ntr[i] += 1
            trades += 1
            free = je + 1
            if log.shape[0] > 0:
                row[0], row[1], row[2], row[3], row[4], row[5] = i, s, 5, j, raw, E
                row[6], row[7], row[8], row[9], row[10], row[11], row[12] = stop, tgt, jx, px, je, why, 0
                k = _write(log, k, row)
    return pts, ntr, k


@njit(cache=True)
def scan_stop(O, H, L, i, s, stop, j0, j1):
    for j in range(max(j0, 0), min(j1, NM)):
        if O[i, j] != O[i, j]:
            continue
        if s > 0 and L[i, j] <= stop:
            return min(O[i, j], stop), j
        if s < 0 and H[i, j] >= stop:
            return max(O[i, j], stop), j
    return np.nan, -1


@njit(cache=True)
def k_trend(O, H, L, C, Hb, Lb, Cb, ok, adr, tf, rule, N, use_stop, d0, d1, slip, tick, log):
    """Trend following on tf-bar closes of a continuous chart (history runs back across earlier sessions): rule 0 =
    N-bar channel breakout (the state is kept until the opposite breakout), rule 1 = the 10-bar average above / below
    the 30-bar average. In the day session the position follows the state, entered or flipped at the next 1-minute
    open after a bar closes; optional 0.5 ADR stop (then flat until the state changes); out at the day close."""
    n = O.shape[0]
    pts = np.zeros(n)
    ntr = np.zeros(n, np.int64)
    k = 0
    row = np.zeros(LOGW)
    nb = Cb.shape[1]
    hH = np.zeros(N)
    hL = np.zeros(N)
    hC = np.zeros(30)
    cntN, cnt30, state = 0, 0, 0
    for i in range(n):
        pos, E, stop, jin, raw = 0, 0.0, np.nan, -1, 0.0
        blocked = 0
        for b in range(nb):
            if Cb[i, b] != Cb[i, b]:
                continue
            if rule == 0:
                if cntN >= N:
                    hh, ll = hH[0], hL[0]
                    for q in range(1, N):
                        hh = max(hh, hH[q])
                        ll = min(ll, hL[q])
                    if Cb[i, b] > hh:
                        state = 1
                    elif Cb[i, b] < ll:
                        state = -1
                hH[cntN % N] = Hb[i, b]
                hL[cntN % N] = Lb[i, b]
                cntN += 1
            else:
                hC[cnt30 % 30] = Cb[i, b]
                cnt30 += 1
                if cnt30 >= 30:
                    s30, s10 = 0.0, 0.0
                    for q in range(30):
                        s30 += hC[q]
                    for q in range(10):
                        s10 += hC[(cnt30 - 1 - q) % 30]
                    state = 1 if s10 / 10 > s30 / 30 else (-1 if s10 / 10 < s30 / 30 else 0)
            if not ok[i]:
                continue
            jdec = (b + 1) * tf
            if pos != 0 and use_stop:
                px, js = scan_stop(O, H, L, i, pos, stop, jin, min(jdec, d1))
                if js >= 0:
                    px -= pos * slip
                    pts[i] += (px - E) * pos
                    ntr[i] += 1
                    if log.shape[0] > 0:
                        row[0], row[1], row[2], row[3], row[4], row[5] = i, pos, 6, jin, raw, E
                        row[6], row[7], row[8], row[9], row[10], row[11], row[12] = stop, np.nan, min(jdec, d1), px, js, STOP, 0
                        k = _write(log, k, row)
                    blocked = pos
                    pos = 0
            if jdec >= d1:
                continue
            if jdec <= d0:
                continue
            if state != blocked:
                blocked = 0
            if state != 0 and state != pos and state != blocked:
                j = first_bar(O, i, jdec, d1)
                if j < 0:
                    continue
                if pos != 0:
                    px = O[i, j] - pos * slip
                    pts[i] += (px - E) * pos
                    ntr[i] += 1
                    if log.shape[0] > 0:
                        row[0], row[1], row[2], row[3], row[4], row[5] = i, pos, 6, jin, raw, E
                        row[6], row[7], row[8], row[9], row[10], row[11], row[12] = stop, np.nan, jdec, px, j, TIME, 0
                        k = _write(log, k, row)
                raw = O[i, j]
                pos, E, jin = state, raw + state * slip, j
                stop = E - pos * 0.5 * adr[i] if use_stop else np.nan
        if pos != 0:
            px, je, why = manage(O, H, L, C, i, pos, E, stop, np.nan, jin, d1, 0, slip, tick)
            pts[i] += (px - E) * pos
            ntr[i] += 1
            if log.shape[0] > 0:
                row[0], row[1], row[2], row[3], row[4], row[5] = i, pos, 6, jin, raw, E
                row[6], row[7], row[8], row[9], row[10], row[11], row[12] = stop, np.nan, d1, px, je, why, 0
                k = _write(log, k, row)
    return pts, ntr, k


# ------------------------------------------------------------------------------------------- plain-Python checks
def py_manage(O, H, L, C, i, s, E, stop, tgt, j0, jx, mode, slip, tick):
    """The exit rule written again in plain Python."""
    have = [j for j in range(NM) if not math.isnan(O[i, j])]
    for j in [j for j in have if j0 <= j < min(jx, NM)]:
        fb = mode == 1 and j == j0
        lo, hi, op = L[i, j], H[i, j], O[i, j]
        if s > 0:
            if not math.isnan(stop) and lo <= stop:
                return (stop if fb else min(op, stop)) - slip, j, STOP
            if not fb and not math.isnan(tgt) and hi >= tgt + tick:
                return tgt, j, TGT
        else:
            if not math.isnan(stop) and hi >= stop:
                return (stop if fb else max(op, stop)) + slip, j, STOP
            if not fb and not math.isnan(tgt) and lo <= tgt - tick:
                return tgt, j, TGT
    later = [j for j in have if jx <= j < NM] if jx < NM else []
    if later:
        return O[i, later[0]] - s * slip, later[0], TIME
    before = [j for j in have if j0 <= j < NM]
    if before:
        return C[i, before[-1]] - s * slip, before[-1], END
    return E, j0, END


def check_log(M, log, k, slip):
    """Every logged trade: the fill from the raw bars by its entry type, and the exit re-walked in plain Python."""
    O, H, L, C = M.O, M.H, M.L, M.C
    for r in log[:k]:
        i, s, et, j, raw, E, stop, tgt, jx, px, je, why, mode = r
        i, s, et, j, jx, je, mode = int(i), int(s), int(et), int(j), int(jx), int(je), int(mode)
        if mode == 0:
            assert raw == O[i, j], ("market fill", i, j)
        assert abs(E - (raw + s * slip)) < 1e-9
        got = py_manage(O, H, L, C, i, s, E, stop, tgt, j, jx, mode, slip, M.tick)
        assert abs(got[0] - px) < 1e-9 and got[1] == je and got[2] == int(why), ("exit", i, j, got, px, je, why)
    return int(min(k, log.shape[0]))
