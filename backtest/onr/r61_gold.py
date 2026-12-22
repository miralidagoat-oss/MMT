#!/usr/bin/env python3
"""Round 61 (PREREG_R61.md): gold's night range breakout in the user's accounts.

usage: ONR_OD_K=0.05 python3 -I r61_gold.py slots|plan|shuffle DATA_DIR R59_DATA_DIR OUT_DIR
DATA_DIR: NQFUT.npz and SPXUSD.npz (sessions to Nov 20 2026); R59_DATA_DIR: GC.npz (1-minute gold sessions)."""
import os
import sys

import numpy as np
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r42_funded as R42  # noqa: E402
import r60_sim as M  # noqa: E402

NQ_NOW, GC_NOW = 28200.0, 3612.0
SLIP = R42.SLIP


def dn(s):
    return int(np.datetime64(s, "D").astype(np.int64))


def level(S):
    """the Nasdaq future's price at every session"""
    P = np.array([next((S.S[d][k]["E"] for k in ("od", "on") if k in S.S[d]), np.nan) for d in S.days])
    for i in range(1, len(P)):
        if np.isnan(P[i]):
            P[i] = P[i - 1]
    P[np.isnan(P)] = P[~np.isnan(P)][0]
    return P


def load(dd, gd, now=True, ticks=2.0, gcut=0.0, cut=0.0, per=0.0):
    S = E.Sessions(E.load_npz(os.path.join(dd, "NQFUT.npz")), E.load_npz(os.path.join(dd, "SPXUSD.npz")), tf=5)
    D = M.Data(None, SLIP, S=S, scale=NQ_NOW / level(S) if now else None, cut=cut, per=per)
    D.gold = M.gold_data(os.path.join(gd, "GC.npz"), D.day, GC_NOW if now else None, ticks=ticks, cut=gcut)
    return D


class GoldOnly:
    """gold's own sessions from 2011, no Nasdaq signals"""

    def __init__(self, gd, ticks=2.0, cut=0.0):
        z = np.load(os.path.join(gd, "GC.npz"))
        q = z["days"] >= dn("2011-01-01")
        self.day = z["days"][q].astype(np.int64)
        self.K = K = len(self.day)
        self.gold = M.gold_data(os.path.join(gd, "GC.npz"), self.day, GC_NOW, ticks=ticks, cut=cut)
        self.slip, self.comm = SLIP, 1.0
        z = np.zeros(K)
        self.t = (np.full(K, np.nan), np.zeros(K, bool), np.zeros(K, bool), np.zeros(K, np.int64), np.zeros(K, np.int64),
                  np.zeros((K, 6), np.int64), np.zeros((K, 2)), np.zeros((K, 4)), np.zeros((K, 4), bool),
                  np.zeros(1), np.zeros(1), np.zeros(1), np.zeros(1), z + 1.0, self.gold, np.zeros((K, 6, 4)))

    def tup(self):
        return self.t


@njit(cache=True)
def evals(D, T, day, ks, slip, comm, out):
    """one evaluation from every start: passed, sessions used (-1 when the data ends first)"""
    st = np.zeros(6)
    for i in range(len(ks)):
        st[:] = 0
        out[i, 0], out[i, 1] = np.nan, np.nan
        for k in range(ks[i], len(day)):
            s, _ = M.eval_step(D, T, st, k, day[k] - day[ks[i]], slip, comm)
            if s != 0:
                out[i, 0], out[i, 1] = 1.0 if s == 1 else 0.0, k - ks[i] + 1
                break


@njit(cache=True)
def funded(D, T, day, ks, orb, out):
    """one funded account from every start: gross paid, payouts, sessions lived"""
    st = np.zeros(6)
    for i in range(len(ks)):
        st[:] = 0
        out[i, :] = np.nan
        tot, n = 0.0, 0
        for k in range(ks[i], len(day)):
            s, a, _ = M.fund_step(D, T, st, k, orb)
            if a > 0:
                tot += a
                n += 1
            if s != 0:
                out[i, 0], out[i, 1], out[i, 2] = tot, n, k - ks[i] + 1
                break


