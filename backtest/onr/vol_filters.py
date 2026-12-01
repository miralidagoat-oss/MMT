#!/usr/bin/env python3
"""Volatility filters, a drawdown pause and a cash buffer (asked Dec 1 2026), at the opening drive 0.05.

usage: ONR_OD_K=0.05 python3 -I vol_filters.py book   FUT_DATA_DIR OUT_DIR
       ONR_OD_K=0.05 python3 -I vol_filters.py ladder FUT_DATA_DIR OUT_DIR   (after book: reads OUT_DIR/picks.json)

Split. Tuning = sessions before Dec 1 2022, held out = Dec 2022 on. Every threshold is picked on the tuning sessions
only, then the held-out sessions are reported as they come. (No VIX or VXN file is in the data, so the volatility
measures are built from the NQ futures bars themselves.)

book    report50k.py's continuous one-account funded book (ind_k05.py: Lucid 50K funded, $1,200 day budget,
        round(700 / ADR) MNQ, overnight + pyramid + IB legs, no ORB), daily P&L Dec 20 2019 - Nov 2026.
        Volatility measures for session d, each from sessions before d only:
          adr_rel   ADR (14 full sessions) / the median ADR of the 250 sessions before
          rv_rel    10-session close-to-close volatility / its median over the 250 sessions before
          short_long  mean range of the last 5 sessions / mean range of the last 60
          y_rng     yesterday's range / ADR
        Filter: skip the session (or trade half size: P&L x 0.5) when the measure is below LO or above HI.
        Pause: the book's own P&L keeps being tracked on paper every session; live trading stops while the paper P&L
          of the last N sessions is below T ("rolling"), or while the paper book is X or more below its peak, until
          it is back within X / 2 ("from peak").
        Pick on tuning: the best net / max drawdown with at least 80% of sessions kept and at least 85% of the
        unfiltered tuning net. Writes book_quintiles.csv (P&L by measure fifth), book_grid.csv, book_picks.csv,
        picks.json.
ladder  friend_ladder8.py's "his order" (30% tax), 205 starts, with (a) the picked volatility filter's skipped
        sessions taken out of every account (nothing trades), (a2) the same for the picked pause's sessions (the
        one-account book above as the paper signal: no account trades while it is paused), (b) a buying pause as pause_test.py's "keep 1" (from the
        first payout, no new evaluation and no step-up while the spare cash fell over the last W sessions by more than
        -T; a firm with nothing open may still buy one), (c) a bigger cash buffer before the 50K / 150K steps (each
        50K buy keeps B50 on hand and each 150K buy B150, and the step-ups wait for the same). Writes ladder_runs.csv
        and ladder_summary.csv (tuning starts = before Dec 2022, held-out starts = after).
"""
import csv
import inspect
import json
import os
import sys
from multiprocessing import get_context

import numpy as np

MODE = sys.argv[1] if len(sys.argv) > 1 else ""
if MODE == "book":
    os.environ.setdefault("ONR_NQ_FILE", "NQFUT.npz")
    os.environ.setdefault("ONR_NQ_TF", "5")
    os.environ.setdefault("ONR_EVAL_FEE_50K", "88.20")
    os.environ.setdefault("ONR_EVAL_CONS", "0.5")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402

SPLIT = int(np.datetime64("2022-12-01").astype(int))
FEATS = ("adr_rel", "rv_rel", "short_long", "y_rng")
LOS = (None, 0.6, 0.7, 0.8, 0.9)
HIS = (None, 1.2, 1.35, 1.5, 1.75, 2.0)
ROLL_N = (5, 10, 20, 40, 60)
ROLL_T = (0.0, -1000.0, -2000.0, -3000.0, -5000.0)
PEAK_X = (2000.0, 3000.0, 4000.0, 6000.0, 8000.0)


def features(S):
    """{feature: {day: value}} for every session day, each from sessions before that day only."""
    days = sorted(S.rth)
    h = np.array([S.rth[d]["h"] for d in days])
    lo = np.array([S.rth[d]["l"] for d in days])
    c = np.array([S.rth[d]["c"] for d in days])
    rng = h - lo
    ret = np.concatenate([[np.nan], np.diff(np.log(c))])
    adr = np.array([S.adr.get(d, np.nan) for d in days])
    rv = np.full(len(days), np.nan)
    for j in range(11, len(days)):
        rv[j] = np.std(ret[j - 10:j], ddof=1)   # sessions j-10 .. j-1
    out = {f: {} for f in FEATS}
    for j, d in enumerate(days):
        if j < 260:
            continue
        a = adr[j - 250:j]
        a = a[~np.isnan(a)]
        out["adr_rel"][d] = adr[j] / np.median(a) if len(a) and not np.isnan(adr[j]) else np.nan
        r = rv[j - 250:j]
        r = r[~np.isnan(r)]
        out["rv_rel"][d] = rv[j] / np.median(r) if len(r) and not np.isnan(rv[j]) else np.nan
        out["short_long"][d] = rng[j - 5:j].mean() / rng[j - 60:j].mean()
        out["y_rng"][d] = rng[j - 1] / adr[j] if not np.isnan(adr[j]) else np.nan
    return out


