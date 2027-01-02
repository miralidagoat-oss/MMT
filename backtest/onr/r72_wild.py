#!/usr/bin/env python3
"""Round 72 (PREREG_R72.md, information only): the plan in wild markets and in wars.

usage: ONR_OD_K=0.05 python3 -I r72_wild.py R59_DATA_DIR VOL_DIR GPR_CSV OUT_FILE PART
  days        every session's result by volatility group, by VIX level, by the daily geopolitical risk index
  wars        the ten attacks of LPL Research's tables and the hot phase of the 2026 Iran war
  years0-5    the accounts: histories made only of sessions of one volatility group (0 calmest ... 4 wildest, 5 all sessions)
  why         added after the first result: is it the signals or the small account, which of the two trades, and the evaluations by period
  pause0-3    added after the first result: funded accounts that don't trade while the market is wild, one of the four periods each
VOL_DIR holds Cboe's VIX_History.csv and VXN_History.csv, GPR_CSV is Caldara and Iacoviello's daily index as day,gpr,acts,threats,ma30,ma7 (neither is committed)."""
import csv
import os
import sys
from datetime import datetime

import numpy as np
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r61_gold as G  # noqa: E402
import r68_simple as R  # noqa: E402
import r69_closer as C  # noqa: E402
import r71_free as F  # noqa: E402

PV = R.PV
WARS = (("Crimea", "2014-02-20"), ("Bombing of Syria", "2017-04-07"), ("North Korea missile crisis", "2017-07-28"), ("Saudi Aramco drone strike", "2019-09-14"), ("Iranian general killed", "2020-01-03"),
        ("Russia / Ukraine", "2022-02-17"), ("Israel-Hamas war", "2023-10-07"), ("Iran attacks Israel", "2024-04-14"), ("US and Israel attack Iran", "2025-06-21"), ("Iran's leader killed, the war", "2026-02-28"))
HOT = ("2026-03-02", "2026-04-07")
WAYS = {"normal plan": F.PLANS["BOOK"], "BUSY DAY": (F.FREE_E, F.BUSY, 0)}
NAMES = ("calmest fifth", "2nd", "3rd", "4th", "wildest fifth")


def closes(path):
    with open(path, newline="") as f:
        z = [(G.dn(datetime.strptime(r["DATE"], "%m/%d/%Y").strftime("%Y-%m-%d")), float(r["CLOSE"])) for r in csv.DictReader(f)]
    return np.array([a for a, _ in z]), np.array([b for _, b in z])


def before(days, series):
    """the last value dated before each day"""
    t, v = series
    return v[np.searchsorted(t, days) - 1]


def gpr(path):
    with open(path, newline="") as f:
        z = [(G.dn(f"{r['day'][:4]}-{r['day'][4:6]}-{r['day'][6:]}"), float(r["ma7"])) for r in csv.DictReader(f)]
    return np.array([a for a, _ in z]), np.array([b for _, b in z])


def results(X, ok, cost, slip=F.SLIP):
    """-> {plan: (dollars, size-free, trades)} of a fresh funded 25K's day and {plan: dollars of a fresh evaluation's day}"""
    path, fund, ev = np.zeros(1500), {}, {}
    A = X[0][ok]
    n = np.maximum(1.0, np.minimum(10.0, np.floor(350.0 / A + 0.5)))
    for w, (V, k, _) in WAYS.items():
        z = np.array([F.funded_day(X, r, F.plan(**k), 600.0, 19.0, cost[r], path, slip) for r in ok])
        fund[w] = (z[:, 0], z[:, 0] / (n * PV * A), z[:, 2])
        v = np.zeros(len(ok))
        for i, r in enumerate(ok):
            st = np.zeros(5)
            F.evaluation(X, st, r, V, cost[r], slip)
            v[i] = st[0]
        ev[w] = v
    return fund, ev


def boot(x, q, B=10000, block=20, seed=72):
    """the group's mean minus the mean of the others, and its standard error from blocks of 20 sessions"""
    g, n, m = np.random.default_rng(seed), len(x), len(x) // block + 1
    d = np.empty(B)
    for b in range(B):
        i = ((g.integers(0, n, m)[:, None] + np.arange(block)) % n).ravel()[:n]
        a, k = x[i], q[i]
        d[b] = a[k].mean() - a[~k].mean()
    return x[q].mean() - x[~q].mean(), d.std()


def verdict(d, se):
    return "better" if d / se >= 2 else "worse" if d / se <= -2 else "no clear difference"


