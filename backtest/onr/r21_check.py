#!/usr/bin/env python3
"""Round 21, a second calculation: as-now and the drive-0.10 lead (bracket as now) recomputed with account.run_eval
itself (the lead needs no bracket change: od_k=0.10 is an EvalAccount input, so none of r21_evals.py's code is used),
and the throughput from a slot loop written separately (session by session, a new evaluation the session after one ends,
or on the same session when the old one was abandoned before it). Every figure is compared with
results_r21/settings_slip0.75.csv.

usage: ONR_OD_K=0.05 python3 -I r21_check.py MNQ_DIR NQ1719_DIR RESULTS_R21_DIR
"""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import be_test as BT  # noqa: E402
import r7_accounts as X  # noqa: E402
import research4 as R4  # noqa: E402

SPLIT = "2022-12-01"
SLIP = 0.75 * 0.25


def slot(S, s0, in_period, kw):
    """One slot from session s0: (passes, sessions from s0 to the end of its last finished evaluation)."""
    passes, last_end, k = 0, None, s0
    acct = A.EvalAccount(S, **kw)
    while k < len(S.days):
        r = acct.step(S.days[k])
        if r is None:
            k += 1
            continue
        if r == "dead":                      # abandoned before session k: it ended on k - 1, the next one trades k
            last_end, nxt = k - 1, k
        else:
            passes += r == "pass"
            last_end, nxt = k, k + 1
        if nxt >= len(S.days) or not in_period(nxt):
            break
        acct, k = A.EvalAccount(S, **kw), nxt
    return passes, (0 if last_end is None else last_end - s0 + 1)


def main(fd, fd_nq, res_dir):
    ref = {(r["period"], r["legs"], float(r["drive"]), float(r["stop_cap"]), float(r["target_cap"])): r
           for r in csv.DictReader(open(os.path.join(res_dir, "settings_slip0.75.csv")))}
    n = 0
    for period, dd in (("A", fd), ("B", fd), ("NQ", fd_nq)):
        D = X.R7.load(dd)
        S = D.S
        k0 = BT.live_mask(D)[1]
        day = [str(np.datetime64(int(d), "D")) for d in S.days]
        if period == "A":
            inp = lambda k: k >= k0 and day[k] < SPLIT  # noqa: E731
        elif period == "B":
            inp = lambda k: day[k] >= SPLIT  # noqa: E731
        else:
            inp = lambda k: k >= k0  # noqa: E731
        ks = [k for k in range(len(S.days)) if inp(k)]
        for od_k in (0.05, 0.10):
            kw = dict(R4.E_KW, size=25, slip=SLIP, od_k=od_k)
            rs = [A.run_eval(S, k, **kw) for k in ks]
            fin = [r for r in rs if r["result"] != "open"]
            pas = [r["days"] for r in fin if r["result"] == "pass"]
            fai = [r["days"] for r in fin if r["result"] == "fail"]
            tp = ts = 0
            for off in range(20):
                p, s = slot(S, ks[0] + off, inp, kw)
                tp, ts = tp + p, ts + s
            mine = dict(started=len(fin), passed=len(pas), chain_passes=tp, chain_sessions=ts,
                        sessions_to_pass=float(np.median(pas)), sessions_to_fail=float(np.median(fai)),
                        over_within_5_pct=round(100 * np.mean([r["days"] <= 5 for r in fin]), 1))
            r = ref[(period, "now", od_k, 1.0, 1.0)]
            for c, v in mine.items():
                assert abs(float(r[c]) - v) < 1e-9, (period, od_k, c, r[c], v)
                n += 1
            print(f"{period} drive {od_k:g}: {len(pas)} of {len(fin)} passed ({100 * len(pas) / len(fin):.2f}%), "
                  f"{tp} passes in {ts} slot sessions ({100 * tp / ts:.3f} per 100) - agrees", flush=True)
    print(f"check: {n} figures of as-now and the drive-0.10 lead recomputed with account.run_eval and a separate slot "
          f"loop agree with settings_slip0.75.csv", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
