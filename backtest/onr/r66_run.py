#!/usr/bin/env python3
"""Round 66 (PREREG_R66.md): the best firm that can also be trusted, the new plan, and the months.

usage: ONR_OD_K=0.05 python3 -I r66_run.py accounts DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES]          (one account of every type that is new or corrected)
       ONR_OD_K=0.05 python3 -I r66_run.py first|topstep|third|trusted|second|months|weaker|gone|road|extra DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES]
       (T0 whose account your own money buys, T1 the accounts at Topstep, T2 a third firm (or one group of them), T3 the months of all firms and the trusted ones with a weaker edge, T4 a firm disappears, T5 the road map, T6 near misses and earlier call-ups; `topstep` first)"""
import csv
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_scale as R  # noqa: E402
import r60_sim as M  # noqa: E402
import r63_thousand as T3  # noqa: E402
import r65_firms as F  # noqa: E402
import r65_run as V  # noqa: E402
import r65_sim as A  # noqa: E402
import r66_trust as W  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
R65 = os.path.join(HERE, "results_mnq_dec2/results_r65")
say, save, J, WORDS, PARTS, TWO = R.say, R.save, V.J, V.WORDS, V.PARTS, V.TWO

# ------------------------------------------------------------------------------------------------ the corrected and the new accounts (read Dec 23 2026)
for s in F.K4:
    F.INFO[f"MyFundedFutures | Rapid | {s}K"]["most"] = 3        # since Dec 8: three without a daily limit, five with one
OLD = set(F.TYPES)
F.add("MyFundedFutures", "Rapid, daily limit", F.K4, price=[60, 90, 150, 216], target=F.T4, mll=F.D4, dll=[500, 1000, 1750, 2500], fdll=[500, 1000, 1750, 2500], cons=0.5, mind=2, maxn=[30, 40, 80, 100], fintra=1,
      buf=[1100, 2100, 3100, 4600], fflat=1, **F.MF)
DAY = dict(monthly=[85, 129, 199], target=[3000, 6000, 9000], mll=[2000, 3000, 4500], lock=0, dll=[1000, 2000, 3000], fdll=[1000, 2000, 3000], cons=0.5, passc=0.55, permonth=20, maxn=[50, 100, 150], fmaxn=[6, 10, 10],
           take=0.5, minpay=500, orb=[1, 0, 1])
F.add("Topstep", "monthly, daily limit, no offer", [50, 100, 150], qn=5, qd=150, caps=[2000, 3000, 5000], **DAY)
F.add("Topstep", "monthly, daily limit, Consistency", [50, 100, 150], qn=3, qd=F.ANY, fcons=0.4, caps=[6000, 8000, 12000], **DAY)
F.add("Topstep", "monthly, daily limit, Consistency, no offer", [50, 100, 150], qn=3, qd=F.ANY, fcons=0.4, caps=[3000, 4000, 6000], **DAY)
FREE = dict(price=499, target=15000, mll=10000, lock=0, dll=5000, fdll=5000, cons=0.5, passc=0.55, days=90, permonth=5, maxn=250, fmaxn=10, qn=5, qd=1000, take=0.5, minpay=500)
F.add("Topstep", "250K Freedom", [250], caps=25000, **FREE)
F.add("Topstep", "250K Freedom, no offer", [250], caps=10000, **FREE)
APEX = {}
for i, s in enumerate(F.K4):                                     # activation $79 (intraday) and $99 (end of day) since December; the 100K intraday evaluation costs $99
    APEX[f"Apex | intraday | {s}K"], APEX[f"Apex | end of day | {s}K"] = dict(price=(21.90, 26.90, 99, 149)[i], act=79), dict(act=99)
for n, x in APEX.items():
    assert set(x) <= set(F.TYPES[n]) and all(F.TYPES[n][k] != v or k == "price" for k, v in x.items()), n
    F.TYPES[n].update(x)
MOVED = [n for n, x in F.TYPES.items() if F.INFO[n]["firm"] in ("Tradeify", "MyFundedFutures") and "lock" not in x]
for n in MOVED:                                                  # an evaluation's loss limit never stops following there; a funded account's stops at +$100, and at the first payout
    F.TYPES[n].update(lock="never", flock=100)
F.INFO["Tradeify | Select 300K | 300K"]["most"] = 3
F.TYPES["Tradeify | Select 300K | 300K"]["price"] = 399          # $570 less December's 30%
NEW = [n for n in F.TYPES if n not in OLD or n in APEX or n in MOVED]
TRUSTED, SECOND = tuple(g for g in W.TRUSTED if g not in ("Lucid", "Topstep")), W.SECOND

