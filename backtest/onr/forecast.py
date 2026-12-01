#!/usr/bin/env python3
"""A forecast for your friend's plan (asked Dec 1 2026, night): what it should really make, before tax, in year 1, 2
and 3 and over 3 years, with an 80% range.

usage: ONR_OD_K=0.05 python3 -I forecast.py FUT_DATA_DIR NQ_1M_PARQUET OUT_DIR

The plan: friend_ladder8.py "his order", the funded-only pause (last 60 sessions of paper results below $0), your
pocket until the business has $2,000; starts every 5 sessions from Jan 2023 (pauses.py recent). Before tax = the 90%
share after every eval and monthly fee, before the tax set-aside.

What separates live from the backtest, layer by layer:
  fills      1 tick (0.25 point) against you on every market and stop fill, entries and exits, every account, on top
             of the $1.00 round turn (targets are limit orders and fill at the target, as before).
  delay      your 18:10 ET overnight entry is taken within 10 seconds of the bar's close, except on a random 1-25
             signal nights a year (a new count each calendar year), where it is 1 or 5 minutes late (even odds). The
             late price is the real MNQ price from the 1-minute file at 18:11 or 18:15; the stop is set from that price
             and, at 5 minutes, the 18:10-18:15 bar is gone before you are in.
  edge       the strategy's edge shrinks live. Modelled as a charge on every contract entered, equal to a share h of
             the 2023-2026 average result per contract entered after costs ($18.22 at 1 MNQ, 1 tick): h = 0, 30% or
             50% with weights 0.2 / 0.5 / 0.3. 30% follows the drop in published return patterns after the period they
             were found in (McLean and Pontiff 2016: 26% out of sample); 50% is the haircut Harvey and Liu (2015)
             suggest for a backtest that was searched; 0% because 2023-2026 is already partly unseen (0.05 was a blind
             pick) and was better than 2019-2022 ($18.22 against $14.53 a contract). The paper results that drive the
             pause carry the same charge (the chart sees the same market), but not your fills.
  rules      the firms tighten: with weight 1/3, every eval and monthly price is 25% higher and every payout cap 25%
             lower; with weight 2/3 the rules stay as they are.
Each of the 3 x 2 settings runs twice with different late nights (12 runs); the forecast pools them by weight (each
run's starts share its weight equally). One-at-a-time checks against the middle setting (30%, rules as now, the first
late-night draw) show which assumption moves the result most. Writes forecast_runs.csv and forecast_summary.csv.
"""
import copy
import json
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.argv = [sys.argv[0], "forecast"] + sys.argv[1:]
for _k, _v in (("ONR_NQ_FILE", "NQFUT.npz"), ("ONR_NQ_TF", "5"), ("ONR_EVAL_FEE_50K", "88.20"), ("ONR_EVAL_CONS", "0.5")):
    os.environ.setdefault(_k, _v)   # the paper book's inputs (pauses.py book); the ladder reads none of them
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pauses as PZ  # noqa: E402

TICK = 0.25
MU = 18.22          # 2023-2026 average result per contract entered, 1 MNQ, $1.00 round turn, 1 tick (printed below)
HAIR = ((0.0, 0.2), (0.3, 0.5), (0.5, 0.3))
RULES = (("as now", 2 / 3), ("tighter", 1 / 3))
DRAWS = (1, 2)


def late_nights(S, rng, n_lo=1, n_hi=25, mins=(1, 5)):
    """{session: minutes late}: per calendar year a random 1-25 of the nights with an overnight signal."""
    out = {}
    by = {}
    for d in S.days:
        if "on" in S.S[d] and S.on_side(d) != 0 and d >= np.datetime64("2022-12-01").astype(int):
            by.setdefault(str(np.datetime64(int(d), "D"))[:4], []).append(int(d))
    for y, ds in sorted(by.items()):
        n = min(len(ds), int(rng.integers(n_lo, n_hi + 1)))
        for d in rng.choice(ds, n, replace=False):
            out[int(d)] = int(rng.choice(mins))
    return out


