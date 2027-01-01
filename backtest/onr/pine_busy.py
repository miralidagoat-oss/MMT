#!/usr/bin/env python3
"""Indicator v3.0's BUSY DAY (README round 71) against a second calculation in plain Python; and with the switch off against v2.9's own code.

usage: ONR_OD_K=0.05 python3 -I pine_busy.py off    DATA_DIR PINE_FILE OUT_FILE q/n OLD_PINE_FILE
       ONR_OD_K=0.05 python3 -I pine_busy.py trades DATA_DIR PINE_FILE OUT_FILE q/n              5-minute bars; with R59_DATA_DIR: 1-minute bars
       ONR_OD_K=0.05 python3 -I pine_busy.py texts  DATA_DIR PINE_FILE OUT_FILE q/n
       ONR_OD_K=0.05 python3 -I pine_busy.py mistakes DATA_DIR PINE_FILE OUT_FILE q/n            plants one mistake at a time: is every one noticed?
  off     every account, whole history and random moments: trades, alerts, labels, boxes and both tables are the same as in v2.9, apart from the version's number
  trades  every trade and every alert of busy days, fresh and random accounts, every last look
  texts   'Next step', 'Last instruction' (also on a bar that is still forming), 'Size and stops now', 'Open now', 'Action', the first row and the list's title at random moments
Every expected number and text comes from this file and pine_panel.py, never from the Pine code."""
import math
import os
import sys
from datetime import date, datetime, timedelta

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pine_check as C  # noqa: E402
import pine_panel as N  # noqa: E402
import pine_run as P  # noqa: E402
import r60_sim as M  # noqa: E402
from holidays import half_day  # noqa: E402

LOOKS = {"7:45 AM": 645, "8:00 AM": 660, "8:15 AM": 675, "8:30 AM": 690, "9:00 AM": 720, "10:00 AM": 780}           # minutes of the New York day
END = "Then leave it alone: Lucid closes it at 1:45 PM PT"
WAY = {1: "BUY", -1: "SELL"}
tick, usd = N.tick, N.usd


def pt(x):
    k = math.floor(x / 0.25 + 0.5)
    return f"{tick(k * 0.25)} points ({k} ticks)"


def names(meta):
    f = lambda k: next(t for t in meta if t.startswith(k))                                                                # noqa: E731
    return dict(pnl=f("P&L now"), top=f("Highest"), best=f("Best day"), pay=f("Payouts taken"), skip=next(t for t in meta if "skip the overnight trade" in t), closer=next(t for t in meta if "closer stop" in t),
                busy=next((t for t in meta if t.startswith("BUSY DAY: two")), None), look=next((t for t in meta if t.startswith("BUSY DAY: your last")), None))


# ------------------------------------------------------------------------------------------------ the day's facts
class Day:
    """one session from the bars: the average range and the signals are the backtest's (M.Data), prices are the chart's"""

    def __init__(self, D0, k, nq, tf):
        d = int(D0.S.days[k])
        a, b = np.searchsorted(nq.t, [d * 1440 - 360, d * 1440 + 1080])
        self.d, self.a, self.tf = d, int(a), tf
        self.t = (nq.t[a:b] - d * 1440).tolist()                  # minutes of the New York day, the evening before below zero
        self.o, self.h, self.l, self.c, self.ms = (x[a:b] for x in (nq.o, nq.h, nq.l, nq.c, nq.ms))
        self.A, self.od, self.on, self.half, self.news = float(D0.adr[k]), int(D0.od[k]), int(D0.on[k]), bool(D0.half[k]), bool(D0.news[k])
        at = {m: i for i, m in enumerate(self.t)}
        self.at = at
        self.i2, self.i3 = at.get(575 - tf), at.get(630 - tf)                                         # the bars that end at 9:35 and 10:30
        self.i1 = self.bar_ending(-350)                                                               # the first one that ends at 18:10 or later
        if self.i1 is not None and self.t[self.i1] >= 570:
            self.i1 = None
        r = [i for i, m in enumerate(self.t) if 570 <= m < 630]
        if r:
            self.hi, self.lo = max(self.h[i] for i in r), min(self.l[i] for i in r)

    def bar_ending(self, m):
        """the first bar that ends at m or later"""
        return next((i for i, x in enumerate(self.t) if x + self.tf >= m), None)


def account(ph, pnl, top, best, pay):
    """-> cushion of a Lucid 25K"""
    fl = 100.0 if ph == "FUNDED" and pay > 0 or max(top, pnl) >= 1100.0 else max(top, pnl) - 1000.0
    return pnl - fl


def units(A):
    return int(max(1, min(10, math.floor(350.0 / A + 0.5))))


def busy_stops(A, n, cushion, closer):
    """(the 6:35 trade's stop, the 7:30 order's without one, the order's after one), 0: no trade"""
    f = N.stops(A, n, cushion, 600.0, 1.0, closer)
    s1 = f(0.25, 0.0)
    return s1, s1, f(0.25, s1 * 2.0 * n)


