#!/usr/bin/env python3
"""Every opening drive setting on the MNQ data, Dec 2019 - Nov 2026 (asked Dec 2 2026).

usage: ONR_OD_K=0.05 python3 -I drive_sweep.py book FUT_DATA_DIR OUT_DIR       (one setting; writes OUT_DIR/book_k0.050.json)
       python3 -I drive_sweep.py all  FUT_DATA_DIR OUT_DIR [--ladder]          (every setting in GRID, each in its own
                                                                                process; then the tables)
       python3 -I drive_sweep.py table OUT_DIR                                 (only the tables, from the json files)
       python3 -I drive_sweep.py noise OUT_DIR                                 (each setting against 0.05, day by day)

The setting: engine.od_side's k. The 09:30-09:35 move must be at least k x ADR for the opening-drive pyramid to trade,
and on those days the IB breakout arms only the drive's side (both sides on the other days). Nothing else changes.
Each setting runs in a fresh process with ONR_OD_K set before anything is imported, because research7.py fixes the
drive side per day when its data object is built and report50k.py caches trade results.

book   (5-minute MNQ futures bars, the S&P 500 futures input, $1.00 commission, as ind_k05.py and report50k.py)
       - the one-account funded book: a fresh Lucid 50K funded account every session ($1,200 day budget, round(700 / ADR)
         MNQ, overnight + pyramid + IB, no ORB): trades, win %, profit factor, net, max drawdown, worst month, daily
         Sharpe, by leg;
       - evals: a Lucid 50K eval (50% consistency add-on) started on every session: pass %, median sessions to pass;
       - first payout: one account slot from every session to May 13 2026 (6 months of runway, as report50k.py): median days to the first payout, evals bought on the way.
       Each part split at Dec 1 2022: "tuning" = Dec 20 2019 - Nov 30 2022 (sessions, or evals / slots that start then),
       "held out" = Dec 1 2022 - Nov 20 2026. An eval or slot that starts in the tuning period may finish after it.
ladder (--ladder) pauses.py: friend_ladder8.py's "his order" (30% tax, 205 starts Dec 2019 - Nov 2023, 36 months each),
       with no pause and with the plan's pause (funded accounts stop while the paper P&L of the one-account book's
       last 60 sessions is below $0; evaluations keep going). The pause's paper book is the book at the same setting.
       Note: a "tuning" ladder start (before Dec 2022) runs 36 months, into 2023-2025, so it is not blind to the
       held-out years; only the book and eval figures split cleanly.
noise  each setting's one-account book minus 0.05's, by period: the $ difference, a t statistic on the monthly
       differences, a 90% range from resampling whole months (4,000 draws, seed 1) and the sessions that differ.
Writes book_k*.json, ladder_k*/ (pauses.py output), sweep_book.csv, sweep_ladder.csv, sweep_vs_005.csv.
"""
import csv
import glob
import json
import os
import subprocess
import sys

import numpy as np

GRID = [round(0.01 * i, 2) for i in range(0, 31)] + [0.35, 0.40, 0.50]
HERE = os.path.dirname(os.path.abspath(__file__))
SPLIT_DATE = "2022-12-01"
PAUSE = "funded stop | roll 60 0"


def stats(rec, days):
    """rec: [(day, leg, side, $)], days: the sessions of the part (every one counts for the drawdown and months)."""
    p = np.array([x[3] for x in rec], float)
    by = {}
    for d, _, _, v in rec:
        by[d] = by.get(d, 0.0) + v
    daily = np.array([by.get(int(d), 0.0) for d in days])
    cum = np.cumsum(daily)
    dd = float(np.max(np.maximum.accumulate(np.concatenate([[0.0], cum]))[1:] - cum))
    mo = {}
    for d, x in zip(days, daily):
        k = str(np.datetime64(int(d), "D"))[:7]
        mo[k] = mo.get(k, 0.0) + x
    mv = np.array(list(mo.values()))
    w, lo = p[p > 0], p[p <= 0]
    return dict(trades=int(len(p)), win_pct=round(100 * len(w) / len(p), 1) if len(p) else None,
                pf=round(float(w.sum() / -lo.sum()), 3) if lo.sum() < 0 else None,
                net=round(float(p.sum())), avg_trade=round(float(p.mean()), 2) if len(p) else None,
                max_dd=round(dd), worst_month=round(float(mv.min())), losing_months=int((mv < 0).sum()), months=len(mv),
                sharpe=round(float(daily.mean() / daily.std() * np.sqrt(252)), 3), sessions=len(days),
                daily=[round(float(x), 2) for x in daily])


