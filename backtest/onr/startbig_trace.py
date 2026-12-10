#!/usr/bin/env python3
"""Where a big start's extra year-3 money comes from (startbig.py, Dec 10 2026): every payout of every funded account in
year 3, by firm and size and by the year the account was opened, for the ladder and one big start.

usage: ONR_OD_K=0.05 python3 -I startbig_trace.py FUT_DATA_DIR [WAY_INDEX] [SLIP_TICKS]
       (WAY_INDEX: startbig.WAYS index, default 10 = "150K, $15,000"; SLIP_TICKS default 0.75)
Runs 21 starts (every 10th of startbig.py's 205, Dec 2019 - Nov 2023) single-process and prints, per start on average,
the year-3 payouts to you (90% of each) and their number.
"""
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import startbig as SB  # noqa: E402

LOG = []


def kind(kw):
    if "rules" in kw:
        return "Topstep " + {2000.0: "25K", 3000.0: "50K", 9000.0: "150K"}[kw["rules"]["target"]]
    return f"Lucid {kw['size']}K"


def traced(S_, **kw):
    a = SB.PO.FA(S_, **kw)
    tag, st = kind(kw), {"d0": None}
    step0 = a.step

    def step(d):
        if st["d0"] is None:
            st["d0"] = int(d)
        evn, amt = step0(d)
        if amt > 0:
            LOG.append((tag, st["d0"], int(d), amt))
        return evn, amt
    a.step = step
    return a


def main(fd, way, slip_ticks):
    slip = 0.25 * slip_ticks
    SB.PO.X.init(fd, slip)
    SB.F8.PS._init("fut", fd)
    SB.F8.CONFIGS = tuple(SB.F8.CONFIGS) + ("L50f",)
    SB.PO.G["slip"] = slip
    SB.PO.G["base_fk"] = {c: dict(SB.F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(SB.F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    SB.F8.FundedAccount = traced
    S = SB.F8.PS._S["S"]
    pick = SB.F8.PS.starts(S, SB.F8.PS.FUT_FIRST, "2023-11", every=5)[::10]
    ways = [0, way]
    agg = {w: collections.defaultdict(float) for w in ways}
    cnt = {w: collections.defaultdict(int) for w in ways}
    for k in pick:
        d0 = int(S.days[k])
        y1, y2, y3 = d0 + 12 * 30.44, d0 + 24 * 30.44, d0 + 36 * 30.44
        for w in ways:
            LOG.clear()
            SB.job((w, k))
            for tag, dopen, d, amt in LOG:
                if y2 < d <= y3:
                    age = "opened in year 3" if dopen > y2 else ("opened in year 2" if dopen > y1 else "opened in year 1")
                    agg[w][(tag, age)] += 0.9 * amt / len(pick)
                    cnt[w][(tag, age)] += 1
    for w in ways:
        print(f"== {SB.WAYS[w][0]}: year-3 payouts to you (90%), mean per start over {len(pick)} starts, by account "
              f"and the year it was opened")
        tot = 0.0
        for key in sorted(agg[w]):
            print(f"   {key[0]:13s} {key[1]:17s} ${agg[w][key]:>10,.0f}   payouts {cnt[w][key] / len(pick):6.1f}")
            tot += agg[w][key]
        print(f"   total ${tot:,.0f}")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 10, float(sys.argv[3]) if len(sys.argv) > 3 else 0.75)
