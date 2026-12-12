#!/usr/bin/env python3
"""Round 39 (PREREG_R39.md): the six strategies never run in today's evaluation race, each as a third choice and in place
of the drive.

usage: ONR_OD_K=0.05 python3 -I r39_six.py MNQ_DIR NQ1719_DIR CFD5_DIR OUT_DIR
Entries come from each strategy's own code: A09 from r19_a09_check.a09, PDL from r17_sleeves, strategies 3-5 from round
19's kernels (checked against round 19's py_run), the Williams breakout written here from wz_check.py's rules.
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
import r17_sleeves as R17  # noqa: E402
import r19_a09_check as A9  # noqa: E402
import r19_search as R19  # noqa: E402
import r24_orb as R24  # noqa: E402
import r36_r7legs as R36  # noqa: E402

R7 = R36.R7
KW = R36.KW
G = R24.G
STRATS = ["A09", "PDL", "late-day momentum", "60-minute ORB", "overnight-level failed breakout", "Williams breakout"]
R19_PICKS = {"late-day momentum": "N1|ref:ro|T:15:00|X:15:30|q:0.2|mom|stop:0.0",
             "60-minute ORB": "N2|or60|until13:00|stop:0.3adr|tgt2.0R|with_gap",
             "overnight-level failed breakout": "N3|on|failed|until15:00|stop0.1|tgt0.0R"}
ROLES = ("third choice", "instead of the drive")
CANDS = ["as now"] + [f"{s}, {r}" for s in STRATS for r in ROLES]
PERIODS = ("A", "B", "NQ", "CFD")
FIRST_CFD = "2011-01-03"
LAST_1555 = R7.RTH1 - 2                  # slot 262: the 15:50 bar (out at the 15:55 bar's open)
LAST_1600 = R7.RTH1 - 1                  # slot 263: the 15:55 bar (out at 16:00)


def entries(dd):
    """Per strategy: {session index: (side, entry slot, entry price before slippage, 'open' | 'stop', last bar)}."""
    I = R19.In(dd)
    D = I.D
    O, H, L = D.O, D.H, D.L
    cfgs = {c["id"]: c for c in R19.configs()}
    out = {s: {} for s in STRATS}
    notes = []
    for name, cid in R19_PICKS.items():
        c = cfgs[cid]
        r = R19.run(I, c)
        g2, rt2, sf2 = R19.py_run(I, c)
        assert np.allclose(r["g"], g2, atol=1e-9) and np.array_equal(r["rt"], rt2) and np.array_equal(r["sf"], sf2), name
        last = (c["jx"] - 1) if c["fam"] == "N1" else LAST_1600
        for i in np.flatnonzero(r["side"] != 0):
            out[name][int(i)] = (int(r["side"][i]), int(r["es"][i]), float(r["ep"][i]),
                                 "stop" if c["fam"] == "N2" else "open", last)
        notes.append(f"{name}: round 19's kernel equals its separately written py_run on all {D.n} sessions")
    half = np.array([A.is_half(int(d)) for d in D.days])
    skip_pdl = R17.no_pdl_days(D)
    for i in range(D.n):
        if not D.has_rth[i] or half[i] or not np.isfinite(D.adr[i]):
            continue
        t = A9.a09(D, i)
        if t is not None:
            out["A09"][i] = (t["side"], t["e"], float(O[i, t["e"]]), "open", LAST_1555)
        p = I.prev[i]
        if p < 0:
            continue
        if D.iso[i] not in skip_pdl:
            br = R17.pdl_breaks(D, i, p)
            if br:
                j, s = br[0]
                e = R17._entry(O, i, j)
                if e is not None:
                    out["PDL"][i] = (s, e, float(O[i, e]), "open", LAST_1555)
        dO = O[i, R7.RTH0]
        R1 = D.rh[p] - D.rl[p]
        if np.isfinite(dO) and np.isfinite(R1):
            up, dn = dO + 0.3 * R1, dO - 0.3 * R1
            for j in range(R7.RTH0, R7.RTH1):
                if not np.isfinite(O[i, j]):
                    continue
                hu, hd = H[i, j] >= up, L[i, j] <= dn
                if hu and hd:
                    break
                if hu or hd:
                    s = 1 if hu else -1
                    out["Williams breakout"][i] = (s, j, float(max(up, O[i, j]) if hu else min(dn, O[i, j])), "stop", LAST_1600)
                    break
    return I, out, notes


class R39Eval(A.EvalAccount):
    """account.EvalAccount.step (non-book branch, line for line) with strategy X as a third choice or instead of the drive."""

    def __init__(self, S, strat=None, role=None, idx=None, D=None, ent=None, **kw):
        super().__init__(S, **kw)
        self.strat, self.role, self.idx, self.D, self.ent = strat, role, idx, D, ent

    def _br(self, adr, cushion):
        return A.eval_bracket(adr, cushion, self.best, self.pnl, self.cons, self.span, self.improved, self.comm, self.size,
                              self.risk_k, R=self.R, dll=self.dll)

    def _x(self, d, adr, cushion):
        i = self.idx[int(d)]
        e = self.ent.get(i)
        if e is None:
            return None
        side, j, px0, kind, last = e
        D = self.D
        n, sd, td = self._br(adr, cushion)
        Ev = px0 + side * self.slip
        if kind == "stop" and ((side == 1 and D.L[i, j] <= Ev - sd) or (side == -1 and D.H[i, j] >= Ev + sd)):
            px = Ev - side * sd - side * self.slip                    # stopped inside the fill bar
        else:
            j0 = j + 1 if kind == "stop" else j
            ok = np.isfinite(D.O[i, j0:last + 1])
            w = E.Win(D.O[i, j0:last + 1][ok], D.H[i, j0:last + 1][ok], D.L[i, j0:last + 1][ok], D.C[i, j0:last + 1][ok])
            px, _ = A.bracket_exit(w, side, Ev, sd, td, self.slip)
        if G.get("log") is not None:
            G["log"].append(("x", int(d), side, Ev, sd, td, px, n, j, kind))
        return (px - Ev) * side * n * A.PV - n * self.comm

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
                n, sd, td = self._br(adr, cushion)
                Ev = r["on"]["E"] + side * self.slip
                px, _ = A.bracket_exit(r["on"]["w"], side, Ev, sd, td, self.slip)
                if G.get("log") is not None:
                    G["log"].append(("on", int(d), side, Ev, sd, td, px, n))
                day, traded = (px - Ev) * side * n * A.PV - n * self.comm, True
            half = self.improved and A.is_half(d)
            if not traded and not half and self.role != "instead of the drive":
                side = S.od_side(d, self.od_k)
                if side != 0:
                    n, sd, td = self._br(adr, cushion)
                    Ev = r["od"]["E"] + side * self.slip
                    px, _ = A.bracket_exit(r["od"]["w"], side, Ev, sd, td, self.slip)
                    if G.get("log") is not None:
                        G["log"].append(("od", int(d), side, Ev, sd, td, px, n))
                    day, traded = (px - Ev) * side * n * A.PV - n * self.comm, True
            if not traded and not half and self.strat is not None:
                v = self._x(d, adr, cushion)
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


def split(cand):
    if cand == "as now":
        return None, None
    s, r = cand.rsplit(", ", 1)
    return s, r


def run_one(S, idx, D, ent, k0, strat, role):
    acct = R39Eval(S, strat=strat, role=role, idx=idx, D=D, ent=ent, **KW)
    for k in range(k0, len(S.days)):
        res = acct.step(S.days[k])
        if res == "dead":
            return "fail", k - 1, k - k0
        if res is not None:
            return res, k, k - k0 + 1
    return "open", len(S.days) - 1, len(S.days) - k0


def job(a):
    period, cand = a
    src = "A" if period == "B" else period
    S, idx, D, ents = (G[src + k] for k in ("_S", "_idx", "_D", "_ent"))
    strat, role = split(cand)
    ent = ents[strat] if strat else {}
    ks_ = R24.period_ks(S, period)
    res = {k: run_one(S, idx, D, ent, k, strat, role) for k in ks_}
    if cand == "as now":
        for k in ks_:
            r = A.run_eval(S, k, **KW)
            assert (r["result"], r["k_end"], r["days"]) == res[k], (period, k)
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
    return dict(period=period, candidate=cand, started=len(fin), passed=len(pas), pass_pct=round(100 * len(pas) / len(fin), 2),
                chain_passes=tp, chain_sessions=ts, throughput=round(100 * tp / ts, 3),
                sessions_to_pass=float(np.median(pas)) if pas else float("nan"))


def main(fd, fd_nq, fd_cfd, out):
    assert E.OD_K == 0.05
    os.makedirs(out, exist_ok=True)
    lines = []
    for period, dd in (("A", fd), ("NQ", fd_nq), ("CFD", fd_cfd)):
        I, ent, notes = entries(dd)
        D = I.D
        k0 = BT.live_mask(D)[1]
        if period == "CFD":
            days = [str(np.datetime64(int(d), "D")) for d in D.S.days]
            k0 = max(k0, next(k for k, s in enumerate(days) if s >= FIRST_CFD))
        G[period + "_S"], G[period + "_D"], G[period + "_k0"], G[period + "_ent"] = D.S, D, k0, ent
        G[period + "_idx"] = {int(d): i for i, d in enumerate(D.days)}
        tag = {"A": "MNQ file", "NQ": "NQ 2017-19", "CFD": "CFD 2011-16"}[period]
        lines += [f"check ({tag}): {x}" for x in notes]
        lines.append(f"entries ({tag}, sessions with one): " + ", ".join(f"{s} {len(ent[s])}" for s in STRATS))
    G["B_k0"] = G["A_k0"]
    with get_context("fork").Pool(4) as p:
        rows = p.map(job, [(per, c) for per in PERIODS for c in CANDS], chunksize=1)
    with open(os.path.join(out, "candidates.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    by = {(r["period"], r["candidate"]): r for r in rows}
    pr, th = R24.pr, R24.th
    now = {per: by[(per, "as now")] for per in PERIODS}
    score = lambda r, per: (th(r) / th(now[per])) * (pr(r) / pr(now[per]))  # noqa: E731
    lines.append("check: as now through the class equals account.run_eval on every start of all four periods")
    lines.append("as now: " + "; ".join(f"{per} {pr(now[per]):.2f}% / {th(now[per]):.3f}" for per in PERIODS))
    for c in CANDS[1:]:
        lines.append(f"  {c}: " + "; ".join(f"{per} {pr(by[(per, c)]):.2f}% / {th(by[(per, c)]):.3f} ({score(by[(per, c)], per):.3f})"
                                           for per in PERIODS))
    qual = sorted([c for c in CANDS[1:] if pr(by[("A", c)]) >= pr(now["A"]) - 0.5 and th(by[("A", c)]) >= th(now["A"])
                   and score(by[("A", c)], "A") >= 1.05], key=lambda c: -score(by[("A", c)], "A"))
    lines.append(f"rule 1 (2019-22): {len(qual)} qualify" + (": " + ", ".join(qual) if qual else ""))
    if qual:
        best, ok = qual[0], True
        for per in ("B", "NQ", "CFD"):
            r = by[(per, best)]
            c1 = pr(r) >= pr(now[per]) - 0.5 and th(r) >= 0.95 * th(now[per]) and score(r, per) >= 1.05
            ok &= c1
            lines.append(f"rule 2, {per}: {best} {pr(r):.2f}% / {th(r):.3f}, score {score(r, per):.3f} -> {'holds' if c1 else 'fails'}")
        lines.append(f"pick: {best} -> " + ("confirmed (the raw-bar check and the plan come next)" if ok else "fails confirmation"))
    else:
        lines.append("no candidate qualifies on 2019-22: the round ends")
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:5])
