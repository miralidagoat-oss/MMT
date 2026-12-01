#!/usr/bin/env python3
"""Pauses, looked at more closely (asked Dec 1 2026, night), at the opening drive 0.05.

usage: ONR_OD_K=0.05 python3 -I pauses.py book   FUT_DATA_DIR OUT_DIR
       ONR_OD_K=0.05 python3 -I pauses.py ladder FUT_DATA_DIR OUT_DIR [REGEX]   (after book: reads OUT_DIR/pauses.json;
       REGEX runs only the matching rules and writes *_neighbours.csv)
       ONR_OD_K=0.05 python3 -I pauses.py payouts FUT_DATA_DIR OUT_DIR   (the pick vs none at 30% and 38% tax: payout
       rate, broke rate, each year's median before and after tax; writes payout_runs.csv and payout_summary.csv)
       ONR_OD_K=0.05 python3 -I pauses.py pocket FUT_DATA_DIR OUT_DIR    (your pocket until the first payout only vs
       until the business has $2,000, with and without the pick; writes pocket_runs.csv and pocket_summary.csv)
       ONR_OD_K=0.05 python3 -I pauses.py recent FUT_DATA_DIR OUT_DIR    (starts from Jan 2023 on only, before tax;
       writes recent_runs.csv and recent_summary.csv)
       ONR_OD_K=0.05 python3 -I pauses.py robust FUT_DATA_DIR OUT_DIR    (the 60-session pause against versions that
       lean less on one number, every start Dec 2019 - Nov 2026; writes robust_runs.csv and robust_summary.csv)

The signal. vol_filters.py's one-account book (one Lucid 50K funded account, the indicator's own trades) keeps being
tracked on paper every session; a trigger reads only paper results before the session:
  roll N T          paused while the paper P&L of the last N sessions is below T
  roll N T fast     paused from the day the last N sessions fall below T until the first paper winning day
  streak K          after K paper losing days in a row, paused until the first paper winning day
  peak X            paused from X below the paper peak until back within X / 2
What a pause does (ladder: friend_ladder8.py "his order", 30% tax, 205 starts):
  all stop          no account trades (evaluations and funded)
  funded stop       funded accounts don't trade; evaluations keep going
  funded half       funded accounts trade half size (round(350 / ADR) MNQ in place of 700, at least 1); evaluations
                    keep going
  before 50K        the same, only while Lucid is still at the 25K stage (where the 3 broke starts ran out)
Pick: among rules that keep the 2019-2022 starts' 3-year median within 10% of no pause, the one with the smallest
typical worst drop of the business's cash on those starts; the 2023 starts (held out) are reported as they come.
Worst drop = the largest fall of the business's spare cash (after tax, after eval costs) from its high; worst month =
the largest one-month fall. Writes book_pauses.csv, pauses.json, ladder_runs.csv, ladder_summary.csv.
"""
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
import vol_filters as VF  # noqa: E402

SPLIT = VF.SPLIT


def triggers():
    t = {"roll 60 0": ("roll", 60, 0.0, False)}
    for n in (40, 60, 80):   # the neighbours of the 60-session rule (asked after the first ladder pass)
        for th in (0.0, -1000.0, -2000.0):
            if (n, th) != (60, 0.0):
                t[f"roll {n} {th:.0f}"] = ("roll", n, th, False)
    for n in (10, 20):
        for th in (-1000.0, -2000.0, -3000.0):
            t[f"roll {n} {th:.0f}"] = ("roll", n, th, False)
        for th in (-1000.0, -2000.0):
            t[f"roll {n} {th:.0f} fast"] = ("roll", n, th, True)
    for k in (3, 4, 5):
        t[f"streak {k}"] = ("streak", k)
    for x in (4000.0, 6000.0):
        t[f"peak {x:.0f}"] = ("peak", x)
    return t


