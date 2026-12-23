#!/usr/bin/env python3
"""Round 65 (PREREG_R65.md): the book at every futures prop firm.

usage: ONR_OD_K=0.05 python3 -I r65_run.py value DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES]     (one account of every type)
       ONR_OD_K=0.05 python3 -I r65_run.py unclear DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES]   (list prices, the other reading of unclear rules, the bar's other order)
       ONR_OD_K=0.05 python3 -I r65_run.py third|reserve|above|first|sizes|alone|every|safer|copy|whatif|later DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES]   (inside the $1,000 plan: a third firm, another
       firm first, that with every size, a firm alone, every plan as the third firm, the first purchases with fewer losses, a copy of Lucid as another firm, Boxcar at other prices and with fewer payouts,
       Lucid first and Boxcar later)"""
import csv
import json
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_scale as R  # noqa: E402
import r60_sim as M  # noqa: E402
import r61_gold as G  # noqa: E402
import r63_thousand as T3  # noqa: E402
import r65_firms as F  # noqa: E402
import r65_sim as A  # noqa: E402

say, save = R.say, R.save
EDGES = (("full", 0.0), ("c25", 0.25), ("c50", 0.5))
WORDS = {"full": "the full edge", "c25": "a quarter of the edge gone", "c50": "half of the edge gone"}
TARGETS, KEEPS = (1.0, 0.5), (0.0, 0.5, 1.0)
PARTS = ("design", "confirmation")
J = {}


def menu(k):
    """the trader's choices for a type: (part of the target one trade may make, how much of the maximum loss a payout leaves above the floor)"""
    e = TARGETS if not k.get("cons") and not k.get("share") else (None,)
    return [(a, b) for a in e for b in ([x for x in KEEPS if x >= k.get("keepc", 0.0)] if k.get("mode") != 9 else (0.0,))]


def rows(k, pick):
    k = dict(k, keepc=max(pick[1], k.get("keepc", 0.0)))
    if pick[0] is not None:
        k["share"] = pick[0]
    return F.make(k)


def one(a):
    """one account type on one part with one edge: {choice: worth}"""
    n, k, part, edge, picks = a
    X, He, Hf = J[edge], J["He", part], J["Hf", part]
    ev, fu, out = {}, {}, {}
    for p in picks:
        T, T2 = rows(k, p)
        if p[0] not in ev:
            ev[p[0]] = A.evaluation(X, T, He), None if T2 is None else A.evaluation(X, T2, J["H2", part])
        if p[1] not in fu or k.get("mode") == 9:
            fu[p[1]] = A.account(X, T, Hf)
        out[p] = A.worth(T, ev[p[0]][0], fu[p[1]], ev[p[0]][1])
    return out


def load(dd, gd, B, edges=EDGES, order=0):
    per, _ = R.edge_per(dd)
    for k, c in edges:
        J[k] = A.Data(G.load(dd, gd, cut=c, per=per), order=order)
    D = J["full"].D
    for p in PARTS:
        J["He", p], J["Hf", p], J["H2", p] = R.hist(D, p, B, 260, 601), R.hist(D, p, B, 1500, 602), R.hist(D, p, B, 260, 605)


def everything(jobs):
    with get_context("fork").Pool(4) as p:
        return p.map(one, jobs, chunksize=1)


def best(v, key):
    return max(v, key=lambda p: v[p][key])


SHOW = ("passed", "eval_sessions", "fee", "ever", "payouts", "mine", "net", "per_dollar", "per_slot")


