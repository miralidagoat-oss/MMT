#!/usr/bin/env python3
"""The indicator's live alarm, one line of levels for every account type (v2.8; until v2.7.6 one 50K line was scaled to every size).

usage: ONR_OD_K=0.05 python3 -I alarm28.py DATA_DIR OUT_DIR
One funded place trades every day at the size and within the budget of its account type (fresh cushion, overnight + drive + first hour), Nov 15 2021 - Nov 20 2026,
with the plan's $1.00 commission and 0.75 tick lost on every fill.
20,000 paths of 10-session blocks: the middle, the lowest 5% (yellow) and the lowest 1% (red) after 20, 40, 60, 120 and 250 trading days.
Writes alarm_bands.csv and pine.txt (the lines as they stand in the indicator)."""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import pine_check as C  # noqa: E402
import r60_sim as M  # noqa: E402

DAYS, PATHS, BLOCK = (20, 40, 60, 120, 250), 20000, 10


def daily(D, T, rows):
    out = np.zeros(len(rows))
    for i, r in enumerate(rows):
        if not np.isnan(D[0][r]):
            n = max(1.0, min(T[M.F_MAXN], np.floor(T[M.F_REF] / D[0][r] + 0.5)))
            room = min(T[M.F_BUDGET], T[M.F_MLL] * 0.99)
            out[i] = M.book_day(D, r, n, room, 7)[1]
    return out


def bands(x, seed=28):
    """(middle, lowest 5%, lowest 1%) after DAYS trading days"""
    rng = np.random.default_rng(seed)
    nb = DAYS[-1] // BLOCK
    s = rng.integers(0, len(x) - BLOCK + 1, (PATHS, nb))
    w = np.cumsum(x[(s[:, :, None] + np.arange(BLOCK)).reshape(PATHS, -1)], axis=1)
    return [[float(np.percentile(w[:, d - 1], p)) for d in DAYS] for p in (50, 5, 1)]


def main(folder, out):
    assert E.OD_K == 0.05
    X = M.Data(folder, 0.75 * 0.25)                   # three quarters of a tick (0.25 points) lost on every fill, as in the plan
    D = X.tup()
    a, b = (int(np.searchsorted(X.day, (np.datetime64(d) - np.datetime64("1970-01-01")).astype(int))) for d in ("2021-11-15", "2026-11-21"))
    rows = np.arange(a, b)
    types = {f"Lucid {s}K": r for s, r in C.LUCID.items()}
    types.update({f"Topstep {s}K": r for s, r in C.MONTHLY.items()})
    types.update({f"Topstep {s}K Static": r for s, r in C.STATIC.items()})
    os.makedirs(out, exist_ok=True)
    table, pine = [], []
    for n, T in types.items():
        x = daily(D, T, rows)
        z = bands(x)
        pine.append(f"{n}: " + ",".join(f"{v:.0f}" for q in z for v in q))
        for d, m, y, r in zip(DAYS, *z):
            table.append(dict(account=n, sessions=len(rows), days_with_a_trade=int((x != 0).sum()), trading_days=d, middle=round(m), yellow=round(y), red=round(r)))
        print(f"{n:22s} mean a day {x.mean():7.2f}  middle {' '.join(f'{v:8,.0f}' for v in z[0])} | yellow {' '.join(f'{v:8,.0f}' for v in z[1])} | red {' '.join(f'{v:8,.0f}' for v in z[2])}")
    with open(os.path.join(out, "alarm_bands.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, table[0].keys())
        w.writeheader()
        w.writerows(table)
    open(os.path.join(out, "pine.txt"), "w").write("\n".join(pine) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:3])
