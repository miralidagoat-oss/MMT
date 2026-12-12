#!/usr/bin/env python3
"""Forward test (FORWARD_TEST.md): the baseline evaluation and two leads on sessions after Nov 20 2026.

usage: ONR_OD_K=0.05 python3 -I forward_track.py DATA_DIR OUT_DIR [FIRST_NEW_SESSION]   (default 2026-11-23)
DATA_DIR: NQFUT.npz, NQFUT_V.npz and SPXUSD.npz through the latest session (see FORWARD_TEST.md).
"""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import engine as E  # noqa: E402
import r31_timing as R31  # noqa: E402
import r33_simple as R33  # noqa: E402

R7 = R33.R7
KW = R33.KW


def main(fd, out, first="2026-11-23"):
    assert E.OD_K == 0.05 and A.COMM_RT == 1.0
    os.makedirs(out, exist_ok=True)
    D = R7.load(fd)
    S = D.S
    idx = {int(d): i for i, d in enumerate(D.days)}
    days = [str(np.datetime64(int(d), "D")) for d in S.days]
    new = [k for k in range(len(S.days)) if days[k] >= first]
    ok_t1 = R31.allowed(S)["T1 $600 under the high"]
    rows = []
    for k in new:
        b = A.run_eval(S, k, **KW)
        s1 = R33.run_one(S, D, idx, k, "S1 failed-drive reversal")
        a0 = A.EvalAccount(S, **KW)
        a0.step(S.days[k])
        a1 = R33.SimpleEval(S, mode="S1 failed-drive reversal", D=D, idx=idx, **KW)
        a1.step(S.days[k])
        rows.append(dict(session=days[k], baseline=b["result"], baseline_sessions=b["days"], lead1=s1[0], lead1_sessions=s1[2],
                         lead2_allowed=bool(ok_t1[k]), baseline_first_day=round(a0.pnl, 2), lead1_first_day=round(a1.pnl, 2)))
    tag = days[new[-1]] if new else first
    with open(os.path.join(out, f"forward_{tag}.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    def tally(res):
        fin = [r for r in res if r != "open"]
        p = sum(r == "pass" for r in fin)
        return f"{len(res)} started, {p} passed, {len(fin) - p} failed, {len(res) - len(fin)} open" + \
            (f", {100 * p / len(fin):.1f}% of the finished passed" if fin else "")
    lines = [f"forward run through {tag} ({len(new)} new sessions from {first}; judged after 120 with 60 finished per arm):",
             "  baseline (as now): " + tally([r["baseline"] for r in rows]),
             "  lead 1 (failed-drive reversal): " + tally([r["lead1"] for r in rows]),
             "  lead 2 (start only $600+ under the high): " + tally([r["baseline"] for r in rows if r["lead2_allowed"]]),
             f"  lead 1 first-day results minus the baseline's, summed over the new sessions: "
             f"{sum(r['lead1_first_day'] - r['baseline_first_day'] for r in rows):+,.2f} $"]
    with open(os.path.join(out, "forward_log.txt"), "a") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
