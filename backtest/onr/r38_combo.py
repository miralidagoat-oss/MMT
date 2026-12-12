#!/usr/bin/env python3
"""Round 38 (PREREG_R38.md): the three leads together. S1 (round 33), T1 (round 31) and N1 (round 36), unchanged.

usage: ONR_OD_K=0.05 python3 -I r38_combo.py MNQ_DIR NQ1719_DIR CFD5_DIR OUT_DIR
       ONR_OD_K=0.05 python3 -I r38_combo.py plan MNQ_DIR OUT_DIR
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
import r31_timing as R31  # noqa: E402
import r33_simple as R33  # noqa: E402
import r36_r7legs as R36  # noqa: E402

R7 = R36.R7
KW = R36.KW
G = R24.G
T1 = "T1 $600 under the high"
# name: (S1 on, N1 on, T1 starts)
CANDS = {"as now": (False, False, False), "N1 alone": (False, True, False), "S1 alone": (True, False, False),
         "T1 alone": (False, False, True), "C1 N1+S1": (True, True, False), "C2 N1+T1": (False, True, True),
         "C3 N1+S1+T1": (True, True, True)}
PERIODS = ("A", "B", "NQ", "CFD")
FIRST_CFD = "2011-01-03"


class ComboEval(A.EvalAccount):
    """account.EvalAccount.step (non-book branch, line for line) with S1's reversal and N1's noise-area entry."""

    def __init__(self, S, s1=False, n1=False, idx=None, D=None, noise=None, **kw):
        super().__init__(S, **kw)
        self.s1, self.n1, self.idx, self.D, self.noise = s1, n1, idx, D, noise

    def _br(self, adr, cushion, pnl):
        return A.eval_bracket(adr, cushion, self.best, pnl, self.cons, self.span, self.improved, self.comm, self.size,
                              self.risk_k, R=self.R, dll=self.dll)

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
                day, traded = (px - Ev) * side * n * A.PV - n * self.comm, True
            half = self.improved and A.is_half(d)
            if not traded and not half:
                side = S.od_side(d, self.od_k)
                if side != 0:
                    n, sd, td = self._br(adr, cushion, self.pnl)
                    Ev = r["od"]["E"] + side * self.slip
                    w = r["od"]["w"]
                    px, why = A.bracket_exit(w, side, Ev, sd, td, self.slip)
                    day, traded = (px - Ev) * side * n * A.PV - n * self.comm, True
                    if self.s1 and why == "stop":                       # round 33's S1, line for line
                        js = R33.stop_bar(w, side, Ev, sd, td)
                        if js is not None and js < R33.NOON:
                            c2 = cushion + day
                            if c2 - 5.0 * m >= 25.0 * m:
                                n2, sd2, td2 = self._br(adr, c2, self.pnl + day)
                                w2 = E.Win(w.o[js + 1:], w.h[js + 1:], w.l[js + 1:], w.c[js + 1:])
                                px2, _ = A.bracket_exit(w2, -side, px, sd2, td2, self.slip)
                                day += (px2 - px) * -side * n2 * A.PV - n2 * self.comm
            if not traded and not half and self.n1:                      # round 36's N1, line for line
                i = self.idx[int(d)]
                side, j0, px0 = int(self.noise[0][i]), int(self.noise[1][i]), float(self.noise[2][i])
                if side != 0:
                    D = self.D
                    ok = np.isfinite(D.O[i, j0:R7.RTH1])
                    w = E.Win(D.O[i, j0:R7.RTH1][ok], D.H[i, j0:R7.RTH1][ok], D.L[i, j0:R7.RTH1][ok], D.C[i, j0:R7.RTH1][ok])
                    n, sd, td = self._br(adr, cushion, self.pnl)
                    Ev = px0 + side * self.slip
                    px, _ = A.bracket_exit(w, side, Ev, sd, td, self.slip)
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


def run_one(S, idx, D, noise, k0, s1, n1):
    acct = ComboEval(S, s1=s1, n1=n1, idx=idx, D=D, noise=noise, **KW)
    for k in range(k0, len(S.days)):
        res = acct.step(S.days[k])
        if res == "dead":
            return "fail", k - 1, k - k0
        if res is not None:
            return res, k, k - k0 + 1
    return "open", len(S.days) - 1, len(S.days) - k0


def job(a):
    period, name = a
    s1, n1, t1 = CANDS[name]
    src = "A" if period == "B" else period
    S, idx, D, noise, ok = (G[src + k] for k in ("_S", "_idx", "_D", "_noise", "_ok"))
    ks_ = R24.period_ks(S, period)
    res = {k: run_one(S, idx, D, noise, k, s1, n1) for k in ks_}
    # parity with the parts as built
    if not s1 and not n1:
        for k in ks_:
            r = A.run_eval(S, k, **KW)
            assert (r["result"], r["k_end"], r["days"]) == res[k], (period, k)
    elif s1 and not n1:
        for k in ks_:
            assert R33.run_one(S, D, idx, k, "S1 failed-drive reversal") == res[k], (period, k)
    elif n1 and not s1:
        for k in ks_:
            assert R36.run_one(S, idx, D, noise, k, R36.MODES[1]) == res[k], (period, k)
    allow = (lambda k: bool(ok[k])) if t1 else (lambda k: True)
    starts = [k for k in ks_ if allow(k)]
    fin = [res[k] for k in starts if res[k][0] != "open"]
    pas = [v[2] for v in fin if v[0] == "pass"]
    tp = ts = 0
    inp = set(ks_)
    for off in range(20):                                   # round 31's chains (no waiting without T1)
        s0 = ks_[0] + off
        s, last, p = s0, None, 0
        while True:
            while s in inp and not allow(s):
                s += 1
            if s not in inp or res[s][0] == "open":
                break
            p += res[s][0] == "pass"
            last = res[s][1]
            s = res[s][1] + 1
        if last is not None:
            tp, ts = tp + p, ts + last - s0 + 1
    return dict(period=period, candidate=name, started=len(fin), passed=len(pas), pass_pct=round(100 * len(pas) / len(fin), 2),
                chain_passes=tp, chain_sessions=ts, throughput=round(100 * tp / ts, 3),
                sessions_to_pass=float(np.median(pas)) if pas else float("nan"))


def main(fd, fd_nq, fd_cfd, out):
    assert E.OD_K == 0.05
    os.makedirs(out, exist_ok=True)
    for period, dd in (("A", fd), ("NQ", fd_nq), ("CFD", fd_cfd)):
        D = R7.load(dd)
        k0 = BT.live_mask(D)[1]
        if period == "CFD":
            days = [str(np.datetime64(int(d), "D")) for d in D.S.days]
            k0 = max(k0, next(k for k, s in enumerate(days) if s >= FIRST_CFD))
        G[period + "_S"], G[period + "_D"], G[period + "_k0"] = D.S, D, k0
        G[period + "_idx"] = {int(d): i for i, d in enumerate(D.days)}
        G[period + "_noise"] = R36.noise_entries(D)
        G[period + "_ok"] = R31.allowed(D.S)[T1]
    G["B_k0"] = G["A_k0"]
    with get_context("fork").Pool(4) as p:
        rows = p.map(job, [(per, c) for per in PERIODS for c in CANDS], chunksize=1)
    with open(os.path.join(out, "candidates.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    by = {(r["period"], r["candidate"]): r for r in rows}
    here = os.path.dirname(os.path.abspath(__file__))
    for fold, key, mine in (("results_r31", T1, "T1 alone"), ("results_r33", "S1 failed-drive reversal", "S1 alone"),
                            ("results_r36", R36.MODES[1], "N1 alone"), ("results_r37", R36.MODES[1], "N1 alone")):
        for r in csv.DictReader(open(os.path.join(here, "results_mnq_dec2", fold, "candidates.csv"))):
            name = r.get("candidate", r.get("rule"))
            if name == key:
                mr = by[(r["period"], mine)]
                assert int(r["started"]) == mr["started"] and int(r["passed"]) == mr["passed"] and \
                    int(r["chain_passes"]) == mr["chain_passes"] and int(r["chain_sessions"]) == mr["chain_sessions"], (fold, r)
    pr, th = R24.pr, R24.th
    lines = ["check: the combined class with its parts off equals account.run_eval, with only S1 on equals round 33's S1, "
             "with only N1 on equals round 36's N1, on every start of all four periods; T1, S1 and N1 alone reproduce "
             "rounds 31, 33, 36 and 37"]
    hold = {}
    for c in CANDS:
        parts, ok_all = [], True
        for per in PERIODS:
            now, r = by[(per, "as now")], by[(per, c)]
            sc = (th(r) / th(now)) * (pr(r) / pr(now))
            ok = pr(r) >= pr(now) - 0.5 and th(r) >= 0.95 * th(now) and sc >= 1.05
            ok_all &= ok
            parts.append(f"{per} {pr(r):.2f}% / {th(r):.3f}" + ("" if c == "as now" else f" ({sc:.3f}{'' if ok else ' x'})"))
        hold[c] = ok_all
        lines.append(f"  {c}: " + "; ".join(parts) + ("" if c == "as now" else f" -> {'holds in all four' if ok_all else 'fails'}"))
    combos = [c for c in CANDS if c.startswith("C")]
    lines.append("combinations holding in all four periods: " + (", ".join(c for c in combos if hold[c]) or "none"))
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


# ----------------------------------------------------------------------------------------------------------- plan
def _ok_hook(f, k):
    return f != "lu" or G["plan_ok"] is None or bool(G["plan_ok"][k])


def make_eval(S, **kw):
    spec = kw.pop("r38", None)
    if spec is None:
        return A.EvalAccount(S, **kw)
    return ComboEval(S, s1=spec[0], n1=spec[1], idx=G["plan_idx"], D=G["plan_D"], noise=G["plan_noise"], **kw)


def _pjob(a):
    import startbig as SB
    name, k = a
    s1, n1, t1 = CANDS[name]
    SB.PO.set_variant(SB.BASE)
    for c in ("L25f", "L50f", "L150f"):                      # set or clear explicitly, whatever ran before in this worker
        ek = {kk: vv for kk, vv in SB.F8.CFG[c]["ek"].items() if kk != "r38"}
        SB.F8.CFG[c]["ek"] = dict(ek, r38=(s1, n1)) if (s1 or n1) else ek
    G["plan_ok"] = G["plan_t1"] if t1 else None
    SB.G.update(size=25, cash=0.0)
    row = SB.F8.run_big38(("his order", k))
    row.update(way="ladder (your plan now)", start_size=25, start_cash=0.0, variant=SB.BASE, mode=name)
    return row


def plan(fd, out):
    import gzip
    import startbig as SB
    F8 = SB.F8
    src = SB._src
    old = "            b = can_buy(f, k, m)\n"
    assert src.count(old) == 1
    src = src.replace(old, "            b = can_buy(f, k, m) if _R38_OK(f, k) else None\n").replace("def run_big(args):", "def run_big38(args):")
    exec(src, F8.__dict__)
    F8._R38_OK = _ok_hook
    D = R7.load(fd)
    G["plan_D"], G["plan_idx"], G["plan_noise"] = D, {int(d): i for i, d in enumerate(D.days)}, R36.noise_entries(D)
    SB.PO.X.init(fd, R24.SLIP)
    F8.PS._init("fut", fd)
    F8.FundedAccount = SB.PO.FA
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    SB.PO.G["slip"] = R24.SLIP
    SB.PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    F8.EvalAccount = make_eval
    S = F8.PS._S["S"]
    assert all(int(d) in G["plan_idx"] for d in S.days)
    G["plan_t1"] = R31.allowed(S)[T1]
    starts = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)
    names = list(CANDS)
    with get_context("fork").Pool(4) as p:
        rows = p.map(_pjob, [(m, k) for m in names for k in starts], chunksize=4)
    here = os.path.dirname(os.path.abspath(__file__))
    ref = {r["start"]: r for r in csv.DictReader(gzip.open(os.path.join(
        here, "results_mnq_dec2", "results_startbig", "runs_slip0.75.csv.gz"), "rt")) if r["way"] == "ladder (your plan now)"}
    bad = sum(1 for r in rows if r["mode"] == "as now" for c, vb in ref[r["start"]].items() if c != "mode"
              and not ((str(r.get(c, "")) == vb) or (vb != "" and r.get(c, "") != "" and abs(float(r[c]) - float(vb)) < 1e-6)))
    assert bad == 0, f"{bad} cells differ from startbig.py"
    f = lambda R, c: np.array([float(r[c]) for r in R])  # noqa: E731
    R = {m: sorted([r for r in rows if r["mode"] == m], key=lambda r: r["start"]) for m in names}
    made = {m: f(R[m], "made_36") - f(R[m], "own_36") for m in names}
    broke = {m: 100 * np.mean(f(R[m], "broke_restarts") > 0) for m in names}
    lines = ["plan: check: the plan as now equals startbig.py's ladder in every column"]
    passes = {}
    for m in names[1:]:
        d = made[m] - made["as now"]
        ok = (d > 0).sum() >= len(d) / 2 and np.median(d) >= 0 and broke[m] <= broke["as now"] + 0.5
        passes[m] = (ok, float(np.median(d)))
        lines.append(f"  {m}: 3 years typical ${np.median(made[m]):,.0f} (now ${np.median(made['as now']):,.0f}); more in "
                     f"{int((d > 0).sum())} of {len(d)}, median {np.median(d):+,.0f}; broke {broke[m]:.1f}% (now "
                     f"{broke['as now']:.1f}%); year 1 ${np.median(f(R[m], 'made_12') - f(R[m], 'own_12')):,.0f} (now "
                     f"${np.median(f(R['as now'], 'made_12') - f(R['as now'], 'own_12')):,.0f}); first payout month "
                     f"{np.median(f(R[m], 'first_payout_month')):.1f} (now {np.median(f(R['as now'], 'first_payout_month')):.1f})"
                     f" -> plan rule {'passes' if ok else 'fails'}")
    race = open(os.path.join(out, "decision.txt")).read()
    held = [c for c in CANDS if c.startswith("C") and f"{c}: " in race and
            race.split(f"{c}: ")[1].split("\n")[0].endswith("holds in all four")]
    win = sorted([c for c in held if passes[c][0]], key=lambda c: -passes[c][1])
    lines.append("decision: " + (f"{win[0]} is proposed for your use (holds in all four periods and passes the plan rule)"
                                 if win else "no combination holds in all four periods and passes the plan rule: nothing "
                                 "changes, the forward test decides"))
    with open(os.path.join(out, "decision.txt"), "a") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "plan":
        plan(sys.argv[2], sys.argv[3])
    else:
        main(*sys.argv[1:5])
