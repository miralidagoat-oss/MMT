#!/usr/bin/env python3
"""Round 33 (PREREG_R33.md): three simple day trades not tested before, each replacing only the evaluation's drive.

usage: ONR_OD_K=0.05 python3 -I r33_simple.py MNQ_DIR NQ1719_DIR OUT_DIR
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

R7 = X.R7
KW = dict(R4.E_KW, size=25, slip=R24.SLIP)
MODES = ("as now", "S1 failed-drive reversal", "S2 drive with a noon exit", "S3 15-minute drive")
NOON = 29                                        # od window bar 29 starts at 12:00 (bar 0 = 09:35)
G = R24.G


def stop_bar(w, side, E0, sd, td):
    """The bar index where engine.bracket_exit's stop fires (its own search), or None."""
    n = len(w.cmin)
    if n == 0:
        return None
    if side == 1:
        js = np.searchsorted(-w.cmin, -(E0 - sd), "left")
        jt = np.searchsorted(w.cmax, E0 + td + E.TK, "left") if np.isfinite(td) else n
    else:
        js = np.searchsorted(w.cmax, E0 + sd, "left")
        jt = np.searchsorted(-w.cmin, -(E0 - td - E.TK), "left") if np.isfinite(td) else n
    return int(js) if (js < n and js <= jt) else None


class SimpleEval(A.EvalAccount):
    """account.EvalAccount.step (non-book branch, line for line) with the drive replaced by S1, S2 or S3."""

    def __init__(self, S, mode="as now", D=None, idx=None, **kw):
        super().__init__(S, **kw)
        self.mode, self.D, self.idx = mode, D, idx

    def _br(self, adr, cushion, pnl):
        return A.eval_bracket(adr, cushion, self.best, pnl, self.cons, self.span, self.improved, self.comm, self.size,
                              self.risk_k, R=self.R, dll=self.dll)

    def _log(self, *rec):
        if G.get("log") is not None:
            G["log"].append(rec)

    def step(self, d):
        S, r = self.S, self.S.S[d]
        fl = self.lock if self.peak >= self.R["mll"] + self.lock else self.peak - self.R["mll"]
        cushion = self.pnl - fl
        if cushion < 50.0 * self.m:
            return "dead"
        day, traded, adr, m = 0.0, False, r["adr"], self.m
        if not np.isnan(adr):
            side = S.on_side(d)
            if side != 0 and not (self.news and A.news_night(d)):
                n, sd, td = self._br(adr, cushion, self.pnl)
                Ev = r["on"]["E"] + side * self.slip
                px, _ = A.bracket_exit(r["on"]["w"], side, Ev, sd, td, self.slip)
                self._log("on", int(d), side, Ev, sd, td, px, n, None)
                day, traded = (px - Ev) * side * n * A.PV - n * self.comm, True
            half = self.improved and A.is_half(d)
            if not traded and not half and self.mode != "S3 15-minute drive":
                side = S.od_side(d, self.od_k)
                if side != 0:
                    n, sd, td = self._br(adr, cushion, self.pnl)
                    Ev = r["od"]["E"] + side * self.slip
                    w = r["od"]["w"]
                    if self.mode == "S2 drive with a noon exit":
                        w = E.Win(w.o[:NOON], w.h[:NOON], w.l[:NOON], w.c[:NOON])
                    px, why = A.bracket_exit(w, side, Ev, sd, td, self.slip)
                    self._log("od" if self.mode != "S2 drive with a noon exit" else "od_noon", int(d), side, Ev, sd, td, px, n, None)
                    day, traded = (px - Ev) * side * n * A.PV - n * self.comm, True
                    if self.mode == "S1 failed-drive reversal" and why == "stop":
                        js = stop_bar(w, side, Ev, sd, td)
                        if js is not None and js < NOON:
                            c2 = cushion + day
                            if c2 - 5.0 * m >= 25.0 * m:
                                n2, sd2, td2 = self._br(adr, c2, self.pnl + day)
                                w2 = E.Win(w.o[js + 1:], w.h[js + 1:], w.l[js + 1:], w.c[js + 1:])
                                px2, _ = A.bracket_exit(w2, -side, px, sd2, td2, self.slip)
                                self._log("rev", int(d), -side, px, sd2, td2, px2, n2, js)
                                day += (px2 - px) * -side * n2 * A.PV - n2 * self.comm
            if not traded and not half and self.mode == "S3 15-minute drive" and "od" in r:
                i = self.idx[int(d)]
                c945, ro = self.D.C[i, R7.RTH0 + 2], self.D.ro[i]
                if np.isfinite(c945) and np.isfinite(ro) and abs(c945 - ro) >= 0.05 * adr:
                    side = 1 if c945 > ro else -1
                    o, h, l, c = (M_[i, R7.RTH0 + 3:R7.RTH1] for M_ in (self.D.O, self.D.H, self.D.L, self.D.C))
                    ok = np.isfinite(c)
                    if ok.any():
                        n, sd, td = self._br(adr, cushion, self.pnl)
                        Ev = c945 + side * self.slip
                        px, _ = A.bracket_exit(E.Win(o[ok], h[ok], l[ok], c[ok]), side, Ev, sd, td, self.slip)
                        self._log("d15", int(d), side, Ev, sd, td, px, n, None)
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


