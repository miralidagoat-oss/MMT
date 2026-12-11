#!/usr/bin/env python3
"""Round 25 (PREREG_R25.md): tight brackets with more contracts in the evaluation (Lucid 25K, Lucid 50K, Topstep 50K).

usage: ONR_OD_K=0.05 python3 -I r25_tight.py screen MNQ_DIR NQ1719_DIR OUT_DIR
Writes OUT_DIR/candidates.csv and OUT_DIR/decision.txt.
"""
import csv
import math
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

TYPES = ("L25f", "L50f", "T50n")
S_GRID = (0.08, 0.10, 0.15, 0.20, 0.30)
N_GRID = (1, 2, 3, 4)
CANDS = [("as now", None, None, None)] + [(f"tight s{s:g} n{n}{' +overnight' if o else ''}", s, n, o)
                                          for o in (True, False) for s in S_GRID for n in N_GRID]
G = R24.G


class TightEval(R24.RaceEval):
    """account.EvalAccount's bookkeeping (as in r24_orb.RaceEval) with the tight drive trade in place of the 09:35 bracket."""

    def __init__(self, S, s=None, n=None, overnight=True, **kw):
        super().__init__(S, strat="as now", **kw)
        self.s_adr, self.n_base, self.overnight = s, n, overnight

    def _tight(self, d, r, side, room, pnl_now):
        adr, m = r["adr"], self.m
        risk1 = (self.s_adr * adr + self.slip) * A.PV + self.comm
        n = min(int(round(self.n_base * m)), int(math.floor(room / risk1)))
        if n < 1:
            return None
        need = max(self.R["target"], self.best / self.cons)
        cap = self.R["target"] * self.cons
        td = min(1.0 * adr, cap / (n * A.PV), (max(need - pnl_now, 0.0) + 15.0 * m) / (n * A.PV))
        E0 = r["od"]["E"] + side * self.slip
        px, _ = A.bracket_exit(r["od"]["w"], side, E0, self.s_adr * adr, td, self.slip)
        if G.get("log") is not None:
            G["log"].append(("od", int(d), side, E0, self.s_adr * adr, td, self.slip, px, n))
        return (px - E0) * side * n * A.PV - n * self.comm

    def step(self, d):
        if self.s_adr is None:
            return super().step(d)
        S, r = self.S, self.S.S[d]
        if self.d0 is None:
            self.d0 = int(d)
        if self.max_days is not None and int(d) - self.d0 >= self.max_days:
            return "fail"
        fl = self.lock if self.peak >= self.R["mll"] + self.lock else self.peak - self.R["mll"]
        cushion = self.pnl - fl
        if cushion < 50.0 * self.m:
            return "dead"
        day, traded, adr, m = 0.0, False, r["adr"], self.m
        self.dll_left = self.dll
        if not np.isnan(adr):
            half = self.improved and A.is_half(d)
            so = S.on_side(d)
            so = so if (so != 0 and not (self.news and A.news_night(d))) else 0
            sd = 0 if half else S.od_side(d, self.od_k)
            if self.overnight and so != 0:
                day = self._bracket(d, r, "on", so, cushion, self.pnl)
                traded = True
            elif sd != 0:
                room = cushion - 5.0 * m
                if self.dll is not None:
                    room = min(room, self.dll)
                v = self._tight(d, r, sd, room, self.pnl)
                if v is not None:
                    day, traded = v, True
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


def run_one(S, k0, c, cand):
    _, s, n, o = cand
    acct = TightEval(S, s=s, n=n, overnight=o if o is not None else True, **R24.ek_of(c))
    for k in range(k0, len(S.days)):
        res = acct.step(S.days[k])
        if res == "dead":
            return "fail", k - 1, k - k0
        if res is not None:
            return res, k, k - k0 + 1
    return "open", len(S.days) - 1, len(S.days) - k0


