#!/usr/bin/env python3
"""Round 37 (PREREG_R37.md): round 36's N1 on the Nasdaq-100 CFD years 2011-16, which it has never seen.

usage: python3 -I r37_cfd.py prep CFD_DIR OUT_DATA_DIR             # 5-minute bars to Dec 31 2016 (NQFUT_V.npz, v = 1)
       ONR_OD_K=0.05 python3 -I r37_cfd.py MNQ_DIR NQ1719_DIR CFD5_DIR OUT_DIR
  CFD_DIR holds NSXUSD.npz (HistData's Nasdaq-100 CFD, 1-minute bars) and SPXUSD.npz (the S&P input).
"""
import csv
import os
import shutil
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import be_test as BT  # noqa: E402
import engine as E  # noqa: E402
import r24_orb as R24  # noqa: E402
import r36_r7legs as R36  # noqa: E402

R7 = R36.R7
KW = R36.KW
MODES = R36.MODES[:2]
G = R24.G
END = int(np.datetime64("2017-01-01T00:00").astype("datetime64[m]").astype(np.int64))
FIRST = "2011-01-03"


def prep(cfd, out):
    z = np.load(os.path.join(cfd, "NSXUSD.npz"))
    t, o, h, l, c = (z[k] for k in ("t", "o", "h", "l", "c"))
    keep = (t < END) & ((((t % 1440) - 1080) % 1440) < 1380)       # no bars starting 17:00-17:55 (the futures' break)
    t, o, h, l, c = (a[keep] for a in (t, o, h, l, c))
    b = (t // 5) * 5
    idx = np.flatnonzero(np.r_[True, b[1:] != b[:-1]])
    end = np.r_[idx[1:] - 1, len(t) - 1]
    T, O, H, L, C = b[idx], o[idx], np.maximum.reduceat(h, idx), np.minimum.reduceat(l, idx), c[end]
    # separately written: a dictionary per 5-minute bucket, filled bar by bar
    ref = {}
    for ti, oi, hi, li, ci in zip(t.tolist(), o.tolist(), h.tolist(), l.tolist(), c.tolist()):
        k = ti - ti % 5
        if k not in ref:
            ref[k] = [oi, hi, li, ci]
        else:
            r = ref[k]
            r[1], r[2], r[3] = max(r[1], hi), min(r[2], li), ci
    assert np.all(np.diff(t) > 0) and len(ref) == len(T)
    for k, oi, hi, li, ci in zip(T.tolist(), O.tolist(), H.tolist(), L.tolist(), C.tolist()):
        assert ref[k] == [oi, hi, li, ci], k
    os.makedirs(out, exist_ok=True)
    np.savez_compressed(os.path.join(out, "NQFUT_V.npz"), t=T, o=O, h=H, l=L, c=C, v=np.ones(len(T)))
    shutil.copyfile(os.path.join(cfd, "SPXUSD.npz"), os.path.join(out, "SPXUSD.npz"))
    print(f"prep: {len(t):,} 1-minute bars -> {len(T):,} 5-minute bars, {str(np.datetime64(int(T[0]), 'm'))} to "
          f"{str(np.datetime64(int(T[-1]), 'm'))}; the separately written rebuild agrees on every bar")


def fixed_trades(D, noise):
    """Information: per idle session (no overnight trade, no drive, not a half day) the noise-area trade, and per drive
    session the drive, each with a fixed $600 / $500 bracket at 1 MNQ."""
    S = D.S
    out = {"noise": [], "drive": []}
    sd, td = 600.0 / A.PV, 500.0 / A.PV
    for i, d in enumerate(D.days.tolist()):
        if d not in S.S:
            continue
        r = S.S[d]
        if np.isnan(r["adr"]):
            continue
        s_on = S.on_side(d)
        if s_on != 0 and not A.news_night(d):
            continue
        if A.is_half(d):
            continue
        s_od = S.od_side(d, KW.get("od_k"))
        if s_od != 0:
            Ev = r["od"]["E"] + s_od * KW["slip"]
            px, _ = A.bracket_exit(r["od"]["w"], s_od, Ev, sd, td, KW["slip"])
            out["drive"].append((d, (px - Ev) * s_od * A.PV - A.COMM_RT))
            continue
        side, j0, px0 = int(noise[0][i]), int(noise[1][i]), float(noise[2][i])
        if side == 0:
            continue
        ok = np.isfinite(D.O[i, j0:R7.RTH1])
        w = E.Win(D.O[i, j0:R7.RTH1][ok], D.H[i, j0:R7.RTH1][ok], D.L[i, j0:R7.RTH1][ok], D.C[i, j0:R7.RTH1][ok])
        Ev = px0 + side * KW["slip"]
        px, _ = A.bracket_exit(w, side, Ev, sd, td, KW["slip"])
        out["noise"].append((d, (px - Ev) * side * A.PV - A.COMM_RT))
    return out


def main(fd, fd_nq, fd_cfd, out):
    assert E.OD_K == 0.05
    os.makedirs(out, exist_ok=True)
    lines, info = [], []
    for period, dd in (("A", fd), ("NQ", fd_nq), ("CFD", fd_cfd)):
        D = R7.load(dd)
        G[period + "_S"], G[period + "_D"] = D.S, D
        k0 = BT.live_mask(D)[1]
        if period == "CFD":
            days = [str(np.datetime64(int(d), "D")) for d in D.S.days]
            k0 = max(k0, next(k for k, s in enumerate(days) if s >= FIRST))
        G[period + "_k0"] = k0
        G[period + "_idx"] = {int(d): i for i, d in enumerate(D.days)}
        nz = R36.noise_entries(D)
        if period == "CFD":
            hb = R36.noise_by_hand(D)
            on = nz[0] != 0
            assert np.array_equal(nz[0], hb[0]) and np.array_equal(nz[1][on], hb[1][on])
            assert np.allclose(nz[2][on], hb[2][on], rtol=0, atol=1e-9)
            lines.append(f"check (CFD 2011-16): the noise area's first entries of all {D.n} sessions written separately "
                         f"agree ({int(on.sum())} with an entry); sessions {D.date[0]} to {D.date[-1]}, starts from "
                         f"{days[k0]}")
        G[period + "_noise"] = nz
        G[period + "_fixed"] = fixed_trades(D, nz)
    for k in ("S", "k0", "D", "idx", "noise"):
        G["B_" + k] = G["A_" + k]
    with get_context("fork").Pool(4) as p:
        rows = p.map(R36.job, [(per, mo) for per in ("A", "B", "NQ", "CFD") for mo in MODES], chunksize=1)
    with open(os.path.join(out, "candidates.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    by = {(r["period"], r["candidate"]): r for r in rows}
    here = os.path.dirname(os.path.abspath(__file__))
    old = {(r["period"], r["candidate"]): r for r in csv.DictReader(open(os.path.join(
        here, "results_mnq_dec2", "results_r36", "candidates.csv")))}
    for per in ("A", "B", "NQ"):
        for mo in MODES:
            assert all(str(by[(per, mo)][c]) == old[(per, mo)][c] for c in old[(per, mo)]), (per, mo)
    lines.append("check: as now through the class equals account.run_eval on every start of all four periods; A, B and "
                 "NQ equal round 36's results")
    pr, th = R24.pr, R24.th
    n1 = MODES[1]

    def verdict(r, now):
        sc = (th(r) / th(now)) * (pr(r) / pr(now))
        ok = pr(r) >= pr(now) - 0.5 and th(r) >= 0.95 * th(now) and sc >= 1.05
        return sc, ok

    for per in ("A", "B", "NQ", "CFD"):
        now, r = by[(per, "as now")], by[(per, n1)]
        sc, ok = verdict(r, now)
        lines.append(f"{per}: as now {pr(now):.2f}% / {th(now):.3f}; N1 {pr(r):.2f}% / {th(r):.3f}; score {sc:.3f}"
                     + (f" -> {'holds' if ok else 'fails'}" if per == "CFD" else ""))
    pool = {}
    for mo in MODES:
        rs = [by[(per, mo)] for per in ("NQ", "CFD")]
        pool[mo] = dict(started=sum(r["started"] for r in rs), passed=sum(r["passed"] for r in rs),
                        chain_passes=sum(r["chain_passes"] for r in rs), chain_sessions=sum(r["chain_sessions"] for r in rs))
        pool[mo]["pass_pct"] = 100 * pool[mo]["passed"] / pool[mo]["started"]
        pool[mo]["throughput"] = 100 * pool[mo]["chain_passes"] / pool[mo]["chain_sessions"]
    sc_p, ok_p = verdict(pool[n1], pool["as now"])
    _, ok_c = verdict(by[("CFD", n1)], by[("CFD", "as now")])
    lines.append(f"pooled untouched years (CFD 2011-16 + NQ 2017-19): as now {pool['as now']['pass_pct']:.2f}% / "
                 f"{pool['as now']['throughput']:.3f}; N1 {pool[n1]['pass_pct']:.2f}% / {pool[n1]['throughput']:.3f}; "
                 f"score {sc_p:.3f} -> {'holds' if ok_p else 'fails'}")
    lines.append("decision: " + ("N1 is recommended as the evaluation's third choice (proposed to you first); the forward "
                                 "test still runs" if (ok_c and ok_p) else "N1 stays a lead for the forward test only"))
    # information: fixed-bracket trades by period (sessions from each period's first start on)
    lines.append("information: fixed $600 / $500 bracket at 1 MNQ, after costs (trades, share won, average $)")
    for per in ("A", "B", "NQ", "CFD"):
        src = "A" if per in ("A", "B") else per
        d0 = int(G[src + "_S"].days[G[src + "_k0"]])
        split = int(np.datetime64(R24.SPLIT, "D").astype(np.int64))
        parts = []
        for leg in ("drive", "noise"):
            v = [x for d, x in G[src + "_fixed"][leg] if d >= d0 and (per not in ("A", "B") or ((d < split) == (per == "A")))]
            v = np.array(v)
            parts.append(f"{leg} {len(v)}, {100 * np.mean(v > 0):.1f}%, ${v.mean():+.2f}")
        lines.append(f"  {per}: " + "; ".join(parts))
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "prep":
        prep(sys.argv[2], sys.argv[3])
    else:
        main(*sys.argv[1:5])