def apply_late(S, late, cl):
    """Moves each late night's overnight entry to the real 1-minute close 1 or 5 minutes later. Returns the undo list."""
    from engine import Win
    undo = []
    for d, m in late.items():
        r = S.S[d]
        t = r["on"]["t"]          # the 18:05 5-minute bar (ET minutes); its close is the 18:09 1-minute bar's close
        a, b = cl.get(t + 4), cl.get(t + 4 + m)
        if a is None or b is None:
            continue
        old = r["on"]
        w = old["w"]
        new = dict(old, E=old["E"] + (b - a))
        if m >= 5 and len(w.o) > 1:
            new["w"] = Win(w.o[1:], w.h[1:], w.l[1:], w.c[1:])
        undo.append((d, old))
        r["on"] = new
    return undo


def one_minute(path):
    import pandas as pd
    m = pd.read_parquet(path)
    et = m.time.dt.tz_convert("America/New_York").dt.tz_localize(None)
    mins = (et.values.astype("datetime64[m]").astype(np.int64))
    return dict(zip(mins.tolist(), m.close.values.tolist()))


def paper_mask(R, days, extra):
    by, has = {}, set()
    for d, _, _, v in R.book(days, comm=1.0 + extra):
        by[d] = by.get(d, 0.0) + v
        has.add(d)
    paper = np.array([by.get(int(d), 0.0) for d in days])
    m = PZ.mask(paper, np.array([int(d) in has for d in days]), ("roll", 60, 0.0, False))
    return frozenset(int(d) for d, x in zip(days, m) if x)


def set_world(FL8, base_cfg, base_rules, slip, extra, rules):
    import account
    CFG = FL8.CFG
    for c in CFG:
        CFG[c].clear()
        CFG[c].update(copy.deepcopy(base_cfg[c]))
        for k in ("fk", "ek"):
            CFG[c][k]["slip"] = slip
            CFG[c][k]["comm"] = CFG[c][k].get("comm", 1.0) + extra
        if rules == "tighter":
            CFG[c]["flat"] *= 1.25
            CFG[c]["monthly"] *= 1.25
            if "rules" in CFG[c]["fk"]:
                CFG[c]["fk"]["rules"]["paycap"] *= 0.75
    for s in account.RULES:
        account.RULES[s].clear()
        account.RULES[s].update(copy.deepcopy(base_rules[s]))
        if rules == "tighter":
            account.RULES[s]["paycap"] *= 0.75
    for f in (account.funded_on, account.pyramid, account.ib_breakout):
        if hasattr(f, "cache_clear"):
            f.cache_clear()


def years(R):
    out = {}
    for i in (1, 2, 3):
        Ri = [r for r in R if float(r["months_run"]) >= 12 * i - 0.5]
        out[f"y{i}"] = [float(r[f"pre_tax_{12 * i}"]) - (float(r[f"pre_tax_{12 * (i - 1)}"]) if i > 1 else 0.0) for r in Ri]
    out["3y"] = [float(r["pre_tax_36"]) for r in R if float(r["months_run"]) >= 35.5]
    out["broke"] = [float(r["broke_restarts"] > 0) for r in R if float(r["months_run"]) >= 11.5]
    return out


def wq(vals, wts, q):
    o = np.argsort(vals)
    v, w = np.asarray(vals)[o], np.asarray(wts)[o]
    c = (np.cumsum(w) - 0.5 * w) / w.sum()
    return float(np.interp(q, c, v))


