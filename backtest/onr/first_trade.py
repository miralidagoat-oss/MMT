#!/usr/bin/env python3
"""Pass rate of your Lucid 25K Flex evaluation by how its first trade ended (asked Dec 15 2026: "for evals that get a
partial win on their first trade whats the pass rate"). Information only.

usage: ONR_OD_K=0.05 python3 -I first_trade.py MNQ_DIR NQ1719_DIR CFD5_DIR OUT_DIR
Every session starts an evaluation (as the race of rounds 36-37: r33_simple.KW, 0.75 tick a fill). The first trade's
result is the account's P&L change on its first traded session; a full win is the $500 target (less commission), a full
loss the $600 stop, anything between ended at the trade's time exit (09:30 for the overnight trade, 16:00 for the drive).
Check: each evaluation's result and end equal account.run_eval's.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import be_test as BT  # noqa: E402
import engine as E  # noqa: E402
import r33_simple as R33  # noqa: E402

R7 = R33.R7
KW = R33.KW
BUCKETS = (("full loss (-$600 stop)", -1e9, -590.0), ("partial loss", -590.0, 0.0), ("partial win, +$1 to +$199", 0.0, 200.0),
           ("partial win, +$200 to +$489", 200.0, 490.0), ("full win (+$499 target)", 490.0, 1e9))


def run(S, k0):
    acct = A.EvalAccount(S, **KW)
    first = None
    for k in range(k0, len(S.days)):
        t0, p0 = acct.trades, acct.pnl
        res = acct.step(S.days[k])
        if first is None and acct.trades > t0:
            first = acct.pnl - p0
        if res == "dead":
            return first, "fail", k - 1
        if res is not None:
            return first, res, k
    return first, "open", len(S.days) - 1


def main(fd, fd_nq, fd_cfd, out):
    assert E.OD_K == 0.05
    os.makedirs(out, exist_ok=True)
    L = ["Your Lucid 25K Flex evaluation's pass rate by its first trade (an evaluation started on every session; finished "
         "evaluations only)", ""]
    allrows = []
    for nm, dd, first_day in (("MNQ Dec 2019 - Nov 2026", fd, None), ("NQ 2017-19", fd_nq, None),
                              ("CFD 2011-16", fd_cfd, "2011-01-03")):
        D = R7.load(dd)
        S = D.S
        k0 = BT.live_mask(D)[1]
        days = [str(np.datetime64(int(d), "D")) for d in S.days]
        if first_day:
            k0 = max(k0, next(k for k, s in enumerate(days) if s >= first_day))
        rows = []
        for k in range(k0, len(S.days)):
            f, res, k_end = run(S, k)
            r = A.run_eval(S, k, **KW)
            assert (r["result"], r["k_end"]) == (res, k_end), (nm, days[k], r, res, k_end)
            if res != "open" and f is not None:
                rows.append((f, res == "pass"))
        allrows += [(nm,) + x for x in rows]
        tot = 100.0 * np.mean([p for _, p in rows])
        L.append(f"{nm}: {len(rows):,} finished evaluations, {tot:.1f}% passed")
        for lab, lo, hi in BUCKETS:
            m = [p for f, p in rows if lo < f <= hi] if lo > -1e9 else [p for f, p in rows if f <= hi]
            if lab.startswith("partial loss"):
                m = [p for f, p in rows if lo < f < hi]
            elif lab.startswith("partial win, +$1"):
                m = [p for f, p in rows if lo < f < hi]
            elif lab.startswith("partial win, +$200"):
                m = [p for f, p in rows if lo <= f < hi]
            elif lab.startswith("full win"):
                m = [p for f, p in rows if f >= lo]
            L.append(f"  first trade {lab:30s}: {len(m):5d} ({100 * len(m) / len(rows):4.1f}%), passed "
                     f"{100 * np.mean(m) if m else float('nan'):5.1f}%")
        pw = [p for f, p in rows if 0 < f < 490]
        L.append(f"  first trade any partial win (+$1 to +$489): {len(pw)}, passed {100 * np.mean(pw):.1f}%")
        L.append("")
    txt = "\n".join(L) + "check: every evaluation's result and end equal account.run_eval's\n"
    open(os.path.join(out, "first_trade.txt"), "w").write(txt)
    print(txt, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:5])
