#!/usr/bin/env python3
"""Round 70 (PREREG_R70.md): the friend's "ONR Morning v1" in Lucid 25K accounts against this book as it is since v2.9.

usage: ONR_OD_K=0.05 python3 -I r70_morning.py R59_DATA_DIR OUT_FILE PART [HISTORIES]
  judged0 - judged3  one of the four judged cells each (first half full edge, a quarter gone, second half the same)
  old0, old1         information: 2011-13, 2014-19
  comm0, comm1       information: both sides at $1.34 a contract, full edge, the two halves
  bars0, bars1       information: 5-minute bars, full edge, the two halves
  late0 - late3      information: the stop goes to the entry by hand, 0 to 10 minutes after the price got there (the two halves, 2011-13, 2014-19)
  friend             information: every start day counted the friend's way (r69_gap.py)
  days               information: one day of a funded account with the whole $1,000 of room, both plans, day by day"""
import sys
import os

import numpy as np
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r60_sim as M  # noqa: E402
import r61_gold as G  # noqa: E402
import r68_simple as R  # noqa: E402
import r69_closer as C  # noqa: E402
from r68_simple import COMM, DAYS, HALVES, PRICE, PV, SLIP, TK  # noqa: E402

CS = 1.34                                   # the commission in the friend's sizing
#            6:35 trade, 7:30 order, the stop goes to the entry, minutes until somebody has moved it (-1: as in the friend's code, at the end of the bar and even if the price is already behind the entry again),
#            the trail after that: 0 every bar, 1 never, 2 only when an alert names the stop, 7:30 and 10:00
RULES = {"whole": (1, 1, 1, -1, 0), "no 6:35": (0, 1, 1, -1, 0), "no 7:30": (1, 0, 1, -1, 0), "stop stays": (1, 1, 0, -1, 0), "no trail": (1, 1, 1, -1, 1), "told trail": (1, 1, 1, -1, 2), **{f"late {m}": (1, 1, 1, m, 0) for m in (0, 1, 2, 5, 10)}}
#            the friend's plan in the evaluations, in the funded accounts, which rules
WAYS = {"NOW": (0, 0, "whole"), "MORNING": (1, 1, "whole"), "MORNING-E": (1, 0, "whole"), "MORNING-F": (0, 1, "whole")}
MORE = {"MORNING, no 6:35 trade": (1, 1, "no 6:35"), "MORNING, no 7:30 order": (1, 1, "no 7:30"), "MORNING, stop stays put": (1, 1, "stop stays")}
CLOSER = np.array((1, 50, 19, 0), float)    # this book's funded account since v2.9


@njit(cache=True)
def down(x):
    return np.floor(x / TK + 0.000001) * TK


@njit(cache=True)
def up(x):
    return np.ceil(x / TK - 0.000001) * TK


