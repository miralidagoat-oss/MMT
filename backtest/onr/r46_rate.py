#!/usr/bin/env python3
"""Round 46 (PREREG_R46.md): each funded day's size for the best long-run payout rate per slot, by Dinkelbach's method.

usage: ONR_OD_K=0.05 python3 -I r46_rate.py MNQ_DIR OUT_DIR
Same states, actions, day-result distribution and policy account as round 45 (r45_dp.py); the programme now charges a
rate rho for every session an account is alive: maximize E[payouts to you] - rho x E[sessions alive]; rho is updated
6 times to (E[payouts] - C) / (E[sessions] + T0) of the newest policy, measured on one account opened every 5 sessions
of Dec 2019 - Nov 2022.
"""
import csv
import gzip
import math
import os
import sys
from multiprocessing import get_context

import numpy as np
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r45_dp as R  # noqa: E402
import r7_accounts as X  # noqa: E402

SB, F8 = R.SB, R.F8
KS = R.KS
COST = {"L25f": 50.30 / 0.41, "L50f": 88.20 / 0.41, "L150f": 226.10 / 0.41, "T25": 75.0 / 0.41, "T50n": 95.0 / 0.41,
        "T150n": 229.0 / 0.41}
T0 = 15
GAMMA = 0.9995
ITERS = 6


@njit(cache=True)
def _solve_rho(NP, NPK, g, pmin, mll, lock, lock_after, qday, paycap, pay_min, maxp, stat_post, abandon, offs, probs, ks,
               gamma, rho, V0pre, V0post, max_sweeps, tol):
    nk = probs.shape[0]
    nO = offs.shape[0]
    Vpre = V0pre.copy()
    Vpost = V0post.copy()
    Ppre = np.zeros((1, NP, NPK + 1, 6), np.int8)
    Ppost = np.zeros((1, NP, 6, maxp), np.int8)
    sweeps = 0
    for it in range(max_sweeps):
        sweeps += 1
        nVpre = np.zeros_like(Vpre)
        nVpost = np.zeros_like(Vpost)
        for i in range(NP):
            p = pmin + i * g
            for j in range(NPK + 1):
                if j == NPK:
                    fl = lock
                    pk = mll + lock
                else:
                    pk = j * g
                    fl = pk - mll
                if p - fl < abandon - 1e-9:
                    continue
                for q in range(6):
                    best, bk = -1e18, 0
                    for a in range(nk):
                        ev = -rho
                        for o in range(nO):
                            w = probs[a, o]
                            if w == 0.0:
                                continue
                            r = offs[o] * g
                            p2 = min(p + r, pmin + (NP - 1) * g)
                            if p2 <= fl + 1e-9:
                                continue
                            pk2 = max(pk, p2)
                            j2 = NPK if (j == NPK or pk2 >= mll + lock - 1e-9) else int(math.floor(pk2 / g + 1e-9))
                            if j2 > NPK:
                                j2 = NPK
                            q2 = q + 1 if r >= qday - 1e-9 else q
                            if q2 > 5:
                                q2 = 5
                            if q2 >= 5 and p2 >= 2 * pay_min - 1e-9:
                                amt = min(paycap, max(pay_min, 0.5 * p2))
                                rew = 0.9 * amt
                                if maxp <= 1 and not stat_post:
                                    ev += w * rew
                                    continue
                                i3 = int(math.floor((p2 - amt - pmin) / g + 0.5))
                                i3 = min(max(i3, 0), NP - 1)
                                ev += w * (rew + gamma * Vpost[i3, 0, 1 if maxp > 1 else 0])
                            else:
                                i2 = int(math.floor((p2 - pmin) / g + 0.5))
                                i2 = min(max(i2, 0), NP - 1)
                                ev += w * gamma * Vpre[i2, j2, q2]
                        if ev > best + 1e-12:
                            best, bk = ev, a
                    nVpre[i, j, q] = best
                    Ppre[0, i, j, q] = bk
        for i in range(NP):
            p = pmin + i * g
            fl = lock_after
            if p - fl < abandon - 1e-9:
                continue
            for q in range(6):
                for pp in range(1, maxp):
                    best, bk = -1e18, 0
                    for a in range(nk):
                        ev = -rho
                        for o in range(nO):
                            w = probs[a, o]
                            if w == 0.0:
                                continue
                            r = offs[o] * g
                            p2 = min(p + r, pmin + (NP - 1) * g)
                            if p2 <= fl + 1e-9:
                                continue
                            q2 = q + 1 if r >= qday - 1e-9 else q
                            if q2 > 5:
                                q2 = 5
                            if q2 >= 5 and p2 >= 2 * pay_min - 1e-9:
                                amt = min(paycap, max(pay_min, 0.5 * p2))
                                rew = 0.9 * amt
                                np2 = pp + 1
                                if stat_post:
                                    np2 = 1
                                elif np2 >= maxp:
                                    ev += w * rew
                                    continue
                                i3 = int(math.floor((p2 - amt - pmin) / g + 0.5))
                                i3 = min(max(i3, 0), NP - 1)
                                ev += w * (rew + gamma * Vpost[i3, 0, np2])
                            else:
                                i2 = int(math.floor((p2 - pmin) / g + 0.5))
                                i2 = min(max(i2, 0), NP - 1)
                                ev += w * gamma * Vpost[i2, q2, pp]
                        if ev > best + 1e-12:
                            best, bk = ev, a
                    nVpost[i, q, pp] = best
                    Ppost[0, i, q, pp] = bk
        diff = max(np.max(np.abs(nVpre - Vpre)), np.max(np.abs(nVpost - Vpost)))
        Vpre, Vpost = nVpre, nVpost
        if diff < tol:
            break
    return Vpre, Vpost, Ppre, Ppost, sweeps


