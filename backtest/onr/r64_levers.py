#!/usr/bin/env python3
"""Round 64, for information (nothing is judged and nothing in the plan changes): what every way to make more out of the $1,000 plan is worth.

usage: ONR_OD_K=0.05 python3 -I r64_levers.py run DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES]
       ONR_OD_K=0.05 python3 -I r64_levers.py parts DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES]    (the halves of the data, the 205 real starts)
       ONR_OD_K=0.05 python3 -I r64_levers.py check DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES A CASE]

The plan as it is (round 63: a Lucid 25K every 7 trading days, $1,000 of your own money at most, payouts first, Topstep's call-up on), and one
change at a time on the same histories of 36 months, so a difference comes from the change and not from other random months.

A missed trade: you have three moments a day (Pacific time): 3:10 PM the overnight trade, 6:35 AM the drive (and the ORB leg), 7:30-10:00 AM the
first hour's breakout orders. Whoever misses one misses it in every account. An evaluation whose one trade of the day it was then does nothing
that day (the indicator has used its trade up); a funded account makes nothing with that leg, and its risk stays counted in the day's budget, as
the indicator counts it. "Made up": what you missed doesn't count. An evaluation that missed its overnight trade takes the next morning's drive,
if there is one, and in a funded account the later trades of the day may use the risk of the missed one. A late drive: the same direction and
distances, from the price at the open of a later 5-minute bar."""
import copy
import csv
import os
import sys
from multiprocessing import get_context
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_scale as R  # noqa: E402
import r60_sim as M  # noqa: E402
import r61_gold as G  # noqa: E402
import r63_thousand as T  # noqa: E402

say, save, write = R.say, R.save, T.write
EDGES = T.EDGES[:3]
LEGS = ("3:10 PM", "6:35 AM", "7:30-10 AM")
SHARES = (0.05, 0.10, 0.20, 0.30, 0.50)
PRICES = (71.86, 40.24, 35.21, 30.18, 25.15)                    # without the 30% code; 20%, 30%, 40% and 50% under today's $50.30
LIMITS = (1500.0, 2000.0, 3000.0)
LATE = (1, 2, 3, 6, 12)                                          # 5-minute bars
N = R.N36


class Missed:
    """the sessions of D eight times: copy b has the legs of b's bits missed (1 overnight, 2 drive and ORB, 4 first hour)"""

    def __init__(self, D, madeup=False):
        """madeup: a missed trade counts for nothing, neither as an evaluation's trade of the day nor in a funded account's budget"""
        self.day, self.mon, self.slip, self.comm, self.K = D.day, D.mon, D.slip, D.comm, D.K
        adr, half, news, on, od, w, e, leg, has, o, c, lo, hi, cost, _, _ = D.tup()
        b = np.repeat(np.arange(8), D.K)
        on8, od8, leg8 = np.tile(on, 8), np.tile(od, 8), np.tile(leg, (8, 1))
        its_trade = (on8 != 0) & ~np.tile(news, 8)               # the evaluation's trade of that day is the overnight one
        if not madeup:
            od8[(b & 1 > 0) & its_trade] = 0
        on8[b & 1 > 0] = 0
        od8[b & 2 > 0] = 0
        leg8[b & 1 > 0, 0] = 0.0
        leg8[b & 2 > 0, 1] = 0.0
        leg8[b & 2 > 0, 3] = 0.0
        leg8[b & 4 > 0, 2] = 0.0
        has8 = np.tile(has, (8, 1))
        if madeup:
            has8[b & 1 > 0, 0] = False
            has8[b & 2 > 0, 1] = False
            has8[b & 2 > 0, 3] = False
        t = lambda x: np.tile(x, (8,) + (1,) * (x.ndim - 1))      # noqa: E731
        self._t = (t(adr), t(half), t(news), on8, od8, t(w), t(e), leg8, has8, o, c, lo, hi, t(cost), M.gold_none(8 * D.K), np.zeros((8 * D.K, 6, 4)))

    def tup(self):
        return self._t


