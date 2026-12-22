#!/usr/bin/env python3
"""Round 62 (PREREG_R62.md): what your own money should buy first, and in what order the firms come.

usage: ONR_OD_K=0.05 python3 -I r62_order.py judge|info DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES]"""
import csv
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_scale as R  # noqa: E402
import r60_sim as M  # noqa: E402
import r61_gold as G  # noqa: E402

say, save = R.say, R.save
LIMIT = 3000.0
# what the pocket buys: account type, a purchase every so many sessions, words
FIRST = {"L25": ("L25f", 3, "Lucid 25K"), "L50": ("L50f", 5, "Lucid 50K"), "T25": ("T25", 5, "Topstep 25K static"),
         "T50n": ("T50n", 6, "Topstep 50K, no daily limit"), "T50d": ("T50d", 5, "Topstep 50K, daily limit"), "T150n": ("T150n", 14, "Topstep 150K, no daily limit")}
SECOND = {"L25": ("T25", "T50n", "T50d"), "L50": ("T25", "T50n", "T50d"), "T25": ("L25",), "T50n": ("L25",), "T50d": ("L25",), "T150n": ("L25",)}
JOIN = {"five": "at five open", "pay": "after the first payout"}
REF = ("L25", "T25", "five")
PLANS = [(a, b, j) for a in FIRST for b in SECOND[a] for j in JOIN]


def name(q):
    return f"{FIRST[q[0]][2]} every {FIRST[q[0]][1]}; {FIRST[q[1]][2]} {JOIN[q[2]]}"


def plan(q, call=True, limit=LIMIT, pace=None, gone=None):
    """(types, LV, STEPS, FP, PRM changes) of one order; gone: "lucid" or "topstep" ends it for good after $50,000"""
    first, second, join = q
    T = {n: r.copy() for n, r in M.ALL.items()}
    T["T50n"][M.PERMONTH] = T["T150n"][M.PERMONTH] = 5
    lucid = first[0] == "L"
    a, b = FIRST[first][0], FIRST[second][0]
    for n in {a, b}:                                          # a first-step evaluation the business buys: its price and $500
        T[f"{n}/1"] = T[n].copy()
        T[f"{n}/1"][M.KEEP] = 500.0
    a = a if first == "L25" else f"{a}/1"                     # the reference's Lucid 25K: as published, its price or $90
    X, ix = M.table(T)
    LV, ST, FP = M.base_plan(ix)
    up = (("L50f", "L150f"), ("T50d", "T150d"))
    for f, start, high in ((0, a, up[0 if lucid else 1]), (1, f"{b}/1", up[1 if lucid else 0])):
        LV[f, :, 0] = [ix[n] for n in (start,) + high]
    if not lucid:                                             # the same steps with the firms' places exchanged
        ST = np.array([(0, 0, 1, 1, 0, 5, 3000.0, 5, 0, -1, 0), (1, 0, 1, 0, 1, 5, 3000.0, 4, 0, -1, 0),
                       (0, 1, 2, 1, 1, 5, 5400.0, 7, 1, -1, 0), (1, 1, 2, 0, 2, 5, 5400.0, 6, 0, -1, 0)], float)
    top = 1 if lucid else 0
    if call:
        FP[top, 5], FP[top, 6] = R.CALL, 14
    if gone:
        f = top if gone == "topstep" else 1 - top
        FP[f, 5], FP[f, 6] = 50000.0, 1e9
    if join == "pay":
        t = X[LV[1, 0, 0]]
        FP[1, 0], FP[1, 1] = 0, t[M.FLAT] + t[M.MONTHLY] + 500.0
    return X, LV, ST, FP, {1: pace or FIRST[first][1], 5: 1.0, 8: limit, 11: 0 if lucid else 1, 12: ix["L25f"] + 1, 14: 1.0}


HEAD = (f"{'':78s}{'year 1':>8s} {'3 years':>8s} {'worst 10%':>9s} {'best 10%':>9s} {'loses':>6s} {'pays':>5s} {'own':>6s} {'9 in 10':>7s} | better in, median difference")


def cols(z):
    """year 1, 3 years, worst, best tenth, share that loses, month of the first payout, own money: typical, 9 in 10 at most"""
    return dict(year1=float(np.median(z[:, 3])), three=float(np.median(z[:, 0])), worst=float(np.percentile(z[:, 0], 10)), best=float(np.percentile(z[:, 0], 90)),
                loses=float((z[:, 0] < 0).mean()), pays=float(np.nanmedian(z[:, 2])) if (~np.isnan(z[:, 2])).any() else np.nan,
                never=float(np.isnan(z[:, 2]).mean()), own=float(np.median(z[:, 39])), own90=float(np.percentile(z[:, 39], 90)))


