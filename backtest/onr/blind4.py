#!/usr/bin/env python3
"""blind3.py at one contract per account (asked Dec 2 2026: the friend's setup trades one contract max).

usage: ONR_OD_K=0.05 python3 -I blind4.py FUT_DATA_DIR OUT_DIR

Versions: funded 1 MNQ a leg with the pyramid's add (round 9's 1 MNQ design, r9fix1); funded 1 MNQ and no add (never more
than 1 contract open); and that with evaluations at 1 MNQ too (each eval trade keeps its stop and target distance in
points, at 1 contract). Everything else as in blind3.py. Writes blind4_runs.csv and blind4_summary.csv.


Funded accounts trade round 9's "honest" blind rebuild (r9_honest.py "B60|on": every setting re-chosen on sessions
before 2024 - pyramid at a 0.05 ADR drive, stop 0.50, add +0.10, trail 0.50; ONR's 60-minute IB on the drive's side;
overnight at |score| >= 0.8932, stop 1.0 ADR capped to the day's budget). Evaluations trade as built (as in round 9).
The funded pause uses the blind book's own paper results (one fresh 50K account a session, last 60 sessions below $0).
Fills: 0.75 tick a fill on the pyramid, the IB and the overnight trade's entry and stop (targets none), through the
engine's own slip. No edge cut: the blind book is the out-of-sample version itself. No late nights (they cost nothing
on average, forecast2.py).
Check first: the same account class with the as-built legs, no slip, must reproduce forecast2.py's "0 backtest".
Writes blind4_runs.csv and blind4_summary.csv.
"""
import copy
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_fd, _out = sys.argv[1], sys.argv[2]
import forecast as F  # noqa: E402  (sets sys.argv for pauses.py)
import r9_honest as R9  # noqa: E402
import engine as EN  # noqa: E402

PZ = F.PZ
SLIP = 0.75 * F.TICK


def slipped_b60(S, slip):
    """B60 legs with the engine's slip on the pyramid and the IB (timing keys kept from the no-slip legs)."""
    out = {}
    for d, rec in R9.LEGS["B60"].items():
        new = dict(rec)
        if rec["pyr"] is not None:
            k, nm, sd, rk, _, xk = rec["pyr"]
            p = EN.pyramid(S, d, sd, slip, stop=R9.B["stop"], add=R9.B["add"], trail=R9.B["trail"], n=1,
                           comm=R9.COMM_RT, fix_gap=True)[0]
            new["pyr"] = (k, nm, sd, rk, p, xk)
        if rec["ib"] is not None:
            k, nm, sd, rk, _, xk = rec["ib"]
            res = EN.ib_breakout(S, d, slip, stop=0.25, tgt=0.50, n=1, comm=R9.COMM_RT,
                                 only_side=rec["pyr"][2] if rec["pyr"] is not None else 0)
            new["ib"] = (k, nm, sd, rk, res[0], xk)
        out[d] = new
    return out


def noadd_b60(S, slip):
    """B60 legs with the pyramid never adding (1 contract at most), slip as given."""
    out = {}
    for d, rec in R9.LEGS["B60"].items():
        new = dict(rec)
        if rec["pyr"] is not None:
            k, nm, sd, rk, _, xk = rec["pyr"]
            p = EN.pyramid(S, d, sd, slip, stop=R9.B["stop"], add=1e9, trail=R9.B["trail"], n=1,
                           comm=R9.COMM_RT, fix_gap=True)[0]
            new["pyr"] = (k, nm, sd, rk, p, xk)
        if rec["ib"] is not None:
            k, nm, sd, rk, _, xk = rec["ib"]
            res = EN.ib_breakout(S, d, slip, stop=0.25, tgt=0.50, n=1, comm=R9.COMM_RT,
                                 only_side=rec["pyr"][2] if rec["pyr"] is not None else 0)
            new["ib"] = (k, nm, sd, rk, res[0], xk)
        out[d] = new
    return out