ROBUST = {   # versions of the 60-session rule that lean less on one number (asked Dec 1 2026, night)
    "vote 40/60/80": ("multi", "vote"), "any of 40/60/80": ("multi", "any"), "all of 40/60/80": ("multi", "all"),
    "average of 40/60/80": ("multi", "avg"),
    "60, restart above $1,000": ("hyst", 1000.0, 1), "60, restart above $2,000": ("hyst", 2000.0, 1),
    "60, restart after 5 sessions above $0": ("hyst", 0.0, 5), "60, restart after 10 sessions above $0": ("hyst", 0.0, 10)}


def robust_mask(paper, rule):
    n = len(paper)
    cs = np.concatenate([[0.0], np.cumsum(paper)])
    r = {w: np.array([cs[i] - cs[i - w] if i >= w else np.nan for i in range(n)]) for w in (40, 60, 80)}
    m = np.zeros(n, bool)
    if rule[0] == "multi":
        with np.errstate(invalid="ignore"):
            below = np.array([r[w] < 0 for w in (40, 60, 80)])
            if rule[1] == "vote":
                m = below.sum(0) >= 2
            elif rule[1] == "any":
                m = below.any(0)
            elif rule[1] == "all":
                m = below.all(0)
            else:
                m = (r[40] / 40 + r[60] / 60 + r[80] / 80) / 3 < 0
        return m & ~np.isnan(r[80])
    _, up, wait = rule
    on, ok = False, 0
    for i in range(n):
        x = r[60][i]
        if np.isnan(x):
            continue
        if not on and x < 0:
            on, ok = True, 0
        elif on:
            ok = ok + 1 if x >= up else 0
            if ok >= wait:
                on = False
        m[i] = on
    return m


def mask(paper, has, rule):
    n = len(paper)
    m = np.zeros(n, bool)
    if rule[0] == "peak":
        return VF.pause_mask(paper, "peak", rule[1])
    if rule[0] == "roll":
        _, nn, th, fast = rule
        cs = np.concatenate([[0.0], np.cumsum(paper)])
        on = False
        for i in range(n):
            low = i >= nn and cs[i] - cs[i - nn] < th
            if not fast:
                m[i] = low
                continue
            if not on and low:
                on = True
            m[i] = on
            if on and has[i] and paper[i] > 0:   # the first paper winning day ends it (from the next session)
                on = False
        return m
    k = rule[1]
    run, on = 0, False
    for i in range(n):
        m[i] = on
        if has[i] and paper[i] != 0:
            if paper[i] < 0:
                run += 1
                if run >= k:
                    on = True
            else:
                run = 0
                on = False
    return m


def book(fd, out):
    import report50k as R
    S = R.build(fd)
    days = S.days[int(np.searchsorted(S.days, np.datetime64("2019-12-20").astype(int))):]
    by = {}
    for d, _, _, v in R.book(days):
        by[d] = by.get(d, 0.0) + v
    paper = np.array([by.get(int(d), 0.0) for d in days])
    has = np.array([int(d) in by for d in days])
    tune = days < SPLIT
    rows, dump = [], {}
    for name, rule in [("none", None)] + list(triggers().items()) + list(ROBUST.items()):
        m = (np.zeros(len(days), bool) if rule is None else
             robust_mask(paper, rule) if name in ROBUST else mask(paper, has, rule))
        dump[name] = [int(d) for d, x in zip(days, m) if x]
        for how, live in (("stop", np.where(m, 0.0, paper)), ("half", np.where(m, 0.5 * paper, paper))):
            if rule is None and how == "half":
                continue
            row = dict(trigger=name, pause=how)
            for part, sel in (("tuning", tune), ("held out", ~tune)):
                for k, x in VF.metrics(live[sel], days[sel], (has & ~m)[sel] if how == "stop" else has[sel]).items():
                    row[f"{part}: {k}"] = x
            rows.append(row)
    os.makedirs(out, exist_ok=True)
    VF.FLW(os.path.join(out, "book_pauses.csv"), rows)
    with open(os.path.join(out, "pauses.json"), "w") as f:
        json.dump(dump, f)
    for r in rows:
        print(r["trigger"], r["pause"], [r[k] for k in ("tuning: net", "tuning: max_dd", "held out: net", "held out: max_dd",
                                                        "held out: worst_month", "held out: kept_pct")])


