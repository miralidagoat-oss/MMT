#!/usr/bin/env python3
"""The pause rule (asked Nov 30 2026): hold off on buying new accounts during a losing stretch, judged by a rolling check
on how much the business is making. Tested on your slow start (plan_v27.py --skip's "keep (v2.7.2)": one Lucid 25K eval
at a time, Topstep 1+1 at $3,000, 2+2 at $5,000, 5+5 at $9,000, Lucid 50K add-on at its reserve, Topstep 150K by range
with the ORB leg at its reserve; 153 starts every 5 sessions Dec 2019 - Nov 2022, $1,000 or $3,000 and never more, 48
months each).

usage: python3 -I pause_test.py FUT_DATA_DIR OUT_DIR       (FUT_DATA_DIR: data_es, built as README's Reproduce says)

The rule. From the first payout on (before it the slow start buys one Lucid 25K eval at a time anyway), each session,
before anything is bought: if the money made over the last W sessions (the change in spare
cash, every payout in and every fee out, the tax set-aside left out) is below T dollars, the business is paused for that
session: no new evaluation or Combine is bought (the accounts already open keep trading, passed ones still start, open
Combines still renew) and no plan step is taken. With "keep 1", a firm whose accounts have all ended may still buy one,
so something is always trading; with "full stop" nothing is bought until the check clears.
Windows W: 10, 20, 40, 60 sessions (about 2 weeks, 1, 2 and 3 months). Thresholds T: $0, -$500, -$1,500.
The run without a pause is printed next to results_plan_v27/skip_slow_start.csv's keep row (12 and 14 starts out of
money on the original files); every pause is judged against the no-pause row on the same data. Writes pause_slow_start.csv (one row per rule and start money: starts that
ran out and when, year 1-4 totals and what each year made for a typical start, the deepest fall, the share of sessions
paused) and pause_runs.csv (one row per run).
"""
import csv
import json
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as ACC  # noqa: E402
import plan_search as PS  # noqa: E402
import plan_v27 as V27  # noqa: E402   (builds PS.run_switch)
import r7_accounts as X  # noqa: E402
import research4 as R4  # noqa: E402

WINDOWS = (10, 20, 40, 60)
THRESHOLDS = (0.0, -500.0, -1500.0)
HOLDS = (("keep 1", 1), ("full stop", 0))
H = 48

# ---- the pause inside a pool: while self.hold is set, the pool buys only while it has fewer than `hold` accounts open
_step = PS.Pool.step


def _held_step(self, k, wallet=None):
    hold = getattr(self, "hold", None)
    if hold is None:
        return _step(self, k, wallet)
    total = self.total
    self.total = min(total, max(len(self.funded) + len(self.evals) + len(self.ready), hold))
    try:
        return _step(self, k, wallet)
    finally:
        self.total = total


PS.Pool.step = _held_step

# ---- the plan's run (run_switch, as plan_v27 builds it) with the rolling check added
_src = V27._rl   # the source plan_v27 built run_switch from
_src = _src.replace("def run_switch(args):", "def run_pause(args):")
for old, new in (
        ("    name, steps, k0, budget, horizon = args\n",
         "    name, steps, k0, budget, horizon, pause = args\n    hist, paused_n, sessions_n = [], 0, 0\n"),
        ("        paid_today = False\n",
         "        held = bool(pause) and first_pay is not None and len(hist) > pause[0] and hist[-1] - hist[-1 - pause[0]] < pause[1]\n"
         "        paused_n += held\n        sessions_n += 1\n"
         "        for p in pools.values():\n            p.hold = pause[2] if held else None\n"
         "        paid_today = False\n"),
        ("        month_end[mo] = made\n", "        month_end[mo] = made\n        hist.append(made)\n"),
        ("        if nxt < len(steps) and (", "        if not held and nxt < len(steps) and ("),
        ("return dict(series=series.tolist(),",
         "return dict(paused_pct=round(100.0 * paused_n / max(sessions_n, 1), 1), series=series.tolist(),")):
    assert _src.count(old) == 1, old
    _src = _src.replace(old, new)
exec(_src, PS.__dict__)


