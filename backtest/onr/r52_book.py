#!/usr/bin/env python3
"""Round 52 (PREREG_R52.md): a second book around the noise area, built from entire other strategies on 2011-18 and
judged once on 2019-26.

usage: python3 -I r52_book.py NQ_CFD_DIR GOLD_CRUDE_DIR NQ1619_DIR MNQ_DIR FX_DIR OUT_DIR   (round 44's folders)
"""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r40_hunt as H  # noqa: E402
import r44_lit as L  # noqa: E402
import r51_noisebook as N51  # noqa: E402

DES, TST = ("2011-01-01", "2018-12-31"), ("2019-01-01", "2026-11-13")
HALVES = (("2019-01-01", "2022-12-31"), ("2023-01-01", "2026-11-13"))
T_MIN, GAIN, RHO, MAX_SLEEVES = 2.0, 0.05, 0.30, 6
HERE = os.path.dirname(os.path.abspath(__file__))


def dint(s):
    return int(np.datetime64(s, "D").astype(np.int64))


def series_of(M, unit):
    return {int(d): float(u) for d, u, o in zip(M.days, unit, M.ok) if o}


def sharpe_on(vec, mask):
    return L.sharpe(vec[mask])


def greedy(cands, core, days, mask):
    """cands: {name: (vector over days, family-market key)}; returns the sleeves in the order added, with the Sharpe"""
    book = [core]
    keys = {cands[core][1]}
    cur = cands[core][0].copy()
    trail = [(core, sharpe_on(cur, mask))]
    while len(book) < MAX_SLEEVES:
        best, best_s = None, None
        for nm, (v, key) in cands.items():
            if nm in book or key in keys:
                continue
            if any(abs(np.corrcoef(v[mask], cands[b][0][mask])[0, 1]) > RHO for b in book):
                continue
            s = sharpe_on((cur * len(book) + v) / (len(book) + 1), mask)
            if best_s is None or s > best_s:
                best, best_s = nm, s
        if best is None or best_s < trail[-1][1] + GAIN:
            break
        cur = (cur * len(book) + cands[best][0]) / (len(book) + 1)
        book.append(best)
        keys.add(cands[best][1])
        trail.append((best, best_s))
    return trail


def greedy_plain(cands, core, days, mask):
    """the same build written again with lists and explicit sums"""
    idx = [i for i, m in enumerate(mask) if m]

    def sh(vals):
        n = len(vals)
        mu = sum(vals) / n
        sd = (sum((x - mu) ** 2 for x in vals) / (n - 1)) ** 0.5
        return mu / sd * 252 ** 0.5 if n > 20 and sd > 0 else 0.0

    def corr(a, b):
        n = len(a)
        ma, mb = sum(a) / n, sum(b) / n
        cov = sum((x - ma) * (y - mb) for x, y in zip(a, b))
        va = sum((x - ma) ** 2 for x in a)
        vb = sum((y - mb) ** 2 for y in b)
        return cov / (va * vb) ** 0.5

    col = {nm: [float(v[i]) for i in idx] for nm, (v, _) in cands.items()}
    book, keys = [core], {cands[core][1]}
    total = list(col[core])
    s_now = sh(total)
    order = [core]
    while len(book) < MAX_SLEEVES:
        pick, pick_s = None, None
        for nm in cands:
            if nm in book or cands[nm][1] in keys:
                continue
            if any(abs(corr(col[nm], col[b])) > RHO for b in book):
                continue
            s = sh([(t * len(book) + x) / (len(book) + 1) for t, x in zip(total, col[nm])])
            if pick_s is None or s > pick_s:
                pick, pick_s = nm, s
        if pick is None or pick_s < s_now + GAIN:
            break
        total = [(t * len(book) + x) / (len(book) + 1) for t, x in zip(total, col[pick])]
        book.append(pick)
        keys.add(cands[pick][1])
        s_now = pick_s
        order.append(pick)
    return order


