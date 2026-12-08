#!/usr/bin/env python3
"""Round 15 (PREREG_R15.md): four ideas from the Dec 8 2026 research, each run at 0 and 1 tick of slippage on every
fill, $1.00 a round turn, drive 0.05, the user's MNQ file (sessions Dec 20 2019 - Nov 20 2026).

usage: ONR_OD_K=0.05 python3 -I r15_tests.py FUT_DATA_DIR OUT_DIR
  FUT_DATA_DIR holds NQFUT.npz and SPXUSD.npz (README, "Your original MNQ file")
It reads the published results it must reproduce first (results_mnq_dec2/): results_topstep_k05/runs.json,
results_live_fee8820_k05/runs.json, results_mae_r12/evals.csv and results_all_r14/evals.csv.

1. Topstep's daily loss limit (DLL): topstep_sim.py's pool (5 XFAs + 5 Combines, Standard payouts, No Activation Fee
   path) at 50K and 150K, 12 start dates in each window (last 5 years; since Dec 2019), as published and with the DLL
   ($1,000 / $3,000): the Combine's stop and the XFA's day budget kept inside it, and the XFA's payout cap doubled
   ($4,000 / $10,000). At 150K the plan's day risk ($2,700) is already inside $3,000: only the cap changes.
2. Lucid's DLL ($600 / $1,200 at 25K / 50K, a soft limit): account-days that lost more than it anyway, in evaluations
   and funded accounts started on every session, each traded alone to its end; also Topstep 50K with its $1,000 DLL
   (test 1's settings).
3. The overnight trade longs only (short signals skipped):
   - Lucid 25K / 50K evaluations (40%) started on every session: round 12's measures by half (pass rate; passes per
     100 sessions the evaluations used)
   - the Lucid 50K pool (40%, each account closed after its 4th payout, $88.20 evaluations: live50k.py's B5-stop4) and
     the Topstep 50K pool, both windows: the funded accounts' overnight trade long only (judged); long only in the
     evaluations too (shown)
   - 100 placebos that hide as many randomly chosen overnight signals as there are shorts (same sets everywhere)
4. Evaluation timing: one Lucid 25K slot (40%) started at each of the first 60 sessions of each half: the next
   evaluation at once when the slot frees, or only on a session whose last 5 sessions' evaluation-trade $ total is
   -$206 or less (to the cent; round 14's half-A bottom-third cut). Waiting counts as time used.
Halves: A before Dec 1 2022, B from Dec 1 2022.
Checks (asserted before anything is written):
  a. the published Topstep pools (50K and 150K, both windows) and Lucid 50K pools (both windows) are reproduced at
     every start date (net a year, worst full year, worst 12 months, longest wait, deepest drop); this file's pool
     (evaluations and funded accounts on separate session objects) gives research4.sim_pool's events exactly
  b. round 12's Lucid 25K / 50K evaluation figures (both halves, 0 and 1 tick) are reproduced
  c. long only through the engine's flag equals long only through a session proxy that hides the short signals, for
     every evaluation and every pool run; each placebo hides exactly as many signals as there are shorts
  d. every evaluation's result equals Lucid's rules written out separately, on its daily $
  e. round 14's evals.csv (25K): every result, sessions used and last-5 total equals a fresh run; the slot simulation
     is computed twice (a loop over rows; a separately written walk over arrays with the next qualifying session
     precomputed) and both agree at every start
Writes to OUT_DIR: topstep_dll.csv, dll_days.csv, longs_evals.csv, longs_pools.csv, timing.csv, summary.txt
"""
import csv
import hashlib
import json
import os
import sys
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import engine as E  # noqa: E402
import research4 as R4  # noqa: E402
import topstep_sim as T  # noqa: E402
from account import COMM_RT, RULES, USER_EVAL, EvalAccount, FundedAccount  # noqa: E402

RES = os.path.join(HERE, "results_mnq_dec2")
TICK = 0.25
SLIPS = (0.0, TICK)
SPLIT = "2022-12-01"
WINS = ("5y", "all")
DLL_TS = {50: 1000.0, 150: 3000.0}          # Topstep's optional DLL at checkout
DLL_LU = {25: 600.0, 50: 1200.0}            # Lucid Flex's DLL (third-party pages; soft: trading pauses for the session)
FEE50 = USER_EVAL[50]                       # $88.20: the user's Lucid 50K evaluation (40% rule, no add-on)
CUT = -206.0                                # round 14: half A's bottom third of the last-5 total
NPLAC, SEED, NSTART = 100, 20261215, 60
LU_RULES = {25: (1250.0, 1000.0), 50: (3000.0, 2000.0)}   # target, max loss (test d)
G = {}


def iso(S, k):
    return str(np.datetime64(int(S.days[k]), "D"))


def digest(x):
    return hashlib.sha256(repr(x).encode()).hexdigest()


