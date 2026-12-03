#!/usr/bin/env python3
"""Why the 150K / 50K range rule cost money in plan_orb.py's backtest: trace Topstep's pool month by month in the worst
starts, with and without the rule, and check the mechanism the indicator's v2.7.6 note states.

usage: ONR_OD_K=0.05 python3 -I plan_orb_trace.py FUT_DATA_DIR [START ...]
With no START it takes the four starts where the rule cost the most (results_mnq_dec2/results_plan_orb/runs_slip0.csv),
for each edition's defaults, and asserts what the note says: with the rule, Topstep's 5 funded slots and its 5 waiting
places (Combines passed, waiting for a funded slot) all hold 50K accounts at every session from a point within 4 months
of the 150K step to the end, and the run buys at most 2 150K Combines; without it, it buys at least 80. Every run's
3-year figure must equal its row in runs_slip0.csv.
"""
import collections
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import plan_orb as P  # noqa: E402

EDITIONS = {"main": ("Main edition's defaults: 40% rule + ORB on Auto + range rule", "Lucid 50K 40% + ORB on Auto"),
            "add-on": ("Add-on edition's defaults: add-on + ORB on Auto + range rule",
                       "ORB on Auto (Topstep 50K/150K from the 150K step)")}
RUNS = os.path.join(HERE, "results_mnq_dec2", "results_plan_orb", "runs_slip0.csv")

fd, starts = sys.argv[1], sys.argv[2:]
P.X.init(fd, 0.0)                                   # the same set-up as plan_orb.main at 0 ticks
P.F8.PS._init("fut", fd)
P.F8.FundedAccount = P.FA
P.F8.CONFIGS = tuple(P.F8.CONFIGS) + ("L50f",)
P.G["slip"] = 0.0
P.G["base_fk"] = {c: dict(P.F8.CFG[c]["fk"]) for c in P.FUNDED}
P.G["base_ek"] = {c: dict(P.F8.CFG[c]["ek"]) for c in P.FUNDED}
S = P.F8.PS._S["S"]
KS = {str(np.datetime64(int(S.days[k]), "D")): k for k in P.F8.PS.starts(S, P.F8.PS.FUT_FIRST, "2023-11", every=5)}

CAP, SNAP, CHOICE = {}, [], collections.Counter()
_hook, _rng, _month = P.F8._STEP_HOOK, P.F8._RANGE, P.F8.FL.month


def hook(tag, pools, fcfg):                         # keeps a handle on the run's pools from the first plan step on
    CAP["pools"], CAP["fcfg"] = pools, fcfg
    _hook(tag, pools, fcfg)


def rng(f, c, k):                                   # counts what the range rule chose at the 150K step
    out = _rng(f, c, k)
    if f == "ts" and c == "T150n":
        CHOICE[out] += 1
    return out


def month(S_, k):                                   # called once a session: the Topstep pool as the session starts
    if "pools" in CAP:
        p = CAP["pools"]["ts"]
        SNAP.append((float((S_.days[k] - S_.days[CAP["k0"]]) / 30.44), dict(collections.Counter(CAP["fcfg"]["ts"])),
                     dict(collections.Counter(e[1] for e in p.evals)), dict(collections.Counter(p.ready))))
    return _month(S_, k)


P.F8._STEP_HOOK, P.F8._RANGE, P.F8.FL.month = hook, rng, month


def trace(name, start):
    CAP.clear(); SNAP.clear(); CHOICE.clear()
    CAP["k0"] = KS[start]
    row = P.job((name, KS[start]))
    return row, list(SNAP), dict(CHOICE)


runs = pd.read_csv(RUNS, dtype={"start": str})
for ed, (with_rule, without) in EDITIONS.items():
    A = runs[runs.variant == with_rule].set_index("start")
    B = runs[runs.variant == without].set_index("start").reindex(A.index)
    d = (A.made_36 - B.made_36).sort_values()
    for start in (starts or list(d.index[:4])):
        print(f"\n=== {ed} edition, start {start}: the range rule changed 3 years after tax by ${d[start]:+,.0f}")
        out = {}
        for name in (with_rule, without):
            row, snap, choice = trace(name, start)
            ref = (A if name == with_rule else B).loc[start]
            assert abs(float(row["made_36"]) - float(ref.made_36)) < 0.5 and int(row["n_T150n"]) == int(ref.n_T150n)
            out[name] = (row, snap)
            print(f"  {'with the rule' if name == with_rule else 'without it':13s}: ${float(row['made_36']):,.0f} in 3 "
                  f"years; Topstep 150K step at month {row['month_topstep_150k']}; the rule's choices there {choice}; "
                  f"Combines bought: 25K {row['n_T25']}, 50K {row['n_T50n']}, 150K {row['n_T150n']}")
            last = {int(mo): (f_, e_, r_) for mo, f_, e_, r_ in snap}     # the last session of each month
            for mo in sorted(last):
                if mo >= 10 and (mo % 4 == 2 or mo == max(last)):
                    f_, e_, r_ = last[mo]
                    print(f"      month {mo:2d}: funded XFAs {f_} | Combines open {e_} | passed, waiting {r_}")
        if not starts:
            (rw, sw), (rn, _) = out[with_rule], out[without]
            blocked = [f_ == {"T50n": 5} and r_ == {"T50n": 5} and not e_ for _, f_, e_, r_ in sw]
            i0 = len(blocked) - blocked[::-1].index(False) if False in blocked else 0   # first session of the last run
            step = float(rw["month_topstep_150k"])
            assert i0 < len(sw) and sw[i0][0] <= step + 4, (ed, start, step, sw[i0][0] if i0 < len(sw) else None)
            assert int(rw["n_T150n"]) <= 2 and int(rn["n_T150n"]) >= 80, (rw["n_T150n"], rn["n_T150n"])
            print(f"  checked: with the rule, 50K accounts held all 5 funded slots and all 5 waiting places at every "
                  f"session from month {sw[i0][0]:.1f} (the 150K step was at month {step}) to the end, "
                  f"{len(sw) - i0} sessions")
