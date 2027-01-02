#!/usr/bin/env python3
"""Round 73 (PREREG_R73.md): a funded Lucid 25K that rests while VXN's last close is above a limit; the evaluations go on.

usage: ONR_OD_K=0.05 python3 -I r73_pause.py R59_DATA_DIR VOL_DIR WORK_DIR PART [LIMIT]
  grid0-3   every limit in one of the four periods (the last two also with a quarter of the edge gone) -> WORK_DIR/grid*.npz
  shift0-3  the pause above LIMIT moved around the circle 100 times -> WORK_DIR/shift*.npz
  free0-3   information, added after the judged run: every shift may choose its best limit too, as the real pause did -> WORK_DIR/free*.npz
  real      added after the judged run: a year from every real start day in the real order of the days, because blocks of 20 sessions never contain a wild stretch as long as the real ones -> WORK_DIR/real.txt
  long0-3   the same question with histories made of blocks of 20, 60, 120 and 250 sessions -> WORK_DIR/long*.txt
  judge     needs the grids; with the shifts it also says whether the pause passes -> WORK_DIR/judge.txt"""
import os
import sys

import numpy as np
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r68_simple as R  # noqa: E402
import r69_closer as C  # noqa: E402
import r71_free as F  # noqa: E402
import r72_wild as W  # noqa: E402

LIMITS = (22.0, 24.0, 26.0, 28.0, 30.0, 32.0, 35.0, 40.0)
PARTS = {**F.OLD, **F.HALVES}
IDLE, TINY = 20, 3.0


@njit(cache=True)
def business(X, rec, V, P, cost, gap, most, slip, skip, where):
    """one year: evaluations as in round 71, funded accounts that rest on the sessions marked in skip (where[r]: the session's place in skip)"""
    st, state, got, idle, path = np.zeros((5, 5)), np.zeros(5, np.int64), np.zeros(5), np.zeros(5, np.int64), np.zeros(1500)
    out, due = np.zeros(8), 0.0                        # money, evaluations bought, passed, lost, payouts, accounts paid, funded days traded, funded days rested
    for k in range(len(rec)):
        r = rec[k]
        if k >= due and out[1] < most:
            for i in range(5):
                if state[i] == 0:
                    state[i], st[i, :], got[i], idle[i] = 1, 0.0, 0.0, 0
                    out[0] -= F.PRICE
                    out[1] += 1
                    due += gap
                    break
        for i in range(5):
            if state[i] == 1:
                x = F.evaluation(X, st[i], r, V, cost[r], slip)
                if x == -1:
                    state[i] = 0
                    out[3] += 1
                elif x == 1:
                    state[i], st[i, :], idle[i] = 2, 0.0, 0
                    out[2] += 1
            elif state[i] == 2:
                if skip[where[r]]:
                    out[7] += 1
                    idle[i] += 1
                    if idle[i] == IDLE:
                        idle[i] = 0
                        st[i, 0] -= TINY
                        if st[i, 0] <= (100.0 if st[i, 2] > 0 or st[i, 1] >= 1100.0 else st[i, 1] - 1000.0):
                            state[i] = 0
                    continue
                idle[i] = 0
                out[6] += 1
                x, amt = F.fund(X, st[i], r, P, cost[r], path, slip)
                if amt > 0:
                    out[4] += 1
                    out[0] += 0.9 * amt
                    out[5] += got[i] == 0
                    got[i] = 1
                if x != 0:
                    state[i] = 0
    return out


def world(gd, vd, q):
    D, X, _ = F.load(gd)
    vxn = W.before(D.day, W.closes(os.path.join(vd, "VXN_History.csv")))
    ix = C.halves(D, PARTS)[list(PARTS)[q]]
    where = np.zeros(D.K, np.int64)
    where[ix] = np.arange(len(ix))
    return D, X, vxn[ix], ix, where


def runs(X, H, cost, way, skip, where):
    V, k, _ = way
    return np.array([business(X, rec, V, F.plan(**k), cost, 7.0, 19, F.SLIP, skip, where) for rec in H])


