#!/usr/bin/env python3
"""Round 18 screen (PREREG_R18.md): every rule's trades at 0 and 1 tick, its daily dollars, the guard and tier 2.

usage: python3 -I r18_screen.py DATA_DIR OUT_DIR [JOBS]
Writes OUT/trades_{0,1}.csv.gz (every trade), OUT/daily_1.npz (the daily dollars matrix at 1 tick), OUT/screen.csv
(one row per rule) and OUT/screen.txt (the batch counts, the guard, the candidates)."""
import csv
import gzip
import math
import multiprocessing as mp
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r18_core as C  # noqa: E402
import r18_mech as M  # noqa: E402
TICK = 0.25

SPLIT = "2022-12-01"
NB, BLOCK, SEED, FWER = 2000, 5, 18, 0.10
BATCHES = (("D-O", "DO"), ("P-U", "PMVU"), ("X-I", "XARI"), ("C-Z", "CNQLZ"))


def sessions(x, lo=None, hi=None):
    out = []
    for i in range(x.n):
        if not x.has[i] or x.half[i] or not np.isfinite(x.A[i]):
            continue
        d = x.date[i].isoformat()
        if (lo and d < lo) or (hi and d >= hi):
            continue
        out.append(i)
    return out


def run_rule(k):
    """All trades of rule k over G['sess'] at both slippages: [(slip index, session, trade tuple)]."""
    x, m = C.G["x"], C.MECH[k]
    out = []
    for i in C.G["sess"]:
        sp = C.specs_of(m, i)
        if not sp:
            continue
        for s, slip in enumerate((0.0, TICK)):
            for tr in C.simulate(x, i, sp, slip):
                out.append((s, i, tr))
    return k, out


def run_all(dd, lo=None, hi=None, jobs=8, ks=None):
    D, arr, meta = C.load(dd)
    x = C.build(arr, meta)
    C.G["x"], C.G["meta"] = x, meta
    C.G["sess"] = sessions(x, lo, hi)
    ks = list(range(len(C.MECH))) if ks is None else ks
    with mp.get_context("fork").Pool(jobs) as p:
        res = dict(p.imap_unordered(run_rule, ks, chunksize=1))
    return D, x, C.G["sess"], res


def stationary_idx(n, nb, block, rng):
    """Politis-Romano stationary bootstrap: nb rows of n session indices, mean block length `block`."""
    idx = np.empty((nb, n), np.int64)
    p = 1.0 / block
    for b in range(nb):
        start = rng.integers(0, n)
        new = rng.random(n) < p
        starts = rng.integers(0, n, n)
        cur = start
        for t in range(n):
            if t and new[t]:
                cur = starts[t]
            elif t:
                cur = (cur + 1) % n
            idx[b, t] = cur
    return idx


def tstat(Dm):
    n = Dm.shape[-1]
    sd = Dm.std(axis=-1, ddof=1)
    return Dm.mean(axis=-1) / np.where(sd > 0, sd, np.inf) * math.sqrt(n)


def romano_wolf(Dm, idx, alpha):
    """One-sided studentized step-down. Returns (rejected bool [K], t [K], boot centred t [NB, K], step-1 critical)."""
    K, n = Dm.shape
    t = tstat(Dm)
    mu = Dm.mean(axis=1)
    tb = np.empty((idx.shape[0], K))
    for b in range(idx.shape[0]):
        Z = Dm[:, idx[b]]
        sd = Z.std(axis=1, ddof=1)
        tb[b] = (Z.mean(axis=1) - mu) / np.where(sd > 0, sd, np.inf) * math.sqrt(n)
    rej = np.zeros(K, bool)
    c1 = None
    while True:
        act = ~rej
        if not act.any():
            break
        c = np.quantile(tb[:, act].max(axis=1), 1 - alpha)
        c1 = c if c1 is None else c1
        new = act & (t > c)
        if not new.any():
            break
        rej |= new
    return rej, t, tb, c1