def value(dd, gd, out, B):
    load(dd, gd, B)
    names = list(F.TYPES)
    d = dict(zip(names, everything([(n, F.TYPES[n], "design", "full", menu(F.TYPES[n])) for n in names])))
    pick = {n: (best(d[n], "per_dollar"), best(d[n], "per_slot")) for n in names}
    jobs = [(n, F.TYPES[n], p, e, sorted(set(pick[n]), key=str)) for n in names for p in PARTS for e, _ in EDGES if (p, e) != ("design", "full")]
    res = {(n, p, e): v for (n, _, p, e, _), v in zip(jobs, everything(jobs))}
    res.update({(n, "design", "full"): d[n] for n in names})
    table = []
    for n in names:
        i, (a, b) = F.INFO[n], pick[n]
        for e, _ in EDGES:
            for p in PARTS:
                x, y = res[n, p, e][a], res[n, p, e][b]
                r = dict(name=n, firm=i["firm"], plan=i["plan"], size=i["size"], part=p, edge=WORDS[e], target_a_trade="rule" if b[0] is None else b[0], left_after_payout=b[1],
                         left_when_money_counts=a[1], target_when_money_counts="rule" if a[0] is None else a[0])
                r.update({k: y[k] for k in SHOW})
                r["per_dollar"], r["ever_when_money_counts"], r["net_when_money_counts"] = x["per_dollar"], x["ever"], x["net"]
                table.append(r)
    with open(os.path.join(out, "accounts.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, table[0].keys())
        w.writeheader()
        w.writerows({k: round(v, 4) if isinstance(v, float) else v for k, v in r.items()} for r in table)
    json.dump({n: [list(a), list(b)] for n, (a, b) in pick.items()}, open(os.path.join(out, "picks.json"), "w"), indent=0)
    say(f"One account of every type, {B:,} histories a part (blocks of 20 real sessions), today's contract size, $1 a contract; what the trader may choose was picked on the design half")
    say("pass: evaluations passed; ever: a bought evaluation that ever pays; mine: paid to you per funded account; net: per bought evaluation after all fees; per $1: net / fees; "
        "slot day: net / session the place is used")
    T = {(r["name"], r["part"], r["edge"]): r for r in table}
    say(f"{'':58s}|{'confirmation half (Dec 2022 - Nov 2026)':^74s}|{'design half':^17s}|{'edge 1/4 gone':^17s}|{'half gone':^17s}")
    say(f"{'':58s}|{'pass':>6s} {'days':>5s} {'fees':>6s} {'ever':>6s} {'payouts':>7s} {'mine':>7s} {'net':>7s} {'per $1':>7s} {'slot day':>9s} |" + f"{'per $1':>7s} {'slot day':>9s}|" * 3)
    order = sorted(names, key=lambda n: -T[n, "confirmation", WORDS["full"]]["per_slot"])
    for n in order:
        r = T[n, "confirmation", WORDS["full"]]
        s = (f"{n:58s}|{100 * r['passed']:5.1f}% {r['eval_sessions']:5.1f} {r['fee']:6.0f} {100 * r['ever']:5.1f}% {r['payouts']:7.2f} {r['mine']:7,.0f} {r['net']:7,.0f} {r['per_dollar']:7.2f} "
             f"{r['per_slot']:9.2f} |")
        for q in (T[n, "design", WORDS["full"]], T[n, "confirmation", WORDS["c25"]], T[n, "confirmation", WORDS["c50"]]):
            s += f"{q['per_dollar']:7.2f} {q['per_slot']:9.2f}|"
        say(s)
    save(out, "accounts.txt")


# ------------------------------------------------------------------------------------------------ inside the business
STAGE = [A.TARGET, A.MLL, A.TRAIL, A.LOCK, A.DLL, A.HARD, A.MAXN, A.SHARE, A.CONS, A.PASSC, A.MIND, A.MQD, A.DAYS, A.DCAP, A.EFLAT]
RULE = (None, 0.0)                                              # the plan's own accounts: the rule's target a trade, payouts as soon as allowed
LUCID = dict(name="Lucid", habit="soon", levels=("Lucid | Flex | 25K", "Lucid | Flex | 50K", "Lucid | Flex | 150K"), picks=(RULE,) * 3, most=5, call=(1e18, 0))
TOPSTEP = dict(name="Topstep", habit="soon", levels=("Topstep | static (Labs) | 25K", "Topstep | monthly | 50K", "Topstep | monthly | 150K"), picks=(RULE,) * 3, most=5, call=(R.CALL, 14))
STAYS = (0.0, 3000.0, 5400.0)                                   # the cash that must stay after buying, by level
THIRD = (14 * 30.44, 15000.0)
OLD_ONES = ("Lucid", "Topstep")


class Rows:
    """the account rows of one business"""

    def __init__(self):
        self.rows, self.at, self.family = [], {}, {}

    def add(self, name, pick, keep, change=()):
        key = name, pick, keep, change
        if key not in self.at:
            T, T2 = rows(dict(F.TYPES[name], **dict(change)), pick)
            i = self.at[key] = len(self.rows)
            T[A.KEEP], T[A.FAM] = keep, self.family.setdefault(name, i)
            self.rows.append(T)
            if T2 is not None:                                  # the second stage: the same account with other evaluation rules
                X = T.copy()
                X[STAGE] = T2[STAGE]
                X[A.MONTHLY] *= T[A.FEE2]                       # some firms take no monthly fee any more in the second stage
                T[A.STAGE2] = i + 1
                self.rows.append(X)
        return self.at[key]


def sizes(plan):
    own = [n for n in F.TYPES if n.rsplit(" | ", 1)[0] == plan]
    return [n for n in own if F.INFO[n]["size"] <= 150] or own


def own_picks(levels):
    pk = J["picks"]
    return pk[levels[0]][0], pk[levels[1]][1], pk[levels[2]][1]


def soon(picks, levels):
    return tuple((a, F.TYPES[n].get("keepc", 0.0)) for (a, _), n in zip(picks, levels))


def ladder(plan, first=None, change=(), call=(1e18, 0), reserve=None, habit="own"):
    """a plan's own ladder: its best starting size per $1 on the design half, then about 50K, then about 150K (never down). reserve: the cash that must stay after buying: None = the
    plan's by step (the first accounts none), "size" = the plan's by the account's size, a number = that much for every account. habit: "own" = the payout choice that was best for one
    account on the design half; "soon" = paid as soon as the firm allows, as in the plan at Lucid and Topstep"""
    own, size = sizes(plan), lambda n: F.INFO[n]["size"]                                                         # noqa: E731
    first = first or max(own, key=lambda n: J["value"][n, "per_dollar"])
    near = lambda want, least: min((n for n in own if size(n) >= least), key=lambda n: (abs(size(n) - want), size(n)))     # noqa: E731
    mid = near(50, size(first))
    top = near(150, size(mid))
    picks = own_picks((first, mid, top))
    if habit == "soon":
        picks = soon(picks, (first, mid, top))
    return dict(name=plan, habit=habit, levels=(first, mid, top), picks=picks, most=min(5, F.INFO[first]["most"]), call=(call[0], 14) if F.TYPES[first].get("total") else call, change=change,
                stays=STAYS if reserve is None else (reserve,) * 3 if reserve != "size" else tuple(0.0 if size(n) < 50 else STAYS[1] if size(n) < 100 else STAYS[2] for n in (first, mid, top)))


def setup(firms, start="Lucid", join=THIRD, limit=1000.0, tax=0.30):
    """the $1,000 plan with these firms: [who your own money buys, who comes second, who joins as the third]; the funded Lucid 25K of today is there from the first day (start)"""
    X, n = Rows(), len(firms)
    LV, FP = np.zeros((4, 3, 2), np.int64), np.array([(M.NEVER, -1e18, 5, 5, 10, 1e18, 0)] * 4, float)
    LV[:, :, 1] = -1
    for f, z in enumerate(firms):
        LV[f, :, 0] = [X.add(a, b, c, z.get("change", ())) for a, b, c in zip(z["levels"], z["picks"], z.get("stays", STAYS))]
        FP[f] = [*((0, 0) if f == 0 else (-1, -1e18) if f == 1 else join), z["most"], 5, z["most"] + 5, *z["call"]]
    if n > 1:
        ST = [(0, 0, 1, 1, 0, 5, 3000.0, 4, 0, -1, 0), (1, 0, 1, 0, 1, 5, 3000.0, 5, 0, -1, 0), (0, 1, 2, 1, 1, 5, 5400.0, 6, 0, -1, 0), (1, 1, 2, 0, 2, 5, 5400.0, 7, 1, -1, 0),
              (2, 0, 1, 2, 0, 5, 3000.0, 8, 0, 1, 1), (2, 1, 2, 2, 1, 5, 5400.0, 9, 0, 1, 2)]
    else:                                                       # one firm alone: up when five accounts are open and the cash is there
        ST = [(0, 0, 1, 0, 0, 5, 3000.0, 4, 0, -1, 0), (0, 1, 2, 0, 1, 5, 5400.0, 6, 1, -1, 0)]
        FP[0, 3] = FP[0, 4]
    p = M.base_prm()
    p[[0, 1, 2, 5, 8, 9, 14]] = tax, 7, 0.0, 1.0 if start else 0.0, limit, 5, 1.0
    if start:
        f = [z["name"] for z in firms].index(start)
        p[11], p[12] = f, LV[f, 0, 0] + 1
    return np.array(X.rows), LV, np.array(ST, float), FP, p


def _business(a):
    """as r60_scale._pocket: final money less own money, broke, month of the first payout, after 12 months, own money by month (36); then gross payouts, fees, month the third
    firm joins, funded accounts at most"""
    edge, H, (T, LV, ST, FP, p), lo, hi = a
    X, run = J[edge], J["run" if not p[10] else "refuses" if p[10] == 1 else "later"]
    out, sp = np.empty((hi - lo, 44)), np.zeros(R.N36)
    for i, rec in enumerate(J[H][lo:hi]):
        when, k0, k1 = np.full(16, -1.0), 0, R.N36
        if H == "real":                                         # a real start: the sessions as they came from that day on
            k0, rec = rec, J["every session"]
            k1 = min(len(rec), int(np.searchsorted(X.day, X.day[k0] + 36 * 30.44)))
        r, tab, _ = run(X.tup(), T, rec, X.day, X.mon, k0, k1, LV, ST, FP, p, X.slip, X.comm, M.MONTH_DAYS, sp, when)
        t = tab[:, 0] - tab[:, 1]
        out[i] = np.r_[t[35], r[6] > 0, r[8] / 30.44 if r[8] >= 0 else np.nan, t[11], tab[:, 1], r[2], r[3], when[12] / 30.44 if when[12] >= 0 else np.nan, r[11]]
    return out


def businesses(jobs, step=250):
    """[(edge, histories, setup)] -> one array each, in one pool"""
    todo = [(j, (e, h, x, a, min(a + step, len(J[h])))) for j, (e, h, x) in enumerate(jobs) for a in range(0, len(J[h]), step)]
    with get_context("fork").Pool(4) as p:
        res = p.map(_business, [t for _, t in todo], chunksize=1)
    out = [[] for _ in jobs]
    for (j, _), r in zip(todo, res):
        out[j].append(r)
    return [np.concatenate(r) for r in out]


def prepare(dd, gd, out, B, edges=EDGES, hist=("design", "confirmation"), order=0):
    """the data, the histories of 36 months, the design half's values and choices, and the compiled business"""
    per, _ = R.edge_per(dd)
    for k, c in edges:
        J[k] = A.Data(G.load(dd, gd, cut=c, per=per), order=order)
    D = J["full"].D
    for h in hist:
        J[h] = R.hist(D, h, B, R.N36, 603 if h in PARTS else 604)
    J["real"], J["every session"] = G.starts(D), np.arange(D.K)
    J["picks"] = {n: tuple(tuple(x) for x in v) for n, v in json.load(open(os.path.join(out, "picks.json"))).items()}
    J["value"], J["table"] = {}, {}
    for r in csv.DictReader(open(os.path.join(out, "accounts.csv"))):
        J["table"][r["name"], r["part"], r["edge"]] = r
        if r["part"] == "design" and r["edge"] == WORDS["full"]:
            for k in ("per_dollar", "per_slot"):
                J["value"][r["name"], k] = float(r[k])
    J["run"] = A.plan_functions()
    X = J["full"]
    x = setup([LUCID, TOPSTEP])
    J["run"](X.tup(), x[0], J[hist[0]][0], X.day, X.mon, 0, 40, *x[1:], X.slip, X.comm, M.MONTH_DAYS, np.zeros(R.N36), np.full(16, -1.0))      # compiled before the fork
    return D


# ------------------------------------------------------------------------------------------------ the plan tests (the addendum of the rules)
FIVE, CALLED, TWO = (("npay", 5.0),), (40000.0, 14), ("full", "c25")
ABOVE = THIRD[1]                                                # A3: the third firm is paid only from money above the $15,000 that it needs to join
firm = lambda plan: plan.split(" | ")[0]                                                                                 # noqa: E731
third = lambda l: setup([LUCID, TOPSTEP, l])                                                                             # noqa: E731
first = lambda l: setup([l, TOPSTEP, dict(LUCID, stays=(ABOVE,) * 3)])                                                   # noqa: E731
alone = lambda l: setup([l], start=None)                                                                                 # noqa: E731


def plans():
    """every plan of the other firms; without the one that takes a monthly fee for funded accounts, which the business does not know"""
    return sorted({n.rsplit(" | ", 1)[0] for n, k in F.TYPES.items() if F.INFO[n]["firm"] not in OLD_ONES and not k.get("fmonthly")})


def affordable(n, limit=1000.0):
    """your own money can buy it and pay its activation fee"""
    r = F.make(F.TYPES[n])[0]
    return r[A.PRICE] + r[A.MONTHLY] + r[A.ACT] <= limit


def open_end(plan):
    """its firm states no limit to the payouts of an account"""
    k = F.TYPES[sizes(plan)[0]]
    return min(k.get(x, A.NONE) for x in ("npay", "life", "total")) >= A.NONE and k.get("mode") != 9


def leaders(score, n=8):
    """the n plans with the highest score, then the best plan of further firms until there are n firms"""
    order = sorted(score, key=lambda p: -score[p])
    top = order[:n]
    for p in order[n:]:
        if len({firm(q) for q in top}) < n and firm(p) not in {firm(q) for q in top}:
            top.append(p)
    return top


def run_all(jobs):
    """{key: (edge, histories, setup)} -> {key: array}; the same setup is run once"""
    name = {k: (e, h, id(x)) for k, (e, h, x) in jobs.items()}
    once = {name[k]: jobs[k] for k in jobs}
    z = dict(zip(once, businesses(list(once.values()))))
    return {k: z[name[k]] for k in jobs}


def habits(plan, first=None):
    """the payout habits a plan is run with (one, when both are the same)"""
    return ("own", "soon") if ladder(plan, first)["picks"] != ladder(plan, first, habit="soon")["picks"] else ("own",)


def note(plan, test, reading, part, edge, l, z, z0=None):
    f = T3.figures(z)
    r = dict(test=test, plan=plan, start=l["levels"][0], habit=l["habit"], reading=reading, part=part, edge=WORDS[edge])
    r.update({k: round(v, 4) for k, v in f.items()})
    r.update(gross=round(float(z[:, 40].mean())), fees=round(float(z[:, 41].mean())), third_joins_month=round(float(np.nanmedian(z[:, 42])), 1) if (~np.isnan(z[:, 42])).any() else "",
             most_funded=float(np.median(z[:, 43])))
    if z0 is not None:
        g = T3.figures(z0)
        r.update(against=round(g["average"]), more_pct=round(100 * (f["average"] / g["average"] - 1), 1), loss_points=round(100 * (f["loses"] - g["loses"]), 1),
                 better="yes" if T3.better(z, z0) else "no")
    return r


def write(out, name, table):
    keys = list(dict.fromkeys(k for r in table for k in r))
    with open(os.path.join(out, name), "w", newline="") as f:
        w = csv.DictWriter(f, keys)
        w.writeheader()
        w.writerows(table)


def settings(plan):
    """the readings a plan must be better in, then what is only shown"""
    must = [("as stated", dict())] + ([("5 payouts an account", dict(change=FIVE))] if open_end(plan) else [])
    return must, ([("called up at $40,000", dict(call=CALLED))] if open_end(plan) else [])


def words(l, name="as stated", e="full"):
    s = f"{l['levels'][0]}{', paid soon' if l['habit'] == 'soon' else ''}{'' if name == 'as stated' else ', ' + name.split(' an ')[0]}{'' if e == 'full' else ', 1/4 gone'}"
    return f"{s[:71]:72s}"


HEAD = f"{'':72s}{T3.HEAD[52:]}"


def judged(test, who, make, base, out, what):
    """the better rule at both edges and in every reading that counts, on the design histories; who qualifies goes on to the confirmation histories. who: [(plan, its first purchase
    or None, payout habit)]; make(ladder) -> the setup that is tested; base(who, settings) -> the setups it must beat (all of them)"""
    table, ok = [], dict.fromkeys(who, True)
    lad = lambda w, how: ladder(w[0], w[1], habit=w[2], **how)                                                           # noqa: E731
    for part in PARTS:
        now = [w for w in who if ok[w]]
        say(f"\n{part} histories: {len({w[0] for w in now})} of {len({w[0] for w in who})} plans")
        if not now:
            break
        jobs, seen = {}, {}
        for w in now:
            for must, reads in zip((True, False), settings(w[0])):
                for name, how in reads:
                    key = w[0], w[1], name                      # what a plan must beat is the same for both of its habits
                    if key not in seen:
                        seen[key] = base(w, how)
                    for e in TWO:
                        jobs[w, name, must, e, -1] = (e, part, make(lad(w, how)))
                        for i, b in enumerate(seen[key]):
                            jobs[w, name, must, e, i] = (e, part, b)
        z = run_all(jobs)
        say(HEAD)
        for (w, name, must, e, i), a in z.items():
            if i >= 0:
                continue
            how = dict(settings(w[0])[0] + settings(w[0])[1])[name]
            against = [z[w, name, must, e, j] for j in range(len(seen[w[0], w[1], name]))]
            good = all(T3.better(a, b) for b in against)
            worst = max(against, key=lambda b: b[:, 0].mean())
            l = lad(w, how)
            table.append(dict(note(w[0], test, name, part, e, l, a, worst), counts="yes" if must else "no", better="yes" if good else "no"))
            if must and not good:
                ok[w] = False
            say(T3.row(words(l, name, e), a, worst).replace("better", "better" if good else "-"))
        good = [words(lad(w, {})).strip() for w in who if ok[w]]
        say(f"{part}: better in every reading that counts and at both edges: " + ("; ".join(good) if good else "none"))
    write(out, f"{what}.csv", table)
    return [w for w in who if ok[w]]


def head(B):
    say(f"Your $1,000 plan, 36 months, {B:,} histories a part, after 30% tax, own money subtracted. better = the average not lower, the loss share at most 0.5 points higher, and an average 3% "
        "higher or a loss share 2 points lower. Every plan with two payout habits: its best choice for one account, and paid as soon as the firm allows (paid soon)")


def plan_reserve(dd, gd, out, B):
    """A2: the third firm keeps the plan's reserves by account size"""
    plan_third(dd, gd, out, B, "size")


def plan_above(dd, gd, out, B):
    """A3: the third firm is paid only from money above $15,000"""
    plan_third(dd, gd, out, B, ABOVE)


def plan_third(dd, gd, out, B, reserve=None):
    prepare(dd, gd, out, B, EDGES[:2])
    head(B)
    big = {p: max(sizes(p), key=lambda n: F.INFO[n]["size"]) for p in plans()}
    who = leaders({p: J["value"][n, "per_slot"] for p, n in big.items()})
    say("A, a third firm from month 14 on with $15,000; candidates by the design half's money per slot day at the largest size: " + "; ".join(who))
    b = setup([LUCID, TOPSTEP])
    name, what = {None: ("plan_third", "third firm"), "size": ("plan_reserve", "third firm, reserves by size"), ABOVE: ("plan_above", "third firm, from money above $15,000")}[reserve]
    say(dict(plan_third="A: its first accounts are bought without a reserve", plan_reserve="A2: with the plan's own reserves by account size from its first purchase on (50K $3,000, larger $5,400)",
             plan_above="A3: an account there is bought only when $15,000 stays in the business")[name])
    make = lambda l: third(dict(l, stays=ladder(l["name"], l["levels"][0], reserve=reserve)["stays"]))                   # noqa: E731
    good = judged(what, [(p, None, h) for p in who for h in habits(p)], make, lambda w, how: [b], out, name)
    if good:
        real(good, make, [b], "third")
    save(out, f"{name}.txt")


def real(who, make, base, what):
    """the 205 real starts, for information"""
    say(f"\nthe 205 real starts (Dec 2019 - Nov 2023), {what}, for information")
    z = run_all({**{i: ("full", "real", b) for i, b in enumerate(base)}, **{w: ("full", "real", make(ladder(w[0], w[1], habit=w[2]))) for w in who}})
    say(HEAD)
    for k, a in z.items():
        assert not np.isnan(a[:, 0]).any()
        say(T3.row(f"{'compared with':72s}" if isinstance(k, int) else words(ladder(k[0], k[1], habit=k[2])), a, None if isinstance(k, int) else z[0]))


def behind(p, how={}, start=None):
    """Lucid first and that firm third, with each of its payout habits"""
    return [third(ladder(p, start, reserve=ABOVE, habit=h, **how)) for h in habits(p, start)]


def plan_first(dd, gd, out, B):
    prepare(dd, gd, out, B, EDGES[:2])
    head(B)
    who = leaders({p: J["value"][ladder(p)["levels"][0], "per_dollar"] for p in plans()})
    say("B, your own money buys another firm's starting account, Topstep second, Lucid third; against Lucid first and that firm third; candidates by the design half's money per $1: " + "; ".join(who))
    judged("another firm first", [(p, None, h) for p in who for h in habits(p)], first, lambda w, how: behind(w[0], how), out, "plan_first")
    save(out, "plan_first.txt")


def plan_sizes(dd, gd, out, B):
    """B2: every size of every plan as the first purchase"""
    prepare(dd, gd, out, B, EDGES[:2])
    head(B)
    who = [(p, n, h) for p in plans() for n in filter(affordable, sizes(p)) for h in habits(p, n)]
    z = run_all({w: ("full", "design", first(ladder(w[0], w[1], habit=w[2]))) for w in who})
    y = run_all({(p, i): ("full", "design", b) for p in plans() for i, b in enumerate(behind(p))})
    against = {p: [a for (q, _), a in y.items() if q == p] for p in plans()}
    worst = {p: max(against[p], key=lambda a: a[:, 0].mean()) for p in plans()}
    write(out, "plan_sizes.csv", [dict(note(w[0], "first, every size", "as stated", "design", "full", ladder(w[0], w[1], habit=w[2]), a, worst[w[0]]),
                                       better="yes" if all(T3.better(a, b) for b in against[w[0]]) else "no") for w, a in z.items()])
    say(f"B2, every size of every plan as the first purchase ({len({w[1] for w in who})} sizes of {len(plans())} plans, {len(who)} setups), design histories, the full edge: the best average of every plan, against "
        "Lucid first and that firm third")
    say(HEAD)
    top = {p: max((w for w in who if w[0] == p), key=lambda w: z[w][:, 0].mean()) for p in plans()}
    for p in sorted(top, key=lambda p: -z[top[p]][:, 0].mean()):
        say(T3.row(words(ladder(p, top[p][1], habit=top[p][2])), z[top[p]], worst[p]))
    good = [w for w in who if all(T3.better(z[w], b) for b in against[w[0]])]
    say(f"\nbetter with the full edge: {len(good)} setups of {len({w[0] for w in good})} plans; these are judged at both edges, also against Lucid first and that firm third with the same first size")
    good = judged("first, every size", good, first, lambda w, how: behind(w[0], how) + (behind(w[0], how, w[1]) if w[1] != ladder(w[0])["levels"][0] else []), out, "plan_first_sizes")
    if good:
        real(good, first, [setup([LUCID, TOPSTEP])], "first")
    save(out, "plan_sizes.txt")


def shown(z, plan, reading, sorts):
    """the habit with the higher average on the design half"""
    return max(sorts, key=lambda h: z[plan, "design", reading, h][:, 0].mean())


def plan_alone(dd, gd, out, B):
    """C: every firm alone, with every size as its first purchase. Of every firm two starts are picked on the design half: the safest (of those that end with a loss at most 0.5 points more
    often than Lucid's 25K the one with the highest average; if there is none, the one that ends with a loss least often) and the one with the highest average"""
    prepare(dd, gd, out, B, EDGES[:1])
    head(B)
    who = {}
    for p in [*plans(), "Lucid | Flex", "Topstep | static (Labs)", "Topstep | monthly"]:
        for n in filter(affordable, sizes(p)):
            for h in habits(p, n):
                for r, c in (("as stated", ()), ("5 payouts", FIVE)):
                    if r == "as stated" or (open_end(p) and firm(p) not in OLD_ONES):
                        who[p, n, h, r] = ladder(p, n, habit=h, change=c)
    for l in (LUCID, TOPSTEP):                                  # the plan's own two as they are in the plan
        n = l["levels"][0]
        for h in ("own", "soon"):
            who.pop((n.rsplit(" | ", 1)[0], n, h, "as stated"), None)
        who[n.rsplit(" | ", 1)[0], n, "soon", "as stated"] = l
        who[n.rsplit(" | ", 1)[0], n, "own", "as stated"] = dict(l, habit="own", picks=own_picks(l["levels"]))
    z = run_all({(k, part): ("full", part, alone(l)) for k, l in who.items() for part in PARTS})
    av, lo = lambda k, part="design": z[k, part][:, 0].mean(), lambda k, part="design": (z[k, part][:, 0] < 0).mean()     # noqa: E731
    limit, pick = lo(("Lucid | Flex", LUCID["levels"][0], "soon", "as stated")) + 0.005, {}
    for g in dict.fromkeys(firm(k[0]) for k in who):
        S = [k for k in who if firm(k[0]) == g and k[3] == "as stated"]
        ok = [k for k in S if lo(k) <= limit]
        pick[g] = max(ok, key=av) if ok else min(S, key=lambda k: (lo(k), -av(k))), max(S, key=av)
    word = lambda k: " and ".join(w for w, x in zip(("safest", "highest average"), pick[firm(k[0])]) if x[:3] == k[:3])     # noqa: E731
    write(out, "plan_alone.csv", [dict(note(k[0], "alone", k[3], part, "full", who[k], a), pick=word(k)) for (k, part), a in z.items()])
    say("C, every firm alone: your $1,000 buys there, nothing is funded at the start; the confirmation histories. Every size and both payout habits were run; two starts of every firm are shown, picked on the design half: "
        "the safest, and the one with the highest average")
    for i, w in enumerate(("the safest start of every firm, by the share of losses", "the start with the highest average of every firm, by average")):
        say(f"\n{w}\n{HEAD}")
        for g, x in sorted(pick.items(), key=lambda q: lo(q[1][0], "confirmation") if i == 0 else -av(q[1][1], "confirmation")):
            for k in (x[i], (*x[i][:3], "5 payouts")):
                if k in who:
                    say(T3.row(words(who[k], k[3]), z[k, "confirmation"]) + f" | design half {av(k):9,.0f}, loss {100 * lo(k):4.1f}%")
    save(out, "plan_alone.txt")


def plan_every(dd, gd, out, B):
    """A4: every plan as the third firm, paid from money above $15,000; both halves with the full edge for information, then the judged test"""
    prepare(dd, gd, out, B, EDGES[:2])
    head(B)
    make = lambda l: third(dict(l, stays=(ABOVE,) * 3))                                                                  # noqa: E731
    b = setup([LUCID, TOPSTEP])
    who = [(p, None, h) for p in plans() for h in habits(p)]
    z = run_all({**{(w[0], part, "as stated", w[2]): ("full", part, make(ladder(w[0], habit=w[2]))) for w in who for part in PARTS}, **{part: ("full", part, b) for part in PARTS}})
    best_ = {p: shown(z, p, "as stated", habits(p)) for p in plans()}
    write(out, "plan_every.csv", [dict(note(k[0], "every", "as stated", k[1], "full", ladder(k[0], habit=k[3]), a, z[k[1]]), shown="yes" if k[3] == best_[k[0]] else "no") for k, a in z.items() if isinstance(k, tuple)])
    say("every plan as the third firm of the plan, paid from money above $15,000: the confirmation histories with the full edge, by average (for information)")
    say(HEAD)
    say(T3.row(f"{'the plan as it is':72s}", z["confirmation"]))
    for p in sorted(best_, key=lambda p: -z[p, "confirmation", "as stated", best_[p]][:, 0].mean()):
        a, d = z[p, "confirmation", "as stated", best_[p]], z[p, "design", "as stated", best_[p]]
        say(T3.row(words(ladder(p, habit=best_[p])), a, z["confirmation"]) + f" | design half {d[:, 0].mean():9,.0f}, loss {100 * (d[:, 0] < 0).mean():4.1f}%")
    good = [w for w in who if T3.better(z[w[0], "design", "as stated", w[2]], z["design"])]
    say(f"\nA4: better with the full edge on the design histories: {len(good)} setups of {len({w[0] for w in good})} plans (of {len(plans())}); these are judged")
    good = judged("every plan third", good, make, lambda w, how: [b], out, "plan_every_judged")
    if good:
        real(good, make, [b], "third")
    save(out, "plan_every.txt")


def plan_safer(dd, gd, out, B):
    """for information: the first purchases that end with a loss at least 2 points less often than Lucid first (B2's design histories), on both halves and at both edges"""
    prepare(dd, gd, out, B, EDGES[:2])
    head(B)
    who = [(r["plan"], r["start"], r["habit"]) for r in csv.DictReader(open(os.path.join(out, "plan_sizes.csv"))) if float(r["loss_points"]) <= -2.0 and affordable(r["start"])]
    now, jobs = setup([LUCID, TOPSTEP]), {}
    for part in PARTS:
        for e in TWO:
            jobs[None, "now", part, e] = (e, part, now)
            for w in who:
                jobs[w, "first", part, e] = (e, part, first(ladder(w[0], w[1], habit=w[2])))
                for i, x in enumerate(behind(w[0])):
                    jobs[w, i, part, e] = (e, part, x)
    z = run_all(jobs)
    worst = lambda w, part, e: max((a for k, a in z.items() if k[0] == w and k[1] != "first" and k[2:] == (part, e)), key=lambda a: a[:, 0].mean())      # noqa: E731
    write(out, "plan_safer.csv", [note(k[0][0], "first, fewer losses", "as stated", k[2], k[3], ladder(k[0][0], k[0][1], habit=k[0][2]), a, worst(k[0], k[2], k[3])) for k, a in z.items() if k[1] == "first"])
    say("The first purchases with fewer losses than Lucid first and that firm third (compared with exactly that); below them the plan as it is")
    for part in PARTS:
        for e in TWO:
            say(f"\n{part} histories, {WORDS[e]}\n{HEAD}")
            say(T3.row(f"{'the plan as it is':72s}", z[None, "now", part, e]))
            for w in who:
                say(T3.row(words(ladder(w[0], w[1], habit=w[2])), z[w, "first", part, e], worst(w, part, e)))
    save(out, "plan_safer.txt")


def plan_copy(dd, gd, out, B):
    """a test of the test: an exact copy of Lucid Flex as if it were another firm must tie with Lucid; and Boxcar's Flex, almost a copy at a lower price, with four payouts as in the plan at Lucid and with five"""
    prepare(dd, gd, out, B, EDGES[:2])
    head(B)
    for base, plan in (("Lucid | Flex", "Copy of Lucid | Flex, 4 payouts"), ("Lucid | Flex, all 5 payouts", "Copy of Lucid | Flex, 5 payouts")):
        for s in F.K4:
            a, b = f"{base} | {s}K", f"{plan} | {s}K"
            F.TYPES[b], F.INFO[b], J["picks"][b] = dict(F.TYPES[a]), dict(F.INFO[a], firm="Copy of Lucid", plan=plan.split(" | ")[1]), J["picks"][a]
            for k in ("per_dollar", "per_slot"):
                J["value"][b, k] = J["value"][a, k]
    four, jobs = (("npay", 4.0),), {}
    todo = [("Copy of Lucid | Flex, 4 payouts", (), ""), ("Copy of Lucid | Flex, 5 payouts", (), ""), ("Boxcar | Flex 40%", four, ", 4 payouts"), ("Boxcar | Flex 40%", (), ", 5 payouts")]
    five = dict(LUCID, levels=("Lucid | Flex, all 5 payouts | 25K", "Lucid | Flex, all 5 payouts | 50K", "Lucid | Flex, all 5 payouts | 150K"))
    for part in PARTS:
        for e in TWO:
            jobs["the plan as it is", part, e] = (e, part, setup([LUCID, TOPSTEP]))
            jobs["the plan, all 5 payouts at Lucid", part, e] = (e, part, setup([five, TOPSTEP], start="Lucid"))
            for plan, change, more in todo:
                for h in ("own", "soon"):
                    l = ladder(plan, f"{plan} | 25K", habit=h, change=change)
                    jobs[f"first {plan} 25K{more}, {h}", part, e] = (e, part, first(l))
                    jobs[f"Lucid first, third {plan} 25K{more}, {h}", part, e] = (e, part, third(dict(l, stays=(ABOVE,) * 3)))
                    if h == "soon":
                        jobs[f"without Lucid: {plan} 25K{more}", part, e] = (e, part, setup([l, TOPSTEP], start=None))
            jobs["without a funded account at the start: Lucid", part, e] = (e, part, setup([LUCID, TOPSTEP], start=None))
    z = run_all(jobs)
    rows_ = []
    for part in PARTS:
        for e in TWO:
            say(f"\n{part} histories, {WORDS[e]}\n{HEAD}")
            for (n, q, g), a in z.items():
                if (q, g) == (part, e):
                    say(T3.row(f"{n[:71]:72s}", a, z["the plan as it is", part, e]))
                    rows_.append(dict(setup=n, part=part, edge=WORDS[e], **{k: round(v, 4) for k, v in T3.figures(a).items()}))
    write(out, "plan_copy.csv", rows_)
    save(out, "plan_copy.txt")


def refusing(l):
    """l first; it refuses its first payout and closes everything there; from the next day on Lucid is the first firm, as in the plan, with what is left of your own money"""
    f = [l, TOPSTEP, dict(LUCID, stays=(ABOVE,) * 3), dict(LUCID)]
    x = setup(f)
    x[3][3, 0], x[4][10] = M.NEVER, 1
    return x


def switching(l, session):
    """Lucid first, as in the plan, and from that session on l; the accounts that are open at Lucid then go on there"""
    x = setup([dict(LUCID), TOPSTEP, dict(LUCID, stays=(ABOVE,) * 3), l])
    x[3][3, 0], x[4][10] = M.NEVER, session
    return x


def plan_later(dd, gd, out, B):
    """for information: what it costs to buy at Lucid first and to switch to Boxcar's Flex 25K after two, four or six months"""
    prepare(dd, gd, out, B, EDGES[:2])
    J["later"] = A.plan_functions(later=True)
    head(B)
    box = ladder("Boxcar | Flex 40%", "Boxcar | Flex 40% | 25K", habit="soon")
    now = "Lucid first, as now"
    sets = {now: setup([LUCID, TOPSTEP]), "Boxcar from the first day": first(box)}
    sets.update({f"Lucid first, Boxcar from session {n + 1} on ({m} months)": switching(box, n) for n, m in ((45, "two"), (90, "four"), (130, "six"))})
    X, x = J["full"], list(sets.values())[-1]
    J["later"](X.tup(), x[0], J["design"][0], X.day, X.mon, 0, 200, *x[1:], X.slip, X.comm, M.MONTH_DAYS, np.zeros(R.N36), np.full(16, -1.0))      # compiled before the fork
    z = run_all({(n, part, e): (e, part, x) for n, x in sets.items() for part in PARTS for e in TWO})
    rows_ = []
    for part in PARTS:
        for e in TWO:
            say(f"\n{part} histories, {WORDS[e]}\n{HEAD}")
            for n in sets:
                a = z[n, part, e]
                say(T3.row(f"{n:72s}", a, z[now, part, e]))
                rows_.append(dict(setup=n, part=part, edge=WORDS[e], **{k: round(v, 4) for k, v in T3.figures(a).items()}))
    write(out, "plan_later.csv", rows_)
    save(out, "plan_later.txt")


def plan_whatif(dd, gd, out, B):
    """for information: Boxcar's Flex 25K as the first purchase at other prices, with fewer payouts an account, if the firm calls up early, and if it refuses to pay; Lucid's at other prices"""
    prepare(dd, gd, out, B, EDGES[:2])
    J["refuses"] = A.plan_functions(refuses=True)
    head(B)

    def at(plan, price):
        """the plan with every size's price moved so that its 25K costs that much"""
        name, x = f"{plan} at ${price:.2f}", price / F.TYPES[f"{plan} | 25K"]["price"]
        for s in F.K4:
            a, b = f"{plan} | {s}K", f"{name} | {s}K"
            F.TYPES[b], F.INFO[b], J["picks"][b] = dict(F.TYPES[a], price=F.TYPES[a]["price"] * x), F.INFO[a], J["picks"][a]
            for k in ("per_dollar", "per_slot"):
                J["value"][b, k] = J["value"][a, k]
        return name

    def lucid(price):
        n = at("Lucid | Flex", price)
        return setup([dict(LUCID, levels=tuple(f"{n} | {s}K" for s in (25, 50, 150))), TOPSTEP])

    box = lambda price, change=(), call=(1e18, 0): first(ladder(at("Boxcar | Flex 40%", price), f"{at('Boxcar | Flex 40%', price)} | 25K", habit="soon", change=change, call=call))        # noqa: E731
    sets = {"the plan as it is (Lucid at $50.30)": setup([LUCID, TOPSTEP])}
    sets.update({f"the plan with Lucid at ${x:.2f}": lucid(x) for x in (40.0, 45.0, 47.65, 55.0, 60.0, 72.0)})
    sets.update({f"Boxcar first at ${x:.2f}": box(x) for x in (45.0, 50.3, 55.0, 60.0, 76.0)})
    sets.update({f"Boxcar first at $45.00, {n} payout{'s' if n > 1 else ''} an account": box(45.0, (("npay", float(n)),)) for n in (4, 3, 2, 1)})
    sets.update({f"Boxcar first at $45.00, moved to live at ${x:,.0f} of payouts": box(45.0, call=(x, 14)) for x in (10000.0, 5000.0, 2500.0)})
    n = at("Boxcar | Flex 40%", 45.0)
    no = "Boxcar first at $45.00, its first payout is refused, then Lucid"
    sets[no] = refusing(ladder(n, f"{n} | 25K", habit="soon"))
    sets["Boxcar first at $45.00, it never pays and you go on there"] = box(45.0, (("split", 0.0),))
    half = "every second purchase at Boxcar, and it never pays"      # ten at Lucid, one every 14 sessions until a payout comes; the 11 at Boxcar are lost
    sets[half] = setup([LUCID, TOPSTEP], limit=505.0)
    sets[half][4][[1, 13]] = 14, 7
    X = J["full"]
    J["refuses"](X.tup(), sets[no][0], J["design"][0], X.day, X.mon, 0, 40, *sets[no][1:], X.slip, X.comm, M.MONTH_DAYS, np.zeros(R.N36), np.full(16, -1.0))      # compiled before the fork
    z = run_all({(n, part, e): (e, part, x) for n, x in sets.items() for part in PARTS for e in TWO})
    for part in PARTS:
        for e in TWO:
            z[half, part, e][:, 0] -= 11 * 45.0
    rows_, now = [], "the plan as it is (Lucid at $50.30)"
    for part in PARTS:
        for e in TWO:
            say(f"\n{part} histories, {WORDS[e]}\n{HEAD}")
            for n in sets:
                a = z[n, part, e]
                say(T3.row(f"{n[:71]:72s}", a, z[now, part, e]))
                rows_.append(dict(setup=n, part=part, edge=WORDS[e], **{k: round(v, 4) for k, v in T3.figures(a).items()}))
    for part in PARTS:
        w = np.full((B, 16), -1.0)
        for i, rec in enumerate(J[part]):
            J["refuses"](X.tup(), sets[no][0], rec, X.day, X.mon, 0, R.N36, *sets[no][1:], X.slip, X.comm, M.MONTH_DAYS, np.zeros(R.N36), w[i])
        hit = w[:, 14] >= 0
        say(f"\n{part}: a first payout is asked for, and refused, in {100 * hit.mean():.1f}% of the histories, typically after {np.median(w[hit, 14]) / 30.44:.1f} months and ${np.median(w[hit, 15]):,.0f} of your own money")
    write(out, "plan_whatif.csv", rows_)
    save(out, "plan_whatif.txt")


# ------------------------------------------------------------------------------------------------ the other readings
def unclear(dd, gd, out, B):
    """one account: list prices, the other reading of what is unclear, and the worst price of a bar first for floors that follow the open profit"""
    load(dd, gd, B, EDGES[:1])
    pk = {n: tuple(tuple(x) for x in v) for n, v in json.load(open(os.path.join(out, "picks.json"))).items()}
    alt = F.alternatives()
    both = lambda n, k: [p for p in dict.fromkeys(pk[n]) if p in menu(k)] or [p for p in menu(k) if p[1] in {q[1] for q in pk[n]}] or menu(k)[:1]        # noqa: E731
    jobs = [(n, k, "confirmation", "full", both(own, k)) for n, (own, _, k) in alt.items()] + [(n, F.TYPES[n], "confirmation", "full", both(n, F.TYPES[n])) for n in {v[0] for v in alt.values()}]
    res = {j[0]: v for j, v in zip(jobs, everything(jobs))}
    swing = [n for n, k in F.TYPES.items() if k.get("intra") or k.get("fintra")]
    before = dict(zip(swing, everything([(n, F.TYPES[n], "confirmation", "full", both(n, F.TYPES[n])) for n in swing])))
    load(dd, gd, B, EDGES[:1], order=1)
    after = dict(zip(swing, everything([(n, F.TYPES[n], "confirmation", "full", both(n, F.TYPES[n])) for n in swing])))
    table = []
    top = lambda v, k: max(x[k] for x in v.values())                                                                     # noqa: E731
    for n, (own, what, _) in alt.items():
        table.append(dict(name=own, reading=what, **{f"{k}{w}": round(top(v, k), 2) for w, v in (("_main", res[own]), ("", res[n])) for k in ("per_dollar", "per_slot", "ever", "mine")}))
    for n in swing:
        table.append(dict(name=n, reading="the bar's worst price first", **{f"{k}{w}": round(top(v, k), 2) for w, v in (("_main", before[n]), ("", after[n])) for k in ("per_dollar", "per_slot", "ever", "mine")}))
    write(out, "readings.csv", table)
    say(f"One account, confirmation half, {B:,} histories, the full edge: another reading of a rule or another price against the one in the main table")
    say(f"{'':96s}{'per $1':>18s} {'per slot day':>18s}")
    for r in table:
        say(f"{r['name'] + ': ' + r['reading']:96s}{r['per_dollar_main']:8.2f} ->{r['per_dollar']:7.2f} {r['per_slot_main']:8.2f} ->{r['per_slot']:7.2f}")
    save(out, "readings.txt")


if __name__ == "__main__":
    assert E.OD_K == 0.05
    os.makedirs(sys.argv[4], exist_ok=True)
    B = int(sys.argv[5]) if len(sys.argv) > 5 else 6000 if sys.argv[1] in ("value", "unclear") else 2000
    dict(value=value, unclear=unclear, third=plan_third, reserve=plan_reserve, above=plan_above, first=plan_first, sizes=plan_sizes, alone=plan_alone, every=plan_every, safer=plan_safer, copy=plan_copy, whatif=plan_whatif, later=plan_later)[sys.argv[1]](*sys.argv[2:5], B)