def run_one(S, D, idx, k0, mode):
    acct = SimpleEval(S, mode=mode, D=D, idx=idx, **KW)
    for k in range(k0, len(S.days)):
        res = acct.step(S.days[k])
        if res == "dead":
            return "fail", k - 1, k - k0
        if res is not None:
            return res, k, k - k0 + 1
    return "open", len(S.days) - 1, len(S.days) - k0


def job(a):
    period, mode = a
    S, D, idx = G[period + "_S"], G[period + "_D"], G[period + "_idx"]
    ks_ = R24.period_ks(S, period)
    res = {k: run_one(S, D, idx, k, mode) for k in ks_}
    if mode == "as now":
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
    return dict(period=period, candidate=mode, started=len(fin), passed=len(pas), pass_pct=round(100 * len(pas) / len(fin), 2),
                chain_passes=tp, chain_sessions=ts, throughput=round(100 * tp / ts, 3),
                sessions_to_pass=float(np.median(pas)))


def raw_check(fd, mode):
    import mae_test as M
    M.init(fd)
    S, D = M.G["S"], M.G["D"]
    idx = {int(d): i for i, d in enumerate(D.days)}
    A.bracket_exit = M.G["orig_bx"]
    G["log"] = []
    k0 = BT.live_mask(D)[1]
    days = [str(np.datetime64(int(d), "D")) for d in S.days]
    n_tr = n_ev = 0
    for k in [k for k in range(k0, len(S.days)) if days[k] >= R24.SPLIT]:
        del G["log"][:]
        res, k_end, _ = run_one(S, D, idx, k, mode)
        day_pnl, traded = {}, set()
        pos = {int(d): j for j, d in enumerate(S.days[k:])}
        for leg, d, side, Ev, sd, td, px, n, js in G["log"]:
            if leg in ("on", "od"):
                rr = M.ref_eval_exit(d, leg, side, sd, td, R24.SLIP)
                E0 = rr[0]
            else:                                         # separately written: raw bars by minute after 18:00
                sm, bars = BT.ref_session(D, M.G["idx"][d])
                if leg == "od_noon":
                    e = int(np.flatnonzero(sm == 930)[0])
                    E0 = bars[e][3] + side * R24.SLIP
                    mg = [b for b, mm in zip(bars, sm) if 935 <= mm <= 1075]
                elif leg == "d15":
                    e = int(np.flatnonzero(sm == 940)[0])
                    E0 = bars[e][3] + side * R24.SLIP
                    mg = [b for b, mm in zip(bars, sm) if 945 <= mm <= 1315]
                else:                                     # the reversal: from the bar after the stop bar
                    E0 = Ev
                    mg = [b for b, mm in zip(bars, sm) if 935 + 5 * (js + 1) <= mm <= 1315]
                rr = (E0,) + M.ref_walk(mg, side, E0, sd, td, R24.SLIP)
            assert abs(rr[0] - Ev) < 1e-9 and abs(rr[1] - px) < 1e-9, (days[k], leg, rr, Ev, px)
            day_pnl[pos[d]] = day_pnl.get(pos[d], 0.0) + (rr[1] - Ev) * side * n * A.PV - n * A.COMM_RT
            traded.add(pos[d])
            n_tr += 1
        got = R24.by_hand(A.RULES[25], 100.0, 0.4, None, 1.0, day_pnl, traded, [int(d) for d in S.days[k:]])
        assert got == (res, k_end - k), (days[k], got, res, k_end - k)
        n_ev += 1
    G["log"] = None
    return (f"raw bars: {n_tr} trades of {mode} in the {n_ev} evaluations started in half B agree on the raw bars; all "
            f"{n_ev} results re-derived with Lucid's rules written out separately agree")


