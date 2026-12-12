#!/usr/bin/env python3
"""Round 36 (PREREG_R36.md): round 7's noise-area breakout (F3) and Mondays long (F9) in the evaluation race.

usage: ONR_OD_K=0.05 python3 -I r36_r7legs.py MNQ_DIR NQ1719_DIR OUT_DIR
       ONR_OD_K=0.05 python3 -I r36_r7legs.py plan MNQ_DIR OUT_DIR     # information only (N1 in your plan)

The noise area is research7.py's own kernel at round 7's pick (n21|m1.5|every30|gap1|exit_flip): the session's first
entry (side, entry slot, entry price at that bar's open) is taken, then managed with the evaluation's bracket to 16:00.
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
MODES = ["as now", "N1 overnight, else drive, else noise area", "N2 overnight, else noise area",
         "M1 overnight, else Mondays long, else drive"]
CHK30 = np.array([191 + 6 * k for k in range(12)], np.int64)       # closes at 10:00, 10:30, ... 15:30
F3 = dict(fam="F3", lb=21, m=1.5, checks=CHK30, gapadj=True, xmode=0)
G = R24.G


def noise_entries(D):
    """research7's kernel: per session the first entry (side, slot, price) or side 0."""
    P = R7.Inputs(D)
    r = R7.run(P, F3)
    return r["side"].astype(np.int64), r["es"].astype(np.int64), r["ep"].astype(float)


def noise_by_hand(D):
    """The same first entries, written separately: sigma per check slot = mean |close / 09:30 open - 1| over the 21
    previous full sessions with that bar; bands around max / min(09:30 open, prior close); first 30-minute close
    outside a band -> the next bar's open."""
    n = D.n
    side = np.zeros(n, np.int64)
    es = np.full(n, -1, np.int64)
    ep = np.full(n, np.nan)
    o930 = D.O[:, R7.RTH0]
    hist = {int(j): [] for j in CHK30}
    for i in range(n):
        sig = {}
        for j in CHK30.tolist():
            h = hist[j]
            sig[j] = sum(h[-21:]) / 21 if len(h) >= 21 else None
        ok = np.isfinite(D.adr[i]) and np.isfinite(D.pc[i]) and np.isfinite(o930[i])
        if ok:
            up, dn = max(o930[i], D.pc[i]), min(o930[i], D.pc[i])
            for j in CHK30.tolist():
                c = D.C[i, j]
                if not np.isfinite(c) or sig[j] is None:
                    continue
                want = 1 if c > up * (1 + 1.5 * sig[j]) else (-1 if c < dn * (1 - 1.5 * sig[j]) else 0)
                if want:
                    nxt = [jj for jj in range(j + 1, R7.RTH1) if np.isfinite(D.O[i, jj])]
                    if nxt:
                        side[i], es[i], ep[i] = want, nxt[0], D.O[i, nxt[0]]
                    break
        if D.full[i]:                                    # this session joins the history after its own decisions
            for j in CHK30.tolist():
                if np.isfinite(D.C[i, j]) and np.isfinite(o930[i]):
                    hist[j].append(abs(D.C[i, j] / o930[i] - 1.0))
    return side, es, ep


