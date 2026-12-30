#!/usr/bin/env python3
"""Round 69 (PREREG_R69.md): a closer stop instead of no trade in a funded Lucid 25K.

usage: ONR_OD_K=0.05 python3 -I r69_closer.py R59_DATA_DIR OUT_DIR PART [HISTORIES]
  judged   the two halves, both edges, your pace and two a month
  old      information: 2011-13 and 2014-19
  range    information: every range set to 536 points
  bars     information: the judged halves on 5-minute bars, full edge
  check    CLOSER and NOW again in plain Python, 60 histories a half, every payout and every dollar"""
import os
import sys

import numpy as np
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_sim as M  # noqa: E402
import r61_gold as G  # noqa: E402
import r68_simple as R  # noqa: E402
from r68_simple import COMM, DAYS, HALVES, PRICE, PV, SLIP, TK  # noqa: E402

T = M.TYPES["L25f"]
PER = 0.035686          # the book's average result a contract entered, in average ranges (r60_scale.edge_per on the same futures)
#                 closer stop, give up below, smallest stop (points), the day's money may be more than $600 (Lucid's daily limit cuts at $600)
WAYS = {"NOW": (0, 200, 10, 0), "CLOSER": (1, 50, 10, 0), "CLOSER-200": (1, 200, 10, 0), "ONLY-50": (0, 50, 10, 0), "CLOSER, daily limit": (1, 50, 10, 1),
        "CLOSER, below $100": (1, 100, 10, 0), "CLOSER, below $150": (1, 150, 10, 0), "CLOSER, 5 points": (1, 50, 5, 0), "CLOSER, 20 points": (1, 50, 20, 0)}


def sessions(gd, tf, last="2026-11-20"):
    """round 59's 1-minute sessions as bars of tf minutes; the S&P 500 in 5 minutes for the score"""
    out = []
    for f, w in (("NQ.npz", tf), ("ES.npz", 5)):
        z = np.load(os.path.join(gd, f))
        q = z["days"] <= G.dn(last)
        d, O, H, L, C, end = (z[x][q] for x in ("days", "O", "H", "L", "C", "end"))
        t, o, h, l, c = [], [], [], [], []
        for i in range(len(d)):
            m = int(end[i]) // w
            u = slice(0, w * m)
            t.append(int(d[i]) * 1440 - 360 + w * np.arange(m))
            for lst, v in ((o, O[i][u].reshape(m, w)[:, 0]), (h, H[i][u].reshape(m, w).max(1)), (l, L[i][u].reshape(m, w).min(1)), (c, C[i][u].reshape(m, w)[:, -1])):
                lst.append(v)
        out.append(tuple(np.concatenate(x) for x in (t, o, h, l, c)))
    return E.Sessions(out[0], out[1], tf=tf)


# ------------------------------------------------------------------------------------------------ one session of the funded account
@njit(cache=True)
def drive(o, h, l, c, a, b, side, E0, A, sd, cost, path):
    """the drive with its first stop sd points away; path gets its worst open result a bar (for the open losses)"""
    stp, best, e2, end = E0 - side * sd, E0, np.nan, b
    px = c[b - 1] - side * SLIP
    for j in range(a, b):
        if (side == 1 and l[j] <= stp) or (side == -1 and h[j] >= stp):
            px = (o[j] if (o[j] - stp) * side <= 0 else stp) - side * SLIP
            end = j
            break
        best = max(best, h[j]) if side == 1 else min(best, l[j])
        if np.isnan(e2) and (best - E0) * side >= 0.15 * A:
            lvl = E0 + side * 0.15 * A
            e2 = (o[j] if (o[j] - lvl) * side > 0 else lvl) + side * SLIP
            stp = max(stp, E0) if side == 1 else min(stp, E0)
        x = l[j] if side == 1 else h[j]
        path[j - a] += (x - E0) * side * PV - cost + ((x - e2) * side * PV - cost if not np.isnan(e2) else 0.0)
        t = best - side * 0.25 * A
        stp = max(stp, t) if side == 1 else min(stp, t)
    v = (px - E0) * side * PV - cost + ((px - e2) * side * PV - cost if not np.isnan(e2) else 0.0)
    for j in range(end, b):
        path[j - a] += v
    return v