# ---------------------------------------------------------------------------------------------------------- ladder
CTX = dict(days=frozenset(), who="all", how="stop", on=True)


def _wrap(cls, kind):
    step = cls.step

    def wrapped(self, d):
        if not CTX["on"] or int(d) not in CTX["days"] or (kind == "eval" and CTX["who"] == "funded"):
            return step(self, d)
        if CTX["how"] == "half":   # funded only (evaluations keep their own sizing)
            ref = self.adr_ref
            self.adr_ref = None if ref is None else ref / 2.0
            try:
                return step(self, d)
            finally:
                self.adr_ref = ref
        r = self.S.S[d]
        a = r["adr"]
        r["adr"] = np.nan
        try:
            return step(self, d)
        finally:
            r["adr"] = a
    cls.step = wrapped


def ladder_setup():
    import friend_ladder8 as FL8
    from account import EvalAccount, FundedAccount
    _wrap(FundedAccount, "funded")
    _wrap(EvalAccount, "eval")
    FL8.CTX = CTX
    src = inspect.getsource(FL8.run).replace("def run(args):", "def run_pz(args):")
    for old, new in (
            ("    P = SCEN[name]\n", "    P = SCEN[name]\n    sp, sm, allf = [], [], []\n    lvl_pre = {}\n"),
            ("        for x in LEVELS:\n            if lvl[x] is None and spare >= x:\n",
             "        for x in LEVELS:\n            if x not in lvl_pre and spare + tax_cum >= x:\n                lvl_pre[x] = mo_of(k)\n"
             "            if lvl[x] is None and spare >= x:\n"),
            ("                p.funded.append(FundedAccount(S, **CFG[c][\"fk\"]))\n",
             "                p.funded.append(FundedAccount(S, **CFG[c][\"fk\"]))\n"
             "                allf.append(p.funded[-1])\n                p.funded[-1].pz = [0, 0, False]\n"),
            ("                evn, amt = fa.step(d)\n",
             "                evn, amt = fa.step(d)\n                fa.pz[0] += 1\n                fa.pz[1] += amt > 0\n"
             "                fa.pz[2] = evn is not None\n"),
            ("        d, m = S.days[k], FL.month(S, k)\n",
             "        d, m = S.days[k], FL.month(S, k)\n        CTX['on'] = (not P.get('pre50')) or size['lu'] == 25\n"),
            ("        if st[\"own\"]:\n            continue\n",
             "        sp.append(spare)\n        sm.append(m)\n        if st[\"own\"]:\n            continue\n"),
            ("            if not latch and spare >= 2000.0:", "            if not latch and spare >= P.get('latch', 2000.0):"),
            ("            return (\"pocket\", FIRM[\"lu\"][25]) if size[f] == 25 or not latch else None",
             "            return (\"pocket\", FIRM[\"lu\"][25]) if (size[f] == 25 and P.get('gap', True)) or not latch else None"),
            ("    row = dict(scenario=name,",
             "    a = np.array(sp)\n    mo_end = {}\n    for x, mm in zip(a, sm):\n        mo_end[mm] = x\n"
             "    me = np.array(list(mo_end.values()))\n"
             "    row = dict(worst_drop=round(float(np.max(np.maximum.accumulate(a) - a))),"
             " worst_month=round(float(np.min(np.diff(np.concatenate([[0.0], me]))))),"
             " funded_n=len(allf), funded_closed=sum(x.pz[2] for x in allf),"
             " funded_closed_paid=sum(x.pz[2] and x.pz[1] > 0 for x in allf), funded_paid=sum(x.pz[1] > 0 for x in allf),"
             " payouts=sum(x.pz[1] for x in allf), funded_sessions=sum(x.pz[0] for x in allf),"
             " months_run=mo_of(k_end - 1), **{f'pre_tax_{x / 1000:.0f}k_month': lvl_pre.get(x, '') for x in LEVELS}, scenario=name,")):
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    exec(src, FL8.__dict__)
    return FL8


