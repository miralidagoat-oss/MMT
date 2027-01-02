#!/usr/bin/env python3
"""Rounds 72 and 73 a second time in plain Python: the volatility groups, the wars and the rest in wild markets.

Every day is played again order by order with the older checking engines (r69_check.py for the normal plan, r71_check.py for BUSY DAY), VXN, VIX and the risk index are read again from their files with csv and bisect, and every average, sum and count is made with plain loops and looked up in the
printed reports. The years with a rest are kept in a loop of their own.

usage: ONR_OD_K=0.05 python3 -I r72_check.py days R59_DATA_DIR VOL_DIR GPR_CSV WORK_DIR PART/PARTS          WORK_DIR: days_raw.npz of r72_wild.py
       ONR_OD_K=0.05 python3 -I r72_check.py groups R59_DATA_DIR VOL_DIR GPR_CSV WORK_DIR                    after all parts of days; needs days.txt and wars.txt
       ONR_OD_K=0.05 python3 -I r72_check.py years R59_DATA_DIR VOL_DIR GPR_CSV WORK_DIR PART/PARTS [HISTORIES]          or: real, years in the real order of the days"""
import bisect
import csv
import json
import math
import os
import sys
from datetime import date, datetime, timedelta

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r68_simple as R  # noqa: E402
import r69_check as A  # noqa: E402
import r69_closer as C  # noqa: E402
import r71_check as K  # noqa: E402
import r71_free as F  # noqa: E402

EPOCH = date(1970, 1, 1)
PARTS = {"2011-13": ("2011-03-01", "2013-12-31"), "2014-19": ("2014-01-01", "2019-11-29"), **F.HALVES}


def table(path, when, what, form):
    with open(path, newline="") as f:
        z = sorted((datetime.strptime(r[when], form).date(), float(r[what])) for r in csv.DictReader(f))
    return [a for a, _ in z], [b for _, b in z]


def before(t, d):
    return t[1][bisect.bisect_left(t[0], d) - 1]


def limits(v):
    """the four values that cut a list into five equal groups, between two neighbours in proportion"""
    s, out = sorted(v), []
    for q in (0.2, 0.4, 0.6, 0.8):
        x = q * (len(s) - 1)
        i = int(x)
        out.append(s[i] + (x - i) * (s[i + 1] - s[i]))
    return out


def one_day(W, S, k):
    """a fresh funded account's day and a fresh evaluation's trade, both plans"""
    s, a, e = A.Session(S, W.D, k), A.Funded(), A.Evaluation()
    assert a.day(s, 0.0, True, 50.0, 19.0) == (False, 0.0) and e.day(s, 0.0) is None
    n = K.units(s.R)
    day, _ = K.funded("BUSY DAY", W.day(k), s.R, s.move, 600.0 / n, 1.0, False)
    z = dict(money=0.0, peak=0.0, best=0.0, paid=0)
    assert K.evaluation_day(W, k, z, 1.0) == "open"
    return a.p, n * day, e.p, z["money"], n, s.R


def days(gd, work, part):
    q, parts = map(int, part.split("/"))
    W, S, z = K.World(gd), C.sessions(gd, 1), np.load(os.path.join(work, "days_raw.npz"))
    place, bad, out = {int(d): i for i, d in enumerate(W.D.day)}, 0, {}
    for i in range(q, len(z["day"]), parts):
        x = one_day(W, S, place[int(z["day"][i])])
        for got, key in zip(x, ("usd_normal", "usd_BUSY", "ev_normal", "ev_BUSY")):
            if abs(got - z[key][i]) > 1e-6:
                bad += 1
                if bad < 4:
                    print("DIFF", EPOCH + timedelta(days=int(z["day"][i])), key, got, z[key][i])
        out[int(z["day"][i])] = x
    with open(os.path.join(work, f"days_{q}.json"), "w") as f:
        json.dump(out, f)
    print(f"part {part}: {len(out)} days order by order, four results each, {bad} differ")