@njit(cache=True)
def first_hour(X, r, only, sd, td, cost, path):
    adr, half, news, on, od, w, e, leg, has, o, h, l, c, cmin, cmax, worst, ib = X
    a0, b0 = w[r, 2], w[r, 3]
    buy, sell = ib[r, 0] + TK, ib[r, 1] - TK
    for j in range(a0 + int(ib[r, 3]), a0 + int(ib[r, 4]) + 1):
        up, dn = h[j] >= buy and only >= 0, l[j] <= sell and only <= 0
        if up and dn:
            return 0, 0.0
        if up or dn:
            s = 1 if up else -1
            E0 = (max(buy, o[j]) if up else min(sell, o[j])) + s * SLIP
            if (E0 - (l[j] if s == 1 else h[j])) * s >= sd:
                v, end = -sd * PV - cost - SLIP * PV, j
            else:
                px, why, end = M._walk(o, h, l, c, j + 1, b0, s, E0, sd, td, SLIP)
                v = (px - E0) * s * PV - cost
                if why == 3:
                    end = b0
                for i in range(j, min(end, b0) if why != 0 else b0):
                    path[i - a0] += ((l[i] if s == 1 else h[i]) - E0) * s * PV - cost
                if why == 0:
                    end = b0
            for i in range(end, b0):
                path[i - a0] += v
            return 1, v
    return 0, 0.0


@njit(cache=True)
def fund(X, st, r, W, cost, path):
    """st: result, peak, payouts, $100 days, result after the last payout -> (-1 over, 1 closed, 0 open), gross payout"""
    adr, half, news, on, od, w, e, leg, has, o, h, l, c, cmin, cmax, worst, ib = X
    fl = 100.0 if st[2] > 0 or st[1] >= 1100.0 else st[1] - 1000.0
    cushion = st[0] - fl
    if cushion < W[1]:
        return -1, 0.0
    day = 0.0
    A = adr[r]
    if not np.isnan(A) and not half[r] and w[r, 3] > w[r, 2]:
        n = max(1.0, min(10.0, np.floor(350.0 / A + 0.5)))
        room = cushion - 10.0 if W[3] > 0 else min(600.0, cushion - 10.0)
        m = w[r, 3] - w[r, 2]
        path[:m] = 0.0
        for q, k in ((1, 0.35), (2, 0.25)):
            if (od[r] == 0 or not has[r, 1]) if q == 1 else np.isnan(ib[r, 0]):
                continue
            sd = k * A
            if n * sd * PV > room:                       # the whole stop doesn't fit
                if W[0] == 0:
                    continue
                sd = (room - n * COMM) / (n * PV)
                if sd < W[2]:
                    continue
            if q == 1:
                day += n * drive(o, h, l, c, w[r, 2], w[r, 3], od[r], e[r, 1] + od[r] * SLIP, A, sd, cost[r], path)
            else:
                day += n * first_hour(X, r, od[r], sd, 0.5 * A, cost[r], path)[1]
            room -= n * sd * PV
        low = n * path[:m].min()
        if W[3] > 0 and low <= -600.0:                   # Lucid's daily limit closes everything
            day = low = -600.0
        if cushion + low <= 0.0:                         # the open loss touches the maximum loss
            return -1, 0.0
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
def evaluation(X, st, r, cost):
    """the evaluation as it is: overnight, else the drive, a bracket; cost: $ a contract, a weaker edge included (as a worse entry, round 60)"""
    adr, half, news, on, od, w, e, leg, has, o, h, l, c, cmin, cmax, worst, ib = X
    fl = 100.0 if st[1] >= 1100.0 else st[1] - 1000.0
    cushion = st[0] - fl
    if cushion < 50.0:
        return -1
    if not np.isnan(adr[r]):
        q = 0 if on[r] != 0 and not news[r] else 1 if od[r] != 0 and not half[r] else -1
        if q >= 0:
            s = on[r] if q == 0 else od[r]
            n, sd, td = M.eval_bracket(T, adr[r], cushion, st[2], st[0], COMM)
            E0 = e[r, q] + s * (SLIP + (cost[r] - COMM) / PV)
            px = M.bracket(o, c, cmin, cmax, w[r, 2 * q], w[r, 2 * q + 1], s, E0, sd, td, SLIP)
            day = n * ((px - E0) * s * PV - COMM)
            st[0] += day
            st[2] = max(st[2], day)
    if st[0] <= fl:
        return -1
    st[1] = max(st[1], st[0])
    return 1 if st[0] >= max(1250.0, st[2] / 0.4) else 0