def late(D, bars):
    """D with every 6:35 AM trade entered `bars` 5-minute bars later"""
    d = copy.copy(D)
    d.w, d.e, d.leg, d.cmin, d.cmax = (x.copy() for x in (D.w, D.e, D.leg, D.cmin, D.cmax))
    for k in np.flatnonzero(D.has[:, 1]):
        a, b, s = D.w[k, 2] + bars, D.w[k, 3], D.od[k]
        assert a < b
        o, h, lo, c = D.o[a:b], D.h[a:b], D.l[a:b], D.c[a:b]
        d.w[k, 2], d.e[k, 1] = a, o[0]
        d.cmin[a:b], d.cmax[a:b] = np.minimum.accumulate(lo), np.maximum.accumulate(h)
        E0 = o[0] + s * D.slip
        d.leg[k, 1] = M._pyr(o, h, lo, c, 0, b - a, s, E0, D.adr[k], D.slip, D.cost[k])
        d.leg[k, 3] = (M._walk(o, h, lo, c, 0, b - a, s, E0, 0.10 * D.adr[k], 1.0 * D.adr[k], D.slip)[0] - E0) * s * M.PV - D.cost[k]
    return d


def luck(B):
    """one number per history, session and moment: a trade is missed when it is below the share, so that a smaller share misses a part of the same trades"""
    return np.random.default_rng(6401).random((B, N, 3))


def paths(K, H, U, share=None, always=(), madeup=False):
    bits = np.zeros(H.shape, np.int64)
    for j in range(3):
        bits += (1 << j) * ((U[:, :, j] < share) if share else (j in always))
    return H + K * bits


def plan(price=T.PRICE, limit=T.LIMIT, daily=False, tax=0.30, third=None):
    x = R.plan(("V1",) if daily else (), call=True)
    X, LV, ST, FP, prm = x
    prm.update({0: tax, 1: 7, 2: 0.0, 8: limit, 9: 5, 14: 1.0})
    X[LV[0, 0, 0], M.FLAT] = price
    if third:                                                    # a third firm with Lucid's accounts and rules, from a day on, once the business has the cash
        LV[2] = LV[0]
        FP[2] = third[0], third[1], 5, 5, 10, 1e18, 0
    return x


THIRD = (14 * 30.44, 15000.0)
WAYS = ([("the plan as it is", {}, {})] +
        [(f"you miss {100 * s:.0f}% of the trades", {}, dict(share=s)) for s in SHARES] +
        [(f"never there at {w}", {}, dict(always=a)) for w, a in (("3:10 PM", (0,)), ("6:35 AM", (1,)), ("7:30-10 AM", (2,)), ("all in the morning", (1, 2)))] +
        [(f"you miss {100 * s:.0f}% of the trades, made up", {}, dict(share=s, madeup=True)) for s in (0.10, 0.20, 0.30)] +
        [(f"never there at {w}, made up", {}, dict(always=a, madeup=True)) for w, a in (("3:10 PM", (0,)), ("6:35 AM", (1,)))] +
        [(f"every 6:35 AM trade {5 * x} minutes late", {}, dict(bars=x)) for x in LATE] +
        [(f"an evaluation costs ${p:.2f}", dict(price=p), {}) for p in PRICES] +
        [(f"${x:,.0f} of your own money at most", dict(limit=x), {}) for x in LIMITS] +
        [("Topstep's daily limit from the 50K step on", dict(daily=True), {}),
         ("25% of a payout for tax instead of 30%", dict(tax=0.25), {}),
         ("a third firm with Lucid's rules from month 14 on, with $15,000", dict(third=THIRD), {}),
         ("the daily limit, and you miss 10% of the trades", dict(daily=True), dict(share=0.10)),
         ("the daily limit and a third firm", dict(daily=True, third=THIRD), {}),
         ("the daily limit and $2,000 of your own money", dict(daily=True, limit=2000.0), {})])


def which(miss):
    """the data a way runs on: every 6:35 AM trade so many bars late, or the eightfold sessions as they are or `madeup`"""
    return "madeup" if miss.get("madeup") else miss.get("bars", 0)


def _run(a):
    """final money, first payout (months), year 1, 2 years, own money, gross payouts, fees, tax set aside, accounts open at most"""
    edge, bars, rec, pl, lo, hi = a
    D, (X, LV, ST, FP, prm) = R._J[edge, bars], pl
    H = R._J[rec][lo:hi]
    p = M.base_prm()
    for q, v in prm.items():
        p[q] = v
    out, sp = np.empty((hi - lo, 9)), np.zeros(N)
    for i, r in enumerate(H):
        x, tab, _ = M.run_plan(D.tup(), X, r, D.day, D.mon, 0, N, LV, ST, FP, p, D.slip, D.comm, M.MONTH_DAYS, sp, np.full(16, -1.0))
        t = tab[:, 0] - tab[:, 1]
        out[i] = t[35], x[8] / 30.44 if x[8] >= 0 else np.nan, t[11], t[23], x[1], x[2], x[3], x[4], x[10]
    return out


