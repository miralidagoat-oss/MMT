#!/usr/bin/env python3
"""Round 44 (PREREG_R44.md): seven published strategies as a low-correlation portfolio, under Lucid's rules.

usage: ONR_OD_K=0.05 python3 -I r44_lit.py NQ_CFD_DIR GOLD_CRUDE_DIR NQ1619_DIR MNQ_DIR FX_DIR OUT_DIR
Round 40's 1-minute data and engine (r40_data, r40_engine, r40_hunt.load_all). Daily results in ADR units per market;
multi-market strategies average their markets (equal risk). Sharpe = mean / sd x sqrt(252) over the period's sessions.
"""
import csv
import itertools
import math
import os
import sys

import numpy as np
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r40_engine as EN  # noqa: E402
import r40_hunt as H  # noqa: E402

NM = H.NM
PERIODS = {"2011-18": ("2011-01-01", "2018-12-31"), "2019-26": ("2019-01-01", "2026-11-13")}
NAMES = ["1 overnight drift", "2 time-series momentum", "3 intraday momentum", "4 turn of the month",
         "5 opening range breakout", "6 noise area", "7 volatility-managed long"]


def single(M, et, side, ja, jb, jx, smode=0, s_lo=None, s_hi=None, tgt_r=0.0, log_n=0):
    n = M.n
    z = np.full(n, np.nan)
    log = np.zeros((log_n, EN.LOGW)) if log_n else H.EMPTY_LOG
    pts, ntr, k = EN.k_single(M.O, M.H, M.L, M.C, M.ok, et.astype(np.int64), side.astype(np.int64), ja.astype(np.int64),
                              jb.astype(np.int64), z, z, smode, z, z if s_lo is None else s_lo, z if s_hi is None else s_hi,
                              float(tgt_r), jx.astype(np.int64), M.tick, M.tick, log)
    return pts, ntr, log, k


def units(M, pts, ntr):
    return H.per_session(M, pts, ntr)[1]


def full(n, v):
    return np.full(n, v, np.int64)


# --------------------------------------------------------------------------------------------- the strategies
def s_overnight(M, log_n=0):
    n = M.n
    return single(M, np.where(M.ok, 0, -1), np.ones(n), full(n, 5), full(n, 65), full(n, M.d0), log_n=log_n)


def month_keys(M):
    return np.array([x[:7] for x in M.iso])


def s_tsmom(M, log_n=0):
    n = M.n
    dc = M.CF[:, NM - 1]
    mk = month_keys(M)
    months = sorted(set(mk))
    me = {}
    for m in months:
        js = np.flatnonzero((mk == m) & M.ok & np.isfinite(dc))
        if len(js):
            me[m] = dc[js[-1]]
    side = np.zeros(n)
    for q, m in enumerate(months):
        if q >= 13 and months[q - 1] in me and months[q - 13] in me:
            sg = np.sign(me[months[q - 1]] - me[months[q - 13]])
            side[mk == m] = sg
    et = np.where(M.ok & (side != 0), 0, -1)
    return single(M, et, side, full(n, 5), full(n, 65), full(n, NM), log_n=log_n)


def s_intraday(M, log_n=0):
    n = M.n
    mv = M.CF[:, H.minute("10:00") - 1] - M.pc
    side = np.sign(mv)
    et = np.where(M.ok & np.isfinite(mv) & (side != 0), 0, -1)
    a = H.minute("15:30")
    return single(M, et, np.nan_to_num(side), full(n, a), full(n, a + 5), full(n, H.minute("16:00")), log_n=log_n)


def tom_mask(M):
    mk = month_keys(M)
    out = np.zeros(M.n, bool)
    for m in sorted(set(mk)):
        js = np.flatnonzero((mk == m) & M.ok)
        if len(js):
            out[js[:3]] = True
            out[js[-1]] = True
    return out


def s_tom(M, log_n=0):
    n = M.n
    et = np.where(M.ok & tom_mask(M), 0, -1)
    return single(M, et, np.ones(n), full(n, 5), full(n, 65), full(n, NM), log_n=log_n)


