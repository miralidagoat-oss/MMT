#!/usr/bin/env python3
"""Round 29 (PREREG_R29.md): the evaluation on MES, and MNQ or MES (LucidFlex 25K, 40% rule).

usage: ONR_OD_K=0.05 python3 -I r29_mes.py MNQ_DIR ES_FUT_NPZ NQ1719_DIR OUT_DIR
  MNQ_DIR: your MNQ file's folder (NQFUT*.npz + SPXUSD.npz, the long S&P input for the overnight score)
  ES_FUT_NPZ: S&P 500 futures 5-minute bars (t, o, h, l, c), Dec 2019 - Nov 2026
  NQ1719_DIR: NQ futures 2016-19 with the S&P 500 CFD (SPXUSD.npz, 1-minute), used as MES for those years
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
import research4 as R4  # noqa: E402

SLIP, COMM = R24.SLIP, A.COMM_RT
PV = {"nq": 2.0, "es": 5.0}
CANDS = ("MNQ as now", "M1 MES as now", "M2 MNQ as now, else MES drive", "M3 MES as now, else MNQ drive")
G = R24.G


def bracket(adr, cushion, best, pnl, R, cons, pv, comm, m):
    """account.eval_bracket (improved, k = 1, span 1, no daily limit) with the market's point value."""
    sl = min(600.0 * m * 1.0, cushion - 5.0 * m)
    need = max(R["target"], best / cons)
    tp = max(20.0 * m, min(R["target"] * cons * 1.0, max(need - pnl, 0.0) + 15.0 * m))
    n = int(max(1.0, min(float(R["evalmax"]), math.floor((sl + tp) / (1.0 * adr * pv) + 0.5))))
    sl = sl - n * comm
    return n, sl / (n * pv), tp / (n * pv)


class MixEval:
    """account.EvalAccount (Lucid 25K, 40% rule, improved, one trade a session) over two markets' sessions."""

    def __init__(self, Snq, Ses, mode):
        self.S = {"nq": Snq, "es": Ses}
        self.mode = mode
        self.R = A.RULES[25]
        self.m, self.cons, self.lock = 1.0, 0.4, 100.0
        self.pnl = self.peak = self.best = 0.0

    def legs(self):
        return {"MNQ as now": (("nq", "on"), ("nq", "od")), "M1 MES as now": (("es", "on"), ("es", "od")),
                "M2 MNQ as now, else MES drive": (("nq", "on"), ("nq", "od"), ("es", "od")),
                "M3 MES as now, else MNQ drive": (("es", "on"), ("es", "od"), ("nq", "od"))}[self.mode]

    def step(self, d):
        R, m = self.R, self.m
        fl = self.lock if self.peak >= R["mll"] + self.lock else self.peak - R["mll"]
        cushion = self.pnl - fl
        if cushion < 50.0 * m:
            return "dead"
        day, traded = 0.0, False
        for mk, leg in self.legs():
            S = self.S[mk]
            r = S.S.get(int(d))
            if r is None or np.isnan(r["adr"]):
                continue
            if leg == "on":
                side = S.on_side(d)
                if side == 0 or A.news_night(d):
                    continue
            else:
                if A.is_half(d):
                    continue
                side = S.od_side(d, 0.05)
                if side == 0:
                    continue
            n, sd, td = bracket(r["adr"], cushion, self.best, self.pnl, R, self.cons, PV[mk], COMM, m)
            E0 = r[leg]["E"] + side * SLIP
            px, _ = A.bracket_exit(r[leg]["w"], side, E0, sd, td, SLIP)
            if G.get("log") is not None:
                G["log"].append((mk, leg, int(d), side, E0, sd, td, px, n))
            day, traded = (px - E0) * side * n * PV[mk] - n * COMM, True
            break
        self.pnl += day
        if traded:
            self.best = max(self.best, day)
        if self.pnl <= fl:
            return "fail"
        self.peak = max(self.peak, self.pnl)
        if self.pnl >= max(R["target"], self.best / self.cons):
            return "pass"
        return None


def run_one(Snq, Ses, k0, mode):
    acct = MixEval(Snq, Ses, mode)
    for k in range(k0, len(Snq.days)):
        res = acct.step(Snq.days[k])
        if res == "dead":
            return "fail", k - 1, k - k0
        if res is not None:
            return res, k, k - k0 + 1
    return "open", len(Snq.days) - 1, len(Snq.days) - k0


