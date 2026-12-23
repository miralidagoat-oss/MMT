#!/usr/bin/env python3
"""Round 65's checks (PREREG_R65.md).

usage: ONR_OD_K=0.05 python3 -I r65_check.py old DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES]     (neutral settings against r60_sim, account and business)
       ONR_OD_K=0.05 python3 -I r65_check.py plain DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES FIRST STEP READINGS ORDER]     (a second version in plain Python)
       ONR_OD_K=0.05 python3 -I r65_check.py business DATA_DIR R59_DATA_DIR OUT_DIR HISTORIES FIRST STEP     (the $1,000 plan with other firms written again in plain Python)
       ONR_OD_K=0.05 python3 -I r65_check.py refuses|later DATA_DIR R59_DATA_DIR OUT_DIR [HISTORIES PLANS]     (the same with a refused first payout; with another first firm later on)"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_scale as R  # noqa: E402
import r60_sim as M  # noqa: E402
import r61_gold as G  # noqa: E402
import r65_firms as F  # noqa: E402
import r65_sim as A  # noqa: E402

SAME = {"L25f": "Lucid | Flex | 25K", "L50f": "Lucid | Flex | 50K", "L150f": "Lucid | Flex | 150K", "T25": "Topstep | static (Labs) | 25K", "T50s": "Topstep | static (Labs) | 50K",
        "T100s": "Topstep | static (Labs) | 100K", "T150s": "Topstep | static (Labs) | 150K", "T50n": "Topstep | monthly | 50K", "T150n": "Topstep | monthly | 150K",
        "T50d": "Topstep | monthly, daily limit | 50K", "T150d": "Topstep | monthly, daily limit | 150K"}


def tradeify(price, target, mll, evalmax, fundmax, qday, cap):
    return A.row(price=price, target=target, mll=mll, cons=0.4, maxn=evalmax, fmaxn=fundmax, qn=5, qd=qday, take=0.5, minpay=250, caps=cap)


def old(dd, gd, out, B):
    D = G.load(dd, gd)
    X = A.Data(D)
    lines, bad, n = [], 0, 0
    lines.append(f"sessions cut short before the news: {int(X.cut[:, 0].sum())} overnight trades (CPI, jobs report), {int(X.cut[:, 1].sum())} afternoons (FOMC)")
    types = {k: F.make(F.TYPES[v])[0] for k, v in SAME.items()}
    types.update(F25=tradeify(109, 1500, 1000, 10, 10, 100, 1250), F50=tradeify(165, 3000, 2000, 40, 40, 150, 2500), F150=tradeify(369, 9000, 4500, 120, 120, 250, 4500))
    for part in R.PARTS:
        He, Hf = R.hist(D, part, B, 260, 601), R.hist(D, part, B, 1500, 602)
        for k, T in types.items():
            T0 = M.ALL[k]
            orb = 1 if T0[M.F_ORB] > 0 else 0
            a0, b0 = np.empty((B, 3)), np.empty((B, 3))
            R._ev(D.tup(), T0, He, D.day, D.slip, D.comm, a0)
            R._fu(D.tup(), T0, Hf, D.day, orb, D.slip, D.comm, b0)
            a, b = A.evaluation(X, T, He), A.account(X, T, Hf)
            d1 = ~np.all((a == a0) | (np.isnan(a) & np.isnan(a0)), axis=1)
            d2 = (b[:, 3] != b0[:, 0]) | (b[:, 1] != b0[:, 1]) | (b[:, 2] != b0[:, 2]) | (np.abs(b[:, 0] - T0[M.F_SPLIT] * b0[:, 0]) > 1e-6)
            bad += int(d1.sum() + d2.sum())
            n += 2 * B
            if d1.any() or d2.any():
                lines.append(f"DIFF {k} {part}: {int(d1.sum())} evaluations, {int(d2.sum())} funded accounts")
    lines.append(f"neutral settings against r60_sim: {len(types)} account types, {n:,} accounts: {bad} differ")
    # the whole business with the plan's own types in both versions
    run2 = A.plan_functions()
    names = list(M.ALL)
    T2 = np.array([types[k] if k in types else A.row() for k in names])
    ix = {k: i for i, k in enumerate(names)}
    T2[:, A.FAM] = np.arange(len(names))
    x = R.plan((), call=True)
    x[4].update({1: 7, 8: 1000.0, 9: 5, 14: 1.0, 2: 0.0})
    T1, LV, ST, FP, prm = x
    for k, keep in (("L50f", 3000.0), ("L150f", 5400.0), ("T50n", 3000.0), ("T150n", 5400.0)):
        T2[ix[k], A.KEEP] = keep
    for k in names:
        assert T1[M.table()[1][k]] is not None
        T2[ix[k], A.PRICE], T2[ix[k], A.MONTHLY], T2[ix[k], A.PERMONTH] = T1[ix[k], M.FLAT], T1[ix[k], M.MONTHLY], T1[ix[k], M.PERMONTH]
    p = M.base_prm()
    for a, v in prm.items():
        p[a] = v
    H = R.hist(D, "design", min(B, 400), R.N36, 603)
    m = int(np.searchsorted(D.day, D.day[0] + 36 * 30.44))
    diff = 0
    for rec in H:
        res = []
        for f, TT, DD in ((M.run_plan, T1, D.tup()), (run2, T2, X.tup())):
            sp, when = np.zeros(m), np.full(16, -1.0)
            r, tab, cnt = f(DD, TT, rec, D.day, D.mon, 0, m, LV, ST, FP, p, D.slip, D.comm, M.MONTH_DAYS, sp, when)
            res.append((r, tab, sp, when))
        diff += not all(np.allclose(u, v, atol=1e-6, equal_nan=True) for u, v in zip(*res))
    lines.append(f"the whole business (the $1,000 plan, 36 months) with the new accounts in it against r60_sim: {len(H)} histories, {diff} differ")
    print("\n".join(lines), flush=True)
    open(os.path.join(out, "check_old.txt"), "w").write("\n".join(lines) + "\n")
    assert bad == 0 and diff == 0


# ------------------------------------------------------------------------------------------------ the second version: plain Python, from the rule names, bar by bar
class Tape:
    """the sessions' bars with their clock, and every leg of the funded book walked bar by bar at one contract"""

    def __init__(self, D):
        self.D, self.memo = D, {}
        tup = D.tup()
        self.entry, self.cost = tup[6], tup[13]
        self.on, self.od = tup[3], tup[4]
        self.quiet_am, self.quiet_pm = A.dates("cpi_dates.txt") | A.dates("nfp_dates.txt"), A.dates("fomc_dates.txt")

    def bars(self, k, leg, cut):
        """[(open, high, low, close)] after the entry bar; cut: none after the last close before the news"""
        S, d = self.D.S, int(self.D.day[k])
        rec, z = S.S[d], self.D.scale[k]
        o, h, l, c, t = rec["rng"]
        key = "on" if leg == "on" else "od"
        if key not in rec:
            return []
        i = int(np.searchsorted(t, rec[key]["t"])) + 1
        n = len(rec[key]["w"].o)
        out = []
        for j in range(i, i + n):
            opened = (int(t[j]) - 18 * 60) % 1440                                 # minutes after 18:00
            if cut and leg == "on" and d in self.quiet_am and opened + 5 > 14 * 60 + 25:
                break
            if cut and leg != "on" and d in self.quiet_pm and opened + 5 > 19 * 60 + 55:
                break
            out.append((o[j] * z, h[j] * z, l[j] * z, c[j] * z, opened))
        return out

    def run(self, k, leg, cut):
        """one contract of a leg: ([(best, worst) of each bar in $ after costs], result), None if it does not trade"""
        key = (k, leg, bool(cut))
        if key not in self.memo:
            self.memo[key] = self._run(k, leg, cut)
        return self.memo[key]

    def _run(self, k, leg, cut):
        D = self.D
        R_, slip, cost = D.adr[k], D.slip, self.cost[k]
        side = int(self.on[k] if leg == "on" else self.od[k])
        if R_ != R_ or (side == 0 and leg != "ib"):
            return None
        bars = self.bars(k, leg, cut)
        money = lambda px, e, s: (px - e) * s * 2.0 - cost                        # noqa: E731
        path = []
        if leg == "ib":
            ib = D.S.S[int(D.day[k])].get("ib")
            if ib is None:
                return None
            z = D.scale[k]
            top, low = ib["H"] * z + 0.25, ib["L"] * z - 0.25
            t = D.S.S[int(D.day[k])]["rng"][4]
            first, last = ((int(t[ib[x]]) - 18 * 60) % 1440 for x in ("arm", "end"))
            pos = None
            for o, h, l, c, m in bars:
                if pos is None:
                    if m <= first or m > last:
                        path.append((0.0, 0.0))
                        continue
                    up, down = h >= top and side != -1, l <= low and side != 1
                    if up and down:
                        return None
                    if not (up or down):
                        path.append((0.0, 0.0))
                        continue
                    s = 1 if up else -1
                    e = (max(top, o) if up else min(low, o)) + s * slip
                    pos = (s, e, e - s * 0.25 * R_, e + s * 0.5 * R_)
                    good, bad = (h, l) if s > 0 else (l, h)
                    if (e - bad) * s >= 0.25 * R_:
                        x = -0.25 * R_ * 2.0 - cost - slip * 2.0
                        path += [(x, x)] * (len(bars) - len(path))
                        return path, x
                    path.append((max(good * s, e * s) * 2.0 - e * s * 2.0 - cost, min(bad * s, e * s) * 2.0 - e * s * 2.0 - cost))
                    continue
                s, e, stop, tgt = pos
                good, bad = (h, l) if s > 0 else (l, h)
                if bad * s <= stop * s:
                    x = money((o if o * s <= stop * s else stop) - s * slip, e, s)
                    path.append((max(x, money(good, e, s)), x))
                elif good * s >= tgt * s + 0.25:
                    x = money(tgt, e, s)
                    path.append((x, money(bad, e, s)))
                else:
                    path.append((money(good, e, s), money(bad, e, s)))
                    continue
                path += [(x, x)] * (len(bars) - len(path))
                return path, x
            if pos is None:
                return None
            return path, money(bars[-1][3] - pos[0] * slip, pos[1], pos[0])
        s = side
        e = self.entry[k, 0 if leg == "on" else 1] + s * slip
        if not bars:
            return path, -cost
        stop, tgt = {"on": (0.5, None), "drive": (0.35, None), "orb": (0.10, 1.0)}[leg]
        stop, tgt = e - s * stop * R_, None if tgt is None else e + s * tgt * R_
        held, top = [e], e
        for o, h, l, c, m in bars:
            good, bad = (h, l) if s > 0 else (l, h)
            if bad * s <= stop * s:
                px = (o if o * s <= stop * s else stop) - s * slip
                x = sum(money(px, q, s) for q in held)
                path.append((max(x, sum(money(good, q, s) for q in held)), x))
                path += [(x, x)] * (len(bars) - len(path))
                return path, x
            if tgt is not None and good * s >= tgt * s + 0.25:
                x = money(tgt, e, s)
                path.append((x, money(bad, e, s)))
                path += [(x, x)] * (len(bars) - len(path))
                return path, x
            if leg == "drive":
                top = max(top * s, good * s) * s
                if len(held) == 1 and (top - e) * s >= 0.15 * R_:
                    at = e + s * 0.15 * R_
                    held.append((o if o * s > at * s else at) + s * slip)
                    stop = max(stop * s, e * s) * s
                    bad = max(bad * s, stop * s) * s
            path.append((sum(money(good, q, s) for q in held), sum(money(bad, q, s) for q in held)))
            if leg == "drive":
                stop = max(stop * s, (top - s * 0.25 * R_) * s) * s
        return path, sum(money(bars[-1][3] - s * slip, q, s) for q in held)


