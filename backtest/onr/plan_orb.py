#!/usr/bin/env python3
"""Your plan (friend_ladder8.py's "his order": 30% tax, no pause, no Tradeify) with the v2.7 5-minute ORB leg and with
Lucid 50K on the 40% rule, on your original MNQ file (Dec 3 2026). The plan's backtest ran with the book's three legs
and, at Lucid 50K, with the 50% add-on (friend_ladder.LUCID[50] = "L50a"); the indicator's main edition is the 40%
rule, and on Auto the ORB leg runs in Topstep 50K / 150K XFAs once the plan reaches its Topstep 150K step.

usage: ONR_OD_K=0.05 python3 -I plan_orb.py FUT_DATA_DIR OUT_DIR [SLIP_TICKS]   (SLIP_TICKS: 0, 0.75, 1; default 0)

Variants (every one is "his order" with its 205 starts every 5 sessions Dec 2019 - Nov 2023, 36 months each):
  published      Lucid 50K add-on, no ORB leg, every Topstep Combine 150K after the 150K step (friend_ladder8.py's own
                 run; at 0 ticks asserted equal to results_friend_ladder8_k05/runs.csv, start by start, every column)
  L50 40%        Lucid 50K evaluations on the 40% rule ($88.20) instead of the add-on ($98.20)
  range rule     after the Topstep 150K step a new Combine is 150K only while NQ's 14-day range is at least 151 points,
                 else 50K: what the indicator's panel line "Next Topstep Combine" says once the PLAN box is ticked
                 (plan_search.py's RANGE rule; friend_ladder8.py buys 150K whatever the range)
  ORB Auto       the ORB leg in every Topstep 50K / 150K XFA from the session the plan takes its Topstep 150K step
                 (you tick the PLAN box then); it stays on for the rest of the run
  ORB T50/150    the ORB leg in every Topstep 50K / 150K XFA from the start (the PLAN box ticked from day one)
  ORB Topstep    the ORB leg in every Topstep XFA from the start, 25K included (ORB input "On" on those copies)
  ORB all        the ORB leg in every funded account from the start, Lucid included (ORB input "On" everywhere)
  combinations   the 40% rule with the range rule and with each ORB setting; each edition's defaults in full (Lucid
                 50K on the 40% rule in the main edition, the add-on in onr_book_addon50.pine; ORB on Auto; the range
                 rule from the PLAN box).
The ORB leg is round 7's F1 with the book (r7_accounts.Funded7: legs per contract, taken in entry order inside the day
budget, never against an open position), at the drive's 0.05 ADR. Every funded account runs on Funded7 (the book's legs
or the book's + F1); with the book's legs it equals the published account class (asserted in r7_accounts.py; the
parity run below checks it again through the whole plan).
SLIP_TICKS > 0: that many ticks on every fill, on every leg (Funded7's legs are precomputed with it) and in every
evaluation (EvalAccount's slip), as r7_accounts.py --slip does.
Writes OUT_DIR/runs_slip{T}.csv (one row per variant and start, friend_ladder8.py's columns + variant) and
OUT_DIR/summary_slip{T}.csv.
"""
import csv
import inspect
import os
import sys
import textwrap
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as ACC  # noqa: E402
import friend_ladder as FL  # noqa: E402
import friend_ladder8 as F8  # noqa: E402
import r7_accounts as X  # noqa: E402