def skip_mask(F, rule, days):
    """True on the sessions the filter skips (a NaN measure is never skipped)."""
    f, lo, hi = rule["feat"], rule["lo"], rule["hi"]
    v = np.array([F[f].get(int(d), np.nan) for d in days])
    m = np.zeros(len(days), bool)
    if lo is not None:
        m |= v < lo
    if hi is not None:
        m |= v > hi
    return m


# ------------------------------------------------------------------------------------------------------------ book
def metrics(p, days, traded):
    """p: live daily P&L; traded: the sessions where the book was live (not skipped or paused)."""
    if not len(p):
        return {}
    cum = np.cumsum(p)
    peak = np.maximum.accumulate(np.concatenate([[0.0], cum]))[1:]
    dd = peak - cum
    under, best_under = 0, 0
    for x in dd:
        under = under + 1 if x > 0 else 0
        best_under = max(best_under, under)
    streak, best_streak = 0, 0
    for x, t in zip(p, traded):
        if not t or x == 0:
            continue
        streak = streak + 1 if x < 0 else 0
        best_streak = max(best_streak, streak)
    mo = {}
    for d, x in zip(days, p):
        k = str(np.datetime64(int(d), "D"))[:7]
        mo[k] = mo.get(k, 0.0) + x
    mv = np.array(list(mo.values()))
    r20 = np.array([p[i:i + 20].sum() for i in range(max(1, len(p) - 19))])
    return dict(net=round(float(cum[-1])), max_dd=round(float(dd.max())), longest_losing_days=best_streak,
                longest_underwater_sessions=best_under, worst_month=round(float(mv.min())),
                losing_months=int((mv < 0).sum()), months=len(mv), worst_20_sessions=round(float(r20.min())),
                worst_day=round(float(p.min())), kept_pct=round(100.0 * float(np.mean(traded)), 1))


def pause_mask(paper, kind, a, b=None):
    """True on the sessions the pause keeps off (decided from paper P&L before the session)."""
    n = len(paper)
    m = np.zeros(n, bool)
    if kind == "rolling":
        cs = np.concatenate([[0.0], np.cumsum(paper)])
        for i in range(a, n):
            m[i] = cs[i] - cs[i - a] < b
    else:   # from peak: stop at X below the paper peak, back on within X / 2
        cum, peak, on = 0.0, 0.0, False
        for i in range(n):
            dd = peak - cum
            if not on and dd >= a:
                on = True
            elif on and dd <= a / 2:
                on = False
            m[i] = on
            cum += paper[i]
            peak = max(peak, cum)
    return m


