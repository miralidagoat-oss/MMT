#!/usr/bin/env python3
"""Round 24 (PREREG_R24.md): the ORB leg inside the evaluation, on each of the plan's six evaluation types.

usage: ONR_OD_K=0.05 python3 -I r24_orb.py screen MNQ_DIR NQ1719_DIR OUT_DIR
       ONR_OD_K=0.05 python3 -I r24_orb.py plan MNQ_DIR OUT_DIR "TYPE=STRATEGY;TYPE=STRATEGY"

Writes OUT_DIR/candidates.csv (every type, strategy and period) and OUT_DIR/decision.txt.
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
import friend_ladder8 as F8  # noqa: E402
import r7_accounts as X  # noqa: E402

SPLIT = "2022-12-01"
SLIP = 0.75 * 0.25
COMM = A.COMM_RT
TYPES = ("L25f", "L50f", "L150f", "T25", "T50n", "T150n")
STRATS = ("as now", "O1 ORB only", "O2 overnight, else ORB", "O3 book plus ORB")
G = {}


def ek_of(c):
    return dict(F8.CFG[c]["ek"], slip=SLIP)


class RaceEval(A.EvalAccount):
    """account.EvalAccount (non-book branch, its code kept line for line for "as now") with the ORB strategies."""

    def __init__(self, S, strat="as now", **kw):
        super().__init__(S, **kw)
        self.strat = strat
        G.setdefault("log", None)

    def _orb_plan(self, adr):
        """(n, $ loss of n at the stop with commission) of the ORB at this ADR before the cushion's cut."""
        cap = self.R["target"] * self.cons
        n = max(1, int(math.floor(cap / (1.0 * adr * A.PV))))
        return n, (0.10 * adr + self.slip) * A.PV + self.comm

    def _orb(self, d, r, side, room, pnl_now):
        """O1's trade with at most `room` $ of loss: net $, or None if not even 1 MNQ fits."""
        adr, m = r["adr"], self.m
        n, risk1 = self._orb_plan(adr)
        n = min(n, int(math.floor(room / risk1)))
        if n < 1:
            return None
        need = max(self.R["target"], self.best / self.cons)
        td = min(1.0 * adr, self.R["target"] * self.cons / (n * A.PV), (max(need - pnl_now, 0.0) + 15.0 * m) / (n * A.PV))
        E0 = r["od"]["E"] + side * self.slip
        px, _ = A.bracket_exit(r["od"]["w"], side, E0, 0.10 * adr, td, self.slip)
        if G["log"] is not None:
            G["log"].append(("od", int(d), side, E0, 0.10 * adr, td, self.slip, px, n))
        return (px - E0) * side * n * A.PV - n * self.comm

    def _bracket(self, d, r, leg, side, cushion_for_cap, pnl_now):
        adr = r["adr"]
        n, sd, td = A.eval_bracket(adr, cushion_for_cap, self.best, pnl_now, self.cons, self.span, self.improved,
                                   self.comm, self.size, self.risk_k, R=self.R, dll=self.dll_left)
        E0 = r[leg]["E"] + side * self.slip
        px, _ = A.bracket_exit(r[leg]["w"], side, E0, sd, td, self.slip)
        if G["log"] is not None:
            G["log"].append((leg, int(d), side, E0, sd, td, self.slip, px, n))
        return (px - E0) * side * n * A.PV - n * self.comm

    def step(self, d):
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
            st = self.strat
            reserve = 0.0
            if st == "O3 book plus ORB" and not half:        # room kept for the ORB's possible loss (known at 18:10)
                n, risk1 = self._orb_plan(adr)
                reserve = n * risk1
                if self.dll is not None:
                    reserve = min(reserve, self.dll)
            day_on = day_od = 0.0
            on_tr = od_tr = False
            if st in ("as now", "O2 overnight, else ORB", "O3 book plus ORB") and so != 0:
                c_cap = cushion - reserve
                if self.dll is not None:
                    self.dll_left = self.dll - reserve
                if c_cap - 5.0 * m >= 25.0 * m:
                    day_on = self._bracket(d, r, "on", so, c_cap, self.pnl)
                    on_tr = True
            if st in ("as now", "O3 book plus ORB") and not on_tr and sd != 0:
                c_cap = cushion - reserve
                if self.dll is not None:
                    self.dll_left = self.dll - reserve
                if c_cap - 5.0 * m >= 25.0 * m:
                    day_od = self._bracket(d, r, "od", sd, c_cap, self.pnl)
                    od_tr = True
            day_orb, orb_tr = 0.0, False
            if sd != 0 and (st == "O1 ORB only" or (st == "O2 overnight, else ORB" and not on_tr) or st == "O3 book plus ORB"):
                if od_tr:                                     # the drive at the same moment: only the room kept for it
                    room = reserve
                else:                                         # the overnight trade (if any) closed at 09:30
                    room = cushion + day_on - 5.0 * m
                    if self.dll is not None:
                        room = min(room, self.dll + min(day_on, 0.0))
                v = self._orb(d, r, sd, room, self.pnl + day_on)
                if v is not None:
                    day_orb, orb_tr = v, True
            day = day_on + day_od + day_orb
            traded = on_tr or od_tr or orb_tr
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


