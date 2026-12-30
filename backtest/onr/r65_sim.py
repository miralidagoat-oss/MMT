#!/usr/bin/env python3
"""Round 65 (PREREG_R65.md): one account of any futures prop firm, by that firm's rules, traded with the book.

r60_sim.py knows the rules of Lucid, Topstep and Tradeify. This file has the same trades (r60_sim's own legs and fills) and every rule the other firms
add: a trailing maximum loss on open profit, activation fees, minimum days, consistency in funded accounts, buffers, caps by payout number, waiting
times, any number and size of qualifying days, hard daily limits, access that runs out, forced exits before the big news. r65_check.py proves that with
neutral settings both give the same result on every history. `plan_functions` is r60_sim.run_plan itself with these accounts in it."""
import datetime as dt
import inspect
import math
import os
import re
import sys

import numpy as np
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_sim as M  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PV, TK = M.PV, M.TK
COLS = ("TARGET MLL TRAIL LOCK DLL HARD MAXN SHARE CONS PASSC MIND DAYS DCAP ENEWS EFLAT PRICE MONTHLY ACT PERMONTH KEEP FMLL FTRAIL FLOCK FPAYLOCK FMAXN "
        "FDLL FHARD QN QN2 QD QSHARE WAIT WINDOW FC1 FC2 FC3 CBASE FIRST REQ GOAL HALFNEW BUF TAKE MINPAY NPAY LIFE SPLIT SPLIT0 SPLITAT KEEPC FFLAT INACT BUDGET ABANDON "
        "REF ORB MODE FIXED C1 C2 C3 C4 C5 C6 STAGE2 ZERO FAM NEWONLY CAP30 FMONTHLY FEE2 S1 S2 S3 S4 HOLD TOTAL REST MQD FDCAP DLLOFF FTCAP NOON").split()
(TARGET, MLL, TRAIL, LOCK, DLL, HARD, MAXN, SHARE, CONS, PASSC, MIND, DAYS, DCAP, ENEWS, EFLAT, PRICE, MONTHLY, ACT, PERMONTH, KEEP, FMLL, FTRAIL, FLOCK,
 FPAYLOCK, FMAXN, FDLL, FHARD, QN, QN2, QD, QSHARE, WAIT, WINDOW, FC1, FC2, FC3, CBASE, FIRST, REQ, GOAL, HALFNEW, BUF, TAKE, MINPAY, NPAY, LIFE, SPLIT, SPLIT0, SPLITAT,
 KEEPC, FFLAT, INACT, BUDGET, ABANDON, REF, ORB, MODE, FIXED, C1, C2, C3, C4, C5, C6, STAGE2, ZERO, FAM, NEWONLY, CAP30, FMONTHLY, FEE2, S1, S2, S3, S4, HOLD, TOTAL, REST,
 MQD, FDCAP, DLLOFF, FTCAP, NOON) = range(len(COLS))
NCOL, NST = len(COLS), 16
NONE = 1e18
# one row of numbers per session, and the bars
SCOL = 20
(sADR, sHALF, sNEWS, sON, sOD, sE0, sE1, sA0, sB0, sA1, sB1, sL0, sL1, sL2, sL3, sH0, sH1, sH2, sH3, sCOST) = range(SCOL)
(bO, bC, bMIN, bMAX, bH, bL, bU0, bU1, bU2, bD0, bD1, bD2) = range(12)