def names(kw):
    """all rules of a type by name: the defaults of r65_sim.row and what the firm's table says"""
    import inspect
    d = {k: v.default for k, v in inspect.signature(A.row).parameters.items()}
    d.update(kw)
    return d


def floor_of(kind, size, peak):
    if kind == "static":
        return -size
    if kind != "never" and peak >= size + kind:
        return float(kind)
    return peak - size


def plain_eval(P, q, hist, cal, order):
    """(1 passed, 0 lost, None open), sessions"""
    D, size, m = P.D, q["mll"], q["mll"] / 1000.0
    rule = q["cons"] or None
    at_pass = q["passc"] or rule
    part = q["share"] if q["share"] is not None else (rule or 1.0)
    bal, peak, best, days = 0.0, 0.0, 0.0, 0
    for i, k in enumerate(hist):
        k = int(k)
        if cal[i] - cal[0] >= q["days"]:
            return 0, i + 1
        fl = floor_of(q["lock"], size, peak)
        if bal - fl < 50 * m:
            return 0, i + 1
        goal = max(q["target"], best / at_pass) if at_pass else q["target"]
        enough = q["mqd"] if q["mqd"] > 0 else None                                 # a day counts towards the days needed only with this profit
        if enough is None and days and bal >= goal:
            days += 1
            if days >= q["mind"]:
                return 1, i + 1
            continue
        R_ = D.adr[k]
        leg = None
        if R_ == R_:
            if P.on[k] != 0 and not D.news[k] and not q["noon"]:
                leg = "on"
            elif P.od[k] != 0 and not D.half[k]:
                leg = "od"
        if leg is None:
            continue
        s = int(P.on[k] if leg == "on" else P.od[k])
        risk = min(600 * m, bal - fl - 5 * m)
        if q["dll"] is not None:
            risk = min(risk, q["dll"] - (10 * m if q["hard"] else 0))
        aim = max(q["target"], best / rule) if rule else q["target"]
        want = max(20 * m, min(q["target"] * part, max(aim - bal, 0) + 15 * m))
        if enough is not None and want < enough + 15 * m:
            want = enough + 15 * m
        want = min(want, q["dcap"])
        n = min(max(int((risk + want) / (2 * R_) + 0.5), 1), q["maxn"])
        sd, td = (risk - n * D.comm) / (2 * n), want / (2 * n)
        e = P.entry[k, 0 if leg == "on" else 1] + s * D.slip
        cost, px, lost = n * P.cost[k], None, False
        bars = P.bars(k, "on" if leg == "on" else "od", q["eflat"])
        for o, h, l, c, _ in bars:
            good, bad = (h, l) if s > 0 else (l, h)
            how = 0
            if bad * s <= (e - s * sd) * s:
                px, how = (o if o * s <= (e - s * sd) * s else e - s * sd) - s * D.slip, 1
                bad = px
            elif good * s >= (e + s * td) * s + 0.25:
                px, how = e + s * td, 2
                good = px
            if q["intra"]:
                eq = lambda x: bal + (x - e) * s * 2 * n - cost                   # noqa: E731
                if order == 0 and how != 2:
                    peak = max(peak, eq(good))
                if eq(bad) <= floor_of(q["lock"], size, peak):
                    lost = True
                    break
                peak = max(peak, eq(good))
            if how:
                break
        if lost:
            return 0, i + 1
        if px is None:
            px = bars[-1][3] - s * D.slip if bars else e
        day = (px - e) * s * 2 * n - cost
        if q["intra"]:
            fl = floor_of(q["lock"], size, peak)
        bal += day
        best = max(best, day)
        if enough is None or day >= enough:
            days += 1
        if bal <= fl or (q["hard"] and day <= -q["dll"]):
            return 0, i + 1
        peak = max(peak, bal)
        goal = max(q["target"], best / at_pass) if at_pass else q["target"]
        if bal >= goal and days >= q["mind"]:
            return 1, i + 1
    return None, None


