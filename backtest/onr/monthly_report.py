#!/usr/bin/env python3
"""Every month of the backtest, Dec 2019 - Nov 2026, on your original MNQ file with the S&P 500 futures input, drive 0.05.

usage: ONR_OD_K=0.05 python3 -I monthly_report.py FUT_DATA_DIR OUT_DIR
  FUT_DATA_DIR holds NQFUT.npz, NQFUT_V.npz and SPXUSD.npz (README, "Your original MNQ file").

Writes to OUT_DIR:
  book_monthly.csv     one 50K funded account trading every session (report50k.py's book: a fresh account each session,
                       its full $1,200 day budget, round(700 / ADR) MNQ a leg, $1.00 a round turn), month by month:
                       the book's three legs (the indicator's default until the PLAN box) and with the 5-minute ORB
                       leg, at Topstep's cap of 6 MNQ a leg and at Lucid's 20; and Lucid 25K's three legs
  topstep_monthly.csv  Topstep 50K, 5 XFAs + 5 Combines (Standard payouts, No Activation Fee path: $95 a Combine when
                       bought and every 30 days while open; Topstep keeps 10% of each payout), one run from the first
                       session the indicator can trade to the data's last, with the book's legs and with the ORB leg:
                       net cash, payouts and Combines bought each month; and a Combine started on every session (each
                       traded alone to its pass or fail): how many started each month and how many passed
  xfa_life.csv         each of those runs (and the two started on Nov 15 2021): how long its XFAs lived, their most
                       payouts and highest balance. Topstep can move a trader to a live account (closing every XFA)
                       at its discretion; that is not modelled, so XFAs here can live for years
Checks, asserted before anything is written:
  1. the book session by session three ways: account.FundedAccount's trade records (the engine), a plain loop over
     r7_accounts' per-contract legs, and r7_accounts.Funded7; with the ORB leg the last two
  2. the ORB leg's per-contract result recomputed here from the raw 5-minute bars, session by session
  3. the book by year at Lucid's cap equals results_v23_nqfut_k05/book_years_full_history.csv
  4. the business run started on Nov 15 2021 reproduces results_topstep_report_k05/pool_monthly.csv month by month, and
     the run from the first session ends at results_topstep_k05/runs.json's total
  5. each month's cash re-added here from the run's events equals topstep_sim.cash_flows'
  6. the Combines by start year from Nov 15 2021 equal results_topstep_report_k05/eval_pass_by_year.csv
"""
import csv
import functools
import json
import os
import sys
from multiprocessing import get_context

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import account as A  # noqa: E402
import engine as E  # noqa: E402
import r7_accounts as X  # noqa: E402
import research4 as R4  # noqa: E402
import topstep_sim as T  # noqa: E402
from account import funded_size, is_half  # noqa: E402

# same-day trade results are pure functions of their arguments: cached, as in report50k.py and topstep_report.py
A.funded_on = functools.lru_cache(maxsize=None)(E.funded_on)
A.pyramid = functools.lru_cache(maxsize=None)(E.pyramid)
A.ib_breakout = functools.lru_cache(maxsize=None)(E.ib_breakout)

RES = os.path.join(HERE, "results_mnq_dec2")
ORB = X.BOOK + ("F1",)
W5 = "2021-11-15"
EK, FK = T.ek(50), T.fk(50, "standard")
LUCID_FK = dict(R4.F_KW, max_pay=4)
G = {}


def mon(d):
    return str(np.datetime64(int(d), "D"))[:7]


def published(*p):
    with open(os.path.join(RES, *p)) as fh:
        return list(csv.DictReader(fh))


def book_engine(S, days, fk):
    """report50k.book: a fresh funded account each session; its trade records (session, leg, side, $)."""
    rec = []
    for d in days:
        A.FundedAccount(S, record=rec, **fk).step(d)
    return rec