def row(price=0.0, off=0.0, target=0.0, mll=1000.0, monthly=0.0, act=0.0, permonth=1e9, keep=0.0, intra=0, lock=100.0, dll=None, hard=0, maxn=50, cons=None, passc=None, share=None,
        mind=1, mqd=-NONE, days=1e9, dcap=NONE, eflat=0, fmll=None, fintra=0, flock=None, fpaylock="lock", fmaxn=None, fdll=None, fhard=0, qn=0, qn2=None, qd=-NONE, qshare=0.0, wait=0, window=0,
        fcons=0.0, cbase=0, first=0.0, req=0.0, goal=0.0, halfnew=0, buf=0.0, take=1.0, minpay=0.0, npay=NONE, life=NONE, split=0.9, split0=None, splitat=0.0, keepc=0.0,
        fflat=0, inact=0, orb=0, mode=0, fixed=0.0, caps=NONE, newonly=0, cap30=NONE, fmonthly=0.0, fee2=1, hold=0.0, total=NONE, rest=0.0, fdcap=NONE, dlloff=0,
        ftcap=NONE, noon=0):
    """one account type. off: a code that takes this much off the first month only. lock: where the evaluation's floor stops (dollars from the start; "static": it never moves; "never": it never stops); flock: the same when funded
    (as the evaluation's if not given); fpaylock: the floor after the first payout ("lock": where it stops, "stay": payouts don't move it). cons: the firm's rule (best day at
    most this share of the profit); share: the part of the target one trade may make (the rule's share, else the whole). mind days (each with at least mqd) to pass.
    qn days of at least qd (and at least qshare of the best
    day) before a payout, qn2 after the first one; window: payouts only on the 5th-8th and 20th-23rd of a month; first: profit needed for the first payout, req: for every one; goal: new profit since
    the last payout. fcons: the best day's share at most, of the profit since the last payout (cbase 0), of all profit (1) or of the amount asked for (2); 3: the best day of all
    against the profit since the last payout. newonly: only profit made since the last payout
    can be paid; cap30: paid at most in the first 30 days; fmonthly: what a funded account costs a month (in worth() only); fee2: does the monthly price go on in a second stage. split: my share, or three or
    five of them: of the first payout, the second and so on, the last for every later one. hold: a payout only while all profit (paid included) is at least this share of its highest close.
    total: the account ends at the close on which all its profit (paid included) has reached this: the trader is called up to a live account; of the profit still in it the share `rest` is paid.
    fdcap: a funded day counts at most this much; dlloff: the funded daily limit ends when the floor has stopped. ftcap: a funded trade's profit is taken at this many dollars (the evaluation's
    trades have share for that); noon: the account never takes the overnight trade (1), or takes it only in the evaluation (2, round 68)."""
    assert ftcap >= NONE or not (fintra or orb or mode == 9)
    f = lambda x, m: -m if x == "static" else NONE if x == "never" else x        # noqa: E731
    fmll = mll if fmll is None else fmll
    flock = lock if flock is None else flock
    if fpaylock == "lock":
        fpaylock = np.nan if flock in ("static", "never") else flock
    elif fpaylock == "stay":
        fpaylock = np.nan
    split = list(split) if isinstance(split, (list, tuple)) else [split]
    s1, s2, s3, s4, split = split + [split[-1]] * (5 - len(split))
    m, fc = fmll / 1000.0, (list(fcons) if isinstance(fcons, (list, tuple)) else [fcons] * 3)
    caps = list(caps) if isinstance(caps, (list, tuple)) else [caps]
    caps += [caps[-1]] * (6 - len(caps))
    r = np.zeros(NCOL)
    r[[TARGET, MLL, TRAIL, LOCK, DLL, HARD, MAXN, SHARE, CONS, PASSC]] = [target, mll, intra, f(lock, mll), NONE if dll is None else dll, hard, maxn,
                                                                         share if share is not None else cons if cons else 1.0, cons or 0.0, passc or cons or NONE]
    r[[MIND, DAYS, DCAP, ENEWS, EFLAT, PRICE, MONTHLY, ACT, PERMONTH, KEEP]] = [mind, days, dcap, 1, eflat, price - off, monthly, act, permonth, keep]
    r[[FMLL, FTRAIL, FLOCK, FPAYLOCK, FMAXN, FDLL, FHARD]] = [fmll, fintra, f(flock, fmll), fpaylock, maxn if fmaxn is None else fmaxn, NONE if fdll is None else fdll, fhard]
    r[[QN, QN2, QD, QSHARE, WAIT, WINDOW]] = [qn, qn if qn2 is None else qn2, qd, qshare, wait, window]
    r[[FC1, FC2, FC3, CBASE, FIRST, REQ, GOAL, HALFNEW, BUF, TAKE, MINPAY, NPAY, LIFE]] = [*fc, cbase, first, req, goal, halfnew, buf, take, minpay, npay, life]
    r[[SPLIT, SPLIT0, SPLITAT, KEEPC, FFLAT, INACT, ORB, MODE, FIXED]] = [split, split if split0 is None else split0, splitat, keepc, fflat, inact, orb, mode, fixed]
    r[[BUDGET, ABANDON, REF]] = 600.0 * m, 200.0 * m, 350.0 * m
    r[[C1, C2, C3, C4, C5, C6]] = caps
    r[[NEWONLY, CAP30, FMONTHLY, FEE2, S1, S2, S3, S4, HOLD, TOTAL, REST, MQD, FDCAP, DLLOFF]] = newonly, cap30, fmonthly, fee2, s1, s2, s3, s4, hold, total, rest, mqd, fdcap, dlloff
    r[[FTCAP, NOON]] = ftcap, noon
    return r


# ------------------------------------------------------------------------------------------------ prices: exits before the news, open profit bar by bar
def dates(name):
    return {int((dt.date.fromisoformat(x.strip()) - dt.date(1970, 1, 1)).days) for x in open(os.path.join(HERE, name)) if x.strip() and not x.startswith("#")}


@njit(cache=True)
def _path_walk(o, h, l, c, a, b, side, E0, sd, td, slip, cost, up, dn):
    """r60_sim._walk with one contract's open profit in every bar: at the bar's best and at its worst price; after the exit the result"""
    stop, tgt = E0 - side * sd, E0 + side * td
    for j in range(a, b):
        hi, lo = ((h[j] - E0), (l[j] - E0)) if side == 1 else ((E0 - l[j]), (E0 - h[j]))
        if (side == 1 and l[j] <= stop) or (side == -1 and h[j] >= stop):
            px = stop
            if (side == 1 and o[j] <= stop) or (side == -1 and o[j] >= stop):
                px = o[j]
            x = (px - side * slip - E0) * side * PV - cost
            up[j], dn[j] = max(x, hi * PV - cost), x
            up[j + 1:b], dn[j + 1:b] = x, x
            return x
        if (side == 1 and h[j] >= tgt + TK) or (side == -1 and l[j] <= tgt - TK):
            x = (tgt - E0) * side * PV - cost
            up[j], dn[j] = x, lo * PV - cost
            up[j + 1:b], dn[j + 1:b] = x, x
            return x
        up[j], dn[j] = hi * PV - cost, lo * PV - cost
    return (c[b - 1] - side * slip - E0) * side * PV - cost if b > a else -cost