@njit(cache=True)
def morning(X, r, lim, goal, size, cost, path, W, slip):
    """the friend's day for one account: lim the most it may lose, goal its take-profit in $, size its contracts. -> (result, trades); path: the worst open result a bar"""
    adr, half, news, on, od, w, e, leg, has, o, h, l, c, cmin, cmax, worst, ib = X
    a0, b0 = w[r, 2], w[r, 3]
    A, day, over, free, k = adr[r], 0.0, False, a0, 0
    path[:b0 - a0] = 0.0
    side = od[r]
    if side != 0 and W[0]:
        n = max(1.0, min(size, np.floor(lim / (10.0 * PV + CS))))
        sd, td = down(min(0.5 * A, (lim - n * CS) / (n * PV))), up(goal / (n * PV))
        if sd < 10.0 or td <= 0.0:
            over = True
        else:
            E0 = e[r, 1] + side * slip
            stp, tgt, trig, best, be, end, act = E0 - side * sd, E0 + side * td, up(0.1 * A), E0, False, b0, b0 + 1
            px = c[b0 - 1] - side * slip
            for j in range(a0, b0):
                if (side == 1 and l[j] <= stp) or (side == -1 and h[j] >= stp):
                    px, end = (o[j] if (o[j] - stp) * side <= 0 else stp) - side * slip, j
                    break
                if (side == 1 and h[j] >= tgt + TK) or (side == -1 and l[j] <= tgt - TK):
                    px, end, over = tgt, j, True
                    break
                best = max(best, h[j]) if side == 1 else min(best, l[j])
                if W[2]:
                    if not be and (best - E0) * side >= trig - 0.000001:
                        act = min(act, j + max(W[3], 0))
                        if W[3] < 0 or j >= act and (c[j] - E0) * side > 0:       # by hand: only while the price is ahead of the entry
                            be, stp = True, E0
                    if be and (W[4] == 0 or W[4] == 2 and (j == a0 + int(ib[r, 3]) - 1 or j == a0 + int(ib[r, 4]))):
                        t = best - side * 0.5 * A
                        stp = max(stp, t) if side == 1 else min(stp, t)
                path[j - a0] += (((l[j] if side == 1 else h[j]) - E0) * side * PV - cost) * n
            v = ((px - E0) * side * PV - cost) * n
            for j in range(end, b0):
                path[j - a0] += v
            day, free, k = v, end + 1, 1
    if W[1] and not over and not np.isnan(ib[r, 0]) and free <= a0 + int(ib[r, 3]):       # flat at 10:30
        s = side if side != 0 else (1 if ib[r, 2] >= 0.5 * (ib[r, 0] + ib[r, 1]) else -1)
        lvl = ib[r, 0] + TK if s == 1 else ib[r, 1] - TK
        left = lim + day
        n = max(1.0, min(size, np.floor(left / (10.0 * PV + CS))))
        sd = down(min(0.25 * A, (left - n * CS) / (n * PV)))
        td = min(up((goal - day) / (n * PV)), up(500.0 / (n * PV)), np.floor(0.5 * A / TK + 0.5) * TK)
        if sd >= 10.0 and td > 0.0:
            for j in range(a0 + int(ib[r, 3]), a0 + int(ib[r, 4]) + 1):
                if (s == 1 and h[j] >= lvl) or (s == -1 and l[j] <= lvl):
                    E0 = (max(lvl, o[j]) if s == 1 else min(lvl, o[j])) + s * slip
                    stp, tgt, end = E0 - s * sd, E0 + s * td, b0
                    if (E0 - (l[j] if s == 1 else h[j])) * s >= sd:
                        px, end = stp - s * slip, j
                    else:
                        px = c[b0 - 1] - s * slip
                        path[j - a0] += (((l[j] if s == 1 else h[j]) - E0) * s * PV - cost) * n
                        for i in range(j + 1, b0):
                            if (s == 1 and l[i] <= stp) or (s == -1 and h[i] >= stp):
                                px, end = (o[i] if (o[i] - stp) * s <= 0 else stp) - s * slip, i
                                break
                            if (s == 1 and h[i] >= tgt + TK) or (s == -1 and l[i] <= tgt - TK):
                                px, end = tgt, i
                                break
                            path[i - a0] += (((l[i] if s == 1 else h[i]) - E0) * s * PV - cost) * n
                    v = ((px - E0) * s * PV - cost) * n
                    for i in range(end, b0):
                        path[i - a0] += v
                    day += v
                    k += 1
                    break
    return day, k


@njit(cache=True)
def am_eval(X, st, r, cost, path, W, slip):
    """as r69_closer.evaluation: -1 lost, 1 passed, 0 open"""
    adr, half, w = X[0], X[1], X[5]
    fl = 100.0 if st[1] >= 1100.0 else st[1] - 1000.0
    cushion = st[0] - fl
    if cushion < 50.0:
        return -1
    if not np.isnan(adr[r]) and not half[r] and w[r, 3] > w[r, 2]:
        need = max(1250.0, st[2] / 0.4)
        size = max(1.0, min(10.0, np.floor(1500.0 / (adr[r] * PV) + 0.5)))
        day, k = morning(X, r, min(600.0, cushion - 5.0), max(20.0, min(500.0, max(need - st[0], 0.0) + 15.0)), size, cost, path, W, slip)
        if cushion + path[:w[r, 3] - w[r, 2]].min() <= 0.0:
            return -1
        st[0] += day
        st[2] = max(st[2], day)
        st[3] += k
    if st[0] <= fl:
        return -1
    st[1] = max(st[1], st[0])
    return 1 if st[0] >= max(1250.0, st[2] / 0.4) else 0