def book_loop(D, legs, nmax, m=2.0):
    """The same account as a plain loop over r7_accounts' per-contract legs (r7_accounts.book_every_session's loop,
    with the size's multiple m and the cap as parameters): $, trades and winning trades per session."""
    S, LG = D.S, X.G["legs"]
    pnl, ntr, nwin = np.zeros(D.n), np.zeros(D.n, int), np.zeros(D.n, int)
    for i, d in enumerate(D.days):
        d = int(d)
        lg, adr = LG.get(d), D.adr[i]
        if lg is None or np.isnan(adr):
            continue
        n = funded_size(adr, 350.0 * m, nmax=nmax)
        room, used, got = 600.0 * m, 0.0, []
        half = is_half(d)
        sd = S.on_side(d)
        if "on" in legs and sd != 0 and used + 0.5 * adr * E.PV * n <= room:
            got.append(n * lg["on"][sd])
            used += 0.5 * adr * E.PV * n
        items = []
        if "pyr" in legs and not half and lg["pyr"] is not None:
            items.append(lg["pyr"])
        if "ib" in legs and not half and lg["ib"] is not None:
            items.append(lg["ib"])
        if "F1" in legs and not half:
            items += lg["F1"]
        items.sort(key=lambda x: x[0])
        taken = []
        for key, nm, side, rk1, p1, xk in items:
            if used + rk1 * n > room or any(ts != side and tk <= key < tx for tk, ts, tx in taken):
                continue
            got.append(n * p1)
            used += rk1 * n
            taken.append((key, side, xk))
        pnl[i], ntr[i], nwin[i] = sum(got), len(got), sum(p > 0 for p in got)
    return pnl, ntr, nwin


def book_f7(D, legs, fk):
    """The same account with r7_accounts.Funded7, the class the ORB-leg account tests use: P&L per session."""
    out = np.zeros(D.n)
    for i, d in enumerate(D.days):
        if int(d) in D.S.S:
            f = X.Funded7(D.S, r7legs=legs, **fk)
            f.step(int(d))
            out[i] = f.pnl
    return out


def orb_raw(D, i):
    """The ORB leg for 1 MNQ from the raw 5-minute bars (slot 186 = 09:30-09:35 ET): the first 5 minutes' move must be
    at least 0.05 ADR; entry at that bar's close in its direction, stop 0.10 ADR (a bar opening beyond it fills at its
    open), target 1 ADR (filled when a bar trades 1 tick through it; a bar touching both counts the stop), else out at
    the 15:55 bar's close; $2 a point, $1.00 a round turn. Returns (side, $) or None."""
    O, H, L, C, a = D.O, D.H, D.L, D.C, D.adr[i]
    if np.isnan(a) or not (np.isfinite(O[i, 186]) and np.isfinite(C[i, 186])):
        return None
    mv = C[i, 186] - O[i, 186]
    if mv == 0 or abs(mv) < 0.05 * a:
        return None
    s = 1 if mv > 0 else -1
    e = C[i, 186]
    stop, tgt = e - s * 0.10 * a, e + s * a
    px = last = None
    for j in range(187, 264):
        if np.isnan(O[i, j]):
            continue
        last = j
        if (s == 1 and L[i, j] <= stop) or (s == -1 and H[i, j] >= stop):
            px = O[i, j] if (s == 1 and O[i, j] <= stop) or (s == -1 and O[i, j] >= stop) else stop
            break
        if (s == 1 and H[i, j] >= tgt + 0.25) or (s == -1 and L[i, j] <= tgt - 0.25):
            px = tgt
            break
    if px is None:
        px = C[i, last] if last is not None else e
    return s, (px - e) * s * 2.0 - 1.00


def tracked(cls):
    """The account class unchanged, plus each account's highest balance (P&L before a payout is taken out)."""
    class Tracked(cls):
        made = []

        def __init__(self, *a, **kw):
            super().__init__(*a, **kw)
            self.top = 0.0
            Tracked.made.append(self)

        def step(self, d):
            evn, amt = super().step(d)
            self.top = max(self.top, self.pnl + amt)
            return evn, amt
    return Tracked


