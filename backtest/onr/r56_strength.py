#!/usr/bin/env python3
"""Round 56 (PREREG_R56.md), step 1: does each ONR leg's edge grow with the strength of its own signal?

usage: ONR_OD_K=0.05 python3 -I r56_strength.py CFD5_DIR NQ1619_DIR MNQ_DIR OUT_DIR   (MNQ_DIR: data_es)
"""
import csv
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r44_lit as L  # noqa: E402
import r7_accounts as X  # noqa: E402

PERIODS = (("CFD 2011-16", 0, ("2011-01-01", "2016-12-31")), ("NQ 2017-19", 1, ("2017-01-01", "2019-06-30")),
           ("MNQ half A", 2, ("2019-12-01", "2022-11-30")), ("MNQ half B", 2, ("2022-12-01", "2026-11-20")))
LEGS = ("overnight", "drive", "IB")
STRENGTH = {"overnight": "|score| at 18:10", "drive": "|first 5 minutes| / ADR", "IB": "narrowness (smaller IB range / ADR)"}


def trades(per):
    """per leg: [(day, result in ADR units, strength)] for the period, from the legs r7_accounts.init last built"""
    legs, D = X.G["legs"], X.G["D"]
    S = D.S
    lo = int(np.datetime64(per[0], "D").astype(np.int64))
    hi = int(np.datetime64(per[1], "D").astype(np.int64))
    out = {k: [] for k in LEGS}
    for i, d in enumerate(D.days.tolist()):
        if not (lo <= d <= hi) or d not in legs or not np.isfinite(D.adr[i]):
            continue
        lg, r = legs[d], S.S[d]
        u = D.adr[i] * 2.0
        side = int(D.on_side[i])
        if side != 0 and side in lg["on"]:
            out["overnight"].append((d, lg["on"][side] / u, abs(r["score"])))
        if lg["pyr"] is not None:
            out["drive"].append((d, lg["pyr"][4] / u, abs((r["od"]["E"] - r["rOpen"]) / r["adr"])))
        if lg["ib"] is not None:
            out["IB"].append((d, lg["ib"][4] / u, -(r["ib"]["H"] - r["ib"]["L"]) / r["adr"]))
    return out, D