class Hide:
    """The engine's Sessions with some overnight signals hidden (on_side 0); everything else is delegated."""

    def __init__(self, S, hidden):
        self._S, self._h = S, frozenset(int(d) for d in hidden)

    def __getattr__(self, name):
        return getattr(self._S, name)

    def on_side(self, d, *a):
        return 0 if int(d) in self._h else self._S.on_side(d, *a)


def signals(S, k0):
    """Every session with an overnight signal from the first tradable one, the short ones, and the placebos: NPLAC
    random sets of as many signal sessions as there are shorts (fixed seed)."""
    sig = [int(S.days[k]) for k in range(k0, len(S.days)) if S.on_side(S.days[k]) != 0]
    short = [d for d in sig if S.on_side(d) == -1]
    rng = np.random.default_rng(SEED)
    plac = [frozenset(int(x) for x in rng.choice(sig, size=len(short), replace=False)) for _ in range(NPLAC)]
    return sig, frozenset(short), plac


def _init(fd):
    S = T.load("fut", fd)
    G["S"], G["k0"] = S, T.first_tradable(S)
    G["sig"], G["short"], G["plac"] = signals(S, G["k0"])


# ------------------------------------------------------------------------------------------------ pools
def pool(Se, Sf, N, max_total, k0, k1, ek, fk):
    """research4.sim_pool (gate None) line for line, with the evaluations on Se and the funded accounts on Sf."""
    funded, evals, ev, ready, nid = [], [], [], 0, 0
    for k in range(k0, k1):
        d = Se.days[k]
        while ready and len(funded) < N:
            nid += 1
            funded.append((FundedAccount(Sf, **fk), nid))
            ev.append((k, "fund", nid, 0.0))
            ready -= 1
        for _ in range(max(0, min(1, max_total - len(funded) - len(evals) - ready))):
            nid += 1
            evals.append((EvalAccount(Se, **ek), nid, k))
            ev.append((k, "buy", nid, 0.0))
        keep = []
        for f, aid in funded:
            evn, amt = f.step(d)
            if amt > 0:
                ev.append((k, "payout", aid, amt))
            if evn is None:
                keep.append((f, aid))
            else:
                ev.append((k, "end:" + ("abandoned" if evn == "dead" else evn), aid, 0.0))
        funded = keep
        keep = []
        for e, aid, ks in evals:
            res = e.step(d)
            if res == "pass":
                ready += 1
                ev.append((k, "pass", aid, float(k - ks + 1)))
            elif res is None:
                keep.append((e, aid, ks))
            else:
                ev.append((k, "fail", aid, float(k - ks + 1)))
        evals = keep
    return ev


def kwargs(firm, size, slip, var):
    """Evaluation and funded settings: Lucid 50K = live50k.py's B5-stop4 plan; Topstep = topstep_sim.py's Standard
    payout path; 'dll' = test 1's Topstep DLL; 'long_f' / 'long_ef' = the overnight trade long only in the funded
    accounts / in the evaluations and the funded accounts."""
    if firm == "lucid":
        ek, fk = dict(R4.E_KW), dict(R4.F_KW, max_pay=4)
        cap = RULES[50]["paycap"]
    else:
        ek, fk = T.ek(size), T.fk(size, "standard")
        cap = T.CAP["standard"][size]
    if var == "dll":
        m = T.TS[size]["mll"] / 1000.0
        ek["dll"] = DLL_TS[size]
        cap = 2.0 * T.CAP["standard"][size]
        fk["rules"] = dict(T.TS[size], paycap=cap)
        fk["day_budget"] = min(600.0, DLL_TS[size] / m)
    if var in ("long_f", "long_ef"):
        fk["on_long_only"] = True
    if var == "long_ef":
        ek["on_long_only"] = True
    if slip:
        ek["slip"] = fk["slip"] = slip
    return ek, fk, cap


def summarise(S, firm, size, window, k0, ev, cap):
    lab, a, b, fy = T.WINDOWS[("fut", window)]
    if firm == "lucid":
        cash = T.cash_flows(S, k0, ev, "standard", 50, fee_per_buy=FEE50)
    else:
        cash = T.cash_flows(S, k0, ev, "noact", size)
    r = T.summarise_run(S, k0, cash, ev, [(lab, a, b)], {lab: fy})
    p = r["periods"][lab]
    pays = [v for _, kind, _, v in ev if kind == "payout"]
    return dict(M=p["M"], W=p["W"], worst12=p["worst12"], gap=p["gap"], D=p["D"], payouts=len(pays),
                at_cap=sum(abs(v - cap) < 1e-6 for v in pays), paid=float(sum(pays)), bought=r["evals"]["bought"],
                passed=r["evals"]["passed"], failed=r["evals"]["failed"], funded=r["funded"]["started"],
                blown=sum(kind == "end:blown" for _, kind, _, _ in ev))


