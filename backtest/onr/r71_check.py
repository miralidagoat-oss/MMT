#!/usr/bin/env python3
"""Round 71 a second time, in plain Python: every order is played minute by minute as a platform would, from the raw minutes of the session, and the accounts, purchases and payouts are kept again. Nothing of r71_free's engine is used for that.

usage: ONR_OD_K=0.05 python3 -I r71_check.py R59_DATA_DIR OUT_FILE PART/PARTS [HISTORIES]"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r61_gold as G  # noqa: E402
import r68_simple as R  # noqa: E402
import r69_closer as C  # noqa: E402
import r71_free as F  # noqa: E402

TICK, DOLLARS, FEE, SLIP = 0.25, 2.0, 1.0, R.SLIP
NINE35, TEN30, ONE_PM, LAST = 935, 990, 1139, 1359                                    # minutes after 18:00 New York: 6:35, 7:30, the last one before 10:00 AM, and 1:39 PM Pacific


CANCEL = {"TRAIL-AND-TARGET, cancelled at 8:15": 1034, "BUSY DAY": 1034, "TRAIL-AND-TARGET, never cancelled": LAST}      # the last minute in which the 7:30 order can fill


class Position:
    def __init__(self, side, entry, stop, minute, trail=None, after=0.0, origin=None, even=None, target=None, best=None):
        self.side, self.entry, self.stop, self.minute, self.trail, self.after, self.even, self.target = side, entry, stop, minute, trail, after, even, target
        self.origin = entry if origin is None else origin
        self.best = entry if best is None else best
        self.exit = None

    def move(self, best):
        """the platform moves the stop"""
        if self.even is not None and (best - self.entry) * self.side >= self.even:
            self.stop = self.side * max(self.side * self.stop, self.side * self.entry)
        if self.trail is not None and (best - self.origin) * self.side >= self.after:
            self.stop = self.side * max(self.side * self.stop, self.side * (best - self.side * self.trail))

    def result(self, price, fee):
        return (price - self.entry) * self.side * DOLLARS - fee


def better(side, a, b):
    return max(a, b) if side == 1 else min(a, b)


def play(day, positions, orders, fee, worst, looks=(), last=LAST, slip=SLIP):
    """day: lists of open, high, low, close by minute. orders: dicts with side, level, start, end, group, make(entry price, minute, positions) -> Position, check (the stop can be hit in the minute of the fill).
    looks: {minute: function(positions, orders, close)}, at the end of that minute. -> (result, worst open result)"""
    O, H, L, Cl = day
    low = 0.0
    for m in range(NINE35, last + 1):
        for p in positions:
            if p.exit is not None or p.minute >= m:
                continue
            good, bad = (H[m], L[m]) if p.side == 1 else (L[m], H[m])
            if worst:
                p.move(better(p.side, p.best, good))
            if (bad - p.stop) * p.side <= 0:
                p.exit = (O[m] if (O[m] - p.stop) * p.side <= 0 else p.stop) - p.side * slip
            elif p.target is not None and (good - p.target) * p.side >= TICK:
                p.exit = p.target
            else:
                p.best = better(p.side, p.best, good)
        hit = [q for q in orders if q["start"] <= m <= q["end"] and not q.get("gone") and (H[m] >= q["level"] if q["side"] == 1 else L[m] <= q["level"])]
        for g in {q["group"] for q in hit}:
            mine = [q for q in hit if q["group"] == g]
            for q in orders:
                if q["group"] == g:
                    q["gone"] = True                                                        # one cancels the other
            if len(mine) == 2:
                continue                                                                    # both in one minute: nobody knows which, no trade
            q = mine[0]
            s = q["side"]
            entry = better(s, q["level"], O[m]) + s * slip
            p = q["make"](entry, m, positions)
            bad = L[m] if s == 1 else H[m]
            if (q["check"] or worst) and (bad - p.stop) * s <= 1e-9:
                p.exit = p.stop - s * slip
            positions.append(p)
        low = min(low, sum(p.result(p.exit if p.exit is not None else (L[m] if p.side == 1 else H[m]), fee) for p in positions if p.minute <= m))
        for p in positions:
            if p.exit is None and p.minute <= m and (p.minute < m or p.best != p.entry):
                p.move(p.best)
        if m in looks:
            looks[m](positions, orders, Cl[m])
    for p in positions:
        if p.exit is None:
            p.exit = Cl[last] - p.side * slip
    return sum(p.result(p.exit, fee) for p in positions), low


def half_or_side(side, hi, lo, close):
    return side if side else (1 if close >= (hi + lo) / 2 else -1)


def fit(wanted, room, n=1):
    """the stop, or as close as the day's money allows; None: no trade"""
    d = wanted
    if n * d * DOLLARS > room:
        d = (room - n * FEE) / (n * DOLLARS)
    return d if d >= 19 else None


