#!/usr/bin/env python3
"""Is the recent stretch normal? (asked Dec 11 2026: "its been doing kinda bad lately is this normal?")

usage: ONR_OD_K=0.05 python3 -I recent_check.py FUT_DATA_DIR [SLIP_TICKS]
       FUT_DATA_DIR: the MNQ file with the newest sessions appended (append_yahoo.py's output, to Dec 10 2026)

1. The evaluation trade (a fresh Lucid 25K bracket each session, mae_test.eval_series at 0 slippage, as round 14's
   trades and the dry-stretch figures): the last 10 and 20 sessions' total against every 10- and 20-session window since
   Dec 2019 (the share of windows that did as badly or worse).
2. A Lucid 25K evaluation started on Dec 1 2026 (your first) and one started on Dec 10, replayed session by session with
   the plan's settings at SLIP_TICKS (default 0.75).
3. Every Lucid 25K evaluation started on a session in the last 8 weeks of the file: how many passed, failed or are still
   open, against the pass rate of all evaluations started since Dec 2019 that finished.
Prints the figures; writes nothing.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mae_test as M  # noqa: E402


def day(S, k):
    return str(np.datetime64(int(S.days[k]), "D"))


def main(fd, slip_ticks=0.75):
    M.init(fd)
    M.G.setdefault("chk", 0)
    S = M.G["S"]
    ser = M.eval_series(0.0)
    ks = [k for k, _, _, _ in ser]
    p = np.array([float(x) for _, x, _, _ in ser])
    print(f"evaluation trade, one a session: {day(S, ks[0])} to {day(S, ks[-1])} ({len(p)} sessions)")
    for n in (10, 20):
        w = np.convolve(p, np.ones(n), mode="valid")
        now = w[-1]
        print(f"  last {n} sessions ({day(S, ks[-n])} to {day(S, ks[-1])}): ${now:+,.0f}; {100 * np.mean(w <= now):.1f}% of the "
              f"{len(w)} {n}-session windows since Dec 2019 did as badly or worse; typical window ${np.median(w):+,.0f}")
    slip = 0.25 * slip_ticks
    kw = M.ek(25, slip)
    for start in ("2026-12-01", "2026-12-10"):
        k0 = next(k for k in range(len(S.days)) if day(S, k) == start)
        a = M.A.EvalAccount(S, **kw)
        out, res = [], None
        for k in range(k0, len(S.days)):
            p0, t0 = a.pnl, a.trades
            res = a.step(S.days[k])
            out.append(f"{day(S, k)} {'traded' if a.trades > t0 else 'no trade'} {a.pnl - p0:+.2f} (total {a.pnl:+.2f})"
                       + (f" {res}" if res else ""))
            if res is not None:
                break
        print(f"  a Lucid 25K evaluation started {start} ({slip_ticks:g} tick): " + "; ".join(out) + ("" if res else " (still open)"))
    k_last = len(S.days) - 1
    k_from = next(k for k in range(len(S.days)) if S.days[k] >= S.days[k_last] - 56)
    rec = {"pass": 0, "fail": 0, "open": 0}
    for k in range(k_from, len(S.days)):
        r, _, _, _ = M.run_ev(k, kw)
        rec[r if r in rec else "fail"] += 1
    allr = {"pass": 0, "fail": 0}
    for k in range(M.G["k0"], k_from):
        r, _, _, _ = M.run_ev(k, kw)
        if r in allr:
            allr[r] += 1
    print(f"  evaluations started {day(S, k_from)} to {day(S, k_last)}: passed {rec['pass']}, failed {rec['fail']}, still open "
          f"{rec['open']}; of all finished evaluations started before {day(S, k_from)}: "
          f"{100 * allr['pass'] / (allr['pass'] + allr['fail']):.1f}% passed ({allr['pass'] + allr['fail']})")


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 0.75)
