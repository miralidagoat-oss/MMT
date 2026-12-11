#!/usr/bin/env python3
"""Round 31 (PREREG_R31.md): when to start an evaluation (LucidFlex 25K as now; only the start day changes).

usage: ONR_OD_K=0.05 python3 -I r31_timing.py MNQ_DIR NQ1719_DIR OUT_DIR
"""
import csv
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import be_test as BT  # noqa: E402
import engine as E  # noqa: E402
import r24_orb as R24  # noqa: E402
import r7_accounts as X  # noqa: E402
import research4 as R4  # noqa: E402

KW = dict(R4.E_KW, size=25, slip=R24.SLIP)
RULES = ("every session (as now)", "T1 $600 under the high", "T2 after a loss", "T3 after two losses",
         "T4 ADR above its 60-session median", "T5 ADR below its 60-session median")
G = R24.G


def allowed(S):
    """For every session index, whether each rule allows a start there (information to the previous session only)."""
    n = len(S.days)
    x = np.zeros(n)
    for k in range(n):                         # the evaluation's first trade from a fresh start (account.EvalAccount)
        a = A.EvalAccount(S, **KW)
        a.step(S.days[k])
        x[k] = a.pnl
    cum = np.cumsum(x)
    high = np.maximum.accumulate(cum)
    traded = np.flatnonzero(x != 0)
    adr = np.array([S.S[int(d)]["adr"] for d in S.days])
    ok = {r: np.zeros(n, bool) for r in RULES}
    for k in range(n):
        ok[RULES[0]][k] = True
        if k >= 1:
            ok[RULES[1]][k] = high[k - 1] - cum[k - 1] >= 600.0
            prev = traded[traded < k]
            ok[RULES[2]][k] = len(prev) >= 1 and x[prev[-1]] < 0
            ok[RULES[3]][k] = len(prev) >= 2 and x[prev[-1]] < 0 and x[prev[-2]] < 0
        if k >= 60 and np.isfinite(adr[k]):
            med = np.nanmedian(adr[k - 60:k])
            ok[RULES[4]][k] = adr[k] > med
            ok[RULES[5]][k] = adr[k] < med
    return ok


def job(a):
    period, rule = a
    S = G[period + "_S"]
    ok = G[period + "_ok"][rule]
    ks_ = R24.period_ks(S, period)
    res = {}
    for k in ks_:
        r = A.run_eval(S, k, **KW)
        res[k] = (r["result"], r["k_end"], r["days"])
    starts = [k for k in ks_ if ok[k]]
    fin = [res[k] for k in starts if res[k][0] != "open"]
    pas = [v[2] for v in fin if v[0] == "pass"]
    tp = ts = 0
    inp = set(ks_)
    for off in range(20):
        s0 = ks_[0] + off
        s, last, p = s0, None, 0
        while True:
            while s in inp and not ok[s]:
                s += 1
            if s not in inp or res[s][0] == "open":
                break
            p += res[s][0] == "pass"
            last = res[s][1]
            s = res[s][1] + 1
        if last is not None:
            tp, ts = tp + p, ts + last - s0 + 1
    return dict(period=period, rule=rule, started=len(fin), passed=len(pas), pass_pct=round(100 * len(pas) / len(fin), 2),
                chain_passes=tp, chain_sessions=ts, throughput=round(100 * tp / ts, 3),
                share_of_sessions_allowed=round(100 * np.mean([ok[k] for k in ks_]), 1))


def main(fd, fd_nq, out):
    assert E.OD_K == 0.05
    os.makedirs(out, exist_ok=True)
    for period, dd in (("A", fd), ("NQ", fd_nq)):
        D = X.R7.load(dd)
        G[period + "_S"], G[period + "_k0"] = D.S, BT.live_mask(D)[1]
        G[period + "_ok"] = allowed(D.S)
    G["B_S"], G["B_k0"], G["B_ok"] = G["A_S"], G["A_k0"], G["A_ok"]
    with get_context("fork").Pool(4) as p:
        rows = p.map(job, [(per, r) for per in ("A", "B", "NQ") for r in RULES], chunksize=1)
    with open(os.path.join(out, "candidates.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    by = {(r["period"], r["rule"]): r for r in rows}
    pr, th = R24.pr, R24.th
    now = {per: by[(per, RULES[0])] for per in ("A", "B", "NQ")}
    score = lambda r, per: (th(r) / th(now[per])) * (pr(r) / pr(now[per]))  # noqa: E731
    lines = [f"as now, {per}: {pr(now[per]):.2f}% / {th(now[per]):.3f}" for per in ("A", "B", "NQ")]
    for rule in RULES[1:]:
        a, b, q = (by[(per, rule)] for per in ("A", "B", "NQ"))
        lines.append(f"  {rule}: A {pr(a):.2f}% / {th(a):.3f} ({score(a, 'A'):.3f}); B {pr(b):.2f}% / {th(b):.3f} ({score(b, 'B'):.3f}); "
                     f"NQ {pr(q):.2f}% / {th(q):.3f} ({score(q, 'NQ'):.3f}); allowed on {a['share_of_sessions_allowed']}% of sessions (A)")
    qual = sorted([by[("A", r)] for r in RULES[1:] if pr(by[("A", r)]) >= pr(now["A"]) - 0.5 and th(by[("A", r)]) >= th(now["A"])
                   and score(by[("A", r)], "A") >= 1.05], key=lambda r: -score(r, "A"))
    lines.append(f"rule 1: {len(qual)} qualify")
    if qual:
        best, ok = qual[0], True
        for per in ("B", "NQ"):
            r = by[(per, best["rule"])]
            c1 = pr(r) >= pr(now[per]) - 0.5 and th(r) >= 0.95 * th(now[per]) and score(r, per) >= 1.05
            ok &= c1
            lines.append(f"rule 2, {per}: {best['rule']} {pr(r):.2f}% / {th(r):.3f}, score {score(r, per):.3f} -> {'holds' if c1 else 'fails'}")
        lines.append(f"pick: {best['rule']} -> " + ("confirmed (the plan comes next)" if ok else "fails confirmation"))
    else:
        lines.append("no rule qualifies on half A: the round ends")
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
