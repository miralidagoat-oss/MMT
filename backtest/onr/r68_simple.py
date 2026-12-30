#!/usr/bin/env python3
"""Round 68 (PREREG_R68.md): one order a day until the second payout, against the whole book, on Lucid 25K Flex accounts.

usage: ONR_OD_K=0.05 python3 -I r68_simple.py DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES]"""
import os
import sys

import numpy as np
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_sim as M  # noqa: E402
import r61_gold as G  # noqa: E402

PV, TK = 2.0, 0.25
SLIP, COMM = G.SLIP, 1.0
T = M.TYPES["L25f"]
PRICE, DAYS = 50.30, 252
FULL, FULLON, SIMPLE, SIMDRIVE = range(4)
NAMES = {"FULL": (FULL, FULL, 0.0), "FULL-ON (no funded overnight)": (FULL, FULLON, 0.0), "SIMPLE": (SIMPLE, SIMPLE, 0.0),
         "SIMPLE+DRIVE": (SIMDRIVE, SIMDRIVE, 0.0), "MIX-A evals FULL, funded SIMPLE": (FULL, SIMPLE, 0.0),
         "MIX-B evals SIMPLE, funded FULL": (SIMPLE, FULL, 0.0), "FULL, 1 in 4 trades missed": (FULL, FULL, 0.25)}
HALVES = {"Dec 2019 - Nov 2022": ("2019-12-02", "2022-11-30"), "Dec 2022 - Nov 2026": ("2022-12-01", "2026-11-20")}


# ------------------------------------------------------------------------------------------------ data
def worst_open(D, slip=SLIP):
    """[session, legs]: the worst open result of one contract a leg during the session, for every set of legs taken
    (1 overnight + 2 drive + 4 first hour): closed trades at their result, open ones at the bar's worst price."""
    W = np.zeros((D.K, 8))
    for k, d in enumerate(D.S.days):
        r, A, z = D.S.S[d], D.adr[k], D.scale[k]
        if np.isnan(A):
            continue
        on = 0.0
        if D.has[k, 0]:
            a, b = D.w[k, 0], D.w[k, 1]
            s = D.on[k]
            E0 = D.e[k, 0] + s * slip
            adv = D.l[a:b] if s == 1 else D.h[a:b]
            on = max(((adv - E0) * s).min() * PV, -0.5 * A * PV - slip * PV) - COMM
            on = min(on, D.leg[k, 0])
        n = D.w[k, 3] - D.w[k, 2]
        P = np.zeros((2, max(n, 1)))
        a = D.w[k, 2]
        o, h, l, c = (x[a:a + n] for x in (D.o, D.h, D.l, D.c))
        if D.has[k, 1]:
            s = D.od[k]
            E0 = D.e[k, 1] + s * slip
            stp, best, e2 = E0 - s * 0.35 * A, E0, None
            P[0] = D.leg[k, 1]
            for j in range(n):
                if (s == 1 and l[j] <= stp) or (s == -1 and h[j] >= stp):
                    break
                adv = l[j] if s == 1 else h[j]
                best = max(best, h[j]) if s == 1 else min(best, l[j])
                if e2 is None and (best - E0) * s >= 0.15 * A:
                    lvl = E0 + s * 0.15 * A
                    e2 = (o[j] if (o[j] - lvl) * s > 0 else lvl) + s * slip
                    stp = max(stp, E0) if s == 1 else min(stp, E0)
                P[0, j] = (adv - E0) * s * PV - COMM + ((adv - e2) * s * PV - COMM if e2 is not None else 0.0)
                t = best - s * 0.25 * A
                stp = max(stp, t) if s == 1 else min(stp, t)
        if D.has[k, 2]:
            i0 = r["i0"]                                              # the bars of the whole file: only this session's
            ib, rng = {q: v - i0 if q in ("arm", "end", "eod") else v for q, v in r["ib"].items()}, [x[i0:r["i1"]] * z for x in r["rng"][:4]]
            q0 = ib["eod"] - n + 1                                    # the window's first bar in the session's own count
            hi, lo = ib["H"] * z + TK, ib["L"] * z - TK
            for i in range(ib["arm"] + 1, ib["end"] + 1):
                up, dn = rng[1][i] >= hi and D.od[k] >= 0, rng[2][i] <= lo and D.od[k] <= 0
                if up or dn:
                    break
            s = 1 if up else -1
            E0 = (max(hi, rng[0][i]) if up else min(lo, rng[0][i])) + s * slip
            P[1, i - q0:] = D.leg[k, 2]
            stp, tgt = E0 - s * 0.25 * A, E0 + s * 0.5 * A
            for j in range(i, ib["eod"] + 1):
                adv, fav = (rng[2][j], rng[1][j]) if s == 1 else (rng[1][j], rng[2][j])
                if (adv - stp) * s <= 0 or (j > i and (fav - tgt) * s >= TK):
                    break
                P[1, j - q0] = (adv - E0) * s * PV - COMM
        for legs in range(8):
            real = D.leg[k, 0] if legs & 1 and D.has[k, 0] else 0.0
            day = ((P[0] if legs & 2 else 0.0) + (P[1] if legs & 4 else 0.0) + np.zeros(P.shape[1])).min()
            W[k, legs] = min(on if legs & 1 else 0.0, real + min(day, 0.0))
    return W