def funded_day(x, n, cushion, closer, look, until=None):
    """until: stop after that bar and give back what is open then: ([name, side, entry, stop, target], ...), is the order waiting. -> trades [(name, side, entry, exit, $, exit's reason)], alerts [(bar, text)]"""
    trades, alerts, A = [], [], x.A
    if x.half or math.isnan(A) or x.i2 is None:
        return trades, alerts
    s1, alone, after = busy_stops(A, n, cushion, closer)
    last = x.bar_ending(1005)
    stop_at = x.bar_ending(look)
    pos = []                                                       # [name, side, entry, stop, trail or None, best, target or None, n, first bar it is managed on]
    if x.od and s1:
        E = x.c[x.i2]
        full = s1 == 0.25 * A
        pos.append(["Drive", x.od, E, E - x.od * s1, 0.25 * A if full else None, E, None, n, x.i2 + 1])
        where = f"TRAILING stop of {pt(s1)}, on this chart from {tick(E - x.od * s1)} on" if full else f"NORMAL stop of {pt(s1)}, on this chart {tick(E - x.od * s1)}, not a trailing one: more does not fit into this account"
        alerts.append((x.i2, f"ONR FUNDED: 6:35 AM, trade 1 (the drive): {WAY[x.od]} {n} MNQ at the market with a {where}. No target, no second contract. {END}"))
    order = None
    sd = (after if x.od and s1 else alone)
    for i in range(x.i2 + 1, len(x.t)):
        for p in [q for q in pos if i >= q[8]]:
            s = p[1]
            bad, good = (x.l[i], x.h[i]) if s == 1 else (x.h[i], x.l[i])
            if (bad - p[3]) * s <= 0:
                px = x.o[i] if (x.o[i] - p[3]) * s <= 0 else p[3]
                trades.append((p[0], s, p[2], px, ((px - p[2]) * s * 2.0 - 1.0) * p[7], "stop"))
                if p[0] == "Drive":
                    alerts.append((i, f"ONR: the drive is stopped out at {tick(p[3])} ({n} MNQ)."))
                pos.remove(p)
            elif p[6] is not None and (good - p[6]) * s >= 0.25:
                trades.append((p[0], s, p[2], p[6], ((p[6] - p[2]) * s * 2.0 - 1.0) * p[7], "target"))
                pos.remove(p)
            else:
                p[5] = max(p[5], good) if s == 1 else min(p[5], good)
                if p[4] is not None:
                    p[3] = max(p[3], p[5] - p[4]) if s == 1 else min(p[3], p[5] + p[4])
        if order is not None and i > x.i3:
            s, lvl = order
            if (x.h[i] >= lvl) if s == 1 else (x.l[i] <= lvl):
                E = max(lvl, x.o[i]) if s == 1 else min(lvl, x.o[i])
                order = None
                alerts.append((i, f"ONR FUNDED: First hour filled: {WAY[s]} {n} MNQ at {tick(E)}. Stop {tick(E - s * sd)} ({tick(sd)} points), target {tick(E + s * 0.5 * A)}. {END}"))
                if (E - (x.l[i] if s == 1 else x.h[i])) * s >= sd:
                    trades.append(("First hour", s, E, E - s * sd, (-sd * 2.0 - 1.0) * n, "stop"))
                else:
                    pos.append(["First hour", s, E, E - s * sd, None, E, E + s * 0.5 * A, n, i + 1])
        if i == x.i3 and sd:
            s = x.od or (1 if x.c[i] >= (x.hi + x.lo) / 2.0 else -1)
            order = (s, x.hi + 0.25 if s == 1 else x.lo - 0.25)
            alerts.append((i, f"ONR FUNDED: 7:30 AM, order 2 (the first hour): {WAY[s]} {n} MNQ with a stop order at {tick(order[1])}. Stop {pt(sd)}, target {pt(0.5 * A)} from the fill. Not filled at {look_name(look)} PT? Cancel it. {END}"))
        if i == stop_at and order is not None and i >= x.i3:
            order = None
            alerts.append((i, f"ONR: {look_name(look)} PT: the 7:30 order has not filled, cancel it. Then you are done for today"))
        if i == until and i != last:
            return pos, order is not None
        if i == last or i == len(x.t) - 1:
            if until is not None:
                return [], False
            for p in pos:
                trades.append((p[0], p[1], p[2], x.c[i], ((x.c[i] - p[2]) * p[1] * 2.0 - 1.0) * p[7], "end"))
            if pos and i == last:
                alerts.append((i, "ONR: 1:45 PM PT - Lucid closes what is still open. Then update group 2 of the inputs."))
            break
    return trades, alerts


def look_name(m):
    return next(k for k, v in LOOKS.items() if v == m)


def eval_day(x, pnl, top, best, skip_news=True):
    """one bracket, as always; the morning's is left until 16:45"""
    cushion = account("EVAL", pnl, top, best, 0)
    if math.isnan(x.A) or cushion < 50.0 or pnl >= max(1250.0, best / 0.4):
        return []
    q = "overnight" if x.on and not x.news and x.i1 is not None else "drive" if x.od and not x.half and x.i2 is not None else None
    if q is None:
        return []
    n, sl, tp = M.eval_bracket(M.TYPES["L25f"], x.A, cushion, best, pnl, 1.0)
    i, s = (x.i1, x.on) if q == "overnight" else (x.i2, x.od)
    last = x.bar_ending(570 if q == "overnight" else 1005)
    E = x.c[i]
    for j in range(i + 1, len(x.t)):
        bad, good = (x.l[j], x.h[j]) if s == 1 else (x.h[j], x.l[j])
        st, tg = E - s * sl, E + s * tp
        if (bad - st) * s <= 0:
            px = x.o[j] if (x.o[j] - st) * s <= 0 else st
        elif (good - tg) * s >= 0.25:
            px = tg
        elif j == last or j == len(x.t) - 1:
            px = x.c[j]
        else:
            continue
        return [(f"EVAL {q}", s, E, px, n * ((px - E) * s * 2.0 - 1.0))]
    return []


class Signals:
    """the backtest's signals of every day, without the prices"""

    def __init__(self, z):
        self.S = type("S", (), dict(days=[int(d) for d in z["days"]]))
        self.adr, self.od, self.on, self.half, self.news = (z[k] for k in ("adr", "od", "on", "half", "news"))