def fifths(v):
    return np.searchsorted(np.quantile(v, (0.2, 0.4, 0.6, 0.8)), v, side="right")


def full(D, X):
    return np.array([r for r in np.flatnonzero(~np.isnan(D.adr) & (D.day >= G.dn("2011-01-03"))) if not X[1][r] and X[5][r, 3] > X[5][r, 2]])


def days(D, X, vol, gp, out):
    cost, ok = C.cost_of(D, 0.0), full(D, X)
    fund, ev = results(X, ok, cost)
    worse, _ = results(X, ok, cost, F.SLIP + 2.0)
    d, A = D.day[ok], X[0][ok]
    L = [f"{len(ok)} full sessions, {np.datetime64(int(d[0]), 'D')} to {np.datetime64(int(d[-1]), 'D')}"]

    def block(title, lab, names):
        L.append(title)
        for w in WAYS:
            a, s, t = fund[w]
            e = ev[w]
            L.append(f"  {w}: a fresh funded 25K's day, and a fresh evaluation's trade")
            L.append(f"    {'':24s}{'sessions':>9s}{'range':>7s}{'a day':>8s}{'in ranges':>11s}{'days won':>10s}{'worst day':>11s}{'best day':>10s}{'evaluation: trades':>20s}{'won':>6s}{'a trade':>9s}")
            for g in range(len(names)):
                q = lab == g
                if not q.any():
                    continue
                h = q & (abs(e) > 1e-9)
                L.append(f"    {names[g]:24s}{q.sum():9d}{A[q].mean():7.0f}{a[q].mean():8.1f}{s[q].mean():11.4f}{100 * (a[q] > 0).sum() / (t[q] > 0).sum():9.1f}%{a[q].min():11,.0f}{a[q].max():10,.0f}{h.sum():20d}{100 * (e[h] > 0).mean():5.0f}%{e[h].mean():9.1f}")
            L.append(f"    {'all':24s}{len(ok):9d}{A.mean():7.0f}{a.mean():8.1f}{s.mean():11.4f}{100 * (a > 0).sum() / (t > 0).sum():9.1f}%{a.min():11,.0f}{a.max():10,.0f}{(abs(e) > 1e-9).sum():20d}{100 * (e[abs(e) > 1e-9] > 0).mean():5.0f}%{e[abs(e) > 1e-9].mean():9.1f}")
        return L

    vxn, vix, gr = before(d, vol["VXN"]), before(d, vol["VIX"]), before(d, gp)
    lab = fifths(vxn)
    block(f"by VXN's last close before the session, five equal groups, limits {', '.join(f'{x:.1f}' for x in np.quantile(vxn, (0.2, 0.4, 0.6, 0.8)))}", lab, NAMES)
    top = lab == 4
    for w in WAYS:
        for nm, x in (("size-free", fund[w][1]), ("dollars", fund[w][0])):
            m, se = boot(x, top)
            L.append(f"  {w}, {nm}: wildest fifth minus the rest {m:+.4f} (standard error {se:.4f}, {m / se:+.1f}) -> {verdict(m, se)}")
        e = ev[w]
        h = abs(e) > 1e-9
        m, se = boot(e[h], top[h])
        L.append(f"  {w}, evaluation trade, dollars: wildest fifth minus the rest {m:+.1f} (standard error {se:.1f}, {m / se:+.1f}) -> {verdict(m, se)}")
        m, s = fund[w][1][top].mean(), worse[w][1][top].mean()
        L.append(f"  {w}: the wildest fifth with every market and stop fill 2 points worse: {worse[w][0][top].mean():.1f} dollars a day instead of {fund[w][0][top].mean():.1f}, size-free {s:.4f} instead of {m:.4f}")
    for a, b, nm in ((2011, 2019, "Jan 2011 - Nov 2019"), (2019, 2022, "Dec 2019 - Nov 2022"), (2022, 2026, "Dec 2022 - Nov 2026")):
        q = (d >= G.dn(f"{a}-01-01" if a == 2011 else f"{a}-12-01")) & (d < G.dn(f"{b}-12-01"))
        L.append(f"  {nm}: " + "; ".join(f"{w} wildest {fund[w][1][q & top].mean():+.4f} ({(q & top).sum()} sessions), the rest {fund[w][1][q & ~top].mean():+.4f}" for w in WAYS))
    lv = np.searchsorted((15.0, 20.0, 30.0), vix, side="right")
    block("by VIX's last close before the session", lv, ("VIX under 15", "15 to 20", "20 to 30", "30 and more"))
    lab = fifths(gr)
    block(f"by the daily geopolitical risk index (7-day average up to the day before), five equal groups, limits {', '.join(f'{x:.0f}' for x in np.quantile(gr, (0.2, 0.4, 0.6, 0.8)))}", lab, ("least war news", "2nd", "3rd", "4th", "most war news"))
    top = lab == 4
    for w in WAYS:
        m, se = boot(fund[w][1], top)
        L.append(f"  {w}, size-free: most war news minus the rest {m:+.4f} (standard error {se:.4f}, {m / se:+.1f}) -> {verdict(m, se)}")
        e = ev[w]
        h = abs(e) > 1e-9
        m, se = boot(e[h], top[h])
        L.append(f"  {w}, evaluation trade, dollars: most war news minus the rest {m:+.1f} (standard error {se:.1f}, {m / se:+.1f}) -> {verdict(m, se)}")
    for v, nm in ((vol["VXN"][1][-1], "VXN"), (vol["VIX"][1][-1], "VIX")):
        z = vxn if nm == "VXN" else vix
        L.append(f"now: {nm} {v:.2f} on {np.datetime64(int(vol[nm][0][-1]), 'D')}, higher than {100 * (z < v).mean():.0f}% of these sessions")
    L.append(f"now: an average range of 539 points, higher than {100 * (A < 539.34).mean():.0f}% of these sessions at today's price level")
    np.savez(os.path.splitext(out)[0] + "_raw.npz", day=d, vxn=vxn, vix=vix, gpr=gr, adr=A, **{f"{k}_{w.split()[0]}": v for w in WAYS for k, v in (("usd", fund[w][0]), ("free", fund[w][1]), ("n", fund[w][2]), ("ev", ev[w]))})
    return L