# ------------------------------------------------------------------------------------------------ the business with a calendar: when what happened, and firms that disappear
MARKS = (0.0, 1000.0, 5000.0, 10000.0, 30000.0, 50000.0, 100000.0)      # more than you put in, after tax
STEPS = (("first funded account", 16), ("first payout", None), *((f"${m:,.0f}" if m else "own money back", 17 + i) for i, m in enumerate(MARKS)))
ROAD = (("Topstep joins", 11), ("Lucid 50K", 4), ("Topstep's middle account", 5), ("Lucid 150K", 6), ("Topstep's top account", 7), ("a third firm joins", 12), ("its middle account", 8), ("its top account", 9))
NW, NP = 32, 17
ONE = "np.array([0.0, 0.0, 1.0, 0.0, 0.0, 5.0, 3000.0, 4.0, 0.0, -1.0, 0.0]), np.array([0.0, 1.0, 2.0, 0.0, 1.0, 5.0, 5400.0, 6.0, 1.0, -1.0, 0.0])"     # one firm alone: up with five of its own open and the cash
SWAPS = (
    ("    lucid25, topstep25 = LV[0, 0, 0], LV[1, 0, 0]\n", "    LV, FP, STEPS = LV.copy(), FP.copy(), STEPS.copy()\n    lucid25, topstep25 = LV[0, 0, 0], LV[1, 0, 0]\n", 1),
    ("                state[first], born[first] = FUNDED, d\n", "                state[first], born[first] = FUNDED, d\n                if when[16] < 0:\n                    when[16] = dd\n", 1),
    ("        out_spare[k - k0] = spare\n", "        out_spare[k - k0] = spare\n        if first_pay >= 0:\n            for q in range(len(MARKS)):\n                if when[17 + q] < 0 and spare - own_total >= MARKS[q]:\n"
     "                    when[17 + q] = dd\n", 1),
    # a firm that calls its trader up after so many payouts in all (FP's last column)
    ("    life = np.zeros(NF)\n", "    life, paidn = np.zeros(NF), np.zeros(NF, np.int64)\n", 1),
    ("                        life[f] += amt\n", "                        life[f] += amt\n                        paidn[f] += 1\n", 1),
    ("            if life[f] >= FP[f, 5]:\n", "            over = paidn[f] >= FP[f, 7]\n            if life[f] >= FP[f, 5] or over:\n", 1),
    ("                gone[f] = FP[f, 6] >= 1e6\n", "                gone[f] = over or FP[f, 6] >= 1e6\n", 1),
    ("            if ok[q] and joined[f] and level[f] == int(STEPS[q, 1])", "            if ok[q] and joined[f] and not gone[f] and level[f] == int(STEPS[q, 1])", 1),      # a firm that is gone takes no more steps
    # PRM[15] = the session on which firm PRM[16] disappears with every account; without Lucid, Topstep's accounts and rules go on in the first place
    ("        for f in range(NF):\n            if not onf[f] or gone[f]:\n                continue\n            # a passed evaluation",
     "        if PRM[15] > 0 and k - k0 == int(PRM[15]):\n            q = int(PRM[16])\n            two = FP[1, 0] < 1e8\n            for i in range(na):\n                if firm[i] == q:\n                    state[i] = 0\n"
     "                elif q == 0 and firm[i] == 1:\n                    firm[i] = 0\n"
     "            if q == 0 and two:\n                LV[0, :, :] = LV[1, :, :]\n                FP[0, 2:] = FP[1, 2:]\n                lucid25, last_lu = LV[0, 0, 0], -10 ** 9\n"
     "                level[0], life[0], paidn[0], closed_until[0] = level[1], life[1], paidn[1], closed_until[1]\n                onf[0], joined[0], N[0] = True, True, int(FP[0, 2])\n"
     "            elif q == 0:\n                gone[0] = True\n"
     "            if two:\n                gone[1], onf[1], joined[1], FP[1, 0] = True, False, False, 1e9\n                STEPS[0, :], STEPS[2, :] = " + ONE + "\n                FP[0, 3] = FP[0, 4]\n                tot[0] = int(FP[0, 4])\n"
     "            when[31] = dd\n"
     "        for f in range(NF):\n            if not onf[f] or gone[f]:\n                continue\n            # a passed evaluation", 1))


def business():
    return A.plan_functions(more=SWAPS, names=dict(MARKS=MARKS))


def setup(firms, gone=None, after=None, **k):
    """V.setup with round 66's columns. gone: (session, 0 = the first firm or 1 = the second); after: the third firm calls the trader up after so many payouts in all, and nothing comes after it"""
    T, LV, ST, FP, p = V.setup(firms, **k)
    FP, p = np.c_[FP, np.full(4, 1e18)], np.r_[p, 0.0, 0.0]
    if after:
        FP[2, 7] = after
    if gone:
        p[15], p[16] = gone
    return T, LV, ST, FP, p


def _months(a):
    """V._business's 44 columns, then the money more than you put in by month (36), then the months of STEPS (9) and ROAD (8), nan = never"""
    edge, H, (T, LV, ST, FP, p), lo, hi = a
    X, run = J[edge], J["run66"]
    out, sp, months = np.empty((hi - lo, 44 + 36 + len(STEPS) + len(ROAD))), np.zeros(R.N36), lambda d: d / 30.44 if d >= 0 else np.nan      # noqa: E731
    for i, rec in enumerate(J[H][lo:hi]):
        when, k0, k1 = np.full(NW, -1.0), 0, R.N36
        if isinstance(H, str) and H == "real":
            k0, rec = rec, J["every session"]
            k1 = min(len(rec), int(np.searchsorted(X.day, X.day[k0] + 36 * 30.44)))
        r, tab, _ = run(X.tup(), T, rec, X.day, X.mon, k0, k1, LV, ST, FP, p, X.slip, X.comm, M.MONTH_DAYS, sp, when)
        t = tab[:, 0] - tab[:, 1]
        out[i] = np.r_[t[35], r[6] > 0, months(r[8]), t[11], tab[:, 1], r[2], r[3], months(when[12]), r[11], t, [months(r[8] if w is None else when[w]) for _, w in STEPS], [months(when[w]) for _, w in ROAD]]
    return out


