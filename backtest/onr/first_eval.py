#!/usr/bin/env python3
"""What the very first evaluation looked like in the plan's best runs (asked Dec 10 2026: "for our really good runs,
what did the very first eval look like").

usage: ONR_OD_K=0.05 python3 -I first_eval.py FUT_DATA_DIR OUT_DIR [SLIP_TICKS]       (SLIP_TICKS default 0.75)

Your plan as it is (startbig.py's ladder = plan_orb.py's "Lucid 50K 40% + ORB on Auto": 205 starts every 5 sessions
Dec 2019 - Nov 2023, 36 months, 30% tax) buys its first evaluation, a Lucid 25K on the 40% rule, on the start session.
For every start this replays that evaluation session by session (account.EvalAccount with the plan's settings and
slippage) until it passes or fails, and records each session: the leg that traded (the overnight trade or the 09:35
drive; none on a news night or with no signal), the result and the running total. The starts are ranked by the plan's
3 years after tax less the pocket (results_startbig/runs_slip{T}.csv.gz): the best 21 (top tenth), the worst 21 and
all 205 are compared, and whether the first evaluation passed is tested against the 3-year result (difference of
medians; permutation p, 10,000 draws).
Writes OUT_DIR/first_evals_slip{T}.csv (one row per start), OUT_DIR/first_eval_days_slip{T}.csv (every session of every
first evaluation) and OUT_DIR/summary_slip{T}.txt.
Check (stops on failure): the plan itself is run for every start with its evaluations recorded, and its first
evaluation's result, number of sessions and final P&L equal the replay in all 205 starts.
"""
import csv
import gzip
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as ACC  # noqa: E402
import startbig as SB  # noqa: E402

F8 = SB.F8
G = {}
REC = []


