#!/usr/bin/env python3
"""Round 60, for information (Dec 22 2026, after the round): a hard limit on your own money, at four buying paces.

usage: ONR_OD_K=0.05 python3 -I r60_cap.py DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES] [first]
The plan from today's position with a Lucid 25K evaluation every 3, 5, 7, 10 or 14 sessions, or every 7 while your own money pays and every 3
once the business does (r60_sim's PRM[13]), Topstep's call-up on, on the same histories as risk.txt and info.txt, with r60_sim's PRM[8]: no
purchase from the pocket that would take your own money in all past the limit. Whatever is open goes on, and once the limit is reached the
business buys from its payouts (PRM[14]; the first version of Dec 22 2026 let payouts under $2,000 wait until month nine: round 63). Without a
limit the pocket pays again whenever nothing is open and the business is empty: that is how every other figure of the round was made. Money made is after tax and after the pocket money; "loses" = less than nothing after 36 months.
Then the mixed pace alone goes through round 60's test (design and confirmation histories, without and with call-ups, the 205 real starts),
without a limit like every change of the round.
`first`: the same table for the plan as it is since Dec 22 2026 (round 63: from the first payout on the business pays whenever it has the price,
your own money only when it hasn't): pocket_cap_first.csv and .txt, without the mixed pace.
Checks: never more than the limit; and a history that stays under the limit without one ends exactly the same with one. So only the
histories that would pass it are run again with it, and 100 of the others in every cell as a control."""
import csv
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_scale as R  # noqa: E402
import r61_gold as G  # noqa: E402

PRICE = 50.30
LIMITS = (500.0, 1000.0, 1500.0, 2000.0, 3000.0, 5000.0, 1e18)
LATCH = 2000.0                                              # your own money pays until the business has this much after the first payout; 0: `first`
PACES = ((3, 0, "3"), (5, 0, "5"), (7, 0, "7"), (10, 0, "10"), (14, 0, "14"), (7, 3, "7then3"))          # from the pocket, from the business (0: the same), id
EDGES = (("full", 0.0, "the full edge"), ("c25", 0.25, "a quarter of the edge gone"), ("c50", 0.5, "half of the edge gone"), ("c100", 1.0, "no edge left"))


def mixed(B):
    """every 7 sessions from the pocket, every 3 from the business, against every 7 (today's plan) by round 60's rule, and against every 3"""
    D = R._J["full"]
    for name in R.PARTS:
        R._J[name] = R.hist(D, name, B, R.N36, 603)

    def pl(pace, biz, call):
        x = R.plan((), call=call)
        x[4][1], x[4][13] = pace, biz
        return x
    R.say("\nEvery 7 sessions from your own money and every 3 from the business: round 60's test against today's plan (every 7), and against every 3")
    R.say(R.HEAD)
    ok = True
    for call in (False, True):
        w = "call-ups" if call else "none"
        for name in R.PARTS:
            a, b, c = R.many([("full", name, pl(*x, call), {}) for x in ((7, 0), (7, 3), (3, 0))])
            R.say(R.line(f"every 7, {w}, {name}"[:44], a))
            R.say(R.line(f"7 then 3, {w}, {name}"[:44], b, a))
            R.say(R.line("  against every 3", b, c))
            ok &= R.good(b, a)
        ks = G.starts(D)
        a, b, c = (R.real(D, pl(*x, call), ks) for x in ((7, 0), (7, 3), (3, 0)))
        R.say(R.line(f"every 7, {w}, 205 real starts"[:44], a))
        R.say(R.line(f"7 then 3, {w}, 205 real starts"[:44], b, a))
        R.say(R.line("  against every 3", b, c))
        d = b[:, 2] - a[:, 2]
        h = len(d) // 2
        R.say(f"    halves of the starts: {np.median(d[:h]):+,.0f} / {np.median(d[h:]):+,.0f}")
        ok &= R.good(b, a) and np.median(d[:h]) > 0 and np.median(d[h:]) > 0
    R.say(f"every 7, then 3 {'PASSES' if ok else 'FAILS'} it")


def _some(a):
    """the histories `pick` of one cell"""
    k, pace, biz, lim, pick = a
    pl = R.plan((), call=True)
    pl[4][1], pl[4][2], pl[4][8], pl[4][13], pl[4][14] = pace, LATCH, lim, biz, 1.0
    key = f"pick{os.getpid()}"
    R._J[key] = R._J["all"][pick]
    return R._pocket((k, key, pl, 0, len(pick), None))


