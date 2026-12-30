#!/usr/bin/env python3
"""The friend's second message (Dec 30 2026) on this engine: its exact rules, its way of counting, worse fills. Information, nothing is judged here.

usage: ONR_OD_K=0.05 python3 -I r69_reply.py R59_DATA_DIR OUT_DIR paid|stops|judged [POINTS a side worse]
  paid    the 07:30 order alone: a funded account opened on every start day and followed until it ends, for at most 1,200 sessions: how many are paid at least once, by start year
  stops   its table: closer stop, given up below $200; trade skipped, down to $75; both; against skipping and $200. Average money after 252 sessions, every start day, its way of counting (r69_gap.py)
  judged  round 69's own histories at the user's pace with cushions of $50 and $75
Its rule: all trades of a day together risk $600, or the cushion minus $10 if that is less; a stop that doesn't fit goes where the trade risks exactly what is left; with less than $50 left the trade is skipped;
a funded account is given up below a cushion of $75, an evaluation below $50. The fill cost is a constant inside compiled code, so every value gets a cache of its own."""
import os
import sys
import tempfile

WORSE = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
os.environ["NUMBA_CACHE_DIR"] = os.path.join(tempfile.gettempdir(), f"r69_reply_{WORSE:g}")

import numpy as np  # noqa: E402
from numba import njit  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r61_gold as G  # noqa: E402

BASE = G.SLIP
G.SLIP = BASE + WORSE
import r68_simple as R  # noqa: E402
import r69_closer as C  # noqa: E402

assert R.SLIP == C.SLIP == BASE + WORSE and BASE == 0.1875
YEARS = ((2011, 2013), (2014, 2020), (2021, 2025))
#        closer stop, given up below, least $ left for a trade
WAYS = {"trade skipped, given up below $200": (0, 200, 0), "closer stop, given up below $200": (1, 200, 50), "trade skipped, down to $75": (0, 75, 0), "closer stop, down to $75": (1, 75, 50), "closer stop, down to $50": (1, 50, 25)}
FIRST = next(iter(WAYS))


@njit(cache=True)
def fund(X, st, r, W, cost, path):
    """r69_closer.fund with the friend's wording of the rule: the trade risks exactly what is left (commission on top)"""
    adr, half, news, on, od, w, e, leg, has, o, h, l, c, cmin, cmax, worst, ib = X
    fl = 100.0 if st[2] > 0 or st[1] >= 1100.0 else st[1] - 1000.0
    cushion = st[0] - fl
    if cushion < W[1]:
        return -1, 0.0
    day, A = 0.0, adr[r]
    if not np.isnan(A) and not half[r] and w[r, 3] > w[r, 2]:
        n = max(1.0, min(10.0, np.floor(350.0 / A + 0.5)))
        left, m = min(600.0, cushion - 10.0), w[r, 3] - w[r, 2]
        path[:m] = 0.0
        for q, k in ((1, 0.35), (2, 0.25)):
            if (od[r] == 0 or not has[r, 1]) if q == 1 else np.isnan(ib[r, 0]):
                continue
            sd = k * A
            if n * sd * C.PV > left:
                if W[0] == 0 or left < W[2]:
                    continue
                sd = left / (n * C.PV)
            if q == 1:
                day += n * C.drive(o, h, l, c, w[r, 2], w[r, 3], od[r], e[r, 1] + od[r] * C.SLIP, A, sd, cost[r], path)
            else:
                day += n * C.first_hour(X, r, od[r], sd, 0.5 * A, cost[r], path)[1]
            left -= n * sd * C.PV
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
def business(X, rec, W, cost, gap, most, together):
    """together 1: at most five accounts open, evaluations included (round 69); 0: five funded places, a passed evaluation waits (the friend). Returns session of payout 2, money, funded accounts, paid at least once, evaluations"""
    st, state, got, path, no = np.zeros((60, 5)), np.zeros(60, np.int64), np.zeros(60), np.zeros(1500), np.zeros(3, np.bool_)
    out, due, days, seen = np.zeros(5), 0.0, 0, 0
    out[0] = 9999.0
    for k in range(len(rec)):
        if k >= due and out[4] < most and (together == 0 or (state > 0).sum() < 5):
            i = int(np.argmin(state))
            state[i], st[i, :], got[i] = 1, 0.0, 0.0
            out[1] -= R.PRICE
            out[4] += 1
            due += gap
        paid = 0
        for i in range(60):
            if state[i] == 3 and (state == 2).sum() < 5:
                state[i], st[i, :] = 2, 0.0
                out[2] += 1
            if state[i] == 1:
                x = R.ev_step(X, st[i], rec[k], R.FULL, no)
                if x != 0:
                    state[i] = 3 if x == 1 else 0
            elif state[i] == 2:
                x, amt = fund(X, st[i], rec[k], W, cost, path)
                if amt > 0:
                    out[1] += 0.9 * amt
                    out[3] += got[i] == 0
                    got[i] = 1
                    paid += 1
                if x != 0:
                    state[i] = 0
        for _ in range(min(paid, 1) if together == 0 else paid):
            seen += 1
            if seen == 2:
                out[0] = k + 1
    return out


