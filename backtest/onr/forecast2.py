#!/usr/bin/env python3
"""The forecast taken apart and rebuilt from evidence (asked Dec 1 2026, night), then the four levers.

usage: ONR_OD_K=0.05 python3 -I forecast2.py FUT_DATA_DIR NQ_1M_PARQUET OUT_DIR [forecast|levers|both]

The plan as in forecast.py (his order, the funded pause, pocket until $2,000, before tax), on EVERY session from Jan 2023
as a start (forecast.py used every 5th), so the medians move less with which starts happen to be in the sample.

What changed from forecast.py, and why:
  fills     0.75 tick a fill, not 1. No record of your own fills exists, so this comes from MNQ's 1-tick spread: an
            order at a bar's close pays half the spread on average (0.5 tick) and a stop about a tick; 0.5 and 1 tick
            are shown beside it.
  edge      the cut is set from the strategy's own record, not from published strategies: round 9's blind rebuild
            (every setting re-chosen before 2024) made 79-93% of the as-built book's daily Sharpe on 2024-26, so a
            tuned setting is worth about 86% of what it shows: a 15% cut in the middle. 0% because the blind rebuild
            made more a day after its tuning window than in it ($56.05 against $32.36 at 1 MNQ). 30% as a margin for
            decay that only live trading shows. Weights 0.25 / 0.5 / 0.25. The cut is a share of the backtest's
            average result per contract entered BEFORE slippage (so slippage isn't cut twice), charged on every
            contract entered. forecast.py charged it through the commission, which also shrank an evaluation's
            position size a little; here an evaluation's size uses the real $1.00 commission.
  rules     the firms' documented rules as they stand. A tightening has no evidence behind its size or timing, so it
            is shown as a separate check (prices +25%, payout caps -25%), not mixed into the forecast.
  late      as you said: on time within 10 seconds, except a random 1-25 signal nights a year, 1 or 5 minutes late at
            the real 1-minute price (two draws of the late nights).
Writes forecast2_runs.csv, forecast2_summary.csv (and, with levers, levers2_runs.csv, levers2_summary.csv,
edge_check2.csv).
"""
import copy
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_argv = sys.argv[1:]
import forecast as F  # noqa: E402
import levers as LV  # noqa: E402

PZ = F.PZ
TICK = F.TICK
SLIP = 0.75 * TICK
EDGE = ((0.0, 0.25), (0.15, 0.5), (0.30, 0.25))
DRAWS = (1, 2)