def signals(gd, path):
    if not os.path.exists(path):
        import r69_closer as Z
        D = M.Data(None, 0.0, S=Z.sessions(gd, 1))
        np.savez(path, days=np.array(D.S.days), adr=D.adr, od=D.od, on=D.on, half=D.half, news=D.news)
    return Signals(np.load(path))


def next_busy(t, x, ph, n, cushion, closer, look, done, knows, side2):
    """the panel's 'Next step' at New York time t. knows: the chart has the closed 9:35 bar; side2: the 7:30 order's side once the chart has the closed 7:30 bar, else 0"""
    ev = ph == "EVAL"
    f = N.facts(ph, x.A, n, cushion, 600.0, 1.0, x.on, not ev, x.news, x.od if knows else None, done, closer)
    m = t.hour * 60 + t.minute
    s1, alone, after = busy_stops(x.A, n, cushion, closer)
    alive = not done and cushion >= (50.0 if ev or closer else 200.0)
    if not ev:                                                     # the busy day's own stop decides whether there is a 6:35 trade
        f["why_od"] = "it doesn't fit this account now" if not alive or not s1 else "the first 5 minutes moved too little" if knows and not x.od else ""
    if x.half or m >= 1080 or m < 570 or m >= 1005:
        return N.next_step(t, f, not ev)
    if 960 <= m < 1005:
        return "Nothing to do: Lucid closes what is open at 1:45 PM PT. Then update group 2 of the inputs."
    out, trig = "", f"{N.ticks_up(x.A)} points or more"
    only = " and there was no overnight trade" if ev and not f["why_on"] else ""
    took = knows and x.od and not f["why_od"] and not (ev and not f["why_on"])
    if f["why_od"]:
        out = f"No drive today: {f['why_od']}. " if m < 630 else ""
    elif m < 575:
        out = f"6:35 AM PT: the drive, if the first 5 minutes move {trig}{only}. "
    elif m < 590:
        out = f"The drive: {WAY[x.od]}. Not in yet? Until 6:50 AM PT still at the market price. " if took else f"The drive, if the first 5 minutes moved {trig}{only}: until 6:50 AM PT still at the market price. "
    if not ev and m < look:
        sd = after if took else alone
        tail = f", stop {tick(sd)} points, target {tick(0.5 * x.A)} points"
        side = lambda s: "only a " + ("buy stop one tick above the high" if s > 0 else "sell stop one tick below the low") + " since 6:30"                    # noqa: E731
        one = "one stop order: a buy one tick above the high since 6:30 if the price is in the upper half, else a sell one tick below the low" + tail
        if knows and x.od:
            orders = side(x.od) + ", the drive's side" + tail
        elif side2:
            orders = side(side2) + tail
        elif knows:
            orders = one
        elif after == 0:
            orders = "only if you took no drive: " + one
        else:
            orders = "after a drive only on its side" + (f" with a stop of {tick(after)} points" if after < alone else "") + ", else " + one
        if sd == 0:
            out += "No order 2 today: it doesn't fit into the day's money. "
        else:
            if m < 630:
                out += f"7:30 AM PT: order 2, {orders}. "
            elif m < 645:
                out += f"Order 2: {orders}. If the level has already gone, take that side at the market price. "
            out += f"{look_name(look)} PT: cancel order 2 if it has not filled. "
    return out + ("Nothing" if not out else "Then nothing") + " to do: Lucid closes what is open at 1:45 PM PT. Then update group 2 of the inputs."


def said(x, ph, n, pnl, top, best, pay, closer, look, upto):
    """'Last instruction' after bar `upto`, and whether that bar gives an order that can still change while it is forming"""
    cushion = account(ph, pnl, top, best, pay)
    ev, done = ph == "EVAL", ph == "EVAL" and pnl >= max(1250.0, best / 0.4)
    txt, order, took = "none since 3:00 PM PT", False, False
    if x.i1 is not None and upto >= x.i1 and x.on and not math.isnan(x.A):
        sig = f"3:10 PM signal {WAY[x.on]}: "
        if not ev:
            txt = sig + "not for this account, a funded 25K skips it"
        elif x.news and not done:
            txt = sig + "skipped, news at 5:30 AM PT tomorrow. The 6:35 AM drive can still trade"
        elif done:
            txt = sig + "not taken, the profit target is reached - set Phase to FUNDED once Lucid confirms the pass"
        elif cushion < 50.0:
            txt = sig + "not taken, the cushion is below $50"
        else:
            n2, sl, tp = M.eval_bracket(M.TYPES["L25f"], x.A, cushion, best, pnl, 1.0)
            c, took, order = x.c[x.i1], True, upto == x.i1
            txt = f"3:10 PM overnight: {WAY[x.on]} {int(n2)} MNQ at the market. Stop {tick(sl)} points, target {tick(tp)} points from your fill (on this chart {tick(c - x.on * sl)} and {tick(c + x.on * tp)}). Out at 6:30 AM PT"
    if x.i2 is not None and upto >= x.i2:
        if x.half:
            return "HALF DAY: no 6:35 AM and no 7:30 AM trade today", False
        if upto == x.i2:
            order = False
        c = x.c[x.i2]
        if x.od and ev and not took:
            if done or cushion < 50.0:
                txt = f"6:35 AM drive {WAY[x.od]}: not taken, " + ("the profit target is reached - set Phase to FUNDED once Lucid confirms the pass" if done else "the cushion is below $50")
            else:
                n2, sl, tp = M.eval_bracket(M.TYPES["L25f"], x.A, cushion, best, pnl, 1.0)
                txt, order = f"6:35 AM drive: {WAY[x.od]} {int(n2)} MNQ at the market. Stop {tick(sl)} points, target {tick(tp)} points from your fill (on this chart {tick(c - x.od * sl)} and {tick(c + x.od * tp)}). {END}", upto == x.i2
        if not ev:
            s1, alone, after = busy_stops(x.A, n, cushion, closer)
            give, room = 50.0 if closer else 200.0, min(600.0, cushion - 10.0)
            why = lambda used: f"the cushion is below {usd(give)}" if cushion < give else f"its stop of {usd(0.25 * x.A * 2.0 * n)} doesn't fit into the {usd(max(room - used, 0.0))} left of the day's money"                     # noqa: E731
            _, alerts = funded_day(x, n, cushion, closer, look)
            if x.od:
                txt = next((a.split(": ", 1)[1] for i, a in alerts if "trade 1" in a), f"6:35 AM drive {WAY[x.od]}: not taken, " + why(0.0))
                order = upto == x.i2 and bool(s1)
            if x.i3 is not None and upto >= x.i3:
                txt = next((a.split(": ", 1)[1] for i, a in alerts if "order 2 (" in a), "7:30 AM first hour: no orders, " + why(s1 * 2.0 * n if x.od else 0.0))
                order = upto == x.i3 and any("order 2 (" in a for i, a in alerts)
                txt = next((a.split(": ", 1)[1] for i, a in alerts if "has not filled, cancel" in a and i <= upto), txt)
    return txt, order


