#!/usr/bin/env python3
"""Round 59, design stage: reads only sessions to Dec 31 2022, applies the fixed routes of PREREG_R59.md and writes the picks.
Usage: r59_design.py RUNS_DIR RESULTS_DIR"""
import json
import os
import sys
from math import erf, sqrt

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r59_lib as L  # noqa: E402
from r59_engine import dn  # noqa: E402

OUT, RES = sys.argv[1:3]
os.makedirs(RES, exist_ok=True)
DRAWS = 400
lines = []


def say(s=""):
    print(s, flush=True)
    lines.append(s)


def line_of(mx):
    return float(np.quantile(mx, 0.95))


def single(a, b, min_active):
    """every eligible test on [a, b]: list of (market, key, side), t of the excess, net mean, and the luck line"""
    S = L.signs(DRAWS)
    ids, T, NET, ACT, SD, SEG = [], [], [], [], [], []
    mx = np.full(DRAWS, -9.0)
    n2 = np.zeros(DRAWS)
    n3 = np.zeros(DRAWS)
    for mk in L.ALL:
        r = L.Runs(OUT, mk, a, b)
        assert r.days[-1] <= dn(L.END_DESIGN)
        s = S[:, r.days - L.D0]
        el = r.active >= min_active
        for side in (1, -1):
            x, n = r.exc(side), r.net(side)
            t = L.tstat(x)
            ts = L.t_signed(x[el], s)
            mx = np.maximum(mx, ts.max(axis=1))
            n2 += (ts >= 2).sum(axis=1)
            n3 += (ts >= 3).sum(axis=1)
            seg = np.array([[(x[:, q].mean(axis=1) > 0) & (n[:, q].mean(axis=1) > 0)] for q in ((r.days >= dn(p)) & (r.days <= dn(e)) for p, e in L.SEGS) if q.any()])
            for i in np.flatnonzero(el):
                ids.append((mk, i, r.keys[i], side))
            T.append(t[el])
            NET.append(n[el].mean(axis=1))
            ACT.append(r.active[el])
            SD.append(x[el].std(axis=1, ddof=1))
            SEG.append(seg[:, 0, el].all(axis=0))
    return ids, *(np.concatenate(z) for z in (T, NET, ACT, SD, SEG)), line_of(mx), n2, n3


def pooled(a, b, ids, SD):
    """one named strategy (and one family) over all markets and time frames, equal risk per version; returns names, series, days"""
    g = {}
    for q, (mk, i, k, side) in enumerate(ids):
        g.setdefault((k[1], L.style(k), side), []).append(q)
        g.setdefault(("all of: " + k[2], "", side), []).append(q)
    names = list(g)
    nd = dn(b) - dn(a) + 1
    X, C = np.zeros((len(names), nd)), np.zeros((len(names), nd))
    N = np.zeros((len(names), nd))
    where = {}
    for gi, nm in enumerate(names):
        for q in g[nm]:
            where.setdefault(ids[q][0], []).append((gi, ids[q][1], ids[q][3], SD[q]))
    for mk, w in where.items():
        r = L.Runs(OUT, mk, a, b)
        gi, vi, sd_, w_ = (np.array(z) for z in zip(*w))
        for side in (1, -1):
            q = sd_ == side
            x, n = r.exc(side), r.net(side)
            A, Bn = np.zeros((len(names), len(r.days))), np.zeros((len(names), len(r.days)))
            np.add.at(A, gi[q], x[vi[q]] / w_[q, None])
            np.add.at(Bn, gi[q], n[vi[q]] / w_[q, None])
            cnt = np.bincount(gi[q], minlength=len(names))
            d = r.days - dn(a)
            X[:, d] += A
            N[:, d] += Bn
            C[:, d] += cnt[:, None]
    use = C.max(axis=0) > 0
    with np.errstate(all="ignore"):
        X, N = np.where(C > 0, X / C, 0.0), np.where(C > 0, N / C, 0.0)
    return names, X[:, use], N[:, use], np.flatnonzero(use) + dn(a), [len(g[k]) for k in names]


def lab(k, side):
    return f"{k[1]} [{k[3]}]" + ("" if side > 0 else "  -- THE OPPOSITE")