class R36Eval(A.EvalAccount):
    """account.EvalAccount.step (non-book branch, line for line) with the noise area or Mondays added."""

    def __init__(self, S, mode="as now", idx=None, D=None, noise=None, **kw):
        super().__init__(S, **kw)
        self.mode, self.idx, self.D, self.noise = mode, idx, D, noise

    def _br(self, adr, cushion):
        return A.eval_bracket(adr, cushion, self.best, self.pnl, self.cons, self.span, self.improved, self.comm, self.size,
                              self.risk_k, R=self.R, dll=self.dll)

    def _noise(self, d, adr, cushion):
        i = self.idx[int(d)]
        side, j0, px0 = (int(self.noise[0][i]), int(self.noise[1][i]), float(self.noise[2][i]))
        if side == 0:
            return None
        D = self.D
        ok = np.isfinite(D.O[i, j0:R7.RTH1])
        w = E.Win(D.O[i, j0:R7.RTH1][ok], D.H[i, j0:R7.RTH1][ok], D.L[i, j0:R7.RTH1][ok], D.C[i, j0:R7.RTH1][ok])
        n, sd, td = self._br(adr, cushion)
        Ev = px0 + side * self.slip
        px, _ = A.bracket_exit(w, side, Ev, sd, td, self.slip)
        if G.get("log") is not None:
            G["log"].append(("nz", int(d), side, Ev, sd, td, px, n, j0))
        return (px - Ev) * side * n * A.PV - n * self.comm

    def step(self, d):
        S, r = self.S, self.S.S[d]
        fl = self.lock if self.peak >= self.R["mll"] + self.lock else self.peak - self.R["mll"]
        cushion = self.pnl - fl
        if cushion < 50.0 * self.m:
            return "dead"
        day, traded, adr = 0.0, False, r["adr"]
        mo = self.mode[:2]
        if not np.isnan(adr):
            side = S.on_side(d)
            if side != 0 and not (self.news and A.news_night(d)):
                n, sd, td = self._br(adr, cushion)
                Ev = r["on"]["E"] + side * self.slip
                px, _ = A.bracket_exit(r["on"]["w"], side, Ev, sd, td, self.slip)
                if G.get("log") is not None:
                    G["log"].append(("on", int(d), side, Ev, sd, td, px, n))
                day, traded = (px - Ev) * side * n * A.PV - n * self.comm, True
            half = self.improved and A.is_half(d)
            if not traded and not half and mo != "N2":
                side = S.od_side(d, self.od_k)
                if mo == "M1" and "od" in r and self.D.date[self.idx[int(d)]].weekday() == 0:
                    side = 1
                if side != 0:
                    n, sd, td = self._br(adr, cushion)
                    Ev = r["od"]["E"] + side * self.slip
                    px, _ = A.bracket_exit(r["od"]["w"], side, Ev, sd, td, self.slip)
                    if G.get("log") is not None:
                        G["log"].append(("od", int(d), side, Ev, sd, td, px, n))
                    day, traded = (px - Ev) * side * n * A.PV - n * self.comm, True
            if not traded and not half and mo in ("N1", "N2"):
                v = self._noise(d, adr, cushion)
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


def run_one(S, idx, D, noise, k0, mode):
    acct = R36Eval(S, mode=mode, idx=idx, D=D, noise=noise, **KW)
    for k in range(k0, len(S.days)):
        res = acct.step(S.days[k])
        if res == "dead":
            return "fail", k - 1, k - k0
        if res is not None:
            return res, k, k - k0 + 1
    return "open", len(S.days) - 1, len(S.days) - k0


def job(a):
    period, mode = a
    S, idx, D, noise = G[period + "_S"], G[period + "_idx"], G[period + "_D"], G[period + "_noise"]
    ks_ = R24.period_ks(S, period)
    res = {k: run_one(S, idx, D, noise, k, mode) for k in ks_}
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


def main(fd, fd_nq, out):
    assert E.OD_K == 0.05
    os.makedirs(out, exist_ok=True)
    lines = []
    for period, dd in (("A", fd), ("NQ", fd_nq)):
        D = R7.load(dd)
        G[period + "_S"], G[period + "_k0"], G[period + "_D"] = D.S, BT.live_mask(D)[1], D
        G[period + "_idx"] = {int(d): i for i, d in enumerate(D.days)}
        nz = noise_entries(D)
        hb = noise_by_hand(D)
        assert np.array_equal(nz[0], hb[0]), np.flatnonzero(nz[0] != hb[0])[:10]
        on = nz[0] != 0
        assert np.array_equal(nz[1][on], hb[1][on]) and np.allclose(nz[2][on], hb[2][on], rtol=0, atol=1e-9)
        G[period + "_noise"] = nz
        mon = np.array([dd_.weekday() == 0 for dd_ in D.date])
        lines.append(f"check ({'MNQ file' if period == 'A' else 'NQ 2017-19'}): the noise area's first entries of all {D.n} "
                     f"sessions written separately agree ({int(on.sum())} sessions with an entry, "
                     f"{int((on & mon).sum())} of them Mondays); Mondays {int(mon.sum())}")
    for k in ("S", "k0", "D", "idx", "noise"):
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
    lines.append("check: as now through the class equals account.run_eval on every start")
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
        lines.append(f"pick: {best['candidate']} -> " + ("confirmed (the raw-bar check and the plan come next)" if ok else "fails confirmation"))
    else:
        lines.append("no candidate qualifies on half A: the round ends")
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


