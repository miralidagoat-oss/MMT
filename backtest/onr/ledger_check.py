#!/usr/bin/env python3
"""ledger_check.py: an independent check of the month-18 figures (asked Dec 3 2026). pause_off_blind.py's run with the
pause off, plus a cash ledger written by the ladder itself (every payout, eval bought by the business or the pocket,
monthly eval fee, by date) and the funded accounts' open P&L on a set day. The month figures are then rebuilt from the
ledger by calendar day in ledger_sum.py, without the ladder's own month snapshots.

usage: PAUSE=off ONR_OD_K=0.05 python3 -I ledger_check.py FUT_DATA_DIR OUT_DIR

Original description (pause_off_blind.py): blind3.py with the funded pause switched off (PAUSE=off) or on, 2023 starts only.

The plan run on the blind rebuild's own trades, not as built minus a cut (asked Dec 2 2026).

usage: ONR_OD_K=0.05 python3 -I blind3.py FUT_DATA_DIR OUT_DIR

Funded accounts trade round 9's "honest" blind rebuild (r9_honest.py "B60|on": every setting re-chosen on sessions
before 2024 - pyramid at a 0.05 ADR drive, stop 0.50, add +0.10, trail 0.50; ONR's 60-minute IB on the drive's side;
overnight at |score| >= 0.8932, stop 1.0 ADR capped to the day's budget). Evaluations trade as built (as in round 9).
The funded pause uses the blind book's own paper results (one fresh 50K account a session, last 60 sessions below $0).
Fills: 0.75 tick a fill on the pyramid, the IB and the overnight trade's entry and stop (targets none), through the
engine's own slip. No edge cut: the blind book is the out-of-sample version itself. No late nights (they cost nothing
on average, forecast2.py).
Check first: the same account class with the as-built legs, no slip, must reproduce forecast2.py's "0 backtest".
Writes blind3_runs.csv and blind3_summary.csv.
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


import inspect as _insp  # noqa: E402
_gs = _insp.getsource
LEDGER_REPS = (
    ("    own_total = 0.0\n", "    own_total = 0.0\n    LED = []\n    FB = {}\n"),
    ("                    own_total += price(c)\n", "                    own_total += price(c)\n                    LED.append((int(d), 'pocket', price(c)))\n"),
    ("                    spare -= price(c)\n", "                    spare -= price(c)\n                    LED.append((int(d), 'biz_eval', price(c)))\n"),
    ("                    tax_cum += PS.SPLIT * amt * tax\n", "                    tax_cum += PS.SPLIT * amt * tax\n                    LED.append((int(d), 'payout', amt))\n"),
    ("                    spare -= mm\n", "                    spare -= mm\n                    LED.append((int(d), 'fee', mm))\n"),
    ("        max_open = max(", "        for _dd in (548, 570, 579, 731):\n"
     "            if _dd not in FB and int(d) - int(S.days[k0]) >= _dd:\n"
     "                FB[_dd] = sum(max(fa.pnl, 0.0) for f_ in pools for fa in pools[f_].funded)\n        max_open = max("),
    ("    return row\n", "    row['ledger'] = __import__('json').dumps(LED)\n    row['funded_open'] = __import__('json').dumps(FB)\n    return row\n"),
)


def _getsource(obj):
    src = _gs(obj)
    if getattr(obj, "__name__", "") == "run" and "start_ladder" in src:
        for old, new in LEDGER_REPS:
            assert src.count(old) == 1, old
            src = src.replace(old, new)
    return src


_insp.getsource = _getsource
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

    class Funded(R9.Funded9):
        pass

    PZ._wrap(Funded, "funded")          # the pause reaches this class too
    FL8.FundedAccount = Funded

    def paper_mask(src, on, thr):
        """the pause: one fresh Lucid 50K funded account a session, the 60-session paper sum below $0 -> pause."""
        days = [d for d in S.days if d >= np.datetime64("2019-12-20").astype(int)]
        paper, has = [], []
        PZ.CTX.update(days=frozenset(), on=True)
        kw = dict(base_cfg["L50f"]["fk"], r9src=src, r9on=on)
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

    def run(tag, src, on, thr, slip, years):
        mask = paper_mask(src if src != "B60s" else "B60", on, thr) if os.environ.get("PAUSE") != "off" else frozenset()
        F.set_world(FL8, base_cfg, copy.deepcopy(__import__("account").RULES), slip, 0.0, "as now")
        for c in FL8.CFG:
            FL8.CFG[c]["fk"].update(r9src=src, r9on=on, slip=0.0)
            if thr is not None:
                FL8.CFG[c]["fk"]["thr"] = thr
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

    tag = "blind, 0.75 tick, pause " + os.environ.get("PAUSE", "on")
    rows, nm = run(tag, "B60s", "blind", R9.THR_B, SLIP, (2023,))
    report(tag, rows, nm)
    allrows += rows
    os.makedirs(out, exist_ok=True)
    PZ.VF.FLW(os.path.join(out, "ledger_blind_" + os.environ.get("PAUSE", "on") + "_runs.csv"), allrows)
    PZ.VF.FLW(os.path.join(out, "ledger_blind_" + os.environ.get("PAUSE", "on") + "_summary.csv"), summ)


if __name__ == "__main__":
    main(_fd, _out)
