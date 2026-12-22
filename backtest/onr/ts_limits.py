#!/usr/bin/env python3
"""The website's Topstep headline (5 Express Funded Accounts with 5 Combines behind them, one new Combine a session)
under the rules Topstep changed in December 2026: how many Combines a month may be bought, and the call-up to Live.

usage: ONR_OD_K=0.05 python3 -I ts_limits.py DATA_DIR OUT_DIR

Topstep's help centre, read Dec 22 2026: since Dec 16 2026 at most 20 Combines a calendar month WITH the daily loss limit
and 5 WITHOUT; the limit ($1,000 / $2,000 / $3,000) applies to the funded account too and takes $10 / $20 / $30 a month off
the No Activation Fee price; "Traders with Topstep average over $40k in lifetime Payouts before being called up", which
closes every funded account at once.
The figures on the website come from topstep_sim.py, which buys without a monthly limit, knows no daily loss limit and no
call-up. Here the same pool runs again, 12 start dates, last 5 years, Standard payouts, No Activation Fee path:
  published     no limit a month, no call-up (must give topstep_sim.py's pool event for event)
  5 a month     at most 5 purchases in a calendar month, as soon as there is room (so in the first days of the month)
  ... spread    the same, at least 4 sessions between two purchases
  with limit    at most 20 a month, every stop and each day's risk inside the daily loss limit, the lower price
  ... + calls   the same, and after every $40,000 of payouts all funded accounts close and nothing can be funded for 14
                calendar days (nothing is counted for the call-up itself: its payout is not published)
The data here is the rebuilt NQ / S&P file (rebuild_1m.py), not the user's MNQ file: compare the rows with each other.
"""
import csv
import os
import sys
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import research4 as R4  # noqa: E402
import topstep_sim as T  # noqa: E402
import windows as W  # noqa: E402
from account import EvalAccount, FundedAccount  # noqa: E402

DLL = {50: 1000.0, 100: 2000.0, 150: 3000.0}
OFF_PRICE = {50: 10.0, 100: 20.0, 150: 30.0}
CALL, CLOSED = 40000.0, 14
RULES = [("published", None, False, False, 1), ("5 a month", 5, False, False, 1), ("5 a month, spread", 5, False, False, 4),
         ("with the daily limit, 20 a month", 20, True, False, 1),
         ("published + call-ups", None, False, True, 1), ("5 a month + call-ups", 5, False, True, 1),
         ("5 a month, spread + call-ups", 5, False, True, 4), ("with the daily limit, 20 a month + call-ups", 20, True, True, 1)]
_G = {}


def month(S, k):
    return str(np.datetime64(int(S.days[k]), "D"))[:7]


def pool(S, k0, k1, ek, fk, per_month=None, call=None, apart=1, N=5, total=10):
    """research4.sim_pool with a monthly purchase limit and the call-up; events as there, plus ('call', lifetime $)."""
    funded, evals, ev, ready, nid = [], [], [], 0, 0
    bought, paid, closed_until, last = {}, 0.0, -1, -10 ** 6
    for k in range(k0, k1):
        d = S.days[k]
        while ready and len(funded) < N and int(d) >= closed_until:
            nid += 1
            funded.append((FundedAccount(S, **fk), nid))
            ev.append((k, "fund", nid, 0.0))
            ready -= 1
        if total - len(funded) - len(evals) - ready > 0:
            m = month(S, k)
            if (per_month is None or bought.get(m, 0) < per_month) and k - last >= apart:
                bought[m], last = bought.get(m, 0) + 1, k
                nid += 1
                evals.append((EvalAccount(S, **ek), nid, k))
                ev.append((k, "buy", nid, 0.0))
        keep = []
        for f, aid in funded:
            evn, amt = f.step(d)
            if amt > 0:
                ev.append((k, "payout", aid, amt))
                paid += amt
            if evn is None:
                keep.append((f, aid))
            else:
                ev.append((k, "end:" + ("abandoned" if evn == "dead" else evn), aid, 0.0))
        funded = keep
        if call is not None and paid >= call:
            for _, aid in funded:
                ev.append((k, "end:called", aid, 0.0))
            ev.append((k, "call", 0, paid))
            funded, paid, closed_until = [], 0.0, int(d) + CLOSED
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


def _init(dd):
    _G["S"] = T.load("fut", dd)