def maxt_check(Dm, idx, alpha):
    """The same single-step max-t, coded separately (loops, no shared helpers)."""
    K, n = Dm.shape
    mx = []
    for b in range(idx.shape[0]):
        best = -1e18
        for k in range(K):
            z = Dm[k, idx[b]]
            s = float(np.std(z, ddof=1))
            if s <= 0:
                continue
            v = (float(np.mean(z)) - float(np.mean(Dm[k]))) / (s / math.sqrt(n))
            best = max(best, v)
        mx.append(best)
    mx.sort()
    return float(np.quantile(np.array(mx), 1 - alpha))


def bh(p, q=0.10):
    p = np.asarray(p)
    o = np.argsort(p)
    m = len(p)
    qv = np.empty(m)
    run = 1.0
    for r in range(m - 1, -1, -1):
        run = min(run, p[o[r]] * m / (r + 1))
        qv[o[r]] = run
    return qv


def norm_ppf(u):
    from statistics import NormalDist
    return NormalDist().inv_cdf(u)


def norm_cdf(z):
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def dsr(d, sr_var, N):
    """Deflated Sharpe ratio (Bailey & Lopez de Prado 2014) of daily series d among N trials whose Sharpe ratios have
    variance sr_var."""
    T = len(d)
    sd = d.std(ddof=1)
    if sd <= 0:
        return float("nan")
    sr = d.mean() / sd
    z = (d - d.mean()) / sd
    sk, ku = (z ** 3).mean(), (z ** 4).mean()
    g = 0.5772156649
    sr0 = math.sqrt(sr_var) * ((1 - g) * norm_ppf(1 - 1 / N) + g * norm_ppf(1 - 1 / (N * math.e)))
    den = 1 - sk * sr + (ku - 1) / 4 * sr * sr
    return norm_cdf((sr - sr0) * math.sqrt(T - 1) / math.sqrt(max(den, 1e-12)))


