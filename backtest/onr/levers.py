#!/usr/bin/env python3
"""The four levers on the forecast (asked Dec 1 2026, night): forecast.py's runs again with each lever, then all
together, before tax.

usage: ONR_OD_K=0.05 python3 -I levers.py FUT_DATA_DIR NQ_1M_PARQUET OUT_DIR   (after forecast.py: reads
       OUT_DIR/forecast_runs.csv for the forecast's own runs)

  fills     a bot enters within a second, so no late nights; the two entries that are market orders at a bar's close
            (the 18:10 overnight entry and the 09:35 drive's first entry) become limit orders at that close, good for
            the next 5-minute bar. A limit fills only if that bar trades 1 tick through it, at the limit price with no
            slippage; otherwise the trade is missed (an evaluation that misses the overnight trade may take the drive,
            as it does on a night without a signal; a funded account still takes the IB breakout on the drive's side).
            Stop entries (the pyramid's add, the IB breakout) and every exit keep 1 tick.
  evals     cheaper evaluations: Lucid is already at the 30% code (his prices); Topstep's first month of every Combine
            20% off (partner codes; the bigger codes are rare and seasonal). Tradeify at list price.
  firms     firm risk spread: a tightening (prices +25%, payout caps -25%) hits one firm, Lucid or Topstep, never both
            (weight 1/6 each, where the forecast had 1/3 for both). Two answers to it are run: keep buying that firm,
            or buy Tradeify (list prices) in its place; the better one counts.
  edge      early check: a Bayes update of the edge weights (0% / 30% / 50% shrink) from the first 40 or 60 sessions of
            paper results of the one-account book, then the forecast's 12 runs reweighted.
Writes levers_runs.csv, levers_summary.csv and edge_check.csv.
"""
import copy
import csv
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_argv = sys.argv[1:]
import forecast as F  # noqa: E402   (sets the paper book's inputs and imports pauses)

PZ = F.PZ
TICK, MU = F.TICK, F.MU
TS = ("T25", "T50n", "T150n")
LU = ("L25f", "L50a", "L150f")