@njit(cache=True)
def _path_pyr(o, h, l, c, a, b, side, E0, A, slip, cost, up, dn):
    """r60_sim._pyr with its open profit in every bar"""
    stp, best, e2 = E0 - side * 0.35 * A, E0, np.nan
    for j in range(a, b):
        hi, lo = (h[j], l[j]) if side == 1 else (l[j], h[j])                     # the bar's best and worst price for this side
        if (side == 1 and l[j] <= stp) or (side == -1 and h[j] >= stp):
            px = stp
            if (side == 1 and o[j] <= stp) or (side == -1 and o[j] >= stp):
                px = o[j]
            px -= side * slip
            x = (px - E0) * side * PV - cost + ((px - e2) * side * PV - cost if not np.isnan(e2) else 0.0)
            y = (hi - E0) * side * PV - cost + ((hi - e2) * side * PV - cost if not np.isnan(e2) else 0.0)
            up[j], dn[j] = max(x, y), x
            up[j + 1:b], dn[j + 1:b] = x, x
            return x
        best = max(best, h[j]) if side == 1 else min(best, l[j])
        if np.isnan(e2) and (best - E0) * side >= 0.15 * A:
            lvl = E0 + side * 0.15 * A
            e2 = (o[j] if (o[j] - lvl) * side > 0 else lvl) + side * slip
            stp = max(stp, E0) if side == 1 else min(stp, E0)
            lo = max(lo, stp) if side == 1 else min(lo, stp)                     # the second contract came with its stop at the first one's price
        two = not np.isnan(e2)
        up[j] = (hi - E0) * side * PV - cost + ((hi - e2) * side * PV - cost if two else 0.0)
        dn[j] = (lo - E0) * side * PV - cost + ((lo - e2) * side * PV - cost if two else 0.0)
        t = best - side * 0.25 * A
        stp = max(stp, t) if side == 1 else min(stp, t)
    px = c[b - 1] - side * slip
    return (px - E0) * side * PV - cost + ((px - e2) * side * PV - cost if not np.isnan(e2) else 0.0)


@njit(cache=True)
def _path_ib(o, h, l, c, a, e, b, hi, lo, only, A, slip, cost, up, dn):
    """r60_sim._ib with its open profit in every bar of a..b"""
    buy, sell = hi + TK, lo - TK
    for j in range(a, e + 1):
        u, d = h[j] >= buy and only >= 0, l[j] <= sell and only <= 0
        if u and d:
            return 0.0
        if u or d:
            s = 1 if u else -1
            E0 = (max(buy, o[j]) if u else min(sell, o[j])) + s * slip
            best, bad = (h[j] - E0, l[j] - E0) if s == 1 else (E0 - l[j], E0 - h[j])
            if -bad >= 0.25 * A:
                x = -0.25 * A * PV - cost - slip * PV
                up[j:b + 1], dn[j:b + 1] = x, x
                return x
            up[j], dn[j] = max(best, 0.0) * PV - cost, min(bad, 0.0) * PV - cost
            return _path_walk(o, h, l, c, j + 1, b + 1, s, E0, 0.25 * A, 0.5 * A, slip, cost, up, dn)
    return 0.0


class Data:
    """r60_sim.Data `D` and what the other firms' rules need: `tup()` = (one row of numbers per session, the same with everything closed before CPI, the jobs report and FOMC,
    the bars with one contract's open profit at each bar's best and worst price for the overnight trade, the drive and the first-hour breakout, and which of the two comes first in
    a bar: 0 the best (careful), 1 the worst)."""

    def __init__(self, D, order=0):
        S, K, n = D.S, D.K, len(D.o)
        self.D, self.day, self.mon, self.slip, self.comm, self.K = D, D.day, D.mon, D.slip, D.comm, D.K
        self.order = order
        up, dn = np.zeros((3, n)), np.zeros((3, n))
        am, pm = dates("cpi_dates.txt") | dates("nfp_dates.txt"), dates("fomc_dates.txt")
        w, leg, has = D.w.copy(), D.leg.copy(), D.has.copy()
        t = S.S[S.days[0]]["rng"][4]
        s_all, _ = E.sess_cols(t)
        self.cut = np.zeros((K, 2), bool)
        for k, d in enumerate(S.days):
            r, A, z, cost = S.S[d], D.adr[k], D.scale[k], D.cost[k]
            if np.isnan(A):
                continue
            P = (D.o, D.h, D.l, D.c)
            a, b, a2, b2 = D.w[k, :4]
            if D.on[k] != 0:
                E0 = D.e[k, 0] + D.on[k] * D.slip
                x = _path_walk(*P, a, b, D.on[k], E0, 0.5 * A, NONE, D.slip, cost, up[0], dn[0])
                assert x == D.leg[k, 0]
            if D.od[k] != 0:
                E0 = D.e[k, 1] + D.od[k] * D.slip
                assert _path_pyr(*P, a2, b2, D.od[k], E0, A, D.slip, cost, up[1], dn[1]) == D.leg[k, 1]
            i2 = int(np.searchsorted(t, r["od"]["t"])) + 1 if "od" in r else 0          # the drive window's first bar in the file
            if "ib" in r:
                ib = r["ib"]
                j0 = a2 + ib["arm"] + 1 - i2
                assert D.o[j0] == S.S[d]["rng"][0][ib["arm"] + 1] * z and b2 - 1 == a2 + ib["eod"] - i2
                x = _path_ib(*P, j0, min(a2 + ib["end"] - i2, b2 - 1), b2 - 1, ib["H"] * z, ib["L"] * z, int(D.od[k]), A, D.slip, cost, up[2], dn[2])
                assert abs(x - D.leg[k, 2]) < 1e-9
            # flat before the news: the overnight trade at the 08:25 close, the day's trades at the 13:55 close
            if int(d) in am and D.on[k] != 0:
                i1 = int(np.searchsorted(t, r["on"]["t"])) + 1
                b1 = a + int((s_all[i1:i1 + b - a] <= 865 - S.tf).sum())
                if b1 < b:
                    self.cut[k, 0], w[k, 1] = True, b1
                    E0 = D.e[k, 0] + D.on[k] * D.slip
                    leg[k, 0] = (M._walk(*P, a, b1, D.on[k], E0, 0.5 * A, NONE, D.slip)[0] - E0) * D.on[k] * PV - cost
            if int(d) in pm and "od" in r:
                b1 = a2 + int((s_all[i2:i2 + b2 - a2] <= 1195 - S.tf).sum())
                if b1 < b2:
                    self.cut[k, 1], w[k, 3] = True, b1
                    if D.od[k] != 0:
                        E0 = D.e[k, 1] + D.od[k] * D.slip
                        leg[k, 1] = M._pyr(*P, a2, b1, D.od[k], E0, A, D.slip, cost)
                        leg[k, 3] = (M._walk(*P, a2, b1, D.od[k], E0, 0.10 * A, 1.0 * A, D.slip)[0] - E0) * D.od[k] * PV - cost
                    if "ib" in r and j0 < b1:
                        q, x = M._ib(*P, j0, min(a2 + ib["end"] - i2, b1 - 1), b1 - 1, ib["H"] * z, ib["L"] * z, int(D.od[k]), A, D.slip, cost)
                        leg[k, 2], has[k, 2] = x, bool(q)
        adr, half, news, on, od, w0, e, leg0, has0, o, c, cmin, cmax, cost_, _, _ = D.tup()
        f = lambda ww, ll, hh: np.ascontiguousarray(np.column_stack([adr, half, news, on, od, e, ww[:, :4], ll[:, :4], hh[:, :4], cost_]).astype(float))      # noqa: E731
        self.t = f(w0, leg0, has0), f(w, leg, has), np.ascontiguousarray(np.vstack([o, c, cmin, cmax, D.h, D.l, up, dn])).astype(float)
        assert self.t[0].shape == (K, SCOL) and self.t[2].shape == (12, n)

    def tup(self):
        return self.t + (self.order,)