def run_one(S, k0, c, strat):
    acct = RaceEval(S, strat=strat, **ek_of(c))
    for k in range(k0, len(S.days)):
        res = acct.step(S.days[k])
        if res == "dead":
            return "fail", k - 1, k - k0
        if res is not None:
            return res, k, k - k0 + 1
    return "open", len(S.days) - 1, len(S.days) - k0


def period_ks(S, period):
    days = [str(np.datetime64(int(d), "D")) for d in S.days]
    k0 = G[period + "_k0"]
    if period == "A":
        return [k for k in range(k0, len(days)) if days[k] < SPLIT]
    if period == "B":
        return [k for k in range(k0, len(days)) if days[k] >= SPLIT]
    return list(range(k0, len(days)))


def job(a):
    period, c, strat = a
    S = G[period + "_S"]
    ks_ = period_ks(S, period)
    res = {k: run_one(S, k, c, strat) for k in ks_}
    if strat == "as now":
        for k in ks_:
            r = A.run_eval(S, k, **ek_of(c))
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
    return dict(period=period, type=c, strategy=strat, started=len(fin), passed=len(pas),
                pass_pct=round(100 * len(pas) / len(fin), 2) if fin else float("nan"), chain_passes=tp, chain_sessions=ts,
                throughput=round(100 * tp / ts, 3) if ts else float("nan"), sessions_to_pass=med(pas),
                sessions_to_fail=med(fai), over_within_5_pct=round(100 * np.mean([v[2] <= 5 for v in fin]), 1) if fin else float("nan"))


def pr(r):
    return 100.0 * r["passed"] / r["started"] if r["started"] else float("nan")


def th(r):
    return 100.0 * r["chain_passes"] / r["chain_sessions"] if r["chain_sessions"] else 0.0


def by_hand(R, lock, pass_cons, max_days, m, day_pnl, traded, days):
    """The evaluation's rules written out separately: expiry, abandon under $50 x m, the floor (trailing the highest
    end-of-day balance by the max loss, fixed at `lock` once the high reaches max loss + lock), fail at or under it,
    pass at the target with the best traded day inside the consistency share."""
    pnl = peak = best = 0.0
    for j, dd in enumerate(days):
        if max_days is not None and dd - days[0] >= max_days:
            return "fail", j
        floor = lock if peak >= R["mll"] + lock else peak - R["mll"]
        if pnl - floor < 50.0 * m:
            return "fail", j - 1
        pnl += day_pnl.get(j, 0.0)
        if j in traded:
            best = max(best, day_pnl[j])
        if pnl <= floor:
            return "fail", j
        peak = max(peak, pnl)
        if pnl >= max(R["target"], best / pass_cons):
            return "pass", j
    return "open", len(days) - 1


