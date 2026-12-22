#!/usr/bin/env python3
"""Round 60, for information (Dec 22 2026, after the round): the ten-year table with an index fund that really moves.

usage: ONR_OD_K=0.05 python3 -I r60_index.py DATA_DIR R59_DATA_DIR ES_RAW_NPZ OUT_DIR [HISTORIES]
ES_RAW_NPZ: the S&P futures at the prices really traded (prep_fresh.py's SPFUT_raw.npz). The plan's own S&P file is joined at the rolls by
adding the gap, which keeps every move in points but lifts the old levels, so a session's move in percent is points / the real level.
ten_years.txt counts the index fund as a steady 7% a year, so its worst fall is 0. Here it moves with the S&P 500: in every session of a
history the index half makes that session's real move from close to close, shifted by a constant so that the average history still makes 7% a year.
The plan is the recommended pace (V5, call-ups on), the histories, taxes and rules are ten_years.txt's.
"fall" is the deepest drop of the money outside the business from its high, deposits and withdrawals left out.
Checks: with the steady 7% every figure of ten_years.npz comes out again; the shifted moves average 7% a year; plain Python agrees."""
import json
import os
import sys
from multiprocessing import get_context

import numpy as np
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_scale as R  # noqa: E402
import r60_sim as M  # noqa: E402
import r61_gold as G  # noqa: E402

EDGES = (("full", 0.0, "the full edge of 2019-26"), ("c25", 0.25, "a quarter of it gone"), ("c50", 0.5, "half of it gone"), ("c100", 1.0, "all of it gone"))
KEEP_IN, CAP, TAX = R.KEEP_IN, R.CAP, R.TAX
_X = {}


@njit(cache=True)
def outside(sp, own, u, idx, rec, n, cal, how, per, share, out, hit):
    """r60_scale._outside with the index half's growth of each session given in idx (one figure a session of the history)"""
    A, moved, gain, carry, month, year = 0.0, 0.0, 0.0, 0.0, 0, 0
    unit, top, deep = 1.0, 1.0, 0.0
    hit[:] = -1.0
    for k in range(n):
        g = 0.0
        if how >= 1 and k > 0:
            g = A * (1 - share) * idx[k]
        if how == 2:
            g = max(g + min(CAP, np.floor(A * share / per)) * u[rec[k]], -A)
        if A > 0:
            unit *= 1 + g / A
        A += g
        gain += g
        top = max(top, unit)
        deep = max(deep, 1 - unit / top)
        days = cal[k] - cal[0]
        end = k == n - 1
        mine = own[min(int(days / 30.44), len(own) - 1)]
        if int(days / 30.44) > month or end:
            month = int(days / 30.44)
            f = max(max(sp[k] - KEEP_IN, 0.0) - moved, -A)
            A += f
            moved += f
        if (int(days / 365.25) > year or end) and year < len(out):
            gain += carry
            t = TAX * max(gain, 0.0)
            carry, gain = min(gain, 0.0), 0.0
            A -= t
            out[year] = sp[k] - moved + A - mine
            year += 1
        w = sp[k] - moved + A - mine - TAX * max(gain + carry, 0.0)
        for q in range(3):
            if hit[q] < 0 and w >= R.GOALS[q]:
                hit[q] = days
    return deep