def prep(S, now=True):
    D = M.Data(None, SLIP, S=S, scale=G.NQ_NOW / G.level(S) if now else None)
    K = D.K
    ib = np.full((K, 5), np.nan)                 # high, low, close at 10:30, window index of the first live bar, of the last
    for k, d in enumerate(S.days):
        r = S.S[d]
        if "ib" in r and "od" in r:
            b, n = r["ib"], D.w[k, 3] - D.w[k, 2]
            q0 = b["eod"] - n + 1
            ib[k] = b["H"] * D.scale[k], b["L"] * D.scale[k], r["rng"][3][b["arm"]] * D.scale[k], b["arm"] + 1 - q0, min(b["end"], b["eod"]) - q0
    adr, half, news, on, od, w, e = D.tup()[:7]
    return D, (adr, half, news, on, od, w, e, D.leg, D.has, D.o, D.h, D.l, D.c, D.cmin, D.cmax, worst_open(D), ib)


def old_sessions(gd, last="2019-11-29"):
    """5-minute bars of round 59's 1-minute sessions up to `last` (a price feed until Nov 2018, then futures)"""
    out = []
    for f in ("NQ.npz", "ES.npz"):
        z = np.load(os.path.join(gd, f))
        q = z["days"] <= G.dn(last)
        d, O, H, L, C, end = (z[x][q] for x in ("days", "O", "H", "L", "C", "end"))
        t, o, h, l, c = [], [], [], [], []
        for i in range(len(d)):
            m = int(end[i]) // 5
            u = slice(0, 5 * m)
            t.append(int(d[i]) * 1440 - 360 + 5 * np.arange(m))
            for lst, v in ((o, O[i][u].reshape(m, 5)[:, 0]), (h, H[i][u].reshape(m, 5).max(1)), (l, L[i][u].reshape(m, 5).min(1)), (c, C[i][u].reshape(m, 5)[:, 4])):
                lst.append(v)
        out.append(tuple(np.concatenate(x) for x in (t, o, h, l, c)))
    return E.Sessions(out[0], out[1], tf=5)


