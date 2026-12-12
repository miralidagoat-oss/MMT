#!/usr/bin/env python3
"""Round 34 (PREREG_R34.md): limit-order pullback entries for the drive, and the pre-market move.

usage: ONR_OD_K=0.05 python3 -I r34_entry.py MNQ_DIR NQ1719_DIR OUT_DIR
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
MODES = {"as now": None, "P1 pullback limit 0.05 ADR": 0.05, "P2 pullback limit 0.10 ADR": 0.10, "M1 pre-market move": "pm"}
FILL_BARS = 11                                   # od window bars 0..10 start 09:35..10:25
G = R24.G


class EntryEval(A.EvalAccount):
    """account.EvalAccount.step (non-book branch, line for line) with the drive's entry changed."""

    def __init__(self, S, mode="as now", D=None, idx=None, **kw):
        super().__init__(S, **kw)
        self.mode, self.D, self.idx = mode, D, idx

    def _br(self, adr, cushion):
        return A.eval_bracket(adr, cushion, self.best, self.pnl, self.cons, self.span, self.improved, self.comm, self.size,
                              self.risk_k, R=self.R, dll=self.dll)

    def step(self, d):
        S, r = self.S, self.S.S[d]
        fl = self.lock if self.peak >= self.R["mll"] + self.lock else self.peak - self.R["mll"]
        cushion = self.pnl - fl
        if cushion < 50.0 * self.m:
            return "dead"
        day, traded, adr = 0.0, False, r["adr"]
        q = MODES[self.mode]
        if not np.isnan(adr):
            side = S.on_side(d)
            if side != 0 and not (self.news and A.news_night(d)):
                n, sd, td = self._br(adr, cushion)
                Ev = r["on"]["E"] + side * self.slip
                px, _ = A.bracket_exit(r["on"]["w"], side, Ev, sd, td, self.slip)
                if G.get("log") is not None:
                    G["log"].append(("on", int(d), side, Ev, sd, td, px, n))
                day, traded = (px - Ev) * side * n * A.PV - n * self.comm, True
            if not traded and not (self.improved and A.is_half(d)):
                if q == "pm":
                    side = 0
                    if "od" in r:
                        i = self.idx[int(d)]
                        c830, o930 = self.D.C[i, 173], self.D.ro[i]
                        if np.isfinite(c830) and np.isfinite(o930) and abs(o930 - c830) >= 0.05 * adr:
                            side = 1 if o930 > c830 else -1
                else:
                    side = S.od_side(d, self.od_k)
                if side != 0:
                    n, sd, td = self._br(adr, cushion)
                    w = r["od"]["w"]
                    if q is None or q == "pm":
                        Ev = r["od"]["E"] + side * self.slip
                        px, _ = A.bracket_exit(w, side, Ev, sd, td, self.slip)
                        if G.get("log") is not None:
                            G["log"].append(("od", int(d), side, Ev, sd, td, px, n))
                        day, traded = (px - Ev) * side * n * A.PV - n * self.comm, True
                    else:
                        Lp = r["od"]["E"] - side * q * adr
                        j = None
                        for jj in range(min(FILL_BARS, len(w.c))):
                            if (side == 1 and w.l[jj] <= Lp - E.TK) or (side == -1 and w.h[jj] >= Lp + E.TK):
                                j = jj
                                break
                        if j is not None:
                            stop = Lp - side * sd
                            if (side == 1 and w.l[j] <= stop) or (side == -1 and w.h[j] >= stop):
                                px = stop - side * self.slip                  # stopped inside the fill bar
                            else:
                                px, _ = A.bracket_exit(E.Win(w.o[j + 1:], w.h[j + 1:], w.l[j + 1:], w.c[j + 1:]), side, Lp,
                                                       sd, td, self.slip)
                            if G.get("log") is not None:
                                G["log"].append(("lim", int(d), side, Lp, sd, td, px, n, j))
                            day, traded = (px - Lp) * side * n * A.PV - n * self.comm, True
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
    acct = EntryEval(S, mode=mode, D=D, idx=idx, **KW)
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
                chain_passes=tp, chain_sessions=ts, throughput=round(100 * tp / ts, 3), sessions_to_pass=float(np.median(pas)))


def raw_check(fd, mode):
    import mae_test as M
    M.init(fd)
    S, D = M.G["S"], M.G["D"]
    idx = {int(d): i for i, d in enumerate(D.days)}
    A.bracket_exit = M.G["orig_bx"]
    G["log"] = []
    k0 = BT.live_mask(D)[1]
    days = [str(np.datetime64(int(d), "D")) for d in S.days]
    slip, n_tr, n_ev = R24.SLIP, 0, 0
    for k in [k for k in range(k0, len(S.days)) if days[k] >= R24.SPLIT]:
        del G["log"][:]
        res, k_end, _ = run_one(S, D, idx, k, mode)
        day_pnl, traded = {}, set()
        pos = {int(d): j for j, d in enumerate(S.days[k:])}
        for rec in G["log"]:
            leg, d, side, Ev, sd, td, px, n = rec[:8]
            if leg in ("on", "od"):
                rr = M.ref_eval_exit(d, leg, side, sd, td, slip)
                if leg == "od" and MODES[mode] == "pm":       # the pre-market side from the raw bars
                    sm, bars = BT.ref_session(D, M.G["idx"][d])
                    c830 = bars[int(np.flatnonzero(sm == 865)[0])][3]
                    o930 = bars[int(np.flatnonzero(sm == 930)[0])][0]
                    assert side == (1 if o930 > c830 else -1), (days[k], d)
            else:                                             # separately written limit fill and walk
                sm, bars = BT.ref_session(D, M.G["idx"][d])
                e = int(np.flatnonzero(sm == 930)[0])
                Lp = bars[e][3] - side * MODES[mode] * S.S[d]["adr"]
                fill = None
                for b, mm in zip(range(len(bars)), sm):
                    if 935 <= mm <= 985 and ((side == 1 and bars[b][2] <= Lp - 0.25) or (side == -1 and bars[b][1] >= Lp + 0.25)):
                        fill = b
                        break
                assert fill is not None
                stop = Lp - side * sd
                if (side == 1 and bars[fill][2] <= stop) or (side == -1 and bars[fill][1] >= stop):
                    rr = (Lp, stop - side * slip)
                else:
                    mg = [bars[b] for b in range(fill + 1, len(bars)) if sm[b] <= 1315]
                    rr = (Lp,) + M.ref_walk(mg, side, Lp, sd, td, slip)
            assert abs(rr[0] - Ev) < 1e-9 and abs(rr[1] - px) < 1e-9, (days[k], leg, rr, Ev, px)
            day_pnl[pos[d]] = (rr[1] - Ev) * side * n * A.PV - n * A.COMM_RT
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
    names = [m for m in MODES if m != "as now"]
    for mo in names:
        a, b, qq = (by[(per, mo)] for per in ("A", "B", "NQ"))
        lines.append(f"  {mo}: A {pr(a):.2f}% / {th(a):.3f} ({score(a, 'A'):.3f}); B {pr(b):.2f}% / {th(b):.3f} ({score(b, 'B'):.3f}); "
                     f"NQ {pr(qq):.2f}% / {th(qq):.3f} ({score(qq, 'NQ'):.3f})")
    qual = sorted([by[("A", mo)] for mo in names if pr(by[("A", mo)]) >= pr(now["A"]) - 0.5 and th(by[("A", mo)]) >= th(now["A"])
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