def run_job(args):
    name, k0 = args
    FL8 = sys.modules["friend_ladder8"]
    P = FL8.SCEN[name]
    CTX.update(days=P.get("days", frozenset()), who=P.get("who", "all"), how=P.get("how", "stop"), on=True)
    return FL8.run_pz(args)


FAMILIES = (("all stop", dict(who="all", how="stop")), ("funded stop", dict(who="funded", how="stop")),
            ("funded half", dict(who="funded", how="half")), ("all stop, before 50K", dict(who="all", how="stop", pre50=True)),
            ("funded stop, before 50K", dict(who="funded", how="stop", pre50=True)))


def ladder(fd, out, only=None):
    FL8 = ladder_setup()
    PS = FL8.PS
    PS._init("fut", fd)
    S = PS._S["S"]
    P = json.load(open(os.path.join(out, "pauses.json")))
    base = dict(tf=None, tax=0.30, wd=None)
    SC = {"none": dict(base)}
    for fam, kw in FAMILIES:
        for t in triggers():
            SC[f"{fam} | {t}"] = dict(base, days=frozenset(P[t]), **kw)
    if only:   # a regular expression on the scenario names (results go to *_<tag>.csv)
        import re
        SC = {n: v for n, v in SC.items() if n == "none" or re.search(only, n)}
    FL8.SCEN.clear()
    FL8.SCEN.update(SC)
    ks = PS.starts(S, PS.FUT_FIRST, "2023-11", every=5)
    jobs = [(n, k) for n in SC for k in ks]
    with get_context("fork").Pool(4) as p:
        rows = p.map(run_job, jobs, chunksize=4)
    tag = "_neighbours" if only else ""
    VF.FLW(os.path.join(out, f"ladder_runs{tag}.csv"), rows)
    named = ("2022-12-13", "2023-04-13", "2023-05-11")
    summ = []
    for n in SC:
        R = [r for r in rows if r["scenario"] == n]
        row = dict(scenario=n)
        for part, sel in (("tuning", lambda r: r["start"] < "2022-12-01"), ("held out", lambda r: r["start"] >= "2022-12-01")):
            Rp = [r for r in R if sel(r)]
            g = lambda c: np.array([float(r[c]) for r in Rp])  # noqa: E731
            row.update({f"{part}: total36_median": round(float(np.median(g("made_36")))),
                        f"{part}: total36_p10": round(float(np.percentile(g("made_36"), 10))),
                        f"{part}: y1_median": round(float(np.median(g("made_12")))),
                        f"{part}: broke_pct": round(100.0 * float(np.mean([r["broke_restarts"] > 0 for r in Rp])), 1),
                        f"{part}: worst_drop_median": round(float(np.median(g("worst_drop")))),
                        f"{part}: worst_drop_p90": round(float(np.percentile(g("worst_drop"), 90))),
                        f"{part}: worst_month_median": round(float(np.median(g("worst_month")))),
                        f"{part}: worst_month_p10": round(float(np.percentile(g("worst_month"), 10))),
                        f"{part}: pocket_median": round(float(np.median(g("own_money"))))})
        row["named 3 starts (broke restarts)"] = " ".join(f"{r['start']}:{r['broke_restarts']}" for r in R if r["start"] in named)
        summ.append(row)
    b = summ[0]
    ok = [r for r in summ if r["tuning: total36_median"] >= 0.9 * b["tuning: total36_median"]]
    pick = min(ok, key=lambda r: (r["tuning: worst_drop_median"], -r["tuning: total36_median"]))
    for r in summ:
        r["pick"] = "pick" if r is pick else ""
    VF.FLW(os.path.join(out, f"ladder_summary{tag}.csv"), summ)
    for r in summ:
        print(r, flush=True)


