#!/usr/bin/env python3
"""Round 62, checked a second time: the business written again in plain Python from the rules' text (PREREG_R62.md and round 60's README
section), with accounts as objects, against r60_sim.run_plan. Only one account's day (eval_step, fund_step: checked in r60_check.py) is
shared.

Also checked: the mixed pace of r60_cap.py (a Lucid 25K every 7 sessions from your own money, every 3 from the business).

usage: ONR_OD_K=0.05 python3 -I r62_check.py DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES A PLAN]"""
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_scale as R  # noqa: E402
import r60_sim as M  # noqa: E402
import r61_gold as G  # noqa: E402
import r62_order as O  # noqa: E402


class Account:
    def __init__(self, kind, rules, day):
        self.kind, self.rules, self.day, self.stage = kind, rules, day, "evaluation"
        self.book, self.paid_months, self.orb = np.zeros(6), 1, 0


class Firm:
    def __init__(self, ladder, trades):
        self.ladder, self.step, self.buys, self.trades = ladder, 0, False, trades
        self.accounts, self.passed = [], []                       # in the order bought; in the order passed
        self.lifetime, self.shut_until, self.places = 0.0, -1, 5

    def of_kind(self, kind):
        return sum(a.kind.split("/")[0] == kind.split("/")[0] for a in self.accounts)


