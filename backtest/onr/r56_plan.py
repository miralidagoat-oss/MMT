#!/usr/bin/env python3
"""Round 56 (PREREG_R56.md), step 2: the overnight trade by its signal's strength in every funded account of your plan.

usage: ONR_OD_K=0.05 python3 -I r56_plan.py MNQ_DIR STEP1_DIR OUT_DIR     (MNQ_DIR: data_es; STEP1_DIR holds cuts.json)
Your plan = startbig.py's ladder (205 starts, 36 months), set up as round 42 did (r42_funded.py). The change is written
into the funded configs' base settings (plan_orb.G["base_fk"]) so it survives the plan's Topstep 150K step.
  V1  the overnight trade is skipped when |score| is in the weak third
  V2  the overnight trade's contracts are 0.5x in the weak third, 1x in the middle and 1.5x in the strong third: rounded,
      at least 1, at most the account's maximum, and within the day's risk room (a strong trade that does not fit at
      1.5x takes the most contracts that fit, never fewer than the plan's own size; when that does not fit either it is
      skipped, as now)
The thirds' cut points come from step 1 (cuts.json: the overnight trades of CFD 2011-16 and NQ 2017-19). Evaluations are
unchanged. Decision: plan rule 3 against the plan as now.
"""
import csv
import gzip
import json
import math
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import r42_funded as R42  # noqa: E402
import r7_accounts as X  # noqa: E402
import startbig as SB  # noqa: E402

F8 = SB.F8
SLIP = R42.SLIP
ALL = R42.ALL
VERSIONS = ("V1 skip the weak third", "V2 0.5x / 1x / 1.5x")
G = {}


class Funded56(X.Funded7):
    """X.Funded7.step line for line (as r42_funded.Funded42 with its cushion rule off), the overnight trade's contracts
    set by its |score| third. r56 None = X.Funded7 exactly."""

    def __init__(self, S, r56=None, **kw):
        super().__init__(S, **kw)
        self.r56 = r56
        self.log = []

    def on_contracts(self, d, n, rk1, room_left):
        """the overnight trade's contracts on session d (0 = skipped) when the plan's own size is n"""
        if self.r56 is None:
            return n if n * rk1 <= room_left else 0
        ver, c1, c2 = self.r56
        st = abs(self.S.S[d]["score"])
        if st <= c1:
            k = 0 if ver.startswith("V1") else max(1, int(math.floor(0.5 * n + 0.5)))
        elif st <= c2 or ver.startswith("V1"):
            k = n
        else:
            k = min(max(1, int(math.floor(1.5 * n + 0.5))), self.R["fundmax"])
            while k > n and k * rk1 > room_left:          # the most contracts that fit, never fewer than the plan's n
                k -= 1
        return k if k * rk1 <= room_left else 0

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
            lg = X.G["legs"][int(d)]
            if "on" in self.r7legs:
                side = S.on_side(d) if self.thr is None else S.on_side(d, self.thr)
                rk1 = self.on_stop * adr * A.PV
                if side != 0 and not (self.on_long_only and side < 0):
                    k = self.on_contracts(d, n, rk1, room - used)
                    if k > 0:
                        day += k * lg["on"][side]
                        used += rk1 * k
                        if self.r56 is not None:
                            self.log.append((int(d), n, k))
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


LOGS = []


def make_fa(S, **kw):
    if "r56" not in kw:
        return SB.PO.FA(S, **kw)
    v = kw.pop("r56")
    legs = kw.pop("r7legs")
    fa = Funded56(S, r56=(None if v == "off" else v), r7legs=legs, **kw)
    LOGS.append(fa.log)
    return fa


def _pjob(a):
    name, k = a
    SB.PO.G["base_fk"] = {c: dict(v) for c, v in G["orig_base"].items()}
    SB.PO.ORB = G["orig_orb"]
    if name != "as now":
        val = "off" if name.startswith("check") else (name, G["cuts"][0], G["cuts"][1])
        for c in ALL:
            SB.PO.G["base_fk"][c]["r56"] = val
    SB.PO.set_variant(SB.BASE)
    SB.G.update(size=25, cash=0.0)
    del LOGS[:]
    row = F8.run_big(("his order", k))
    row.update(way="ladder (your plan now)", start_size=25, start_cash=0.0, variant=SB.BASE, change=name)
    trades = [x for lg in LOGS for x in lg]
    row["r56_trades"] = len(trades)
    row["r56_contracts_plan"] = sum(x[1] for x in trades)
    row["r56_contracts_taken"] = sum(x[2] for x in trades)
    return row


