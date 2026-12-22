#!/usr/bin/env python3
"""Round 60 (PREREG_R60.md): the best way to scale the money, simulated.

usage: ONR_OD_K=0.05 python3 -I r60_scale.py value|plans|risk|ten|info|road DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES]"""
import json
import os
import sys
from multiprocessing import get_context

import numpy as np
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_sim as M  # noqa: E402
import r61_gold as G  # noqa: E402

PARTS = {"design": ("2019-12-02", "2022-11-30"), "confirmation": ("2022-12-01", "2026-11-20")}
BLOCK = 20
N36 = G.N36                                                 # 777 sessions: 36 months of the calendar from Dec 2 2019 on
CALL = 40000.0                                              # Topstep: "over $40K in lifetime payouts before being called up"
L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def save(out, name):
    open(os.path.join(out, name), "w").write("\n".join(L) + "\n")
    L.clear()


def part(D, name):
    a, b = PARTS[name]
    q = G.sel(D, a, b)
    return int(q[0]), int(q[-1]) + 1


def hist(D, name, B, n, seed):
    lo, hi = part(D, name) if name in PARTS else (int(G.sel(D, "2019-12-02", "2026-11-20")[0]), D.K)
    return G.histories(D, B, n, BLOCK, seed, lo=lo, hi=hi)


# ------------------------------------------------------------------------------------------------ step 1: one account
@njit(cache=True)
def _ev(D, T, H, cal, slip, comm, out):
    st = np.zeros(6)
    for i in range(H.shape[0]):
        st[:] = 0
        out[i, :] = np.nan
        for k in range(H.shape[1]):
            s, _ = M.eval_step(D, T, st, H[i, k], cal[k] - cal[0], slip, comm)
            if s != 0:
                out[i, 0], out[i, 1], out[i, 2] = 1.0 if s == 1 else 0.0, k + 1, cal[k] - cal[0]
                break


@njit(cache=True)
def _fu(D, T, H, cal, orb, slip, comm, out):
    """gross paid, payouts, sessions lived (what is still alive at the end counts with what it was paid so far)"""
    st = np.zeros(6)
    for i in range(H.shape[0]):
        st[:] = 0
        tot, n, k = 0.0, 0, 0
        for k in range(H.shape[1]):
            if T[M.F_MODE] == 9:
                s, _ = M.eval_step(D, T, st, H[i, k], cal[k] - cal[0], slip, comm)
                a = T[M.F_CAP] if s == 1 else 0.0
            else:
                s, a, _ = M.fund_step(D, T, st, H[i, k], orb)
            if a > 0:
                tot += a
                n += 1
            if s != 0:
                break
        out[i, 0], out[i, 1], out[i, 2] = tot, n, k + 1


def worth(D, T, He, Hf, orb=0):
    a, b = np.empty((len(He), 3)), np.empty((len(Hf), 3))
    _ev(D.tup(), T, He, D.day, D.slip, D.comm, a)
    _fu(D.tup(), T, Hf, D.day, orb, D.slip, D.comm, b)
    a = a[~np.isnan(a[:, 0])]
    p, le, v, lf = a[:, 0].mean(), a[:, 1].mean(), b[:, 0].mean(), b[:, 2].mean()
    fee = T[M.FLAT] + T[M.MONTHLY] * (1 + np.floor(a[:, 2] / 30.0)).mean()
    net = p * T[M.F_SPLIT] * v - fee
    return dict(passed=p, eval_sessions=le, payouts=b[:, 1].mean(), gross=v, never=(b[:, 1] == 0).mean(), lived=lf, median=float(np.median(b[:, 2])),
                fee=fee, net=net, per_dollar=net / fee, per_session=net / (le + p * lf))


def value(D, out, B):
    say(f"One account of every type at today's contract size, {B:,} resampled histories a part (blocks of {BLOCK} sessions)")
    say("net: money made by one evaluation bought (pass rate x your share of the payouts - fees); a slot: always one evaluation or funded account of the type")
    say(f"{'':8s}{'':14s}{'pass':>6s} {'days':>5s} {'fees':>6s} | {'payouts':>7s} {'paid $':>8s} {'never':>6s} {'median life':>11s} | {'net':>7s} {'net per $1':>10s} {'$ a session':>11s}")
    res = {}
    for name in PARTS:
        He, Hf = hist(D, name, B, 260, 601), hist(D, name, B, 1500, 602)
        for n, T in M.ALL.items():
            T = T.copy()
            z = worth(D, T, He, Hf, 1 if T[M.F_ORB] > 0 else 0)
            res[f"{n}|{name}"] = z
    for n in M.ALL:
        for name in PARTS:
            z = res[f"{n}|{name}"]
            say(f"{n if name == 'design' else '':8s}{name:14s}{100 * z['passed']:5.1f}% {z['eval_sessions']:5.1f} {z['fee']:6.0f} | {z['payouts']:7.2f} {z['gross']:8,.0f} {100 * z['never']:5.0f}% {z['median']:11.0f} | "
                f"{z['net']:7,.0f} {z['per_dollar']:10.2f} {z['per_session']:11.1f}")
    save(out, "value.txt")
    json.dump({k: {a: float(b) for a, b in v.items()} for k, v in res.items()}, open(os.path.join(out, "value.json"), "w"), indent=0)
    return res