def slot(D, Te, Tf, ks, orb=0):
    """one always-filled slot: (pass rate, sessions an evaluation, passes per 100 evaluation sessions, payouts a funded account,
    gross a funded account, sessions a funded account, share never paid, net $ a session)"""
    a, b = np.empty((len(ks), 2)), np.empty((len(ks), 3))
    evals(D.tup(), Te, D.day, ks, D.slip, D.comm, a)
    funded(D.tup(), Tf, D.day, ks, orb, b)
    a, b = a[~np.isnan(a[:, 0])], b[~np.isnan(b[:, 0])]
    p, le = a[:, 0].mean(), a[:, 1].mean()
    v, lf = b[:, 0].mean(), b[:, 2].mean()
    fee = Te[M.FLAT] + Te[M.MONTHLY] * np.ceil(a[:, 1] * 1.4483 / 30.0).mean()
    return p, le, 100 * p / le, b[:, 1].mean(), v, lf, (b[:, 1] == 0).mean(), (p * Tf[M.F_SPLIT] * v - fee) / (le + p * lf), np.median(b[:, 2])


def sel(D, a, b):
    return np.flatnonzero((D.day >= dn(a)) & (D.day <= dn(b))).astype(np.int64)


def slots(dd, gd, out):
    os.makedirs(out, exist_ok=True)
    D, G = load(dd, gd), GoldOnly(gd)
    L = []

    def say(s=""):
        print(s, flush=True)
        L.append(s)
    say("Round 61: one slot, always filled (today's contract sizes: Nasdaq 28,200, gold 3,612)")
    say("columns: pass rate | sessions an evaluation | passes per 100 evaluation sessions || payouts | $ gross a funded account | sessions lived | never paid || net $ a session of the slot")
    PER = {"2011-19": (G, "2011-01-01", "2019-11-30"), "2019-22": (D, "2019-12-02", "2022-08-31"), "2022-26": (D, "2022-12-01", "2026-05-29")}
    base = {n: M.ALL[n] for n in ("L25f", "L50f", "L150f", "T25", "T50n", "T150n")}

    def mk(r, **k):
        q = r.copy()
        for a, v in k.items():
            q[getattr(M, a)] = v
        return q
    res = {}
    for n, r in base.items():
        say(f"\n{n}")
        sty = [("E0 / F0 the book", dict(), None)]
        sty += [(f"E1 / F1 gold alone, {x:g} / {g:g} micros per $1,000", dict(E_GOLD=1, E_GN=x, F_GOLD=1, F_GN=g), "g") for x in (1, 2, 3) for g in (1, 1.5)]
        sty += [(f"E2 / F2 mixed, {x:g} / {g:g}", dict(E_GOLD=2, E_GN=x, F_GOLD=2, F_GN=g), None) for x in (1, 2, 3) for g in (1, 1.5)]
        for nm, kw, only in sty:
            q = mk(r, **kw)
            for per, (X, a, b) in PER.items():
                if X is G and only is None:
                    continue
                z = slot(X, q, q, sel(X, a, b), orb=1 if (n in ("T50n", "T150n") and only is None) else 0)
                res[(n, nm, per)] = z
                say(f"  {nm:48s} {per}: {100 * z[0]:5.1f}% | {z[1]:5.1f} | {z[2]:5.2f} || {z[3]:5.2f} | {z[4]:7,.0f} | {z[5]:5.1f} | {100 * z[6]:4.0f}% || {z[7]:+7.2f}")
    open(os.path.join(out, "slots.txt"), "w").write("\n".join(L) + "\n")
    return res


PAIRS_E = [("E0", 0, 0)] + [(f"E1x{x}", 1, x) for x in (1, 2, 3)] + [(f"E2x{x}", 2, x) for x in (1, 2, 3)]
PAIRS_F = [("F0", 0, 0)] + [(f"F1x{g:g}", 1, g) for g in (1, 1.5)] + [(f"F2x{g:g}", 2, g) for g in (1, 1.5)]
PLAN_TYPES = ("L25f", "L50f", "L150f", "T25", "T50n", "T150n")