def figures(z):
    f = lambda q: float(np.percentile(z[:, 0], q))                                             # noqa: E731
    return dict(average=float(z[:, 0].mean()), typical=f(50), worst=f(10), best=f(90), loses=100 * float((z[:, 0] < 0).mean()), never=100 * float(np.isnan(z[:, 1]).mean()),
                pays=float(np.nanmedian(z[:, 1])), year1=float(np.median(z[:, 2])), own=float(np.median(z[:, 4])), fees=float(np.median(z[:, 6])))


HEAD = f"{'':66s}{'average':>9s} {'typical':>9s} {'worst 10%':>9s} {'best 10%':>9s} {'loss':>6s} {'never':>6s} {'1st pay':>7s} {'year 1':>7s} {'fees':>7s} | average against the plan (its error)"


def prepare(dd, gd, B):
    D = T.load(dd, gd, EDGES)
    H, U = R.hist(D, "all", B, N, 604), luck(B)                                                # round 63's histories
    for k, _, _ in EDGES:
        R._J["raw", k] = R._J[k]
        for x in LATE:
            R._J[k, x] = late(R._J["raw", k], x)
        R._J[k, 0], R._J[k, "madeup"] = Missed(R._J["raw", k]), Missed(R._J["raw", k], True)
    for nm, _, miss in WAYS:
        R._J[nm] = H if "bars" in miss else paths(D.K, H, U, **miss)
    R._J["H"], R._J["luck"] = H, U
    return D


def run(dd, gd, out, B):
    prepare(dd, gd, B)
    jobs = [(k, nm, which(miss), plan(**o)) for k, _, _ in EDGES for nm, o, miss in WAYS]
    todo = [(j, (k, x, nm, pl, a, min(a + 250, B))) for j, (k, nm, x, pl) in enumerate(jobs) for a in range(0, B, 250)]
    with get_context("fork").Pool(4) as p:
        res = p.map(_run, [t for _, t in todo], chunksize=1)
    Z = {}
    for (j, _), r in zip(todo, res):
        Z.setdefault(jobs[j][:2], []).append(r)
    Z = {q: np.concatenate(v) for q, v in Z.items()}
    say(f"Round 64, for information: what each change is worth in the plan of round 63 (payouts first, a Lucid 25K every 7 sessions, ${T.LIMIT:,.0f} of your own money at most, Topstep's")
    say(f"call-up on), one at a time; {B:,} histories of 36 months from all sessions, after 30% tax, your own money subtracted")
    say("loss: ends with less than was put in; never: no payout in 36 months; 1st pay: its month; fees: evaluations bought, in all")
    rows = []
    for k, _, words in EDGES:
        say(f"\n{words}")
        say(HEAD)
        z0 = Z[k, WAYS[0][0]]
        more = [(nm, Z[k, nm]) for nm, _, _ in WAYS]
        z = z0.copy()
        z[:, 0] += 0.30 * np.minimum(z[:, 6], 0.9 * z[:, 5])                                    # the fees come off the income before the tax
        more.append(("the evaluation fees come off your taxable income", z))
        for nm, z in more:
            f, d = figures(z), z[:, 0] - z0[:, 0]
            s = (f"{nm:66s}{f['average']:9,.0f} {f['typical']:9,.0f} {f['worst']:9,.0f} {f['best']:9,.0f} {f['loses']:5.1f}% {f['never']:5.1f}% {f['pays']:7.1f} {f['year1']:7,.0f} "
                 f"{f['fees']:7,.0f}")
            if nm != WAYS[0][0]:
                s += f" | {d.mean():+9,.0f} ({d.std() / np.sqrt(B):,.0f}), {100 * (d.mean() / z0[:, 0].mean()):+.0f}%"
            say(s)
            rows.append(dict(edge=words, change=nm, average_usd=round(f["average"]), typical_usd=round(f["typical"]), worst_tenth_usd=round(f["worst"]), best_tenth_usd=round(f["best"]),
                             loses_pct=round(f["loses"], 1), never_paid_pct=round(f["never"], 1), first_payout_month=round(f["pays"], 1), year1_usd=round(f["year1"]),
                             own_usd=round(f["own"]), fees_usd=round(f["fees"]), more_on_average_usd=round(d.mean()), its_error_usd=round(d.std() / np.sqrt(B))))
    save(out, "levers.txt")
    write(out, "levers.csv", rows)


