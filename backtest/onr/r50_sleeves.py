#!/usr/bin/env python3
"""Round 50 (PREREG_R50.md): N1 with more sleeves on quiet sessions (the earliest entry among them), and N1's band.

usage: ONR_OD_K=0.05 python3 -I r50_sleeves.py MNQ_DIR NQ1719_DIR CFD5_DIR OUT_DIR
  MNQ_DIR: data_es (your MNQ file with the S&P 500 futures input, to Nov 20 2026); NQ1719_DIR: the NQ futures 2017-19;
  CFD5_DIR: round 37's 5-minute Nasdaq CFD 2011-16.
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
import r36_r7legs as R36  # noqa: E402
import r39_six as R39  # noqa: E402
import r49_dry as R49  # noqa: E402

R7 = R36.R7
KW = R36.KW
G = R24.G
SIX = R39.STRATS
ORDER = ["noise"] + SIX
BANDS = {"noise": 1.5, "noise x1.0": 1.0, "noise x1.25": 1.25, "noise x2.0": 2.0}
CANDS = {"as now": (), "N1": ("noise",)}
for _s in SIX:
    CANDS[f"N1 + {_s}"] = ("noise", _s)
CANDS["N1 + all six"] = tuple(ORDER)
for _b in ("noise x1.0", "noise x1.25", "noise x2.0"):
    CANDS[f"N1, band x{BANDS[_b]:g}"] = (_b,)
CHECK_ONLY = {f"{_s}, third choice": (_s,) for _s in SIX}            # round 39's single sleeves, to reproduce
NEW = [c for c in CANDS if c not in ("as now", "N1")]
PERIODS = ("A", "B", "NQ", "CFD")


def rank_key(name, e):
    """earlier bar first; an entry at a bar's open before a stop entry inside it; then the fixed order"""
    base = "noise" if name.startswith("noise") else name
    return (e[1], 0 if e[3] == "open" else 1, ORDER.index(base))


class R50Eval(A.EvalAccount):
    """round 39's R39Eval (account.EvalAccount.step, non-book branch, line for line) with several third choices: on a
    quiet session the sleeve whose entry comes first"""

    def __init__(self, S, sleeves=(), idx=None, D=None, ent=None, **kw):
        super().__init__(S, **kw)
        self.sleeves, self.idx, self.D, self.ent = sleeves, idx, D, ent

    def _br(self, adr, cushion):
        return A.eval_bracket(adr, cushion, self.best, self.pnl, self.cons, self.span, self.improved, self.comm, self.size,
                              self.risk_k, R=self.R, dll=self.dll)

    def choose(self, i):
        best = None
        for name in self.sleeves:
            e = self.ent[name].get(i)
            if e is not None and (best is None or rank_key(name, e) < rank_key(*best)):
                best = (name, e)
        return best

    def _x(self, i, adr, cushion, e):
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
                day, traded = (px - Ev) * side * n * A.PV - n * self.comm, True
            half = self.improved and A.is_half(d)
            if not traded and not half:
                side = S.od_side(d, self.od_k)
                if side != 0:
                    n, sd, td = self._br(adr, cushion)
                    Ev = r["od"]["E"] + side * self.slip
                    px, _ = A.bracket_exit(r["od"]["w"], side, Ev, sd, td, self.slip)
                    day, traded = (px - Ev) * side * n * A.PV - n * self.comm, True
            if not traded and not half and self.sleeves:
                i = self.idx[int(d)]
                c = self.choose(i)
                if c is not None:
                    day, traded = self._x(i, adr, cushion, c[1]), True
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


def run_one(S, idx, D, ent, k0, sleeves):
    acct = R50Eval(S, sleeves=sleeves, idx=idx, D=D, ent=ent, **KW)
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
    S, idx, D, ent = (G[src + k] for k in ("_S", "_idx", "_D", "_ent"))
    sleeves = {**CANDS, **CHECK_ONLY}[cand]
    ks_ = R24.period_ks(S, period)
    res = {k: run_one(S, idx, D, ent, k, sleeves) for k in ks_}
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
    dry = R49.dry_stats({k: v[:2] for k, v in res.items()}, ks_)
    return dict(period=period, candidate=cand, started=len(fin), passed=len(pas), pass_pct=round(100 * len(pas) / len(fin), 2),
                chain_passes=tp, chain_sessions=ts, throughput=round(100 * tp / ts, 3),
                sessions_to_pass=float(np.median(pas)) if pas else float("nan"),
                dry_per250=round(dry["dry_per250"], 4), dry_share=round(dry["dry_share"], 4), longest_gap=dry["longest_gap"])


