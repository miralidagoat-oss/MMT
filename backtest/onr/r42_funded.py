#!/usr/bin/env python3
"""Round 42 (PREREG_R42.md): changes to how the plan's funded accounts trade and withdraw, one at a time, in your plan.

usage: ONR_OD_K=0.05 python3 -I r42_funded.py MNQ_DIR OUT_DIR
Your plan = startbig.py's ladder (205 starts, 36 months). Each change is written into the funded configs' base settings
(plan_orb.G["base_fk"]) so it survives the plan's Topstep 150K step, where the ORB is switched on (plan_orb._step_hook).
"""
import csv
import gzip
import math
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import r7_accounts as X  # noqa: E402
import startbig as SB  # noqa: E402

F8 = SB.F8
SLIP = 0.75 * 0.25
ALL = ("L25f", "L50f", "L150f", "T25", "T50n", "T150n")
LUCID = ("L25f", "L50f", "L150f")
CHANGES = {"A 25% smaller": ("scale", 0.75), "B 25% bigger": ("scale", 1.25), "C smaller near the floor": ("cf", 0.5),
           "D minimum payouts": ("paymin", None), "E add the noise-area leg": ("leg", "F3"), "F add the ORB leg": ("leg", "F1")}
G = {}


class Funded42(X.Funded7):
    """X.Funded7.step line for line, plus round 3's cushion rule (day budget at most cf x cushion, contracts scaled by
    min(1, cf x cushion / day budget), at least 1). cf None = X.Funded7 exactly."""

    def __init__(self, S, cf=None, **kw):
        super().__init__(S, **kw)
        self.cf = cf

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
        room = min(self.day_budget * m, cushion - 10.0 * m)
        used = day = 0.0
        adr = r["adr"]
        half = self.improved and A.is_half(d)
        if not np.isnan(adr):
            n = A.funded_size(adr, self.adr_ref * m, nmax=self.R["fundmax"])
            if self.cf is not None:
                g = min(1.0, self.cf * cushion / (self.day_budget * m))
                n = max(1, int(math.floor(n * g + 0.5)))
                room = min(room, self.cf * cushion)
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
    cf = kw.pop("r42cf", None)
    if cf is None:
        return SB.PO.FA(S, **kw)
    legs = kw.pop("r7legs")
    return Funded42(S, cf=(None if cf == "off" else cf), r7legs=legs, **kw)