if __name__ == "__main__":
    a, b = "2011-01-01", L.END_DESIGN
    ids, T, NET, ACT, SD, SEG, line, n2, n3 = single(a, b, L.MIN_ACTIVE)
    nm = {(k[0], k[1]) for _, _, k, _ in ids}
    say(f"Design years {a} to {b}: {len(ids)} tests ({len(ids) // 2} versions, each as published and as its exact opposite), {len({k[1] for _, _, k, _ in ids})} named strategies, 7 markets")
    say(f"as published: {np.mean(NET[[i for i, z in enumerate(ids) if z[3] > 0]] > 0):.0%} made money after costs, {np.mean(T[[i for i, z in enumerate(ids) if z[3] > 0]] > 0):.0%} beat the market's own drift after costs")
    say(f"t >= 2: {int((T >= 2).sum())} tests (random signs: {n2.mean():.0f} on average, 95% of draws under {np.quantile(n2, .95):.0f});  t >= 3: {int((T >= 3).sum())} (random signs: {n3.mean():.0f}, {np.quantile(n3, .95):.0f})")
    say(f"\nROUTE A, single tests. Luck line (95% of the best of {len(ids)} random-sign results lie under it): t = {line:.2f}; best real t = {T.max():.2f}")
    o = np.argsort(-T)
    A = [i for i in o if T[i] > line and NET[i] > 0]
    say(f"above the line and profitable: {len(A)}")
    say("  the 30 best:")
    for i in o[:30]:
        mk, _, k, side = ids[i]
        say(f"   t {T[i]:5.2f}  net {NET[i] * 252:+7.1f} ADR a year  {ACT[i]:5d} days  {mk:3s} {lab(k, side)}")

    names, X, N, days, size = pooled(a, b, ids, SD)
    tp = L.tstat(X)
    s = L.signs(DRAWS)[:, days - L.D0]
    lp = line_of(L.t_signed(X, s).max(axis=1))
    say(f"\nROUTE P, one strategy over all markets and time frames: {len(names)} pooled tests, luck line t = {lp:.2f}, best real t = {tp.max():.2f}")
    op = np.argsort(-tp)
    P = [i for i in op if tp[i] > lp and N[i].mean() > 0]
    say(f"above the line and profitable: {len(P)}")
    for i in op[:20]:
        say(f"   t {tp[i]:5.2f}  net {'+' if N[i].mean() > 0 else '-'}  {size[i]:3d} versions  {names[i][0]} ({names[i][1]}){'' if names[i][2] > 0 else '  -- THE OPPOSITE'}")

    ar = "2019-01-01"
    idr, Tr, NETr, ACTr, SDr, _, lr, _, _ = single(ar, b, 40)
    og = np.argsort(-Tr)
    Rr = [i for i in og if Tr[i] > lr and NETr[i] > 0]
    say(f"\nROUTE R, designed on 2019-2022 only: {len(idr)} tests, luck line t = {lr:.2f}, best real t = {Tr.max():.2f}; above the line and profitable: {len(Rr)}")
    for i in og[:10]:
        mk, _, k, side = idr[i]
        say(f"   t {Tr[i]:5.2f}  net {NETr[i] * 252:+7.1f} ADR a year  {mk:3s} {lab(k, side)}")

    best = {}
    for i in o:
        mk, _, k, side = ids[i]
        if T[i] >= 2 and SEG[i] and (k[1], mk) not in best:
            best[k[1], mk] = i
    Bp = sorted(best.values())
    fam, mkt = {}, {}
    for i in Bp:
        fam[ids[i][2][2]] = fam.get(ids[i][2][2], 0) + 1
        mkt[ids[i][0]] = mkt.get(ids[i][0], 0) + 1
    say(f"\nROUTE B, portfolio of every rule with t >= 2 that made money in all three design blocks, one version per strategy and market: {len(Bp)} rules ({sum(ids[i][3] < 0 for i in Bp)} are the opposite of a published one)")
    say(f"   markets {dict(sorted(mkt.items(), key=lambda z: -z[1]))}\n   families {dict(sorted(fam.items(), key=lambda z: -z[1])[:12])}")
    Cc, seen = [], set()
    for i in o:
        if ids[i][2][1] not in seen and NET[i] > 0:
            seen.add(ids[i][2][1])
            Cc.append(i)
        if len(Cc) == 20:
            break
    say("\nROUTE C, the 20 best different strategies: " + "; ".join(f"{ids[i][0]} {lab(ids[i][2], ids[i][3])}" for i in Cc))
    say("\nPower: chance that a rule with a true yearly Sharpe ratio of 0.5 / 1.0 / 1.5 / 2.0 gets over route A's line: "
        + " / ".join(f"{0.5 * (1 + erf((q * sqrt(12) - line) / sqrt(2))):.0%}" for q in (0.5, 1.0, 1.5, 2.0))
        + "; reaches t >= 2 (route B): " + " / ".join(f"{0.5 * (1 + erf((q * sqrt(12) - 2) / sqrt(2))):.0%}" for q in (0.5, 1.0, 1.5, 2.0)))
    pack = lambda I, id_, sd_, t_: [dict(market=id_[i][0], key=list(id_[i][2]), side=int(id_[i][3]), sd=float(sd_[i]), t=float(t_[i])) for i in I]
    json.dump(dict(A=pack(A, ids, SD, T), P=[dict(name=names[i][0], style=names[i][1], side=int(names[i][2]), t=float(tp[i])) for i in P],
                   R=pack(Rr, idr, SDr, Tr), B=pack(Bp, ids, SD, T), C=pack(Cc, ids, SD, T), line=line, line_P=lp, line_R=lr),
              open(os.path.join(RES, "picks.json"), "w"), indent=0)
    open(os.path.join(RES, "design.txt"), "w").write("\n".join(lines) + "\n")