ORB = X.BOOK + ("F1",)
T_ORB = ("T50n", "T150n")                   # Auto's sizes: Topstep 50K and 150K
T_ALL = ("T25", "T50n", "T150n")
L_ALL = ("L25f", "L50a", "L50f", "L150f")
FUNDED = T_ALL + L_ALL + ("F25", "F50", "F150")
VARIANTS = {
    "published: Lucid 50K add-on, no ORB": dict(l50="L50a", orb=(), auto=False),
    "Lucid 50K 40% rule, no ORB": dict(l50="L50f", orb=(), auto=False),
    "Range rule at the Topstep 150K step, no ORB": dict(l50="L50a", orb=(), auto=False, range=True),
    "Lucid 50K 40% + range rule, no ORB": dict(l50="L50f", orb=(), auto=False, range=True),
    "ORB on Auto (Topstep 50K/150K from the 150K step)": dict(l50="L50a", orb=T_ORB, auto=True),
    "ORB in Topstep 50K/150K from the start": dict(l50="L50a", orb=T_ORB, auto=False),
    "ORB in every Topstep XFA from the start": dict(l50="L50a", orb=T_ALL, auto=False),
    "ORB in every funded account from the start": dict(l50="L50a", orb=T_ALL + L_ALL, auto=False),
    "Lucid 50K 40% + ORB on Auto": dict(l50="L50f", orb=T_ORB, auto=True),
    "Lucid 50K 40% + ORB in Topstep 50K/150K from the start": dict(l50="L50f", orb=T_ORB, auto=False),
    "Lucid 50K 40% + ORB in every funded account from the start": dict(l50="L50f", orb=T_ALL + L_ALL, auto=False),
    "Add-on edition's defaults: add-on + ORB on Auto + range rule": dict(l50="L50a", orb=T_ORB, auto=True, range=True),
    "Main edition's defaults: 40% rule + ORB on Auto + range rule": dict(l50="L50f", orb=T_ORB, auto=True, range=True),
}
HELD_OUT = "2022-12-01"    # the 52 held-out starts: Dec 2022 - Nov 2023
G = {}


def FA(S, **kw):
    legs = kw.pop("r7legs", None)
    return ACC.FundedAccount(S, **kw) if legs is None else X.Funded7(S, r7legs=legs, **kw)


# friend_ladder8.run with a hook where a plan step is taken (ORB on Auto starts at the Topstep 150K step) and one where a
# Topstep Combine is picked (the range rule)
_src = textwrap.dedent(inspect.getsource(F8.run))
_old = "                when.setdefault(tag, mo_of(k))\n"
assert _src.count(_old) == 1
_src = _src.replace(_old, _old + "                _STEP_HOOK(tag, pools, fcfg)\n")
_old2 = "        c = p.cfg\n        if c == \"T25\" and t25_month.get(m, 0) >= T25.PER_MONTH:\n"
assert _src.count(_old2) == 1
_src = _src.replace(_old2, _old2.replace("        c = p.cfg\n", "        c = p.cfg\n        c = _RANGE(f, c, k)\n"))
_src = _src.replace("def run(args):", "def run_hooked(args):")
exec(_src, F8.__dict__)


def _range(f, c, k):
    """The range rule (plan_search.Pool.pick, "RANGE:T150n:T50n"): once the plan is at its Topstep 150K step, a new
    Combine is 150K while NQ's 14-day range on that session is at least 151 points, else 50K."""
    if not (G["variant"].get("range") and f == "ts" and c == "T150n"):
        return c
    S = F8.PS._S["S"]
    adr = S.S[S.days[k]]["adr"]
    return c if (not np.isnan(adr) and adr >= F8.PS.RANGE_150) else "T50n"


F8._RANGE = _range


def _step_hook(tag, pools, fcfg):
    v = G["variant"]
    if not (v["auto"] and tag == "topstep_150k"):
        return
    for c in v["orb"]:                      # new XFAs of these sizes trade the ORB leg from now on ...
        F8.CFG[c]["fk"] = dict(G["base_fk"][c], r7legs=ORB, slip=G["slip"])
    for fa, c in zip(pools["ts"].funded, fcfg["ts"]):   # ... and so do the open ones, from the next session
        if c in v["orb"]:
            fa.r7legs = ORB


F8._STEP_HOOK = _step_hook


def set_variant(name):
    v = VARIANTS[name]
    G["variant"] = v
    FL.LUCID[50] = v["l50"]                 # friend_ladder8.FIRM["lu"] is this dict
    for c in FUNDED:
        legs = ORB if (c in v["orb"] and not v["auto"]) else X.BOOK
        F8.CFG[c]["fk"] = dict(G["base_fk"][c], r7legs=legs, slip=G["slip"])
        F8.CFG[c]["ek"] = dict(G["base_ek"][c], slip=G["slip"])


def job(a):
    name, k = a
    set_variant(name)
    row = F8.run_hooked(("his order", k))
    row["variant"] = name
    return row