def grid(gd, vd, work, q, B=2000):
    D, X, v, ix, where = world(gd, vd, q)
    H, res = R.blocks(ix, B, R.DAYS, 69), {}
    for cut in (0.0, 0.25) if q > 1 else (0.0,):
        cost = C.cost_of(D, cut)
        for w, way in W.WAYS.items():
            z = runs(X, H, cost, way, np.zeros(len(ix), bool), where)
            old = F.run(X, H[:200], cost, way)
            assert abs(z[:200, 0] - old[:, 2]).max() < 1e-6 and (z[:200, 4] == old[:, 5]).all()      # without a pause: round 71's engine
            res[f"{w}|{cut}|0"] = z
            for lim in LIMITS:
                res[f"{w}|{cut}|{lim:.0f}"] = runs(X, H, cost, way, v > lim, where)
    np.savez_compressed(os.path.join(work, f"grid{q}.npz"), share=np.array([(v > lim).mean() for lim in LIMITS]), **res)


def shift(gd, vd, work, q, lim, B=500, N=100):
    D, X, v, ix, where = world(gd, vd, q)
    H, cost, n = R.blocks(ix, B, R.DAYS, 69), C.cost_of(D, 0.0), len(ix)
    by = np.random.default_rng(730 + q).integers(60, n - 60, N)
    out = {}
    for w, way in W.WAYS.items():
        z0 = runs(X, H, cost, way, np.zeros(n, bool), where)[:, 0].mean()
        out[w] = np.array([100 * (runs(X, H, cost, way, np.roll(v > lim, s), where)[:, 0].mean() / z0 - 1) for s in np.concatenate(([0], by))])
    np.savez(os.path.join(work, f"shift{q}.npz"), **out)


def free(gd, vd, work, q, B=250, N=100):
    D, X, v, ix, where = world(gd, vd, q)
    H, cost, n = R.blocks(ix, B, R.DAYS, 69), C.cost_of(D, 0.0), len(ix)
    by, out = np.random.default_rng(1730 + q).integers(60, n - 60, N), {}
    for w, way in W.WAYS.items():
        z0 = runs(X, H, cost, way, np.zeros(n, bool), where)[:, 0].mean()
        out[w] = np.array([[100 * (runs(X, H, cost, way, np.roll(v > lim, s), where)[:, 0].mean() / z0 - 1) for lim in LIMITS] for s in np.concatenate(([0], by))])
    np.savez(os.path.join(work, f"free{q}.npz"), **out)


def real(gd, vd, work):
    D, X, _ = F.load(gd)
    vxn, cost = W.before(D.day, W.closes(os.path.join(vd, "VXN_History.csv"))), C.cost_of(D, 0.0)
    ok = np.flatnonzero(~np.isnan(D.adr) & (D.day >= R.G.dn("2011-03-01")))
    v, where = vxn[ok], np.zeros(D.K, np.int64)
    where[ok] = np.arange(len(ok))
    H = np.array([ok[i:i + R.DAYS] for i in range(0, len(ok) - R.DAYS + 1)])
    yr = np.array([int(str(np.datetime64(int(D.day[h[0]]), "D"))[:4]) for h in H])
    w = v > 26.0
    n, runs_ = 0, []
    for x in w:
        n = n + 1 if x else 0
        if n:
            runs_ = runs_[:-1] + [n] if n > 1 else runs_ + [n]
    L = [f"a year (252 sessions, one evaluation every 7, at most 19) from each of {len(H)} real start days in the real order of the days; longest stretches with every VXN close above 26: {sorted(runs_)[-6:][::-1]} sessions"]
    for nm, way in W.WAYS.items():
        z = {lim: runs(X, H, cost, way, v > lim if lim else np.zeros(len(ok), bool), where)[:, 0] for lim in (0,) + LIMITS}
        L.append(f"  {nm}: average of all starts, trades always ${z[0].mean():,.0f} ({100 * (z[0] < 0).mean():.1f}% below zero); " + "; ".join(f"rests above {lim:.0f} ${z[lim].mean():,.0f} ({100 * (z[lim] < 0).mean():.1f}%)" for lim in LIMITS))
        L.append(f"    {'start year':12s}{'trades always':>15s}{'rests above 26':>16s}{'above 30':>12s}{'above 35':>12s}{'sessions above 26':>19s}")
        for y in sorted(set(yr)):
            q = yr == y
            share = np.mean([(v[i:i + R.DAYS] > 26).mean() for i in np.flatnonzero(q)])
            L.append(f"    {y:<12d}" + "".join(f"{z[lim][q].mean():{k},.0f}" for lim, k in ((0, 15), (26.0, 16), (30.0, 12), (35.0, 12))) + f"{100 * share:18.0f}%")
    with open(os.path.join(work, "real.txt"), "w") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))