def groups(vd, gcsv, work):
    x = {}
    for q in range(99):
        p = os.path.join(work, f"days_{q}.json")
        if not os.path.exists(p):
            break
        x.update({int(k): v for k, v in json.load(open(p)).items()})
    d = sorted(x)
    day = [EPOCH + timedelta(days=k) for k in d]
    vxn, vix = (table(os.path.join(vd, k + "_History.csv"), "DATE", "CLOSE", "%m/%d/%Y") for k in ("VXN", "VIX"))
    gp = table(gcsv, "day", "ma7", "%Y%m%d")
    col = {"normal plan": (0, 2), "BUSY DAY": (1, 3)}
    text, seen, bad = open(os.path.join(work, "days.txt")).read(), 0, []

    def look(lines, want, where):
        nonlocal seen
        seen += 1
        if not any(want in l for l in lines):
            bad.append((where, want))
    sections = text.split("\nby ")
    for sec, t, cut, names in ((1, vxn, None, ("calmest fifth", "2nd", "3rd", "4th", "wildest fifth")), (2, vix, (15.0, 20.0, 30.0), ("VIX under 15", "15 to 20", "20 to 30", "30 and more")), (3, gp, None, ("least war news", "2nd", "3rd", "4th", "most war news"))):
        v = [before(t, a) for a in day]
        c = cut or limits(v)
        g = [sum(a >= b for b in c) for a in v]
        for w, (f, e) in col.items():
            lines = [l for l in sections[sec].split(f"  {w}: a fresh funded")[1].split("\n  ")[1:] if l.startswith("  ")][:8]
            for i, nm in enumerate(names):
                r = [x[k] for k, j in zip(d, g) if j == i]
                size = [z[f] / (z[4] * 2.0 * z[5]) for z in r]
                ev = [z[e] for z in r if abs(z[e]) > 1e-9]
                line = [l for l in lines if l.strip().startswith(nm)]
                look(line, f"{len(r):9d}{sum(z[5] for z in r) / len(r):7.0f}{sum(z[f] for z in r) / len(r):8.1f}{sum(size) / len(r):11.4f}", (nm, w))
                look(line, f"{min(z[f] for z in r):11,.0f}{max(z[f] for z in r):10,.0f}{len(ev):20d}{100 * sum(a > 0 for a in ev) / len(ev):5.0f}%{sum(ev) / len(ev):9.1f}", (nm, w, "evaluation"))
    wars = open(os.path.join(work, "wars.txt")).read().split("\n")
    for nm, t in (("Crimea", "2014-02-20"), ("Bombing of Syria", "2017-04-07"), ("North Korea missile crisis", "2017-07-28"), ("Saudi Aramco drone strike", "2019-09-14"), ("Iranian general killed", "2020-01-03"), ("Russia / Ukraine", "2022-02-17"),
                  ("Israel-Hamas war", "2023-10-07"), ("Iran attacks Israel", "2024-04-14"), ("US and Israel attack Iran", "2025-06-21"), ("Iran's leader killed, the war", "2026-02-28")):
        i = next(j for j, a in enumerate(day) if a >= date.fromisoformat(t))
        want = f"  {nm:32s}{day[i].isoformat():>14s}{before(vxn, day[i]):11.1f}" + "".join(f"{sum(x[d[j]][col[w][0]] for j in range(i, i + n)):18,.0f}" for w in col for n in (1, 5, 20)) + f"{sum(x[d[j]][2] for j in range(i, i + 20)):16,.0f}"
        look([l for l in wars if l.startswith("  " + nm)], want, nm)
    hot = [x[k] for k, a in zip(d, day) if date(2026, 3, 2) <= a <= date(2026, 4, 7)]
    for w, (f, e) in col.items():
        ev = [z[e] for z in hot if abs(z[e]) > 1e-9]
        line = [l for l in wars if l.startswith(f"  {w}: $")]
        look(line, f"  {w}: ${sum(z[f] for z in hot):,.0f}, {sum(z[f] > 0 for z in hot)} days won of", (w, "hot phase"))
        look(line, f"evaluation trades {len(ev)}, won {sum(a > 0 for a in ev)}, ${sum(ev):,.0f}", (w, "hot phase, evaluation"))
    print(f"{len(d)} sessions; {seen} printed lines of numbers made again with plain loops, {len(bad)} differ")
    for b in bad[:8]:
        print("  DIFF", b)