class RecEval(ACC.EvalAccount):
    """The plan's EvalAccount, recording the first one created in a run: every step's result and P&L."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.rec = REC if not REC else None
        if self.rec is not None:
            REC.append({"steps": 0, "res": None, "pnl": 0.0})

    def step(self, d):
        res = super().step(d)
        if self.rec is not None and self.rec[0]["res"] is None:
            self.rec[0]["steps"] += 1
            self.rec[0]["pnl"] = self.pnl
            if res is not None:
                self.rec[0]["res"] = res
        return res


def replay(k0):
    """The first evaluation of a start, session by session, on its own."""
    S = F8.PS._S["S"]
    e = ACC.EvalAccount(S, **F8.CFG["L25f"]["ek"])
    days, res, k = [], None, k0
    while res is None and k < len(S.days):
        d = S.days[k]
        p0, t0 = e.pnl, e.trades
        res = e.step(d)
        leg = ""
        if e.trades > t0:
            on = S.on_side(d)
            leg = "overnight" if (on != 0 and not ACC.news_night(d)) else "09:35 drive"
            side = on if leg == "overnight" else S.od_side(d)
            leg += " long" if side > 0 else " short"
        days.append(dict(session=len(days) + 1, date=str(np.datetime64(int(d), "D")), leg=leg or "no trade",
                         day_pnl=round(e.pnl - p0, 2), total=round(e.pnl, 2), result=res or ""))
        k += 1
    return res, days


def plan_job(k):
    SB.PO.set_variant(SB.BASE)
    SB.G.update(size=25, cash=0.0)
    REC.clear()
    row = F8.run_big(("his order", k))
    return row["start"], dict(REC[0])


def perm_p(x, flag, n=10000, seed=7):
    rng = np.random.default_rng(seed)
    obs = np.median(x[flag]) - np.median(x[~flag])
    c = 0
    for _ in range(n):
        f = rng.permutation(flag)
        c += abs(np.median(x[f]) - np.median(x[~f])) >= abs(obs)
    return obs, (c + 1) / (n + 1)


def main(fd, out, slip_ticks=0.75):
    slip = 0.25 * slip_ticks
    SB.PO.X.init(fd, slip)
    F8.PS._init("fut", fd)
    F8.FundedAccount = SB.PO.FA
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    SB.PO.G["slip"] = slip
    SB.PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    SB.PO.set_variant(SB.BASE)
    S = F8.PS._S["S"]
    ks = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)
    F8.EvalAccount = RecEval
    with get_context("fork").Pool(4) as p:
        plan = dict(p.map(plan_job, ks, chunksize=4))
    F8.EvalAccount = ACC.EvalAccount
    tag = f"{slip_ticks:g}"
    here = os.path.dirname(os.path.abspath(__file__))
    runs = {r["start"]: r for r in csv.DictReader(gzip.open(os.path.join(
        here, "results_mnq_dec2", "results_startbig", f"runs_slip{tag}.csv.gz"), "rt")) if r["way"] == "ladder (your plan now)"}
    rows, all_days = [], []
    for k in ks:
        start = str(np.datetime64(int(S.days[k]), "D"))
        res, days = replay(k)
        pr = plan[start]
        assert pr["res"] == res and pr["steps"] == len(days) and abs(pr["pnl"] - days[-1]["total"]) < 0.01, (start, pr, res, len(days))
        r = runs[start]
        made36 = float(r["made_36"]) - float(r["own_36"])
        trades = [x for x in days if x["leg"] != "no trade"]
        rows.append(dict(start=start, made_3y=round(made36), result=res, sessions=len(days), trades=len(trades),
                         wins=sum(x["day_pnl"] > 0 for x in trades), losses=sum(x["day_pnl"] < 0 for x in trades),
                         final_pnl=days[-1]["total"], lowest=round(min(0.0, min(x["total"] for x in days)), 2),
                         first_trade_pnl=trades[0]["day_pnl"] if trades else "",
                         first_payout_month=r["first_payout_month"], month_topstep_150k=r["month_topstep_150k"]))
        all_days += [dict(start=start, **x) for x in days]
    print(f"check: the plan's own first evaluation equals the replay (result, sessions, final P&L) in all {len(rows)} starts",
          flush=True)
    order = sorted(rows, key=lambda r: -r["made_3y"])
    for i, r in enumerate(order):
        r["rank"] = i + 1
    os.makedirs(out, exist_ok=True)
    SB.PO.write(os.path.join(out, f"first_evals_slip{tag}.csv"), sorted(rows, key=lambda r: r["start"]))
    SB.PO.write(os.path.join(out, f"first_eval_days_slip{tag}.csv"), all_days)
    lines = [f"First evaluation (Lucid 25K, 40% rule) of each of your plan's 205 starts, {slip_ticks:g} tick of slippage"]

    def group(name, R):
        x = np.array([r["made_3y"] for r in R])
        ps = [r for r in R if r["result"] == "pass"]
        fs = [r for r in R if r["result"] != "pass"]
        fl = [r["first_trade_pnl"] for r in R if r["first_trade_pnl"] != ""]
        lines.append(f"{name}: {len(R)} starts, 3 years typical ${np.median(x):,.0f}; first evaluation passed in {len(ps)} "
                     f"({100 * len(ps) / len(R):.0f}%), failed in {len(fs)}; sessions to pass {np.median([r['sessions'] for r in ps]) if ps else float('nan'):.0f} "
                     f"typical, to fail {np.median([r['sessions'] for r in fs]) if fs else float('nan'):.0f}; trades {np.median([r['trades'] for r in R]):.0f} "
                     f"typical; first trade won in {sum(v > 0 for v in fl)} of {len(fl)}; first payout month "
                     f"{np.median([float(r['first_payout_month']) for r in R if r['first_payout_month'] != '']):.1f} typical")
    group("Best 21 (top tenth)", order[:21])
    group("Middle", order[21:-21])
    group("Worst 21 (bottom tenth)", order[-21:])
    group("All 205", order)
    x = np.array([r["made_3y"] for r in rows], dtype=float)
    flag = np.array([r["result"] == "pass" for r in rows])
    obs, p = perm_p(x, flag)
    top = {r["start"] for r in order[:21]}
    lines.append(f"First evaluation passed: 3 years typical ${np.median(x[flag]):,.0f} ({int(flag.sum())} starts); failed: "
                 f"${np.median(x[~flag]):,.0f} ({int((~flag).sum())} starts); difference {obs:+,.0f}, permutation p {p:.3f}")
    lines.append(f"Of the best 21 runs, {sum(r['start'] in top and r['result'] != 'pass' for r in rows)} began with a first "
                 f"evaluation that failed")
    b = order[0]
    lines.append(f"The best run (start {b['start']}, ${b['made_3y']:,.0f} in 3 years): its first evaluation, session by session:")
    for x_ in [d for d in all_days if d["start"] == b["start"]]:
        lines.append(f"  {x_['session']:2d} {x_['date']} {x_['leg']:<20s} {x_['day_pnl']:>+9.2f}  total {x_['total']:>+9.2f} {x_['result']}")
    open(os.path.join(out, f"summary_slip{tag}.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.75)