def longer(gd, vd, work, q, B=2000):
    """the whole time since 2011 as one period, histories from blocks of another length"""
    block = (20, 60, 120, 250)[q]
    D, X, _ = F.load(gd)
    vxn, cost = W.before(D.day, W.closes(os.path.join(vd, "VXN_History.csv"))), C.cost_of(D, 0.0)
    L = []
    for h, (a, b) in {"Mar 2011 - Nov 2026": ("2011-03-01", "2026-11-20"), "Dec 2019 - Nov 2026": ("2019-12-02", "2026-11-20")}.items():
        ok = np.flatnonzero(~np.isnan(D.adr) & (D.day >= R.G.dn(a)) & (D.day <= R.G.dn(b)))
        v, where, H = vxn[ok], np.zeros(D.K, np.int64), R.blocks(ok, B, R.DAYS, 73, block)
        where[ok] = np.arange(len(ok))
        for nm, way in W.WAYS.items():
            z = {lim: runs(X, H, cost, way, v > lim if lim else np.zeros(len(ok), bool), where)[:, 0] for lim in (0,) + LIMITS}
            L.append(f"  blocks of {block:3d} sessions, {h}, {nm:12s} trades always ${z[0].mean():,.0f} ({100 * (z[0] < 0).mean():.1f}% below zero); " + "; ".join(f"rests above {lim:.0f} {100 * (z[lim].mean() / z[0].mean() - 1):+.1f}% ({100 * (z[lim] < 0).mean():.1f}%)" for lim in LIMITS))
    with open(os.path.join(work, f"long{q}.txt"), "w") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))