def wars(D, X, vol, gp, out):
    cost, ok = C.cost_of(D, 0.0), full(D, X)
    fund, ev = results(X, ok, cost)
    d = D.day[ok]
    vxn = before(d, vol["VXN"])
    first = [int(np.searchsorted(d, G.dn(t))) for _, t in WARS]
    L = ["the ten attacks of LPL Research's two tables since 2011: dollars of one funded 25K that starts every day fresh, and of a fresh evaluation's trade"]
    L.append(f"  {'':32s}{'first session':>14s}{'VXN before':>11s}" + "".join(f"{w + ', ' + str(n):>18s}" for w in WAYS for n in ("first", "5", "20")) + f"{'evaluation, 20':>16s}")
    for (nm, t), i in zip(WARS, first):
        L.append(f"  {nm:32s}{str(np.datetime64(int(d[i]), 'D')):>14s}{vxn[i]:11.1f}" + "".join(f"{fund[w][0][i:i + n].sum():18,.0f}" for w in WAYS for n in (1, 5, 20)) + f"{ev['normal plan'][i:i + 20].sum():16,.0f}")
    g = np.random.default_rng(72)
    for w in WAYS:
        for n, lab in ((1, "the first session"), (5, "the first 5"), (20, "the first 20")):
            for nm, x in (("dollars", fund[w][0]), ("size-free", fund[w][1]), ("evaluation, dollars", ev[w])):
                c = np.concatenate(([0.0], np.cumsum(x)))
                s = c[n:] - c[:-n]
                a = np.mean([s[i] for i in first])
                z = s[g.integers(0, len(s), (10000, len(first)))].mean(1)
                p = 100 * (z < a).mean()
                L.append(f"  {w}, {lab}, {nm}: {a:,.3f} on average, {sum(s[i] > 0 for i in first)} of {len(first)} above zero; ten random windows {z.mean():,.3f}; better than {p:.0f}% of them -> {'better' if p > 95 else 'worse' if p < 5 else 'no clear difference'}")
    a, b = np.searchsorted(d, G.dn(HOT[0])), np.searchsorted(d, G.dn(HOT[1]), side="right")
    n = b - a
    L.append(f"the hot phase of the 2026 Iran war, {HOT[0]} to {HOT[1]}, {n} full sessions")
    for w in WAYS:
        x, t, e = fund[w][0], fund[w][2], ev[w]
        c = np.concatenate(([0.0], np.cumsum(x)))
        s = (c[n:] - c[:-n])[np.searchsorted(d, G.dn("2022-12-01")):]
        h = abs(e[a:b]) > 1e-9
        L.append(f"  {w}: ${x[a:b].sum():,.0f}, {(x[a:b] > 0).sum()} days won of {(t[a:b] > 0).sum()} with a trade, worst {x[a:b].min():,.0f}, best {x[a:b].max():,.0f}; better than {100 * (s < x[a:b].sum()).mean():.0f}% of all {n}-session stretches since Dec 2022 (their average ${s.mean():,.0f}); "
                 f"evaluation trades {h.sum()}, won {(e[a:b][h] > 0).sum()}, ${e[a:b].sum():,.0f}")
    L.append("  day by day (normal plan / BUSY DAY / evaluation): " + ", ".join(f"{str(np.datetime64(int(d[i]), 'D'))[5:]} {fund['normal plan'][0][i]:+.0f} / {fund['BUSY DAY'][0][i]:+.0f} / {ev['normal plan'][i]:+.0f}" for i in range(a, b)))
    return L