def solve_rho(spec, offs, probs, rho, warm=None, max_sweeps=3000, tol=0.05):
    maxp = max(spec.max_pay, 2)
    V0pre = np.zeros((spec.NP, spec.NPK + 1, 6)) if warm is None else warm[0]
    V0post = np.zeros((spec.NP, 6, maxp)) if warm is None else warm[1]
    return _solve_rho(spec.NP, spec.NPK, spec.g, spec.pmin, spec.mll, spec.lock, spec.lock_after, spec.qday, spec.paycap,
                      spec.pay_min, spec.max_pay if not spec.stationary_post else 2, spec.stationary_post, spec.abandon,
                      offs, probs, KS, GAMMA, rho, V0pre, V0post, max_sweeps, tol)


def py_check(spec, offs, probs, rho, sweeps):
    """The programme with the day cost written again in plain Python on a small grid; pre-payout values after `sweeps`."""
    NP, NPK, g = spec.NP, spec.NPK, spec.g
    maxp = spec.max_pay if not spec.stationary_post else 2
    top = spec.pmin + (NP - 1) * g
    Vpre = {(i, j, q): 0.0 for i in range(NP) for j in range(NPK + 1) for q in range(6)}
    Vpost = {(i, q, pp): 0.0 for i in range(NP) for q in range(6) for pp in range(max(maxp, 2))}

    def b(p):
        return min(max(int(math.floor((p - spec.pmin) / g + 0.5)), 0), NP - 1)
    for _ in range(sweeps):
        nVpre, nVpost = {}, {}
        for (i, j, q) in Vpre:
            p = spec.pmin + i * g
            pk, fl = (spec.mll + spec.lock, spec.lock) if j == NPK else (j * g, j * g - spec.mll)
            if p - fl < spec.abandon - 1e-9:
                nVpre[(i, j, q)] = 0.0
                continue
            vals = []
            for a in range(len(KS)):
                ev = -rho
                for o, w in zip(offs, probs[a]):
                    if w == 0.0:
                        continue
                    r = o * g
                    p2 = min(p + r, top)
                    if p2 <= fl + 1e-9:
                        continue
                    pk2 = max(pk, p2)
                    j2 = NPK if (j == NPK or pk2 >= spec.mll + spec.lock - 1e-9) else min(int(math.floor(pk2 / g + 1e-9)), NPK)
                    q2 = min(q + 1 if r >= spec.qday - 1e-9 else q, 5)
                    if q2 >= 5 and p2 >= 2 * spec.pay_min - 1e-9:
                        amt = min(spec.paycap, max(spec.pay_min, 0.5 * p2))
                        if maxp <= 1 and not spec.stationary_post:
                            ev += w * 0.9 * amt
                        else:
                            ev += w * (0.9 * amt + GAMMA * Vpost[(b(p2 - amt), 0, 1 if maxp > 1 else 0)])
                    else:
                        ev += w * GAMMA * Vpre[(b(p2), j2, q2)]
                vals.append(ev)
            nVpre[(i, j, q)] = max(vals)
        for (i, q, pp) in Vpost:
            p = spec.pmin + i * g
            fl = spec.lock_after
            if pp == 0 or p - fl < spec.abandon - 1e-9:
                nVpost[(i, q, pp)] = 0.0
                continue
            vals = []
            for a in range(len(KS)):
                ev = -rho
                for o, w in zip(offs, probs[a]):
                    if w == 0.0:
                        continue
                    r = o * g
                    p2 = min(p + r, top)
                    if p2 <= fl + 1e-9:
                        continue
                    q2 = min(q + 1 if r >= spec.qday - 1e-9 else q, 5)
                    if q2 >= 5 and p2 >= 2 * spec.pay_min - 1e-9:
                        amt = min(spec.paycap, max(spec.pay_min, 0.5 * p2))
                        np2 = 1 if spec.stationary_post else pp + 1
                        if not spec.stationary_post and np2 >= maxp:
                            ev += w * 0.9 * amt
                        else:
                            ev += w * (0.9 * amt + GAMMA * Vpost[(b(p2 - amt), 0, np2)])
                    else:
                        ev += w * GAMMA * Vpost[(b(p2), q2, pp)]
                vals.append(ev)
            nVpost[(i, q, pp)] = max(vals)
        Vpre, Vpost = nVpre, nVpost
    return Vpre


