#!/usr/bin/env python3
"""Round 61, second part (PREREG_R61.md): the six Nasdaq rules of round 59 in the user's accounts.

usage: ONR_OD_K=0.05 python3 -I r61_rules.py DATA_DIR R59_DATA_DIR WALK_DIR OUT_DIR
WALK_DIR: walk_nq.json from r59_rewalk.py (session -> trades: entry minute after 18:00, side, entry, exit, exit minute, stop distance)

E1: an evaluation that takes the rule's first signal of the day with the book's own bracket and size, out at 15:55 (the overnight rule
at 09:30), nothing else. F2: the funded book plus the rule's trades, at the book's number of contracts, with the rule's own stops and
targets, in time order inside the day's budget (the first-hour breakout reserves its risk at 10:30)."""
import json
import os
import sys

import numpy as np
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_sim as M  # noqa: E402
import r61_gold as G  # noqa: E402


def windows(npz, D, trades, last):
    """the rule's first trade of each session as a window of 1-minute bars from the minute after the entry; and all its trades"""
    z = np.load(npz)
    days, O, H, L, C, end = (z[k] for k in ("days", "O", "H", "L", "C", "end"))
    at = {int(d): i for i, d in enumerate(days)}
    K = D.K
    s_, e_, x_ = np.zeros(K, np.int64), np.zeros(K), np.zeros(K)
    w = np.zeros((K, 2), np.int64)
    oo, cc, lo, hi = [], [], [], []
    T = np.zeros((K, 6, 4))                                     # entry minute, stop distance $, result $ (one contract); used
    n = 0
    for k in range(K):
        d = int(D.day[k])
        tr = trades.get(str(np.datetime64(d, "D")), [])
        i = at.get(d)
        if i is None or not tr or np.isnan(D.adr[k]):
            continue
        f = D.scale[k]
        for q, (m, side, E0, px, mx, dist) in enumerate(tr[:6]):
            T[k, q] = m, (abs(dist) if dist else 1e9) * f * M.PV, ((px - E0) * side * f - 2 * D.slip) * M.PV - 1.0, 1
        m, side, E0 = int(tr[0][0]), int(tr[0][1]), float(tr[0][2])
        # the walk is on ratio-adjusted prices: use the move in percent on the session's own price
        g = f * (D.lvl[k] / float(O[i, 930 if end[i] > 930 else 0]))
        b = min(last, int(end[i]))
        if b <= m:
            continue
        x = np.arange(m + 1, b)
        px = O[i, last] if end[i] > last else C[i, end[i] - 1]
        a = [np.r_[v[i, x], px] * g for v in (O, H, L, C)]
        s_[k], e_[k], x_[k] = side, E0 * g, (L[i, m] if side > 0 else H[i, m]) * g
        w[k] = n, n + len(x) + 1
        n += len(x) + 1
        oo.append(a[0]), cc.append(a[3]), lo.append(np.minimum.accumulate(a[2])), hi.append(np.maximum.accumulate(a[1]))
        for q in range(len(tr[:6])):                            # stops and results in the same units
            T[k, q, 1] *= g / f
            T[k, q, 2] = (T[k, q, 2] + 1.0 + 2 * D.slip * M.PV) * g / f - 2 * D.slip * M.PV - 1.0
    cat = lambda v: np.concatenate(v) if v else np.zeros(1)     # noqa: E731
    return (s_, e_, x_, w, cat(oo), cat(cc), cat(lo), cat(hi)), T


@njit(cache=True)
def evals(D, R, T, day, ks, slip, comm, out):
    adr = D[0]
    s_, e_, x_, w, o, c, lo, hi = R
    for i in range(len(ks)):
        out[i, 0], out[i, 1] = np.nan, np.nan
        pnl = peak = best = 0.0
        for k in range(ks[i], len(day)):
            fl = T[M.E_LOCK] if peak >= T[M.E_MLL] + T[M.E_LOCK] else peak - T[M.E_MLL]
            m = T[M.E_MLL] / 1000.0
            cushion = pnl - fl
            res = 0
            if cushion < 50.0 * m:
                res = -1
            elif s_[k] != 0 and not np.isnan(adr[k]):
                n, sd, td = M.eval_bracket(T, adr[k], cushion, best, pnl, comm)
                s = s_[k]
                E0 = e_[k] + s * slip
                if (E0 - x_[k]) * s >= sd:
                    px = E0 - s * (sd + slip)
                else:
                    px = M.bracket(o, c, lo, hi, w[k, 0], w[k, 1], s, E0, sd, td, slip)
                v = (px - E0) * s * n * M.PV - n * comm
                pnl += v
                best = max(best, v)
                if pnl <= fl:
                    res = -1
                else:
                    peak = max(peak, pnl)
                    if pnl >= max(T[M.E_TARGET], best / T[M.E_PASS]):
                        res = 1
            if res != 0:
                out[i, 0], out[i, 1] = 1.0 if res == 1 else 0.0, k - ks[i] + 1
                break


