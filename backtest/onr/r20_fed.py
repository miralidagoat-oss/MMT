#!/usr/bin/env python3
"""Round 20 (PREREG_R20.md): skip the day trades on FOMC statement days ("Fed skip").

usage: ONR_OD_K=0.05 python3 -I r20_fed.py mnq FUT_DATA_DIR OUT_DIR [all | trades,evals,accounts,plan (any of them)]
       ONR_OD_K=0.05 python3 -I r20_fed.py nq1719 NQ_DATA_DIR OUT_DIR [all | trades,evals,pools (any of them)]
       ONR_OD_K=0.10 python3 -I r20_fed.py nq1719 NQ_DATA_DIR - parity    # the pools' parity with results_nq1719
       python3 -I r20_fed.py decide OUT_DIR
  FUT_DATA_DIR: your MNQ file with the S&P 500 futures input (NQFUT.npz, NQFUT_V.npz, SPXUSD.npz; README, "Your original
  MNQ file"). NQ_DATA_DIR: your NQ futures export, Jan 2017 - Jun 2019, as nq1719.py reads it.

The rule: on an FOMC statement day (fomc_dates.txt, fomc_dates_2017_2018.txt) an evaluation takes no 09:35 drive trade
and a funded account no pyramid, IB or ORB trade; the overnight trade into the day (out at 09:30) and everything else
are unchanged. How it is applied, with the published code untouched:
  - evaluations: the drive's side is 0 on an FOMC day. An evaluation asks for it with its k (S.od_side(d, od_k)); the
    funded classes never ask with a k, so they are left as built (levers.py's pattern);
  - funded accounts: r7_accounts.precompute's legs with no pyramid, IB or ORB on an FOMC day (Funded7 reads them).
Writes OUT_DIR/mnq/ (trades.csv, fed_trades.csv, evals.csv, accounts.csv, plan_runs.csv, plan_summary.csv),
OUT_DIR/nq1719/ (trades.csv, fed_trades.csv, evals.csv, pools.csv) and OUT_DIR/decision.txt.
Checks (asserted before anything is written): the FOMC lists (55 statement days in the MNQ file's sessions, 20 in
Jan 2017 - Jun 2019, each a weekday with a regular session); with the skip off, the evaluation trades equal
mae_test.eval_series's, the Topstep 50K Combines from every session pass 664 of 1,786, the Topstep 5+5 run ends at
$601,365.02, the plan equals results_plan_orb/runs_slip0.csv and (at drive 0.10, the setting it was made with)
the 2017-19 pools equal results_nq1719/pools.csv;
with it on, no FOMC-day drive trade in any evaluation and no FOMC-day day leg in the funded legs, every other session
unchanged; every FOMC-day trade recomputed on the raw bars by the separately written loops (mae_test.ref_eval_exit,
mae_test.ref_pyr, be_test.ref_ib, be_test.ref_f1), and the skip's change to each leg's net equal to minus its
FOMC-day net.
"""
import csv
import json
import os
import sys
from multiprocessing import get_context

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import account as A  # noqa: E402
import be_test as BT  # noqa: E402  (live mask, legs per contract, raw-bar loops, the plan's set-up and summary)
import engine as E  # noqa: E402
import r7_accounts as X  # noqa: E402
import research4 as R4  # noqa: E402
import topstep_sim as T  # noqa: E402
from account import COMM_RT, is_half  # noqa: E402

INF = float("inf")
SPLIT = "2022-12-01"
SEED = 20261209
NDRAW = 10000
EVALS = {"Lucid 25K evaluation (40%)": dict(R4.E_KW, size=25), "Lucid 50K evaluation (40%)": dict(R4.E_KW, size=50),
         "Topstep 50K Combine": T.ek(50)}
VERSIONS = ("as built", "Fed skip")
PLAN_VERSIONS = ("as built", "Fed skip", "Fed skip: evaluations only", "Fed skip: funded only")
NQ_FIRST, NQ_LAST = "2017-01-03", "2019-06-28"
DAY_LEGS = ("pyr", "ib", "F1")
NAMES = {"od": "evaluation 09:35 drive (Lucid 25K bracket)", "on": "evaluation overnight (Lucid 25K bracket)",
         "f_on": "funded overnight (1 MNQ)", "pyr": "09:35 pyramid (1 MNQ)", "ib": "IB breakout (1 MNQ)",
         "F1": "ORB leg (1 MNQ)", "day": "funded day legs: pyramid + IB + ORB (1 MNQ)"}
