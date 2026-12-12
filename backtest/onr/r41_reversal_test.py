#!/usr/bin/env python3
"""Round 41 (PREREG_R41.md): the next-day reversal on crude and the Nasdaq, tested once on Jan 2019 - Nov 2026.

usage: python3 -I r41_reversal_test.py NQ_CFD_DIR GOLD_CRUDE_DIR NQ1619_DIR MNQ_DIR OUT_DIR
Rule: a day-session move of at least 0.75 x ADR is faded at the next day session's open, held to 16:40.
Also writes, for information, the same rule on 2011-18 (where it was found) and with 2 ticks a fill.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r40_engine as EN  # noqa: E402
import r40_hunt as H  # noqa: E402


def run(M, slip_ticks=1.0, log_n=0):
    n = M.n
    pv = np.maximum(M.prev, 0)
    mv = M.pc - M.dopen[pv]
    side = -np.sign(mv).astype(np.int64)
    good = M.ok & (M.prev >= 0) & np.isfinite(mv) & (np.abs(mv) >= 0.75 * M.adr) & (side != 0)
    et = np.where(good, 0, -1).astype(np.int64)
    ja = np.full(n, M.d0, np.int64)
    jb = ja + 60
    jx = np.full(n, H.NM, np.int64)
    z = np.full(n, np.nan)
    log = np.zeros((log_n, EN.LOGW)) if log_n else H.EMPTY_LOG
    pts, ntr, k = EN.k_single(M.O, M.H, M.L, M.C, M.ok, et, side, ja, jb, z, z, 0, z, z, z, 0.0, jx,
                              slip_ticks * M.tick, M.tick, log)
    return pts, ntr, log, k, side, good


def by_hand(M):
    """The same rule written again in plain Python, every session: the trades' points."""
    out = np.zeros(M.n)
    for i in range(M.n):
        p = M.prev[i]
        if not M.ok[i] or p < 0:
            continue
        mv = M.pc[i] - M.dopen[p]
        if not math.isfinite(mv) or mv == 0 or abs(mv) < 0.75 * M.adr[i]:
            continue
        s = -1 if mv > 0 else 1
        bars = [j for j in range(H.NM) if not math.isnan(M.O[i, j])]
        e = [j for j in bars if M.d0 <= j < M.d0 + 60]
        if not e:
            continue
        E = M.O[i, e[0]] + s * M.tick
        last = [j for j in bars if j >= e[0]][-1]
        out[i] = (M.C[i, last] - s * M.tick - E) * s
    return out


def main(dcfd, dgc, dnq, dmnq, out):
    os.makedirs(out, exist_ok=True)
    MK = H.load_all(dcfd, dgc, dnq, dmnq, markets=("NQ", "CL"))
    lines = []
    for nm in ("CL", "NQ"):
        M = MK[nm]
        pts, ntr, log, k, _, _ = run(M, log_n=100000)
        assert np.allclose(pts, by_hand(M), atol=1e-9), nm
        n_chk = EN.check_log(M, log, k, M.tick)
        lines.append(f"check ({nm}): the rule written again in plain Python equals the kernel on every session; {n_chk} "
                     f"trades re-walked")
        for lab, per in (("2011-18 (where it was found)", H.DES), ("2019-26 TEST", H.TST)):
            usd, unit = H.per_session(M, pts, ntr)
            m = H.period_mask(M, per)
            yrs = sorted(set(M.year[m]))
            byy = {int(y): float(usd[m & (M.year == y)].sum()) for y in yrs}
            pos = sum(v > 0 for v in byy.values())
            p2, n2, _, _, _, _ = run(M, slip_ticks=2.0)
            u2 = H.per_session(M, p2, n2)[1]
            t = H.tstat(unit[m])
            tr = int(ntr[m].sum())
            ok = t >= 2.0 and pos >= 5 and u2[m].mean() > 0 and tr >= 100
            lines.append(f"{nm} {lab}: t {t:+.2f}, {tr} trades, ${usd[m].sum():,.0f} at 1 micro (${usd[m].sum() / max(tr, 1):.2f} "
                         f"a trade), years positive {pos}/{len(byy)}, at 2 ticks {u2[m].mean():+.4f} ADR a session"
                         + (f" -> {'PASSES' if ok else 'fails'}" if per == H.TST else "")
                         + "; by year: " + ", ".join(f"{y} ${v:,.0f}" for y, v in byy.items()))
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:6])