def s_orb(M, log_n=0):
    n = M.n
    a = H.minute("09:30")
    with np.errstate(all="ignore"):
        hi = np.nanmax(M.H[:, a:a + 5], axis=1)
        lo = np.nanmin(M.L[:, a:a + 5], axis=1)
    op = np.array([M.O[i, a + np.flatnonzero(np.isfinite(M.O[i, a:a + 5]))[0]] if np.isfinite(M.O[i, a:a + 5]).any() else np.nan
                   for i in range(n)])
    cl = M.CF[:, a + 4]
    side = np.sign(cl - op)
    et = np.where(M.ok & np.isfinite(side) & (side != 0), 0, -1)
    return single(M, et, np.nan_to_num(side), full(n, a + 5), full(n, a + 10), full(n, H.minute("16:00")), smode=2,
                  s_lo=lo, s_hi=hi, tgt_r=10.0, log_n=log_n)


CHK = np.array([H.minute(f"{h:02d}:{m:02d}") for h in range(10, 16) for m in (0, 30)], np.int64)   # 10:00 ... 15:30


def noise_sigma(M):
    """sig[i, q] = mean |close at check q / 09:30 open - 1| over the 14 previous full sessions."""
    n = M.n
    x = np.abs(M.CF[:, CHK - 1] / M.dopen[:, None] - 1.0)
    sig = np.full((n, len(CHK)), np.nan)
    hist = []
    for i in range(n):
        if len(hist) >= 14:
            sig[i] = np.mean(hist[-14:], axis=0)
        if M.full[i] and np.isfinite(x[i]).all():
            hist.append(x[i])
    return sig


@njit(cache=True)
def k_noise(O, H_, L_, C, CF, ok, up, dn, sig, chk, d1, slip, tick, log):
    n = O.shape[0]
    pts = np.zeros(n)
    ntr = np.zeros(n, np.int64)
    k = 0
    row = np.zeros(EN.LOGW)
    for i in range(n):
        if not ok[i] or up[i] != up[i] or dn[i] != dn[i]:
            continue
        pos, E, jin, raw = 0, 0.0, -1, 0.0
        for q in range(chk.shape[0]):
            j = chk[q]
            s = sig[i, q]
            c = CF[i, j - 1]
            if s != s or c != c:
                continue
            ub, lb = up[i] * (1.0 + s), dn[i] * (1.0 - s)
            want = pos
            if pos == 0:
                if c > ub:
                    want = 1
                elif c < lb:
                    want = -1
            elif pos == 1 and c <= ub:
                want = 0
            elif pos == -1 and c >= lb:
                want = 0
            if want != pos:
                jj = EN.first_bar(O, i, j, d1)
                if jj < 0:
                    break
                if pos != 0:
                    px = O[i, jj] - pos * slip
                    pts[i] += (px - E) * pos
                    ntr[i] += 1
                    if log.shape[0] > 0:
                        row[0], row[1], row[2], row[3], row[4], row[5] = i, pos, 7, jin, raw, E
                        row[6], row[7], row[8], row[9], row[10], row[11], row[12] = np.nan, np.nan, j, px, jj, EN.TIME, 0
                        k = EN._write(log, k, row)
                if want != 0:
                    raw = O[i, jj]
                    E, jin = raw + want * slip, jj
                pos = want
        if pos != 0:
            px, je, why = EN.manage(O, H_, L_, C, i, pos, E, np.nan, np.nan, jin, d1, 0, slip, tick)
            pts[i] += (px - E) * pos
            ntr[i] += 1
            if log.shape[0] > 0:
                row[0], row[1], row[2], row[3], row[4], row[5] = i, pos, 7, jin, raw, E
                row[6], row[7], row[8], row[9], row[10], row[11], row[12] = np.nan, np.nan, d1, px, je, why, 0
                k = EN._write(log, k, row)
    return pts, ntr, k


def s_noise(M, log_n=0):
    up = np.where(np.isfinite(M.pc), np.maximum(M.dopen, M.pc), np.nan)
    dn = np.where(np.isfinite(M.pc), np.minimum(M.dopen, M.pc), np.nan)
    log = np.zeros((log_n, EN.LOGW)) if log_n else H.EMPTY_LOG
    pts, ntr, k = k_noise(M.O, M.H, M.L, M.C, M.CF, M.ok, up, dn, noise_sigma(M), CHK, H.minute("16:00"), M.tick, M.tick, log)
    return pts, ntr, log, k


