#!/usr/bin/env python3
"""Round 45 (PREREG_R45.md): the size of each funded day from the account's state, by dynamic programming.

usage: ONR_OD_K=0.05 python3 -I r45_dp.py MNQ_DIR OUT_DIR
For every funded account type in your plan: the book's day result at base size (Dec 2019 - Nov 2022) as the day-result
distribution; actions k in {0, 0.5, 1, 1.5, 2} x the book's contracts and day budget; state = profit, the trailing
floor's state, qualifying days in the payout cycle, payouts taken; objective = expected payouts to you (90%), discounted
0.995 / 0.998 a trading day, or undiscounted over 250 trading days. Each policy then runs in every funded account of your
plan (startbig.py's ladder) against the plan as now.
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
import account as A  # noqa: E402
import r7_accounts as X  # noqa: E402
import startbig as SB  # noqa: E402

F8 = SB.F8
SLIP = 0.75 * 0.25
TYPES = ("L25f", "L50f", "L150f", "T25", "T50n", "T150n")
KS = np.array([0.0, 0.5, 1.0, 1.5, 2.0])
OBJ = {"discount 0.995": (0.995, 0), "discount 0.998": (0.998, 0), "250 days, no discount": (1.0, 250)}
DES = ("2019-12-01", "2022-11-30")
G = {}


# ------------------------------------------------------------------------------------------------- the day result
def day_result(fa, d, k):
    """X.Funded7.step's day result with the full day budget (no cushion limit) at k x the contracts and day budget."""
    S, r = fa.S, fa.S.S[d]
    m = fa.m
    adr = r["adr"]
    if np.isnan(adr) or k == 0:
        return 0.0
    room = k * fa.day_budget * m
    half = fa.improved and A.is_half(d)
    n0 = A.funded_size(adr, fa.adr_ref * m, nmax=fa.R["fundmax"])
    n = int(min(fa.R["fundmax"], max(1, math.floor(k * n0 + 0.5))))
    lg = X.G["legs"][int(d)]
    used = day = 0.0
    if "on" in fa.r7legs:
        side = S.on_side(d)
        rk = fa.on_stop * adr * A.PV * n
        if side != 0 and used + rk <= room:
            day += n * lg["on"][side]
            used += rk
    items = []
    if "pyr" in fa.r7legs and not half and lg["pyr"] is not None:
        items.append(lg["pyr"])
    if "ib" in fa.r7legs and not half and lg["ib"] is not None:
        items.append(lg["ib"])
    items.sort(key=lambda x: x[0])
    taken = []
    for key, nm, side, rk1, pnl1, xkey in items:
        rk = rk1 * n
        if used + rk > room:
            continue
        if any(ts != side and tk <= key < tx for tk, ts, tx in taken):
            continue
        day += n * pnl1
        used += rk
        taken.append((key, side, xkey))
    return day


# ------------------------------------------------------------------------------------------------- the programme
class Spec:
    """One account type's rules (from an instantiated account) and grid."""

    def __init__(self, fa):
        self.m = fa.m
        self.mll, self.lock, self.lock_after = fa.R["mll"], fa.lock, fa.lock_after_pay
        self.qday, self.paycap, self.pay_min = fa.R["qday"], fa.R["paycap"], fa.pay_min
        self.max_pay = int(min(fa.max_pay, 2)) if fa.max_pay > 100 else int(fa.max_pay)
        self.stationary_post = fa.max_pay > 100              # Topstep: payouts never end the account
        self.abandon = fa.abandon * fa.m
        self.g = 50.0 * fa.m
        self.pmin = -self.mll
        self.pmax = 8.0 * self.paycap
        self.NP = int(round((self.pmax - self.pmin) / self.g)) + 1
        self.L = self.mll + self.lock                       # the trail locks once the peak reaches this
        self.NPK = int(math.ceil(self.L / self.g)) if self.L > 0 else 0   # peak bins below the lock, then "locked"


