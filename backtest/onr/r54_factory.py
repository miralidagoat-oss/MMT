#!/usr/bin/env python3
"""Round 54 (PREREG_R54.md): the strategy factory. 25 entries x 6 conditions x 4 exits = 600 mechanisms on each of six
markets (3,600 tests), on round 40's 1-minute data, design 2011-18 under one luck filter, test 2019-26 once.

usage: python3 -I r54_factory.py NQ_CFD_DIR GOLD_CRUDE_DIR NQ1619_DIR MNQ_DIR FX_DIR OUT_DIR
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
from r40_hunt import NM, minute  # noqa: E402

DES, TST = ("2011-01-01", "2018-12-31"), ("2019-01-01", "2026-11-13")
HALVES = (("2019-01-01", "2022-12-31"), ("2023-01-01", "2026-11-13"))
MKTS = ("NQ", "ES", "GC", "CL", "6E", "6B")
REF = {"NQ": "ES", "ES": "NQ", "GC": "ES", "CL": "ES", "6E": "ES", "6B": "ES"}
ENTRIES = ["OR30 breakout", "OR60 breakout", "prior-day range breakout", "overnight range breakout",
           "Asian range breakout", "OR30 first-touch fade", "prior-day high/low fade", "overnight high/low fade",
           "gap continuation", "gap fade", "overnight-move continuation", "overnight-move fade", "morning momentum",
           "morning reversal", "midday momentum", "midday reversal", "prior-day continuation", "prior-day reversal",
           "20-day trend", "RSI(2) mean reversion", "close-location continuation", "close-location reversal",
           "open outside prior range, continuation", "open outside prior range, fade", "cross-market overnight"]
CONDS = ["any day", "high volatility", "low volatility", "up-trend", "down-trend", "after NR4"]
EXITS = ["day end", "day end, 0.25 ADR stop", "day end, 0.25 stop, 0.5 target", "the cut, 0.25 stop"]
DRAWS = 400


@njit(cache=True)
def first_touch(O, H_, L_, ok, up, dn, ja, jb):
    """per session: the first minute in [ja, jb) whose high reaches up (side -1 to fade) or low reaches dn (side +1);
    a bar reaching both, none"""
    n = O.shape[0]
    side = np.zeros(n, np.int64)
    when = np.full(n, -1, np.int64)
    for i in range(n):
        if not ok[i] or up[i] != up[i] or dn[i] != dn[i]:
            continue
        for j in range(ja, jb):
            if O[i, j] != O[i, j]:
                continue
            hu, hd = H_[i, j] >= up[i], L_[i, j] <= dn[i]
            if hu and hd:
                break
            if hu or hd:
                side[i] = -1 if hu else 1
                when[i] = j
                break
    return side, when


def rng_hl(M, a, b, min_frac):
    seg_h, seg_l = M.H[:, a:b], M.L[:, a:b]
    cnt = np.isfinite(seg_h).sum(axis=1)
    with np.errstate(all="ignore"):
        hh = np.nanmax(np.where(cnt[:, None] > 0, seg_h, -np.inf), axis=1)
        ll = np.nanmin(np.where(cnt[:, None] > 0, seg_l, np.inf), axis=1)
    good = cnt >= min_frac * (b - a)
    return np.where(good, hh, np.nan), np.where(good, ll, np.nan)


def blocks(M):
    """the building blocks of one market, every session"""
    n, d0, d1 = M.n, M.d0, M.d1
    B = dict(MORN=d0 + 60, MID=d0 + 180, CUT=min(d0 + 210, d1 - 5))
    B["or30"] = rng_hl(M, d0, d0 + 30, 0.8)
    B["or60"] = rng_hl(M, d0, d0 + 60, 0.8)
    B["on"] = rng_hl(M, 0, d0, 0.5)
    B["asia"] = rng_hl(M, 0, 540, 0.5)
    first = np.full(n, np.nan)
    for i in range(n):
        js = np.flatnonzero(np.isfinite(M.O[i, :60]))
        if len(js):
            first[i] = M.O[i, js[0]]
    B["onmove"] = M.dopen - first
    B["gap"] = M.dopen - M.pc
    with np.errstate(all="ignore"):
        B["m_morn"] = M.CF[:, B["MORN"] - 1] - M.dopen
        B["m_mid"] = M.CF[:, B["MID"] - 1] - M.dopen
    full_idx = np.flatnonzero(M.full)
    ma20, rsi2, volmed = np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)
    closes, adrs = [], []
    ag = al = None
    last_c = None
    rsi_at = {}
    for i in full_idx:                                   # values known after session i's close
        c = M.dclose[i]
        if last_c is not None:
            ch = c - last_c
            g, l_ = max(ch, 0.0), max(-ch, 0.0)
            if ag is None:
                ag, al = g, l_
            else:
                ag, al = (ag + g) / 2.0, (al + l_) / 2.0      # Wilder's smoothing, period 2
            rsi_at[i] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
        last_c = c
        closes.append(c)
        rsi_at.setdefault(i, np.nan)
        if len(closes) >= 20:
            ma20[i] = np.mean(closes[-20:])
    for i in range(n):                                   # use the previous full session's values
        p = M.prev[i]
        if p >= 0:
            B.setdefault("ma20", np.full(n, np.nan))[i] = ma20[p]
            rsi2[i] = rsi_at.get(p, np.nan)
    B.setdefault("ma20", np.full(n, np.nan))
    B["rsi2"] = rsi2
    hist = []
    for i in range(n):
        if len(hist) >= 60:
            volmed[i] = np.median(hist[-60:])
        if M.full[i] and np.isfinite(M.adr[i]):
            hist.append(M.adr[i])
    B["volmed"] = volmed
    with np.errstate(all="ignore"):
        B["cloc"] = (M.pc - M.pl) / (M.ph - M.pl)
    rng = M.dhigh - M.dlow
    nr4 = np.zeros(n, bool)
    body = np.full(n, np.nan)
    for i in range(n):
        p = M.prev[i]
        if p < 0:
            continue
        body[i] = M.dclose[p] - M.dopen[p]
        chain = [p]
        while len(chain) < 4 and M.prev[chain[-1]] >= 0:
            chain.append(M.prev[chain[-1]])
        if len(chain) == 4:
            nr4[i] = rng[p] <= np.min(rng[chain])
    B["nr4"], B["body"] = nr4, body
    return B


def sgn(x):
    return np.where(x > 0, 1, np.where(x < 0, -1, 0)).astype(np.int64)


def entry_spec(M, B, e, ref_onmove):
    """(etype array, side, ja, jb, up, dn) for entry e on every session, before conditions"""
    n, d0 = M.n, M.d0
    S = H._spec(n)
    tk = M.tick
    if e <= 4:
        hl = {0: B["or30"], 1: B["or60"], 2: (M.ph, M.pl), 3: B["on"], 4: B["asia"]}[e]
        good = np.isfinite(hl[0]) & np.isfinite(hl[1])
        S["etype"][good] = 1
        S["up"], S["dn"] = hl[0] + tk, hl[1] - tk
        S["ja"][:] = {0: d0 + 30, 1: d0 + 60, 2: d0, 3: d0, 4: 540}[e]
        S["jb"][:] = d0 if e == 4 else B["CUT"]
        return S
    if e <= 7:
        hl = {5: B["or30"], 6: (M.ph, M.pl), 7: B["on"]}[e]
        ja = d0 + 30 if e == 5 else d0
        side, when = B["touch"][e] if e in B.get("touch", {}) else first_touch(M.O, M.H, M.L, M.ok, hl[0] + tk, hl[1] - tk, ja, B["CUT"])
        B.setdefault("touch", {})[e] = (side, when)
        msk = side != 0
        S["etype"][msk] = 0
        S["side"][msk] = side[msk]
        S["ja"][msk], S["jb"][msk] = when[msk] + 1, when[msk] + 6
        return S
    sd = None
    if e in (8, 9):
        sd = sgn(B["gap"]) * (np.abs(B["gap"]) >= 0.1 * M.adr)
        sd = sd if e == 8 else -sd
    elif e in (10, 11):
        sd = sgn(B["onmove"]) * (1 if e == 10 else -1)
    elif e in (12, 13, 14, 15):
        mv = B["m_morn"] if e in (12, 13) else B["m_mid"]
        sd = sgn(mv) * (1 if e in (12, 14) else -1)
        t0 = B["MORN"] if e in (12, 13) else B["MID"]
        msk = (sd != 0) & np.isfinite(mv)
        S["etype"][msk] = 0
        S["side"][msk] = sd[msk]
        S["ja"][:], S["jb"][:] = t0, t0 + 5
        return S
    elif e in (16, 17):
        sd = sgn(B["body"]) * (1 if e == 16 else -1)
    elif e == 18:
        sd = sgn(M.pc - B["ma20"])
    elif e == 19:
        sd = np.where(B["rsi2"] < 15, 1, np.where(B["rsi2"] > 85, -1, 0)).astype(np.int64)
    elif e in (20, 21):
        sd = np.where(B["cloc"] >= 0.75, 1, np.where(B["cloc"] <= 0.25, -1, 0)).astype(np.int64) * (1 if e == 20 else -1)
    elif e in (22, 23):
        sd = np.where(M.dopen > M.ph, 1, np.where(M.dopen < M.pl, -1, 0)).astype(np.int64) * (1 if e == 22 else -1)
    elif e == 24:
        sd = sgn(ref_onmove)
    sd = np.where(np.isnan(sd.astype(float)), 0, sd).astype(np.int64)
    msk = sd != 0
    S["etype"][msk] = 0
    S["side"][msk] = sd[msk]
    S["ja"][:], S["jb"][:] = d0, d0 + 5
    return S


def cond_mask(M, B, c):
    if c == 0:
        return np.ones(M.n, bool)
    if c in (1, 2):
        hv = np.isfinite(B["volmed"]) & (M.adr >= B["volmed"])
        return hv if c == 1 else (np.isfinite(B["volmed"]) & (M.adr < B["volmed"]))
    if c in (3, 4):
        ok = np.isfinite(B["ma20"]) & np.isfinite(M.pc)
        return ok & ((M.pc > B["ma20"]) if c == 3 else (M.pc < B["ma20"]))
    return B["nr4"]


def run_mech(M, B, e, c, x, ref_onmove, log_n=0):
    S = entry_spec(M, B, e, ref_onmove)
    S["etype"][~cond_mask(M, B, c)] = -1
    S["jx"][:] = M.d1 if x < 3 else B["CUT"]
    smode, tg = (0, 0.0) if x == 0 else (1, 2.0 if x == 2 else 0.0)
    if smode:
        S["sd"] = 0.25 * M.adr
    log = np.zeros((log_n, EN.LOGW)) if log_n else H.EMPTY_LOG
    pts, ntr, k = EN.k_single(M.O, M.H, M.L, M.C, M.ok, S["etype"], S["side"], S["ja"], S["jb"], S["up"], S["dn"],
                              smode, S["sd"], S["s_lo"], S["s_hi"], tg, S["jx"], M.tick, M.tick, log)
    return pts, ntr, log, k


def plain_blocks_check(M, B, rng):
    """the building blocks again in plain Python on 50 random sessions"""
    for i in rng.choice(np.flatnonzero(M.ok), 50, replace=False):
        d0 = M.d0
        for key, a, b, frac in (("or30", d0, d0 + 30, 0.8), ("on", 0, d0, 0.5), ("asia", 0, 540, 0.5)):
            hs = [M.H[i, j] for j in range(a, b) if math.isfinite(M.H[i, j])]
            ls = [M.L[i, j] for j in range(a, b) if math.isfinite(M.L[i, j])]
            if len(hs) >= frac * (b - a):
                assert max(hs) == B[key][0][i] and min(ls) == B[key][1][i], (M.name, key, i)
            else:
                assert not math.isfinite(B[key][0][i])
        assert (math.isnan(B["gap"][i]) and math.isnan(M.dopen[i] - M.pc[i])) or B["gap"][i] == M.dopen[i] - M.pc[i]
        p = M.prev[i]
        if p >= 0:
            fulls = [k for k in range(p + 1) if M.full[k]]
            if len(fulls) >= 20:
                ref = sum(M.dclose[k] for k in fulls[-20:]) / 20
                assert abs(ref - B["ma20"][i]) < 1e-9 * abs(ref), (M.name, "ma20", i)
            ag = al = None
            for a_, b_ in zip(fulls[:-1], fulls[1:]):
                ch = M.dclose[b_] - M.dclose[a_]
                g, l_ = max(ch, 0.0), max(-ch, 0.0)
                ag, al = (g, l_) if ag is None else ((ag + g) / 2.0, (al + l_) / 2.0)
            if ag is not None:
                ref = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
                assert abs(ref - B["rsi2"][i]) < 1e-9, (M.name, "rsi2", i)
            chain = [p]
            while len(chain) < 4 and M.prev[chain[-1]] >= 0:
                chain.append(M.prev[chain[-1]])
            if len(chain) == 4:
                rr = [M.dhigh[k] - M.dlow[k] for k in chain]
                assert (rr[0] <= min(rr)) == bool(B["nr4"][i]), (M.name, "nr4", i)
        prior = [M.adr[k] for k in range(i) if M.full[k] and math.isfinite(M.adr[k])]
        if len(prior) >= 60:
            s_ = sorted(prior[-60:])
            assert abs((s_[29] + s_[30]) / 2 - B["volmed"][i]) < 1e-12, (M.name, "volmed", i)


def main(dcfd, dgc, dnq, dmnq, dfx, out):
    os.makedirs(out, exist_ok=True)
    MK = H.load_all(dcfd, dgc, dnq, dmnq, dfx, markets=MKTS)
    lines = ["Round 54 (PREREG_R54.md)", ""]
    rng = np.random.default_rng(54)
    BL = {m: blocks(MK[m]) for m in MKTS}
    for m in MKTS:
        plain_blocks_check(MK[m], BL[m], rng)
    lines.append("check: the ranges, gap, 20-day average, 2-day RSI, NR4 and the volatility median written again in plain "
                 "Python agree on 50 random sessions of every market")
    refmove = {}
    for m in MKTS:
        R = MK[REF[m]]
        pos = {int(d): i for i, d in enumerate(R.days)}
        refmove[m] = np.array([BL[REF[m]]["onmove"][pos[int(d)]] if int(d) in pos else np.nan for d in MK[m].days])
    allday = sorted(set().union(*[set(MK[m].days.tolist()) for m in MKTS]))
    dpos = {d: i for i, d in enumerate(allday)}
    iso = np.array([str(np.datetime64(int(d), "D")) for d in allday])
    names, V, MS = [], [], []
    for m in MKTS:
        M = MK[m]
        idx = np.array([dpos[int(d)] for d in M.days])
        for e in range(25):
            for c in range(6):
                for x in range(4):
                    pts, ntr, _, _ = run_mech(M, BL[m], e, c, x, refmove[m])
                    u = H.per_session(M, pts, ntr)[1]
                    v = np.zeros(len(allday), np.float64)
                    k = np.zeros(len(allday), bool)
                    v[idx[M.ok]] = u[M.ok]
                    k[idx[M.ok]] = True
                    names.append((m, e, c, x))
                    V.append(v)
                    MS.append(k)
        print(f"{m} done", flush=True)
    V, MS = np.array(V), np.array(MS)
    dm = (iso >= DES[0]) & (iso <= DES[1])

    def trow(mask):
        n = mask.sum(axis=1)
        s1 = (V * mask).sum(axis=1)
        s2 = (V * V * mask).sum(axis=1)
        var = (s2 - s1 * s1 / n) / (n - 1)
        return np.where(var > 1e-18, (s1 / n) / np.sqrt(np.maximum(var, 1e-300)) * np.sqrt(n), 0.0)
    MD = MS & dm[None, :]
    tD = trow(MD)
    for k_ in rng.choice(len(names), 50, replace=False):        # the vector t equals round 40's tstat
        x_ = V[k_][MD[k_]]
        assert abs(H.tstat(x_) - tD[k_]) < 1e-6, names[k_]
    Vd = V * MD
    s2 = (Vd * Vd).sum(axis=1)
    n_ = MD.sum(axis=1)
    SG = rng.choice([-1.0, 1.0], size=(len(allday), DRAWS))
    S1 = Vd @ SG
    var = (s2[:, None] - S1 * S1 / n_[:, None]) / (n_[:, None] - 1)
    tmax = np.max(np.where(var > 1e-18, (S1 / n_[:, None]) / np.sqrt(np.maximum(var, 1e-300)) * np.sqrt(n_[:, None]), 0.0), axis=0)
    guard = max(3.0, float(np.percentile(tmax, 95)))
    n2, n3 = int((tD >= 2.0).sum()), int((tD >= 3.0).sum())
    lines.append(f"{len(names):,} mechanisms; design t >= 2.0: {n2} (luck alone about {0.0228 * len(names):.0f}); "
                 f">= 3.0: {n3} (about {0.00135 * len(names):.0f}); best {tD.max():+.2f}")
    lines.append(f"luck filter: t >= 3.0 and above the random-sign maximum's 95th percentile ({np.percentile(tmax, 95):.2f}) "
                 f"-> {guard:.2f}")
    masks = {p: MS & ((iso >= p[0]) & (iso <= p[1]))[None, :] for p in (TST,) + HALVES}
    tT = trow(masks[TST])
    sH = {p: (V * masks[p]).sum(axis=1) for p in HALVES}

    def label(k_):
        m, e, c, x = names[k_]
        return f"{m}: {ENTRIES[e]} | {CONDS[c]} | {EXITS[x]}"
    order = np.argsort(-tD)
    lines.append("")
    lines.append("The 20 best design mechanisms (design t; test t; 2019-22 / 2023-26 sums in ADR units) - information:")
    for k_ in order[:20]:
        lines.append(f"  {label(k_)}: {tD[k_]:+.2f}; {tT[k_]:+.2f}; {sH[HALVES[0]][k_]:+.1f} / {sH[HALVES[1]][k_]:+.1f}")
    surv = [int(k_) for k_ in order if tD[k_] >= guard]
    nchk = 0
    for k_ in set(surv) | set(int(z) for z in rng.choice(len(names), 30, replace=False)):
        m, e, c, x = names[k_]
        M = MK[m]
        pts, ntr, log, kk = run_mech(M, BL[m], e, c, x, refmove[m], log_n=300000)
        assert kk < log.shape[0]
        nchk += EN.check_log(M, log, kk, M.tick)
    lines.append(f"check: {nchk:,} trades of every survivor and 30 random mechanisms walked again by round 40's exit rule")
    lines.append("")
    if not surv:
        lines.append("decision: no mechanism passes the luck filter on 2011-18 -> nothing is tested; the round ends")
    else:
        passed = []
        lines.append(f"{len(surv)} mechanism(s) pass the luck filter; the test, once:")
        for k_ in surv:
            ok = tT[k_] >= 2.0 and sH[HALVES[0]][k_] > 0 and sH[HALVES[1]][k_] > 0
            passed += [label(k_)] if ok else []
            lines.append(f"  {label(k_)}: design {tD[k_]:+.2f}; test {tT[k_]:+.2f}; halves {sH[HALVES[0]][k_]:+.1f} / "
                         f"{sH[HALVES[1]][k_]:+.1f} -> {'PASSES' if ok else 'fails'}")
        lines.append("decision: " + ("PASS: " + "; ".join(passed) + " -> step 2 in a new round" if passed else "none passes the test"))
    with open(os.path.join(out, "mechanisms.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["market", "entry", "condition", "exit", "design_t", "test_t", "sum_2019_22", "sum_2023_26"])
        for k_ in order:
            m, e, c, x = names[k_]
            w.writerow([m, ENTRIES[e], CONDS[c], EXITS[x], f"{tD[k_]:.3f}", f"{tT[k_]:.3f}", f"{sH[HALVES[0]][k_]:.2f}",
                        f"{sH[HALVES[1]][k_]:.2f}"])
    txt = "\n".join(lines) + "\n"
    open(os.path.join(out, "decision.txt"), "w").write(txt)
    print(txt, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:7])
