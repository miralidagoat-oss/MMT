#!/usr/bin/env python3
"""Round 30 (PREREG_R30.md): hold the evaluation's overnight trade into the day (LucidFlex 25K, 40% rule).

usage: ONR_OD_K=0.05 python3 -I r30_hold.py MNQ_DIR NQ1719_DIR OUT_DIR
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

SLIP = R24.SLIP
EXITS = {"as now (09:30)": 930, "H1 hold to 10:00": 960, "H2 hold to 12:00": 1080, "H3 hold to 16:00": 1320}
G = R24.G
G.setdefault("win", {})


def on_window(S, d, x):
    """The overnight trade's window from the session's bars: after the 18:05 bar (entry at its close) up to and
    including the engine's first(x) bar (the first bar starting at x - 5 or later), as engine.Sessions builds it."""
    key = (id(S), x, int(d))
    if key not in G["win"]:
        r = S.S[int(d)]
        o, h, l, c, t = r["rng"]
        i0, i1 = r["i0"], r["i1"]
        ss = ((t[i0:i1] % 1440) - 1080) % 1440
        e = int(np.searchsorted(ss, 10 - 5, "left"))
        j = int(np.searchsorted(ss, x - 5, "left"))
        end = i0 + (j if j < len(ss) else len(ss) - 1)
        G["win"][key] = E.Win(o[i0 + e + 1:end + 1], h[i0 + e + 1:end + 1], l[i0 + e + 1:end + 1], c[i0 + e + 1:end + 1])
    return G["win"][key]


class HoldEval(A.EvalAccount):
    """account.EvalAccount.step (non-book branch, line for line) with the overnight trade held to `x`."""

    def __init__(self, S, x=930, **kw):
        super().__init__(S, **kw)
        self.x = x

    def step(self, d):
        S, r = self.S, self.S.S[d]
        fl = self.lock if self.peak >= self.R["mll"] + self.lock else self.peak - self.R["mll"]
        cushion = self.pnl - fl
        if cushion < 50.0 * self.m:
            return "dead"
        day, traded, adr = 0.0, False, r["adr"]
        if not np.isnan(adr):
            side = S.on_side(d)
            if side != 0 and not (self.news and A.news_night(d)):
                n, sd, td = A.eval_bracket(adr, cushion, self.best, self.pnl, self.cons, self.span, self.improved,
                                           self.comm, self.size, self.risk_k, R=self.R, dll=self.dll)
                Ev = r["on"]["E"] + side * self.slip
                px, _ = A.bracket_exit(on_window(S, d, self.x), side, Ev, sd, td, self.slip)
                if G.get("log") is not None:
                    G["log"].append(("on", int(d), side, Ev, sd, td, px, n))
                day, traded = (px - Ev) * side * n * A.PV - n * self.comm, True
            if not traded and not (self.improved and A.is_half(d)):
                side = S.od_side(d, self.od_k)
                if side != 0:
                    n, sd, td = A.eval_bracket(adr, cushion, self.best, self.pnl, self.cons, self.span, self.improved,
                                               self.comm, self.size, self.risk_k, R=self.R, dll=self.dll)
                    Ev = r["od"]["E"] + side * self.slip
                    px, _ = A.bracket_exit(r["od"]["w"], side, Ev, sd, td, self.slip)
                    if G.get("log") is not None:
                        G["log"].append(("od", int(d), side, Ev, sd, td, px, n))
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


def kw():
    return dict(R4.E_KW, size=25, slip=SLIP)


def run_one(S, k0, x):
    acct = HoldEval(S, x=x, **kw())
    for k in range(k0, len(S.days)):
        res = acct.step(S.days[k])
        if res == "dead":
            return "fail", k - 1, k - k0
        if res is not None:
            return res, k, k - k0 + 1
    return "open", len(S.days) - 1, len(S.days) - k0