@njit(cache=True)
def _solve(NP, NPK, g, pmin, mll, lock, lock_after, qday, paycap, pay_min, maxp, stat_post, abandon, offs, probs, ks,
           gamma, T, V0pre, V0post):
    """Value iteration (T == 0: discounted, to convergence) or backward induction (T > 0). Returns values and policies.
    pre[i, j, q]: no payout yet, profit bin i, peak bin j (NPK = locked), q qualifying days; post[i, q, p]: p payouts."""
    nk = ks.shape[0]
    nO = offs.shape[0]
    Vpre = V0pre.copy()
    Vpost = V0post.copy()
    iters = T if T > 0 else 5000
    Ppre = np.zeros((max(T, 1), NP, NPK + 1, 6), np.int8)
    Ppost = np.zeros((max(T, 1), NP, 6, maxp), np.int8)
    for it in range(iters):
        nVpre = np.zeros_like(Vpre)
        nVpost = np.zeros_like(Vpost)
        tt = (T - 1 - it) if T > 0 else 0
        # ---------------- pre-payout states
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
                    continue                                  # dead before the day: value 0
                for q in range(6):
                    best, bk = -1.0, 0
                    for a in range(nk):
                        k = ks[a]
                        ev = 0.0
                        for o in range(nO):
                            r = math.floor(k * offs[o] + 0.5) * g if k > 0 else 0.0
                            p2 = min(p + r, pmin + (NP - 1) * g)
                            if p2 <= fl + 1e-9:
                                continue                      # blown
                            pk2 = max(pk, p2)
                            j2 = NPK if (j == NPK or pk2 >= mll + lock - 1e-9) else int(math.floor(pk2 / g + 1e-9))
                            if j2 > NPK:
                                j2 = NPK
                            q2 = q + 1 if r >= qday - 1e-9 else q
                            if q2 > 5:
                                q2 = 5
                            if q2 >= 5 and p2 >= 2 * pay_min - 1e-9:
                                amt = min(paycap, max(pay_min, 0.5 * p2))
                                p3 = p2 - amt
                                rew = 0.9 * amt
                                if maxp <= 1 and not stat_post:
                                    ev += probs[o] * rew
                                    continue
                                i3 = int(math.floor((p3 - pmin) / g + 0.5))
                                i3 = min(max(i3, 0), NP - 1)
                                ev += probs[o] * (rew + gamma * Vpost[i3, 0, 1 if maxp > 1 else 0])
                            else:
                                i2 = int(math.floor((p2 - pmin) / g + 0.5))
                                i2 = min(max(i2, 0), NP - 1)
                                ev += probs[o] * gamma * Vpre[i2, j2, q2]
                        if ev > best + 1e-12:
                            best, bk = ev, a
                    nVpre[i, j, q] = best
                    Ppre[tt, i, j, q] = bk
        # ---------------- post-payout states (floor fixed at lock_after)
        for i in range(NP):
            p = pmin + i * g
            fl = lock_after
            if p - fl < abandon - 1e-9:
                continue
            for q in range(6):
                for pp in range(1, maxp):
                    best, bk = -1.0, 0
                    for a in range(nk):
                        k = ks[a]
                        ev = 0.0
                        for o in range(nO):
                            r = math.floor(k * offs[o] + 0.5) * g if k > 0 else 0.0
                            p2 = min(p + r, pmin + (NP - 1) * g)
                            if p2 <= fl + 1e-9:
                                continue
                            q2 = q + 1 if r >= qday - 1e-9 else q
                            if q2 > 5:
                                q2 = 5
                            if q2 >= 5 and p2 >= 2 * pay_min - 1e-9:
                                amt = min(paycap, max(pay_min, 0.5 * p2))
                                p3 = p2 - amt
                                rew = 0.9 * amt
                                np2 = pp + 1
                                if stat_post:
                                    np2 = 1
                                elif np2 >= maxp:
                                    ev += probs[o] * rew
                                    continue
                                i3 = int(math.floor((p3 - pmin) / g + 0.5))
                                i3 = min(max(i3, 0), NP - 1)
                                ev += probs[o] * (rew + gamma * Vpost[i3, 0, np2])
                            else:
                                i2 = int(math.floor((p2 - pmin) / g + 0.5))
                                i2 = min(max(i2, 0), NP - 1)
                                ev += probs[o] * gamma * Vpost[i2, q2, pp]
                        if ev > best + 1e-12:
                            best, bk = ev, a
                    nVpost[i, q, pp] = best
                    Ppost[tt, i, q, pp] = bk
        if T == 0:
            diff = max(np.max(np.abs(nVpre - Vpre)), np.max(np.abs(nVpost - Vpost)))
            Vpre, Vpost = nVpre, nVpost
            if diff < 1e-3:
                break
        else:
            Vpre, Vpost = nVpre, nVpost
    return Vpre, Vpost, Ppre, Ppost