def net(a, b, T):
    a, b = a[~np.isnan(a[:, 0])], b[~np.isnan(b[:, 0])]
    p, le, v, lf = a[:, 0].mean(), a[:, 1].mean(), b[:, 0].mean(), b[:, 2].mean()
    fee = T[M.FLAT] + T[M.MONTHLY] * np.ceil(a[:, 1] * 1.4483 / 30.0).mean()
    return (p * 0.9 * v - fee) / (le + p * lf), p, le, v, lf


def main(dd, gd, walk, out):
    L = []

    def say(s=""):
        print(s, flush=True)
        L.append(s)
    D = G.load(dd, gd)
    D.lvl = G.level(D.S)
    W = json.load(open(os.path.join(walk, "walk_nq.json")))
    PER = {"2019-22": ("2019-12-02", "2022-08-31"), "2022-26": ("2022-12-01", "2026-05-29")}
    say("Round 61: the six Nasdaq rules, one always-filled slot, today's contract sizes; net $ a session (the book: E0 + F0)")
    say("columns: rule in the evaluation + book funded | book evaluation + book and rule funded | both; each 2019-22 / 2022-26")
    go, plans = [], {}
    for n, orb in (("L25f", 0), ("L50f", 0), ("L150f", 0), ("T50n", 1), ("T150n", 1)):
        T = M.ALL[n]
        base = {}
        for per, (a, b) in PER.items():
            ks = G.sel(D, a, b)
            e0, f0 = np.empty((len(ks), 2)), np.empty((len(ks), 3))
            G.evals(D.tup(), T, D.day, ks, D.slip, D.comm, e0)
            G.funded(D.tup(), T, D.day, ks, orb, f0)
            chk = np.empty((len(ks), 3))
            G.funded(D.tup(), G.row(T, G.PAIRS_E[0], ("rule", 3, 0)), D.day, ks, orb, chk)
            base[per] = (ks, e0, f0, net(e0, f0, T))
            if per == "2019-22" and n == "L25f":
                d = np.nanmax(np.abs(np.nan_to_num(chk) - np.nan_to_num(f0)))
                say(f"(the funded walk without a rule against r60_sim: largest difference {d:.6f}; only the IB's reserved risk can differ, and it is last)")
        say(f"\n{n}: the book {base['2019-22'][3][0]:+.2f} / {base['2022-26'][3][0]:+.2f}")
        for name, tr in W.items():
            R, X = windows(os.path.join(gd, "NQ.npz"), D, tr, 930 if "overnight" in name else 1315)
            D.rule = X
            z = []
            for per in PER:
                ks, e0, f0, _ = base[per]
                e1, f2 = np.empty((len(ks), 2)), np.empty((len(ks), 3))
                evals(D.tup(), R, T, D.day, ks, D.slip, D.comm, e1)
                G.funded(D.tup(), G.row(T, G.PAIRS_E[0], ("rule", 3, 0)), D.day, ks, orb, f2)
                z.append((net(e1, f0, T), net(e0, f2, T), net(e1, f2, T)))
            ok = [all(z[i][j][0] > base[per][3][0] for i, per in enumerate(PER)) for j in range(3)]
            D.rule = None
            if ok[1]:
                plans.setdefault(name, (X, []))[1].append(n)
            if any(ok):
                go.append((n, name, [w for w, x in zip(("evaluation", "funded", "both"), ok) if x]))
            say(f"  {name:46s} " + " | ".join(f"{z[0][j][0]:+7.2f} / {z[1][j][0]:+7.2f}{' <-' if ok[j] else '   '}" for j in range(3))
                + f"   (evaluation passes {100 * z[0][0][1]:.0f}% / {100 * z[1][0][1]:.0f}% in {z[0][0][2]:.0f} / {z[1][0][2]:.0f} sessions)")
    say("\nmore than the book in both parts: " + ("; ".join(f"{a} {b} ({', '.join(c)})" for a, b, c in go) if go else "none"))
    say("\nThe plan with each of them in the funded accounts it helped (205 starts, 36 months, Topstep's limits of Dec 16 2026)")
    say(G.HEAD)
    ks = G.starts(D)
    H = G.histories(D, 1000, G.N36, 20, 61, lo=int(np.flatnonzero(~np.isnan(D.adr))[0]))
    e0, f0 = G.PAIRS_E[0], G.PAIRS_F[0]
    B, Bh = G.run(D, G.types_for((None, None)), ks), G.boot(D, G.types_for((None, None)), H)
    say(G.line("the plan as now", B))
    rows = []
    for name, (X, ty) in plans.items():
        D.rule = X
        way = G.types_for(({t: (e0, ("rule", 3, 0) if t in ty else f0) for t in G.PLAN_TYPES}, None))
        say(G.line(f"{name[:30]} ({', '.join(ty)})"[:46], G.run(D, way, ks), B))
        rows.append((name, ty, G.boot(D, way, H)))
        D.rule = None
    say("the same on 1,000 resampled histories (blocks of 20 sessions)")
    say(G.line("the plan as now", Bh))
    for name, ty, R in rows:
        say(G.line(f"{name[:30]} ({', '.join(ty)})"[:46], R, Bh))
    open(os.path.join(out, "rules.txt"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    assert E.OD_K == 0.05
    main(*sys.argv[1:5])