def payouts(fd, out):
    """Payout rate, broke rate and each year's median, with and without the pick (asked Dec 1 2026, night)."""
    FL8 = ladder_setup()
    PS = FL8.PS
    PS._init("fut", fd)
    S = PS._S["S"]
    P = json.load(open(os.path.join(out, "pauses.json")))
    SC = {}
    for tax in (0.30, 0.38):
        SC[f"none, tax {tax:.0%}"] = dict(tf=None, tax=tax, wd=None)
        SC[f"funded pause 60 sessions $0, tax {tax:.0%}"] = dict(tf=None, tax=tax, wd=None, days=frozenset(P["roll 60 0"]),
                                                              who="funded", how="stop")
    FL8.SCEN.clear()
    FL8.SCEN.update(SC)
    ks = PS.starts(S, PS.FUT_FIRST, "2023-11", every=5)
    with get_context("fork").Pool(4) as p:
        rows = p.map(run_job, [(n, k) for n in SC for k in ks], chunksize=4)
    VF.FLW(os.path.join(out, "payout_runs.csv"), rows)
    summ = []
    for n in SC:
        for part, sel in (("all starts", lambda r: True), ("2023 starts", lambda r: r["start"] >= "2022-12-01")):
            R = [r for r in rows if r["scenario"] == n and sel(r)]
            g = lambda c: np.array([float(r[c]) for r in R])  # noqa: E731
            row = dict(scenario=n, starts=part, n=len(R),
                       broke_pct=round(100.0 * float(np.mean([r["broke_restarts"] > 0 for r in R])), 1),
                       funded_closed_paid_pct=round(100.0 * g("funded_closed_paid").sum() / g("funded_closed").sum(), 1),
                       funded_paid_pct=round(100.0 * g("funded_paid").sum() / g("funded_n").sum(), 1),
                       payouts_per_funded=round(g("payouts").sum() / g("funded_n").sum(), 2),
                       payouts_per_funded_month=round(g("payouts").sum() / (g("funded_sessions").sum() / 21.0), 2),
                       payouts_per_month_median=round(float(np.median(g("payouts") / 36.0)), 1))
            for key, lab in (("pre_tax", "before tax"), ("made", "after tax")):
                for i in (1, 2, 3):
                    v = g(f"{key}_{12 * i}") - (g(f"{key}_{12 * (i - 1)}") if i > 1 else 0)
                    row[f"y{i} {lab}"] = round(float(np.median(v)))
                row[f"3 years {lab}"] = round(float(np.median(g(f"{key}_36"))))
                row[f"3 years {lab}, weakest tenth"] = round(float(np.percentile(g(f"{key}_36"), 10)))
            summ.append(row)
            print(row, flush=True)
    VF.FLW(os.path.join(out, "payout_summary.csv"), summ)


def pocket(fd, out):
    """Your pocket until the first payout only (then the payouts fund everything) vs until the business has $2,000,
    with and without the pick (asked Dec 1 2026, night). 30% tax."""
    FL8 = ladder_setup()
    PS = FL8.PS
    PS._init("fut", fd)
    S = PS._S["S"]
    P = json.load(open(os.path.join(out, "pauses.json")))
    pz = dict(days=frozenset(P["roll 60 0"]), who="funded", how="stop")
    b = dict(tf=None, tax=0.30, wd=None)
    SC = {"pocket until $2,000": dict(b), "pocket until $2,000, pause": dict(b, **pz),
          "pocket until the first payout": dict(b, latch=0.0, gap=False),
          "pocket until the first payout, pause": dict(b, latch=0.0, gap=False, **pz)}
    FL8.SCEN.clear()
    FL8.SCEN.update(SC)
    ks = PS.starts(S, PS.FUT_FIRST, "2023-11", every=5)
    with get_context("fork").Pool(4) as p:
        rows = p.map(run_job, [(n, k) for n in SC for k in ks], chunksize=4)
    VF.FLW(os.path.join(out, "pocket_runs.csv"), rows)
    summ = []
    for n in SC:
        for part, sel in (("all starts", lambda r: True), ("2023 starts", lambda r: r["start"] >= "2022-12-01")):
            R = [r for r in rows if r["scenario"] == n and sel(r)]
            g = lambda c: np.array([float(r[c]) for r in R])  # noqa: E731
            row = dict(scenario=n, starts=part, n=len(R),
                       broke_pct=round(100.0 * float(np.mean([r["broke_restarts"] > 0 for r in R])), 1),
                       restarted_pct=round(100.0 * float(np.mean([r["restarts"] > 0 for r in R])), 1),
                       pocket_median=round(float(np.median(g("own_money")))),
                       pocket_p90=round(float(np.percentile(g("own_money"), 90))), pocket_max=round(float(g("own_money").max())),
                       first_payout_month_median=round(float(np.median(g("first_payout_month"))), 1),
                       total36_median=round(float(np.median(g("made_36")))),
                       total36_p10=round(float(np.percentile(g("made_36"), 10))))
            summ.append(row)
            print(row, flush=True)
    VF.FLW(os.path.join(out, "pocket_summary.csv"), summ)


