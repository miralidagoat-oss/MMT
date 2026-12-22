#!/usr/bin/env python3
"""Round 63 (PREREG_R63.md): the best way to use $1,000 of your own money.

usage: ONR_OD_K=0.05 python3 -I r63_thousand.py judge|info|near|road|first DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES]
       ONR_OD_K=0.05 python3 -I r63_thousand.py ten DATA_DIR R59_DATA_DIR OUT_DIR ES_RAW_NPZ [HISTORIES]

Since Dec 22 2026 the plan is "payouts first": the user chose it after the round (it had missed the rule by a little). `road`, `ten` and `first`
give its figures too; the table of other limits is r60_cap.py's `first`."""
import csv
import json
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_scale as R  # noqa: E402
import r60_sim as M  # noqa: E402
import r61_gold as G  # noqa: E402

say, save = R.say, R.save
LIMIT, PRICE = 1000.0, 50.30
PACES, CAPS, PAYS = (1, 2, 3, 5, 7, 10, 14, 21), (1, 2, 3, 5), ("own", "payouts")
WORDS = {"own": "your own money first", "payouts": "payouts first"}
REF = (7, 5, "own")
NEAR = ((7, 5, "payouts"), (5, 2, "payouts"), (5, 3, "payouts"))  # looked at after the test: better in three settings of four
PLANS = [(p, c, w) for w in PAYS for c in CAPS for p in PACES]
EDGES = (("full", 0.0, "the full edge"), ("c25", 0.25, "a quarter of the edge gone"), ("c50", 0.5, "half of the edge gone"), ("c100", 1.0, "no edge left"))


def plan(q, call, limit=LIMIT):
    pace, cap, pays = q
    x = R.plan((), call=call)
    x[4].update({1: pace, 8: limit, 9: cap, 14: 1.0})
    if pays == "payouts":
        x[4][2] = 0.0                                           # the business pays from its first payout on, whenever it has the price
    return x


def name(q):
    return f"every {q[0]}, {q[1]} open at most, {WORDS[q[2]]}" + (" [as now]" if q == REF else "")


def figures(z):
    """average and typical money after 36 months, share that ends with a loss, own money used, month of the first payout"""
    return dict(average=float(z[:, 0].mean()), typical=float(np.median(z[:, 0])), loses=float((z[:, 0] < 0).mean()), worst=float(np.percentile(z[:, 0], 10)),
                best=float(np.percentile(z[:, 0], 90)), year1=float(np.median(z[:, 3])), own=float(np.median(z[:, 39])), used_up=float((z[:, 39] + PRICE > LIMIT).mean()),
                never=float(np.isnan(z[:, 2]).mean()), pays=float(np.nanmedian(z[:, 2])) if (~np.isnan(z[:, 2])).any() else np.nan)


def better(z, z0):
    a, b = figures(z), figures(z0)
    return bool(a["average"] >= b["average"] and a["loses"] <= b["loses"] + 0.005 + 1e-9 and
                (a["average"] >= b["average"] + 0.03 * abs(b["average"]) or a["loses"] <= b["loses"] - 0.02 + 1e-9))


HEAD = f"{'':52s}{'average':>9s} {'typical':>9s} {'loss':>6s} {'worst 10%':>9s} {'best 10%':>9s} {'year 1':>7s} {'own':>5s} {'used up':>7s} {'no pay':>6s} {'1st pay':>7s}"


def row(nm, z, z0=None):
    f = figures(z)
    s = (f"{nm:52s}{f['average']:9,.0f} {f['typical']:9,.0f} {100 * f['loses']:5.1f}% {f['worst']:9,.0f} {f['best']:9,.0f} {f['year1']:7,.0f} {f['own']:5,.0f} "
         f"{100 * f['used_up']:6.1f}% {100 * f['never']:5.1f}% {f['pays']:7.1f}")
    if z0 is not None:
        g = figures(z0)
        s += f" | average {100 * (f['average'] / g['average'] - 1):+5.1f}%, loss {100 * (f['loses'] - g['loses']):+5.1f} {'better' if better(z, z0) else '-'}"
    return s