def funded(plan, day, A, side, room, fee, worst):
    """one unit of the plan for one day, room already divided by the units"""
    O, H, L, Cl = day
    hi, lo, close = max(H[930:990]), min(L[930:990]), Cl[989]
    pos, orders, looks = [], [], {}
    spent, E = 0.0, None
    if side:
        E = Cl[934] + side * SLIP
        d = fit((0.35 if plan == "BOOK-PLATFORM" else 0.25) * A, room)
        if d is not None:
            spent = d * DOLLARS
            closer = plan == "BUSY DAY" and d < 0.25 * A - 1e-9                            # then a normal stop that stays where it is
            pos.append(Position(side, E, E - side * d, NINE35 - 1, trail=None if closer else 0.25 * A, even=0.15 * A if plan == "BOOK-PLATFORM" else None))
            if plan == "BOOK-PLATFORM":
                level = E + side * 0.15 * A
                made = []

                def second(entry, m, positions, level=level):
                    first = positions[0]
                    made.append(first.exit is not None)
                    best = better(side, first.best, H[m] if side == 1 else L[m])
                    return Position(side, entry, level - side * 0.15 * A, m, trail=0.25 * A, after=0.10 * A, origin=level, best=best)
                orders.append(dict(side=side, level=level, start=NINE35, end=TEN30 - 1, group="second", make=second, check=False))

                def look(positions, orders_, c):
                    if len(positions) == 2 and (c - E) * side > 0:
                        for p in positions:
                            p.stop = side * max(side * p.stop, side * E)
                looks[TEN30 - 1] = look
    # the 7:30 order: what it may lose depends on what the morning has used, so the morning is played first up to 7:30
    if plan == "BOOK-PLATFORM" and pos:
        before = [Position(side, E, pos[0].stop, NINE35 - 1, trail=0.25 * A, even=0.15 * A)]
        made.clear()
        play(day, before, [dict(orders[0])], fee, worst, last=TEN30 - 1)
        if made and made[0]:
            spent += 0.15 * A * DOLLARS
        made.clear()
    d = fit(0.25 * A, room - spent)
    if d is not None:
        s = half_or_side(side, hi, lo, close)
        sides = (1, -1) if plan == "BOOK-PLATFORM" and side == 0 else (s,)
        for s in sides:
            def make(entry, m, positions, s=s):
                if plan == "ONE-NUMBER":
                    return Position(s, entry, entry - s * d, m, trail=0.25 * A)
                return Position(s, entry, entry - s * d, m, target=entry + s * 0.5 * A)
            orders.append(dict(side=s, level=hi + TICK if s == 1 else lo - TICK, start=TEN30, end=CANCEL.get(plan, ONE_PM), group="730", make=make, check=True))
    return play(day, pos, orders, fee, worst, looks)


def down(x):
    return math.floor(x / TICK + 1e-6) * TICK


def up(x):
    return math.ceil(x / TICK - 1e-6) * TICK