G = {}
_NO = object()


# ------------------------------------------------------------------------------------------------ the rule
def fomc(files=("fomc_dates.txt", "fomc_dates_2017_2018.txt")):
    out = set()
    for f in files:
        with open(os.path.join(HERE, f)) as fh:
            for line in fh:
                line = line.strip()
                if line and not line.startswith("#"):
                    out.add(int(np.datetime64(line, "D").astype(np.int64)))
    return out


FED = fomc()


def iso(d):
    return str(np.datetime64(int(d), "D"))


def hhmm(t):
    m = int(t) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def skip_legs(legs):
    """r7_accounts.precompute's legs with the Fed skip: no pyramid, IB or ORB leg on an FOMC day."""
    out = {}
    for d, rec in legs.items():
        if int(d) in FED:
            r = dict(rec)
            r["pyr"], r["ib"] = None, None
            for nm in ("F1", "F3", "F8", "F9"):
                if nm in r:
                    r[nm] = []
            out[d] = r
        else:
            out[d] = rec
    return out


def set_eval_skip(S, on):
    """The Fed skip in evaluations (on) or none (off) on Sessions S."""
    S.__dict__.pop("od_side", None)
    if on:
        od0 = S.od_side
        S.od_side = lambda d, k=_NO: od0(d) if k is _NO else (0 if int(d) in FED else od0(d, k))


def check_fed(D, first, last, expect):
    """The FOMC statement days among D's sessions in [first, last]: as many as expected, each a weekday with a regular
    session (the 09:35 bar there, not a half day)."""
    S = D.S
    have = {int(d) for d in D.days if first <= iso(d) <= last}
    want = {d for d in FED if first <= iso(d) <= last}
    assert want <= have and len(want) == expect, (len(want), expect, sorted(iso(d) for d in want - have))
    for d in want:
        assert np.datetime64(d, "D").astype(object).weekday() < 5 and "od" in S.S[d] and not is_half(d), iso(d)
    return want


# ------------------------------------------------------------------------------------------------ trades
def eval_trades(fd):
    """mae_test.eval_series: every session's evaluation trade at a fresh Lucid 25K bracket (the list corr_scan.py
    scanned), each recomputed on the raw bars (mae_test.ref_eval_exit), with where it ended."""
    import mae_test as M
    D, S = M.init(fd)
    out = {}
    nchk = 0
    for k, p, lg, ntr in M.eval_series(0.0):
        if lg is None:
            continue
        d, leg, side, E0, sd, td, _slip, px, why, kx = lg
        r = M.ref_eval_exit(d, leg, side, sd, td, 0.0)
        assert abs(r[0] - E0) < 1e-9 and abs(r[1] - px) < 1e-9, (iso(d), leg, r, E0, px)
        nchk += 1
        t = S.S[d]["rng"][4]
        e = int(np.searchsorted(t, S.S[d][leg]["t"]))
        assert t[e] == S.S[d][leg]["t"]
        j = e + 1 + int(kx)                                   # the exit bar (a time exit: the last bar, out at its close)
        if leg == "od":
            assert hhmm(t[e]) == "09:30", (iso(d), hhmm(t[e]))  # the drive's signal bar: 09:30-09:35, entry at its close
        out[int(d)] = dict(leg=leg, side=int(side), usd=float(p), why=why, exit_bar=hhmm(t[j]))
    A.bracket_exit = M.G["orig_bx"]
    print(f"check: {nchk} evaluation trades recomputed on the raw bars (mae_test.ref_eval_exit) agree", flush=True)
    return D, out, M


def fresh_eval(S, d):
    a = A.EvalAccount(S, **dict(R4.E_KW, size=25, slip=0.0))
    a.step(d)
    return a.pnl, a.trades