def s_volman(M):
    """Long every session 18:05-16:40 in dollars at 1 contract, weighted by the inverse of the previous month's variance
    of those daily results (scaled by the median monthly variance), Moreira & Muir's rule."""
    n = M.n
    pts, ntr, _, _ = single(M, np.where(M.ok, 0, -1), np.ones(n), full(n, 5), full(n, 65), full(n, NM))
    usd = np.where(M.ok, pts * M.pv - ntr * M.comm, 0.0)
    mk = month_keys(M)
    months = sorted(set(mk))
    var = {m: float(np.var(usd[(mk == m) & M.ok], ddof=1)) if ((mk == m) & M.ok).sum() > 5 else np.nan for m in months}
    med = np.nanmedian(list(var.values()))
    w = np.zeros(n)
    for q, m in enumerate(months):
        if q >= 1 and np.isfinite(var[months[q - 1]]) and var[months[q - 1]] > 0:
            w[mk == m] = med / var[months[q - 1]]
    out = usd * w
    return out, pts, ntr


# --------------------------------------------------------------------------------------------- series, stats
def by_day(pairs):
    """Average of each market's daily value (equal risk), keyed by session day."""
    acc = {}
    for days, vals, okm in pairs:
        for d, v, o in zip(days.tolist(), vals.tolist(), okm.tolist()):
            if o:
                acc.setdefault(d, []).append(v)
    nm = len(pairs)
    return {d: sum(v) / nm for d, v in acc.items()}


def sharpe(x):
    x = np.asarray(x, float)
    return float(x.mean() / x.std(ddof=1) * math.sqrt(252)) if len(x) > 20 and x.std(ddof=1) > 0 else 0.0


def in_period(series, per):
    lo = np.datetime64(per[0], "D").astype(np.int64)
    hi = np.datetime64(per[1], "D").astype(np.int64)
    return {d: v for d, v in series.items() if lo <= d <= hi}