def morning_alone(day, A, side, room, goal, fee, size=1):
    """ONR Morning v1 with two looks: -> (result, worst open) of all its contracts"""
    O, H, L, Cl = day
    cs, pos, n1, total, low = 1.34, [], 1, 0.0, 0.0
    if side:
        n1 = max(1, min(size, math.floor(room / (10 * DOLLARS + cs))))
        d, t = down(min(0.5 * A, (room - n1 * cs) / (n1 * DOLLARS))), up(goal / (n1 * DOLLARS))
        if d < 10 or t <= 0:
            return 0.0, 0.0
        E = Cl[934] + side * SLIP
        pos = [Position(side, E, E - side * d, NINE35 - 1, target=E + side * t)]

        def look(positions, orders, c):
            p = positions[0]
            if p.exit is None and (p.best - E) * side >= up(0.1 * A) - 1e-6 and (c - E) * side > 0:
                p.stop = E
        r1, l1 = play(day, pos, [], fee, False, {TEN30 - 1: look})
        total, low = n1 * r1, n1 * l1
        if pos[0].exit == pos[0].target or not gone_by(day, side, E, d, t):                     # its take-profit ends the day, and an open trade means no 7:30 order
            return total, low
    s = half_or_side(side, max(H[930:990]), min(L[930:990]), Cl[989])
    left = room + total
    n = max(1, min(size, math.floor(left / (10 * DOLLARS + cs))))
    d = down(min(0.25 * A, (left - n * cs) / (n * DOLLARS)))
    t = min(up((goal - total) / (n * DOLLARS)), up(500.0 / (n * DOLLARS)), math.floor(0.5 * A / TICK + 0.5) * TICK)
    if d < 10 or t <= 0:
        return total, low
    hi, lo = max(H[930:990]), min(L[930:990])
    o = dict(side=s, level=hi + TICK if s == 1 else lo - TICK, start=TEN30, end=LAST, group="730", make=lambda e, m, ps: Position(s, e, e - s * d, m, target=e + s * t), check=True)
    r2, l2 = play(day, [], [o], fee, False)
    return total + n * r2, min(low, total + n * l2)


def gone_by(day, side, E, d, t):
    """is the 6:35 trade out before 7:30 (its stop hasn't been moved yet)?"""
    O, H, L, Cl = day
    for m in range(NINE35, TEN30):
        good, bad = (H[m], L[m]) if side == 1 else (L[m], H[m])
        if (bad - (E - side * d)) * side <= 0 or (good - (E + side * t)) * side >= TICK:
            return True
    return False


class World:
    def __init__(self, gd):
        D, X = C.load(gd, 1)
        self.D, self.half, self.news, self.on = D, D.half, D.news, D.on
        z = np.load(os.path.join(gd, "NQ.npz"))
        q = z["days"] <= G.dn("2026-11-20")
        self.M = [z[k][q] for k in "OHLC"]
        self.scale, self.end = D.scale, z["end"][q]
        self.cache = {}
        # the signals again, from the raw minutes
        O, H, L, Cl = self.M
        full = (self.end >= 1320) & ~D.half
        rng = H[:, 930:1320].max(1) - L[:, 930:1320].min(1)
        self.A, last, n = np.full(len(rng), np.nan), [], 0
        for k in range(len(rng)):
            if len(last) >= 14:
                self.A[k] = np.mean(last[-14:]) * self.scale[k]
            if full[k]:
                last.append(rng[k])
        move = (Cl[:, 934] - O[:, 930]) * self.scale
        with np.errstate(invalid="ignore"):
            self.od = np.where(np.abs(move) >= 0.05 * self.A, np.sign(move), 0).astype(int)

    def day(self, k):
        if k not in self.cache:
            self.cache[k] = [(m[k] * self.scale[k]).tolist() for m in self.M]
        return self.cache[k]


def floor_of(peak, paid=0):
    return 100.0 if paid or peak >= 1100 else peak - 1000


def units(A):
    return max(1, min(10, math.floor(350 / A + 0.5)))