def recent(fd, out):
    """Only the starts from Jan 2023 on (asked Dec 1 2026, night), before tax: the pick against no pause, pocket until
    $2,000, 30% tax for the cash rules. A start's year i counts only if the data covers it (12 x i months)."""
    FL8 = ladder_setup()
    PS = FL8.PS
    PS._init("fut", fd)
    S = PS._S["S"]
    P = json.load(open(os.path.join(out, "pauses.json")))
    b = dict(tf=None, tax=0.30, wd=None)
    SC = {"no pause": dict(b), "funded pause 60 sessions $0": dict(b, days=frozenset(P["roll 60 0"]), who="funded", how="stop")}
    FL8.SCEN.clear()
    FL8.SCEN.update(SC)
    ks = PS.starts(S, "2023-01", "2026-11", every=5)
    with get_context("fork").Pool(4) as p:
        rows = p.map(run_job, [(n, k) for n in SC for k in ks], chunksize=4)
    VF.FLW(os.path.join(out, "recent_runs.csv"), rows)
    summ = []
    for n in SC:
        R = [r for r in rows if r["scenario"] == n]
        row = dict(scenario=n, starts=len(R), first_start=R[0]["start"], last_start=R[-1]["start"])
        for i in (1, 2, 3):
            Ri = [r for r in R if float(r["months_run"]) >= 12 * i - 0.5]
            v = np.array([float(r[f"pre_tax_{12 * i}"]) - (float(r[f"pre_tax_{12 * (i - 1)}"]) if i > 1 else 0.0) for r in Ri])
            row.update({f"y{i} starts": len(Ri), f"y{i} before tax, median": round(float(np.median(v))),
                        f"y{i} before tax, weakest tenth": round(float(np.percentile(v, 10)))})
            if i == 1:
                row["y1 under $1,000 before tax, pct"] = round(100.0 * float(np.mean(v < 1000)), 1)
                row["y1 under $5,000 before tax, pct"] = round(100.0 * float(np.mean(v < 5000)), 1)
        R3 = [r for r in R if float(r["months_run"]) >= 35.5]
        v = np.array([float(r["pre_tax_36"]) for r in R3])
        row.update({"3 years before tax, median": round(float(np.median(v))),
                    "3 years before tax, weakest tenth": round(float(np.percentile(v, 10)))})
        R1 = [r for r in R if float(r["months_run"]) >= 11.5]
        row["broke pct (starts with a full year 1)"] = round(100.0 * float(np.mean([r["broke_restarts"] > 0 for r in R1])), 1)
        row["broke pct (all starts, to Nov 2026)"] = round(100.0 * float(np.mean([r["broke_restarts"] > 0 for r in R])), 1)
        g = lambda c, X: np.array([float(r[c]) for r in X])  # noqa: E731
        row["funded reaching a payout pct"] = round(100.0 * g("funded_paid", R).sum() / g("funded_n", R).sum(), 1)
        row["payouts per funded account"] = round(g("payouts", R).sum() / g("funded_n", R).sum(), 2)
        for x in (15, 30, 50, 100):
            m = [float(r[f"pre_tax_{x}k_month"]) for r in R3 if r[f"pre_tax_{x}k_month"] != ""]
            row[f"${x}k before tax: month, median"] = round(float(np.median(m)), 1) if m else ""
            row[f"${x}k before tax: month, 1 in 10 later than"] = round(float(np.percentile(m, 90)), 1) if m else ""
            row[f"${x}k before tax: reached within 3 years pct"] = round(100.0 * len(m) / len(R3), 1)
        summ.append(row)
        print(row, flush=True)
    VF.FLW(os.path.join(out, "recent_summary.csv"), summ)


