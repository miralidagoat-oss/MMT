#!/usr/bin/env python3
"""Round 47 (PREREG_R47.md): is the book broken, and does it do worse after a hot stretch?

usage: ONR_OD_K=0.05 python3 -I r47_health.py CFD5_DIR NQ1619_DIR MNQ_DIR OUT_DIR
  CFD5_DIR: round 37's 5-minute Nasdaq CFD folder (2011-16); NQ1619_DIR: the NQ futures folder (2017-19);
  MNQ_DIR: the forward test's data folder (NQFUT.npz, NQFUT_V.npz, SPXUSD.npz through Dec 10 2026).
"""
import csv
import math
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import be_test as BT  # noqa: E402
import engine as E  # noqa: E402
import r36_r7legs as R36  # noqa: E402
import r44_lit as L  # noqa: E402

R7 = R36.R7
KW = R36.KW
NAMES = ("CFD 2011-16", "NQ 2017-19", "MNQ 2019-26")
PER = {"CFD 2011-16": ("2011-01-01", "2016-12-31"), "NQ 2017-19": ("2017-01-01", "2019-06-30"),
       "MNQ 2019-26": ("2019-12-01", "2026-12-10")}
FIRST_START = {"CFD 2011-16": "2011-01-03"}
LAST_OLD, FIRST_NEW = "2026-11-20", "2026-11-23"
PAIRS = ((20, 20), (20, 60), (60, 20), (60, 60))
NSHUF, NBOOT, BLOCK = 2000, 2000, 60
LEGS = ("book: overnight trade", "book: 09:35 drive (pyramid)", "book: IB breakout")
G = {}


def dint(s):
    return int(np.datetime64(s, "D").astype(np.int64))


def dstr(d):
    return str(np.datetime64(int(d), "D"))


# ---------------------------------------------------------------- data
def series(dd, per):
    b = L.book_legs(dd)
    s = L.in_period(b["book: all three"], per)
    days = np.array(sorted(s), dtype=np.int64)
    legs = np.array([[L.in_period(b[k], per).get(int(d), 0.0) for k in LEGS] for d in days])
    return days, np.array([s[int(d)] for d in days]), legs, b


def _ev(k):
    r = A.run_eval(G["S"], k, **KW)
    return k, r["result"], int(r["days"])


def evals(dd, first):
    D = R7.load(dd)
    S = D.S
    k0 = BT.live_mask(D)[1]
    days = [int(d) for d in S.days]
    if first:
        k0 = max(k0, next(k for k, d in enumerate(days) if d >= dint(first)))
    G["S"] = S
    with get_context("fork").Pool(4) as p:
        rows = p.map(_ev, range(k0, len(days)), chunksize=8)
    return [(days[k], res, n) for k, res, n in rows]


# ---------------------------------------------------------------- statistics (numpy)
def win_sums(x, n):
    """sum of every window of n sessions; element j is the window ending at index n - 1 + j"""
    c = np.concatenate([[0.0], np.cumsum(x)])
    return c[n:] - c[:-n]


TIE = 1e-9                                         # sums this close count as equal (rounding of different summation orders)


def pct(v, ref):
    ref = np.asarray(ref)
    return 100.0 * (np.sum(ref < v - TIE) + 0.5 * np.sum(np.abs(ref - v) <= TIE)) / len(ref)


def drawdowns(x):
    """completed episodes of the cumulative sum (with a leading 0) as (high index, deepest, sessions high to recovery,
    recovery index), and the open one at the end as (depth now, sessions since the high, deepest so far) or None"""
    c = np.concatenate([[0.0], np.cumsum(x)])
    eps, peak, pi, deep, inside = [], c[0], 0, 0.0, False
    for i in range(1, len(c)):
        if c[i] >= peak:
            if inside:
                eps.append((pi, deep, i - pi, i))
            peak, pi, deep, inside = c[i], i, 0.0, False
        else:
            inside = True
            deep = max(deep, peak - c[i])
    return eps, ((peak - c[-1], len(c) - 1 - pi, deep) if inside else None)