def job(a):
    period, name = a
    S, x = G[period + "_S"], EXITS[name]
    ks_ = R24.period_ks(S, period)
    res = {k: run_one(S, k, x) for k in ks_}
    if x == 930:
        for d in S.days:
            r = S.S[int(d)]
            if "on" in r:
                w0, w1 = r["on"]["w"], on_window(S, d, 930)
                assert all(np.array_equal(getattr(w0, f), getattr(w1, f)) for f in "ohlc"), (period, int(d))
        for k in ks_:
            r = A.run_eval(S, k, **kw())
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
    return dict(period=period, candidate=name, started=len(fin), passed=len(pas), pass_pct=round(100 * len(pas) / len(fin), 2),
                chain_passes=tp, chain_sessions=ts, throughput=round(100 * tp / ts, 3),
                sessions_to_pass=float(np.median(pas)), sessions_to_fail=float(np.median(fai)),
                over_within_5_pct=round(100 * np.mean([v[2] <= 5 for v in fin]), 1))


def raw_check(fd, x):
    import mae_test as M
    M.init(fd)
    S = M.G["S"]
    A.bracket_exit = M.G["orig_bx"]
    G["log"] = []
    k0 = BT.live_mask(M.G["D"])[1]
    days = [str(np.datetime64(int(d), "D")) for d in S.days]
    n_tr = n_ev = 0
    for k in [k for k in range(k0, len(S.days)) if days[k] >= R24.SPLIT]:
        del G["log"][:]
        res, k_end, _ = run_one(S, k, x)
        day_pnl, traded = {}, set()
        pos = {int(d): j for j, d in enumerate(S.days[k:])}
        for leg, d, side, Ev, sd, td, px, n in G["log"]:
            if leg == "od":
                rr = M.ref_eval_exit(d, "od", side, sd, td, SLIP)
            else:                                     # separately written: the raw bars by their minute after 18:00
                sm, bars = BT.ref_session(M.G["D"], M.G["idx"][d])
                e = int(np.flatnonzero(sm == 5)[0])
                j = np.flatnonzero(sm >= x - 5)
                end = int(j[0]) if len(j) else len(bars) - 1
                E0 = bars[e][3] + side * SLIP
                rr = (E0,) + M.ref_walk(bars[e + 1:end + 1], side, E0, sd, td, SLIP)
            assert abs(rr[0] - Ev) < 1e-9 and abs(rr[1] - px) < 1e-9, (days[k], leg, rr, Ev, px)
            day_pnl[pos[d]] = (rr[1] - Ev) * side * n * A.PV - n * A.COMM_RT
            traded.add(pos[d])
            n_tr += 1
        got = R24.by_hand(A.RULES[25], 100.0, 0.4, None, 1.0, day_pnl, traded, [int(d) for d in S.days[k:]])
        assert got == (res, k_end - k), (days[k], got, res, k_end - k)
        n_ev += 1
    G["log"] = None
    return (f"raw bars: {n_tr} trades of the pick in the {n_ev} evaluations started in half B agree on the raw bars; all "
            f"{n_ev} results re-derived with Lucid's rules written out separately agree")