def robust(fd, out):
    """The plain 60-session funded pause against the ROBUST versions, before tax, on every start Dec 2019 - Nov 2026:
    2019-2022 starts (before Dec 2022, full 3 years) and 2023-2026 starts (Jan 2023 on, a year counted only where the
    data covers it), judged separately."""
    FL8 = ladder_setup()
    PS = FL8.PS
    PS._init("fut", fd)
    S = PS._S["S"]
    P = json.load(open(os.path.join(out, "pauses.json")))
    b = dict(tf=None, tax=0.30, wd=None)
    pz = dict(who="funded", how="stop")
    SC = {"no pause": dict(b), "60 sessions below $0 (the pick)": dict(b, days=frozenset(P["roll 60 0"]), **pz)}
    for n in ROBUST:
        SC[n] = dict(b, days=frozenset(P[n]), **pz)
    FL8.SCEN.clear()
    FL8.SCEN.update(SC)
    ks = PS.starts(S, PS.FUT_FIRST, "2026-11", every=5)
    with get_context("fork").Pool(4) as p:
        rows = p.map(run_job, [(n, k) for n in SC for k in ks], chunksize=4)
    VF.FLW(os.path.join(out, "robust_runs.csv"), rows)
    summ = []
    for n in SC:
        row = dict(scenario=n, paused_pct=round(100.0 * len(SC[n].get("days", ())) / len(S.days), 1))
        for part, sel in (("2019-2022", lambda r: r["start"] < "2022-12-01"), ("2023-2026", lambda r: r["start"] >= "2023-01-01")):
            R = [r for r in rows if r["scenario"] == n and sel(r)]
            R1 = [r for r in R if float(r["months_run"]) >= 11.5]
            R3 = [r for r in R if float(r["months_run"]) >= 35.5]
            y1 = np.array([float(r["pre_tax_12"]) for r in R1])
            t3 = np.array([float(r["pre_tax_36"]) for r in R3])
            row.update({f"{part}: starts with year 1 / 3 years": f"{len(R1)} / {len(R3)}",
                        f"{part}: broke pct": round(100.0 * float(np.mean([r["broke_restarts"] > 0 for r in R1])), 1),
                        f"{part}: year 1 median": round(float(np.median(y1))),
                        f"{part}: year 1 weakest tenth": round(float(np.percentile(y1, 10))),
                        f"{part}: 3 years median": round(float(np.median(t3))),
                        f"{part}: 3 years weakest tenth": round(float(np.percentile(t3, 10))),
                        f"{part}: worst drop median": round(float(np.median([float(r["worst_drop"]) for r in R3])))})
        row["broke starts"] = " ".join(r["start"] for r in rows if r["scenario"] == n and r["broke_restarts"] > 0)
        summ.append(row)
        print(row, flush=True)
    VF.FLW(os.path.join(out, "robust_summary.csv"), summ)


if __name__ == "__main__":
    if MODE == "book":
        book(sys.argv[2], sys.argv[3])
    elif MODE == "robust":
        robust(sys.argv[2], sys.argv[3])
    elif MODE == "recent":
        recent(sys.argv[2], sys.argv[3])
    elif MODE == "pocket":
        pocket(sys.argv[2], sys.argv[3])
    elif MODE == "payouts":
        payouts(sys.argv[2], sys.argv[3])
    elif MODE == "ladder":
        ladder(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
    else:
        sys.exit(__doc__)