def pool_job(key):
    _, firm, size, window, off, slip, var, pi = key
    S = G["S"]
    k0 = T.start_k(S, window, off)
    # the proxies (the second route) and the placebos run the settings as built on sessions with signals hidden
    ek, fk, cap = kwargs(firm, size, slip, var if var in ("base", "dll", "long_f", "long_ef") else "base")
    Se = Sf = S
    if var == "long_f_proxy":
        Sf = Hide(S, G["short"])
    elif var == "long_ef_proxy":
        Se = Sf = Hide(S, G["short"])
    elif var == "plac":
        Sf = Hide(S, G["plac"][pi])
    ev = pool(Se, Sf, 5, 10, k0, len(S.days), ek, fk)
    if var in ("base", "dll") and slip == 0.0:                                  # check a: = research4.sim_pool
        assert ev == R4.sim_pool(S, 5, 10, k0, len(S.days), ek, fk), key
    return key, (summarise(S, firm, size, window, k0, ev, cap), digest(ev))


# ------------------------------------------------------------------------------------------------ evaluations
def lucid_rules(xs, size, more):
    """Lucid Flex evaluation (40% rule) on daily $, written out separately from account.py: target; end-of-day trailing
    max loss that stops at +$100 once the high reaches max loss + $100; best day at most 40% of the profit at the pass;
    an account under 5% of max loss above its floor before a session is abandoned (that session not used).
    more: a session followed the last one."""
    target, mll = LU_RULES[size]
    bal = high = top = 0.0
    for i, x in enumerate(xs):
        floor = 100.0 if high >= mll + 100.0 else high - mll
        if bal - floor < 0.05 * mll:
            return "fail", i
        bal += x
        top = max(top, x)
        if bal <= floor:
            return "fail", i + 1
        high = max(high, bal)
        if bal >= target and top <= 0.4 * bal:
            return "pass", i + 1
    floor = 100.0 if high >= mll + 100.0 else high - mll
    return ("fail" if more and bal - floor < 0.05 * mll else "open"), len(xs)


def sweep_job(key):
    """Lucid evaluations (40%) started on every session from the first tradable one, each traded alone, with round 12's
    bookkeeping (an evaluation abandoned before a session does not use it; open ones count the sessions to the end):
    per half [started, passed, finished, sessions used]."""
    _, size, slip, var, pi = key
    S, k0 = G["S"], G["k0"]
    n = len(S.days)
    kw = dict(R4.E_KW, size=size)
    if slip:
        kw["slip"] = slip
    Se = S
    if var == "long":
        kw["on_long_only"] = True
    elif var == "long_proxy":
        Se = Hide(S, G["short"])
    elif var == "plac":
        Se = Hide(S, G["plac"][pi])
    st = {"A": [0, 0, 0, 0], "B": [0, 0, 0, 0]}
    res_k, used_k, per = [], [], []
    for k in range(k0, n):
        a = EvalAccount(Se, **kw)
        xs, res, used = [], "open", n - k
        for j in range(k, n):
            p0 = a.pnl
            r = a.step(S.days[j])
            if r == "dead":
                res, used = "fail", j - k
                break
            xs.append(a.pnl - p0)
            if r is not None:
                res, used = r, j - k + 1
                break
        assert lucid_rules(xs, size, res != "open") == (res, used), key + (k,)        # check d
        h = st["A" if iso(S, k) < SPLIT else "B"]
        h[0] += 1
        h[1] += res == "pass"
        h[2] += res != "open"
        h[3] += used
        res_k.append(res)
        used_k.append(used)
        per.append((res, used, tuple(xs)))
    return key, dict(st=st, dig=digest(per), res=res_k if var == "base" else None, used=used_k if var == "base" else None)


# ------------------------------------------------------------------------------------------------ DLL days
def days_job(key):
    """Accounts started on every session, each traded alone to its end: traded account-days and those that lost more
    than the DLL (the day's $ with commissions; a funded day's payout added back)."""
    _, firm, size, kind, slip = key
    S, k0 = G["S"], G["k0"]
    n = len(S.days)
    if firm == "lucid":
        dll = DLL_LU[size]
        kw = dict(R4.E_KW, size=size) if kind == "eval" else dict(R4.F_KW, size=size, max_pay=4)
        if slip:
            kw["slip"] = slip
    else:
        dll = DLL_TS[size]
        ek, fk, _ = kwargs("ts", size, slip, "dll")
        kw = ek if kind == "eval" else fk
    days = past = 0
    worst, over = 0.0, []
    sess = set()
    for ks in range(k0, n):
        acct = EvalAccount(S, **kw) if kind == "eval" else FundedAccount(S, **kw)
        for k in range(ks, n):
            p0 = acct.pnl
            if kind == "eval":
                t0 = acct.trades
                r = acct.step(S.days[k])
                if r == "dead":
                    break
                x, traded, end = acct.pnl - p0, acct.trades > t0, r is not None
            else:
                evn, amt = acct.step(S.days[k])
                if evn == "dead":
                    break
                x = acct.pnl + amt - p0
                traded, end = x != 0.0, evn is not None
            if traded:
                days += 1
                worst = min(worst, x)
                if x < -dll - 1e-9:
                    past += 1
                    over.append(-x - dll)
                    sess.add(k)
            if end:
                break
    return key, dict(dll=dll, accounts=n - k0, days=days, past=past, worst=worst, sessions=len(sess),
                     over_max=max(over) if over else 0.0, over_10=sum(v > 10.0 for v in over),
                     over_50=sum(v > 50.0 for v in over))