def years(D, X, vol, q, B=2000):
    ok = np.flatnonzero(~np.isnan(D.adr) & (D.day >= G.dn("2011-01-03")))
    ix = ok if q == 5 else ok[fifths(before(D.day[ok], vol["VXN"])) == q]
    H, L = R.blocks(ix, B, R.DAYS, 72), []
    for cut in (0.0, 0.25):
        cost = C.cost_of(D, cut)
        for w, way in WAYS.items():
            z = F.run(X, H, cost, way)
            L.append(f"  {NAMES[q] if q < 5 else 'all sessions':15s}{'full edge' if not cut else 'a quarter gone':16s}{w:13s}{len(ix):6d} sessions, range {np.nanmean(X[0][ix]):4.0f}: average {z[:, 2].mean():7,.0f} (+-{z[:, 2].std() / B ** 0.5:.0f}), typical {np.median(z[:, 2]):7,.0f}, below zero {100 * (z[:, 2] < 0).mean():4.1f}%, "
                     f"passed {100 * z[:, 4].sum() / (z[:, 4] + z[:, 8]).sum():4.1f}% of the finished evaluations, paid once {100 * z[:, 6].sum() / z[:, 4].sum():4.1f}% of the funded accounts, {z[:, 5].mean():.2f} payouts, evaluations bought {z[:, 3].mean():.1f}, first payout after {R.med(z[:, 0])} sessions")
    return L


def why(D, X, vol):
    cost, ok, path = C.cost_of(D, 0.0), full(D, X), np.zeros(1500)
    d, A = D.day[ok], X[0][ok]
    vxn, vix = before(d, vol["VXN"]), before(d, vol["VIX"])
    lab, n = fifths(vxn), np.maximum(1.0, np.minimum(10.0, np.floor(350.0 / A + 0.5)))
    L = ["a fresh funded day by VXN's fifth, calmest to wildest, and at a VIX of 30 or more; 'no limits': the same without the 25K's $600 a day, every stop at its normal distance"]
    for nm, k in (("normal plan", {}), ("normal plan, 6:35 only", dict(t730=0)), ("normal plan, 7:30 only", dict(t635=0)), ("BUSY DAY", F.BUSY), ("BUSY DAY, 6:35 only", dict(F.BUSY, t730=0)), ("BUSY DAY, 7:30 only", dict(F.BUSY, t635=0))):
        for room, t in ((600.0, "in a 25K"), (1e9, "no limits")):
            u = np.array([F.funded_day(X, r, F.plan(**k), room, 19.0, cost[r], path, F.SLIP)[0] for r in ok])
            s = u / (n * PV * A)
            m, se = boot(s, lab == 4)
            L.append(f"  {nm:24s}{t:10s} dollars a day " + " ".join(f"{u[lab == g].mean():6.1f}" for g in range(5)) + "   size-free " + " ".join(f"{s[lab == g].mean():7.4f}" for g in range(5)) + f"   wildest minus the rest {m:+.4f} ({m / se:+.1f} standard errors)   VIX 30+ {u[vix >= 30].mean():6.1f} (+-{u[vix >= 30].std() / (vix >= 30).sum() ** 0.5:.1f})")
    e = np.zeros(len(ok))
    for i, r in enumerate(ok):
        st = np.zeros(5)
        F.evaluation(X, st, r, F.NOW_E, cost[r], F.SLIP)
        e[i] = st[0]
    h = abs(e) > 1e-9
    for a, b, nm in (("2011-01-01", "2019-12-01", "Jan 2011 - Nov 2019"), ("2019-12-01", "2022-12-01", "Dec 2019 - Nov 2022"), ("2022-12-01", "2026-12-01", "Dec 2022 - Nov 2026")):
        q, top = (d >= G.dn(a)) & (d < G.dn(b)) & h, lab == 4
        L.append(f"  evaluation trades, {nm}: wildest fifth {(q & top).sum()} trades, {100 * (e[q & top] > 0).mean():.0f}% won, ${e[q & top].mean():.1f} a trade; the rest {(q & ~top).sum()}, {100 * (e[q & ~top] > 0).mean():.0f}%, ${e[q & ~top].mean():.1f}")
    L.append("  a stop of a quarter of the range on one MNQ, by fifth: " + ", ".join(f"${0.5 * A[lab == g].mean():.0f}" for g in range(5)))
    return L


