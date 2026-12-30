#!/usr/bin/env python3
"""Checks of r68_simple.py: (1) FULL against account.py, unscaled prices; (2) the pasted rules written again in plain Python from the session bars;
(3) every session's range set to one value (today's), 2,000 histories.  usage: ONR_OD_K=0.05 python3 -I r68_check.py DATA_DIR OUT_DIR PART [R59_DATA_DIR] (PART 1, 2, 3a, 3b, 3c, 4, 5, 6, 7)
(4) FULL against FULL-ON at actual prices, at today's level and by the size of the range, 1 funded account
(5) the pasted message's own table (its start years, medians) and missed trades; needs R59_DATA_DIR   (6) the whole business in plain Python
(7) every trade kind by itself in the message's years, and its list of what to prepare for; needs R59_DATA_DIR"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import engine as E  # noqa: E402
import r60_sim as M  # noqa: E402
import r61_gold as G  # noqa: E402
import r68_simple as R  # noqa: E402

KW = dict(improved=True, comm=1.0, size=25, slip=R.SLIP)
FKW = dict(slip=R.SLIP, comm=1.0, improved=True, adr_ref=350.0, ib_with_drive=True, payout_max=True, max_pay=4, cycle_rule=True)


def plain(S, k, half, z, adr, n, room, cap, drive):
    """one session of the pasted rules from its own bars, prices x z"""
    r = S.S[S.days[k]]
    if half or "ib" not in r or np.isnan(adr):
        return 0.0
    a0, b0 = r["i0"], r["i1"]
    t = r["rng"][4][a0:b0]
    o, h, l, c = ([float(x) * z for x in v] for v in (q[a0:b0] for q in r["rng"][:4]))
    m = [int((x + 360) % 1440) + 5 for x in t]                       # minutes after 18:00 at which a bar closes
    eod = max(i for i, x in enumerate(m) if x <= 1320)
    if m[eod] != 1320:
        return None
    first5 = m.index(935)
    move = c[first5] - o[first5]
    hour = [i for i, x in enumerate(m) if 930 < x <= 990]
    hi, lo, last = max(h[i] for i in hour), min(l[i] for i in hour), c[hour[-1]]
    done = 0.0
    if drive and abs(move) >= 0.05 * adr:
        s = 1 if move > 0 else -1
        e = c[first5] + s * R.SLIP
        risk, goal, top, res, at = min(0.5 * adr, (room - n) / (2 * n)), cap / (2 * n), 0.0, None, None
        stop = -risk                                                  # measured from the entry in the trade's direction
        for i in range(first5 + 1, eod + 1):
            a, b, q = ((l[i] - e, h[i] - e, o[i] - e) if s > 0 else (e - h[i], e - l[i], e - o[i]))
            if a <= stop:
                res, at = min(stop, q) - R.SLIP, i
                hit = "stop"
                break
            if b >= goal + 0.25:
                res, at, hit = goal, i, "goal"
                break
            top = max(top, b)
            if top >= 0.1 * adr:
                stop = max(stop, 0.0)
            if adr < 500:
                stop = max(stop, top - 0.5 * adr)
        if res is None:
            return n * (2 * ((c[eod] - e) * s - R.SLIP) - 1)
        done = n * (2 * res - 1)
        if hit == "goal" or m[at] > 990:
            return done
    if abs(move) >= 0.05 * adr:
        s = 1 if move > 0 else -1
    else:
        s = 1 if last >= (hi + lo) / 2 else -1
    risk, goal = min(0.25 * adr, (room + min(done, 0) - n) / (2 * n)), min(0.5 * adr, cap / (2 * n))
    if risk < 5:
        return done
    e = None
    for i in range(hour[-1] + 1, eod + 1):
        if e is None:
            if m[i] > 1140:
                return done
            if s > 0 and h[i] >= hi + 0.25:
                e = max(o[i], hi + 0.25) + R.SLIP
            elif s < 0 and l[i] <= lo - 0.25:
                e = min(o[i], lo - 0.25) - R.SLIP
            if e is not None and (e - l[i] if s > 0 else h[i] - e) >= risk:
                return done + n * (-2 * risk - 2 * R.SLIP - 1)
            continue
        a, b, q = ((l[i] - e, h[i] - e, o[i] - e) if s > 0 else (e - h[i], e - l[i], e - o[i]))
        if a <= -risk:
            return done + n * (2 * (min(-risk, q) - R.SLIP) - 1)
        if b >= goal + 0.25:
            return done + n * (2 * goal - 1)
    return done if e is None else done + n * (2 * ((c[eod] - e) * s - R.SLIP) - 1)


class Plain:
    """one Lucid 25K account on the pasted rules, written again without r68_simple's code"""

    def __init__(self):
        self.funded, self.p, self.top, self.best, self.pays, self.q, self.base = False, 0.0, 0.0, 0.0, 0, 0, 0.0

    def day(self, S, D, k, drive):
        """returns (lost, passed, payout)"""
        floor = 100.0 if self.pays or self.top >= 1100 else self.top - 1000
        room, R14 = self.p - floor, D.adr[k]
        if room < 50:
            return True, False, 0.0
        if self.funded:
            x = plain(S, k, D.half[k], D.scale[k], R14, 1.0, min(600, room - 10), 500.0, drive)
        else:
            goal = max(1250, self.best / 0.4) - self.p
            x = plain(S, k, D.half[k], D.scale[k], R14, 1.0 if R14 > 500 else max(1.0, float(round(1500 / (2 * R14)))), min(600, room - 5),
                      max(20.0, min(500.0, goal + 15)), drive)
        self.p += x
        self.best = max(self.best, x)
        if self.p <= floor:
            return True, False, 0.0
        self.top = max(self.top, self.p)
        if not self.funded:
            return False, self.p >= max(1250, self.best / 0.4), 0.0
        self.q += x >= 100
        if self.q < 5 or self.p < 1000 or self.p <= self.base:
            return False, False, 0.0
        pay = min(1000, max(500, self.p / 2))
        self.p -= pay
        self.base, self.q, self.pays = self.p, 0, self.pays + 1
        return self.pays == 4, False, pay