def size_text(x, n, cushion, closer):
    if cushion < (50.0 if closer else 200.0):
        return "-"
    s1, alone, after = busy_stops(x.A, n, cushion, closer)
    if not s1:
        return "No trade fits into this account."
    full = s1 == 0.25 * x.A
    money = usd(s1 * 2.0 * n)
    return (f"{n} MNQ a trade, points from your fill. 6:35 AM: if the first 5 minutes move {N.ticks_up(x.A)} or more, {'TRAILING' if full else 'NORMAL'} stop {pt(s1)}, {money}, no target. "
            f"7:30 AM: stop {pt(s1)}, {money}, target {pt(0.5 * x.A)}" + ("." if after == s1 else f"; after a 6:35 trade the stop is {pt(after)}." if after else "; no order after a 6:35 trade."))


def level(row, d, lv):
    z = lv[5 * row:5 * row + 5]
    return z[0] * d / 20.0 if row == 0 and d < 20 else float(np.interp(d, (20, 40, 60, 120, 250), z))


def texts(folder, pine, out, part, B=6000, text=None, seed=3200):
    q, n_ = map(int, part.split("/"))
    text = text or open(pine, encoding="utf-8").read()
    nq, sec = C.feeds(folder)
    D0 = M.Data(folder, 0.0)
    days = [int(d) for d in D0.S.days]
    first = np.searchsorted(nq.t, [d * 1440 - 360 for d in days])
    meta = P.run(text, nq.cut(0, 50), sec).meta
    I, S, K, rng = names(meta), C.settings(meta), N.Count(), np.random.default_rng(seed + q)
    lv = [float(v) for v in open(os.path.join(N.HERE, "results_mnq_dec2/results_ind30/levels.txt")).read().split("\n")[1].split(",")]
    begin = next(i for i, d in enumerate(D0.adr) if not math.isnan(d)) + 2
    for it in range(B):
        if it % n_ != q:
            continue
        other = rng.random() < 0.12
        ph = ("EVAL", "FUNDED", "FUNDED", "FUNDED")[int(rng.integers(4))] if not other else ("EVAL", "FUNDED", "LIVE")[int(rng.integers(3))]
        nm, inp, T = S[int(rng.integers(1, len(S)))] if other and ph != "LIVE" else S[0]
        k = int(rng.integers(begin, len(days) - 2)) if rng.random() < 0.9 else next(i for i in rng.permutation(len(days) - 2) if i > begin and D0.half[i])
        d_ = date(1970, 1, 1) + timedelta(days=days[k])
        x0 = Day(D0, k, nq, 5)
        if d_ == date(2025, 1, 9) or d_ in N.JOBS_GF or x0.i1 is None or (not x0.half and (x0.i2 is None or x0.i3 is None or len(x0.t) < 270)):
            continue
        pnl, top, best, pay = random_state(rng, ph if ph != "LIVE" else "FUNDED")
        look, closer = list(LOOKS)[int(rng.integers(6))], bool(rng.random() < 0.85)
        ld, lp = (0, 0.0) if rng.random() < 0.6 else (int(rng.integers(1, 300)), float(round(rng.uniform(-3000, 9000), 2)))
        x = {**inp, "Phase": ph, I["pnl"]: pnl, I["top"]: top, I["best"]: best, I["pay"]: pay, I["look"]: look, I["closer"]: closer, next(t for t in meta if t.startswith("Trading days since")): ld, next(t for t in meta if t.startswith("What one such")): lp}
        m = int(rng.choice([rng.integers(1090, 1440), rng.integers(0, 570), rng.integers(570, 592), rng.integers(592, 630), rng.integers(624, 646), rng.integers(646, 790), rng.integers(790, 1080), LOOKS[look] + rng.integers(-6, 7)], p=[0.07, 0.07, 0.24, 0.1, 0.2, 0.12, 0.1, 0.1]))
        base = (days[k] - (1 if m >= 1080 else 0)) * 1440 + m
        t = N.E0 + timedelta(minutes=base)
        late = int(rng.choice([0, 0, 10]))
        i1 = int(np.searchsorted(nq.t, base - late, "right"))
        fin = N.E0 + timedelta(minutes=int(nq.t[i1 - 1]))
        running = fin + timedelta(minutes=5) > t - timedelta(minutes=late)
        b = nq.cut(max(0, int(first[k]) - 300), i1)
        if running:
            b.h, b.l, b.c = (np.array(v, float) for v in (b.h, b.l, b.c))
            b.h[-1] = b.l[-1] = b.c[-1] = b.o[-1]
        now = P.to_ms(base) + 30000
        W = P.run(text, b, sec, x, now=now, running=running)
        V = P.run(text, b, sec, {**x, I["busy"]: False}, now=now, running=running)
        p, v = N.panel(W), N.panel(V)
        where = f"{nm} {ph} pnl={pnl} top={top} best={best} pay={pay} look={look} closer={closer} {t} late={late} running={running}"
        warn = v["Action"][0]
        if other:
            K.same("another account: only the action row speaks of it", {a: z for a, z in p.items() if a != "Action"}, {a: z for a, z in v.items() if a != "Action"}, where)
            K.same("another account: the action row", p["Action"][0], "BUSY DAY works only with Lucid's 25K accounts: this one trades your normal plan" if warn == "-" else warn, where)
            K.same("another account: the list of trades", W.tables[1].v["cells"], V.tables[1].v["cells"], where)
            continue
        cushion = account(ph, pnl, top, best, pay)
        ev, done = ph == "EVAL", ph == "EVAL" and pnl >= max(1250.0, best / 0.4)
        n = 1 if ev else units(x0.A)
        here = N.sess(fin) == N.sess(t)                                            # the chart's last bar belongs to the session in progress
        upto = len([z for z in x0.t if z <= base - late - days[k] * 1440]) - 1 if here else None
        y = Day(D0, k, b, 5)                                                       # the day as the chart has it, its last bar still forming perhaps
        if running and upto == y.i2:                                               # the 9:35 bar has only just begun: its first price is no signal
            y.od = 0
        knows = N.seen(fin, running, t)
        side2 = 0
        if here and y.i3 is not None and y.i2 is not None and not y.half and not ev and (upto > y.i3 or upto == y.i3 and not running) and busy_stops(x0.A, n, cushion, closer)[2 if x0.od else 0]:
            side2 = y.od or (1 if y.c[y.i3] >= (y.hi + y.lo) / 2.0 else -1)
        K.same("next step", p["Next step"][0], next_busy(t, x0, ph, n, cushion, closer, LOOKS[look], done, knows, side2), where)
        K.saw("Next step", p["Next step"][0])
        if here:
            txt, order = said(y, ph, n, pnl, top, best, pay, closer, LOOKS[look], upto)
            wait = order and running
            K.same("last instruction", p["Last instruction"], (("WAIT until this bar has closed, it can still change. " if wait else "") + txt, "color.orange" if wait else "color.white"), where)
            K.saw("Last instruction", p["Last instruction"][0])
            used = 0.0
            if not ev and not y.half and y.i2 is not None and upto >= y.i2:
                s1, alone, after = busy_stops(y.A, n, cushion, closer)
                pos, waiting = funded_day(y, n, cushion, closer, LOOKS[look], upto) if upto > y.i2 else ([["Drive", y.od, y.c[y.i2], y.c[y.i2] - y.od * s1]] if y.od and s1 else [], False)
                if isinstance(waiting, list):
                    pos, waiting = [], False
                txt = " | ".join(([f"drive {n} MNQ, stop {tick(z[3])}" for z in pos if z[0] == "Drive"]) + [f"first hour {n} MNQ, stop {tick(z[3])}, target {tick(z[6])}" for z in pos if z[0] != "Drive"] + (["order 2 waiting"] if waiting else []))
                K.same("open now", p["Open now"][0], "flat" if not txt else ("if this bar closes like this: " if wait else "") + txt, where)
                used = s1 * 2.0 * n if y.od and s1 else 0.0
                if y.i3 is not None and upto >= y.i3:
                    sd = after if y.od and s1 else alone
                    gone = any("has not filled, cancel" in a and i <= upto for i, a in funded_day(y, n, cushion, closer, LOOKS[look])[1])
                    used += sd * 2.0 * n if not gone else 0.0
            if not ev:
                K.same("used today", p["Cushion / day's money"][0], v["Cushion / day's money"][0].rsplit("$", 1)[0] + usd(used), where)
        if here:                                                                   # from 16:30 on the next session's average range counts
            z = Day(D0, k + 1, nq, 5) if y.t[upto] >= 990 else x0
            K.same("size and stops now", p["Size and stops now"][0], v["Size and stops now"][0] if ev else size_text(z, units(z.A), cushion, closer), where)
        K.same("action", p["Action"], v["Action"], where)
        head = ("BUSY DAY: one trade with a stop and a target, then leave it alone. " if ev else "BUSY DAY: two orders in the morning, then nothing. ")
        K.same("first row", p["ONR Book v3.0"][0], head + "On a day off untick BUSY DAY in the settings: your normal plan made more, $7,142 and $7,912 a year on average against $6,202 and $6,671 (2019-22 and 2022-26, before tax, backtest). Not a promise.", where)
        K.same("the list's title", W.tables[1].v["cells"][0, 0][0], V.tables[1].v["cells"][0, 0][0].replace(", 25K)", ", 25K, busy days)"), where)
        if ld:
            mid, ye, rd = (level(r, ld, lv) for r in range(3))
            alarm = next((z for a, z in p.items() if a.startswith("Live alarm")))
            K.same("live alarm", alarm[0], f"day {ld}: {usd(lp)}. Typical {usd(mid)}, yellow below {usd(ye)}, red below {usd(rd)}" + (" (levels of day 20)" if ld < 20 else ""), where)
            K.same("live alarm's color", next(a for a in p if a.startswith("Live alarm")), "Live alarm: RED - STOP" if lp < rd else "Live alarm: YELLOW" if lp < ye else "Live alarm: GREEN", where)
        for a in v:
            if a not in ("Next step", "Last instruction", "Size and stops now", "Open now", "Action", "ONR Book v3.0", "Cushion / day's money", "Today's eval trigger") and not a.startswith("Live alarm"):
                K.same("every other row as without the switch", p.get(a), v[a], where)
    return K