def solve(spec, offs, probs, gamma, T):
    maxp = max(spec.max_pay, 2)
    V0pre = np.zeros((spec.NP, spec.NPK + 1, 6))
    V0post = np.zeros((spec.NP, 6, maxp))
    return _solve(spec.NP, spec.NPK, spec.g, spec.pmin, spec.mll, spec.lock, spec.lock_after, spec.qday, spec.paycap,
                  spec.pay_min, spec.max_pay if not spec.stationary_post else 2, spec.stationary_post, spec.abandon, offs,
                  probs, KS, gamma, T, V0pre, V0post)


def py_value_iteration(spec, offs, probs, gamma, iters):
    """The discounted programme written again in plain Python (for the check on a small grid): returns V for the
    pre-payout states after `iters` sweeps."""
    NP, NPK, g = spec.NP, spec.NPK, spec.g
    maxp = spec.max_pay if not spec.stationary_post else 2
    Vpre = {(i, j, q): 0.0 for i in range(NP) for j in range(NPK + 1) for q in range(6)}
    Vpost = {(i, q, pp): 0.0 for i in range(NP) for q in range(6) for pp in range(max(maxp, 2))}
    top = spec.pmin + (NP - 1) * g

    def b(p):
        return min(max(int(math.floor((p - spec.pmin) / g + 0.5)), 0), NP - 1)
    for _ in range(iters):
        nVpre, nVpost = {}, {}
        for (i, j, q) in Vpre:
            p = spec.pmin + i * g
            pk, fl = (spec.mll + spec.lock, spec.lock) if j == NPK else (j * g, j * g - spec.mll)
            if p - fl < spec.abandon - 1e-9:
                nVpre[(i, j, q)] = 0.0
                continue
            vals = []
            for k in KS:
                ev = 0.0
                for o, w in zip(offs, probs):
                    r = math.floor(k * o + 0.5) * g if k > 0 else 0.0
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
                            ev += w * (0.9 * amt + gamma * Vpost[(b(p2 - amt), 0, 1 if maxp > 1 else 0)])
                    else:
                        ev += w * gamma * Vpre[(b(p2), j2, q2)]
                vals.append(ev)
            nVpre[(i, j, q)] = max(vals)
        for (i, q, pp) in Vpost:
            if pp == 0:
                nVpost[(i, q, pp)] = 0.0
                continue
            p = spec.pmin + i * g
            fl = spec.lock_after
            if p - fl < spec.abandon - 1e-9:
                nVpost[(i, q, pp)] = 0.0
                continue
            vals = []
            for k in KS:
                ev = 0.0
                for o, w in zip(offs, probs):
                    r = math.floor(k * o + 0.5) * g if k > 0 else 0.0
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
                            ev += w * (0.9 * amt + gamma * Vpost[(b(p2 - amt), 0, np2)])
                    else:
                        ev += w * gamma * Vpost[(b(p2), q2, pp)]
                vals.append(ev)
            nVpost[(i, q, pp)] = max(vals)
        Vpre, Vpost = nVpre, nVpost
    return Vpre