def main(fd, fd_nq, fd_cfd, out):
    assert E.OD_K == 0.05 and A.COMM_RT == 1.0
    os.makedirs(out, exist_ok=True)
    lines = ["Round 50 (PREREG_R50.md)", ""]
    for period, dd in (("A", fd), ("NQ", fd_nq), ("CFD", fd_cfd)):
        I, ent, notes = R39.entries(dd)
        D = I.D
        P = R7.Inputs(D)
        for b, m in BANDS.items():
            r = R7.run(P, dict(R36.F3, m=m))
            side, es, ep = r["side"].astype(np.int64), r["es"].astype(np.int64), r["ep"].astype(float)
            ent[b] = {int(i): (int(side[i]), int(es[i]), float(ep[i]), "open", R39.LAST_1600) for i in np.flatnonzero(side != 0)}
        nz = R36.noise_entries(D)
        assert all(ent["noise"][i][:3] == (int(nz[0][i]), int(nz[1][i]), float(nz[2][i])) for i in ent["noise"])
        assert len(ent["noise"]) == int((nz[0] != 0).sum())
        k0 = BT.live_mask(D)[1]
        if period == "CFD":
            days = [str(np.datetime64(int(d), "D")) for d in D.S.days]
            k0 = max(k0, next(k for k, s in enumerate(days) if s >= R39.FIRST_CFD))
        G[period + "_S"], G[period + "_D"], G[period + "_k0"], G[period + "_ent"] = D.S, D, k0, ent
        G[period + "_idx"] = {int(d): i for i, d in enumerate(D.days)}
        # the earliest-entry choice written again: sort the sleeves' entries by (bar, open before stop, order)
        acct = R50Eval(D.S, sleeves=CANDS["N1 + all six"], idx=G[period + "_idx"], D=D, ent=ent, **KW)
        n_chk = 0
        for i in range(D.n):
            opts = []
            for pos, name in enumerate(ORDER):
                e = ent[name].get(i)
                if e is not None:
                    opts.append(((e[1], 0 if e[3] == "open" else 1, pos), name))
            want = sorted(opts)[0][1] if opts else None
            got = acct.choose(i)
            assert (got[0] if got else None) == want, (period, i, got, want)
            n_chk += want is not None
        tag = {"A": "MNQ file", "NQ": "NQ 2017-19", "CFD": "CFD 2011-16"}[period]
        lines += [f"check ({tag}): {x}" for x in notes]
        lines.append(f"check ({tag}): the earliest-entry choice written again agrees on all {n_chk} sessions with an entry; "
                     f"the noise area at x1.5 equals round 36's entries")
        lines.append(f"entries ({tag}, sessions with one): " + ", ".join(f"{s} {len(ent[s])}" for s in list(BANDS) + SIX))
    G["B_k0"] = G["A_k0"]
    names = list(CANDS) + list(CHECK_ONLY)
    with get_context("fork").Pool(4) as p:
        rows = p.map(job, [(per, c) for per in PERIODS for c in names], chunksize=1)
    with open(os.path.join(out, "candidates.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    by = {(r["period"], r["candidate"]): r for r in rows}
    # reproduce rounds 36, 37 and 39
    here = os.path.dirname(os.path.abspath(__file__))
    old = {}
    for rnd in ("results_r36", "results_r37", "results_r39"):
        for r in csv.DictReader(open(os.path.join(here, "results_mnq_dec2", rnd, "candidates.csv"))):
            old[(r["period"], r["candidate"])] = (int(r["started"]), int(r["passed"]))
    pairs = [((per, "as now"), (per, "as now")) for per in PERIODS]
    pairs += [((per, "N1"), (per, "N1 overnight, else drive, else noise area")) for per in PERIODS]
    pairs += [((per, c), (per, c)) for per in PERIODS for c in CHECK_ONLY]
    n_rep = 0
    for mine, theirs in pairs:
        if theirs in old:
            assert (by[mine]["started"], by[mine]["passed"]) == old[theirs], (mine, by[mine]["started"], by[mine]["passed"], old[theirs])
            n_rep += 1
    lines.append(f"check: as now through the class equals account.run_eval on every start of all four periods; "
                 f"{n_rep} started / passed counts of rounds 36, 37 and 39 reproduced exactly")
    pr, th = R24.pr, R24.th
    now = {per: by[(per, "as now")] for per in PERIODS}
    score = lambda r, per: (th(r) / th(now[per])) * (pr(r) / pr(now[per]))  # noqa: E731
    lines.append("")
    lines.append("pass rate / passes per 100 slot sessions (score); dry stretches per 250 sessions (share inside them):")
    for c in CANDS:
        lines.append(f"  {c}: " + "; ".join(f"{per} {pr(by[(per, c)]):.1f}% / {th(by[(per, c)]):.2f} ({score(by[(per, c)], per):.2f}); "
                                           f"dry {by[(per, c)]['dry_per250']:.2f} ({100 * by[(per, c)]['dry_share']:.0f}%)"
                                           for per in PERIODS))
    qual = sorted([c for c in NEW if pr(by[("A", c)]) >= pr(now["A"]) - 0.5 and th(by[("A", c)]) >= th(now["A"])
                   and score(by[("A", c)], "A") >= 1.05], key=lambda c: -score(by[("A", c)], "A"))
    lines.append(f"rule 1 (2019-22): {len(qual)} of the {len(NEW)} new candidates qualify" + (": " + ", ".join(qual) if qual else ""))
    if qual:
        best, ok = qual[0], True
        for per in ("B", "NQ", "CFD"):
            r = by[(per, best)]
            c1 = pr(r) >= pr(now[per]) - 0.5 and th(r) >= 0.95 * th(now[per]) and score(r, per) >= 1.05
            ok &= c1
            lines.append(f"rule 2, {per}: {best} {pr(r):.2f}% / {th(r):.3f}, score {score(r, per):.3f} -> {'holds' if c1 else 'fails'}")
        lines.append(f"pick: {best} -> " + ("CONFIRMED (your plan and the raw-bar check come next)" if ok else "fails confirmation"))
        others = [c for c in qual[1:] if all(pr(by[(p_, c)]) >= pr(now[p_]) - 0.5 and th(by[(p_, c)]) >= 0.95 * th(now[p_])
                                             and score(by[(p_, c)], p_) >= 1.05 for p_ in ("B", "NQ", "CFD"))]
        lines.append("information: other half-A qualifiers that would also pass all three confirmations: " + (", ".join(others) or "none"))
    else:
        lines.append("no new candidate qualifies on 2019-22: the round ends")
    txt = "\n".join(lines) + "\n"
    open(os.path.join(out, "decision.txt"), "w").write(txt)
    print(txt, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:5])
