#!/usr/bin/env python3
"""Every day and every year of the friend's "ONR Morning v1" from January 2011 to December 2026 (asked Dec 31 2026), next to this book's funded Lucid 25K (v2.9).

usage: ONR_OD_K=0.05 python3 -I r70_years.py trades R59_DATA_DIR DATA_DIR WORK_DIR PART/PARTS          every trade, two ways (below), and every day checked against r70_morning.morning
       ONR_OD_K=0.05 python3 -I r70_years.py accounts R59_DATA_DIR DATA_DIR WORK_DIR PART/PARTS        an evaluation, a funded account and a year of buying started on every session
       ONR_OD_K=0.05 python3 -I r70_years.py tables R59_DATA_DIR DATA_DIR WORK_DIR PARTS OUT_DIR INDEX_DAILY.json INDEX_LAST.json       the tables (r70_tables.py)
       ONR_OD_K=0.05 python3 -I r70_years.py code R59_DATA_DIR DATA_DIR WORK_DIR PART/PARTS FRIENDS_FILE.pine   the trades at the file's own prices against the friend's own code, bar by bar (pine_run.py)
       ONR_OD_K=0.05 python3 -I r70_years.py again R59_DATA_DIR DATA_DIR WORK_DIR PART/PARTS           a sample of the accounts in plain Python

Bars: 1 minute until Nov 20 2026 (a price feed until Nov 23 2018, then the Nasdaq future), 5 minutes from Nov 23 to Dec 31 2026 (the user's files, then Yahoo's).
Two ways:  now    the Nasdaq at 28,200 every morning, as in rounds 60-70: a move of 1% is worth the same in every year; 0.75 tick lost on market and stop fills, $1.00 a contract
           chart  the file's own prices, no slippage, $1.34, as the indicator's own list of trades counts. Only for the comparison with its code: the 1-minute file is back-adjusted, up to 21% above the prices of the day
An account starts every day fresh ($1,000 of room); "accounts" follows real ones."""
import csv
import os
import sys

import numpy as np
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_sim as M  # noqa: E402
import r61_gold as G  # noqa: E402
import r68_simple as R  # noqa: E402
import r69_check as Z  # noqa: E402
import r69_closer as C  # noqa: E402
import r70_check as K  # noqa: E402
import r70_morning as A  # noqa: E402
from r68_simple import COMM, DAYS, SLIP  # noqa: E402

LAST1, FIRST = G.dn("2026-11-20"), G.dn("2011-01-03")
WHOLE = np.array(A.RULES["whole"], np.int64)


class All:
    """both sets of sessions as one: X for the fast functions, session(k, now) for the plain ones"""

    def __init__(self, gd, data):
        S1, S5 = C.sessions(gd, 1), E.Sessions(E.load_npz(os.path.join(data, "NQFUT.npz")), E.load_npz(os.path.join(data, "SPXUSD.npz")), tf=5)
        (D1, X1), (D5, X5) = R.prep(S1), R.prep(S5)
        q = np.flatnonzero(D5.day > LAST1)
        assert D1.day[-1] == LAST1 and len(q) and np.all(np.diff(q) == 1)
        bars = X1[9].shape[0]
        X = []
        for i, (a, b) in enumerate(zip(X1, X5)):
            if a.shape[0] == D1.K:
                b = b[q] + (bars if i == 5 else 0)
            else:
                assert a.shape[0] == bars, i
            X.append(np.concatenate([a, b.astype(a.dtype)]))
        self.X, self.K1, self.q = tuple(X), D1.K, q
        self.day = np.r_[D1.day, D5.day[q]]
        self.parts = (S1, D1, 1), (S5, D5, 5)
        self.raw = [M.Data(None, 0.0, S=S) for S in (S1, S5)]                                          # unscaled ranges
        self.adr = X[0]
        half, w = self.X[1], self.X[5]
        self.full = np.flatnonzero(~half.astype(bool) & ~np.isnan(self.adr) & (w[:, 3] > w[:, 2]) & (self.day >= FIRST))      # days on which there can be a trade

    def session(self, k, now=True):
        i = int(k >= self.K1)
        S, D, tf = self.parts[i]
        k = int(k) if not i else int(self.q[k - self.K1])
        if not now:
            D0 = self.raw[i]

            class D:
                scale, adr, half, news = {k: 1.0}, D0.adr, D0.half, D0.news
        return Z.Session(S, D, k, tf)

    def price(self, k):
        """the Nasdaq at 6:35 (or when the night began) on that day"""
        i = int(k >= self.K1)
        D = self.parts[i][1]
        return G.NQ_NOW / D.scale[int(k) if not i else int(self.q[k - self.K1])]