def main(fd, m1, out):
    FL8 = PZ.ladder_setup()
    PS = FL8.PS
    import account
    import report50k as R
    PS._init("fut", fd)
    S = PS._S["S"]
    R.build(fd)
    bdays = R.S.days[int(np.searchsorted(R.S.days, np.datetime64("2019-12-20").astype(int))):]
    base_cfg = copy.deepcopy(FL8.CFG)
    base_rules = copy.deepcopy(account.RULES)
    cl = one_minute(m1)
    ks = PS.starts(S, "2023-01", "2026-11", every=5)
    masks = {h: paper_mask(R, bdays, h * MU) for h in (0.0, 0.3, 0.5)}
    print({h: len(v) for h, v in masks.items()}, flush=True)

    def run(tag, slip, h, rules, late):
        set_world(FL8, base_cfg, base_rules, slip, h * MU, rules)
        undo = apply_late(S, late, cl)
        FL8.SCEN.clear()
        FL8.SCEN[tag] = dict(tf=None, tax=0.30, wd=None, days=masks[h], who="funded", how="stop")
        with get_context("fork").Pool(4) as p:
            rows = p.map(PZ.run_job, [(tag, k) for k in ks], chunksize=4)
        for d, old in undo:
            S.S[d]["on"] = old
        set_world(FL8, base_cfg, base_rules, 0.0, 0.0, "as now")
        for r in rows:
            r.update(slip_ticks=slip / TICK, haircut=h, rules=rules, late_nights=len(undo))
        y = years(rows)
        print(tag, len(undo), {k: round(float(np.median(v))) for k, v in y.items() if k != "broke"},
              "broke", round(100 * float(np.mean(y["broke"])), 1), flush=True)
        return rows, y

    draws = {s: late_nights(S, np.random.default_rng(s)) for s in DRAWS}
    allrows, mix = [], []
    for h, wh in HAIR:
        for rl, wr in RULES:
            for s in DRAWS:
                tag = f"mix: edge -{h:.0%}, rules {rl}, late draw {s}"
                rows, y = run(tag, TICK, h, rl, draws[s])
                allrows += rows
                mix.append((wh * wr / len(DRAWS), y))
    checks = {
        "backtest (no costs added)": (0.0, 0.0, "as now", {}),
        "middle: 1 tick, edge -30%, rules as now, late draw 1": (TICK, 0.3, "as now", draws[1]),
        "middle, but 2 ticks a fill": (2 * TICK, 0.3, "as now", draws[1]),
        "middle, but never late": (TICK, 0.3, "as now", {}),
        "middle, but 25 nights a year 5 minutes late": (TICK, 0.3, "as now",
                                                        late_nights(S, np.random.default_rng(9), 25, 25, (5,))),
        "middle, but edge as backtested": (TICK, 0.0, "as now", draws[1]),
        "middle, but edge -50%": (TICK, 0.5, "as now", draws[1]),
        "middle, but rules tighter": (TICK, 0.3, "tighter", draws[1]),
    }
    summ = []
    for tag, (sl, h, rl, late) in checks.items():
        rows, y = run(tag, sl, h, rl, late)
        allrows += rows
        row = dict(scenario=tag)
        for k in ("y1", "y2", "y3", "3y"):
            row[f"{k} median"] = round(float(np.median(y[k])))
        row["broke pct"] = round(100 * float(np.mean(y["broke"])), 1)
        summ.append(row)
    row = dict(scenario="FORECAST (12 runs pooled by weight)")
    for k in ("y1", "y2", "y3", "3y"):
        v = np.concatenate([np.array(y[k]) for _, y in mix])
        w = np.concatenate([np.full(len(y[k]), wt / len(y[k])) for wt, y in mix])
        row.update({f"{k} median": round(wq(v, w, 0.5)), f"{k} p10": round(wq(v, w, 0.1)),
                    f"{k} p90": round(wq(v, w, 0.9)), f"{k} mean": round(float(np.sum(v * w) / w.sum())),
                    f"{k} starts per run": len(mix[0][1][k])})
    v = np.concatenate([np.array(y["broke"]) for _, y in mix])
    w = np.concatenate([np.full(len(y["broke"]), wt / len(y["broke"])) for wt, y in mix])
    row["broke pct"] = round(100 * float(np.sum(v * w) / w.sum()), 1)
    summ.insert(0, row)
    print(row, flush=True)
    os.makedirs(out, exist_ok=True)
    PZ.VF.FLW(os.path.join(out, "forecast_runs.csv"), allrows)
    PZ.VF.FLW(os.path.join(out, "forecast_summary.csv"), summ)
    with open(os.path.join(out, "forecast_late_nights.json"), "w") as f:
        json.dump({str(s): {str(np.datetime64(d, "D")): m for d, m in v.items()} for s, v in draws.items()}, f, indent=0)


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(sys.argv[2], sys.argv[3], sys.argv[4])