def load(dd, gd, edges):
    per, _ = R.edge_per(dd)
    for k, c, _ in edges:
        R._J[k] = G.load(dd, gd, cut=c, per=per)
    return R._J["full"]


def together(work, jobs):
    """[(edge, histories, plan)] -> what work gives for each, all in one pool"""
    todo = [(j, (k, h, x, a, min(a + 250, len(R._J[h])), None)) for j, (k, h, x) in enumerate(jobs) for a in range(0, len(R._J[h]), 250)]
    with get_context("fork").Pool(4) as p:
        res = p.map(work, [t for _, t in todo], chunksize=1)
    out = [[] for _ in jobs]
    for (j, _), r in zip(todo, res):
        out[j].append(r)
    return [np.concatenate(r) for r in out]


def many(jobs):
    """[(edge, histories, way, call-ups)] -> what R.pocket gives for each"""
    out = together(R._pocket, [(k, h, plan(q, c)) for k, h, q, c in jobs])
    assert all((z[:, 39] <= LIMIT + 1e-9).all() for z in out)
    return out


def real(D, q, ks):
    """the 205 real starts, in the columns that figures() uses"""
    r = R.real(D, plan(q, True), ks)
    z = np.full((len(r), 40), np.nan)
    z[:, 0], z[:, 1], z[:, 2], z[:, 3], z[:, 39] = r[:, 2], r[:, 3], r[:, 4], r[:, 0], r[:, 8]
    return z


