#!/usr/bin/env python3
"""Round 21 (PREREG_R21.md): a better way to pass the evaluation.

usage: ONR_OD_K=0.05 python3 -I r21_evals.py screen MNQ_DIR NQ1719_DIR OUT_DIR [SLIP_TICKS]   (SLIP_TICKS default 0.75)
       ONR_OD_K=0.05 python3 -I r21_evals.py plan MNQ_DIR OUT_DIR SETTING [SLIP_TICKS]
       ONR_OD_K=0.05 python3 -I r21_evals.py rawcheck MNQ_DIR OUT_DIR SETTING [SLIP_TICKS]   (a lead's raw-bar check)
       SETTING: legs,drive,stop_cap,target_cap, e.g. drive,0.10,0.75,1.0

screen: the 54 settings (legs x the evaluation's drive threshold x bracket caps) on Lucid 25K evaluations (40% rule)
started on every session of half A, half B and the untouched NQ years; pass rate, throughput (passes per 100 sessions
of one slot, 20 chains), sessions to pass and to fail, share over within 5 sessions; rules 1 and 2; the pick's half-B
trades recomputed on the raw bars. Writes OUT_DIR/settings_slip{T}.csv and OUT_DIR/decision_slip{T}.txt.
plan: rule 3, your plan (startbig.py's ladder, 205 starts) with SETTING on Lucid's evaluations, and on every
evaluation for information (for a setting that is not rule 2's pick, all of it is information only). Writes
OUT_DIR/plan_{SETTING}_slip{T}.csv.gz and appends to OUT_DIR/decision_slip{T}.txt.
"""
import csv
import gzip
import io
import math
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import be_test as BT  # noqa: E402
import r7_accounts as X  # noqa: E402
import research4 as R4  # noqa: E402

LEGS = {"now": dict(legs=("on", "od")), "drive": dict(legs=("od",)), "ib": dict(legs=("on", "od"), ib_fallback=True)}
ODK = (0.05, 0.10, 0.15)
CAPS = ((1.0, 1.0), (0.75, 1.0), (0.53, 1.0), (1.0, 0.84), (0.75, 0.84), (0.53, 0.84))
SETTINGS = [(lg, ok, ks, kt) for lg in LEGS for ok in ODK for ks, kt in CAPS]
NOW = ("now", 0.05, 1.0, 1.0)
SPLIT = "2022-12-01"
G = {"ks": 1.0, "kt": 1.0}
ORIG_BRACKET = A.eval_bracket


def eval_bracket2(adr, cushion, best, pnl, cons, span, comm_aware=False, comm=1.0, size=25, k=1.0, R=None, dll=None):
    """account.eval_bracket with the stop cap and the target cap scaled separately (G["ks"], G["kt"]); k is ignored
    (round 21 never sets risk_k). With ks = kt = 1 it is the original, line for line."""
    R = A.RULES[size] if R is None else R
    m = R["mll"] / 1000.0
    sl = min(600.0 * m * G["ks"], cushion - 5.0 * m)
    if dll is not None:
        sl = min(sl, dll)
    need = max(R["target"], best / cons)
    tp = max(20.0 * m, min(R["target"] * cons * G["kt"], max(need - pnl, 0.0) + 15.0 * m))
    n = int(max(1.0, min(float(R["evalmax"]), math.floor((sl + tp) / (span * adr * A.PV) + 0.5))))
    if comm_aware:
        sl = sl - n * comm
    return n, sl / (n * A.PV), tp / (n * A.PV)


class EvalR21(A.EvalAccount):
    """EvalAccount carrying its own bracket caps (set before each step, so accounts with other caps can run side by
    side, as in the plan)."""

    def __init__(self, *a, ks=1.0, kt=1.0, **kw):
        super().__init__(*a, **kw)
        self.ks, self.kt = ks, kt

    def step(self, d):
        G["ks"], G["kt"], G["cur_d"] = self.ks, self.kt, int(d)
        return super().step(d)


def ekw(setting, slip):
    lg, ok, ks, kt = setting
    return dict(R4.E_KW, size=25, slip=slip, od_k=ok, ks=ks, kt=kt, **LEGS[lg])


def run_one(S, k0, kw):
    acct = EvalR21(S, **kw)
    for k in range(k0, len(S.days)):
        res = acct.step(S.days[k])
        if res == "dead":
            return "fail", k - 1, k - k0
        if res is not None:
            return res, k, k - k0 + 1
    return "open", len(S.days) - 1, len(S.days) - k0