def good(z, z0):
    d = z[:, 0] - z0[:, 0]
    return bool((d > 0).mean() >= 0.5 and np.median(d) > 0 and (z[:, 0] < 0).mean() <= (z0[:, 0] < 0).mean() + 0.005 + 1e-9)


def row(nm, z, z0=None):
    c = cols(z)
    s = (f"{nm:78s}{c['year1']:8,.0f} {c['three']:8,.0f} {c['worst']:9,.0f} {c['best']:9,.0f} {100 * c['loses']:5.1f}% {c['pays']:5.1f} {c['own']:6,.0f} {c['own90']:7,.0f}")
    if z0 is not None:
        d = z[:, 0] - z0[:, 0]
        s += f" | {100 * (d > 0).mean():3.0f}%, {np.median(d):+9,.0f} {'ok' if good(z, z0) else '-'}"
    return s


def real(D, pl, ks):
    """the 205 real starts, in the same columns (own money: only its total)"""
    r = R.real(D, pl, ks)
    z = np.full((len(r), 40), np.nan)
    z[:, 0], z[:, 1], z[:, 2], z[:, 3], z[:, 39] = r[:, 2], r[:, 3], r[:, 4], r[:, 0], r[:, 8]
    return z


def judge(dd, gd, out, B):
    D = R._J["full"] = G.load(dd, gd)
    for p in R.PARTS:
        R._J[p] = R.hist(D, p, B, R.N36, 603)
    say(f"Round 62, step 1: {len(PLANS)} orders from today's position, 36 months, {B:,} histories a part, own money at most ${LIMIT:,.0f}; after tax and after your own money")
    say("ok = more money than the reference in half of the histories or more, median difference above zero, loses at most 0.5 points more often")
    ok, med, rows = {}, {}, []
    for call in (False, True):
        for p in R.PARTS:
            say(f"\n{'With' if call else 'Without'} Topstep's call-up, {p}")
            say(HEAD)
            z0 = R.pocket("full", p, plan(REF, call))
            for q in PLANS:
                z = z0 if q == REF else R.pocket("full", p, plan(q, call))
                assert (z[:, 39] <= LIMIT + 1e-9).all()
                say(row(name(q) + (" [reference]" if q == REF else ""), z, None if q == REF else z0))
                ok[call, p, q], med[call, p, q] = good(z, z0), float(np.median(z[:, 0] - z0[:, 0]))
                c = cols(z)
                rows.append(dict(id="-".join(q), pocket_buys=FIRST[q[0]][2], every=FIRST[q[0]][1], second=FIRST[q[1]][2], joins=JOIN[q[2]], call_ups="yes" if call else "no",
                                 part=p, year1_usd=round(c["year1"]), three_years_usd=round(c["three"]), worst_tenth_usd=round(c["worst"]), best_tenth_usd=round(c["best"]),
                                 loses_pct=round(100 * c["loses"], 1), first_payout_month=round(c["pays"], 1), never_paid_pct=round(100 * c["never"], 1), own_usd=round(c["own"]),
                                 own_90_usd=round(c["own90"]), better_pct=round(100 * float((z[:, 0] > z0[:, 0]).mean()), 1), median_diff_usd=round(med[call, p, q]),
                                 passes="" if q == REF else "yes" if ok[call, p, q] else "no"))
    ch = [q for q in PLANS if q != REF and ok[False, "design", q] and ok[True, "design", q]]
    say(f"\nqualify on the design histories (both settings): {len(ch)}")
    for q in sorted(ch, key=lambda q: -med[True, "design", q]):
        say(f"  {name(q)}: {med[True, 'design', q]:+,.0f} with call-ups, {med[False, 'design', q]:+,.0f} without")
    best = max(ch, key=lambda q: med[True, "design", q]) if ch else None
    res = dict(chosen=best, qualified=ch, passed=False)
    if best:
        say(f"\nchosen: {name(best)}")
        c1 = ok[False, "confirmation", best] and ok[True, "confirmation", best]
        ks = G.starts(D)
        z0, z = real(D, plan(REF), ks), real(D, plan(best), ks)
        d = z[:, 0] - z0[:, 0]
        h = len(d) // 2
        c2 = good(z, z0) and np.median(d[:h]) > 0 and np.median(d[h:]) > 0
        say(HEAD)
        say(row("reference, 205 real starts, call-ups", z0))
        say(row("chosen, 205 real starts, call-ups", z, z0))
        say(f"    halves of the starts: {np.median(d[:h]):+,.0f} / {np.median(d[h:]):+,.0f}")
        say(f"confirmation histories: {'passes' if c1 else 'fails'}; real starts: {'passes' if c2 else 'fails'}")
        res["passed"] = bool(c1 and c2)
    say(f"\nthe order of the plan {'changes: the chosen one is confirmed' if res['passed'] else 'stays as it is'}")
    save(out, "order.txt")
    with open(os.path.join(out, "order.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    json.dump(res, open(os.path.join(out, "chosen.json"), "w"))


def info(dd, gd, out, B):
    """not judged: the best order of every kind under other limits, with a weaker edge, and when a firm ends it"""
    rows = list(csv.DictReader(open(os.path.join(out, "order.csv"), encoding="utf-8")))
    pick = []
    for a in FIRST:
        x = [r for r in rows if r["id"].split("-")[0] == a and r["part"] == "design" and r["call_ups"] == "yes" and tuple(r["id"].split("-")) != REF]
        pick.append(tuple(max(x, key=lambda r: int(r["median_diff_usd"]))["id"].split("-")))
    pick = [REF] + pick
    per, _ = R.edge_per(dd)
    edges = (("full", 0.0, "the full edge"), ("c25", 0.25, "a quarter of the edge gone"), ("c50", 0.5, "half of the edge gone"), ("c100", 1.0, "no edge left"))
    for k, c, _ in edges:
        R._J[k] = G.load(dd, gd, cut=c, per=per)
    R._J["all"] = R.hist(R._J["full"], "all", B, R.N36, 604)
    say(f"Round 62, for information: {B:,} histories of 36 months from all sessions, Topstep's call-up on; the reference and the best order of every kind (picked on the design histories)")
    keep = []
    for k, _, words in edges:
        for lim in (1000.0, 2000.0, 3000.0, 1e18):
            say(f"\n{words}, own money {'without a limit' if lim > 1e17 else f'at most ${lim:,.0f}'}")
            say(HEAD)
            z0 = R.pocket(k, "all", plan(REF, limit=lim))
            for q in pick:
                z = z0 if q == REF else R.pocket(k, "all", plan(q, limit=lim))
                say(row(name(q), z, None if q == REF else z0))
                c = cols(z)
                keep.append(dict(id=f"{'-'.join(q)}-{k}-{'none' if lim > 1e17 else int(lim)}", order=name(q), edge=words, limit_usd="" if lim > 1e17 else int(lim),
                                 year1_usd=round(c["year1"]), three_years_usd=round(c["three"]), worst_tenth_usd=round(c["worst"]), best_tenth_usd=round(c["best"]),
                                 loses_pct=round(100 * c["loses"], 1), first_payout_month=round(c["pays"], 1), never_paid_pct=round(100 * c["never"], 1), own_usd=round(c["own"]),
                                 own_90_usd=round(c["own90"]), better_pct=round(100 * float((z[:, 0] > z0[:, 0]).mean()), 1),
                                 median_diff_usd=round(float(np.median(z[:, 0] - z0[:, 0])))))
    for g in ("topstep", "lucid"):
        for k, _, words in edges[:3:2]:
            say(f"\n{words}, own money at most ${LIMIT:,.0f}, {g.capitalize()} ends it for good after $50,000")
            say(HEAD)
            z0 = R.pocket(k, "all", plan(REF, gone=g))
            for q in pick:
                z = z0 if q == REF else R.pocket(k, "all", plan(q, gone=g))
                say(row(name(q), z, None if q == REF else z0))
                c = cols(z)
                keep.append(dict(id=f"{'-'.join(q)}-{k}-{g}-gone", order=name(q), edge=f"{words}, {g.capitalize()} ends it after $50,000", limit_usd=int(LIMIT),
                                 year1_usd=round(c["year1"]), three_years_usd=round(c["three"]), worst_tenth_usd=round(c["worst"]), best_tenth_usd=round(c["best"]),
                                 loses_pct=round(100 * c["loses"], 1), first_payout_month=round(c["pays"], 1), never_paid_pct=round(100 * c["never"], 1), own_usd=round(c["own"]),
                                 own_90_usd=round(c["own90"]), better_pct=round(100 * float((z[:, 0] > z0[:, 0]).mean()), 1),
                                 median_diff_usd=round(float(np.median(z[:, 0] - z0[:, 0])))))
    save(out, "order_info.txt")
    with open(os.path.join(out, "order_info.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, list(keep[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(keep)


if __name__ == "__main__":
    assert E.OD_K == 0.05
    what, dd, gd, out = sys.argv[1:5]
    os.makedirs(out, exist_ok=True)
    {"judge": judge, "info": info}[what](dd, gd, out, int(sys.argv[5]) if len(sys.argv) > 5 else 2000)