def row(r, e, f):
    q = r.copy()
    q[[M.E_GOLD, M.E_GN]] = e[1:]
    q[[M.F_GOLD, M.F_GN]] = f[1:]
    return q


def choose(D, a="2019-12-02", b="2022-08-31"):
    """S4: for every account type the pair of styles whose slot makes most in the design part"""
    ks, out, tab = sel(D, a, b), {}, []
    for n in PLAN_TYPES:
        best = None
        for e in PAIRS_E:
            for f in PAIRS_F:
                q = row(M.ALL[n], e, f)
                z = slot(D, q, q, ks, orb=1 if n in ("T50n", "T150n") else 0)
                tab.append((n, e[0], f[0], z[7]))
                if best is None or z[7] > best[0]:
                    best = (z[7], e, f)
        out[n] = best
    return out, tab


NEWLIM = {"T50n": 5, "T150n": 5}                            # Topstep, since Dec 16 2026: Combines without a daily limit a month


def starts(D):
    """the 205 starts of the published plan: every fifth session, Dec 2019 - Nov 2023"""
    import startbig as SB
    return SB.F8.PS.starts(D.S, SB.F8.PS.FUT_FIRST, "2023-11", every=5)


def types_for(style, lim=True):
    """(types, LV) of a way of trading: style = {type: (E pair, F pair)} for the main style, and the same for a second one"""
    main, alt = style
    T = {}
    for n in M.ALL:
        r = M.ALL[n].copy()
        if lim and n in NEWLIM:
            r[M.PERMONTH] = NEWLIM[n]
        T[n] = r
    for n in PLAN_TYPES:
        if main:
            T[f"{n}/a"] = row(T[n], *main[n])
        if alt:
            T[f"{n}/b"] = row(T[n], *alt[n])
    X, ix = M.table(T)
    LV, ST, FP = M.base_plan(ix)
    for f, names in ((0, ("L25f", "L50f", "L150f")), (1, ("T25", "T50n", "T150n"))):
        for l, n in enumerate(names):
            if main:
                LV[f, l, 0] = ix[f"{n}/a"]
            if alt:
                LV[f, l, 1] = ix[f"{n}/b"]
    return X, ix, LV, ST, FP


def run(D, way, ks, months=36, prm=None, edit=None):
    X, ix, LV, ST, FP = way
    if edit:
        edit(X, ix, LV, ST, FP)
    out = []
    for k in ks:
        p = M.base_prm()
        for a, v in (prm or {}).items():
            p[a] = v
        k1 = min(D.K, int(np.searchsorted(D.day, D.day[k] + months * 30.44)))
        sp, when = np.zeros(k1 - k), np.full(16, -1.0)
        r, tab, cnt = M.run_plan(D.tup(), X, np.arange(D.K), D.day, D.mon, k, k1, LV, ST, FP, p, D.slip, D.comm, M.MONTH_DAYS, sp, when)
        out.append((tab[11, 0] - tab[11, 1], tab[23, 0] - tab[23, 1], tab[35, 0] - tab[35, 1], r[6] > 0, r[8] / 30.44 if r[8] >= 0 else np.nan,
                    when[4] / 30.44 if when[4] >= 0 else np.nan, when[6] / 30.44 if when[6] >= 0 else np.nan, r[1], r[5], r[7], tab[35, 2], tab[35, 3]))
    return np.array(out, float)


N36 = 777   # sessions in 36 months of the calendar from Dec 2 2019 on (until the last check 770 were drawn, 7 too few)


def histories(D, B, n, block, seed, lo=0, hi=None):
    """B histories of n sessions: random blocks of real sessions in a row (the Nasdaq and gold of a session stay together)"""
    rng = np.random.default_rng(seed)
    hi = D.K if hi is None else hi
    m = int(np.ceil(n / block))
    s = rng.integers(lo, hi, (B, m))
    r = (s[:, :, None] + np.arange(block)[None, None, :]).reshape(B, -1)[:, :n]
    return (lo + (r - lo) % (hi - lo)).astype(np.int64)