def plain_on_contracts(ver, c1, c2, st, n, rk1, room_left, nmax):
    """the version's rule written again: weak / middle / strong third -> contracts, inside the room"""
    third = 0 if st <= c1 else (1 if st <= c2 else 2)
    if ver.startswith("V1"):
        want = 0 if third == 0 else n
    else:
        want = [max(1, round(0.5 * n + 1e-12)) if n % 2 == 0 else max(1, (n + 1) // 2), n,
                min(nmax, (3 * n + 1) // 2)][third]
    if third == 2 and not ver.startswith("V1"):
        want = next((c for c in range(want, n - 1, -1) if c * rk1 <= room_left), n)
    return want if want * rk1 <= room_left else 0


def main(fd, step1, out):
    os.makedirs(out, exist_ok=True)
    cuts = json.load(open(os.path.join(step1, "cuts.json")))
    assert "overnight" in cuts, "step 1 passed no overnight leg: no step 2"
    G["cuts"] = cuts["overnight"]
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
    # the rule written again, on every (n, room) case a funded account meets, for every overnight trade's |score|
    c1, c2 = G["cuts"]
    fa = Funded56.__new__(Funded56)
    fa.S, fa.R = S, {"fundmax": 0}
    n_rule = 0
    for ver in VERSIONS:
        fa.r56 = (ver, c1, c2)
        for d in S.days.tolist():
            if S.on_side(d) == 0:
                continue
            st = abs(S.S[d]["score"])
            for nmax in (10, 20, 40):
                fa.R["fundmax"] = nmax
                for n in range(1, nmax + 1):
                    for room in (0.0, 0.7, 1.0, 1.4, 1.5, 1.6, 2.0, 2.5):
                        rl = room * n * 100.0
                        assert fa.on_contracts(d, n, 100.0, rl) == plain_on_contracts(ver, c1, c2, st, n, 100.0, rl, nmax), \
                            (ver, d, n, room, nmax)
                        n_rule += 1
    starts = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)
    jobs = [("as now", k) for k in starts] + [("check: the rule off", k) for k in starts]
    jobs += [(v, k) for v in VERSIONS for k in starts]
    with get_context("fork").Pool(4) as p:
        rows = p.map(_pjob, jobs, chunksize=4)
    here = os.path.dirname(os.path.abspath(__file__))
    ref = {r["start"]: r for r in csv.DictReader(gzip.open(os.path.join(
        here, "results_mnq_dec2", "results_startbig", "runs_slip0.75.csv.gz"), "rt")) if r["way"] == "ladder (your plan now)"}
    for chk in ("as now", "check: the rule off"):
        bad = sum(1 for r in rows if r["change"] == chk for c, vb in ref[r["start"]].items() if c not in ("change",)
                  and not ((str(r.get(c, "")) == vb) or (vb != "" and r.get(c, "") != "" and abs(float(r[c]) - float(vb)) < 1e-6)))
        assert bad == 0, f"{chk}: {bad} cells differ from startbig.py"
    f = lambda R, c: np.array([float(r[c]) for r in R])  # noqa: E731
    key = lambda r: r["start"]  # noqa: E731
    base = sorted([r for r in rows if r["change"] == "as now"], key=key)
    made0 = f(base, "made_36") - f(base, "own_36")
    broke0 = 100 * np.mean(f(base, "broke_restarts") > 0)
    half = len(base) // 2 + 1                                     # the first 103 starts and the last 102
    lines = ["Round 56, step 2 (PREREG_R56.md): the overnight trade by its |score| third in every funded account of your plan",
             f"cut points (step 1, CFD 2011-16 + NQ 2017-19): weak <= {c1:.4f} < middle <= {c2:.4f} < strong",
             f"check: the versions' contract rule written again agrees on {n_rule:,} cases (every overnight trade's |score| x "
             f"every plan size x 8 room levels x 3 account maximums)",
             "check: the plan as now, and the new account class with its rule off, equal startbig.py's ladder in every column",
             f"as now: 3 years typical ${np.median(made0):,.0f}; broke {broke0:.1f}%; year 1 "
             f"${np.median(f(base, 'made_12') - f(base, 'own_12')):,.0f}"]
    passed = []
    with open(os.path.join(out, "summary.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["version", "typical_3y", "more_in", "median_gain", "broke_pct", "year1", "median_gain_first_half",
                    "median_gain_second_half", "overnight_trades", "contracts_plan", "contracts_taken", "passes"])
        for nm in VERSIONS:
            R = sorted([r for r in rows if r["change"] == nm], key=key)
            made = f(R, "made_36") - f(R, "own_36")
            d = made - made0
            br = 100 * np.mean(f(R, "broke_restarts") > 0)
            h1, h2 = float(np.median(d[:half])), float(np.median(d[half:]))
            ok = (d > 0).sum() >= len(d) / 2 and np.median(d) >= 0 and br <= broke0 + 0.5 and h1 >= 0 and h2 >= 0
            if ok:
                passed.append((nm, float(np.median(made))))
            ntr, cp, ct = (int(f(R, c).sum()) for c in ("r56_trades", "r56_contracts_plan", "r56_contracts_taken"))
            lines.append(f"  {nm}: typical ${np.median(made):,.0f}; more in {int((d > 0).sum())} of {len(d)}, median "
                         f"{np.median(d):+,.0f} (halves {h1:+,.0f} / {h2:+,.0f}); broke {br:.1f}%; year 1 "
                         f"${np.median(f(R, 'made_12') - f(R, 'own_12')):,.0f}; overnight trades taken {ntr:,} "
                         f"(contracts {ct:,} vs the plan's {cp:,}) -> {'PASSES' if ok else 'fails'}")
            w.writerow([nm, round(float(np.median(made)), 0), int((d > 0).sum()), round(float(np.median(d)), 0), round(br, 1),
                        round(float(np.median(f(R, 'made_12') - f(R, 'own_12'))), 0), round(h1, 0), round(h2, 0), ntr, cp, ct, ok])
    best = max(passed, key=lambda x: x[1])[0] if passed else None
    lines.append("decision, step 2: " + (f"{best} is adopted (passes with the higher typical result)" if best else
                                         "neither version passes plan rule 3 -> the overnight trade stays as it is"))
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    with gzip.open(os.path.join(out, "runs.csv.gz"), "wt", newline="") as fh:
        cols = list(rows[0].keys())
        w = csv.DictWriter(fh, fieldnames=cols, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
