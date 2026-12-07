#!/usr/bin/env python3
"""Round 13 (PREREG_R13.md): a correlation scan of the book's trades.

Every trade of five sets (the evaluation trade's overnight and drive trades, a fresh Lucid 25K bracket every session;
the funded overnight, pyramid and IB legs at 1 MNQ) against about 60 things known before its entry: calendar,
volatility and VXN, price and trend, the indicator's score and its 14 parts, the book's own state, volume. Spearman
correlation with the trade's net $. Screen on half A (before Dec 1 2022): two-sided permutation p < 0.05. Confirm on
half B: one-sided permutation p in the screened direction, Benjamini-Hochberg at 10% across every screened pair, and a
one-sided circular-shift p < 0.05.

usage: ONR_OD_K=0.05 python3 -I corr_scan.py FUT_DATA_DIR VXN_CSV OUT_DIR
  FUT_DATA_DIR holds NQFUT.npz, NQFUT_V.npz and SPXUSD.npz (README, "Your original MNQ file")
  VXN_CSV is Cboe's VXN_History.csv (not committed)
Writes to OUT_DIR:
  scan.csv   every (set, thing) pair: the correlation and p in half A, half B and over all sessions, screened,
             confirmed, and $ per trade and the win rate in the thing's bottom and top thirds (cut points from half A)
             or in its no and yes groups
  legs.csv   how the legs move together: same-session correlations of the funded legs, and each set's lag 1
  posthoc.csv  added after the results, deciding nothing: every screened pair and every pair that passed over all
             sessions, again on the size-free result (evaluation trades: $ rounded to $25, which removes the $1 a
             contract on 1-11 MNQ; funded legs: R = $ / $ risked), by half; the confirmed pairs also by thirds, with
             the evaluation trade's exits by kind
  legs_posthoc.csv  added after the results, deciding nothing: legs.csv again on the size-free result
Checks (asserted before anything is written):
  1. every evaluation trade's exit equals round 12's raw-bar loop's; the funded legs equal r7_accounts.precompute's
  2. the price and volume things equal a separately written pandas pipeline over the raw bars on every session
  3. Spearman two ways (own ranks; pandas' ranks and Pearson) and Benjamini-Hochberg two ways agree; the
     t-approximation is reported
  4. the score equals the mean of its 14 parts on every session used
"""
import csv
import datetime as dt
import math
import os
import sys
import warnings
from bisect import bisect_left

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import be_test as BT  # noqa: E402
import engine as E  # noqa: E402
import mae_test as M  # noqa: E402  round 12: the evaluation trade, the funded legs and their raw-bar checks
import r7_accounts as X  # noqa: E402
import research7 as R7  # noqa: E402
from account import COMM_RT, is_half  # noqa: E402

SPLIT = "2022-12-01"
NPERM = 10_000
SEED = 20261207
SETS = ("eval overnight", "eval drive", "funded overnight", "pyramid", "IB")
ON_SETS = ("eval overnight", "funded overnight")
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")
# FOMC statement days: the last day of each scheduled meeting, from the Federal Reserve's calendar pages
# (fomccalendars.htm for 2021-2027, fomchistorical2019.htm and fomchistorical2020.htm, read Dec 7 2026). Unscheduled
# meetings, notation votes and the cancelled March 2020 meeting are left out.
FOMC = {dt.date.fromisoformat(x) for x in (
    "2019-01-30", "2019-03-20", "2019-05-01", "2019-06-19", "2019-07-31", "2019-09-18", "2019-10-30", "2019-12-11",
    "2020-01-29", "2020-04-29", "2020-06-10", "2020-07-29", "2020-09-16", "2020-11-05", "2020-12-16",
    "2021-01-27", "2021-03-17", "2021-04-28", "2021-06-16", "2021-07-28", "2021-09-22", "2021-11-03", "2021-12-15",
    "2022-01-26", "2022-03-16", "2022-05-04", "2022-06-15", "2022-07-27", "2022-09-21", "2022-11-02", "2022-12-14",
    "2023-02-01", "2023-03-22", "2023-05-03", "2023-06-14", "2023-07-26", "2023-09-20", "2023-11-01", "2023-12-13",
    "2024-01-31", "2024-03-20", "2024-05-01", "2024-06-12", "2024-07-31", "2024-09-18", "2024-11-07", "2024-12-18",
    "2025-01-29", "2025-03-19", "2025-05-07", "2025-06-18", "2025-07-30", "2025-09-17", "2025-10-29", "2025-12-10",
    "2026-01-28", "2026-03-18", "2026-04-29", "2026-06-17", "2026-07-29", "2026-09-16", "2026-10-28", "2026-12-09")}
PARTS = ("S&P close vs its 5-day mean", "S&P close vs its 10-day mean", "S&P close vs its 20-day mean",
         "S&P 3-day return", "S&P 5-day return", "S&P 10-day return", "S&P close vs its 10-day high",
         "S&P close vs its 20-day high", "S&P close vs its 60-day high", "S&P close location, 3 days",
         "S&P close location, 5 days", "S&P up days of the last 5", "S&P opening gap", "S&P night below the prior low")


# ------------------------------------------------------------------------------------------------ statistics
def ranks(x):
    """Average ranks (ties share the mean of their ranks), 1-based."""
    x = np.asarray(x, float)
    o = np.argsort(x, kind="mergesort")
    xs = x[o]
    n = len(x)
    edges = np.flatnonzero(np.diff(xs) != 0) + 1
    st, en = np.r_[0, edges], np.r_[edges, n]
    r = np.empty(n)
    r[o] = np.repeat((st + en - 1) / 2.0 + 1.0, en - st)
    return r