def job(key):
    return {"pool": pool_job, "sweep": sweep_job, "days": days_job}[key[0]](key)


# ------------------------------------------------------------------------------------------------ evaluation timing
def trade_series(S, k0, slip):
    """The evaluation trade (round 14): a fresh Lucid 25K evaluation's first session, on every session."""
    kw = dict(R4.E_KW, size=25)
    if slip:
        kw["slip"] = slip
    x = np.full(len(S.days), np.nan)
    for k in range(k0, len(S.days)):
        a = EvalAccount(S, **kw)
        a.step(S.days[k])
        x[k] = a.pnl
    return x


def qualifies(v):
    return v is not None and not np.isnan(v) and v <= CUT + 0.005       # -$206 or less, to the cent


def slot_loop(rows, start, K, wait):
    """Route 1: rows k -> (passed, sessions used, last-5 total). The slot from session start; evaluations start before K
    (the end of the half, or the first session whose evaluation is still open when the data end)."""
    t, buys, passes = start, 0, 0
    while t < K:
        if wait:
            while t < K and not qualifies(rows[t][2]):
                t += 1
            if t >= K:
                return buys, passes, K - start
        p, used, _ = rows[t]
        buys += 1
        passes += p
        t += used
    return buys, passes, t - start


def slot_walk(res, used, nxt, start, K, wait):
    """Route 2, written separately: arrays from the fresh run and nxt[k] = the first qualifying session >= k."""
    t, b, p = start, 0, 0
    while t < K:
        s = nxt[t] if wait else t
        if s >= K:
            return b, p, K - start
        b += 1
        p += int(res[s] == 1)
        t = s + int(used[s])
    return b, p, t - start


def next_ok(l5, k0):
    n = len(l5)
    nxt = np.full(n + 1, n, dtype=np.int64)
    for k in range(n - 1, k0 - 1, -1):
        nxt[k] = k if (not np.isnan(l5[k]) and l5[k] <= CUT + 0.005) else nxt[k + 1]
    return nxt


# ------------------------------------------------------------------------------------------------ main
class Log:
    def __init__(self):
        self.lines = []

    def __call__(self, s=""):
        print(s, flush=True)
        self.lines.append(s)