def cells(B, paces):
    """every cell (edge, pace) without a limit and with each of them: {(edge, pace, limit): results}"""
    keys = [(k, pace, biz, pid) for k, _, _ in EDGES for pace, biz, pid in paces]
    with get_context("fork").Pool(4) as p:
        def go(jobs):                                       # [(cell, limit, histories)] -> the results in the same order
            todo = [(j, (c[0], c[1], c[2], lim, pick[a:a + 250])) for j, (c, lim, pick) in enumerate(jobs) for a in range(0, len(pick), 250)]
            res = p.map(_some, [t for _, t in todo], chunksize=1)
            out = [[] for _ in jobs]
            for (j, _), r in zip(todo, res):
                out[j].append(r)
            return [np.concatenate(r) for r in out]
        free = go([(c, 1e18, np.arange(B)) for c in keys])
        F = {(c[0], c[3]): z for c, z in zip(keys, free)}
        jobs = []
        for q, c in enumerate(keys):
            for lim in LIMITS[:-1]:
                under = F[c[0], c[3]][:, 39] + PRICE <= lim
                some = np.random.default_rng(6000 + q).permutation(np.flatnonzero(under))[:100]
                jobs.append((c, lim, np.r_[np.flatnonzero(~under), some], len(some)))
        res = go([j[:3] for j in jobs])
    Z, n = {(k, pid, 1e18): z for (k, pid), z in F.items()}, 0
    for (c, lim, pick, m), r in zip(jobs, res):
        z = F[c[0], c[3]].copy()
        if m:
            assert np.array_equal(np.nan_to_num(r[-m:], nan=-1.0), np.nan_to_num(z[pick[-m:]], nan=-1.0))
        z[pick] = r
        Z[c[0], c[3], lim] = z
        n += m
    R._J["same"] = n
    return Z


def main(dd, gd, out, B, first=False):
    global LATCH
    LATCH, paces, nm = (0.0, PACES[:-1], "pocket_cap_first") if first else (2000.0, PACES, "pocket_cap")
    per, _ = R.edge_per(dd)
    for k, c, _ in EDGES:
        R._J[k] = G.load(dd, gd, cut=c, per=per)
    R._J["all"] = R.hist(R._J["full"], "all", B, R.N36, 604)
    R.say(f"A hard limit on your own money: {B:,} histories of 36 months from today's position, Topstep's call-up on; information, looked at after the round")
    if first:
        R.say("from the first payout on the business pays whenever it has the price, your own money only when it hasn't (the plan since Dec 22 2026, round 63)")
    R.say("never paid: no payout at all in 36 months; at the limit: no further purchase from the pocket would have been allowed")
    rows, Z = [], cells(B, paces)
    for k, _, words in EDGES:
        for pace, biz, pid in paces:
            R.say(f"\n{words}, a Lucid 25K every {pace} sessions" + (f" from your own money, every {biz} from the business" if biz else ""))
            R.say(f"{'':10s}{'year 1':>8s} {'3 years':>9s} {'worst 10%':>9s} {'best 10%':>9s} {'loses':>6s} | {'own money: typical':>18s} {'9 in 10':>8s} {'most':>8s} | {'never paid':>10s} {'at the limit':>13s}")
            for lim in LIMITS:
                z = Z[k, pid, lim]
                own = z[:, 39]
                assert (own <= lim + 1e-9).all()
                q = dict(id=f"{k}-{pid}-{'none' if lim > 1e17 else int(lim)}", edge=words, every=pid.replace("then", " then "), limit_usd="" if lim > 1e17 else int(lim),
                         year1_usd=round(float(np.median(z[:, 3]))), three_years_usd=round(float(np.median(z[:, 0]))), worst_tenth_usd=round(float(np.percentile(z[:, 0], 10))),
                         best_tenth_usd=round(float(np.percentile(z[:, 0], 90))), loses_pct=round(100 * float((z[:, 0] < 0).mean()), 1), own_usd=round(float(np.median(own))),
                         own_90_usd=round(float(np.percentile(own, 90))), own_most_usd=round(float(own.max())), never_paid_pct=round(100 * float(np.isnan(z[:, 2]).mean()), 1),
                         at_limit_pct=round(100 * float((own + PRICE > lim).mean()), 1))
                rows.append(q)
                R.say(f"{'no limit' if lim > 1e17 else f'${lim:,.0f}':10s}{q['year1_usd']:8,d} {q['three_years_usd']:9,d} {q['worst_tenth_usd']:9,d} {q['best_tenth_usd']:9,d} "
                      f"{q['loses_pct']:5.1f}% | {q['own_usd']:18,d} {q['own_90_usd']:8,d} {q['own_most_usd']:8,d} | {q['never_paid_pct']:9.1f}% {q['at_limit_pct']:12.1f}%")
    if not first:
        mixed(B)
    R.say(f"\nchecks: your own money never past the limit; {R._J['same']:,} histories that stay under their limit anyway, run with it all the same, end exactly as without one")
    with open(os.path.join(out, f"{nm}.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    R.save(out, f"{nm}.txt")


if __name__ == "__main__":
    assert E.OD_K == 0.05
    a = [x for x in sys.argv[1:] if x != "first"]
    main(a[0], a[1], a[2], int(a[3]) if len(a) > 3 else 2000, first="first" in sys.argv)
