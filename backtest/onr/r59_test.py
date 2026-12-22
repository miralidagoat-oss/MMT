#!/usr/bin/env python3
"""Round 59, the one-shot test: Jan 2023 - Nov 2026, opened once, for the picks that r59_design.py wrote (and that were committed
before). Then the walk-forward route, and tables of every named strategy. Usage: r59_test.py RUNS_DIR RESULTS_DIR"""
import csv
import json
import os
import sys
from math import erf, sqrt

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r59_design as Dz  # noqa: E402
import r59_lib as L  # noqa: E402
from r59_engine import dn  # noqa: E402

OUT, RES = sys.argv[1:3]
A0, B0, MID = "2023-01-01", "2026-12-31", "2025-01-01"
lines = []


def say(s=""):
    print(s, flush=True)
    lines.append(s)


def pv(t):
    return 0.5 * (1 - erf(t / sqrt(2)))


def bh(ps, q=0.10):
    o = np.argsort(ps)
    k = 0
    for r, i in enumerate(o, 1):
        if ps[i] <= q * r / len(ps):
            k = r
    ok = np.zeros(len(ps), bool)
    ok[o[:k]] = True
    return ok


_R = {}


def R(mk, a, b):
    if (mk, a, b) not in _R:
        _R[mk, a, b] = L.Runs(OUT, mk, a, b)
    return _R[mk, a, b]


def series(pk, a, b):
    r = R(pk["market"], a, b)
    i = r.keys.index(tuple(pk["key"]))
    s = pk["side"]
    return r.days, s * r.g[i] - r.cost * r.t[i] - s * r.b[i], s * r.g[i] - r.cost * r.t[i], r.t[i]


def judge(name, rows):
    """rows: (label, days, excess, net)"""
    if not rows:
        say(f"{name}: no picks, nothing to test")
        return []
    t = np.array([float(L.tstat(x)) for _, _, x, _ in rows])
    h = [(n[d < dn(MID)].mean() > 0, n[d >= dn(MID)].mean() > 0) for _, d, _, n in rows]
    ok = (t >= 1.65) & np.array([a and b for a, b in h])
    if len(rows) > 1:
        ok &= bh(np.array([pv(z) for z in t]))
    say(f"{name}: {len(rows)} tested, {int((t > 0).sum())} beat the drift after costs, {int((t >= 1.65).sum())} reached t 1.65 (by luck {0.05 * len(rows):.1f}), PASSED: {int(ok.sum())}")
    for (l, d, x, n), z, (p, q), k in zip(rows, t, h, ok):
        say(f"   t {z:5.2f}  net {n.mean() * 252:+7.1f} ADR a year ({'+' if p else '-'} 2023-24, {'+' if q else '-'} 2025-26)  {'PASS' if k else 'fail'}  {l}")
    return ok


def blend(picks, a, b):
    """equal-risk average (design-year risk) of the picks' series on every day any of their markets traded"""
    nd = dn(b) - dn(a) + 1
    X, N, C = np.zeros(nd), np.zeros(nd), np.zeros(nd)
    for p in picks:
        d, x, n, _ = series(p, a, b)
        X[d - dn(a)] += x / p["sd"]
        N[d - dn(a)] += n / p["sd"]
        C[d - dn(a)] += 1
    u = C > 0
    return np.flatnonzero(u) + dn(a), X[u] / C[u], N[u] / C[u]