@njit(cache=True)
def am_fund(X, st, r, cost, path, W, slip):
    """as r69_closer.fund: (-1 over, 1 closed, 0 open), gross payout"""
    adr, half, w = X[0], X[1], X[5]
    fl = 100.0 if st[2] > 0 or st[1] >= 1100.0 else st[1] - 1000.0
    cushion = st[0] - fl
    if cushion < 75.0:
        return -1, 0.0
    day = 0.0
    if not np.isnan(adr[r]) and not half[r] and w[r, 3] > w[r, 2]:
        day, k = morning(X, r, min(600.0, cushion - 10.0), 500.0, 1.0, cost, path, W, slip)
        if cushion + path[:w[r, 3] - w[r, 2]].min() <= 0.0:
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
def drive_late(o, h, l, c, a, b, side, E0, A, sd, cost, path, late):
    """r69_closer.drive, but both stops go to the first entry by hand, so many minutes after the second contract is in and only while the price is ahead; the trail is a trailing stop on the platform and needs nobody"""
    stp, best, e2, end, act = E0 - side * sd, E0, np.nan, b, b + 1
    px = c[b - 1] - side * SLIP
    for j in range(a, b):
        if (side == 1 and l[j] <= stp) or (side == -1 and h[j] >= stp):
            px, end = (o[j] if (o[j] - stp) * side <= 0 else stp) - side * SLIP, j
            break
        best = max(best, h[j]) if side == 1 else min(best, l[j])
        if np.isnan(e2) and (best - E0) * side >= 0.15 * A:
            lvl = E0 + side * 0.15 * A
            e2, act = (o[j] if (o[j] - lvl) * side > 0 else lvl) + side * SLIP, j + late
        if j >= act and (c[j] - E0) * side > 0:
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
def fund_late(X, st, r, W, cost, path, late):
    """r69_closer.fund (without the daily limit) with that drive; late < 0: exactly r69_closer.fund"""
    if late < 0:
        return C.fund(X, st, r, W, cost, path)
    adr, half, news, on, od, w, e, leg, has, o, h, l, c, cmin, cmax, worst, ib = X
    fl = 100.0 if st[2] > 0 or st[1] >= 1100.0 else st[1] - 1000.0
    cushion, day, A = st[0] - fl, 0.0, adr[r]
    if cushion < W[1]:
        return -1, 0.0
    if not np.isnan(A) and not half[r] and w[r, 3] > w[r, 2]:
        n, room, m = max(1.0, min(10.0, np.floor(350.0 / A + 0.5))), min(600.0, cushion - 10.0), w[r, 3] - w[r, 2]
        path[:m] = 0.0
        for q, k in ((1, 0.35), (2, 0.25)):
            if (od[r] == 0 or not has[r, 1]) if q == 1 else np.isnan(ib[r, 0]):
                continue
            sd = k * A
            if n * sd * PV > room:
                sd = (room - n * COMM) / (n * PV)
                if sd < W[2]:
                    continue
            if q == 1:
                day += n * drive_late(o, h, l, c, w[r, 2], w[r, 3], od[r], e[r, 1] + od[r] * SLIP, A, sd, cost[r], path, late)
            else:
                day += n * C.first_hour(X, r, od[r], sd, 0.5 * A, cost[r], path)[1]
            room -= n * sd * PV
        if cushion + n * path[:m].min() <= 0.0:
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
def business(X, rec, amE, amF, W, F, cost, gap, most, late=-1):
    """as r69_closer.business, with the days that finished evaluations took: payout 1 and 2 (session), money, evaluations, passed, payouts, funded accounts paid at least once, trading days in funded accounts, lost evaluations,
    sessions of the passed ones"""
    st, state, got, age, path = np.zeros((5, 5)), np.zeros(5, np.int64), np.zeros(5), np.zeros(5), np.zeros(1500)
    out = np.array([9999.0, 9999.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
    due = 0.0
    for k in range(len(rec)):
        if k >= due and out[3] < most:
            for i in range(5):
                if state[i] == 0:
                    state[i], st[i, :], got[i], age[i] = 1, 0.0, 0.0, 0.0
                    out[2] -= PRICE
                    out[3] += 1
                    due += gap
                    break
        for i in range(5):
            if state[i] == 1:
                age[i] += 1
                x = am_eval(X, st[i], rec[k], cost[rec[k]], path, W, SLIP) if amE else C.evaluation(X, st[i], rec[k], cost)
                if x == -1:
                    state[i] = 0
                    out[8] += 1
                elif x == 1:
                    state[i], st[i, :] = 2, 0.0
                    out[4] += 1
                    out[9] += age[i]
            elif state[i] == 2:
                out[7] += 1
                x, amt = am_fund(X, st[i], rec[k], cost[rec[k]], path, W, SLIP) if amF else fund_late(X, st[i], rec[k], F, cost, path, late)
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


OLD = {"2011-13": ("2011-03-01", "2013-12-31"), "2014-19": ("2014-01-01", "2019-11-29")}
HEAD = (f"  {'':26s}{'pay 1':>7s}{'pay 2':>7s}{'typical':>9s}{'average':>9s}{'loss':>8s}{'evals':>7s}{'passed':>8s}{'days':>6s}{'paid once':>10s}{'payouts':>8s}   average against NOW")


def line(z, z0=None):
    s = (f"{R.med(z[:, 0]):>7s}{R.med(z[:, 1]):>7s}{np.median(z[:, 2]):9,.0f}{z[:, 2].mean():9,.0f}{100 * (z[:, 2] < 0).mean():7.1f}%{z[:, 3].mean():7.1f}{100 * z[:, 4].sum() / (z[:, 4] + z[:, 8]).sum():7.1f}%"
         f"{z[:, 9].sum() / z[:, 4].sum():6.1f}{100 * z[:, 6].sum() / z[:, 4].sum():9.1f}%{z[:, 5].mean():8.2f}")
    if z0 is not None:
        d = z[:, 2] - z0[:, 2]
        s += f"   {100 * (z[:, 2].mean() / z0[:, 2].mean() - 1):+5.0f}%  {d.mean():+7,.0f} (+-{d.std(ddof=1) / len(d) ** 0.5:.0f})"
    return s


@njit(cache=True)
def counted(X, rec, am, W, F, cost):
    """r69_gap.business (one evaluation on day 1, then one every 10.5 sessions; a passed one waits for one of five funded places) with the friend's plan (am) or this book: payout 2, money, evaluations passed / over, funded accounts,
    those paid at least once, days with a payout, $ paid out"""
    st, state, got, path = np.zeros((60, 5)), np.zeros(60, np.int64), np.zeros(60), np.zeros(1500)
    out, due = np.zeros(8), 0.0
    out[0] = 9999.0
    for k in range(len(rec)):
        if k >= due:
            i = int(np.argmin(state))
            state[i], st[i, :], got[i] = 1, 0.0, 0.0
            out[1] -= PRICE
            due += 10.5
        paid = False
        for i in range(60):
            if state[i] == 3 and (state == 2).sum() < 5:
                state[i], st[i, :] = 2, 0.0
                out[4] += 1
            if state[i] == 1:
                x = am_eval(X, st[i], rec[k], cost[rec[k]], path, W, SLIP) if am else C.evaluation(X, st[i], rec[k], cost)
                if x != 0:
                    state[i] = 3 if x == 1 else 0
                    out[2] += x == 1
                    out[3] += 1
            elif state[i] == 2:
                x, amt = am_fund(X, st[i], rec[k], cost[rec[k]], path, W, SLIP) if am else C.fund(X, st[i], rec[k], F, cost, path)
                if amt > 0:
                    out[1] += 0.9 * amt
                    out[7] += 0.9 * amt
                    out[5] += got[i] == 0
                    got[i], paid = 1, True
                if x != 0:
                    state[i] = 0
        if paid:
            out[6] += 1
            if out[6] == 2:
                out[0] = k + 1
    return out


def friend(gd, out):
    D, X = C.load(gd, 1)
    year = np.array([int(str(np.datetime64(int(d), "D"))[:4]) for d in D.day])
    ko = np.flatnonzero(~np.isnan(D.adr) & (D.day >= G.dn("2011-03-01")) & (D.day <= G.dn("2026-11-20")))
    y0, c = year[ko[:len(ko) - DAYS + 1]], C.cost_of(D, 0.0)
    L = ["counted the friend's way, every start day, 2011-13 / 2014-20 / 2021-25, 1-minute bars: median session of payout 2; median money after 252 sessions; average money; evaluations that pass; funded accounts paid within the 12 months"]
    for nm, am, rule, F in (("this book, closer stop of 10 points (r69_gap's row)", 0, "whole", C.WAYS["CLOSER"]), ("this book since v2.9 (19 points)", 0, "whole", CLOSER), ("ONR Morning v1", 1, "whole", CLOSER),
                            ("ONR Morning v1 without the 6:35 trade", 1, "no 6:35", CLOSER)):
        W = np.array(RULES[rule], np.int64)
        z = [np.array([counted(X, ko[i:i + DAYS], am, W, np.array(F, float), c) for i in np.flatnonzero((y0 >= a) & (y0 <= b))]) for a, b in ((2011, 2013), (2014, 2020), (2021, 2025))]
        j = lambda f: " / ".join(f(x) for x in z)                                                                                                    # noqa: E731
        L.append(f"  {nm:52s}" + j(lambda x: R.med(x[:, 0])) + "; " + j(lambda x: f"${np.median(x[:, 1]):,.0f}") + "; " + j(lambda x: f"${x[:, 1].mean():,.0f}") + "; " + j(lambda x: f"{100 * x[:, 2].sum() / x[:, 3].sum():.0f}") + "%; "
                 + j(lambda x: f"{100 * x[:, 5].sum() / x[:, 4].sum():.0f}") + "%")
    open(out, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def days(gd, out):
    """a funded account that starts every day fresh: this book's day against the friend's"""
    D, X = C.load(gd, 1)
    cost, path = C.cost_of(D, 0.0), np.zeros(1500)
    L = ["one full day of a funded Lucid 25K with all of its $1,000 of room, 1 MNQ, 1-minute bars: average result, its standard error, how much a day varies, days that lose $300 or more, days that win $100 or more"]
    for h, ix in {**C.halves(D, OLD), **C.halves(D, HALVES), "Dec 2019 - Nov 2026": np.concatenate(list(C.halves(D, HALVES).values()))}.items():
        ix = np.array([r for r in ix if not X[1][r] and X[5][r, 3] > X[5][r, 2]])
        a = np.zeros(len(ix))
        for i, r in enumerate(ix):
            st = np.zeros(5)
            C.fund(X, st, r, CLOSER, cost, path)
            a[i] = st[0]
        b = np.array([morning(X, r, 600.0, 500.0, 1.0, COMM, path, np.array(RULES["whole"], np.int64), SLIP)[0] for r in ix])
        d = a - b
        for nm, v in (("this book", a), ("ONR Morning v1", b)):
            L.append(f"  {h:20s} {nm:15s} {len(v)} days: ${v.mean():+6.1f} (+-{v.std(ddof=1) / len(v) ** 0.5:.1f}), varies by ${v.std(ddof=1):.0f}, {100 * (v <= -300).mean():.0f}% lose $300 or more, {100 * (v >= 100).mean():.0f}% win $100 or more, best ${v.max():,.0f}")
        L.append(f"  {h:20s} the difference: ${d.mean():+.1f} a day (+-{d.std(ddof=1) / len(d) ** 0.5:.1f}), t = {d.mean() / (d.std(ddof=1) / len(d) ** 0.5):.1f}")
    open(out, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def late(gd, out, q, B):
    D, X = C.load(gd, 1)
    h, ix = list({**C.halves(D, HALVES), **C.halves(D, OLD)}.items())[q]
    H, cost = R.blocks(ix, B, DAYS, 69), C.cost_of(D, 0.0)
    L = [f"{h}, the full edge, {B:,} histories, 1-minute bars: the friend's plan with the stop moved to the entry by hand", HEAD]
    z0 = np.array([business(X, rec, 0, 0, np.array(RULES["whole"], np.int64), CLOSER, cost, 7.0, 19) for rec in H])
    L.append(f"  {'NOW':26s}" + line(z0))
    for nm, rule in (("as in its code", "whole"), ("at once, only when ahead", "late 0"), ("1 minute late", "late 1"), ("2 minutes late", "late 2"), ("5 minutes late", "late 5"), ("10 minutes late", "late 10"), ("never moved", "stop stays"), ("no trail after that", "no trail"), ("trail only as alerted", "told trail")):
        z = np.array([business(X, rec, 1, 1, np.array(RULES[rule], np.int64), CLOSER, cost, 7.0, 19) for rec in H])
        L.append(f"  {nm:26s}" + line(z, z0))
    L.append("  this book, both stops moved to the first entry by hand after the second contract is in (the trail runs on the platform)")
    for nm, m in (("at once, only when ahead", 0), ("1 minute late", 1), ("2 minutes late", 2), ("5 minutes late", 5), ("10 minutes late", 10), ("never moved", 10 ** 6)):
        z = np.array([business(X, rec, 0, 0, np.array(RULES["whole"], np.int64), CLOSER, cost, 7.0, 19, m) for rec in H])
        L.append(f"  {nm:26s}" + line(z, z0))
    # one contract, one trade: what the 6:35 trade itself makes
    path = np.zeros(1500)
    days = ix[~X[1][ix].astype(bool) & (X[4][ix] != 0)]
    for nm, rule in (("as in its code", "no 7:30"), ("never moved", None)):
        W = np.array(RULES[rule] if rule else (1, 0, 0, -1, 0), np.int64)
        v = np.array([morning(X, r, 600.0, 500.0, 1.0, COMM, path, W, SLIP)[0] for r in days])
        L.append(f"  the 6:35 trade alone, 1 MNQ, {nm}: {len(v)} trades, ${v.mean():+.1f} each (+-{v.std(ddof=1) / len(v) ** 0.5:.1f}), {100 * (v > 15).mean():.0f}% won, {100 * (abs(v) <= 15).mean():.0f}% even, {100 * (v < -15).mean():.0f}% lost")
    adr, w, e, od, h_, l_ = X[0], X[5], X[6], X[4], X[10], X[11]
    m = []
    for r in days:
        s, a, b, t = od[r], w[r, 2], w[r, 3], up(0.1 * adr[r])
        ahead = (h_[a:b] - e[r, 1]) if s == 1 else (e[r, 1] - l_[a:b])
        k = np.flatnonzero(ahead >= t)
        m.append(k[0] + 1 if len(k) else 9999)
    m = np.array(m)
    L.append(f"  the price is 0.1 of the range ahead: on {100 * (m < 9999).mean():.0f}% of the days, half of those within {np.median(m[m < 9999]):.0f} minutes, 9 of 10 within {np.quantile(m[m < 9999], 0.9):.0f} minutes")
    open(out, "w").write("\n".join(L) + "\n\n")
    print("\n".join(L))


def main(gd, out, part, B=2000):
    if part in ("friend", "days"):
        return {"friend": friend, "days": days}[part](gd, out)
    q = int(part[-1])
    if part[:-1] == "late":
        return late(gd, out, q, B)
    kind = part[:-1]
    D, X = C.load(gd, 5 if kind == "bars" else 1)
    cells = [(h, ix, cut) for h, ix in C.halves(D, OLD if kind == "old" else HALVES).items() for cut in ((0.0, 0.25) if kind == "judged" else (0.0,))]
    h, ix, cut = cells[q]
    H, cost = R.blocks(ix, B, DAYS, 69), C.cost_of(D, cut)
    if kind == "comm":
        cost = cost + (CS - COMM)
    L = [f"{h}, {'the full edge' if not cut else 'a quarter of the edge gone'}, {len(ix)} sessions, {B:,} histories, {'5' if kind == 'bars' else '1'}-minute bars, ${CS if kind == 'comm' else COMM:.2f} a contract", HEAD]
    res = {}
    for w, (e, f, rule) in {**WAYS, **(MORE if kind != "judged" or not cut else {})}.items():
        W = np.array(RULES[rule], np.int64)
        res[w] = np.array([business(X, rec, e, f, W, CLOSER, cost, 7.0, 19) for rec in H])
        L.append(f"  {w:26s}" + line(res[w], None if w == "NOW" else res["NOW"]))
    never = X[:3] + (np.zeros_like(X[3]),) + X[4:]                       # information: somebody who never takes the 3:10 PM trade, so every evaluation trades the drive
    z = np.array([business(never, rec, 0, 0, np.array(RULES["whole"], np.int64), CLOSER, cost, 7.0, 19) for rec in H])
    L.append(f"  {'NOW without 3:10 PM':26s}" + line(z, res["NOW"]))
    if kind == "judged":
        a = res["NOW"]
        for w in list(WAYS)[1:]:
            z = res[w]
            t = (z[:, 2].mean() > a[:, 2].mean(), 100 * ((z[:, 2] < 0).mean() - (a[:, 2] < 0).mean()) <= 0.5, np.median(z[:, 1]) <= np.median(a[:, 1]))
            L.append(f"  judged {w}: average higher {'yes' if t[0] else 'NO'}, losing histories at most 0.5 points more {'yes' if t[1] else 'NO'}, payout 2 not later {'yes' if t[2] else 'NO'} -> {'passes here' if all(t) else 'fails here'}")
    open(out, "w").write("\n".join(L) + "\n\n")
    print("\n".join(L))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], *(int(x) for x in sys.argv[4:5]))