@njit(cache=True)
def alone(X, rec, give, flat):
    """one funded account on the 07:30 order alone, until it ends: 1 if it is ever paid. flat 1: a target of $500 on every day"""
    st, no = np.zeros(5), np.zeros(3, np.bool_)
    for k in range(len(rec)):
        fl = 100.0 if st[1] >= 1100.0 else st[1] - 1000.0
        cushion = st[0] - fl
        if cushion < give:
            return 0
        if not np.isnan(X[0][rec[k]]):
            day = R.simple_day(X, rec[k], 1.0, min(600.0, cushion - 10.0), 500.0, False, no)[1] if flat == 0 else flat_day(X, rec[k], min(600.0, cushion - 10.0))
            st[0] += day
            if st[0] <= fl:
                return 0
            st[1] = max(st[1], st[0])
            st[3] += day >= 100.0
            if st[3] >= 5 and st[0] >= 1000.0:
                return 1
    return 0


@njit(cache=True)
def flat_day(X, r, room):
    """the 07:30 order with a target of $500 whatever the range"""
    adr, half, news, on, od, w, e, leg, has, o, h, l, c, cmin, cmax, worst, ib = X
    if half[r] or np.isnan(ib[r, 0]):
        return 0.0
    A, a0, b0 = adr[r], w[r, 2], w[r, 3]
    s = od[r]
    if s == 0:
        s = 1 if ib[r, 2] >= 0.5 * (ib[r, 0] + ib[r, 1]) else -1
    sd = min(0.25 * A, (room - C.COMM) / C.PV)
    if sd < 5.0:
        return 0.0
    lvl = ib[r, 0] + C.TK if s == 1 else ib[r, 1] - C.TK
    for j in range(a0 + int(ib[r, 3]), a0 + int(ib[r, 4]) + 1):
        if (h[j] >= lvl) if s == 1 else (l[j] <= lvl):
            E0 = (max(lvl, o[j]) if s == 1 else min(lvl, o[j])) + s * C.SLIP
            if (E0 - (l[j] if s == 1 else h[j])) * s >= sd:
                return -(sd * C.PV + C.SLIP * C.PV + C.COMM)
            px, _, _ = C.M._walk(o, h, l, c, j + 1, b0, s, E0, sd, 500.0 / C.PV, C.SLIP)
            return (px - E0) * s * C.PV - C.COMM
    return 0.0