def _job(a):
    size, rule, off = a
    S = _G["S"]
    _, per, dll, call, apart = RULES[rule]
    k0 = T.start_k(S, "5y", off)
    ek, fk = T.ek(size), T.fk(size, "standard")
    if dll:
        ek = dict(ek, dll=DLL[size])
        fk = dict(fk, day_budget=min(600.0, DLL[size] / (T.TS[size]["mll"] / 1000.0)))
    ev = pool(S, k0, len(S.days), ek, fk, per, CALL if call else None, apart)
    if rule == 0 and off in (0, 25):
        assert ev == R4.sim_pool(S, 5, 10, k0, len(S.days), ek, fk)
    price = T.PRICE["noact"][size]
    try:
        T.PRICE["noact"][size] = price - (OFF_PRICE[size] if dll else 0.0)
        cash = T.cash_flows(S, k0, ev, "noact", size)
    finally:
        T.PRICE["noact"][size] = price
    m = T.summarise_run(S, k0, cash, ev, [("last 5y", W.START5, "2026-12-31")], {"last 5y": W.FULL_YEARS_5Y})
    p = m["periods"]["last 5y"]
    b = {}
    for k, kind, _, _ in ev:
        if kind == "buy":
            b[month(S, k)] = b.get(month(S, k), 0) + 1
    assert per is None or max(b.values()) <= per
    buys = [k for k, kind, _, _ in ev if kind == "buy"]
    assert all(y - x >= apart for x, y in zip(buys, buys[1:]))
    for k, kind, _, v in ev:  # after a call-up: no funded account for 14 days, and at least $40,000 was paid
        if kind == "call":
            assert v >= CALL and not any(kk == "fund" and k < q and int(S.days[q]) < int(S.days[k]) + CLOSED for q, kk, _, _ in ev)
    ms = sorted({month(S, k) for k in range(k0, len(S.days))})
    return dict(M=p["M"], W=p["W"], D=p["D"], gap=p["gap"], paid=p["months_paid"], evals=p["evals_yr"], low=m["cash_low"],
                rate=100.0 * m["evals"]["passed"] / max(1, m["evals"]["passed"] + m["evals"]["failed"]),
                over=100.0 * np.mean([b.get(x, 0) > 5 for x in ms]), most=max(b.values()),
                calls=sum(kind == "call" for _, kind, _, _ in ev))


def main():
    dd, out = sys.argv[1:3]
    assert os.environ.get("ONR_OD_K") == "0.05", "set ONR_OD_K=0.05 (the plan's drive)"
    os.makedirs(out, exist_ok=True)
    jobs = [(s, r, o) for s in T.SIZES for r in range(len(RULES)) for o in T.OFF]
    with Pool(4, initializer=_init, initargs=(dd,)) as pl:
        res = pl.map(_job, jobs, chunksize=2)
    rows = []
    for s in T.SIZES:
        for r, (name, *_rest) in enumerate(RULES):
            x = [res[i] for i, j in enumerate(jobs) if j[0] == s and j[1] == r]
            g = lambda key: float(np.mean([v[key] for v in x]))  # noqa: E731
            rows.append(dict(id=f"{s}-{r}", size=f"{s}K", rule=name, net_per_year_usd=round(g("M")), worst_full_year_usd=round(g("W")),
                             deepest_drop_usd=round(g("D")), longest_gap_months=round(g("gap"), 1), months_with_payout_pct=round(g("paid"), 1),
                             combines_per_year=round(g("evals"), 1), months_over_5_pct=round(g("over"), 1),
                             most_in_a_month=max(v["most"] for v in x), pass_pct=round(g("rate"), 1), most_cash_out_usd=round(g("low")),
                             calls=round(g("calls"), 1)))
    with open(os.path.join(out, "ts_limits.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(out, "ts_limits.txt"), "w") as f:
        for t in ("5 Express Funded Accounts with 5 Combines behind them, one new Combine a session, Standard payouts, No Activation Fee path",
                  "last 5 years (Nov 15 2021 - Nov 20 2026), mean of 12 start dates, on the rebuilt file; the website's figure is on the user's MNQ file",
                  f"{'':6}{'rule':<46}{'a year':>10}{'worst year':>12}{'deepest drop':>14}{'longest wait':>14}{'months paid':>13}{'Combines/yr':>13}{'months > 5':>12}{'pass':>7}{'cash out':>10}{'call-ups':>10}"):
            print(t, file=f)
        for r in rows:
            print(f"{r['size']:<6}{r['rule']:<46}{r['net_per_year_usd']:>10,}{r['worst_full_year_usd']:>12,}{r['deepest_drop_usd']:>14,}"
                  f"{r['longest_gap_months']:>14}{r['months_with_payout_pct']:>12}%{r['combines_per_year']:>13}{r['months_over_5_pct']:>11}%"
                  f"{r['pass_pct']:>6}%{r['most_cash_out_usd']:>10,}{r['calls']:>10}", file=f)
    print(open(os.path.join(out, "ts_limits.txt")).read())


if __name__ == "__main__":
    main()
