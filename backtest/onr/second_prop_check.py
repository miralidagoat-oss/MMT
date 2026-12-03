#!/usr/bin/env python3
"""Separate calculation for second_prop.py, and its overlap with ONR's book.

usage: python3 -I second_prop_check.py DATA_DIR OUT_DIR
Reruns round 7's own engine (research7.run on NQFUT_V.npz, 5-minute bars, its own sigma, bands and fills) for F3
(n21 m1.5 every30 gap1 flip) and F9 (monday rth stop0) and compares each session with second_prop_days.csv (1-minute
rebuild). Then: correlation of each with the book's three legs per session (results_r7/ref_book_*.npy, in ADR), how
often the book trades the same day, and how often F3's first side is the opposite of the book's RTH side (D.od_side).
Writes second_prop_check.csv.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import research7 as R7  # noqa: E402


def main(dd, out):
    D = R7.load(dd)
    P = R7.Inputs(D)
    cfg = {c["id"]: c for c in R7.configs()}
    me = pd.read_csv(os.path.join(out, "second_prop_days.csv"))
    rows = []
    iso = D.iso
    adr = D.adr
    book = sum(np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_r7", f"ref_book_{k}.npy")).astype(float)
               for k in ("pyramid", "ib", "overnight"))
    biso = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_r7", "session_iso.npy"))
    bk = pd.Series(book, index=biso)
    for fam, cid in (("F3", "F3|n21|m1.5|every30|gap1|exit_flip"), ("F9", "F9|monday|rth|stop0.0")):
        res = R7.run(P, cfg[cid])
        pts = R7.net_pts(res)
        r7 = pd.DataFrame(dict(date=iso, r7_usd=np.where(res["rt"] > 0, pts * 2.0, np.nan), r7_side=res["side"], adr=adr))
        m = me[["date", fam, fam + "_side"]].merge(r7, on="date", how="inner")
        m = m[(m.date >= "2019-12-01")]
        both = m[fam].notna() & m.r7_usd.notna()
        either = m[fam].notna() | m.r7_usd.notna()
        diff = (m[fam] - m.r7_usd)[both]
        x = m.set_index("date")
        rad = (x[fam] / (2.0 * x.adr)).dropna()
        common = rad.index.intersection(bk.index)
        bb = bk.loc[common]
        same_day = (bb != 0)
        sd = pd.Series(D.od_side, index=iso).reindex(common)
        fs = x[fam + "_side"].reindex(common)
        rows.append(dict(strategy=fam, sessions_traded_mine=int(m[fam].notna().sum()), sessions_traded_r7=int(m.r7_usd.notna().sum()),
                         traded_both=int(both.sum()), traded_one_only=int((either & ~both).sum()),
                         same_side_pct=round(100 * (m.loc[both, fam + "_side"] == m.loc[both, "r7_side"]).mean(), 1),
                         within_5usd_pct=round(100 * (diff.abs() <= 5).mean(), 1),
                         median_abs_diff_usd=round(float(diff.abs().median()), 2),
                         total_mine=round(float(m[fam].sum())), total_r7=round(float(m.r7_usd.sum())),
                         daily_corr_mine_r7=round(float(np.corrcoef(m.loc[both, fam], m.loc[both, "r7_usd"])[0, 1]), 3),
                         corr_with_book=round(float(np.corrcoef(rad.loc[common], bb)[0, 1]), 3),
                         book_trades_same_day_pct=round(100 * same_day.mean(), 1),
                         opposite_to_book_rth_side_pct=round(100 * ((sd != 0) & (fs != 0) & (sd != fs)).sum() / max(1, ((sd != 0) & (fs != 0)).sum()), 1),
                         corr_with_book_2023_26=round(float(np.corrcoef(rad.loc[common][common >= "2023-01-01"], bb[common >= "2023-01-01"])[0, 1]), 3)))
    C = pd.DataFrame(rows)
    C.to_csv(os.path.join(out, "second_prop_check.csv"), index=False)
    pd.set_option("display.width", 250)
    print(C.T.to_string())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
