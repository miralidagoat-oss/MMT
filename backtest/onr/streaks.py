#!/usr/bin/env python3
"""Longest winning and losing streaks of the evaluation trade, against chance (asked Dec 17 2026). Information only.

usage: ONR_OD_K=0.05 python3 -I streaks.py DATA_DIR OUT_DIR      (DATA_DIR: rebuild_1m.py's folder from the 1-minute exports)
Each session's evaluation trade from a fresh Lucid 25K Flex bracket (r31_timing.KW, 0.75 tick). Streaks are compared with
4,000 shuffles of the same wins and losses; the Wald-Wolfowitz runs test says whether results cluster more than chance.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import r31_timing as R31  # noqa: E402
import research7 as R7  # noqa: E402


def runs(w):
    best = {True: (0, None), False: (0, None)}
    cur, n, start = None, 0, 0
    for i, v in enumerate(w):
        if v == cur:
            n += 1
        else:
            cur, n, start = v, 1, i
        if n > best[v][0]:
            best[v] = (n, start)
    return best


def main(dd, out):
    os.makedirs(out, exist_ok=True)
    D = R7.load(dd)
    S = D.S
    ds = np.array([str(np.datetime64(int(d), "D")) for d in S.days])
    x = []
    for d in S.days.tolist():
        a = A.EvalAccount(S, **R31.KW)
        a.step(d)
        x.append(a.pnl if a.trades else np.nan)
    x = np.array(x)
    L = ["Evaluation-trade streaks (fresh Lucid 25K Flex bracket each session, 0.75 tick)"]
    for lab, m in (("Dec 2019 - Nov 20 2026", (ds >= "2019-12-01") & (ds <= "2026-11-20")), ("Nov 2018 - Nov 27 2026", ds <= "2026-11-27")):
        sel = m & ~np.isnan(x)
        t, dt_ = x[sel], ds[sel]
        w = t > 0
        b, bf = runs(w), runs(t < -590)
        rng = np.random.default_rng(1)
        sim = np.array([[runs(p)[True][0], runs(p)[False][0]] for p in (rng.permutation(w) for _ in range(4000))])
        n1, n2 = w.sum(), (~w).sum()
        R = 1 + int(np.sum(w[1:] != w[:-1]))
        mu = 2 * n1 * n2 / (n1 + n2) + 1
        var = 2 * n1 * n2 * (2 * n1 * n2 - n1 - n2) / ((n1 + n2) ** 2 * (n1 + n2 - 1))
        L += [f"{lab}: {len(t)} trades, won {100 * w.mean():.1f}%, average {t.mean():+.1f}",
              f"  longest winning streak {b[True][0]} (from {dt_[b[True][1]]}); shuffled median {np.median(sim[:, 0]):.0f}, "
              f"95% range {np.percentile(sim[:, 0], 2.5):.0f}-{np.percentile(sim[:, 0], 97.5):.0f}",
              f"  longest losing streak {b[False][0]} (from {dt_[b[False][1]]}); shuffled median {np.median(sim[:, 1]):.0f}, "
              f"95% range {np.percentile(sim[:, 1], 2.5):.0f}-{np.percentile(sim[:, 1], 97.5):.0f}",
              f"  most full stops in a row {bf[True][0]} (from {dt_[bf[True][1]]})",
              f"  runs test: {R} runs against {mu:.0f} by chance, z {(R - mu) / np.sqrt(var):+.2f} (negative = streakier than chance)"]
    txt = "\n".join(L) + "\n"
    open(os.path.join(out, "streaks.txt"), "w").write(txt)
    print(txt)


if __name__ == "__main__":
    main(*sys.argv[1:3])
