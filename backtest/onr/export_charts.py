#!/usr/bin/env python3
"""Every number behind the dashboard's charts, with the costs itemised, at Lucid Flex 50K with the indicator's rules:
the recent window of real MNQ (MNQ_5m_60d.npz; the window is printed when it runs), the study window and every year.

usage: export_charts.py DATA_DIR OUT_DIR [FUT_DATA_DIR REPORT_DIR [REPORT_DIR_ALL]]
  Since Nov 23 2026 every part is the user's MNQ file (prep_mnq.py): DATA_DIR holds its recent window MNQ_5m_60d.npz
  (prep_mnq.py --cut, Sep 9 - Nov 20 2026), NQFUT.npz (the whole file, for the window's first average ranges) and the
  S&P input SPXUSD.npz (spx_clock.py); FUT_DATA_DIR holds NQFUT.npz and SPXUSD.npz. The study window is the last 5
  years from Nov 15 2021, checked against REPORT_DIR (report50k.py's run of the same plan on the same file and window:
  its book by year and its first pool path); every year is one run from the file's first tradable session (Dec 20 2019),
  checked the same way against REPORT_DIR_ALL (report50k.py's run of the plan from that session).
  As before Nov 23 2026: without FUT_DATA_DIR the study window is the last 4 years on the Nasdaq-100 CFD (Nov 14 2022 -
  Nov 13 2026, checked against results_50k<FEE_TAG>, the default plan only) and every year is the CFD's since 2011; with
  FUT_DATA_DIR and no REPORT_DIR_ALL, every year is still the CFD's.
Plan: ONR_EVAL_CONS (the eval's consistency rule, default 0.4; 0.5 = Lucid's paid add-on) and ONR_MAX_PAY (payouts
a funded account takes before it is closed, default 5; 4 = indicator v2.3's default plan), as in report50k.py.

Costs: account.COMM_RT ($1.00) per MNQ round turn (inside every trade's net), Lucid keeps 10% of each payout, and the 50K eval price of
account.RULES per eval ($115 list; ONR_EVAL_FEE_50K sets another, e.g. 88.20 with a discount code). The eval price
changes no trade, only "net to you", so the checks below are on counts and gross amounts.
Commission per trade = the same trade replayed with commission 0, minus the trade with COMM (commission never changes
a fill or a decision of the day, so the two runs take the same trades). The script checks its totals against
mnq_real50k.py and report50k.py before writing.
"""
import csv
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account  # noqa: E402
from account import FEE_TAG, RULES, EvalAccount, FundedAccount, funded_size, run_eval, run_funded  # noqa: E402
from account import is_half  # noqa: E402
from engine import OD_K, PV, Sessions, adr_seed, bracket_exit, load_npz, news_night, rth_sessions  # noqa: E402
from portfolio import pool  # noqa: E402

COMM = account.COMM_RT
FEE = RULES[50]["price"]
SPLIT = 0.9
CONS = float(os.environ.get("ONR_EVAL_CONS", "0.4"))
MAXPAY = int(os.environ.get("ONR_MAX_PAY", "5"))
E_KW = dict(improved=True, comm=COMM, size=50, **({} if CONS == 0.4 else dict(cons=CONS)))
F_KW = dict(adr_ref=350, improved=True, ib_with_drive=True, cycle_rule=True, comm=COMM, size=50, payout_max=True,
            **({} if MAXPAY == 5 else dict(max_pay=MAXPAY)))
LEG = {"on": "Overnight", "pyr": "Pyramid", "ib": "IB breakout"}
WHY = {"stop": "stop", "target": "target", "time": "time exit", "stop-fillbar": "stop (fill bar)", "none": "time exit"}
# the real-MNQ totals mnq_real50k.py prints for the same data, by plan (eval consistency, payouts per account), checked
# before anything is written; read from mnq_real50k.py's output with ONR_EVAL_CONS / ONR_MAX_PAY set, all four runs
# (Nov 28 2026: the user's MNQ file, Sep 9 - Nov 20 2026, 53 sessions, at the user's $1.00 commission, with the S&P
# input from real S&P 500 futures, prep_es.py). No account reached a 4th payout in them, so the payout plan changes
# nothing here. Until Nov 28 (the S&P 500 CFD): 78 trades, +$16,937; (0.4) [1047, 1239], 3, (10, 11427, 16); (0.5)
# [566], 5, (10, 5463, 25).
REAL_BY_PLAN = {(0.4, 5): dict(trades=77, net=15719, slot_payouts=[822, 763], slot_evals=1, pool=(10, 7924, 10)),
                (0.4, 4): dict(trades=77, net=15719, slot_payouts=[822, 763], slot_evals=1, pool=(10, 7924, 10)),
                (0.5, 5): dict(trades=77, net=15719, slot_payouts=[557], slot_evals=4, pool=(10, 12787, 21)),
                (0.5, 4): dict(trades=77, net=15719, slot_payouts=[557], slot_evals=4, pool=(10, 12787, 21))}