def _pjob(a):
    import startbig as SB
    mode, k = a
    SB.PO.set_variant(SB.BASE)
    for c in G["plan_modes"][mode]:
        SB.F8.CFG[c]["ek"] = dict(SB.F8.CFG[c]["ek"], r36=MODES[1])
    SB.G.update(size=25, cash=0.0)
    row = SB.F8.run_big(("his order", k))
    row.update(way="ladder (your plan now)", start_size=25, start_cash=0.0, variant=SB.BASE, mode=mode)
    return row


def make_eval(S, **kw):
    m = kw.pop("r36", None)
    if m is None:
        return A.EvalAccount(S, **kw)
    return R36Eval(S, mode=m, idx=G["plan_idx"], D=G["plan_D"], noise=G["plan_noise"], **kw)


def plan(fd, out):
    """Information only (N1 failed confirmation on the NQ years): your plan with N1 in Lucid's evaluations, and in every
    evaluation."""
    import csv as _csv
    import gzip
    import startbig as SB
    F8 = SB.F8
    G["plan_modes"] = {"now": (), "N1, Lucid": ("L25f", "L50f", "L150f"),
                       "N1, every evaluation": ("L25f", "L50f", "L150f", "T25", "T50n", "T150n")}
    D = R7.load(fd)
    G["plan_D"], G["plan_idx"], G["plan_noise"] = D, {int(d): i for i, d in enumerate(D.days)}, noise_entries(D)
    SB.PO.X.init(fd, R24.SLIP)
    F8.PS._init("fut", fd)
    F8.FundedAccount = SB.PO.FA
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    SB.PO.G["slip"] = R24.SLIP
    SB.PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    F8.EvalAccount = make_eval
    S = F8.PS._S["S"]
    miss = [int(d) for d in S.days if int(d) not in G["plan_idx"]]
    assert not miss, f"{len(miss)} plan sessions missing from the bars"
    starts = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)
    with get_context("fork").Pool(4) as p:
        rows = p.map(_pjob, [(m, k) for m in G["plan_modes"] for k in starts], chunksize=4)
    here = os.path.dirname(os.path.abspath(__file__))
    ref = {r["start"]: r for r in _csv.DictReader(gzip.open(os.path.join(
        here, "results_mnq_dec2", "results_startbig", "runs_slip0.75.csv.gz"), "rt")) if r["way"] == "ladder (your plan now)"}
    bad = sum(1 for r in rows if r["mode"] == "now" for c, vb in ref[r["start"]].items()
              if not ((str(r.get(c, "")) == vb) or (vb != "" and r.get(c, "") != "" and abs(float(r[c]) - float(vb)) < 1e-6)))
    assert bad == 0, f"{bad} cells differ from startbig.py"
    f = lambda R, c: np.array([float(r[c]) for r in R])  # noqa: E731
    R = {m: sorted([r for r in rows if r["mode"] == m], key=lambda r: r["start"]) for m in G["plan_modes"]}
    made = {m: f(R[m], "made_36") - f(R[m], "own_36") for m in R}
    lines = ["plan (information only): check: the plan as now equals startbig.py's ladder in every column"]
    for m in list(R)[1:]:
        d = made[m] - made["now"]
        lines.append(f"  {m}: 3 years typical ${np.median(made[m]):,.0f} (now ${np.median(made['now']):,.0f}); more in "
                     f"{int((d > 0).sum())} of {len(d)}, median {np.median(d):+,.0f}, average {d.mean():+,.0f}; broke "
                     f"{100 * np.mean(f(R[m], 'broke_restarts') > 0):.1f}% (now {100 * np.mean(f(R['now'], 'broke_restarts') > 0):.1f}%); "
                     f"year 1 ${np.median(f(R[m], 'made_12') - f(R[m], 'own_12')):,.0f} (now "
                     f"${np.median(f(R['now'], 'made_12') - f(R['now'], 'own_12')):,.0f})")
    with open(os.path.join(out, "decision.txt"), "a") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "plan":
        plan(sys.argv[2], sys.argv[3])
    else:
        main(*sys.argv[1:4])
