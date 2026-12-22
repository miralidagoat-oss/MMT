#!/usr/bin/env python3
"""Round 60 (PREREG_R60.md): the best way to scale the money, simulated.

usage: ONR_OD_K=0.05 python3 -I r60_scale.py value|plans|risk|ten DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES]"""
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
    n = min(H.shape[1], int(np.searchsorted(cal, cal[0] + months * 30.44)))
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
        _J[name] = hist(D, name, B, 770, 603)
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


if __name__ == "__main__":
    assert E.OD_K == 0.05
    what, dd, gd, out = sys.argv[1:5]
    B = int(sys.argv[5]) if len(sys.argv) > 5 else 2000
    os.makedirs(out, exist_ok=True)
    if what == "value":
        value(G.load(dd, gd), out, B)
    elif what == "plans":
        plans(dd, gd, out, B)
