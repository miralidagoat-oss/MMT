#!/usr/bin/env python3
"""Round 51 (PREREG_R51.md): the noise book as its own strategy, step 1. One noise-area sleeve per market (Nasdaq,
S&P, gold, crude), tuned on 2011-18, judged once on 2019-26.

usage: python3 -I r51_noisebook.py NQ_CFD_DIR GOLD_CRUDE_DIR NQ1619_DIR MNQ_DIR OUT_DIR
  as round 40 / 44: the 1-minute CFD folder (NSXUSD, SPXUSD), gold and crude, the NQ futures 2016-19 and your MNQ file
  (for the Nasdaq CFD's repair).
"""
import csv
import math
import os
import sys

import numpy as np
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r40_engine as EN  # noqa: E402
import r40_hunt as H  # noqa: E402
import r44_lit as L  # noqa: E402

MKTS = ("NQ", "ES", "GC", "CL")
LBS = (10, 14, 21)
MS = (0.75, 1.0, 1.25, 1.5)
CHKS = {30: L.CHK, 60: np.ascontiguousarray(L.CHK[::2])}
EXITS = ("band", "trail", "hold")
DESIGN = ("2011-01-01", "2018-12-31")
TEST = ("2019-01-01", "2026-11-30")
HALVES = (("2019-01-01", "2022-12-31"), ("2023-01-01", "2026-11-30"))
RTH0, D1 = H.minute("09:30"), H.minute("16:00")
CFGS = [(lb, m, ck, xm) for ck in CHKS for xm in range(3) for lb in LBS for m in MS]


def sigma(M, chk, lb):
    """sig[i, q] = mean |close at check q / 09:30 open - 1| over the lb previous full sessions (round 44's noise_sigma with
    the lookback and the checks as parameters)"""
    x = np.abs(M.CF[:, chk - 1] / M.dopen[:, None] - 1.0)
    sig = np.full((M.n, len(chk)), np.nan)
    hist = []
    for i in range(M.n):
        if len(hist) >= lb:
            sig[i] = np.mean(hist[-lb:], axis=0)
        if M.full[i] and np.isfinite(x[i]).all():
            hist.append(x[i])
    return sig


def twap(M, chk):
    """the time-weighted average of the 1-minute closes from 09:30 to each check (the bars that closed by then)"""
    seg = M.CF[:, RTH0:D1]
    good = np.isfinite(seg)
    cs = np.cumsum(np.where(good, seg, 0.0), axis=1)
    cnt = np.cumsum(good, axis=1)
    idx = chk - 1 - RTH0
    with np.errstate(all="ignore"):
        return np.where(cnt[:, idx] > 0, cs[:, idx] / np.maximum(cnt[:, idx], 1), np.nan)


@njit(cache=True)
def k_noise2(O, H_, L_, C, CF, ok, up, dn, sig, tw, chk, m, xm, d1, slip, tick, log):
    """round 44's k_noise with the band multiplier m and the exit xm (0 band, 1 trail at the band or the average price,
    whichever is nearer, 2 hold to d1); at m = 1, xm = 0 it is k_noise line for line"""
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
            ub, lb = up[i] * (1.0 + m * s), dn[i] * (1.0 - m * s)
            want = pos
            if pos == 0:
                if c > ub:
                    want = 1
                elif c < lb:
                    want = -1
            elif xm == 0 or (xm == 1 and tw[i, q] != tw[i, q]):
                if pos == 1 and c <= ub:
                    want = 0
                elif pos == -1 and c >= lb:
                    want = 0
            elif xm == 1:
                if pos == 1 and c <= max(ub, tw[i, q]):
                    want = 0
                elif pos == -1 and c >= min(lb, tw[i, q]):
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


def run_cfg(M, cfg, cache, log_n=0):
    lb, m, ck, xm = cfg
    chk = CHKS[ck]
    up = np.where(np.isfinite(M.pc), np.maximum(M.dopen, M.pc), np.nan)
    dn = np.where(np.isfinite(M.pc), np.minimum(M.dopen, M.pc), np.nan)
    log = np.zeros((log_n, EN.LOGW)) if log_n else H.EMPTY_LOG
    pts, ntr, k = k_noise2(M.O, M.H, M.L, M.C, M.CF, M.ok, up, dn, cache[("sig", ck, lb)], cache[("tw", ck)], chk,
                           float(m), xm, D1, M.tick, M.tick, log)
    return pts, ntr, log, k


def sh(M, u, per):
    msk = M.ok & (M.iso >= per[0]) & (M.iso <= per[1])
    return L.sharpe(u[msk])


def name(cfg):
    lb, m, ck, xm = cfg
    return f"L{lb} m{m:g} every{ck} {EXITS[xm]}"


