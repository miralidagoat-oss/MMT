#!/usr/bin/env python3
"""Separate calculation for williams_prop.py's three picks, and their overlap with ONR's book.

usage: python3 -I williams_check.py DATA_DIR OUT_DIR
Rebuilds each pick from round 7's 5-minute arrays (research7.Data on NQFUT_V.npz: its own RTH daily bars, roll
offsets `cum` and the engine's ADR) with separate code, and compares each session with williams_days.csv (1-minute).
Writes williams_check.csv.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import research7 as R7  # noqa: E402

RT_COST = 0.5 + 2 * 0.25   # $1 commission per MNQ (0.5 pt) + 1 tick each side, in points


def main(dd, out):
    D = R7.load(dd)
    n = D.n
    O, H, L, C = D.O, D.H, D.L, D.C
    j0, j1 = R7.RTH0, R7.RTH1
    prev = np.full(n, -1)
    last = -1
    for i in range(n):
        prev[i] = last
        if D.has_rth[i]:
            last = i
    def adj(i, k):
        return D.cum[i] - D.cum[k]
    def pr(i, N):
        ks, k = [], prev[i]
        while k >= 0 and len(ks) < N:
            ks.append(k); k = prev[k]
        if len(ks) < N:
            return np.nan
        hh = max(D.rh[k] + adj(i, k) for k in ks); ll = min(D.rl[k] + adj(i, k) for k in ks)
        c = D.rc[ks[0]] + adj(i, ks[0])
        return -100 * (hh - c) / (hh - ll) if hh > ll else np.nan
    res = {k: np.full(n, np.nan) for k in ("W1", "W2", "W3")}
    for i in range(n):
        if prev[i] < 0 or np.isnan(D.adr[i]) or np.isnan(O[i, j0]):
            continue
        ok = np.flatnonzero(np.isfinite(C[i, j0:j1]))
        cl = C[i, j0 + ok[-1]]
        op = O[i, j0]
        k = prev[i]
        # W2: %R(2) <= -80 long, >= -20 short, open to close
        r = pr(i, 2)
        if r <= -80:
            res["W2"][i] = (cl - op - RT_COST) * 2
        elif r >= -20:
            res["W2"][i] = (op - cl - RT_COST) * 2
        # W3: Monday after Friday's %R(2) <= -50
        if D.date[i].weekday() == 0 and r <= -50:
            res["W3"][i] = (cl - op - RT_COST) * 2
        # W1: open below yesterday's low -> buy stop at that low until 15:30
        pl = D.rl[k] + adj(i, k)
        if op < pl:
            for j in range(j0, j0 + 72):
                if np.isfinite(O[i, j]) and H[i, j] >= pl:
                    res["W1"][i] = (cl - max(O[i, j], pl) - RT_COST) * 2
                    break
    me = pd.read_csv(os.path.join(out, "williams_days.csv"))
    ids = {"W1": "W1|gap0.0|until15:30|stop0.0|long", "W2": "W2|N2|th20|both|stop0.0", "W3": "W3|monday|fri_r2"}
    r7 = pd.DataFrame(dict(date=D.iso, **res))
    m = me.merge(r7, on="date")
    m = m[m.date >= "2019-12-01"]
    rows = []
    for k, cid in ids.items():
        a, b = m[cid], m[k]
        both = a.notna() & b.notna()
        for lo, hi, lab in (("2019-12-01", "2022-12-31", "2019-22"), ("2023-01-01", "2026-12-31", "2023-26")):
            w = (m.date >= lo) & (m.date <= hi)
            rows.append(dict(pick=cid, period=lab, trades_mine=int((a.notna() & w).sum()), trades_check=int((b.notna() & w).sum()),
                             usd_mine=round(float(a[w].sum())), usd_check=round(float(b[w].sum())),
                             within_10usd_pct=round(100 * ((a - b).abs()[both & w] <= 10).mean(), 1)))
    # overlap with ONR's book
    book = sum(np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_r7", f"ref_book_{x}.npy")).astype(float)
               for x in ("pyramid", "ib", "overnight"))
    bk = pd.Series(book, index=np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_r7", "session_iso.npy")))
    md = me.set_index("date")
    adr = pd.Series(D.adr, index=D.iso)
    for cid in ids.values():
        x = (md[cid] / (2 * adr.reindex(md.index))).dropna()
        cm = x.index.intersection(bk.index)
        rows.append(dict(pick=cid, period="corr with book", usd_mine=round(float(np.corrcoef(x[cm], bk[cm])[0, 1]), 3)))
    Cc = pd.DataFrame(rows)
    Cc.to_csv(os.path.join(out, "williams_check.csv"), index=False)
    pd.set_option("display.width", 200)
    print(Cc.to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