class PlainScore:
    """The overnight score written again in plain Python from the raw S&P bars of a folder: each S&P day session
    (09:30-16:00), the full ones (13 half-hours), the 14 features of the last full session before the trade, z-scored
    with the Pine's constants and averaged."""

    def __init__(self, dd):
        z = np.load(os.path.join(dd, "SPXUSD.npz"))
        t = z["t"].astype(np.int64).tolist()
        o, h, l_, c = (z[k].tolist() for k in "ohlc")
        ses = {}
        for k in range(len(t)):
            s = ((t[k] % 1440) - 1080) % 1440
            d = (t[k] + 360) // 1440
            q = ses.setdefault(d, {"o": None, "h": None, "l": None, "c": None, "onl": None, "bk": set(), "l0": None})
            if 930 <= s < 1320:
                if q["o"] is None:
                    q["o"], q["l0"], q["h"], q["l"] = o[k], l_[k], h[k], l_[k]
                q["h"], q["l"], q["c"] = max(q["h"], h[k]), min(q["l"], l_[k]), c[k]
                q["bk"].add(t[k] // 30)
            elif s < 930:
                q["onl"] = l_[k] if q["onl"] is None else min(q["onl"], l_[k])
        self.full = sorted(d for d, q in ses.items() if q["o"] is not None and len(q["bk"]) >= 13)
        self.q = [ses[d] for d in self.full]

    def score(self, d):
        import bisect
        k = bisect.bisect_left(self.full, d) - 1
        if k < 60:
            return float("nan")
        Q = self.q
        C = [x["c"] for x in Q]
        rg = [x["h"] - x["l"] if x["h"] - x["l"] > 0 else None for x in Q]
        clv = [(x["c"] - x["l"]) / (x["h"] - x["l"]) if x["h"] - x["l"] > 0 else 0.5 for x in Q]
        win = [v for v in rg[k - 13:k + 1] if v is not None]
        a = sum(win) / len(win)
        c0 = C[k]
        mean = lambda v: sum(v) / len(v)  # noqa: E731
        up = sum(1 for j in range(k - 4, k + 1) if C[j] > C[j - 1])
        onl = Q[k]["onl"] if Q[k]["onl"] is not None else Q[k]["l0"]
        x = [-(c0 - mean(C[k - 4:k + 1])) / a, -(c0 - mean(C[k - 9:k + 1])) / a, -(c0 - mean(C[k - 19:k + 1])) / a,
             -(c0 - C[k - 3]) / (a * math.sqrt(3.0)), -(c0 - C[k - 5]) / (a * math.sqrt(5.0)),
             -(c0 - C[k - 10]) / (a * math.sqrt(10.0)), -(c0 - max(C[k - 9:k + 1])) / a, -(c0 - max(C[k - 19:k + 1])) / a,
             -(c0 - max(C[k - 59:k + 1])) / a, -(mean(clv[k - 2:k + 1]) - 0.5), -(mean(clv[k - 4:k + 1]) - 0.5),
             -(up / 5.0 - 0.5), -(Q[k]["o"] - C[k - 1]) / a, 1.0 if onl < Q[k - 1]["l"] else 0.0]
        PINE = ((-0.144803, 0.992304), (-0.366907, 1.472484), (-0.866958, 2.110144), (-0.126071, 0.907152),
                (-0.176010, 0.876653), (-0.283615, 0.855161), (1.168381, 1.361280), (1.551989, 1.655467),
                (2.324757, 2.348382), (-0.054304, 0.178694), (-0.054296, 0.137704), (-0.045908, 0.216550),
                (-0.064120, 0.675399), (0.355450, 0.478650))
        return mean([(x[i] - PINE[i][0]) / PINE[i][1] for i in range(14)])


def plain_adr(D):
    """the ADR written again in plain Python from the traded market's bars: per session the 09:30-16:00 range, the
    full sessions (13 half-hours), and for each session the mean range of the last 14 full sessions before it"""
    t, o, h, l_, c = D.raw
    t, h, l_ = t.astype(np.int64).tolist(), h.tolist(), l_.tolist()
    ses = {}
    for k in range(len(t)):
        s = ((t[k] % 1440) - 1080) % 1440
        if 930 <= s < 1320:
            d = (t[k] + 360) // 1440
            q = ses.setdefault(d, [h[k], l_[k], set()])
            q[0], q[1] = max(q[0], h[k]), min(q[1], l_[k])
            q[2].add(t[k] // 30)
    full = sorted(d for d, q in ses.items() if len(q[2]) >= 13)

    def adr(d):
        prev = [x for x in full if x < d][-14:]
        return sum(ses[x][0] - ses[x][1] for x in prev) / 14.0 if len(prev) == 14 else float("nan")
    return adr


def plain_strength(D, d, leg, adr, ps):
    """each leg's strength again from the raw bars: the drive's first 5 minutes and the IB's range from the traded
    market's bars over the plain ADR; the overnight's |score| from the S&P bars (PlainScore)"""
    if leg == "overnight":
        return abs(ps.score(d))
    t, o, h, l_, c = D.raw
    lo, hi = np.searchsorted(t, [d * 1440 - 360, (d + 1) * 1440 - 360])
    ks = list(range(int(lo), int(hi)))
    mins = [((int(t[k]) % 1440) - 1080) % 1440 for k in ks]
    if leg == "drive":
        first = next(k for k, m in zip(ks, mins) if 930 <= m < 1320)
        e = next(k for k, m in zip(ks, mins) if m >= 930)       # the 5-minute bar that closes at 09:35
        return abs((float(c[e]) - float(o[first])) / adr(d))
    ib = [k for k, m in zip(ks, mins) if 930 <= m < 990]
    return -(max(float(h[k]) for k in ib) - min(float(l_[k]) for k in ib)) / adr(d)


def plain_welch(rows_out, leg):
    """the pooled strong-minus-weak Welch t again with plain sums, from the saved per-trade rows"""
    def mv(v):
        m = sum(v) / len(v)
        return m, sum((x - m) ** 2 for x in v) / (len(v) - 1), len(v)
    (ms, vs, ns), (mw, vw, nw) = (mv([r[3] for r in rows_out if r[0] == leg and r[5] == k]) for k in (2, 0))
    return (ms - mw) / math.sqrt(vs / ns + vw / nw)


def welch(a, b):
    a, b = np.asarray(a), np.asarray(b)
    va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    return float((a.mean() - b.mean()) / math.sqrt(va + vb))


def main(dcfd, dnq, dmnq, out):
    assert E.OD_K == 0.05
    os.makedirs(out, exist_ok=True)
    dirs = (dcfd, dnq, dmnq)
    lines = ["Round 56, step 1 (PREREG_R56.md)", ""]
    # round 44's per-leg Sharpes, reproduced from the same legs
    want44 = {0: ("2011-01-01", "2016-12-31", {"overnight": 0.29, "drive": 0.48, "IB": -0.17}),
              1: ("2017-01-01", "2019-06-30", {"overnight": -1.21, "drive": 0.54, "IB": 0.45}),
              2: ("2019-12-01", "2026-11-13", {"overnight": 0.52, "drive": 1.43, "IB": 1.32})}
    names44 = {"overnight": "book: overnight trade", "drive": "book: 09:35 drive (pyramid)", "IB": "book: IB breakout"}
    rng = np.random.default_rng(56)
    res, pre, rows_out = {}, {g: [] for g in LEGS}, []
    n_chk = n_eq = 0
    for k, dd in enumerate(dirs):
        bl = L.book_legs(dd)                              # r7_accounts.init(dd, 0.25): the published legs
        a, b, w = want44[k]
        for leg, v in w.items():                          # round 44's per-leg Sharpes
            s = L.sharpe(list(L.in_period(bl[names44[leg]], (a, b)).values()))
            assert f"{s:+.2f}" == f"{v:+.2f}", (k, leg, s, v)
        ps, adr = PlainScore(dd), None
        for name, kk, per in PERIODS:
            if kk != k:
                continue
            tr, D = trades(per)
            adr = adr or plain_adr(D)
            for leg in LEGS:                              # the legs equal the published ones on every session
                mine = {d: v for d, v, _ in tr[leg]}
                pub = L.in_period(bl[names44[leg]], per)
                assert set(mine) <= set(pub)
                assert all(mine.get(d, 0.0) == v for d, v in pub.items()), (name, leg)
                n_eq += len(pub)
                rows = tr[leg]
                for j in rng.choice(len(rows), min(50, len(rows)), replace=False):
                    d, _, s = rows[j]
                    assert abs(plain_strength(D, d, leg, adr, ps) - s) < 1e-9, (name, leg, d)
                    n_chk += 1
                st = np.array([x[2] for x in rows])
                uu = np.array([x[1] for x in rows])
                q1, q2 = np.quantile(st, [1 / 3, 2 / 3])
                res[(leg, name)] = (uu[st <= q1], uu[(st > q1) & (st <= q2)], uu[st > q2], q1, q2)
                rows_out += [(leg, name, str(np.datetime64(int(d), "D")), v, x, 0 if x <= q1 else (1 if x <= q2 else 2))
                             for d, v, x in rows]
                if k < 2:
                    pre[leg] += st.tolist()
    lines.append("check: round 44's per-leg Sharpes reproduced in all three folders")
    lines.append(f"check: each leg's results equal round 44's published legs on every session of the four periods "
                 f"({n_eq} leg-sessions)")
    lines.append(f"check: the strength computed again in plain Python from the raw bars (the score from the S&P bars, the "
                 f"ADR from the traded market's) agrees on {n_chk} random trades (50 per leg and period)")
    lines.append("check: the pooled Welch t of each leg written again with plain sums from the saved trades (trades.csv)")
    lines.append("")
    lines.append("Mean result per trade (ADR units, 1 MNQ, costs included) by strength third: weak / middle / strong (trades)")
    decision = {}
    for leg in LEGS:
        lines.append(f"  {leg} (strength = {STRENGTH[leg]}):")
        ok_all = True
        W, Sg = [], []
        for name, _, _ in PERIODS:
            weak, mid, strong, q1, q2 = res[(leg, name)]
            ok = strong.mean() > weak.mean()
            ok_all &= ok
            W.append(weak)
            Sg.append(strong)
            lines.append(f"    {name}: {weak.mean():+.4f} / {mid.mean():+.4f} / {strong.mean():+.4f} ({len(weak)}/{len(mid)}/"
                         f"{len(strong)}; cut points {q1:.3f}, {q2:.3f}) -> strong {'above' if ok else 'NOT above'} weak")
        t = welch(np.concatenate(Sg), np.concatenate(W))
        assert abs(plain_welch(rows_out, leg) - t) < 1e-9
        decision[leg] = ok_all and t >= 2.0
        lines.append(f"    pooled strong minus weak: Welch t {t:+.2f} -> strength " + ("MATTERS (step 2: your plan)" if decision[leg]
                                                                                    else "does not pass"))
    lines.append("")
    passed = [g for g in LEGS if decision[g]]
    lines.append("decision, step 1: " + (", ".join(passed) + " -> step 2" if passed else "no leg's edge grows with its "
                                         "signal's strength in every period -> no step 2; the trades stay as they are"))
    cuts = {}
    for g in passed:
        c1, c2 = np.quantile(np.array(pre[g]), [1 / 3, 2 / 3])
        cuts[g] = [float(c1), float(c2)]
        lines.append(f"step 2's cut points for {g}, fixed from the {len(pre[g])} trades of CFD 2011-16 and NQ 2017-19: "
                     f"weak <= {c1:.4f} < middle <= {c2:.4f} < strong")
    json.dump(cuts, open(os.path.join(out, "cuts.json"), "w"), indent=1)
    txt = "\n".join(lines) + "\n"
    open(os.path.join(out, "step1.txt"), "w").write(txt)
    with open(os.path.join(out, "thirds.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["leg", "period", "weak_n", "weak_mean", "middle_n", "middle_mean", "strong_n", "strong_mean", "cut1", "cut2"])
        for (leg, name), (wk, md, sg, q1, q2) in res.items():
            w.writerow([leg, name, len(wk), f"{wk.mean():.5f}", len(md), f"{md.mean():.5f}", len(sg), f"{sg.mean():.5f}",
                        f"{q1:.4f}", f"{q2:.4f}"])
    with open(os.path.join(out, "trades.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["leg", "period", "session", "result_adr_units", "strength", "third"])
        for r in rows_out:
            w.writerow([r[0], r[1], r[2], f"{r[3]:.6f}", f"{r[4]:.6f}", ("weak", "middle", "strong")[r[5]]])
    print(txt, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:5])