def business(D, q, rec, call, limit, months=36, mixed=None, topstep_ladder=None, enough_at=2000.0, open_at_most=5, waits=False, log=None, third=None, tax=0.30, price25=None):
    """the plan's rules, one session after another; returns (money, own money, payouts, evaluation fees) by month, the month of the
    first payout and the number of evaluations bought; mixed: (sessions between purchases of your own money, of the business).
    Round 63: topstep_ladder: other account types there; enough_at: your own money pays until the business has this much after its first
    payout; open_at_most: accounts of the first firm until the first payout; waits: the flaw that round 63 repaired (your own money is at
    its limit, payouts are there, and nothing is bought); log: a dict that gets the day on which each step comes (the second firm joins, a firm's
    50K and 150K) and your own money in all up to the first payout.
    Round 64: third: (day, cash) from which on a third firm with Lucid's accounts and rules is bought by the business; tax: the share of a payout set aside;
    price25: another price of the Lucid 25K evaluation"""
    log = {} if log is None else log
    first, second, join = q
    T = {n: r.copy() for n, r in M.ALL.items()}
    T["T50n"][M.PERMONTH] = T["T150n"][M.PERMONTH] = 5
    if price25 is not None:
        T["L25f"][M.FLAT] = price25
    pocket_buys, pace = O.FIRST[first][0], O.FIRST[first][1]
    pace, pace_business = mixed or (pace, pace)
    lucid_first = first.startswith("L")
    lucid = [pocket_buys if lucid_first else "L25f", "L50f", "L150f"]
    top = topstep_ladder or [O.FIRST[second][0] if lucid_first else pocket_buys, "T50d", "T150d"]
    A, Z = (Firm(lucid, True), Firm(top, False)) if lucid_first else (Firm(top, True), Firm(lucid, True))
    A.buys = True
    Y = Firm(["L25f", "L50f", "L150f"], False)                    # the third firm: nothing happens there without `third`
    topstep = Z if lucid_first else A
    home = A if lucid_first else Z
    start = Account("L25f", T["L25f"], -1)
    start.stage = "funded"
    home.accounts.append(start)

    price = lambda n: T[n][M.FLAT] + T[n][M.MONTHLY]                                # noqa: E731
    money, mine, gross, fees = 0.0, 0.0, 0.0, 0.0
    pocket_phase, enough, ten_places, orb = True, False, False, False
    first_day, last_buy, count, table = None, -10 ** 9, 0, np.full((months, 4), np.nan)
    month_buys = {}
    cal, mon = D.day, D.mon
    n = min(len(rec), int(np.searchsorted(cal, cal[0] + months * 30.44)))
    tup = D.tup()

    def wanted(firm, kind, base):
        """what the business must hold to buy one: its price, the next bills there, and what the step keeps"""
        x = price(kind) + sum(a.rules[M.MONTHLY] for a in firm.accounts if a.stage == "evaluation")
        if base and kind == "L25f" and (firm is A or firm is Y):
            return max(90.0, x)
        return x + (500.0 if base else {"50": 3000.0, "15": 5400.0}[kind[1:3]])

    for k in range(n):
        r, d, mo = int(rec[k]), int(cal[k]), int(mon[k])
        age = d - int(cal[0])
        early = age < 272.5
        for firm in (A, Z, Y):
            if not firm.trades:
                continue
            while d >= firm.shut_until and firm.passed and sum(a.stage == "funded" for a in firm.accounts) < 5:
                a = firm.passed.pop(0)
                a.stage, a.day, a.book[:] = "funded", d, 0.0
                a.orb = 1 if orb and a.rules[M.F_ORB] > 0 else 0
            base, now = firm.ladder[0], firm.ladder[firm.step]
            left = lambda kind: T[kind][M.PERMONTH] - month_buys.get((mo, kind), 0)     # noqa: E731
            buy, who = None, None
            if firm.buys and len(firm.accounts) < (min(firm.places, open_at_most) if firm is A and pocket_phase else firm.places):
                if firm is A and (pocket_phase or early):
                    if pocket_phase:
                        buy, who = base, "me"
                    elif enough and money >= wanted(firm, now, firm.step == 0):
                        buy, who = now, "business"
                    elif enough and firm.step > 0 and money >= wanted(firm, base, True):
                        buy, who = base, "business"
                    elif firm.step == 0 or not enough:
                        buy, who = base, "me"
                    if who == "me" and first_day is not None and not pocket_phase and not waits and mine + price(buy) > limit and money >= wanted(firm, buy, True):
                        who = "business"                          # your limit is reached: the payouts buy
                    if buy and k - last_buy < (pace if who == "me" else pace_business):
                        buy = None
                elif not pocket_phase:
                    if left(now) > 0 and money >= wanted(firm, now, firm.step == 0):
                        buy, who = now, "business"
                    elif firm.step > 0 and left(base) > 0 and money >= wanted(firm, base, True):
                        buy, who = base, "business"
            if buy and (left(buy) <= 0 or (who == "me" and mine + price(buy) > limit)):
                buy = None
            if buy:
                firm.accounts.append(Account(buy, T[buy], d))
                month_buys[mo, buy] = month_buys.get((mo, buy), 0) + 1
                if who == "me":
                    mine += price(buy)
                else:
                    money -= price(buy)
                fees += price(buy)
                count += 1
                if firm is A:
                    last_buy = k
            for a in [a for a in firm.accounts if a.stage == "funded"]:
                s, pay, _ = M.fund_step(tup, a.rules, a.book, r, a.orb)
                if pay > 0:
                    money += 0.9 * pay * (1 - tax)
                    gross += pay
                    firm.lifetime += pay
                    first_day = age if first_day is None else first_day
                    pocket_phase = False
                if s != 0:
                    firm.accounts.remove(a)
            for a in [a for a in firm.accounts if a.stage == "evaluation"]:
                bill = a.rules[M.MONTHLY]
                while bill > 0 and d - a.day >= 30 * a.paid_months and a in firm.accounts:
                    if pocket_phase or (not enough and money < bill):
                        if mine + bill > limit:
                            firm.accounts.remove(a)
                            break
                        mine += bill
                    else:
                        money -= bill
                    fees += bill
                    a.paid_months += 1
                if a not in firm.accounts:
                    continue
                s, _ = M.eval_step(tup, a.rules, a.book, r, d - a.day, D.slip, D.comm)
                if s == 1:
                    a.stage = "passed"
                    firm.passed.append(a)
                elif s == -1:
                    firm.accounts.remove(a)
            if call and firm is topstep and firm.lifetime >= 40000.0:
                firm.lifetime, firm.shut_until = 0.0, d + 14
                firm.accounts = [a for a in firm.accounts if a.stage != "funded"]
        if first_day is not None and money >= enough_at:
            enough = True
        if first_day is not None:
            log.setdefault("own", mine)
        for m in range(months):
            if age <= (m + 1) * 30.44:
                table[m] = money, mine, gross, fees
        if pocket_phase:
            continue
        if not Z.buys:
            five = A.step == 0 and A.of_kind(A.ladder[0]) >= 5
            if (join == "five" and five) or (join == "pay" and money >= price(Z.ladder[0]) + 500.0):
                Z.buys = Z.trades = True
                Z.places = 10 if ten_places else 5
                log.setdefault("joins", age)
        if third and not Y.buys and age >= third[0] and money >= third[1]:
            Y.buys = Y.trades = True
            Y.places = 10 if ten_places else 5
            log.setdefault("third", age)
        if Z.buys and len(Z.accounts) >= 5 and not ten_places:
            ten_places = True
            A.places = Z.places = Y.places = 10
        full = lambda f: f.buys and f.of_kind(f.ladder[f.step]) >= 5                    # noqa: E731
        can = [full(Z) and Z.step == 0, full(A) and A.step == 1, full(Z) and Z.step == 1, full(A) and A.step == 2,
               full(Y) and Y.step == 0 and Z.buys and Z.step >= 1, full(Y) and Y.step == 1 and Z.buys and Z.step >= 2]
        for go, firm, frm, cash in zip(can, (A, Z, A, Z, Y, Y), (0, 0, 1, 1, 0, 1), (3000.0, 3000.0, 5400.0, 5400.0, 3000.0, 5400.0)):
            if go and firm.buys and firm.step == frm and money >= cash:
                firm.step = frm + 1
                log.setdefault(firm.ladder[firm.step], age)
                if firm is topstep and firm.step == 2:
                    orb = True
                    for a in firm.accounts:
                        if a.stage == "funded" and a.rules[M.F_ORB] > 0:
                            a.orb = 1
        if age >= 272.5 and not A.accounts and not Z.accounts and not Y.accounts:
            could = any(f.buys and any(T[x][M.PERMONTH] - month_buys.get((mo, x), 0) > 0 and money >= wanted(f, x, b)
                                       for x, b in ((f.ladder[f.step], f.step == 0), (f.ladder[0], True))) for f in (A, Z, Y))
            if not could:
                A.step = Z.step = Y.step = 0
                A.buys, A.trades, A.places, Z.buys, Z.trades, Y.buys, Y.trades = True, True, 5, False, False, False, False
                pocket_phase, ten_places = True, False
    return table, first_day, count