def main(dcfd, dgc, dnq, dmnq, out):
    os.makedirs(out, exist_ok=True)
    MK = H.load_all(dcfd, dgc, dnq, dmnq, markets=MKTS)
    lines = ["Round 51 (PREREG_R51.md)", ""]
    cache = {}
    for mk in MKTS:
        M = MK[mk]
        cache[mk] = {}
        for ck, chk in CHKS.items():
            cache[mk][("tw", ck)] = twap(M, chk)
            for lb in LBS:
                cache[mk][("sig", ck, lb)] = sigma(M, chk, lb)
    # check 1: the paper's setting equals round 44's s_noise, and round 44's S&P + Nasdaq Sharpes
    for mk in MKTS:
        M = MK[mk]
        a = L.s_noise(M)
        b = run_cfg(M, (14, 1.0, 30, 0), cache[mk])
        assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1]), mk
    paper = {mk: L.units(MK[mk], *run_cfg(MK[mk], (14, 1.0, 30, 0), cache[mk])[:2]) for mk in MKTS}
    ser = L.by_day([(MK[m].days, paper[m], MK[m].ok) for m in ("ES", "NQ")])
    s1 = L.sharpe(list(L.in_period(ser, ("2011-01-01", "2018-12-31")).values()))
    s2 = L.sharpe(list(L.in_period(ser, ("2019-01-01", "2026-11-13")).values()))
    assert f"{s1:+.2f}" == "-0.18" and f"{s2:+.2f}" == "+0.67", (s1, s2)
    lines.append(f"check: at the paper's setting the kernel equals round 44's s_noise on every session of all four markets; "
                 f"round 44's S&P + Nasdaq Sharpes reproduced ({s1:+.2f} on 2011-18, {s2:+.2f} on 2019-26)")
    # check 3: sigma and the average price written again in plain Python on sample sessions
    rng = np.random.default_rng(51)
    for mk in MKTS:
        M = MK[mk]
        for i in rng.choice(np.flatnonzero(M.ok), 40, replace=False):
            for q, j in enumerate(CHKS[30]):
                vals = [M.CF[i, jj] for jj in range(RTH0, j) if math.isfinite(M.CF[i, jj])]
                ref = sum(vals) / len(vals) if vals else float("nan")
                got = cache[mk][("tw", 30)][i, q]
                assert (math.isnan(ref) and math.isnan(got)) or abs(ref - got) < 1e-6 * abs(ref), (mk, i, j)
            hist = [ii for ii in range(i) if M.full[ii] and np.isfinite(M.CF[ii, CHKS[30] - 1]).all() and np.isfinite(M.dopen[ii])]
            if len(hist) >= 21:
                prev = hist[-21:]
                for q, j in enumerate(CHKS[30]):
                    ref = sum(abs(M.CF[ii, j - 1] / M.dopen[ii] - 1.0) for ii in prev) / 21
                    assert abs(ref - cache[mk][("sig", 30, 21)][i, q]) < 1e-12, (mk, i, q)
    lines.append("check: the average price since 09:30 and the 21-session sigma written again in plain Python agree on 40 "
                 "sessions of every market")

    # design: every setting on every market
    rows, dsh, units = [], {}, {}
    for mk in MKTS:
        M = MK[mk]
        for cfg in CFGS:
            pts, ntr, _, _ = run_cfg(M, cfg, cache[mk])
            u = L.units(M, pts, ntr)
            units[(mk, cfg)] = u
            dsh[(mk, cfg)] = sh(M, u, DESIGN)
            rows.append(dict(market=mk, setting=name(cfg), design_sharpe=round(dsh[(mk, cfg)], 3),
                             trades_design=int(ntr[M.ok & (M.iso >= DESIGN[0]) & (M.iso <= DESIGN[1])].sum())))
    with open(os.path.join(out, "design.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    def neighbours(cfg):
        lb, m, ck, xm = cfg
        out_ = []
        li, mi = LBS.index(lb), MS.index(m)
        for d_ in (-1, 1):
            if 0 <= li + d_ < len(LBS):
                out_.append((LBS[li + d_], m, ck, xm))
            if 0 <= mi + d_ < len(MS):
                out_.append((lb, MS[mi + d_], ck, xm))
        return out_

    picks = {}
    lines.append("")
    lines.append("Design 2011-18: each market's pick (best median Sharpe of the setting and its neighbours) and the paper's "
                 "setting for comparison")
    for mk in MKTS:
        score = {cfg: float(np.median([dsh[(mk, c)] for c in [cfg] + neighbours(cfg)])) for cfg in CFGS}
        best = max(CFGS, key=lambda c: (score[c], dsh[(mk, c)]))
        picks[mk] = best
        lines.append(f"  {mk}: pick {name(best)} (design Sharpe {dsh[(mk, best)]:+.2f}, robust {score[best]:+.2f}); "
                     f"paper L14 m1 every30 band {dsh[(mk, (14, 1.0, 30, 0))]:+.2f}; best single setting "
                     f"{name(max(CFGS, key=lambda c: dsh[(mk, c)]))} {max(dsh[(mk, c)] for c in CFGS):+.2f}; settings "
                     f"positive {sum(dsh[(mk, c)] > 0 for c in CFGS)} of {len(CFGS)}")

    # check 2: the picks' trades walked again
    nchk = 0
    for mk in MKTS:
        M = MK[mk]
        pts, ntr, log, k = run_cfg(M, picks[mk], cache[mk], log_n=400000)
        assert k < log.shape[0]
        nchk += EN.check_log(M, log, k, M.tick)
        tot = np.zeros(M.n)
        for r in log[:k]:
            tot[int(r[0])] += (r[9] - r[5]) * r[1]
        assert np.allclose(tot, pts, atol=1e-6), mk
    lines.append(f"check: {nchk:,} trades of the four picks walked again by round 40's exit rule and adding up to the kernel")

    # test, once
    lines.append("")
    lines.append("Test 2019 - Nov 2026, once, the picks only (Sharpe whole test; 2019-22; 2023-26):")
    passed = []
    for mk in MKTS:
        M, u = MK[mk], units[(mk, picks[mk])]
        t, h1, h2 = sh(M, u, TEST), sh(M, u, HALVES[0]), sh(M, u, HALVES[1])
        ok_ = t >= 0.5 and h1 > 0 and h2 > 0
        passed += [mk] if ok_ else []
        up_ = units[(mk, (14, 1.0, 30, 0))]
        lines.append(f"  {mk} sleeve ({name(picks[mk])}): {t:+.2f}; {h1:+.2f}; {h2:+.2f} -> {'passes' if ok_ else 'fails'} "
                     f"(the paper's setting: {sh(M, up_, TEST):+.2f}; {sh(M, up_, HALVES[0]):+.2f}; {sh(M, up_, HALVES[1]):+.2f})")
    # the ONR book's daily series (round 47, your MNQ file) for correlations
    here = os.path.dirname(os.path.abspath(__file__))
    onr = {int(np.datetime64(r["session"], "D").astype(np.int64)): float(r["all_three"])
           for r in csv.DictReader(open(os.path.join(here, "results_mnq_dec2", "results_r47", "daily_series.csv")))
           if r["period"] == "MNQ 2019-26" and r["session"] <= "2026-11-13"}

    def corr_onr(series):
        common = sorted(set(series) & set(onr))
        a = np.array([series[d] for d in common])
        b = np.array([onr[d] for d in common])
        return float(np.corrcoef(a, b)[0, 1]), len(common)

    for mk in MKTS:
        M = MK[mk]
        sd = {d: v for d, v, o, s_ in zip(M.days.tolist(), units[(mk, picks[mk])].tolist(), M.ok.tolist(), M.iso.tolist())
              if o and TEST[0] <= s_ <= TEST[1]}
        c_, n_ = corr_onr(sd)
        lines.append(f"  {mk} sleeve: daily correlation with the ONR book on 2019-26 {c_:+.2f} ({n_} sessions)")
    if passed:
        book = L.by_day([(MK[m].days, units[(m, picks[m])], MK[m].ok) for m in passed])
        bt = [L.sharpe(list(L.in_period(book, per).values())) for per in (TEST,) + HALVES]
        c_, n_ = corr_onr(L.in_period(book, TEST))
        ok_book = bt[0] >= 1.0 and bt[1] > 0 and bt[2] > 0
        lines.append(f"the noise book ({', '.join(passed)} at equal risk): test {bt[0]:+.2f}; {bt[1]:+.2f}; {bt[2]:+.2f}; "
                     f"correlation with ONR {c_:+.2f} -> " + ("PASSES step 1 (step 2: its own evaluation, funded accounts and "
                                                              "your plan)" if ok_book else "fails step 1"))
    else:
        lines.append("no sleeve passes: the noise book fails step 1")
    allb = L.by_day([(MK[m].days, units[(m, picks[m])], MK[m].ok) for m in MKTS])
    lines.append("information: all four picks at equal risk, test " + "; ".join(
        f"{L.sharpe(list(L.in_period(allb, per).values())):+.2f}" for per in (TEST,) + HALVES) +
        f"; design {L.sharpe(list(L.in_period(allb, DESIGN).values())):+.2f}")
    txt = "\n".join(lines) + "\n"
    open(os.path.join(out, "decision.txt"), "w").write(txt)
    print(txt, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:6])
