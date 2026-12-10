#!/usr/bin/env python3
"""How much to start with to be at the big account sizes from day one (asked Dec 10 2026: "How much should I need to
start with to already be making big money").

usage: ONR_OD_K=0.05 python3 -I startbig.py FUT_DATA_DIR OUT_DIR [SLIP_TICKS]     (SLIP_TICKS: 0, 0.75, 1; default 0.75)

Every run is plan_orb.py's plan with the indicator's main-edition defaults ("Lucid 50K 40% + ORB on Auto": his order,
30% tax, 205 starts every 5 sessions Dec 2019 - Nov 2023, 36 months each), started three ways:
  ladder            the plan as it is: your pocket pays one Lucid 25K every 7 sessions until the business has $2,000
                    after its first payout; the business climbs 25K -> 50K -> 150K by the plan's steps
  50K, $X           day one: $X in the business, Lucid 50K (40% rule) and Topstep 50K open for buying at once, 5 funded
                    + 5 evaluations at each firm; the plan's steps from there (Lucid -> 150K when Topstep has 5 open at
                    50K and the cash is $5,400 or more, then Topstep -> 150K); ORB on Auto from Topstep's 150K step
  150K, $X          day one: $X in the business, Lucid 150K and Topstep 150K, 5 funded + 5 evaluations at each firm,
                    the ORB leg in Topstep's 50K / 150K XFAs from the start (you are at the Topstep 150K step, so the
                    PLAN box is ticked from day one)
Buying is the plan's: one purchase a firm a session while the business has the price plus the firm's cushion ($3,000
at 50K, $5,400 at 150K, with a month of every open Combine), else the firm's 25K under the 25K rule. The pocket phase's
pace (one Lucid every 7 sessions in the first 9 months) is off in the 50K / 150K starts: the money is already there.
If everything closes and nothing is affordable the plan restarts from your pocket as usual (any month in the 50K /
150K starts, from month 9 in the ladder, as published); "broke" = the business had under $50.30 then.

Money: "you put in" = $X plus any pocket money (the ladder's pocket, a restart's pocket). "Made" = the business's cash
after the 10% split, every evaluation and fee and the 30% tax set-aside, minus what you put in (plan_orb.py's "made"
counts only the business's cash, so the ladder's figures here are its published ones less its pocket money).
Writes OUT_DIR/runs_slip{T}.csv (one row per way and start: friend_ladder8.py's columns, made_1 .. made_36 every month,
low_cash, way, start_size, start_cash) and OUT_DIR/summary_slip{T}.csv.
Checks (stop on failure): the ladder equals plan_orb.py's "Lucid 50K 40% + ORB on Auto" in OUT_PLAN_ORB/runs_slip{T}.csv
start by start in every column the two share; every run's cash adds up (business cash = start cash + 90% x 70% of the
payouts - the evaluations and fees the business paid, to $2); a 150K start buys a Lucid 150K and a Topstep 150K on its
first session; no pocket money in a 50K / 150K start without a restart.
"""
import csv
import inspect
import os
import sys
import textwrap
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plan_orb as PO  # noqa: E402

F8 = PO.F8
BASE = "Lucid 50K 40% + ORB on Auto"
ORB150 = "Lucid 50K 40% + ORB in Topstep 50K/150K from the start"
MONTHS = tuple(range(1, 37))
WAYS = [("ladder (your plan now)", 25, 0.0, BASE)]
WAYS += [(f"50K, ${x:,.0f}", 50, float(x), BASE) for x in (4000, 6000, 8000, 10000, 15000, 20000)]
WAYS += [(f"150K, ${x:,.0f}", 150, float(x), ORB150) for x in (6000, 8000, 10000, 15000, 20000, 30000, 50000)]
G = {}