def plain(sp, own, u, idx, rec, n, cal, how, per, share):
    """the same money written a second time in plain Python: wealth after ten years and the deepest fall"""
    a, moved, year_gain, losses, done_m, done_y, level, high, fall = 0.0, 0.0, 0.0, 0.0, 0, 0, 1.0, 1.0, 0.0
    last = None
    for k in range(n):
        made = a * (1 - share) * float(idx[k]) if how and k else 0.0
        if how == 2:
            made += min(500, int(a * share // per)) * float(u[rec[k]])
        made = max(made, -a)
        if a > 0:
            level *= 1 + made / a
        a, year_gain = a + made, year_gain + made
        high = max(high, level)
        fall = max(fall, 1 - level / high)
        age = int(cal[k] - cal[0])
        m, y = int(age / 30.44), int(age / 365.25)
        if m > done_m or k == n - 1:
            done_m = m
            f = max(max(float(sp[k]) - 20000.0, 0.0) - moved, -a)
            a, moved = a + f, moved + f
        if (y > done_y or k == n - 1) and done_y < 10:
            net = year_gain + losses
            a -= 0.3 * max(net, 0.0)
            losses, year_gain = min(net, 0.0), 0.0
            done_y += 1
            last = float(sp[k]) - moved + a - float(own[min(m, len(own) - 1)])
    return last, fall


def job(a):
    data, pl, lo, hi, cal, mon = a
    D = R._J[data]
    X, LV, ST, FP, prm = pl
    p = M.base_prm()
    for q, v in prm.items():
        p[q] = v
    u = D.leg[:, 0] + (D.leg[:, 1] + D.leg[:, 2]) * ~D.half
    n = int(np.searchsorted(cal, cal[0] + 3653))
    step = np.zeros(n)
    step[1:] = 1.07 ** (np.diff(cal[:n]) / 365.25) - 1
    res = np.empty((hi - lo, 2, len(R.WAYS), 14))
    sp = np.zeros(n)
    bad = 0
    for i, rec in enumerate(R._J["ten"][lo:hi]):
        when = np.full(16, -1.0)
        _, tab, _ = M.run_plan(D.tup(), X, rec, cal, mon, 0, n, LV, ST, FP, p, D.slip, D.comm, R.MONTHS10, sp, when)
        for m, idx in enumerate((step, _X["move"][rec[:n]])):
            for w, (_, how, per, share) in enumerate(R.WAYS):
                y, h = np.full(10, np.nan), np.zeros(3)
                deep = outside(sp, tab[:, 1], u, idx, rec, n, cal, how, per, share, y, h)
                res[i, m, w] = np.r_[y, h, deep]
                if lo == 0 and i < 10:
                    a_, b_ = plain(sp, tab[:, 1], u, idx, rec, n, cal, how, per, share)
                    bad += abs(a_ - y[9]) > 1e-6 * max(1.0, abs(a_)) or abs(b_ - deep) > 1e-9
    return res, bad


def setup(dd, gd, es, B):
    """the histories, their calendar and the index fund's move in every session"""
    per, _ = R.edge_per(dd)
    for k, c, _ in EDGES:
        R._J[k] = G.load(dd, gd, cut=c, per=per)
    D = R._J["full"]
    cal, mon = R.long_calendar(D, G.dn("2019-12-02"), 11)
    R._J["ten"] = R.hist(D, "all", B, 2640, 605)
    n = int(np.searchsorted(cal, cal[0] + 3653))
    # the S&P 500's own moves: 16:00 close to 16:00 close, on the plan's sessions, in points of the joined file over the real level
    keys = np.array(sorted(D.S.srth))
    close = np.array([D.S.srth[k]["c"] for k in keys], float)
    real = {k: v["c"] for k, v in E.rth_sessions(*E.load_npz(es)).items()}
    move = np.full(D.K, np.nan)
    for i, d in enumerate(D.day):
        j = np.searchsorted(keys, d)
        if j < len(keys) and keys[j] == d and j > 0 and int(keys[j - 1]) in real:
            move[i] = np.log(1 + (close[j] - close[j - 1]) / real[int(keys[j - 1])])
    # known days, S&P 500 close to close: Mar 16 2020 -12.0%, Mar 24 2020 +9.4%, Apr 9 2025 +9.5% (the cash index closes at 16:00 too)
    for day, want in (("2020-03-16", -12.0), ("2020-03-24", 9.4), ("2025-04-09", 9.5)):
        got = 100 * (np.exp(move[np.searchsorted(D.day, G.dn(day))]) - 1)
        assert abs(got - want) < 1.0, (day, got)
    lo = int(G.sel(D, "2019-12-02", "2026-11-20")[0])
    use = np.arange(lo, D.K)
    lost = int(np.isnan(move[use]).sum())
    move = np.where(np.isnan(move), 0.0, move)
    raw = move[use].mean() * len(use) / ((D.day[-1] - D.day[lo]) / 365.25)
    shift = np.log(1.07) * 3652 / 365.25 / (n - 1) - move[R._J["ten"][:, 1:n]].mean()
    _X["move"] = np.exp(move + shift) - 1
    avg = np.exp(np.log(1 + _X["move"][R._J["ten"][:, 1:n]]).sum(axis=1).mean() / (3652 / 365.25)) - 1
    vol = np.log(1 + _X["move"][use]).std() * np.sqrt((n - 1) / 10)
    return cal, mon, raw, lost, len(use), avg, vol


def main(dd, gd, es, out, B):
    cal, mon, raw, lost, used, avg, vol = setup(dd, gd, es, B)
    R.say(f"Ten years with an index fund that moves like the S&P 500: {B:,} histories, a Lucid 25K every 3 sessions, call-ups on; information, looked at after the round")
    R.say(f"S&P 500 futures made {100 * (np.exp(raw) - 1):.1f}% a year in these sessions, rolls taken out ({lost} of {used:,} sessions have no S&P price and count as no move); "
          f"shifted to 7% it makes {100 * avg:.2f}% a year here and swings {100 * vol:.0f}% a year")
    assert abs(avg - 0.07) < 1e-6, avg
    old = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_mnq_dec2", "results_r60", "ten_years.npz"))
    rows, wrong, same = [], 0, 0
    pl = R.plan(("V5",), call=True)
    for k, _, words in EDGES:
        with get_context("fork").Pool(4) as p:
            got = p.map(job, [(k, pl, a, min(a + 125, B), cal, mon) for a in range(0, B, 125)], chunksize=1)
        X = np.concatenate([g[0] for g in got])
        wrong += sum(g[1] for g in got)
        R.say(f"\n{words}")
        R.say(f"{'':46s}{'10 years, steady 7%':>40s} {'fall':>5s} | {'with the S&P swings: 3 years':>28s} {'5 years':>11s} {'10 years':>40s} {'fall':>5s} {'worst 10%':>10s} {'$1 million':>11s}")
        for w, (lab, _, _, _) in enumerate(R.WAYS):
            key = f"the combined plan|{words}|{lab}".replace("/", "-")
            if B == 2000:
                assert np.array_equal(old[key], X[:, 0, w].astype(np.float32), equal_nan=True), key
                same += X.shape[0]
            f = lambda v: "{:,.0f} ({:,.0f} - {:,.0f})".format(np.median(v), *np.percentile(v, (10, 90)))  # noqa: E731
            a, b = X[:, 0, w], X[:, 1, w]
            rows.append(dict(edge=words, way=lab, three_usd=round(float(np.median(b[:, 2]))), five_usd=round(float(np.median(b[:, 4]))), ten_usd=round(float(np.median(b[:, 9]))), ten_worst_tenth_usd=round(float(np.percentile(b[:, 9], 10))),
                             ten_best_tenth_usd=round(float(np.percentile(b[:, 9], 90))), fall_pct=round(100 * float(np.median(b[:, 13]))),
                             fall_worst_tenth_pct=round(100 * float(np.percentile(b[:, 13], 90))), million_pct=round(100 * float((b[:, 11] >= 0).mean()))))
            q = rows[-1]
            R.say(f"{lab:46s}{f(a[:, 9]):>40s} {100 * np.median(a[:, 13]):4.0f}% | {q['three_usd']:28,d} {q['five_usd']:11,d} {f(b[:, 9]):>40s} {q['fall_pct']:4d}% {q['fall_worst_tenth_pct']:9d}% {q['million_pct']:10d}%")
    assert wrong == 0
    R.say(f"\nchecks: with the steady 7% {same:,} ten-year rows equal ten_years.npz; plain Python agrees on {len(EDGES) * 2 * 10 * len(R.WAYS)} ends and falls ({wrong} differ)")
    json.dump(rows, open(os.path.join(out, "index_moves.json"), "w"), indent=0)
    R.save(out, "index_moves.txt")


if __name__ == "__main__":
    assert E.OD_K == 0.05
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]) if len(sys.argv) > 5 else 2000)
