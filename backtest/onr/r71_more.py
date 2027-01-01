#!/usr/bin/env python3
"""Round 71, information: 498 more settings of the funded day for days without anybody, each time chosen on three of four periods and looked at on the fourth; the worst case inside each minute.

usage: ONR_OD_K=0.05 python3 -I r71_more.py R59_DATA_DIR WORK_DIR 0/4 [HISTORIES]     one part after the other or at the same time
       ONR_OD_K=0.05 python3 -I r71_more.py sum WORK_DIR OUT_FILE"""
import glob
import itertools
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r68_simple as R  # noqa: E402
import r69_closer as C  # noqa: E402
import r71_free as F  # noqa: E402

PERIODS = ("2011-13", "2014-19", "2019-22", "2022-26")


def settings():
    first = [dict(s1=d, tr1=d, tg1=t, be1=b) for d, t, b in itertools.product((.15, .2, .25, .3, .35, .5), (0, .75, 1.), (0, .15, .25))]                    # a trailing stop, with a target or a stop that goes to the entry or not
    first += [dict(s1=d, tr1=0, tg1=t, be1=b) for d, t, b in itertools.product((.25, .35, .5), (.5, .75, 1., 0), (0, .15, .25))]                           # a fixed stop
    first += [dict(s1=d, tr1=.25, be1=b, go1=.25) for d, b in itertools.product((.25, .35), (.1, .15, .2))]                                                # to the entry first, a trail later
    second = [dict(s3=a, tg3=b) for a in (.2, .25, .3, .35) for b in (.35, .5, .75, 1.)] + [dict(s3=a, tr3=a, tg3=0) for a in (.2, .25, .3, .35)] + [dict(s3=.25, tg3=.75, tr3=.25)]
    out = [dict(F.LEFT, add=0, t730=1, **f, **g) for f in first for g in (dict(s3=.25, tg3=.5), dict(s3=.25, tr3=.25, tg3=0), dict(s3=.25, tg3=.75))]
    out += [dict(F.LEFT, add=0, t730=1, **f, **g) for g in second for f in (dict(s1=.25, tr1=.25), dict(s1=.35, tr1=.25, be1=.15), dict(s1=.35, tr1=.25))]
    for a, b, s2, t in itertools.product((.1, .15, .2, .25), (0, .15, .2), ((.15, .25, .1), (.25, .25, 0), (.2, .2, 0)), (1, 2)):                          # with the second contract
        out += [dict(F.LEFT, look=1, add=a, s1=s, tr1=.25, be1=b, s2=s2[0], tr2=s2[1], go2=s2[2], t730=t) for s in (.25, .35)]
    return out + [dict(F.PLANS[w][1]) for w in ("BOOK-PLATFORM", "TRAIL-AND-TARGET", "ONE-NUMBER")]


def part(gd, work, which, B=300):
    q, n = map(int, which.split("/"))
    D, X, _ = F.load(gd)
    cost = C.cost_of(D, 0.0)
    H = [R.blocks(ix, B, R.DAYS, 71) for ix in C.halves(D, {**F.OLD, **R.HALVES}).values()]
    with open(os.path.join(work, f"more{q}.jsonl"), "w") as f:
        for i, k in list(enumerate(settings()))[q::n]:
            z = [F.run(X, h, cost, (F.FREE_E, k, 0), 1) for h in H]
            f.write(json.dumps(dict(i=i, m=[round(float(x[:, 2].mean())) for x in z], l=[round(float(100 * (x[:, 2] < 0).mean()), 1) for x in z], k={a: b for a, b in k.items() if a not in F.LEFT or F.LEFT[a] != b})) + "\n")


def total(work, out):
    J = sorted((json.loads(x) for f in glob.glob(os.path.join(work, "more?.jsonl")) for x in open(f)), key=lambda r: r["i"])
    M_, L_, n = np.array([r["m"] for r in J], float), np.array([r["l"] for r in J], float), len(J)
    assert n == len(settings()) and [r["i"] for r in J] == list(range(n))
    T = n - 2
    rel = M_ / M_[T]
    txt = [f"{n} settings of the funded day in the four periods (2011-13, 2014-19, the two judged halves), 300 histories each, the worst case inside each minute; information"]
    for nm, f in (("mean of the other three", lambda a: a.mean(1)), ("worst of the other three", lambda a: a.min(1))):
        v = []
        for o in range(4):
            b = int(np.argmax(f(rel[:, [i for i in range(4) if i != o]])))
            v.append(rel[b, o] - 1)
            txt.append(f"  chosen by the {nm}, {PERIODS[o]} left out: {J[b]['k']}: ${M_[b, o]:,.0f} there ({100 * (rel[b, o] - 1):+.0f}% against TRAIL-AND-TARGET's ${M_[T, o]:,.0f}), {L_[b, o]}% below zero ({L_[T, o]}%)")
        txt.append(f"  on average {100 * np.mean(v):+.1f}% in the period left out")
    txt.append("  BOOK-PLATFORM against TRAIL-AND-TARGET here: " + " / ".join(f"{100 * (x - 1):+.0f}%" for x in rel[n - 3]) + "; ONE-NUMBER: " + " / ".join(f"{100 * (x - 1):+.0f}%" for x in rel[n - 1]))
    open(out, "w").write("\n".join(txt) + "\n")
    print("\n".join(txt))


if __name__ == "__main__":
    if sys.argv[1] == "sum":
        total(*sys.argv[2:4])
    else:
        part(*sys.argv[1:4], *(int(x) for x in sys.argv[4:5]))