def texts_main(folder, pine, out, part):
    K = texts(folder, pine, out, part)
    L = [f"part {part}: " + "; ".join(f"{a} {b}" for a, b in K.n.items()) if hasattr(K, "n") else f"part {part}"]
    L += [f"   {len(K.bad)} differ"] + [f"   DIFF {z}" for z in K.bad[:8]]
    open(out, "w").write("\n".join(str(z) for z in L) + "\n")
    print("\n".join(str(z) for z in L))


def random_state(rng, ph):
    if ph == "EVAL":
        top = float(round(rng.uniform(0, 1250), 2))
        return float(round(rng.uniform(top - 1000, top), 2)), top, float(round(rng.uniform(0, max(top, 1.0)), 2)), 0
    pay = int(rng.integers(0, 3))
    top = float(round(rng.uniform(0, 3000), 2)) if rng.random() < 0.6 else 0.0
    fl = 100.0 if pay or top >= 1100 else top - 1000.0
    pnl = float(round(fl + (rng.uniform(30, 650) if rng.random() < 0.6 else rng.uniform(30, 1400)), 2))
    return pnl, max(top, pnl), 0.0, pay


# ------------------------------------------------------------------------------------------------ the parts
def trades(folder, pine, out, part):
    q, n_ = map(int, part.split("/"))
    text = open(pine, encoding="utf-8").read()
    fine = os.path.exists(os.path.join(folder, "NQ.npz"))
    if fine:                                                                    # a quarter of the years for each part, for the memory; the signals of all days come from one small file
        import r70_check as Q
        D0, tf = signals(folder, os.path.join(os.path.dirname(os.path.abspath(out)), "signals_1m.npz")), 1
        begin = next(i for i, d in enumerate(D0.S.days) if d >= np.datetime64("2018-12-20", "D").astype(int) and not math.isnan(D0.adr[i]))
        z = np.linspace(begin, len(D0.S.days) - 1, 5).astype(int)
        lo, hi = (str(np.datetime64(int(D0.S.days[i]) + w, "D")) for i, w in ((z[q], -200), (z[q + 1], 1)))
        nq, sec = Q.minutes(folder, 1, max(lo, "2018-06-01"), min(hi, "2026-11-20"))
        es, t, v = np.load(os.path.join(folder, "ES.npz")), [], [[], [], [], []]
        E4, ends = {k: es[k] for k in "OHLC"}, es["end"]
        for i, d in enumerate(es["days"]):
            if np.datetime64(lo, "D").astype(int) <= d <= np.datetime64(hi, "D").astype(int):
                t.append(int(d) * 1440 - 360 + np.arange(int(ends[i])))
                for lst, k in zip(v, "OHLC"):
                    lst.append(E4[k][i][:int(ends[i])].copy())
        del E4
        sec["ES"] = P.Bars(np.concatenate(t), *(np.concatenate(x) for x in v), 1).grouped(30)
    else:
        nq, sec = C.feeds(folder)
        D0, tf = M.Data(folder, 0.0), 5
    meta = P.run(text, nq.cut(0, 50), sec).meta
    I, L, days = names(meta), [], [int(d) for d in D0.S.days]
    first = np.searchsorted(nq.t, [d * 1440 - 360 for d in days])
    begin = next(i for i, d in enumerate(days) if d >= np.datetime64("2018-12-20", "D").astype(int) and not math.isnan(D0.adr[i]))
    rng, count, al, bad, left = np.random.default_rng(3000 + q), {}, 0, 0, 0
    jobs = []
    if not fine or q < 4:                                                       # whole history: a fresh funded account with each last look, a fresh evaluation
        every = [("FUNDED", (0.0, 0.0, 0.0, 0), look, True, (begin, len(days) - 1)) for look in LOOKS] + [("EVAL", (0.0, 0.0, 0.0, 0), "8:15 AM", True, (begin, len(days) - 1)), ("FUNDED", (-720.0, 0.0, 0.0, 0), "8:15 AM", True, (begin, len(days) - 1)), ("FUNDED", (-700.0, 0.0, 0.0, 0), "8:30 AM", False, (begin, len(days) - 1))]
        if fine:                                                                # on 1-minute bars a quarter of the years for each part
            every = [("FUNDED", (0.0, 0.0, 0.0, 0), "8:15 AM", True, None), ("FUNDED", (-690.0, 0.0, 0.0, 0), "8:00 AM", True, None), ("EVAL", (0.0, 0.0, 0.0, 0), "8:15 AM", True, None)]
            jobs = [j[:4] + ((int(z[q]), int(z[q + 1])),) for j in every]
        else:
            jobs = every[q::n_]
    for it in range(40 if fine else 220):
        if it % n_ == q or fine:
            ph = "EVAL" if rng.random() < 0.25 else "FUNDED"
            k = int(rng.integers(z[q], z[q + 1] - 7)) if fine else int(rng.integers(begin, len(days) - 8))
            jobs.append((ph, random_state(rng, ph), list(LOOKS)[int(rng.integers(6))], bool(rng.random() < 0.85), (k, k + 6)))
    for ph, st, look, closer, (ka, kb) in jobs:
        x = {"Phase": ph, I["pnl"]: st[0], I["top"]: st[1], I["best"]: st[2], I["pay"]: st[3], I["look"]: look, I["closer"]: closer}
        W = P.run(text, nq.cut(max(0, int(first[ka]) - 300), int(first[kb]) + 1 if kb < len(days) else len(nq.t)), sec, x, last=False)
        his, said = {}, {}
        for t0, tx, nm, sd, ent, ex, u, r, why in W.trades:
            his.setdefault(C.day_of(t0 - tf * 60000), []).append((nm.rsplit(" x", 1)[0], int(nm.rsplit(" x", 1)[1]), sd, ent, ex, u))
        for ms, a in W.alerts:
            said.setdefault(C.day_of(ms), []).append((ms, a))
        cushion = account(ph, st[0], st[1], st[2], st[3])
        for k in range(ka, kb):
            s = Day(D0, k, nq, tf)
            d_ = date(1970, 1, 1) + timedelta(days=days[k])
            if d_ == date(2025, 1, 9) or s.i2 is None and not s.half:            # the exchange stopped at 09:30 that day, or the bars have a hole
                his.pop(days[k], None)
                left += 1
                continue
            n = units(s.A) if not math.isnan(s.A) else 1
            if ph == "FUNDED":
                mine, alerts = funded_day(s, n, cushion, closer, LOOKS[look]) if cushion >= (50.0 if closer else 200.0) else ([], [])
                a = sorted((nm, sd, round(ent, 6), round(ex, 6), round(u, 6)) for nm, c, sd, ent, ex, u in his.pop(days[k], []) if c == n or nm == "?")
                b = sorted((nm, sd, round(ent, 6), round(ex, 6), round(u, 6)) for nm, sd, ent, ex, u, _ in mine)
                ga, gb = sorted((ms, y) for ms, y in said.get(days[k], [])), sorted((s.ms[i], y) for i, y in alerts)
                al += len(gb)
            else:
                mine = eval_day(s, *st[:3])
                a = [(nm, sd, round(ent, 6), round(ex, 6), round(u, 6)) for nm, c, sd, ent, ex, u in his.pop(days[k], [])]
                b = [(nm, sd, round(ent, 6), round(ex, 6), round(u, 6)) for nm, sd, ent, ex, u in mine]
                ga = gb = 0
            count[ph] = count.get(ph, 0) + len(b)
            same = len(a) == len(b) and all(p[:2] == r[:2] and all(abs(v - w) < 2e-6 for v, w in zip(p[2:], r[2:])) for p, r in zip(a, b))
            if not same or ga != gb:
                bad += 1
                if bad <= 6:
                    L.append(f"DIFF {d_} {ph} {st} {look} closer={closer} range {s.A:.2f}\n   mine   {b}\n   theirs {a}")
                    if ga != gb:
                        L.append(f"   alerts mine   {[y for y in gb if y not in ga][:3]}\n   alerts theirs {[y for y in ga if y not in gb][:3]}")
        extra = {k: v for k, v in his.items() if days[ka] <= k < days[kb]}
        bad += len(extra)
        L += [f"ONLY THEIRS {np.datetime64(k, 'D')} {v}" for k, v in list(extra.items())[:3]]
    L.insert(0, f"part {part}, {tf}-minute bars: {len(jobs)} accounts, {count.get('FUNDED', 0):,} funded and {count.get('EVAL', 0):,} evaluation trades, {al:,} alerts, {bad} days differ ({left} days with holes left out)")
    open(out, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def off(folder, pine, out, part, old):
    q, n_ = map(int, part.split("/"))
    new, was = open(pine, encoding="utf-8").read(), open(old, encoding="utf-8").read()
    nq, sec = C.feeds(folder)
    meta = P.run(new, nq.cut(0, 50), sec).meta
    I, L, S, tot, bad = names(meta), [], C.settings(meta), 0, 0
    table = lambda W: [{k: (a.replace("ONR Book v3.0", "ONR Book v2.9"), b) for k, (a, b) in t.v["cells"].items()} for t in W.tables.values()]                # noqa: E731

    def both(bars, x, **k):
        nonlocal tot, bad
        a, b = P.run(was, bars, sec, x, **k), P.run(new, bars, sec, {**x, I["busy"]: False}, **k)
        tot += 1
        for what, u, v in (("trades", a.trades, b.trades), ("alerts", a.alerts, b.alerts), ("labels", a.labels, b.labels), ("boxes", [z.v for z in a.boxes], [z.v for z in b.boxes]), ("tables", table(a), table(b))):
            if u != v:
                bad += 1
                if bad < 6:
                    L.append(f"DIFF {what} {x} {k}: {[(c, d) for c, d in zip(u, v) if c != d][:1]}")
    jobs = [(name, dict(inp, Phase=ph)) for name, inp, _ in S for ph in ("EVAL", "FUNDED", "LIVE") if not (ph == "LIVE" and name.startswith("Topstep monthly"))]
    for name, x in jobs[q::n_]:
        both(nq, x)
    rng = np.random.default_rng(3100 + q)
    for _ in range(330):
        name, inp, T = S[int(rng.integers(len(S)))] if rng.random() < 0.5 else S[0]
        ph, mll = ("EVAL", "FUNDED", "FUNDED", "LIVE")[int(rng.integers(4))], T[M.E_MLL]
        top = float(round(rng.uniform(0, 3 * mll), 2)) if rng.random() < 0.6 else 0.0
        pnl = float(round(rng.uniform(top - 1.05 * mll, top), 2))
        x = {**inp, "Phase": ph, I["pnl"]: pnl, I["top"]: top, I["best"]: float(round(rng.uniform(0, max(top, 1)), 2)), I["pay"]: int(rng.integers(0, 5)), I["skip"]: bool(rng.random() < 0.3), I["closer"]: bool(rng.random() < 0.85), I["look"]: list(LOOKS)[int(rng.integers(6))]}
        i = int(rng.integers(4000, len(nq.t)))
        late = int(rng.choice([0, 0, 0, 10, 45]))
        running = bool(rng.random() < 0.5)
        both(nq.cut(max(0, i - 700), i), x, now=nq.ms[i - 1] + 300000 + late * 60000 - (60000 if running else 0), running=running)
    L.insert(0, f"part {part}: {tot} runs of v2.9 and of this file with BUSY DAY off ({len(jobs[q::n_])} of them the whole history): trades, alerts, labels, boxes and both tables, {bad} differ")
    open(out, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


MISTAKES = [
    ("no trail on busy days", "pTrail := not BUSY or sdD == DRV * adr", "pTrail := not BUSY"),
    ("a stop that went closer trails too", "pTrail := not BUSY or sdD == DRV * adr", "pTrail := true"),
    ("the second contract on busy days", "if not BUSY and pNu < 2", "if pNu < 2"),
    ("the drive's old stop on busy days", "float DRV = BUSY ? 0.25 : 0.35", "float DRV = 0.35"),
    ("both sides at 7:30 on busy days", "int side2 = odToday != 0 or not BUSY ? odToday", "int side2 = odToday != 0 or BUSY ? odToday"),
    ("the wrong half of the first hour", "close >= 0.5 * (ibH + ibL) ? 1 : -1", "close >= 0.5 * (ibH + ibL) ? -1 : 1"),
    ("the last look five minutes late", '"8:15 AM" ? 1035', '"8:15 AM" ? 1040'),
    ("the last look at 8:30 is 8:15", '"8:30 AM" ? 1050', '"8:30 AM" ? 1035'),
    ("the order is cancelled at 10:00", "bool evCancel = BUSY ? evLook : evIBend", "bool evCancel = evIBend"),
    ("everything out at 1:00 PM", "bool evOut = BUSY ? evLucid : evEOD", "bool evOut = evEOD"),
    ("Lucid closes at 1:40 PM", "f_hit(1365)", "f_hit(1360)"),
    ("busy days at Topstep too", "bool BUSY = busyOn and not TS and SZ == 25", "bool BUSY = busyOn and SZ == 25"),
    ("busy days on a live account too", 'SZ == 25 and phase != "LIVE"', "SZ == 25"),
    ("ticks counted as points", "str.tostring(math.round(x / TK)) + \" ticks)\"", "str.tostring(math.round(x)) + \" ticks)\""),
    ("TRAILING and NORMAL swapped", 'with a " + (sd == DRV * adr ?', 'with a " + (sd != DRV * adr ?'),
    ("no message when the order is cancelled", '        lastMsg := lookIn + " PT: the 7:30 order', '        string nothing = lookIn + " PT: the 7:30 order'),
    ("the side named before 7:30 is over", "ibSide := BUSY and ibArmed and barstate.isconfirmed ?", "ibSide := BUSY and ibArmed ?"),
    ("the next step ends at 1:00 PM", "else if m >= (BUSY ? 1005 : 960)", "else if m >= 960"),
    ("the last look in the wrong clock", "m < (BUSY ? lookAt - 360 : 780)", "m < (BUSY ? lookAt - 300 : 780)"),
    ("order 2 not mentioned before 6:35", 'noOD != "" or BUSY) and', 'noOD != "") and'),
    ("a wrong alarm level", "-1000.0, -1132.0, -1088.0, -505.0, 1533.0", "-1000.0, -1132.0, -1088.0, -505.0, 1733.0"),
    ("the closest stop after a drive forgotten in the panel", "float sd2 = f_stop(0.25 * adr, sd1 * PV * nF)", "float sd2 = f_stop(0.25 * adr, 0.0)"),
]


def mistakes(folder, pine, out, part):
    """plants one mistake at a time and sees whether the texts or the trades notice it"""
    q, n_ = map(int, part.split("/"))
    good, L = open(pine, encoding="utf-8").read(), []
    tmp = os.path.join(os.path.dirname(os.path.abspath(out)), f"wrong{q}")
    for name, a, b in MISTAKES[q::n_]:
        assert good.count(a) == 1, (name, good.count(a))
        text = good.replace(a, b)
        try:
            K = texts(folder, None, None, "0/1", 1400, text, 3300)
        except AssertionError as e:                                                # the panel shows a price that isn't one
            L.append(f"NOTICED  {name:58s} the panel has no number: {N.flat(str(e))[:60]}")
            print(L[-1], flush=True)
            continue
        open(tmp + ".pine", "w", encoding="utf-8").write(text)
        sys.stdout = open(os.devnull, "w")
        trades(folder, tmp + ".pine", tmp + ".txt", "3/16")
        sys.stdout = sys.__stdout__
        days_ = int(open(tmp + ".txt").readline().split(" alerts, ")[1].split(" days")[0])
        L.append(f"{'NOTICED' if K.bad or days_ else 'MISSED '}  {name:58s} {len(K.bad):4d} texts and {days_:5d} days differ")
        print(L[-1], flush=True)
    open(out, "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    mode, a_ = sys.argv[1], sys.argv[2:]
    if mode == "signals":
        signals(a_[0], a_[1])
    else:
        {"off": off, "trades": trades, "texts": texts_main, "mistakes": mistakes}[mode](*a_)