# ------------------------------------------------------------------------------------------------- the account
class Funded45(X.Funded7):
    """X.Funded7.step line for line, with k x the contracts and day budget from the policy for the account's state
    (k = 0: no trade that day). policy = (spec, Ppre, Ppost, T) or the constant 1 for the parity check."""

    def __init__(self, S, policy=None, **kw):
        super().__init__(S, **kw)
        self.policy = policy
        self.age = 0

    def _k(self):
        if self.policy == "one":
            return 1.0
        spec, Ppre, Ppost, T = self.policy
        t = 0
        if T > 0:                                   # Ppre[age] is the policy with T - age days left
            if self.age >= T:
                return 1.0
            t = self.age
        i = int(min(max(math.floor((self.pnl - spec.pmin) / spec.g + 0.5), 0), spec.NP - 1))
        q = min(self.q, 5)
        if self.npay == 0:
            j = spec.NPK if self.peak >= spec.L - 1e-9 else int(min(math.floor(max(self.peak, 0.0) / spec.g + 1e-9), spec.NPK))
            return float(KS[Ppre[t, i, j, q]])
        pp = 1 if spec.stationary_post else min(self.npay, Ppost.shape[3] - 1)
        return float(KS[Ppost[t, i, q, pp]])

    def step(self, d):
        S, r = self.S, self.S.S[d]
        m = self.m
        if self.npay > 0:
            fl = self.lock_after_pay
        else:
            fl = self.lock if self.peak >= self.R["mll"] + self.lock else self.peak - self.R["mll"]
        cushion = self.pnl - fl
        if cushion < self.abandon * m:
            return "dead", 0.0
        k = self._k()
        self.age += 1
        room = min(k * self.day_budget * m, cushion - 10.0 * m)
        used = day = 0.0
        adr = r["adr"]
        half = self.improved and A.is_half(d)
        if not np.isnan(adr) and k > 0:
            n0 = A.funded_size(adr, self.adr_ref * m, nmax=self.R["fundmax"])
            n = n0 if k == 1.0 else int(min(self.R["fundmax"], max(1, math.floor(k * n0 + 0.5))))
            lg = X.G["legs"][int(d)]
            if "on" in self.r7legs:
                side = S.on_side(d) if self.thr is None else S.on_side(d, self.thr)
                rk = self.on_stop * adr * A.PV * n
                if side != 0 and used + rk <= room and not (self.on_long_only and side < 0):
                    day += n * lg["on"][side]
                    used += rk
            items = []
            if "pyr" in self.r7legs and not half and lg["pyr"] is not None:
                items.append(lg["pyr"])
            if "ib" in self.r7legs and not half and lg["ib"] is not None:
                items.append(lg["ib"])
            for nm in ("F1", "F3", "F8", "F9"):
                if nm in self.r7legs and not half:
                    items += lg[nm]
            items.sort(key=lambda x: x[0])
            taken = []
            for key, nm, side, rk1, pnl1, xkey in items:
                rk = rk1 * n
                if used + rk > room:
                    continue
                if any(ts != side and tk <= key < tx for tk, ts, tx in taken):
                    continue
                day += n * pnl1
                used += rk
                taken.append((key, side, xkey))
        self.pnl += day
        if self.pnl <= fl:
            return "blown", 0.0
        self.peak = max(self.peak, self.pnl)
        if day >= self.R["qday"]:
            self.q += 1
        if day != 0.0:
            self.td += 1
            self.maxday = max(self.maxday, day)
        if self.pay_path == "days":
            ready = self.q >= 5
        else:
            cyc = self.pnl - self.after_pay
            ready = self.td >= self.pay_days and cyc > 0 and self.maxday <= self.pay_cons * cyc
        if ready and self.pnl >= 2 * self.pay_min and (not self.cycle_rule or self.pnl > self.after_pay):
            amt = min(self.R["paycap"], max(self.pay_min, 0.5 * self.pnl)) if self.payout_max else self.payout_amt
            self.pnl -= amt
            self.after_pay = self.pnl
            self.npay += 1
            self.q = self.td = 0
            self.maxday = 0.0
            return ("done" if self.npay >= self.max_pay else None), max(amt, 1e-9)
        return None, 0.0


