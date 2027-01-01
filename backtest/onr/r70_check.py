#!/usr/bin/env python3
"""Round 70's checks: the friend's day written a second time in plain Python.

usage: ONR_OD_K=0.05 python3 -I r70_check.py pine DATA_DIR FRIENDS_FILE.pine OUT.txt PART/PARTS     against the friend's own code (pine_run.py), no slippage: fresh and random accounts, every session;
                                                                                                      5-minute bars, or with R59_DATA_DIR as DATA_DIR the 1-minute bars since November 2018
       ONR_OD_K=0.05 python3 -I r70_check.py fast R59_DATA_DIR OUT.txt                                against r70_morning.morning on 1-minute bars with slippage, random accounts
       ONR_OD_K=0.05 python3 -I r70_check.py business R59_DATA_DIR OUT.txt PART/PARTS                 against r70_morning.business: whole years of evaluations, funded accounts, payouts and dollars
The friend's file is not in this repository: it isn't ours."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r60_sim as M  # noqa: E402
import r69_check as Z  # noqa: E402

FEE = 1.34                                         # what the friend's code takes off a contract when it sizes a trade
lower, upper = lambda x: math.floor(x * 4 + 4e-6) / 4, lambda x: math.ceil(x * 4 - 4e-6) / 4                               # noqa: E731


def plain_day(s, room, pnl, best, ev, slip, fee, deep=None, late=None, trail=0, when=None):
    """[(6:35 or 7:30, side, contracts, entry, exit, why)] and the day's $: the rules of the header of the friend's file, for one account. s: r69_check.Session; fee: $ a contract that the day pays;
    deep: a list that takes the day's worst open result of every bar; late: somebody moves the stop to the entry by hand, so many minutes after the price got there and only while it is ahead of the entry (None: as the friend's code does it); trail: 0 every bar, 1 never, 2 at 7:30 and 10:00 only;
    when: a list that takes each trade's (minute in, minute out, stop and target in points, its stop had been moved to the entry, its stop had followed past the entry), minutes since 18:00 New York time at the end of the bar"""
    deep, when = [] if deep is None else deep, [] if when is None else when
    need = max(1250.0, best / 0.4)
    if s.half or math.isnan(s.R) or s.i935 is None or room < (50 if ev else 75) or ev and pnl >= need:
        return [], 0.0
    most = min(600.0, room - (5 if ev else 10))
    goal = max(20.0, min(500.0, max(need - pnl, 0.0) + 15.0)) if ev else 500.0
    size = max(1, min(10, math.floor(750.0 / s.R + 0.5))) if ev else 1
    bars, trades, made, flat, more = s.upto(s.i935, 1320), [], 0.0, True, True

    def plan(share, left, want):
        n = max(1, min(size, math.floor(left / (20 + FEE))))
        return n, lower(min(share * s.R, (left - n * FEE) / (2 * n))), upper(want / (2 * n))

    def book(what, side, n, one, px, why, t0, t1, stop, take, moved=False, past=False):
        trades.append((what, side, n, one, px, why))
        when.append((t0, t1, stop, take, moved, past))
        return n * (2 * (px - one) * side - fee)

    if s.move:
        side, (n, stop, take) = s.move, plan(0.5, most, goal)
        if stop < 10 or take <= 0:
            more = False
        else:
            one = s.c[s.i935] + side * slip
            line, top, safe, end, seen = one - side * stop, one, False, None, None
            for j in bars:
                bad, good = (s.l[j], s.h[j]) if side > 0 else (s.h[j], s.l[j])
                if (bad - line) * side <= 0:
                    end = (s.o[j] if (s.o[j] - line) * side <= 0 else line) - side * slip, "stop"
                elif (good - (one + side * take)) * side >= 0.25:
                    end, more = (one + side * take, "target"), False
                if end:
                    flat, out = s.m[j] <= 990, s.m[j]
                    break
                top = side * max(side * top, side * good)
                there = (top - one) * side >= upper(0.1 * s.R) - 1e-6
                seen = j if there and seen is None else seen
                safe = safe or (there if late is None else there and j - seen >= late and (s.c[j] - one) * side > 0)
                if safe:
                    line = side * max(side * line, side * one, *([side * (top - side * 0.5 * s.R)] if trail == 0 or trail == 2 and s.m[j] in (990, 1140) else []))
                deep.append(n * (2 * (bad - one) * side - fee))
            if not end:
                end, flat, out = (s.c[bars[-1]] - side * slip, "close"), False, s.m[bars[-1]]
            made += book("6:35", side, n, one, *end, 935, out, stop, take, safe, (line - one) * side > 1e-6)
            deep.append(made)
    if not (flat and more) or s.top is None:
        return trades, made
    at = [j for j in bars if s.m[j] == 990]
    if not at:
        return trades, made
    side = s.move or (1 if s.c[at[0]] >= (s.top + s.low) / 2 else -1)
    level = s.top + 0.25 if side > 0 else s.low - 0.25
    n, stop, take = plan(0.25, most + made, goal - made)
    take = min(take, upper(500 / (2 * n)), math.floor(2 * s.R + 0.5) / 4)
    if stop < 10 or take <= 0:
        return trades, made
    one = None
    for j in bars:
        if s.m[j] <= 990:
            continue
        bad, good = (s.l[j], s.h[j]) if side > 0 else (s.h[j], s.l[j])
        if one is None:
            if s.m[j] > 1140 or (good - level) * side < 0:
                continue
            one, into = side * max(side * level, side * s.o[j]) + side * slip, s.m[j]
            if (bad - (one - side * stop)) * side <= 0:
                return trades, made + book("7:30", side, n, one, one - side * (stop + slip), "stop", into, into, stop, take)
            deep.append(made + n * (2 * (bad - one) * side - fee))
            continue
        line = one - side * stop
        if (bad - line) * side <= 0:
            return trades, made + book("7:30", side, n, one, (s.o[j] if (s.o[j] - line) * side <= 0 else line) - side * slip, "stop", into, s.m[j], stop, take)
        if (good - (one + side * take)) * side >= 0.25:
            return trades, made + book("7:30", side, n, one, one + side * take, "target", into, s.m[j], stop, take)
        deep.append(made + n * (2 * (bad - one) * side - fee))
    if one is not None:
        made += book("7:30", side, n, one, s.c[bars[-1]] - side * slip, "close", into, s.m[bars[-1]], stop, take)
    return trades, made