def fail_runs(res):
    runs, cur = [], 0
    for r in res:
        if r == "fail":
            cur += 1
        else:
            if cur:
                runs.append(cur)
            cur = 0
    if cur:
        runs.append(cur)
    return runs


def acf(x, k):
    d = x - x.mean()
    return float((d[:-k] * d[k:]).sum() / (d * d).sum())


def ljung_box(x, K=10):
    n = len(x)
    q = n * (n + 2) * sum(acf(x, k) ** 2 / (n - k) for k in range(1, K + 1))
    h = q / 2.0                                    # chi-square survival, 10 degrees of freedom (even: closed form)
    return q, math.exp(-h) * sum(h ** i / math.factorial(i) for i in range(K // 2))


def blocks(x, B=20):
    nb = len(x) // B
    return x[:nb * B].reshape(nb, B).sum(1)


def corr_p(r, n):
    """two-sided p of a correlation, normal approximation to the t statistic"""
    if n < 4 or abs(r) >= 1:
        return float("nan")
    t = r * math.sqrt((n - 2) / (1 - r * r))
    return math.erfc(abs(t) / math.sqrt(2))


def hot_cold(x, Lw, H):
    """deviations of the next-H sum from the period's average next-H sum, after hot and after cold sessions"""
    n = len(x)
    c = np.concatenate([[0.0], np.cumsum(x)])
    T_all = c[Lw:] - c[:-Lw]                        # trailing sums ending at index Lw-1 .. n-1
    hi, lo = np.quantile(T_all, 0.8), np.quantile(T_all, 0.2)
    t = np.arange(Lw - 1, n - H)
    T = c[t + 1] - c[t + 1 - Lw]
    N = c[t + 1 + H] - c[t + 1]
    base = N.mean()
    return N[T >= hi] - base, N[T <= lo] - base


def hc_stats(xs, Lw, H):
    per, dh, dc = [], [], []
    for x in xs:
        h, c = hot_cold(x, Lw, H)
        per.append((float(h.mean()), float(c.mean()), len(h), len(c)))
        dh.append(h)
        dc.append(c)
    return per, float(np.concatenate(dh).mean()), float(np.concatenate(dc).mean())


def hot_flags(days, x, Lw, starts):
    """for each start date: True/False if the trailing Lw-session sum ending the session before the start is in the top
    20% of the period's trailing sums, None if there is no full trailing window"""
    c = np.concatenate([[0.0], np.cumsum(x)])
    T_all = c[Lw:] - c[:-Lw]
    hi = np.quantile(T_all, 0.8)
    out = []
    for d in starts:
        j = int(np.searchsorted(days, d)) - 1
        out.append(None if j < Lw - 1 else bool(T_all[j - (Lw - 1)] >= hi))
    return out


def rate_diff(items):
    """items: (hot, passed) pairs -> (pass rate after hot, pass rate otherwise, n hot, n other)"""
    h = [p for f, p in items if f]
    o = [p for f, p in items if not f]
    return (sum(h) / len(h) if h else float("nan"), sum(o) / len(o) if o else float("nan"), len(h), len(o))


# ---------------------------------------------------------------- the same statistics in plain Python loops
def plain_quantile(v, q):
    s = sorted(v)
    pos = (len(s) - 1) * q
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def plain_checks(xs, out):
    W = {k: 0.0 for k in ("window sums", "percentiles", "autocorrelations", "blocks", "hot/cold", "drawdowns")}

    def note(k, v):
        W[k] = max(W[k], v)
    for x in xs:
        xl = [float(v) for v in x]
        n = len(xl)
        for w in (14, 20, 60, 120, 250):
            a = win_sums(x, w)
            b = [sum(xl[i - w + 1:i + 1]) for i in range(w - 1, n)]
            note("window sums", max(abs(p - q) for p, q in zip(a, b)))
            for j in (len(b) - 1, len(b) // 2, 0):          # rank the last, the middle and the first window
                v = b[j]
                pp = 100.0 * (sum(1 for r in b if r < v - TIE) + 0.5 * sum(1 for r in b if abs(r - v) <= TIE)) / len(b)
                note("percentiles", abs(pp - pct(a[j], a)))
        m = sum(xl) / n
        den = sum((v - m) ** 2 for v in xl)
        for k in range(1, 11):
            r = sum((xl[i] - m) * (xl[i + k] - m) for i in range(n - k)) / den
            note("autocorrelations", abs(r - acf(x, k)))
        bl = [sum(xl[i * 20:(i + 1) * 20]) for i in range(n // 20)]
        note("blocks", max(abs(p - q) for p, q in zip(bl, blocks(x))))
        for Lw, H in PAIRS:
            T_all = [sum(xl[i - Lw + 1:i + 1]) for i in range(Lw - 1, n)]
            hi, lo = plain_quantile(T_all, 0.8), plain_quantile(T_all, 0.2)
            Ns, hot, cold = [], [], []
            for t in range(Lw - 1, n - H):
                T = sum(xl[t - Lw + 1:t + 1])
                N = sum(xl[t + 1:t + 1 + H])
                Ns.append(N)
                hot.append(T >= hi)
                cold.append(T <= lo)
            base = sum(Ns) / len(Ns)
            mh = sum(N - base for N, f in zip(Ns, hot) if f) / sum(hot)
            mc = sum(N - base for N, f in zip(Ns, cold) if f) / sum(cold)
            h, c = hot_cold(x, Lw, H)
            assert len(h) == sum(hot) and len(c) == sum(cold), (Lw, H)
            note("hot/cold", max(abs(mh - h.mean()), abs(mc - c.mean())))
        # drawdowns again, another way: the running high, then each maximal stretch below it
        C = [0.0]
        for v in xl:
            C.append(C[-1] + v)
        rm = []
        for v in C:
            rm.append(v if not rm else max(rm[-1], v))
        under = [C[i] < rm[i] for i in range(len(C))]
        eps, i = [], 0
        open_ep = None
        while i < len(C):
            if not under[i]:
                i += 1
                continue
            a = i
            while i < len(C) and under[i]:
                i += 1
            b = i - 1
            deep = max(rm[j] - C[j] for j in range(a, b + 1))
            if b + 1 < len(C):
                eps.append((a - 1, deep, b - a + 2, b + 1))
            else:
                open_ep = (rm[-1] - C[-1], len(C) - 1 - (a - 1), deep)
        e2, now2 = drawdowns(x)
        assert len(eps) == len(e2) and all(p[0] == q[0] and p[2] == q[2] and p[3] == q[3] for p, q in zip(eps, e2))
        note("drawdowns", max((abs(p[1] - q[1]) for p, q in zip(eps, e2)), default=0.0))
        assert (open_ep is None) == (now2 is None)
        if open_ep is not None:
            assert open_ep[1] == now2[1]
            note("drawdowns", max(abs(open_ep[0] - now2[0]), abs(open_ep[2] - now2[2])))
    assert all(v < 1e-9 for v in W.values()), W
    out.append("check: written again in plain Python, every statistic agrees with the numpy version (largest differences: "
               + ", ".join(f"{k} {v:.1e}" for k, v in W.items()) + "); hot and cold sessions are the same ones")


# ---------------------------------------------------------------- main
def main(dcfd, dnq, dmnq, out):
    assert E.OD_K == 0.05 and A.COMM_RT == 1.0
    os.makedirs(out, exist_ok=True)
    lines, info = [], []
    dirs = {"CFD 2011-16": dcfd, "NQ 2017-19": dnq, "MNQ 2019-26": dmnq}
    DAYS, X, LG, EV = {}, {}, {}, {}
    sh = {}
    for nm in NAMES:
        DAYS[nm], X[nm], LG[nm], b = series(dirs[nm], PER[nm])
        ref = {"CFD 2011-16": ("2011-01-01", "2016-12-31"), "NQ 2017-19": ("2017-01-01", "2019-06-30"),
               "MNQ 2019-26": ("2019-12-01", "2026-11-13")}[nm]
        sh[nm] = L.sharpe(list(L.in_period(b["book: all three"], ref).values()))
        EV[nm] = evals(dirs[nm], FIRST_START.get(nm))
        print(f"{nm}: {len(X[nm])} sessions {dstr(DAYS[nm][0])} to {dstr(DAYS[nm][-1])}, {len(EV[nm])} evaluation starts",
              flush=True)
    want = {"CFD 2011-16": 0.39, "NQ 2017-19": 0.12, "MNQ 2019-26": 1.86}
    assert all(f"{sh[nm]:.2f}" == f"{want[nm]:.2f}" for nm in NAMES), sh
    lines.append("check: round 44's Sharpes reproduced from the daily series (CFD 2011-16 %+.2f, NQ 2017-19 %+.2f, MNQ to "
                 "Nov 13 2026 %+.2f)" % tuple(sh[nm] for nm in NAMES))
    here = os.path.dirname(os.path.abspath(__file__))
    fw = list(csv.DictReader(open(os.path.join(here, "results_mnq_dec2", "results_forward", "forward_2026-12-10.csv"))))
    mine = {dstr(d): (r, n) for d, r, n in EV["MNQ 2019-26"]}
    assert all(mine[r["session"]] == (r["baseline"], int(r["baseline_sessions"])) for r in fw)
    lines.append(f"check: the evaluations of the {len(fw)} new sessions equal the forward test's csv (results and sessions used)")
    plain_checks([X[nm] for nm in NAMES], lines)

    # ---------------- Q1
    x = X["MNQ 2019-26"]
    days = DAYS["MNQ 2019-26"]
    io = int(np.searchsorted(days, dint(LAST_OLD), side="right")) - 1     # index of the last old session (Nov 20)
    n_new = len(x) - 1 - io
    assert dstr(days[io]) == LAST_OLD and dstr(days[io + 1]) == FIRST_NEW
    lines.append(f"\nQ1: is the recent stretch outside the book's normal range? (ADR units at 1 MNQ; MNQ file "
                 f"{dstr(days[0])} to {dstr(days[-1])}, {n_new} new sessions from {FIRST_NEW})")
    q1 = {}

    def refs(w):
        r_mnq = win_sums(x, w)[: io - (w - 1) + 1]                       # windows ending on or before Nov 20
        r_all = np.concatenate([win_sums(X["CFD 2011-16"], w), win_sums(X["NQ 2017-19"], w), r_mnq])
        return r_mnq, r_all

    for w in (n_new, 20, 60, 120, 250):
        v = float(x[-w:].sum())
        r_mnq, r_all = refs(w)
        q1[w] = (v, pct(v, r_mnq), pct(v, r_all))
        tag = "very unusual" if q1[w][1] < 1 else "unusual" if q1[w][1] < 5 else "normal"
        lines.append(f"  last {w:>3} sessions to {dstr(days[-1])}: {v:+7.2f}; percentile {q1[w][1]:5.1f} on the MNQ file "
                     f"({len(r_mnq)} windows), {q1[w][2]:5.1f} pooled ({len(r_all)}) -> {tag}; the MNQ windows' median "
                     f"{np.median(r_mnq):+.2f}, 5th percentile {np.percentile(r_mnq, 5):+.2f}")
    for w in (60, 120):
        v = float(x[io - w + 1: io + 1].sum())
        r_mnq, r_all = refs(w)
        lines.append(f"  before the new sessions, {w} sessions to {LAST_OLD}: {v:+7.2f}; percentile {pct(v, r_mnq):5.1f} on "
                     f"the MNQ file, {pct(v, r_all):5.1f} pooled")
    eps, now = drawdowns(x)
    old_eps = [e for e in eps if e[3] - 1 <= io]                        # recovered on or before Nov 20
    pool_eps = drawdowns(X["CFD 2011-16"])[0] + drawdowns(X["NQ 2017-19"])[0] + old_eps
    if now is None:
        lines.append("  drawdown on Dec 10: none (at a high)")
        deeper_than_all = False
    else:
        dep, since, deep = now
        deeper_than_all = dep > max(e[1] for e in old_eps)
        lines.append(f"  drawdown on {dstr(days[-1])}: {dep:.2f} below the high of {dstr(days[len(x) - since - 1]) if since < len(x) else 'start'} "
                     f"({since} sessions ago; deepest so far {deep:.2f}). Completed drawdowns before: MNQ {len(old_eps)}, "
                     f"{sum(e[1] > dep for e in old_eps)} deeper, {sum(e[2] > since for e in old_eps)} longer, deepest "
                     f"{max(e[1] for e in old_eps):.2f}, longest {max(e[2] for e in old_eps)} sessions; pooled {len(pool_eps)}, "
                     f"{sum(e[1] > dep for e in pool_eps)} deeper, {sum(e[2] > since for e in pool_eps)} longer, deepest "
                     f"{max(e[1] for e in pool_eps):.2f}, longest {max(e[2] for e in pool_eps)} sessions")
    # evaluation runs
    fin = {nm: [(d, r) for d, r, _ in EV[nm] if r != "open"] for nm in NAMES}
    cur = fail_runs([r for _, r in fin["MNQ 2019-26"]])
    cur_len = cur[-1] if fin["MNQ 2019-26"][-1][1] == "fail" else 0
    first_of_cur = fin["MNQ 2019-26"][-cur_len][0] if cur_len else None
    lines.append(f"  evaluations: the current run of failed starts is {cur_len}"
                 + (f" (starts {dstr(first_of_cur)} to {dstr(fin['MNQ 2019-26'][-1][0])})" if cur_len else ""))
    for nm in NAMES:
        runs = fail_runs([r for _, r in fin[nm]])
        if nm == "MNQ 2019-26" and cur_len:
            runs = runs[:-1]
        n = len(fin[nm])
        p = sum(r == "pass" for _, r in fin[nm])
        k = sum(r >= cur_len for r in runs) if cur_len else 0
        lines.append(f"    {nm}: {n} finished starts, {100 * p / n:.1f}% passed; longest run of fails {max(runs)}; runs of "
                     f"{cur_len}+ fails: {k} ({250 * k / n:.1f} per 250 starts)")
    m, s = float(x[: io + 1].mean()), float(x[: io + 1].std(ddof=1))
    need = ((1.6449 + 0.8416) * s / m) ** 2
    lines.append(f"  how long it takes to tell: MNQ mean {m:+.4f} a session, sd {s:.4f} (Sharpe {m / s * math.sqrt(252):+.2f}); "
                 f"telling no edge from this edge (one-sided 95%, power 80%) takes about {need:.0f} sessions "
                 f"({need / 252:.1f} years); the new sessions are {n_new}")
    unusual = [w for w in (60, 120, 250) if q1[w][1] < 5]
    breaking = len(unusual) >= 2 or deeper_than_all
    lines.append("  decision Q1: " + ("SHOWING SIGNS OF BREAKING" if breaking else "within the book's normal range")
                 + f" (unusual among 60/120/250: {unusual or 'none'}; deeper than every completed MNQ drawdown: "
                 f"{'yes' if deeper_than_all else 'no'})")

    # ---------------- Q2
    lines.append("\nQ2: does the book do worse after a hot stretch?")
    lb_low = 0
    for nm in NAMES:
        xx = X[nm]
        q, p = ljung_box(xx)
        lb_low += p < 0.05
        ac = " ".join(f"{acf(xx, k):+.3f}" for k in range(1, 11))
        lines.append(f"  {nm}: autocorrelation lags 1-10: {ac}; Ljung-Box Q(10) {q:.1f}, p {p:.3f}")
    lines.append(f"  serial dependence present (Ljung-Box p < 0.05 in at least 2 of 3 periods): {'yes' if lb_low >= 2 else 'no'} "
                 f"({lb_low} of 3)")
    pa, pb = [], []
    for nm in NAMES:
        bl = blocks(X[nm])
        r = float(np.corrcoef(bl[:-1], bl[1:])[0, 1])
        pa.append(bl[:-1])
        pb.append(bl[1:])
        lines.append(f"  {nm}: consecutive 20-session blocks ({len(bl) - 1} pairs): correlation {r:+.3f} (p {corr_p(r, len(bl) - 1):.2f})")
    a, b2 = np.concatenate(pa), np.concatenate(pb)
    r = float(np.corrcoef(a, b2)[0, 1])
    lines.append(f"  pooled: {len(a)} pairs, correlation {r:+.3f} (p {corr_p(r, len(a)):.2f})")
    rng = np.random.default_rng(47)
    xs = [X[nm] for nm in NAMES]
    obs = {pr: hc_stats(xs, *pr) for pr in PAIRS}
    cnt = {pr: [0, 0] for pr in PAIRS}
    for _ in range(NSHUF):
        ys = [rng.permutation(v) for v in xs]
        for pr in PAIRS:
            _, h, c = hc_stats(ys, *pr)
            cnt[pr][0] += abs(h) >= abs(obs[pr][1])
            cnt[pr][1] += abs(c) >= abs(obs[pr][2])
    worse_hot = streak_hot = streak_cold = 0
    for pr in PAIRS:
        per, h, c = obs[pr]
        ph, pc = (cnt[pr][0] + 1) / (NSHUF + 1), (cnt[pr][1] + 1) / (NSHUF + 1)
        worse_hot += h < 0 and ph < 0.05 and all(v[0] < 0 for v in per)
        streak_hot += h > 0 and ph < 0.05 and all(v[0] > 0 for v in per)
        streak_cold += c < 0 and pc < 0.05 and all(v[1] < 0 for v in per)
        ps = "; ".join(f"{nm} after hot {v[0]:+.3f} (n {v[2]}), after cold {v[1]:+.3f} (n {v[3]})" for nm, v in zip(NAMES, per))
        lines.append(f"  trailing {pr[0]}, next {pr[1]}: pooled next-{pr[1]} sum minus average after hot {h:+.3f} (shuffle p "
                     f"{ph:.3f}), after cold {c:+.3f} (p {pc:.3f}); {ps}")
    avgH = {H: np.mean([win_sums(v, H).mean() for v in xs]) for H in (20, 60)}
    lines.append(f"  for scale: the average next-20 sum is {avgH[20]:+.2f} and the average next-60 sum {avgH[60]:+.2f} "
                 f"(mean of the three periods)")
    # evaluations after hot stretches
    for Lw in (20, 60):
        items = {}
        for nm in NAMES:
            st = [d for d, r in fin[nm]]
            fl = hot_flags(DAYS[nm], X[nm], Lw, st)
            items[nm] = [(f, r == "pass") for f, (d, r) in zip(fl, fin[nm]) if f is not None]
        parts = []
        for nm in NAMES:
            h, o, nh, no = rate_diff(items[nm])
            parts.append(f"{nm} {100 * h:.1f}% after hot (n {nh}) vs {100 * o:.1f}% (n {no})")
        allit = [it for nm in NAMES for it in items[nm]]
        h, o, nh, no = rate_diff(allit)
        diffs = []
        for _ in range(NBOOT):
            res = []
            for nm in NAMES:
                v = items[nm]
                n = len(v)
                k = math.ceil(n / BLOCK)
                idx = (rng.integers(0, n, k)[:, None] + np.arange(BLOCK)[None, :]).ravel()[:n] % n
                res.extend(v[i] for i in idx)
            hh, oo, _, _ = rate_diff(res)
            diffs.append(hh - oo)
        lo, hi = np.percentile(diffs, [2.5, 97.5])
        lines.append(f"  evaluations, trailing {Lw}: pooled {100 * h:.1f}% passed after hot (n {nh}) vs {100 * o:.1f}% "
                     f"otherwise (n {no}), difference {100 * (h - o):+.1f} points, 95% interval {100 * lo:+.1f} to "
                     f"{100 * hi:+.1f}; " + "; ".join(parts))
    outcome = ("WORSE AFTER A HOT STRETCH" if worse_hot >= 3 else "") + \
              (" STREAKS" if (streak_hot >= 3 or streak_cold >= 3) else "")
    outcome = outcome.strip() or "no reliable link"
    lines.append(f"  decision Q2: {outcome} (pairs negative after hot with p < 0.05 in every period: {worse_hot}; positive "
                 f"after hot: {streak_hot}; negative after cold: {streak_cold}; 3 of 4 needed)")
    lines.append("  rounds 45-46's sentence that the results 'come in streaks': " +
                 ("stands" if "STREAKS" in outcome else "NOT SUPPORTED; corrected in the README"))

    # ---------------- information
    info.append("information: each calendar year (ADR units at 1 MNQ; Sharpe after costs; evaluation starts that finished)")
    for nm in NAMES:
        yrs = sorted({dstr(d)[:4] for d in DAYS[nm]})
        for y in yrs:
            m_ = np.array([dstr(d)[:4] == y for d in DAYS[nm]])
            v = X[nm][m_]
            ev = [r for d, r in fin[nm] if dstr(d)[:4] == y]
            pr_ = f"{100 * sum(r == 'pass' for r in ev) / len(ev):.0f}% of {len(ev)}" if ev else "-"
            info.append(f"  {nm} {y}: {len(v)} sessions, sum {v.sum():+6.2f}, Sharpe {L.sharpe(v):+.2f}; evaluations passed {pr_}")
    info.append("information: your MNQ file month by month since Jan 2025 (sum in ADR units; evaluations started that month)")
    mons = sorted({dstr(d)[:7] for d in days if dstr(d) >= "2025-01-01"})
    for mo in mons:
        m_ = np.array([dstr(d)[:7] == mo for d in days])
        ev = [r for d, r, _ in EV["MNQ 2019-26"] if dstr(d)[:7] == mo]
        fe = [r for r in ev if r != "open"]
        info.append(f"  {mo}: {int(m_.sum())} sessions, sum {X['MNQ 2019-26'][m_].sum():+6.2f}; evaluations "
                    f"{sum(r == 'pass' for r in fe)} passed of {len(fe)} finished" + (f", {len(ev) - len(fe)} open" if len(ev) > len(fe) else ""))
    # added after the pre-registered results were seen (information only): do dry spells this long and deep come from
    # luck alone? The same sessions in random order, 2,000 times per period
    rng2 = np.random.default_rng(4747)
    info.append("information (added after the results above; not pre-registered): the longest and deepest drawdown of "
                "each period in its real order against 2,000 random orders of the same sessions")
    for nm in NAMES:
        e0, n0 = drawdowns(X[nm])
        lens = [e[2] for e in e0] + ([n0[1]] if n0 else [])
        deps = [e[1] for e in e0] + ([n0[2]] if n0 else [])
        sl, sd = [], []
        for _ in range(NSHUF):
            e1, n1 = drawdowns(rng2.permutation(X[nm]))
            sl.append(max([e[2] for e in e1] + ([n1[1]] if n1 else [])))
            sd.append(max([e[1] for e in e1] + ([n1[2]] if n1 else [])))
        info.append(f"  {nm}: longest {max(lens)} sessions (percentile {pct(max(lens), sl):.0f} of random orders; their "
                    f"median {np.median(sl):.0f}), deepest {max(deps):.2f} (percentile {pct(max(deps), sd):.0f}; median "
                    f"{np.median(sd):.2f})")
    info.append("information: the new sessions one by one (overnight, drive, IB, all three, ADR units)")
    for i in range(io + 1, len(x)):
        info.append(f"  {dstr(days[i])}: " + ", ".join(f"{v:+.2f}" for v in LG['MNQ 2019-26'][i]) + f", {x[i]:+.2f}")

    txt = "\n".join(lines + [""] + info) + "\n"
    open(os.path.join(out, "health.txt"), "w").write(txt)
    print(txt, flush=True)
    with open(os.path.join(out, "daily_series.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["period", "session", "overnight", "drive", "ib", "all_three"])
        for nm in NAMES:
            for d, lg, v in zip(DAYS[nm], LG[nm], X[nm]):
                w.writerow([nm, dstr(d)] + [f"{u:.6f}" for u in lg] + [f"{v:.6f}"])
    with open(os.path.join(out, "evaluations.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["period", "start", "result", "sessions"])
        for nm in NAMES:
            for d, r, n in EV[nm]:
                w.writerow([nm, dstr(d), r, n])


if __name__ == "__main__":
    main(*sys.argv[1:5])