def raw_check(fd, c, strat):
    import mae_test as M
    M.init(fd)
    S = M.G["S"]
    A.bracket_exit = M.G["orig_bx"]
    G["log"] = []
    ek = ek_of(c)
    probe = RaceEval(S, strat=strat, **ek)
    k0 = BT.live_mask(M.G["D"])[1]
    days = [str(np.datetime64(int(d), "D")) for d in S.days]
    n_tr = n_ev = 0
    for k in [k for k in range(k0, len(S.days)) if days[k] >= SPLIT]:
        del G["log"][:]
        res, k_end, _ = run_one(S, k, c, strat)
        day_pnl, traded = {}, set()
        pos = {int(d): j for j, d in enumerate(S.days[k:])}
        for leg, d, side, E0, sd, td, sl, px, n in G["log"]:
            r = M.ref_eval_exit(d, leg, side, sd, td, sl)
            assert abs(r[0] - E0) < 1e-9 and abs(r[1] - px) < 1e-9, (days[k], leg, r, E0, px)
            j = pos[d]
            day_pnl[j] = day_pnl.get(j, 0.0) + (r[1] - E0) * side * n * A.PV - n * COMM
            traded.add(j)
            n_tr += 1
        got = by_hand(probe.R, probe.lock, probe.pass_cons, probe.max_days, probe.m, day_pnl, traded,
                      [int(d) for d in S.days[k:]])
        assert got == (res, k_end - k), (c, strat, days[k], got, res, k_end - k)
        n_ev += 1
    G["log"] = None
    return (f"raw bars: {c} {strat}: {n_tr} trades in the {n_ev} evaluations started in half B recomputed on the raw bars "
            f"agree; all {n_ev} results re-derived with the type's rules written out separately agree")