def taken(leg, n, cap):
    """what n contracts of a leg make when their profit is taken at `cap` dollars, as soon as a bar goes a dollar a contract beyond it; leg: ([(best, worst) of each bar], result).
    A leg that was stopped ends with the bar whose worst price is the result and after which nothing moves any more; that bar's best price comes too late"""
    path, x = leg
    same = lambda v: abs(v - x) < 1e-6                                                # noqa: E731
    end = len(path)
    while end > 1 and same(path[end - 1][0]) and same(path[end - 1][1]) and same(path[end - 2][1]):
        end -= 1
    live = path[:end - 1] if path and same(path[end - 1][1]) else path[:end]
    if any(n * (best - 1.0) >= cap for best, _ in live):
        return cap
    return min(n * x, cap)


def plain_fund(P, q, hist, cal, order):
    """(paid to me, payouts, sessions)"""
    D = P.D
    size = q["fmll"] if q["fmll"] is not None else q["mll"]
    kind = q["flock"] if q["flock"] is not None else q["lock"]
    m, most = size / 1000.0, q["fmaxn"] if q["fmaxn"] is not None else q["maxn"]
    stays = q["fpaylock"] == "stay" or (q["fpaylock"] == "lock" and kind in ("static", "never"))
    new_floor = kind if q["fpaylock"] == "lock" else q["fpaylock"]
    caps = q["caps"] if isinstance(q["caps"], (tuple, list)) else (q["caps"],)
    limits = q["fcons"] if isinstance(q["fcons"], (tuple, list)) else (q["fcons"],)
    later = q["qn2"] if q["qn2"] is not None else q["qn"]
    bal = peak = after = gross = mine = high = 0.0
    pays, good_days, cycle, best_ever, since = [], [], [], 0.0, cal[0]
    for i, k in enumerate(hist):
        k, d = int(k), cal[i]
        fixed = pays and not stays
        fl = float(new_floor) if fixed else floor_of(kind, size, peak)
        if bal - fl < 200 * m:
            return mine, len(pays), i + 1
        if q["inact"] and d - cal[0] >= 30 and (len(good_days) < 4 or d - good_days[-4] > 30):
            return mine, len(pays), i + 1
        R_ = D.adr[k]
        limit = q["fdll"]                                                           # the firm's daily limit today
        if q["dlloff"] and limit is not None and (fixed or (kind not in ("static", "never") and peak >= size + kind)):
            limit = None                                                            # it ended when the floor stopped
        day, traded = 0.0, False
        if R_ == R_:
            n = min(max(int(350 * m / R_ + 0.5), 1), most)
            room = min(600 * m, bal - fl - 10 * m)
            if limit is not None:
                room = min(room, limit - (10 * m if q["fhard"] else 0))
            legs = []
            for leg, need in (("on", 0.5), ("drive", 0.35), ("orb", 0.10), ("ib", 0.25)):
                if (leg == "orb" and (not q["orb"] or q["fintra"])) or (leg != "on" and D.half[k]) or (leg == "on" and q["noon"]):
                    continue
                t = P.run(k, leg, q["fflat"])
                risk = need * (R_ * 2 * n)
                if t is not None and sum(x[2] for x in legs) + risk <= room:
                    legs.append((leg, t, risk))
            traded = bool(legs)
            if q["fintra"]:
                x = bal
                for part in (("on",), ("drive", "ib")):
                    now = [t for leg, t, _ in legs if leg in part]
                    if not now:
                        continue
                    for j in range(len(now[0][0])):
                        hi, lo = (x + n * sum(t[0][j][v] for t in now) for v in (0, 1))
                        if order == 0:
                            peak = max(peak, hi)
                        if lo <= (float(new_floor) if fixed else floor_of(kind, size, peak)):
                            return mine, len(pays), i + 1
                        peak = max(peak, hi)
                    x += n * sum(t[1] for t in now)
                    peak = max(peak, x)
                day = x - bal
            else:
                day = min(sum(n * t[1] if q["ftcap"] >= A.NONE else taken(t, n, q["ftcap"]) for _, t, _ in legs), q["fdcap"])
        bal += day
        fl = float(new_floor) if fixed else floor_of(kind, size, peak)
        if bal <= fl or (q["fhard"] and limit is not None and day <= -limit):
            return mine, len(pays), i + 1
        peak = max(peak, bal)
        if traded:
            cycle.append(day)
            best_ever = max(best_ever, day)
            if day >= q["qd"] and day >= q["qshare"] * best_ever:
                good_days.append(d)
                since_days = getattr(plain_fund, "n", 0)                          # days since the last payout are counted below
                plain_fund.n = since_days + 1
        high = max(high, bal + gross)
        if bal + gross >= q["total"]:                              # called up: the account ends, the firm pays `rest` of what is left
            x = q["rest"] * max(bal - q["buf"], 0.0)
            share = q["split"][-1] if isinstance(q["split"], (tuple, list)) else q["split"]
            return mine + x * share, len(pays) + (x > 0), i + 1
        count = getattr(plain_fund, "n", 0)
        new = bal - after
        no = len(pays)
        ok = count >= (later if no else q["qn"]) and d - since >= q["wait"] and new > 0 and bal >= q["req"] and (new >= q["goal"] if no else bal >= q["first"])
        lim = limits[min(no, len(limits) - 1)]
        if ok and lim and q["cbase"] != 2:
            worst, base = {0: (max([0.0] + cycle), new), 1: (best_ever, bal + gross), 3: (best_ever, new)}[q["cbase"]]
            ok = worst <= lim * base + 1e-9
        if ok and q["window"]:
            ok = str(np.datetime64(int(d), "D"))[8:] in ("05", "06", "07", "08", "20", "21", "22", "23")
        if not ok or bal + gross < q["hold"] * high - 1e-9:
            continue
        x = min(caps[min(no, len(caps) - 1)], q["take"] * (min(bal - q["buf"], new) if q["newonly"] else bal - q["buf"]))
        if q["halfnew"] and no:
            x = min(x, 2 * new)
        rest = floor_of(kind, size, peak) if stays else float(new_floor)
        x = min(x, bal - rest - q["keepc"] * size, q["life"] - gross)
        if d - cal[0] < 30:
            x = min(x, q["cap30"] - gross)
        if x <= 0 or x < q["minpay"] - 1e-9:
            continue
        if lim and q["cbase"] == 2 and max([0.0] + cycle) > lim * x + 1e-9:
            continue
        first = min(max(q["splitat"] - gross, 0), x)
        shares = q["split"] if isinstance(q["split"], (tuple, list)) else (q["split"],)
        share = shares[min(no, len(shares) - 1)]
        mine += first * (q["split0"] if q["split0"] is not None else share) + (x - first) * share
        bal, gross = bal - x, gross + x
        after, since, cycle = bal, d, []
        pays.append(x)
        plain_fund.n = 0
        if len(pays) >= q["npay"] or gross >= q["life"] - 1e-9:
            return mine, len(pays), i + 1
    return mine, len(pays), len(hist)