def walk(k=20, back=4, ban=None):
    """every January: the k best versions (one per strategy and market) of the last `back` years by t, traded for a year;
    ban(market, key): versions left out (r59_sens.py)"""
    keys, cnt, S1, S2, N1 = [], {}, {}, {}, {}
    for mk in L.ALL:
        r = R(mk, "2011-01-01", B0)
        y = L.years(r.days)
        for side in (1, -1):
            x, n = r.exc(side), r.net(side)
            act = np.stack([(r.t[:, y == Y] > 0).sum(axis=1) for Y in range(2011, 2027)])
            S1[mk, side] = np.stack([x[:, y == Y].sum(axis=1, dtype=np.float64) for Y in range(2011, 2027)])
            S2[mk, side] = np.stack([(x[:, y == Y].astype(np.float64) ** 2).sum(axis=1) for Y in range(2011, 2027)])
            N1[mk, side] = (np.stack([n[:, y == Y].sum(axis=1, dtype=np.float64) for Y in range(2011, 2027)]), act)
        cnt[mk] = np.array([(y == Y).sum() for Y in range(2011, 2027)])
    out = []
    for Y in range(2011 + back, 2027):
        j = slice(Y - 2011 - back, Y - 2011)
        cand = []
        for mk in L.ALL:
            r = R(mk, "2011-01-01", B0)
            for side in (1, -1):
                n = cnt[mk][j].sum()
                a, b = S1[mk, side][j].sum(axis=0), S2[mk, side][j].sum(axis=0)
                sd = np.sqrt(np.maximum(b - a * a / n, 0) / (n - 1))
                t = np.where(sd > 0, a / np.maximum(sd, 1e-12) / np.sqrt(n), 0)
                net, act = N1[mk, side]
                good = (act[j].sum(axis=0) >= 40) & (net[j].sum(axis=0) > 0)
                for i in np.argsort(-np.where(good, t, -9))[:200 if ban is None else 4000]:
                    if good[i] and not (ban is not None and ban(mk, r.keys[i])):
                        cand.append((t[i], mk, r.keys[i], side, sd[i]))
        cand.sort(key=lambda z: -z[0])
        seen, pick = set(), []
        for t, mk, key, side, sd in cand:
            if (key[1], mk) in seen:
                continue
            seen.add((key[1], mk))
            pick.append(dict(market=mk, key=list(key), side=side, sd=float(sd)))
            if len(pick) == k:
                break
        d, x, n = blend(pick, "2011-01-01", B0)
        q = L.years(d) == Y
        out.append((Y, d[q], x[q], n[q], pick))
    return out