# plan_orb's hooked run (itself friend_ladder8.run with its two hooks), with a start hook: the start cash, the start
# size, the pace rule off in the big starts, restarts at any month in the big starts, every month's cash and the
# lowest cash recorded
_src = PO._src    # plan_orb.py's source of run_hooked (exec'd there, so inspect cannot read it back)
assert _src.startswith("def run_hooked(args):") and "_STEP_HOOK(tag, pools, fcfg)" in _src and "_RANGE(f, c, k)" in _src
assert textwrap.dedent(inspect.getsource(F8.run)).count("\n") == _src.count("\n") - 2   # plan_orb's two added lines
_rep = [
    ("    spare = 0.0\n", "    spare = _START_CASH()\n"),
    ("        st.update(own=True, reserve=False)\n", "        st.update(own=True, reserve=False, big=False)\n"),
    ("\n    start_ladder()\n", "\n    start_ladder()\n    _START_HOOK(pools, size, on, st)\n    low_cash = spare\n"),
    ("        if f == \"lu\" and (st[\"own\"] or mo_of(k) < 9):\n",
     "        if f == \"lu\" and (st[\"own\"] or (mo_of(k) < 9 and not st[\"big\"])):\n"),
    ("        if mo_of(k) >= 9 and all(", "        if (mo_of(k) >= 9 or st[\"big\"]) and all("),
    ("        for mo in (12, 18, 24, 36):\n            if", "        low_cash = min(low_cash, spare)\n"
                                                          "        for mo in _MONTHS:\n            if"),
    ("    for mo in (12, 18, 24, 36):\n        row.update", "    row[\"low_cash\"] = round(low_cash, 2)\n"
                                                         "    for mo in _MONTHS:\n        row.update"),
]
for old, new in _rep:
    assert _src.count(old) == 1, old
    _src = _src.replace(old, new)
_src = _src.replace("def run_hooked(args):", "def run_big(args):")
exec(_src, F8.__dict__)


def _start_cash():
    return G["cash"]


def _start_hook(pools, size, on, st):
    s = G["size"]
    st["big"] = s > 25
    if s == 25:
        return
    for f in ("lu", "ts"):
        size[f] = s
        pools[f].cfg = F8.FIRM[f][s]
        pools[f].N, pools[f].total = 5, 10
        on[f] = True
    st.update(own=False, reserve=True)


F8._START_CASH = _start_cash
F8._START_HOOK = _start_hook
F8._MONTHS = tuple(sorted(set(MONTHS) | {18}))


def job(a):
    i, k = a
    name, size, cash, variant = WAYS[i]
    PO.set_variant(variant)
    G.update(size=size, cash=cash)
    row = F8.run_big(("his order", k))
    row.update(way=name, start_size=size, start_cash=cash, variant=variant)
    return row


def checks(rows, ref_path):
    ref = {r["start"]: r for r in csv.DictReader(open(ref_path)) if r["variant"] == BASE}
    lad = [r for r in rows if r["start_size"] == 25]
    assert len(ref) == len(lad) == 205, (len(ref), len(lad))
    bad = 0
    for r in lad:
        b = ref[r["start"]]
        for c, vb in b.items():
            va = r.get(c, "")
            if not ((str(va) == vb) or (vb != "" and va != "" and abs(float(va) - float(vb)) < 1e-6)):
                bad += 1
                if bad <= 10:
                    print("PARITY DIFF", r["start"], c, va, vb, flush=True)
    assert bad == 0, f"{bad} cells differ"
    for r in rows:
        for m in (12, 24, 36):
            biz = float(r[f"evals_{m}"]) - float(r[f"own_{m}"])
            want = r["start_cash"] + 0.9 * 0.7 * float(r[f"gross_{m}"]) - biz
            assert abs(float(r[f"made_{m}"]) - want) <= 2.0, (r["way"], r["start"], m, r[f"made_{m}"], want)
        if r["start_size"] > 25 and r["restarts"] == 0:
            assert float(r["own_money"]) == 0.0, (r["way"], r["start"], r["own_money"])
        if r["start_size"] == 150:
            assert r["n_L150f"] >= 1 and r["n_T150n"] >= 1, (r["way"], r["start"])
    print(f"checks: the ladder equals plan_orb's '{BASE}' in all 205 starts, every shared column; the cash adds up in "
          f"all {len(rows)} runs at months 12 / 24 / 36; no pocket money in a big start without a restart; every 150K "
          f"start bought both firms' 150K", flush=True)


