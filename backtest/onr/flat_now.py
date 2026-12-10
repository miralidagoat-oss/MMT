#!/usr/bin/env python3
"""Is the strategy in a dry stretch now? (asked Dec 10 2026: "are we in a flat spell now")

usage: ONR_OD_K=0.05 python3 -I flat_now.py FUT_DATA_DIR TRADES_CSV
       FUT_DATA_DIR: the MNQ file with the newest sessions appended (NQFUT.npz, SPXUSD.npz, NQFUT_V.npz);
       TRADES_CSV: round 14's results_mnq_dec2/results_all_r14/trades.csv (to Nov 20 2026)

The evaluation trade (a fresh Lucid 25K bracket each session, mae_test.eval_series at 0 slippage, as round 14's
trades.csv) on every session of FUT_DATA_DIR: its running total, the last new high, how far below it the last session
is and the sessions since. Check (stops on failure): on every session the two share, its $ equals round 14's trades.csv
(so the newer file holds the same sessions as before).
"""
import csv
import sys
from collections import defaultdict

import os

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mae_test as M  # noqa: E402


def main(fd, trades_csv):
    M.init(fd)
    M.G.setdefault("chk", 0)
    S = M.G["S"]
    ser = [(str(np.datetime64(int(S.days[k]), "D")), float(p), ntr) for k, p, _, ntr in M.eval_series(0.0)]
    ref = defaultdict(float)
    for r in csv.DictReader(open(trades_csv)):
        if r["table"] in ("eval overnight", "eval drive"):
            ref[r["date"]] += float(r["$"])
    last_ref = max(ref)
    bad = [(d, p, ref.get(d, 0.0)) for d, p, _ in ser if d <= last_ref and abs(p - ref.get(d, 0.0)) > 0.01]
    assert not bad, bad[:5]
    print(f"check: every session to {last_ref} equals round 14's trades.csv ({sum(d <= last_ref for d, _, _ in ser)} "
          f"sessions)")
    cum = np.cumsum([p for _, p, _ in ser])
    hi, hi_i = -1e18, 0
    for i, c in enumerate(cum):
        if c > hi + 1e-9:
            hi, hi_i = c, i
    print(f"sessions {ser[0][0]} to {ser[-1][0]}; last new high {ser[hi_i][0]} (running total ${hi:,.0f}); at "
          f"{ser[-1][0]} ${hi - cum[-1]:,.0f} below it, {len(ser) - 1 - hi_i} sessions since")
    print("sessions after", last_ref + ":")
    for d, p, ntr in ser:
        if d > last_ref:
            print(f"  {d}  {'traded' if ntr else 'no trade'}  ${p:+,.2f}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
