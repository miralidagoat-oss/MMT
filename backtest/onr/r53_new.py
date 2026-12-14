#!/usr/bin/env python3
"""Round 53 (PREREG_R53.md): eight strategy families never coded here, on round 40's 1-minute data.

usage: python3 -I r53_new.py NQ_CFD_DIR GOLD_CRUDE_DIR NQ1619_DIR MNQ_DIR FX_DIR CBOE_DIR OUT_DIR
  the first five as round 40 / 44 / 52; CBOE_DIR holds Cboe's VIX_History.csv and VXN_History.csv (downloaded Dec 14).
"""
import csv
import datetime as dt
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r40_engine as EN  # noqa: E402
import r40_hunt as H  # noqa: E402
from holidays import last_weekday, nth_weekday  # noqa: E402
from r40_hunt import NM, minute  # noqa: E402

DES, TST = ("2011-01-01", "2018-12-31"), ("2019-01-01", "2026-11-13")
HALVES = (("2019-01-01", "2022-12-31"), ("2023-01-01", "2026-11-13"))
MKTS = ("NQ", "ES", "GC", "CL", "6E", "6B")
S05, NOON, F1355, R1300 = minute("18:05"), minute("12:00"), minute("13:55"), minute("13:00")
DRAWS = 400


# ---------------------------------------------------------------- calendars
def easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    mo = (h + l_ - 7 * m + 114) // 31
    da = (h + l_ - 7 * m + 114) % 31 + 1
    return dt.date(y, mo, da)


def nyse_holidays(y):
    def obs(d):
        return d - dt.timedelta(days=1) if d.weekday() == 5 else (d + dt.timedelta(days=1) if d.weekday() == 6 else d)
    hs = {nth_weekday(y, 1, 0, 3), nth_weekday(y, 2, 0, 3), easter(y) - dt.timedelta(days=2), last_weekday(y, 5, 0),
          obs(dt.date(y, 7, 4)), nth_weekday(y, 9, 0, 1), nth_weekday(y, 11, 3, 4), obs(dt.date(y, 12, 25))}
    nyd = dt.date(y, 1, 1)
    if nyd.weekday() != 5:                       # a Saturday New Year's Day is not observed on the Friday before
        hs.add(obs(nyd))
    if y >= 2022:
        hs.add(obs(dt.date(y, 6, 19)))
    return hs


HOLS = set().union(*[nyse_holidays(y) for y in range(2010, 2028)])


def fomc_days():
    here = os.path.dirname(os.path.abspath(__file__))
    out = set()
    for f in ("fomc_dates_2011_2016.txt", "fomc_dates_2017_2018.txt", "fomc_dates.txt"):
        out |= {ln.strip()[:10] for ln in open(os.path.join(here, f)) if ln.strip() and not ln.startswith("#")}
    return out


FOMC = fomc_days()


def pre_holiday(day_int):
    d = dt.date(1970, 1, 1) + dt.timedelta(days=int(day_int))
    nxt = d + dt.timedelta(days=1)
    while nxt.weekday() >= 5:
        nxt += dt.timedelta(days=1)
    return nxt in HOLS


def cboe(path):
    rows = []
    for r in csv.DictReader(open(path)):
        m_, d_, y_ = (int(x) for x in r["DATE"].split("/"))
        rows.append(((dt.date(y_, m_, d_) - dt.date(1970, 1, 1)).days, float(r["CLOSE"])))
    rows.sort()
    return np.array([r[0] for r in rows], np.int64), np.array([r[1] for r in rows])


# ---------------------------------------------------------------- the single-trade families (round 40's engine)
def run_spec(M, S, smode, tgt_r, log_n=0):
    log = np.zeros((log_n, EN.LOGW)) if log_n else H.EMPTY_LOG
    pts, ntr, k = EN.k_single(M.O, M.H, M.L, M.C, M.ok, S["etype"], S["side"], S["ja"], S["jb"], S["up"], S["dn"], smode,
                              S["sd"], S["s_lo"], S["s_hi"], float(tgt_r), S["jx"], M.tick, M.tick, log)
    return pts, ntr, log, k