if __name__ == "__main__":
    P = json.load(open(os.path.join(RES, "picks.json")))
    say(f"One-shot test, {A0} to Nov 2026. Pass: t of the excess >= 1.65, money made after costs in 2023-24 and in 2025-26, and Benjamini-Hochberg at 10% inside the route")
    for nm, k in (("ROUTE A (single tests over the luck line)", "A"), ("ROUTE R (designed on 2019-22)", "R")):
        judge(nm, [(f"{p['market']} {Dz.lab(p['key'], p['side'])}", *series(p, A0, B0)[:3]) for p in P[k]])
    ids, T, NET, ACT, SD, SEG, *_ = Dz.single("2011-01-01", L.END_DESIGN, L.MIN_ACTIVE)
    names, X, N, days, size = Dz.pooled(A0, B0, ids, SD)
    look = {n: i for i, n in enumerate(names)}
    judge("ROUTE P (one strategy over all markets)", [(f"{p['name']} ({p['style']}){'' if p['side'] > 0 else ' -- THE OPPOSITE'}", days, X[look[p["name"], p["style"], p["side"]]], N[look[p["name"], p["style"], p["side"]]]) for p in P["P"]])
    d, x, n = blend(P["B"], A0, B0)
    judge(f"ROUTE B (portfolio of {len(P['B'])} rules)", [("the portfolio", d, x, n)])
    say("   by year, in standard deviations a year (excess / after costs): " + ", ".join(f"{y}: {x[L.years(d) == y].sum() / x.std() / sqrt(252):+.2f} / {n[L.years(d) == y].sum() / n.std() / sqrt(252):+.2f}" for y in range(2023, 2027)))
    judge("ROUTE C (the 20 best different strategies)", [(f"{p['market']} {Dz.lab(p['key'], p['side'])} (design t {p['t']:.2f})", *series(p, A0, B0)[:3]) for p in P["C"]])
    W = walk()
    x, n, y = np.concatenate([w[2] for w in W]), np.concatenate([w[3] for w in W]), np.concatenate([np.full(len(w[2]), w[0]) for w in W])
    q = y >= 2023
    say(f"ROUTE W (every January the 20 best of the last 4 years, 2015-2026): t {float(L.tstat(x)):.2f} on the excess, {float(L.tstat(n)):.2f} after costs; 2023-26: {float(L.tstat(x[q])):.2f} / {float(L.tstat(n[q])):.2f};"
        f" {'PASS' if L.tstat(x) >= 2 and n[q].mean() > 0 and x[q].mean() > 0 else 'fail'}")
    say("   by year (t after costs): " + ", ".join(f"{w[0]}: {float(L.tstat(w[3])):+.2f}" for w in W))

    # how design results carry over, and one row for every named strategy
    T2, NET2, NT, NT2 = np.zeros(len(ids)), np.zeros(len(ids)), np.zeros(len(ids)), np.zeros(len(ids))
    for mk in L.ALL:
        r, r0 = R(mk, A0, B0), R(mk, "2011-01-01", L.END_DESIGN)
        for side in (1, -1):
            w = [j for j, z in enumerate(ids) if z[0] == mk and z[3] == side]
            v = [ids[j][1] for j in w]
            T2[w], NET2[w] = L.tstat(r.exc(side)[v]), r.net(side)[v].mean(axis=1)
            NT[w], NT2[w] = r0.t[v].mean(axis=1), r.t[v].mean(axis=1)
    pub = np.array([z[3] > 0 for z in ids])
    say(f"\nHow the past carries over (all {len(ids)} tests): correlation of design t and test t {np.corrcoef(T, T2)[0, 1]:+.3f}; as published only {np.corrcoef(T[pub], T2[pub])[0, 1]:+.3f}")
    for a, b in ((-9, -2), (-2, 0), (0, 1), (1, 2), (2, 3), (3, 9)):
        z = (T >= a) & (T < b)
        if z.sum():
            say(f"   design t {a:+d} to {b:+d}: {z.sum():6d} tests, average test t {T2[z].mean():+.2f}, {np.mean(T2[z] >= 1.65):.1%} reached 1.65, {np.mean(NET2[z] > 0):.0%} made money after costs")
    say(f"   as published: {np.mean(NET2[pub] > 0):.0%} made money after costs in the test years, {np.mean((NET2[pub] > 0) & (NET[pub] > 0)):.0%} in both periods")
    g = {}
    for i, z in enumerate(ids):
        if z[3] > 0:
            g.setdefault((z[2][1], z[2][2]), []).append(i)
    dn_, dX, dN, dd, _ = Dz.pooled("2011-01-01", L.END_DESIGN, ids, SD)
    rows = []
    for (nm, fam), I in g.items():
        st = sorted({L.style(ids[i][2]) for i in I})
        pt = {}
        for s_ in st:
            j = look[nm, s_, 1]
            pt[s_] = (float(L.tstat(dX[dn_.index((nm, s_, 1))])), float(L.tstat(X[j])), float(L.tstat(dN[dn_.index((nm, s_, 1))])), float(L.tstat(N[j])))
        bs = max(pt, key=lambda s_: pt[s_][0])
        I = np.array(I)
        b = I[np.argmax(T[I])]
        rows.append([nm, fam, len(I), f"{np.mean(NET[I] > 0):.2f}", f"{np.mean(NET2[I] > 0):.2f}", f"{np.mean((NET[I] > 0) & (NET2[I] > 0)):.2f}", bs, *(f"{v:.2f}" for v in pt[bs]),
                     f"{ids[b][0]} {ids[b][2][3]}", f"{T[b]:.2f}", f"{T2[b]:.2f}", f"{NET[I].sum() / max(NT[I].sum(), 1e-9) * 100:.2f}", f"{NET2[I].sum() / max(NT2[I].sum(), 1e-9) * 100:.2f}"])
    rows.sort(key=lambda r: -float(r[7]))
    with open(os.path.join(RES, "strategies.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["strategy", "family", "versions", "share of versions with money after costs 2011-22", "same 2023-26", "both", "best pooled exit", "pooled t of the excess 2011-22", "2023-26",
                    "pooled t after costs 2011-22", "2023-26", "best single version", "its t 2011-22", "its t 2023-26", "average result a trade 2011-22, % of the average day's range", "2023-26"])
        w.writerows(rows)
    say(f"\nEvery named strategy, as published, over all its markets and time frames: {len(rows)} strategies")
    t1, t2, m1, m2 = (np.array([float(r[k]) for r in rows]) for k in (7, 8, 9, 10))
    say(f"   beat the drift after costs with t >= 1.65 in 2011-22: {int((t1 >= 1.65).sum())}; of those again in 2023-26: {int(((t1 >= 1.65) & (t2 >= 1.65)).sum())}; made money after costs in both: {int(((m1 > 0) & (m2 > 0)).sum())} of {len(rows)}")
    open(os.path.join(RES, "test.txt"), "w").write("\n".join(lines) + "\n")
    np.savez_compressed(os.path.join(OUT, "test_arrays.npz"), T=T, T2=T2, NET=NET, NET2=NET2)