def main(dcfd, dgc, dnq, dmnq, dfx, out):
    os.makedirs(out, exist_ok=True)
    MK = H.load_all(dcfd, dgc, dnq, dmnq, dfx, markets=H.MKTS + H.MKTS2)
    lines = ["Round 52 (PREREG_R52.md)", ""]
    ser, keyof = {}, {}
    # the core: the noise area on the Nasdaq at the paper's setting (round 51)
    M = MK["NQ"]
    cache = {("sig", 30, 14): N51.sigma(M, N51.CHKS[30], 14), ("tw", 30): N51.twap(M, N51.CHKS[30])}
    pts, ntr, _, _ = N51.run_cfg(M, (14, 1.0, 30, 0), cache)
    core_u = L.units(M, pts, ntr)
    a = L.s_noise(M)
    assert np.array_equal(a[0], pts) and np.array_equal(a[1], ntr)
    CORE = "core: noise area, Nasdaq (14 sessions, x1, every 30 minutes, band exit)"
    ser[CORE], keyof[CORE] = series_of(M, core_u), "noise|NQ"
    # round 40's grid
    old = {r["id"]: r for r in csv.DictReader(open(os.path.join(HERE, "results_mnq_dec2", "results_r40", "design_all.csv")))}
    cfgs = H.configs()
    assert len(cfgs) == len(old) == 2540
    n_keep = 0
    for c in cfgs:
        Mc = MK[c["mkt"]]
        pts, ntr, _, _ = H.run_config(MK, c)
        usd, unit = H.per_session(Mc, pts, ntr)
        t = H.tstat(unit[H.period_mask(Mc, DES)])
        assert f"{t:.3f}" == f"{float(old[c['id']]['design_t']):.3f}", (c["id"], t, old[c["id"]]["design_t"])
        if t >= T_MIN:
            nm = "r40: " + c["id"]
            ser[nm], keyof[nm] = series_of(Mc, unit), f"F{c['fam']}|{c['mkt']}"
            n_keep += 1
    lines.append(f"check: round 40's design t reproduced for all {len(cfgs):,} settings; {n_keep} have design t >= {T_MIN}")
    # round 44's other six published strategies
    lit = {}
    two = ("ES", "NQ")
    lit["r44: overnight drift"] = L.by_day([(MK[m].days, L.units(MK[m], *L.s_overnight(MK[m])[:2]), MK[m].ok) for m in two])
    lit["r44: time-series momentum"] = L.by_day([(MK[m].days, L.units(MK[m], *L.s_tsmom(MK[m])[:2]), MK[m].ok) for m in MK])
    lit["r44: intraday momentum"] = L.by_day([(MK[m].days, L.units(MK[m], *L.s_intraday(MK[m])[:2]), MK[m].ok) for m in two])
    lit["r44: turn of the month"] = L.by_day([(MK[m].days, L.units(MK[m], *L.s_tom(MK[m])[:2]), MK[m].ok) for m in two])
    lit["r44: opening range breakout"] = L.by_day([(MK[m].days, L.units(MK[m], *L.s_orb(MK[m])[:2]), MK[m].ok) for m in two])
    vm, _, _ = L.s_volman(MK["ES"])
    lit["r44: volatility-managed long"] = {int(d): float(v) for d, v, o in zip(MK["ES"].days, vm, MK["ES"].ok) if o}
    want44 = {"r44: overnight drift": (-0.12, 0.61), "r44: time-series momentum": (-0.87, -0.68),
              "r44: intraday momentum": (-2.58, -1.37), "r44: turn of the month": (-0.08, 0.45),
              "r44: opening range breakout": (-0.45, 0.49), "r44: volatility-managed long": (-0.25, 0.17)}
    for nm, s in lit.items():
        s1 = L.sharpe(list(L.in_period(s, DES).values()))
        s2 = L.sharpe(list(L.in_period(s, TST).values()))
        assert (f"{s1:+.2f}", f"{s2:+.2f}") == tuple(f"{x:+.2f}" for x in want44[nm]), (nm, s1, s2)
        if s1 > 0:
            ser[nm], keyof[nm] = s, nm
    lines.append("check: round 44's six published strategies reproduce its Sharpes; kept (design Sharpe > 0): " +
                 (", ".join(k for k in lit if k in ser) or "none"))
    # one day axis for everything
    days = np.array(sorted(set().union(*[set(s) for s in ser.values()])), np.int64)
    pos = {d: i for i, d in enumerate(days)}
    cands = {}
    for nm, s in ser.items():
        v = np.zeros(len(days))
        for d, x in s.items():
            v[pos[d]] = x
        cands[nm] = (v, keyof[nm])
    iso = np.array([str(np.datetime64(int(d), "D")) for d in days])
    mD = (iso >= DES[0]) & (iso <= DES[1])
    r51 = (N51.sh(M, core_u, N51.DESIGN), N51.sh(M, core_u, N51.TEST))
    assert (f"{r51[0]:+.2f}", f"{r51[1]:+.2f}") == ("+0.27", "+0.90"), r51
    core_tst = sharpe_on(cands[CORE][0], (iso >= TST[0]) & (iso <= TST[1]))
    lines.append(f"check: the core equals round 44's s_noise on every Nasdaq session and reproduces round 51's Sharpes "
                 f"({r51[0]:+.2f} on 2011-18, {r51[1]:+.2f} on 2019-26); on the book's day axis ({len(days)} days, other "
                 f"markets' extra sessions count 0) its test Sharpe is {core_tst:+.2f}")
    trail = greedy(cands, CORE, days, mD)
    assert [t[0] for t in trail] == greedy_plain(cands, CORE, days, mD)
    lines.append("check: the greedy build written again in plain Python picks the same sleeves in the same order")
    lines.append("")
    lines.append(f"The build on 2011-18 ({len(cands) - 1} candidates):")
    for nm, s in trail:
        lines.append(f"  + {nm}: book design Sharpe {s:+.2f}")
    book = [t[0] for t in trail]
    vec = np.mean([cands[b][0] for b in book], axis=0)
    masks = {p: (iso >= p[0]) & (iso <= p[1]) for p in (TST,) + HALVES}
    res = [sharpe_on(vec, masks[p]) for p in (TST,) + HALVES]
    lines.append("")
    lines.append("Test, once (2019 - Nov 13 2026; 2019-22; 2023-26):")
    for b in book:
        lines.append(f"  {b}: " + "; ".join(f"{sharpe_on(cands[b][0], masks[p]):+.2f}" for p in (TST,) + HALVES))
    onr = {int(np.datetime64(r["session"], "D").astype(np.int64)): float(r["all_three"])
           for r in csv.DictReader(open(os.path.join(HERE, "results_mnq_dec2", "results_r47", "daily_series.csv")))
           if r["period"] == "MNQ 2019-26" and r["session"] <= TST[1]}
    common = [i for i, d in enumerate(days) if int(d) in onr and masks[TST][i]]
    rho = float(np.corrcoef(vec[common], [onr[int(days[i])] for i in common])[0, 1])
    ok = res[0] >= 1.0 and res[1] > 0 and res[2] > 0 and res[0] > core_tst
    lines.append(f"  the book ({len(book)} sleeves at equal risk): {res[0]:+.2f}; {res[1]:+.2f}; {res[2]:+.2f}; the core alone "
                 f"{core_tst:+.2f}; daily correlation with ONR {rho:+.2f} ({len(common)} sessions)")
    lines.append("decision: " + ("PASSES step 1 (step 2: its own evaluation and funded accounts, your plan, and Lucid's "
                                 "hedging rule, as a new round)" if ok else "fails step 1"))
    with open(os.path.join(out, "candidates.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["candidate", "key", "design_sharpe", "test_sharpe", "corr_with_core_design"])
        for nm, (v, key) in cands.items():
            w.writerow([nm, key, f"{sharpe_on(v, mD):.3f}", f"{sharpe_on(v, masks[TST]):.3f}",
                        f"{np.corrcoef(v[mD], cands[CORE][0][mD])[0, 1]:.3f}"])
    txt = "\n".join(lines) + "\n"
    open(os.path.join(out, "decision.txt"), "w").write(txt)
    print(txt, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:7])