def window(S, mask, side, ja, jx):
    S["etype"][mask] = 0
    S["side"][mask] = side if np.isscalar(side) else side[mask]
    S["ja"][:], S["jb"][:], S["jx"][:] = ja, ja + 25 if ja == S05 else ja + 5, jx


def families(MK, vix, vxn):
    """every setting of families 1-7 as (family, market, name, builder); a builder returns (spec, smode, tgt_r)"""
    out = []
    for mk in ("ES", "NQ"):
        M = MK[mk]
        fomc = np.array([x in FOMC for x in M.iso]) & M.full
        for ja in (S05, minute("09:30"), NOON):
            def b(M=M, fomc=fomc, ja=ja):
                S = H._spec(M.n)
                window(S, fomc, 1, ja, F1355)
                return S, 0, 0.0
            out.append((1, mk, f"pre-FOMC {mk} from {ja}", b))
        pre = np.array([pre_holiday(d) for d in M.days]) & M.ok
        for ja in (S05, minute("09:30")):
            for jx in (minute("16:00"), NM):
                def b(M=M, pre=pre, ja=ja, jx=jx):
                    S = H._spec(M.n)
                    window(S, pre, 1, ja, jx)
                    return S, 0, 0.0
                out.append((2, mk, f"pre-holiday {mk} {ja}-{jx}", b))
        # month-end: the last K full sessions of each month, against the month's move to the previous close
        full_idx = np.flatnonzero(M.full)
        month = np.array([s[:7] for s in M.iso])
        rank_from_end = np.full(M.n, 99)
        first_open = {}
        for mo in sorted(set(month[full_idx])):
            ii = full_idx[month[full_idx] == mo]
            first_open[mo] = M.dopen[ii[0]]
            for r_, i in enumerate(ii[::-1]):
                rank_from_end[i] = r_ + 1
        mtd = np.full(M.n, np.nan)
        for i in full_idx:
            p = M.prev[i]
            if p >= 0 and month[p] == month[i]:
                mtd[i] = M.dclose[p] / first_open[month[i]] - 1.0
        for K in (1, 2, 3):
            for q in (0.0, 0.02):
                sig = np.where(np.isfinite(mtd) & (np.abs(mtd) >= q) & (mtd != 0), -np.sign(mtd), 0).astype(np.int64)
                msk = (rank_from_end <= K) & (sig != 0) & M.ok
                for ja, jx in ((minute("09:30"), minute("16:00")), (S05, NM)):
                    def b(M=M, msk=msk, sig=sig, ja=ja, jx=jx):
                        S = H._spec(M.n)
                        window(S, msk, sig, ja, jx)
                        return S, 0, 0.0
                    out.append((3, mk, f"month-end {mk} K{K} q{q} {ja}-{jx}", b))
        # volatility-spike reversal
        vd, vc = vix if mk == "ES" else vxn
        sigs = {"up10": np.zeros(M.n, bool), "up20": np.zeros(M.n, bool), "p90": np.zeros(M.n, bool)}
        for i, d in enumerate(M.days):
            j = int(np.searchsorted(vd, d)) - 1                 # the last close dated before the session's day
            if j < 253:
                continue
            chg = vc[j] / vc[j - 1] - 1.0
            sigs["up10"][i] = chg >= 0.10
            sigs["up20"][i] = chg >= 0.20
            sigs["p90"][i] = vc[j] > np.percentile(vc[j - 252:j], 90)
        for sn, sv in sigs.items():
            for ja, jx in ((minute("09:30"), minute("16:00")), (S05, NM)):
                def b(M=M, sv=sv, ja=ja, jx=jx):
                    S = H._spec(M.n)
                    window(S, sv & M.ok, 1, ja, jx)
                    return S, 0, 0.0
                out.append((7, mk, f"vol spike {mk} {sn} {ja}-{jx}", b))
    for mk in MKTS:
        M = MK[mk]
        seg_h, seg_l = M.H[:, 360:540], M.L[:, 360:540]
        cnt = np.isfinite(seg_h).sum(axis=1)
        with np.errstate(all="ignore"):
            rh, rl = np.nanmax(np.where(cnt[:, None] > 0, seg_h, np.nan), axis=1), np.nanmin(np.where(cnt[:, None] > 0, seg_l, np.nan), axis=1)
        good = (cnt >= 150) & M.ok & np.isfinite(rh) & np.isfinite(rl)
        for jb, jx in ((minute("09:30"), minute("11:30")), (minute("11:30"), minute("16:00"))):
            for stop in ("range", 0.25):
                for tg in (0.0, 1.0, 2.0):
                    def b(M=M, good=good, rh=rh, rl=rl, jb=jb, jx=jx, stop=stop, tg=tg):
                        S = H._spec(M.n)
                        S["etype"][good] = 1
                        S["up"], S["dn"] = rh + M.tick, rl - M.tick
                        S["ja"][:], S["jb"][:], S["jx"][:] = minute("03:00"), jb, jx
                        if stop == "range":
                            S["s_lo"], S["s_hi"] = S["dn"].copy(), S["up"].copy()
                            return S, 2, tg
                        S["sd"] = 0.25 * M.adr
                        return S, 1, tg
                    out.append((4, mk, f"London breakout {mk} to {jb} stop {stop} tgt {tg}", b))
    for mk in ("NQ", "ES", "GC", "CL"):
        M = MK[mk]
        rng = M.dhigh - M.dlow
        flags = {"NR7": np.zeros(M.n, bool), "NR4": np.zeros(M.n, bool), "inside": np.zeros(M.n, bool)}
        for i in range(M.n):
            p = M.prev[i]
            if p < 0:
                continue
            chain = [p]
            while len(chain) < 7 and M.prev[chain[-1]] >= 0:
                chain.append(M.prev[chain[-1]])
            if len(chain) >= 7:
                flags["NR7"][i] = rng[p] <= np.min(rng[chain[:7]])
            if len(chain) >= 4:
                flags["NR4"][i] = rng[p] <= np.min(rng[chain[:4]])
            if len(chain) >= 2:
                pp = chain[1]
                flags["inside"][i] = M.dhigh[p] < M.dhigh[pp] and M.dlow[p] > M.dlow[pp]
        for fl, fv in flags.items():
            for orl in (5, 15, 30):
                seg_h, seg_l = M.H[:, M.d0:M.d0 + orl], M.L[:, M.d0:M.d0 + orl]
                cnt = np.isfinite(seg_h).sum(axis=1)
                with np.errstate(all="ignore"):
                    oh = np.nanmax(np.where(cnt[:, None] > 0, seg_h, np.nan), axis=1)
                    ol = np.nanmin(np.where(cnt[:, None] > 0, seg_l, np.nan), axis=1)
                good = fv & M.ok & (cnt >= 0.8 * orl) & np.isfinite(oh) & np.isfinite(ol)

                def b(M=M, good=good, oh=oh, ol=ol, orl=orl):
                    S = H._spec(M.n)
                    S["etype"][good] = 1
                    S["up"], S["dn"] = oh + M.tick, ol - M.tick
                    S["ja"][:], S["jb"][:], S["jx"][:] = M.d0 + orl, min(R1300, M.d1), M.d1
                    S["s_lo"], S["s_hi"] = S["dn"].copy(), S["up"].copy()
                    return S, 2, 0.0
                out.append((5, mk, f"{fl} ORB {mk} {orl}m", b))
        # intraday periodicity
        full_idx = np.flatnonzero(M.full & M.ok)
        k = 0
        while M.d0 + 30 * (k + 1) <= M.d1:
            st = M.d0 + 30 * k
            with np.errstate(all="ignore"):
                r = M.CF[:, st + 29] / M.CF[:, st - 1] - 1.0
            for N in (1, 5, 20):
                side = np.zeros(M.n, np.int64)
                hist = []
                for i in full_idx:
                    if len(hist) >= N:
                        s_ = sum(hist[-N:])
                        side[i] = 1 if s_ > 0 else (-1 if s_ < 0 else 0)
                    if np.isfinite(r[i]):
                        hist.append(r[i])

                def b(M=M, side=side, st=st):
                    S = H._spec(M.n)
                    msk = side != 0
                    S["etype"][msk] = 0
                    S["side"][msk] = side[msk]
                    S["ja"][:], S["jb"][:], S["jx"][:] = st, st + 5, st + 30
                    return S, 0, 0.0
                out.append((6, mk, f"periodicity {mk} slot {st} N{N}", b))
            k += 1
    return out


