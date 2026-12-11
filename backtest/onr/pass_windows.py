#!/usr/bin/env python3
"""How often has an 8-week run of evaluations done as badly as the latest one? (Dec 11 2026)

usage: ONR_OD_K=0.05 python3 -I pass_windows.py FUT_DATA_DIR [SLIP_TICKS]       (SLIP_TICKS default 0.75)

A Lucid 25K evaluation (the plan's settings, mae_test.run_ev) started on every session of FUT_DATA_DIR; for every
session, the share passed of the finished evaluations started in the 56 days to it (windows with 20 or more finished).
Prints the latest window's share, the share of windows at or below it, and the periods that had such a window.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mae_test as M  # noqa: E402


def main(fd, slip_ticks=0.75):
    M.init(fd)
    M.G.setdefault("chk", 0)
    S = M.G["S"]
    kw = M.ek(25, 0.25 * slip_ticks)
    res = [(k, M.run_ev(k, kw)[0]) for k in range(M.G["k0"], len(S.days))]

    def day(k):
        return str(np.datetime64(int(S.days[k]), "D"))
    ds = np.array([int(S.days[k]) for k, _ in res])
    out = np.array([1 if r == "pass" else (0 if r in ("fail", "dead") else -1) for _, r in res])
    rates, ends = [], []
    for i in range(len(res)):
        w = out[np.searchsorted(ds, ds[i] - 56):i + 1]
        fin = w[w >= 0]
        if len(fin) >= 20:
            rates.append(fin.mean())
            ends.append(i)
    rates = np.array(rates)
    now = rates[-1]
    print(f"latest 8-week window ending {day(res[ends[-1]][0])}: {100 * now:.1f}% passed; windows since Dec 2019: "
          f"{len(rates)}; share at or below: {100 * np.mean(rates <= now + 1e-9):.1f}%; median {100 * np.median(rates):.1f}%; "
          f"lowest {100 * rates.min():.1f}% (window ending {day(res[ends[int(np.argmin(rates))]][0])})")
    low = [day(res[ends[j]][0]) for j in range(len(rates)) if rates[j] <= now + 1e-9]
    eps, prev = [], None
    for d in low:
        if prev is None or (np.datetime64(d) - np.datetime64(prev)).astype(int) > 30:
            eps.append([d, d])
        else:
            eps[-1][1] = d
        prev = d
    print("periods with an 8-week window this bad or worse:", eps)


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 0.75)