def check_skip(D, live, evt, legs, legs_s, fed, window):
    """With the skip off the per-session evaluation equals mae_test's list; with it on, no FOMC-day drive trade, no
    FOMC-day day leg, everything else unchanged."""
    S = D.S
    n_off = n_on = 0
    for i in np.flatnonzero(live):
        d = int(D.days[i])
        if not window[0] <= iso(d) <= window[1]:
            continue
        set_eval_skip(S, False)
        p0, n0 = fresh_eval(S, d)
        ref = evt.get(d)
        assert (n0 == 0 and ref is None) or (n0 == 1 and ref is not None and abs(p0 - ref["usd"]) < 1e-9), iso(d)
        n_off += n0
        set_eval_skip(S, True)
        p1, n1 = fresh_eval(S, d)
        if d in fed and ref is not None and ref["leg"] == "od":
            assert n1 == 0 and p1 == 0.0, iso(d)
        else:
            assert n1 == n0 and p1 == p0, iso(d)
        n_on += n1
        set_eval_skip(S, False)
        a, b = legs.get(d), legs_s.get(d)
        if a is None:
            continue
        if d in fed:
            assert b["pyr"] is None and b["ib"] is None and not b["F1"] and b["on"] == a["on"], iso(d)
        else:
            assert b is a, iso(d)
    print(f"check: skip off, {n_off} evaluation trades = mae_test.eval_series; skip on, {n_off - n_on} FOMC-day drive "
          f"trades gone and every other session unchanged; the funded legs without their FOMC-day day legs", flush=True)


def trade_lists(D, live, evt, legs, window):
    """{leg: [(session day, $)]} in the window: the evaluation's drive and overnight, the funded legs at 1 MNQ."""
    out = {k: [] for k in ("od", "on", "f_on") + DAY_LEGS}
    for d, t in evt.items():
        if window[0] <= iso(d) <= window[1]:
            out[t["leg"]].append((d, t["usd"]))
    tr = BT.trades_of(D, legs, live)
    for leg, key in (("on", "f_on"), ("pyr", "pyr"), ("ib", "ib"), ("F1", "F1")):
        out[key] = [(int(D.days[i]), p) for i, p in tr[leg] if window[0] <= D.iso[i] <= window[1]]
    return out


def second_calc(D, M, legs, fed_lists):
    """Every FOMC-day funded day-leg trade recomputed on the raw bars by the separately written loops."""
    idx = {int(d): i for i, d in enumerate(D.days)}
    n = 0
    for d, p in fed_lists["pyr"]:
        i = idx[d]
        r = M.ref_pyr(i, legs[d]["pyr"][2], 0.35, 0.0)[0]
        assert abs(r - p) < 1e-6, (iso(d), r, p)
        n += 1
    for d, p in fed_lists["ib"]:
        i = idx[d]
        r = BT.ref_ib(D, i, int(D.od_side[i]), INF, False, 0.0)
        assert r is not None and r != "skip" and abs(r - p) < 1e-6, (iso(d), r, p)
        n += 1
    for d, p in fed_lists["F1"]:
        r = BT.ref_f1(D, idx[d], INF, False, 0.0)
        assert r is not None and abs(r - p) < 1e-6, (iso(d), r, p)
        n += 1
    return n


def perm_p(rng, fed_by_leg, other_by_leg):
    """Share of NDRAW draws (each leg: as many of its other-day trades as it has FOMC-day trades) whose summed net is
    at or below the FOMC days'."""
    obs = sum(sum(v) for v in fed_by_leg.values())
    pools = [(np.array(other_by_leg[k]), len(fed_by_leg[k])) for k in fed_by_leg if len(fed_by_leg[k])]
    if not pools:
        return float("nan")
    sims = np.zeros(NDRAW)
    for q in range(NDRAW):
        sims[q] = sum(rng.choice(pool, m, replace=False).sum() for pool, m in pools)
    return float(np.mean(sims <= obs + 1e-9))