# ---------------------------------------------------------------- family 8: the Nasdaq - S&P spread
def spread_units(MK, step, kz, plain=False):
    """per common full session: the spread trades' result in ADR units (both legs, costs included)"""
    A_, B_ = MK["NQ"], MK["ES"]
    ia = {int(d): i for i, d in enumerate(A_.days)}
    ib = {int(d): i for i, d in enumerate(B_.days)}
    common = sorted(d for d in ia if d in ib and A_.full[ia[d]] and B_.full[ib[d]] and A_.ok[ia[d]] and B_.ok[ib[d]])
    checks = list(range(minute("10:00"), minute("15:30") + 1, step))
    hist = {c: [] for c in checks}
    res = {}
    for d in common:
        i, j = ia[d], ib[d]
        oa, ob = A_.dopen[i], B_.dopen[j]
        sp = {}
        for c in checks:
            xa, xb = A_.CF[i, c - 1], B_.CF[j, c - 1]
            sp[c] = (xa / oa - 1.0) - (xb / ob - 1.0) if (math.isfinite(xa) and math.isfinite(xb)) else float("nan")
        pos, ea, eb, u = 0, 0.0, 0.0, 0.0
        for c in checks:
            h = hist[c][-20:]
            if len(h) < 20 or not math.isfinite(sp[c]):
                continue
            if plain:
                mu = sum(h) / 20
                sd = (sum((x - mu) ** 2 for x in h) / 19) ** 0.5
            else:
                sd = float(np.std(h, ddof=1))
            if sd <= 0:
                continue
            z = sp[c] / sd
            if pos == 0 and abs(z) >= kz:
                fa, fb = EN.first_bar(A_.O, i, c, minute("16:00")), EN.first_bar(B_.O, j, c, minute("16:00"))
                if fa < 0 or fb < 0:
                    break
                pos = -1 if z > 0 else 1                        # the Nasdaq leg's side; the S&P leg takes the other
                ea, eb = A_.O[i, fa] + pos * A_.tick, B_.O[j, fb] - pos * B_.tick
            elif pos != 0 and (z * -pos) <= 0:                   # z has crossed 0 (or reached it)
                fa, fb = EN.first_bar(A_.O, i, c, minute("16:00")), EN.first_bar(B_.O, j, c, minute("16:00"))
                if fa < 0 or fb < 0:
                    break
                xa_, xb_ = A_.O[i, fa] - pos * A_.tick, B_.O[j, fb] + pos * B_.tick
                u += ((xa_ - ea) * pos * A_.pv - A_.comm) / (A_.adr[i] * A_.pv)
                u += ((xb_ - eb) * -pos * B_.pv - B_.comm) / (B_.adr[j] * B_.pv)
                pos = 0
        if pos != 0:
            la, lb_ = EN.last_bar(A_.O, i, 0, minute("16:00")), EN.last_bar(B_.O, j, 0, minute("16:00"))
            xa_, xb_ = A_.C[i, la] - pos * A_.tick, B_.C[j, lb_] + pos * B_.tick
            u += ((xa_ - ea) * pos * A_.pv - A_.comm) / (A_.adr[i] * A_.pv)
            u += ((xb_ - eb) * -pos * B_.pv - B_.comm) / (B_.adr[j] * B_.pv)
        res[d] = u
        for c in checks:
            if math.isfinite(sp[c]):
                hist[c].append(sp[c])
    return res