class Book:
    """the same for the whole book, on account.py's accounts (actual prices)"""

    def __init__(self):
        self.funded, self.a = False, None

    def day(self, S, D, k, _):
        if self.a is None:
            self.a = A.FundedAccount(S, **FKW) if self.funded else A.EvalAccount(S, **KW)
        if self.funded:
            ev, amt = self.a.step(S.days[k])
            return ev is not None, False, amt
        x = self.a.step(S.days[k])
        return x in ("fail", "dead"), x == "pass", 0.0


def plain_business(new, S, D, rec, drive, gap=10.5):
    """one account at the start, one more every `gap` sessions, five open at most"""
    acc, money, bought, passed, pays, when = [], 0.0, 0, 0, 0, []
    for i, k in enumerate(rec):
        if i >= gap * bought and len(acc) < 5:
            acc.append(new())
            bought, money = bought + 1, money - 50.30
        keep = []
        for a in acc:
            lost, ok, pay = a.day(S, D, int(k), drive)
            if pay:
                money, pays = money + 0.9 * pay, pays + 1
                when.append(i + 1)
            if ok:
                passed += 1
                a = new()
                a.funded = True
            if not lost:
                keep.append(a)
        acc = keep
    return [when[0] if when else 9999, when[1] if len(when) > 1 else 9999, money, bought, passed, pays]


def ranged(S, rng):
    """r68_simple.prep with every session's average range set to rng points"""
    adr = M.Data(None, R.SLIP, S=S).adr
    old = G.level
    G.level = lambda _: G.NQ_NOW * adr / rng
    out = R.prep(S)
    G.level = old
    return out