SOME = ("you miss 10% of the trades", "you miss 20% of the trades", "never there at 3:10 PM", "never there at 3:10 PM, made up", "never there at 7:30-10 AM",
        "every 6:35 AM trade 5 minutes late", "every 6:35 AM trade 15 minutes late", "every 6:35 AM trade 30 minutes late", "Topstep's daily limit from the 50K step on")


DRAWS = 20


def _real(a):
    """the same nine figures for the real starts ks, row g of the paths"""
    edge, bars, rec, pl, ks, g = a
    D, (X, LV, ST, FP, prm) = R._J[edge, bars], pl
    p, out = M.base_prm(), np.empty((len(ks), 9))
    for q, v in prm.items():
        p[q] = v
    for i, k in enumerate(ks):
        k1 = min(D.K, int(np.searchsorted(D.day, D.day[k] + 36 * 30.44)))
        x, tab, _ = M.run_plan(D.tup(), X, R._J[rec][g], D.day, D.mon, k, k1, LV, ST, FP, p, D.slip, D.comm, M.MONTH_DAYS, np.zeros(k1 - k), np.full(16, -1.0))
        t = tab[:, 0] - tab[:, 1]
        out[i] = t[35], x[8] / 30.44 if x[8] >= 0 else np.nan, t[11], t[23], x[1], x[2], x[3], x[4], x[10]
    return out


def parts(dd, gd, out, B):
    """does it hold in each half of the data, and from real start dates?"""
    D = prepare(dd, gd, B)
    U = luck(B)
    ways = [WAYS[0]] + [w for w in WAYS if w[0] in SOME]
    assert len(ways) == len(SOME) + 1
    where = {"design": "histories from Dec 2019 to Nov 2022", "confirmation": "histories from Dec 2022 to Nov 2026"}
    for q in where:
        h = R.hist(D, q, B, N, 603)                                                            # round 63's
        for nm, _, miss in ways:
            R._J[q, nm] = h if "bars" in miss else paths(D.K, h, U, **miss)
    ks, u = np.array(G.starts(D)), np.random.default_rng(6402).random((DRAWS, D.K, 3))
    for nm, _, miss in ways:                                                                   # missed at random: 20 draws of the days, the average of them
        R._J["real", nm] = np.arange(D.K)[None] if "bars" in miss else paths(D.K, np.repeat(np.arange(D.K)[None], DRAWS if "share" in miss else 1, axis=0),
                                                                              u if "share" in miss else u[:1], **miss)
    where["real"] = f"the {len(ks)} real starts"
    jobs = [(k, q, nm, which(miss), plan(**o)) for k, _, _ in EDGES[:2] for q in where for nm, o, miss in ways]
    a = [(j, (k, x, (q, nm), pl, lo, min(lo + 250, B))) for j, (k, q, nm, x, pl) in enumerate(jobs) if q != "real" for lo in range(0, B, 250)]
    b = [(j, (k, x, (q, nm), pl, ks, g)) for j, (k, q, nm, x, pl) in enumerate(jobs) if q == "real" for g in range(len(R._J[q, nm]))]
    with get_context("fork").Pool(4) as p:
        ra, rb = p.map_async(_run, [t for _, t in a], chunksize=1), p.map_async(_real, [t for _, t in b], chunksize=1)
        res = list(zip([j for j, _ in a], ra.get())) + list(zip([j for j, _ in b], rb.get()))
    Z = {}
    for j, r in res:
        Z.setdefault(jobs[j][:3], []).append(r)
    Z = {q: np.concatenate(v) for q, v in Z.items()}
    say(f"Round 64, for information: some of the changes in each half of the data ({B:,} histories of 36 months each) and from the {len(ks)} real starts")
    say(f"(real starts: trades missed at random are the average of {DRAWS} draws of the days)")
    say(f"{'':50s}" + "".join(f"| {w:^50s}" for w in where.values()))
    rows = []
    for k, _, words in EDGES[:2]:
        say(f"\n{words}\n{'':50s}" + f"| {'average':>9s} {'':>6s} {'typical':>9s} {'loss':>6s} {'1st pay':>7s} {'year 1':>8s} " * 3)
        for nm, _, _ in ways:
            s = f"{nm:50s}"
            for q in where:
                z, z0 = Z[k, q, nm], Z[k, q, WAYS[0][0]]
                f, d = figures(z), 100 * (z[:, 0].mean() / z0[:, 0].mean() - 1)
                s += f"| {f['average']:9,.0f} {d:+5.0f}% {f['typical']:9,.0f} {f['loses']:5.1f}% {f['pays']:7.1f} {f['year1']:8,.0f} "
                rows.append(dict(edge=words, where=where[q], change=nm, average_usd=round(f["average"]), against_plan_pct=round(d, 1), typical_usd=round(f["typical"]),
                                 loses_pct=round(f["loses"], 1), first_payout_month=round(f["pays"], 1), year1_usd=round(f["year1"])))
            say(s)
    save(out, "parts.txt")
    write(out, "parts.csv", rows)