def book(fd, out):
    os.environ.setdefault("ONR_NQ_FILE", "NQFUT.npz")
    os.environ.setdefault("ONR_NQ_TF", "5")
    os.environ.setdefault("ONR_EVAL_FEE_50K", "88.20")
    os.environ.setdefault("ONR_EVAL_CONS", "0.5")
    sys.path.insert(0, HERE)
    import engine as E
    import report50k as R
    from account import run_eval
    k_od = E.OD_K
    assert abs(k_od - float(os.environ["ONR_OD_K"])) < 1e-12
    S = R.build(fd)
    k0 = int(np.searchsorted(S.days, np.datetime64("2019-12-20").astype(int)))
    days = S.days[k0:]
    split = int(np.datetime64(SPLIT_DATE).astype(int))
    rec = R.book(days)
    res = dict(k=k_od, data=os.path.abspath(fd), first=str(np.datetime64(int(days[0]), "D")),
               last=str(np.datetime64(int(days[-1]), "D")))
    # drive days (how often the pyramid is allowed), counted on the sessions that have an ADR and an opening bar
    sides = np.array([S.od_side(int(d)) for d in days])
    res["drive_days"] = dict(all=int((sides != 0).sum()), tuning=int((sides[days < split] != 0).sum()),
                             held_out=int((sides[days >= split] != 0).sum()))
    parts = (("all", lambda d: True), ("tuning", lambda d: d < split), ("held_out", lambda d: d >= split))
    res["book"] = {}
    for nm, sel in parts:
        pd_ = np.array([d for d in days if sel(d)])
        res["book"][nm] = stats([x for x in rec if sel(x[0])], pd_)
        for leg in ("on", "pyr", "ib"):
            st = stats([x for x in rec if sel(x[0]) and x[1] == leg], pd_)
            st.pop("daily")
            res["book"][f"{nm}:{leg}"] = st
    # evals started on every session
    N = len(S.days)
    evs = [(k, run_eval(S, k, **R.E_KW)) for k in range(k0, N)]
    res["eval"] = {}
    for nm, sel in parts:
        done = [r for k, r in evs if r["result"] != "open" and sel(S.days[k])]
        pas = [r["days"] for r in done if r["result"] == "pass"]
        res["eval"][nm] = dict(started=len(done), pass_pct=round(100 * len(pas) / len(done), 2),
                               sessions_to_pass_median=float(np.median(pas)))
    # first payout, one account slot from every session (report50k.py's first_payout_job)
    cutoff = int(np.datetime64("2026-05-13").astype(int))   # report50k.py: slots with 6 months of runway
    fp = [(k,) + R.first_payout_job(k) for k in range(k0, N) if S.days[k] <= cutoff]
    res["first_payout"] = {}
    for nm, sel in parts:
        got = [(dd_, ev) for k, dd_, ev in fp if sel(S.days[k]) and dd_ is not None]
        alls = [(dd_, ev) for k, dd_, ev in fp if sel(S.days[k])]
        res["first_payout"][nm] = dict(slots=len(alls), paid=len(got),
                                       median_days=float(np.median([g[0] for g in got])),
                                       p90_days=float(np.percentile([g[0] for g in got], 90)),
                                       avg_evals=round(float(np.mean([g[1] for g in got])), 3))
    res["days"] = [int(d) for d in days]
    res["on_trades"] = [[int(d), g, int(sd), float(v)] for d, g, sd, v in rec if g == "on"]   # for drive_check.py
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, f"book_k{k_od:.3f}.json"), "w") as f:
        json.dump(res, f)
    b = res["book"]
    print(f"k={k_od:.2f} all net {b['all']['net']} PF {b['all']['pf']} DD {b['all']['max_dd']} | tuning {b['tuning']['net']}"
          f" | held out {b['held_out']['net']} | eval pass {res['eval']['all']['pass_pct']}", flush=True)


def run_all(fd, out, ladder):
    os.makedirs(out, exist_ok=True)
    py = [sys.executable, "-I"]
    procs = []
    for k in GRID:
        env = dict(os.environ, ONR_OD_K=f"{k:.2f}")
        if not os.path.exists(os.path.join(out, f"book_k{k:.3f}.json")):
            procs.append(subprocess.Popen(py + [os.path.join(HERE, "drive_sweep.py"), "book", fd, out], env=env))
        if len(procs) >= 4:
            for p in procs:
                assert p.wait() == 0
            procs = []
    for p in procs:
        assert p.wait() == 0
    if ladder:
        for k in GRID:
            lo = os.path.join(out, f"ladder_k{k:.3f}")
            if os.path.exists(os.path.join(lo, "ladder_summary_neighbours.csv")):
                continue
            env = dict(os.environ, ONR_OD_K=f"{k:.2f}")
            subprocess.run(py + [os.path.join(HERE, "pauses.py"), "book", fd, lo], env=env, check=True,
                           stdout=subprocess.DEVNULL)
            subprocess.run(py + [os.path.join(HERE, "pauses.py"), "ladder", fd, lo, "^funded stop \\| roll 60 0$"],
                           env=env, check=True, stdout=subprocess.DEVNULL)
            print("ladder done", k, flush=True)
    table(out)


