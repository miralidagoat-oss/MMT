#!/usr/bin/env python3
"""Round 67 (PREREG_R67.md): how much to leave in the account at a payout, on round 66's new plan.

usage: ONR_OD_K=0.05 python3 -I r67_payouts.py test|least|road DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES]
  test  T1: the 12 setups of the pre-registration, then the choice
  least T2: the smallest payout worth asking for, on top of T1's choice
  road  the plan with the choice, month by month, as round 66's road map (all seven years, both halves, the 205 real starts, weaker edges, missed trades)"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r65_firms as F  # noqa: E402
import r65_run as V  # noqa: E402
import r66_run as Q  # noqa: E402

R66 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_mnq_dec2/results_r66")
KEEP = (0.25, 0.5, 1.0)
WHO = {"the big static accounts": ((0, 0, 0), (0, 1, 1)), "all Topstep accounts": ((0, 0, 0), (1, 1, 1)), "every account from step 3 on": ((0, 1, 1), (0, 1, 1)), "every account": ((1, 1, 1), (1, 1, 1))}


def firms(who=None, k=0.0):
    """the new plan's two firms; the accounts in `who` keep k x their maximum loss above the floor at a payout"""
    top = Q.chosen(R66, Q.NONE_)
    a, b = WHO[who] if who else ((0, 0, 0), (0, 0, 0))
    return [dict(f, picks=tuple((None, k * x) for x in w)) for f, w in ((V.LUCID, a), (top, b))]


def name(w, k):
    return f"{w}: {k:g} x the maximum loss stays in"


def prepare(dd, gd, out, B, edges=V.EDGES[:2], hist=V.PARTS):
    return Q.prepare(dd, gd, R66, B, edges, hist)


def test(dd, gd, out, B):
    prepare(dd, gd, out, B)
    Q.head(B)
    Q.say("Round 67: how much of the maximum loss stays above the loss limit at every payout; against round 66's new plan, which is paid as soon as the rules allow")
    makers = {name(w, k): (lambda r, w=w, k=k: Q.setup(firms(w, k))) for w in WHO for k in KEEP}
    base = {"": Q.setup(firms())}
    z, good = Q.judged(base, makers, out, "payouts", lambda n: ("",))
    score = {n: float(np.mean([z["design", n, "", e][:, 0].mean() for e in V.TWO])) for n in good}
    choice = max(score, key=score.get) if score else None
    Q.say("\npass everywhere, by the design histories' average (mean of both edges):")
    for n in sorted(score, key=lambda n: -score[n]):
        Q.say(f"  {n:90s}{score[n]:10,.0f}")
    Q.say(f"\nthe choice: {choice or 'nothing changes'}")
    json.dump(dict(choice=next(([w, k] for w in WHO for k in KEEP if name(w, k) == choice), None), passes=good), open(os.path.join(out, "choice.json"), "w"), indent=0)
    Q.save(out, "payouts.txt")


LEAST = {"Lucid 25K": (("Lucid | Flex | 25K",), (0.75, 1.0)), "Lucid 50K and 150K": (("Lucid | Flex | 50K", "Lucid | Flex | 150K"), (0.5, 0.75, 1.0)),
         "Topstep static 25K": (("Topstep | static (Labs) | 25K",), (0.25, 0.5)), "Topstep static 100K and 150K": (("Topstep | static (Labs) | 100K", "Topstep | static (Labs) | 150K"), (0.2, 0.4))}


def with_least(base, how):
    """how: {group: share of the cap}; the account types with that smallest payout, under names of their own"""
    new = {}
    for g, x in how.items():
        for n in LEAST[g][0]:
            t = F.TYPES[n]
            cap = t["caps"][0] if isinstance(t["caps"], (list, tuple)) else t["caps"]
            new[n] = f"{n}, at least ${x * cap:,.0f}"
            F.TYPES[new[n]] = dict(t, minpay=x * cap)
    return [dict(f, levels=tuple(new.get(n, n) for n in f["levels"])) for f in base]


def least(dd, gd, out, B):
    prepare(dd, gd, out, B)
    Q.head(B)
    c = json.load(open(os.path.join(out, "choice.json")))["choice"]
    start = firms(*c) if c else firms()
    Q.say(f"Round 67, T2: the smallest payout worth asking for, on top of T1's choice ({name(*c) if c else 'payouts as soon as allowed'}); against exactly that with $500")
    base, nm = {"": Q.setup(start)}, lambda how: "; ".join(f"{g} at least {100 * x:g}% of the cap" for g, x in how.items())                    # noqa: E731
    one = [{g: x} for g, (_, xs) in LEAST.items() for x in xs]
    z, good = Q.judged(base, {nm(h): (lambda r, h=h: Q.setup(with_least(start, h))) for h in one}, out, "least", lambda n: ("",))
    score = {n: float(np.mean([z["design", n, "", e][:, 0].mean() for e in V.TWO])) for n in good}
    pick = {}
    for h in one:
        (g, x), = h.items()
        if nm(h) in score and (g not in pick or score[nm(h)] > score[nm({g: pick[g]})]):
            pick[g] = x
    every = {nm(h): h for h in one}
    if len(pick) > 1:
        Q.say("\nthe best of every group together")
        z2, good2 = Q.judged(base, {nm(pick): lambda r: Q.setup(with_least(start, pick))}, out, "least_together", lambda n: ("",))
        every[nm(pick)] = pick
        score.update({n: float(np.mean([z2["design", n, "", e][:, 0].mean() for e in V.TWO])) for n in good2})
    choice = max(score, key=score.get) if score else None
    Q.say("\npass everywhere, by the design histories' average (mean of both edges):")
    for n in sorted(score, key=lambda n: -score[n]):
        Q.say(f"  {n:90s}{score[n]:10,.0f}")
    Q.say(f"\nthe choice: {choice or 'nothing changes: $500'}")
    json.dump(dict(choice=every[choice] if choice else None, passes=list(score)), open(os.path.join(out, "least.json"), "w"), indent=0)
    Q.save(out, "least.txt")


def road(dd, gd, out, B):
    c, h = json.load(open(os.path.join(out, "choice.json")))["choice"], json.load(open(os.path.join(out, "least.json")))["choice"]
    best = with_least(firms(*c) if c else firms(), h or {})
    Q.plans66 = lambda _: {Q.NOW_PLAN: ([V.LUCID, V.TOPSTEP], {}), "the new plan": (firms(), {}), **({"the new plan, money left in": (best, {})} if c or h else {})}
    inner = Q.prepare
    Q.prepare = lambda dd, gd, _, *a, **k: inner(dd, gd, R66, *a, **k)
    Q.road(dd, gd, out, B)


if __name__ == "__main__":
    assert E.OD_K == 0.05
    os.makedirs(sys.argv[4], exist_ok=True)
    dict(test=test, least=least, road=road)[sys.argv[1]](*sys.argv[2:5], int(sys.argv[5]) if len(sys.argv) > 5 else 2000)
