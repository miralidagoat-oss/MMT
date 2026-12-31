#!/usr/bin/env python3
"""The live alarm's levels of the two 25K accounts under their rules since Dec 30 2026 (v2.9); every other account keeps alarm28.py's.

usage: ONR_OD_K=0.05 python3 -I alarm29.py DATA_DIR R59_DATA_DIR OUT_DIR
Lucid 25K: no overnight trade, the closer stop (19 points at least), 1-minute bars; Topstep's static 25K: no overnight trade, 5-minute bars as in alarm28.py. A fresh cushion every day, Nov 15 2021 - Nov 20 2026,
$1.00 commission, 0.75 tick lost on every market and stop fill, 20,000 paths of 10-session blocks. Writes alarm_bands.csv (all eleven accounts) and pine.txt."""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alarm28 as A  # noqa: E402
import engine as E  # noqa: E402
import pine_check as K  # noqa: E402
import r60_sim as M  # noqa: E402
import r61_gold as G  # noqa: E402
import r68_simple as R  # noqa: E402
import r69_closer as C  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
WHEN = ("2021-11-15", "2026-11-20")


def main(folder, gd, out):
    assert E.OD_K == 0.05
    os.makedirs(out, exist_ok=True)
    rows = list(csv.DictReader(open(os.path.join(HERE, "results_mnq_dec2/results_ind28/alarm_bands.csv"))))
    inside = lambda day: np.flatnonzero((day >= G.dn(WHEN[0])) & (day <= G.dn(WHEN[1])))                                 # noqa: E731
    X5 = M.Data(folder, 0.75 * 0.25)
    D5, T = X5.tup(), K.STATIC[25]
    top = [0.0 if np.isnan(D5[0][r]) else M.book_day(D5, r, max(1.0, min(T[M.F_MAXN], np.floor(T[M.F_REF] / D5[0][r] + 0.5))), min(T[M.F_BUDGET], T[M.F_MLL] * 0.99), 6)[1] for r in inside(X5.day)]
    D1, X1 = R.prep(C.sessions(gd, 1), now=False)                 # the prices of the day, as in alarm28.py
    c, luc = C.cost_of(D1, 0.0), []
    for r in inside(D1.day):
        st = np.zeros(5)
        C.fund(X1, st, r, np.array((1, 50, K.MINSTOP, 0), float), c, np.zeros(1500))
        luc.append(st[0])
    pine = []
    for name, x in (("Lucid 25K", luc), ("Topstep 25K Static", top)):
        z = A.bands(np.array(x))
        pine.append(f"{name}: " + ",".join(f"{v:.0f}" for q in z for v in q))
        for d, m, y, r in zip(A.DAYS, *z):
            row = next(w for w in rows if (w["account"], int(w["trading_days"])) == (name, d))
            row.update(sessions=len(x), days_with_a_trade=int((np.array(x) != 0).sum()), middle=round(m), yellow=round(y), red=round(r))
        print(pine[-1])
    with open(os.path.join(out, "alarm_bands.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    open(os.path.join(out, "pine.txt"), "w").write("\n".join(pine) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:4])
