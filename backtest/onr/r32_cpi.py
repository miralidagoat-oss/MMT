#!/usr/bin/env python3
"""Round 32 (PREREG_R32.md): CPI mornings in the evaluation's news rule (LucidFlex 25K, 40% rule).

usage: ONR_OD_K=0.05 python3 -I r32_cpi.py MNQ_DIR NQ1719_DIR OUT_DIR
"""
import csv
import datetime as dt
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

HERE = os.path.dirname(os.path.abspath(__file__))
CPI = {int((dt.date.fromisoformat(x.strip()) - dt.date(1970, 1, 1)).days)
       for x in open(os.path.join(HERE, "cpi_dates.txt")) if x.strip() and not x.startswith("#")}
CANDS = {"as now": (False, False), "N1 no overnight trade into CPI": (True, False),
         "N2 no drive on CPI sessions": (False, True), "N3 both": (True, True)}
KW = dict(R4.E_KW, size=25, slip=R24.SLIP)
G = R24.G


class CpiEval(A.EvalAccount):
    """account.EvalAccount.step (non-book branch, line for line) with CPI sessions added to the news rule."""

    def __init__(self, S, skip_on=False, skip_od=False, **kw):
        super().__init__(S, **kw)
        self.skip_on, self.skip_od = skip_on, skip_od

    def step(self, d):
        S, r = self.S, self.S.S[d]
        fl = self.lock if self.peak >= self.R["mll"] + self.lock else self.peak - self.R["mll"]
        cushion = self.pnl - fl
        if cushion < 50.0 * self.m:
            return "dead"
        day, traded, adr = 0.0, False, r["adr"]
        cpi = int(d) in CPI
        if not np.isnan(adr):
            side = S.on_side(d)
            if side != 0 and not (self.news and A.news_night(d)) and not (self.skip_on and cpi):
                n, sd, td = A.eval_bracket(adr, cushion, self.best, self.pnl, self.cons, self.span, self.improved,
                                           self.comm, self.size, self.risk_k, R=self.R, dll=self.dll)
                Ev = r["on"]["E"] + side * self.slip
                px, _ = A.bracket_exit(r["on"]["w"], side, Ev, sd, td, self.slip)
                day, traded = (px - Ev) * side * n * A.PV - n * self.comm, True
            if not traded and not (self.improved and A.is_half(d)) and not (self.skip_od and cpi):
                side = S.od_side(d, self.od_k)
                if side != 0:
                    n, sd, td = A.eval_bracket(adr, cushion, self.best, self.pnl, self.cons, self.span, self.improved,
                                               self.comm, self.size, self.risk_k, R=self.R, dll=self.dll)
                    Ev = r["od"]["E"] + side * self.slip
                    px, _ = A.bracket_exit(r["od"]["w"], side, Ev, sd, td, self.slip)
                    day, traded = (px - Ev) * side * n * A.PV - n * self.comm, True
        self.trades += traded
        self.pnl += day
        if traded:
            self.best = max(self.best, day)
        if self.pnl <= fl:
            return "fail"
        self.peak = max(self.peak, self.pnl)
        if self.pnl >= max(self.R["target"], self.best / self.pass_cons):
            return "pass"
        return None


def run_one(S, k0, flags):
    acct = CpiEval(S, skip_on=flags[0], skip_od=flags[1], **KW)
    for k in range(k0, len(S.days)):
        res = acct.step(S.days[k])
        if res == "dead":
            return "fail", k - 1, k - k0
        if res is not None:
            return res, k, k - k0 + 1
    return "open", len(S.days) - 1, len(S.days) - k0