def main(dd, out, part, gd=None):
    L = []

    def say(s=""):
        print(s, flush=True)
        L.append(s)
    S = E.Sessions(E.load_npz(os.path.join(dd, "NQFUT.npz")), E.load_npz(os.path.join(dd, "SPXUSD.npz")), tf=5)
    D0, X0 = R.prep(S, now=False)
    ks = [k for k in range(D0.K) if not np.isnan(D0.adr[k]) and D0.day[k] >= G.dn("2019-12-02")]
    no = np.zeros(3, bool)
    if part == "1":
        bad = n = bf = nf = 0
        for k0 in ks[:-1:3]:
            a, st = A.EvalAccount(S, **KW), np.zeros(5)
            for k in range(k0, ks[-1] + 1):
                x, y = a.step(S.days[k]), R.ev_step(X0, st, k, R.FULL, no)
                want = {None: 0, "pass": 1, "fail": -1, "dead": -1}[x]
                n += 1
                bad += want != y or abs(a.pnl - st[0]) > 1e-6
                if want:
                    break
            f, st = A.FundedAccount(S, **FKW), np.zeros(5)
            for k in range(k0, ks[-1] + 1):
                (ev, amt), (y, am) = f.step(S.days[k]), R.fu_step(X0, st, k, R.FULL, no, False)
                want = {None: 0, "done": 1, "blown": -1, "dead": -1}[ev]
                nf += 1
                bf += want != y or abs(f.pnl - st[0]) > 1e-6 or abs(amt - am) > 1e-6
                if want:
                    break
        say(f"1. FULL against account.py: evaluation {n:,} account days, {bad} differ; funded {nf:,} account days, {bf} differ")
    if part == "2":
        D, X = R.prep(S)
        n = bad = skip = 0
        g = np.random.default_rng(5)
        ex = []
        for k in ks:
            for drive in (False, True):
                for _ in range(3):
                    q, room, cap = float(g.integers(1, 4)), float(g.uniform(60, 600)), float(g.uniform(20, 500))
                    v = plain(S, k, D.half[k], D.scale[k], D.adr[k], q, room, cap, drive)
                    if v is None:
                        skip += 1
                        continue
                    w = R.simple_day(X, k, q, room, cap, drive, no)[1]
                    n += 1
                    if abs(v - w) > 1e-6:
                        bad += 1
                        ex.append((str(np.datetime64(int(S.days[k]), "D")), drive, round(v, 2), round(w, 2)))
        say(f"2. the pasted rules written twice: {n:,} session settings, {bad} differ; {skip} skipped (no 16:00 bar) {ex[:4]}")
    if part[0] == "3":
        say("3. every session's average range set to one value; 2,000 histories a half, two evaluations a month")
        for rng in ({"a": (400.0,), "b": (536.0,), "c": (620.0,)}[part[1]]):
            S2 = M.Data(None, R.SLIP, S=S)
            old = G.level
            G.level = lambda _: G.NQ_NOW / (rng / S2.adr)
            D2, X2 = R.prep(S)
            G.level = old
            ok = np.array(ks)
            for h, (a, b) in R.HALVES.items():
                H = R.blocks(ok[(D2.day[ok] >= G.dn(a)) & (D2.day[ok] <= G.dn(b))], 2000, R.DAYS, 68)
                miss = np.zeros((R.DAYS, 3), bool)
                say(f"  range {rng:.0f}, {h}")
                for name, (es, fs, p) in R.NAMES.items():
                    if p:
                        continue
                    z = np.array([R.business(X2, r, miss, es, fs, 10.5, 999, True) for r in H])
                    say(f"    {name:34s} payout 1 {R.med(z[:, 0]):>5s}  payout 2 {R.med(z[:, 1]):>5s}  money median {np.median(z[:, 2]):7,.0f}  average {z[:, 2].mean():7,.0f}  loss {100 * (z[:, 2] < 0).mean():3.0f}%")
    if part == "4":
        say("4. a funded account alone from every start (252 sessions at most): $ to you, with and without the overnight trade")
        ok = np.array(ks)
        for now in (False, True):
            D1, X1 = R.prep(S, now=now)
            miss = np.zeros((R.DAYS, 3), bool)
            for h, (a, b) in R.HALVES.items():
                H = R.blocks(ok[(D1.day[ok] >= G.dn(a)) & (D1.day[ok] <= G.dn(b))], 2000, R.DAYS, 68)
                z = {f: np.array([R.business(X1, r, miss, R.FULL, f, 10.5, 999, True) for r in H]) for f in (R.FULL, R.FULLON)}
                u, v = z[R.FULL], z[R.FULLON]
                d = v[:, 2] - u[:, 2]
                say(f"  {'today' if now else 'actual prices':14s}{h}: with ${u[:, 2].mean():,.0f}, without ${v[:, 2].mean():,.0f} ({d.mean():+,.0f} +- {2 * d.std() / 2000 ** .5:,.0f}); payout 2 {R.med(u[:, 1])} / {R.med(v[:, 1])}")
                q = ok[(D1.day[ok] >= G.dn(a)) & (D1.day[ok] <= G.dn(b))]
                on = q[D1.has[q, 0]]
                fits = D1.adr[on] * 2 * 0.5 <= 600
                say(f"      overnight signals {len(on)}, fit the $600 {fits.mean() * 100:.0f}%, then room for the drive too {(D1.adr[on] * 2 * 0.85 <= 600).mean() * 100:.0f}%; one contract: overnight ${D1.leg[on, 0].mean():+.0f}, on the same sessions drive + first hour ${(D1.leg[on, 1] + D1.leg[on, 2]).mean():+.0f}")
    if part == "5":
        F, FO, SI, SD = list(R.NAMES)[:4]
        So, no3 = R.old_sessions(gd, last="2026-11-20"), np.zeros((R.DAYS, 3), bool)
        say("5. the message's own table: every start day, 252 sessions, one evaluation and then two a month, medians. Its \"full\" is FULL-ON, its \"simple\" is SIMPLE+DRIVE")
        for lab, rng in (("today's price level", None), ("every range 536 points", 536.0)):
            D5, X5 = R.prep(So) if rng is None else ranged(So, rng)
            ko = np.flatnonzero(~np.isnan(D5.adr) & (D5.day >= G.dn("2011-03-01")) & (D5.day <= G.dn("2026-11-20")))
            year = np.array([int(str(np.datetime64(int(D5.day[k]), "D"))[:4]) for k in ko[:len(ko) - R.DAYS + 1]])
            for nm, a, b in (("2011-13", 2011, 2013), ("2014-20", 2014, 2020), ("2021-25", 2021, 2025), ("2011-25", 2011, 2025)):
                ii = np.flatnonzero((year >= a) & (year <= b))
                say(f"  {lab}, started {nm} ({len(ii):,} starts)")
                for name in (F, FO, SI, SD):
                    es, fs, _ = R.NAMES[name]
                    z = np.array([R.business(X5, ko[i:i + R.DAYS], no3, es, fs, 10.5, 999, True) for i in ii])
                    say(f"    {name:34s} payout 1 {R.med(z[:, 0]):>5s}  payout 2 {R.med(z[:, 1]):>5s}  money median {np.median(z[:, 2]):7,.0f}  average {z[:, 2].mean():7,.0f}  loss {100 * (z[:, 2] < 0).mean():3.0f}%")
        say("  missed trades: the 2,000 histories a half of r68_simple.py, at random")
        D1, X1 = R.prep(S)
        ok = np.array(ks)
        for h, (a, b) in R.HALVES.items():
            H = R.blocks(ok[(D1.day[ok] >= G.dn(a)) & (D1.day[ok] <= G.dn(b))], 2000, R.DAYS, 68)
            for name, p in ((F, 0.0), (F, 0.25), (FO, 0.0), (FO, 0.25), (FO, 0.4), (FO, 0.5), (SI, 0.0), (SI, 0.25), (SD, 0.0)):
                es, fs, _ = R.NAMES[name]
                miss = np.random.default_rng(2).random((2000, R.DAYS, 3)) < p
                z = np.array([R.business(X1, r, m, es, fs, 10.5, 999, True) for r, m in zip(H, miss)])
                say(f"    {h}  {name:30s} {100 * p:3.0f}% missed  payout 2 {R.med(z[:, 1]):>5s}  money median {np.median(z[:, 2]):7,.0f}  average {z[:, 2].mean():7,.0f}  loss {100 * (z[:, 2] < 0).mean():3.0f}%")
    if part == "6":
        no3, ok, bad, n = np.zeros((R.DAYS, 3), bool), np.array(ks), 0, 0
        D1, X1 = R.prep(S)
        for h, (a, b) in R.HALVES.items():
            H = R.blocks(ok[(D1.day[ok] >= G.dn(a)) & (D1.day[ok] <= G.dn(b))], 2000, R.DAYS, 68)[:40]
            for new, D2, X2, st, drive in ((Plain, D1, X1, R.SIMPLE, False), (Plain, D1, X1, R.SIMDRIVE, True), (Book, D0, X0, R.FULL, False)):
                w = 0
                for rec in H:
                    u, v = plain_business(new, S, D2, rec, drive), R.business(X2, rec, no3, st, st, 10.5, 999, False)
                    w += any(abs(p - q) > 1e-6 for p, q in zip(u, (v[0], v[1], v[2], v[3], v[4], v[6])))
                n, bad = n + len(H), bad + w
                say(f"6. the business in plain Python, {h}, {('FULL', '', 'SIMPLE', 'SIMPLE+DRIVE')[st]}: {len(H)} histories, {w} differ")
        say(f"   together {n} histories, {bad} differ")
    if part == "7":
        So = R.old_sessions(gd, last="2026-11-20")
        D7, X7 = R.prep(So)
        year = np.array([int(str(np.datetime64(int(d), "D"))[:4]) for d in D7.day])
        ko = np.flatnonzero(~np.isnan(D7.adr) & (D7.day >= G.dn("2011-03-01")) & (D7.day <= G.dn("2026-11-20")))
        first, only = np.zeros(3, bool), np.array([False, False, True])
        say("7. one contract, prices at today's level, costs in: trades, share won, average $, average in ranges (R)")
        for nm, a, b in (("2011-13", 2011, 2013), ("2014-20", 2014, 2020), ("2021-26", 2021, 2026)):
            q = ko[(year[ko] >= a) & (year[ko] <= b)]
            A14 = D7.adr[q]
            say(f"  {nm}: {len(q):,} sessions, range: median {np.median(A14):.0f}, average {A14.mean():.0f} points; {100 * (A14 <= 500).mean():.0f}% at 500 or less")
            rows = [(t, D7.has[q, j], D7.leg[q, j]) for j, t in enumerate(("full: overnight, stop 0.5 R", "full: drive with the add", "full: first-hour breakout"))]
            for t, dr, miss in (("simple: 7:30 order", False, first), ("simple: 6:35 trade alone", True, only)):
                v = np.array([R.simple_day(X7, k, 1.0, 600.0, 500.0, dr, miss) for k in q])
                rows.append((t, v[:, 0] > 0, v[:, 1]))
            for t, y, v in rows:
                u = v[y]
                say(f"    {t:30s}{y.sum():6d} trades{100 * (u > 0).mean():7.1f}% won{u.mean():+9.2f}$ (+- {2 * u.std() / len(u) ** .5:5.2f}){(u / (2 * A14[y])).mean():+8.4f} R")
        D8, X8 = ranged(So, 536.0)
        n = len(ko) - R.DAYS + 1
        no3 = np.zeros((R.DAYS, 3), bool)
        day = np.array([R.simple_day(X8, k, 1.0, 600.0, 500.0, False, first)[1] for k in range(D8.K)])
        one, runs, ev, money, p2s = [], [], [], [], []
        for i in range(n):
            rec = ko[i:i + R.DAYS]
            one.append(R.one_account(X8, rec, no3, R.SIMPLE, R.SIMPLE, True))
            z = R.business(X8, rec, no3, R.SIMPLE, R.SIMPLE, 10.5, 999, True)
            p2s.append(z[1])
            if z[1] < 9999:
                m = int(z[1])
                y = R.business(X8, rec[:m], no3[:m], R.SIMPLE, R.SIMPLE, 10.5, 999, True)
                ev.append(y[3]), money.append(y[2])
                x = day[rec[:m]]
                x, w, best = x[x != 0], 0, 0
                for v in x:
                    w = w + 1 if v < 0 else 0
                    best = max(best, w)
                runs.append(best)
        one, x = np.array(one), day[ko]
        done = one[(one[:, 0] >= 0)]
        say(f"  the 7:30 order only, every range 536 points, {n:,} starts 2011-25: won {100 * (x[x != 0] > 0).mean():.1f}%, {21 * (x < 0).mean():.1f} losing days a month, longest losing run before payout 2 (median) {np.median(runs):.0f} trading days with a trade")
        say(f"    evaluations: {100 * (done[:, 0] == 1).mean():.1f}% passed, {100 * (done[:, 2] == 0).mean():.1f}% never paid out; at payout 2 (median): session {np.median(p2s):.0f}, {np.median(ev):.0f} evaluations bought in all, ${np.median(money):,.0f} after fees")
    open(os.path.join(out, f"check{part}.txt"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:5])