def boot(D, way, H, months=36, prm=None, edit=None):
    """the plan on resampled histories (rows of H: which real session each day is), on the calendar from the first session on"""
    X, ix, LV, ST, FP = way
    if edit:
        edit(X, ix, LV, ST, FP)
    out = []
    n = H.shape[1]
    for rec in H:
        p = M.base_prm()
        for a, v in (prm or {}).items():
            p[a] = v
        k1 = int(np.searchsorted(D.day, D.day[0] + months * 30.44))
        assert k1 <= n, "the histories end before the months do"
        sp, when = np.zeros(k1), np.full(16, -1.0)
        r, tab, cnt = M.run_plan(D.tup(), X, rec, D.day, D.mon, 0, k1, LV, ST, FP, p, D.slip, D.comm, M.MONTH_DAYS, sp, when)
        out.append((tab[11, 0] - tab[11, 1], tab[23, 0] - tab[23, 1], tab[35, 0] - tab[35, 1], r[6] > 0, r[8] / 30.44 if r[8] >= 0 else np.nan,
                    when[4] / 30.44 if when[4] >= 0 else np.nan, when[6] / 30.44 if when[6] >= 0 else np.nan, r[1], r[5], r[7], tab[35, 2], tab[35, 3]))
    return np.array(out, float)


COLS = "year1 year2 made36 broke first_pay lucid50 lucid150 own restarts low_cash gross evals".split()


def line(nm, R, B=None):
    m = np.nanmedian
    s = (f"{nm:46s} {m(R[:, 0]):9,.0f} {m(R[:, 1]):9,.0f} {m(R[:, 2]):9,.0f} {np.percentile(R[:, 2], 10):9,.0f} {np.percentile(R[:, 2], 90):9,.0f} "
         f"{100 * R[:, 3].mean():6.1f}% {m(R[:, 4]):5.1f} {m(R[:, 6]):5.1f}")
    if B is not None:
        d, h = R[:, 2] - B[:, 2], len(R) // 2
        ok = (d > 0).mean() >= 0.5 and m(d[:h]) > 0 and m(d[h:]) > 0 and R[:, 3].mean() <= B[:, 3].mean() + 0.005 + 1e-9
        s += f" | {int((d > 0).sum()):3d} of {len(d)}, median {m(d):+9,.0f} ({m(d[:h]):+,.0f} / {m(d[h:]):+,.0f}) {'PASS' if ok else 'fail'}"
    return s


HEAD = f"{'':46s} {'year 1':>9s} {'2 years':>9s} {'3 years':>9s} {'bad 10%':>9s} {'good 10%':>9s} {'broke':>7s} {'pay':>5s} {'150K':>5s} | more money in, median difference a start (halves)"


def styles(ch):
    A = lambda e, f: {n: (e, f) for n in PLAN_TYPES}  # noqa: E731
    e0, f0 = PAIRS_E[0], PAIRS_F[0]
    g = A(PAIRS_E[3], PAIRS_F[2])                          # E1 x3, F1 x1.5: the design choice
    mix = A(PAIRS_E[6], PAIRS_F[3])                        # E2 x3, F2 x1
    best = {n: (ch[n][1], ch[n][2]) for n in PLAN_TYPES}
    return [("S0 the plan as now", (None, None)), ("S1 gold alone everywhere", (g, None)), ("S2 book and gold accounts in turn", (A(e0, f0), g)),
            ("S3 gold inside every account", (mix, None)), ("S4 best styles of the design part", (best, None))]


