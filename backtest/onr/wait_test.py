#!/usr/bin/env python3
"""What if you wait for the dry stretch to end before starting? (asked Dec 11 2026: "what if I js wait for the dry
stretch to end since im not tryna go thorugh this")

usage: ONR_OD_K=0.05 python3 -I wait_test.py FUT_DATA_DIR OUT_DIR [SLIP_TICKS]       (SLIP_TICKS default 0.75)

For each of your plan's 205 starts (startbig.py's ladder, every 5 sessions Dec 2019 - Nov 2023): if the evaluation
trade (round 14's results_all_r14/trades.csv, one bracket a session) was below its last high on the start session,
"wait" starts the same plan instead on the session after its running total first passes that high (the new high is
known at that session's close). Both are measured at the same date, 36 months after the original start: the
business's cash after tax less your pocket (made_m - own_m, interpolated between month ends for the waiting run, which
has 36 months less the wait to get there). Also year 1 (to month 12 of the original start), the pocket and broke.
Groups fixed before any result: every start; the starts 10 or more sessions into a dry stretch (as your Dec 1 start);
the starts $1,000 or more below the high. A permutation p on the start-by-start differences (sign flips, 10,000 draws).
Writes OUT_DIR/wait_slip{T}.csv (one row per start) and prints the summary.
Check (stops on failure): every original start rerun here equals startbig.py's ladder row in every shared column.
"""
import csv
import gzip
import os
import sys
from collections import defaultdict
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import startbig as SB  # noqa: E402

F8 = SB.F8


def run_ladder(k):
    return SB.job((0, k))


def at_month(row, m):
    """made - own at month m (fractional), linear between month ends; 0 before month 1's end."""
    if m <= 0:
        return 0.0
    lo = int(np.floor(m))
    hi = min(lo + 1, 36)
    v = lambda j: (float(row[f"made_{j}"]) - float(row[f"own_{j}"])) if j >= 1 else 0.0  # noqa: E731
    if lo >= 36:
        return v(36)
    return v(lo) + (m - lo) * (v(hi) - v(lo))


def main(fd, out, slip_ticks=0.75):
    slip = 0.25 * slip_ticks
    SB.PO.X.init(fd, slip)
    F8.PS._init("fut", fd)
    F8.FundedAccount = SB.PO.FA
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    SB.PO.G["slip"] = slip
    SB.PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    S = F8.PS._S["S"]
    ks = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)
    day = lambda k: str(np.datetime64(int(S.days[k]), "D"))  # noqa: E731
    here = os.path.dirname(os.path.abspath(__file__))
    by = defaultdict(float)
    for r in csv.DictReader(open(os.path.join(here, "results_mnq_dec2", "results_all_r14", "trades.csv"))):
        if r["table"] in ("eval overnight", "eval drive"):
            by[r["date"]] += float(r["$"])
    # the evaluation trade's running total session by session on the file's calendar
    cal = [day(k) for k in range(len(S.days))]
    cum = np.cumsum([by.get(d, 0.0) for d in cal])
    plan = []
    for k0 in ks:
        before = cum[k0 - 1] if k0 > 0 else 0.0
        hi = float(np.max(cum[:k0])) if k0 > 0 else 0.0
        hi = max(hi, 0.0)
        since = 0
        if before < hi - 1e-9:
            j = k0 - 1
            while j >= 0 and cum[j] < hi - 1e-9:
                j -= 1
            since = k0 - 1 - j
        kw = k0
        if since > 0:
            nxt = next((k for k in range(k0, len(S.days)) if cum[k] > hi + 1e-9), None)
            kw = nxt + 1 if nxt is not None and nxt + 1 < len(S.days) else None
        plan.append(dict(k0=k0, start=day(k0), since=since, below=round(hi - before, 2), kw=kw))
    todo = sorted({p["k0"] for p in plan} | {p["kw"] for p in plan if p["kw"] is not None})
    with get_context("fork").Pool(4) as pool:
        res = dict(zip(todo, pool.map(run_ladder, todo, chunksize=4)))
    ref = {r["start"]: r for r in csv.DictReader(gzip.open(os.path.join(
        here, "results_mnq_dec2", "results_startbig", f"runs_slip{slip_ticks:g}.csv.gz"), "rt")) if r["way"] == "ladder (your plan now)"}
    bad = 0
    for p in plan:
        a, b = res[p["k0"]], ref[p["start"]]
        for c, vb in b.items():
            va = a.get(c, "")
            if not ((str(va) == vb) or (vb != "" and va != "" and abs(float(va) - float(vb)) < 1e-6)):
                bad += 1
    assert bad == 0, f"{bad} cells differ from startbig.py"
    print(f"check: all {len(plan)} original starts rerun here equal startbig.py's ladder, every shared column", flush=True)
    rows = []
    for p in plan:
        base = res[p["k0"]]
        if p["kw"] is None:
            continue
        w = res[p["kw"]]
        wait_m = float((S.days[p["kw"]] - S.days[p["k0"]]) / 30.44)
        rows.append(dict(start=p["start"], since=p["since"], below=p["below"], wait_start=day(p["kw"]), wait_months=round(wait_m, 2),
                         start_now_3y=round(at_month(base, 36)), wait_3y=round(at_month(w, 36 - wait_m)),
                         start_now_y1=round(at_month(base, 12)), wait_y1=round(at_month(w, 12 - wait_m)),
                         start_now_pocket=float(base["own_money"]), wait_pocket=float(w["own_money"]),
                         start_now_broke=int(base["broke_restarts"]) > 0, wait_broke=int(w["broke_restarts"]) > 0))
    os.makedirs(out, exist_ok=True)
    SB.PO.write(os.path.join(out, f"wait_slip{slip_ticks:g}.csv"), rows)
    rng = np.random.default_rng(3)
    for name, f in (("every start", lambda r: True), ("10+ sessions into a dry stretch", lambda r: r["since"] >= 10),
                    ("$1,000+ below the high", lambda r: r["below"] >= 1000)):
        g = [r for r in rows if f(r)]
        d = np.array([r["wait_3y"] - r["start_now_3y"] for r in g])
        flips = [np.mean(d * rng.choice([-1, 1], len(d))) for _ in range(10000)]
        p = (sum(abs(x) >= abs(d.mean()) for x in flips) + 1) / 10001
        wm = np.array([r["wait_months"] for r in g])
        print(f"{name}: {len(g)} starts; waited {np.median(wm):.1f} months typically (1 in 10 longer than "
              f"{np.percentile(wm, 90):.1f}, longest {wm.max():.1f}); 3 years from the original start: start now "
              f"${np.median([r['start_now_3y'] for r in g]):,.0f} typical, wait ${np.median([r['wait_3y'] for r in g]):,.0f}; "
              f"waiting made more in {int((d > 0).sum())} of {len(g)}, average {d.mean():+,.0f} (p {p:.3f}), median "
              f"{np.median(d):+,.0f}; year 1: ${np.median([r['start_now_y1'] for r in g]):,.0f} against "
              f"${np.median([r['wait_y1'] for r in g]):,.0f}; broke {100 * np.mean([r['start_now_broke'] for r in g]):.1f}% against "
              f"{100 * np.mean([r['wait_broke'] for r in g]):.1f}%; pocket typical ${np.median([r['start_now_pocket'] for r in g]):,.0f} "
              f"against ${np.median([r['wait_pocket'] for r in g]):,.0f}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.75)