def year(W, S, made, rec, plan, rest):
    """five places, one evaluation every 7 sessions, at most 19; rest: the days on which a funded account doesn't trade"""
    place, idle, money, bought, passed, pays = [None] * 5, [0] * 5, 0.0, 0, 0, 0
    for i, k in enumerate(rec):
        k = int(k)
        if i >= 7 * bought and bought < 19 and None in place:
            q = place.index(None)
            place[q], idle[q] = ("eval", A.Evaluation() if plan == "normal" else dict(money=0.0, peak=0.0, best=0.0, paid=0, good=0, after=0.0)), 0
            bought, money = bought + 1, money - 50.30
        for q in range(5):
            if place[q] is None:
                continue
            kind, a = place[q]
            if plan == "normal" and k not in made:
                made[k] = A.Session(S, W.D, k)
            if kind == "eval":
                r = a.day(made[k], 0.0) if plan == "normal" else {"over": "lost", "passed": "passed", "open": None}[K.evaluation_day(W, k, a, 1.0)]
                if r == "passed":
                    place[q], idle[q], passed = ("funded", A.Funded() if plan == "normal" else dict(money=0.0, peak=0.0, best=0.0, paid=0, good=0, after=0.0)), 0, passed + 1
                elif r:
                    place[q] = None
            elif rest[k]:
                idle[q] += 1
                if idle[q] == 20:                                                # one tiny trade, so that Lucid keeps the account
                    idle[q] = 0
                    if plan == "normal":
                        a.p -= 3.0
                        p, peak, paid = a.p, a.top, a.paid
                    else:
                        a["money"] -= 3.0
                        p, peak, paid = a["money"], a["peak"], a["paid"]
                    if p <= (100.0 if paid or peak >= 1100 else peak - 1000):
                        place[q] = None
            else:
                idle[q] = 0
                if plan == "normal":
                    over, pay = a.day(made[k], 0.0, True, 50.0, 19.0)
                else:
                    r, pay = K.account_day(W, k, a, "BUSY DAY", 1.0, False)
                    over = r != "open"
                if pay:
                    pays, money = pays + 1, money + 0.9 * pay
                if over:
                    place[q] = None
    return money, bought, passed, pays


def years(gd, vd, part, B=8, real=False):
    import r73_pause as P
    q, parts = map(int, part.split("/"))
    W, S, made, vxn = K.World(gd), C.sessions(gd, 1), {}, table(os.path.join(vd, "VXN_History.csv"), "DATE", "CLOSE", "%m/%d/%Y")
    v = [before(vxn, EPOCH + timedelta(days=int(a))) for a in W.D.day]
    D, X, _ = F.load(gd)
    cost, L = C.cost_of(D, 0.0), []
    for i, (h, (a, b)) in enumerate(PARTS.items()):
        ix = np.array([k for k in range(W.D.K) if not math.isnan(W.D.adr[k]) and a <= (EPOCH + timedelta(days=int(W.D.day[k]))).isoformat() <= b])
        H = R.blocks(ix, 2000, R.DAYS, 69)[q:B * parts:parts]
        if real:                                                                     # years in the real order of the days, from start days spread over the period
            every = np.array([k for k in range(W.D.K) if not math.isnan(W.D.adr[k]) and (EPOCH + timedelta(days=int(W.D.day[k]))).isoformat() >= "2011-03-01"])
            at = [j for j in range(len(every) - R.DAYS + 1) if a <= (EPOCH + timedelta(days=int(W.D.day[every[j]]))).isoformat() <= b]
            H = [every[j:j + R.DAYS] for j in at[q * len(at) // (B * parts)::max(1, len(at) // B)][:B]]
        for lim in (26.0, 1e9):
            rest = [x > lim for x in v]
            where = np.arange(W.D.K)
            for plan, w in (("normal", "normal plan"), ("busy", "BUSY DAY")):
                V, k, _ = P.W.WAYS[w]
                bad = 0
                for rec in H:
                    u = year(W, S, made, rec, plan, rest)
                    z = P.business(X, rec, V, F.plan(**k), cost, 7.0, 19, F.SLIP, np.array(rest), where)
                    bad += any(abs(x - y) > 1e-6 for x, y in zip(u, (z[0], z[1], z[2], z[4])))
                    if bad == 1 and len(L) < 99 and not any("DIFF" in x for x in L):
                        L.append(f"  DIFF {h} {w} {lim} {u} {z[:5]}")
                L.append(f"part {part} {h}, {w}, {'rest above VXN 26' if lim < 99 else 'trades always'}: {len(H)} whole years{' in the real order' if real else ''} in plain Python, {bad} differ")
    print("\n".join(L))


if __name__ == "__main__":
    mode, gd_, vd_, gcsv_, work_ = sys.argv[1:6]
    if mode == "days":
        days(gd_, work_, sys.argv[6])
    elif mode == "groups":
        groups(vd_, gcsv_, work_)
    else:
        years(gd_, vd_, sys.argv[6], *(int(x) for x in sys.argv[7:8]), real=mode == "real")