MONEY, STEP, WAY = slice(44, 80), {n: 80 + i for i, (n, _) in enumerate(STEPS)}, {n: 80 + len(STEPS) + i for i, (n, _) in enumerate(ROAD)}


def businesses(jobs, step=250):
    """[(edge, histories, setup)] -> one array each, in one pool"""
    todo = [(j, (e, h, x, a, min(a + step, len(J[h])))) for j, (e, h, x) in enumerate(jobs) for a in range(0, len(J[h]), step)]
    with V.get_context("fork").Pool(4) as p:
        res = p.map(_months, [t for _, t in todo], chunksize=1)
    out = [[] for _ in jobs]
    for (j, _), r in zip(todo, res):
        out[j].append(r)
    return [np.concatenate(r) for r in out]


def run_all(jobs):
    """{key: (edge, histories, setup)} -> {key: array}; the same setup is run once"""
    name = {k: (e, h, id(x)) for k, (e, h, x) in jobs.items()}
    once = {name[k]: jobs[k] for k in jobs}
    z = dict(zip(once, businesses(list(once.values()))))
    return {k: z[name[k]] for k in jobs}


def month(x):
    """(share that gets there within 36 months, average month of those, month by which half of all are there or nan)"""
    there = ~np.isnan(x)
    s = np.sort(np.where(there, x, np.inf))
    typical = s[(len(s) - 1) // 2 + (len(s) + 1) % 2]            # the month by which at least half are there
    return float(there.mean()), float(x[there].mean()) if there.any() else np.nan, float(typical) if np.isfinite(typical) else np.nan


def prepare(dd, gd, out, B, edges=V.EDGES[:2], hist=PARTS):
    """round 65's data, histories, values and choices, with those of the new types from this round's own files"""
    D = V.prepare(dd, gd, R65, B, edges, hist)
    J["picks"].update({n: tuple(tuple(x) for x in v) for n, v in json.load(open(os.path.join(out, "picks.json"))).items()})
    for r in csv.DictReader(open(os.path.join(out, "accounts.csv"))):
        J["table"][r["name"], r["part"], r["edge"]] = r
        if r["part"] == "design" and r["edge"] == WORDS["full"]:
            for k in ("per_dollar", "per_slot"):
                J["value"][r["name"], k] = float(r[k])
    J["run66"], X = business(), J["full"]
    x = setup([V.LUCID, V.TOPSTEP])
    J["run66"](X.tup(), x[0], J[hist[0]][0], X.day, X.mon, 0, 40, *x[1:], X.slip, X.comm, M.MONTH_DAYS, np.zeros(R.N36), np.full(NW, -1.0))      # compiled before the fork
    return D


def accounts(dd, gd, out, B):
    """round 65's one-account table for the types that are new"""
    F.TYPES, every = {n: F.TYPES[n] for n in NEW}, F.TYPES
    V.value(dd, gd, out, B)
    F.TYPES = every


# ------------------------------------------------------------------------------------------------ the tests
def better(z, z0):
    return T3.better(z, z0)


def line(name, z, z0=None, width=92):
    return T3.row(f"{name[:width - 1]:{width}s}", z, z0)


HEAD = f"{'':92s}{T3.HEAD[52:]}"


def figures(z):
    return {k: round(v, 4) for k, v in T3.figures(z).items()}


def judged(base, makers, out, what, readings):
    """base: {reading: the setup to beat}; makers: {name: reading -> setup}; readings: name -> those that must hold. Design at both edges, then confirmation at both edges.
    Returns {name: array} of the design runs {(name, reading, edge)} and who passes"""
    table, ok, keep = [], dict.fromkeys(makers, True), {}
    for part in PARTS:
        now = [n for n in makers if ok[n]]
        say(f"\n{part} histories: {len(now)} of {len(makers)} setups")
        if not now:
            break
        jobs = {(n, r, e): (e, part, makers[n](r)) for n in now for r in readings(n) for e in TWO}
        jobs.update({(None, r, e): (e, part, base[r]) for r in base for e in TWO})
        z = run_all(jobs)
        say(HEAD)
        for r in base:
            for e in TWO:
                say(line(f"to beat{', ' + r if len(base) > 1 else ''}{'' if e == 'full' else ', 1/4 gone'}", z[None, r, e]))
        for (n, r, e), a in z.items():
            if n is None:
                keep[part, n, r, e] = a
                continue
            b, good = z[None, r if r in base else next(iter(base)), e], None
            good = better(a, b)
            ok[n] = ok[n] and good
            keep[part, n, r, e] = a
            f, g = figures(a), figures(b)
            table.append(dict(setup=n, reading=r, part=part, edge=WORDS[e], **f, against=round(g["average"]), more_pct=round(100 * (f["average"] / g["average"] - 1), 1),
                              loss_points=round(100 * (f["loses"] - g["loses"]), 1), better="yes" if good else "no"))
            say(line(f"{n}{', ' + r if r else ''}{'' if e == 'full' else ', 1/4 gone'}", a, b))
        say(f"{part}: better in every reading and at both edges: " + ("; ".join(n for n in now if ok[n]) or "none"))
    V.write(out, f"{what}.csv", table)
    return keep, [n for n in makers if ok[n]]


def head(B):
    say(f"Your $1,000 plan, 36 months, {B:,} histories a part, after 30% tax, own money subtracted. better = the average not lower, the loss share at most 0.5 points higher, and an average 3% higher or a loss share 2 points lower")


def firm_plans(firms):
    return [p for p in V.plans() if V.firm(p) in firms]


def first(dd, gd, out, B):
    """T0: whose account your own money buys, among the trusted firms"""
    prepare(dd, gd, out, B)
    head(B)
    V.TOPSTEP_FIRST = None
    T = lambda a: dict(V.TOPSTEP, levels=(a, "Topstep | monthly | 50K", "Topstep | monthly | 150K"))                      # noqa: E731
    say("\nT0, part 1: Topstep first and Lucid second, against the plan as it is")
    starts = ("Topstep | static (Labs) | 25K", "Topstep | static (Labs) | 50K", "Topstep | static (Labs) | 100K", "Topstep | monthly, daily limit | 50K", "Topstep | monthly, daily limit, no offer | 50K")
    base = {"": setup([V.LUCID, V.TOPSTEP])}
    judged(base, {f"{a} first, Lucid second": (lambda r, a=a: setup([T(a), V.LUCID])) for a in starts}, out, "first_topstep", lambda n: ("",))
    say("\nT0, part 2: every size of every plan of Tradeify and My Funded Futures first, Topstep second, Lucid third; against Lucid first and that firm third")
    who = [(p, n, h) for p in firm_plans(TRUSTED) for n in filter(V.affordable, V.sizes(p)) for h in V.habits(p, n)]
    table, ok = [], dict.fromkeys(who, True)
    for part in PARTS:
        now = [w for w in who if ok[w]]
        say(f"\n{part} histories: {len(now)} of {len(who)} setups")
        if not now:
            break
        z = run_all({(w, e): (e, part, wide(V.first(V.ladder(w[0], w[1], habit=w[2])))) for w in now for e in TWO})
        y = run_all({(p, i, e): (e, part, wide(b)) for p in dict.fromkeys(w[0] for w in now) for i, b in enumerate(V.behind(p)) for e in TWO})
        say(HEAD)
        for (w, e), a in z.items():
            against = [b for (p, _, g), b in y.items() if p == w[0] and g == e]
            good, worst = all(better(a, b) for b in against), max(against, key=lambda b: b[:, 0].mean())
            ok[w] = ok[w] and good
            f, g = figures(a), figures(worst)
            table.append(dict(setup=w[1], habit=w[2], part=part, edge=WORDS[e], **f, against=round(g["average"]), more_pct=round(100 * (f["average"] / g["average"] - 1), 1),
                              loss_points=round(100 * (f["loses"] - g["loses"]), 1), better="yes" if good else "no"))
            say(line(f"{w[1]}{', paid soon' if w[2] == 'soon' else ''}{'' if e == 'full' else ', 1/4 gone'}", a, worst))
        say(f"{part}: better at both edges: " + ("; ".join(f"{w[1]} ({w[2]})" for w in now if ok[w]) or "none"))
    V.write(out, "first_trusted.csv", table)
    save(out, "first.txt")


def wide(x):
    """one of round 65's setups with this round's columns"""
    T, LV, ST, FP, p = x
    return T, LV, ST, np.c_[FP, np.full(4, 1e18)], np.r_[p, 0.0, 0.0]


S, D_, C_, F_ = "Topstep | static (Labs) | {}K", "Topstep | monthly, daily limit{} | {}K", "Topstep | monthly, daily limit, Consistency{} | {}K", "Topstep | 250K Freedom{} | 250K"
STARTS = {"static 25K": lambda o: S.format(25), "static 50K": lambda o: S.format(50), "daily-limit 50K": lambda o: D_.format(o, 50)}
TOPS = {"monthly 50K, monthly 150K": lambda o: ("Topstep | monthly | 50K", "Topstep | monthly | 150K"),
        "daily-limit 50K, daily-limit 150K": lambda o: (D_.format(o, 50), D_.format(o, 150)), "daily-limit 50K, daily-limit 100K": lambda o: (D_.format(o, 50), D_.format(o, 100)),
        "daily-limit 50K, 250K Freedom": lambda o: (D_.format(o, 50), F_.format(o)), "daily-limit 50K, static 150K": lambda o: (D_.format(o, 50), S.format(150)),
        "static 50K, static 150K": lambda o: (S.format(50), S.format(150)), "static 50K, static 100K": lambda o: (S.format(50), S.format(100)), "static 100K, static 150K": lambda o: (S.format(100), S.format(150)),
        "daily-limit 50K, daily-limit 150K, Consistency payouts": lambda o: (C_.format(o, 50), C_.format(o, 150))}
OFFER, NONE_ = "offer", "no offer"
NOW = "static 25K, then monthly 50K, monthly 150K"


def at_topstep(name, reading):
    """Topstep's ladder of that name; reading: with the doubled caps of the offer or without them"""
    a, b = name.split(", then ")
    o = "" if reading == OFFER else ", no offer"
    return dict(V.TOPSTEP, levels=(STARTS[a](o), *TOPS[b](o)))


def topstep(dd, gd, out, B):
    """T1: which accounts at Topstep"""
    prepare(dd, gd, out, B)
    head(B)
    say("T1, the accounts at Topstep: the start, then the middle and the top account; with and without the offer of doubled payout caps; against the plan as it is (static 25K, then monthly 50K and 150K)")
    names = [f"{a}, then {b}" for a in STARTS for b in TOPS if f"{a}, then {b}" != NOW]
    makers = {n: (lambda r, n=n: setup([V.LUCID, at_topstep(n, r)])) for n in names}
    base = {"": setup([V.LUCID, V.TOPSTEP])}
    z, good = judged(base, makers, out, "topstep", lambda n: (OFFER, NONE_) if "daily" in n else (NONE_,))
    score = {n: np.mean([z["design", n, NONE_, e][:, 0].mean() for e in TWO]) for n in good}
    choice = max(score, key=score.get) if score else NOW
    say("\npass everywhere, by the design histories' average without the offer (mean of both edges):")
    for n in sorted(score, key=lambda n: -score[n]):
        say(f"  {n:90s}{score[n]:10,.0f}")
    say(f"\nthe choice: {choice}")
    json.dump(dict(choice=choice, passes=good), open(os.path.join(out, "topstep_choice.json"), "w"), indent=0)
    save(out, "topstep.txt")


def chosen(out, reading):
    return at_topstep(json.load(open(os.path.join(out, "topstep_choice.json")))["choice"], reading)


CAREFUL, NOON = "careful: called up after 10 payouts in all", "without the overnight trade"


def third(dd, gd, out, B, groups=(("trusted", TRUSTED), ("second", SECOND))):
    """T2: a third firm on top of T1's choice without the offer; `trusted` and `second` run one group each"""
    prepare(dd, gd, out, B)
    head(B)
    top = chosen(out, NONE_)
    base = {"": setup([V.LUCID, top])}
    say(f"T2, a third firm from month 14 on, bought only from money above $15,000 (or $30,000), on top of Lucid and Topstep ({', '.join(top['levels'])}); against exactly that without a third firm")
    file, how_to = os.path.join(out, "third_passes.json"), {}
    good = json.load(open(file)) if os.path.exists(file) else {}
    top_line = list(R.L)
    for group, firms in groups:
        R.L[:] = top_line
        makers, need = {}, {}
        for p in firm_plans(firms):
            for h in V.habits(p):
                for cash in (15000.0, 30000.0):
                    must = V.settings(p)[0]
                    reads = {name: (how, None) for name, how in must}
                    reads[CAREFUL] = (must[-1][1], 10)
                    if V.firm(p) == "Tradeify":
                        reads[NOON] = (dict(change=(("noon", 1.0),)), None)

                    def make(r, p=p, h=h, cash=cash, reads=reads):
                        how, after = reads[r]
                        return setup([V.LUCID, top, dict(V.ladder(p, habit=h, **how), stays=(cash,) * 3)], join=(14 * 30.44, cash), after=after)
                    n = f"{V.ladder(p)['levels'][0]}{', paid soon' if h == 'soon' else ''}, ${cash:,.0f}"
                    makers[n], need[n], how_to[n] = make, tuple(reads), (p, h, cash)
        say(f"\n==== {group}: {len(firm_plans(firms))} plans, {len(makers)} setups")
        z, good[group] = judged(base, makers, out, f"third_{group}", lambda n, need=need: need[n])
        if group == "trusted":
            score = {n: np.mean([z["design", n, CAREFUL, e][:, 0].mean() for e in TWO]) for n in good[group]}
            best = max(score, key=lambda n: (score[n], how_to[n][2])) if score else None
            say("\nthe trusted third firm: " + (f"{best}" if best else "none passes"))
            for n in sorted(score, key=lambda n: -score[n]):
                say(f"  {n:90s}{score[n]:10,.0f}")
            good["choice"] = how_to[best] if best else None
        json.dump(good, open(file, "w"), indent=0)
        save(out, f"third_{group}.txt")


# ------------------------------------------------------------------------------------------------ the months
def months_row(z):
    return {f"{n}: {w}": round(v, 4) for n, c in STEP.items() for w, v in zip(("share", "average month", "typical month"), month(z[:, c]))}


def a_month(z):
    """what a month makes in year 1, 2 and 3: the average, and the typical history's"""
    m = z[:, MONEY]
    return {f"a month in year {i + 1}: {w}": round(float(f(q)) / 12, 1) for i, q in enumerate((m[:, 11], m[:, 23] - m[:, 11], m[:, 35] - m[:, 23])) for w, f in (("average", np.mean), ("typical", np.median))}


def say_months(names, rows):
    """rows: {name: array}; a table of the months of STEPS"""
    say(f"{'':64s}" + "".join(f"{n:>23s}" for n in STEP))
    for n in names:
        s = f"{n[:63]:64s}"
        for c in STEP.values():
            a, b, t = month(rows[n][:, c])
            s += f"{100 * a:7.1f}% {b:6.1f} " + (f"{t:6.1f} " if t == t else "    -  ")
        say(s)


def months(dd, gd, out, B):
    """T3: the months at every firm alone, for its two starts of round 65; the starts of the firms whose rules were corrected in this round are picked again"""
    prepare(dd, gd, out, B, V.EDGES[:1])
    corrected = (*TRUSTED, "Apex")
    head(B)
    pick = {}
    for r in csv.DictReader(open(os.path.join(R65, "plan_alone.csv"))):
        if r["pick"] and r["part"] == "design" and r["reading"] == "as stated" and V.firm(r["plan"]) not in corrected:
            for w in r["pick"].split(" and "):
                pick[V.firm(r["plan"]), w] = r["plan"], r["start"], r["habit"]
    who = [(p, n, h) for p in firm_plans(corrected) for n in filter(V.affordable, V.sizes(p)) for h in V.habits(p, n)]
    lad = lambda k: dict({"Lucid": V.LUCID, "Topstep": V.TOPSTEP}[V.firm(k[0])], habit=k[2]) if k[1] in (V.LUCID["levels"][0], V.TOPSTEP["levels"][0]) and k[2] == "soon" else V.ladder(k[0], k[1], habit=k[2])      # noqa: E731
    z = run_all({k: ("full", "design", wide(V.alone(lad(k)))) for k in who + [("Lucid | Flex", V.LUCID["levels"][0], "soon")]})
    lo, av = (lambda k: (z[k][:, 0] < 0).mean()), (lambda k: z[k][:, 0].mean())                                           # noqa: E731
    limit = lo(("Lucid | Flex", V.LUCID["levels"][0], "soon")) + 0.005
    for g in corrected:
        mine = [k for k in who if V.firm(k[0]) == g]
        ok = [k for k in mine if lo(k) <= limit]
        pick[g, "safest"] = max(ok, key=av) if ok else min(mine, key=lambda k: (lo(k), -av(k)))
        pick[g, "highest average"] = max(mine, key=av)
    assert len({g for g, _ in pick}) == 44
    z = run_all({(g, w, part): ("full", part, wide(V.alone(lad(k)))) for (g, w), k in pick.items() for part in PARTS})
    V.write(out, "months.csv", [dict(firm=g, pick=w, start=pick[g, w][1], habit=pick[g, w][2], part=part, **figures(a), **months_row(a), **a_month(a)) for (g, w, part), a in z.items()])
    say("T3, your $1,000 at one firm alone, nothing funded at the start, the full edge. For every step: the share of the histories that get there within 36 months, the average month of those that do, the month by which half of all are there")
    for w in ("safest", "highest average"):
        for part in PARTS[::-1]:
            say(f"\nthe {w} start of every firm, {part} histories")
            firms = sorted((g for g, x in pick if x == w), key=lambda g: (z[g, w, "confirmation"][:, 0] < 0).mean() if w == "safest" else -z[g, w, "confirmation"][:, 0].mean())
            rows = {f"{pick[g, w][1]}{', paid soon' if pick[g, w][2] == 'soon' else ''}": z[g, w, part] for g in firms}
            say(HEAD)
            for n, a in rows.items():
                say(line(n, a))
            say_months(rows, rows)
    save(out, "months.txt")


def weaker(dd, gd, out, B):
    """T3's two starts of the trusted firms with a quarter and with half of the edge gone (information): is the best of them still the best?"""
    prepare(dd, gd, out, B, V.EDGES)
    old = {(r["firm"], r["pick"], r["part"]): r for r in csv.DictReader(open(os.path.join(out, "months.csv"))) if r["firm"] in W.TRUSTED}
    own = {V.LUCID["levels"][0]: V.LUCID, V.TOPSTEP["levels"][0]: V.TOPSTEP}
    lad = lambda n, h: dict(own[n], habit=h) if n in own and h == "soon" else V.ladder(n.rsplit(" | ", 1)[0], n, habit=h)      # noqa: E731
    z = run_all({(*k, e): (e, k[2], wide(V.alone(lad(r["start"], r["habit"])))) for k, r in old.items() for e in ("full", "c25", "c50")})
    say(f"T3 at the four trusted firms with a weaker edge; {B:,} histories a part, $1,000 at one firm alone, nothing funded at the start\n{HEAD}")
    for (g, w, part, e), a in z.items():
        f = figures(a)
        assert e != "full" or all(abs(f[k] - float(old[g, w, part][k])) < 1e-3 for k in ("average", "typical", "loses")), (g, w, part)
        say(line(f"{g}, {w}: {old[g, w, part]['start'].split(' | ', 1)[1]}, {part}, {WORDS[e]}", a))
    V.write(out, "weaker.csv", [dict(firm=g, pick=w, start=old[g, w, p]["start"], habit=old[g, w, p]["habit"], part=p, edge=WORDS[e], **figures(a), **months_row(a), **a_month(a)) for (g, w, p, e), a in z.items()])
    save(out, "weaker.txt")


# ------------------------------------------------------------------------------------------------ the new plan
def plans66(out):
    """{name: (the firms of the plan, what else setup() needs)}: as it is; new, with Topstep's part alone and with the trusted third firm if one passes; where the offer matters, with and without it"""
    p = {NOW_PLAN: ([V.LUCID, V.TOPSTEP], {})}
    a, b = chosen(out, NONE_), chosen(out, OFFER)
    for w, t in (("the new plan", a),) if a == b else (("the new plan, no offer", a), ("the new plan, offer", b)):
        p[w] = [V.LUCID, t], {}
        c = json.load(open(os.path.join(out, "third_passes.json")))["choice"]
        if c:
            third_ = dict(V.ladder(c[0], habit=c[1]), stays=(c[2],) * 3)
            p[w + " and " + V.firm(c[0])] = [V.LUCID, t, third_], dict(join=(14 * 30.44, c[2]))
            p[w + " and " + V.firm(c[0]) + ", careful"] = [V.LUCID, t, third_], dict(join=(14 * 30.44, c[2]), after=10)
    return p


def gone(dd, gd, out, B):
    """T4: Lucid or Topstep disappears"""
    prepare(dd, gd, out, B)
    head(B)
    say("T4, one day Lucid or Topstep closes, or bans you: every account and every unpaid profit there is gone; without Lucid, Topstep's accounts go on alone, or start in its place with what is left of your $1,000")
    sets = {n: f for n, (f, more) in plans66(out).items() if len(f) < 3}
    sets["Lucid alone"] = [V.LUCID]
    at, rows_ = {"never": None, "month 3": 63, "month 6": 126, "month 12": 252, "month 24": 504}, []
    jobs = {(n, who, w, part, e): (e, part, setup(f, gone=None if k is None else (k, i))) for n, f in sets.items() for i, who in enumerate(("Lucid", "Topstep")) if i < len(f) for w, k in at.items()
            for part in PARTS for e in TWO if k is not None or i == 0}
    z = run_all(jobs)
    for part in PARTS:
        for e in TWO:
            say(f"\n{part} histories, {WORDS[e]}\n{HEAD}")
            for (n, who, w, p, g), a in z.items():
                if (p, g) == (part, e):
                    say(line(f"{n}: {'no firm disappears' if w == 'never' else who + ' disappears in ' + w}", a, z[n, "Lucid", "never", p, g]))
                    rows_.append(dict(plan=n, who="" if w == "never" else who, when=w, part=p, edge=WORDS[g], **figures(a)))
    V.write(out, "gone.csv", rows_)
    save(out, "gone.txt")


class Missed:
    """the sessions of X (r65_sim.Data) eight times: copy b has the trades of b's bits missed (1 overnight, 2 drive and opening range, 4 first hour), as in round 64: a missed trade was the evaluation's trade of the
    day, and its risk stays counted in a funded account's day"""

    def __init__(self, X):
        self.day, self.mon, self.slip, self.comm, self.K = X.day, X.mon, X.slip, X.comm, X.K
        t = []
        for S_ in X.t[:2]:
            K = len(S_)
            s, b = np.tile(S_, (8, 1)), np.repeat(np.arange(8), K)
            its = (s[:, A.sON] != 0) & (s[:, A.sNEWS] == 0)
            s[(b & 1 > 0) & its, A.sOD] = 0.0
            s[b & 1 > 0, A.sON] = 0.0
            s[b & 2 > 0, A.sOD] = 0.0
            for bit, legs in ((1, (A.sL0,)), (2, (A.sL1, A.sL3)), (4, (A.sL2,))):
                for c in legs:
                    s[b & bit > 0, c] = 0.0
            t.append(s)
        self.t = t[0], t[1], X.t[2]
        self.order = X.order

    def tup(self):
        return self.t + (self.order,)


def road(dd, gd, out, B):
    """T5: the road map of the new plan"""
    D = prepare(dd, gd, out, B, V.EDGES, (*PARTS, "all"))
    rng = np.random.default_rng(6401)
    U = rng.random((B, R.N36, 3))
    J["missed 10%"] = J["all"] + D.K * sum((1 << j) * (U[:, :, j] < 0.10) for j in range(3))
    for e in ("full", "c25"):
        J["missed " + e] = Missed(J[e])
    sets, rows_ = plans66(out), []
    say(f"T5, the new plan month by month; {B:,} histories a part, after 30% tax, own money subtracted")
    jobs = {(n, h, e): (e, h, setup(f, **more)) for n, (f, more) in sets.items() for h in ("all", *PARTS, "real") for e in (("full",) if h == "real" else ("full", "c25", "c50"))}
    jobs.update({(n, "10% missed", e): ("missed " + e, "missed 10%", setup(f, **more)) for n, (f, more) in sets.items() for e in TWO})
    z = run_all(jobs)
    for h in ("all", *PARTS, "real", "10% missed"):
        for e in ("full", "c25", "c50"):
            if (NOW_PLAN, h, e) not in z:
                continue
            say(f"\n{dict(all='Dec 2019 - Nov 2026', real='the 205 real starts').get(h, h)}, {WORDS[e]}\n{HEAD}")
            for n in sets:
                say(line(n, z[n, h, e], None if n == NOW_PLAN else z[NOW_PLAN, h, e]))
            say_months(sets, {n: z[n, h, e] for n in sets})
            say(f"{'':64s}" + "".join(f"{n[:22]:>23s}" for n in WAY))
            for n in sets:
                s = f"{n[:63]:64s}"
                for c in WAY.values():
                    a, b, t = month(z[n, h, e][:, c])
                    s += f"{100 * a:7.1f}% {b:6.1f} " + (f"{t:6.1f} " if t == t else "    -  ")
                say(s)
            say(f"{'money a month, average and typical history, year 1, 2, 3':64s}")
            for n in sets:
                m = z[n, h, e][:, MONEY]
                y = [m[:, 11], m[:, 23] - m[:, 11], m[:, 35] - m[:, 23]]
                say(f"{n[:63]:64s}" + "".join(f"{q.mean() / 12:12,.0f} {np.median(q) / 12:10,.0f}" for q in y) + f"   after 1, 2, 3 years, average: " + ", ".join(f"{m[:, i].mean():,.0f}" for i in (11, 23, 35))
                    + "; typical: " + ", ".join(f"{np.median(m[:, i]):,.0f}" for i in (11, 23, 35)))
                rows_.append(dict(plan=n, histories=h, edge=WORDS[e], **figures(z[n, h, e]), **months_row(z[n, h, e]), **a_month(z[n, h, e]),
                                  **{f"{q}: {w}": round(v, 4) for q, c in WAY.items() for w, v in zip(("share", "average month", "typical month"), month(z[n, h, e][:, c]))},
                                  **{f"average after {i} months": round(float(m[:, i - 1].mean())) for i in (3, 6, 9, 12, 18, 24, 30, 36)},
                                  **{f"typical after {i} months": round(float(np.median(m[:, i - 1]))) for i in (3, 6, 9, 12, 18, 24, 30, 36)}))
    V.write(out, "road.csv", rows_)
    save(out, "road.txt")


def extra(dd, gd, out, B):
    """T6 (information, added after T0 and T1 were seen): the setups that missed the safety rule by about a point, on both halves; and Topstep's live team calling earlier or never"""
    prepare(dd, gd, out, B, V.EDGES[:2], (*PARTS, "all"))
    head(B)
    new, T = chosen(out, NONE_), lambda a, top: dict(V.TOPSTEP, levels=(a, *top))                                         # noqa: E731
    sets = {NOW_PLAN: [V.LUCID, V.TOPSTEP], "the new plan": [V.LUCID, new]}
    for r, w in ((NONE_, "no offer"), (OFFER, "offer")):
        o = "" if r == OFFER else ", no offer"
        d50 = D_.format(o, 50)
        sets[f"Topstep starts with the daily-limit 50K, then as in the new plan, {w}"] = [V.LUCID, T(d50, new["levels"][1:])]
        sets[f"Topstep starts with the daily-limit 50K, then that and the static 150K, {w}"] = [V.LUCID, at_topstep("daily-limit 50K, then daily-limit 50K, static 150K", r)]
        sets[f"your own money buys Topstep's daily-limit 50K, Lucid second, {w}"] = [T(d50, V.TOPSTEP["levels"][1:]), V.LUCID]
        sets[f"the same, and then as in the new plan, {w}"] = [T(d50, new["levels"][1:]), V.LUCID]
        sets[f"static 25K, then daily-limit 50K, daily-limit 150K, {w}"] = [V.LUCID, at_topstep("static 25K, then daily-limit 50K, daily-limit 150K", r)]
    calls = {"never": (1e18, 0), "after $20,000 paid": (20000, 14), "after $10,000 paid": (10000, 14), "after $5,000 paid": (5000, 14)}
    for w, c in calls.items():
        for n, t in ((NOW_PLAN, V.TOPSTEP), ("the new plan", new)):
            sets[f"{n}, Topstep calls you up {w}"] = [V.LUCID, dict(t, call=c)]
    z, rows_ = run_all({(n, h, e): (e, h, setup(f)) for n, f in sets.items() for h in (*PARTS, "all") for e in TWO}), []
    for h in (*PARTS, "all"):
        for e in TWO:
            say(f"\n{h} histories, {WORDS[e]}\n{HEAD}")
            for n in sets:
                against = NOW_PLAN if "calls you up" not in n or n.startswith(NOW_PLAN) else NOW_PLAN + n[len("the new plan"):]
                say(line(n, z[n, h, e], None if n == NOW_PLAN else z[against, h, e]))
                rows_.append(dict(setup=n, part=h, edge=WORDS[e], **figures(z[n, h, e]), **months_row(z[n, h, e])))
    V.write(out, "extra.csv", rows_)
    save(out, "extra.txt")


NOW_PLAN = "the plan as it is"

if __name__ == "__main__":
    assert E.OD_K == 0.05
    os.makedirs(sys.argv[4], exist_ok=True)
    B = int(sys.argv[5]) if len(sys.argv) > 5 else 6000 if sys.argv[1] == "accounts" else 2000
    dict(accounts=accounts, first=first, topstep=topstep, third=third, trusted=lambda *a: third(*a, groups=(("trusted", TRUSTED),)), second=lambda *a: third(*a, groups=(("second", SECOND),)), months=months, weaker=weaker, gone=gone, road=road, extra=extra)[sys.argv[1]](*sys.argv[2:5], B)
