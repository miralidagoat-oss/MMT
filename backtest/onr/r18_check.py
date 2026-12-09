#!/usr/bin/env python3
"""Round 18 checks (PREREG_R18.md): 1 look-ahead, 2 fills from the engine's own bars, and the random-side placebo.
(Check 3, the guard against a separate max-t, runs inside r18_screen.py and asserts.)

usage: ONR_OD_K=0.05 python3 -I r18_check.py DATA_DIR RESULTS_DIR [JOBS]
Writes RESULTS_DIR/checks.txt and RESULTS_DIR/placebo.csv."""
import csv
import gzip
import math
import multiprocessing as mp
import os
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r18_core as C  # noqa: E402
import r18_screen as SC  # noqa: E402
from engine import Sessions, load_npz  # noqa: E402
from r16_check import bars  # noqa: E402

CUT_SLOTS = (60, 150, 186, 192, 210, 239, 258)
NPLACEBO = 200


def key(sp):
    jd, side, stp, st, tg, jx, lim = sp
    r = lambda v: None if v is None else round(float(v), 6)  # noqa: E731
    return (jd, side, r(stp), r(st), None if tg is None else (tg[0], r(tg[1])), jx, lim)


# ------------------------------------------------------------------------------------------------ 1 look-ahead
def lookahead(arr, meta, rng):
    x0 = C.build(arr, meta)
    cand = [i for i in x0.R if 400 < i < x0.n - 5 and not x0.half[i]]
    bad, n_cmp = [], 0
    for s in CUT_SLOTS:
        k = int(rng.choice(cand))
        cut = {}
        for nm, a in arr.items():
            b = a.copy()
            b[k + 1:] = np.nan
            b[k, s:] = np.nan
            cut[nm] = b
        xc = C.build(cut, meta)
        for i in range(k - 40, k + 1):
            for m in C.MECH:
                C.G["x"] = x0
                full = [key(sp) for sp in C.specs_of(m, i)]
                C.G["x"] = xc
                part = [key(sp) for sp in C.specs_of(m, i)]
                if i == k:   # decisions at or after the cut cannot be seen in the cut data: compared only before it
                    full = [f for f in full if f[0] < s]
                    part = [p for p in part if p[0] < s]
                n_cmp += 1
                if sorted(full) != sorted(part):
                    bad.append((m["id"], i, s, k, full[:2], part[:2]))
    C.G["x"] = x0
    return n_cmp, bad


# ------------------------------------------------------------------------------------------------ 2 fills
def specs_rule(k):
    x, m = C.G["x"], C.MECH[k]
    return k, {i: C.specs_of(m, i) for i in C.G["sess"]}


def refill(bs, adr, side, jd, sp, e, slip):
    """The trade rebuilt from the engine's bars {minute: (o, h, l, c)}: (entry minute, E0, stop, target, exit px, why,
    exit minute, usd)."""
    _, _, stp, st, tg, jx, lim = sp
    ms = sorted(bs)
    lim_ = (min(jx - 1, 252) if jd >= 185 else jx - 1) if lim is None else lim
    ent = [q for q in ms if jd * 5 < q <= lim_ * 5]
    assert ent and ent[0] == e * 5, (ent[:1], e)
    E0 = bs[ent[0]][0] + side * slip
    stop = stp if stp is not None else E0 - side * st * adr
    if tg is None:
        tgt = None
    elif tg[0] == "R":
        tgt = E0 + side * tg[1] * abs(E0 - stop)
    else:
        tgt = tg[1] if (tg[1] - E0) * side > 0 else None
    for q in ms:
        if q < ent[0]:
            continue
        o, h, l_, c = bs[q]
        if q >= jx * 5:
            px, why, xm = o, 0, q
            break
        if (side == 1 and l_ <= stop) or (side == -1 and h >= stop):
            px, why, xm = (o if (o - stop) * side <= 0 else stop), 1, q
            break
        if tgt is not None and ((side == 1 and h >= tgt + 0.25) or (side == -1 and l_ <= tgt - 0.25)):
            px, why, xm = tgt, 2, q
            break
    else:
        xm = ms[-1]
        px, why = bs[xm][3], 3
    if why != 2:
        px -= side * slip
    return E0, stop, px, why, xm, (px - E0) * side * 2.0 - 1.0