# ------------------------------------------------------------------------------------------------ the second version
FAR = 10 ** 6


def plain_drive(D, r, bars):
    """the funded drive entered `bars` bars late, walked bar by bar: stop 0.35 ADR, a second contract at +0.15 ADR (the stop then at the first entry at least),
    a stop 0.25 ADR behind the best price, out at the last close; and the ORB leg: stop 0.10 ADR, target 1 ADR. $ of one contract each"""
    a, b, s, A = D.w[r, 2] + bars, D.w[r, 3], int(D.od[r]), D.adr[r]
    # everything in the direction of the trade: for a sell the prices are turned around
    O, C = s * D.o[a:b], s * D.c[a:b]
    Hi, Lo = (D.h[a:b], D.l[a:b]) if s > 0 else (-D.l[a:b], -D.h[a:b])
    first = O[0] + D.slip
    stop, top, second, out = first - 0.35 * A, first, None, None
    for q in range(b - a):
        if Lo[q] <= stop:
            out = min(stop, O[q]) - D.slip
            break
        top = max(top, Hi[q])
        if second is None and top - first >= 0.15 * A:
            second = max(first + 0.15 * A, O[q]) + D.slip
            stop = max(stop, first)
        stop = max(stop, top - 0.25 * A)
    out = C[-1] - D.slip if out is None else out
    pyramid = (out - first) * 2.0 - D.cost[r] + (0.0 if second is None else (out - second) * 2.0 - D.cost[r])
    out = None
    for q in range(b - a):
        if Lo[q] <= first - 0.10 * A:
            out = min(first - 0.10 * A, O[q]) - D.slip
        elif Hi[q] >= first + A + 0.25:
            out = first + A
        if out is not None:
            break
    return pyramid, ((C[-1] - D.slip if out is None else out) - first) * 2.0 - D.cost[r]


def plain_eval(D, T_, st, r, age, missed, bars=0, madeup=False):
    """one session of an evaluation when the moments in `missed` (0 overnight, 1 drive and ORB, 2 first hour) are missed, on the untouched data"""
    adr, half, news, on, od = D.tup()[:5]
    its_trade = 0 if on[r] != 0 and not news[r] else 1 if od[r] != 0 and not half[r] else None
    if its_trade == 1 and bars and not np.isnan(adr[r]):
        return late_eval(D, T_, st, r, age, bars)
    if madeup and its_trade == 0 and 0 in missed and od[r] != 0 and not half[r] and 1 not in missed:
        return late_eval(D, T_, st, r, age, 0) if not np.isnan(adr[r]) else M.eval_step(D.tup(), T_, st, r, age, D.slip, D.comm)
    if its_trade is not None and its_trade not in missed:
        return M.eval_step(D.tup(), T_, st, r, age, D.slip, D.comm)
    if age >= T_[M.E_DAYS]:
        return -1, 0
    floor = T_[M.E_LOCK] if st[1] >= T_[M.E_MLL] + T_[M.E_LOCK] else st[1] - T_[M.E_MLL]
    return (-1 if st[0] - floor < 0.05 * T_[M.E_MLL] else 0), 0