def summarise(rows, slip_ticks):
    out = []
    for name in VARIANTS:
        R = [r for r in rows if r["variant"] == name]
        g = lambda c, RR=R: np.array([float(r[c]) for r in RR if r[c] != ""])  # noqa: E731
        y = {i: g(f"made_{12 * i}") - (g(f"made_{12 * (i - 1)}") if i > 1 else 0) for i in (1, 2, 3)}
        m18 = g("pre_tax_18") - g("own_18")
        m18 = m18 - 0.3 * np.maximum(m18, 0.0)
        Rh = [r for r in R if r["start"] >= HELD_OUT]
        gh = lambda c: np.array([float(r[c]) for r in Rh])  # noqa: E731
        fp = g("first_payout_month")
        out.append({
            "variant": name, "slip_ticks": slip_ticks, "starts": len(R),
            "3y after tax median": round(float(np.median(g("made_36")))),
            "3y after tax p10": round(float(np.percentile(g("made_36"), 10))),
            "3y after tax p90": round(float(np.percentile(g("made_36"), 90))),
            "y1 median": round(float(np.median(y[1]))), "y2 median": round(float(np.median(y[2]))),
            "y3 median": round(float(np.median(y[3]))),
            "3y before tax median": round(float(np.median(g("pre_tax_36")))),
            "broke pct": round(100 * float(np.mean([r["broke_restarts"] > 0 for r in R])), 1),
            "any restart pct": round(100 * float(np.mean([r["restarts"] > 0 for r in R])), 1),
            "pocket median": round(float(np.median(g("own_money")))),
            "pocket p90": round(float(np.percentile(g("own_money"), 90))),
            "first payout month median": round(float(np.median(fp)), 1),
            "month 18 after tax median": round(float(np.median(m18))),
            "month 18 reach 35k pct": round(100 * float(np.mean(m18 >= 35000.0)), 1),
            "held-out starts": len(Rh),
            "held-out 3y after tax median": round(float(np.median(gh("made_36")))),
            "held-out broke pct": round(100 * float(np.mean([r["broke_restarts"] > 0 for r in Rh])), 1),
            "evals bought 3y median (usd)": round(float(np.median(g("evals_36")))),
        })
    return out


def write(path, rows):
    cols = list(rows[0])
    for r in rows:
        cols += [c for c in r if c not in cols]
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def parity(rows, here):
    """The published variant at 0 ticks equals results_friend_ladder8_k05/runs.csv's "his order", every column."""
    ref = [r for r in csv.DictReader(open(os.path.join(here, "results_mnq_dec2", "results_friend_ladder8_k05",
                                                       "runs.csv"))) if r["scenario"] == "his order"]
    mine = [r for r in rows if r["variant"] == "published: Lucid 50K add-on, no ORB"]
    assert len(ref) == len(mine) == 205, (len(ref), len(mine))
    bad = 0
    for a, b in zip(sorted(mine, key=lambda r: r["start"]), sorted(ref, key=lambda r: r["start"])):
        for c, vb in b.items():
            va = a.get(c, "")
            same = (str(va) == vb) or (vb != "" and va != "" and abs(float(va) - float(vb)) < 1e-6)
            if not same:
                bad += 1
                if bad <= 10:
                    print("PARITY DIFF", b["start"], c, va, vb, flush=True)
    assert bad == 0, f"{bad} cells differ"
    print(f"parity: the published variant equals results_friend_ladder8_k05 'his order' in all {len(ref)} starts, "
          f"every column", flush=True)


def main(fd, out, slip_ticks=0.0):
    slip = 0.25 * slip_ticks
    X.init(fd, slip)
    F8.PS._init("fut", fd)
    F8.FundedAccount = FA
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    G["slip"] = slip
    G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in FUNDED}
    G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in FUNDED}
    S = F8.PS._S["S"]
    ks = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)
    jobs = [(n, k) for n in VARIANTS for k in ks]
    with get_context("fork").Pool(4) as p:
        rows = p.map(job, jobs, chunksize=4)
    os.makedirs(out, exist_ok=True)
    tag = f"{slip_ticks:g}"
    if slip_ticks == 0:
        parity(rows, os.path.dirname(os.path.abspath(__file__)))
    write(os.path.join(out, f"runs_slip{tag}.csv"), rows)
    summ = summarise(rows, slip_ticks)
    write(os.path.join(out, f"summary_slip{tag}.csv"), summ)
    for r in summ:
        print(r, flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.0)
