#!/usr/bin/env python3
"""The stress test like for like (Dec 3 2026): 5 funded + 5 evaluations from the same 5 start dates (0, 3, ..., 12
sessions after Nov 15 2021) with normal costs and with 2x commission and 1 tick of slippage on every fill, at Topstep
(topstep_report.py's pool: 50K, Standard payouts, No Activation Fee path) and at Lucid (report50k.py's pool: 50K with
the 50% add-on at $98.20, each funded account closed after its 4th payout).

topstep_report.py and report50k.py report the stressed median of these 5 dates beside the normal-cost median of all 10
of their dates (0, 3, ..., 27), so their two figures are not from the same starts. This script runs both pools with the
reports' own pool_job on the same 5 dates, and checks that its stressed runs equal the reports' stress figures.

usage: ONR_OD_K=0.05 ONR_MAX_PAY=4 ONR_EVAL_FEE_50K=98.20 ONR_EVAL_CONS=0.5 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 \
       python3 -I stress_pairs.py FUT_DATA_DIR TS_REPORT_DIR LUCID_REPORT_DIR OUT_DIR
Writes OUT_DIR/stress_pairs.csv: one row per firm and start date, then each firm's median ("median" rows).
"""
import csv
import json
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account  # noqa: E402
import engine  # noqa: E402
import report50k as L  # noqa: E402
import topstep_report as TR  # noqa: E402
import topstep_sim as T  # noqa: E402

W0 = "2021-11-15"
OFFS = (0, 3, 6, 9, 12)
FD = sys.argv[1] if len(sys.argv) > 1 else None


def init():
    TR.S = T.load("fut", FD)
    L.W0 = W0
    L.build(FD)


def job(a):
    firm, k, stressed = a
    if firm == "topstep":
        kw = dict(comm=2 * account.COMM_RT, slip=0.25) if stressed else {}
        p = TR.pool_job((k, kw, kw))
    else:
        kw = dict(comm=2.0, slip=0.25) if stressed else {}
        p = L.pool_job((k, kw, kw, None))
    return dict(net_yr=p["net_yr"], worst12=p["worst12"], longest_gap=p["longest_gap"])


def main(ts_dir, lu_dir, out):
    assert engine.OD_K == 0.05, "run at drive 0.05 (ONR_OD_K=0.05)"
    assert (L.MAXPAY, L.CONS, L.FEE) == (4, 0.5, 98.2), (L.MAXPAY, L.CONS, L.FEE)
    init()
    k0 = int(np.searchsorted(TR.S.days, np.datetime64(W0).astype(int)))
    assert k0 == int(np.searchsorted(L.S.days, np.datetime64(W0).astype(int)))
    jobs = [(f, k0 + o, s) for f in ("topstep", "lucid") for o in OFFS for s in (False, True)]
    with get_context("fork").Pool(4, initializer=init) as pool:
        res = dict(zip(jobs, pool.map(job, jobs)))
    rows = []
    for firm, rep_dir in (("topstep", ts_dir), ("lucid", lu_dir)):
        rep = json.load(open(os.path.join(rep_dir, "summary.json")))["stress_2x_costs_1_tick"]
        n = [res[(firm, k0 + o, False)] for o in OFFS]
        s = [res[(firm, k0 + o, True)] for o in OFFS]
        for o, a, b in zip(OFFS, n, s):
            rows.append(dict(id=f"{firm}|{o}", firm=firm, start=str(np.datetime64(int(TR.S.days[k0 + o]), "D")),
                             net_per_year_usd=round(a["net_yr"]), stressed_net_per_year_usd=round(b["net_yr"]),
                             change_pct=round(100 * (b["net_yr"] / a["net_yr"] - 1), 1),
                             worst_12_months_usd=round(a["worst12"]), stressed_worst_12_months_usd=round(b["worst12"])))
        med_n, med_s = float(np.median([x["net_yr"] for x in n])), float(np.median([x["net_yr"] for x in s]))
        # the reports' own stress figures: the median and the worst 12 months of these 5 stressed runs
        assert round(med_s) == rep["net_per_year_median"], (firm, med_s, rep)
        assert round(min(x["worst12"] for x in s)) == rep["worst_12_months"], (firm, rep)
        rows.append(dict(id=f"{firm}|median", firm=firm, start="median of the 5", net_per_year_usd=round(med_n),
                         stressed_net_per_year_usd=round(med_s), change_pct=round(100 * (med_s / med_n - 1), 1),
                         worst_12_months_usd=round(min(x["worst12"] for x in n)),
                         stressed_worst_12_months_usd=round(min(x["worst12"] for x in s))))
        print(f"{firm}: normal costs {med_n:,.0f} a year, stressed {med_s:,.0f} ({100 * (med_s / med_n - 1):+.1f}%); "
              f"per start {[round(100 * (b['net_yr'] / a['net_yr'] - 1), 1) for a, b in zip(n, s)]}%", flush=True)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "stress_pairs.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print("wrote", os.path.join(out, "stress_pairs.csv"))


if __name__ == "__main__":
    main(*sys.argv[2:5])
