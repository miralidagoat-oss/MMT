#!/usr/bin/env python3
"""Round 68 in the whole plan (information, Dec 30 2026): funded accounts without the overnight trade, by account type, on round 67's plan and histories.

usage: ONR_OD_K=0.05 python3 -I r68_plan.py DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES]
Written after round 68's result. The comparison and the rule are round 66's (r66_run.judged): the average three years, the share of histories that end with a loss, both halves, the full edge and
a quarter of it gone. Evaluations are unchanged. The first setup is what the user trades since Dec 30; the others show whether the bigger accounts should follow."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r65_firms as F  # noqa: E402
import r66_run as Q  # noqa: E402
import r67_payouts as P  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
R67 = os.path.join(HERE, "results_mnq_dec2/results_r67")
L25, L50, L150 = (f"Lucid | Flex | {s}K" for s in (25, 50, 150))
T25, T100, T150 = (f"Topstep | static (Labs) | {s}K" for s in (25, 100, 150))
WHO = {"Lucid 25K": (L25,), "Topstep static 25K": (T25,), "both 25K accounts": (L25, T25), "Lucid 50K and 150K": (L50, L150), "Topstep static 100K and 150K": (T100, T150), "every funded account": (L25, L50, L150, T25, T100, T150)}


def without(base, names):
    """the same firms; the accounts in `names` (or their "at least" twins of round 67) skip the overnight trade once funded"""
    new = {}
    for f in base:
        for n in f["levels"]:
            if any(n == x or n.startswith(x + ",") for x in names):
                new[n] = n + ", no funded overnight"
                F.TYPES[new[n]] = dict(F.TYPES[n], noon=2)
    assert len(new) == len(names), (names, list(new))
    return [dict(f, levels=tuple(new.get(n, n) for n in f["levels"])) for f in base]


def main(dd, gd, out, B):
    os.makedirs(out, exist_ok=True)
    c, h = json.load(open(os.path.join(R67, "choice.json")))["choice"], json.load(open(os.path.join(R67, "least.json")))["choice"]
    now = P.with_least(P.firms(*c), h)
    P.prepare(dd, gd, out, B)
    Q.head(B)
    Q.say("Funded accounts without the overnight trade, against the plan now (round 67)")
    z, good = Q.judged({"": Q.setup(now)}, {w: (lambda r, x=x: Q.setup(without(now, x))) for w, x in WHO.items()}, out, "plan", lambda n: ("",))
    Q.say("\npass in both halves and with both edges: " + ("; ".join(good) or "none"))
    Q.save(out, "plan.txt")


if __name__ == "__main__":
    assert E.OD_K == 0.05
    main(*sys.argv[1:4], int(sys.argv[4]) if len(sys.argv) > 4 else 2000)