@njit(cache=True)
def business(X, rec, V, P, cost, gap, most, slip, skip):
    """r71_free.business with funded accounts that don't trade on the sessions marked in skip (the evaluations go on)"""
    st, state, got, path = np.zeros((5, 5)), np.zeros(5, np.int64), np.zeros(5), np.zeros(1500)
    out, due = np.array([9999.0, 9999.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]), 0.0
    for k in range(len(rec)):
        r = rec[k]
        if k >= due and out[3] < most:
            for i in range(5):
                if state[i] == 0:
                    state[i], st[i, :], got[i] = 1, 0.0, 0.0
                    out[2] -= F.PRICE
                    out[3] += 1
                    due += gap
                    break
        for i in range(5):
            if state[i] == 1:
                x = F.evaluation(X, st[i], r, V, cost[r], slip)
                if x == -1:
                    state[i] = 0
                    out[8] += 1
                elif x == 1:
                    state[i], st[i, :] = 2, 0.0
                    out[4] += 1
            elif state[i] == 2 and not skip[r]:
                out[7] += 1
                x, amt = F.fund(X, st[i], r, P, cost[r], path, slip)
                if amt > 0:
                    out[5] += 1
                    out[2] += 0.9 * amt
                    out[6] += got[i] == 0
                    got[i] = 1
                    if out[5] <= 2:
                        out[int(out[5]) - 1] = k + 1
                if x != 0:
                    state[i] = 0
    return out


def pause(D, X, vol, q, B=2000):
    parts = {**F.OLD, **F.HALVES}
    h = list(parts)[q]
    ix = C.halves(D, parts)[h]
    H, limit = R.blocks(ix, B, R.DAYS, 69), np.quantile(before(D.day[full(D, X)], vol["VXN"]), 0.8)
    vxn, vix, L = before(D.day, vol["VXN"]), before(D.day, vol["VIX"]), []
    for cut in (0.0, 0.25) if q > 1 else (0.0,):
        cost = C.cost_of(D, cut)
        for w, (V, k, _) in WAYS.items():
            z0 = None
            for nm, skip in (("trades always", np.zeros(D.K, bool)), (f"funded accounts pause above VXN {limit:.1f}", vxn > limit), ("pause at VIX 30 and more", vix >= 30.0)):
                z = np.array([business(X, rec, V, F.plan(**k), cost, 7.0, 19, F.SLIP, skip) for rec in H])
                if z0 is None:
                    z0 = z
                    assert abs(z[:, :9] - F.run(X, H, cost, WAYS[w])[:, :9]).max() < 1e-6                        # without a pause it is round 71's engine, every history
                e = z[:, 2] - z0[:, 2]
                L.append(f"  {h}, {'full edge' if not cut else 'a quarter gone'}, {w}, {nm:40s}{100 * skip[ix].mean():5.1f}% of the sessions: average {z[:, 2].mean():7,.0f} ({e.mean():+6,.0f} +-{e.std() / B ** 0.5:.0f}), typical {np.median(z[:, 2]):7,.0f}, below zero {100 * (z[:, 2] < 0).mean():4.1f}%, {z[:, 5].mean():.2f} payouts")
    return L


def main(gd, vd, gcsv, out, part):
    D, X, _ = F.load(gd)
    vol = {k: closes(os.path.join(vd, k + "_History.csv")) for k in ("VIX", "VXN")}
    gp = gpr(gcsv)
    L = (days(D, X, vol, gp, out) if part == "days" else wars(D, X, vol, gp, out) if part == "wars" else why(D, X, vol) if part == "why" else pause(D, X, vol, int(part[-1])) if part[:-1] == "pause" else years(D, X, vol, int(part[-1])))
    with open(out, "w") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:6])