def main(fd, out):
    D = R9.init(fd)
    FL8 = PZ.ladder_setup()
    PS = FL8.PS
    PS._init("fut", fd)
    S = PS._S["S"]
    assert np.array_equal(np.asarray(S.days), np.asarray(D.S.days)), "the ladder and round 9 read different sessions"
    base_cfg = copy.deepcopy(FL8.CFG)
    fon0 = R9.funded_on
    R9.LEGS["B60s"] = slipped_b60(D.S, SLIP)
    R9.LEGS["B60n"] = noadd_b60(D.S, SLIP)
    R9.LEGS["B60n0"] = noadd_b60(D.S, 0.0)
    import account
    eb0 = account.eval_bracket

    def eb1(*a, **kw):
        n, sd, td = eb0(*a, **kw)
        return 1, sd, td
    

    class Funded(R9.Funded9):
        pass

    PZ._wrap(Funded, "funded")          # the pause reaches this class too
    FL8.FundedAccount = Funded

    def paper_mask(src, on, thr, fix1):
        """the pause: one fresh Lucid 50K funded account a session, the 60-session paper sum below $0 -> pause."""
        days = [d for d in S.days if d >= np.datetime64("2019-12-20").astype(int)]
        paper, has = [], []
        PZ.CTX.update(days=frozenset(), on=True)
        kw = dict(base_cfg["L50f"]["fk"], r9src=src, r9on=on, r9fix1=fix1)
        if thr is not None:
            kw["thr"] = thr
        for d in days:
            a = Funded(S, **kw)
            pnl0 = a.pnl
            a.step(d)
            v = a.pnl - pnl0
            paper.append(v)
            has.append(bool(a._took))
        m = PZ.mask(np.array(paper), np.array(has), ("roll", 60, 0.0, False))
        return frozenset(int(d) for d, x in zip(days, m) if x)

    def run(tag, src, on, thr, slip, years, fix1=True, evcap=False):
        mask = paper_mask({"B60s": "B60", "B60n": "B60n0"}.get(src, src), on, thr, fix1)
        F.set_world(FL8, base_cfg, copy.deepcopy(__import__("account").RULES), slip, 0.0, "as now")
        for c in FL8.CFG:
            FL8.CFG[c]["fk"].update(r9src=src, r9on=on, slip=0.0, r9fix1=fix1)
            if thr is not None:
                FL8.CFG[c]["fk"]["thr"] = thr
        if evcap:
            account.eval_bracket = eb1
        if slip:
            R9.funded_on = lambda S_, d, side, _s, stop, **kw: fon0(S_, d, side, slip, stop, **kw)  # noqa: E731
        FL8.SCEN.clear()
        FL8.SCEN[tag] = dict(tf=None, tax=0.30, wd=None, days=mask, who="funded", how="stop")
        rows = []
        try:
            for y0 in years:
                ks = PS.starts(S, f"{y0}-01", f"{y0}-12", every=1)
                with get_context("fork").Pool(4) as p:
                    rr = p.map(PZ.run_job, [(tag, k) for k in ks], chunksize=8)
                for r in rr:
                    r.update(start_year=y0, version=tag, paused_days=len(mask))
                rows += rr
        finally:
            R9.funded_on = fon0
            account.eval_bracket = eb0
            for c in FL8.CFG:
                FL8.CFG[c].clear()
                FL8.CFG[c].update(copy.deepcopy(base_cfg[c]))
        return rows, len(mask)

    allrows, summ = [], []

    def report(tag, rows, nmask):
        for y0 in sorted({r["start_year"] for r in rows}) + ["all"]:
            rr = rows if y0 == "all" else [r for r in rows if r["start_year"] == y0]
            y = F.years(rr)
            row = dict(scenario=tag, start_year=y0, paused_days=nmask, starts_3y=len(y["3y"]))
            for k in ("y1", "y2", "y3", "3y"):
                row[f"{k} median"] = round(float(np.median(y[k])))
            row["3y p10"] = round(float(np.percentile(y["3y"], 10)))
            row["3y p90"] = round(float(np.percentile(y["3y"], 90)))
            row["y3 after 30% tax (median)"] = round(0.7 * row["y3 median"])
            row["broke pct"] = round(100 * float(np.mean(y["broke"])), 1)
            summ.append(row)
            print(row, flush=True)

    for tag, src, ev in (("blind, 1 MNQ a leg (pyramid adds), evals as built", "B60s", False),
                         ("blind, 1 MNQ, no add, evals as built", "B60n", False),
                         ("blind, 1 MNQ, no add, evals 1 MNQ", "B60n", True)):
        rows, nm = run(tag, src, "blind", R9.THR_B, SLIP, (2020, 2021, 2022, 2023), True, ev)
        report(tag, rows, nm)
        allrows += rows
    os.makedirs(out, exist_ok=True)
    PZ.VF.FLW(os.path.join(out, "blind4_runs.csv"), allrows)
    PZ.VF.FLW(os.path.join(out, "blind4_summary.csv"), summ)


if __name__ == "__main__":
    main(_fd, _out)