def job(a):
    period, name = a
    S = G[period + "_S"]
    ks_ = R24.period_ks(S, period)
    res = {k: run_one(S, k, CANDS[name]) for k in ks_}
    if name == "as now":
        for k in ks_:
            r = A.run_eval(S, k, **KW)
            assert (r["result"], r["k_end"]) == res[k][:2], (period, k, r, res[k])
    fin = [v for v in res.values() if v[0] != "open"]
    pas = [v[2] for v in fin if v[0] == "pass"]
    tp = ts = 0
    for off in range(20):
        s = start = ks_[0] + off
        last, p = None, 0
        while s in res and res[s][0] != "open":
            p += res[s][0] == "pass"
            last = res[s][1]
            s = res[s][1] + 1
        if last is not None:
            tp, ts = tp + p, ts + last - start + 1
    return dict(period=period, candidate=name, started=len(fin), passed=len(pas), pass_pct=round(100 * len(pas) / len(fin), 2),
                chain_passes=tp, chain_sessions=ts, throughput=round(100 * tp / ts, 3))


def main(fd, fd_nq, out):
    assert E.OD_K == 0.05
    os.makedirs(out, exist_ok=True)
    for period, dd in (("A", fd), ("NQ", fd_nq)):
        D = X.R7.load(dd)
        G[period + "_S"], G[period + "_k0"] = D.S, BT.live_mask(D)[1]
    G["B_S"], G["B_k0"] = G["A_S"], G["A_k0"]
    lines = []
    for per, nm in (("A", "MNQ file"), ("NQ", "NQ 2017-19")):
        S = G[per + "_S"]
        yrs = {}
        for d in S.days:
            if int(d) in CPI:
                y = str(np.datetime64(int(d), "D"))[:4]
                yrs[y] = yrs.get(y, 0) + 1
        lines.append(f"CPI sessions found, {nm}: " + ", ".join(f"{y} {n}" for y, n in sorted(yrs.items())))
    with get_context("fork").Pool(4) as p:
        rows = p.map(job, [(per, n) for per in ("A", "B", "NQ") for n in CANDS], chunksize=1)
    with open(os.path.join(out, "candidates.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    by = {(r["period"], r["candidate"]): r for r in rows}
    pr, th = R24.pr, R24.th
    now = {per: by[(per, "as now")] for per in ("A", "B", "NQ")}
    score = lambda r, per: (th(r) / th(now[per])) * (pr(r) / pr(now[per]))  # noqa: E731
    lines.append("check: as now through the class equals account.run_eval on every start")
    lines += [f"as now, {per}: {pr(now[per]):.2f}% / {th(now[per]):.3f}" for per in ("A", "B", "NQ")]
    names = [n for n in CANDS if n != "as now"]
    for n in names:
        a, b, q = (by[(per, n)] for per in ("A", "B", "NQ"))
        lines.append(f"  {n}: A {pr(a):.2f}% / {th(a):.3f} ({score(a, 'A'):.3f}); B {pr(b):.2f}% / {th(b):.3f} ({score(b, 'B'):.3f}); "
                     f"NQ {pr(q):.2f}% / {th(q):.3f} ({score(q, 'NQ'):.3f})")
    qual = sorted([by[("A", n)] for n in names if pr(by[("A", n)]) >= pr(now["A"]) - 0.5 and th(by[("A", n)]) >= th(now["A"])
                   and score(by[("A", n)], "A") >= 1.05], key=lambda r: -score(r, "A"))
    lines.append(f"rule 1: {len(qual)} qualify")
    if qual:
        best, ok = qual[0], True
        for per in ("B", "NQ"):
            r = by[(per, best["candidate"])]
            c1 = pr(r) >= pr(now[per]) - 0.5 and th(r) >= 0.95 * th(now[per]) and score(r, per) >= 1.05
            ok &= c1
            lines.append(f"rule 2, {per}: {best['candidate']} {pr(r):.2f}% / {th(r):.3f}, score {score(r, per):.3f} -> {'holds' if c1 else 'fails'}")
        lines.append(f"pick: {best['candidate']} -> " + ("confirmed (the plan comes next)" if ok else "fails confirmation"))
    else:
        lines.append("no candidate qualifies on half A: the round ends")
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