def pool_job(a):
    """One 5 XFAs + 5 Combines run (research4.sim_pool, topstep_sim.cash_flows): which S, account classes and legs;
    with each XFA's life: first and last session, payouts, highest balance (the call-up to live is not modelled)."""
    which, k0, legs = a
    if which == "engine":
        S = G["SA"]
        R4.FundedAccount, R4.EvalAccount = tracked(A.FundedAccount), A.EvalAccount
        fk = FK
    else:
        S = G["D"].S
        R4.FundedAccount, R4.EvalAccount = tracked(X.Funded7), X.Eval7
        fk = dict(FK, r7legs=legs)
    ev = R4.sim_pool(S, 5, 10, k0, len(S.days), dict(EK), fk)
    life = {aid: dict(k0=k, k1=None, pays=0, top=f.top) for (k, aid), f in
            zip([(k, aid) for k, kind, aid, _ in ev if kind == "fund"], R4.FundedAccount.made)}
    for k, kind, aid, _ in ev:
        if kind == "payout":
            life[aid]["pays"] += 1
        elif kind.startswith("end:"):
            life[aid]["k1"] = k
    return a, ev, T.cash_flows(S, k0, ev, "noact", 50), life


def months_of(S, k0, cash, ev):
    net, pays, buys = {}, {}, {}
    for i, c in enumerate(cash):
        m = mon(S.days[k0 + i])
        net[m] = net.get(m, 0.0) + c
    for k, kind, _, _ in ev:
        if kind == "payout":
            pays[mon(S.days[k])] = pays.get(mon(S.days[k]), 0) + 1
        elif kind == "buy":
            buys[mon(S.days[k])] = buys.get(mon(S.days[k]), 0) + 1
    return net, pays, buys


def cash_by_events(S, ev):
    """Each month's cash added up again from the events: 90% of each payout; $95 a Combine when it is bought and on
    the first session on or after every 30 days while it is open (its pass or fail, else the data's end)."""
    end = {aid: k for k, kind, aid, _ in ev if kind in ("pass", "fail")}
    out = {}
    for k, kind, aid, v in ev:
        if kind == "payout":
            out[mon(S.days[k])] = out.get(mon(S.days[k]), 0.0) + 0.9 * v
        elif kind == "buy":
            ke = end.get(aid, len(S.days) - 1)
            t = int(S.days[k])
            while t <= int(S.days[ke]):
                kc = min(int(np.searchsorted(S.days, t)), ke)
                out[mon(S.days[kc])] = out.get(mon(S.days[kc]), 0.0) - 95.0
                t += 30
    return out


