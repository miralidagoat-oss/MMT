#!/usr/bin/env python3
"""Round 66's checks (PREREG_R66.md).

usage: ONR_OD_K=0.05 python3 -I r66_check.py accounts DATA_DIR R59_DATA_DIR OUT_DIR [ACCOUNTS FIRST STEP]     (the new and corrected types one by one, in plain Python)
       ONR_OD_K=0.05 python3 -I r66_check.py plans DATA_DIR R59_DATA_DIR OUT_DIR HISTORIES FIRST STEP         (every setup of T0 to T5 in plain Python, the months and the closings included)
       ONR_OD_K=0.05 python3 -I r66_check.py same DATA_DIR R59_DATA_DIR OUT_DIR                               (the plan as it is against round 65's published figures)"""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_scale as R  # noqa: E402
import r60_sim as M  # noqa: E402
import r65_check as K  # noqa: E402
import r65_firms as F  # noqa: E402
import r65_sim as A  # noqa: E402
import r66_run as Q  # noqa: E402

V, J = Q.V, Q.J


def accounts(dd, gd, out, B=40, first=0, step=1):
    every, F.TYPES = F.TYPES, {n: F.TYPES[n] for n in Q.NEW}
    K.plain(dd, gd, out, B, first, step)
    F.TYPES = every


def same(dd, gd, out):
    """the plan as it is and its variants against round 65's own files, to the dollar"""
    Q.prepare(dd, gd, out, 2000)
    old = {(r["setup"], r["part"], r["edge"]): r for r in csv.DictReader(open(os.path.join(Q.R65, "plan_copy.csv")))}
    sets = {"the plan as it is": Q.setup([V.LUCID, V.TOPSTEP]), "without a funded account at the start: Lucid": Q.setup([V.LUCID, V.TOPSTEP], start=None)}
    z, n = Q.run_all({(s, p, e): (e, p, x) for s, x in sets.items() for p in V.PARTS for e in V.TWO}), 0
    for (s, p, e), a in z.items():
        for k, v in Q.T3.figures(a).items():
            w = float(old[s, p, V.WORDS[e]][k])
            assert abs(round(v, 4) - w) < 1e-3 or (np.isnan(v) and np.isnan(w)), (s, p, e, k, v, w)
            n += 1
    alone = {(r["start"], r["habit"], r["part"]): r for r in csv.DictReader(open(os.path.join(Q.R65, "plan_alone.csv"))) if r["reading"] == "as stated"}
    firms = set()
    for r in csv.DictReader(open(os.path.join(out, "months.csv"))):
        w = alone.get((r["start"], r["habit"], r["part"]))
        if w and not r["start"].startswith("MyFundedFutures | Rapid |") and r["start"] not in Q.NEW:      # those have other rules or fees since round 65
            firms.add(r["firm"])
            for k in ("average", "typical", "loses", "worst", "best", "year1", "own", "used_up", "never"):
                assert abs(float(r[k]) - float(w[k])) < 1e-3, (r["start"], r["part"], k, r[k], w[k])
                n += 1
    s = f"the plan as it is, and {len(firms)} firms alone, against round 65's files: {n:,} figures, 0 differ (left out, because their rules or fees were corrected: {', '.join(sorted({r['firm'] for r in csv.DictReader(open(os.path.join(out, 'months.csv')))} - firms))})"
    print(s)
    open(os.path.join(out, "check_same.txt"), "w").write(s + "\n")


def cases(out):
    """[(name, firms, start, gone, after, joins)]: every setup of the round"""
    todo = []
    for a in Q.STARTS:                                           # T1
        for b in Q.TOPS:
            for r in (Q.OFFER, Q.NONE_):
                todo.append((f"T1 {a}, then {b}, {r}", [V.LUCID, Q.at_topstep(f"{a}, then {b}", r)], "Lucid", None, None, V.THIRD))
    for r in csv.DictReader(open(os.path.join(out, "first_trusted.csv"))):      # T0
        if r["part"] == "design" and r["edge"] == V.WORDS["full"]:
            l = V.ladder(r["setup"].rsplit(" | ", 1)[0], r["setup"], habit=r["habit"])
            todo.append((f"T0 {r['setup']} {r['habit']}", [l, V.TOPSTEP, dict(V.LUCID, stays=(V.ABOVE,) * 3)], "Lucid", None, None, V.THIRD))
    for a in ("Topstep | static (Labs) | 25K", "Topstep | static (Labs) | 100K", "Topstep | monthly, daily limit | 50K"):
        todo.append((f"T0 {a}", [dict(V.TOPSTEP, levels=(a, *V.TOPSTEP["levels"][1:])), V.LUCID], "Lucid", None, None, V.THIRD))
    top = Q.chosen(out, Q.NONE_)
    for p in Q.firm_plans(Q.TRUSTED + Q.SECOND):                 # T2
        for h in V.habits(p):
            for cash in (15000.0, 30000.0):
                for how, after in (({}, None), ({}, 10), (dict(change=(("noon", 1.0),)), None) if not F.TYPES[V.sizes(p)[0]].get("orb") else ({}, 5)):
                    todo.append((f"T2 {p} {h} {cash:.0f} {how} {after}", [V.LUCID, top, dict(V.ladder(p, habit=h, **how), stays=(cash,) * 3, after=after)], "Lucid", None, after, (14 * 30.44, cash)))
    for r in csv.DictReader(open(os.path.join(out, "months.csv"))):      # T3
        if r["part"] == "design":
            p, f = r["start"].rsplit(" | ", 1)[0], {V.LUCID["levels"][0]: V.LUCID, V.TOPSTEP["levels"][0]: V.TOPSTEP}
            l = f[r["start"]] if r["start"] in f and r["habit"] == "soon" else V.ladder(p, r["start"], habit=r["habit"])
            todo.append((f"T3 {r['start']} {r['habit']}", [l], None, None, None, V.THIRD))
    for n, (f, more) in dict(Q.plans66(out), **{"Lucid alone": ([V.LUCID], {})}).items():      # T4 and T5
        f = [dict(z, after=more["after"]) if i == 2 and "after" in more else z for i, z in enumerate(f)]
        for i in range(2 if len(f) == 2 else 1):
            for k in (None, 63, 126, 252, 504) if len(f) < 3 else (None,):
                todo += [(f"T4 {n} {i} {k}", f, "Lucid", None if k is None else (k, i), more.get("after"), more.get("join", V.THIRD))] * 2
    return todo