def trades_part(fd, out, windows, expect):
    """Measure 1 on one data file. windows: [(name, first, last)]; the first one is the whole window (permutation p)."""
    D, evt, M = eval_trades(fd)
    live, k0 = BT.live_mask(D)
    whole = windows[0]
    fed_all = check_fed(D, whole[1], whole[2], expect)
    fed = {d for d in fed_all if live[int(np.searchsorted(D.days, d))]}
    print(f"FOMC statement days: {len(fed_all)} in {whole[1]} - {whole[2]}, {len(fed)} of them tradable "
          f"(from {D.iso[k0]})", flush=True)
    legs = X.G["legs"]
    legs_s = skip_legs(legs)
    check_skip(D, live, evt, legs, legs_s, fed, (whole[1], whole[2]))
    rows, frows = [], []
    rng = np.random.default_rng(SEED)
    for wn, a, b in windows:
        L = trade_lists(D, live, evt, legs, (a, b))
        Ls = trade_lists(D, live, {d: t for d, t in evt.items() if not (d in fed and t["leg"] == "od")}, legs_s, (a, b))
        fedL = {k: [p for d, p in v if d in fed] for k, v in L.items()}
        othL = {k: [p for d, p in v if d not in fed] for k, v in L.items()}
        if wn == whole[0]:
            n2 = second_calc(D, M, legs, {k: [(d, p) for d, p in L[k] if d in fed] for k in DAY_LEGS})
            print(f"check: the {n2} FOMC-day funded day-leg trades recomputed on the raw bars agree", flush=True)
        for k in ("od", "on", "f_on") + DAY_LEGS + ("day",):
            ks = DAY_LEGS if k == "day" else (k,)
            f = [p for q in ks for p in fedL[q]]
            o = [p for q in ks for p in othL[q]]
            change = sum(p for q in ks for _, p in Ls[q]) - sum(p for q in ks for _, p in L[q])
            skipped = k in ("od", "day") + DAY_LEGS
            assert abs(change - (-sum(f) if skipped else 0.0)) < 1e-6, (wn, k, change, sum(f))
            row = dict(window=wn, leg=NAMES[k], fed_trades=len(f), fed_winners=int(sum(p > 0 for p in f)),
                       fed_net=round(sum(f), 2), fed_per_trade=round(float(np.mean(f)), 2) if f else "",
                       other_trades=len(o), other_win_pct=round(100 * float(np.mean([p > 0 for p in o])), 1) if o else "",
                       other_per_trade=round(float(np.mean(o)), 2) if o else "", skip_changes_net_by=round(change, 2))
            if wn == whole[0] and k in ("od", "day") + DAY_LEGS:
                row["perm_p"] = round(perm_p(rng, {q: fedL[q] for q in ks}, {q: othL[q] for q in ks}), 4)
            rows.append(row)
            print(row, flush=True)
        if wn == whole[0]:
            for d in sorted(fed):
                t = evt.get(d)
                if t is not None:
                    frows.append(dict(date=iso(d), leg=NAMES[t["leg"]], side="long" if t["side"] == 1 else "short",
                                      usd=round(t["usd"], 2), ended=t["why"], exit_bar=t["exit_bar"],
                                      after_14_00=t["exit_bar"] >= "14:00"))
                for q in ("f_on",) + DAY_LEGS:
                    for dd, p in L[q]:
                        if dd == d:
                            frows.append(dict(date=iso(d), leg=NAMES[q], usd=round(p, 2)))
    BT.write(os.path.join(out, "trades.csv"), rows)
    BT.write(os.path.join(out, "fed_trades.csv"), frows)
    od = [r for r in frows if r["leg"] == NAMES["od"]]
    for why in ("stop", "target", "time"):
        x = [r for r in od if r["ended"] == why]
        print(f"FOMC-day drive trades ended by {why}: {len(x)} ({sum(r['after_14_00'] for r in x)} in a bar from 14:00 on)",
              flush=True)
    return D, live, k0, fed


# ------------------------------------------------------------------------------------------------ evaluations
def evals_job(a):
    acct, v = a
    S, k0, k1 = G["D"].S, G["k0"], G["k1"]
    set_eval_skip(S, v == "Fed skip")
    st = {"A": [0, 0], "B": [0, 0]}
    for k in range(k0, k1):
        r = A.run_eval(S, k, **dict(EVALS[acct]))
        if r["result"] == "open":
            continue
        h = "A" if iso(S.days[k]) < SPLIT else "B"
        st[h][0] += 1
        st[h][1] += r["result"] == "pass"
    set_eval_skip(S, False)
    return a, st


def evals_part(out, two_halves):
    jobs = [(a, v) for a in EVALS for v in VERSIONS]
    with get_context("fork").Pool(4) as p:
        res = p.map(evals_job, jobs)
    rows = []
    for (a, v), st in res:
        if two_halves and v == "as built" and a == "Topstep 50K Combine":
            assert st["A"][0] + st["B"][0] == 1786 and st["A"][1] + st["B"][1] == 664, st
            print("check: Topstep 50K Combines from every session, skip off: 664 of 1,786 passed = monthly_report.py", flush=True)
        row = dict(account=a, version=v)
        for h in (("A", "B") if two_halves else ("A",)):
            nm = h if two_halves else "all"
            row.update({f"started_{nm}": st[h][0], f"passed_{nm}": st[h][1],
                        f"pass_pct_{nm}": round(100 * st[h][1] / st[h][0], 2) if st[h][0] else ""})
        if two_halves:
            n = st["A"][0] + st["B"][0]
            row["pass_pct_all"] = round(100 * (st["A"][1] + st["B"][1]) / n, 2)
        rows.append(row)
        print(row, flush=True)
    BT.write(os.path.join(out, "evals.csv"), rows)