def pct(v, q):
    return round(float(np.percentile(v, q)))


def summarise(rows, slip_ticks):
    out = []
    for name, size, cash, _ in WAYS:
        R = [r for r in rows if r["way"] == name]
        f = lambda c, RR=R: np.array([float(r[c]) for r in RR])  # noqa: E731
        put = cash + f("own_money")
        put_at = {m: cash + f(f"own_{m}") for m in MONTHS}
        made = {m: f(f"made_{m}") - put_at[m] for m in MONTHS}   # what you have made by month m, after what you put in
        y = {1: made[12], 2: made[24] - made[12], 3: made[36] - made[24]}
        h1, h2 = made[6], made[12] - made[6]
        fp = f("first_payout_month")
        drop = cash - f("low_cash")                                 # the most the business fell below its start cash
        out.append({
            "way": name, "start_size": size, "start_cash": cash, "slip_ticks": slip_ticks, "starts": len(R),
            "you put in median": pct(put, 50), "you put in max": round(float(put.max())),
            "months 1-6 median": pct(h1, 50), "months 7-12 median": pct(h2, 50),
            "y1 median": pct(y[1], 50), "y1 p10": pct(y[1], 10), "y1 p90": pct(y[1], 90),
            "y2 median": pct(y[2], 50), "y2 p10": pct(y[2], 10),
            "y3 median": pct(y[3], 50), "y3 p10": pct(y[3], 10),
            "3y median": pct(made[36], 50), "3y p10": pct(made[36], 10), "3y worst": round(float(made[36].min())),
            "3y lost money (starts)": int((made[36] < 0).sum()),
            "y1 lost money (starts)": int((y[1] < 0).sum()),
            "first payout month median": round(float(np.median(fp)), 1),
            "deepest fall below start cash median": pct(np.maximum(drop, 0), 50),
            "deepest fall below start cash p90": pct(np.maximum(drop, 0), 90),
            "deepest fall below start cash max": round(float(np.maximum(drop, 0).max())),
            "lowest cash under $1,000 (starts)": int((f("low_cash") < 1000).sum()) if size > 25 else "",
            "broke pct": round(100 * float(np.mean(f("broke_restarts") > 0)), 1),
            "any restart pct": round(100 * float(np.mean(f("restarts") > 0)), 1),
            "topstep 150K step month median": (round(float(np.median([float(r["month_topstep_150k"]) for r in R
                                                                     if r["month_topstep_150k"] != ""])), 1)
                                               if size < 150 else 0.0),
        })
    return out


def main(fd, out, slip_ticks=0.75):
    slip = 0.25 * slip_ticks
    PO.X.init(fd, slip)
    F8.PS._init("fut", fd)
    F8.FundedAccount = PO.FA
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    PO.G["slip"] = slip
    PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in PO.FUNDED}
    PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in PO.FUNDED}
    S = F8.PS._S["S"]
    ks = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)
    jobs = [(i, k) for i in range(len(WAYS)) for k in ks]
    with get_context("fork").Pool(4) as p:
        rows = p.map(job, jobs, chunksize=4)
    os.makedirs(out, exist_ok=True)
    tag = f"{slip_ticks:g}"
    here = os.path.dirname(os.path.abspath(__file__))
    checks(rows, os.path.join(here, "results_mnq_dec2", "results_plan_orb", f"runs_slip{tag}.csv"))
    PO.write(os.path.join(out, f"runs_slip{tag}.csv"), rows)
    summ = summarise(rows, slip_ticks)
    PO.write(os.path.join(out, f"summary_slip{tag}.csv"), summ)
    for r in summ:
        print(r, flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.75)