def period_ks(S, period):
    days = [str(np.datetime64(int(d), "D")) for d in S.days]
    k0 = G[period + "_k0"]
    if period == "A":
        return [k for k in range(k0, len(days)) if days[k] < SPLIT]
    if period == "B":
        return [k for k in range(k0, len(days)) if days[k] >= SPLIT]
    return list(range(k0, len(days)))


def job(a):
    period, si, slip = a
    S = G[period + "_S"]
    setting = SETTINGS[si]
    kw = ekw(setting, slip)
    ks_ = period_ks(S, period)
    res = {k: run_one(S, k, kw) for k in ks_}
    if setting == NOW:                         # parity: the original account.run_eval with the original bracket
        A.eval_bracket = ORIG_BRACKET
        for k in ks_:
            r = A.run_eval(S, k, **dict(R4.E_KW, size=25, slip=slip))
            assert (r["result"], r["k_end"]) == res[k][:2], (period, k, r, res[k])
        A.eval_bracket = eval_bracket2
    fin = {k: v for k, v in res.items() if v[0] != "open"}
    passed = [v for v in fin.values() if v[0] == "pass"]
    failed = [v for v in fin.values() if v[0] == "fail"]
    tp = ts = 0
    for off in range(20):
        s = ks_[0] + off
        start = s
        last_end = None
        p = 0
        while s in res and res[s][0] != "open":
            p += res[s][0] == "pass"
            last_end = res[s][1]
            s = res[s][1] + 1
        if last_end is not None:
            tp += p
            ts += last_end - start + 1
    return dict(period=period, legs=setting[0], drive=setting[1], stop_cap=setting[2], target_cap=setting[3],
                started=len(fin), passed=len(passed), pass_pct=round(100 * len(passed) / len(fin), 2),
                chain_passes=tp, chain_sessions=ts, throughput=round(100 * tp / ts, 3),
                sessions_to_pass=float(np.median([v[2] for v in passed])),
                sessions_to_fail=float(np.median([v[2] for v in failed])),
                over_within_5_pct=round(100 * np.mean([v[2] <= 5 for v in fin.values()]), 1))


def pr(r):
    return 100.0 * r["passed"] / r["started"]          # exact pass rate (decisions use exact ratios, not the rounded ones)


def th(r):
    return 100.0 * r["chain_passes"] / r["chain_sessions"]


def cap_check(S):
    """The bracket of a fresh Lucid 25K evaluation on the file's last session, per cap pair: the $ stop and target
    against the caps written out (stop 600 x stop cap, inside the cushion less $5; target 500 x target cap, inside the
    $1,265 still needed; contracts by the formula), commission inside the stop."""
    d = S.days[-1]
    adr = S.S[d]["adr"]
    lines = []
    for ks, kt in CAPS:
        G["ks"], G["kt"] = ks, kt
        n, sd, td = eval_bracket2(adr, 1000.0, 0.0, 0.0, 0.4, 1.0, True, 1.0, 25, 1.0)
        want_sl, want_tp = min(600.0 * ks, 995.0), min(500.0 * kt, 1265.0)
        want_n = max(1, min(20, int(math.floor((want_sl + want_tp) / (adr * 2.0) + 0.5))))
        assert n == want_n and abs(td * n * 2.0 - want_tp) < 1e-9 and abs(sd * n * 2.0 - (want_sl - n * 1.0)) < 1e-9
        lines.append(f"caps ({ks:g}, {kt:g}), a fresh Lucid 25K evaluation on {np.datetime64(int(d), 'D')} (ADR {adr:.1f} points): "
                     f"{n} MNQ, stop {sd:.2f} points (${sd * n * 2.0 + n:.2f} with the ${n:.0f} commission), "
                     f"target {td:.2f} points (${td * n * 2.0:.2f})")
    G["ks"], G["kt"] = 1.0, 1.0
    return lines


def lucid25_by_hand(day_pnl, traded, n_sessions):
    """Lucid 25K (40% rule) written out separately: before a session, the floor is the peak less $1,000 until the peak
    reaches $1,100, then $100 for good; under $50 above it the evaluation is abandoned (ends the session before). After
    a session: at or under the floor it fails; at $1,250 and 2.5 x its best traded day it passes."""
    pnl = peak = best = 0.0
    for j in range(n_sessions):
        floor = 100.0 if peak >= 1100.0 else peak - 1000.0
        if pnl - floor < 50.0:
            return "fail", j - 1
        pnl += day_pnl.get(j, 0.0)
        if j in traded:
            best = max(best, day_pnl[j])
        if pnl <= floor:
            return "fail", j
        peak = max(peak, pnl)
        if pnl >= max(1250.0, best / 0.4):
            return "pass", j
    return "open", n_sessions - 1


