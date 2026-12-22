#!/usr/bin/env python3
"""Round 60, steps 3-4 checked a second time with plain Python: the money outside the business (index fund, own account, tax, goals),
the first three years of the ten-year runs against the 36-month runs, and the stop rule's sessions.

usage: ONR_OD_K=0.05 python3 -I r60_scale_check.py DATA_DIR R59_DATA_DIR"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r60_scale as R  # noqa: E402
import r60_sim as M  # noqa: E402
import r61_gold as G  # noqa: E402


def outside(spare, pocket, units, days, how, per, share):
    """the same rules written without numba, on Python lists: the account's money, one session after another"""
    cash_in = 0.0                       # what has left the business so far
    acct = 0.0
    year_gain, losses = 0.0, 0.0
    months_done, years_done = 0, 0
    wealth, goals = [], {}
    last = len(spare) - 1
    for i, (s, u, d) in enumerate(zip(spare, units, days)):
        before = acct
        made = 0.0
        if how in (1, 2) and i > 0:
            idx = before if how == 1 else before * (1 - share)
            made += idx * (math.pow(1.07, (d - days[i - 1]) / 365.25) - 1)
        if how == 2:
            contracts = min(500, math.floor(before * share / per))
            made += contracts * u
            if before + made < 0:
                made = -before
        acct = before + made
        year_gain += made
        age = d - days[0]
        if math.floor(age / 30.44) > months_done or i == last:
            months_done = math.floor(age / 30.44)
            want = (s - 20000.0 if s > 20000.0 else 0.0) - cash_in
            if want < -acct:
                want = -acct
            acct += want
            cash_in += want
        m = min(math.floor(age / 30.44), len(pocket) - 1)
        if (math.floor(age / 365.25) > years_done or i == last) and years_done < 10:
            total = year_gain + losses
            if total > 0:
                acct -= 0.3 * total
                losses = 0.0
            else:
                losses = total
            year_gain = 0.0
            wealth.append(s - cash_in + acct - pocket[m])
            years_done += 1
        owed = 0.3 * max(year_gain + losses, 0.0)
        now = s - cash_in + acct - pocket[m] - owed
        for g in (1e5, 1e6, 1e7):
            if g not in goals and now >= g:
                goals[g] = age
    return wealth + [float("nan")] * (10 - len(wealth)), [goals.get(g, -1) for g in (1e5, 1e6, 1e7)]


def trips(x, mu, sd, line):
    c = 0.0
    for i, v in enumerate(x):
        c = max(0.0, c + (mu / (sd * sd)) * (mu / 2 - v))
        if c >= line:
            return i
    return len(x)


def main(dd, gd, B=60):
    per, _ = R.edge_per(dd)
    D = G.load(dd, gd, cut=0.25, per=per)
    R._J["x"] = D
    cal, mon = R.long_calendar(D, G.dn("2019-12-02"), 11)
    R._J["ten"] = H = R.hist(D, "all", B, 2640, 77)
    n = int(np.searchsorted(cal, cal[0] + 3653))
    u = [float(D.leg[k, 0]) + (0.0 if D.half[k] else float(D.leg[k, 1] + D.leg[k, 2])) for k in range(D.K)]
    worst = 0.0
    count = 0
    for opts, kw in ((("V5",), {}), ((), dict(gone=0))):
        pl = R.plan(opts, call=True, **kw)
        z = R._ten(("x", pl, 0, B, cal, mon))
        X, LV, ST, FP, prm = pl
        p = M.base_prm()
        for q, v in prm.items():
            p[q] = v
        for i in range(B):
            sp, when = np.zeros(n), np.full(16, -1.0)
            _, tab, _ = M.run_plan(D.tup(), X, H[i], cal, mon, 0, n, LV, ST, FP, p, D.slip, D.comm, R.MONTHS10, sp, when)
            for w, (_, how, step, share) in enumerate(R.WAYS):
                y, g = outside(sp.tolist(), tab[:, 1].tolist(), [u[k] for k in H[i][:n]], [int(c) for c in cal[:n]], how, step, share)
                a = np.r_[z[i, w, :10], z[i, w, 10:13]]
                b = np.array(y + g, float)
                worst = max(worst, np.nanmax(np.abs(a - b) / np.maximum(1.0, np.abs(b))))
                count += 13
        # three years of the ten against the 36-month run of the same history
        r = R.run(D, pl, H[:, :R.N36], cal=cal, mon=mon)
        s3 = np.array([z[i, 0, 2] for i in range(B)])
        gap = np.abs(s3 - r[:, 2])
        print(f"plan {opts or 'today'} {kw}: year 3 of ten years against the 36-month run: median gap ${np.median(gap):,.0f} "
              f"(one takes the last session of month 36, the other the first one after 3 years), medians ${np.median(s3):,.0f} / ${np.median(r[:, 2]):,.0f}")
    print(f"the money outside: {count:,} figures, largest relative difference {worst:.1e}")
    mu, sd, line = 0.0652, 0.5556, 2.203
    t = R.meter_trips(D, H[:, :R.N36], mu, sd, line)
    x = [0.0 if np.isnan(D.adr[k]) else u[k] / (2 * float(D.adr[k])) for k in range(D.K)]
    t2 = [trips([x[k] for k in h[:R.N36]], mu, sd, line) for h in H]
    print(f"stop rule: {sum(int(a != b) for a, b in zip(t, t2))} of {len(t2)} stop sessions differ")
    assert worst < 1e-9 and list(t) == t2


if __name__ == "__main__":
    main(*sys.argv[1:3])