# ------------------------------------------------------------------------------------------------ step 2: the plans
def plan(opts=(), call=False, lucid_live=None, gone=None, tradeify=None, chal=None, drop_topstep=False):
    """the published plan with the changes in opts; returns (types, LV, STEPS, FP, PRM changes)"""
    T = {n: r.copy() for n, r in M.ALL.items()}
    T["T50n"][M.PERMONTH] = T["T150n"][M.PERMONTH] = 5
    names = [["L25f", "L50f", "L150f"], ["T25", "T50n", "T150n"]]
    alt = [[None] * 3, [None] * 3]
    prm = {5: 1.0}
    if {"V1", "V3", "V14", "V15"} & set(opts):
        names[1][1:] = ["T50d", "T150d"]
    if "V2" in opts:
        names[1][1:] = ["T50s", "T150s"]
    if "V3" in opts or "V15" in opts:
        names[1][2] = "T250f"
    for w, n in (("W1", "T150d"), ("W2", "T150s"), ("W3", "T250f")):  # only the last step changes (information, part B)
        if w in opts:
            names[1][2] = n
    if "V14" in opts or "V15" in opts:                        # smaller payouts than allowed: the account keeps a bigger cushion
        T["T50d"][M.F_CAP], T["T150d"][M.F_CAP], T["T250f"][M.F_CAP] = 2000.0, 5000.0, 10000.0
    for v, pace in (("V4", 5), ("V5", 3), ("V6", 10)):
        if v in opts:
            prm[1] = pace
    if "V7" in opts:
        prm[2] = 1000.0
    for v, f in (("V12", 2.0), ("V13", 0.5)):
        if v in opts:
            for n in [x for z in names for x in z[1:]]:
                T[n][M.KEEP] *= f
    if "V11" in opts:
        for f in range(2):
            for l_ in (1, 2):
                n = names[f][l_]
                T[f"{n}/g"] = G.row(T[n], G.PAIRS_E[3], G.PAIRS_F[2])
                alt[f][l_] = f"{n}/g"
    if "V9" in opts:
        T[chal][M.KEEP] = 3000.0
    X, ix = M.table(T)
    LV, ST, FP = M.base_plan(ix)
    for f in range(2):
        for l_ in range(3):
            LV[f, l_, 0] = ix[names[f][l_]]
            if alt[f][l_]:
                LV[f, l_, 1] = ix[alt[f][l_]]
    if "V8" in opts:
        ST = np.array([(0, 0, 2, 1, 0, 5, 5400.0, 6, 0, -1, 0), (1, 0, 2, 0, 2, 5, 5400.0, 7, 1, -1, 0)], float)
    if "V9" in opts:
        LV[3, :, 0] = ix[chal]
        FP[3, 0], FP[3, 1] = -2, 3000.0
    if "V10" in opts:
        FP[2, 0] = 365.0
    if "V16" in opts:
        FP[1, 0], FP[1, 1] = 0, 575.0
    if call:
        FP[1, 5], FP[1, 6] = CALL, 14
    if lucid_live:
        FP[0, 5], FP[0, 6] = lucid_live, 30
    if gone is not None:
        FP[gone, 5], FP[gone, 6] = 50000.0, 1e9
    return X, LV, ST, FP, prm


def run(D, pl, H, months=36, cal=None, mon=None, spare=None):
    X, LV, ST, FP, prm = pl
    cal, mon = (D.day, D.mon) if cal is None else (cal, mon)
    p = M.base_prm()
    for a, v in prm.items():
        p[a] = v
    out = np.empty((len(H), 14))
    n = int(np.searchsorted(cal, cal[0] + months * 30.44))
    assert n <= H.shape[1], "the histories end before the months do"
    sp = np.zeros(n)
    q = min(months, 36)
    for i, rec in enumerate(H):
        when = np.full(16, -1.0)
        r, tab, cnt = M.run_plan(D.tup(), X, rec, cal, mon, 0, n, LV, ST, FP, p, D.slip, D.comm, M.MONTH_DAYS, sp, when)
        if spare is not None:
            spare[i, :n] = sp - r[1]
        mo = lambda x: x / 30.44 if x >= 0 else np.nan             # noqa: E731
        t = tab[:, 0] - tab[:, 1]
        out[i] = (t[11], t[23], t[q - 1], r[6] > 0, mo(r[8]), mo(when[4]), mo(when[6]), mo(when[7]), r[1], r[9], r[7], r[2], r[3], cnt[:, 0].sum())
    return out


C = {k: i for i, k in enumerate("y1 y2 y3 broke pay l50 l150 t150 own called low gross evals bought".split())}
HEAD = (f"{'':44s}{'year 1':>8s} {'2 years':>8s} {'3 years':>8s} {'worst 10%':>9s} {'best 10%':>9s} {'broke':>6s} {'150K':>5s} {'pocket':>6s} {'calls':>5s} | "
        "better in, median difference")