def late_eval(D, T_, st, r, age, bars):
    """an evaluation's drive entered late: its size, stop and target from the account's state, walked bar by bar"""
    if age >= T_[M.E_DAYS]:
        return -1, 0
    floor = T_[M.E_LOCK] if st[1] >= T_[M.E_MLL] + T_[M.E_LOCK] else st[1] - T_[M.E_MLL]
    left, k = st[0] - floor, T_[M.E_MLL] / 1000.0
    if left < 50.0 * k:
        return -1, 0
    n, sd, td = M.eval_bracket(T_, D.adr[r], left, st[2], st[0], D.comm)
    a, b, s = D.w[r, 2] + bars, D.w[r, 3], int(D.od[r])
    entry = s * (D.o[a] if bars else D.e[r, 1]) + D.haircut[r] + D.slip        # on time: the close of the bar that gave the signal
    out = None
    for q in range(a, b):
        bad, good = (D.l[q], D.h[q]) if s > 0 else (-D.h[q], -D.l[q])
        if bad <= entry - sd:
            out = min(entry - sd, s * D.o[q]) - D.slip
        elif good >= entry + td + 0.25:
            out = entry + td
        if out is not None:
            break
    if out is None:
        out = s * D.c[b - 1] - D.slip
    day = n * ((out - entry) * 2.0 - D.comm)
    st[0] += day
    st[2] = max(st[2], day)
    if st[0] <= floor:
        return -1, 1
    st[1] = max(st[1], st[0])
    return int(st[0] >= max(T_[M.E_TARGET], st[2] / T_[M.E_PASS])), 1


def plain_fund(D, T_, st, r, orb, missed, bars=0, madeup=False):
    """one session of a funded account, written out: the legs in their order inside the day's budget; a missed one makes nothing"""
    adr, half, _, _, _, _, _, leg, has = D.tup()[:9]
    k = T_[M.F_MLL] / 1000.0
    floor = T_[M.F_LOCKPAY] if st[2] > 0 else T_[M.F_LOCK] if st[1] >= T_[M.F_MLL] + T_[M.F_LOCK] else st[1] - T_[M.F_MLL]
    if st[0] - floor < T_[M.F_ABANDON]:
        return -1, 0.0, 0
    day = 0.0
    if not np.isnan(adr[r]):
        n = min(max(int(T_[M.F_REF] / adr[r] + 0.5), 1), int(T_[M.F_MAXN]))
        left = min(T_[M.F_BUDGET], st[0] - floor - 10.0 * k)
        for col, risk, moment in ((0, 0.50, 0), (1, 0.35, 1), (3, 0.10, 1), (2, 0.25, 2)):
            if madeup and moment in missed:
                continue
            risk *= adr[r] * 2.0 * n
            if (moment > 0 and half[r]) or (col == 3 and not orb) or not has[r, col] or risk > left:
                continue
            left -= risk
            if moment == 1 and bars:
                day += n * plain_drive(D, r, bars)[0 if col == 1 else 1]
            elif moment not in missed:
                day += n * leg[r, col]
    st[0] += day
    if st[0] <= floor:
        return -1, 0.0, 1
    st[1] = max(st[1], st[0])
    st[3] += day >= T_[M.F_QDAY]
    if st[3] < 5 or st[0] < T_[M.F_NEEDPROFIT] or st[0] <= st[4]:
        return 0, 0.0, 1
    pay = min(T_[M.F_CAP], max(500.0, st[0] / 2))
    st[0] -= pay
    st[2], st[3], st[4], st[5] = st[2] + 1, 0, st[0], st[5] + pay
    return int(st[2] >= T_[M.F_MAXPAY]), pay, 1


