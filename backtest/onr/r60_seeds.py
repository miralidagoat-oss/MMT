#!/usr/bin/env python3
"""How much of a "typical" figure of round 60 is the luck of the draw: today's plan, the combined plan and the combined plan with
Topstep's daily limit (Topstep's call-up on) on other sets of 2,000 random histories of 36 months from all sessions. For information.

usage: ONR_OD_K=0.05 python3 -I r60_seeds.py DATA_DIR R59_DATA_DIR OUT_DIR   (OUT_DIR holds chosen.json; writes seeds.txt there)
"""
import json
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_scale as R  # noqa: E402
import r61_gold as G  # noqa: E402

B = 2000
SETS = [(604, R.N36, "the set of the 3-year tables"), (605, 2640, "the first 36 months of the ten-year table's set")] + [(s, R.N36, "") for s in range(700, 712)]


def one(a):
    seed, n, k = a
    H = R.hist(R._J["full"], "all", B, n, seed)[:, :R.N36]
    return R.run(R._J["full"], R._J["plans"][k][1], H)[:, 2]


def main(dd, gd, out):
    use = tuple(json.load(open(os.path.join(out, "chosen.json")))["use"])
    R._J["full"] = G.load(dd, gd)
    R._J["plans"] = [(nm, R.plan(o, call=True)) for nm, o in R.PLANS3(use)]
    jobs = [(s, n, k) for s, n, _ in SETS for k in range(3)]
    with get_context("fork").Pool(4) as p:
        got = dict(zip(jobs, p.map(one, jobs, chunksize=1)))
    say = R.say
    say(f"The same three plans on {len(SETS)} sets of {B:,} random histories of 36 months from all sessions, Topstep's call-up on; money after tax and after your own money")
    say("typical 3 years (the middle history), worst tenth, share that ends with a loss")
    y = {}
    for k, (nm, _) in enumerate(R._J["plans"]):
        say(f"\n{nm}")
        for s, n, words in SETS:
            v = got[s, n, k]
            y[k, s] = float(np.median(v))
            say(f"  set {s}: {np.median(v):9,.0f} {np.percentile(v, 10):8,.0f} {100 * (v < 0).mean():5.1f}%" + (f"   {words}" if words else ""))
        m = np.array([y[k, s] for s, _, w in SETS if not w])
        a = np.concatenate([got[s, n, k] for s, n, w in SETS if not w])
        say(f"  the twelve other sets: typical from {m.min():,.0f} to {m.max():,.0f}, average {m.mean():,.0f}, standard deviation {m.std(ddof=1):,.0f}")
        say(f"  their {len(a):,} histories together: typical {np.median(a):,.0f}, worst tenth {np.percentile(a, 10):,.0f}, best tenth {np.percentile(a, 90):,.0f}, "
            f"ends with a loss {100 * (a < 0).mean():.1f}%")
    say("\nthe order of the three plans (today's < combined < combined with the daily limit) is the same in "
        f"{sum(y[0, s] < y[1, s] < y[2, s] for s, _, _ in SETS)} of {len(SETS)} sets")
    R.save(out, "seeds.txt")


if __name__ == "__main__":
    assert E.OD_K == 0.05
    main(*sys.argv[1:4])