# ------------------------------------------------------------------------------------------------ one account, one session
@njit(cache=True)
def _floor(peak, mll, lock):
    return lock if peak >= mll + lock else peak - mll


@njit(cache=True)
def _first(B, i, a, b, v, below):
    """first bar in [a, b) whose running extreme in row i is at or below (above) v, else b"""
    lo, hi = a, b
    while lo < hi:
        m = (lo + hi) // 2
        x = B[i, m]
        if (below and x <= v) or (not below and x >= v):
            hi = m
        else:
            lo = m + 1
    return lo


@njit(cache=True)
def _bracket(B, a, b, side, E0, sd, td, slip):
    """r60_sim.bracket that also says in which bar (and how: 0 time, 1 stop, 2 target) the trade ended"""
    if b <= a:
        return E0, a - 1, 0
    if side == 1:
        js, jt = _first(B, bMIN, a, b, E0 - sd, True), _first(B, bMAX, a, b, E0 + td + TK, False)
    else:
        js, jt = _first(B, bMAX, a, b, E0 + sd, False), _first(B, bMIN, a, b, E0 - td - TK, True)
    if js < b and js <= jt:
        px = E0 - side * sd
        if (side == 1 and B[bO, js] <= px) or (side == -1 and B[bO, js] >= px):
            px = B[bO, js]
        return px - side * slip, js, 1
    if jt < b:
        return E0 + side * td, jt, 2
    return B[bC, b - 1] - side * slip, b - 1, 0