# ------------------------------------------------------------------------------------------------ one session
@njit(cache=True)
def simple_day(X, r, n, room, cap, drive, miss):
    """the pasted rules: at most `room` dollars of risk and `cap` dollars of target; returns (traded, $)"""
    adr, half, news, on, od, w, e, leg, has, o, h, l, c, cmin, cmax, worst, ib = X
    if half[r] or np.isnan(ib[r, 0]):
        return 0, 0.0
    A, a0, b0 = adr[r], w[r, 2], w[r, 3]
    first, day, tr = a0 + int(ib[r, 3]), 0.0, 0
    if drive and od[r] != 0 and not miss[1]:
        s = od[r]
        E0 = e[r, 1] + s * SLIP
        stp, tgt, best = E0 - s * min(0.5 * A, (room - n * COMM) / (n * PV)), E0 + s * cap / (n * PV), E0
        px, why, tr = np.nan, 0, 1
        for j in range(a0, b0):
            if (l[j] <= stp) if s == 1 else (h[j] >= stp):
                px = stp
                if (o[j] - stp) * s <= 0:
                    px = o[j]
                px -= s * SLIP
                why = 1 if j < first else 2
                break
            if (h[j] >= tgt + TK) if s == 1 else (l[j] <= tgt - TK):
                px, why = tgt, 2
                break
            best = max(best, h[j]) if s == 1 else min(best, l[j])
            if (best - E0) * s >= 0.10 * A:
                stp = max(stp, E0) if s == 1 else min(stp, E0)
            if A < 500.0:
                t = best - s * 0.5 * A
                stp = max(stp, t) if s == 1 else min(stp, t)
        if why == 0:
            px = c[b0 - 1] - s * SLIP
        day = n * ((px - E0) * s * PV - COMM)
        if why != 1:                              # still open or at its target at 10:30
            return 1, day
    if miss[2]:
        return tr, day
    s = od[r]
    if s == 0:
        s = 1 if ib[r, 2] >= 0.5 * (ib[r, 0] + ib[r, 1]) else -1
    sd, td = min(0.25 * A, (room + min(day, 0.0) - n * COMM) / (n * PV)), min(0.5 * A, cap / (n * PV))
    if sd < 5.0:
        return tr, day
    lvl = ib[r, 0] + TK if s == 1 else ib[r, 1] - TK
    for j in range(first, a0 + int(ib[r, 4]) + 1):
        if (h[j] >= lvl) if s == 1 else (l[j] <= lvl):
            E0 = (max(lvl, o[j]) if s == 1 else min(lvl, o[j])) + s * SLIP
            if (E0 - (l[j] if s == 1 else h[j])) * s >= sd:
                return 1, day - n * (sd * PV + SLIP * PV + COMM)
            px, _, _ = M._walk(o, h, l, c, j + 1, b0, s, E0, sd, td, SLIP)
            return 1, day + n * ((px - E0) * s * PV - COMM)
    return tr, day


@njit(cache=True)
def ev_step(X, st, r, style, miss):
    adr, half, news, on, od, w, e, leg, has, o, h, l, c, cmin, cmax, worst, ib = X
    fl = 100.0 if st[1] >= 1100.0 else st[1] - 1000.0
    cushion = st[0] - fl
    if cushion < 50.0:
        return -1
    day, tr = 0.0, 0
    if not np.isnan(adr[r]):
        if style == FULL:
            q, s = -1, 0
            if on[r] != 0 and not news[r] and not miss[0]:
                q, s = 0, on[r]
            elif od[r] != 0 and not half[r] and not miss[1]:
                q, s = 1, od[r]
            if q >= 0:
                n, sd, td = M.eval_bracket(T, adr[r], cushion, st[2], st[0], COMM)
                E0 = e[r, q] + s * SLIP
                px = M.bracket(o, c, cmin, cmax, w[r, 2 * q], w[r, 2 * q + 1], s, E0, sd, td, SLIP)
                day, tr = n * ((px - E0) * s * PV - COMM), 1
        else:
            n = max(1.0, np.floor(1500.0 / (2.0 * adr[r]) + 0.5)) if adr[r] <= 500.0 else 1.0
            left = max(1250.0, st[2] / 0.4) - st[0]
            tr, day = simple_day(X, r, n, min(600.0, cushion - 5.0), max(20.0, min(500.0, left + 15.0)), style == SIMDRIVE, miss)
    st[0] += day
    if tr:
        st[2] = max(st[2], day)
    if st[0] <= fl:
        return -1
    st[1] = max(st[1], st[0])
    return 1 if st[0] >= max(1250.0, st[2] / 0.4) else 0