@njit(cache=True)
def business(X, rec, W, cost, gap, most):
    """as r68_simple.business: payout 1 and 2 (session), money, evaluations, passed, payouts, funded accounts paid at least once, trading days in funded accounts"""
    st, state, got, path = np.zeros((5, 5)), np.zeros(5, np.int64), np.zeros(5), np.zeros(1500)
    out = np.array([9999.0, 9999.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
    due = 0.0
    for k in range(len(rec)):
        if k >= due and out[3] < most:
            for i in range(5):
                if state[i] == 0:
                    state[i], st[i, :], got[i] = 1, 0.0, 0.0
                    out[2] -= PRICE
                    out[3] += 1
                    due += gap
                    break
        for i in range(5):
            if state[i] == 1:
                x = evaluation(X, st[i], rec[k], cost)
                if x == -1:
                    state[i] = 0
                elif x == 1:
                    state[i], st[i, :] = 2, 0.0
                    out[4] += 1
            elif state[i] == 2:
                out[7] += 1
                x, amt = fund(X, st[i], rec[k], W, cost, path)
                if amt > 0:
                    out[5] += 1
                    out[2] += 0.9 * amt
                    out[6] += got[i] == 0
                    got[i] = 1
                    if out[5] <= 2:
                        out[int(out[5]) - 1] = k + 1
                if x != 0:
                    state[i] = 0
    return out


# ------------------------------------------------------------------------------------------------ runs
def load(gd, tf, rng=None):
    S = sessions(gd, tf)
    if rng is None:
        return R.prep(S)
    adr = M.Data(None, SLIP, S=S).adr
    old = G.level
    G.level = lambda _: G.NQ_NOW * adr / rng
    out = R.prep(S)
    G.level = old
    return out


def cost_of(D, cut):
    return COMM + np.where(np.isnan(D.adr), 0.0, cut * PER * D.adr) * PV


def halves(D, parts):
    ok = np.flatnonzero(~np.isnan(D.adr))
    return {h: ok[(D.day[ok] >= G.dn(a)) & (D.day[ok] <= G.dn(b))] for h, (a, b) in parts.items()}


def line(z, z0=None):
    s = (f"{R.med(z[:, 0]):>7s}{R.med(z[:, 1]):>7s}{np.median(z[:, 2]):9,.0f}{z[:, 2].mean():9,.0f}{100 * (z[:, 2] < 0).mean():7.1f}%{100 * (z[:, 1] < 9999).mean():6.0f}%{z[:, 5].mean():7.2f}"
         f"{100 * z[:, 6].sum() / z[:, 4].sum():7.1f}%{z[:, 7].sum() / z[:, 4].sum():7.0f}")
    if z0 is not None:
        d = z[:, 2] - z0[:, 2]
        s += f"   {100 * (z[:, 2].mean() / z0[:, 2].mean() - 1):+5.0f}%  {d.mean():+7,.0f}"
    return s


HEAD = f"  {'':24s}{'pay 1':>7s}{'pay 2':>7s}{'typical':>9s}{'average':>9s}{'loss':>8s}{'get 2':>7s}{'payouts':>8s}{'paid once':>9s}{'lives':>6s}   average against NOW"


def main(gd, out, part, B=2000):
    os.makedirs(out, exist_ok=True)
    L = []

    def say(s=""):
        print(s, flush=True)
        L.append(s)
    old = {"2011-13": ("2011-03-01", "2013-12-31"), "2014-19": ("2014-01-01", "2019-11-29")}
    D, X = load(gd, 5 if part == "bars" else 1, 536.0 if part == "range" else None)
    idx = halves(D, old if part == "old" else HALVES)
    if part == "judged":
        say(f"Round 69, judged: a funded Lucid 25K without the overnight trade, 1-minute bars, {B:,} histories a half, 252 sessions, prices at today's level")
        say("pay 1 / 2: median session of the first / second payout; loss: histories below zero; paid once: funded accounts with a payout; lives: sessions a funded account is traded\n")
    res = {}
    for h, ix in idx.items():
        H = R.blocks(ix, B, DAYS, 69)
        for cut, e in ((0.0, "full edge"), (0.25, "a quarter gone"))[:1 if part in ("bars", "range", "old") else 2]:
            c = cost_of(D, cut)
            for gap, most, lab in ((7.0, 19, "your pace"), (10.5, 999, "two a month")):
                say(f"  {h}, {e}, {lab}")
                say(HEAD)
                for w, W in WAYS.items():
                    if part != "judged" and w not in ("NOW", "CLOSER", "CLOSER-200", "CLOSER, daily limit"):
                        continue
                    z = np.array([business(X, rec, np.array(W, float), c, gap, most) for rec in H])
                    res[h, e, lab, w] = z
                    say(f"  {w:24s}" + line(z, None if w == "NOW" else res[h, e, lab, "NOW"]))
                say("")
    if part == "judged":
        say("The rule (your pace, both halves, both edges): average higher, losing histories at most 0.5 points more, payout 2 not later")
        for w in WAYS:
            if w == "NOW":
                continue
            g = []
            for h in idx:
                for e in ("full edge", "a quarter gone"):
                    a, z = res[h, e, "your pace", "NOW"], res[h, e, "your pace", w]
                    g.append(z[:, 2].mean() > a[:, 2].mean() and 100 * ((z[:, 2] < 0).mean() - (a[:, 2] < 0).mean()) <= 0.5 and np.median(z[:, 1]) <= np.median(a[:, 1]))
            say(f"  {w:24s}{' '.join('yes' if x else 'NO ' for x in g)}   {'PASSES' if all(g) else 'fails'}")
    open(os.path.join(out, part + ".txt"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    assert E.OD_K == 0.05
    main(*sys.argv[1:4], *(int(x) for x in sys.argv[4:5]))