class Morning:
    """one account with the friend's plan, from its first day to its end"""

    def __init__(self, funded):
        self.funded, self.p, self.top, self.best, self.after, self.good, self.paid = funded, 0.0, 0.0, 0.0, 0.0, 0, 0

    def day(self, s, extra):
        """'over', 'passed' or None; the payout"""
        limit = level(self.top, self.paid)
        if self.p - limit < (75 if self.funded else 50):
            return "over", 0.0
        deep = []
        _, x = plain_day(s, self.p - limit, self.p, self.best, not self.funded, Z.HALFTICKS, Z.CHARGE + extra, deep)
        if deep and self.p - limit + min(deep + [x]) <= 0 or self.p + x <= limit:
            return "over", 0.0
        self.p += x
        self.top, self.best, self.good = max(self.top, self.p), max(self.best, x), self.good + (x >= 100)
        if not self.funded:
            return "passed" if self.p >= max(1250, self.best / 0.4) else None, 0.0
        if self.good < 5 or self.p < 1000 or self.p <= self.after:
            return None, 0.0
        pay = min(1000.0, max(500.0, self.p / 2))
        self.p -= pay
        self.after, self.good, self.paid = self.p, 0, self.paid + 1
        return "over" if self.paid == 4 else None, pay


def years(days, extra, evals, funded, gap=7.0, most=19):
    """five places, the lowest free one takes the next evaluation; evals, funded: the friend's plan there, else this book's (r69_check, closer stop of 19 points, down to $50)"""
    place, money, bought, passed, pays, when = [None] * 5, 0.0, 0, 0, 0, []
    for i, s in enumerate(days):
        if i >= bought * gap and bought < most and None in place:
            place[place.index(None)] = Morning(False) if evals else Z.Evaluation()
            bought, money = bought + 1, money - 50.30
        for q, a in enumerate(place):
            if a is None:
                continue
            pay = 0.0
            if isinstance(a, Morning):
                r, pay = a.day(s, extra[i])
            elif isinstance(a, Z.Evaluation):
                r = {"lost": "over"}.get(x := a.day(s, extra[i]), x)
            else:
                over, pay = a.day(s, extra[i], True, 50, 19)
                r = "over" if over else None
            if pay:
                pays, money = pays + 1, money + 0.9 * pay
                when.append(i + 1)
            if r == "passed":
                place[q], passed = Morning(True) if funded else Z.Funded(), passed + 1
            elif r:
                place[q] = None
    when += [9999, 9999]
    return [when[0], when[1], money, bought, passed, pays]


