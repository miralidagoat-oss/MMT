#!/usr/bin/env python3
"""Round 63 (PREREG_R63.md): the best way to use $1,000 of your own money.

usage: ONR_OD_K=0.05 python3 -I r63_thousand.py judge|info|near|road DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES]
       ONR_OD_K=0.05 python3 -I r63_thousand.py ten DATA_DIR R59_DATA_DIR OUT_DIR ES_RAW_NPZ [HISTORIES]"""
import csv
import json
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_scale as R  # noqa: E402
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


def many(jobs):
    """[(edge, histories, way, call-ups)] -> what R.pocket gives for each, all in one pool"""
    todo = [(j, (k, h, plan(q, c), a, min(a + 250, len(R._J[h])), None)) for j, (k, h, q, c) in enumerate(jobs) for a in range(0, len(R._J[h]), 250)]
    with get_context("fork").Pool(4) as p:
        res = p.map(R._pocket, [t for _, t in todo], chunksize=1)
    out = [[] for _ in jobs]
    for (j, _), r in zip(todo, res):
        out[j].append(r)
    out = [np.concatenate(r) for r in out]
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


ROADS = (("as now", ()), ("as now, with Topstep's daily limit from the 50K step on", ("V1",)))


def road(dd, gd, out, B):
    """not judged: the month in which every step of the plan is reached with $1,000 at the pace as now, and the money month by month"""
    D = load(dd, gd, EDGES)
    R._J["all"] = R.hist(D, "all", B, R.N36, 604)
    say(f"Round 63, for information: when each step is reached with ${LIMIT:,.0f} of your own money, a Lucid 25K every 7 sessions; {B:,} histories of 36 months from all")
    say("sessions, Topstep's call-up on; the share of histories that get there within 36 months, and the middle month of those that do (a tenth of them sooner - a tenth later)")
    steps, months = [], []
    for nm, o in ROADS:
        for k, _, words in EDGES:
            x = R.plan(o, call=True)
            x[4].update({8: LIMIT, 14: 1.0})
            assert x[4].get(1, 7) == 7 and x[4].get(9, 5) == 5
            with get_context("fork").Pool(4) as p:
                z = np.concatenate(p.map(R._road, [(k, x, a, min(a + 125, B)) for a in range(0, B, 125)], chunksize=1))
            say(f"\n{nm}: {words}")
            for j, (t, _) in enumerate(R.MILES):
                q = z[:, j]
                got = q[np.isfinite(q)]
                a, b, c = np.percentile(got, [10, 50, 90])
                say(f"  {t:48s}{100 * len(got) / B:5.1f}%   month {b:5.1f} ({a:.1f} - {c:.1f})")
                steps.append(dict(plan=nm, edge=words, step=t, reached_pct=round(100 * len(got) / B, 1), month=round(b, 1), month_early=round(a, 1), month_late=round(c, 1)))
            m = z[:, len(R.MILES):]
            y = np.c_[m[:, 11], m[:, 23] - m[:, 11], m[:, 35] - m[:, 23]] / 12
            say("  made a month, after tax and your own money: " + "; ".join(
                f"year {i + 1} typically {np.median(y[:, i]):,.0f}, on average {y[:, i].mean():,.0f}" for i in range(3)))
            say(f"  after 36 months: typical {np.median(m[:, 35]):,.0f}, average {m[:, 35].mean():,.0f}, a tenth below {np.percentile(m[:, 35], 10):,.0f}, "
                f"a tenth above {np.percentile(m[:, 35], 90):,.0f}, ends with a loss {100 * (m[:, 35] < 0).mean():.1f}%")
            for i in range(36):
                months.append(dict(plan=nm, edge=words, month=i + 1, worst_tenth=round(np.percentile(m[:, i], 10)), typical=round(float(np.median(m[:, i]))),
                                   best_tenth=round(np.percentile(m[:, i], 90)), average=round(float(m[:, i].mean())), under_water_pct=round(100 * float((m[:, i] < 0).mean()), 1)))
    save(out, "road.txt")
    for f, r in (("road_steps.csv", steps), ("road_months.csv", months)):
        with open(os.path.join(out, f), "w", newline="") as fh:
            w = csv.DictWriter(fh, list(r[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(r)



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
    {"judge": judge, "info": info, "near": near, "road": road}[what](dd, gd, out, int(sys.argv[5]) if len(sys.argv) > 5 else 2000)