def make_fa(S, **kw):
    pol = kw.pop("r45", None)
    if pol is None:
        return SB.PO.FA(S, **kw)
    legs = kw.pop("r7legs")
    policy = "one" if pol == "one" else G["policies"][pol][kw.get("r45type")]
    kw.pop("r45type", None)
    return Funded45(S, policy=policy, r7legs=legs, **kw)


def _pjob(a):
    name, k = a
    SB.PO.G["base_fk"] = {c: dict(v) for c, v in G["orig_base"].items()}
    SB.PO.set_variant(SB.BASE)
    if name != "as now":
        for c in TYPES:
            SB.PO.G["base_fk"][c]["r45"] = "one" if name == "check: policy k = 1 everywhere" else name
            SB.PO.G["base_fk"][c]["r45type"] = c
        SB.PO.set_variant(SB.BASE)
    SB.G.update(size=25, cash=0.0)
    row = F8.run_big(("his order", k))
    row.update(way="ladder (your plan now)", start_size=25, start_cash=0.0, variant=SB.BASE, policy=name)
    return row


def main(fd, out):
    os.makedirs(out, exist_ok=True)
    SB.PO.X.init(fd, SLIP)
    F8.PS._init("fut", fd)
    F8.FundedAccount = make_fa
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    SB.PO.G["slip"] = SLIP
    SB.PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    G["orig_base"] = {c: dict(v) for c, v in SB.PO.G["base_fk"].items()}
    S = F8.PS._S["S"]
    SB.PO.set_variant(SB.BASE)
    lines = []
    days = [int(d) for d in S.days if DES[0] <= str(np.datetime64(int(d), "D")) <= DES[1]]
    G["policies"] = {nm: {} for nm in OBJ}
    for c in TYPES:
        fk = dict(F8.CFG[c]["fk"])
        legs = fk.pop("r7legs")
        fa = X.Funded7(S, r7legs=legs, **fk)
        spec = Spec(fa)
        xs = np.array([day_result(fa, d, 1.0) for d in days])
        offs_all = np.round(xs / spec.g)
        u, cnt = np.unique(offs_all, return_counts=True)
        offs, probs = u.astype(float), cnt / cnt.sum()
        lines.append(f"{c}: {len(xs)} design sessions, base day result mean ${xs.mean():.0f}, sd ${xs.std():.0f}; grid ${spec.g:.0f}, "
                     f"{spec.NP} profit bins, trail locks at ${spec.L:,.0f}; payouts {('unlimited' if spec.stationary_post else spec.max_pay)}")
        for nm, (gamma, T) in OBJ.items():
            Vpre, Vpost, Ppre, Ppost = solve(spec, offs, probs, gamma, T)
            G["policies"][nm][c] = (spec, Ppre, Ppost, T)
            i0 = int(round((0 - spec.pmin) / spec.g))
            t0 = 0
            mix = np.bincount(Ppre[t0, i0:i0 + int(1000 * spec.m / spec.g), 0, :].ravel(), minlength=len(KS)) if True else None
            lines.append(f"  {nm}: value of a fresh account ${Vpre[i0, 0, 0]:,.0f}; sizes chosen near the start "
                         f"(k 0/0.5/1/1.5/2): {'/'.join(str(int(x)) for x in mix)}")
        # check: the programme on a small version of this type against plain Python
        if c == "L25f":
            import copy
            sm = copy.copy(spec)
            sm.g = 250.0
            sm.pmin = -sm.mll
            sm.pmax = 3.0 * sm.paycap
            sm.NP = int(round((sm.pmax - sm.pmin) / sm.g)) + 1
            sm.NPK = int(math.ceil(sm.L / sm.g))
            o2 = np.round(xs / sm.g)
            u2, c2 = np.unique(o2, return_counts=True)
            V1 = _solve_fixed(sm, u2.astype(float), c2 / c2.sum(), 0.99, 6)
            V2 = py_value_iteration(sm, u2.astype(float), c2 / c2.sum(), 0.99, 6)
            mx = max(abs(V1[i, j, q] - V2[(i, j, q)]) for (i, j, q) in V2)
            assert mx < 1e-9, mx
            lines.append(f"check: the programme on a small grid equals a separately written plain-Python value iteration "
                         f"(largest difference {mx:.1e})")
    print("\n".join(lines), flush=True)
    starts = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)
    names = ["as now", "check: policy k = 1 everywhere"] + list(OBJ)
    with get_context("fork").Pool(4) as p:
        rows = p.map(_pjob, [(nm, k) for nm in names for k in starts], chunksize=4)
    here = os.path.dirname(os.path.abspath(__file__))
    ref = {r["start"]: r for r in csv.DictReader(gzip.open(os.path.join(
        here, "results_mnq_dec2", "results_startbig", "runs_slip0.75.csv.gz"), "rt")) if r["way"] == "ladder (your plan now)"}
    for chk in names[:2]:
        bad = sum(1 for r in rows if r["policy"] == chk for c, vb in ref[r["start"]].items() if c != "policy"
                  and not ((str(r.get(c, "")) == vb) or (vb != "" and r.get(c, "") != "" and abs(float(r[c]) - float(vb)) < 1e-6)))
        assert bad == 0, f"{chk}: {bad} cells differ from startbig.py"
    lines.append("check: the plan as now, and the policy account with k = 1 everywhere, equal startbig.py's ladder in every column")
    f = lambda R, c: np.array([float(r[c]) for r in R])  # noqa: E731
    key = lambda r: r["start"]  # noqa: E731
    base = sorted([r for r in rows if r["policy"] == "as now"], key=key)
    made0 = f(base, "made_36") - f(base, "own_36")
    broke0 = 100 * np.mean(f(base, "broke_restarts") > 0)
    half = len(base) // 2 + 1
    lines.append(f"as now: 3 years typical ${np.median(made0):,.0f}; broke {broke0:.1f}%")
    passed = []
    for nm in OBJ:
        R = sorted([r for r in rows if r["policy"] == nm], key=key)
        made = f(R, "made_36") - f(R, "own_36")
        d = made - made0
        br = 100 * np.mean(f(R, "broke_restarts") > 0)
        h1, h2 = float(np.median(d[:half])), float(np.median(d[half:]))
        ok = (d > 0).sum() >= len(d) / 2 and np.median(d) >= 0 and br <= broke0 + 0.5 and h1 >= 0 and h2 >= 0
        if ok:
            passed.append((nm, float(np.median(d))))
        lines.append(f"  {nm}: typical ${np.median(made):,.0f}; more in {int((d > 0).sum())} of {len(d)}, median {np.median(d):+,.0f} "
                     f"(halves {h1:+,.0f} / {h2:+,.0f}); broke {br:.1f}%; year 1 ${np.median(f(R, 'made_12') - f(R, 'own_12')):,.0f} "
                     f"-> {'PASSES' if ok else 'fails'}")
    lines.append("decision: " + (f"{max(passed, key=lambda x: x[1])[0]} is proposed" if passed else "no policy passes; the plan stays as it is"))
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines[-(len(OBJ) + 4):]), flush=True)


def _solve_fixed(spec, offs, probs, gamma, iters):
    """The numba programme run for a fixed number of discounted sweeps (for the plain-Python check)."""
    maxp = max(spec.max_pay, 2)
    Vpre = np.zeros((spec.NP, spec.NPK + 1, 6))
    Vpost = np.zeros((spec.NP, 6, maxp))
    for _ in range(iters):
        Vpre, Vpost, _, _ = _solve(spec.NP, spec.NPK, spec.g, spec.pmin, spec.mll, spec.lock, spec.lock_after, spec.qday,
                                   spec.paycap, spec.pay_min, spec.max_pay if not spec.stationary_post else 2,
                                   spec.stationary_post, spec.abandon, offs, probs, KS, gamma, 1, Vpre, Vpost)
    return Vpre


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