def job(a):
    period, mode = a
    Snq, Ses = G[period + "_S"], G[period + "_ES"]
    ks_ = R24.period_ks(Snq, period)
    res = {k: run_one(Snq, Ses, k, mode) for k in ks_}
    if mode == "MNQ as now":
        for k in ks_:
            r = A.run_eval(Snq, k, **dict(R4.E_KW, size=25, slip=SLIP))
            assert (r["result"], r["k_end"]) == res[k][:2], (period, k, r, res[k])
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
    return dict(period=period, candidate=mode, started=len(fin), passed=len(pas), pass_pct=round(100 * len(pas) / len(fin), 2),
                chain_passes=tp, chain_sessions=ts, throughput=round(100 * tp / ts, 3), sessions_to_pass=med(pas),
                sessions_to_fail=med(fai), over_within_5_pct=round(100 * np.mean([v[2] <= 5 for v in fin]), 1))


def resample5(t, o, h, l, c):
    b = (t // 5) * 5
    idx = np.flatnonzero(np.r_[True, b[1:] != b[:-1]])
    end = np.r_[idx[1:] - 1, len(t) - 1]
    return b[idx], o[idx], np.maximum.reduceat(h, idx), np.minimum.reduceat(l, idx), c[end]


def main(fd, es_npz, fd_nq, out):
    assert E.OD_K == 0.05 and COMM == 1.0
    os.makedirs(out, exist_ok=True)
    D = X.R7.load(fd)
    G["A_S"], G["A_k0"] = D.S, BT.live_mask(D)[1]
    spx = E.load_npz(os.path.join(fd, "SPXUSD.npz"))
    G["A_ES"] = E.Sessions(E.load_npz(es_npz), spx, tf=5)
    Dn = X.R7.load(fd_nq)
    G["NQ_S"], G["NQ_k0"] = Dn.S, BT.live_mask(Dn)[1]
    cfd = E.load_npz(os.path.join(fd_nq, "SPXUSD.npz"))
    lo = int(np.datetime64("2016-11-01T00:00").astype("datetime64[m]").astype(np.int64))
    hi = int(np.datetime64("2019-07-01T00:00").astype("datetime64[m]").astype(np.int64))
    keep = (cfd[0] >= lo) & (cfd[0] < hi)
    G["NQ_ES"] = E.Sessions(resample5(*(a[keep] for a in cfd)), cfd, tf=5)
    G["B_S"], G["B_k0"], G["B_ES"] = G["A_S"], G["A_k0"], G["A_ES"]
    with get_context("fork").Pool(4) as p:
        rows = p.map(job, [(per, mode) for per in ("A", "B", "NQ") for mode in CANDS], chunksize=1)
    with open(os.path.join(out, "candidates.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    by = {(r["period"], r["candidate"]): r for r in rows}
    pr, th = R24.pr, R24.th
    now = {per: by[(per, "MNQ as now")] for per in ("A", "B", "NQ")}
    score = lambda r, per: (th(r) / th(now[per])) * (pr(r) / pr(now[per]))  # noqa: E731
    lines = ["check: MNQ as now through the mixed-market class equals account.run_eval on every start of A, B and the NQ years"]
    for per in ("A", "B", "NQ"):
        lines.append(f"MNQ as now, {per}: {pr(now[per]):.2f}% / {th(now[per]):.3f}")
    for mode in CANDS[1:]:
        a, b, q = (by[(per, mode)] for per in ("A", "B", "NQ"))
        lines.append(f"  {mode}: A {pr(a):.2f}% / {th(a):.3f} ({score(a, 'A'):.3f}); B {pr(b):.2f}% / {th(b):.3f} "
                     f"({score(b, 'B'):.3f}); NQ {pr(q):.2f}% / {th(q):.3f} ({score(q, 'NQ'):.3f})")
    qual = sorted([by[("A", mo)] for mo in CANDS[1:] if pr(by[("A", mo)]) >= pr(now["A"]) - 0.5
                   and th(by[("A", mo)]) >= th(now["A"]) and score(by[("A", mo)], "A") >= 1.05], key=lambda r: -score(r, "A"))
    lines.append(f"rule 1: {len(qual)} qualify")
    if qual:
        best, ok = qual[0], True
        for per in ("B", "NQ"):
            r = by[(per, best["candidate"])]
            c1 = pr(r) >= pr(now[per]) - 0.5 and th(r) >= 0.95 * th(now[per]) and score(r, per) >= 1.05
            ok &= c1
            lines.append(f"rule 2, {per}: {best['candidate']} {pr(r):.2f}% / {th(r):.3f} against {pr(now[per]):.2f}% / "
                         f"{th(now[per]):.3f}, score {score(r, per):.3f} -> {'holds' if c1 else 'fails'}")
        lines.append(f"pick: {best['candidate']} -> " + ("confirmed (the plan and the raw-bar check come next)" if ok else "fails confirmation"))
    else:
        lines.append("no candidate qualifies on half A: the round ends")
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:5])