def plan(dd, gd, out):
    L = []

    def say(s=""):
        print(s, flush=True)
        L.append(s)
    D = load(dd, gd)
    ch, tab = choose(D)
    say("Round 61, the plan (205 starts, 36 months, today's contract sizes, Topstep's purchase limits of Dec 16 2026)")
    say("S4's styles, chosen on slots started Dec 2019 - Aug 2022: " + ", ".join(f"{n} {ch[n][1][0]}+{ch[n][2][0]}" for n in PLAN_TYPES))
    ks = starts(D)
    ST_ = styles(ch)
    P0 = run(D, types_for((None, None), lim=False), ks)
    say()
    say(HEAD)
    say(line("the published plan without the new limits", P0))
    B, keep = None, {}
    for nm, st in ST_:
        R = run(D, types_for(st), ks)
        say(line(nm, R, B))
        keep[nm] = R
        B = R if B is None else B
    say()
    say("For information")
    for lab, kw in (("half of gold's edge", dict(gcut=0.5)), ("none of gold's edge", dict(gcut=1.0)), ("4 ticks a side in gold", dict(ticks=4.0)),
                    ("history as it was", dict(now=False))):
        X = load(dd, gd, **kw)
        b = run(X, types_for((None, None)), ks)
        say(f"- {lab}")
        say(line("  S0", b))
        for nm, st in ST_[1:]:
            say(line("  " + nm, run(X, types_for(st), ks), b))
    say()
    say("Why: money made by one Lucid 25K evaluation (pass rate x 90% of the funded account's payouts - $50.30), started on every session")
    e, f = {k: (k, m, x) for k, m, x in PAIRS_E}, {k: (k, m, x) for k, m, x in PAIRS_F}
    for a in ("E0", "E1x1", "E1x2", "E1x3"):
        for b in ("F0", "F1x1"):
            q = row(M.ALL["L25f"], e[a], f[b])
            z = [slot(D, q, q, sel(D, *p)) for p in (("2019-12-02", "2022-08-31"), ("2022-12-01", "2026-05-29"))]
            v = [x[0] * 0.9 * x[4] - 50.30 for x in z]
            say(f"  {a + ' + ' + b:12s} 2019-22 {v[0]:+7,.0f}, 2022-26 {v[1]:+7,.0f}; an evaluation takes {z[0][1]:.0f} / {z[1][1]:.0f} sessions, a funded account lives {z[0][5]:.0f} / {z[1][5]:.0f}")
    say()
    say("The top alone: $20,000 started at 150K (no climb); the figures include the $20,000")
    say(HEAD)
    top = {3: 20000.0, 4: 2.0}
    for lab, lim in (("with the new limits", True), ("without them", False)):
        B2 = None
        for nm, st in ST_[:3]:
            R = run(D, types_for(st, lim), ks, prm=top)
            say(line(f"{nm}, {lab}"[:46], R, B2))
            B2 = R if B2 is None else B2
    open(os.path.join(out, "plan.txt"), "w").write("\n".join(L) + "\n")
    np.savez(os.path.join(out, "plan.npz"), **{k.split()[0]: v for k, v in keep.items()})
    with open(os.path.join(out, "pairs.csv"), "w") as f:
        f.write("type,evaluation,funded,net_per_session_2019_22\n" + "".join(f"{a},{b},{c},{d:.2f}\n" for a, b, c, d in tab))


def shuffle(dd, gd, out, B=2000):
    """the same plans on resampled histories: random blocks of 20 sessions in a row, 36 months each"""
    L = []

    def say(s=""):
        print(s, flush=True)
        L.append(s)
    D = load(dd, gd)
    ST_ = styles(choose(D)[0])
    say(f"Round 61 on {B:,} resampled histories (blocks of 20 real sessions; the halves are two sets of {B // 2:,})")
    H = histories(D, B, N36, 20, 61, lo=int(np.flatnonzero(~np.isnan(D.adr))[0]))
    for lab, prm in (("the ladder", None), ("from $20,000 at 150K (the figures include the $20,000)", {3: 20000.0, 4: 2.0})):
        for gl, kw in (("", {}), (", half of gold's edge", dict(gcut=0.5)), (", none of gold's edge", dict(gcut=1.0))):
            X = load(dd, gd, **kw) if kw else D
            say()
            say(f"{lab}{gl}")
            say(HEAD)
            K0 = None
            for nm, st in (ST_ if not (kw or prm) else ST_[:3]):
                R = boot(X, types_for(st), H, prm=prm)
                say(line(nm, R, K0))
                K0 = R if K0 is None else K0
    open(os.path.join(out, "shuffled.txt"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    assert E.OD_K == 0.05
    if sys.argv[1] == "slots":
        slots(*sys.argv[2:5])
    elif sys.argv[1] == "plan":
        plan(*sys.argv[2:5])
    elif sys.argv[1] == "shuffle":
        shuffle(*sys.argv[2:5])
