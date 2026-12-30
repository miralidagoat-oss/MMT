#!/usr/bin/env python3
"""Checks of r68_simple.py: (1) FULL against account.py, unscaled prices; (2) the pasted rules written again in plain Python from the session bars;
(3) every session's range set to one value (today's), 2,000 histories.  usage: ONR_OD_K=0.05 python3 -I r68_check.py DATA_DIR OUT_DIR PART (1, 2, 3 or 4)
(4) FULL against FULL-ON at actual prices, at today's level and by the size of the range, 1 funded account"""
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


def main(dd, out, part):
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
    open(os.path.join(out, f"check{part}.txt"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:4])