@njit(cache=True)
def fu_step(X, st, r, style, miss, opened):
    """st: result, peak, payouts, $100 days, result after the last payout"""
    adr, half, news, on, od, w, e, leg, has, o, h, l, c, cmin, cmax, worst, ib = X
    fl = 100.0 if st[2] > 0 or st[1] >= 1100.0 else st[1] - 1000.0
    cushion = st[0] - fl
    if cushion < (200.0 if style <= FULLON else 50.0):
        return -1, 0.0
    day = 0.0
    if not np.isnan(adr[r]):
        if style <= FULLON:
            n = max(1.0, min(10.0, np.floor(350.0 / adr[r] + 0.5)))
            room, used, A, legs = min(600.0, cushion - 10.0), 0.0, adr[r] * PV * n, 0
            for q, k in ((0, 0.5), (1, 0.35), (2, 0.25)):
                if has[r, q] and not miss[q] and (q == 0 or not half[r]) and not (q == 0 and style == FULLON) and used + k * A <= room:
                    day += n * leg[r, q]
                    used += k * A
                    legs += 1 << q
            if opened and cushion + n * worst[r, legs] <= 0.0:
                return -1, 0.0
        else:
            day = simple_day(X, r, 1.0, min(600.0, cushion - 10.0), 500.0, style == SIMDRIVE, miss)[1]
    st[0] += day
    if st[0] <= fl:
        return -1, 0.0
    st[1] = max(st[1], st[0])
    if day >= 100.0:
        st[3] += 1
    if st[3] >= 5 and st[0] >= 1000.0 and st[0] > st[4]:
        amt = min(1000.0, max(500.0, 0.5 * st[0]))
        st[0] -= amt
        st[4], st[3] = st[0], 0
        st[2] += 1
        return (1 if st[2] >= 4 else 0), amt
    return 0, 0.0


