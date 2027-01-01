#!/usr/bin/env python3
"""Does the check notice a mistake? Plants one mistake at a time into a copy of the indicator (in memory) and runs parts of pine_panel.py and pine_check.py on it. Dec 30 2026, v2.9.

usage: ONR_OD_K=0.05 python3 -I pine_mistakes.py DATA_DIR PINE_FILE OUT_FILE PART/PARTS
A mistake counts as noticed when a text of the panel or a day's trades differ. What the samples miss goes through all seven years of a funded Lucid 25K."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pine_check as C  # noqa: E402
import pine_panel as N  # noqa: E402
import pine_run as P  # noqa: E402
import r60_sim as M  # noqa: E402

MISTAKES = [
    ("smallest stop 10 points instead of 19", "float MINSTOP = 19.0", "float MINSTOP = 10.0"),
    ("commission forgotten in the closer stop", "float fit = (left - nF * COMM) / (nF * PV)", "float fit = left / (nF * PV)"),
    ("the account given up below $200", "float GIVEUP = (CLOSER ? 50.0 : 200.0) * M", "float GIVEUP = 200.0 * M"),
    ("the first hour's stop always the normal one", "iStp := iEnt - iSide * ibSd", "iStp := iEnt - iSide * 0.25 * adr"),
    ("the drive's stop always the normal one", "pStp := close - odSide * sdD", "pStp := close - odSide * 0.35 * adr"),
    ("the normal stop inside the fill bar", "iEnt - low >= ibSd) or (iSide == -1 and high - iEnt >= ibSd)", "iEnt - low >= 0.25 * adr) or (iSide == -1 and high - iEnt >= 0.25 * adr)"),
    ("a funded 25K takes the overnight trade", "((isFunded and SZ == 25) or skipBig)", "skipBig"),
    ("the closer stop at Topstep too", "closerOn and isFunded and not TS and SZ == 25", "closerOn and isFunded and SZ == 25"),
    ("the buy order a tick inside the first hour", "ibH + TK : na", "ibH - TK : na"),
    ("the drive's money not counted", "usedRisk := usedRisk + pRisk", "usedRisk := usedRisk + 0.0"),
    ("two words missing in an instruction", "never moves back. Out", "never moves. Out"),
    ("the drive named until 6:55 instead of 6:50", "else if m < 590", "else if m < 595"),
    ("the drive's trigger rounded to the nearest tick", "f_pts(math.ceil(0.05 * adr / TK - 0.000001) * TK)", "f_pts(0.05 * adr)"),
    ("no WAIT on a bar that has not closed", "bool forming = not barstate.isconfirmed and", "bool forming = false and"),
    ("yesterday's instruction stays", 'lastMsg := "none since 3:00 PM PT"', "lastMsg := lastMsg"),
    ("the late chart names a drive on half days", "f_closedDay(sessNow) or f_halfDay(sessNow) or", "f_closedDay(sessNow) or"),
]


def main(folder, pine, out, part):
    q, n = map(int, part.split("/"))
    good = C.normal(open(pine, encoding="utf-8").read())
    nq, sec = C.feeds(folder)
    D0 = M.Data(folder, 0.0)
    D, days, made = D0.tup(), [int(d) for d in D0.S.days], C.Days(D0)
    first = np.searchsorted(nq.t, [d * 1440 - 360 for d in days])
    lines = []
    for i, (name, a, b) in enumerate(MISTAKES):
        if i % n != q:
            continue
        assert good.count(a) == 1, (name, good.count(a))
        text = good.replace(a, b)
        P._META = P.run(text, nq.cut(0, 50), sec).meta
        K, S = N.Count(), C.settings(P._META)
        N.sessions(text, nq, sec, folder, 0, 1, K, 400)
        N.instructions(text, nq, sec, folder, 0, 1, K, 200)
        N.clock(text, folder, sec, 0, 12, K)
        rng, bad = np.random.default_rng(5), 0
        pnl = next(t for t in P._META if t.startswith("P&L now"))
        for _ in range(60):                                            # funded accounts with $30 to $1,000 of cushion per $1,000, six sessions each
            k, c = int(rng.integers(40, len(days) - 8)), float(round(rng.uniform(30, 1000), 2))
            nm, inp, T = S[0] if rng.random() < 0.7 else S[int(rng.integers(len(S)))]
            mll = T[M.F_MLL]
            st = (c * mll / 1000 - mll, 0.0, 0)
            W = P.run(text, nq.cut(first[k], first[k + 6] + 1), sec, dict(inp, Phase="FUNDED", **{pnl: st[0]}))
            bad += len(C.compare(W, D, days, T, "FUNDED", only=set(days[k:k + 6]), st=st, closer=nm == "Lucid 25K", made=made)[1])
        more = ""
        if not K.bad and not bad:
            nm, inp, T = S[0]
            bad = len(C.compare(P.run(text, nq, sec, dict(inp, Phase="FUNDED")), D, days, T, "FUNDED", closer=True, made=made)[1])
            more = " (only in the seven years of a funded Lucid 25K)"
        lines.append(f"{'NOTICED' if K.bad or bad else 'MISSED '}  {name:48s} {bad:3d} days' trades{more}, {len(K.bad):4d} texts differ")
        print(lines[-1], flush=True)
    open(out, "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:5])