def main(fd, m1, out, what):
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
    base_firm = copy.deepcopy(FL8.FIRM)
    cl = F.one_minute(m1)
    ks = PS.starts(S, "2023-01", "2026-11", every=1)

    # the backtest's average result per contract entered, 2023-2026, 1 MNQ a leg, $1.00 round turn, no slippage
    d23 = np.datetime64("2023-01-01").astype(int)

    def unit(comm, slip):
        rec = []
        for d in S.days:
            if d >= d23:
                FundedAccount(S, record=rec, adr_ref=None, improved=True, ib_with_drive=True, comm=comm, slip=slip,
                              size=50, day_budget=1e9).step(d)
        return sum(x[3] for x in rec)
    p1, p2 = unit(1.0, 0.0), unit(2.0, 0.0)
    MU0 = p1 / (p1 - p2)
    ps = unit(1.0, SLIP)
    print(f"per contract entered: ${MU0:.2f} backtest, ${ps / (p1 - p2):.2f} at {SLIP / TICK:.2f} tick; "
          f"entries {p1 - p2:.0f}", flush=True)
    masks = {h: F.paper_mask(R, bdays, h * MU0) for h in (0.0, 0.15, 0.30)}
    print({h: len(v) for h, v in masks.items()}, flush=True)
    draws = {s: F.late_nights(S, np.random.default_rng(s)) for s in DRAWS}
    on_side0, od_side0, pyr0, eb0 = S.on_side, S.od_side, account.pyramid, account.eval_bracket
    _NO = object()

    def real_comm_bracket(*a, **kw):   # an evaluation sizes with the real commission, not the edge charge
        a = list(a)
        if len(a) > 7:
            a[7] = 1.0
        else:
            kw["comm"] = 1.0
        return eb0(*a, **kw)

    def world(slip, h, tight, disc, swap):
        F.set_world(FL8, base_cfg, base_rules, slip, h * MU0, "as now")
        account.eval_bracket = real_comm_bracket
        for c in FL8.CFG:
            if c in tight:
                FL8.CFG[c]["flat"] *= 1.25
                FL8.CFG[c]["monthly"] *= 1.25
                if "rules" in FL8.CFG[c]["fk"]:
                    FL8.CFG[c]["fk"]["rules"]["paycap"] *= 0.75
            if disc and c in LV.TS:
                FL8.CFG[c]["flat"] = 0.8 * FL8.CFG[c]["flat"] - 0.2 * FL8.CFG[c]["monthly"]
        if set(LV.LU) & set(tight):
            for s in account.RULES:
                account.RULES[s]["paycap"] *= 0.75
        for f in ("lu", "ts", "tf"):
            FL8.FIRM[f].clear()
            FL8.FIRM[f].update(base_firm[f])
        if swap:
            FL8.FIRM[swap].clear()
            FL8.FIRM[swap].update(base_firm["tf"])

    def run(tag, slip=SLIP, h=0.15, tight=(), disc=False, swap=None, late=None, limit=False):
        world(slip, h, tight, disc, swap)
        undo_late = F.apply_late(S, late or {}, cl)
        undo_lim, miss_on, miss_od = [], set(), set()
        if limit:
            miss_on, miss_od, undo_lim = LV.limit_entries(S, slip)
            S.on_side = lambda d, *a: 0 if int(d) in miss_on else on_side0(d, *a)   # noqa: E731
            S.od_side = lambda d, k=_NO: (od_side0(d) if k is _NO else (0 if int(d) in miss_od else od_side0(d, k)))  # noqa: E731
            account.pyramid = lambda S_, d, *a, **kw: (0.0, "missed") if int(d) in miss_od else pyr0(S_, d, *a, **kw)  # noqa: E731
        FL8.SCEN.clear()
        FL8.SCEN[tag] = dict(tf=None, tax=0.30, wd=None, days=masks[h], who="funded", how="stop")
        try:
            with get_context("fork").Pool(4) as p:
                rows = p.map(PZ.run_job, [(tag, k) for k in ks], chunksize=8)
        finally:
            for d, leg, old in undo_lim:
                S.S[d][leg] = old
            for d, old in undo_late:
                S.S[d]["on"] = old
            S.on_side, S.od_side, account.pyramid = on_side0, od_side0, pyr0
            F.set_world(FL8, base_cfg, base_rules, 0.0, 0.0, "as now")
            account.eval_bracket = eb0
            for f in ("lu", "ts", "tf"):
                FL8.FIRM[f].clear()
                FL8.FIRM[f].update(base_firm[f])
        for r in rows:
            r.update(slip_ticks=slip / TICK, edge_cut=h, tight=" ".join(tight), disc=disc, swap=swap or "", limit=limit,
                     late_nights=len(undo_late), missed_on=len(miss_on), missed_od=len(miss_od))
        y = F.years(rows)
        print(tag, f"late {len(undo_late)} missed {len(miss_on)}/{len(miss_od)}",
              {k: round(float(np.median(v))) for k, v in y.items() if k != "broke"},
              "broke", round(100 * float(np.mean(y["broke"])), 1), flush=True)
        return rows, y

    def diag(rows, tag):
        R3 = [r for r in rows if float(r["months_run"]) >= 35.5]
        g = lambda c: np.array([float(r[c]) for r in R3])  # noqa: E731
        ev_n = sum(np.array([float(r[f"n_{c}"]) for r in R3]) for c in FL8.CONFIGS)
        y = F.years(rows)
        row = dict(scenario=tag, starts_3y=len(R3), starts_y1=len(y["y1"]))
        for k in ("y1", "y2", "y3", "3y"):
            row[f"{k} median"] = round(float(np.median(y[k])))
            row[f"{k} p10"] = round(float(np.percentile(y[k], 10)))
            row[f"{k} p90"] = round(float(np.percentile(y[k], 90)))
        # how much the 3-year median moves with which starts are used (5 interleaved fifths of the starts)
        st = np.array([float(r["pre_tax_36"]) for r in R3])
        row["3y median of each fifth of the starts"] = " / ".join(str(round(float(np.median(st[i::5])))) for i in range(5))
        row["broke pct"] = round(100 * float(np.mean(y["broke"])), 1)
        row["evals bought (3y, median)"] = round(float(np.median(ev_n)))
        row["funded accounts (3y, median)"] = round(float(np.median(g("funded_n"))))
        row["funded per eval (3y, pooled)"] = round(float(g("funded_n").sum() / ev_n.sum()), 3)
        row["payouts per funded (pooled)"] = round(float(g("payouts").sum() / g("funded_n").sum()), 2)
        row["gross payouts (3y, median)"] = round(float(np.median(g("gross_36"))))
        row["eval and fee spend (3y, median)"] = round(float(np.median(g("evals_36"))))
        return row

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

    os.makedirs(out, exist_ok=True)
    res = {}
    if what in ("forecast", "both"):
        allrows, summ = [], []
        steps = [("0 backtest", dict(slip=0.0, h=0.0)),
                 ("1 + fills 0.75 tick", dict(h=0.0)),
                 ("2 + late nights (draw 1)", dict(h=0.0, late=draws[1])),
                 ("2b + late nights (draw 2)", dict(h=0.0, late=draws[2])),
                 ("3 + edge cut 15% (draw 1)", dict(h=0.15, late=draws[1])),
                 ("3b + edge cut 15% (draw 2)", dict(h=0.15, late=draws[2])),
                 ("edge cut 30% (draw 1)", dict(h=0.30, late=draws[1])),
                 ("edge cut 30% (draw 2)", dict(h=0.30, late=draws[2])),
                 ("check: middle at 0.5 tick", dict(slip=0.5 * TICK, late=draws[1])),
                 ("check: middle at 1 tick", dict(slip=TICK, late=draws[1])),
                 ("check: middle, never late", dict()),
                 ("check: middle, both firms tighten", dict(late=draws[1], tight=tuple(LV.LU + LV.TS))),
                 ("check: backtest edge, 1 tick, as forecast.py", dict(slip=TICK, h=0.0, late=draws[1]))]
        for tag, kw in steps:
            rows, y = run(tag, **kw)
            allrows += rows
            res[tag] = y
            summ.append(diag(rows, tag))
        mix = [(0.25 / 2, res["2 + late nights (draw 1)"]), (0.25 / 2, res["2b + late nights (draw 2)"]),
               (0.5 / 2, res["3 + edge cut 15% (draw 1)"]), (0.5 / 2, res["3b + edge cut 15% (draw 2)"]),
               (0.25 / 2, res["edge cut 30% (draw 1)"]), (0.25 / 2, res["edge cut 30% (draw 2)"])]
        summ.insert(0, pooled(mix, "FORECAST (edge 0/15/30% at 0.25/0.5/0.25, two late draws)"))
        PZ.VF.FLW(os.path.join(out, "forecast2_runs.csv"), allrows)
        PZ.VF.FLW(os.path.join(out, "forecast2_summary.csv"), summ)
        res["mix"] = mix
    if what in ("levers", "both"):
        allrows, summ = [], []
        lv = {}
        for h, _ in EDGE:
            for tag, kw in ((f"fills: bot + limit entries, edge cut {h:.0%}", dict(h=h, limit=True)),
                            (f"evals: Topstep first month 20% off, edge cut {h:.0%}, draw 1", dict(h=h, disc=True, late=draws[1])),
                            (f"all: bot + limit + Topstep 20% off, edge cut {h:.0%}", dict(h=h, limit=True, disc=True))):
                rows, y = run(tag, **kw)
                allrows += rows
                lv[tag] = y
                summ.append(diag(rows, tag))
        for tag, kw in (("firms: only Lucid tightens, kept", dict(late=draws[1], tight=LV.LU)),
                        ("firms: only Topstep tightens, kept", dict(late=draws[1], tight=LV.TS)),
                        ("firms: only Topstep tightens, Tradeify in its place", dict(late=draws[1], tight=LV.TS, swap="ts")),
                        ("firms: only Lucid tightens, Tradeify in its place", dict(late=draws[1], tight=LV.LU, swap="lu"))):
            rows, y = run(tag, **kw)
            allrows += rows
            summ.append(diag(rows, tag))
        w = dict(EDGE)
        for name, key in (("1 fills", "fills: bot + limit entries, edge cut {h:.0%}"),
                          ("all together", "all: bot + limit + Topstep 20% off, edge cut {h:.0%}")):
            summ.insert(0, pooled([(w[h], lv[key.format(h=h)]) for h, _ in EDGE], f"LEVER {name} (edge mix)"))
        # 4. early edge check: Bayes update of the edge weights from the first 40 or 60 sessions of paper results
        if "mix" in res:
            paper = {}
            for h, _ in EDGE:
                by = {}
                for d, _, _, v in R.book(bdays, comm=1.0 + h * MU0):
                    by[d] = by.get(d, 0.0) + v
                p = np.array([by.get(int(d), 0.0) for d in bdays])
                paper[h] = p[bdays >= d23]
            sd = float(np.std(paper[0.0]))
            ac = [float(np.mean(paper[h])) for h, _ in EDGE]
            byh = {0.0: res["mix"][0:2], 0.15: res["mix"][2:4], 0.30: res["mix"][4:6]}
            erows = [dict(scenario="paper book 2023-2026: mean a session at edge cut 0/15/30%",
                          value=" / ".join(f"{a:.2f}" for a in ac), sd_a_session=round(sd, 2))]
            for n in (40, 60, 120, 250):
                se = sd * np.sqrt(n)
                for label, obs in (("tracks the backtest", ac[0] * n), ("at the 15% cut", ac[1] * n),
                                   ("at the 30% cut", ac[2] * n), ("flat", 0.0)):
                    like = np.array([np.exp(-0.5 * ((obs - a * n) / se) ** 2) for a in ac])
                    post = like * np.array([x for _, x in EDGE])
                    post /= post.sum()
                    mix = [(pw * 0.5, yy) for (h, _), pw in zip(EDGE, post) for _, yy in byh[h]]
                    r = pooled(mix, f"after {n} sessions, paper {label}")
                    r.update(sessions=n, paper_sum=round(obs),
                             **{f"weight edge cut {h:.0%}": round(float(pw), 2) for (h, _), pw in zip(EDGE, post)})
                    erows.append(r)
            PZ.VF.FLW(os.path.join(out, "edge_check2.csv"), erows)
        PZ.VF.FLW(os.path.join(out, "levers2_runs.csv"), allrows)
        PZ.VF.FLW(os.path.join(out, "levers2_summary.csv"), summ)


if __name__ == "__main__":
    if len(_argv) not in (3, 4):
        sys.exit(__doc__)
    main(_argv[0], _argv[1], _argv[2], _argv[3] if len(_argv) == 4 else "both")
