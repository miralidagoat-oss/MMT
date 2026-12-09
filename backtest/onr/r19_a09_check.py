#!/usr/bin/env python3
"""Round 19 follow-up: round 18's only candidate, A09, recomputed apart from round 18's code on the user's MNQ file.

usage: ONR_OD_K=0.05 python3 -I r19_a09_check.py DATA_DIR R18_TRADES_1_CSV_GZ
  DATA_DIR: NQFUT_V.npz and SPXUSD.npz (the user's MNQ and S&P 500 futures files)
  R18_TRADES_1_CSV_GZ: trades_1.csv.gz written by `r18_screen.py DATA_DIR OUT_DIR` on the same files

A09 (PREREG_R18.md, r18_mech.a09), written out again here from its text: the day's direction is the sign of a bar's
close against the RTH open; the first 3-bar fair value gap in that direction whose third bar is 10:10 - 14:00 (a bar
whose low is above the high two bars earlier, or mirrored), when a later bar (within 24 bars, closing by 14:55) trades
back into the gap and closes beyond its far edge, buys (sells) at the next bar's open with a stop 0.02 ADR past the gap's
far edge, out at 15:55's open. 1 tick of slippage on the entry and the exit, $1.00 a round turn, 1 MNQ.
Checks every A09 trade against round 18's file (slot, side, prices, $) and recomputes the screen's $ a day by half.
"""
import csv
import gzip
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import research7 as R7  # noqa: E402  (the bars and the engine's ADR only)
from account import is_half  # noqa: E402
from r19_search import py_manage  # noqa: E402  (the plain-Python trade manager, checked against research7._manage)

SLIP, PV, COMM = 0.25, 2.0, 1.0


def a09(D, i):
    O, H, L, C = D.O, D.H, D.L, D.C
    A = D.adr[i]
    rth = [j for j in range(186, 264) if O[i, j] == O[i, j]]
    if not rth or A != A:
        return None
    ro = O[i, rth[0]]
    for k in range(194, 241):
        if C[i, k] != C[i, k] or C[i, k - 2] != C[i, k - 2]:
            continue
        d = C[i, k] - ro
        s = 1 if d > 0 else (-1 if d < 0 else 0)
        if s == 1 and H[i, k - 2] < L[i, k]:
            near, far = L[i, k], H[i, k - 2]
        elif s == -1 and L[i, k - 2] > H[i, k]:
            near, far = H[i, k], L[i, k - 2]
        else:
            continue
        for q in range(k + 1, min(k + 25, 252)):
            if C[i, q] != C[i, q]:
                continue
            back_in = (L[i, q] <= near) if s == 1 else (H[i, q] >= near)
            holds = (C[i, q] > far) if s == 1 else (C[i, q] < far)
            if back_in and holds:
                e = next((j for j in range(q + 1, 253) if O[i, j] == O[i, j]), None)
                if e is None:
                    return None
                E0 = O[i, e] + s * SLIP
                stop = far - s * 0.02 * A
                px, how = py_manage(O, H, L, C, i, s, E0, stop, float("nan"), e, 263, 0)
                if how != "target":
                    px -= s * SLIP
                return dict(jd=q, side=s, e=e, E0=E0, stop=stop, px=px, usd=(px - E0) * s * PV - COMM)
    return None


def main(dd, trades_gz):
    D = R7.load(dd)
    # the screen's sessions: RTH bars, not a half day, a finite ADR (round 18 trades nothing else)
    has = np.isfinite(D.O[:, 186:264]).any(axis=1)
    keep = [i for i in range(D.n) if has[i] and not is_half(int(D.days[i])) and math.isfinite(D.adr[i])]
    mine = {}
    for i in keep:
        t = a09(D, i)
        if t is not None:
            mine[D.iso[i]] = t
    theirs = {}
    with gzip.open(trades_gz, "rt") as fh:
        for r in csv.DictReader(fh):
            if r["rule"] == "A09":
                theirs[r["date"]] = r
    assert set(mine) == set(theirs), (sorted(set(mine) ^ set(theirs))[:10])
    for d, t in mine.items():
        r = theirs[d]
        assert int(r["jd"]) == t["jd"] and int(r["side"]) == t["side"] and int(r["entry_slot"]) == t["e"], d
        for a, b in (("E0", "E0"), ("stop", "stop"), ("exit_px", "px"), ("usd", "usd")):
            assert abs(float(r[a]) - t[b]) < 1e-3, (d, a, r[a], t[b])
    # the screen's $ a day over those sessions; half A before Dec 1 2022
    usd = np.array([mine[D.iso[i]]["usd"] if D.iso[i] in mine else 0.0 for i in keep])
    half_a = np.array([D.iso[i] < "2022-12-01" for i in keep])
    sd = usd.std(ddof=1)
    print(f"A09 on {D.iso[keep[0]]} - {D.iso[keep[-1]]}: {len(mine)} trades, every one equal to round 18's file "
          f"(slot, side, entry, stop, exit, $)")
    print(f"$ a day per contract at 1 tick: half A {usd[half_a].mean():.3f}, half B {usd[~half_a].mean():.3f}; "
          f"t {usd.mean() / sd * math.sqrt(len(usd)):.3f} over {len(usd)} sessions; win rate "
          f"{np.mean([t['usd'] > 0 for t in mine.values()]):.3f}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