def job(a):
    period, c, ci = a
    S, cand = G[period + "_S"], CANDS[ci]
    ks_ = R24.period_ks(S, period)
    res = {k: run_one(S, k, c, cand) for k in ks_}
    if cand[0] == "as now":
        for k in ks_:
            r = A.run_eval(S, k, **R24.ek_of(c))
            assert (r["result"], r["k_end"]) == res[k][:2], (period, c, k, r, res[k])
    fin = [v for v in res.values() if v[0] != "open"]
    pas = [v[2] for v in fin if v[0] == "pass"]
    fai = [v[2] for v in fin if v[0] == "fail"]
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
    med = lambda v: float(np.median(v)) if v else float("nan")  # noqa: E731
    return dict(period=period, type=c, candidate=cand[0], started=len(fin), passed=len(pas),
                pass_pct=round(100 * len(pas) / len(fin), 2) if fin else float("nan"), chain_passes=tp, chain_sessions=ts,
                throughput=round(100 * tp / ts, 3) if ts else float("nan"), sessions_to_pass=med(pas), sessions_to_fail=med(fai),
                over_within_5_pct=round(100 * np.mean([v[2] <= 5 for v in fin]), 1) if fin else float("nan"))


def screen(fd, fd_nq, out):
    assert E.OD_K == 0.05 and R24.COMM == 1.0
    os.makedirs(out, exist_ok=True)
    for period, dd in (("A", fd), ("NQ", fd_nq)):
        D = X.R7.load(dd)
        G[period + "_S"], G[period + "_k0"] = D.S, BT.live_mask(D)[1]
    G["B_S"], G["B_k0"] = G["A_S"], G["A_k0"]
    with get_context("fork").Pool(4) as p:
        rows = p.map(job, [(per, c, ci) for per in ("A", "B", "NQ") for c in TYPES for ci in range(len(CANDS))], chunksize=2)
    with open(os.path.join(out, "candidates.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    pr, th = R24.pr, R24.th
    by = {(r["period"], r["type"], r["candidate"]): r for r in rows}
    lines = ["check: as-now through the race class equals account.run_eval with each type's rules on every start"]
    picks = []
    for c in TYPES:
        now = {per: by[(per, c, "as now")] for per in ("A", "B", "NQ")}
        score = lambda r, per: (th(r) / th(now[per])) * (pr(r) / pr(now[per]))  # noqa: E731
        lines.append(f"{c}: as now A {pr(now['A']):.2f}% / {th(now['A']):.3f}; B {pr(now['B']):.2f}% / {th(now['B']):.3f}; "
                     f"NQ {pr(now['NQ']):.2f}% / {th(now['NQ']):.3f}")
        rowsA = sorted([by[("A", c, k[0])] for k in CANDS[1:]], key=lambda r: -score(r, "A"))
        for r in rowsA[:8]:
            b, q = by[("B", c, r["candidate"])], by[("NQ", c, r["candidate"])]
            lines.append(f"  {r['candidate']}: A {pr(r):.2f}% / {th(r):.3f} (score {score(r, 'A'):.3f}); B {pr(b):.2f}% / "
                         f"{th(b):.3f} ({score(b, 'B'):.3f}); NQ {pr(q):.2f}% / {th(q):.3f} ({score(q, 'NQ'):.3f})")
        qual = [r for r in rowsA if pr(r) >= pr(now["A"]) - 0.5 and th(r) >= th(now["A"]) and score(r, "A") >= 1.05]
        lines.append(f"  rule 1 ({c}): {len(qual)} of {len(rowsA)} qualify")
        if not qual:
            continue
        best = qual[0]
        ok = True
        for per in ("B", "NQ"):
            r = by[(per, c, best["candidate"])]
            c1 = pr(r) >= pr(now[per]) - 0.5 and th(r) >= 0.95 * th(now[per]) and score(r, per) >= 1.05
            ok &= c1
            lines.append(f"  rule 2 ({c}, {per}): {best['candidate']} {pr(r):.2f}% against {pr(now[per]):.2f}%, "
                         f"{th(r):.3f} against {th(now[per]):.3f}, score {score(r, per):.3f} -> {'holds' if c1 else 'fails'}")
        lines.append(f"  pick ({c}): {best['candidate']} -> " + ("confirmed" if ok else "fails confirmation"))
        if ok:
            picks.append((c, best["candidate"]))
    lines.append("confirmed picks: " + ("; ".join(f"{c}={s}" for c, s in picks) if picks else "none: the round ends"))
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    screen(sys.argv[2], sys.argv[3], sys.argv[4])