def raw_check(fd, setting, slip):
    """The setting's evaluation trades of half B recomputed on the raw bars (mae_test.ref_eval_exit, round 12's reader of
    the raw 5-minute bars by timestamp), and every half-B evaluation's result re-derived from those raw-bar trades with
    Lucid's rules written out separately."""
    import mae_test as M
    M.init(fd)
    S = M.G["S"]
    orig = M.G["orig_bx"]
    log, last = [], {}

    def bracket_logged(*a, **kw):
        last["b"] = eval_bracket2(*a, **kw)
        return last["b"]

    def exit_logged(w, side, E0, sd, td, slip=0.0):
        px, why = orig(w, side, E0, sd, td, slip)
        n, sd0, td0 = last["b"]
        assert sd0 == sd and td0 == td
        log.append((M.G["win"].get(id(w)), G["cur_d"], side, E0, sd, td, slip, px, n))
        return px, why
    A.eval_bracket, A.bracket_exit = bracket_logged, exit_logged
    k0 = BT.live_mask(M.G["D"])[1]
    days = [str(np.datetime64(int(d), "D")) for d in S.days]
    pos = {int(d): k for k, d in enumerate(S.days)}
    kw = ekw(setting, slip)
    n_tr = n_ib = n_ev = 0
    for k in [k for k in range(k0, len(S.days)) if days[k] >= SPLIT]:
        del log[:]
        res, k_end, _ = run_one(S, k, kw)
        day_pnl, traded = {}, set()
        for key, d, side, E0, sd, td, sl, px, n in log:
            j = pos[d] - k
            if key is None:                  # the IB fallback's window is built on the fly: not on ref_eval_exit's list
                n_ib += 1
                pxr = px
            else:
                lg, d2 = key
                assert d2 == d
                r = M.ref_eval_exit(d, lg, side, sd, td, sl)
                assert abs(r[0] - E0) < 1e-9 and abs(r[1] - px) < 1e-9, (days[k], lg, r, E0, px)
                pxr = r[1]
                n_tr += 1
            assert j not in traded
            day_pnl[j] = (pxr - E0) * side * n * 2.0 - n * 1.0
            traded.add(j)
        hand = lucid25_by_hand(day_pnl, traded, len(S.days) - k)
        assert hand == (res, k_end - k), (days[k], hand, res, k_end - k)
        n_ev += 1
    A.eval_bracket, A.bracket_exit = eval_bracket2, orig
    return (f"raw bars: the setting's {n_tr} evaluation trades in the {n_ev} evaluations started in half B recomputed on the raw "
            f"bars agree (entry and exit); every one of the {n_ev} results re-derived from those trades with Lucid's rules "
            f"written out separately agrees" + (f"; {n_ib} IB-fallback trades are not on the raw-bar list" if n_ib else ""))