def main(dd, out):
    assert E.OD_K == 0.05 and A.COMM_RT == 1.0, "run with ONR_OD_K=0.05 (and $1.00 commission)"
    os.makedirs(out, exist_ok=True)
    SA = T.load("fut", dd)                 # the published reports' sessions (NQFUT.npz)
    D, _ = X.init(dd, 0.0)                 # round 7's data (NQFUT_V.npz) and per-contract legs; same bars
    G["SA"], G["D"] = SA, D
    assert np.array_equal(SA.days, D.days)
    k0 = T.first_tradable(SA)
    assert k0 == T.first_tradable(D.S)
    d0 = int(SA.days[k0])
    live = D.days >= d0
    print(f"first tradable session {mon(d0)}-{str(np.datetime64(d0, 'D'))[8:]}, last {np.datetime64(int(SA.days[-1]), 'D')}", flush=True)

    # ---------- 1. the book three ways, session by session
    tsfk, lufk = dict(FK), dict(LUCID_FK)
    by = {}
    for tag, fk, cap in (("ts", tsfk, 6), ("lucid", lufk, 20)):
        rec = book_engine(SA, SA.days[k0:], fk)
        eng = np.zeros(D.n)
        e_tr, e_win = np.zeros(D.n, int), np.zeros(D.n, int)
        pos = {int(d): i for i, d in enumerate(D.days)}
        for d, leg, side, p in rec:
            eng[pos[int(d)]] += p
            e_tr[pos[int(d)]] += 1
            e_win[pos[int(d)]] += p > 0
        loop, l_tr, l_win = book_loop(D, X.BOOK, cap)
        loop, l_tr, l_win = loop * live, l_tr * live, l_win * live
        f7 = book_f7(D, X.BOOK, fk) * live
        assert np.allclose(eng, loop, atol=1e-6) and np.allclose(eng, f7, atol=1e-6), tag
        assert np.array_equal(e_tr, l_tr) and np.array_equal(e_win, l_win), tag
        orb, o_tr, o_win = book_loop(D, ORB, cap)
        orb, o_tr, o_win = orb * live, o_tr * live, o_win * live
        assert np.allclose(orb, book_f7(D, ORB, fk) * live, atol=1e-6), tag
        by[tag] = dict(net=loop, tr=l_tr, win=l_win, orb=orb, otr=o_tr, owin=o_win)
        print(f"check 1 ({tag}, cap {cap}): {len(rec)} trades; engine = leg loop = Funded7 on every session; "
              f"with the ORB leg loop = Funded7", flush=True)
    l25, _, _ = book_loop(D, X.BOOK, 10, m=1.0)
    l25 = l25 * live

    # ---------- 2. the ORB leg from the raw bars
    n_orb = 0
    for i, d in enumerate(D.days):
        lg = X.G["legs"].get(int(d))
        mine = orb_raw(D, i) if int(d) in D.S.S else None
        theirs = lg["F1"] if lg is not None else []
        assert (mine is None) == (len(theirs) == 0), (i, mine, theirs)
        if mine is not None:
            assert mine[0] == theirs[0][2] and abs(mine[1] - theirs[0][4]) < 1e-6, (i, mine, theirs)
            n_orb += 1
    print(f"check 2: the ORB leg recomputed from the raw bars on all {n_orb} sessions with a signal", flush=True)

    # ---------- 3. the book by year, published (Lucid's cap)
    yrs = {}
    for i in np.flatnonzero(live):
        yrs[D.iso[i][:4]] = yrs.get(D.iso[i][:4], 0.0) + by["lucid"]["net"][i]
    for r in published("results_v23_nqfut_k05", "book_years_full_history.csv"):
        assert round(yrs[r["year"]]) == round(float(r["net_usd"])), (r, yrs[r["year"]])
    print("check 3: the book by year equals book_years_full_history.csv", {y: round(v) for y, v in sorted(yrs.items())}, flush=True)

    # ---------- 4. / 5. the Topstep business
    k5 = int(np.searchsorted(SA.days, np.datetime64(W5).astype(int)))
    jobs = [("engine", k5, X.BOOK), ("engine", k0, X.BOOK), ("r7", k0, X.BOOK), ("r7", k0, ORB), ("r7", k5, ORB)]
    with get_context("fork").Pool(4) as p:
        res = p.map(pool_job, jobs)
    runs = {a: (ev, cash) for a, ev, cash, _ in res}
    lives = {a: life for a, _, _, life in res}
    ev5, cash5 = runs[jobs[0]]
    net5, pays5, buys5 = months_of(SA, k5, cash5, ev5)
    for r in published("results_topstep_report_k05", "pool_monthly.csv"):
        m = r["month"]
        assert round(net5[m]) == round(float(r["net_usd"])) and pays5.get(m, 0) == int(r["payouts"]) and \
            buys5.get(m, 0) == int(r["evals_bought"]), (r, net5[m], pays5.get(m, 0), buys5.get(m, 0))
    ref = json.load(open(os.path.join(RES, "results_topstep_k05", "runs.json")))["fut|all|0|50|standard"]["noact"]["total"]
    evd, cashd = runs[jobs[1]]
    assert abs(cashd.sum() - ref) < 0.01, (cashd.sum(), ref)
    eve, cashe = runs[jobs[2]]
    assert len(evd) == len(eve) and all(a[:3] == b[:3] and abs(a[3] - b[3]) < 1e-6 for a, b in zip(evd, eve))
    print(f"check 4: the Nov 2021 run = pool_monthly.csv in all {len(net5)} months; the Dec 2019 run ends at "
          f"${cashd.sum():,.2f} = runs.json; its events are the same with Funded7", flush=True)
    evo, casho = runs[jobs[3]]
    netd, paysd, buysd = months_of(SA, k0, cashd, evd)
    neto, payso, buyso = months_of(SA, k0, casho, evo)
    for run_net, ev in ((net5, ev5), (netd, evd), (neto, evo)):
        re = cash_by_events(SA, ev)
        assert set(re) <= set(run_net) and all(abs(run_net[m] - re.get(m, 0.0)) < 1e-6 for m in run_net)
    print("check 5: every month's cash re-added from the events equals cash_flows' (3 runs)", flush=True)

    # ---------- 6. Combines started on every session
    started, passed = {}, {}
    for k in range(k0, len(SA.days)):
        r = A.run_eval(SA, k, **EK)
        if r["result"] == "open":
            continue
        m = mon(SA.days[k])
        started[m] = started.get(m, 0) + 1
        passed[m] = passed.get(m, 0) + (r["result"] == "pass")
    for r in published("results_topstep_report_k05", "eval_pass_by_year.csv"):
        y = r["year_started"]
        ms = [m for m in started if m[:4] == y and m >= W5[:7]]
        if y == W5[:4]:   # 2021: only the sessions from Nov 15
            st = sum(1 for k in range(k5, len(SA.days)) if mon(SA.days[k])[:4] == y)
            ps = sum(A.run_eval(SA, k, **EK)["result"] == "pass" for k in range(k5, len(SA.days)) if mon(SA.days[k])[:4] == y)
        else:
            st, ps = sum(started[m] for m in ms), sum(passed[m] for m in ms)
        assert st == int(r["evals"]) and round(100 * ps / st, 1) == float(r["pass_pct"]), (r, st, ps)
    print("check 6: the Combines by start year equal eval_pass_by_year.csv", flush=True)

    # ---------- write
    months = sorted({D.iso[i][:7] for i in np.flatnonzero(live)})
    agg = {m: dict(sessions=0) for m in months}
    for i in np.flatnonzero(live):
        a = agg[D.iso[i][:7]]
        a["sessions"] += 1
        for tag, pre in (("ts", ""), ("lucid", "lucid_")):
            b = by[tag]
            for key, col in (("net", "net_usd"), ("tr", "trades"), ("win", "wins"), ("orb", "net_orb_usd"),
                             ("otr", "trades_orb"), ("owin", "wins_orb")):
                a[pre + col] = a.get(pre + col, 0) + b[key][i]
        a["lucid25_net_usd"] = a.get("lucid25_net_usd", 0.0) + l25[i]
    cols = ["sessions", "trades", "wins", "net_usd", "trades_orb", "wins_orb", "net_orb_usd",
            "lucid_trades", "lucid_wins", "lucid_net_usd", "lucid_trades_orb", "lucid_wins_orb", "lucid_net_orb_usd",
            "lucid25_net_usd"]
    with open(os.path.join(out, "book_monthly.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["month"] + cols)
        for m in months:
            w.writerow([m] + [round(float(agg[m][c]), 2) if c.endswith("usd") else int(agg[m][c]) for c in cols])
    with open(os.path.join(out, "topstep_monthly.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["month", "net_usd", "payouts", "combines_bought", "net_orb_usd", "payouts_orb", "combines_bought_orb",
                    "combines_started", "combines_passed"])
        for m in months:
            w.writerow([m, round(netd.get(m, 0.0), 2), paysd.get(m, 0), buysd.get(m, 0), round(neto.get(m, 0.0), 2),
                        payso.get(m, 0), buyso.get(m, 0), started.get(m, 0), passed.get(m, 0)])
    with open(os.path.join(out, "xfa_life.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["run_start", "legs", "xfas", "open_at_end", "longest_life_months", "most_payouts", "highest_balance_usd",
                    "xfas_with_20_payouts_or_more"])
        last = len(SA.days) - 1
        for a in (jobs[1], jobs[3], jobs[0], jobs[4]):
            L = lives[a].values()
            alive = [(int(SA.days[x["k1"] if x["k1"] is not None else last]) - int(SA.days[x["k0"]])) / 30.44 for x in L]
            row = [str(np.datetime64(int(SA.days[a[1]]), "D")), "book" if a[2] == X.BOOK else "book + ORB", len(L),
                   sum(x["k1"] is None for x in L), round(max(alive), 1), max(x["pays"] for x in L),
                   round(max(x["top"] for x in L)), sum(x["pays"] >= 20 for x in L)]
            w.writerow(row)
            print("XFA life:", row, flush=True)
    print(f"written: {len(months)} months, {months[0]} - {months[-1]}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