# Dec 3 2026: the same 53 sessions at drive 0.05 (ONR_OD_K=0.05, the indicator's default since v2.7.4), from
# mnq_real50k.py's output for all four runs: 82 trades, +$15,049; (0.4) no payout in the one-account path (its funded
# accounts were abandoned below the $400 cushion), 4 evals, pool (10, 8822, 18); (0.5) [578], 6 evals, (10, 8435, 16).
# The table above is drive 0.10's (mnq_real50k.py reproduces it at ONR_OD_K=0.10 on the same files).
REAL_BY_PLAN_K05 = {(0.4, 5): dict(trades=82, net=15049, slot_payouts=[], slot_evals=4, pool=(10, 8822, 18)),
                    (0.4, 4): dict(trades=82, net=15049, slot_payouts=[], slot_evals=4, pool=(10, 8822, 18)),
                    (0.5, 5): dict(trades=82, net=15049, slot_payouts=[578], slot_evals=6, pool=(10, 8435, 16)),
                    (0.5, 4): dict(trades=82, net=15049, slot_payouts=[578], slot_evals=6, pool=(10, 8435, 16))}
assert OD_K in (0.05, 0.10), f"no real-MNQ reference figures for drive {OD_K}"
if OD_K == 0.05:
    REAL_BY_PLAN = REAL_BY_PLAN_K05
REAL = REAL_BY_PLAN[(CONS, MAXPAY)]
ORD = {1: "1st", 2: "2nd", 3: "3rd"}

# ---- cost bookkeeping: wrap the leg functions the account module calls (results are passed through unchanged)
TRADES = []   # (gross, net, exit reason) of each funded-leg trade, in call order
PAID = [0.0]  # commission paid by every account, evals included


def _wrap(fn):
    def w(*a, **kw):
        res = fn(*a, **kw)
        if res is None or res[1] == "both-skip":
            return res
        gross = fn(*a, **dict(kw, comm=0.0))[0]
        TRADES.append((gross, res[0], res[1]))
        PAID[0] += gross - res[0]
        return res
    return w


account.funded_on = _wrap(account.funded_on)
account.pyramid = _wrap(account.pyramid)
account.ib_breakout = _wrap(account.ib_breakout)
_eval_bracket = account.eval_bracket


def _eval_bracket_paid(*a, **kw):
    res = _eval_bracket(*a, **kw)  # an eval trade always follows: n contracts x commission (positional arg 7)
    PAID[0] += res[0] * (a[7] if len(a) > 7 else kw.get("comm", 1.0))
    return res


account.eval_bracket = _eval_bracket_paid


def day(d):
    return str(np.datetime64(int(d), "D"))


def r2(x):
    return round(float(x), 2) + 0.0  # + 0.0 turns -0.0 into 0.0