def setup(fd):
    """plan_v27.skip_test's account types for the keep slow start (the book's legs, the ORB leg in Topstep 150K)."""
    X.init(fd, 0.0)
    PS.FundedAccount = V27.FA
    R4.FundedAccount, R4.EvalAccount = V27.FA, ACC.EvalAccount
    for c in V27.TOPSTEP_ORB:
        PS.CFG[c]["fk"] = dict(PS.CFG[c]["fk"], r7legs=X.BOOK)
    for c, x in (("T50n", "T50x"), ("T150n", "T150x"), ("T50s", "T50sx"), ("T150s", "T150sx")):
        PS.CFG[x] = dict(PS.CFG[c], fk=dict(PS.CFG[c]["fk"], r7legs=V27.ORB))
    here = os.path.dirname(os.path.abspath(__file__))
    Rp = json.load(open(os.path.join(here, "results_plan_search", "reserves.json")))["reserve"]
    T150Rx = {"ts": (5, 10, "RANGE:T150x:T50x")}
    ts = lambda n: {"ts": (n, 2 * n, "T50n")}  # noqa: E731
    g4 = [(None, {"lu": (1, 1, "L25f")}), (3000.0, ts(1)), (5000.0, ts(2)), (9000.0, ts(5)),
          (Rp["L50a"], PS.LU50), (Rp["T150n"], dict(T150Rx, orb=V27.ORB))]
    return g4


def _job(a):
    return PS.run_pause(a)


def table(rows, rules):
    out = []
    for lab, _ in rules:
        for b in ("1000", "3000"):
            Rr = [r for r in rows if r["plan"] == f"{lab}|{b}"]
            M = np.array([(r["series"] + [r["series"][-1]] * H)[:H] for r in Rr])
            bust = [r for r in Rr if r["bust_month"] != ""]
            row = dict(rule=lab, start_money=int(b), starts=len(Rr), ran_out=len(bust))
            for y in (1, 2, 3, 4):
                tot = M[:, 12 * y - 1]
                yr = tot - (M[:, 12 * (y - 1) - 1] if y > 1 else 0)
                row.update({f"y{y} made that year median": round(float(np.median(yr))),
                            f"y{y} total p25": round(float(np.percentile(tot, 25))), f"y{y} total median": round(float(np.median(tot))),
                            f"y{y} total p75": round(float(np.percentile(tot, 75))), f"y{y} total p10": round(float(np.percentile(tot, 10)))})
            fall = np.array([r["deepest_fall"] for r in Rr])
            row.update(deepest_fall_median=round(float(np.median(fall))), deepest_fall_worst=round(float(fall.min())),
                       paused_pct_median=float(np.median([r["paused_pct"] for r in Rr])),
                       ran_out_starts=" ".join(f"{r['start']}:m{r['bust_month']}" for r in bust))
            out.append(row)
            print({k: v for k, v in row.items() if k != "ran_out_starts"}, flush=True)
    return out


def main(fd, out):
    os.makedirs(out, exist_ok=True)
    g4 = setup(fd)
    S = PS.T.load("fut", fd)
    PS._S["S"] = S
    wk = PS.starts(S, PS.FUT_FIRST, "2022-11", every=5)
    rules = [("no pause", None)]
    for hn, hv in HOLDS:
        for w in WINDOWS:
            for t in THRESHOLDS:
                rules.append((f"{hn}: {w} sessions below ${t:,.0f}", (w, t, hv)))
    jobs = [(f"{lab}|{int(b)}", g4, k, b, H, pz) for lab, pz in rules for b in (1000.0, 3000.0) for k in wk]
    with get_context("fork").Pool(4, initializer=PS._init, initargs=("fut", fd)) as p:
        rows = p.map(_job, jobs, chunksize=6)
    tab = table(rows, rules)
    # the run without a pause against your published slow start (equal on the original files; on the fresh exports of
    # Nov 30 2026 the comparison is printed, and every pause is judged against this run's own no-pause row)
    here = os.path.dirname(os.path.abspath(__file__))
    ref = {r["start_money"]: r for r in csv.DictReader(open(os.path.join(here, "results_plan_v27", "skip_slow_start.csv")))
           if r["variant"] == "keep (v2.7.2)"}
    for t in tab[:2]:
        o = ref[str(t["start_money"])]
        print(f"no pause from ${t['start_money']:,}: ran out {t['ran_out']} (published {o['ran_out']}); " + "; ".join(
            f"y{y} total median {t[f'y{y} total median']} (published {o[f'y{y} total median']})" for y in (1, 2, 3, 4)), flush=True)
    with open(os.path.join(out, "pause_slow_start.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(tab[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(tab)
    keys = [k for k in rows[0] if k not in ("series", "when")]
    with open(os.path.join(out, "pause_runs.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main(*sys.argv[1:3])
