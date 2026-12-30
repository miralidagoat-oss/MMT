#!/usr/bin/env python3
"""Round 69 written a second time in plain Python: the evaluation, the funded account with and without the closer stop, the purchases and the payouts, bar by bar.
From r69_closer.py only the data, the drawn histories and the settings are used.   usage: ONR_OD_K=0.05 python3 -I r69_check.py R59_DATA_DIR OUT_DIR q/n [HISTORIES a half]"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r61_gold as G  # noqa: E402
import r68_simple as R  # noqa: E402
import r69_closer as C  # noqa: E402

HALFTICKS, CHARGE = 0.1875, 1.0


class Session:
    """one session's bars, prices at today's level; minute = when a bar closes, counted from 18:00"""

    def __init__(self, S, D, k, tf=1):
        r, z = S.S[S.days[k]], float(D.scale[k])
        a, b = r["i0"], r["i1"]
        o, h, l, c, t = (np.asarray(x[a:b]) for x in r["rng"])
        self.m = [int((x + 360) % 1440) + tf for x in t]
        self.o, self.h, self.l, self.c = ([float(v) * z for v in x] for x in (o, h, l, c))
        self.R, self.half, self.news, self.sig = float(D.adr[k]), bool(D.half[k]), bool(D.news[k]), int(S.on_side(S.days[k]))
        at = {m: i for i, m in enumerate(self.m)}
        self.i10, self.i935 = at.get(10), at.get(935)
        first = next((i for i, m in enumerate(self.m) if m > 930), None)
        self.move = 0
        if self.i935 is not None and first is not None and not math.isnan(self.R):
            d = self.c[self.i935] - self.o[first]
            self.move = 0 if abs(d / self.R) < 0.05 else 1 if d > 0 else -1
        hour = [i for i, m in enumerate(self.m) if 930 < m <= 990]
        self.top, self.low = (max(self.h[i] for i in hour), min(self.l[i] for i in hour)) if hour else (None, None)

    def upto(self, a, m):
        """bars after index a that close by minute m"""
        return [i for i in range(a + 1, len(self.m)) if self.m[i] <= m]


def bracket(s, i, m, side, entry, stop, goal):
    """exit price of one bracket from bar i on, out at minute m"""
    last = entry
    for j in s.upto(i, m):
        against, best = (s.l[j], s.h[j]) if side > 0 else (s.h[j], s.l[j])
        if (against - (entry - side * stop)) * side <= 0:
            p = entry - side * stop
            return (s.o[j] if (s.o[j] - p) * side <= 0 else p) - side * HALFTICKS
        if (best - (entry + side * goal)) * side >= 0.25:
            return entry + side * goal
        last = s.c[j] - side * HALFTICKS
    return last


class Evaluation:
    def __init__(self):
        self.p = self.top = self.best = 0.0

    def day(self, s, extra):
        """'lost', 'passed' or None; extra: $ a contract of a weaker edge, as a worse entry"""
        limit = 100.0 if self.top >= 1100 else self.top - 1000
        if self.p - limit < 50:
            return "lost"
        if not math.isnan(s.R):
            side, i, out = (s.sig, s.i10, 930) if s.sig and not s.news and s.i10 is not None else (s.move, s.i935, 1320) if s.move and not s.half else (0, None, 0)
            if side:
                loss = min(600.0, self.p - limit - 5)
                win = max(20.0, min(500.0, max(max(1250, self.best / 0.4) - self.p, 0) + 15))
                n = min(20, max(1, math.floor((loss + win) / (2 * s.R) + 0.5)))
                entry = s.c[i] + side * (HALFTICKS + extra / 2)
                px = bracket(s, i, out, side, entry, (loss - n) / (2 * n), win / (2 * n))
                x = n * (2 * (px - entry) * side - CHARGE)
                self.p += x
                self.best = max(self.best, x)
        if self.p <= limit:
            return "lost"
        self.top = max(self.top, self.p)
        return "passed" if self.p >= max(1250, self.best / 0.4) else None


class Funded:
    def __init__(self):
        self.p = self.top = self.after = 0.0
        self.paid = self.good = 0

    def day(self, s, extra, closer, give_up, least):
        """(over, payout)"""
        limit = 100.0 if self.paid or self.top >= 1100 else self.top - 1000
        cushion = self.p - limit
        if cushion < give_up:
            return True, 0.0
        x = 0.0
        if not math.isnan(s.R) and not s.half and s.i935 is not None and s.upto(s.i935, 1320):
            n = min(10, max(1, math.floor(350 / s.R + 0.5)))
            money = min(600.0, cushion - 10)
            fee = CHARGE + extra
            legs = []                                                     # what each trade is worth at every bar: the worst while open, the result after it
            bars = s.upto(s.i935, 1320)
            for kind, share in (("drive", 0.35), ("hour", 0.25)):
                if kind == "drive" and not s.move or kind == "hour" and s.top is None:
                    continue
                stop = share * s.R
                if 2 * n * stop > money:
                    if not closer:
                        continue
                    stop = (money - n) / (2 * n)
                    if stop < least:
                        continue
                money -= 2 * n * stop
                legs.append(self.drive(s, bars, stop, fee) if kind == "drive" else self.hour(s, bars, stop, fee))
            if legs:
                x = n * sum(v[-1] for v in legs)
                if cushion + n * min(sum(v[j] for v in legs) for j in range(len(bars))) <= 0:
                    return True, 0.0
        self.p += x
        if self.p <= limit:
            return True, 0.0
        self.top = max(self.top, self.p)
        self.good += x >= 100
        if self.good < 5 or self.p < 1000 or self.p <= self.after:
            return False, 0.0
        pay = min(1000.0, max(500.0, self.p / 2))
        self.p -= pay
        self.after, self.good, self.paid = self.p, 0, self.paid + 1
        return self.paid == 4, pay

    @staticmethod
    def drive(s, bars, stop, fee):
        side = s.move
        one = s.c[s.i935] + side * HALFTICKS
        two, best, line, out = None, one, one - side * stop, []
        worth = lambda px: 2 * (px - one) * side - fee + (0 if two is None else 2 * (px - two) * side - fee)                 # noqa: E731
        for j in bars:
            against, good = (s.l[j], s.h[j]) if side > 0 else (s.h[j], s.l[j])
            if (against - line) * side <= 0:
                px = (s.o[j] if (s.o[j] - line) * side <= 0 else line) - side * HALFTICKS
                return out + [worth(px)] * (len(bars) - len(out))
            best = side * max(side * best, side * good)
            if two is None and (best - one) * side >= 0.15 * s.R:
                want = one + side * 0.15 * s.R
                two = side * max(side * want, side * s.o[j]) + side * HALFTICKS
                line = side * max(side * line, side * one)
            out.append(worth(against))
            line = side * max(side * line, side * (best - side * 0.25 * s.R))
        out[-1] = worth(s.c[bars[-1]] - side * HALFTICKS)
        return out

    @staticmethod
    def hour(s, bars, stop, fee):
        buy, sell, out, side = s.top + 0.25, s.low - 0.25, [], 0
        for j in bars:
            if not side:
                live = 990 < s.m[j] <= 1140
                up, down = live and s.move >= 0 and s.h[j] >= buy, live and s.move <= 0 and s.l[j] <= sell
                if up and down:
                    return [0.0] * len(bars)
                if not up and not down:
                    out.append(0.0)
                    continue
                side = 1 if up else -1
                entry = (max(buy, s.o[j]) if up else min(sell, s.o[j])) + side * HALFTICKS
                against = s.l[j] if up else s.h[j]
                if (entry - against) * side >= stop:
                    return out + [-2 * stop - 2 * HALFTICKS - fee] * (len(bars) - len(out))
                out.append(2 * (against - entry) * side - fee)
                continue
            against, good = (s.l[j], s.h[j]) if side > 0 else (s.h[j], s.l[j])
            line, goal = entry - side * stop, entry + side * 0.5 * s.R
            if (against - line) * side <= 0:
                px = (s.o[j] if (s.o[j] - line) * side <= 0 else line) - side * HALFTICKS
                return out + [2 * (px - entry) * side - fee] * (len(bars) - len(out))
            if (good - goal) * side >= 0.25:
                return out + [2 * (goal - entry) * side - fee] * (len(bars) - len(out))
            out.append(2 * (against - entry) * side - fee)
        if side:
            out[-1] = 2 * (s.c[bars[-1]] - side * HALFTICKS - entry) * side - fee
        return out


def business(days, extra, closer, give_up, least, gap=7.0, most=19):
    """five places; the lowest free one takes the next evaluation"""
    place, money, bought, passed, pays, when = [None] * 5, 0.0, 0, 0, 0, []
    for i, s in enumerate(days):
        if i >= bought * gap and bought < most and None in place:
            place[place.index(None)] = Evaluation()
            bought, money = bought + 1, money - 50.30
        for q, a in enumerate(place):
            if isinstance(a, Evaluation):
                r = a.day(s, extra[i])
                if r:
                    place[q] = Funded() if r == "passed" else None
                    passed += r == "passed"
            elif a:
                over, pay = a.day(s, extra[i], closer, give_up, least)
                if pay:
                    pays, money = pays + 1, money + 0.9 * pay
                    when.append(i + 1)
                if over:
                    place[q] = None
    when += [9999, 9999]
    return [when[0], when[1], money, bought, passed, pays]


def main(gd, out, q, B=24):
    q, n = (int(x) for x in q.split("/"))
    S = C.sessions(gd, 1)
    D, X = R.prep(S)
    made, L = {}, []
    for h, ix in C.halves(D, R.HALVES).items():
        H = R.blocks(ix, 2000, R.DAYS, 69)[:B][q::n]
        for cut in (0.0, 0.25):
            c = C.cost_of(D, cut)
            for w in ("NOW", "CLOSER"):
                W, bad = C.WAYS[w], 0
                for rec in H:
                    for k in rec:
                        if k not in made:
                            made[k] = Session(S, D, int(k))
                    u = business([made[k] for k in rec], [c[k] - 1.0 for k in rec], bool(W[0]), W[1], W[2])
                    v = C.business(X, rec, np.array(W, float), c, 7.0, 19)
                    bad += any(abs(a - b) > 1e-6 for a, b in zip(u, v[:6]))
                    if any(abs(a - b) > 1e-6 for a, b in zip(u, v[:6])) and bad < 2:
                        L.append(f"   DIFF {h} {cut} {w}: {u} {list(v[:6])}")
                L.append(f"{h}, edge {1 - cut:.2f}, {w:7s}: {len(H)} histories of 252 sessions in plain Python, {bad} differ")
                print(L[-1], flush=True)
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, f"check_{q}.txt"), "w").write("\n".join(L) + "\n")
    print("\n".join(x for x in L if "DIFF" in x))


if __name__ == "__main__":
    main(*sys.argv[1:4], *(int(x) for x in sys.argv[4:5]))