def plain(dd, gd, out, B, first=0, step=1, readings=0, order=0):
    """every step-th account type (or other reading) from `first`: the fast version against the plain one on B evaluations and B funded accounts of each part, with a choice of the
    trader's menu that changes from type to type"""
    import r65_run as V
    D = G.load(dd, gd)
    X, P = A.Data(D, order=order), Tape(D)
    types = {n: v[2] for n, v in F.alternatives().items()} if readings else F.TYPES
    todo = list(types.items())[first::step]
    bad, n, pays = [], 0, 0
    for no, (name, kw) in enumerate(todo):
        for p_, part in enumerate(R.PARTS):
            m = V.menu(kw)
            pick = m[(no + p_) % len(m)]
            T, T2 = V.rows(kw, pick)
            q = names(dict(kw, keepc=max(pick[1], kw.get("keepc", 0.0)), **({} if pick[0] is None else {"share": pick[0]})))
            q.pop("second", None)
            He, Hf = R.hist(D, part, B, 260, 700 + no), R.hist(D, part, B, 1500, 1700 + no)
            stages = [(T, q)] + ([] if T2 is None else [(T2, names(dict({a: kw[a] for a in ("mll", "lock", "maxn") if a in kw}, **kw["second"])))])
            for TT, qq in stages:
                a = A.evaluation(X, TT, He)
                for i in range(B):
                    s, k = plain_eval(P, qq, He[i], D.day, order)
                    n += 1
                    if (s is None) != bool(np.isnan(a[i, 0])) or (s is not None and (s != a[i, 0] or k != a[i, 1])):
                        bad.append((name, part, "evaluation", i, s, k, a[i].tolist()))
            b = A.account(X, T, Hf)
            for i in range(B):
                plain_fund.n = 0
                if kw.get("mode") == 9:
                    s, k = plain_eval(P, q, Hf[i], D.day, order)
                    u = (q["fixed"] * q["split"] if s == 1 else 0.0, 1 if s == 1 else 0, k if k else Hf.shape[1])
                else:
                    u = plain_fund(P, q, Hf[i], D.day, order)
                n += 1
                pays += u[1]
                if abs(u[0] - b[i, 0]) > 1e-6 or u[1] != b[i, 1] or u[2] != b[i, 2]:
                    bad.append((name, part, "funded", i, u, b[i].tolist()))
    s = (f"plain Python against the fast version, {'other readings' if readings else 'account types'} {first}::{step}, worst price of a bar "
         f"{'first' if order else 'after its best'}: {len(todo)} types, {n:,} accounts, {pays:,} payouts, {len(bad)} differ")
    print(s, *bad[:12], sep="\n", flush=True)
    open(os.path.join(out, f"check_plain_{readings}{order}_{first}.txt"), "w").write(s + "\n")
    assert not bad