def write(out, name, cols, rows):
    with open(os.path.join(out, name + ".csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        w.writerows(rows)
    print(f"  {name}.csv: {len(rows)} rows")


def book(S, ks):
    """One funded 50K account trading every session with the full day budget (a fresh account each day)."""
    trades, days, cum = [], [], 0.0
    for k in ks:
        d = S.days[k]
        adr = S.S[d]["adr"]
        rec = []
        TRADES.clear()
        FundedAccount(S, record=rec, **F_KW).step(d)
        assert len(rec) == len(TRADES), (day(d), rec, TRADES)
        n = funded_size(adr, 350.0 * 2, nmax=RULES[50]["fundmax"]) if not np.isnan(adr) else 0
        g_day = c_day = n_day = 0.0
        for (_, leg, side, net), (gross, net2, why) in zip(rec, TRADES):
            assert abs(net - net2) < 1e-9
            comm = gross - net
            cum += net
            g_day += gross
            c_day += comm
            n_day += net
            trades.append([len(trades) + 1, day(d), LEG[leg], "BUY" if side > 0 else "SELL", int(round(comm / COMM)),
                           WHY.get(why, why), r2(gross), r2(-comm), r2(net), r2(cum)])
        days.append([day(d), r2(adr) if not np.isnan(adr) else "", n, len(rec), r2(g_day), r2(-c_day), r2(n_day), r2(cum)])
    return trades, days


def eval_plan(S, ks):
    """The eval plan session by session, as the indicator draws it in its EVAL phase for an eval with its full bracket
    (cushion $2,000, no profit yet): the 18:10 ET overnight trade when there is a signal and it is not a news night,
    otherwise the 09:35 opening drive (not on half days); one trade a session (account.EvalAccount.step)."""
    rows, cum = [], 0.0
    for k in ks:
        d = S.days[k]
        r = S.S[d]
        adr = r["adr"]
        if np.isnan(adr):
            continue
        so, sd_ = S.on_side(d), S.od_side(d)
        if so != 0 and not news_night(d):
            leg, side, rec = "Overnight (ON), 18:10 ET", so, r["on"]
        elif sd_ != 0 and not is_half(d):
            leg, side, rec = "Opening drive (OD), 09:35 ET", sd_, r["od"]
        else:
            continue
        n, stop_pts, tgt_pts = _eval_bracket(adr, 2000.0, 0.0, 0.0, CONS, 1.0, True, COMM, 50)
        E = rec["E"]
        px, why = bracket_exit(rec["w"], side, E, stop_pts, tgt_pts)
        gross = (px - E) * side * n * PV
        net = gross - n * COMM
        cum += net
        rows.append([len(rows) + 1, day(d), leg, "BUY" if side > 0 else "SELL", n, r2(E), r2(E - side * stop_pts),
                     r2(E + side * tgt_pts), r2(px), WHY.get(why, why), r2(gross), r2(-n * COMM), r2(net), r2(cum)])
    return rows


def journey(S, k0, k1):
    """One account slot from session k0: buy an eval, trade it, fund it, take every payout, start over when it ends.
    Daily rows: phase, account P&L vs its start (after payouts), payout requested, your cash (90% of payouts - fees)."""
    rows, cash, k, nacct = [], 0.0, k0, 0
    while k < k1:
        nacct += 1
        ev = EvalAccount(S, **E_KW)
        cash -= FEE
        bought = True
        res = None
        while k < k1:
            res = ev.step(S.days[k])
            if res == "dead":
                break
            rows.append([day(S.days[k]), f"eval {nacct}", r2(ev.pnl), 0.0, 1 if bought else 0, r2(cash),
                         {"pass": "eval passed", "fail": "eval failed"}.get(res, "")])
            bought = False
            k += 1
            if res is not None:
                break
        if res != "pass":
            if res is None:
                break
            continue
        fu = FundedAccount(S, **F_KW)
        while k < k1:
            evn, amt = fu.step(S.days[k])
            if evn == "dead":
                rows[-1][6] = (rows[-1][6] + "; " if rows[-1][6] else "") + "funded account abandoned (cushion below $400)"
                break
            cash += SPLIT * amt
            note = f"payout {fu.npay} requested" if amt > 0 else ""
            if evn == "done":
                note += ("; 5th payout: account finished" if MAXPAY == 5
                         else f"; {ORD.get(MAXPAY, f'{MAXPAY}th')} payout taken: account closed (the payout plan)")
            elif evn == "blown":
                note = "max loss hit: account closed"
            rows.append([day(S.days[k]), f"funded {nacct}", r2(fu.pnl), r2(amt), 0, r2(cash), note.strip("; ")])
            k += 1
            if evn is not None:
                break
    return rows


def pool_rows(S, k0, k1):
    PAID[0] = 0.0
    run = pool(S, k_start=k0, k_stop=k1, eval_kw=E_KW, funded_kw=F_KW)
    paid = PAID[0]
    by = {}
    for k, _, a in run["payouts"]:
        x = by.setdefault(k, [0, 0.0, 0])
        x[0] += 1
        x[1] += a
    for k in run["eval_buys"]:
        by.setdefault(k, [0, 0.0, 0])[2] += 1
    rows, cum = [], 0.0
    for k in range(k0, k1):
        npay, amt, nev = by.get(k, [0, 0.0, 0])
        net = SPLIT * amt - FEE * nev
        cum += net
        rows.append([day(S.days[k]), npay, r2(amt), r2(-(1 - SPLIT) * amt), nev, r2(-FEE * nev), r2(net), r2(cum)])
    gross = sum(a for _, _, a in run["payouts"])
    return rows, dict(payouts=len(run["payouts"]), gross=gross, evals=len(run["eval_buys"]), paid=paid,
                      net=SPLIT * gross - FEE * len(run["eval_buys"]))


def every_year(S, out, at, ad, ap, ja, ev, fu):
    """years_all.csv (one row per calendar year plus 'All'), months_all.csv and the full-history single figures.
    at/ad: one funded account's trades/sessions; ap: 5 funded + evals by session; ja: one account slot by session;
    ev/fu: an eval / a funded account started on every session (results by start year)."""
    yof = lambda d: d[:4]  # noqa: E731
    years = sorted({yof(x[0]) for x in ad})
    sy = {k: day(S.days[k])[:4] for k in ev}

    def stats(y):
        sel = (lambda d: yof(d) == y) if y else (lambda d: True)
        tr = [t for t in at if sel(t[1])]
        dd_ = [x for x in ad if sel(x[0])]
        traded = np.array([x[6] for x in dd_ if x[3] > 0])
        run = np.cumsum([x[6] for x in dd_])
        drop = float((run - np.maximum.accumulate(np.r_[0.0, run])[1:]).min()) if len(run) else 0.0
        legs = {name: sum(t[8] for t in tr if t[2] == name) for name in ("Overnight", "Pyramid", "IB breakout")}
        adr = [x[1] for x in dd_ if x[1] != ""]
        mnq = [x[2] for x in dd_ if x[2]]
        done = [r for k, r in ev.items() if (not y or sy[k] == y) and r["result"] != "open"]
        passed = [r["days"] for r in done if r["result"] == "pass"]
        fr = [r for k, r in fu.items() if (not y or sy[k] == y) and r["result"] != "open"]
        pp = [x for x in ap if sel(x[0])]
        months = sorted({x[0][:7] for x in pp})
        paid_m = {x[0][:7] for x in pp if x[1] > 0}
        sj = [x for x in ja if sel(x[0])]
        s_pay = [x[3] for x in sj if x[3] > 0]
        s_ev = sum(x[4] for x in sj)
        first, last = pd_(dd_[0][0]), pd_(dd_[-1][0])
        return [y or "All", f"{first:%b} {first.day}" + ("" if y else f" {first.year}") + f" - {last:%b} {last.day}"
                + ("" if y else f" {last.year}"), len(dd_),
                len(tr), round(100 * np.mean([t[8] > 0 for t in tr]), 1) if tr else 0.0,
                round(sum(t[6] for t in tr)), round(sum(t[7] for t in tr)), round(sum(t[8] for t in tr)),
                round(legs["Overnight"]), round(legs["Pyramid"]), round(legs["IB breakout"]),
                round(float(np.mean(adr)), 1), round(float(np.mean(mnq)), 2), len(traded),
                round(100 * np.mean(traded > 0), 1), round(100 * np.mean(traded >= RULES[50]["qday"]), 1),
                round(float(traded.max())), round(float(traded.min())), round(drop),
                len(done), round(100 * len(passed) / len(done), 1) if done else 0.0,
                float(np.median(passed)) if passed else 0.0,
                len(fr), round(100 * np.mean([len(r["payouts"]) > 0 for r in fr]), 1) if fr else 0.0,
                round(float(np.mean([len(r["payouts"]) for r in fr])), 2) if fr else 0.0,
                round(float(np.mean([sum(r["amounts"]) for r in fr]))) if fr else 0,
                sum(x[1] for x in pp), round(sum(x[2] for x in pp)), round(sum(x[3] for x in pp)), sum(x[4] for x in pp),
                round(sum(x[5] for x in pp)), round(sum(x[6] for x in pp)), round(100 * len(paid_m) / len(months), 1),
                len(s_pay), s_ev, round(SPLIT * sum(s_pay) - FEE * s_ev)]

    cols = ["year", "period", "sessions", "trades", "win_pct", "gross_usd", "commission_usd", "net_usd", "overnight_usd",
            "pyramid_usd", "ib_usd", "avg_range_points", "avg_mnq_per_leg", "days_traded", "days_positive_pct",
            "days_qualifying_pct", "best_day_usd", "worst_day_usd", "deepest_drop_usd", "evals_started", "eval_pass_pct",
            "eval_median_sessions", "funded_started", "funded_paid_pct", "funded_avg_payouts", "funded_avg_payout_usd",
            "pool_payouts", "pool_payouts_usd", "pool_lucid_usd", "pool_evals", "pool_fees_usd", "pool_net_usd",
            "pool_months_paid_pct", "slot_payouts", "slot_evals", "slot_net_usd"]
    rows = [stats(y) for y in years] + [stats(None)]
    write(out, "years_all", cols, rows)

    # months: one funded account, 5 funded + evals, one account slot
    mo = {}
    for x in ad:
        m = mo.setdefault(x[0][:7], dict(sessions=0, trades=0, net=0.0, run=0.0))
        m["sessions"] += 1
        m["trades"] += x[3]
        m["net"] += x[6]
        m["run"] = x[7]
    for x in ap:
        m = mo[x[0][:7]]
        m["pp"] = m.get("pp", 0) + x[1]
        m["pu"] = m.get("pu", 0.0) + x[2]
        m["pe"] = m.get("pe", 0) + x[4]
        m["pn"] = m.get("pn", 0.0) + x[6]
        m["pr"] = x[7]
    for x in ja:
        mo[x[0][:7]]["cash"] = x[5]
    write(out, "months_all", ["month", "sessions", "trades", "net_usd", "running_net_usd", "pool_payouts", "pool_payouts_usd",
                              "pool_evals", "pool_net_usd", "pool_running_usd", "slot_cash_usd"],
          [[k, m["sessions"], m["trades"], r2(m["net"]), r2(m["run"]), m.get("pp", 0), round(m.get("pu", 0.0)),
            m.get("pe", 0), round(m.get("pn", 0.0)), round(m.get("pr", 0.0)), round(m.get("cash", 0.0))] for k, m in sorted(mo.items())])
    yr = rows[:-1]
    full = yr[1:-1]  # the run's first and last calendar years are partial (it starts and ends mid-year)
    span = (pd_(ad[-1][0]) - pd_(ad[0][0])).days / 365.25
    tot = rows[-1]
    return [["all", "all_years_n", "Calendar years in the backtest", len(yr), "count", ""],
            ["all", "all_years_pos", "Years one funded account ended positive", sum(r[7] > 0 for r in yr), "count", ""],
            ["all", "all_book_net", "One funded account, all years, after commission", tot[7], "usd", ""],
            ["all", "all_book_year", "One funded account, per year", tot[7] / span, "usd", ""],
            ["all", "all_book_comm", "Commission paid, one funded account, all years", -tot[6], "usd", ""],
            ["all", "all_book_trades", "Trades, one funded account, all years", tot[3], "count", ""],
            ["all", "all_best_year", f"Best full year ({full[0][0]}-{full[-1][0]}), one funded account", max(r[7] for r in full), "usd", ""],
            ["all", "all_worst_year", f"Worst full year ({full[0][0]}-{full[-1][0]}), one funded account", min(r[7] for r in full), "usd", ""],
            ["all", "all_pool_net", "5 funded + evals, all years, net to you", tot[31], "usd", ""],
            ["all", "all_pool_year", "5 funded + evals, per year", tot[31] / span, "usd", ""],
            ["all", "all_pool_years_pos", "Years the 5 funded accounts ended positive", sum(r[31] > 0 for r in yr), "count", ""],
            ["all", "all_slot_net", "One account slot, all years, net to you", tot[35], "usd", ""],
            ["all", "all_eval_rate", "Eval pass rate, all years", tot[20], "pct", ""],
            ["all", "all_funded_paid", "Funded accounts reaching a payout, all years", tot[23], "pct", ""]]


def pd_(s):
    import datetime
    return datetime.date.fromisoformat(s)


def main(dd, out, fd=None, report_dir=None, report_all=None):
    os.makedirs(out, exist_ok=True)
    TC = ["trade", "date", "trade_type", "side", "mnq_traded", "exit", "gross_usd", "commission_usd", "net_usd",
          "running_net_usd"]
    DC = ["date", "adr_points", "mnq_per_leg", "trades", "gross_usd", "commission_usd", "net_usd", "running_net_usd"]
    JC = ["date", "phase", "account_pnl_usd", "payout_usd", "eval_bought", "your_cash_usd", "event"]
    PC = ["date", "payouts", "payouts_usd", "lucid_share_usd", "evals_bought", "eval_fees_usd", "net_usd", "running_net_usd"]

    # ================= 60 days of real MNQ futures
    mnq = load_npz(os.path.join(dd, "MNQ_5m_60d.npz"))
    own = rth_sessions(*mnq)
    src = adr_seed(dd, own)
    R = Sessions(mnq, load_npz(os.path.join(dd, "SPXUSD.npz")), tf=5, adr_src=src)
    m0 = int(np.argmax([not np.isnan(R.S[d]["adr"]) and not np.isnan(R.S[d]["score"]) for d in R.days]))
    kr = range(m0, len(R.days))
    print(f"real MNQ: {day(R.days[m0])} -> {day(R.days[-1])}, {len(kr)} sessions")
    rt, rd = book(R, kr)
    assert abs(sum(t[8] for t in rt) - REAL["net"]) < 1.0 and len(rt) == REAL["trades"], (len(rt), sum(t[8] for t in rt))
    write(out, "real_trades", TC, rt)
    write(out, "real_days", DC, rd)
    write(out, "real_eval_trades", ["trade", "date", "trade_type", "side", "mnq", "entry", "stop", "target", "exit_price",
                                    "exit", "gross_usd", "commission_usd", "net_usd", "running_net_usd"], eval_plan(R, kr))
    ev = [(k, run_eval(R, k, **E_KW)) for k in kr]
    write(out, "real_evals", ["start_date", "result", "sessions", "trades", "end_date"],
          [[day(R.days[k]), r["result"], r["days"], r["trades"], day(R.days[min(r["k_end"], len(R.days) - 1)])] for k, r in ev])
    PAID[0] = 0.0
    ja = journey(R, m0, len(R.days))
    j_paid = PAID[0]
    j_pay = [x[3] for x in ja if x[3] > 0]
    slot_cash = SPLIT * sum(j_pay) - FEE * REAL["slot_evals"]
    assert [round(p) for p in j_pay] == REAL["slot_payouts"] and abs(ja[-1][5] - slot_cash) < 0.01, (j_pay, ja[-1], slot_cash)
    assert sum(x[4] for x in ja) == REAL["slot_evals"], ja
    write(out, "real_account", JC, ja)
    rp, rs = pool_rows(R, m0, len(R.days))
    assert (rs["payouts"], round(rs["gross"]), rs["evals"]) == REAL["pool"] and abs(rs["net"] - (SPLIT * rs["gross"] - FEE * rs["evals"])) < 0.01, rs
    write(out, "real_pool", PC, rp)

    # ================= the study window: the last 4 years on the CFD, or the last 5 years on real NQ futures
    if report_all is None:  # every year on the CFD (before Nov 23 2026)
        S = Sessions(load_npz(os.path.join(dd, "NSXUSD.npz")), load_npz(os.path.join(dd, "SPXUSD.npz")), tf=1)
    if fd is None:
        assert (CONS, MAXPAY) == (0.4, 5), "the CFD 4-year study is checked against results_50k: the default plan only"
        ST, NY, SS = "4y", 4, S
        k4 = int(np.searchsorted(SS.days, np.datetime64("2022-11-14").astype(int)))
    else:
        ST, NY = "5y", 5
        SS = Sessions(load_npz(os.path.join(fd, "NQFUT.npz")), load_npz(os.path.join(fd, "SPXUSD.npz")), tf=5)
        k4 = int(np.searchsorted(SS.days, np.datetime64("2021-11-15").astype(int)))
        if report_all is not None:
            S = SS  # every year: the same MNQ file, from its first tradable session
    k4s = range(k4, len(SS.days))
    print(f"study window ({ST}): {day(SS.days[k4])} -> {day(SS.days[-1])}, {len(k4s)} sessions")
    bt, bd = book(SS, k4s)
    by_year = {}
    for t in bt:
        by_year[t[1][:4]] = by_year.get(t[1][:4], 0.0) + t[8]
    if fd is None:
        want = {"2022": 4044, "2023": -3204, "2024": 27634, "2025": 15355, "2026": 35600}  # years.csv book_net_usd
        first = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_50k" + FEE_TAG, "summary.json")))
    else:  # report50k.py's run of this plan on the same series and window
        first = json.load(open(os.path.join(report_dir, "summary.json")))
        assert first["nq_file"] == "NQFUT.npz" and first["nq_bar_minutes"] == 5 and first["window"][0] == "2021-11-15", first
        assert first["window"][1] == day(SS.days[-1]) and first["eval_price"] == FEE, (first["window"], first["eval_price"])
        assert first.get("eval_consistency", 0.4) == CONS and first.get("max_payouts_per_account", 5) == MAXPAY, first
        want = {r["year"]: float(r["net_usd"]) for r in csv.DictReader(open(os.path.join(report_dir, "book_years.csv")))}
        assert sorted(want) == sorted(by_year), (sorted(want), sorted(by_year))
    assert all(abs(by_year[y] - v) < 1.0 for y, v in want.items()), (by_year, want)
    write(out, "book_trades", TC, bt)
    write(out, "book_days", DC, bd)
    bp, bs = pool_rows(SS, k4, len(SS.days))
    assert abs(bs["net"] - first["pool"]["first_path_total"]) < 2.0, (bs, first["pool"]["first_path_total"])  # report50k.py, same price
    PAID[0] = 0.0
    js = journey(SS, k4, len(SS.days))
    s_paid = PAID[0]
    write(out, f"slot_{ST}", JC, js)

    # ================= every year: one continuous run from the first tradable session (the MNQ file's Dec 20 2019; on the
    # CFD, before Nov 23 2026, its first full session of 2011)
    k0 = int(np.argmax([not np.isnan(S.S[d]["adr"]) and not np.isnan(S.S[d]["score"]) for d in S.days]))
    ka = range(k0, len(S.days))
    print(f"every year: {day(S.days[k0])} -> {day(S.days[-1])}, {len(ka)} sessions")
    at, ad = book(S, ka)
    yr_net = {}
    for t in at:
        yr_net[t[1][:4]] = yr_net.get(t[1][:4], 0.0) + t[8]
    if report_all is None:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_50k", "book_years_full_history.csv")) as f:
            for r in csv.DictReader(f):  # report50k.py's yearly totals of the same account
                assert abs(yr_net[r["year"]] - float(r["net_usd"])) < 1.0, (r, yr_net[r["year"]])
    else:  # report50k.py's run of this plan on the same file from the same first session
        fa = json.load(open(os.path.join(report_all, "summary.json")))
        assert fa["nq_file"] == "NQFUT.npz" and fa["nq_bar_minutes"] == 5 and fa["window"] == [day(S.days[k0]), day(S.days[-1])], fa["window"]
        assert fa["eval_price"] == FEE and fa.get("eval_consistency", 0.4) == CONS, (fa["eval_price"], fa.get("eval_consistency"))
        assert fa.get("max_payouts_per_account", 5) == MAXPAY, fa
        want_all = {r["year"]: float(r["net_usd"]) for r in csv.DictReader(open(os.path.join(report_all, "book_years.csv")))}
        assert sorted(want_all) == sorted(yr_net) and all(abs(yr_net[y] - v) < 1.0 for y, v in want_all.items()), (want_all, yr_net)
    write(out, "all_trades", TC, at)
    write(out, "all_days", DC, ad)
    ap, aps = pool_rows(S, k0, len(S.days))
    if report_all is not None:
        assert abs(aps["net"] - fa["pool"]["first_path_total"]) < 2.0, (aps, fa["pool"]["first_path_total"])
    PAID[0] = 0.0
    ja_all = journey(S, k0, len(S.days))
    a_paid = PAID[0]
    write(out, "slot_all", JC, [x for x in ja_all if x[3] > 0 or x[4] or x[6]] + [ja_all[-1]])
    ev_all = {k: run_eval(S, k, **E_KW) for k in ka}
    fu_all = {k: run_funded(S, k, **F_KW) for k in ka}
    all_k = every_year(S, out, at, ad, ap, ja_all, ev_all, fu_all)

    # ================= costs, side by side
    def jsum(rows):
        pay = sum(x[3] for x in rows)
        ev_n = sum(x[4] for x in rows)
        return pay, ev_n

    rpay, rev = jsum(ja)
    spay, sev = jsum(js)
    apay, aev = jsum(ja_all)
    cost = []

    def block(item_id, setup, item, a, b, c):
        cost.append([item_id, setup, item, round(a), round(b), round(c)])  # whole dollars, as the page prints them

    bk = "One funded account, every session"
    block("book_gross", bk, "Trading profit before commission", sum(t[6] for t in rt), sum(t[6] for t in bt), sum(t[6] for t in at))
    block("book_comm", bk, f"Commission at ${COMM:.2f} per MNQ round turn", sum(t[7] for t in rt), sum(t[7] for t in bt),
          sum(t[7] for t in at))
    block("book_net", bk, "Trading profit after commission", sum(t[8] for t in rt), sum(t[8] for t in bt), sum(t[8] for t in at))
    sl = "One account slot (new eval whenever one ends)"
    block("slot_payouts", sl, "Payouts requested", rpay, spay, apay)
    block("slot_lucid", sl, "Lucid's 10% share", -(1 - SPLIT) * rpay, -(1 - SPLIT) * spay, -(1 - SPLIT) * apay)
    block("slot_fees", sl, f"Eval fees at ${FEE:,.2f}".replace(".00", ""), -FEE * rev, -FEE * sev, -FEE * aev)
    block("slot_net", sl, "Net to you", SPLIT * rpay - FEE * rev, SPLIT * spay - FEE * sev, SPLIT * apay - FEE * aev)
    block("slot_comm", sl, "Commission paid in the accounts (already taken out before the payouts)", -j_paid, -s_paid, -a_paid)
    pl = "5 funded accounts + evals"
    block("pool_payouts", pl, "Payouts requested", rs["gross"], bs["gross"], aps["gross"])
    block("pool_lucid", pl, "Lucid's 10% share", -(1 - SPLIT) * rs["gross"], -(1 - SPLIT) * bs["gross"], -(1 - SPLIT) * aps["gross"])
    block("pool_fees", pl, f"Eval fees at ${FEE:,.2f}".replace(".00", ""), -FEE * rs["evals"], -FEE * bs["evals"], -FEE * aps["evals"])
    block("pool_net", pl, "Net to you", rs["net"], bs["net"], aps["net"])
    block("pool_comm", pl, "Commission paid in the accounts (already taken out before the payouts)", -rs["paid"], -bs["paid"],
          -aps["paid"])
    write(out, "costs", ["item_id", "setup", "item", "real_60d_usd", f"last_{ST}_usd", "all_years_usd"], cost)

    # ================= single figures for the new sections
    rn = np.array([t[8] for t in rt])
    dn = np.array([x[6] for x in rd if x[3] > 0])
    done = [r for _, r in ev if r["result"] != "open"]
    npass = sum(r["result"] == "pass" for r in done)
    legs = {}
    for t in rt:
        legs.setdefault(t[2], []).append(t[8])
    d0, d1 = (pd_(day(R.days[kr[i]])) for i in (0, -1))
    span = f"{d0:%b} {d0.day} - {d1:%b} {d1.day} {d1.year}"  # e.g. "Sep 9 - Nov 20 2026"
    K = [["real", "real_sessions", "Sessions in the window", len(kr), "count", span],
         ["real", "real_trades", "Trades, one funded account", len(rt), "count", ""],
         ["real", "real_win", "Winning trades", 100 * np.mean(rn > 0), "pct", ""],
         ["real", "real_net", "Trading profit after commission", rn.sum(), "usd", ""],
         ["real", "real_comm", "Commission paid", -sum(t[7] for t in rt), "usd", ""],
         ["real", "real_days_traded", "Days with a trade", len(dn), "count", ""],
         ["real", "real_days_pos", "Traded days positive", 100 * np.mean(dn > 0), "pct", ""],
         ["real", "real_best_day", "Best day", dn.max(), "usd", ""],
         ["real", "real_worst_day", "Worst day", dn.min(), "usd", ""],
         ["real", "real_evals_done", "Evals finished", len(done), "count", "one started every session"],
         ["real", "real_evals_pass", "Evals passed", npass, "count", ""],
         ["real", "real_eval_rate", "Eval pass rate", 100 * npass / len(done), "pct", ""],
         ["real", "real_slot_net", f"Net to you, one account bought {d0:%b} {d0.day}", SPLIT * rpay - FEE * rev, "usd", ""],
         ["real", "real_slot_payouts", f"Payouts, one account bought {d0:%b} {d0.day}", len([x for x in ja if x[3] > 0]), "count", ""],
         ["real", "real_pool_net", "Net to you, 5 funded accounts + evals", rs["net"], "usd", ""],
         ["real", "real_pool_payouts", "Payouts, 5 funded accounts + evals", rs["payouts"], "count", ""],
         ["real", "real_pool_evals", "Evals bought, 5 funded accounts + evals", rs["evals"], "count", ""],
         [ST, "book_commission", f"Commission paid, one funded account, {NY} years", -sum(t[7] for t in bt), "usd", ""],
         [ST, "book_trades_n", f"Trades, one funded account, {NY} years", len(bt), "count", ""],
         [ST, "pool_total_net", f"Net to you, 5 funded + evals, {NY} years", bs["net"], "usd", ""],
         [ST, "pool_total_payouts", f"Payouts, 5 funded + evals, {NY} years", bs["payouts"], "count", ""],
         [ST, "pool_total_evals", f"Evals bought, 5 funded + evals, {NY} years", bs["evals"], "count", ""]]
    for name, v in sorted(legs.items()):
        key = {"Overnight": "on", "Pyramid": "pyr", "IB breakout": "ib"}[name]
        v = np.array(v)
        K.append(["real", f"real_{key}_n", f"{name} trades", len(v), "count", ""])
        K.append(["real", f"real_{key}_win", f"{name} winners", 100 * np.mean(v > 0), "pct", ""])
        K.append(["real", f"real_{key}_net", f"{name} net", v.sum(), "usd", ""])
    K += all_k
    shown = {"usd": lambda v: round(v), "pct": lambda v: round(v, 1), "count": lambda v: int(round(v))}  # as printed
    addon = float(os.environ.get("ONR_ADDON_FEE_50K", "0"))  # the part of FEE that pays for the add-on (the note only)
    price_row = ["setup", "eval_price", "Eval price, Lucid Flex 50K, used for every figure", FEE, "usd",
                 "Lucid's list price" if FEE == 115.0 else
                 f"${FEE - addon:.2f} with a discount code + ${addon:.0f} for the 50% consistency add-on; list price $115"
                 if addon else "with a discount code; list price $115"]
    write(out, "real_kpis", ["section", "metric", "label", "value", "unit", "note"],
          [[a, b, c, shown[u](v), u, n] for a, b, c, v, u, n in K] + [price_row])
    lg = []
    for name in ("Overnight", "Pyramid", "IB breakout"):
        sel = [t for t in rt if t[2] == name]
        lg.append([name, len(sel), round(100 * np.mean([t[8] > 0 for t in sel]), 1), round(sum(t[6] for t in sel)),
                   round(sum(t[7] for t in sel)), round(sum(t[8] for t in sel))])
    lg.append(["All trades", len(rt), round(100 * np.mean([t[8] > 0 for t in rt]), 1), round(sum(t[6] for t in rt)),
               round(sum(t[7] for t in rt)), round(sum(t[8] for t in rt))])
    write(out, "real_legs", ["trade_type", "trades", "win_pct", "gross_usd", "commission_usd", "net_usd"], lg)
    print(f"checks passed at ${FEE:.2f} an eval (eval consistency {CONS:.0%}, {MAXPAY} payouts an account): real "
          f"{REAL['trades']} trades {REAL['net']:+,.0f}; account payouts {REAL['slot_payouts']}, net {slot_cash:,.2f}; pool "
          f"(payouts, gross, evals) {REAL['pool']}; {NY}-year book by year = report50k's; {NY}-year pool net = report50k's "
          f"{first['pool']['first_path_total']:,.0f}"
          + (f"; every year's book by year and pool net = report50k's from {day(S.days[k0])}" if report_all else ""))


if __name__ == "__main__":
    main(*sys.argv[1:6])
