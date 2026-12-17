#!/usr/bin/env python3
"""Round 58 (PREREG_R58.md): the funded 09:35 drive as a simple bracket instead of the pyramid.

usage: ONR_OD_K=0.05 python3 -I r58_bracket.py DATA_DIR OUT_DIR      (DATA_DIR: rebuild_1m.py's folder)
"""
import math
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r42_funded as R42  # noqa: E402
import startbig as SB  # noqa: E402

F8 = SB.F8
X = SB.PO.X
SLIP = R42.SLIP
TARGETS = (0.5, 0.7, 1.0)
MAIN = 0.7
G = {}


def walk(w, side, E0, sd, td):
    """the bracket walked bar by bar: stop first on a shared bar, target needs a tick through, else the last close"""
    stop, tgt = E0 - side * sd, E0 + side * td
    for j in range(len(w.o)):
        if (side == 1 and w.l[j] <= stop) or (side == -1 and w.h[j] >= stop):
            op = w.o[j]
            return (op if (side == 1 and op <= stop) or (side == -1 and op >= stop) else stop), j, "stop"
        if (side == 1 and w.h[j] >= tgt + E.TK) or (side == -1 and w.l[j] <= tgt - E.TK):
            return tgt, j, "target"
    return w.c[-1], len(w.o) - 1, "time"


def bracket_legs(S, legs, tgt, slip, check=False):
    out, n_chk = {}, 0
    for d, lg in legs.items():
        p = lg["pyr"]
        if p is None:
            continue
        r = S.S[d]
        A = r["adr"]
        side = p[2]
        Ev = r["od"]["E"] + side * slip
        w = r["od"]["w"]
        px, _ = E.bracket_exit(w, side, Ev, 0.35 * A, tgt * A, slip)
        if check:
            px2, j, why = walk(w, side, Ev, 0.35 * A, tgt * A)
            px2 = px2 - side * slip if why != "target" else px2
            assert abs(px - px2) < 1e-9, (d, px, px2)
            n_chk += 1
        _, j, why = walk(w, side, Ev, 0.35 * A, tgt * A)
        xk = 187 + j + 0.5 if why != "time" else 263.9
        out[d] = (p[0], "pyr", side, p[3], ((px - Ev) * side * E.PV - 1.0), xk)
    return out, n_chk


def sharpe(x):
    x = np.asarray(x, float)
    return float(x.mean() / x.std(ddof=1) * math.sqrt(252)) if len(x) > 20 else float("nan")


def _pjob(a):
    mode, k = a
    legs = X.G["legs"]
    rep = G["orig"] if mode == "pyramid" else G["br"][mode]
    for d, p in rep.items():
        legs[d]["pyr"] = p
    SB.PO.set_variant(SB.BASE)
    SB.G.update(size=25, cash=0.0)
    row = F8.run_big(("his order", k))
    row.update(mode=mode)
    return row


def main(dd, out):
    assert E.OD_K == 0.05
    os.makedirs(out, exist_ok=True)
    SB.PO.X.init(dd, SLIP)
    F8.PS._init("fut", dd)
    F8.FundedAccount = SB.PO.FA
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    SB.PO.G["slip"] = SLIP
    SB.PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    D, legs = X.G["D"], X.G["legs"]
    S = D.S
    G["orig"] = {d: lg["pyr"] for d, lg in legs.items() if lg["pyr"] is not None}
    G["br"] = {}
    L = ["Round 58: the funded drive as a simple bracket (stop 0.35 ADR, target T ADR, else 16:00) against the pyramid", ""]
    nchk = 0
    for t in TARGETS:
        G["br"][f"bracket {t}"], c = bracket_legs(S, legs, t, SLIP, check=True)
        nchk += c
    L.append(f"check: every simple-drive exit walked again bar by bar agrees with engine.bracket_exit ({nchk:,} trades)")
    adr = {int(d): a for d, a in zip(D.days.tolist(), D.adr)}
    L.append("Step 1, per trade at 1 MNQ (ADR units: average / Sharpe):")
    for lab, lo, hi in (("Nov 2018 - Nov 2022", "2018-11-01", "2022-11-30"), ("Dec 2022 - Nov 2026", "2022-12-01", "2026-11-20")):
        sel = [d for d in G["orig"] if lo <= str(np.datetime64(int(d), "D")) <= hi]
        parts = [f"pyramid {np.mean([G['orig'][d][4] / (2 * adr[d]) for d in sel]):+.3f} / "
                 f"{sharpe([G['orig'][d][4] / (2 * adr[d]) for d in sel]):+.2f}"]
        for t in TARGETS:
            v = [G["br"][f"bracket {t}"][d][4] / (2 * adr[d]) for d in sel]
            parts.append(f"bracket {t} {np.mean(v):+.3f} / {sharpe(v):+.2f}")
        L.append(f"  {lab} ({len(sel)} drives): " + "; ".join(parts))
    starts = F8.PS.starts(F8.PS._S["S"], F8.PS.FUT_FIRST, "2023-11", every=5)
    modes = ["pyramid"] + [f"bracket {t}" for t in TARGETS]
    with get_context("fork").Pool(4) as p:
        rows = p.map(_pjob, [(m, k) for m in modes for k in starts], chunksize=4)
    f = lambda R, c: np.array([float(r[c]) for r in R])  # noqa: E731
    key = lambda r: r["start"]  # noqa: E731
    base = sorted([r for r in rows if r["mode"] == "pyramid"], key=key)
    m0 = f(base, "made_36") - f(base, "own_36")
    br0 = 100 * np.mean(f(base, "broke_restarts") > 0)
    half = len(base) // 2 + 1
    L.append("")
    L.append(f"Step 2, your plan on the rebuilt data ({len(base)} starts): pyramid typical 3 years ${np.median(m0):,.0f}, broke {br0:.1f}%, "
             f"year 1 ${np.median(f(base, 'made_12') - f(base, 'own_12')):,.0f}")
    dec = None
    for t in TARGETS:
        R = sorted([r for r in rows if r["mode"] == f"bracket {t}"], key=key)
        m = f(R, "made_36") - f(R, "own_36")
        d = m - m0
        br = 100 * np.mean(f(R, "broke_restarts") > 0)
        h1, h2 = float(np.median(d[:half])), float(np.median(d[half:]))
        ok = (d > 0).sum() >= len(d) / 2 and np.median(d) >= 0 and br <= br0 + 0.5 and h1 >= 0 and h2 >= 0
        if t == MAIN:
            dec = ok
        L.append(f"  bracket {t}{' (decides)' if t == MAIN else ' (information)'}: typical ${np.median(m):,.0f}; more in "
                 f"{int((d > 0).sum())} of {len(d)}, median {np.median(d):+,.0f} (halves {h1:+,.0f} / {h2:+,.0f}); broke {br:.1f}%; "
                 f"year 1 ${np.median(f(R, 'made_12') - f(R, 'own_12')):,.0f}" + (f" -> {'PASSES' if ok else 'fails'}" if t == MAIN else ""))
    L.append("decision: " + ("the simple bracket (target 0.7 ADR) replaces the pyramid" if dec else
                             "the pyramid stays; the cost of the simple version is above"))
    txt = "\n".join(L) + "\n"
    open(os.path.join(out, "decision.txt"), "w").write(txt)
    print(txt, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:3])
