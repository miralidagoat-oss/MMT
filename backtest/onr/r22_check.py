#!/usr/bin/env python3
"""Round 22, a second calculation: as-now (account.run_eval itself) and race-optimal policy I (rebuilt by r22_race.py's
solver from half A) run through a separately written slot loop in half A, half B and the NQ years: pass rate, passes,
slot sessions and the medians compared with results_r22/candidates.csv; then policy I's half-B trades recomputed on the
raw bars and its results re-derived with Lucid's rules written out separately.

usage: ONR_OD_K=0.05 python3 -I r22_check.py MNQ_DIR NQ1719_DIR RESULTS_R22_DIR I
"""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import be_test as BT  # noqa: E402
import r22_race as R22  # noqa: E402
import r7_accounts as X  # noqa: E402
import research4 as R4  # noqa: E402

SPLIT = "2022-12-01"


def slot(S, s0, in_period, make):
    """One slot from session s0, session by session: (passes, sessions to the end of its last finished evaluation)."""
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


def main(fd, fd_nq, res_dir, li):
    ref = {(r["period"], r["candidate"]): r for r in csv.DictReader(open(os.path.join(res_dir, "candidates.csv")))}
    D = X.R7.load(fd)
    R22.G["A_k0"] = BT.live_mask(D)[1]
    grid = R22.grid_for(25)
    info, xo, xd = R22.tables(D.S, R22.period_ks(D.S, "A"), grid, A.RULES[25])
    pol, _, _, _ = R22.solve(grid, R22.Model(grid, info, xo, xd), R22.LAMBDAS[li], R22.asnow_grid(grid))
    policy = R22.DPPolicy(grid, pol)
    name = f"race-optimal lambda {R22.LAMBDAS[li]:.4f}"
    n = 0
    for period, dd in (("A", fd), ("B", fd), ("NQ", fd_nq)):
        Dp = X.R7.load(dd)
        S, k0 = Dp.S, BT.live_mask(Dp)[1]
        day = [str(np.datetime64(int(d), "D")) for d in S.days]
        inp = {"A": lambda k: k >= k0 and day[k] < SPLIT, "B": lambda k: day[k] >= SPLIT, "NQ": lambda k: k >= k0}[period]
        ks = [k for k in range(len(S.days)) if inp(k)]
        for cand, make in (("as now", lambda: A.EvalAccount(S, **dict(R4.E_KW, size=25, slip=R22.SLIP))),
                           (name, lambda: R22.PolicyEval(S, policy))):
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
    print(f"check: {n} figures of as-now and {name} recomputed with a separate slot loop agree with candidates.csv", flush=True)
    print(f"{name}: " + R22.raw_check(fd, policy).replace("the pick's", "the policy's"), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]))
