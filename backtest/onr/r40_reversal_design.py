#!/usr/bin/env python3
"""Round 40 follow-up, design years (2011-18) only: the next-day reversal after a big day (a day move of at least q x
ADR faded from 18:05 or the next day open to the day close or 16:40), on all 11 markets and pooled. Information for
whether it earns a test on 2019-26; it did not (pooled t at most +1.14).

usage: python3 -I r40_reversal_design.py SCRATCH_DIR   (holds data_cfd, data_r5f, data_nq1619, data_orig, data_r40_fx)
"""
# Design years (2011-2018) only: the next-day reversal after a big day, variants, per market and pooled.
import sys, math
import numpy as np
sys.path.insert(0, "/home/user/MMT/backtest/onr")
import r40_hunt as H, r40_engine as EN
SP = sys.argv[1]
MK = H.load_all(f"{SP}/data_cfd", f"{SP}/data_r5f", f"{SP}/data_nq1619", f"{SP}/data_orig", f"{SP}/data_r40_fx", markets=H.MKTS + H.MKTS2)
def run(M, q, entry, exit_):
    n = M.n
    pv = np.maximum(M.prev, 0)
    mv = M.pc - M.dopen[pv]
    side = -np.sign(mv).astype(np.int64)
    good = M.ok & (M.prev >= 0) & np.isfinite(mv) & (np.abs(mv) >= q * M.adr) & (side != 0)
    et = np.where(good, 0, -1).astype(np.int64)
    ja = np.full(n, 5 if entry == "18:05" else M.d0, np.int64)
    jb = ja + 60
    jx = np.full(n, H.NM if exit_ == "16:40" else M.d1, np.int64)
    z = np.full(n, np.nan)
    pts, ntr, _ = EN.k_single(M.O, M.H, M.L, M.C, M.ok, et, side, ja, jb, z, z, 0, z, z, z, 0.0, jx, M.tick, M.tick, H.EMPTY_LOG)
    usd, unit = H.per_session(M, pts, ntr)
    m = H.period_mask(M, H.DES)
    return unit, m, int(ntr[m].sum())
rows = {}
for q in (0.25, 0.5, 0.75):
    for entry in ("18:05", "day open"):
        for exit_ in ("day close", "16:40"):
            ts, pooled = [], {}
            for nm, M in MK.items():
                unit, m, tr = run(M, q, entry, exit_)
                ts.append(f"{nm} {H.tstat(unit[m]):+.1f}")
                for d, u in zip(M.days[m], unit[m]):
                    pooled[int(d)] = pooled.get(int(d), 0.0) + u
            pt = H.tstat(np.array(list(pooled.values())))
            print(f"q {q} entry {entry:8s} exit {exit_:9s} pooled t {pt:+.2f} | " + " ".join(ts), flush=True)