# ------------------------------------------------------------------------------------------------ the business written again: accounts as objects, from the rules' text
class One:
    """an account: its type's name, the rules of the stage it is in, the day it was bought"""

    def __init__(self, name, rows, day):
        self.name, self.rows, self.day, self.at, self.book, self.bills, self.orb, self.second = name, rows, day, "evaluation", np.zeros(A.NST), 1, 0, False


class House:
    """a firm: the names of its three steps, the rules at each step [(rules, those of a second stage or None, purchases a month, monthly price in the second stage)], the cash that
    must stay after buying at each, its places"""

    def __init__(self, z, stays, rows):
        self.steps, self.rows, self.stays, self.most, self.call = z["levels"], rows, stays, z["most"], z["call"]
        self.step, self.open, self.places, self.accounts, self.passed, self.paid, self.shut = 0, False, 5, [], [], 0.0, -1
        self.after, self.count, self.over = z.get("after"), 0, False      # round 66: the firm calls the trader up after so many payouts in all, and nothing comes after it


def plain_business(X, houses, start, rec, limit=1000.0, months=36, instead=None, later=None, vanish=None, joins=(14 * 30.44, 15000.0), diary=None, marks=(), pace=7):
    """houses: [whose accounts your own money buys, the second firm, the third]; start: the type of the account that is funded at the beginning (a firm's first step), None = none.
    instead: the first firm refuses its first payout; from the next day on this firm stands in its place, with the third firm's accounts (they are the same firm's).
    later: (session, firm): from that session on this firm is the first one; the accounts at the first firm until then go on as the third firm's (the same firm's).
    vanish: (session, 0 or 1): that firm is gone from that session on, with every account; the other one goes on (or starts) by the rules of one firm alone. joins: the day from which and
    the cash with which the third firm joins. diary: a dictionary that gets the day of every step and the first day with so much (marks) more than was put in.
    pace: sessions between two purchases at the first firm in the first nine months.
    Returns (money, own money, payouts, fees) by month and the day of the first payout"""
    kw = lambda n: F.TYPES[n]                                                                                             # noqa: E731
    once, monthly, act = (lambda n: kw(n).get("price", 0.0) - kw(n).get("off", 0.0)), (lambda n: kw(n).get("monthly", 0.0)), (lambda n: kw(n).get("act", 0.0))      # noqa: E731
    if start:
        h = [h for h in houses if start == h.steps[0]][0]
        a = One(start, h.rows[0], -1)
        a.at = "funded"
        h.accounts.append(a)
    H = houses[0]
    H.open = True
    alone_ = len(houses) == 1
    if alone_:
        H.places = H.most + 5
    money = mine = gross = fees = 0.0
    own_phase, ten, orb, first_day, last, enough, turned = True, False, False, None, -10 ** 9, False, False
    bought, table = {}, np.full((months, 4), np.nan)
    cal, mon, tup = X.day, X.mon, X.tup()
    active = lambda h: h.open or h.accounts                                                                               # noqa: E731
    diary = {} if diary is None else diary
    wrote = lambda what: diary.setdefault(what, age)                                                                      # noqa: E731

    def must_have(h, name, step):
        """what the business must hold to buy one there"""
        bills = sum(monthly(a.name) * (a.rows[3] if a.second else 1) for a in h.accounts if a.at == "evaluation")
        x = once(name) + monthly(name) + act(name) + bills
        if h.stays[step] > 0:
            return x + h.stays[step]
        if name == H.steps[0]:
            return max(90.0, x)
        if not alone_ and name == houses[1].steps[0]:
            return max(225.0, x + 500.0)
        return max(150.0, x)

    for k, r in enumerate(rec):
        r, d, mo = int(r), int(cal[k]), int(mon[k])
        age = d - int(cal[0])
        if later and k == later[0]:
            new, third_ = later[1], houses[2]
            third_.accounts, third_.passed, third_.paid = H.accounts, H.passed, H.paid
            new.open, new.places = True, new.most + 5 if ten else 5
            houses, H = [new, houses[1], third_], new
        if vanish and k == vanish[0]:
            lost = houses[vanish[1]]
            lost.accounts, lost.passed, lost.open = [], [], False
            assert len(houses) <= 2
            if alone_:
                houses = []
            else:
                H = houses[1 - vanish[1]]
                houses, alone_ = [H], True
                H.open, H.places = True, H.most + 5
                if vanish[1] == 0:
                    last = -10 ** 9
        for h in houses:
            if not active(h):
                continue
            while d >= h.shut and h.passed and sum(a.at == "funded" for a in h.accounts) < h.most:
                a = h.passed[0]
                due = act(a.name)
                if due > 0:                                       # the fee when it becomes a funded account: from your own money until the first payout, then the business
                    if own_phase or (money < due and mine + due <= limit):
                        if mine + due > limit:
                            break
                        mine += due
                    elif money < due:
                        break
                    else:
                        money -= due
                    fees += due
                h.passed.pop(0)
                a.at, a.day, a.orb = "funded", d, 1 if orb and kw(a.name).get("orb") else 0
                wrote("funded")
                a.book[:] = 0.0
            left = lambda n: h.rows[h.steps.index(n)][2] - bought.get((mo, n), 0)                                         # noqa: E731
            now, base = h.steps[h.step], h.steps[0]
            buy = who = None
            lev = 0
            if h.open and len(h.accounts) < (min(h.places, 5) if h is H and own_phase else h.places):
                if h is H and (own_phase or age < 272.5):
                    if k - last >= pace:
                        if own_phase:
                            buy, who = base, "me"
                        elif money >= must_have(h, now, h.step):
                            buy, who, lev = now, "business", h.step
                        elif h.step > 0 and money >= must_have(h, base, 0):
                            buy, who = base, "business"
                        elif h.step == 0:
                            buy, who = base, "me"
                        if who == "me" and mine + once(buy) + monthly(buy) + act(buy) * (1 + len(h.accounts)) > limit and not own_phase and money >= must_have(h, buy, 0):
                            who = "business"
                elif not own_phase:
                    if left(now) > 0 and money >= must_have(h, now, h.step):
                        buy, who, lev = now, "business", h.step
                    elif h.step > 0 and left(base) > 0 and money >= must_have(h, base, 0):
                        buy, who = base, "business"
            # your own money keeps enough back to activate what is open
            if buy and (left(buy) <= 0 or (who == "me" and mine + once(buy) + monthly(buy) + act(buy) * (1 + len(h.accounts)) > limit)):
                buy = None
            if buy:
                h.accounts.append(One(buy, h.rows[lev], d))
                bought[mo, buy] = bought.get((mo, buy), 0) + 1
                x = once(buy) + monthly(buy)
                if who == "me":
                    mine += x
                else:
                    money -= x
                fees += x
                if h is H:
                    last = k
            for a in [a for a in h.accounts if a.at == "funded"]:
                q = kw(a.name)
                if q.get("mode") == 9:
                    s, _ = A.ev(tup, a.rows[0], a.book, r, d - a.day, X.slip, X.comm)
                    pay, me = (q["fixed"], q["fixed"] * q.get("split", 0.9)) if s == 1 else (0.0, 0.0)
                else:
                    s, pay, _ = A.fu(tup, a.rows[0], a.book, r, d, a.orb)
                    me = a.book[13]
                if pay > 0 and instead and h is H:
                    pay, turned = 0.0, True
                if pay > 0:
                    money += 0.7 * me
                    gross, h.paid, h.count = gross + pay, h.paid + pay, h.count + 1
                    first_day = age if first_day is None else first_day
                    own_phase = False
                if s != 0:
                    h.accounts.remove(a)
                    if s == 1 and "total" in q:                  # called up with one account: the firm closes them all
                        h.paid = float("inf")
            for a in [a for a in h.accounts if a.at == "evaluation"]:
                bill = monthly(a.name) * (a.rows[3] if a.second else 1)
                while bill > 0 and d - a.day >= 30 * a.bills:
                    if own_phase or (not enough and money < bill):
                        if mine + bill > limit:
                            h.accounts.remove(a)
                            break
                        mine += bill
                    else:
                        money -= bill
                    fees += bill
                    a.bills += 1
                if a not in h.accounts:
                    continue
                s, _ = A.ev(tup, a.rows[1] if a.second else a.rows[0], a.book, r, d - a.day, X.slip, X.comm)
                if s == 1 and a.rows[1] is not None and not a.second:
                    a.second = True
                    a.book[:] = 0.0
                    if kw(a.name)["second"].get("days"):          # its own time limit counts from the next day
                        a.day = d + 1
                elif s == 1:
                    a.at = "passed"
                    h.passed.append(a)
                elif s == -1:
                    h.accounts.remove(a)
            if h.after and h.count >= h.after:                    # called up for good: nothing there is counted after it
                h.over, h.open, h.accounts, h.passed = True, False, [], []
            elif h.paid >= h.call[0]:
                h.paid, h.shut = 0.0, d + h.call[1]
                h.accounts = [a for a in h.accounts if a.at != "funded"]
        if turned and instead:
            instead.open, instead.places = True, instead.most + 5 if ten else 5
            instead.accounts, instead.passed = houses[2].accounts, houses[2].passed
            houses, H, instead = [instead, houses[1]], instead, None
        enough = enough or first_day is not None
        for m in range(months):
            if age <= (m + 1) * 30.44:
                table[m] = money, mine, gross, fees
        if first_day is not None:
            for x in marks:
                if money - mine >= x:
                    wrote(x)
        if own_phase or not houses:
            continue
        five = lambda h, step: sum(a.name == h.steps[step] for a in h.accounts) >= 5                                      # noqa: E731
        if not alone_:
            Z, Y = houses[1], houses[2] if len(houses) > 2 else None
            if not Z.open and H.step == 0 and five(H, 0):
                Z.open, Z.places = True, Z.most + 5 if ten else 5
                wrote("second joins")
            if Y and not Y.open and not Y.over and age >= joins[0] and money >= joins[1]:
                Y.open, Y.places = True, Y.most + 5 if ten else 5
                wrote("third joins")
            if Z.open and len(Z.accounts) >= 5 and not ten:
                ten = True
                for h in houses:
                    h.places = h.most + 5 if h.open else h.places
            at = [h.step for h in houses]
            can = {(0, 0): Z.open and Z.step == 0 and five(Z, 0), (1, 0): five(H, H.step) and H.step == 1, (0, 1): Z.open and Z.step == 1 and five(Z, 1),
                   (1, 1): five(H, H.step) and H.step == 2}
            if Y:
                can[2, 0] = Y.open and Y.step == 0 and five(Y, 0) and Z.open and Z.step >= 1
                can[2, 1] = Y.open and Y.step == 1 and five(Y, 1) and Z.open and Z.step >= 2
        else:
            at = [H.step]
            can = {(0, 0): H.step == 0 and five(H, 0), (0, 1): H.step == 1 and five(H, 1)}
        for (i, frm), go in can.items():
            h = houses[i]
            if go and h.open and at[i] == frm and h.step == frm and money >= (3000.0, 5400.0)[frm]:
                h.step = frm + 1
                wrote((i, frm))
                if (i, frm) == ((0, 1) if alone_ else (1, 1)):    # the opening-range trade starts with the 150K step
                    orb = True
                    for h2 in houses:
                        for a in h2.accounts:
                            if a.at == "funded" and kw(a.name).get("orb"):
                                a.orb = 1
        if age >= 272.5 and not any(h.accounts for h in houses):
            could = any(h.open and any(h.rows[s][2] - bought.get((mo, n), 0) > 0 and money >= must_have(h, n, s) for n, s in ((h.steps[h.step], h.step), (h.steps[0], 0))) for h in houses)
            if not could:                                         # nothing open and nothing affordable: from the beginning, from your own money
                for h in houses:
                    h.step, h.open, h.places = 0, False, 5
                H.open, own_phase, ten = True, True, False
                H.places = H.most + 5 if alone_ else 5
    return table, first_day