def account_day(W, k, a, plan, fee, worst):
    """a funded account's day; a: dict(money, peak, paid, good, after). -> (state, payout)"""
    cushion = a["money"] - floor_of(a["peak"], a["paid"])
    if cushion < (75 if plan == "MORNING-ALONE" else 50):
        return "over", 0.0
    A, r = W.D.adr[k], 0.0
    if not np.isnan(A) and not W.half[k] and W.end[k] > NINE35:                       # (a day whose prices end early is closed at the last one)
        room = min(600.0, cushion - 10)
        if plan == "MORNING-ALONE":
            r, low = morning_alone(W.day(k), A, W.D.od[k], room, 500.0, fee)
        else:
            n = units(A)
            key = (k, plan, worst, fee, n, room)
            if key not in W.cache:
                W.cache[key] = funded(plan, W.day(k), A, int(W.D.od[k]), room / n, fee, worst)
            r, low = (n * x for x in W.cache[key])
        if cushion + low <= 0:
            return "over", 0.0
    a["money"] += r
    if a["money"] <= floor_of(a["peak"], a["paid"]):
        return "over", 0.0
    a["peak"] = max(a["peak"], a["money"])
    a["good"] += r >= 100
    if a["good"] >= 5 and a["money"] >= 1000 and a["money"] > a["after"]:
        pay = min(1000.0, max(500.0, a["money"] / 2))
        a["money"] -= pay
        a.update(after=a["money"], good=0, paid=a["paid"] + 1)
        return ("closed" if a["paid"] >= 4 else "open"), pay
    return "open", 0.0


def evaluation_day(W, k, a, fee):
    """one bracket a day: 3:10 PM, else 6:35 AM, the morning trade left until Lucid closes it"""
    cushion = a["money"] - floor_of(a["peak"])
    if cushion < 50:
        return "over"
    A = W.D.adr[k]
    if not np.isnan(A):
        night = W.on[k] != 0 and not W.news[k]
        if night or (W.D.od[k] != 0 and not W.half[k]):
            risk, need = min(600.0, cushion - 5), max(1250.0, a["best"] / 0.4)
            goal = max(20.0, min(500.0, max(need - a["money"], 0.0) + 15))
            n = max(1, min(20, math.floor((risk + goal) / (A * DOLLARS) + 0.5)))
            d, t, s = (risk - n * FEE) / (n * DOLLARS), goal / (n * DOLLARS), int(W.on[k] if night else W.D.od[k])
            O, H, L, Cl = W.day(k)
            a0, b = (10, 929) if night else (NINE35, LAST)
            E = Cl[a0 - 1] + s * (SLIP + (fee - FEE) / DOLLARS)
            out = None
            for m in range(a0, b + 1):
                good, bad = (H[m], L[m]) if s == 1 else (L[m], H[m])
                if (bad - (E - s * d)) * s <= 0:
                    out = (O[m] if (O[m] - (E - s * d)) * s <= 0 else E - s * d) - s * SLIP
                    break
                if (good - (E + s * t)) * s >= TICK:
                    out = E + s * t
                    break
            if out is None:
                out = Cl[b] - s * SLIP
            r = n * ((out - E) * s * DOLLARS - FEE)
            a["money"] += r
            a["best"] = max(a["best"], r)
    if a["money"] <= floor_of(a["peak"]):
        return "over"
    a["peak"] = max(a["peak"], a["money"])
    return "passed" if a["money"] >= max(1250.0, a["best"] / 0.4) else "open"


def year(W, rec, plan, fees, worst):
    places, money, bought, passed, lost, payouts, due = [None] * 5, 0.0, 0, 0, 0, 0, 0
    fresh = lambda kind: dict(kind=kind, money=0.0, peak=0.0, paid=0, good=0, after=0.0, best=0.0)                       # noqa: E731
    for i, k in enumerate(rec):
        if i >= due and bought < 19 and None in places:
            places[places.index(None)] = fresh("evaluation")
            money, bought, due = money - 50.30, bought + 1, due + 7
        for p in range(5):
            a = places[p]
            if a is None:
                continue
            if a["kind"] == "evaluation":
                x = evaluation_day(W, k, a, fees[k])
                if x == "over":
                    places[p], lost = None, lost + 1
                elif x == "passed":
                    places[p], passed = fresh("funded"), passed + 1
            else:
                x, pay = account_day(W, k, a, plan, fees[k], worst)
                money += 0.9 * pay
                payouts += pay > 0
                if x != "open":
                    places[p] = None
    return np.array([money, bought, passed, lost, payouts])