def main(dcfd, dgc, dnq, dmnq, dfx, out):
    os.makedirs(out, exist_ok=True)
    MK = H.load_all(dcfd, dgc, dnq, dmnq, dfx, markets=H.MKTS + H.MKTS2)
    idx2 = ("ES", "NQ")
    ser = {}
    lines = []
    # checks: every strategy's trades re-walked on one market
    nchk = 0
    for nm, fn in ((NAMES[0], s_overnight), (NAMES[1], s_tsmom), (NAMES[2], s_intraday), (NAMES[3], s_tom),
                   (NAMES[4], s_orb), (NAMES[5], s_noise)):
        for mkt in ("ES", "GC") if nm == NAMES[1] else ("ES",):
            pts, ntr, log, k = fn(MK[mkt], log_n=300000)
            nchk += EN.check_log(MK[mkt], log, k, MK[mkt].tick)
            tot = np.zeros(MK[mkt].n)
            for r in log[:k]:
                tot[int(r[0])] += (r[9] - r[5]) * r[1]
            assert np.allclose(tot, pts, atol=1e-6), nm
    lines.append(f"check: {nchk:,} trades of all six trade-by-trade strategies re-walked by the separately written exit rule "
                 f"and adding up to the kernels' results")
    lines.append(check_plain(MK["ES"]))
    ser[NAMES[0]] = by_day([(MK[m].days, units(MK[m], *s_overnight(MK[m])[:2]), MK[m].ok) for m in idx2])
    ser[NAMES[1]] = by_day([(MK[m].days, units(MK[m], *s_tsmom(MK[m])[:2]), MK[m].ok) for m in MK])
    ser[NAMES[2]] = by_day([(MK[m].days, units(MK[m], *s_intraday(MK[m])[:2]), MK[m].ok) for m in idx2])
    ser[NAMES[3]] = by_day([(MK[m].days, units(MK[m], *s_tom(MK[m])[:2]), MK[m].ok) for m in idx2])
    ser[NAMES[4]] = by_day([(MK[m].days, units(MK[m], *s_orb(MK[m])[:2]), MK[m].ok) for m in idx2])
    ser[NAMES[5]] = by_day([(MK[m].days, units(MK[m], *s_noise(MK[m])[:2]), MK[m].ok) for m in idx2])
    vm, _, _ = s_volman(MK["ES"])
    ser[NAMES[6]] = {d: v for d, v, o in zip(MK["ES"].days.tolist(), vm.tolist(), MK["ES"].ok.tolist()) if o}
    # the book's legs on your MNQ file (2019-26), for reference
    ref = book_legs(dmnq)
    allser = dict(ser, **ref)
    days_all = sorted(set().union(*[set(s) for s in ser.values()]))
    stats = {}
    for nm, s in allser.items():
        stats[nm] = {}
        for pl, per in PERIODS.items():
            x = list(in_period(s, per).values())
            stats[nm][pl] = (sharpe(x), len(x))
    lines.append("Sharpe after Lucid's costs (2011-18 / 2019-26):")
    for nm in allser:
        a, b = stats[nm]["2011-18"], stats[nm]["2019-26"]
        lines.append(f"  {nm}: {a[0]:+.2f} ({a[1]} sessions) / {b[0]:+.2f} ({b[1]} sessions)")
    # correlations on 2011-18 and 2019-26 (days present in both series; missing days count as 0)
    for pl, per in PERIODS.items():
        lo = np.datetime64(per[0], "D").astype(np.int64)
        hi = np.datetime64(per[1], "D").astype(np.int64)
        dd = [d for d in days_all if lo <= d <= hi]
        Xm = np.array([[ser[nm].get(d, 0.0) for d in dd] for nm in NAMES])
        C = np.corrcoef(Xm)
        with open(os.path.join(out, f"correlations_{pl}.csv"), "w", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow([""] + NAMES)
            for q, nm in enumerate(NAMES):
                w.writerow([nm] + [round(float(C[q, r]), 3) for r in range(len(NAMES))])
        stats[f"corr_{pl}"] = C
    C1 = stats["corr_2011-18"]
    lines.append("correlations 2011-18 (strategies 1-7): " + "; ".join(
        f"{a + 1}-{b + 1} {C1[a, b]:+.2f}" for a, b in itertools.combinations(range(len(NAMES)), 2)))
    qual = [nm for nm in NAMES if stats[nm]["2011-18"][0] >= 0.8 and stats[nm]["2019-26"][0] >= 0.8]
    lines.append(f"qualify (Sharpe >= 0.8 in both periods): {len(qual)}" + (": " + ", ".join(qual) if qual else ""))

    def port(sel, per, scale_per=PERIODS["2011-18"]):
        lo = np.datetime64(per[0], "D").astype(np.int64)
        hi = np.datetime64(per[1], "D").astype(np.int64)
        dd = [d for d in days_all if lo <= d <= hi]
        sc = {nm: np.std(list(in_period(ser[nm], scale_per).values()), ddof=1) for nm in sel}
        return sharpe([sum(ser[nm].get(d, 0.0) / sc[nm] for nm in sel) for d in dd])
    best = None
    for r in range(len(qual), 0, -1):
        for sel in itertools.combinations(qual, r):
            ii = [NAMES.index(x) for x in sel]
            if all(abs(C1[a, b]) <= 0.3 for a, b in itertools.combinations(ii, 2)):
                v = port(sel, PERIODS["2011-18"])
                if best is None or v > best[1]:
                    best = (sel, v)
    if best:
        lines.append(f"portfolio (pre-registered pick): {', '.join(best[0])}: Sharpe 2011-18 {best[1]:+.2f}, 2019-26 TEST "
                     f"{port(best[0], PERIODS['2019-26']):+.2f}")
    else:
        lines.append("portfolio (pre-registered pick): none (no strategy qualifies)")
    # information: every strategy together at equal risk, and the best 3 by 2011-18 Sharpe with low correlation
    allp = (port(NAMES, PERIODS["2011-18"]), port(NAMES, PERIODS["2019-26"]))
    lines.append(f"information: all seven at equal risk: Sharpe 2011-18 {allp[0]:+.2f}, 2019-26 {allp[1]:+.2f}")
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    with open(os.path.join(out, "sharpe.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["strategy", "sharpe_2011_18", "sessions_2011_18", "sharpe_2019_26", "sessions_2019_26"])
        for nm in allser:
            w.writerow([nm, round(stats[nm]["2011-18"][0], 3), stats[nm]["2011-18"][1], round(stats[nm]["2019-26"][0], 3),
                        stats[nm]["2019-26"][1]])
    print("\n".join(lines), flush=True)


def book_legs(dmnq):
    """The book's funded legs at 1 MNQ on your MNQ file (r7_accounts' leg results), each session's result in ADR units."""
    import r7_accounts as X
    X.init(dmnq, 0.25)                    # per-contract results with commission and 1 tick a fill included
    legs = X.G["legs"]
    D = X.G["D"]
    out = {"book: overnight trade": {}, "book: 09:35 drive (pyramid)": {}, "book: IB breakout": {}, "book: all three": {}}
    for i, d in enumerate(D.days.tolist()):
        if d not in legs or not np.isfinite(D.adr[i]):
            continue
        lg = legs[d]
        u = D.adr[i] * 2.0
        side = int(D.on_side[i])
        on = lg["on"][side] / u if side != 0 and side in lg["on"] else 0.0
        py = lg["pyr"][4] / u if lg["pyr"] is not None else 0.0
        ib = lg["ib"][4] / u if lg["ib"] is not None else 0.0
        out["book: overnight trade"][d] = on
        out["book: 09:35 drive (pyramid)"][d] = py
        out["book: IB breakout"][d] = ib
        out["book: all three"][d] = on + py + ib
    return out


def check_plain(M):
    """Overnight drift, intraday momentum and the opening range breakout written again in plain Python on the S&P."""
    import r40_engine as E2
    O, Hh, Ll, C = M.O, M.H, M.L, M.C
    sl, tk = M.tick, M.tick
    res = {}
    for nm, fn in (("overnight", s_overnight), ("intraday", s_intraday), ("orb", s_orb)):
        pts = fn(M)[0]
        mine = np.zeros(M.n)
        for i in range(M.n):
            if not M.ok[i]:
                continue
            bars = [j for j in range(NM) if not math.isnan(O[i, j])]
            if nm == "overnight":
                e = [j for j in bars if 5 <= j < 65]
                if not e:
                    continue
                s, j = 1, e[0]
                E = O[i, j] + sl
                px = E2.py_manage(O, Hh, Ll, C, i, s, E, float("nan"), float("nan"), j, M.d0, 0, sl, tk)[0]
            elif nm == "intraday":
                b = [j for j in bars if j < H.minute("10:00")]
                if not b or math.isnan(M.pc[i]):
                    continue
                mv = C[i, b[-1]] - M.pc[i]
                if mv == 0:
                    continue
                s = 1 if mv > 0 else -1
                e = [j for j in bars if H.minute("15:30") <= j < H.minute("15:35")]
                if not e:
                    continue
                j = e[0]
                E = O[i, j] + s * sl
                px = E2.py_manage(O, Hh, Ll, C, i, s, E, float("nan"), float("nan"), j, H.minute("16:00"), 0, sl, tk)[0]
            else:
                a = H.minute("09:30")
                cb = [j for j in bars if a <= j < a + 5]
                if not cb:
                    continue
                op, cl = O[i, cb[0]], C[i, cb[-1]]
                if cl == op:
                    continue
                s = 1 if cl > op else -1
                hi, lo = max(Hh[i, j] for j in cb), min(Ll[i, j] for j in cb)
                e = [j for j in bars if a + 5 <= j < a + 10]
                if not e:
                    continue
                j = e[0]
                E = O[i, j] + s * sl
                stop = lo if s > 0 else hi
                tgt = E + s * 10 * abs(E - stop)
                px = E2.py_manage(O, Hh, Ll, C, i, s, E, stop, tgt, j, H.minute("16:00"), 0, sl, tk)[0]
            mine[i] = (px - E) * s
        assert np.allclose(mine, pts, atol=1e-6), nm
        res[nm] = True
    return "check: overnight drift, intraday momentum and the opening range breakout written again in plain Python equal the kernels on every S&P session"


if __name__ == "__main__":
    main(*sys.argv[1:7])