def business(gd, out, part, B=24):
    import r68_simple as R
    import r69_closer as C
    import r70_morning as A
    q, n = map(int, part.split("/"))
    D, X = C.load(gd, 1)
    S, made, L = C.sessions(gd, 1), {}, []
    for h, ix in C.halves(D, R.HALVES).items():
        H = R.blocks(ix, 2000, R.DAYS, 69)[100:100 + B][q::n]
        for cut in (0.0, 0.25):
            c = C.cost_of(D, cut)
            for w, (e, f, rule) in {**A.WAYS, "NOW without 3:10 PM": (0, 0, "whole")}.items():
                bad, money = 0, 0.0
                XX = X[:3] + (np.zeros_like(X[3]),) + X[4:] if w.endswith("PM") else X
                for rec in H:
                    for k in rec:
                        if k not in made:
                            made[k] = Z.Session(S, D, int(k))
                            made[k].score = made[k].sig
                        made[k].sig = 0 if w.endswith("PM") else made[k].score
                    u = years([made[k] for k in rec], [c[k] - 1.0 for k in rec], e, f)
                    v = A.business(XX, rec, e, f, np.array(A.RULES[rule], np.int64), A.CLOSER, c, 7.0, 19)
                    differ = any(abs(a - b) > 1e-6 for a, b in zip(u, v[:6]))
                    bad, money = bad + differ, money + u[2]
                    if differ and bad < 2:
                        L.append(f"   DIFF {u} {list(v[:6])}")
                L.append(f"{h}, edge {1 - cut:.2f}, {w:19s}: {len(H)} histories of {R.DAYS} sessions in plain Python (average ${money / len(H):,.0f}), {bad} differ")
    open(out, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def random_account(rng):
    """(evaluation, P&L, highest end of a day, best day, a payout taken)"""
    ev = bool(rng.random() < 0.5)
    top = float(round(rng.uniform(0, 1400 if ev else 2500), 2)) if rng.random() < 0.7 else 0.0
    paid = bool(not ev and rng.random() < 0.3)
    floor = 100.0 if paid or top >= 1100 else top - 1000.0
    pnl = float(round(rng.uniform(floor + 20, max(top, floor + 40)), 2)) if rng.random() < 0.8 else max(top, floor + 40)
    return ev, pnl, max(top, pnl), float(round(rng.uniform(1, max(top, 2.0)), 2)), paid


def level(top, paid):
    return 100.0 if paid or top >= 1100 else top - 1000.0


def minutes(gd, tf, first="2018-10-22", last="2026-11-20"):
    """round 59's 1-minute futures sessions as one feed of tf-minute bars for pine_run.py"""
    import pine_run as P
    import r61_gold as G
    z = np.load(os.path.join(gd, "NQ.npz"))
    q = (z["days"] >= G.dn(first)) & (z["days"] <= G.dn(last))
    d, end = z["days"][q], z["end"][q]
    a = np.concatenate([int(x) * 1440 - 360 + np.arange(int(e) // tf * tf) for x, e in zip(d, end)])
    v = [np.concatenate([y[:int(e) // tf * tf] for y, e in zip(z[k][q], end)]) for k in "OHLC"]
    one = P.Bars(a, *v, 1)
    return one if tf == 1 else one.grouped(tf), {"CHART": one.grouped(30)}


class Minutes:
    """r69_check's sessions of 1-minute bars at the prices of the day"""

    def __init__(self, D0):
        Z.HALFTICKS = 0.0
        self.D0, self.made = D0, {}

    def __getitem__(self, k):
        if k not in self.made:
            class Scale:
                scale, adr, half, news = {k: 1.0}, self.D0.adr, self.D0.half, self.D0.news
            self.made[k] = Z.Session(self.D0.S, Scale, k, 1)
        return self.made[k]


def pine(folder, path, out, part):
    import pine_check as K
    import pine_run as P
    q, n = map(int, part.split("/"))
    text = open(path, encoding="utf-8").read().replace("\u00a0", " ")
    fine = os.path.exists(os.path.join(folder, "NQ.npz"))
    if fine:
        import r69_closer as C
        nq, sec = minutes(folder, 1)
        D0 = M.Data(None, 0.0, S=C.sessions(folder, 1))
        made = Minutes(D0)
    else:
        nq, sec = K.feeds(folder)
        D0 = M.Data(folder, 0.0)
        made = K.Days(D0)
    rng, lines, count, bad = np.random.default_rng(7000 + q), [], 0, 0
    for turn in range(1 if fine else 2):
        acc = [(True, 0.0, 0.0, 0.0, False), (False, 0.0, 0.0, 0.0, False)] + [random_account(rng) for _ in range(6)]
        x = {}
        for i, (ev, pnl, top, best, paid) in enumerate(acc[2:], 1):
            x.update({f"ACCOUNT {i}/Type": "Eval" if ev else "Funded", f"ACCOUNT {i}/Balance": 25000.0 + pnl, f"ACCOUNT {i}/Max loss level": 25000.0 + level(top, paid), f"ACCOUNT {i}/Best day": best})
        # a quarter of the years for each turn and part, so that the four parts see all of them twice
        cut = np.linspace(0, len(nq.t), 5).astype(int)
        z = (q + turn) % 4
        W = P.run(text, nq.cut(max(0, cut[z] - 300), cut[z + 1]), sec, x, last=False)
        his = {}
        for ms, k, kind, side, c, one, stp, tgt, px, why, be in W.trades:
            his.setdefault((K.day_of(ms - (60000 if fine else 300000)), k), []).append(("6:35" if kind == 1 else "7:30", side, c, one, px, {"target hit": "target", "closed 1:00 PM": "close"}.get(why, "stop")))
        first, last = (nq.t[cut[z]] + 360) // 1440 + 1, (nq.t[cut[z + 1] - 1] + 360) // 1440 - 1
        if fine:
            first = max(first, int(np.datetime64("2018-11-26").astype(int)))              # the weeks before only fill the average range
        days = [int(d) for d in D0.S.days]
        for i, d in enumerate(days):
            if not first <= d <= last:
                continue
            s = made[i]
            for k, (ev, pnl, top, best, paid) in enumerate(acc):
                room = pnl - max(level(top, paid), min(pnl - 1000.0, 100.0))
                mine, _ = plain_day(s, room, pnl, best, ev, 0.0, FEE)
                theirs = his.pop((d, k), [])
                count += len(mine)
                same = len(mine) == len(theirs) and all(a[:3] == b[:3] and a[5] == b[5] and abs(a[3] - b[3]) < 0.01 and abs(a[4] - b[4]) < 0.01 for a, b in zip(mine, theirs))
                if not same:
                    bad += 1
                    if bad <= 12:
                        lines.append(f"DIFF {np.datetime64(d, 'D')} account {acc[k]} range {s.R:.2f}\n   mine   {mine}\n   theirs {theirs}")
        left = {k: v for k, v in his.items() if first <= k[0] <= last}
        for k, v in list(left.items())[:3]:
            lines.append(f"ONLY THEIRS {np.datetime64(k[0], 'D')} {k[1]} {v}")
        bad += len(left)
    lines.insert(0, f"part {part}, {1 if fine else 5}-minute bars: {count:,} trades of {8 if fine else 16} accounts (fresh and random) against the friend's own code, {bad} days differ")
    open(out, "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


def fast(gd, out):
    import r69_closer as C
    import r70_morning as A
    from r68_simple import SLIP
    D, X = C.load(gd, 1)
    S = C.sessions(gd, 1)
    rng, made, count, bad, sums, path = np.random.default_rng(70), {}, 0, 0, 0.0, np.zeros(1500)
    ok = np.flatnonzero(~np.isnan(D.adr))
    for _ in range(4000):
        r = int(rng.choice(ok))
        if r not in made:
            made[r] = Z.Session(S, D, r, 1)
        ev, pnl, top, best, paid = random_account(rng)
        late = (None, None, None, 0, 1, 2, 5, 10)[int(rng.integers(8))]
        trail = int(rng.integers(3)) if late is None else 0
        s, room = made[r], pnl - level(top, paid)
        mine, usd = plain_day(s, room, pnl, best, ev, SLIP, 1.0, None, late, trail)
        if s.half or room < (50 if ev else 75) or ev and pnl >= max(1250, best / 0.4):
            continue
        need = max(1250.0, best / 0.4)
        got, k = A.morning(X, r, min(600.0, room - (5 if ev else 10)), max(20.0, min(500.0, max(need - pnl, 0.0) + 15.0)) if ev else 500.0,
                           max(1.0, min(10.0, np.floor(1500.0 / (D.adr[r] * 2) + 0.5))) if ev else 1.0, 1.0, path, np.array(A.RULES[("whole", "no trail", "told trail")[trail] if late is None else f"late {late}"], np.int64), SLIP)
        count += len(mine)
        sums += usd
        if k != len(mine) or abs(got - usd) > 0.01:
            bad += 1
            if bad < 6:
                print("DIFF", np.datetime64(int(D.day[r]), "D"), ev, pnl, top, best, paid, s.R, mine, usd, got, k)
    t = f"plain Python against r70_morning.morning, 1-minute bars with slippage: {count:,} trades of random accounts on random sessions, {bad} days differ (sum ${sums:,.0f})"
    open(out, "w").write(t + "\n")
    print(t)


if __name__ == "__main__":
    {"pine": pine, "fast": fast, "business": business}[sys.argv[1]](*sys.argv[2:])