def main(fd, fd_nq, out):
    assert E.OD_K == 0.05
    os.makedirs(out, exist_ok=True)
    for period, dd in (("A", fd), ("NQ", fd_nq)):
        D = R7.load(dd)
        G[period + "_S"], G[period + "_k0"], G[period + "_D"] = D.S, BT.live_mask(D)[1], D
        G[period + "_idx"] = {int(d): i for i, d in enumerate(D.days)}
    for k in ("S", "k0", "D", "idx"):
        G["B_" + k] = G["A_" + k]
    with get_context("fork").Pool(4) as p:
        rows = p.map(job, [(per, mo) for per in ("A", "B", "NQ") for mo in MODES], chunksize=1)
    with open(os.path.join(out, "candidates.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    by = {(r["period"], r["candidate"]): r for r in rows}
    pr, th = R24.pr, R24.th
    now = {per: by[(per, "as now")] for per in ("A", "B", "NQ")}
    score = lambda r, per: (th(r) / th(now[per])) * (pr(r) / pr(now[per]))  # noqa: E731
    lines = ["check: as now through the class equals account.run_eval on every start"]
    lines += [f"as now, {per}: {pr(now[per]):.2f}% / {th(now[per]):.3f}" for per in ("A", "B", "NQ")]
    for mo in MODES[1:]:
        a, b, q = (by[(per, mo)] for per in ("A", "B", "NQ"))
        lines.append(f"  {mo}: A {pr(a):.2f}% / {th(a):.3f} ({score(a, 'A'):.3f}); B {pr(b):.2f}% / {th(b):.3f} ({score(b, 'B'):.3f}); "
                     f"NQ {pr(q):.2f}% / {th(q):.3f} ({score(q, 'NQ'):.3f})")
    qual = sorted([by[("A", mo)] for mo in MODES[1:] if pr(by[("A", mo)]) >= pr(now["A"]) - 0.5 and th(by[("A", mo)]) >= th(now["A"])
                   and score(by[("A", mo)], "A") >= 1.05], key=lambda r: -score(r, "A"))
    lines.append(f"rule 1: {len(qual)} qualify")
    if qual:
        best, ok = qual[0], True
        for per in ("B", "NQ"):
            r = by[(per, best["candidate"])]
            c1 = pr(r) >= pr(now[per]) - 0.5 and th(r) >= 0.95 * th(now[per]) and score(r, per) >= 1.05
            ok &= c1
            lines.append(f"rule 2, {per}: {best['candidate']} {pr(r):.2f}% / {th(r):.3f}, score {score(r, per):.3f} -> {'holds' if c1 else 'fails'}")
        lines.append(f"pick: {best['candidate']} -> " + ("confirmed (the plan comes next)" if ok else "fails confirmation"))
        if ok:
            lines.append(raw_check(fd, best["candidate"]))
    else:
        lines.append("no candidate qualifies on half A: the round ends")
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