def main(gd, out, part, B=40):
    q, parts = map(int, part.split("/"))
    W, L = World(gd), []
    D, X, _ = F.load(gd)
    ok = np.flatnonzero(~np.isnan(D.adr))
    if q == 0:
        late = ok[D.day[ok] >= G.dn("2011-03-01")]
        off = late[np.abs(W.A[late] - D.adr[late]) > 1e-6]
        L.append(f"signals again from the raw minutes, {len(late)} days since March 2011: the 6:35 signal differs on {(W.od[late] != D.od[late]).sum()}; the average range on {len(off)}, {np.datetime64(int(D.day[off[0]]), 'D')} to {np.datetime64(int(D.day[off[-1]]), 'D')}, by at most {np.abs(W.A[off] / D.adr[off] - 1).max():.1%} (a day with holes in the old price feed counts there or not)")
    fees, g = C.cost_of(D, 0.1), np.random.default_rng(710 + q)
    path = np.zeros(1500)
    for plan in ("TRAIL-AND-TARGET", "BOOK-PLATFORM", "ONE-NUMBER", "MORNING-ALONE"):
        for worst in (False, True) if plan != "MORNING-ALONE" else (False,):
            n = bad = 0
            P = F.plan(**F.PLANS[plan][1], tick=int(worst))
            for k in ok[q::parts]:
                if W.half[k] or not X[5][k, 3] > X[5][k, 2]:
                    continue
                peak, paid = (2000.0, 1) if g.random() < 0.3 else (0.0, 0)
                fl = floor_of(peak, paid)
                money = fl + g.choice([60.0, 140.0, 260.0, 415.0, 700.0, 1000.0])
                a = dict(money=money, peak=peak, paid=paid, good=int(g.integers(0, 6)), after=0.0)
                st = np.array([money, peak, paid, a["good"], 0.0], float)
                x = account_day(W, k, a, plan, fees[k], worst)
                y = F.fund(X, st, k, P, fees[k], path, SLIP) if plan != "MORNING-ALONE" else F.am_fund(X, st, k, fees[k], path, SLIP, 425, 999, 1, 0)
                n += 1
                same = {"over": -1, "open": 0, "closed": 1}[x[0]] == y[0] and abs(x[1] - y[1]) < 1e-6 and (y[0] == -1 or abs(a["money"] - st[0]) < 1e-6)
                bad += not same
                if not same and bad < 4:
                    L.append(f"   {plan} {np.datetime64(int(D.day[k]), 'D')} {x} {y} {a} {st}")
            L.append(f"part {part} {plan}{', worst case' if worst else ''}: {n} days of random funded accounts, {bad} differ")
    cells = [(h, ix, cut) for h, ix in C.halves(D, R.HALVES).items() for cut in (0.0, 0.25)]
    for plan in ("TRAIL-AND-TARGET", "BOOK-PLATFORM", *CANCEL):
        for worst in (False, True) if plan not in CANCEL or plan == "BUSY DAY" else (False,):
            n = bad = 0
            for h, ix, cut in cells:
                fees = C.cost_of(D, cut)
                P = F.plan(**F.PLANS[plan][1], tick=int(worst)) if plan not in CANCEL else F.plan(**F.TWO, until3=CANCEL[plan] - NINE35, one=2 if plan == "BUSY DAY" else 0, tick=int(worst))
                for rec in R.blocks(ix, 2000, R.DAYS, 69)[q * B // parts:(q + 1) * B // parts]:
                    a = year(W, rec, plan, fees, worst)
                    b = F.business(X, rec, F.FREE_E, P, fees, 7.0, 19, SLIP, 0)
                    n += 1
                    bad += abs(a - b[[2, 3, 4, 8, 5]]).max() > 1e-6
            L.append(f"part {part} {plan}{', worst case' if worst else ''}: {n} whole years in the four judged cells, {bad} differ")
    open(out, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:4], *(int(x) for x in sys.argv[4:5]))
