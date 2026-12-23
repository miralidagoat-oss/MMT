#!/usr/bin/env python3
"""The plan since Dec 23 2026 in more detail, for information: nothing is judged here and nothing in the plan changes.

usage: ONR_OD_K=0.05 python3 -I r67_more.py run DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES]
       ONR_OD_K=0.05 python3 -I r67_more.py check DATA_DIR R59_DATA_DIR OUT_DIR HISTORIES FIRST STEP
  run    by_month.csv: what you have more than you put in, after each of 36 months (average, typical, worst and best tenth, share of the histories below zero);
         limits.csv: the same plan with another limit on your own money and another pace of buying Lucid evaluations in the first nine months
  check  the plans of limits.csv in plain Python against the fast version (r65_check.plain_business): money, own money, payouts and fees of every month"""
import csv
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_scale as R  # noqa: E402
import r60_sim as M  # noqa: E402
import r65_check as K  # noqa: E402
import r65_firms as F  # noqa: E402
import r66_run as Q  # noqa: E402
import r67_payouts as P7  # noqa: E402

V, J, A = Q.V, Q.J, Q.A
LIMITS, PACES = (500, 1000, 1500, 2000, 3000, 5000, None), (3, 5, 7)
EDGES = tuple(k for k, _ in V.EDGES)   # full, c25, c50


def plan(out):
    c, h = json.load(open(os.path.join(out, "choice.json")))["choice"], json.load(open(os.path.join(out, "least.json")))["choice"]
    return P7.with_least(P7.firms(*c), h)


def with_limit(firms, limit, pace):
    x = Q.setup(firms, limit=1e18 if limit is None else float(limit))
    assert x[4][1] == 7
    x[4][1] = pace
    return x


def run(dd, gd, out, B):
    Q.prepare(dd, gd, P7.R66, B, V.EDGES, (*Q.PARTS, "all"))
    firms = plan(out)
    z = Q.run_all({(e, p, lim): (e, "all", with_limit(firms, lim, p)) for e in EDGES for p in PACES for lim in LIMITS})
    q = lambda x, s: round(float(np.quantile(x, s)))                                                                       # noqa: E731
    rows = []
    for e in EDGES:
        m = z[e, 7, 1000][:, Q.MONEY]
        for i in range(36):
            rows.append(dict(edge=V.WORDS[e], month=i + 1, average_usd=round(float(m[:, i].mean())), typical_usd=round(float(np.median(m[:, i]))), worst_tenth_usd=q(m[:, i], 0.1), best_tenth_usd=q(m[:, i], 0.9),
                             below_pct=round(100 * float((m[:, i] < 0).mean()), 1)))
    V.write(out, "by_month.csv", rows)
    road = {r["edge"]: r for r in csv.DictReader(open(os.path.join(out, "road.csv"))) if r["histories"] == "all" and r["plan"] == "the new plan, money left in"}
    for r in rows:                                                # the same plan as in the road map
        for w in ("average", "typical"):
            k = f"{w} after {r['month']} months"
            assert k not in road[r["edge"]] or int(road[r["edge"]][k]) == r[w + "_usd"], (r, k)
    L = []
    for (e, p, lim), a in z.items():
        f = Q.figures(a)
        L.append(dict(edge=V.WORDS[e], every=p, limit_usd="no limit" if lim is None else lim, average_usd=round(f["average"]), typical_usd=round(f["typical"]), worst_tenth_usd=round(f["worst"]), best_tenth_usd=round(f["best"]),
                      year1_usd=round(f["year1"]), own_usd=round(f["own"]), loses_pct=round(100 * f["loses"], 1), never_paid_pct=round(100 * f["never"], 1), limit_used_up_pct=round(100 * f["used_up"], 1) if lim else 0.0))
    V.write(out, "limits.csv", L)
    for r in L:
        if r["every"] == 7 and r["limit_usd"] == 1000:
            assert abs(float(road[r["edge"]]["average"]) - r["average_usd"]) < 1 and abs(100 * float(road[r["edge"]]["loses"]) - r["loses_pct"]) < 0.06, r
    print(f"{'edge':28s}{'every':>6s}{'limit':>10s}{'average':>10s}{'typical':>10s}{'worst 10%':>10s}{'loses':>8s}{'never paid':>11s}")
    for r in L:
        print(f"{r['edge']:28s}{r['every']:6d}{str(r['limit_usd']):>10s}{r['average_usd']:10,d}{r['typical_usd']:10,d}{r['worst_tenth_usd']:10,d}{r['loses_pct']:7.1f}%{r['never_paid_pct']:10.1f}%")


def check(dd, gd, out, n, first=0, step=1):
    Q.prepare(dd, gd, P7.R66, 60)
    firms, fast, rng = plan(out), J["run66"], np.random.default_rng(6700 + first)
    todo = [(lim, p) for lim in LIMITS for p in PACES][first::step]
    bad = cells = 0
    for lim, p in todo:
        T, LV, ST, FP, prm = with_limit(firms, lim, p)
        rows = []
        for i, f in enumerate(firms):
            own = [(T[j], T[int(T[j, A.STAGE2])] if T[j, A.STAGE2] > 0 else None) for j in LV[i, :, 0]]
            rows.append([(a, b, F.TYPES[x].get("permonth", 1e18), F.TYPES[x].get("fee2", 1)) for (a, b), x in zip(own, f["levels"])])
        for part in R.PARTS:
            X = J[V.TWO[int(rng.integers(2))]]
            for i in rng.choice(60, n, replace=False):
                rec, sp, when = J[part][i], np.zeros(R.N36), np.full(Q.NW, -1.0)
                r, tab, _ = fast(X.tup(), T, rec, X.day, X.mon, 0, R.N36, LV, ST, FP, prm, X.slip, X.comm, M.MONTH_DAYS, sp, when)
                houses = [K.House(f, f.get("stays", V.STAYS), x) for f, x in zip(firms, rows)]
                t, fd = K.plain_business(X, houses, houses[0].steps[0], rec, limit=1e18 if lim is None else float(lim), pace=p)
                cells += 36 * 4 + 1
                if not (np.allclose(tab[:, :4], t, atol=0.01, equal_nan=True) and (r[8] < 0 if fd is None else r[8] == fd)):
                    bad += 1
                    print("DIFF", lim, p, part, i, r[8], fd)
    s = f"the plan with other limits and paces in plain Python against the fast version, {first}::{step}: {len(todo)} plans, {2 * n * len(todo)} histories of 36 months, {cells:,} figures, {bad} histories differ"
    print(s, flush=True)
    open(os.path.join(out, f"check_limits_{first}.txt"), "w").write(s + "\n")
    assert not bad


if __name__ == "__main__":
    assert E.OD_K == 0.05
    if sys.argv[1] == "run":
        run(*sys.argv[2:5], int(sys.argv[5]) if len(sys.argv) > 5 else 2000)
    else:
        check(*sys.argv[2:5], *[int(v) for v in sys.argv[5:]])
