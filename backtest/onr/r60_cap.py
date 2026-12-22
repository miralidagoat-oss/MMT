#!/usr/bin/env python3
"""Round 60, for information (Dec 22 2026, after the round): a hard limit on your own money, at four buying paces.

usage: ONR_OD_K=0.05 python3 -I r60_cap.py DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES]
The plan from today's position with a Lucid 25K evaluation every 3, 5 or 7 sessions, or every 7 while your own money pays and every 3 once the
business does (r60_sim's PRM[13]), Topstep's call-up on, on the same histories as risk.txt and info.txt, with r60_sim's PRM[8]: no purchase from the pocket that would take your own money in all past the limit. Whatever is open goes on, and the
business may still buy from what it earns. Without a limit the pocket pays again whenever nothing is open and the business is empty: that is
how every other figure of the round was made. Money made is after tax and after the pocket money; "loses" = less than nothing after 36 months.
Then the mixed pace alone goes through round 60's test (design and confirmation histories, without and with call-ups, the 205 real starts),
without a limit like every change of the round.
Checks: never more than the limit; and every history that stays under the limit without one ends exactly the same with one."""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_scale as R  # noqa: E402
import r61_gold as G  # noqa: E402

PRICE = 50.30
LIMITS = (500.0, 1000.0, 1500.0, 2000.0, 3000.0, 5000.0, 1e18)
PACES = ((3, 0, "3"), (5, 0, "5"), (7, 0, "7"), (7, 3, "7then3"))          # from the pocket, from the business (0: the same), id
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


def main(dd, gd, out, B):
    per, _ = R.edge_per(dd)
    for k, c, _ in EDGES:
        R._J[k] = G.load(dd, gd, cut=c, per=per)
    R._J["all"] = R.hist(R._J["full"], "all", B, R.N36, 604)
    R.say(f"A hard limit on your own money: {B:,} histories of 36 months from today's position, Topstep's call-up on; information, looked at after the round")
    R.say("never paid: no payout at all in 36 months; at the limit: no further purchase from the pocket would have been allowed")
    rows, same = [], 0
    for k, _, words in EDGES:
        for pace, biz, pid in PACES:
            R.say(f"\n{words}, a Lucid 25K every {pace} sessions" + (f" from your own money, every {biz} from the business" if biz else ""))
            R.say(f"{'':10s}{'year 1':>8s} {'3 years':>9s} {'worst 10%':>9s} {'best 10%':>9s} {'loses':>6s} | {'own money: typical':>18s} {'9 in 10':>8s} {'most':>8s} | {'never paid':>10s} {'at the limit':>13s}")
            Z = {}
            for lim in LIMITS:
                pl = R.plan((), call=True)
                pl[4][1], pl[4][8], pl[4][13] = pace, lim, biz
                Z[lim] = R.pocket(k, "all", pl)
            free = Z[1e18]
            for lim in LIMITS:
                z = Z[lim]
                own = z[:, 39]
                assert (own <= lim + 1e-9).all()
                under = free[:, 39] + PRICE <= lim
                assert np.array_equal(np.nan_to_num(z[under], nan=-1.0), np.nan_to_num(free[under], nan=-1.0))
                same += int(under.sum())
                q = dict(id=f"{k}-{pid}-{'none' if lim > 1e17 else int(lim)}", edge=words, every=pid.replace("then", " then "), limit_usd="" if lim > 1e17 else int(lim),
                         year1_usd=round(float(np.median(z[:, 3]))), three_years_usd=round(float(np.median(z[:, 0]))), worst_tenth_usd=round(float(np.percentile(z[:, 0], 10))),
                         best_tenth_usd=round(float(np.percentile(z[:, 0], 90))), loses_pct=round(100 * float((z[:, 0] < 0).mean()), 1), own_usd=round(float(np.median(own))),
                         own_90_usd=round(float(np.percentile(own, 90))), own_most_usd=round(float(own.max())), never_paid_pct=round(100 * float(np.isnan(z[:, 2]).mean()), 1),
                         at_limit_pct=round(100 * float((own + PRICE > lim).mean()), 1))
                rows.append(q)
                R.say(f"{'no limit' if lim > 1e17 else f'${lim:,.0f}':10s}{q['year1_usd']:8,d} {q['three_years_usd']:9,d} {q['worst_tenth_usd']:9,d} {q['best_tenth_usd']:9,d} "
                      f"{q['loses_pct']:5.1f}% | {q['own_usd']:18,d} {q['own_90_usd']:8,d} {q['own_most_usd']:8,d} | {q['never_paid_pct']:9.1f}% {q['at_limit_pct']:12.1f}%")
    mixed(B)
    R.say(f"\nchecks: your own money never past the limit; {same:,} histories that stay under their limit anyway end exactly as without one")
    with open(os.path.join(out, "pocket_cap.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    R.save(out, "pocket_cap.txt")


if __name__ == "__main__":
    assert E.OD_K == 0.05
    main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 2000)