def line(nm, R, B0=None):
    m = np.nanmedian
    s = (f"{nm:44s}{m(R[:, 0]):8,.0f} {m(R[:, 1]):8,.0f} {m(R[:, 2]):8,.0f} {np.percentile(R[:, 2], 10):9,.0f} {np.percentile(R[:, 2], 90):9,.0f} {100 * R[:, 3].mean():5.1f}% "
         f"{m(R[:, 6]) if (~np.isnan(R[:, 6])).any() else np.nan:5.1f} {m(R[:, 8]):6,.0f} {R[:, 9].mean():5.1f}")
    if B0 is not None:
        d = R[:, 2] - B0[:, 2]
        s += f" | {100 * (d > 0).mean():3.0f}%, {m(d):+9,.0f} {'ok' if good(R, B0) else '-'}"
    return s


def good(R, B0):
    d = R[:, 2] - B0[:, 2]
    return bool((d > 0).mean() >= 0.5 and np.median(d) > 0 and R[:, 3].mean() <= B0[:, 3].mean() + 0.005 + 1e-9)


_J = {}


def _job(a):
    data, H, pl, lo, hi, kw = a
    return run(_J[data], pl, _J[H][lo:hi], **kw)


def many(jobs):
    """[(data key, histories key, plan, keywords)] -> results, on every core"""
    todo = []
    for q, (d, h, pl, kw) in enumerate(jobs):
        n = len(_J[h])
        for a in range(0, n, 250):
            todo.append((q, (d, h, pl, a, min(a + 250, n), kw)))
    with get_context("fork").Pool(4) as p:
        res = p.map(_job, [t[1] for t in todo], chunksize=1)
    out = [[] for _ in jobs]
    for (q, _), r in zip(todo, res):
        out[q].append(r)
    return [np.concatenate(r) for r in out]


CHANGES = (("V1", "Topstep with the daily limit"), ("V2", "Topstep static 50K / 150K"), ("V3", "V1, then the 250K Freedom"), ("V4", "a Lucid 25K every 5 sessions"),
           ("V5", "every 3 sessions"), ("V6", "every 10 sessions"), ("V7", "pocket stops at $1,000"), ("V8", "25K straight to 150K"),
           ("V9", "Topstep Challenges too"), ("V10", "Tradeify from month 12"), ("V11", "gold in every other big account"), ("V12", "twice the cash kept"),
           ("V13", "half the cash kept"), ("V14", "V1 with the old payout sizes"), ("V15", "V14, then the 250K Freedom"),
           ("V16", "Topstep 25K from $575"))
EXCLUDE = (("V1", "V2", "V3", "V14", "V15"), ("V4", "V5", "V6"), ("V12", "V13"))


def real(D, pl, ks, months=36):
    """the 205 real starts"""
    X, LV, ST, FP, prm = pl
    H = np.array([np.r_[np.arange(k, D.K), np.zeros(k, np.int64)] for k in ks])
    p = M.base_prm()
    for a, v in prm.items():
        p[a] = v
    out = np.empty((len(ks), 14))
    for i, k in enumerate(ks):
        k1 = min(D.K, int(np.searchsorted(D.day, D.day[k] + months * 30.44)))
        sp, when = np.zeros(k1 - k), np.full(16, -1.0)
        r, tab, cnt = M.run_plan(D.tup(), X, np.arange(D.K), D.day, D.mon, k, k1, LV, ST, FP, p, D.slip, D.comm, M.MONTH_DAYS, sp, when)
        mo = lambda x: x / 30.44 if x >= 0 else np.nan             # noqa: E731
        t = tab[:, 0] - tab[:, 1]
        out[i] = (t[11], t[23], t[35], r[6] > 0, mo(r[8]), mo(when[4]), mo(when[6]), mo(when[7]), r[1], r[9], r[7], r[2], r[3], cnt[:, 0].sum())
    del H
    return out