def name(d):
    return str(np.datetime64(int(d), "D"))


def clock(m):
    """Pacific time of a minute counted from 18:00 in New York"""
    m = (int(m) + 1080 - 180) % 1440
    return f"{m // 60 % 12 or 12}:{m % 60:02d} {'AM' if m < 720 else 'PM'}"


def why(tr, w):
    """how a trade ended"""
    return {"target": "take-profit", "close": "closed at 1:00 PM"}.get(tr[5]) or ("stop that followed" if w[5] else "stop at the entry" if w[4] else "stop")


def trades(gd, data, work, part):
    q, n = map(int, part.split("/"))
    T = All(gd, data)
    os.makedirs(work, exist_ok=True)
    days, out, bad, path = T.full[q::n], [], 0, np.zeros(1500)
    res = np.zeros((len(days), 5))                                       # now: funded, evaluation; chart: funded, evaluation; this book's funded day
    cost = np.full(len(T.day), COMM)
    for i, k in enumerate(days):
        for way, (now, slip, fee) in enumerate(((True, SLIP, COMM), (False, 0.0, K.FEE))):
            s = T.session(k, now)
            rows = []
            for who in (0, 1):                                           # funded, evaluation
                when = []
                tr, usd = K.plain_day(s, 1000.0, 0.0, 0.0, bool(who), slip, fee, when=when)
                res[i, 2 * way + who] = usd
                rows.append([(t, w) for t, w in zip(tr, when)])
                if now:
                    size = max(1.0, min(10.0, np.floor(750.0 / T.adr[k] + 0.5))) if who else 1.0
                    v, c = A.morning(T.X, k, 600.0, 500.0, size, COMM, path, WHOLE, SLIP)
                    if c != len(tr) or abs(v - usd) > 1e-6:
                        bad += 1
                        print("DIFF", name(T.day[k]), who, tr, usd, v, c)
            for what in ("6:35", "7:30"):
                f, e = (next((x for x in r if x[0][0] == what), None) for r in rows)
                if f is None and e is None:
                    continue
                t, w = f or e
                usd = lambda x: "" if x is None else f"{x[0][2] * (2 * (x[0][4] - x[0][3]) * x[0][1] - fee):.6f}"                       # noqa: E731
                out.append(dict(way=("now", "chart")[way], date=name(T.day[k]), trade=what, side="BUY" if t[1] > 0 else "SELL", time_in=clock(w[0]), entry=f"{t[3]:.2f}", stop_points=f"{w[2]:.2f}", target_points=f"{w[3]:.2f}",
                                time_out="" if f is None else clock(f[1][1]), exit="" if f is None else f"{f[0][4]:.2f}", ended="" if f is None else why(*f), funded_usd=usd(f),
                                eval_mnq="" if e is None else e[0][2], eval_stop="" if e is None else f"{e[1][2]:.2f}", eval_target="" if e is None else f"{e[1][3]:.2f}", eval_time_out="" if e is None else clock(e[1][1]),
                                eval_exit="" if e is None else f"{e[0][4]:.2f}", eval_ended="" if e is None else why(*e), eval_usd=usd(e), price=f"{T.price(k):.2f}", day_range=f"{s.R:.2f}"))
        st = np.zeros(5)
        C.fund(T.X, st, k, A.CLOSER, cost, path)
        res[i, 4] = st[0]
    np.savez(os.path.join(work, f"days_{q}.npz"), k=days, day=T.day[days], res=res, adr=T.adr[days])
    with open(os.path.join(work, f"trades_{q}.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, out[0].keys())
        w.writeheader()
        w.writerows(out)
    print(f"part {part}: {len(days)} days {name(T.day[days[0]])} to {name(T.day[days[-1]])}, {len(out)} trades in two ways, {bad} days differ from the fast version")


@njit(cache=True)
def one_eval(X, k, K, am, cost, path, W):
    """one evaluation from session k on: 1 passed, -1 lost, 0 the data ended; sessions; the worst room"""
    st = np.zeros(5)
    for i in range(k, K):
        x = A.am_eval(X, st, i, cost[i], path, W, SLIP) if am else C.evaluation(X, st, i, cost)
        if x != 0:
            return x, i - k + 1
    return 0, K - k


@njit(cache=True)
def one_fund(X, k, K, am, cost, path, W, F):
    """one funded account from session k on, at most 1,200 sessions: payouts, $ paid out, sessions, over (0: the data ended)"""
    st, n, paid = np.zeros(5), 0, 0.0
    for i in range(k, min(K, k + 1200)):
        x, amt = A.am_fund(X, st, i, cost[i], path, W, SLIP) if am else C.fund(X, st, i, F, cost, path)
        if amt > 0:
            n, paid = n + 1, paid + amt
        if x != 0:
            return n, paid, i - k + 1, 1
    return n, paid, min(K, k + 1200) - k, int(k + 1200 <= K)


def accounts(gd, data, work, part):
    q, n = map(int, part.split("/"))
    T = All(gd, data)
    K0, cost, path = len(T.day), np.full(len(T.day), COMM), np.zeros(1500)
    first = int(np.searchsorted(T.day, FIRST))
    ks = np.arange(first, K0)[q::n]
    out = np.full((len(ks), 2, 17), np.nan)                              # for the friend's plan and this book: evaluation (result, sessions), funded (payouts, $, sessions, over), a year (11 figures of r70_morning.business)
    for i, k in enumerate(ks):
        for who in (0, 1):
            am = 1 - who
            out[i, who, :2] = one_eval(T.X, k, K0, am, cost, path, WHOLE)
            out[i, who, 2:6] = one_fund(T.X, k, K0, am, cost, path, WHOLE, A.CLOSER)
            if k + DAYS <= K0:
                out[i, who, 6:16] = A.business(T.X, np.arange(k, k + DAYS), am, am, WHOLE, A.CLOSER, cost, 7.0, 19)
    np.savez(os.path.join(work, f"accounts_{q}.npz"), k=ks, day=T.day[ks], out=out)
    print(f"part {part}: {len(ks)} starting sessions")


def code(gd, data, work, part, path):
    """the friend's own code at the file's own prices, its two fresh accounts, against the "chart" trades"""
    import pine_check as PC
    import pine_run as P
    q, n = map(int, part.split("/"))
    text = K.source(path) if hasattr(K, "source") else open(path, encoding="utf-8").read().replace("\u00a0", " ")
    rows = {}
    for f in range(n):
        for r in csv.DictReader(open(os.path.join(work, f"trades_{f}.csv"))):
            if r["way"] == "chart":
                rows[r["date"], r["trade"]] = r
    one, sec = K.minutes(gd, 1, "2010-12-01", "2026-11-20")
    five, sec5 = PC.feeds(data)
    night = np.flatnonzero(np.r_[True, np.diff((one.t + 360) // 1440) > 0])                                     # every session's first bar
    cut = np.r_[night[np.linspace(0, len(night) - 1, 2 * n).astype(int)[:-1]], len(one.t)]                      # the last part also takes the 5-minute bars
    jobs = [(one.cut(cut[z], cut[z + 1]), sec, 1, one.t[cut[z]], one.t[cut[z + 1] - 1]) for z in range(2 * n - 1) if z % n == q]
    if q == n - 1:
        i = int(np.searchsorted(five.t, (LAST1 + 1) * 1440))
        jobs.append((five.cut(i, len(five.t)), sec5, 5, five.t[i], five.t[-1]))
    count = bad = 0
    for bars, s30, tf, a, b in jobs:
        W = P.run(text, bars, s30, {"ACCOUNT 1/Type": "Off", "ACCOUNT 2/Type": "Off"}, last=False)
        got, first, last = {}, (a + 360) // 1440, (b + 360) // 1440
        for ms, k, kind, side, c, entry, stp, tgt, px, w, be in W.trades:
            d = (P.ny_minutes(ms) + 360 - tf) // 1440
            got.setdefault((name(d), "6:35" if kind == 1 else "7:30"), {})[k] = (side, c, entry, px, w, clock((P.ny_minutes(ms) + tf - 1080) % 1440))
        for key in sorted(set(got) | set(rows)):
            if not max(first, FIRST) <= G.dn(key[0]) <= last:
                continue
            r, g = rows.get(key), got.get(key, {})
            count += 1
            ok = r is not None
            for k, pre in ((1, ""), (0, "eval_")) if ok else ():
                x = g.get(k)
                has = r["funded_usd" if k else "eval_usd"] != ""
                if has != (x is not None):
                    ok = False
                elif has:
                    want = (1 if r["side"] == "BUY" else -1, 1 if k else int(r["eval_mnq"]), float(r["entry"]), float(r[pre + "exit"]), r[pre + "time_out"])
                    word = {"take-profit": "target hit", "closed at 1:00 PM": "closed 1:00 PM", "stop at the entry": "out at the entry", "stop that followed": "trailing stop"}.get(r[pre + "ended"], "stopped out")
                    ok &= want[:2] == x[:2] and abs(want[2] - x[2]) < 0.006 and abs(want[3] - x[3]) < 0.006 and want[4] == x[5] and word == x[4]
            if not ok:
                bad += 1
                if bad < 6:
                    print("DIFF", key, r, g)
    t = f"part {part}: {count} of {len(rows)} trades at the file's own prices against the friend's own code, {bad} differ"
    open(os.path.join(work, f"code_{q}.txt"), "w").write(t + "\n")
    print(t)


def again(gd, data, work, part):
    """a sample of evaluations, funded accounts and years in plain Python"""
    q, n = map(int, part.split("/"))
    T = All(gd, data)
    made, bad, count = {}, 0, [0, 0, 0]

    def s(k):
        if k not in made:
            made[k] = T.session(k)
        return made[k]
    for f in range(n):
        z = np.load(os.path.join(work, f"accounts_{f}.npz"))
        for i, k in list(enumerate(z["k"]))[:: 23 * n // n][q::n]:
            for who in (0, 1):
                v = z["out"][i, who]
                a = K.Morning(False) if who == 0 else Z.Evaluation()
                r, j = None, int(k)
                while r is None and j < len(T.day):
                    r = a.day(s(j), 0.0)
                    r, j = r[0] if who == 0 else r, j + 1
                u = ({"passed": 1, None: 0}.get(r, -1), j - k)
                f0 = K.Morning(True) if who == 0 else Z.Funded()
                over, j, pays = None, int(k), []
                while not over and j < min(len(T.day), k + 1200):
                    x = f0.day(s(j), 0.0) if who == 0 else f0.day(s(j), 0.0, True, 50, 19)
                    over, j = x[0], j + 1
                    if x[1]:
                        pays.append(x[1])
                u += (len(pays), sum(pays), j - k)
                same = all(abs(x - y) < 1e-6 for x, y in zip(u, v[:5]))
                count[0] += 1
                count[1] += 1
                if not np.isnan(v[6]) and i % 3 == 0:
                    y = K.years([s(j) for j in range(k, k + DAYS)], [0.0] * DAYS, who == 0, who == 0)
                    same &= all(abs(a - b) < 1e-6 for a, b in zip(y, v[6:12]))
                    count[2] += 1
                if not same:
                    bad += 1
                    if bad < 4:
                        print("DIFF", name(T.day[k]), who, u, v)
    t = f"part {part}: {count[0]} evaluations, {count[1]} funded accounts and {count[2]} years of buying in plain Python, {bad} differ"
    open(os.path.join(work, f"again_{q}.txt"), "w").write(t + "\n")
    print(t)


if __name__ == "__main__":
    assert E.OD_K == 0.05
    from r70_tables import tables
    {"trades": trades, "accounts": accounts, "tables": tables, "code": code, "again": again}[sys.argv[1]](*sys.argv[2:])