def business(dd, gd, out, n, first=0, step=1):
    """a sample of every plan's setups (third, first, alone) on both halves against the fast version"""
    import r65_run as V
    res = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_mnq_dec2/results_r65")
    V.prepare(dd, gd, res, 40, V.EDGES[:2])
    X, run, lines, cells, bad, seen = V.J["full"], V.J["run"], [], 0, 0, np.zeros(5, int)
    rng = np.random.default_rng(6500 + first)
    todo = [(p, kind) for p in V.plans() for kind in ("third", "first", "alone")][first::step]
    for p, kind in todo:
        own = V.sizes(p)
        l = V.ladder(p, own[int(rng.integers(len(own)))] if kind != "third" else None, call=V.CALLED if rng.random() < 0.3 else (1e18, 0),
                     reserve=(None, "size", V.ABOVE)[int(rng.integers(3))] if kind == "third" else None, habit=("own", "soon")[int(rng.integers(2))])
        x = dict(third=V.third, first=V.first, alone=V.alone)[kind](l)
        firms = dict(third=[V.LUCID, V.TOPSTEP, l], first=[l, V.TOPSTEP, dict(V.LUCID, stays=(V.ABOVE,) * 3)], alone=[l])[kind]
        T, LV, ST, FP, prm = x
        rows = []
        for i, z in enumerate(firms):
            own = [(T[j], T[int(T[j, A.STAGE2])] if T[j, A.STAGE2] > 0 else None) for j in LV[i, :, 0]]
            rows.append([(a, b, F.TYPES[name].get("permonth", 1e18), F.TYPES[name].get("fee2", 1)) for (a, b), name in zip(own, z["levels"])])
        for part in R.PARTS:
            for i in rng.choice(40, n, replace=False):
                rec = V.J[part][i]
                sp, when = np.zeros(R.N36), np.full(16, -1.0)
                r, tab, _ = run(X.tup(), T, rec, X.day, X.mon, 0, R.N36, LV, ST, FP, prm, X.slip, X.comm, M.MONTH_DAYS, sp, when)
                houses = [House(z, z.get("stays", V.STAYS), q) for z, q in zip(firms, rows)]
                t, fd = plain_business(X, houses, None if kind == "alone" else "Lucid | Flex | 25K", rec)
                cells += 36 * 4 + 1
                seen += [r[2] > 0, when[12] >= 0, any(h.step == 2 for h in houses), r[5] > 0, r[9] > 0]
                if not (np.allclose(tab[:, :4], t, atol=0.01, equal_nan=True) and (r[8] < 0 if fd is None else r[8] == fd)):
                    bad += 1
                    w = np.argwhere(~np.isclose(tab[:, :4], t, atol=0.01, equal_nan=True))
                    lines.append(f"DIFF {kind} {l['levels']} {part} {i}: first at month {w[0][0] + 1 if len(w) else '-'}: {tab[w[0][0], :4] if len(w) else ''} against {t[w[0][0]] if len(w) else ''}, "
                                 f"first payout {r[8]} / {fd}")
    s = (f"the business in plain Python against the fast version, setups {first}::{step}: {len(todo)} setups, {2 * n * len(todo):,} histories of 36 months, {cells:,} figures, {bad} histories differ "
         f"(histories with a payout {seen[0]}, a third firm joined {seen[1]}, a firm at its last step at the end {seen[2]}, started over {seen[3]}, called up {seen[4]})")
    print(s, *lines[:12], sep="\n", flush=True)
    open(os.path.join(out, f"check_business_{first}.txt"), "w").write(s + "\n")
    assert not bad