def plans(dd, gd, out, B):
    D = _J["full"] = G.load(dd, gd)
    _J["g50"] = G.load(dd, gd, gcut=0.5)
    val = json.load(open(os.path.join(out, "value.json")))
    chal = max(("C15", "C30", "C60", "C90"), key=lambda n: val[f"{n}|design"]["per_dollar"])
    for name in PARTS:
        _J[name] = hist(D, name, B, N36, 603)
    ks = G.starts(D)
    say(f"The plan from today's position (one funded Lucid 25K open), 36 months, {B:,} histories a part; money after tax, after the pocket money, nothing taken out")
    say(f"V9 uses the Challenge {chal}. ok = more money in half of the histories or more, median difference above zero, broke at most 0.5 points more")
    jobs, tag = [], []
    for c in (False, True):
        for name in PARTS:
            for v in ((),) + tuple((k,) for k, _ in CHANGES):
                jobs.append(("full", name, plan(v, call=c, chal=chal), {}))
                tag.append((c, name, v[0] if v else ""))
            jobs.append(("g50", name, plan(("V11",), call=c), {}))
            tag.append((c, name, "V11 half"))
    R = dict(zip(tag, many(jobs)))
    ok = {}
    for c in (False, True):
        for name in PARTS:
            say(f"\n{'With' if c else 'Without'} Topstep's call-up, {name}")
            say(HEAD)
            B0 = R[c, name, ""]
            say(line("today's plan (new limits)", B0))
            for v, txt in CHANGES:
                say(line(f"{v} {txt}", R[c, name, v], B0))
                ok[c, name, v] = good(R[c, name, v], B0)
            say(line("V11 with half of gold's edge", R[c, name, "V11 half"], B0))
            ok[c, name, "V11"] = ok[c, name, "V11"] and good(R[c, name, "V11 half"], B0)
    chosen = [v for v, _ in CHANGES if v != "V10" and ok[False, "design", v] and ok[True, "design", v]]
    conf = [v for v in chosen if ok[False, "confirmation", v] and ok[True, "confirmation", v]]
    say(f"\nchosen on the design histories (both settings): {', '.join(chosen) or 'none'}; confirmed: {', '.join(conf) or 'none'}")
    use = list(conf)
    for grp in EXCLUDE:
        g = [v for v in use if v in grp]
        if len(g) > 1:
            m = {v: np.median(R[True, "design", v][:, 2] - R[True, "design", ""][:, 2]) for v in g}
            best = max(g, key=m.get)
            use = [v for v in use if v not in g or v == best]
    say(f"the combined plan: today's plan with {', '.join(use) or 'nothing'}")
    jobs = [("full", name, plan(tuple(use), call=c, chal=chal), {}) for c in (False, True) for name in PARTS]
    W = many(jobs)
    say("\nThe combined plan against today's plan")
    say(HEAD)
    i, passed = 0, True
    for c in (False, True):
        for name in PARTS:
            say(line(f"today's plan, {'call-ups' if c else 'none'}, {name}"[:44], R[c, name, ""]))
            say(line(f"combined, {'call-ups' if c else 'none'}, {name}"[:44], W[i], R[c, name, ""]))
            if name == "confirmation":
                passed &= good(W[i], R[c, name, ""])
            i += 1
        a, b = real(D, plan((), call=c), ks), real(D, plan(tuple(use), call=c, chal=chal), ks)
        say(line(f"today's plan, {'call-ups' if c else 'none'}, 205 real starts"[:44], a))
        say(line(f"combined, {'call-ups' if c else 'none'}, 205 real starts"[:44], b, a))
        h = len(a) // 2
        d = b[:, 2] - a[:, 2]
        r3 = good(b, a) and np.median(d[:h]) > 0 and np.median(d[h:]) > 0
        say(f"    halves of the starts: {np.median(d[:h]):+,.0f} / {np.median(d[h:]):+,.0f}")
        passed &= r3
    say(f"\nthe combined plan {'PASSES' if passed else 'FAILS'} the test on the confirmation histories and the real starts")
    json.dump(dict(chal=chal, use=use, chosen=chosen, confirmed=conf, passed=bool(passed)), open(os.path.join(out, "chosen.json"), "w"))
    save(out, "plans.txt")


# ------------------------------------------------------------------------------------------------ step 3: what can go wrong
def edge_per(dd):
    """the book's average result a contract entered (overnight, drive with its second contract, first hour), in average ranges"""
    S = E.Sessions(E.load_npz(os.path.join(dd, "NQFUT.npz")), E.load_npz(os.path.join(dd, "SPXUSD.npz")), tf=5)
    z = G.NQ_NOW / G.level(S)
    a, b = (M.Data(None, G.SLIP, comm=c, S=S, scale=z) for c in (1.0, 2.0))
    ok = (a.day >= G.dn("2019-12-02")) & ~np.isnan(a.adr)
    use = np.c_[ok, ok & ~a.half, ok & ~a.half]
    entries = ((a.leg - b.leg)[:, :3] * use).sum()
    unit = (a.leg[:, :3] / (a.adr[:, None] * M.PV))
    return float(np.where(use, unit, 0.0).sum() / entries), float(entries)


def PLANS3(use):
    """today's plan, the combined plan of step 2, and the combined plan with Topstep's daily loss limit at 50K and 150K (V1), which
    step 2 did not choose (it missed the rule by a hair) and part B of the information made worth following: added afterwards"""
    return (("today's plan", ()), ("the combined plan", use), ("the combined plan with Topstep's daily limit from 50K on (added afterwards)", use + ("V1",)))


def risk(dd, gd, out, B):
    ch = json.load(open(os.path.join(out, "chosen.json")))
    per, ent = edge_per(dd)
    for k, c in (("full", 0.0), ("c25", 0.25), ("c50", 0.5), ("c100", 1.0)):
        _J[k] = G.load(dd, gd, cut=c, per=per)
    D = _J["full"]
    _J["all"] = hist(D, "all", B, N36, 604)
    use = tuple(ch["use"])
    say(f"What can go wrong: {B:,} histories of 36 months from all sessions Dec 2019 - Nov 2026, the start as in step 2")
    say(f"the edge: {per:+.4f} average ranges a contract entered ({ent:,.0f} contracts); a cut takes that share of it off every contract")
    bad = (("as tested", "full", {}), ("a quarter of the edge gone", "c25", {}), ("half of the edge gone", "c50", {}), ("no edge at all", "c100", {}),
           ("Lucid closes all funded after each $100,000", "full", dict(lucid_live=100000.0)), ("Lucid gone for good after $50,000 there", "full", dict(gone=0)),
           ("Topstep gone for good after $50,000 there", "full", dict(gone=1)), ("half the edge, Lucid gone at $50,000", "c50", dict(gone=0)),
           ("half the edge, both close / leave", "c50", dict(lucid_live=100000.0, gone=1)))
    jobs, tag = [], []
    for c in (True, False):
        for nm, o in PLANS3(use):
            for t, d, kw in bad:
                jobs.append((d, "all", plan(o, call=c, **kw), {}))
                tag.append((c, nm, t))
    R = dict(zip(tag, many(jobs)))
    for c in (True, False):
        for nm, _ in PLANS3(use):
            say(f"\n{nm}, {'with' if c else 'without'} Topstep's call-up")
            say(HEAD.split("|")[0] + "| loses money")
            for t, _, _ in bad:
                r = R[c, nm, t]
                say(line(t, r) + f" | {100 * (r[:, 2] < 0).mean():4.1f}%")
    save(out, "risk.txt")