def _pjob(a):
    name, scope, k = a
    SB.PO.G["base_fk"] = {c: dict(v) for c, v in G["orig_base"].items()}
    SB.PO.ORB = G["orig_orb"]
    cfgs = ALL if scope == "every funded account" else LUCID
    kind, val = CHANGES.get(name, (None, None))
    if name == "check: the cushion class with its rule off":
        kind, val, cfgs = "cfoff", None, ALL
    for c in cfgs:
        b = SB.PO.G["base_fk"][c]
        if kind == "scale":
            b["adr_ref"] = b["adr_ref"] * val
            b["day_budget"] = b.get("day_budget", 600.0) * val
        elif kind == "cf":
            b["r42cf"] = val
        elif kind == "cfoff":
            b["r42cf"] = "off"
        elif kind == "paymin":
            b["payout_max"] = False
    SB.PO.set_variant(SB.BASE)
    if kind == "leg":
        for c in cfgs:
            fk = F8.CFG[c]["fk"]
            if val not in fk["r7legs"]:
                F8.CFG[c]["fk"] = dict(fk, r7legs=tuple(fk["r7legs"]) + (val,))
        if any(c in SB.PO.T_ORB for c in cfgs) and val not in G["orig_orb"]:
            SB.PO.ORB = tuple(G["orig_orb"]) + (val,)        # the Topstep 150K step keeps the added leg
    SB.G.update(size=25, cash=0.0)
    row = F8.run_big(("his order", k))
    row.update(way="ladder (your plan now)", start_size=25, start_cash=0.0, variant=SB.BASE, change=name, scope=scope)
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
    G["orig_orb"] = tuple(SB.PO.ORB)
    S = F8.PS._S["S"]
    starts = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)
    jobs = [("as now", "-", k) for k in starts] + [("check: the cushion class with its rule off", "-", k) for k in starts]
    jobs += [(nm, sc, k) for nm in CHANGES for sc in ("every funded account", "Lucid only") for k in starts]
    with get_context("fork").Pool(4) as p:
        rows = p.map(_pjob, jobs, chunksize=4)
    here = os.path.dirname(os.path.abspath(__file__))
    ref = {r["start"]: r for r in csv.DictReader(gzip.open(os.path.join(
        here, "results_mnq_dec2", "results_startbig", "runs_slip0.75.csv.gz"), "rt")) if r["way"] == "ladder (your plan now)"}
    for chk in ("as now", "check: the cushion class with its rule off"):
        bad = sum(1 for r in rows if r["change"] == chk for c, vb in ref[r["start"]].items() if c not in ("change", "scope")
                  and not ((str(r.get(c, "")) == vb) or (vb != "" and r.get(c, "") != "" and abs(float(r[c]) - float(vb)) < 1e-6)))
        assert bad == 0, f"{chk}: {bad} cells differ from startbig.py"
    f = lambda R, c: np.array([float(r[c]) for r in R])  # noqa: E731
    key = lambda r: r["start"]  # noqa: E731
    base = sorted([r for r in rows if r["change"] == "as now"], key=key)
    made0 = f(base, "made_36") - f(base, "own_36")
    broke0 = 100 * np.mean(f(base, "broke_restarts") > 0)
    half = len(base) // 2 + 1                                     # the first 103 starts and the last 102
    lines = ["check: the plan as now, and the cushion class with its rule off, equal startbig.py's ladder in every column",
             f"as now: 3 years typical ${np.median(made0):,.0f}; broke {broke0:.1f}%; year 1 "
             f"${np.median(f(base, 'made_12') - f(base, 'own_12')):,.0f}"]
    passed = []
    with open(os.path.join(out, "summary.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["change", "scope", "typical_3y", "more_in", "median_gain", "broke_pct", "year1", "median_gain_first_half",
                    "median_gain_second_half", "passes"])
        for nm in CHANGES:
            for sc in ("every funded account", "Lucid only"):
                R = sorted([r for r in rows if r["change"] == nm and r["scope"] == sc], key=key)
                made = f(R, "made_36") - f(R, "own_36")
                d = made - made0
                br = 100 * np.mean(f(R, "broke_restarts") > 0)
                h1, h2 = float(np.median(d[:half])), float(np.median(d[half:]))
                ok = (d > 0).sum() >= len(d) / 2 and np.median(d) >= 0 and br <= broke0 + 0.5 and h1 >= 0 and h2 >= 0
                if sc == "every funded account" and ok:
                    passed.append((nm, float(np.median(d))))
                lines.append(f"  {nm} ({sc}): typical ${np.median(made):,.0f}; more in {int((d > 0).sum())} of {len(d)}, median "
                             f"{np.median(d):+,.0f} (halves {h1:+,.0f} / {h2:+,.0f}); broke {br:.1f}%; year 1 "
                             f"${np.median(f(R, 'made_12') - f(R, 'own_12')):,.0f}"
                             + (f" -> {'PASSES' if ok else 'fails'}" if sc == "every funded account" else " (information)"))
                w.writerow([nm, sc, round(float(np.median(made)), 0), int((d > 0).sum()), round(float(np.median(d)), 0), round(br, 1),
                            round(float(np.median(f(R, 'made_12') - f(R, 'own_12'))), 0), round(h1, 0), round(h2, 0), ok])
    lines.append("passing: " + (", ".join(f"{n} ({g:+,.0f})" for n, g in sorted(passed, key=lambda x: -x[1])) if passed else "none"))
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
