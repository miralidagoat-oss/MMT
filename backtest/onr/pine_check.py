#!/usr/bin/env python3
"""The indicator's own code against the backtest, trade by trade (pine_run.py runs the Pine file, r60_sim.py is the plan's simulator).

usage: ONR_OD_K=0.05 python3 -I pine_check.py DATA_DIR PINE_FILE years|states OUT_FILE [part of the settings, e.g. 0/4]
  years   the whole history (Dec 2019 - Nov 2026) for every account size, evaluation and funded: side, contracts, entry price,
          exit price and dollars of every trade
  states  random accounts in the middle of their life (profit, best day, highest profit, payouts): the size, the stop, the target
          and which funded trades still fit the day's budget
(the panel: pine_panel.py)
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pine_run as P  # noqa: E402
import r60_sim as M  # noqa: E402

STD = "Standard (recommended)"
LUCID = {25: M.TYPES["L25f"], 50: M.TYPES["L50f"], 100: M.lucid(100, 150.50, 6000.0, 3000.0, 60, 30, 200.0, 2500.0, 0.0), 150: M.TYPES["L150f"]}
MONTHLY = {50: M.TYPES["T50n"], 100: M.topstep(0.0, 149.0, 6000.0, 3000.0, 100, 10, 3000.0, 0.0), 150: M.TYPES["T150n"]}
STATIC = {25: M.TYPES["T25"], 50: M.NEW["T50s"], 100: M.NEW["T100s"], 150: M.NEW["T150s"]}
DAILY = {50: M.NEW["T50d"], 100: M.topstep(0.0, 129.0, 6000.0, 3000.0, 100, 10, 6000.0, 0.0, dll=2000.0), 150: M.NEW["T150d"]}


def settings(meta):
    """(name, inputs, row of the simulator); the newer sizes only if the file knows them"""
    size = meta["Account size"]["options"]
    out = [(f"Lucid {s}K", {"Prop firm": "Lucid Flex", "Account size": f"{s}K"}, r) for s, r in LUCID.items()]
    dll = next((t for t in meta if t.startswith("Daily loss limit")), None)
    out += [(f"Topstep monthly {s}K", dict({"Prop firm": "Topstep", "Account size": f"{s}K"}, **({dll: False} if dll else {})), r) for s, r in MONTHLY.items()]
    out += [(f"Topstep static {s}K", {"Prop firm": "Topstep", "Account size": z}, r) for s, r in STATIC.items() for z in ("25K" if s == 25 else f"{s}K Static",) if z in size]
    if dll:
        out += [(f"Topstep monthly {s}K, daily limit", {"Prop firm": "Topstep", "Account size": f"{s}K", dll: True}, r) for s, r in DAILY.items()]
    return out


def feeds(folder):
    nq, es = P.load(os.path.join(folder, "NQFUT.npz")), P.load(os.path.join(folder, "SPXUSD.npz"))
    return nq, {"CHART": nq.grouped(30), "ES": es.grouped(30)}


def expected_eval(D, T, k, st=(0.0, 0.0, 0.0), comm=1.0):
    """[(side, contracts, entry, exit, $)] of session k: what the simulator trades from this state (profit, highest, best day)"""
    adr, half, news, on, od, w, e, leg, has, o, c, cmin, cmax, cost, gold, rule = D
    m = T[M.E_MLL] / 1000.0
    fl = T[M.E_LOCK] if st[1] >= T[M.E_MLL] + T[M.E_LOCK] else st[1] - T[M.E_MLL]
    cushion = st[0] - fl
    if cushion < 50.0 * m or np.isnan(adr[k]) or st[0] >= max(T[M.E_TARGET], st[2] / T[M.E_PASS]):
        return []
    q = 0 if on[k] and not news[k] else 1 if od[k] and not half[k] else -1
    if q < 0:
        return []
    s, E0 = (on[k], od[k])[q], e[k, q]
    n, sd, td = M.eval_bracket(T, adr[k], cushion, st[2], st[0], comm)
    px = M.bracket(o, c, cmin, cmax, w[k, 2 * q], w[k, 2 * q + 1], s, E0, sd, td, 0.0)
    return [(int(s), int(n), E0, px, (px - E0) * s * n * M.PV - n * comm)]


def expected_book(D, T, k, st=(0.0, 0.0, 0), orb=False, skip=False):
    """[(leg, side, contracts, $)] of session k"""
    adr, half, news, on, od, w, e, leg, has, o, c, cmin, cmax, cost, gold, rule = D
    m = T[M.F_MLL] / 1000.0
    fl = T[M.F_LOCKPAY] if st[2] > 0 else T[M.F_LOCK] if st[1] >= T[M.F_MLL] + T[M.F_LOCK] else st[1] - T[M.F_MLL]
    cushion = st[0] - fl
    if cushion < T[M.F_ABANDON] or np.isnan(adr[k]):
        return []
    n = max(1.0, min(T[M.F_MAXN], np.floor(T[M.F_REF] / adr[k] + 0.5)))
    room, used, A, out = min(T[M.F_BUDGET], cushion - 10.0 * m), 0.0, adr[k] * M.PV * n, []
    for q, risk in ((0, 0.5), (1, 0.35), (3, 0.10), (2, 0.25)):
        if q == 0 and skip or q == 3 and not orb or q > 0 and half[k]:
            continue
        if q == 2:                                          # the order's risk is held even if it never fills; nothing comes after it
            if used + risk * A <= room and has[k, 2]:
                out.append((q, None, int(n), n * leg[k, 2]))
        elif has[k, q] and used + risk * A <= room:
            used += risk * A
            out.append((q, int(on[k] if q == 0 else od[k]), int(n), n * leg[k, q]))
    return out


LEG = {"Overnight": 0, "Pyramid": 1, "IB": 2, "ORB": 3}


def day_of(ms):
    return (P.ny_minutes(ms) + 360) // 1440


def compare(W, D, days, T, phase, orb=False, skip=False, only=None, st=None):
    """-> trades compared, differences"""
    got = {}
    for t0, tx, nm, sd, ent, ex, usd, r, why in W.trades:
        got.setdefault(day_of(t0 - 300000), []).append((nm, sd, ent, ex, usd))
    n, bad = 0, []
    for k, d in enumerate(days):
        if only is not None and d not in only:
            continue
        g = got.pop(int(d), [])
        if phase == "EVAL":
            x = expected_eval(D, T, k, *(() if st is None else (st,)))
            ok = len(g) == len(x)
            for (nm, sd, ent, ex, usd), (s, c, E0, px, v) in zip(g, x):
                n += 1
                ok &= sd == s and nm.endswith(f" x{c}") and abs(ent - E0) < 1e-6 and abs(ex - px) < 1e-6 and abs(usd - v) < 1e-6
        else:
            x = expected_book(D, T, k, *(() if st is None else (st,)), orb=orb, skip=skip)
            a = sorted((LEG[nm.split()[0]], sd, usd) for nm, sd, _, _, usd in g)
            b = sorted((q, s, v) for q, s, _, v in x)
            ok = len(a) == len(b) and all(p[0] == q[0] and (q[1] is None or p[1] == q[1]) and abs(p[2] - q[2]) < 1e-6 for p, q in zip(a, b))
            n += len(b)
        if not ok:
            bad.append((str(np.datetime64(int(d), "D")), g, x))
    bad += [(str(np.datetime64(int(d), "D")), g, "not in the backtest") for d, g in got.items() if only is None or d in only]
    return n, bad


def main():
    folder, pine, mode, out = sys.argv[1:5]
    a, b = (int(x) for x in sys.argv[5].split("/")) if len(sys.argv) > 5 else (0, 1)
    text = open(pine, encoding="utf-8").read()
    nq, sec = feeds(folder)
    D0 = M.Data(folder, 0.0)
    D, days = D0.tup(), [int(d) for d in D0.S.days]
    meta = P.run(text, nq.cut(0, 50), sec).meta
    S = settings(meta)
    L = []

    def say(*x):
        s = " ".join(str(v) for v in x)
        L.append(s)
        print(s, flush=True)

    if mode == "years":
        jobs = []
        for name, inp, T in S:
            jobs += [(name + ", evaluation", dict(inp, Phase="EVAL"), T, "EVAL", False, False), (name + ", funded", dict(inp, Phase="FUNDED"), T, "FUNDED", False, False)]
        orb = next((t for t in meta if "5-minute ORB" in t), None)
        skip = next(t for t in meta if "skip the overnight trade" in t)
        name, inp, T = next(x for x in S if x[0] == "Topstep monthly 50K")
        if orb:
            on = next(o for o in meta[orb]["options"] if o.startswith("On"))
            jobs.append((name + ", funded, ORB on", dict(inp, Phase="FUNDED", **{orb: on}), T, "FUNDED", True, False))
            jobs.append((name + ", funded, ORB on, overnight skipped", dict(inp, Phase="FUNDED", **{orb: on, skip: True}), T, "FUNDED", True, True))
        else:
            jobs.append((name + ", funded, overnight skipped", dict(inp, Phase="FUNDED", **{skip: True}), T, "FUNDED", False, True))
        for q, (name, inp, T, ph, o, s) in enumerate(jobs):
            if q % b != a:
                continue
            W = P.run(text, nq, sec, inp)
            n, bad = compare(W, D, days, T, ph, o, s)
            usd = sum(t[6] for t in W.trades)
            say(f"{name:58s} {n:5d} trades, {len(bad)} days differ, sum ${usd:,.2f}")
            for x in bad[:6]:
                say("     DIFF", x)
    elif mode == "states":
        rng = np.random.default_rng(604 + a)
        at = {d: i for i, d in enumerate(days)}
        tot = {}
        first = np.searchsorted(nq.t, [d * 1440 - 360 for d in days])     # a session starts at 18:00 the evening before
        names = {k: next(t for t in meta if t.startswith(k)) for k in ("P&L now", "Highest", "Best day", "Payouts taken", "FUNDED: P&L right")}
        for it in range(400):
            if it % b != a:
                continue
            name, inp, T = S[int(rng.integers(len(S)))]
            ph = "EVAL" if rng.random() < 0.5 else "FUNDED"
            mll = T[M.E_MLL]
            k = int(rng.integers(40, len(days) - 8))
            if ph == "EVAL":
                peak = float(round(rng.uniform(0, T[M.E_TARGET]), 2))
                st = (float(round(rng.uniform(peak - mll, peak), 2)), peak, float(round(rng.uniform(0, max(peak, 1.0)), 2)))
                more = {names["P&L now"]: st[0], names["Highest"]: st[1], names["Best day"]: st[2]}
            else:
                npay = int(rng.integers(0, 3))
                peak = float(round(rng.uniform(0, 3 * mll), 2))
                st = (float(round(rng.uniform((0 if npay else peak - mll), peak), 2)), peak, npay)
                more = {names["P&L now"]: st[0], names["Highest"]: st[1], names["Payouts taken"]: npay}
            i0, i1 = first[k], first[k + 6] + 1                      # one bar more: a trade cut off by a shortened session is closed at the next session's first bar
            W = P.run(text, nq.cut(i0, i1), sec, dict(inp, Phase=ph, **more))
            only = set(days[k:k + 6])
            n, bad = compare(W, D, days[k:k + 6] if False else days, T, ph, only=only, st=st)
            z = tot.setdefault(ph, [0, 0, 0])
            z[0] += 1
            z[1] += n
            z[2] += len(bad)
            for x in bad[:3]:
                say("     DIFF", name, ph, st, x)
        for ph, z in tot.items():
            say(f"{ph}: {z[0]} random accounts, {z[1]} trades compared, {z[2]} days differ")
    open(out, "w", encoding="utf-8").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