# ------------------------------------------------------------------------------------------------ step 4: ten years
GOALS = np.array([1e5, 1e6, 1e7])
KEEP_IN, CAP, TAX, INDEX = 20000.0, 500.0, 0.30, 0.07


@njit(cache=True)
def _outside(sp, own, u, rec, cal, n, how, per, share, out, hit):
    """The money above KEEP_IN leaves the business at every month's end (and comes back when it falls below). how: 0 it lies there,
    1 an index fund (7% a year), 2 the own futures account, one unit of the book per `per` dollars of its `share` of the money (the
    rest in the index fund), at most CAP units. 30% tax on a year's net gain (losses carried forward). own[m] = pocket money spent
    by the end of month m + 1. out[y] = wealth after y + 1 years; hit = the first day of each goal; returns the deepest fall of the
    outside money from a high, flows left out."""
    A, moved, gain, carry, month, year = 0.0, 0.0, 0.0, 0.0, 0, 0
    unit, top, deep = 1.0, 1.0, 0.0
    hit[:] = -1.0
    for k in range(n):
        g = 0.0
        if how >= 1 and k > 0:
            g = A * (1 - share) * ((1 + INDEX) ** ((cal[k] - cal[k - 1]) / 365.25) - 1)
        if how == 2:
            g = max(g + min(CAP, np.floor(A * share / per)) * u[rec[k]], -A)
        if A > 0:
            unit *= 1 + g / A
        A += g
        gain += g
        top = max(top, unit)
        deep = max(deep, 1 - unit / top)
        days = cal[k] - cal[0]
        end = k == n - 1
        mine = own[min(int(days / 30.44), len(own) - 1)]
        if int(days / 30.44) > month or end:
            month = int(days / 30.44)
            f = max(sp[k] - KEEP_IN, 0.0) - moved
            f = max(f, -A)
            A += f
            moved += f
        if (int(days / 365.25) > year or end) and year < len(out):
            gain += carry
            t = TAX * max(gain, 0.0)
            carry, gain = min(gain, 0.0), 0.0
            A -= t
            out[year] = sp[k] - moved + A - mine
            year += 1
        w = sp[k] - moved + A - mine - TAX * max(gain + carry, 0.0)
        for q in range(3):
            if hit[q] < 0 and w >= GOALS[q]:
                hit[q] = days
    return deep


WAYS = (("kept as cash", 0, 0.0, 0.0), ("in an index fund (7% a year)", 1, 0.0, 0.0), ("half index fund, half own account at $20,000", 2, 20000.0, 0.5),
        ("own account, 1 MNQ a leg per $20,000", 2, 20000.0, 1.0), ("own account, 1 MNQ a leg per $10,000", 2, 10000.0, 1.0))
MONTHS10 = np.arange(1, 121) * 30.44


def _ten(a):
    data, pl, lo, hi, cal, mon = a
    D = _J[data]
    X, LV, ST, FP, prm = pl
    p = M.base_prm()
    for q, v in prm.items():
        p[q] = v
    u = D.leg[:, 0] + (D.leg[:, 1] + D.leg[:, 2]) * ~D.half
    n = int(np.searchsorted(cal, cal[0] + 3653))
    assert n <= _J["ten"].shape[1]
    res = np.empty((hi - lo, len(WAYS), 14))
    sp = np.zeros(n)
    for i, rec in enumerate(_J["ten"][lo:hi]):
        when = np.full(16, -1.0)
        _, tab, _ = M.run_plan(D.tup(), X, rec, cal, mon, 0, n, LV, ST, FP, p, D.slip, D.comm, MONTHS10, sp, when)
        for w, (_, how, per, share) in enumerate(WAYS):
            y, h = np.full(10, np.nan), np.zeros(3)
            deep = _outside(sp, tab[:, 1], u, rec, cal, n, how, per, share, y, h)
            res[i, w] = np.r_[y, h, deep]
    return res


def long_calendar(D, a, years):
    """the sessions' calendar from day a on, repeated (a whole number of weeks later) until it covers `years`"""
    d = D.day[D.day >= a]
    step = int(np.ceil((d[-1] - d[0] + 1) / 7) * 7)
    cal = np.concatenate([d + step * q for q in range(int(np.ceil(years * 366 / step)) + 1)])
    mon = np.array([int(str(np.datetime64(int(x), "D"))[:7].replace("-", "")) for x in cal], np.int64)
    return cal, mon