def main(dd, out, jobs=8):
    os.makedirs(out, exist_ok=True)
    D, x, sess, res = run_all(dd, jobs=int(jobs))
    K, n = len(C.MECH), len(sess)
    pos = {i: c for c, i in enumerate(sess)}
    dmat = np.zeros((2, K, n))
    ntr = np.zeros((2, K), int)
    for s in (0, 1):
        with gzip.open(os.path.join(out, f"trades_{s}.csv.gz"), "wt") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["rule", "day", "date", "jd", "side", "entry_slot", "E0", "stop", "target", "exit_px", "why", "exit_slot", "usd"])
            for k in range(K):
                for s_, i, tr in res[k]:
                    if s_ != s:
                        continue
                    dmat[s, k, pos[i]] += tr[9]
                    ntr[s, k] += 1
                    w.writerow([C.MECH[k]["id"], int(x.days[i]), x.date[i].isoformat(), tr[0], tr[1], tr[2], f"{tr[3]:.2f}",
                                f"{tr[4]:.4f}", "" if math.isnan(tr[5]) else f"{tr[5]:.4f}", f"{tr[6]:.4f}", tr[7], tr[8], f"{tr[9]:.4f}"])
    dates = np.array([x.date[i].isoformat() for i in sess])
    np.savez_compressed(os.path.join(out, "daily.npz"), d0=dmat[0], d1=dmat[1], days=x.days[sess], dates=dates,
                        ids=np.array([m["id"] for m in C.MECH]))
    A, B = dates < SPLIT, dates >= SPLIT
    D1 = dmat[1]
    rng = np.random.default_rng(SEED)
    idx = stationary_idx(n, NB, BLOCK, rng)
    rej, t, tb, c1 = romano_wolf(D1, idx, FWER)
    c1b = maxt_check(D1, idx, FWER)
    assert abs(c1 - c1b) < 1e-9, (c1, c1b)
    p = (tb >= t[None, :]).mean(axis=0)
    q = bh(p)
    sr = D1.mean(1) / np.where(D1.std(1, ddof=1) > 0, D1.std(1, ddof=1), np.inf)
    srv = float(np.var(sr[np.isfinite(sr)], ddof=1))
    book = {}
    bp = os.path.join(out, "book_daily.csv")
    if os.path.exists(bp):
        for ln in open(bp).read().split("\n")[1:]:
            if ln:
                a_, b_ = ln.split(",")
                book[int(a_)] = float(b_)
    bk = np.array([book.get(int(d), np.nan) for d in x.days[sess]])
    rows = []
    for k, m in enumerate(C.MECH):
        r = dict(id=m["id"], family=m["family"][0], rating=M.RATE[m["id"]],
                 trades=int(ntr[1, k]),
                 trades_A=int(sum(1 for s_, i, _ in res[k] if s_ == 1 and x.date[i].isoformat() < SPLIT)),
                 usd_day_A_0=round(float(dmat[0, k][A].mean()), 3), usd_day_B_0=round(float(dmat[0, k][B].mean()), 3),
                 usd_day_A_1=round(float(D1[k][A].mean()), 3), usd_day_B_1=round(float(D1[k][B].mean()), 3),
                 usd_year_1=round(float(D1[k].mean() * 252), 0),
                 t=round(float(t[k]), 3), t_A=round(float(tstat(D1[k][A])), 3), t_B=round(float(tstat(D1[k][B])), 3),
                 p_boot=round(float(p[k]), 4), bh_q=round(float(q[k]), 4), rw_reject=bool(rej[k]),
                 dsr=round(dsr(D1[k], srv, K), 4))
        ok = np.isfinite(bk)
        r["corr_book"] = round(float(np.corrcoef(D1[k][ok], bk[ok])[0, 1]), 3) if ok.sum() > 10 and D1[k][ok].std() > 0 else ""
        g1 = r["usd_day_A_1"] > 0 and r["usd_day_B_1"] > 0
        r["G1"], r["G3"] = g1, r["trades"] >= 100
        r["tier1"] = bool(g1 and rej[k] and r["G3"])
        r["tier2"] = bool(not r["tier1"] and r["rating"] == 2 and g1 and r["trades"] >= 40)
        rows.append(r)
    with open(os.path.join(out, "screen.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    L = [f"sessions {n} (A {int(A.sum())}, B {int(B.sum())}); rules {K}; Romano-Wolf step-1 critical t {c1:.3f} "
         f"(separate max-t {c1b:.3f}); rejected {int(rej.sum())}", ""]
    for nm, fams in BATCHES:
        rr = [r for r in rows if r["family"] in fams]
        L.append(f"batch {nm}: {len(rr)} rules; positive both halves at 1 tick {sum(r['G1'] for r in rr)}; "
                 f"nominal t>2 {sum(r['t'] > 2 for r in rr)}; tier 1 {sum(r['tier1'] for r in rr)}; tier 2 {sum(r['tier2'] for r in rr)}")
    L.append("")
    L.append("top 15 by t (1 tick): id rating trades $/day A $/day B t p q dsr corr_book G1 tier")
    for r in sorted(rows, key=lambda r: -r["t"])[:15]:
        L.append(f"  {r['id']} {r['rating']} {r['trades']} {r['usd_day_A_1']} {r['usd_day_B_1']} {r['t']} {r['p_boot']} "
                 f"{r['bh_q']} {r['dsr']} {r['corr_book']} {r['G1']} {'T1' if r['tier1'] else ('T2' if r['tier2'] else '')}")
    L.append("")
    L.append("candidates: " + ", ".join(f"{r['id']}({'T1' if r['tier1'] else 'T2'})" for r in rows if r["tier1"] or r["tier2"]))
    L.append("rated 2: " + ", ".join(f"{r['id']} A{r['usd_day_A_1']} B{r['usd_day_B_1']} n{r['trades']}" for r in rows if r["rating"] == 2))
    open(os.path.join(out, "screen.txt"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:4])