def case(a):
    """one history of one way, compiled on the eightfold data against plain Python on the untouched data: (same, figures, end)"""
    import r62_check as C
    import r62_order as O
    k, w, i = a
    nm, o, miss = WAYS[w]
    bars = miss.get("bars", 0)
    D, D8, (X, LV, ST, FP, prm) = R._J["raw", k], R._J[k, which(miss)], plan(**o)
    p = M.base_prm()
    for q, v in prm.items():
        p[q] = v
    when = np.full(16, -1.0)
    r, tab, cnt = M.run_plan(D8.tup(), X, R._J[nm][i], D.day, D.mon, 0, N, LV, ST, FP, p, D.slip, D.comm, M.MONTH_DAYS, np.zeros(N), when)
    U = R._J["luck"][i]
    gone = [{j for j in range(3) if (U[s, j] < miss["share"] if "share" in miss else j in miss.get("always", ()))} for s in range(N)]
    mine = SimpleNamespace(**vars(M))
    mine.eval_step = lambda _, T_, st, x, age, *b: plain_eval(D, T_, st, x % FAR, age, gone[x // FAR], bars, miss.get("madeup"))  # noqa: E731
    mine.fund_step = lambda _, T_, st, x, orb: plain_fund(D, T_, st, x % FAR, orb, gone[x // FAR], bars, miss.get("madeup"))                    # noqa: E731
    keep, C.M = C.M, mine
    log = {}
    ladder = ["T25", "T50d", "T150d"] if o.get("daily") else ["T25", "T50n", "T150n"]
    t, fd, cn = C.business(D, O.REF, np.arange(N) * FAR + R._J["H"][i], True, o.get("limit", T.LIMIT), mixed=(7, 7), topstep_ladder=ladder, enough_at=0.0, log=log,
                           third=o.get("third"), tax=o.get("tax", 0.30), price25=o.get("price"))
    C.M = keep
    ok = np.allclose(tab[:, :4], t, atol=0.01, equal_nan=True) and (r[8] < 0 if fd is None else r[8] == fd) and cnt[:, 0].sum() == cn
    ok = ok and when[12] == log.get("third", -1.0) and when[11] == log.get("joins", -1.0)
    return bool(ok), 36 * 4 + 4, float(tab[-1, 0] - tab[-1, 1])


def check(dd, gd, out, n):
    prepare(dd, gd, 2000)
    rng = np.random.default_rng(6464)
    jobs = [(k, w, int(i)) for k, _, _ in EDGES for w in range(len(WAYS)) for i in rng.choice(2000, n, replace=False)]
    with get_context("fork").Pool(4) as pool:
        done = pool.map(case, jobs, chunksize=2)
    bad = [j for j, x in zip(jobs, done) if not x[0]]
    print("\n".join(f"DIFF {k}, {WAYS[w][0]}, history {i}" for k, w, i in bad[:10]))
    s = [f"Round 64's check: {len(WAYS)} ways x 3 sizes of the edge x {n} histories of 36 months against a second version in plain Python that knows nothing of the eightfold data; "
         f"{sum(x[1] for x in done):,} figures (money, own money, payouts and fees after every month, first payout, evaluations bought, the day the second and the third firm join), "
         f"{sum(x[2] < 0 for x in done)} histories end with a loss: {len(bad)} histories differ"]
    # the plan as it is, other limits and the daily limit have been published before: the same figures must come out
    mine = {(x["edge"], x["change"]): x for x in csv.DictReader(open(os.path.join(out, "levers.csv")))}
    old, same = os.path.join(os.path.dirname(os.path.abspath(out)), "results_r63"), 0
    for x in csv.DictReader(open(os.path.join(old, "thousand_near.csv"))):
        if (x["every"], x["open_at_most"], x["pays"], x["where"]) == ("7", "5", "payouts first", "histories of all sessions") and (x["edge"], WAYS[0][0]) in mine:
            y = mine[x["edge"], WAYS[0][0]]
            for c in ("average_usd", "typical_usd", "worst_tenth_usd", "best_tenth_usd", "loses_pct", "never_paid_pct", "year1_usd", "own_usd"):
                assert x[c] == y[c], (x["edge"], c, x[c], y[c])
                same += 1
    for x in csv.DictReader(open(os.path.join(old, "road_months.csv"))):
        if x["month"] == "36" and x["plan"].startswith(T.WORDS["payouts"]) and x["edge"] in [e[2] for e in EDGES]:
            y = mine[x["edge"], WAYS[0][0] if x["plan"] == T.WORDS["payouts"] else "Topstep's daily limit from the 50K step on"]
            assert (x["typical"], x["average"], x["worst_tenth"], x["best_tenth"]) == (y["typical_usd"], y["average_usd"], y["worst_tenth_usd"], y["best_tenth_usd"]), (x, y)
            same += 4
    s.append(f"the plan as it is and Topstep's daily limit give round 63's published figures again ({same} figures)")
    print("\n".join(s), flush=True)
    open(os.path.join(out, "levers_check.txt"), "w").write("\n".join(s) + "\n")
    assert not bad


if __name__ == "__main__":
    assert E.OD_K == 0.05
    os.makedirs(sys.argv[4], exist_ok=True)
    if sys.argv[1] in ("run", "parts"):
        globals()[sys.argv[1]](*sys.argv[2:5], int(sys.argv[5]) if len(sys.argv) > 5 else 2000)
    else:
        check(*sys.argv[2:5], int(sys.argv[5]) if len(sys.argv) > 5 else 4)