@njit(cache=True)
def business(X, rec, miss, es, fs, gap, most, opened):
    """one evaluation at the start, then one every `gap` sessions (at most `most`), at most five accounts open.
    Returns: session of payout 1 and 2 (9999: none), money, evaluations bought, passed, funded lost, payouts, lowest money"""
    st, state = np.zeros((5, 5)), np.zeros(5, np.int64)
    out = np.array([9999.0, 9999.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
    due = 0.0
    for k in range(len(rec)):
        if k >= due and out[3] < most:
            for i in range(5):
                if state[i] == 0:
                    state[i], st[i, :] = 1, 0.0
                    out[2] -= PRICE
                    out[3] += 1
                    due += gap
                    break
        out[7] = min(out[7], out[2])
        for i in range(5):
            if state[i] == 1:
                x = ev_step(X, st[i], rec[k], es, miss[k])
                if x == -1:
                    state[i] = 0
                elif x == 1:
                    state[i], st[i, :] = 2, 0.0
                    out[4] += 1
            elif state[i] == 2:
                x, amt = fu_step(X, st[i], rec[k], fs, miss[k], opened)
                if amt > 0:
                    out[6] += 1
                    out[2] += 0.9 * amt
                    if out[6] <= 2:
                        out[int(out[6]) - 1] = k + 1
                if x != 0:
                    state[i] = 0
                    out[5] += x == -1
    return out


@njit(cache=True)
def one_account(X, rec, miss, es, fs, opened):
    """one evaluation, then its funded account: passed (1/0/-1 open), sessions, payouts, $ paid (gross), sessions of the first payout from funding"""
    st, out = np.zeros(5), np.array([-1.0, 0.0, 0.0, 0.0, 9999.0])
    f = 0
    for k in range(len(rec)):
        if f == 0:
            x = ev_step(X, st, rec[k], es, miss[k])
            if x != 0:
                out[0], out[1] = max(x, 0), k + 1
                if x == -1:
                    return out
                f, st[:] = k + 1, 0.0
        else:
            x, amt = fu_step(X, st, rec[k], fs, miss[k], opened)
            if amt > 0:
                out[2] += 1
                out[3] += amt
                out[4] = min(out[4], k + 1 - f)
            if x != 0:
                return out
    return out


# ------------------------------------------------------------------------------------------------ runs
def med(x):
    v = np.median(x)
    return "never" if v >= 9999 else f"{v:.0f}"


def blocks(idx, B, n, seed, block=20):
    g = np.random.default_rng(seed)
    a = g.integers(0, len(idx) - block + 1, (B, n // block + 1))
    return idx[(a[:, :, None] + np.arange(block)).reshape(B, -1)[:, :n]]


def table(X, recs, seed, say, opened=True):
    say(f"  {'':34s}{'payout 1':>9s}{'payout 2':>9s}{'get 1':>7s}{'get 2':>7s}{'money, median':>14s}{'average':>9s}{'loss':>7s}{'evals':>7s}{'passed':>8s}{'payouts':>8s}")
    res = {}
    for gap, most, lab in ((10.5, 999, "two evaluations a month"), (7.0, 19, "your pace: one every 7 sessions, at most 19")):
        say(f"  {lab}")
        for name, (es, fs, p) in NAMES.items():
            g = np.random.default_rng(seed)
            miss = g.random((len(recs), recs.shape[1], 3)) < p
            z = np.array([business(X, r, m, es, fs, gap, most, opened) for r, m in zip(recs, miss)])
            res[gap, name] = z
            say(f"  {name:34s}{med(z[:, 0]):>9s}{med(z[:, 1]):>9s}{100 * (z[:, 0] < 9999).mean():6.0f}%{100 * (z[:, 1] < 9999).mean():6.0f}%{np.median(z[:, 2]):14,.0f}{z[:, 2].mean():9,.0f}"
                f"{100 * (z[:, 2] < 0).mean():6.0f}%{z[:, 3].mean():7.1f}{100 * z[:, 4].sum() / z[:, 3].sum():7.1f}%{z[:, 6].mean():8.2f}")
    return res


def main(dd, gd, out, B=2000):
    os.makedirs(out, exist_ok=True)
    L = []

    def say(s=""):
        print(s, flush=True)
        L.append(s)
    S = E.Sessions(E.load_npz(os.path.join(dd, "NQFUT.npz")), E.load_npz(os.path.join(dd, "SPXUSD.npz")), tf=5)
    D, X = prep(S)
    ok = np.flatnonzero((D.day >= G.dn("2019-12-02")) & ~np.isnan(D.adr) & (D.day <= G.dn("2026-11-20")))
    say("Round 68: one order a day against the whole book. Lucid 25K Flex, 252 sessions, prices at today's level, open losses count.")
    say("payout 1 / 2: the median session of the business's first / second payout (never: under half get one); loss: histories that end below zero\n")
    say(f"A. every real start, Dec 2019 - Nov 2025 ({len(ok) - DAYS + 1:,} starts, overlapping)")
    real = np.array([ok[i:i + DAYS] for i in range(len(ok) - DAYS + 1)])
    table(X, real, 1, say)
    ver = {}
    hist = {}
    for h, (a, b) in HALVES.items():
        idx = ok[(D.day[ok] >= G.dn(a)) & (D.day[ok] <= G.dn(b))]
        hist[h] = blocks(idx, B, DAYS, 68)
        say(f"\nB. {B:,} histories of {h}")
        ver[h] = table(X, hist[h], 2, say)
    say("\nThe rule: payout 2 at most 10% later and the average money at most 10% lower than FULL in both halves (two evaluations a month)")
    for name in NAMES:
        if name == "FULL":
            continue
        good = []
        txt = []
        for h in HALVES:
            f, z = ver[h][10.5, "FULL"], ver[h][10.5, name]
            d2, m = np.median(z[:, 1]) / np.median(f[:, 1]) - 1, z[:, 2].mean() / f[:, 2].mean() - 1
            se = (z[:, 2] - f[:, 2]).std() / np.sqrt(B)
            good.append(d2 <= 0.10 and m >= -0.10)
            txt.append(f"payout 2 {100 * d2:+.0f}%, money {100 * m:+.0f}% ({(z[:, 2] - f[:, 2]).mean():+,.0f} +- {2 * se:,.0f})")
        say(f"  {name:34s}{' | '.join(txt)}: {'PASSES' if all(good) else 'misses'}")
    say("\nC. one evaluation and its funded account (every start with 252 sessions, both halves' histories)")
    say(f"  {'':34s}{'half':>22s}{'pass':>8s}{'sessions':>10s}{'funded: get 1':>15s}{'get 2':>8s}{'$ a funded':>12s}{'first payout after':>20s}")
    for name, (es, fs, p) in NAMES.items():
        for h in HALVES:
            g = np.random.default_rng(3)
            miss = g.random((B, DAYS, 3)) < p
            z = np.array([one_account(X, r, m, es, fs, True) for r, m in zip(hist[h], miss)])
            f = z[z[:, 0] == 1]
            q = f[f[:, 2] > 0, 4]
            say(f"  {name:34s}{h:>22s}{100 * (z[:, 0] == 1).sum() / (z[:, 0] >= 0).sum():7.1f}%{np.median(z[z[:, 0] >= 0, 1]):10.0f}{100 * (f[:, 2] > 0).mean():14.1f}%{100 * (f[:, 2] > 1).mean():7.1f}%"
                f"{0.9 * f[:, 3].mean():12,.0f}{np.median(q):20.0f}")
    say("\nD. closed results only (what the message warns about): FULL's average money against the runs above")
    for h in HALVES:
        miss = np.zeros((DAYS, 3), np.bool_)
        z = np.array([business(X, r, miss, FULL, FULL, 10.5, 999, False) for r in hist[h]])
        say(f"  {h}: ${z[:, 2].mean():,.0f} against ${ver[h][10.5, 'FULL'][:, 2].mean():,.0f}; {int((z[:, 2] != ver[h][10.5, 'FULL'][:, 2]).sum())} of {B:,} histories differ")
    say("\nE. SIMPLE's own trades, one contract, funded risk (every session)")
    for h, (a, b) in HALVES.items():
        idx = ok[(D.day[ok] >= G.dn(a)) & (D.day[ok] <= G.dn(b))]
        miss = np.zeros(3, np.bool_)
        for nm, dr in (("SIMPLE", False), ("SIMPLE+DRIVE", True)):
            v = np.array([simple_day(X, r, 1.0, 600.0, 500.0, dr, miss) for r in idx])
            t = v[v[:, 0] > 0, 1]
            say(f"  {h} {nm:13s}{len(t):5d} trading days of {len(idx)}, won {100 * (t > 0).mean():.1f}%, average ${t.mean():+.2f} (+- {2 * t.std() / np.sqrt(len(t)):.2f}), days of $100 or more {100 * (v[:, 1] >= 100).mean():.1f}%, losing days a month {21 * (v[:, 1] < 0).mean():.1f}")
    So = old_sessions(gd)
    Do, Xo = prep(So)
    ko = np.flatnonzero(~np.isnan(Do.adr) & (Do.day >= G.dn("2011-03-01")))
    for nm, a, b in (("2011-13", "2011-03-01", "2013-12-31"), ("2014-19", "2014-01-01", "2019-11-29")):
        idx = ko[(Do.day[ko] >= G.dn(a)) & (Do.day[ko] <= G.dn(b))]
        say(f"\nF. information, older years {nm} ({len(idx)} sessions), {B:,} histories")
        table(Xo, blocks(idx, B, DAYS, 69), 4, say)
    open(os.path.join(out, "simple.txt"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    assert E.OD_K == 0.05
    main(*sys.argv[1:4], *(int(x) for x in sys.argv[4:5]))