@njit(cache=True)
def ev(DD, T, st, r, age, slip, comm):
    """One session of an evaluation. st = [profit, peak, best day, days traded]; returns (0 open, 1 passed, -1 lost), traded."""
    S = DD[1] if T[EFLAT] > 0 else DD[0]
    if age >= T[DAYS]:
        return -1, 0
    m = T[MLL] / 1000.0
    fl = _floor(st[1], T[MLL], T[LOCK])
    cushion = st[0] - fl
    if cushion < 50.0 * m:
        return -1, 0
    if T[MQD] <= 0 and st[3] > 0 and st[0] >= max(T[TARGET], st[2] / T[PASSC]):      # the goal is reached and only days are missing: a token trade
        st[3] += 1
        return (1 if st[3] >= T[MIND] else 0), 1
    day, tr, pk = 0.0, 0, st[1]
    A = S[r, sADR]
    if not np.isnan(A):
        q, s = -1, 0
        if S[r, sON] != 0 and T[NOON] != 1 and not (T[ENEWS] > 0 and S[r, sNEWS] != 0):
            q, s = 0, int(S[r, sON])
        elif S[r, sOD] != 0 and S[r, sHALF] == 0:
            q, s = 1, int(S[r, sOD])
        if q >= 0:
            B, cost = DD[2], S[r, sCOST]
            sl = min(min(600.0 * m, cushion - 5.0 * m), T[DLL] - (10.0 * m if T[HARD] > 0 else 0.0))
            need = max(T[TARGET], st[2] / T[CONS]) if T[CONS] > 0 else T[TARGET]
            tp = max(20.0 * m, min(T[TARGET] * T[SHARE], max(need - st[0], 0.0) + 15.0 * m))
            if T[MQD] > 0:                                          # a day counts only with this profit
                tp = max(tp, T[MQD] + 15.0 * m)
            tp = min(tp, T[DCAP])
            n = max(1.0, min(T[MAXN], math.floor((sl + tp) / (A * PV) + 0.5)))
            sl -= n * comm
            k = n * PV
            sd, td = sl / k, tp / k
            E0 = S[r, sE0 + q] + s * slip
            a = int(S[r, sA0 + 2 * q])
            px, jx, how = _bracket(B, a, int(S[r, sB0 + 2 * q]), s, E0, sd, td, slip)
            day = (px - E0) * s * k - n * cost
            tr = 1
            if T[TRAIL] > 0:                                        # the floor follows the open profit
                first = DD[3]
                base = st[0] - n * cost
                for j in range(a, jx + 1):
                    best, bad = ((B[bH, j] - E0), (B[bL, j] - E0)) if s == 1 else ((E0 - B[bL, j]), (E0 - B[bH, j]))
                    if j == jx and how == 1:
                        bad = (px - E0) * s
                    if j == jx and how == 2:
                        best = td
                    if first == 1 or (j == jx and how == 2):
                        if base + k * bad <= _floor(pk, T[MLL], T[LOCK]):
                            return -1, 1
                        pk = max(pk, base + k * best)
                    else:
                        pk = max(pk, base + k * best)
                        if base + k * bad <= _floor(pk, T[MLL], T[LOCK]):
                            return -1, 1
                fl = _floor(pk, T[MLL], T[LOCK])
    st[0] += day
    if tr:
        st[2] = max(st[2], day)
        st[3] += day >= T[MQD]
    if st[0] <= fl or (T[HARD] > 0 and day <= -T[DLL]):
        return -1, tr
    st[1] = max(pk, st[0])
    if st[0] >= max(T[TARGET], st[2] / T[PASSC]) and st[3] >= T[MIND]:
        return 1, tr
    return 0, tr


@njit(cache=True)
def _taken(B, iu, il, a, b, leg, n, cap):
    """n contracts of a leg (one contract's result: leg) whose profit is taken at cap dollars: when a bar goes $1 a contract beyond it; in the bar that hits the stop the stop comes first"""
    for j in range(a, b):
        if abs(B[il, j] - leg) < 1e-6 and (j == b - 1 or (abs(B[iu, j + 1] - leg) < 1e-6 and abs(B[il, j + 1] - leg) < 1e-6)):
            break
        if n * (B[iu, j] - 1.0) >= cap:
            return cap
    return min(n * leg, cap)


@njit(cache=True)
def _book(S, r, n, room, orb, B, cap, noon):
    """r60_sim.book_day: the overnight trade, the drive, Topstep's opening-range trade (orb) and the first-hour breakout, each if its full stop still fits the day's budget.
    cap: a trade's profit is taken there; noon: without the overnight trade. Returns (traded, $)."""
    used, day, tr = 0.0, 0.0, 0
    A = S[r, sADR] * PV * n
    a, b = int(S[r, sA1]), int(S[r, sB1])
    if S[r, sH0] != 0 and noon == 0 and used + 0.5 * A <= room:
        day += n * S[r, sL0] if cap >= NONE else _taken(B, bU0, bD0, int(S[r, sA0]), int(S[r, sB0]), S[r, sL0], n, cap)
        used += 0.5 * A
        tr = 1
    if S[r, sHALF] == 0:
        if S[r, sH1] != 0 and used + 0.35 * A <= room:
            day += n * S[r, sL1] if cap >= NONE else _taken(B, bU1, bD1, a, b, S[r, sL1], n, cap)
            used += 0.35 * A
            tr = 1
        if orb and S[r, sH3] != 0 and used + 0.10 * A <= room:
            day += n * S[r, sL3]
            used += 0.10 * A
            tr = 1
        if S[r, sH2] != 0 and used + 0.25 * A <= room:
            day += n * S[r, sL2] if cap >= NONE else _taken(B, bU2, bD2, a, b, S[r, sL2], n, cap)
            tr = 1
    return tr, day


@njit(cache=True)
def _book_open(DD, S, r, n, room, start, pk, mll, lock, fixed, noon):
    """_book with a floor that follows the open profit: the same legs in the same order inside the budget, then their open profit bar by bar. fixed: the floor stands there (after
    a payout). Returns (traded, $, peak, lost)."""
    B, first = DD[2], DD[3]
    used, A = 0.0, S[r, sADR] * PV * n
    t0 = t1 = t2 = 0
    if S[r, sH0] != 0 and noon == 0 and used + 0.5 * A <= room:
        t0 = 1
        used += 0.5 * A
    if S[r, sHALF] == 0:
        if S[r, sH1] != 0 and used + 0.35 * A <= room:
            t1 = 1
            used += 0.35 * A
        if S[r, sH2] != 0 and used + 0.25 * A <= room:
            t2 = 1
    x = start
    for part in range(2):
        if (part == 0 and not t0) or (part == 1 and not (t1 or t2)):
            continue
        for j in range(int(S[r, sA0 + 2 * part]), int(S[r, sB0 + 2 * part])):
            hi = x + n * (B[bU0, j] if part == 0 else t1 * B[bU1, j] + t2 * B[bU2, j])
            lo = x + n * (B[bD0, j] if part == 0 else t1 * B[bD1, j] + t2 * B[bD2, j])
            if first == 0:
                pk = max(pk, hi)
            if lo <= (fixed if fixed == fixed else _floor(pk, mll, lock)):
                return 1, 0.0, pk, True
            pk = max(pk, hi)
        x += n * (S[r, sL0] if part == 0 else t1 * S[r, sL1] + t2 * S[r, sL2])
        pk = max(pk, x)
    return (1 if t0 or t1 or t2 else 0), x - start, pk, False


