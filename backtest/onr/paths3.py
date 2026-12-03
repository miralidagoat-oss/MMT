#!/usr/bin/env python3
"""Is the corrected forecast one history counted many times? (asked Dec 2 2026)

usage: ONR_OD_K=0.05 python3 -I paths3.py FUT_DATA_DIR NQ_1M_PARQUET OUT_DIR

forecast2.py's 242 three-year starts all begin in 2023 (the data ends Nov 2026), so they share one market path:
2023-2026. This runs the same corrected plan (his order, the funded pause, pocket until $2,000, 0.75 tick a fill,
late nights draw 1 where the 1-minute file covers them) on every session of each start year 2020, 2021, 2022 and
2023, so each start year rides a different 3-year path. The edge cut (0 / 15 / 30%, weights 0.25 / 0.5 / 0.25) is a
share of that window's own backtest result per contract entered (Jan of the start year to Dec 3 years later, every
session one of its starts trades in), so "15%" means the same thing in a weak window as in a strong one. 2019-2022 is where the strategy was built (in sample), 2023-2026 is not.
Writes paths3_runs.csv and paths3_summary.csv.
"""
import copy
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forecast as F  # noqa: E402

PZ = F.PZ
SLIP = 0.75 * F.TICK
EDGE = ((0.0, 0.25), (0.15, 0.5), (0.30, 0.25))
YEARS = (2020, 2021, 2022, 2023)


def main(fd, m1, out):
    FL8 = PZ.ladder_setup()
    PS = FL8.PS
    import account
    import report50k as R
    from account import FundedAccount
    PS._init("fut", fd)
    S = PS._S["S"]
    R.build(fd)
    bdays = R.S.days[int(np.searchsorted(R.S.days, np.datetime64("2019-12-20").astype(int))):]
    base_cfg = copy.deepcopy(FL8.CFG)
    base_rules = copy.deepcopy(account.RULES)
    cl = F.one_minute(m1)
    late = F.late_nights(S, np.random.default_rng(1))
    eb0 = account.eval_bracket

    def real_comm_bracket(*a, **kw):
        a = list(a)
        if len(a) > 7:
            a[7] = 1.0
        else:
            kw["comm"] = 1.0
        return eb0(*a, **kw)

    def unit(lo, hi, comm):
        rec = []
        for d in S.days:
            if lo <= d < hi:
                FundedAccount(S, record=rec, adr_ref=None, improved=True, ib_with_drive=True, comm=comm, slip=0.0,
                              size=50, day_budget=1e9).step(d)
        return sum(x[3] for x in rec)

    summ, allrows = [], []
    for y0 in YEARS:
        lo = np.datetime64(f"{y0}-01-01").astype(int)
        hi = np.datetime64(f"{y0 + 4}-01-01").astype(int)   # every session a start of this year trades in
        p1, p2 = unit(lo, hi, 1.0), unit(lo, hi, 2.0)
        mu = p1 / (p1 - p2)
        ks = PS.starts(S, f"{y0}-01", f"{y0}-12", every=1)
        print(f"{y0}: per contract ${mu:.2f} over {p1 - p2:.0f} entries; {len(ks)} starts", flush=True)
        byh = {}
        for h, _ in EDGE:
            mask = F.paper_mask(R, bdays, h * mu)
            F.set_world(FL8, base_cfg, base_rules, SLIP, h * mu, "as now")
            account.eval_bracket = real_comm_bracket
            undo = F.apply_late(S, late, cl)
            tag = f"starts {y0}, edge cut {h:.0%}"
            FL8.SCEN.clear()
            FL8.SCEN[tag] = dict(tf=None, tax=0.30, wd=None, days=mask, who="funded", how="stop")
            try:
                with get_context("fork").Pool(4) as p:
                    rows = p.map(PZ.run_job, [(tag, k) for k in ks], chunksize=8)
            finally:
                for d, old in undo:
                    S.S[d]["on"] = old
                F.set_world(FL8, base_cfg, base_rules, 0.0, 0.0, "as now")
                account.eval_bracket = eb0
            for r in rows:
                r.update(start_year=y0, edge_cut=h, mu=round(mu, 2))
            allrows += rows
            yy = F.years(rows)
            byh[h] = yy
            row = dict(scenario=tag, per_contract=round(mu, 2), starts=len(yy["3y"]))
            for k in ("y1", "y2", "y3", "3y"):
                row[f"{k} median"] = round(float(np.median(yy[k])))
            row["3y p10"] = round(float(np.percentile(yy["3y"], 10)))
            row["3y p90"] = round(float(np.percentile(yy["3y"], 90)))
            row["broke pct"] = round(100 * float(np.mean(yy["broke"])), 1)
            summ.append(row)
            print(row, flush=True)
        row = dict(scenario=f"starts {y0}, edge mix", per_contract=round(mu, 2), starts=len(byh[0.0]["3y"]))
        for k in ("y1", "y2", "y3", "3y"):
            v = np.concatenate([np.array(byh[h][k]) for h, _ in EDGE])
            w = np.concatenate([np.full(len(byh[h][k]), wt / len(byh[h][k])) for h, wt in EDGE])
            row[f"{k} median"] = round(F.wq(v, w, 0.5))
            if k == "3y":
                row["3y p10"], row["3y p90"] = round(F.wq(v, w, 0.1)), round(F.wq(v, w, 0.9))
        summ.append(row)
        print(row, flush=True)
    os.makedirs(out, exist_ok=True)
    PZ.VF.FLW(os.path.join(out, "paths3_runs.csv"), allrows)
    PZ.VF.FLW(os.path.join(out, "paths3_summary.csv"), summ)


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(sys.argv[2], sys.argv[3], sys.argv[4])
