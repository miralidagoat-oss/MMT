#!/usr/bin/env python3
"""What if an evaluation whose first trade is a full loss is given up at once and replaced? (asked Dec 15 2026: "what
happens if whenever you get a full loss eval you immediately replace it (im expecting less money just out of
curiosity)"). Information only: nothing in the plan changes from it.

usage: ONR_OD_K=0.05 python3 -I giveup_whatif.py MNQ_DIR NQ1719_DIR CFD5_DIR OUT_DIR
- The rule: when an evaluation's first trade loses its whole stop (97% of it or more: $600 at 25K, the size's stop
  elsewhere, Topstep 25K's $500), the evaluation is counted as failed after that session and its place is free.
- The race (Lucid 25K Flex, 0.75 tick, rounds 36-37's chained slots): pass rate, passes per 100 sessions and
  evaluations bought per pass, on the MNQ file's halves, NQ 2017-19 and CFD 2011-16.
- Your plan (startbig's ladder, 205 starts, 36 months) with the rule in every evaluation: replacements are bought by the
  plan's own buying rules (pace, cash and cushion), so "at once" means as soon as the plan would buy.
Checks: with the rule off the class equals account.run_eval on every start; the plan as now equals startbig's ladder in
every column.
"""
import csv
import gzip
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import be_test as BT  # noqa: E402
import engine as E  # noqa: E402
import r24_orb as R24  # noqa: E402
import r33_simple as R33  # noqa: E402

R7 = R33.R7
KW = R33.KW
G = R24.G
FIRST_CFD = "2011-01-03"


class GiveUp(A.EvalAccount):
    """account.EvalAccount, but counted as failed right after a first trade that lost its whole stop"""

    def __init__(self, S, giveup=False, **kw):
        super().__init__(S, **kw)
        self.giveup = giveup

    def step(self, d):
        t0, p0 = self.trades, self.pnl
        res = super().step(d)
        if self.giveup and res is None and t0 == 0 and self.trades == 1:
            m = self.R["mll"] / 1000.0
            sl = min(600.0 * m * self.risk_k, self.R["mll"] - 5.0 * m)      # the first trade's stop (cushion = max loss)
            if self.dll is not None:
                sl = min(sl, self.dll)
            if self.pnl - p0 <= -0.97 * sl:
                return "fail"
        return res


def run_one(S, k0, giveup):
    acct = GiveUp(S, giveup=giveup, **KW)
    for k in range(k0, len(S.days)):
        res = acct.step(S.days[k])
        if res == "dead":
            return "fail", k - 1, k - k0
        if res is not None:
            return res, k, k - k0 + 1
    return "open", len(S.days) - 1, len(S.days) - k0


def job(a):
    period, giveup = a
    S = G[period + "_S"]
    ks_ = R24.period_ks(S, period)
    res = {k: run_one(S, k, giveup) for k in ks_}
    if not giveup:
        for k in ks_:
            r = A.run_eval(S, k, **KW)
            assert (r["result"], r["k_end"]) == res[k][:2], (period, k)
    fin = [v for v in res.values() if v[0] != "open"]
    pas = sum(v[0] == "pass" for v in fin)
    tp = ts = te = 0
    for off in range(20):                                     # round 36's chain method, counting evaluations too
        s = start = ks_[0] + off
        last, p, ne = None, 0, 0
        while s in res and res[s][0] != "open":
            p += res[s][0] == "pass"
            ne += 1
            last = res[s][1]
            s = res[s][1] + 1
        if last is not None:
            tp, ts, te = tp + p, ts + last - start + 1, te + ne
    return dict(period=period, giveup=giveup, pr=100.0 * pas / len(fin), th=100.0 * tp / ts, epp=te / tp)


def make_eval(S, **kw):
    return GiveUp(S, giveup=G.get("plan_giveup", False), **kw)


def _pjob(a):
    import startbig as SB
    mode, k = a
    G["plan_giveup"] = mode == "give up a full-loss first trade"
    SB.PO.set_variant(SB.BASE)
    SB.G.update(size=25, cash=0.0)
    row = SB.F8.run_big(("his order", k))
    row.update(way="ladder (your plan now)", start_size=25, start_cash=0.0, variant=SB.BASE, mode=mode)
    return row