def main(gd, out, part):
    os.makedirs(out, exist_ok=True)
    L = []

    def say(s=""):
        print(s, flush=True)
        L.append(s)
    D, X = R.prep(C.sessions(gd, 1))
    c = C.cost_of(D, 0.0)
    year = np.array([int(str(np.datetime64(int(d), "D"))[:4]) for d in D.day])
    ko = np.flatnonzero(~np.isnan(D.adr) & (D.day >= G.dn("2011-03-01")) & (D.day <= G.dn("2026-11-20")))
    worse = f", every market and stop fill {WORSE:g} points a side worse" if WORSE else ""
    if part == "paid":
        say(f"The 07:30 order alone: a funded account opened on every start day, followed until it ends (at most 1,200 sessions); paid at least once{worse}")
        say("the friend: 63 / 49 / 53% started 2011-13 / 2014-20 / 2021-25; 2014 to 2020: 90 / 39 / 62 / 52 / 34 / 24 / 43%; with a flat $500 target 46% in 2014-20")
        for nm, give, flat in (("as here, given up below $50", 50, 0), ("given up below $75", 75, 0), ("given up below $75, a flat $500 target", 75, 1)):
            y = year[ko]
            z = np.array([alone(X, ko[i:i + 1200], float(give), flat) for i in range(len(ko))])
            say(f"  {nm:42s}" + " / ".join(f"{100 * z[(y >= a) & (y <= b)].mean():.0f}" for a, b in YEARS) + "%;  2011 to 2025: " + " ".join(f"{100 * z[y == q].mean():.0f}" for q in range(2011, 2026)))
    elif part == "stops":
        y0 = year[ko[:len(ko) - R.DAYS + 1]]
        say(f"Average money after 252 sessions, every start day, its way of counting, 1-minute bars{worse}; started 2011-13 / 2014-20 / 2021-25")
        say("the friend, against the first line: closer and $200 -15 / -4 / -1%; skipped and $75 -7 / -5 / -1%; both -2 / +28 / +27%; both with fills 0.5 points a side worse -3 / +23 / +31%")
        base = None
        for nm, W in WAYS.items():
            z = np.array([business(X, ko[i:i + R.DAYS], np.array(W, float), c, 10.5, 999, 0) for i in range(len(y0))])
            v = [z[(y0 >= a) & (y0 <= b)] for a, b in YEARS]
            m = np.array([x[:, 1].mean() for x in v])
            base = m if base is None else base
            say(f"  {nm:36s}" + " / ".join(f"${x:,.0f}" for x in m) + ("" if nm == FIRST else "   " + " / ".join(f"{100 * (a / b - 1):+.0f}%" for a, b in zip(m, base))) + "   medians " + " / ".join(f"${np.median(x[:, 1]):,.0f}" for x in v)
                + "; payout 2 " + " / ".join(R.med(x[:, 0]) for x in v) + "; paid once " + " / ".join(f"{100 * x[:, 3].sum() / x[:, 2].sum():.0f}" for x in v) + "%   by year " + " ".join(f"{z[y0 == q, 1].mean():,.0f}" for q in range(2011, 2026)))
    else:
        say(f"Round 69's histories at your pace (one evaluation every 7 sessions, at most 19 and five open), average money after 252 sessions, full edge, 1-minute bars{worse}")
        for h, ix in C.halves(D, C.HALVES).items():
            H = R.blocks(ix, 2000, R.DAYS, 69)
            base = None
            for nm, W in WAYS.items():
                z = np.array([business(X, rec, np.array(W, float), c, 7.0, 19, 1) for rec in H])
                base = z if base is None else base
                say(f"  {h}  {nm:36s}${z[:, 1].mean():7,.0f}  {100 * (z[:, 1].mean() / base[:, 1].mean() - 1):+4.0f}%   ends below zero {100 * (z[:, 1] < 0).mean():4.1f}%   payout 2 {R.med(z[:, 0])}")
    open(os.path.join(out, f"reply_{part}{f'_{WORSE:g}' if WORSE else ''}.txt"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    assert E.OD_K == 0.05
    main(*sys.argv[1:4])