# ------------------------------------------------------------------------------------------------ accounts and plan
def accounts_job(v):
    import monthly_report as MR
    D, k0, live = G["D"], G["k0"], G["live"]
    X.G["legs"] = G["legs"][v]
    set_eval_skip(D.S, v == "Fed skip")
    B = D.iso < SPLIT
    out = {}
    for name, legs in (("book", X.BOOK), ("book+ORB", X.BOOK + ("F1",))):
        p, _, _ = MR.book_loop(D, legs, 6)
        p = p * live
        out[name] = (float(p[B].sum()), float(p[~B].sum()))
    R4.FundedAccount, R4.EvalAccount = X.Funded7, X.Eval7
    ev = R4.sim_pool(D.S, 5, 10, k0, len(D.S.days), dict(BT.EK), dict(BT.FK, r7legs=X.BOOK))
    cash = T.cash_flows(D.S, k0, ev, "noact", 50)
    out["topstep 5+5"] = float(cash.sum())
    out["payouts"] = sum(1 for e in ev if e[1] == "payout")
    set_eval_skip(D.S, False)
    return v, out


def accounts_part(out):
    with get_context("fork").Pool(2) as p:
        res = p.map(accounts_job, VERSIONS)
    rows = []
    for v, o in res:
        if v == "as built":
            ref = json.load(open(os.path.join(BT.RES, "results_topstep_k05", "runs.json")))["fut|all|0|50|standard"]["noact"]["total"]
            assert abs(o["topstep 5+5"] - ref) < 0.01, (o["topstep 5+5"], ref)
            print(f"check: the Topstep 5+5 run with the skip off ends at ${o['topstep 5+5']:,.2f} = runs.json", flush=True)
        rows.append(dict(version=v, book_A=round(o["book"][0]), book_B=round(o["book"][1]), book_all=round(sum(o["book"])),
                         book_orb_A=round(o["book+ORB"][0]), book_orb_B=round(o["book+ORB"][1]),
                         book_orb_all=round(sum(o["book+ORB"])), topstep_5_5=round(o["topstep 5+5"]), payouts=o["payouts"]))
        print(rows[-1], flush=True)
    BT.write(os.path.join(out, "accounts.csv"), rows)


def plan_job(a):
    v, k = a
    PO = G["PO"]
    X.G["legs"] = G["legs"]["Fed skip" if v in ("Fed skip", "Fed skip: funded only") else "as built"]
    S = PO.F8.PS._S["S"]
    set_eval_skip(S, v in ("Fed skip", "Fed skip: evaluations only"))
    PO.set_variant(BT.PLAN_VARIANT)
    row = PO.F8.run_hooked(("his order", k))
    row["variant"] = v
    set_eval_skip(S, False)
    return row


def plan_part(fd, out):
    PO, ks = BT.plan_init(fd)
    G["PO"] = PO
    jobs = [(v, k) for v in PLAN_VERSIONS for k in ks]
    rows = []
    with get_context("fork").Pool(4) as p:
        for r in p.imap_unordered(plan_job, jobs, chunksize=4):
            rows.append(r)
            if len(rows) % 205 == 0:
                print(f"plan: {len(rows)} of {len(jobs)} runs", flush=True)
    rows.sort(key=lambda r: (PLAN_VERSIONS.index(r["variant"]), r["start"]))
    ref = [r for r in csv.DictReader(open(os.path.join(BT.RES, "results_plan_orb", "runs_slip0.csv"))) if r["variant"] == BT.PLAN_VARIANT]
    mine = sorted([r for r in rows if r["variant"] == "as built"], key=lambda r: r["start"])
    assert len(ref) == len(mine) == 205
    bad = 0
    for a, b in zip(mine, sorted(ref, key=lambda r: r["start"])):
        for c, vb in b.items():
            if c == "variant":
                continue
            va = a.get(c, "")
            if not ((str(va) == vb) or (vb != "" and va != "" and abs(float(va) - float(vb)) < 1e-6)):
                bad += 1
    assert bad == 0, f"{bad} plan cells differ"
    print("check: the plan with the skip off equals results_plan_orb/runs_slip0.csv in all 205 starts, every column", flush=True)
    BT.write(os.path.join(out, "plan_runs.csv"), rows)
    summ = BT.plan_summary(rows, list(PLAN_VERSIONS))
    BT.write(os.path.join(out, "plan_summary.csv"), summ)
    for r in summ:
        print(r, flush=True)


