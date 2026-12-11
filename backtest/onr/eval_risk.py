#!/usr/bin/env python3
"""Smaller evaluation trades so an evaluation is not over in 4 sessions (asked Dec 11 2026: "results once a week is hard
to do when your eval is blown in 4 trading days").

usage: ONR_OD_K=0.05 python3 -I eval_risk.py FUT_DATA_DIR OUT_DIR [SLIP_TICKS [lucid_only]]   (SLIP_TICKS default 0.75)
       lucid_only: the follow-up written after the first results, risk_k on Lucid evaluations only

The evaluation's bracket risks up to $600 (x max loss / $1,000) to make up to 40% of the target ($500 at Lucid 25K),
so two losses end a Lucid 25K evaluation. account.EvalAccount's risk_k scales both caps (round 3's hypothesis C,
rejected then on the CFD: pass rate up, time to pass about 3x). Fixed before any result: risk_k 1.0 (as now), 0.75 and
0.5, on every evaluation (Lucid and Topstep) of your plan.
1. Lucid 25K evaluations (40% rule) started on every session of FUT_DATA_DIR: passed, sessions to pass and to fail,
   the share over within 5 sessions, losing trades before a fail.
2. Your plan (startbig.py's ladder, 205 starts, 36 months) with each risk_k: 3 years, year 1, broke, pocket, first
   payout, and start by start against risk_k 1.0 (sign-flip permutation p, 10,000 draws).
Writes OUT_DIR/plan_slip{T}.csv.gz and OUT_DIR/summary_slip{T}.txt.
Check (stops on failure): with risk_k 1.0 every plan run equals startbig.py's ladder in every shared column.
"""
import csv
import gzip
import io
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as ACC  # noqa: E402
import startbig as SB  # noqa: E402

F8 = SB.F8
KS = (1.0, 0.75, 0.5)


LUCID = ("L25f", "L50a", "L50f", "L150f")


def set_risk(k, only=None):
    for c in SB.PO.FUNDED:
        if only is None or c in only:
            F8.CFG[c]["ek"] = dict(F8.CFG[c]["ek"], risk_k=k)


def plan_job(a):
    rk, k0 = a[0], a[1]
    only = a[2] if len(a) > 2 else None
    SB.PO.set_variant(SB.BASE)
    set_risk(rk, only)
    SB.G.update(size=25, cash=0.0)
    row = F8.run_big(("his order", k0))
    row.update(way="ladder (your plan now)", start_size=25, start_cash=0.0, variant=SB.BASE, risk_k=rk)
    return row


def eval_job(a):
    rk, k0 = a
    SB.PO.set_variant(SB.BASE)
    S = F8.PS._S["S"]
    e = ACC.EvalAccount(S, **dict(F8.CFG["L25f"]["ek"], risk_k=rk))
    losses, n = 0, 0
    for k in range(k0, len(S.days)):
        p0, t0 = e.pnl, e.trades
        res = e.step(S.days[k])
        n += 1
        losses += (e.trades > t0) and (e.pnl < p0)
        if res is not None:
            return rk, k0, ("pass" if res == "pass" else "fail"), n, losses
    return rk, k0, "open", n, losses