def screen(fd, fd_nq, out, slip_ticks):
    slip = 0.25 * slip_ticks
    A.eval_bracket = eval_bracket2
    for period, dd in (("A", fd), ("B", fd), ("NQ", fd_nq)):
        D = X.R7.load(dd)
        G[period + "_S"], G[period + "_k0"] = D.S, BT.live_mask(D)[1]
    with get_context("fork").Pool(4) as p:
        rows = p.map(job, [(per, si, slip) for per in ("A", "B", "NQ") for si in range(len(SETTINGS))], chunksize=2)
    tag = f"{slip_ticks:g}"
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, f"settings_slip{tag}.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    lines = ["check: as-now equals account.run_eval on every start of half A, half B and the NQ years"] + cap_check(G["B_S"])
    key = lambda r: (r["legs"], r["drive"], r["stop_cap"], r["target_cap"])  # noqa: E731
    by = {(r["period"],) + key(r): r for r in rows}
    now = {per: by[(per,) + NOW] for per in ("A", "B", "NQ")}
    for per in ("A", "B", "NQ"):
        r = now[per]
        lines.append(f"as now, {per}: {r['passed']} of {r['started']} passed ({r['pass_pct']}%), throughput {r['throughput']}, "
                     f"sessions to pass {r['sessions_to_pass']:g} / fail {r['sessions_to_fail']:g}, over within 5 sessions "
                     f"{r['over_within_5_pct']}%")
    cand = [r for r in rows if r["period"] == "A" and key(r) != NOW and th(r) >= th(now["A"]) and pr(r) >= pr(now["A"]) + 2.0]
    lines.append(f"rule 1 (half A): {len(cand)} of {len(SETTINGS) - 1} settings keep the throughput and pass 2+ points more")
    top = sorted([r for r in rows if r["period"] == "A"], key=lambda r: (-pr(r), -th(r)))[:8]
    for r in top:
        lines.append(f"  half A top by pass rate: {key(r)} {r['pass_pct']}% throughput {r['throughput']} (B: "
                     f"{by[('B',) + key(r)]['pass_pct']}% / {by[('B',) + key(r)]['throughput']}; NQ: {by[('NQ',) + key(r)]['pass_pct']}% / "
                     f"{by[('NQ',) + key(r)]['throughput']})")
    top_t = sorted([r for r in rows if r["period"] == "A"], key=lambda r: -th(r))[:5]
    for r in top_t:
        lines.append(f"  half A top by throughput: {key(r)} {r['pass_pct']}% throughput {r['throughput']}")
    pick = None
    if cand:
        best = sorted(cand, key=lambda r: (-pr(r), -th(r)))[0]
        pick = key(best)
        ok = True
        for per in ("B", "NQ"):
            r = by[(per,) + pick]
            c1 = pr(r) >= pr(now[per]) + 2.0
            c2 = th(r) >= 0.95 * th(now[per])
            ok &= c1 and c2
            lines.append(f"rule 2, {per}: the pick {pick} passed {r['pass_pct']}% against {now[per]['pass_pct']}% "
                         f"({'holds' if c1 else 'fails'}), throughput {r['throughput']} against {now[per]['throughput']} "
                         f"({'holds' if c2 else 'fails'})")
        lines.append("rules 1-2: " + ("the pick goes to the plan (rule 3)" if ok else "the pick fails confirmation: no change"))
        lines.append(raw_check(fd, pick, slip))
    else:
        lines.append("rule 1 fails: no setting qualifies on half A; the round ends with no better evaluation found")
    open(os.path.join(out, f"decision_slip{tag}.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


# ------------------------------------------------------------------------------------------------ rule 3: the plan
def plan(fd, out, setting, slip_ticks):
    import startbig as SB
    F8 = SB.F8
    slip = 0.25 * slip_ticks
    A.eval_bracket = eval_bracket2
    F8.EvalAccount = EvalR21
    SB.PO.X.init(fd, slip)
    F8.PS._init("fut", fd)
    F8.FundedAccount = SB.PO.FA
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    SB.PO.G["slip"] = slip
    SB.PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    S = F8.PS._S["S"]
    ks = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)
    lg, ok, kst, ktt = setting
    extra = dict(od_k=ok, ks=kst, kt=ktt, **LEGS[lg])
    lucid = ("L25f", "L50a", "L50f", "L150f")
    G.update(plan_extra=extra, plan_lucid=lucid)

    def pjob(a):
        mode, k = a
        SB.PO.set_variant(SB.BASE)
        for c in SB.PO.FUNDED:
            if mode == "now":
                continue
            if mode == "every" or c in lucid:
                F8.CFG[c]["ek"] = dict(F8.CFG[c]["ek"], **extra)
        SB.G.update(size=25, cash=0.0)
        row = F8.run_big(("his order", k))
        row.update(way="ladder (your plan now)", start_size=25, start_cash=0.0, variant=SB.BASE, mode=mode)
        return row
    G["pjob"] = pjob
    with get_context("fork").Pool(4) as p:
        rows = p.map(_pjob, [(m, k) for m in ("now", "lucid", "every") for k in ks], chunksize=4)
    tag = f"{slip_ticks:g}"
    here = os.path.dirname(os.path.abspath(__file__))
    ref = {r["start"]: r for r in csv.DictReader(gzip.open(os.path.join(
        here, "results_mnq_dec2", "results_startbig", f"runs_slip{tag}.csv.gz"), "rt")) if r["way"] == "ladder (your plan now)"}
    bad = 0
    for r in rows:
        if r["mode"] != "now":
            continue
        for c, vb in ref[r["start"]].items():
            va = r.get(c, "")
            if not ((str(va) == vb) or (vb != "" and va != "" and abs(float(va) - float(vb)) < 1e-6)):
                bad += 1
    assert bad == 0, f"{bad} cells differ from startbig.py"
    dec = os.path.join(out, f"decision_slip{tag}.txt")
    info = not (os.path.exists(dec) and "the pick goes to the plan (rule 3)" in open(dec).read() and str(setting) in open(dec).read())
    lines = [f"plan, setting {setting}" + (" (for information only: rules 1-2 found no pick, so rule 3 decides nothing)" if info else " (rule 3)"),
             "check: the plan as now (205 runs) equals startbig.py's ladder in every column"]
    base = {r["start"]: float(r["made_36"]) - float(r["own_36"]) for r in rows if r["mode"] == "now"}
    bro0 = 100 * np.mean([r["broke_restarts"] > 0 for r in rows if r["mode"] == "now"])
    y1_0 = np.median([float(r["made_12"]) - float(r["own_12"]) for r in rows if r["mode"] == "now"])
    fp0 = np.median([float(r["first_payout_month"]) for r in rows if r["mode"] == "now"])
    for mode in ("lucid", "every"):
        R = [r for r in rows if r["mode"] == mode]
        m3 = np.array([float(r["made_36"]) - float(r["own_36"]) for r in R])
        d = m3 - np.array([base[r["start"]] for r in R])
        bro = 100 * np.mean([r["broke_restarts"] > 0 for r in R])
        verdict = ""
        if mode == "lucid":
            ok3 = (d > 0).mean() >= 0.5 and np.median(d) >= 0 and bro <= bro0 + 0.5
            verdict = (" -> rule 3's test would " + ("hold" if ok3 else "fail")) if info else (" -> rule 3 " + ("holds" if ok3 else "fails"))
        y1 = np.median([float(r["made_12"]) - float(r["own_12"]) for r in R])
        fp = np.median([float(r["first_payout_month"]) for r in R])
        lines.append(f"plan with the setting on {'Lucid evaluations' if mode == 'lucid' else 'every evaluation'}: 3 years typical "
                     f"${np.median(m3):,.0f} (as now ${np.median(list(base.values())):,.0f}); more in {int((d > 0).sum())} of {len(d)}, "
                     f"median difference {np.median(d):+,.0f}, average {d.mean():+,.0f}; broke {bro:.1f}% (as now {bro0:.1f}%); "
                     f"year 1 typical ${y1:,.0f} (as now ${y1_0:,.0f}); first payout month {fp:.1f} (as now {fp0:.1f}){verdict}")
    os.makedirs(out, exist_ok=True)
    cols = list(rows[0])
    for r in rows:
        cols += [c for c in r if c not in cols]
    name = f"plan_{lg}_{ok:g}_{kst:g}_{ktt:g}_slip{tag}.csv.gz"
    with gzip.GzipFile(os.path.join(out, name), "wb", mtime=0) as gz:
        tx = io.TextIOWrapper(gz, newline="")
        w = csv.DictWriter(tx, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        tx.flush()
        tx.detach()
    with open(dec, "a") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


def _pjob(a):
    return G["pjob"](a)


def rawcheck(fd, out, setting, slip_ticks):
    """The raw-bar and by-hand checks for a lead (a setting that is not a pick), appended to the decision file."""
    A.eval_bracket = eval_bracket2
    line = f"lead {setting}: " + raw_check(fd, setting, 0.25 * slip_ticks)
    with open(os.path.join(out, f"decision_slip{slip_ticks:g}.txt"), "a") as fh:
        fh.write(line + "\n")
    print(line, flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "screen":
        screen(sys.argv[2], sys.argv[3], sys.argv[4], float(sys.argv[5]) if len(sys.argv) > 5 else 0.75)
    elif sys.argv[1] == "rawcheck":
        lg, ok, ks, kt = sys.argv[4].split(",")
        rawcheck(sys.argv[2], sys.argv[3], (lg, float(ok), float(ks), float(kt)), float(sys.argv[5]) if len(sys.argv) > 5 else 0.75)
    else:
        lg, ok, ks, kt = sys.argv[4].split(",")
        plan(sys.argv[2], sys.argv[3], (lg, float(ok), float(ks), float(kt)), float(sys.argv[5]) if len(sys.argv) > 5 else 0.75)