def refuses(dd, gd, out, n=6, plans=10):
    """the case of a refused first payout (r65_run.refusing): Boxcar's Flex 25K and further plans as the first firm, both edges, both halves, against the fast version"""
    import r65_run as V
    res = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_mnq_dec2/results_r65")
    V.prepare(dd, gd, res, 40, V.EDGES[:2])
    run, lines, bad, cells, seen = A.plan_functions(refuses=True), [], 0, 0, np.zeros(3, int)
    rng = np.random.default_rng(6600)
    todo = [("Boxcar | Flex 40%", "Boxcar | Flex 40% | 25K")] * 3 + [(p, V.sizes(p)[int(rng.integers(len(V.sizes(p))))]) for p in rng.choice(V.plans(), plans, replace=False)]
    for p, first in todo:
        l = V.ladder(p, first, habit="soon")
        T, LV, ST, FP, prm = V.refusing(l)
        firms = [l, V.TOPSTEP, dict(V.LUCID, stays=(V.ABOVE,) * 3), dict(V.LUCID)]
        rows = []
        for i, z in enumerate(firms):
            own = [(T[j], T[int(T[j, A.STAGE2])] if T[j, A.STAGE2] > 0 else None) for j in LV[i, :, 0]]
            rows.append([(a, b, F.TYPES[name].get("permonth", 1e18), F.TYPES[name].get("fee2", 1)) for (a, b), name in zip(own, z["levels"])])
        for part in R.PARTS:
            for e in V.TWO:
                X = V.J[e]
                for i in rng.choice(40, n, replace=False):
                    rec, sp, when = V.J[part][i], np.zeros(R.N36), np.full(16, -1.0)
                    r, tab, _ = run(X.tup(), T, rec, X.day, X.mon, 0, R.N36, LV, ST, FP, prm, X.slip, X.comm, M.MONTH_DAYS, sp, when)
                    houses = [House(z, z.get("stays", V.STAYS), q) for z, q in zip(firms, rows)]
                    t, fd = plain_business(X, houses[:3], "Lucid | Flex | 25K", rec, instead=houses[3])
                    cells += 36 * 4 + 1
                    seen += [when[14] >= 0, r[2] > 0, r[8] >= 0 and when[14] > r[8]]
                    if not (np.allclose(tab[:, :4], t, atol=0.01, equal_nan=True) and (r[8] < 0 if fd is None else r[8] == fd)):
                        bad += 1
                        w = np.argwhere(~np.isclose(tab[:, :4], t, atol=0.01, equal_nan=True))
                        lines.append(f"DIFF {l['levels'][0]} {part} {e} {i}: refused on day {when[14]}, first at month {w[0][0] + 1 if len(w) else '-'}: {tab[w[0][0], :4] if len(w) else ''} against "
                                     f"{t[w[0][0]] if len(w) else ''}, first payout {r[8]} / {fd}")
    s = (f"a refused first payout, in plain Python against the fast version: {len(todo)} setups, {4 * n * len(todo):,} histories of 36 months, {cells:,} figures, {bad} histories differ "
         f"(refused {seen[0]}, paid later {seen[1]}, today's account had paid before {seen[2]})")
    print(s, *lines[:12], sep="\n", flush=True)
    open(os.path.join(out, "check_refuses.txt"), "w").write(s + "\n")
    assert not bad


