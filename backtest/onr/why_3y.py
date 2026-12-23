#!/usr/bin/env python3
"""Why a typical 3 years is $119,737 in the plan of Dec 22 2026 and no longer about $239,000: one change at a time, from the old calculation to
the new one, and then each change taken out of the new one. Information only.

usage: ONR_OD_K=0.05 python3 -I why_3y.py DATA_DIR R59_DATA_DIR OUT_DIR      (about a minute; writes why_3y.txt)

Every step uses r60_sim.py's business; its first and its last figures must be the published ones (rounds 58, 60, 61 and 63). The steps on the
histories are run again on 40 of them with the second version in plain Python (r62_check.py)."""
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_scale as R  # noqa: E402
import r60_sim as M  # noqa: E402
import r61_gold as G  # noqa: E402
import r62_check as C  # noqa: E402
import r62_order as O  # noqa: E402
import r63_thousand as T  # noqa: E402

OWN, FIRST, FREE = (7, 5, "own"), (7, 5, "payouts"), 1e18


def way(call, newlimits=True, funded=1.0, q=OWN, limit=FREE):
    """round 63's plan with or without Topstep's call-up, Topstep's 5 Combines a month, a funded account at the start, a limit on your own money"""
    x = T.plan(q, call, limit)
    x[4][5], x[4][14] = funded, 1.0 if limit < FREE else 0.0
    if not newlimits:
        ix = {n: i for i, n in enumerate(M.ALL)}
        for n in ("T50n", "T150n"):
            assert x[0][ix[n], M.PERMONTH] == 5
            x[0][ix[n], M.PERMONTH] = 1e9
    return x


#        text, sessions, histories (None: the 205 real starts), the plan, the published typical figure (None: new here)
STEPS = [("the old calculation: 205 real starts, old rules", "was", None, dict(call=False, newlimits=False, funded=0.0), 283950),
         ("today's contract size", "full", None, dict(call=False, newlimits=False, funded=0.0), 285831),
         ("Topstep's 5 Combines a month (since Dec 16)", "full", None, dict(call=False, funded=0.0), 226665),
         ("your funded account is there from the start", "full", None, dict(call=False), None),
         ("2,000 reshuffled histories, not one path", "full", "all", dict(call=False), None),
         ("Topstep's call-up after every $40,000", "full", "all", dict(call=True), 132570),
         ("at most $1,000 of your own money", "full", "all", dict(call=True, limit=1000.0), 119977),
         ("payouts first: the plan now", "full", "all", dict(call=True, q=FIRST, limit=1000.0), 119737)]
NOW = dict(call=True, q=FIRST, limit=1000.0)
WITHOUT = [("without the call-ups", "full", "all", dict(NOW, call=False), None),
           ("without the 5 Combines a month", "full", "all", dict(NOW, newlimits=False), None),
           ("without both", "full", "all", dict(NOW, call=False, newlimits=False), None),
           ("without a limit on your own money", "full", "all", dict(NOW, limit=FREE), 129789),
           ("on the 205 real starts", "full", None, NOW, None)]


def do(j):
    _, data, H, w, _ = j
    if H:
        return R._pocket((data, H, way(**w), 0, len(R._J[H]), None))
    r = R.real(R._J[data], way(**w), R._J["starts"])
    z = np.full((len(r), 40), np.nan)
    z[:, 0], z[:, 1], z[:, 2], z[:, 3], z[:, 39] = r[:, 2], r[:, 3], r[:, 4], r[:, 0], r[:, 8]
    return z


def again(a):
    """one history of one step, this simulator against the plain Python business"""
    w, i = a
    q, limit, D, rec = w.get("q", OWN), w.get("limit", FREE), R._J["full"], R._J["all"][i]
    X, LV, ST, FP, prm = way(**w)
    p = M.base_prm()
    for k, v in prm.items():
        p[k] = v
    r, tab, cnt = M.run_plan(D.tup(), X, rec, D.day, D.mon, 0, R.N36, LV, ST, FP, p, D.slip, D.comm, M.MONTH_DAYS, np.zeros(R.N36), np.full(16, -1.0))
    t, day, n = C.business(D, O.REF, rec, w["call"], limit, mixed=(q[0], q[0]), topstep_ladder=["T25", "T50n", "T150n"], open_at_most=q[1],
                           enough_at=0.0 if q[2] == "payouts" else 2000.0)
    return bool(np.allclose(tab[:, :4], t, atol=0.01, equal_nan=True) and (r[8] < 0 if day is None else r[8] == day) and cnt[:, 0].sum() == n)


def main(dd, gd, out):
    R._J["was"] = G.load(dd, gd, now=False)
    D = R._J["full"] = G.load(dd, gd)
    R._J["all"], R._J["starts"] = R.hist(D, "all", 2000, R.N36, 604), G.starts(D)
    pick = np.random.default_rng(65).choice(2000, 40, replace=False)
    two = [w for _, _, H, w, _ in STEPS + WITHOUT if H and w.get("newlimits", True)]
    with get_context("fork").Pool(4) as p:
        Z = p.map(do, STEPS + WITHOUT, chunksize=1)
        same = p.map(again, [(w, int(i)) for w in two for i in pick], chunksize=4)
    s = ["Why a typical 3 years is $119,737 in today's plan and no longer about $239,000 (after tax, your own money subtracted; loss = ends with less than was put in)", "",
         f"{'one change after another':50s}{'typical':>9s} {'change':>9s} {'average':>9s} {'loss':>6s} {'worst 10%':>9s} {'your own money: typical, most':>30s}"]
    last = None
    for k, ((nm, _, _, _, known), z) in enumerate(zip(STEPS + WITHOUT, Z)):
        f = T.figures(z)
        assert known is None or round(f["typical"]) == known, (nm, f["typical"])
        if k == len(STEPS):
            s += ["", "the plan now, with one thing taken out"]
            last = None
        s.append(f"{('+ ' if 0 < k < len(STEPS) else '') + nm:50s}{f['typical']:9,.0f} {'' if last is None else f'{f['typical'] - last:+,.0f}':>9s} {f['average']:9,.0f} {100 * f['loses']:5.1f}% "
                 f"{f['worst']:9,.0f} {f['own']:21,.0f} {z[:, 39].max():8,.0f}")
        last = f["typical"] if k < len(STEPS) else None
    s += ["", f"checked: every published figure comes out again; {len(two)} of the plans on 40 histories each against a second version in plain Python: {sum(not x for x in same)} of {len(same)} differ",
          "the old calculation gave $238,845 on your original MNQ file and gives $283,950 on the file rebuilt in December; the rebuilt one is the start here, because all the rest runs on it"]
    print("\n".join(s))
    open(os.path.join(out, "why_3y.txt"), "w").write("\n".join(s) + "\n")
    assert all(same)


if __name__ == "__main__":
    assert E.OD_K == 0.05
    main(*sys.argv[1:4])