def plan(fd):
    import startbig as SB
    F8 = SB.F8
    SB.PO.X.init(fd, R24.SLIP)
    F8.PS._init("fut", fd)
    F8.FundedAccount = SB.PO.FA
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    SB.PO.G["slip"] = R24.SLIP
    SB.PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    F8.EvalAccount = make_eval
    S = F8.PS._S["S"]
    starts = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)
    modes = ("as now", "give up a full-loss first trade")
    with get_context("fork").Pool(4) as p:
        rows = p.map(_pjob, [(m, k) for m in modes for k in starts], chunksize=4)
    here = os.path.dirname(os.path.abspath(__file__))
    ref = {r["start"]: r for r in csv.DictReader(gzip.open(os.path.join(
        here, "results_mnq_dec2", "results_startbig", "runs_slip0.75.csv.gz"), "rt")) if r["way"] == "ladder (your plan now)"}
    bad = sum(1 for r in rows if r["mode"] == "as now" for c, vb in ref[r["start"]].items()
              if not ((str(r.get(c, "")) == vb) or (vb != "" and r.get(c, "") != "" and abs(float(r[c]) - float(vb)) < 1e-6)))
    assert bad == 0, f"{bad} cells differ from startbig.py"
    f = lambda R, c: np.array([float(r[c]) for r in R])  # noqa: E731
    R0 = sorted([r for r in rows if r["mode"] == modes[0]], key=lambda r: r["start"])
    R1 = sorted([r for r in rows if r["mode"] == modes[1]], key=lambda r: r["start"])
    m0, m1 = f(R0, "made_36") - f(R0, "own_36"), f(R1, "made_36") - f(R1, "own_36")
    d = m1 - m0
    half = len(d) // 2 + 1
    out = ["check: the plan as now equals startbig.py's ladder in every column (205 starts)"]
    for nm, R, m in ((modes[0], R0, m0), (modes[1], R1, m1)):
        out.append(f"  {nm}: 3 years typical ${np.median(m):,.0f}; broke {100 * np.mean(f(R, 'broke_restarts') > 0):.1f}%; year 1 "
                   f"${np.median(f(R, 'made_12') - f(R, 'own_12')):,.0f}; your own money in ${np.median(f(R, 'own_36')):,.0f} "
                   f"(typical); spent on evaluations ${np.median(f(R, 'evals_36')):,.0f} (typical); first payout month "
                   f"{np.median(f(R, 'first_payout_month')):.1f}")
    out.append(f"  give up vs as now, start by start: more in {int((d > 0).sum())} of {len(d)}; median {np.median(d):+,.0f} "
               f"(first / second half of the starts {np.median(d[:half]):+,.0f} / {np.median(d[half:]):+,.0f})")
    return out


def main(fd, fd_nq, fd_cfd, out):
    assert E.OD_K == 0.05
    os.makedirs(out, exist_ok=True)
    for period, dd in (("A", fd), ("NQ", fd_nq), ("CFD", fd_cfd)):
        D = R7.load(dd)
        k0 = BT.live_mask(D)[1]
        if period == "CFD":
            days = [str(np.datetime64(int(x), "D")) for x in D.S.days]
            k0 = max(k0, next(k for k, s in enumerate(days) if s >= FIRST_CFD))
        G[period + "_S"], G[period + "_k0"] = D.S, k0
    G["B_S"], G["B_k0"] = G["A_S"], G["A_k0"]
    with get_context("fork").Pool(4) as p:
        rows = p.map(job, [(per, g) for per in ("A", "B", "NQ", "CFD") for g in (False, True)], chunksize=1)
    by = {(r["period"], r["giveup"]): r for r in rows}
    names = {"A": "MNQ 2019-22", "B": "MNQ 2022-26", "NQ": "NQ 2017-19", "CFD": "CFD 2011-16"}
    L = ["What if an evaluation whose first trade is a full loss is given up at once and replaced (information only)", "",
         "check: with the rule off, every evaluation equals account.run_eval in all four periods",
         "The race, your Lucid 25K Flex evaluation (pass rate / passes per 100 sessions in a slot / evaluations bought per "
         "pass):"]
    for per in ("A", "B", "NQ", "CFD"):
        a, b = by[(per, False)], by[(per, True)]
        L.append(f"  {names[per]}: as now {a['pr']:.1f}% / {a['th']:.2f} / {a['epp']:.2f}; give up {b['pr']:.1f}% / "
                 f"{b['th']:.2f} / {b['epp']:.2f} (${50.30 * a['epp']:,.0f} -> ${50.30 * b['epp']:,.0f} of Lucid 25K "
                 f"evaluations a pass)")
    L.append("")
    L.append("Your plan (startbig's ladder, 205 starts, 36 months), the rule in every evaluation:")
    L += plan(fd)
    txt = "\n".join(L) + "\n"
    open(os.path.join(out, "giveup.txt"), "w").write(txt)
    print(txt, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:5])