# ------------------------------------------------------------------------------------------------ 2017 - Jun 2019 pools
def pools_job(a):
    import nq1719 as NQ
    v, acct, off, skip = a
    X.G["legs"] = G["legs"]["Fed skip" if skip else "as built"]
    set_eval_skip(X.G["D"].S, skip)
    r = NQ.job((v, acct, off))[1]
    set_eval_skip(X.G["D"].S, False)
    return a, r


def pools_part(out, parity=False):
    """nq1719.py's pools, as built and with the skip; parity: as built alone, against results_nq1719/pools.csv (made on
    Nov 29 2026 at drive 0.10, the setting then: run it with ONR_OD_K=0.10)."""
    import nq1719 as NQ
    jobs = [(v, a, off, skip) for a in NQ.ACCTS for v in ("keep", "keep+ORB") if a == "topstep" or v == "keep"
            for off in R4.OFFSETS for skip in ((False,) if parity else (False, True))]
    with get_context("fork").Pool(4) as p:
        res = p.map(pools_job, jobs, chunksize=2)
    agg = {}
    for (v, a, off, skip), r in res:
        agg.setdefault((a, v, skip), []).append(r)
    ref = {(r["account"], r["version"]): r for r in csv.DictReader(open(os.path.join(HERE, "results_nq1719", "pools.csv")))}
    rows = []
    for (a, v, skip), rs in agg.items():
        row = dict(account=a, version=v + (" + Fed skip" if skip else ""), starts=len(rs),
                   net_per_year=round(float(np.mean([r["M"] for r in rs]))), worst_full_year=round(float(np.mean([r["W"] for r in rs]))),
                   deepest_drop=round(float(np.mean([r["D"] for r in rs]))),
                   months_with_payout_pct=round(float(np.mean([r["months_paid"] for r in rs])), 1),
                   evals_per_year=round(float(np.mean([r["evals_yr"] for r in rs])), 1))
        if parity:
            b = ref[(a, v)]
            assert all(str(row[c]) == b[c] for c in ("starts", "net_per_year", "worst_full_year", "deepest_drop",
                                                     "months_with_payout_pct", "evals_per_year")), (a, v, row, b)
        rows.append(row)
        print(row, flush=True)
    if parity:
        print("check: at drive 0.10 the 2017 - Jun 2019 pools with the skip off equal results_nq1719/pools.csv", flush=True)
        return
    BT.write(os.path.join(out, "pools.csv"), rows)


# ------------------------------------------------------------------------------------------------ main
def run_mnq(fd, out, what):
    parts = set(what.split(","))
    assert E.OD_K == 0.05 and COMM_RT == 1.0, "run with ONR_OD_K=0.05 (and $1.00 commission)"
    out = os.path.join(out, "mnq")
    os.makedirs(out, exist_ok=True)
    first = "2019-12-02"
    D, live, k0, _fed = trades_part(fd, out, [("Dec 2019 - Nov 2026", first, "2026-11-20"),
                                             ("half A (Dec 20 2019 - Nov 30 2022)", first, "2022-11-30"),
                                             ("half B (Dec 1 2022 - Nov 20 2026)", "2022-12-01", "2026-11-20")], 55) \
        if parts & {"trades", "all"} else (None, None, None, None)
    if D is None:
        D, _ = X.init(fd, 0.0)
        live, k0 = BT.live_mask(D)
    G.update(D=D, k0=k0, k1=len(D.S.days), live=live, legs={"as built": X.G["legs"], "Fed skip": skip_legs(X.G["legs"])})
    if parts & {"evals", "all"}:
        evals_part(out, True)
    if parts & {"accounts", "all"}:
        accounts_part(out)
    if parts & {"plan", "all"}:
        plan_part(fd, out)
    print("done", flush=True)


