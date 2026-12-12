#!/usr/bin/env python3
"""Placebo: your Lucid 25K Flex evaluation with a coin-flip direction on every trade (same sessions, same legs, same
bracket; only the side is random), against the real signals. 20 coin-flip strategies, each a fixed random side per
session and leg.

usage: ONR_OD_K=0.05 python3 -I coinflip_eval.py MNQ_DIR NQ1719_DIR OUT_DIR
"""
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import be_test as BT  # noqa: E402
import r24_orb as R24  # noqa: E402
import r7_accounts as X  # noqa: E402
import research4 as R4  # noqa: E402

KW = dict(R4.E_KW, size=25, slip=R24.SLIP)
G = R24.G
SEEDS = range(20)


def rate(period, seed):
    S = G[period + "_S"]
    ks_ = R24.period_ks(S, period)
    pos = {int(d): i for i, d in enumerate(S.days)}
    over = None
    if seed is not None:
        rng = np.random.default_rng(seed)
        sides = rng.choice((-1, 1), size=(len(S.days), 2))
        over = lambda d, leg: int(sides[pos[int(d)], 0 if leg == "on" else 1])  # noqa: E731
    res = [A.run_eval(S, k, side_override=over, **KW)["result"] for k in ks_]
    fin = [r for r in res if r != "open"]
    return 100.0 * sum(r == "pass" for r in fin) / len(fin)


def main(fd, fd_nq, out):
    os.makedirs(out, exist_ok=True)
    for period, dd in (("A", fd), ("NQ", fd_nq)):
        D = X.R7.load(dd)
        G[period + "_S"], G[period + "_k0"] = D.S, BT.live_mask(D)[1]
    G["B_S"], G["B_k0"] = G["A_S"], G["A_k0"]
    jobs = [(per, s) for per in ("A", "B", "NQ") for s in [None] + list(SEEDS)]
    with get_context("fork").Pool(4) as p:
        vals = p.starmap(rate, jobs)
    got = dict(zip(jobs, vals))
    lines = []
    for per, name in (("A", "Dec 2019 - Nov 2022"), ("B", "Dec 2022 - Nov 2026"), ("NQ", "NQ Jan 2017 - Jun 2019")):
        coins = np.array([got[(per, s)] for s in SEEDS])
        real = got[(per, None)]
        lines.append(f"{name}: your signals {real:.1f}% passed; coin flips {coins.mean():.1f}% on average (lowest {coins.min():.1f}%, "
                     f"highest {coins.max():.1f}%); {int((coins >= real).sum())} of 20 coin flips did as well")
    open(os.path.join(out, "summary.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