def judge(work):
    z = [np.load(os.path.join(work, f"grid{q}.npz")) for q in range(4)]
    gain = lambda q, w, cut, lim: 100 * (z[q][f"{w}|{cut}|{lim:.0f}"][:, 0].mean() / z[q][f"{w}|{cut}|0"][:, 0].mean() - 1)          # noqa: E731
    low = lambda q, w, cut, lim: 100 * (z[q][f"{w}|{cut}|{lim:.0f}"][:, 0] < 0).mean()                                                 # noqa: E731
    L = ["average money a year and histories below zero, by limit (the share of sessions with a rest in brackets)"]
    for w in W.WAYS:
        for cut in (0.0, 0.25):
            for q, h in enumerate(PARTS):
                if cut and q < 2:
                    continue
                L.append(f"  {w:12s}{'full edge' if not cut else 'a quarter gone':15s}{h:20s} trades always ${z[q][f'{w}|{cut}|0'][:, 0].mean():,.0f} / {low(q, w, cut, 0):.1f}%; " + "; ".join(
                    f"above {lim:.0f} ({100 * z[q]['share'][i]:.0f}%) ${z[q][f'{w}|{cut}|{lim:.0f}'][:, 0].mean():,.0f} / {low(q, w, cut, lim):.1f}%" for i, lim in enumerate(LIMITS)))
    pick = lambda qs: max(LIMITS, key=lambda lim: np.mean([gain(q, w, 0.0, lim) for q in qs for w in W.WAYS]))                         # noqa: E731
    chosen = [pick([p for p in range(4) if p != q]) for q in range(4)]
    L.append("1. one period left out: limits chosen on the other three " + ", ".join(f"{h} {c:.0f}" for h, c in zip(PARTS, chosen)))
    ok1, ok2 = True, True
    for w in W.WAYS:
        g = [gain(q, w, 0.0, chosen[q]) for q in range(4)]
        d = [low(q, w, 0.0, chosen[q]) - low(q, w, 0.0, 0) for q in range(4)]
        a = sum(x > 0 for x in g) >= 3 and np.mean(g) > 0 and np.mean(d) <= 1.0
        ok1 &= a
        L.append(f"   {w}: " + ", ".join(f"{h} {x:+.1f}% ({y:+.1f} points below zero)" for h, x, y in zip(PARTS, g, d)) + f"; average {np.mean(g):+.1f}%, {np.mean(d):+.1f} points -> {'holds' if a else 'FAILS'}")
    for w in W.WAYS:
        g = [gain(q, w, 0.25, chosen[q]) for q in (2, 3)]
        ok2 &= np.mean(g) >= 0
        L.append(f"2. a quarter of the edge gone, {w}: {g[0]:+.1f}%, {g[1]:+.1f}%, average {np.mean(g):+.1f}% -> {'holds' if np.mean(g) >= 0 else 'FAILS'}")
    best = pick(range(4))
    L.append(f"3. the limit chosen on all four periods: {best:.0f}")
    if all(os.path.exists(os.path.join(work, f"shift{q}.npz")) for q in range(4)):
        s = [np.load(os.path.join(work, f"shift{q}.npz")) for q in range(4)]
        x = np.mean([s[q][w] for q in range(4) for w in W.WAYS], axis=0)
        k = int((x[1:] < x[0]).sum())
        L.append(f"   the real pause {x[0]:+.1f}% on average (500 histories a period), the same pause at the wrong times {x[1:].mean():+.1f}% (from {x[1:].min():+.1f}% to {x[1:].max():+.1f}%); better than {k} of {len(x) - 1} -> {'holds' if k >= 95 else 'FAILS'}")
        for w in W.WAYS:
            y = np.mean([s[q][w] for q in range(4)], axis=0)
            L.append(f"   {w} alone: {y[0]:+.1f}%, better than {int((y[1:] < y[0]).sum())} of {len(y) - 1}")
        L.append("PASSES: all three hold" if ok1 and ok2 and k >= 95 else "DOES NOT PASS")
    if all(os.path.exists(os.path.join(work, f"free{q}.npz")) for q in range(4)):
        s = [np.load(os.path.join(work, f"free{q}.npz")) for q in range(4)]
        x = np.mean([s[q][w] for q in range(4) for w in W.WAYS], axis=0)                                                                 # shifts by limits
        k = int((x[1:].max(1) < x[0].max()).sum())
        L.append(f"information: with the same freedom for every shift (the best of the eight limits, 250 histories a period) the real pause makes {x[0].max():+.1f}% (above {LIMITS[int(x[0].argmax())]:.0f}), the shifts {x[1:].max(1).mean():+.1f}% on average, {x[1:].max():+.1f}% at most; better than {k} of {len(x) - 1}")
        L.append("   every limit: " + ", ".join(f"above {lim:.0f} {x[0][i]:+.1f}% (better than {int((x[1:, i] < x[0][i]).sum())} of its {len(x) - 1} shifts)" for i, lim in enumerate(LIMITS)))
    with open(os.path.join(work, "judge.txt"), "w") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    gd_, vd_, work_, part_ = sys.argv[1:5]
    if part_ == "judge":
        judge(work_)
    elif part_[:-1] == "grid":
        grid(gd_, vd_, work_, int(part_[-1]))
    elif part_ == "real":
        real(gd_, vd_, work_)
    elif part_[:-1] == "long":
        longer(gd_, vd_, work_, int(part_[-1]))
    elif part_[:-1] == "free":
        free(gd_, vd_, work_, int(part_[-1]))
    else:
        shift(gd_, vd_, work_, int(part_[-1]), float(sys.argv[5]))