def run_nq1719(fd, out, what):
    parts = set(what.split(","))
    if "parity" in parts:
        assert E.OD_K == 0.10 and COMM_RT == 1.0, "the parity check runs with ONR_OD_K=0.10 (results_nq1719's setting)"
        D, _ = X.init(fd, 0.0)
        live, k0 = BT.live_mask(D)
        G.update(D=D, k0=k0, k1=len(D.S.days), live=live, legs={"as built": X.G["legs"]})
        pools_part(None, parity=True)
        return
    assert E.OD_K == 0.05 and COMM_RT == 1.0, "run with ONR_OD_K=0.05 (and $1.00 commission)"
    out = os.path.join(out, "nq1719")
    os.makedirs(out, exist_ok=True)
    if parts & {"trades", "all"}:
        D, live, k0, _fed = trades_part(fd, out, [("Jan 2017 - Jun 2019", NQ_FIRST, NQ_LAST), ("2017", NQ_FIRST, "2017-12-31"),
                                                 ("2018", "2018-01-01", "2018-12-31"), ("Jan - Jun 2019", "2019-01-01", NQ_LAST)], 20)
    else:
        D, _ = X.init(fd, 0.0)
        live, k0 = BT.live_mask(D)
    G.update(D=D, k0=k0, k1=len(D.S.days), live=live, legs={"as built": X.G["legs"], "Fed skip": skip_legs(X.G["legs"])})
    if parts & {"evals", "all"}:
        evals_part(out, False)
    if parts & {"pools", "all"}:
        pools_part(out)
    print("done", flush=True)


def decide(out):
    def rd(p):
        return list(csv.DictReader(open(os.path.join(out, p))))
    lines = []
    tn = {r["leg"]: r for r in rd("nq1719/trades.csv") if r["window"] == "Jan 2017 - Jun 2019"}
    od, day = tn[NAMES["od"]], tn[NAMES["day"]]
    d1 = float(od["fed_net"]) < 0 and float(day["fed_net"]) < 0
    lines.append(f"1. Untouched years (Jan 2017 - Jun 2019): FOMC-day evaluation drive {od['fed_trades']} trades "
                 f"{od['fed_winners']} won, net ${float(od['fed_net']):,.2f} (permutation p {od['perm_p']}); funded day legs "
                 f"{day['fed_trades']} trades, net ${float(day['fed_net']):,.2f} (p {day['perm_p']}) -> {'holds' if d1 else 'fails'}")
    ev = rd("mnq/evals.csv")
    d2, sub = True, []
    for acct in EVALS:
        a = {r["version"]: r for r in ev if r["account"] == acct}
        for h in ("A", "B"):
            p0 = int(a["as built"][f"passed_{h}"]) / int(a["as built"][f"started_{h}"])
            p1 = int(a["Fed skip"][f"passed_{h}"]) / int(a["Fed skip"][f"started_{h}"])
            d2 &= p1 >= p0
            sub.append(f"   {acct}, half {h}: {100 * p0:.2f}% -> {100 * p1:.2f}%")
    lines += [f"2. Evaluations (MNQ file), pass rate as built -> Fed skip -> {'holds' if d2 else 'fails'}"] + sub
    ps = {r["version"]: r for r in rd("mnq/plan_summary.csv")}
    b, s = ps["as built"], ps["Fed skip"]
    d3 = (float(s["3y after tax median"]) >= float(b["3y after tax median"])
          and float(s["held-out 3y after tax median"]) >= float(b["held-out 3y after tax median"])
          and float(s["broke pct"]) <= float(b["broke pct"]))
    lines.append(f"3. The plan (MNQ file): 3-year after-tax median ${float(b['3y after tax median']):,.0f} -> "
                 f"${float(s['3y after tax median']):,.0f}; held-out ${float(b['held-out 3y after tax median']):,.0f} -> "
                 f"${float(s['held-out 3y after tax median']):,.0f}; broke {b['broke pct']}% -> {s['broke pct']}% -> "
                 f"{'holds' if d3 else 'fails'}")
    verdict = "RECOMMENDED: all three hold" if (d1 and d2 and d3) else "NOT recommended: the indicator stays as it is"
    lines.append(f"Decision (PREREG_R20.md): {verdict}")
    txt = "\n".join(lines) + "\n"
    with open(os.path.join(out, "decision.txt"), "w") as fh:
        fh.write(txt)
    print(txt, end="")


if __name__ == "__main__":
    if sys.argv[1] == "mnq":
        run_mnq(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "all")
    elif sys.argv[1] == "nq1719":
        run_nq1719(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "all")
    elif sys.argv[1] == "decide":
        decide(sys.argv[2])