def judge(dd, gd, out, B):
    D = load(dd, gd, EDGES[:2])
    for p in R.PARTS:
        R._J[p] = R.hist(D, p, B, R.N36, 603)
    say(f"Round 63: {len(PLANS)} ways to use ${LIMIT:,.0f} of your own money from today's position, 36 months, {B:,} histories a part; after tax, own money subtracted")
    say("better = the average not lower, the loss share at most 0.5 points higher, and an average 3% higher or a loss share 2 points lower")
    ok, avg, rows = {}, {}, []
    four = lambda p, q: all(ok[c, p, k, q] for c in (False, True) for k in ("full", "c25"))                  # noqa: E731
    mean = lambda p, q: (avg[True, p, "full", q] + avg[True, p, "c25", q]) / 2                                 # noqa: E731

    def part(p, ways):
        S = [(c, p, k) for c in (False, True) for k in ("full", "c25")]
        Z = dict(zip([(s, q) for s in S for q in ways], many([(k, p, q, c) for c, p, k in S for q in ways])))
        for s in S:
            say(f"\n{'With' if s[0] else 'Without'} Topstep's call-up, {p}, {dict((e[0], e[2]) for e in EDGES)[s[2]]}")
            say(HEAD)
            z0 = Z[s, REF]
            for q in ways:
                z = Z[s, q]
                say(row(name(q), z, None if q == REF else z0))
                ok[s + (q,)], avg[s + (q,)] = better(z, z0), float(z[:, 0].mean())
                f = figures(z)
                rows.append(dict(every=q[0], open_at_most=q[1], pays=WORDS[q[2]], part=p, edge=dict((e[0], e[2]) for e in EDGES)[s[2]], call_ups="yes" if s[0] else "no",
                                 average_usd=round(f["average"]), typical_usd=round(f["typical"]), loses_pct=round(100 * f["loses"], 1), year1_usd=round(f["year1"]),
                                 own_usd=round(f["own"]), used_up_pct=round(100 * f["used_up"], 1), never_paid_pct=round(100 * f["never"], 1),
                                 first_payout_month=round(f["pays"], 1), better="" if q == REF else "yes" if ok[s + (q,)] else "no"))

    part("design", PLANS)
    qual = sorted((q for q in PLANS if q != REF and four("design", q)), key=lambda q: -mean("design", q))
    say(f"\nbetter on the design histories in all four settings: {len(qual)} of {len(PLANS) - 1}; their average with call-ups, both edges (as now: {mean('design', REF):,.0f})")
    for q in qual:
        say(f"  {name(q):52s}{mean('design', q):10,.0f}")
    if qual:
        say("\nthe confirmation histories, opened for the ways that qualify:")
        part("confirmation", [REF] + qual)
        say(f"\nbetter there in all four settings too (as now: {mean('confirmation', REF):,.0f}):")
        for q in qual:
            say(f"  {name(q):52s}{mean('confirmation', q):10,.0f}   {'yes' if four('confirmation', q) else 'no'}")
    res = dict(chosen=None, qualified=qual, confirmed=False)
    if qual:
        top = max(mean("design", q) for q in qual)
        near = [q for q in qual if mean("design", q) >= 0.99 * top]
        best = min(near, key=lambda q: (sum(a != b for a, b in zip(q, REF)), abs(q[0] - REF[0]), -mean("design", q)))
        say(f"\nwithin 1% of the highest average: {', '.join(name(q) for q in near)}\nchosen: {name(best)}")
        ks = G.starts(D)
        z0, z = real(D, REF, ks), real(D, best, ks)
        say(HEAD)
        say(row("as now, 205 real starts, call-ups", z0))
        say(row("chosen, 205 real starts, call-ups", z, z0))
        a, b = figures(z), figures(z0)
        c1, c2 = four("confirmation", best), a["average"] >= b["average"] and a["loses"] <= b["loses"] + 0.005 + 1e-9
        say(f"confirmation histories: {'passes' if c1 else 'fails'}; real starts: {'passes' if c2 else 'fails'}")
        res.update(chosen=best, confirmed=bool(c1 and c2))
    say(f"\n{'the chosen way is confirmed' if res['confirmed'] else 'nothing is confirmed: every 7 sessions stays'}")
    save(out, "thousand.txt")
    with open(os.path.join(out, "thousand.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    json.dump(res, open(os.path.join(out, "chosen.json"), "w"))


def info(dd, gd, out, B):
    """not judged: as now, the chosen way and every pace, with a weaker edge too, on histories from all sessions"""
    ch = json.load(open(os.path.join(out, "chosen.json")))
    D = load(dd, gd, EDGES)
    R._J["all"] = R.hist(D, "all", B, R.N36, 604)
    pick = [(p, 5, "own") for p in PACES]
    if ch["chosen"] and tuple(ch["chosen"]) not in pick:
        pick.append(tuple(ch["chosen"]))
    say(f"Round 63, for information: ${LIMIT:,.0f} of your own money, {B:,} histories of 36 months from all sessions, Topstep's call-up on")
    say("own: your own money used in the middle history; used up: no further evaluation from it possible; no pay: no payout in 36 months; 1st pay: month of the first payout")
    keep = []
    Z = dict(zip([(k, q) for k, _, _ in EDGES for q in pick], many([(k, "all", q, True) for k, _, _ in EDGES for q in pick])))
    for k, _, words in EDGES:
        say(f"\n{words}")
        say(HEAD)
        z0 = Z[k, REF]
        for q in pick:
            z = Z[k, q]
            say(row(name(q), z, None if q == REF else z0))
            f = figures(z)
            keep.append(dict(every=q[0], open_at_most=q[1], pays=WORDS[q[2]], edge=words, average_usd=round(f["average"]), typical_usd=round(f["typical"]),
                             loses_pct=round(100 * f["loses"], 1), worst_tenth_usd=round(f["worst"]), best_tenth_usd=round(f["best"]), year1_usd=round(f["year1"]),
                             own_usd=round(f["own"]), used_up_pct=round(100 * f["used_up"], 1), never_paid_pct=round(100 * f["never"], 1), first_payout_month=round(f["pays"], 1)))
    save(out, "thousand_info.txt")
    with open(os.path.join(out, "thousand_info.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, list(keep[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(keep)


def near(dd, gd, out, B):
    """not judged, looked at after the test: the closest misses on the later histories, on the 205 real starts and on all sessions"""
    ways = (REF,) + NEAR
    D = load(dd, gd, EDGES)
    R._J["confirmation"], R._J["all"] = R.hist(D, "confirmation", B, R.N36, 603), R.hist(D, "all", B, R.N36, 604)
    S = [("confirmation", k, c) for c in (False, True) for k in ("full", "c25")] + [("all", k, True) for k, _, _ in EDGES]
    Z = dict(zip([(s, q) for s in S for q in ways], many([(k, h, q, c) for h, k, c in S for q in ways])))
    ks = G.starts(D)
    for q in ways:
        Z[("real", "full", True), q] = real(D, q, ks)
    say(f"Round 63, looked at after the test: the closest misses with ${LIMIT:,.0f} of your own money, {B:,} histories a part, 36 months")
    say("payouts first: the business pays for the next evaluation whenever it has the price, your own money only when it hasn't")
    keep, words = [], dict((e[0], e[2]) for e in EDGES)
    for s in S + [("real", "full", True)]:
        h, k, c = s
        where = {"confirmation": "histories of 2022-26", "all": "histories of all sessions", "real": "the 205 real starts"}[h]
        say(f"\n{where}, {'with' if c else 'without'} Topstep's call-up, {words[k]}")
        say(HEAD)
        for q in ways:
            z = Z[s, q]
            say(row(name(q), z, None if q == REF else Z[s, REF]))
            f = figures(z)
            keep.append(dict(every=q[0], open_at_most=q[1], pays=WORDS[q[2]], where=where, edge=words[k], call_ups="yes" if c else "no", average_usd=round(f["average"]),
                             typical_usd=round(f["typical"]), loses_pct=round(100 * f["loses"], 1), worst_tenth_usd=round(f["worst"]), best_tenth_usd=round(f["best"]),
                             year1_usd=round(f["year1"]), own_usd=round(f["own"]), used_up_pct=round(100 * f["used_up"], 1), never_paid_pct=round(100 * f["never"], 1)))
    save(out, "thousand_near.txt")
    with open(os.path.join(out, "thousand_near.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, list(keep[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(keep)


DAILY = ", with Topstep's daily limit from the 50K step on"
ROADS = tuple((WORDS[w] + t, o, w) for w in PAYS for t, o in (("", ()), (DAILY, ("V1",))))


def _late(a):
    """your own money in all and up to the first payout (a history without a payout: twice the same)"""
    data, _, pl, lo, hi, _ = a
    D, (X, LV, ST, FP, prm) = R._J[data], pl
    p = M.base_prm()
    for q, v in prm.items():
        p[q] = v
    n = R._J["all"].shape[1]
    out, sp = np.empty((hi - lo, 2)), np.zeros(n)
    for i, rec in enumerate(R._J["all"][lo:hi]):
        go = lambda k: M.run_plan(D.tup(), X, rec, D.day, D.mon, 0, k, LV, ST, FP, p, D.slip, D.comm, M.MONTH_DAYS, sp, np.full(16, -1.0))[0]      # noqa: E731,B023
        r = go(n)
        out[i] = r[1], r[1] if r[8] < 0 else go(int(np.searchsorted(D.day, D.day[0] + r[8])) + 1)[1]
    return out


def _steps(a):
    return R._road((a[0],) + a[2:5])


def road(dd, gd, out, B):
    """not judged: the month in which every step of the plan is reached with $1,000 at the pace as now, and the money month by month, for both orders of who pays"""
    D = load(dd, gd, EDGES)
    R._J["all"] = R.hist(D, "all", B, R.N36, 604)
    say(f"Round 63, for information: when each step is reached with ${LIMIT:,.0f} of your own money, a Lucid 25K every 7 sessions; {B:,} histories of 36 months from all")
    say("sessions, Topstep's call-up on; the share of histories that get there within 36 months, and the middle month of those that do (a tenth of them sooner - a tenth later)")
    steps, months, late, jobs = [], [], [], []
    for _, o, w in ROADS:
        x = R.plan(o, call=True)
        x[4].update({8: LIMIT, 14: 1.0})
        if w == "payouts":
            x[4][2] = 0.0
        assert x[4].get(1, 7) == 7 and x[4].get(9, 5) == 5
        jobs += [(k, "all", x) for k, _, _ in EDGES]
    both = iter(zip(together(_steps, jobs), together(_late, jobs)))
    for nm, _, w in ROADS:
        for k, _, words in EDGES:
            z, own = next(both)
            say(f"\n{nm}: {words}")
            for j, (t, _) in enumerate(R.MILES):
                q = z[:, j]
                got = q[np.isfinite(q)]
                if w == "payouts" and j == 1:                                           # the business pays from the first payout on: no step of its own
                    assert np.array_equal(q, z[:, 0])
                    continue
                a, b, c = np.percentile(got, [10, 50, 90])
                say(f"  {t:48s}{100 * len(got) / B:5.1f}%   month {b:5.1f} ({a:.1f} - {c:.1f})")
                steps.append(dict(plan=nm, edge=words, step=t, reached_pct=round(100 * len(got) / B, 1), month=round(b, 1), month_early=round(a, 1), month_late=round(c, 1)))
            m = z[:, len(R.MILES):]
            y = np.c_[m[:, 11], m[:, 23] - m[:, 11], m[:, 35] - m[:, 23]] / 12
            say("  made a month, after tax and your own money: " + "; ".join(
                f"year {i + 1} typically {np.median(y[:, i]):,.0f}, on average {y[:, i].mean():,.0f}" for i in range(3)))
            say(f"  after 36 months: typical {np.median(m[:, 35]):,.0f}, average {m[:, 35].mean():,.0f}, a tenth below {np.percentile(m[:, 35], 10):,.0f}, "
                f"a tenth above {np.percentile(m[:, 35], 90):,.0f}, ends with a loss {100 * (m[:, 35] < 0).mean():.1f}%")
            paid = np.isfinite(z[:, 0])
            more = own[paid, 0] - own[paid, 1]
            q = dict(plan=nm, edge=words, before_usd=round(float(np.median(own[paid, 1]))), again_pct=round(100 * float((more > 0).mean()), 1),
                     again_usd=round(float(np.median(more[more > 0]))), all_usd=round(float(np.median(own[:, 0]))), all_90_usd=round(float(np.percentile(own[:, 0], 90))))
            late.append(q)
            say(f"  your own money: {q['before_usd']:,d} up to the first payout (of the histories with one), after it again in {q['again_pct']:.1f}% of them, then {q['again_usd']:,d}; "
                f"in all {q['all_usd']:,d}, in 9 of 10 histories at most {q['all_90_usd']:,d}")
            for i in range(36):
                months.append(dict(plan=nm, edge=words, month=i + 1, worst_tenth=round(np.percentile(m[:, i], 10)), typical=round(float(np.median(m[:, i]))),
                                   best_tenth=round(np.percentile(m[:, i], 90)), average=round(float(m[:, i].mean())), under_water_pct=round(100 * float((m[:, i] < 0).mean()), 1)))
    save(out, "road.txt")
    for f, r in (("road_steps.csv", steps), ("road_months.csv", months), ("road_own.csv", late)):
        write(out, f, r)


def write(out, f, r):
    with open(os.path.join(out, f), "w", newline="") as fh:
        w = csv.DictWriter(fh, list(r[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(r)


def first(dd, gd, out, B):
    """not judged: what your $1,000 should buy first when payouts pay first (round 62's twenty orders), and round 63's test again with the new plan as the reference"""
    import r62_order as O
    load(dd, gd, EDGES[:2])
    R._J["all"] = R.hist(R._J["full"], "all", B, R.N36, 604)
    price = lambda q: float(M.ALL[O.FIRST[q[0]][0]][[M.FLAT, M.MONTHLY]].sum())                 # noqa: E731
    slow = {q: max(1, round(price(q) / (PRICE / 7))) for q in O.PLANS}                           # about what a Lucid 25K every 7 sessions costs
    say(f"Round 63, for information: what ${LIMIT:,.0f} of your own money should buy first when payouts pay first; {B:,} histories of 36 months from all sessions, Topstep's call-up on")
    say("every first account at two speeds: about as much a session as a Lucid 25K every 7 sessions, and round 62's (a Lucid 25K every 3); from the 50K step on Topstep's daily limit")
    keep, best, orders = [], {}, (O.REF,) + tuple(q for q in O.PLANS if q != O.REF)

    def ready(q, tempo):
        x = O.plan(q, limit=LIMIT, pace=slow[q] if tempo == "your" else None)
        x[4][2] = 0.0
        return x
    cells = [(tempo, k, words, q) for tempo in ("your", "round 62's") for k, _, words in EDGES[:2] for q in orders]
    Z = dict(zip([(t, k, q) for t, k, _, q in cells], together(R._pocket, [(k, "all", ready(q, t)) for t, k, _, q in cells])))
    for tempo in ("your", "round 62's"):
        for k, _, words in EDGES[:2]:
            say(f"\n{words}, {tempo} speed")
            say(O.HEAD)
            z0 = None
            for q in orders:
                x, z = ready(q, tempo), Z[tempo, k, q]
                assert (z[:, 39] <= LIMIT + 1e-9).all()
                z0 = z if z0 is None else z0
                nm = f"{O.FIRST[q[0]][2]} every {x[4][1]}; {O.FIRST[q[1]][2]} {O.JOIN[q[2]]}"
                say(O.row(nm, z, None if q == O.REF else z0))
                c = O.cols(z)
                best[tempo, k, q] = O.good(z, z0)
                keep.append(dict(id="-".join(q), first=O.FIRST[q[0]][2], every=x[4][1], then=f"{O.FIRST[q[1]][2]} {O.JOIN[q[2]]}", speed=tempo, edge=words, year1_usd=round(c["year1"]),
                                 three_years_usd=round(c["three"]), average_usd=round(float(z[:, 0].mean())), loses_pct=round(100 * c["loses"], 1), never_paid_pct=round(100 * c["never"], 1),
                                 better_pct=round(100 * float((z[:, 0] > z0[:, 0]).mean()), 1), median_diff_usd=round(float(np.median(z[:, 0] - z0[:, 0]))),
                                 ok="" if q == O.REF else "yes" if best[tempo, k, q] else "no"))
    say("\nround 62's rule (more money in half of the histories or more, median difference above zero, loses at most 0.5 points more often), full edge and a quarter gone:")
    for tempo in ("your", "round 62's"):
        good = [q for q in O.PLANS if q != O.REF and best[tempo, "full", q] and best[tempo, "c25", q]]
        say(f"  {tempo} speed: {len(good)} of {len(O.PLANS) - 1} orders" + "".join(f"\n    {O.name(q)}" for q in good))
    t = {}
    with open(os.path.join(out, "thousand.csv"), encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            t.setdefault((int(r["every"]), int(r["open_at_most"]), r["pays"]), {})[r["edge"], r["call_ups"]] = float(r["average_usd"]), float(r["loses_pct"])
    ref, won = t[7, 5, WORDS["payouts"]], {}
    for q, r in t.items():
        won[q] = sum(a >= a0 and x <= x0 + 0.5 + 1e-9 and (a >= a0 + 0.03 * abs(a0) or x <= x0 - 2 + 1e-9) for (a, x), (a0, x0) in ((r[s], ref[s]) for s in ref))
    assert len(t) == len(PLANS) and all(len(r) == 4 for r in t.values()) and won[7, 5, WORDS["payouts"]] == 0
    top = max(won.values())
    say(f"\nround 63's own test once more, against every 7 sessions, 5 open at most, payouts first (its saved table, the design histories): better in all four settings: "
        f"{sum(v == 4 for v in won.values())} of {len(PLANS) - 1}; the closest are better in {top}: " + "; ".join(f"every {q[0]}, {q[1]} open, {q[2]}" for q, v in won.items() if v == top))
    save(out, "first.txt")
    write(out, "first.csv", keep)


def ten(dd, gd, out, es, B):
    """not judged: ten years with $1,000 at the pace as now, by what is done with the money that leaves the business (r60_index.py's histories, taxes and fund)"""
    import r60_index as I
    cal, mon, *_ = I.setup(dd, gd, es, B)
    say(f"Round 63, for information: ten years with ${LIMIT:,.0f} of your own money, a Lucid 25K every 7 sessions; {B:,} histories from all sessions, Topstep's call-up on, ")
    say(f"the business keeps ${R.KEEP_IN:,.0f}, the rest leaves it every month; everything owned after tax and after your own money: typical (worst tenth - best tenth)")
    old = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_mnq_dec2", "results_r60", "index_moves.json")))
    rows, firms, wrong = [], [], 0
    for nm, x in (("every 3 sessions and no limit, round 60's plan again, as a check", R.plan(("V5",), call=True)), ("your own money first", plan((7, 5, "own"), True)), ("payouts first", plan((7, 5, "payouts"), True))):
        for k, _, words in EDGES if x[4].get(8) == LIMIT else EDGES[:1]:
            with get_context("fork").Pool(4) as p:
                got = p.map(I.job, [(k, x, a, min(a + 125, B), cal, mon) for a in range(0, B, 125)], chunksize=1)
            z = np.concatenate([g[0] for g in got])[:, 1]               # the index fund with the S&P 500's own moves
            wrong += sum(g[1] for g in got)
            say(f"\n{nm}: {words}\n{'':46s}{'3 years':>10s} {'5 years':>10s} {'10 years':>40s} | $1 million | a loss after 10 years | fall")
            for w, (lab, _, _, _) in enumerate(R.WAYS):
                r = z[:, w]
                q = dict(plan=nm, edge=words, way=lab, three_usd=round(float(np.median(r[:, 2]))), five_usd=round(float(np.median(r[:, 4]))), ten_usd=round(float(np.median(r[:, 9]))),
                         ten_worst_tenth_usd=round(float(np.percentile(r[:, 9], 10))), ten_best_tenth_usd=round(float(np.percentile(r[:, 9], 90))),
                         million_pct=round(100 * float((r[:, 11] >= 0).mean())), loses_pct=round(100 * float((r[:, 9] < 0).mean()), 1), fall_pct=round(100 * float(np.median(r[:, 13]))))
                say(f"{lab:46s}{q['three_usd']:10,d} {q['five_usd']:10,d} {'{ten_usd:,d} ({ten_worst_tenth_usd:,d} - {ten_best_tenth_usd:,d})'.format(**q):>40s} | "
                    f"{q['million_pct']:9d}% | {q['loses_pct']:20.1f}% | {q['fall_pct']:3d}%")
                if x[4].get(8) == LIMIT:
                    rows.append(q)
                elif B == 2000:
                    o = [v for v in old if v["edge"] == I.EDGES[0][2] and v["way"] == lab]
                    assert len(o) == 1 and all(o[0][v] == q[v] for v in q if v in o[0] and v not in ("edge", "way")), (lab, o, q)
            y = np.median(z[:, 0, :10], axis=0)
            say("    the firms' accounts alone, typical by year: " + " ".join(f"{v:,.0f}" for v in y))
            firms += [dict(plan=nm, edge=words, year=i + 1, typical_usd=round(float(v))) for i, v in enumerate(y) if x[4].get(8) == LIMIT]
    assert wrong == 0
    say(f"\nchecks: the plan without a limit gives index_moves.json's figures again; plain Python agrees on every end and fall it recounts ({wrong} differ)")
    save(out, "ten.txt")
    for f, r in (("ten.csv", rows), ("ten_firms.csv", firms)):
        with open(os.path.join(out, f), "w", newline="") as fh:
            w = csv.DictWriter(fh, list(r[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(r)


if __name__ == "__main__":
    assert E.OD_K == 0.05
    what, dd, gd, out = sys.argv[1:5]
    os.makedirs(out, exist_ok=True)
    if what == "ten":
        ten(dd, gd, out, sys.argv[5], int(sys.argv[6]) if len(sys.argv) > 6 else 2000)
        sys.exit()
    {"judge": judge, "info": info, "near": near, "road": road, "first": first}[what](dd, gd, out, int(sys.argv[5]) if len(sys.argv) > 5 else 2000)