def table(out):
    rows = []
    for p in sorted(glob.glob(os.path.join(out, "book_k*.json"))):
        r = json.load(open(p))
        row = dict(drive_adr=r["k"])
        for nm in ("all", "tuning", "held_out"):
            b = r["book"][nm]
            row.update({f"{nm}_{c}": b[c] for c in ("trades", "win_pct", "pf", "net", "max_dd", "worst_month", "sharpe")})
            row[f"{nm}_pyramid_trades"] = r["book"][f"{nm}:pyr"]["trades"]
            row[f"{nm}_pyramid_net"] = r["book"][f"{nm}:pyr"]["net"]
            row[f"{nm}_ib_net"] = r["book"][f"{nm}:ib"]["net"]
            row[f"{nm}_eval_pass_pct"] = r["eval"][nm]["pass_pct"]
            row[f"{nm}_eval_sessions_to_pass"] = r["eval"][nm]["sessions_to_pass_median"]
            row[f"{nm}_first_payout_days"] = r["first_payout"][nm]["median_days"]
            row[f"{nm}_evals_to_first_payout"] = r["first_payout"][nm]["avg_evals"]
        row["drive_days_all"] = r["drive_days"]["all"]
        rows.append(row)
    rows.sort(key=lambda x: x["drive_adr"])
    write(os.path.join(out, "sweep_book.csv"), rows)
    lrows = []
    for k in sorted({r["drive_adr"] for r in rows}):
        p = os.path.join(out, f"ladder_k{k:.3f}", "ladder_summary_neighbours.csv")
        if not os.path.exists(p):
            continue
        for r in csv.DictReader(open(p)):
            lrows.append(dict(drive_adr=k, pause="none" if r["scenario"] == "none" else "funded 60-session",
                              **{c: r[c] for c in r if c not in ("scenario", "pick")}))
        rr = list(csv.DictReader(open(os.path.join(out, f"ladder_k{k:.3f}", "ladder_runs_neighbours.csv"))))
        for sc in ("none", PAUSE):
            R = [r for r in rr if r["scenario"] == sc]
            g = lambda c: np.array([float(r[c]) for r in R])  # noqa: E731
            lrows[-2 if sc == "none" else -1].update(
                starts=len(R), all_total36_median=round(float(np.median(g("made_36")))),
                all_total36_p10=round(float(np.percentile(g("made_36"), 10))),
                all_pre_tax36_median=round(float(np.median(g("pre_tax_36")))),
                all_broke_pct=round(100.0 * float(np.mean(g("broke_restarts") > 0)), 1),
                all_restarted_pct=round(100.0 * float(np.mean(g("restarts") > 0)), 1),
                all_first_payout_month_median=round(float(np.median(g("first_payout_month"))), 2))
    if lrows:
        write(os.path.join(out, "sweep_ladder.csv"), lrows)


def noise(out):
    ref = json.load(open(os.path.join(out, "book_k0.050.json")))
    days = np.array(ref["days"])
    base = np.array(ref["book"]["all"]["daily"])
    mo = np.array([str(np.datetime64(int(d), "D"))[:7] for d in days])
    split = int(np.datetime64(SPLIT_DATE).astype(int))
    rng = np.random.default_rng(1)
    rows = []
    for p in sorted(glob.glob(os.path.join(out, "book_k*.json"))):
        r = json.load(open(p))
        x = np.array(r["book"]["all"]["daily"]) - base
        row = dict(drive_adr=r["k"])
        for nm, sel in (("tuning", days < split), ("held_out", days >= split), ("all", days > 0)):
            um = np.unique(mo[sel])
            ms = np.array([x[sel][mo[sel] == u].sum() for u in um])
            bs = np.array([ms[rng.integers(0, len(ms), len(ms))].sum() for _ in range(4000)])
            sd = ms.std(ddof=1)
            row.update({f"{nm}_diff": round(float(x[sel].sum())),
                        f"{nm}_t": round(float(ms.mean() / (sd / np.sqrt(len(ms)))), 2) if sd > 0 else "",
                        f"{nm}_p5": round(float(np.percentile(bs, 5))), f"{nm}_p95": round(float(np.percentile(bs, 95))),
                        f"{nm}_sessions_differ": int((np.abs(x[sel]) > 0.01).sum())})
        rows.append(row)
    write(os.path.join(out, "sweep_vs_005.csv"), rows)


def write(path, rows):
    keys = list(rows[0].keys())
    for r in rows:
        keys += [c for c in r if c not in keys]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "book":
        book(a[1], a[2])
    elif a[0] == "all":
        run_all(a[1], a[2], "--ladder" in a)
    elif a[0] == "noise":
        noise(a[1])
    else:
        table(a[1])