def book(fd, out):
    import report50k as R
    S = R.build(fd)
    days = S.days[int(np.searchsorted(S.days, np.datetime64("2019-12-20").astype(int))):]
    rec = R.book(days)
    by = {}
    for d, _, _, v in rec:
        by[d] = by.get(d, 0.0) + v
    paper = np.array([by.get(int(d), 0.0) for d in days])
    has = np.array([int(d) in by for d in days])
    F = features(S)
    tune = days < SPLIT
    parts = (("tuning", tune), ("held out", ~tune), ("all", np.ones(len(days), bool)))
    os.makedirs(out, exist_ok=True)

    # P&L by fifth of each measure (fifths cut on the tuning sessions)
    qrows = []
    for f in FEATS:
        v = np.array([F[f].get(int(d), np.nan) for d in days])
        ok = ~np.isnan(v)
        cuts = np.percentile(v[ok & tune], (20, 40, 60, 80))
        q = np.searchsorted(cuts, v)
        for name, sel in parts[:2]:
            for i in range(5):
                s = sel & ok & (q == i)
                qrows.append(dict(measure=f, part=name, fifth=i + 1,
                                  range=f"{(cuts[i - 1] if i else v[ok].min()):.2f}-{(cuts[i] if i < 4 else v[ok].max()):.2f}",
                                  sessions=int(s.sum()), avg_day=round(float(paper[s].mean()), 1),
                                  losing_day_pct=round(100.0 * float(np.mean(paper[s & has] < 0)), 1),
                                  net=round(float(paper[s].sum()))))
    FLW(os.path.join(out, "book_quintiles.csv"), qrows)

    base = {n: metrics(paper[s], days[s], has[s]) for n, s in parts}
    grid = []

    def add(kind, rule, live, kept):
        row = dict(kind=kind, rule=json.dumps(rule))
        for n, s in parts:
            for k, x in metrics(live[s], days[s], kept[s]).items():
                row[f"{n}: {k}"] = x
        grid.append(row)

    add("none", {}, paper, has)
    for f in FEATS:
        for lo in LOS:
            for hi in HIS:
                if lo is None and hi is None:
                    continue
                m = skip_mask(F, dict(feat=f, lo=lo, hi=hi), days)
                add("skip", dict(feat=f, lo=lo, hi=hi), np.where(m, 0.0, paper), has & ~m)
                add("half", dict(feat=f, lo=lo, hi=hi), np.where(m, 0.5 * paper, paper), has)
    for nn in ROLL_N:
        for tt in ROLL_T:
            m = pause_mask(paper, "rolling", nn, tt)
            add("pause", dict(pause="rolling", n=nn, t=tt), np.where(m, 0.0, paper), has & ~m)
    for x in PEAK_X:
        m = pause_mask(paper, "peak", x)
        add("pause", dict(pause="peak", x=x), np.where(m, 0.0, paper), has & ~m)
    FLW(os.path.join(out, "book_grid.csv"), grid)

    def score(r):
        if r["tuning: kept_pct"] < 0.8 * base["tuning"]["kept_pct"] or r["tuning: net"] < 0.85 * base["tuning"]["net"]:
            return -1.0
        return r["tuning: net"] / max(r["tuning: max_dd"], 1.0)

    picks = {"none": grid[0]}
    for kind in ("skip", "half", "pause"):
        c = [r for r in grid if r["kind"] == kind]
        picks[kind] = max(c, key=score)
        for f in FEATS:
            if kind != "pause":
                cf = [r for r in c if json.loads(r["rule"]).get("feat") == f]
                picks[f"{kind} {f}"] = max(cf, key=score)
    # the picked filter and the picked pause together
    vr, pr = json.loads(picks["skip"]["rule"]), json.loads(picks["pause"]["rule"])
    m = skip_mask(F, vr, days)
    pm = pause_mask(np.where(m, 0.0, paper), pr["pause"], *((pr["n"], pr["t"]) if pr["pause"] == "rolling" else (pr["x"],)))
    add("skip + pause", dict(skip=vr, pause=pr), np.where(m | pm, 0.0, paper), has & ~m & ~pm)
    picks["skip + pause"] = grid[-1]
    rows = [dict(pick=k, tuning_score=round(score(r), 2), **r) for k, r in picks.items()]
    FLW(os.path.join(out, "book_picks.csv"), rows)
    with open(os.path.join(out, "picks.json"), "w") as f:
        pm = pause_mask(paper, pr["pause"], *((pr["n"], pr["t"]) if pr["pause"] == "rolling" else (pr["x"],)))
        json.dump(dict(skip=vr, pause=pr, pause_days=[int(d) for d, x in zip(days, pm) if x]), f)
    for r in rows:
        print(r["pick"], r["rule"], {k: v for k, v in r.items() if k.startswith(("tuning: net", "tuning: max_dd",
                                                                               "held out: net", "held out: max_dd",
                                                                               "held out: worst_month", "held out: kept"))})


def FLW(path, rows):
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, keys)
        w.writeheader()
        w.writerows(rows)


# ---------------------------------------------------------------------------------------------------------- ladder
def ladder_setup():
    import friend_ladder8 as FL8
    src = inspect.getsource(FL8.run).replace("def run(args):", "def run_vol(args):")
    for old, new, cnt in (
            ("    P = SCEN[name]\n",
             "    P = SCEN[name]\n    B50, B150 = P.get('buf', (3000.0, 5400.0))\n    PZ = P.get('pause')\n"
             "    hist, held, paused_n = [], False, 0\n", 1),
            ("return pr + 5400.0", "return pr + B150", 1),
            ("return pr + 3000.0", "return pr + B50", 1),
            (', 3000.0, "', ', B50, "', 3),
            (', 5400.0, "', ', B150, "', 3),
            ("        d, m = S.days[k], FL.month(S, k)\n",
             "        d, m = S.days[k], FL.month(S, k)\n"
             "        held = bool(PZ) and first_pay is not None and len(hist) > PZ[0] and hist[-1] - hist[-1 - PZ[0]] < PZ[1]\n"
             "        paused_n += held\n", 1),
            ("            b = can_buy(f, k, m)\n", "            b = can_buy(f, k, m) if not held or open_n(p) == 0 else None\n", 1),
            ("        if st[\"own\"]:\n            continue\n", "        hist.append(spare)\n        if st[\"own\"]:\n            continue\n", 1),
            ("            if size[f] == s0 and on[f] and cond and spare >= cash_min:",
             "            if not held and size[f] == s0 and on[f] and cond and spare >= cash_min:", 1),
            ("    row = dict(scenario=name,",
             "    row = dict(paused_pct=round(100.0 * paused_n / max(1, k_end - k0), 1), scenario=name,", 1)):
        assert src.count(old) == cnt, old
        src = src.replace(old, new)
    exec(src, FL8.__dict__)
    return FL8