def ten(dd, gd, out, B):
    ch = json.load(open(os.path.join(out, "chosen.json")))
    per, _ = edge_per(dd)
    for k, c in (("full", 0.0), ("c25", 0.25), ("c50", 0.5), ("c100", 1.0)):
        _J[k] = G.load(dd, gd, cut=c, per=per)
    D = _J["full"]
    cal, mon = long_calendar(D, G.dn("2019-12-02"), 11)
    _J["ten"] = hist(D, "all", B, 2640, 605)
    use = tuple(ch["use"])
    say(f"Ten years: {B:,} histories from all sessions Dec 2019 - Nov 2026, today's firm rules for ten years, Topstep's call-up after every $40,000")
    say(f"the business keeps ${KEEP_IN:,.0f}, the rest leaves it every month; {TAX:.0%} tax on every year's gain outside; at most {CAP:.0f} MNQ a leg; nothing is spent")
    say("every figure: typical (worst tenth - best tenth), everything owned after tax and after the pocket money")
    say("added after a first small run: the case with a quarter of the edge gone, and the half-and-half way")
    cases = [("the full edge of 2019-26", "full", {}), ("a quarter of it gone", "c25", {}), ("half of it gone", "c50", {}), ("all of it gone", "c100", {}),
             ("the full edge, Lucid gone for good after $50,000 there", "full", dict(gone=0)),
             ("half the edge, Lucid closes all funded after each $100,000, Topstep gone after $50,000", "c50", dict(lucid_live=100000.0, gone=1))]
    keep = {}
    for nm, o in (PLANS3(use)[1], PLANS3(use)[2], PLANS3(use)[0]):
        for t, d, kw in cases:
            pl = plan(o, call=True, **kw)
            with get_context("fork").Pool(4) as p:
                R = np.concatenate(p.map(_ten, [(d, pl, a, min(a + 125, B), cal, mon) for a in range(0, B, 125)], chunksize=1))
            say(f"\n{nm}: {t}")
            say(f"{'':46s}{'3 years':>32s} {'5 years':>34s} {'10 years':>38s} | {'$100,000':>11s} {'$1 million':>14s} {'$10 million':>14s} | fall")
            for w, (lab, _, _, _) in enumerate(WAYS):
                r = R[:, w]
                keep[f"{nm}|{t}|{lab}"] = r
                f = lambda y: "{:,.0f} ({:,.0f} - {:,.0f})".format(np.median(r[:, y]), *np.percentile(r[:, y], (10, 90)))  # noqa: E731
                g = lambda q: f"{100 * (r[:, 10 + q] >= 0).mean():.0f}%" + (f", {np.median(r[r[:, 10 + q] >= 0, 10 + q]) / 365.25:.1f} y"  # noqa: E731
                                                                         if (r[:, 10 + q] >= 0).any() else "")
                say(f"{lab:46s}{f(2):>32s} {f(4):>34s} {f(9):>38s} | {g(0):>11s} {g(1):>14s} {g(2):>14s} | {100 * np.median(r[:, 13]):.0f}%")
            say("    the firms' accounts alone, typical by year: " + " ".join(f"{np.median(R[:, 0, y]):,.0f}" for y in range(10)))
    save(out, "ten_years.txt")
    np.savez_compressed(os.path.join(out, "ten_years.npz"), **{k.replace("/", "-"): v.astype(np.float32) for k, v in keep.items()})


# ------------------------------------------------------------------------------------------------ the road map: when each step is reached
MILES = (("the first payout", None), ("the business has $2,000 and your pocket stops", 0), ("Topstep 25K joins", 11), ("Lucid 50K", 4), ("Topstep 50K", 5),
         ("Lucid 150K", 6), ("Topstep 150K", 7))


def _road(a):
    data, pl, lo, hi = a
    D = _J[data]
    X, LV, ST, FP, prm = pl
    p = M.base_prm()
    for q, v in prm.items():
        p[q] = v
    n = int(np.searchsorted(D.day, D.day[0] + 36 * 30.44))
    assert n == _J["all"].shape[1]
    out, sp = np.empty((hi - lo, len(MILES) + 36)), np.zeros(n)
    for i, rec in enumerate(_J["all"][lo:hi]):
        when = np.full(16, -1.0)
        r, tab, _ = M.run_plan(D.tup(), X, rec, D.day, D.mon, 0, n, LV, ST, FP, p, D.slip, D.comm, M.MONTH_DAYS, sp, when)
        t = np.array([r[8]] + [when[j] for _, j in MILES[1:]])
        out[i] = np.r_[np.where(t >= 0, t / 30.44, np.inf), tab[:, 0] - tab[:, 1]]
    return out