SLOTS = {"funded": 16, "second joins": 11, "third joins": 12, (0, 0): 4, (1, 0): 5, (0, 1): 6, (1, 1): 7, (2, 0): 8, (2, 1): 9, **{m: 17 + i for i, m in enumerate(Q.MARKS)}}


def plans(dd, gd, out, n, first=0, step=1):
    """every setup of the round on some histories of both halves and both edges against the fast version: money, own money, payouts and fees of every month, and the day of every step"""
    Q.prepare(dd, gd, out, 60)
    run, rng = J["run66"], np.random.default_rng(6660 + first)
    todo = cases(out)[first::step]
    bad, cells, lines, seen = 0, 0, [], dict.fromkeys(SLOTS, 0)
    over = gone = 0
    for name, firms, start, vanish, after, joins in todo:
        T, LV, ST, FP, prm = Q.setup(firms, start=start, gone=vanish, after=after, join=joins)
        rows = []
        for i, z in enumerate(firms):
            own = [(T[j], T[int(T[j, A.STAGE2])] if T[j, A.STAGE2] > 0 else None) for j in LV[i, :, 0]]
            rows.append([(a, b, F.TYPES[x].get("permonth", 1e18), F.TYPES[x].get("fee2", 1)) for (a, b), x in zip(own, z["levels"])])
        for part in R.PARTS:
            e = V.TWO[int(rng.integers(2))]
            X = J[e]
            for i in rng.choice(60, n, replace=False):
                rec, sp, when, diary = J[part][i], np.zeros(R.N36), np.full(Q.NW, -1.0), {}
                r, tab, _ = run(X.tup(), T, rec, X.day, X.mon, 0, R.N36, LV, ST, FP, prm, X.slip, X.comm, M.MONTH_DAYS, sp, when)
                houses = [K.House(z, z.get("stays", V.STAYS), q) for z, q in zip(firms, rows)]
                t, fd = K.plain_business(X, houses, "Lucid | Flex | 25K" if start else None, rec, vanish=vanish, joins=joins, diary=diary, marks=Q.MARKS)
                days = {k: (when[s] if when[s] >= 0 else None) for k, s in SLOTS.items()}
                cells += 36 * 4 + 1 + len(SLOTS)
                over, gone = over + houses[-1].over, gone + (vanish is not None)
                for k in SLOTS:
                    seen[k] += k in diary
                if not (np.allclose(tab[:, :4], t, atol=0.01, equal_nan=True) and (r[8] < 0 if fd is None else r[8] == fd) and all(diary.get(k) == v for k, v in days.items())):
                    bad += 1
                    w = np.argwhere(~np.isclose(tab[:, :4], t, atol=0.01, equal_nan=True))
                    lines.append(f"DIFF {name} {part} {e} {i}: first at month {w[0][0] + 1 if len(w) else '-'}: {tab[w[0][0], :4] if len(w) else ''} against {t[w[0][0]] if len(w) else ''}, first payout {r[8]} / {fd}; "
                                 f"days {({k: (diary.get(k), v) for k, v in days.items() if diary.get(k) != v})}")
    s = (f"the business in plain Python against the fast version, round 66, setups {first}::{step}: {len(todo)} setups, {2 * n * len(todo):,} histories of 36 months, {cells:,} figures, {bad} histories differ "
         f"(steps seen: {', '.join(f'{k} {v}' for k, v in seen.items())}; a third firm called up for good {over}; a firm gone {gone})")
    print(s, *lines[:12], sep="\n", flush=True)
    open(os.path.join(out, f"check_plans_{first}.txt"), "w").write(s + "\n")
    assert not bad


if __name__ == "__main__":
    assert E.OD_K == 0.05
    x = [int(v) for v in sys.argv[5:]]
    dict(accounts=accounts, plans=plans, same=same)[sys.argv[1]](*sys.argv[2:5], *x)