def write_csv(out, name, rows):
    with open(os.path.join(out, name), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def mean(xs):
    return float(np.mean(xs))


def main(fd, out):
    assert E.OD_K == 0.05 and COMM_RT == 1.0, "run with ONR_OD_K=0.05 (and $1.00 commission)"
    os.makedirs(out, exist_ok=True)
    log = Log()
    _init(fd)
    S, k0 = G["S"], G["k0"]
    n = len(S.days)
    kB = int(np.searchsorted(S.days, np.datetime64(SPLIT).astype(int)))
    log(f"sessions {iso(S, k0)} - {iso(S, n - 1)} ({n - k0} from the first tradable one); half B from {iso(S, kB)}")
    sig, short, plac = G["sig"], G["short"], G["plac"]
    assert all(len(p) == len(short) and p <= set(sig) for p in plac) and len(set(plac)) == NPLAC    # check c
    log(f"overnight signals {len(sig)}: {len(sig) - len(short)} long, {len(short)} short; {NPLAC} placebos hide "
        f"{len(short)} random signals each (on average {mean([len(p & short) for p in plac]):.0f} of them shorts)")

    # ---- every run
    keys = []
    for size in (50, 150):
        keys += [("pool", "ts", size, w, o, s, v, -1) for w in WINS for o in T.OFF for s in SLIPS for v in ("base", "dll")]
    for firm in ("lucid", "ts"):
        for w in WINS:
            for o in T.OFF:
                for s in SLIPS:
                    keys += [("pool", firm, 50, w, o, s, v, -1)
                             for v in ("base", "long_f", "long_f_proxy", "long_ef", "long_ef_proxy")]
                    keys += [("pool", firm, 50, w, o, s, "plac", i) for i in range(NPLAC)]
    keys += [("sweep", size, s, v, -1) for size in (25, 50) for s in SLIPS for v in ("base", "long", "long_proxy")]
    keys += [("sweep", size, s, "plac", i) for size in (25, 50) for s in SLIPS for i in range(NPLAC)]
    keys += [("days", f, size, kind, s) for f, size in (("lucid", 25), ("lucid", 50), ("ts", 50))
             for kind in ("eval", "funded") for s in SLIPS]
    keys = list(dict.fromkeys(keys))
    log(f"runs: {sum(k[0] == 'pool' for k in keys)} pools, {sum(k[0] == 'sweep' for k in keys)} evaluation sweeps, "
        f"{sum(k[0] == 'days' for k in keys)} DLL day counts")
    R = {}
    with Pool(4, initializer=_init, initargs=(fd,)) as mp:
        for i, (key, val) in enumerate(mp.imap_unordered(job, keys, chunksize=8)):
            R[key] = val
            if (i + 1) % 1000 == 0:
                print(f"  {i + 1} / {len(keys)} done", flush=True)
    P = {k[1:]: v for k, v in R.items() if k[0] == "pool"}
    W_ = {k[1:]: v for k, v in R.items() if k[0] == "sweep"}
    Dd = {k[1:]: v for k, v in R.items() if k[0] == "days"}

    # ---- check a: the published pools at every start date
    tsr = json.load(open(os.path.join(RES, "results_topstep_k05", "runs.json")))
    lur = json.load(open(os.path.join(RES, "results_live_fee8820_k05", "runs.json")))
    nrep = 0
    for size in (50, 150):
        for w in WINS:
            lab = T.WINDOWS[("fut", w)][0]
            for o in T.OFF:
                ref = tsr[f"fut|{w}|{o}|{size}|standard"]["noact"]["periods"][lab]
                mine = P[("ts", size, w, o, 0.0, "base", -1)][0]
                for q in ("M", "W", "worst12", "gap", "D"):
                    assert abs(mine[q] - ref[q]) < 1e-6, (size, w, o, q, mine[q], ref[q])
                nrep += 1
    for w in WINS:
        lab = {"5y": "last 5y", "all": "since 2019"}[w]
        for o in T.OFF:
            for sk in ("split80", "split90"):
                ref = lur[f"stop4|0.4|{w}|{o}|5"][sk]["periods"][lab]
                mine = P[("lucid", 50, w, o, 0.0, "base", -1)][0]
                for q in ("M", "W", "worst12", "gap", "D"):
                    assert abs(mine[q] - ref[q]) < 1e-6, (w, o, q, mine[q], ref[q])
            nrep += 1
    pub = {r["id"]: r for r in csv.DictReader(open(os.path.join(RES, "results_topstep_k05", "topstep.csv")))}
    for size in (50, 150):
        for w, wid in (("5y", "5y"), ("all", "2019")):
            v = mean([P[("ts", size, w, o, 0.0, "base", -1)][0]["M"] for o in T.OFF])
            assert round(v) == int(pub[f"{wid}-{size}-standard-noact"]["net_per_year_usd"]), (size, w, v)
    lpub = {r["id"]: r for r in csv.DictReader(open(os.path.join(RES, "results_live_fee8820_k05", "lucid_5y.csv")))}
    v = mean([P[("lucid", 50, "5y", o, 0.0, "base", -1)][0]["M"] for o in T.OFF])
    assert round(v) == int(lpub["B5-stop4"]["net_per_year_usd"]), v
    log(f"check a: {nrep} published pool runs reproduced at every start date (Topstep 50K / 150K and Lucid 50K, both "
        f"windows; Lucid 50K last 5 years ${v:,.0f} a year as published); this file's pool = research4.sim_pool on "
        f"{sum(1 for k in P if k[5] in ('base', 'dll') and k[4] == 0.0)} runs")

    # ---- check b: round 12's evaluation figures
    r12 = list(csv.DictReader(open(os.path.join(RES, "results_mae_r12", "evals.csv"))))
    nb = 0
    for r in r12:
        if r["version"] != "as built" or not r["measure"].startswith("Lucid "):
            continue
        size, s = int(r["measure"].split()[1][:-1]), TICK * int(r["slip_ticks"])
        st = W_[(size, s, "base", -1)]["st"][r["half"]]
        assert [st[0], st[1], st[2], st[3]] == [int(r["started"]), int(r["passed"]), int(r["finished"]),
                                                 int(r["sessions_used"])], (r, st)
        assert abs(round(100.0 * st[1] / st[3], 3) - float(r["passes_per_100_sessions"])) < 1e-9
        assert abs(round(st[1] / st[2], 4) - float(r["pass_rate"])) < 1e-9
        nb += 1
    assert nb == 8
    log(f"check b: round 12's Lucid 25K / 50K evaluation figures reproduced ({nb} rows: 2 sizes x 2 halves x 0 and 1 "
        f"tick); check d: every evaluation of every sweep ({sum(1 for k in W_) * (n - k0):,}) equals Lucid's rules "
        f"written out separately")

    # ---- check c: flag = proxy
    nc = 0
    for size in (25, 50):
        for s in SLIPS:
            assert W_[(size, s, "long", -1)]["dig"] == W_[(size, s, "long_proxy", -1)]["dig"], (size, s)
            assert W_[(size, s, "long", -1)]["dig"] != W_[(size, s, "base", -1)]["dig"]
            nc += 1
    for firm in ("lucid", "ts"):
        for w in WINS:
            for o in T.OFF:
                for s in SLIPS:
                    for v in ("long_f", "long_ef"):
                        assert P[(firm, 50, w, o, s, v, -1)][1] == P[(firm, 50, w, o, s, v + "_proxy", -1)][1], (firm, w, o, s, v)
                        nc += 1
    log(f"check c: long only through the engine's flag equals the session proxy on {nc} sweeps and pool runs (every "
        f"evaluation's daily $ and every pool event identical); each placebo hides exactly {len(short)} signals")

    # ---- check e: round 14's evaluations and the slot simulation two ways
    rows14 = {}
    for r in csv.DictReader(open(os.path.join(RES, "results_all_r14", "evals.csv"))):
        if r["table"] != "25K evaluations":
            continue
        l5 = r["last 5 sessions' evaluation trade $"]
        rows14[int(r["session number"])] = (int(float(r["passed"])), int(float(r["sessions used"])),
                                            float(l5) if l5 != "" else None)
    fresh = {}
    for s in SLIPS:
        b = W_[(25, s, "base", -1)]
        res = np.array([{"pass": 1, "fail": 0, "open": -1}[x] for x in b["res"]])
        res_full = np.full(n, -2)
        used_full = np.zeros(n, dtype=np.int64)
        res_full[k0:], used_full[k0:] = res, b["used"]
        x = trade_series(S, k0, s)
        l5 = np.full(n, np.nan)
        for k in range(k0 + 5, n):
            l5[k] = x[k - 5:k].sum()
        k_open = int(k0 + np.flatnonzero(res == -1)[0])
        assert np.all(res[k_open - k0:] == -1)
        fresh[s] = dict(res=res_full, used=used_full, l5=l5, nxt=next_ok(l5, k0), k_open=k_open,
                        rows={k: (int(res_full[k] == 1), int(used_full[k]), None if np.isnan(l5[k]) else float(l5[k]))
                              for k in range(k0, k_open)})
    f0 = fresh[0.0]
    assert set(rows14) == set(range(k0, f0["k_open"])), "round 14's evaluations = the fresh run's finished ones"
    for k, (p, u, l5) in rows14.items():
        assert p == int(f0["res"][k] == 1) and u == f0["used"][k], k
        assert (l5 is None and np.isnan(f0["l5"][k])) or abs(l5 - f0["l5"][k]) < 1e-5, (k, l5, f0["l5"][k])
    T4, nsim = {}, 0
    for s in SLIPS:
        f = fresh[s]
        for h, (lo, hi) in (("A", (k0, kB)), ("B", (kB, n))):
            K = min(hi, f["k_open"])
            for wait in (False, True):
                out_ = []
                for st in range(lo, lo + NSTART):
                    a = slot_walk(f["res"], f["used"], f["nxt"], st, K, wait)
                    b = slot_loop(rows14 if s == 0.0 else f["rows"], st, K, wait)
                    assert a == b, (s, h, wait, st, a, b)
                    nsim += 1
                    out_.append(a)
                T4[(s, h, wait)] = out_
    log(f"check e: round 14's {len(rows14)} Lucid 25K evaluations (result, sessions used, last-5 total) equal a fresh "
        f"run; the slot simulation agrees two ways on {nsim} runs (at 0 tick route 1 reads round 14's file)")

    # ================================================================================ results
    # ---- test 1
    rows1, verdict1 = [], {}
    for size in (50, 150):
        good = True
        for w in WINS:
            for s in SLIPS:
                m = {}
                for v in ("base", "dll"):
                    X = [P[("ts", size, w, o, s, v, -1)][0] for o in T.OFF]
                    m[v] = {q: mean([x[q] for x in X]) for q in ("M", "W", "worst12", "gap", "D", "payouts", "at_cap",
                                                                 "paid", "bought", "passed", "failed", "funded", "blown")}
                    mv = m[v]
                    rows1.append(dict(size=f"{size}K", window=w, slip_ticks=int(s / TICK), variant=v,
                                      net_per_year_usd=round(mv["M"]), worst_full_year_usd=round(mv["W"]),
                                      worst_12_months_usd=round(mv["worst12"]), longest_wait_months=round(mv["gap"], 1),
                                      deepest_drop_usd=round(mv["D"]), payouts=round(mv["payouts"], 1),
                                      payouts_at_cap_pct=round(100 * mv["at_cap"] / mv["payouts"], 1),
                                      average_payout_usd=round(mv["paid"] / mv["payouts"]),
                                      combine_pass_pct=round(100 * mv["passed"] / (mv["passed"] + mv["failed"]), 1),
                                      xfas_started=round(mv["funded"], 1), xfas_blown=round(mv["blown"], 1)))
                ok = m["dll"]["M"] > m["base"]["M"] and m["dll"]["worst12"] >= m["base"]["worst12"]
                good = good and ok
                log(f"test 1 Topstep {size}K {w:>3} {int(s / TICK)} tick: net a year ${m['base']['M']:,.0f} -> "
                    f"${m['dll']['M']:,.0f} with the DLL; worst 12 months ${m['base']['worst12']:,.0f} -> "
                    f"${m['dll']['worst12']:,.0f}; payouts at the cap {100 * m['base']['at_cap'] / m['base']['payouts']:.0f}% "
                    f"-> {100 * m['dll']['at_cap'] / m['dll']['payouts']:.0f}%; average payout "
                    f"${m['base']['paid'] / m['base']['payouts']:,.0f} -> ${m['dll']['paid'] / m['dll']['payouts']:,.0f}"
                    f"{'' if ok else '  (rule not met)'}")
        verdict1[size] = good
        log(f"test 1 verdict, Topstep {size}K: {'WORTH TAKING where Topstep offers it' if good else 'not worth taking'}")

    # ---- test 2
    rows2, verdict2 = [], {}
    for f, size in (("lucid", 25), ("lucid", 50), ("ts", 50)):
        for kind in ("eval", "funded"):
            for s in SLIPS:
                d = Dd[(f, size, kind, s)]
                rate = 1000.0 * d["past"] / d["days"]
                rows2.append(dict(firm="Lucid" if f == "lucid" else "Topstep", size=f"{size}K",
                                  account="evaluation" if kind == "eval" else "funded", slip_ticks=int(s / TICK),
                                  dll_usd=round(d["dll"]), accounts=d["accounts"], traded_days=d["days"],
                                  days_past_dll=d["past"], per_1000_days=round(rate, 2), sessions_with_any=d["sessions"],
                                  past_by_more_than_10usd=d["over_10"], past_by_more_than_50usd=d["over_50"],
                                  most_past_usd=round(d["over_max"], 2), worst_day_usd=round(d["worst"], 2)))
                if f == "lucid":
                    verdict2[(size, kind, s)] = rate < 1.0
                log(f"test 2 {'Lucid' if f == 'lucid' else 'Topstep'} {size}K {kind:>6} {int(s / TICK)} tick: "
                    f"{d['past']:,} of {d['days']:,} traded account-days past the ${d['dll']:,.0f} DLL ({rate:.2f} per "
                    f"1,000; {d['over_10']:,} by more than $10, {d['over_50']:,} by more than $50, at most "
                    f"${d['over_max']:,.2f}); worst day ${d['worst']:,.2f}")
    for size in (25, 50):
        ok = all(verdict2[(size, kind, s)] for kind in ("eval", "funded") for s in SLIPS)
        log(f"test 2 verdict, Lucid {size}K: {'a FREE CHOICE' if ok else 'NOT a free choice by the pre-registered count'}"
            f" (fewer than 1 in 1,000 traded account-days past the DLL, evaluations and funded, 0 and 1 tick: "
            + ", ".join(f"{kind} {int(s / TICK)} tick {'yes' if verdict2[(size, kind, s)] else 'no'}"
                        for kind in ("eval", "funded") for s in SLIPS) + ")")

    # ---- test 3: evaluations
    rows3e, verdict3e = [], {}
    for size in (25, 50):
        good = True
        for s in SLIPS:
            for h in "AB":
                def ms(st):
                    return 100.0 * st[1] / st[3], 100.0 * st[1] / st[2]
                b100, brate = ms(W_[(size, s, "base", -1)]["st"][h])
                l100, lrate = ms(W_[(size, s, "long", -1)]["st"][h])
                pl = [ms(W_[(size, s, "plac", i)]["st"][h]) for i in range(NPLAC)]
                below100 = sum(p[0] < l100 for p in pl)
                belowr = sum(p[1] < lrate for p in pl)
                ok = l100 > b100 and lrate > brate and below100 >= 95 and belowr >= 95
                good = good and ok
                lst = W_[(size, s, "long", -1)]["st"][h]
                rows3e.append(dict(size=f"{size}K", slip_ticks=int(s / TICK), half=h, started=lst[0],
                                   base_passes_per_100_sessions=round(b100, 3), long_passes_per_100_sessions=round(l100, 3),
                                   placebo_mean_passes_per_100=round(mean([p[0] for p in pl]), 3),
                                   placebos_below_long_100=below100, base_pass_rate_pct=round(brate, 2),
                                   long_pass_rate_pct=round(lrate, 2), placebo_mean_pass_rate_pct=round(mean([p[1] for p in pl]), 2),
                                   placebos_below_long_rate=belowr))
                log(f"test 3 eval Lucid {size}K {int(s / TICK)} tick half {h}: passes per 100 sessions {b100:.2f} -> "
                    f"{l100:.2f} long only (placebos {mean([p[0] for p in pl]):.2f}, {below100} below); pass rate "
                    f"{brate:.1f}% -> {lrate:.1f}% (placebos {mean([p[1] for p in pl]):.1f}%, {belowr} below)"
                    f"{'' if ok else '  (rule not met)'}")
        verdict3e[size] = good
        log(f"test 3 verdict, Lucid {size}K evaluations: {'ADOPT after new data confirms' if good else 'not adopted'}")

    # ---- test 3: pools
    rows3p, verdict3p = [], {}
    for firm in ("lucid", "ts"):
        good = True
        name = "Lucid 50K (40%, closed after the 4th payout)" if firm == "lucid" else "Topstep 50K (Standard, No Activation Fee)"
        for w in WINS:
            for s in SLIPS:
                def mM(v, i=-1):
                    return mean([P[(firm, 50, w, o, s, v, i)][0]["M"] for o in T.OFF])

                def m12(v, i=-1):
                    return mean([P[(firm, 50, w, o, s, v, i)][0]["worst12"] for o in T.OFF])
                b, lf, lef = mM("base"), mM("long_f"), mM("long_ef")
                pl = [mM("plac", i) for i in range(NPLAC)]
                below = sum(p < lf for p in pl)
                ok = lf > b and below >= 95
                good = good and ok
                rows3p.append(dict(pool=name, window=w, slip_ticks=int(s / TICK), base_net_per_year_usd=round(b),
                                   long_funded_net_per_year_usd=round(lf), long_both_net_per_year_usd=round(lef),
                                   placebo_mean_usd=round(mean(pl)), placebo_low_usd=round(min(pl)),
                                   placebo_high_usd=round(max(pl)), placebos_below_long_funded=below,
                                   base_worst_12_months_usd=round(m12("base")), long_funded_worst_12_months_usd=round(m12("long_f"))))
                log(f"test 3 pool {name} {w:>3} {int(s / TICK)} tick: net a year ${b:,.0f} -> ${lf:,.0f} funded long only "
                    f"(${lef:,.0f} long only everywhere); placebos ${mean(pl):,.0f} (${min(pl):,.0f} to ${max(pl):,.0f}), "
                    f"{below} below{'' if ok else '  (rule not met)'}")
        verdict3p[firm] = good
        log(f"test 3 verdict, {name}: {'ADOPT after new data confirms' if good else 'not adopted'}")

    # ---- test 4
    rows4, verdict4 = [], True
    for s in SLIPS:
        for h in "AB":
            m = {}
            for wait in (False, True):
                X = T4[(s, h, wait)]
                m[wait] = dict(p100=mean([100.0 * p / ss for b, p, ss in X]), epp=mean([b / p for b, p, ss in X]),
                               p100_pool=100.0 * sum(p for _, p, _ in X) / sum(ss for _, _, ss in X),
                               epp_pool=sum(b for b, _, _ in X) / sum(p for _, p, _ in X),
                               buys=mean([b for b, _, _ in X]), passes=mean([p for _, p, _ in X]),
                               sessions=mean([ss for _, _, ss in X]))
                mm = m[wait]
                rows4.append(dict(slip_ticks=int(s / TICK), half=h, policy="wait for a weak 5 sessions" if wait else "at once",
                                  starts=NSTART, passes_per_100_sessions=round(mm["p100"], 3),
                                  evaluations_per_pass=round(mm["epp"], 3), passes_per_100_sessions_pooled=round(mm["p100_pool"], 3),
                                  evaluations_per_pass_pooled=round(mm["epp_pool"], 3), evaluations=round(mm["buys"], 1),
                                  passes=round(mm["passes"], 1), sessions=round(mm["sessions"], 1)))
            wins = sum(100.0 * a[1] / a[2] > 100.0 * b[1] / b[2] for a, b in zip(T4[(s, h, True)], T4[(s, h, False)]))
            ok = m[True]["p100"] > m[False]["p100"] and m[True]["epp"] < m[False]["epp"]
            verdict4 = verdict4 and ok
            log(f"test 4 {int(s / TICK)} tick half {h}: passes per 100 sessions {m[False]['p100']:.2f} at once -> "
                f"{m[True]['p100']:.2f} waiting ({wins} of {NSTART} starts better); evaluations per pass "
                f"{m[False]['epp']:.2f} -> {m[True]['epp']:.2f}; evaluations bought {m[False]['buys']:.1f} -> "
                f"{m[True]['buys']:.1f}{'' if ok else '  (rule not met)'}")
    qa = sum(qualifies(v) for v in f0["l5"][k0:kB])
    qb = sum(qualifies(v) for v in f0["l5"][kB:])
    log(f"test 4: sessions that qualify (last 5 at -$206 or less, 0 tick): {qa} of {kB - k0} in half A, {qb} of {n - kB} "
        f"in half B")
    log(f"test 4 verdict: {'RECOMMEND after new data confirms' if verdict4 else 'not recommended'}")

    write_csv(out, "topstep_dll.csv", rows1)
    write_csv(out, "dll_days.csv", rows2)
    write_csv(out, "longs_evals.csv", rows3e)
    write_csv(out, "longs_pools.csv", rows3p)
    write_csv(out, "timing.csv", rows4)
    with open(os.path.join(out, "summary.txt"), "w") as f:
        f.write("\n".join(log.lines) + "\n")
    log(f"wrote topstep_dll.csv, dll_days.csv, longs_evals.csv, longs_pools.csv, timing.csv, summary.txt to {out}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