def road(dd, gd, out, B):
    """for the page and the README: the month every step of the plan is reached, and the money month by month (the histories of `risk`)"""
    ch = json.load(open(os.path.join(out, "chosen.json")))
    per, _ = edge_per(dd)
    for k, c in (("full", 0.0), ("c25", 0.25), ("c50", 0.5)):
        _J[k] = G.load(dd, gd, cut=c, per=per)
    _J["all"] = hist(_J["full"], "all", B, N36, 604)
    n = len(MILES)
    say(f"When each step is reached: {B:,} histories of 36 months from all sessions, Topstep's call-up on; the month in the middle history (a tenth sooner - a tenth later)")
    say("'later' = not within 36 months; in brackets the share of histories that get there within 36 months")
    f = lambda x: "later" if np.isinf(x) else f"{x:.1f}"                                 # noqa: E731
    rows = ["plan,edge,month,worst_tenth,typical,best_tenth"]
    for nm, o in PLANS3(tuple(ch["use"])):
        for lab, d in (("the full edge", "full"), ("a quarter of it gone", "c25"), ("half of it gone", "c50")):
            pl = plan(o, call=True)
            with get_context("fork").Pool(4) as p:
                R = np.concatenate(p.map(_road, [(d, pl, a, min(a + 125, B)) for a in range(0, B, 125)], chunksize=1))
            say(f"\n{nm}: {lab}")
            for j, (t, _) in enumerate(MILES):
                q = np.sort(R[:, j])
                a, b, c = (q[int(z * (B - 1))] for z in (0.1, 0.5, 0.9))
                say(f"  {t:48s} month {f(b):>5s} ({f(a)} - {f(c)}), {100 * np.isfinite(q).mean():3.0f}%")
            m = R[:, n:]
            y = np.c_[m[:, 11], m[:, 23] - m[:, 11], m[:, 35] - m[:, 23]] / 12
            say("  money made a month, after tax and pocket money: " + "; ".join(
                f"year {k + 1} {np.median(y[:, k]):,.0f} ({np.percentile(y[:, k], 10):,.0f} - {np.percentile(y[:, k], 90):,.0f})" for k in range(3)))
            down = (np.diff(np.c_[np.zeros(B), m], axis=1) < 0)
            say(f"  months that end lower than they began: {100 * down.mean():.0f}%; in a row, the longest such run of a history: typically "
                f"{np.median([max((len(x) for x in ''.join('d' if v else '.' for v in r).split('.')), default=0) for r in down]):.0f}")
            for k in range(36):
                rows.append(f"{nm},{lab},{k + 1},{np.percentile(m[:, k], 10):.0f},{np.median(m[:, k]):.0f},{np.percentile(m[:, k], 90):.0f}")
    save(out, "road.txt")
    open(os.path.join(out, "road.csv"), "w").write("\n".join(rows) + "\n")


# ------------------------------------------------------------------------------------------------ for information, after the rule's result
def meter_trips(D, H, mu, sd, line):
    """the first session of every history on which MONITOR.md's meter reaches its stop line (n: never)"""
    u = D.leg[:, 0] + (D.leg[:, 1] + D.leg[:, 2]) * ~D.half
    x = np.where(np.isnan(D.adr), 0.0, u / (np.where(np.isnan(D.adr), 1.0, D.adr) * M.PV))
    t = np.full(len(H), H.shape[1], np.int64)
    c = np.zeros(len(H))
    for k in range(H.shape[1]):
        c = np.maximum(0.0, c + (mu / sd ** 2) * (mu / 2.0 - x[H[:, k]]))
        t = np.where((t == H.shape[1]) & (c >= line), k, t)
    return t


def _pocket(a):
    data, H, pl, lo, hi, stop = a
    D = _J[data]
    X, LV, ST, FP, prm = pl
    p = M.base_prm()
    for q, v in prm.items():
        p[q] = v
    n = int(np.searchsorted(D.day, D.day[0] + 36 * 30.44))
    assert n == _J[H].shape[1]
    out = np.empty((hi - lo, 40))
    sp = np.zeros(n)
    for i, rec in enumerate(_J[H][lo:hi]):
        when = np.full(16, -1.0)
        k1 = n if stop is None else max(1, min(n, int(stop[lo + i]) + 1))
        r, tab, cnt = M.run_plan(D.tup(), X, rec, D.day, D.mon, 0, k1, LV, ST, FP, p, D.slip, D.comm, M.MONTH_DAYS, sp, when)
        t = tab[:, 0] - tab[:, 1] - p[3]
        out[i] = np.r_[t[35], r[6] > 0, r[8] / 30.44 if r[8] >= 0 else np.nan, t[11], tab[:, 1]]
    return out


def pocket(data, H, pl, stop=None):
    n = len(_J[H])
    with get_context("fork").Pool(4) as p:
        return np.concatenate(p.map(_pocket, [(data, H, pl, a, min(a + 125, n), stop) for a in range(0, n, 125)], chunksize=1))


def pocket_line(nm, z):
    own = z[:, 4:]
    m = np.diff(np.c_[np.zeros(len(own)), own], axis=1).max(axis=1)
    q = lambda v: f"{np.median(v):6,.0f} {np.percentile(v, 90):7,.0f}"              # noqa: E731
    return (f"{nm:44s}{np.median(z[:, 3]):8,.0f} {np.median(z[:, 0]):9,.0f} {np.percentile(z[:, 0], 10):9,.0f} {np.percentile(z[:, 0], 90):9,.0f} "
            f"{100 * z[:, 1].mean():5.1f}% {100 * (z[:, 0] < 0).mean():5.1f}% {np.nanmedian(z[:, 2]):5.1f} | {q(own[:, 5])} | {q(own[:, 35])} | {q(m)}")


