#!/usr/bin/env python3
"""How did the plan's starts do when they began inside a dry stretch like the current one? (asked Dec 11 2026)

usage: python3 -I start_in_dry.py RESULTS_DIR [SLIP_TICKS]       (RESULTS_DIR: results_mnq_dec2; SLIP_TICKS default 0.75)

The evaluation trade's running total (round 14's results_all_r14/trades.csv, one bracket a session) gives, for every
start of your plan (startbig.py's ladder: 205 starts every 5 sessions Dec 2019 - Nov 2023), where the trade stood on
the session before the start: how many sessions since its last high and how far below it. Starts are grouped, with
the groups fixed before any result, as starting at a high, inside any dry stretch, 10 or more sessions into one (your
first evaluation started 10 sessions into the current one, on Dec 1 2026), and $1,000 or more below the high; each
group's 3 years after tax less the pocket, year 1, broke share and first evaluation (results_first_eval) against the
other starts, with a permutation p on the difference of 3-year medians (10,000 draws).
Prints the figures; writes nothing.
"""
import csv
import gzip
import sys
from collections import defaultdict

import numpy as np


def perm_p(x, flag, n=10000, seed=11):
    rng = np.random.default_rng(seed)
    obs = np.median(x[flag]) - np.median(x[~flag])
    c = sum(abs(np.median(x[f]) - np.median(x[~f])) >= abs(obs) for f in (rng.permutation(flag) for _ in range(n)))
    return obs, (c + 1) / (n + 1)


def main(rd, slip_ticks=0.75):
    by = defaultdict(float)
    sessions = set()
    for r in csv.DictReader(open(f"{rd}/results_all_r14/trades.csv")):
        if r["table"] in ("eval overnight", "eval drive"):
            by[r["date"]] += float(r["$"])
    # the session calendar: every date in the funded tables too (sessions with no evaluation trade count as sessions)
    for r in csv.DictReader(open(f"{rd}/results_all_r14/trades.csv")):
        sessions.add(r["date"])
    tag = f"{slip_ticks:g}"
    runs = [r for r in csv.DictReader(gzip.open(f"{rd}/results_startbig/runs_slip{tag}.csv.gz", "rt"))
            if r["way"] == "ladder (your plan now)"]
    fe = {r["start"]: r for r in csv.DictReader(open(f"{rd}/results_first_eval/first_evals_slip{tag}.csv"))}
    sessions |= {r["start"] for r in runs}
    cal = sorted(sessions)
    cum, hi, since, state = 0.0, 0.0, 0, {}
    for dte in cal:
        state[dte] = (since, hi - cum)          # where it stood before this session
        cum += by.get(dte, 0.0)
        if cum > hi + 1e-9:
            hi, since = cum, 0
        else:
            since += 1
    rows = []
    for r in runs:
        s, below = state[r["start"]]
        rows.append(dict(start=r["start"], since=s, below=below,
                         made3=float(r["made_36"]) - float(r["own_36"]), y1=float(r["made_12"]) - float(r["own_12"]),
                         broke=int(r["broke_restarts"]) > 0, fe_pass=fe[r["start"]]["result"] == "pass"))
    x = np.array([r["made3"] for r in rows])
    groups = (("at a high (0 sessions in)", lambda r: r["since"] == 0),
              ("inside any dry stretch", lambda r: r["since"] > 0),
              ("10+ sessions into a dry stretch", lambda r: r["since"] >= 10),
              ("$1,000+ below the high", lambda r: r["below"] >= 1000))
    print(f"{len(rows)} starts of your plan ({slip_ticks:g} tick); all: 3 years typical ${np.median(x):,.0f}, 1 in 10 below "
          f"${np.percentile(x, 10):,.0f}")
    for name, f in groups:
        flag = np.array([f(r) for r in rows])
        g = [r for r in rows if f(r)]
        o = [r for r in rows if not f(r)]
        obs, p = perm_p(x, flag)
        print(f"  {name}: {len(g)} starts; 3 years typical ${np.median([r['made3'] for r in g]):,.0f} (1 in 10 below "
              f"${np.percentile([r['made3'] for r in g], 10):,.0f}) against ${np.median([r['made3'] for r in o]):,.0f} for the "
              f"other {len(o)} (difference {obs:+,.0f}, p {p:.3f}); year 1 typical ${np.median([r['y1'] for r in g]):,.0f} "
              f"against ${np.median([r['y1'] for r in o]):,.0f}; broke {100 * np.mean([r['broke'] for r in g]):.1f}% against "
              f"{100 * np.mean([r['broke'] for r in o]):.1f}%; first evaluation passed {100 * np.mean([r['fe_pass'] for r in g]):.0f}% "
              f"against {100 * np.mean([r['fe_pass'] for r in o]):.0f}%")
        if 0 < len(g) < len(rows):
            wobs, wp, per = within_years(rows, f)
            print(f"    within the same start year: average difference {wobs:+,.0f} (permutation within years p {wp:.3f}); "
                  f"by year (in the group: starts, typical; the rest: starts, typical): {per}")


def within_years(rows, f, n=10000, seed=5):
    """The difference of 3-year medians inside each start year (Dec 2019 counted with 2020), averaged over the years,
    and a permutation p that shuffles the group labels within each year."""
    yrs = np.array([max(r["start"][:4], "2020") for r in rows])
    x = np.array([r["made3"] for r in rows])
    flag = np.array([f(r) for r in rows])
    ys = sorted(set(yrs))

    def stat(fl):
        d = [np.median(x[(yrs == y) & fl]) - np.median(x[(yrs == y) & ~fl]) for y in ys
             if fl[yrs == y].any() and (~fl[yrs == y]).any()]
        return float(np.mean(d))
    obs = stat(flag)
    rng = np.random.default_rng(seed)
    c = 0
    for _ in range(n):
        fl = flag.copy()
        for y in ys:
            m = np.where(yrs == y)[0]
            fl[m] = rng.permutation(fl[m])
        c += abs(stat(fl)) >= abs(obs)
    per = {y: (int(((yrs == y) & flag).sum()), round(float(np.median(x[(yrs == y) & flag]))) if ((yrs == y) & flag).any() else None,
               int(((yrs == y) & ~flag).sum()), round(float(np.median(x[(yrs == y) & ~flag]))) if ((yrs == y) & ~flag).any() else None)
           for y in ys}
    return obs, (c + 1) / (n + 1), per


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 0.75)