def limit_entries(S, slip):
    """Limit orders at the 18:10 and 09:35 closes. Returns (missed overnight days, missed drive days, undo list)."""
    miss_on, miss_od, undo = set(), set(), []
    for d in S.days:
        r = S.S[d]
        for leg, sd in (("on", S.on_side(d)), ("od", S.od_side(d))):
            if leg not in r or sd == 0:
                continue
            w, E = r[leg]["w"], r[leg]["E"]
            if not len(w.o):
                continue
            hit = w.l[0] <= E - TICK if sd == 1 else w.h[0] >= E + TICK
            if hit:
                undo.append((d, leg, r[leg]))
                r[leg] = dict(r[leg], E=E - sd * slip)   # the engine adds slip back: filled at the limit
            else:
                (miss_on if leg == "on" else miss_od).add(int(d))
    return miss_on, miss_od, undo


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
    base_firm = copy.deepcopy(FL8.FIRM)
    cl = F.one_minute(m1)
    ks = PS.starts(S, "2023-01", "2026-11", every=5)
    masks = {h: F.paper_mask(R, bdays, h * MU) for h, _ in F.HAIR}
    draws = {s: F.late_nights(S, np.random.default_rng(s)) for s in F.DRAWS}
    on_side0, od_side0, pyr0 = S.on_side, S.od_side, account.pyramid
    _NO = object()

    def world(slip, h, tight, disc, swap):
        F.set_world(FL8, base_cfg, base_rules, slip, h * MU, "as now")
        for c in FL8.CFG:
            if c in tight:
                FL8.CFG[c]["flat"] *= 1.25
                FL8.CFG[c]["monthly"] *= 1.25
                if "rules" in FL8.CFG[c]["fk"]:
                    FL8.CFG[c]["fk"]["rules"]["paycap"] *= 0.75
            if disc and c in TS:   # 20% off the first month (or the one-off price)
                m = FL8.CFG[c]["monthly"]
                FL8.CFG[c]["flat"] = 0.8 * FL8.CFG[c]["flat"] - 0.2 * m
        if set(LU) & set(tight):
            for s in account.RULES:
                account.RULES[s]["paycap"] *= 0.75
        for f in ("lu", "ts", "tf"):
            FL8.FIRM[f].clear()
            FL8.FIRM[f].update(base_firm[f])
        if swap:
            FL8.FIRM[swap].clear()
            FL8.FIRM[swap].update(base_firm["tf"])

    def run(tag, slip=TICK, h=0.3, tight=(), disc=False, swap=None, late=None, limit=False, tf=None):
        world(slip, h, tight, disc, swap)
        undo_late = F.apply_late(S, late or {}, cl)
        undo_lim, miss_on, miss_od = [], set(), set()
        if limit:
            miss_on, miss_od, undo_lim = limit_entries(S, slip)
            S.on_side = lambda d, *a: 0 if int(d) in miss_on else on_side0(d, *a)   # noqa: E731
            S.od_side = lambda d, k=_NO: (od_side0(d) if k is _NO else (0 if int(d) in miss_od else od_side0(d, k)))  # noqa: E731
            account.pyramid = lambda S_, d, *a, **kw: (0.0, "missed") if int(d) in miss_od else pyr0(S_, d, *a, **kw)  # noqa: E731
        FL8.SCEN.clear()
        FL8.SCEN[tag] = dict(tf=tf, tax=0.30, wd=None, days=masks[h], who="funded", how="stop")
        try:
            with get_context("fork").Pool(4) as p:
                rows = p.map(PZ.run_job, [(tag, k) for k in ks], chunksize=4)
        finally:
            for d, leg, old in undo_lim:
                S.S[d][leg] = old
            for d, old in undo_late:
                S.S[d]["on"] = old
            S.on_side, S.od_side, account.pyramid = on_side0, od_side0, pyr0
            world(0.0, 0.0, (), False, None)
        for r in rows:
            r.update(haircut=h, tight=" ".join(tight), disc=disc, swap=swap or "", limit=limit, late_nights=len(undo_late),
                     missed_on=len(miss_on), missed_od=len(miss_od))
        y = F.years(rows)
        print(tag, f"late {len(undo_late)} missed {len(miss_on)}/{len(miss_od)}",
              {k: round(float(np.median(v))) for k, v in y.items() if k != "broke"},
              "broke", round(100 * float(np.mean(y["broke"])), 1), flush=True)
        return rows, y

    # the forecast's own runs (forecast.py), read back
    base = {}
    with open(os.path.join(out, "forecast_runs.csv")) as f:
        for r in csv.DictReader(f):
            if r["scenario"].startswith("mix: "):
                r["broke_restarts"] = int(float(r["broke_restarts"]))
                base.setdefault(r["scenario"], []).append(r)
    base = {k: F.years(v) for k, v in base.items()}

    def btag(h, rl, s):
        return f"mix: edge -{h:.0%}, rules {rl}, late draw {s}"

    allrows, mixes = [], {}
    mixes["forecast"] = [(wh * wr / len(F.DRAWS), base[btag(h, rl, s)]) for h, wh in F.HAIR for rl, wr in F.RULES
                         for s in F.DRAWS]
    both = tuple(LU + TS)
    # 1. fills
    m = []
    for h, wh in F.HAIR:
        for rl, wr in F.RULES:
            rows, y = run(f"fills: edge -{h:.0%}, rules {rl}", h=h, tight=both if rl == "tighter" else (), limit=True)
            allrows += rows
            m.append((wh * wr, y))
    mixes["1 fills"] = m
    # 2. cheaper evals
    m = []
    for h, wh in F.HAIR:
        for rl, wr in F.RULES:
            for s in F.DRAWS:
                rows, y = run(f"evals: edge -{h:.0%}, rules {rl}, late draw {s}", h=h,
                              tight=both if rl == "tighter" else (), disc=True, late=draws[s])
                allrows += rows
                m.append((wh * wr / len(F.DRAWS), y))
    mixes["2 cheaper evals"] = m
    # 3. firm risk: one firm tightens; keep it or swap it for Tradeify
    res3 = {}
    for h, wh in F.HAIR:
        for firm, cfgs in (("lu", LU), ("ts", TS)):
            for swap in (None, firm):
                for s in F.DRAWS:
                    rows, y = run(f"firms: edge -{h:.0%}, {firm} tighter, {'Tradeify in its place' if swap else 'kept'}, "
                                  f"late draw {s}", h=h, tight=cfgs, swap=swap, late=draws[s])
                    allrows += rows
                    res3[(h, firm, swap, s)] = y
    pick = {}
    for firm in ("lu", "ts"):
        keep = np.mean([np.median(res3[(h, firm, None, s)]["3y"]) for h, _ in F.HAIR for s in F.DRAWS])
        swp = np.mean([np.median(res3[(h, firm, firm, s)]["3y"]) for h, _ in F.HAIR for s in F.DRAWS])
        pick[firm] = firm if swp > keep else None
        print("firm", firm, "keep", round(keep), "Tradeify in its place", round(swp), flush=True)
    m = []
    for h, wh in F.HAIR:
        for s in F.DRAWS:
            m.append((wh * (2 / 3) / len(F.DRAWS), base[btag(h, "as now", s)]))
            for firm in ("lu", "ts"):
                m.append((wh * (1 / 6) / len(F.DRAWS), res3[(h, firm, pick[firm], s)]))
    mixes["3 firms"] = m
    # all together: fills + cheaper evals + one firm tightening at a time, with the better answer
    m = []
    for h, wh in F.HAIR:
        for rl, wr, tight, swap in (("as now", 2 / 3, (), None), ("lu tighter", 1 / 6, LU, pick["lu"]),
                                    ("ts tighter", 1 / 6, TS, pick["ts"])):
            rows, y = run(f"all: edge -{h:.0%}, rules {rl}", h=h, tight=tight, disc=True, swap=swap, limit=True)
            allrows += rows
            m.append((wh * wr, y))
    mixes["all together"] = m

    def pooled(mix, name):
        row = dict(scenario=name)
        for k in ("y1", "y2", "y3", "3y"):
            v = np.concatenate([np.array(y[k]) for _, y in mix])
            w = np.concatenate([np.full(len(y[k]), wt / len(y[k])) for wt, y in mix])
            row.update({f"{k} median": round(F.wq(v, w, 0.5)), f"{k} p10": round(F.wq(v, w, 0.1)),
                        f"{k} p90": round(F.wq(v, w, 0.9)), f"{k} mean": round(float(np.sum(v * w) / w.sum()))})
        v = np.concatenate([np.array(y["broke"]) for _, y in mix])
        w = np.concatenate([np.full(len(y["broke"]), wt / len(y["broke"])) for wt, y in mix])
        row["broke pct"] = round(100 * float(np.sum(v * w) / w.sum()), 1)
        print(row, flush=True)
        return row

    summ = [pooled(v, k) for k, v in mixes.items()]

    # 4. early edge check
    rec = {}
    paper = {}
    for h, _ in F.HAIR:
        by = {}
        for d, _, _, v in R.book(bdays, comm=1.0 + h * MU):
            by[d] = by.get(d, 0.0) + v
        p = np.array([by.get(int(d), 0.0) for d in bdays])
        paper[h] = p[bdays >= np.datetime64("2023-01-01").astype(int)]
    sd = float(np.std(paper[0.0]))
    ac = [float(np.mean(paper[h])) for h, _ in F.HAIR]
    erows = []
    for n in (40, 60):
        se = sd * np.sqrt(n)
        for label, obs in (("tracks the backtest", ac[0] * n), ("halfway", 0.5 * ac[0] * n), ("flat", 0.0),
                           ("down $3,000", -3000.0)):
            like = np.array([np.exp(-0.5 * ((obs - a * n) / se) ** 2) for a in ac])
            post = like * np.array([w for _, w in F.HAIR])
            post /= post.sum()
            wts = dict(zip([h for h, _ in F.HAIR], post))
            mix = [(wts[h] * wr / len(F.DRAWS), base[btag(h, rl, s)]) for h, _ in F.HAIR for rl, wr in F.RULES
                   for s in F.DRAWS]
            r = pooled(mix, f"edge check after {n} sessions: paper {label}")
            r.update(sessions=n, paper_sum=round(obs), **{f"weight edge -{h:.0%}": round(float(wts[h]), 2) for h, _ in F.HAIR})
            erows.append(r)
    info = dict(scenario="paper book 2023-2026", sessions=len(paper[0.0]), **{
        f"mean a session at edge -{h:.0%}": round(a, 2) for (h, _), a in zip(F.HAIR, ac)}, sd_a_session=round(sd, 2))
    print(info, flush=True)
    erows.insert(0, info)
    os.makedirs(out, exist_ok=True)
    PZ.VF.FLW(os.path.join(out, "levers_runs.csv"), allrows)
    PZ.VF.FLW(os.path.join(out, "levers_summary.csv"), summ)
    PZ.VF.FLW(os.path.join(out, "edge_check.csv"), erows)


if __name__ == "__main__":
    if len(_argv) != 3:
        sys.exit(__doc__)
    main(*_argv)
