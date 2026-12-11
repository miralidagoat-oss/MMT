#!/usr/bin/env python3
"""Round 28 (PREREG_R28.md): Flex with the 50% add-on at 25K and 50K, in the race and in your plan.

usage: ONR_OD_K=0.05 python3 -I r28_addon.py MNQ_DIR NQ1719_DIR OUT_DIR
"""
import csv
import gzip
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import be_test as BT  # noqa: E402
import r24_orb as R24  # noqa: E402
import r7_accounts as X  # noqa: E402
import startbig as SB  # noqa: E402

F8 = SB.F8
PAIRS = (("L25a", "L25f"), ("L50a", "L50f"))
G = R24.G


def job(a):
    period, c = a
    S = G[period + "_S"]
    ks_ = R24.period_ks(S, period)
    res = {}
    for k in ks_:
        r = A.run_eval(S, k, **R24.ek_of(c))
        res[k] = (r["result"], r["k_end"], r["days"])
    fin = [v for v in res.values() if v[0] != "open"]
    pas = [v[2] for v in fin if v[0] == "pass"]
    fai = [v[2] for v in fin if v[0] == "fail"]
    tp = ts = 0
    for off in range(20):
        s = start = ks_[0] + off
        last, p = None, 0
        while s in res and res[s][0] != "open":
            p += res[s][0] == "pass"
            last = res[s][1]
            s = res[s][1] + 1
        if last is not None:
            tp, ts = tp + p, ts + last - start + 1
    return dict(period=period, config=c, started=len(fin), passed=len(pas), pass_pct=round(100 * len(pas) / len(fin), 2),
                chain_passes=tp, chain_sessions=ts, throughput=round(100 * tp / ts, 3),
                sessions_to_pass=float(np.median(pas)), sessions_to_fail=float(np.median(fai)),
                over_within_5_pct=round(100 * np.mean([v[2] <= 5 for v in fin]), 1))


def _pjob(a):
    mode, k = a
    SB.PO.set_variant(SB.BASE)
    F8.CFG["L25a"]["ek"] = dict(G["base_ek_L25a"], slip=R24.SLIP)       # same slippage as the others
    F8.CFG["L25a"]["fk"] = dict(F8.CFG["L25f"]["fk"])                   # the same Flex funded account as L25f
    F8.FL.LUCID[25] = "L25a" if mode in ("A add-on 25K", "B add-on 25K and 50K") else "L25f"
    if mode == "B add-on 25K and 50K":
        F8.FL.LUCID[50] = "L50a"
    SB.G.update(size=25, cash=0.0)
    row = F8.run_big(("his order", k))
    row.update(way="ladder (your plan now)", start_size=25, start_cash=0.0, variant=SB.BASE, mode=mode)
    return row


def plan(fd):
    SB.PO.X.init(fd, R24.SLIP)
    F8.PS._init("fut", fd)
    F8.FundedAccount = SB.PO.FA
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f", "L25a")
    SB.PO.G["slip"] = R24.SLIP
    SB.PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    G["base_ek_L25a"] = dict(F8.CFG["L25a"]["ek"])   # not in plan_orb's FUNDED list: set per job in _pjob
    S = F8.PS._S["S"]
    starts = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)
    modes = ("now", "A add-on 25K", "B add-on 25K and 50K")
    with get_context("fork").Pool(4) as p:
        rows = p.map(_pjob, [(m, k) for m in modes for k in starts], chunksize=4)
    here = os.path.dirname(os.path.abspath(__file__))
    ref = {r["start"]: r for r in csv.DictReader(gzip.open(os.path.join(
        here, "results_mnq_dec2", "results_startbig", "runs_slip0.75.csv.gz"), "rt")) if r["way"] == "ladder (your plan now)"}
    bad = sum(1 for r in rows if r["mode"] == "now" for c, vb in ref[r["start"]].items()
              if not ((str(r.get(c, "")) == vb) or (vb != "" and r.get(c, "") != "" and abs(float(r[c]) - float(vb)) < 1e-6)))
    assert bad == 0, f"{bad} cells differ from startbig.py"
    f = lambda R, c: np.array([float(r[c]) for r in R])  # noqa: E731
    R = {m: sorted([r for r in rows if r["mode"] == m], key=lambda r: r["start"]) for m in modes}
    made = {m: f(R[m], "made_36") - f(R[m], "own_36") for m in modes}
    broke = {m: 100 * np.mean(f(R[m], "broke_restarts") > 0) for m in modes}
    out = ["plan: check: the plan as now equals startbig.py's ladder in every column"]
    for m in modes[1:]:
        d = made[m] - made["now"]
        ok = (d > 0).mean() >= 0.5 and np.median(d) >= 0 and broke[m] <= broke["now"] + 0.5
        out.append(f"  {m}: 3 years typical ${np.median(made[m]):,.0f} (now ${np.median(made['now']):,.0f}); more in "
                   f"{int((d > 0).sum())} of 205, median {np.median(d):+,.0f}, average {d.mean():+,.0f}; broke {broke[m]:.1f}% "
                   f"(now {broke['now']:.1f}%); year 1 ${np.median(f(R[m], 'made_12') - f(R[m], 'own_12')):,.0f} (now "
                   f"${np.median(f(R['now'], 'made_12') - f(R['now'], 'own_12')):,.0f}) -> rule 3 test {'holds' if ok else 'fails'}")
    return out


def main(fd, fd_nq, out):
    os.makedirs(out, exist_ok=True)
    for period, dd in (("A", fd), ("NQ", fd_nq)):
        D = X.R7.load(dd)
        G[period + "_S"], G[period + "_k0"] = D.S, BT.live_mask(D)[1]
    G["B_S"], G["B_k0"] = G["A_S"], G["A_k0"]
    with get_context("fork").Pool(4) as p:
        rows = p.map(job, [(per, c) for per in ("A", "B", "NQ") for pair in PAIRS for c in pair])
    with open(os.path.join(out, "candidates.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    by = {(r["period"], r["config"]): r for r in rows}
    pr, th = R24.pr, R24.th
    lines = ["race: both configs are account.EvalAccount itself (account.run_eval with each config's settings)"]
    confirmed = []
    for cand, base in PAIRS:
        ok_all = True
        for per in ("A", "B", "NQ"):
            r, b = by[(per, cand)], by[(per, base)]
            sc = (th(r) / th(b)) * (pr(r) / pr(b))
            need_th = 1.0 if per == "A" else 0.95
            ok = pr(r) >= pr(b) - 0.5 and th(r) >= need_th * th(b) and sc >= 1.05
            ok_all &= ok
            lines.append(f"{cand} vs {base}, {per}: {pr(r):.2f}% / {th(r):.3f} against {pr(b):.2f}% / {th(b):.3f}; score {sc:.3f}; "
                         f"sessions to pass {r['sessions_to_pass']:g} vs {b['sessions_to_pass']:g} -> {'holds' if ok else 'fails'}")
            if per == "A" and not ok:
                break
        lines.append(f"  {cand}: " + ("confirmed" if ok_all else "not confirmed"))
        if ok_all:
            confirmed.append(cand)
    lines += plan(fd)
    lines.append("confirmed in the race: " + (", ".join(confirmed) if confirmed else "none"))
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