def info(dd, gd, out, B):
    per, _ = edge_per(dd)
    for k, c in (("full", 0.0), ("c25", 0.25), ("c50", 0.5), ("c100", 1.0)):
        _J[k] = G.load(dd, gd, cut=c, per=per)
    D = _J["full"]
    for name in PARTS:
        _J[name] = hist(D, name, B, N36, 603)
    _J["all"] = hist(D, "all", B, N36, 604)
    say(f"For information: looked at after step 2's result, not judged by its rule. {B:,} histories of 36 months, Topstep's call-up on unless said")
    phead = (f"{'':44s}{'year 1':>8s} {'3 years':>9s} {'worst 10%':>9s} {'best 10%':>9s} {'broke':>6s} {'loses':>6s} {'pay':>5s} | {'pocket 6 mo':>14s} | "
             f"{'pocket 36 mo':>14s} | {'most in a month':>14s}   (pocket: typical, 9 in 10 at most)")
    say("\nA. How fast to buy the Lucid 25K evaluations")
    say(phead)
    for pace in (1, 2, 3, 4, 5, 7, 10):
        pl = plan((), call=True)
        pl[4][1] = pace
        say(pocket_line("every session" if pace == 1 else f"every {pace} sessions{' (the plan so far)' if pace == 7 else ''}", pocket("full", "all", pl)))
    say("\nthe same with half of the edge gone")
    say(phead)
    for pace in (1, 2, 3, 5, 7):
        pl = plan((), call=True)
        pl[4][1] = pace
        say(pocket_line("every session" if pace == 1 else f"every {pace} sessions", pocket("c50", "all", pl)))
    say("\nB. What to buy at Topstep from the 50K step on, with a Lucid 25K every 3 sessions (compared with row 1)")
    X = (("Combines without the daily limit (as now)", ("V5",)), ("with it at 50K and 150K (V1)", ("V5", "V1")), ("V1, old payout sizes (V14)", ("V5", "V14")),
         ("without it at 50K, with it at 150K", ("V5", "W1")), ("static 50K / 150K (V2)", ("V5", "V2")), ("without it at 50K, static 150K", ("V5", "W2")),
         ("V1, then the 250K Freedom (V3)", ("V5", "V3")), ("without it at 50K, then the 250K Freedom", ("V5", "W3")))
    jobs, tag = [], []
    for c in (False, True):
        for name in PARTS:
            for nm, o in X:
                jobs.append(("full", name, plan(o, call=c), {}))
                tag.append((c, name, nm))
    R = dict(zip(tag, many(jobs)))
    for c in (False, True):
        for name in PARTS:
            say(f"\n{'With' if c else 'Without'} Topstep's call-up, {name}")
            say(HEAD)
            for nm, _ in X:
                say(line(nm, R[c, name, nm], None if nm == X[0][0] else R[c, name, X[0][0]]))
    say("\nC. Own money at the start (the figures are net of it)")
    say(phead)
    for nm, cash, lev in (("nothing (every 3 sessions from the pocket)", 0.0, 0), ("$1,000 in the business", 1000.0, 0), ("$3,000 in the business", 3000.0, 0),
                          ("$5,000, both firms at 50K", 5000.0, 1), ("$10,000, both firms at 50K", 10000.0, 1), ("$20,000, both firms at 150K", 20000.0, 2)):
        for lab, d in (("", "full"), (", half the edge", "c50")):
            pl = plan(("V5",), call=True)
            pl[4][3], pl[4][4] = cash, lev
            say(pocket_line((nm.replace(" (every 3 sessions from the pocket)", "") if lab else nm) + lab, pocket(d, "all", pl)))
    say("\nD. The stop rule: everything stops for good on the session the broken-meter reaches its line")
    say("(in brackets: how many histories it stops within the 36 months, and on which session in the middle one)")
    import csv as _csv
    import re as _re
    rows = list(_csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_mnq_dec2", "results_monitor", "meter.csv"))))
    txt = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_mnq_dec2", "results_monitor", "monitor.txt")).read()
    mu, sd = (float(v) for v in _re.search(r"average day ([+-][0-9.]+) ADR units \(spread ([0-9.]+)", txt).groups())
    line_ = float(rows[-1]["stop_line"])
    say(f"the meter as published: average day {mu:+.4f}, spread {sd:.4f}, line {line_:.3f}")
    say(phead)
    for lab, d in (("full edge", "full"), ("a quarter gone", "c25"), ("half gone", "c50"), ("all gone", "c100")):
        t = meter_trips(_J[d], _J["all"], mu, sd, line_)
        n = int(np.searchsorted(D.day, D.day[0] + 36 * 30.44))
        assert n == _J["all"].shape[1]
        pl = plan(("V5",), call=True)
        a, b = pocket(d, "all", pl), pocket(d, "all", pl, stop=t)
        say(pocket_line(f"{lab}: no stop", a))
        say(pocket_line(f"{lab}: stopped ({100 * (t < n).mean():.0f}%, session {np.median(t[t < n]):.0f})", b))
    save(out, "info.txt")


if __name__ == "__main__":
    assert E.OD_K == 0.05
    what, dd, gd, out = sys.argv[1:5]
    B = int(sys.argv[5]) if len(sys.argv) > 5 else 2000
    os.makedirs(out, exist_ok=True)
    if what == "value":
        value(G.load(dd, gd), out, B)
    elif what == "plans":
        plans(dd, gd, out, B)
    elif what == "risk":
        risk(dd, gd, out, B)
    elif what == "ten":
        ten(dd, gd, out, B)
    elif what == "info":
        info(dd, gd, out, B)
    elif what == "road":
        road(dd, gd, out, B)