def main(fd, fd_nq, out):
    assert E.OD_K == 0.05
    os.makedirs(out, exist_ok=True)
    for period, dd in (("A", fd), ("NQ", fd_nq)):
        D = X.R7.load(dd)
        G[period + "_S"], G[period + "_k0"] = D.S, BT.live_mask(D)[1]
    G["B_S"], G["B_k0"] = G["A_S"], G["A_k0"]
    with get_context("fork").Pool(4) as p:
        rows = p.map(job, [(per, n) for per in ("A", "B", "NQ") for n in EXITS], chunksize=1)
    with open(os.path.join(out, "candidates.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    by = {(r["period"], r["candidate"]): r for r in rows}
    pr, th = R24.pr, R24.th
    now = {per: by[(per, "as now (09:30)")] for per in ("A", "B", "NQ")}
    score = lambda r, per: (th(r) / th(now[per])) * (pr(r) / pr(now[per]))  # noqa: E731
    lines = ["check: the 09:30 window built from the bars equals the engine's on every session; as now equals "
             "account.run_eval on every start"]
    for per in ("A", "B", "NQ"):
        lines.append(f"as now, {per}: {pr(now[per]):.2f}% / {th(now[per]):.3f}")
    names = [n for n in EXITS if n != "as now (09:30)"]
    for n in names:
        a, b, q = (by[(per, n)] for per in ("A", "B", "NQ"))
        lines.append(f"  {n}: A {pr(a):.2f}% / {th(a):.3f} ({score(a, 'A'):.3f}); B {pr(b):.2f}% / {th(b):.3f} ({score(b, 'B'):.3f}); "
                     f"NQ {pr(q):.2f}% / {th(q):.3f} ({score(q, 'NQ'):.3f}); sessions to pass {a['sessions_to_pass']:g} (A)")
    qual = sorted([by[("A", n)] for n in names if pr(by[("A", n)]) >= pr(now["A"]) - 0.5 and th(by[("A", n)]) >= th(now["A"])
                   and score(by[("A", n)], "A") >= 1.05], key=lambda r: -score(r, "A"))
    lines.append(f"rule 1: {len(qual)} qualify")
    if qual:
        best, ok = qual[0], True
        for per in ("B", "NQ"):
            r = by[(per, best["candidate"])]
            c1 = pr(r) >= pr(now[per]) - 0.5 and th(r) >= 0.95 * th(now[per]) and score(r, per) >= 1.05
            ok &= c1
            lines.append(f"rule 2, {per}: {best['candidate']} {pr(r):.2f}% / {th(r):.3f} against {pr(now[per]):.2f}% / "
                         f"{th(now[per]):.3f}, score {score(r, per):.3f} -> {'holds' if c1 else 'fails'}")
        lines.append(f"pick: {best['candidate']} -> " + ("confirmed" if ok else "fails confirmation"))
        if ok:
            lines.append(raw_check(fd, EXITS[best["candidate"]]))
    else:
        lines.append("no candidate qualifies on half A: the round ends")
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


def _pjob(a):
    import startbig as SB
    mode, k = a
    SB.PO.set_variant(SB.BASE)
    for c in G["plan_modes"][mode]:
        SB.F8.CFG[c]["ek"] = dict(SB.F8.CFG[c]["ek"], r30x=1320)
    SB.G.update(size=25, cash=0.0)
    row = SB.F8.run_big(("his order", k))
    row.update(way="ladder (your plan now)", start_size=25, start_cash=0.0, variant=SB.BASE, mode=mode)
    return row


def make_eval(S, **kw):
    x = kw.pop("r30x", None)
    return A.EvalAccount(S, **kw) if x is None else HoldEval(S, x=x, **kw)


def plan(fd, out):
    """Information only (round 30 found no pick): your plan with the overnight trade held to 16:00 in Lucid's evaluations,
    and in every evaluation."""
    import gzip
    import startbig as SB
    F8 = SB.F8
    G["plan_modes"] = {"now": (), "hold 16:00, Lucid": ("L25f", "L50f", "L150f"),
                       "hold 16:00, every evaluation": ("L25f", "L50f", "L150f", "T25", "T50n", "T150n")}
    SB.PO.X.init(fd, SLIP)
    F8.PS._init("fut", fd)
    F8.FundedAccount = SB.PO.FA
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    SB.PO.G["slip"] = SLIP
    SB.PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    F8.EvalAccount = make_eval
    S = F8.PS._S["S"]
    starts = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)
    with get_context("fork").Pool(4) as p:
        rows = p.map(_pjob, [(m, k) for m in G["plan_modes"] for k in starts], chunksize=4)
    here = os.path.dirname(os.path.abspath(__file__))
    ref = {r["start"]: r for r in csv.DictReader(gzip.open(os.path.join(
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
                     f"{int((d > 0).sum())} of 205, median {np.median(d):+,.0f}, average {d.mean():+,.0f}; broke "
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