def action_dist(fa, days, g):
    """Per action k: the distribution of the day result the account actually gets at k (contracts rounded, legs that no
    longer fit the day budget dropped), on a shared support of grid steps. Returns (offsets, probs[action, offset])."""
    per = [np.round(np.array([R.day_result(fa, d, float(k)) for d in days]) / g) for k in KS]
    sup = np.unique(np.concatenate(per))
    pos = {v: q for q, v in enumerate(sup.tolist())}
    P = np.zeros((len(KS), len(sup)))
    for a, x in enumerate(per):
        for v in x.tolist():
            P[a, pos[v]] += 1
        P[a] /= len(x)
    return sup.astype(float), P


def measure(S, legs, fk, policy, starts, last_k):
    """Mean payouts to you and mean sessions alive of one account opened at each start (to Nov 2022)."""
    pays, used = [], []
    for k0 in starts:
        a = X.Funded7(S, r7legs=legs, **fk) if policy is None else R.Funded45(S, policy=policy, r7legs=legs, **fk)
        tot, n = 0.0, 0
        for k in range(k0, last_k + 1):
            ev, amt = a.step(S.days[k])
            if ev == "dead":
                break
            n += 1
            tot += 0.9 * amt
            if ev in ("blown", "done"):
                break
        pays.append(tot)
        used.append(n)
    return float(np.mean(pays)), float(np.mean(used))


