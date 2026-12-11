#!/usr/bin/env python3
"""Round 23, a second calculation: as-now (account.run_eval itself) and two candidates (the pick, and the meta-labeled
book at 0.60) run through a separately written slot loop in half A, half B and the NQ years; pass rate, passes, slot
sessions and the medians compared with results_r23/candidates.csv.

usage: ONR_OD_K=0.05 python3 -I r23_check.py MNQ_DIR NQ1719_DIR RESULTS_R23_DIR
"""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import r23_strats as R23  # noqa: E402
import research4 as R4  # noqa: E402

SPLIT = "2022-12-01"
CANDS = ("B2 overnight, else intraday momentum", "C meta-labeled book 0.60")


def slot(S, s0, in_period, make):
    passes, last_end, k = 0, None, s0
    acct = make()
    while k < len(S.days):
        r = acct.step(S.days[k])
        if r is None:
            k += 1
            continue
        if r == "dead":
            last_end, nxt = k - 1, k
        else:
            passes += r == "pass"
            last_end, nxt = k, k + 1
        if nxt >= len(S.days) or not in_period(nxt):
            break
        acct, k = make(), nxt
    return passes, (0 if last_end is None else last_end - s0 + 1)


def outcome(S, k0, make):
    acct = make()
    for k in range(k0, len(S.days)):
        r = acct.step(S.days[k])
        if r == "dead":
            return "fail", k - k0
        if r is not None:
            return r, k - k0 + 1
    return "open", len(S.days) - k0


def main(fd, fd_nq, res_dir):
    ref = {(r["period"], r["candidate"]): r for r in csv.DictReader(open(os.path.join(res_dir, "candidates.csv")))}
    R23.prepare(fd, fd_nq)
    n = 0
    for period in ("A", "B", "NQ"):
        S, k0 = R23.G[period + "_S"], R23.G[period + "_k0"]
        day = [str(np.datetime64(int(d), "D")) for d in S.days]
        inp = {"A": lambda k: k >= k0 and day[k] < SPLIT, "B": lambda k: day[k] >= SPLIT, "NQ": lambda k: k >= k0}[period]
        ks = [k for k in range(len(S.days)) if inp(k)]
        sigs = R23.G["sig_nq" if period == "NQ" else "sig"]
        makers = [("as now", lambda: A.EvalAccount(S, **dict(R4.E_KW, size=25, slip=R23.SLIP)))]
        makers += [(c, (lambda c=c: R23.StratEval(S, sigs[c]))) for c in CANDS]
        for cand, make in makers:
            res = [outcome(S, k, make) for k in ks]
            fin = [r for r in res if r[0] != "open"]
            pas = [r[1] for r in fin if r[0] == "pass"]
            fai = [r[1] for r in fin if r[0] == "fail"]
            tp = ts = 0
            for off in range(20):
                p, s = slot(S, ks[0] + off, inp, make)
                tp, ts = tp + p, ts + s
            mine = dict(started=len(fin), passed=len(pas), chain_passes=tp, chain_sessions=ts,
                        sessions_to_pass=float(np.median(pas)), sessions_to_fail=float(np.median(fai)),
                        over_within_5_pct=round(100 * np.mean([r[1] <= 5 for r in fin]), 1))
            r = ref[(period, cand)]
            for c, v in mine.items():
                assert abs(float(r[c]) - v) < 1e-9, (period, cand, c, r[c], v)
                n += 1
            print(f"{period} {cand}: {len(pas)} of {len(fin)} passed ({100 * len(pas) / len(fin):.2f}%), {tp} passes in {ts} "
                  f"slot sessions ({100 * tp / ts:.3f} per 100) - agrees", flush=True)
    print(f"check: {n} figures of as-now, {CANDS[0]} and {CANDS[1]} recomputed with a separate slot loop agree with "
          f"candidates.csv", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