def fills(dd, out, x, specs):
    S = Sessions(load_npz(os.path.join(dd, "NQFUT.npz")), load_npz(os.path.join(dd, "SPXUSD.npz")), tf=5)
    ids = {m["id"]: k for k, m in enumerate(C.MECH)}
    n, bad, cache = 0, [], {}
    for s, slip in ((0, 0.0), (1, 0.25)):
        with gzip.open(os.path.join(out, f"trades_{s}.csv.gz"), "rt") as fh:
            for r in csv.DictReader(fh):
                d = int(r["day"])
                i = int(np.searchsorted(x.days, d))
                if d not in cache:
                    cache.clear()
                    cache[d] = bars(S, d)
                bs = cache[d]
                jd, side, e = int(r["jd"]), int(r["side"]), int(r["entry_slot"])
                sp = [q for q in specs[ids[r["rule"]]][i] if q[0] == jd and q[1] == side][0]
                E0, stop, px, why, xm, usd = refill(bs, S.S[d]["adr"], side, jd, sp, e, slip)
                ok = (abs(E0 - float(r["E0"])) < 0.006 and abs(stop - float(r["stop"])) < 1e-4 and abs(px - float(r["exit_px"])) < 1e-4
                      and why == int(r["why"]) and xm == int(r["exit_slot"]) * 5 and abs(usd - float(r["usd"])) < 0.01)
                n += 1
                if not ok and len(bad) < 20:
                    bad.append((r["rule"], r["date"], r["why"], why, r["exit_px"], px, r["usd"], usd))
                elif not ok:
                    bad.append(None)
    return n, bad


# ------------------------------------------------------------------------------------------------ placebo
def placebo_rule(args):
    k, seed = args
    x = C.G["x"]
    rng = np.random.default_rng(seed)
    sp = C.G["specs"][k]
    sess = C.G["sess"]
    out = np.zeros(NPLACEBO)
    for b in range(NPLACEBO):
        tot = 0.0
        for i in sess:
            s_ = sp[i]
            if not s_:
                continue
            rs = [(q[0], int(rng.choice((-1, 1))) if q[1] else 0) + q[2:] for q in s_]
            # a stop given as a price keeps its distance from the entry, on the new side
            rs2 = []
            for q, q0 in zip(rs, s_):
                if q0[2] is not None and q[1] != q0[1]:
                    E = x.C[i, q0[0]]
                    q = (q[0], q[1], E + (E - q0[2]), q[3], None if q0[4] is None or q0[4][0] == "p" else q0[4], q[5], q[6])
                elif q0[4] is not None and q0[4][0] == "p" and q[1] != q0[1]:
                    q = q[:4] + (None,) + q[5:]
                rs2.append(q)
            tot += sum(tr[9] for tr in C.simulate(x, i, rs2, 0.25))
        out[b] = tot / len(sess)
    return k, out


def main(dd, out, jobs=4, only=None):
    jobs = int(jobs)
    D, arr, meta = C.load(dd)
    x = C.build(arr, meta)
    C.G["x"], C.G["meta"] = x, meta
    C.G["sess"] = SC.sessions(x)
    L = []
    rng = np.random.default_rng(18)
    n_cmp, bad = lookahead(arr, meta, rng) if only != "fills" else (0, [])
    L.append(f"1 look-ahead: {n_cmp} rule-session comparisons at {len(CUT_SLOTS)} cuts, mismatches {len(bad)}")
    L += [f"   {b}" for b in bad[:20]]
    print("\n".join(L), flush=True)
    if only == "lookahead":
        open(os.path.join(out, "checks_lookahead.txt"), "w").write("\n".join(L) + "\n")
        return
    C.G["x"] = x
    with mp.get_context("fork").Pool(jobs) as p:
        specs = dict(p.imap_unordered(specs_rule, range(len(C.MECH)), chunksize=4))
    n, badf = fills(dd, out, x, specs)
    if only == "fills":
        L = [f"2 fills: {n} trades rebuilt from the engine's bars (CSV values rounded to 4 decimals), mismatches {len(badf)}"] + [f"   {b}" for b in badf[:20]]
        open(os.path.join(out, "checks_fills.txt"), "w").write("\n".join(L) + "\n")
        print("\n".join(L))
        return
    L.append(f"2 fills: {n} trades rebuilt from the engine's bars, mismatches {len(badf)}")
    L += [f"   {b}" for b in badf[:20]]
    rows = list(csv.DictReader(open(os.path.join(out, "screen.csv"))))
    pick = [r for r in rows if r["tier1"] == "True" or r["tier2"] == "True"]
    top = sorted(rows, key=lambda r: -float(r["t"]))[:10]
    want = list(dict.fromkeys([r["id"] for r in pick + top]))
    ids = {m["id"]: k for k, m in enumerate(C.MECH)}
    C.G["specs"] = specs
    with mp.get_context("fork").Pool(jobs) as p:
        res = dict(p.imap_unordered(placebo_rule, [(ids[w], 1800 + ids[w]) for w in want], chunksize=1))
    act = {r["id"]: (float(r["usd_day_A_1"]) * 0 + 0, r) for r in rows}
    with open(os.path.join(out, "placebo.csv"), "w") as fh:
        fh.write("id,actual_usd_day,placebo_mean,placebo_p95,share_of_placebos_at_or_above\n")
        npz = np.load(os.path.join(out, "daily.npz"))
        for w in want:
            a = float(npz["d1"][ids[w]].mean())
            pl = res[ids[w]]
            fh.write(f"{w},{a:.3f},{pl.mean():.3f},{np.percentile(pl, 95):.3f},{(pl >= a).mean():.3f}\n")
    L.append("placebo (random side, 200 copies, 1 tick): see placebo.csv")
    L.append(open(os.path.join(out, "placebo.csv")).read())
    open(os.path.join(out, "checks.txt"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:5])