def one(a):
    """one order against business(): (histories that differ, figures compared, the first differences)"""
    j, q, mixed, n = a
    D = R._J["full"]
    cells = bad = 0
    lines = []
    for part in ("design", "confirmation"):
        H = R._J[part]
        pickn = np.random.default_rng(6200 + j).choice(len(H), n * (5 if mixed else 1), replace=False)
        for call, limit in ((True, 3000.0), (False, 1000.0), (True, 1e18)):
            X, LV, ST, FP, prm = O.plan(q, call=call, limit=limit)
            p = M.base_prm()
            for k, v in prm.items():
                p[k] = v
            if mixed:
                p[1], p[13] = mixed
            m = int(np.searchsorted(D.day, D.day[0] + 36 * 30.44))
            assert m == H.shape[1]
            for i in pickn:
                sp, when = np.zeros(m), np.full(16, -1.0)
                r, tab, cnt = M.run_plan(D.tup(), X, H[i], D.day, D.mon, 0, m, LV, ST, FP, p, D.slip, D.comm, M.MONTH_DAYS, sp, when)
                t, fd, cn = business(D, q, H[i], call, limit, mixed=mixed)
                same = np.allclose(tab[:, :4], t, atol=0.01, equal_nan=True) and (r[8] < 0 if fd is None else r[8] == fd) and cnt[:, 0].sum() == cn
                cells += 36 * 4 + 2
                if not same:
                    bad += 1
                    w = np.argwhere(~np.isclose(tab[:, :4], t, atol=0.01, equal_nan=True))
                    lines.append(f"DIFF {q} {mixed or ''} {part} call {call} limit {limit:g} history {i}: first at month {w[0][0] + 1 if len(w) else '-'}, "
                                 f"{tab[35, :4]} against {t[35]}, first payout {r[8]} / {fd}, bought {cnt[:, 0].sum()} / {cn}")
    return bad, cells, lines[:3]


def main(dd, gd, out, n):
    D = R._J["full"] = G.load(dd, gd)
    for part in ("design", "confirmation"):
        R._J[part] = R.hist(D, part, 2000, R.N36, 603)
    jobs = [(j, q, None, n) for j, q in enumerate(O.PLANS)] + [(100, O.REF, (7, 3), n)]
    with get_context("fork").Pool(4) as pool:
        done = pool.map(one, jobs, chunksize=1)
    bad, cells = (sum(x[k] for x in done) for k in range(2))
    lines = [t for x in done for t in x[2]][:10]
    print("\n".join(lines))
    s = (f"Round 62's check: {len(O.PLANS)} orders x 2 parts x 3 settings x {n} histories, and the mixed pace of r60_cap.py on {5 * n} each; {cells:,} figures "
         f"(money, own money, payouts and fees after every month, first payout, evaluations bought) against a second version in plain Python: {bad} histories differ")
    print(s, flush=True)
    open(os.path.join(out, "order_check.txt"), "w").write("\n".join(lines + [s]) + "\n")
    assert bad == 0


if __name__ == "__main__":
    assert E.OD_K == 0.05
    os.makedirs(sys.argv[3], exist_ok=True)
    main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 12)