def main(fd, out):
    os.makedirs(out, exist_ok=True)
    SB.PO.X.init(fd, R.SLIP)
    F8.PS._init("fut", fd)
    F8.FundedAccount = R.make_fa
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    SB.PO.G["slip"] = R.SLIP
    SB.PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    R.G["orig_base"] = {c: dict(v) for c, v in SB.PO.G["base_fk"].items()}
    S = F8.PS._S["S"]
    SB.PO.set_variant(SB.BASE)
    iso = [str(np.datetime64(int(d), "D")) for d in S.days]
    days = [int(d) for d, s_ in zip(S.days, iso) if R.DES[0] <= s_ <= R.DES[1]]
    last_k = max(k for k, s_ in enumerate(iso) if s_ <= R.DES[1])
    starts = [k for k, s_ in enumerate(iso) if R.DES[0] <= s_ <= R.DES[1]][::5]
    lines = []
    R.G["policies"] = {"rate": {}}
    for c in R.TYPES:
        fk = dict(F8.CFG[c]["fk"])
        legs = fk.pop("r7legs")
        fa = X.Funded7(S, r7legs=legs, **fk)
        spec = R.Spec(fa)
        xs = np.array([R.day_result(fa, d, 1.0) for d in days])
        offs, probs = action_dist(fa, days, spec.g)
        pay0, n0 = measure(S, legs, fk, None, starts, last_k)
        rho = (pay0 - COST[c]) / (n0 + T0)
        hist = [f"as now: ${pay0:,.0f} over {n0:.0f} sessions, rate ${rho:,.2f}"]
        print(f"{c} {hist[0]}", flush=True)
        warm, pol = None, None
        for it in range(ITERS):
            Vpre, Vpost, Ppre, Ppost, sw = solve_rho(spec, offs, probs, max(rho, 0.0), warm)
            warm = (Vpre, Vpost)
            pol = (spec, Ppre, Ppost, 0)
            pay, n = measure(S, legs, fk, pol, starts, last_k)
            rho = (pay - COST[c]) / (n + T0)
            mix = np.bincount(Ppre[0].ravel(), minlength=len(KS))
            hist.append(f"it {it + 1}: ${pay:,.0f} over {n:.0f} sessions, rate ${rho:,.2f} (sizes 0/0.5/1/1.5/2 in "
                        f"{'/'.join(str(int(x)) for x in mix)} states; {sw} sweeps)")
            print(f"  {c} {hist[-1]}", flush=True)
        R.G["policies"]["rate"][c] = pol
        lines.append(f"{c}: " + "; ".join(hist))
        if c == "L25f":
            import copy
            sm = copy.copy(spec)
            sm.g, sm.pmin, sm.pmax = 250.0, -sm.mll, 3.0 * sm.paycap
            sm.NP = int(round((sm.pmax - sm.pmin) / sm.g)) + 1
            sm.NPK = int(math.ceil(sm.L / sm.g))
            o2, p2_ = action_dist(fa, days, sm.g)
            V1 = solve_rho(sm, o2, p2_, 5.0, max_sweeps=6, tol=-1.0)[0]
            V2 = py_check(sm, o2, p2_, 5.0, 6)
            mx = max(abs(V1[i, j, q] - V2[(i, j, q)]) for (i, j, q) in V2)
            assert mx < 1e-9, mx
            lines.append(f"check: the programme with the day cost on a small grid equals a separately written plain-Python "
                         f"value iteration (largest difference {mx:.1e})")
    print("\n".join(lines), flush=True)
    names = ["as now", "check: policy k = 1 everywhere", "rate"]
    pstarts = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)
    with get_context("fork").Pool(4) as p:
        rows = p.map(R._pjob, [(nm, k) for nm in names for k in pstarts], chunksize=4)
    here = os.path.dirname(os.path.abspath(__file__))
    ref = {r["start"]: r for r in csv.DictReader(gzip.open(os.path.join(
        here, "results_mnq_dec2", "results_startbig", "runs_slip0.75.csv.gz"), "rt")) if r["way"] == "ladder (your plan now)"}
    for chk in names[:2]:
        bad = sum(1 for r in rows if r["policy"] == chk for c_, vb in ref[r["start"]].items() if c_ != "policy"
                  and not ((str(r.get(c_, "")) == vb) or (vb != "" and r.get(c_, "") != "" and abs(float(r[c_]) - float(vb)) < 1e-6)))
        assert bad == 0, f"{chk}: {bad} cells differ from startbig.py"
    lines.append("check: the plan as now, and the policy account with k = 1 everywhere, equal startbig.py's ladder in every column")
    f = lambda Rr, c_: np.array([float(r[c_]) for r in Rr])  # noqa: E731
    key = lambda r: r["start"]  # noqa: E731
    base = sorted([r for r in rows if r["policy"] == "as now"], key=key)
    made0 = f(base, "made_36") - f(base, "own_36")
    broke0 = 100 * np.mean(f(base, "broke_restarts") > 0)
    Rr = sorted([r for r in rows if r["policy"] == "rate"], key=key)
    made = f(Rr, "made_36") - f(Rr, "own_36")
    d = made - made0
    br = 100 * np.mean(f(Rr, "broke_restarts") > 0)
    half = len(base) // 2 + 1
    h1, h2 = float(np.median(d[:half])), float(np.median(d[half:]))
    ok = (d > 0).sum() >= len(d) / 2 and np.median(d) >= 0 and br <= broke0 + 0.5 and h1 >= 0 and h2 >= 0
    lines.append(f"as now: 3 years typical ${np.median(made0):,.0f}; broke {broke0:.1f}%")
    lines.append(f"  rate policy: typical ${np.median(made):,.0f}; more in {int((d > 0).sum())} of {len(d)}, median {np.median(d):+,.0f} "
                 f"(halves {h1:+,.0f} / {h2:+,.0f}); broke {br:.1f}%; year 1 ${np.median(f(Rr, 'made_12') - f(Rr, 'own_12')):,.0f} "
                 f"-> {'PASSES: proposed' if ok else 'fails; the plan stays as it is'}")
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines[-3:]), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