@njit(cache=True)
def _month_day(d):
    """the day of the month of a day number (days since 1970)"""
    z = int(d) + 719468
    e = z - (z // 146097) * 146097
    y = (e - e // 1460 + e // 36524 - e // 146096) // 365
    n = e - (365 * y + y // 4 - y // 100)
    return n - (153 * ((5 * n + 2) // 153) + 2) // 5 + 1


@njit(cache=True)
def fu(DD, T, st, r, d, orb):
    """One session of a funded account. st = [0 profit, 1 peak, 2 payouts, 3 qualifying days since the last payout, 4 profit after it, 5 paid in all, 6 best day since it, 7 its date,
    8 best day of all, 9-12 the dates of the last four qualifying days, 13 my share of the last payout, 14 first date + 1]; returns (0 open, 1 finished, -1 lost), gross payout, traded."""
    S = DD[1] if T[FFLAT] > 0 else DD[0]
    m = T[FMLL] / 1000.0
    if st[14] == 0.0:
        st[14], st[7] = d + 1, d
    fixed = T[FPAYLOCK] if st[2] > 0 else np.nan
    fl = fixed if fixed == fixed else _floor(st[1], T[FMLL], T[FLOCK])
    cushion = st[0] - fl
    if cushion < T[ABANDON] or (T[INACT] > 0 and d - st[14] + 1 >= 30 and d - st[9] > 30):
        return -1, 0.0, 0
    day, tr, pk, lost = 0.0, 0, st[1], False
    dl = NONE if T[DLLOFF] > 0 and fl >= T[FLOCK] else T[FDLL]
    A = S[r, sADR]
    if not np.isnan(A):
        n = max(1.0, min(T[FMAXN], math.floor(T[REF] / A + 0.5)))
        room = min(min(T[BUDGET], dl - (10.0 * m if T[FHARD] > 0 else 0.0)), cushion - 10.0 * m)
        if T[FTRAIL] > 0:
            tr, day, pk, lost = _book_open(DD, S, r, n, room, st[0], pk, T[FMLL], T[FLOCK], fixed, T[NOON])
        else:
            tr, day = _book(S, r, n, room, orb, DD[2], T[FTCAP], T[NOON])
            day = min(day, T[FDCAP])
    st[0] += day
    if lost or st[0] <= (fixed if fixed == fixed else _floor(pk, T[FMLL], T[FLOCK])) or (T[FHARD] > 0 and day <= -dl):
        return -1, 0.0, tr
    st[1] = max(pk, st[0])
    st[15] = max(st[15], st[0] + st[5])
    if tr:
        st[6], st[8] = max(st[6], day), max(st[8], day)
        if day >= T[QD] and day >= T[QSHARE] * st[8]:
            st[3] += 1
            st[9], st[10], st[11], st[12] = st[10], st[11], st[12], d
    if st[0] + st[5] >= T[TOTAL]:                                   # called up: it ends here
        x = T[REST] * max(st[0] - T[BUF], 0.0)
        if x > 0.0:
            st[13] = x * T[SPLIT]
            st[0], st[5], st[2] = st[0] - x, st[5] + x, st[2] + 1
        return 1, x, tr
    made = st[0] - st[4]                                            # since the last payout
    if st[0] + st[5] < T[HOLD] * st[15] - 1e-9:
        return 0, 0.0, tr
    if (st[3] < (T[QN] if st[2] == 0 else T[QN2]) or d - st[7] < T[WAIT] or made <= 0.0 or st[0] < T[REQ]
            or (st[0] < T[FIRST] if st[2] == 0 else made < T[GOAL])):
        return 0, 0.0, tr
    if T[WINDOW] > 0:
        q = _month_day(d)
        if not (5 <= q <= 8 or 20 <= q <= 23):
            return 0, 0.0, tr
    k = int(st[2])
    fc = T[FC1 + min(k, 2)]
    if fc > 0 and ((T[CBASE] == 0 and st[6] > fc * made + 1e-9) or (T[CBASE] == 1 and st[8] > fc * (st[0] + st[5]) + 1e-9) or
                   (T[CBASE] == 3 and st[8] > fc * made + 1e-9)):
        return 0, 0.0, tr
    x = min(T[C1 + min(k, 5)], T[TAKE] * (min(st[0] - T[BUF], made) if T[NEWONLY] > 0 else st[0] - T[BUF]))
    if T[HALFNEW] > 0 and k > 0:                                    # at least half of a payout must be new profit
        x = min(x, 2.0 * made)
    after = T[FPAYLOCK] if T[FPAYLOCK] == T[FPAYLOCK] else _floor(st[1], T[FMLL], T[FLOCK])
    x = min(min(x, st[0] - after - T[KEEPC] * T[FMLL]), T[LIFE] - st[5])
    if d - st[14] + 1 < 30:
        x = min(x, T[CAP30] - st[5])
    if x <= 0.0 or x < T[MINPAY] - 1e-9 or (fc > 0 and T[CBASE] == 2 and st[6] > fc * x + 1e-9):
        return 0, 0.0, tr
    low = max(0.0, min(x, T[SPLITAT] - st[5]))
    st[13] = low * T[SPLIT0] + (x - low) * (T[S1 + k] if k < 4 else T[SPLIT])
    st[0] -= x
    st[4], st[5], st[6], st[7], st[3] = st[0], st[5] + x, 0.0, d, 0.0
    st[2] += 1
    return (1 if st[2] >= T[NPAY] or st[5] >= T[LIFE] - 1e-9 else 0), x, tr


# ------------------------------------------------------------------------------------------------ one account from the first day to the last
@njit(cache=True)
def _evs(DD, T, H, cal, slip, comm, out):
    """per history: passed (1, 0; nan: still open at the end), sessions, calendar days"""
    st = np.zeros(NST)
    for i in range(H.shape[0]):
        st[:] = 0
        out[i, :] = np.nan
        for k in range(H.shape[1]):
            s, _ = ev(DD, T, st, H[i, k], cal[k] - cal[0], slip, comm)
            if s != 0:
                out[i, 0], out[i, 1], out[i, 2] = 1.0 if s == 1 else 0.0, k + 1, cal[k] - cal[0]
                break


@njit(cache=True)
def _fus(DD, T, H, cal, slip, comm, orb, out):
    """per history: paid to me, payouts, sessions lived, gross"""
    st = np.zeros(NST)
    for i in range(H.shape[0]):
        st[:] = 0
        me, n, gross, k = 0.0, 0, 0.0, 0
        for k in range(H.shape[1]):
            if T[MODE] == 9:                                        # the target a second time, then a fixed payout
                s, _ = ev(DD, T, st, H[i, k], cal[k] - cal[0], slip, comm)
                x = T[FIXED] if s == 1 else 0.0
                st[13] = x * T[SPLIT]
            else:
                s, x, _ = fu(DD, T, st, H[i, k], cal[k], orb)
            if x > 0:
                me += st[13]
                gross += x
                n += 1
            if s != 0:
                break
        out[i, 0], out[i, 1], out[i, 2], out[i, 3] = me, n, k + 1, gross


def evaluation(X, T, H):
    a = np.empty((len(H), 3))
    _evs(X.tup(), T, H, X.day, X.slip, X.comm, a)
    return a


def account(X, T, H):
    b = np.empty((len(H), 4))
    _fus(X.tup(), T, H, X.day, X.slip, X.comm, 1 if T[ORB] > 0 else 0, b)
    return b


def worth(T, a, b, a2=None):
    """what one bought evaluation is worth. a: evaluation() of the first stage, a2: of a second one (its own row), b: account()"""
    ok = ~np.isnan(a[:, 0])
    p, le = a[ok, 0].mean(), a[ok, 1].mean()
    fee, first = T[PRICE] + p * T[ACT] + T[MONTHLY] * (1 + np.floor(a[ok, 2] / 30.0)).mean(), p
    if a2 is not None:
        two = ~np.isnan(a2[:, 0])
        both = ok & two & (np.nan_to_num(a[:, 0]) == 1)
        if T[FEE2] > 0:                                             # the monthly fee goes on in the second stage
            fee += T[MONTHLY] * p * (np.floor((a[both, 2] + a2[both, 2]) / 30.0) - np.floor(a[both, 2] / 30.0)).mean()
        le, p = le + p * a2[two, 1].mean(), p * a2[two, 0].mean()
    v, lf, never = (b[:, 0] - T[FMONTHLY] * np.ceil(b[:, 2] / 21.0)).mean(), b[:, 2].mean(), (b[:, 1] == 0).mean()
    net = p * v - fee
    return dict(passed=p, first=first, eval_sessions=le, fee=fee, payouts=b[:, 1].mean(), mine=v, never=never, ever=p * (1 - never), lived=lf, median=float(np.median(b[:, 2])),
                net=net, per_dollar=net / fee, per_slot=net / (le + p * lf))


# ------------------------------------------------------------------------------------------------ the whole business: r60_sim.run_plan with these accounts
REFUSES = (("    lucid25, topstep25 = LV[0, 0, 0], LV[1, 0, 0]\n", "    LV, FP = LV.copy(), FP.copy()\n    lucid25, topstep25 = LV[0, 0, 0], LV[1, 0, 0]\n    waits, refused = True, False\n", 1),
           ("                    if amt > 0:\n", "                    if amt > 0 and f == 0 and waits:\n                        amt, s, refused = 0.0, -1, True\n                    if amt > 0:\n", 1),
           # at the end of that day everything there is closed; LV[3] (Lucid as in the plan) takes its place, with the accounts that firm 2 (Lucid as the third firm) has open
           ("        nf = no = 0\n        for i in range(na):\n", "        if refused and waits:\n            waits = False\n            for i in range(na):\n                if firm[i] == 0:\n                    state[i] = 0\n"
            "                elif firm[i] == 2:\n                    firm[i] = 0\n            LV[0, :, :] = LV[3, :, :]\n            FP[0, 2:] = FP[3, 2:]\n            N[0], tot[0] = int(FP[0, 2]), int(FP[0, 4] if reserve else FP[0, 3])\n"
            "            lucid25, level[0], FP[2, 0] = LV[0, 0, 0], 0, 1e9\n"
            "            gone[2], onf[2], joined[2] = True, False, False\n            when[14], when[15] = dd, own_total\n        nf = no = 0\n        for i in range(na):\n", 1))


# from session PRM[10] on LV[3] is the first firm: your own money and the plan's first steps go there; what is open at the first firm until then (Lucid) goes on as the third firm's
LATER = (("    lucid25, topstep25 = LV[0, 0, 0], LV[1, 0, 0]\n", "    LV, FP = LV.copy(), FP.copy()\n    lucid25, topstep25 = LV[0, 0, 0], LV[1, 0, 0]\n", 1),
         ("        for f in range(NF):\n            if not onf[f] or gone[f]:\n                continue\n            # a passed evaluation",
          "        if k - k0 == int(PRM[10]):\n            for i in range(na):\n                if firm[i] == 0:\n                    firm[i] = 2\n"
          "            LV[0, :, :] = LV[3, :, :]\n            FP[0, 2:] = FP[3, 2:]\n            N[0], tot[0] = int(FP[0, 2]), int(FP[0, 4] if reserve else FP[0, 3])\n"
          "            lucid25, level[0] = LV[0, 0, 0], 0\n            onf[2], N[2], life[2], life[0] = True, int(FP[2, 2]), life[0], 0.0\n"
          "        for f in range(NF):\n            if not onf[f] or gone[f]:\n                continue\n            # a passed evaluation", 1))


def plan_functions(refuses=False, later=False, more=(), names=None):
    """r60_sim's own text of the business, with this file's accounts, activation fees and columns put in; every change must be found exactly as often as stated here.
    refuses: the first firm refuses its first payout, closes everything there, and LV[3] takes its place (one of the cases of r65_run.py's whatif); later: LV[3] is the first firm
    from session PRM[10] on (r65_run.py's later). more, names: further changes and what they need (round 66)"""
    src = "\n".join(inspect.getsource(getattr(M, f)).replace("@njit(cache=True)", "@njit") for f in ("_open_n", "_open_type", "_need", "run_plan"))
    swaps = (("eval_step(D, T[typ[i]], st[i], r, d - born[i], slip, comm)", "ev(D, T[typ[i]], st[i], r, d - born[i], slip, comm)", 2),
             ("fund_step(D, T[typ[i]], st[i], r, orb[i])", "fu(D, T[typ[i]], st[i], r, d, orb[i])", 1),
             ("st = np.zeros((MAXA, 6))", "st = np.zeros((MAXA, NST))", 1),
             # a plan with two evaluation stages: a passed first one goes on as the second (T[STAGE2] = its row, which has the funded rules too)
             ("                if s == 1:\n                    state[i] = READY\n",
              "                if s == 1 and T[typ[i], STAGE2] > 0:\n                    typ[i] = int(T[typ[i], STAGE2])\n                    st[i, :] = 0.0\n"
              "                    if T[typ[i], DAYS] < 1e8:\n                        born[i] = d + 1\n"
              "                elif s == 1:\n                    state[i] = READY\n", 1),
             # an account whose firm calls its trader up at a total profit: every funded account of that firm closes with it
             ("                    if s != 0:\n                        state[i] = 0\n            # the evaluations",
              "                    if s != 0:\n                        state[i] = 0\n                        if s == 1 and T[typ[i], TOTAL] < 1e17:\n"
              "                            life[f] = 1e300\n            # the evaluations", 1),
             ("me = T[typ[i], F_SPLIT] * amt", "me = T[typ[i], F_SPLIT] * amt if T[typ[i], F_MODE] == 9 else st[i, 13]", 1),
             # an evaluation's activation fee is due when it becomes a funded account; without the money it waits
             ("                if first < 0 or nf >= N[f]:\n                    break\n",
              "                if first < 0 or nf >= N[f]:\n                    break\n"
              "                act = T[typ[first], ACT]\n"
              "                if act > 0:\n"
              "                    if own or (spare < act and own_total + act <= PRM[8]):\n"
              "                        if own_total + act > PRM[8]:\n"
              "                            break\n"
              "                        own_total += act\n"
              "                    elif spare < act:\n"
              "                        break\n"
              "                    else:\n"
              "                        spare -= act\n"
              "                    ev_total += act\n"
              "                    cnt[typ[first], 1] += act\n", 1),
             # your own money keeps enough back for the activation of what it has bought
             ("own_total + T[c, FLAT] + T[c, MONTHLY] > PRM[8]", "own_total + T[c, FLAT] + T[c, MONTHLY] + T[c, ACT] * (1 + _open_n(state, firm, f, na)) > PRM[8]", 2),
             ("    pr = T[c, FLAT] + T[c, MONTHLY]\n    for i in range(na):", "    pr = T[c, FLAT] + T[c, MONTHLY] + T[c, ACT]\n    for i in range(na):", 1))
    for a, b, n in swaps + (REFUSES if refuses else LATER if later else ()) + tuple(more):
        assert src.count(a) == n, (a, src.count(a))
        src = src.replace(a, b)
    ns = dict(np=np, njit=njit, ev=ev, fu=fu, NST=NST, MAXA=M.MAXA, EVALN=M.EVALN, READY=M.READY, FUNDED=M.FUNDED, FLAT=PRICE, MONTHLY=MONTHLY, KEEP=KEEP, FAM=FAM,
              PERMONTH=PERMONTH, E_GOLD=ZERO, STAGE2=STAGE2, DAYS=DAYS, F_ORB=ORB, F_MODE=MODE, F_SPLIT=SPLIT, F_CAP=FIXED, ACT=ACT, TOTAL=TOTAL)
    ns.update(names or {})
    used = set(re.findall(r"\b[EF]_[A-Z]+\b", src))
    assert used <= set(ns), used - set(ns)
    exec(compile(src, "r60_sim.run_plan with round 65's accounts", "exec"), ns)      # noqa: S102
    return ns["run_plan"]