def main(fd, out, slip_ticks=0.75):
    slip = 0.25 * slip_ticks
    SB.PO.X.init(fd, slip)
    F8.PS._init("fut", fd)
    F8.FundedAccount = SB.PO.FA
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    SB.PO.G["slip"] = slip
    SB.PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    S = F8.PS._S["S"]
    ks = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)
    k_first = ks[0]
    with get_context("fork").Pool(4) as p:
        ev = p.map(eval_job, [(rk, k) for rk in KS for k in range(k_first, len(S.days))], chunksize=32)
        rows = p.map(plan_job, [(rk, k) for rk in KS for k in ks], chunksize=4)
    tag = f"{slip_ticks:g}"
    here = os.path.dirname(os.path.abspath(__file__))
    ref = {r["start"]: r for r in csv.DictReader(gzip.open(os.path.join(
        here, "results_mnq_dec2", "results_startbig", f"runs_slip{tag}.csv.gz"), "rt")) if r["way"] == "ladder (your plan now)"}
    bad = 0
    for r in rows:
        if r["risk_k"] != 1.0:
            continue
        for c, vb in ref[r["start"]].items():
            va = r.get(c, "")
            if not ((str(va) == vb) or (vb != "" and va != "" and abs(float(va) - float(vb)) < 1e-6)):
                bad += 1
    assert bad == 0, f"{bad} cells differ from startbig.py"
    lines = [f"check: with risk_k 1.0 all {sum(r['risk_k'] == 1.0 for r in rows)} plan runs equal startbig.py's ladder"]
    for rk in KS:
        E = [x for x in ev if x[0] == rk and x[2] != "open"]
        ps = [x for x in E if x[2] == "pass"]
        fs = [x for x in E if x[2] == "fail"]
        lines.append(f"Lucid 25K evaluations, risk x{rk:g}: {len(E)} finished from {str(np.datetime64(int(S.days[k_first]), 'D'))}; passed "
                     f"{100 * len(ps) / len(E):.1f}%; sessions to pass {np.median([x[3] for x in ps]):.0f} typical, to fail "
                     f"{np.median([x[3] for x in fs]):.0f}; over within 5 sessions {100 * np.mean([x[3] <= 5 for x in E]):.1f}%; "
                     f"losing trades before a fail {np.median([x[4] for x in fs]):.0f} typical; evaluations per pass {len(E) / len(ps):.2f}")
    base = {r["start"]: r for r in rows if r["risk_k"] == 1.0}
    rng = np.random.default_rng(9)
    for rk in KS:
        R = [r for r in rows if r["risk_k"] == rk]
        m3 = np.array([float(r["made_36"]) - float(r["own_36"]) for r in R])
        y1 = np.array([float(r["made_12"]) - float(r["own_12"]) for r in R])
        d = np.array([(float(r["made_36"]) - float(r["own_36"])) - (float(base[r["start"]]["made_36"]) - float(base[r["start"]]["own_36"]))
                      for r in R])
        line = (f"plan, risk x{rk:g}: 3 years typical ${np.median(m3):,.0f} (1 in 10 below ${np.percentile(m3, 10):,.0f}); year 1 "
                f"${np.median(y1):,.0f}; broke {100 * np.mean([r['broke_restarts'] > 0 for r in R]):.1f}%; pocket typical "
                f"${np.median([float(r['own_money']) for r in R]):,.0f} (most ${max(float(r['own_money']) for r in R):,.0f}); first payout "
                f"month {np.median([float(r['first_payout_month']) for r in R if r['first_payout_month'] != '']):.1f}")
        if rk != 1.0:
            flips = [np.mean(d * rng.choice([-1, 1], len(d))) for _ in range(10000)]
            p = (sum(abs(x) >= abs(d.mean()) for x in flips) + 1) / 10001
            line += f"; against x1: more in {int((d > 0).sum())} of {len(d)}, average {d.mean():+,.0f} (p {p:.3f}), median {np.median(d):+,.0f}"
        lines.append(line)
    os.makedirs(out, exist_ok=True)
    cols = list(rows[0])
    for r in rows:
        cols += [c for c in r if c not in cols]
    with gzip.GzipFile(os.path.join(out, f"plan_slip{tag}.csv.gz"), "wb", mtime=0) as gz:
        tx = io.TextIOWrapper(gz, newline="")
        w = csv.DictWriter(tx, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        tx.flush()
        tx.detach()
    open(os.path.join(out, f"summary_slip{tag}.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


def lucid_only(fd, out, slip_ticks=0.75):
    """Follow-up written after the results above (so not pre-registered): risk_k 0.75 and 0.5 on Lucid's evaluations
    only (one-time fee), Topstep's Combines (a monthly fee while open) as now."""
    slip = 0.25 * slip_ticks
    SB.PO.X.init(fd, slip)
    F8.PS._init("fut", fd)
    F8.FundedAccount = SB.PO.FA
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    SB.PO.G["slip"] = slip
    SB.PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    S = F8.PS._S["S"]
    ks = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)
    with get_context("fork").Pool(4) as p:
        rows = p.map(plan_job, [(rk, k, LUCID) for rk in (0.75, 0.5) for k in ks], chunksize=4)
    tag = f"{slip_ticks:g}"
    here = os.path.dirname(os.path.abspath(__file__))
    ref = {r["start"]: r for r in csv.DictReader(gzip.open(os.path.join(
        here, "results_mnq_dec2", "results_startbig", f"runs_slip{tag}.csv.gz"), "rt")) if r["way"] == "ladder (your plan now)"}
    rng = np.random.default_rng(13)
    lines = []
    for rk in (0.75, 0.5):
        R = [r for r in rows if r["risk_k"] == rk]
        m3 = np.array([float(r["made_36"]) - float(r["own_36"]) for r in R])
        y1 = np.array([float(r["made_12"]) - float(r["own_12"]) for r in R])
        d = m3 - np.array([float(ref[r["start"]]["made_36"]) - float(ref[r["start"]]["own_36"]) for r in R])
        flips = [np.mean(d * rng.choice([-1, 1], len(d))) for _ in range(10000)]
        p = (sum(abs(x) >= abs(d.mean()) for x in flips) + 1) / 10001
        lines.append(f"plan, Lucid evaluations only at risk x{rk:g}: 3 years typical ${np.median(m3):,.0f} (1 in 10 below "
                     f"${np.percentile(m3, 10):,.0f}); year 1 ${np.median(y1):,.0f}; broke {100 * np.mean([r['broke_restarts'] > 0 for r in R]):.1f}%; "
                     f"pocket typical ${np.median([float(r['own_money']) for r in R]):,.0f} (most ${max(float(r['own_money']) for r in R):,.0f}); "
                     f"first payout month {np.median([float(r['first_payout_month']) for r in R if r['first_payout_month'] != '']):.1f}; "
                     f"against x1: more in {int((d > 0).sum())} of {len(d)}, average {d.mean():+,.0f} (p {p:.3f}), median {np.median(d):+,.0f}")
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, f"summary_lucid_only_slip{tag}.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 4 and sys.argv[4] == "lucid_only":
        lucid_only(sys.argv[1], sys.argv[2], float(sys.argv[3]))
    else:
        main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.75)