def run_job(args):
    name, k0 = args
    FL8 = sys.modules["friend_ladder8"]
    P = FL8.SCEN[name]
    S = FL8.PS._S["S"]
    saved = {}
    if P.get("mask"):
        for d in P["mask"]:
            saved[d] = S.S[d]["adr"]
            S.S[d]["adr"] = np.nan
    try:
        return FL8.run_vol((name, k0))
    finally:
        for d, a in saved.items():
            S.S[d]["adr"] = a


def ladder(fd, out):
    FL8 = ladder_setup()
    PS = FL8.PS
    PS._init("fut", fd)
    S = PS._S["S"]
    picks = json.load(open(os.path.join(out, "picks.json")))
    F = features(S)
    m = skip_mask(F, picks["skip"], S.days)
    mask = [int(d) for d, x in zip(S.days, m) if x]
    base = dict(tf=None, tax=0.30, wd=None)
    SC = {"his order": dict(base)}
    SC["volatility skip " + json.dumps(picks["skip"])] = dict(base, mask=mask)
    SC["trading pause " + json.dumps(picks["pause"])] = dict(base, mask=picks["pause_days"])
    for w in (10, 20, 40, 60):
        for t in (0.0, -500.0, -1500.0):
            SC[f"pause W{w} T{t:.0f}"] = dict(base, pause=(w, t))
    for b in ((5000.0, 8000.0), (8000.0, 12000.0), (12000.0, 20000.0)):
        SC[f"buffer ${b[0] / 1000:.0f}k / ${b[1] / 1000:.0f}k"] = dict(base, buf=b)
    FL8.SCEN.clear()
    FL8.SCEN.update(SC)
    ks = PS.starts(S, PS.FUT_FIRST, "2023-11", every=5)
    jobs = [(n, k) for n in SC for k in ks]
    with get_context("fork").Pool(4) as p:
        rows = p.map(run_job, jobs, chunksize=4)
    os.makedirs(out, exist_ok=True)
    FLW(os.path.join(out, "ladder_runs.csv"), rows)
    named = ("2022-12-13", "2023-04-13", "2023-05-11")
    summ = []
    for n in SC:
        R = [r for r in rows if r["scenario"] == n]
        row = dict(scenario=n, mask_sessions_pct=round(100.0 * len(SC[n].get("mask", [])) / len(S.days), 1))
        for part, sel in (("tuning starts", lambda r: r["start"] < "2022-12-01"), ("held-out starts", lambda r: r["start"] >= "2022-12-01"),
                          ("all", lambda r: True)):
            Rp = [r for r in R if sel(r)]
            g = lambda c: np.array([float(r[c]) for r in Rp if r[c] != ""])  # noqa: E731
            row.update({f"{part}: starts": len(Rp),
                        f"{part}: broke_pct": round(100.0 * float(np.mean([r["broke_restarts"] > 0 for r in Rp])), 1),
                        f"{part}: restarted_pct": round(100.0 * float(np.mean([r["restarts"] > 0 for r in Rp])), 1),
                        f"{part}: below_0_after_first_payout_pct": round(100.0 * float(np.mean([r["lowest_after_first_payout"] < 0 for r in Rp])), 1),
                        f"{part}: lowest_after_first_payout_p10": round(float(np.percentile(g("lowest_after_first_payout"), 10))),
                        f"{part}: y1_median": round(float(np.median(g("made_12")))),
                        f"{part}: total36_median": round(float(np.median(g("made_36")))),
                        f"{part}: total36_p10": round(float(np.percentile(g("made_36"), 10))),
                        f"{part}: pocket_median": round(float(np.median(g("own_money")))),
                        f"{part}: paused_pct_median": round(float(np.median(g("paused_pct"))), 1)})
        row["named 3 starts (broke restarts)"] = " ".join(f"{r['start']}:{r['broke_restarts']}" for r in R if r["start"] in named)
        summ.append(row)
        print(row, flush=True)
    FLW(os.path.join(out, "ladder_summary.csv"), summ)


if __name__ == "__main__":
    if MODE == "book":
        book(sys.argv[2], sys.argv[3])
    elif MODE == "ladder":
        ladder(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