def spread_plain(MK, step, kz):
    """family 8 written again: session by session with lists, its own z history and fills"""
    A_, B_ = MK["NQ"], MK["ES"]
    rows_a = {int(d): i for i, d in enumerate(A_.days) if A_.full[i] and A_.ok[i]}
    rows_b = {int(d): i for i, d in enumerate(B_.days) if B_.full[i] and B_.ok[i]}
    t0, t1, end = minute("10:00"), minute("15:30"), minute("16:00")
    ticks = [t0 + step * q for q in range((t1 - t0) // step + 1)]
    past = {t: [] for t in ticks}
    out = {}

    def fill(Mx, i, t):
        for jj in range(t, end):
            if Mx.O[i, jj] == Mx.O[i, jj]:
                return jj
        return -1

    def last(Mx, i):
        for jj in range(end - 1, -1, -1):
            if Mx.O[i, jj] == Mx.O[i, jj]:
                return jj
        return -1

    def leg(Mx, i, side, e, x):
        return ((x - e) * side * Mx.pv - Mx.comm) / (Mx.adr[i] * Mx.pv)

    for d in sorted(set(rows_a) & set(rows_b)):
        i, j = rows_a[d], rows_b[d]
        gap = {}
        for t in ticks:
            u, v = A_.CF[i, t - 1], B_.CF[j, t - 1]
            gap[t] = None if (u != u or v != v) else (u / A_.dopen[i] - 1.0) - (v / B_.dopen[j] - 1.0)
        side, e1, e2, total = 0, 0.0, 0.0, 0.0
        stopped = False
        for t in ticks:
            h = past[t][-20:]
            if len(h) < 20 or gap[t] is None:
                continue
            m_ = sum(h) / 20.0
            s_ = math.sqrt(sum((x - m_) * (x - m_) for x in h) / 19.0)
            if not s_ > 0:
                continue
            z = gap[t] / s_
            if side == 0 and abs(z) >= kz:
                f1, f2 = fill(A_, i, t), fill(B_, j, t)
                if f1 < 0 or f2 < 0:
                    stopped = True
                    break
                side = 1 if z < 0 else -1
                e1, e2 = A_.O[i, f1] + side * A_.tick, B_.O[j, f2] - side * B_.tick
            elif side != 0 and ((side == -1 and z <= 0) or (side == 1 and z >= 0)):
                f1, f2 = fill(A_, i, t), fill(B_, j, t)
                if f1 < 0 or f2 < 0:
                    stopped = True
                    break
                total += leg(A_, i, side, e1, A_.O[i, f1] - side * A_.tick) + leg(B_, j, -side, e2, B_.O[j, f2] + side * B_.tick)
                side = 0
        if side != 0:
            l1, l2 = last(A_, i), last(B_, j)
            total += leg(A_, i, side, e1, A_.C[i, l1] - side * A_.tick) + leg(B_, j, -side, e2, B_.C[j, l2] + side * B_.tick)
        out[d] = total
        for t in ticks:
            if gap[t] is not None:
                past[t].append(gap[t])
    return out


# ---------------------------------------------------------------- main
def main(dcfd, dgc, dnq, dmnq, dfx, dcboe, out):
    os.makedirs(out, exist_ok=True)
    MK = H.load_all(dcfd, dgc, dnq, dmnq, dfx, markets=MKTS)
    vix, vxn = cboe(os.path.join(dcboe, "VIX_History.csv")), cboe(os.path.join(dcboe, "VXN_History.csv"))
    lines = ["Round 53 (PREREG_R53.md)", ""]
    # calendar checks
    M = MK["ES"]
    yrs = {}
    for d, f, o in zip(M.iso, [x in FOMC for x in M.iso], M.ok):
        if o and DES[0] <= d <= TST[1]:
            yrs.setdefault(d[:4], [0, 0])[0] += int(f)
    for d, o in zip(M.days, M.ok):
        s = str(np.datetime64(int(d), "D"))
        if o and DES[0] <= s <= TST[1]:
            yrs.setdefault(s[:4], [0, 0])[1] += int(pre_holiday(d))
    hol_n = {str(y): sum(1 for h in HOLS if h.year == y) for y in range(2011, 2026)}
    bad = {y: (yrs[y], hol_n[y]) for y in hol_n if not (7 <= yrs[y][0] <= 9 and 8 <= hol_n[y] <= 10)}
    assert not bad, bad
    lines.append("check: NYSE holidays 8-10 (8 when New Year's Day falls on a Saturday) and FOMC sessions 7-9 in every full year 2011-25; sessions before a holiday "
                 "that are complete enough to trade on the CFD file (many are thin or gappy there): " +
                 ", ".join(f"{y} {v[1]}" for y, v in sorted(yrs.items())))
    assert vix[0][-1] >= int(np.datetime64(TST[1], "D").astype(np.int64)) and vxn[0][0] <= int(np.datetime64("2010-01-01", "D").astype(np.int64))
    lines.append(f"check: Cboe VIX {len(vix[0])} closes and VXN {len(vxn[0])} closes, both through "
                 f"{str(np.datetime64(int(vix[0][-1]), 'D'))}; each session uses the last close dated before its day")

    cfgs = families(MK, vix, vxn)
    rows, vecs = [], {}
    allday = sorted(set().union(*[set(MK[m].days.tolist()) for m in MKTS]))
    pos_ = {d: i for i, d in enumerate(allday)}
    iso_all = np.array([str(np.datetime64(int(d), "D")) for d in allday])
    for fam, mk, nm, b in cfgs:
        M = MK[mk]
        S, smode, tg = b()
        pts, ntr, _, _ = run_spec(M, S, smode, tg)
        unit = H.per_session(M, pts, ntr)[1]
        v = np.zeros(len(allday))
        msk = np.zeros(len(allday), bool)
        for d, u, o in zip(M.days, unit, M.ok):
            if o:
                v[pos_[int(d)]] = u
                msk[pos_[int(d)]] = True
        vecs[nm] = (v, msk, fam, mk, b)
    for step in (15, 30):
        for kz in (1.5, 2.0, 2.5):
            r_ = spread_units(MK, step, kz)
            r2 = spread_plain(MK, step, kz)
            assert r_.keys() == r2.keys() and all(abs(r_[d] - r2[d]) < 1e-9 for d in r_), (step, kz)
            v = np.zeros(len(allday))
            msk = np.zeros(len(allday), bool)
            for d, u in r_.items():
                v[pos_[d]] = u
                msk[pos_[d]] = True
            vecs[f"spread NQ-ES every {step}m z{kz}"] = (v, msk, 8, "NQ+ES", None)
    lines.append("check: the spread family written again in plain Python agrees on every session of all 6 settings")
    names = list(vecs)
    V = np.array([vecs[n][0] for n in names])
    MS = np.array([vecs[n][1] for n in names])
    dmask = (iso_all >= DES[0]) & (iso_all <= DES[1])

    def tstat_rows(X, mask):
        n = mask.sum(axis=1)
        s1 = (X * mask).sum(axis=1)
        s2 = (X * X * mask).sum(axis=1)
        var = (s2 - s1 * s1 / n) / (n - 1)
        return np.where(var > 0, (s1 / n) / np.sqrt(np.maximum(var, 1e-300)) * np.sqrt(n), 0.0)
    MD = MS & dmask[None, :]
    tD = tstat_rows(V, MD)
    for k_, n_ in enumerate(names):
        M_ = vecs[n_]
        x = V[k_][MD[k_]]
        assert abs(H.tstat(x) - tD[k_]) < 1e-9, n_
    rng = np.random.default_rng(53)
    Vd = V * MD
    s2 = (Vd * Vd).sum(axis=1)
    n = MD.sum(axis=1)
    mx = []
    for _ in range(DRAWS):
        sg = rng.choice([-1.0, 1.0], size=len(allday))
        s1 = Vd @ sg
        var = (s2 - s1 * s1 / n) / (n - 1)
        mx.append(float(np.max(np.where(var > 0, (s1 / n) / np.sqrt(np.maximum(var, 1e-300)) * np.sqrt(n), 0.0))))
    guard = max(3.0, float(np.percentile(mx, 95)))
    lines.append(f"family-wise guard: t >= 3.0 and above the random-sign maximum's 95th percentile "
                 f"({np.percentile(mx, 95):.2f}) -> {guard:.2f}; {len(names)} settings")
    masks_t = {p: (iso_all >= p[0]) & (iso_all <= p[1]) for p in (TST,) + HALVES}
    tT = {p: tstat_rows(V, MS & masks_t[p][None, :]) for p in masks_t}
    sumT = {p: (V * (MS & masks_t[p][None, :])).sum(axis=1) for p in masks_t}
    for k_, n_ in enumerate(names):
        rows.append(dict(setting=n_, family=vecs[n_][2], market=vecs[n_][3], design_t=round(float(tD[k_]), 3),
                         design_sessions=int(MD[k_].sum())))
    with open(os.path.join(out, "design.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    FAMN = {1: "pre-FOMC drift", 2: "pre-holiday drift", 3: "month-end rebalancing", 4: "London-open breakout",
            5: "narrow-range / inside-day breakout", 6: "intraday periodicity", 7: "volatility-spike reversal",
            8: "Nasdaq-S&P spread reversion"}
    lines.append("")
    lines.append("Each family's best design setting (design t; test t; 2019-22 and 2023-26 sums in ADR units):")
    nchk = 0
    surv = [k_ for k_ in range(len(names)) if tD[k_] >= guard]
    for fam in range(1, 9):
        ks = [k_ for k_ in range(len(names)) if vecs[names[k_]][2] == fam]
        kb = max(ks, key=lambda k_: tD[k_])
        lines.append(f"  {fam}. {FAMN[fam]} ({len(ks)} settings): {names[kb]}: design t {tD[kb]:+.2f}; test t "
                     f"{tT[TST][kb]:+.2f}; halves {sumT[HALVES[0]][kb]:+.1f} / {sumT[HALVES[1]][kb]:+.1f}")
    # check: trades walked again for each family's best and every survivor (single-trade families)
    for k_ in set(surv) | {max([k for k in range(len(names)) if vecs[names[k]][2] == f], key=lambda k: tD[k]) for f in range(1, 8)}:
        fam, mk, b = vecs[names[k_]][2], vecs[names[k_]][3], vecs[names[k_]][4]
        if b is None:
            continue
        M = MK[mk]
        S, smode, tg = b()
        pts, ntr, log, kk = run_spec(M, S, smode, tg, log_n=400000)
        assert kk < log.shape[0]
        nchk += EN.check_log(M, log, kk, M.tick)
    lines.append(f"check: {nchk:,} trades of every family's best setting and every survivor walked again by round 40's exit rule")
    lines.append("")
    if not surv:
        lines.append(f"decision: no setting passes the family-wise guard on 2011-18 -> nothing is tested; the round ends")
    else:
        lines.append(f"{len(surv)} setting(s) pass the guard; the test, once:")
        passed = []
        for k_ in surv:
            ok = tT[TST][k_] >= 2.0 and sumT[HALVES[0]][k_] > 0 and sumT[HALVES[1]][k_] > 0
            passed += [names[k_]] if ok else []
            lines.append(f"  {names[k_]}: design t {tD[k_]:+.2f}; test t {tT[TST][k_]:+.2f}; halves "
                         f"{sumT[HALVES[0]][k_]:+.1f} / {sumT[HALVES[1]][k_]:+.1f} -> {'PASSES' if ok else 'fails'}")
        lines.append("decision: " + ("PASS: " + "; ".join(passed) + " -> step 2 in a new round" if passed else "none passes the test"))
    txt = "\n".join(lines) + "\n"
    open(os.path.join(out, "decision.txt"), "w").write(txt)
    print(txt, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:8])