def later(dd, gd, out, n=6, plans=10):
    """another firm from a later session on (r65_run.switching): Boxcar's Flex 25K after 45, 90 and 130 sessions and further plans, both edges, both halves, against the fast version"""
    import r65_run as V
    res = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_mnq_dec2/results_r65")
    V.prepare(dd, gd, res, 40, V.EDGES[:2])
    run, lines, bad, cells, seen = A.plan_functions(later=True), [], 0, 0, np.zeros(2, int)
    rng = np.random.default_rng(6700)
    todo = [("Boxcar | Flex 40%", "Boxcar | Flex 40% | 25K", x) for x in (45, 90, 130)]
    todo += [(p, V.sizes(p)[int(rng.integers(len(V.sizes(p))))], int(rng.integers(20, 200))) for p in rng.choice(V.plans(), plans, replace=False)]
    for p, start, session in todo:
        l = V.ladder(p, start, habit="soon")
        T, LV, ST, FP, prm = V.switching(l, session)
        firms = [dict(V.LUCID), V.TOPSTEP, dict(V.LUCID, stays=(V.ABOVE,) * 3), l]
        rows = []
        for i, z in enumerate(firms):
            own = [(T[j], T[int(T[j, A.STAGE2])] if T[j, A.STAGE2] > 0 else None) for j in LV[i, :, 0]]
            rows.append([(a, b, F.TYPES[name].get("permonth", 1e18), F.TYPES[name].get("fee2", 1)) for (a, b), name in zip(own, z["levels"])])
        for part in R.PARTS:
            for e in V.TWO:
                X = V.J[e]
                for i in rng.choice(40, n, replace=False):
                    rec, sp, when = V.J[part][i], np.zeros(R.N36), np.full(16, -1.0)
                    r, tab, _ = run(X.tup(), T, rec, X.day, X.mon, 0, R.N36, LV, ST, FP, prm, X.slip, X.comm, M.MONTH_DAYS, sp, when)
                    houses = [House(z, z.get("stays", V.STAYS), q) for z, q in zip(firms, rows)]
                    t, fd = plain_business(X, houses[:3], "Lucid | Flex | 25K", rec, later=(session, houses[3]))
                    cells += 36 * 4 + 1
                    seen += [r[8] >= 0 and r[8] < X.day[session] - X.day[0], r[2] > 0]
                    if not (np.allclose(tab[:, :4], t, atol=0.01, equal_nan=True) and (r[8] < 0 if fd is None else r[8] == fd)):
                        bad += 1
                        w = np.argwhere(~np.isclose(tab[:, :4], t, atol=0.01, equal_nan=True))
                        lines.append(f"DIFF {l['levels'][0]} from session {session} {part} {e} {i}: first at month {w[0][0] + 1 if len(w) else '-'}: {tab[w[0][0], :4] if len(w) else ''} against "
                                     f"{t[w[0][0]] if len(w) else ''}, first payout {r[8]} / {fd}")
    s = (f"another firm from a later session on, in plain Python against the fast version: {len(todo)} setups, {4 * n * len(todo):,} histories of 36 months, {cells:,} figures, {bad} histories differ "
         f"(paid before the switch {seen[0]}, paid at all {seen[1]})")
    print(s, *lines[:12], sep="\n", flush=True)
    open(os.path.join(out, "check_later.txt"), "w").write(s + "\n")
    assert not bad


if __name__ == "__main__":
    assert E.OD_K == 0.05
    os.makedirs(sys.argv[4], exist_ok=True)
    x = [int(v) for v in sys.argv[5:]]
    if sys.argv[1] == "old":
        old(*sys.argv[2:5], x[0] if x else 3000)
    elif sys.argv[1] == "business":
        business(*sys.argv[2:5], *(x or [2]))
    elif sys.argv[1] == "refuses":
        refuses(*sys.argv[2:5], *x)
    elif sys.argv[1] == "later":
        later(*sys.argv[2:5], *x)
    else:
        plain(*sys.argv[2:5], *(x or [6]))