def screen(fd, fd_nq, out):
    assert E.OD_K == 0.05 and COMM == 1.0
    os.makedirs(out, exist_ok=True)
    for period, dd in (("A", fd), ("NQ", fd_nq)):
        D = X.R7.load(dd)
        G[period + "_S"], G[period + "_k0"] = D.S, BT.live_mask(D)[1]
    G["B_S"], G["B_k0"] = G["A_S"], G["A_k0"]
    with get_context("fork").Pool(4) as p:
        rows = p.map(job, [(per, c, s) for per in ("A", "B", "NQ") for c in TYPES for s in STRATS], chunksize=1)
    with open(os.path.join(out, "candidates.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    lines = ["check: as-now through the race class equals account.run_eval with each type's own rules on every start of "
             "half A, half B and the NQ years"]
    by = {(r["period"], r["type"], r["strategy"]): r for r in rows}
    picks = []
    for c in TYPES:
        now = {per: by[(per, c, "as now")] for per in ("A", "B", "NQ")}
        lines.append(f"{c}: as now A {pr(now['A']):.2f}% / {th(now['A']):.3f}; B {pr(now['B']):.2f}% / {th(now['B']):.3f}; "
                     f"NQ {pr(now['NQ']):.2f}% / {th(now['NQ']):.3f}")
        for s in STRATS[1:]:
            a, b, q = (by[(per, c, s)] for per in ("A", "B", "NQ"))
            lines.append(f"  {s}: A {pr(a):.2f}% / {th(a):.3f}; B {pr(b):.2f}% / {th(b):.3f}; NQ {pr(q):.2f}% / {th(q):.3f}; "
                         f"sessions to pass {a['sessions_to_pass']:g} / fail {a['sessions_to_fail']:g} (A)")
        cand = [by[("A", c, s)] for s in STRATS[1:] if th(by[("A", c, s)]) >= th(now["A"])
                and pr(by[("A", c, s)]) >= pr(now["A"]) + 2.0]
        if not cand:
            lines.append(f"  rule 1 ({c}): none qualifies; as now")
            continue
        best = sorted(cand, key=lambda r: (-pr(r), -th(r)))[0]
        ok = True
        for per in ("B", "NQ"):
            r = by[(per, c, best["strategy"])]
            c1, c2 = pr(r) >= pr(now[per]) + 2.0, th(r) >= 0.95 * th(now[per])
            ok &= c1 and c2
            lines.append(f"  rule 2 ({c}, {per}): {best['strategy']} {pr(r):.2f}% against {pr(now[per]):.2f}% "
                         f"({'holds' if c1 else 'fails'}), {th(r):.3f} against {th(now[per]):.3f} ({'holds' if c2 else 'fails'})")
        lines.append(f"  pick ({c}): {best['strategy']} -> " + ("confirmed" if ok else "fails confirmation"))
        if ok:
            picks.append((c, best["strategy"]))
    for c, s in picks:
        lines.append(raw_check(fd, c, s))
    lines.append("confirmed picks: " + ("; ".join(f"{c}={s}" for c, s in picks) if picks else "none: the round ends"))
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


def _pjob(a):
    import startbig as SB
    mode, k = a
    SB.PO.set_variant(SB.BASE)
    for c, strat in G["plan_map"].get(mode, {}).items():
        SB.F8.CFG[c]["ek"] = dict(SB.F8.CFG[c]["ek"], r24strat=strat)
    SB.G.update(size=25, cash=0.0)
    row = SB.F8.run_big(("his order", k))
    row.update(way="ladder (your plan now)", start_size=25, start_cash=0.0, variant=SB.BASE, mode=mode)
    return row


def make_eval(S, **kw):
    strat = kw.pop("r24strat", None)
    return A.EvalAccount(S, **kw) if strat is None else RaceEval(S, strat=strat, **kw)


def plan(fd, out, spec):
    """Your plan with the given strategies on their evaluation types, e.g. "lucid:L25f=O1 ORB only,L50f=O1 ORB only"
    (several modes separated by ';'); "now" is always run and checked against startbig.py."""
    import gzip
    import startbig as SB
    F8_ = SB.F8
    modes = {"now": {}}
    for part in spec.split(";"):
        name, m = part.split(":", 1)
        modes[name] = dict(x.split("=", 1) for x in m.split(","))
    G["plan_map"] = modes
    SB.PO.X.init(fd, SLIP)
    F8_.PS._init("fut", fd)
    F8_.FundedAccount = SB.PO.FA
    F8_.CONFIGS = tuple(F8_.CONFIGS) + ("L50f",)
    SB.PO.G["slip"] = SLIP
    SB.PO.G["base_fk"] = {c: dict(F8_.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8_.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    F8_.EvalAccount = make_eval
    S = F8_.PS._S["S"]
    starts = F8_.PS.starts(S, F8_.PS.FUT_FIRST, "2023-11", every=5)
    with get_context("fork").Pool(4) as p:
        rows = p.map(_pjob, [(m, k) for m in modes for k in starts], chunksize=4)
    here = os.path.dirname(os.path.abspath(__file__))
    ref = {r["start"]: r for r in csv.DictReader(gzip.open(os.path.join(
        here, "results_mnq_dec2", "results_startbig", "runs_slip0.75.csv.gz"), "rt")) if r["way"] == "ladder (your plan now)"}
    bad = sum(1 for r in rows if r["mode"] == "now" for c, vb in ref[r["start"]].items()
              if not ((str(r.get(c, "")) == vb) or (vb != "" and r.get(c, "") != "" and abs(float(r[c]) - float(vb)) < 1e-6)))
    assert bad == 0, f"{bad} cells differ from startbig.py"
    lines = ["plan (information unless a pick was confirmed): check: the plan as now (205 runs) equals startbig.py's ladder in every column"]
    f = lambda R, c: np.array([float(r[c]) for r in R])  # noqa: E731
    R0 = sorted([r for r in rows if r["mode"] == "now"], key=lambda r: r["start"])
    m0 = f(R0, "made_36") - f(R0, "own_36")
    for mode in modes:
        if mode == "now":
            continue
        R1 = sorted([r for r in rows if r["mode"] == mode], key=lambda r: r["start"])
        m1 = f(R1, "made_36") - f(R1, "own_36")
        d = m1 - m0
        lines.append(f"  {mode} ({modes[mode]}): 3 years typical ${np.median(m1):,.0f} (as now ${np.median(m0):,.0f}); more in "
                     f"{int((d > 0).sum())} of {len(d)}, median difference {np.median(d):+,.0f}, average {d.mean():+,.0f}; broke "
                     f"{100 * np.mean(f(R1, 'broke_restarts') > 0):.1f}% (as now {100 * np.mean(f(R0, 'broke_restarts') > 0):.1f}%); "
                     f"year 1 typical ${np.median(f(R1, 'made_12') - f(R1, 'own_12')):,.0f} (as now "
                     f"${np.median(f(R0, 'made_12') - f(R0, 'own_12')):,.0f}); first payout month {np.median(f(R1, 'first_payout_month')):.1f} "
                     f"(as now {np.median(f(R0, 'first_payout_month')):.1f})")
    with open(os.path.join(out, "decision.txt"), "a") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "screen":
        screen(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        plan(sys.argv[2], sys.argv[3], sys.argv[4])