def zs(v):
    v = v - v.mean()
    s = math.sqrt(float((v * v).sum()))
    return v / s if s > 0 else None


def betainc(a, b, x):
    """Regularized incomplete beta I_x(a, b) (continued fraction, Numerical Recipes 6.4)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    lb = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1.0 - x)
    if x < (a + 1.0) / (a + b + 2.0):
        return math.exp(lb) * _betacf(a, b, x) / a
    return 1.0 - math.exp(lb) * _betacf(b, a, 1.0 - x) / b


def _betacf(a, b, x):
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 1000):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        de = d * c
        h *= de
        if abs(de - 1.0) < 1e-15:
            break
    return h


def p_t(r, n):
    """Two-sided p of a correlation r on n pairs by the t-approximation (n - 2 degrees of freedom)."""
    df = n - 2
    if abs(r) >= 1.0:
        return 0.0
    t2 = r * r * df / (1.0 - r * r)
    return betainc(df / 2.0, 0.5, df / (df + t2))


def bh_stepup(p, q):
    p = np.asarray(p, float)
    m = len(p)
    o = np.argsort(p, kind="mergesort")
    ok = p[o] <= q * np.arange(1, m + 1) / m
    k = int(np.flatnonzero(ok).max()) + 1 if ok.any() else 0
    rej = np.zeros(m, bool)
    rej[o[:k]] = True
    return rej


def bh_adjusted(p, q):
    """The same decision a second way: Benjamini-Hochberg adjusted p-values <= q."""
    p = np.asarray(p, float)
    m = len(p)
    o = np.argsort(p, kind="mergesort")
    adj = np.minimum.accumulate((p[o] * m / np.arange(1, m + 1))[::-1])[::-1]
    rej = np.zeros(m, bool)
    rej[o] = np.minimum(adj, 1.0) <= q
    return rej


def circ_p(zx, zy, rho, sign):
    """One-sided circular-shift p: zy shifted against zx by every offset 1 .. n - 1, in time order."""
    n = len(zy)
    hits = sum(1 for s in range(1, n) if sign * float(zx @ np.roll(zy, s)) >= sign * rho - 1e-12)
    return (1 + hits) / n


# ------------------------------------------------------------------------------------------------ the trades
def collect_trades(D):
    """{set: [dict(i, d, side, pnl)]} in time order; with check 1."""
    out = {st: [] for st in SETS}
    idx = {int(d): i for i, d in enumerate(D.days)}
    n1 = 0
    for k, p, lg, ntr in M.eval_series(0.0):
        if lg is None:
            continue
        d, leg, side, E0, sd, td, slip, px, why, kx = lg
        r = M.ref_eval_exit(d, leg, side, sd, td, 0.0)                     # check 1
        assert abs(r[0] - E0) < 1e-9 and abs(r[1] - px) < 1e-9, (d, leg, r, E0, px)
        n1 += 1
        out["eval overnight" if leg == "on" else "eval drive"].append(dict(i=idx[d], d=d, side=int(side), pnl=float(p),
                                                                            why=why))
    ft = M.funded_trades(dict(M.BUILT_F), 0.0)
    pub = BT.trades_of(D, X.G["legs"], M.G["live"])
    n2 = 0
    for lg, st in (("on", "funded overnight"), ("pyr", "pyramid"), ("ib", "IB")):
        assert [t[0] for t in ft[lg]] == [i for i, _ in pub[lg]], lg
        for (i, p, m1, m2, sd), (_, ref) in zip(ft[lg], pub[lg]):
            assert abs(ref - p) < 1e-9, (lg, D.iso[i], ref, p)              # check 1
            out[st].append(dict(i=int(i), d=int(D.days[i]), side=int(sd), pnl=float(p)))
            n2 += 1
    print(f"check 1: {n1} evaluation trades' exits equal the raw-bar loop's; {n2} funded leg trades equal "
          f"r7_accounts.precompute's", flush=True)
    return out


# ------------------------------------------------------------------------------------------------ price and volume
def session_base(D, S):
    """Per session (D's order): the unsigned price and volume quantities the things are made of (points or ratios),
    each from bars before the session or from the session's own bars up to the entry it serves."""
    n = len(D.days)
    rth = np.flatnonzero(D.has_rth)
    pos = np.full(n, -1)
    pos[rth] = np.arange(len(rth))
    prev = np.full(n, -1)                                   # the last session with an RTH before each session
    j = -1
    for i in range(n):
        prev[i] = j
        if D.has_rth[i]:
            j = i
    rc, rh, rl, ro = D.rc, D.rh, D.rl, D.ro
    R0, R1 = R7.RTH0, R7.RTH1
    rv = np.nansum(D.V[:, R0:R1], axis=1)
    has_n = np.isfinite(D.O[:, :R0]).any(axis=1)
    nights = np.flatnonzero(has_n)
    npos = np.full(n, -1)
    npos[nights] = np.arange(len(nights))
    B = {k: np.full(n, np.nan) for k in ("p_close", "p_ret", "p_rng", "p_clv", "ret5", "ret20", "ma50", "hi250",
                                          "volr", "gap", "night_rng", "nvolr", "d5", "ib_rng")}
    for i in range(n):
        p = prev[i]
        if p >= 0:
            q = pos[p]
            B["p_close"][i] = rc[p]
            B["p_rng"][i] = rh[p] - rl[p]
            if rh[p] > rl[p]:
                B["p_clv"][i] = (rc[p] - rl[p]) / (rh[p] - rl[p]) - 0.5
            if q >= 1:
                B["p_ret"][i] = rc[p] - rc[rth[q - 1]]
            if q >= 5:
                B["ret5"][i] = rc[p] - rc[rth[q - 5]]
            if q >= 20:
                B["ret20"][i] = rc[p] - rc[rth[q - 20]]
                B["volr"][i] = rv[p] / rv[rth[q - 20:q]].mean()
            if q >= 49:
                B["ma50"][i] = rc[p] - rc[rth[q - 49:q + 1]].mean()
            if q >= 249:
                B["hi250"][i] = rh[rth[q - 249:q + 1]].max() - rc[p]
            if D.has_rth[i]:
                B["gap"][i] = ro[i] - rc[p]
        if has_n[i]:
            hh, ll = D.H[i, :R0], D.L[i, :R0]
            B["night_rng"][i] = np.nanmax(hh) - np.nanmin(ll)
            if npos[i] >= 20:
                B["nvolr"][i] = np.nansum(D.V[i, :R0]) / np.array(
                    [np.nansum(D.V[k, :R0]) for k in nights[npos[i] - 20:npos[i]]]).mean()
        r = S.S.get(int(D.days[i]))
        if r is not None and "od" in r:
            B["d5"][i] = abs(r["od"]["E"] - r["rOpen"])
        if r is not None and "ib" in r:
            B["ib_rng"][i] = r["ib"]["H"] - r["ib"]["L"]
    B["adr"] = D.adr.astype(float).copy()
    return B, prev


def ref_base(fd, days):
    """Check 2, written separately: the same quantities from the raw bars with pandas."""
    z = np.load(os.path.join(fd, "NQFUT_V.npz"))
    df = pd.DataFrame({k: z[k] for k in ("t", "o", "h", "l", "c", "v")})
    df["sess"] = (df["t"] + 360) // 1440
    df["sm"] = ((df["t"] % 1440) - 1080) % 1440
    r = df[(df.sm >= 930) & (df.sm < 1320)]
    g = r.groupby("sess")
    T = pd.DataFrame({"o": g["o"].first(), "h": g["h"].max(), "l": g["l"].min(), "c": g["c"].last(),
                      "v": g["v"].sum(), "nb": g["t"].agg(lambda s: (s // 30).nunique())})
    T["ret1"] = T.c.diff(1)
    T["ret5"] = T.c.diff(5)
    T["ret20"] = T.c.diff(20)
    T["ma50"] = T.c - T.c.rolling(50).mean()
    T["hi250"] = T.h.rolling(250).max() - T.c
    T["rng"] = T.h - T.l
    T["clv"] = np.where(T.h > T.l, (T.c - T.l) / (T.h - T.l).where(T.h > T.l, 1.0) - 0.5, np.nan)
    T["volr"] = T.v / T.v.shift(1).rolling(20).mean()
    full = T[T.nb >= 13]
    fid, frng = full.index.to_numpy(), (full.h - full.l).to_numpy()
    cs = np.r_[0.0, np.cumsum(frng)]
    k = np.searchsorted(fid, days)
    kk = np.maximum(k, 14)
    adr = np.where(k >= 14, (cs[kk] - cs[kk - 14]) / 14.0, np.nan)
    nt = df[df.sm < 930].groupby("sess")
    N = pd.DataFrame({"h": nt["h"].max(), "l": nt["l"].min(), "v": nt["v"].sum()})
    N["vr"] = N.v / N.v.shift(1).rolling(20).mean()
    b = df[df.sm == 930].set_index("sess")
    ib = df[(df.sm >= 930) & (df.sm < 990)].groupby("sess")
    ti = T.index.to_numpy()
    kp = np.searchsorted(ti, days) - 1
    ok = kp >= 0
    out = {}
    for col, src in (("p_close", "c"), ("p_ret", "ret1"), ("p_rng", "rng"), ("p_clv", "clv"), ("ret5", "ret5"),
                     ("ret20", "ret20"), ("ma50", "ma50"), ("hi250", "hi250"), ("volr", "volr")):
        v = np.full(len(days), np.nan)
        v[ok] = T[src].to_numpy()[kp[ok]]
        out[col] = v
    out["gap"] = T.o.reindex(days).to_numpy() - out["p_close"]
    out["night_rng"] = (N.h - N.l).reindex(days).to_numpy()
    out["nvolr"] = N.vr.reindex(days).to_numpy()
    out["d5"] = (b.c - b.o).abs().reindex(days).to_numpy()
    out["ib_rng"] = (ib["h"].max() - ib["l"].min()).reindex(days).to_numpy()
    out["adr"] = adr
    return out


def check_base(fd, D, B):
    ref = ref_base(fd, D.days)
    notes = []
    for k, a in B.items():
        b = ref[k]
        fa, fb = np.isfinite(a), np.isfinite(b)
        both = fa & fb
        assert np.allclose(a[both], b[both], rtol=1e-9, atol=1e-6), (k, np.nanmax(np.abs(a[both] - b[both])))
        if k in ("d5", "ib_rng"):          # the engine's legs exist only where its entry bars do
            notes.append(f"{k} {both.sum()} (engine only {int((fa & ~fb).sum())}, pandas only {int((fb & ~fa).sum())})")
        else:
            assert np.array_equal(fa, fb), (k, int((fa != fb).sum()))
            notes.append(f"{k} {both.sum()}")
    print("check 2: the price and volume quantities equal the pandas pipeline's on every session (" + ", ".join(notes)
          + ")", flush=True)


# ------------------------------------------------------------------------------------------------ calendar and VXN
def calendar(D, prev):
    dates = list(D.date)
    n = len(dates)
    present = set(dates)
    F = {}
    wd = np.array([x.weekday() for x in dates])
    for k, nm in enumerate(DAYS):
        F[nm] = (wd == k).astype(float)
    for m, nm in enumerate(MONTHS, 1):
        F[nm] = np.array([x.month == m for x in dates], float)
    first3, last2 = np.full(n, np.nan), np.full(n, np.nan)
    rth = [i for i in range(n) if D.has_rth[i]]
    groups = {}
    for i in rth:
        groups.setdefault((dates[i].year, dates[i].month), []).append(i)
    keys = sorted(groups)
    for gi, ym in enumerate(keys):
        g = groups[ym]
        for r_, i in enumerate(g):
            first3[i] = float(r_ < 3)
        if gi + 1 < len(keys):                                  # the month is complete in the data
            for r_, i in enumerate(g):
                last2[i] = float(r_ >= len(g) - 2)
    F["first 3 sessions of the month"], F["last 2 sessions of the month"] = first3, last2
    opex, opexw = np.zeros(n), np.zeros(n)
    for i, x in enumerate(dates):
        tf = R7.third_friday(x.year, x.month)
        opex[i] = float(x == tf)
        opexw[i] = float(tf - dt.timedelta(days=4) <= x <= tf)
    F["options-expiry Friday"], F["options-expiry week"] = opex, opexw
    F["FOMC day"] = np.array([float(x in FOMC) for x in dates])
    F["day after FOMC"] = np.array([float(prev[i] >= 0 and dates[prev[i]] in FOMC) for i in range(n)])
    after, before = np.full(n, np.nan), np.full(n, np.nan)
    for i in range(n):
        def gap_days(a, b):
            d0 = a + dt.timedelta(days=1)
            while d0 < b:
                if d0.weekday() < 5 and d0 not in present:
                    return True
                d0 += dt.timedelta(days=1)
            return False
        if i > 0:
            after[i] = float(gap_days(dates[i - 1], dates[i]))
        if i + 1 < n:
            before[i] = float(gap_days(dates[i], dates[i + 1]) or is_half(int(D.days[i + 1])))
    F["after a market holiday"], F["before a holiday or half day"] = after, before
    F["jobs-report Friday"] = np.array([float(x.weekday() == 4 and x.day <= 7) for x in dates])
    return F


def load_vxn(path):
    rows = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            m, d, y = (int(x) for x in r["DATE"].split("/"))
            rows.append((dt.date(y, m, d), float(r["CLOSE"])))
    rows.sort()
    return [r[0] for r in rows], np.array([r[1] for r in rows])


# ------------------------------------------------------------------------------------------------ the things
def things(st, tr, D, S, B, CAL, VX, on_pnl):
    """[(trade, {thing: value})] for one set, in time order. Each value is known before the trade's entry."""
    vd, vc = VX
    sc_keys = np.array(sorted(S.score_raw))
    out = []
    cum = high = 0.0
    last_i, last_win, run = None, None, 0
    n_score = 0
    for t in tr:
        i, d, s = t["i"], t["d"], t["side"]
        a = float(D.adr[i])
        dd = D.date[i]
        f = {k: float(v[i]) for k, v in CAL.items()}
        # volatility
        f["ADR (points)"] = a
        w = D.adr[max(0, i - 100):i]
        f["ADR vs its 100-session mean"] = a / w.mean() if i >= 100 and np.isfinite(w).all() else np.nan
        f["prior session's range / ADR"] = B["p_rng"][i] / a
        j = bisect_left(vd, dd) - 1
        vx = vc[j] if j >= 0 else np.nan
        f["VXN"] = vx
        f["VXN 5-day change"] = vc[j] - vc[j - 5] if j >= 5 else np.nan
        f["VXN implied move / ADR"] = vx / 100.0 / math.sqrt(252.0) * B["p_close"][i] / a
        # price and trend, with the trade
        f["prior session's return / ADR (with)"] = B["p_ret"][i] / a * s
        f["5-session return / ADR (with)"] = B["ret5"][i] / a * s
        f["20-session return / ADR (with)"] = B["ret20"][i] / a * s
        f["prior close vs its 50-session average / ADR (with)"] = B["ma50"][i] / a * s
        f["below the 250-session high / ADR"] = B["hi250"][i] / a
        f["prior close location (with)"] = B["p_clv"][i] * s
        # NQ minus S&P, the prior session's return in %, over the ADR in % of the prior close
        p = None
        k = i - 1
        while k >= 0 and not D.has_rth[k]:
            k -= 1
        if k >= 1:
            k2 = k - 1
            while k2 >= 0 and not D.has_rth[k2]:
                k2 -= 1
            s1, s2 = S.srth.get(int(D.days[k])), S.srth.get(int(D.days[k2])) if k2 >= 0 else None
            if s1 is not None and s2 is not None and s1["nb"] >= 13 and s2["nb"] >= 13:
                nq = (D.rc[k] / D.rc[k2] - 1.0) * 100.0
                sp = (s1["c"] / s2["c"] - 1.0) * 100.0
                p = (nq - sp) / (a / D.rc[k] * 100.0) * s
        f["NQ minus S&P prior return (with)"] = np.nan if p is None else p
        # the score
        sc = S.S[d]["score"]
        f["score (with)"] = sc * s
        if st in ON_SETS:
            f["entry vs prior close / ADR (with)"] = (S.S[d]["on"]["E"] - B["p_close"][i]) / a * s
            kk = int(np.searchsorted(sc_keys, d)) - 1
            zz = S.feats.get(int(sc_keys[kk])) if kk >= 0 else None
            assert zz is not None and abs(float(np.mean(zz)) - sc) < 1e-12, (st, d)     # check 4
            n_score += 1
            for q, nm in enumerate(PARTS):
                f[f"score part {q + 1}: {nm} (with)"] = float(zz[q]) * s
        else:
            f["night's range / ADR"] = B["night_rng"][i] / a
            f["09:30-09:35 move / ADR"] = B["d5"][i] / a
            f["gap / ADR (with)"] = B["gap"][i] / a * s
            f["overnight side (with)"] = float(S.on_side(d) * s)
            f["this morning's overnight $"] = on_pnl.get(i, 0.0)
            f["night volume vs its 20-session average"] = B["nvolr"][i]
            if st == "IB":
                f["IB range / ADR"] = B["ib_rng"][i] / a
        f["prior RTH volume vs its 20-session average"] = B["volr"][i]
        # the book's own state: this set's series before the trade
        f["previous trade won"] = np.nan if last_win is None else float(last_win)
        f["losses in a row"] = np.nan if last_i is None else float(run)
        f["$ below the running high"] = np.nan if last_i is None else high - cum
        f["sessions since the previous trade"] = np.nan if last_i is None else float(i - last_i)
        f["long"] = float(s == 1)
        out.append((t, f))
        cum += t["pnl"]
        high = max(high, cum)
        run = 0 if t["pnl"] > 0 else run + 1
        last_i, last_win = i, t["pnl"] > 0
    return out, n_score


GROUP = {**{k: "calendar" for k in DAYS + MONTHS}, "first 3 sessions of the month": "calendar",
         "last 2 sessions of the month": "calendar", "options-expiry Friday": "calendar",
         "options-expiry week": "calendar", "FOMC day": "calendar", "day after FOMC": "calendar",
         "after a market holiday": "calendar", "before a holiday or half day": "calendar",
         "jobs-report Friday": "calendar"}


def group_of(name):
    if name in GROUP:
        return GROUP[name]
    if name.startswith("score") or name in ("overnight side (with)", "this morning's overnight $"):
        return "score"
    if name in ("previous trade won", "losses in a row", "$ below the running high", "sessions since the previous trade"):
        return "state"
    if "volume" in name:
        return "volume"
    if name == "long":
        return "side"
    if name.startswith(("ADR", "VXN", "prior session's range", "night's range", "09:30", "IB range")):
        return "volatility"
    return "price"


# ------------------------------------------------------------------------------------------------ the scan
def corr_block(rng, y, Xm):
    """Spearman of y with each column of Xm (rows: trades with every column finite), and permutation p's
    (two-sided, one-sided up, one-sided down) from NPERM shuffles of y."""
    zy = zs(ranks(y))
    cols = [zs(ranks(Xm[:, c])) for c in range(Xm.shape[1])]
    ok = [c is not None for c in cols]
    Z = np.column_stack([c if c is not None else np.zeros(len(y)) for c in cols])
    rho = Z.T @ zy
    P = rng.permuted(np.tile(np.arange(len(y), dtype=np.int32), (NPERM, 1)), axis=1)
    R = zy[P] @ Z
    eps = 1e-12
    p2 = (1 + (np.abs(R) >= np.abs(rho) - eps).sum(0)) / (NPERM + 1)
    pu = (1 + (R >= rho - eps).sum(0)) / (NPERM + 1)
    pd_ = (1 + (R <= rho + eps).sum(0)) / (NPERM + 1)
    return rho, p2, pu, pd_, np.array(ok), Z, zy


def scan(rows_by_set, D):
    rng = np.random.default_rng(SEED)
    res = []
    n_pd = 0
    for st in SETS:
        rows = rows_by_set[st]
        names = []
        for _, f in rows:
            names += [k for k in f if k not in names]
        Xa = np.array([[f.get(k, np.nan) for k in names] for _, f in rows], float)
        y = np.array([t["pnl"] for t, _ in rows])
        hA = np.array([D.iso[t["i"]] < SPLIT for t, _ in rows])
        halves = {"A": hA, "B": ~hA, "all": np.ones(len(rows), bool)}
        # eligibility (PREREG_R13): >= 30 trades with the thing in each half; yes/no: >= 15 in the smaller group
        info = {}
        for c, nm in enumerate(names):
            x = Xa[:, c]
            fin = np.isfinite(x)
            yn = set(np.unique(x[fin])) <= {0.0, 1.0}
            el = all((fin & halves[h]).sum() >= 30 for h in "AB")
            if yn:
                el = el and all(min(((x == 1) & halves[h]).sum(), ((x == 0) & halves[h]).sum()) >= 15 for h in "AB")
            el = el and all(len(np.unique(x[fin & halves[h]])) > 1 for h in "AB")
            info[nm] = dict(c=c, yn=yn, el=el)
        stats = {h: {} for h in halves}
        for h, hm in halves.items():
            cols = [nm for nm in names if info[nm]["el"]]
            masks = {}
            for nm in cols:
                fin = np.isfinite(Xa[:, info[nm]["c"]]) & hm
                masks.setdefault(fin.tobytes(), (fin, []))[1].append(nm)
            for fin, grp in masks.values():
                yy = y[fin]
                Xm = Xa[fin][:, [info[nm]["c"] for nm in grp]]
                rho, p2, pu, pdn, ok, Z, zy = corr_block(rng, yy, Xm)
                for q, nm in enumerate(grp):
                    assert ok[q], (st, nm, h)
                    ref = pd.Series(Xm[:, q]).rank().corr(pd.Series(yy).rank())       # check 3: pandas' ranks
                    assert abs(ref - rho[q]) < 1e-10, (st, nm, h, ref, rho[q])
                    n_pd += 1
                    stats[h][nm] = dict(n=int(fin.sum()), rho=float(rho[q]), p2=float(p2[q]), pu=float(pu[q]),
                                        pd=float(pdn[q]), zx=Z[:, q], zy=zy)
        for nm in names:
            r = dict(set=st, thing=nm, group=group_of(nm), kind="yes/no" if info[nm]["yn"] else "number",
                     tested=info[nm]["el"])
            if info[nm]["el"]:
                a, b, al = stats["A"][nm], stats["B"][nm], stats["all"][nm]
                r.update(n_A=a["n"], rho_A=a["rho"], p_A=a["p2"], p_A_t=p_t(a["rho"], a["n"]),
                         n_B=b["n"], rho_B=b["rho"], p_B_two=b["p2"], n_all=al["n"], rho_all=al["rho"], p_all=al["p2"])
                r["screened"] = a["p2"] < 0.05
                sg = 1 if a["rho"] > 0 else -1
                r["direction"] = "+" if sg > 0 else "-"
                r["p_B_one"] = b["pu"] if sg > 0 else b["pd"]
                r["_B"] = (b["zx"], b["zy"], b["rho"], sg)
                # $ per trade and win rate: bottom / top thirds (cut points from half A) or no / yes
                x = Xa[:, info[nm]["c"]]
                if info[nm]["yn"]:
                    lo_m, hi_m = x == 0, x == 1
                    r["cut_low"] = r["cut_high"] = ""
                else:
                    xa = x[hA & np.isfinite(x)]
                    c1, c2 = np.quantile(xa, 1 / 3), np.quantile(xa, 2 / 3)
                    lo_m, hi_m = x <= c1, x > c2
                    r["cut_low"], r["cut_high"] = round(float(c1), 4), round(float(c2), 4)
                for h, hm in (("A", hA), ("B", ~hA)):
                    for g, gm in (("low", lo_m), ("high", hi_m)):
                        m_ = gm & hm & np.isfinite(x)
                        r[f"{h}_{g}_n"] = int(m_.sum())
                        r[f"{h}_{g}_mean"] = round(float(y[m_].mean()), 2) if m_.any() else ""
                        r[f"{h}_{g}_win"] = round(float((y[m_] > 0).mean()), 4) if m_.any() else ""
            res.append(r)
    return res, n_pd


def legs_together(sets, D, val=None, seed=SEED + 1):
    """Same-session correlations of the funded legs and each set's lag 1. val(set, trade): the outcome (default: the
    trade's net $, as pre-registered; the post-hoc run passes the size-free result)."""
    rng = np.random.default_rng(seed)
    rows = []
    hA = lambda i: D.iso[i] < SPLIT
    v = val or (lambda st, t: t["pnl"])
    by = {st: {t["i"]: v(st, t) for t in sets[st]} for st in SETS}
    for a, b in (("funded overnight", "pyramid"), ("funded overnight", "IB"), ("pyramid", "IB")):
        common = sorted(set(by[a]) & set(by[b]))
        for h in ("A", "B"):
            ii = [i for i in common if hA(i) == (h == "A")]
            x, y = np.array([by[a][i] for i in ii]), np.array([by[b][i] for i in ii])
            rho, p2, *_ = corr_block(rng, y, x[:, None])
            rows.append(dict(kind="same session", a=a, b=b, half=h, n=len(ii), rho=round(float(rho[0]), 4),
                             p=round(float(p2[0]), 4)))
    for st in SETS:
        for h in ("A", "B"):
            y = np.array([v(st, t) for t in sets[st] if hA(t["i"]) == (h == "A")])
            zx, zy = zs(ranks(y[:-1])), zs(ranks(y[1:]))
            rho = float(zx @ zy)
            hits = 0
            for _ in range(NPERM):
                yp = rng.permutation(y)
                hits += abs(float(zs(ranks(yp[:-1])) @ zs(ranks(yp[1:])))) >= abs(rho) - 1e-12
            rows.append(dict(kind="lag 1", a=st, b=st + " (next trade)", half=h, n=len(y) - 1, rho=round(rho, 4),
                             p=round((1 + hits) / (NPERM + 1), 4)))
    return rows


# ------------------------------------------------------------------------------------------------ post-hoc
RISK = {"funded overnight": 0.5, "pyramid": 0.35, "IB": 0.25}     # the first stop in ADR, at 1 MNQ


def size_free(st, rows, D):
    """The trade's result without its size. Evaluation trades: $ rounded to $25. The bracket trades 1-11 MNQ (more at
    a lower ADR) with a $600 stop including commission and a $500 target before it, so a target nets $500 less $1 a
    contract; rounding removes those few dollars. Funded legs: R = $ / the first stop's $ at 1 MNQ with commission."""
    y = np.array([t["pnl"] for t, _ in rows])
    if st.startswith("eval"):
        return np.round(y / 25.0) * 25.0
    adr = np.array([D.adr[t["i"]] for t, _ in rows])
    return y / (RISK[st] * adr * 2.0 + COMM_RT)


def posthoc(rows_by_set, D, pairs):
    """Added after the results, deciding nothing: every screened pair and every pair that passed over all sessions,
    again on the size-free result, by half. The confirmed pairs also by thirds (half A's cut points): $ and the
    size-free result; for the evaluation trade its exits by kind, the target exits' net $ and the correlation among
    the target exits alone."""
    rng, rng2 = np.random.default_rng(SEED + 2), np.random.default_rng(SEED + 3)
    out = []
    for r in pairs:
        st, nm = r["set"], r["thing"]
        rows = rows_by_set[st]
        x = np.array([f.get(nm, np.nan) for _, f in rows], float)
        y = np.array([t["pnl"] for t, _ in rows])
        z = size_free(st, rows, D)
        hA = np.array([D.iso[t["i"]] < SPLIT for t, _ in rows])
        fin = np.isfinite(x)
        major = r.get("major", False)                     # only screened pairs carry it
        row = dict(set=st, thing=nm, status="major" if major else ("screened" if r["screened"] else "all only"),
                   rho_A=round(r["rho_A"], 4), rho_B=round(r["rho_B"], 4))
        for h, hm in (("A", hA), ("B", ~hA)):
            m = hm & fin
            rho, p2, *_ = corr_block(rng, z[m], x[m][:, None])
            row[f"rho_sf_{h}"], row[f"p_sf_{h}"] = round(float(rho[0]), 4), round(float(p2[0]), 4)
        if major and r["kind"] == "number":
            c1, c2 = np.quantile(x[hA & fin], 1 / 3), np.quantile(x[hA & fin], 2 / 3)
            why = np.array([t.get("why", "") for t, _ in rows])
            for h, hm in (("A", hA), ("B", ~hA)):
                # the top third's mean size-free result minus the bottom third's, with a permutation p (two-sided)
                lo, hi = hm & fin & (x <= c1), hm & fin & (x > c2)
                zz, lab = z[lo | hi], hi[lo | hi]
                d0 = zz[lab].mean() - zz[~lab].mean()
                P = rng2.permuted(np.tile(lab, (NPERM, 1)), axis=1)
                dd = (P * zz).sum(1) / lab.sum() - (~P * zz).sum(1) / (~lab).sum()
                row[f"{h}_high_minus_low_sf"] = round(float(d0), 4)
                row[f"{h}_high_minus_low_p"] = round(float((1 + (np.abs(dd) >= abs(d0) - 1e-12).sum()) / (NPERM + 1)), 4)
                for g, gm in (("low", x <= c1), ("high", x > c2)):
                    mm = hm & fin & gm
                    row[f"{h}_{g}_n"] = int(mm.sum())
                    row[f"{h}_{g}_mean_$"] = round(float(y[mm].mean()), 2)
                    row[f"{h}_{g}_mean_sf"] = round(float(z[mm].mean()), 4)
                    if st.startswith("eval"):
                        for w in ("target", "stop", "time"):
                            row[f"{h}_{g}_{w}"] = round(float((why[mm] == w).mean()), 4)
                        tg = y[mm & (why == "target")]
                        row[f"{h}_{g}_target_$"] = f"{tg.min():.0f} to {tg.max():.0f}"
                if st.startswith("eval"):
                    mm = hm & fin & (why == "target")
                    row[f"{h}_rho_within_targets"] = round(float(zs(ranks(x[mm])) @ zs(ranks(y[mm]))), 4)
        out.append(row)
    return out


# ------------------------------------------------------------------------------------------------ run
def main(fd, vxn_csv, out):
    assert E.OD_K == 0.05 and COMM_RT == 1.0, "run with ONR_OD_K=0.05 (and $1.00 commission)"
    os.makedirs(out, exist_ok=True)
    warnings.simplefilter("ignore", RuntimeWarning)
    D, S = M.init(fd)
    assert np.array_equal(np.asarray(S.days, np.int64), np.asarray(D.days, np.int64))
    sets = collect_trades(D)
    B, prev = session_base(D, S)
    check_base(fd, D, B)
    CAL = calendar(D, prev)
    VX = load_vxn(vxn_csv)
    on_pnl = {t["i"]: t["pnl"] for t in sets["funded overnight"]}
    rows_by_set, n4 = {}, 0
    for st in SETS:
        rows_by_set[st], k = things(st, sets[st], D, S, B, CAL, VX, on_pnl)
        n4 += k
    print(f"check 4: the score equals the mean of its 14 parts on {n4} overnight trades", flush=True)
    for st in SETS:
        hA = sum(D.iso[t["i"]] < SPLIT for t in sets[st])
        print(f"  {st}: {len(sets[st])} trades ({hA} in half A, {len(sets[st]) - hA} in half B)", flush=True)

    res, n_pd = scan(rows_by_set, D)
    # stage 2: half B on every screened pair
    scr = [r for r in res if r.get("tested") and r["screened"]]
    pB = [r["p_B_one"] for r in scr]
    rej1, rej2 = bh_stepup(pB, 0.10), bh_adjusted(pB, 0.10)
    assert np.array_equal(rej1, rej2)                                                 # check 3
    for r, rj in zip(scr, rej1):
        zx, zy, rho, sg = r["_B"]
        r["p_B_circ"] = circ_p(zx, zy, rho, sg)
        r["bh_B"] = bool(rj)
        r["major"] = bool(rj) and r["p_B_circ"] < 0.05 and np.sign(r["rho_B"]) == sg
    tested = [r for r in res if r.get("tested")]
    ra, rb = bh_stepup([r["p_all"] for r in tested], 0.10), bh_adjusted([r["p_all"] for r in tested], 0.10)
    assert np.array_equal(ra, rb)                                                     # check 3
    for r, rj in zip(tested, ra):
        r["bh_all"] = bool(rj)
    agree = np.mean([(r["p_A"] < 0.05) == (r["p_A_t"] < 0.05) for r in tested])
    dmax = max(abs(r["p_A"] - r["p_A_t"]) for r in tested)
    print(f"check 3: Spearman equals pandas' on {n_pd} (pair, half) correlations; Benjamini-Hochberg two ways agree; "
          f"permutation and t-approximation p agree on p < 0.05 for {100 * agree:.1f}% of pairs (largest gap {dmax:.3f})",
          flush=True)
    legs = legs_together(sets, D)
    post = posthoc(rows_by_set, D, [r for r in tested if r["screened"] or r["bh_all"]])

    def sf(st, t):                                       # post-hoc: the size-free result of one trade (size_free)
        if st.startswith("eval"):
            return float(np.round(t["pnl"] / 25.0) * 25.0)
        return t["pnl"] / (RISK[st] * float(D.adr[t["i"]]) * 2.0 + COMM_RT)
    legs_sf = legs_together(sets, D, sf, SEED + 4)

    keys = []
    for r in res:
        keys += [k for k in r if k not in keys and not k.startswith("_")]
    with open(os.path.join(out, "scan.csv"), "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        wr.writeheader()
        for r in res:
            wr.writerow({k: (round(v, 6) if isinstance(v, float) else v) for k, v in r.items() if not k.startswith("_")})
    for name, rows_ in (("legs.csv", legs), ("legs_posthoc.csv", legs_sf)):
        with open(os.path.join(out, name), "w", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=list(rows_[0]))
            wr.writeheader()
            wr.writerows(rows_)
    if post:
        pk = []
        for r in post:
            pk += [k for k in r if k not in pk]
        with open(os.path.join(out, "posthoc.csv"), "w", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=pk)
            wr.writeheader()
            wr.writerows(post)

    # --- summary
    print(f"\ntested pairs: {len(tested)}; screened in half A (p < 0.05): {len(scr)} (by chance alone about "
          f"{0.05 * len(tested):.0f})")
    for st in SETS:
        t_ = [r for r in tested if r["set"] == st]
        s_ = [r for r in scr if r["set"] == st]
        print(f"  {st:>16}: tested {len(t_)}, screened {len(s_)}, confirmed {sum(r['major'] for r in s_)}")
    print("\nscreened pairs (half A -> half B):")
    for r in sorted(scr, key=lambda r: r["p_A"]):
        print(f"  {r['set']:>16} | {r['thing'][:58]:<58} | A rho {r['rho_A']:+.3f} p {r['p_A']:.4f} (t {r['p_A_t']:.4f}) "
              f"| B rho {r['rho_B']:+.3f} p {r['p_B_one']:.4f} circ {r['p_B_circ']:.4f} BH {r['bh_B']} | "
              f"{'MAJOR' if r['major'] else '-'} | $ low/high A {r['A_low_mean']}/{r['A_high_mean']} "
              f"B {r['B_low_mean']}/{r['B_high_mean']}")
    print(f"\nover all sessions, Benjamini-Hochberg 10% across {len(tested)} pairs (descriptive): "
          f"{sum(r['bh_all'] for r in tested)} pass")
    for r in sorted([r for r in tested if r["bh_all"]], key=lambda r: r["p_all"]):
        print(f"  {r['set']:>16} | {r['thing'][:58]:<58} | all rho {r['rho_all']:+.3f} p {r['p_all']:.4f} | "
              f"A {r['rho_A']:+.3f} B {r['rho_B']:+.3f}")
    print("\nlegs together (net $; after |, post-hoc: the size-free result):")
    for r, q in zip(legs, legs_sf):
        assert (r["kind"], r["a"], r["half"], r["n"]) == (q["kind"], q["a"], q["half"], q["n"])
        print(f"  {r['kind']:>12} | {r['a']:>16} vs {r['b']:<28} | {r['half']} n {r['n']:4d} rho {r['rho']:+.3f} p {r['p']:.4f}"
              f" | size-free rho {q['rho']:+.3f} p {q['p']:.4f}")
    print(f"\nMAJOR correlations: {sum(r['major'] for r in scr)}")
    print("\npost-hoc (added after the results, deciding nothing): the screened and all-sessions pairs on the size-free "
          "result (evaluation trades: $ rounded to $25; funded legs: R = $ / $ risked)")
    for r in post:
        print(f"  {r['set']:>16} | {r['thing'][:52]:<52} | {r['status']:<8} | $: A {r['rho_A']:+.3f} B {r['rho_B']:+.3f}"
              f" | size-free: A {r['rho_sf_A']:+.3f} p {r['p_sf_A']:.4f}, B {r['rho_sf_B']:+.3f} p {r['p_sf_B']:.4f}")
        if r["status"] == "major":
            for h in ("A", "B"):
                line = (f"      {h}: $ low/high third {r[f'{h}_low_mean_$']:+.0f}/{r[f'{h}_high_mean_$']:+.0f}, size-free "
                        f"{r[f'{h}_low_mean_sf']:+.3f}/{r[f'{h}_high_mean_sf']:+.3f} (n {r[f'{h}_low_n']}/{r[f'{h}_high_n']}; "
                        f"high minus low {r[f'{h}_high_minus_low_sf']:+.3f}, p {r[f'{h}_high_minus_low_p']:.4f})")
                if r["set"].startswith("eval"):
                    line += (f"; exits target/stop/time low {r[f'{h}_low_target']:.2f}/{r[f'{h}_low_stop']:.2f}/"
                             f"{r[f'{h}_low_time']:.2f} high {r[f'{h}_high_target']:.2f}/{r[f'{h}_high_stop']:.2f}/"
                             f"{r[f'{h}_high_time']:.2f}; target exits net $ low {r[f'{h}_low_target_$']}, high "
                             f"{r[f'{h}_high_target_$']}; rho among target exits {r[f'{h}_rho_within_targets']:+.3f}")
                print(line)
    both = [r for r in post if r["p_sf_A"] < 0.05 and r["p_sf_B"] < 0.05 and r["rho_sf_A"] * r["rho_sf_B"] > 0]
    print(f"  size-free, p < 0.05 in both halves with the same sign: {len(both)} of {len(post)}"
          + "".join(f"\n    {r['set']} | {r['thing']}" for r in both))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
