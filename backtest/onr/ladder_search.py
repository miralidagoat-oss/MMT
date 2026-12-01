#!/usr/bin/env python3
"""Your friend's income without his restarts (asked Nov 30 2026): a ladder that grows as fast as his, started with a
fixed amount of your own money and never topped up, on up to three firms (Lucid, Topstep and Tradeify).

usage: python3 -I ladder_search.py FUT_DATA_DIR OUT_DIR [ROUND]      (ROUND 1 to 5; writes roundN_runs.csv, roundN_summary.csv)

Tradeify Select (help.tradeify.co, "Select Evaluation Accounts", read Nov 30 2026; the payout article itself would not
open from here, so its Flex details are from five rule summaries that agree: Tradervana, Phidias, propfirm.compare,
TradeHarbor and Journalit, checked Aug - Nov 2026):
  evaluation, one-off price (list: $109 / $165 / $369 at 25K / 50K / 150K; no monthly fee, no activation fee): profit
  target $1,500 / $3,000 / $9,000; maximum loss $1,000 / $2,000 / $4,500 on the end-of-day balance, locked at +$100 once
  the end-of-day balance is $100 past it; no daily loss limit; best day <= 40% of the profit (3 days at least); at most
  10 / 40 / 120 micros.
  funded, Select Flex: a payout every 5 winning days ($100 / $150 / $250 or more), up to 50% of the profit, at least $250,
  at most $1,250 / $2,500 / $4,500 (accounts bought from Sep 1 2026); 90% to you; no consistency rule, no daily loss
  limit; the floor locks at +$100 at the first payout; up to 5 funded accounts. Not modelled: Tradeify's discretionary
  move to a live account (considered after 3 payouts on one account; it closes the other accounts), as for Topstep.
Lucid and Topstep as in friend_ladder.py (Lucid 25K 40% rule $50.30, Lucid 50K add-on, Lucid 150K $226.10 assumed;
Topstep 25K Labs $75, 50K and 150K on the No Activation Fee path). Every account trades the indicator's defaults.

A plan (PLANS below names each):
  start     your money, B, put in once (the business starts with it); never more. "made" = the business's cash - B.
  before the first payout: Lucid 25K evals bought from it, at most K in a calendar month (K = 0: as fast as the open
            limit allows), at most `open0` open at once (and Tradeify 25K too where the plan says so).
  after:    a firm buys a new evaluation when its cash after the price stays at or above the plan's floor (`floor25`
            at the 25K stage, `keep50` at 50K, `keep150` at 150K); a firm with nothing open may always buy one (at its
            size, or its 25K if the cash cannot pay for that) - "keep one trading".
  firms:    Lucid from the start; Topstep 25K (5 a month at most) and Tradeify 25K each from a trigger: "lu5" (5 Lucid
            accounts open at once, his trigger), "start", or a cash amount. Each firm 5 funded + 5 evaluations from
            the trigger `reserve` ("ts5": 5 Topstep accounts open, his; "start"); before it 5 accounts in all.
  sizes:    every firm's new evaluations are 50K once the cash reaches `x50`, 150K once it reaches `x150` (from the 50K stage).
  pause:    optional (pause_test.py): from the first payout, while the cash made less than T over the last W sessions,
            no purchase but "keep one trading" and no step up.
  out of money: nothing open at any firm and the cash below every 25K price. It would need more of your money (his
            ladder's restart); the run stops there.
Starts every 5 sessions, Dec 2019 - Nov 2023 (205, his ladder's), each 36 months. Held-out check: the plans are chosen
on the starts of Dec 2019 - Nov 2022 (153) and checked on Dec 2022 - Nov 2023 (52), whose third years run into 2026.
`python3 -I ladder_search.py FUT_DATA_DIR OUT_DIR heldout` reads rounds 1-3 and writes heldout.csv (per plan, tuning
and held-out starts apart). Each round writes runs.csv and summary.csv (per plan: out of money overall / tuning / held out, years 1-3 typical and middle half,
3-year total p10 / p25 / median, deepest fall, months to the first payout).
"""
import csv
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import friend_ladder as FL  # noqa: E402   (adds Topstep 25K to plan_search's account types)
import plan_search as PS  # noqa: E402
import research4 as R4  # noqa: E402
import topstep25k as T25  # noqa: E402
from account import EvalAccount, FundedAccount  # noqa: E402

CFG = PS.CFG
TF_RULES = {25: dict(target=1500.0, mll=1000.0, qday=100.0, paycap=1250.0, evalmax=10, fundmax=10),
            50: dict(target=3000.0, mll=2000.0, qday=150.0, paycap=2500.0, evalmax=40, fundmax=40),
            150: dict(target=9000.0, mll=4500.0, qday=250.0, paycap=4500.0, evalmax=120, fundmax=120)}
TF_PRICE = {25: 109.0, 50: 165.0, 150: 369.0}
for _s, _r in TF_RULES.items():
    CFG[f"F{_s}"] = dict(ek=dict(R4.E_KW, size=_s, rules=_r, lock=100.0, pass_cons=0.4),
                         fk=dict(R4.F_KW, size=_s, rules=_r, lock=100.0, pay_min=250.0, max_pay=10 ** 9),
                         monthly=0.0, flat=TF_PRICE[_s], act=0.0)
FIRM = {"lu": FL.LUCID, "ts": FL.TOPSTEP, "tf": {25: "F25", 50: "F50", 150: "F150"}}
H = 36
SPLIT_START = "2022-11"   # tuning starts up to this month; later starts are held out


def price(c):
    return CFG[c]["flat"] + CFG[c]["monthly"]


def run(args):
    plan, k0 = args
    P = PLANS[plan]
    S = PS._S["S"]
    B = float(P["B"])
    k_end = min(len(S.days), int(np.searchsorted(S.days, S.days[k0] + H * 30.44)))
    mo_of = lambda k: round(float((S.days[k] - S.days[k0]) / 30.44), 1)  # noqa: E731
    cash = B
    size = 25
    pools = {f: PS.Pool(S, FIRM[f][25], 0, 0) for f in ("lu", "ts", "tf")}
    fcfg = {f: [] for f in pools}
    on = {f: False for f in pools}
    reserve_on = False
    grown = False

    def switch_on(f):
        if not on[f]:
            on[f] = True
            pools[f].N, pools[f].total = 5, (10 if reserve_on else 5)
            pools[f].cfg = FIRM[f][size]

    switch_on("lu")
    pools["lu"].total = max(pools["lu"].total, P.get("open0", 5)) if not reserve_on else 10
    own_month, t25_month = {}, {}
    first_pay = None
    hist, paused_n = [], 0
    low = peak = 0.0
    drop = 0.0
    out_at = None
    at = {}
    pause = P.get("pause")
    open_n = lambda p: len(p.funded) + len(p.evals) + len(p.ready)  # noqa: E731

    def trig(t, k):
        if t is None:
            return False
        if t == "start":
            return True
        if t == "lu5":
            return open_n(pools["lu"]) >= 5
        if t == "ts5":
            return on["ts"] and open_n(pools["ts"]) >= 5
        if t == "payout":
            return first_pay is not None
        return cash - B >= float(t) if isinstance(t, str) and t.startswith("+") else cash >= float(t)

    def floor(f):
        if size == 25:
            return P.get("ts_floor25", P.get("floor25", 0.0)) if f == "ts" else P.get("floor25", 0.0)
        return P.get("keep50", 3000.0) if size == 50 else P.get("keep150", 5400.0)

    for k in range(k0, k_end):
        d, m = S.days[k], FL.month(S, k)
        held = bool(pause) and first_pay is not None and len(hist) > pause[0] and hist[-1] - hist[-1 - pause[0]] < pause[1]
        paused_n += held
        for f in ("lu", "ts", "tf"):
            p = pools[f]
            if not on[f]:
                continue
            while p.ready and len(p.funded) < p.N:
                c = p.ready.pop(0)
                p.funded.append(FundedAccount(S, **CFG[c]["fk"]))
                fcfg[f].append(c)
            # one purchase a session at most
            c = None
            if open_n(p) < p.total:
                want = p.cfg
                if want == "T25" and t25_month.get(m, 0) >= T25.PER_MONTH:
                    want = None
                staged = P.get("xA") is not None
                if staged and not grown:   # the careful start: Lucid only, at most openA evaluations open at once
                    if f == "lu" and want and len(p.evals) < P["openA"] and cash - price(want) >= P.get("floorA", 0.0) \
                            and not (held and open_n(p) > 0):
                        c = want
                elif not staged and first_pay is None:
                    if f in P.get("first", ("lu",)) and want and cash >= price(want) and \
                            (not P.get("K") or own_month.get(m, 0) < P["K"]) and open_n(p) < P.get("open0", 5):
                        c = want
                elif open_n(p) == 0 and (P.get("keep1", "all") == "all" or f == "lu"):
                    # keep one trading: allowed below the floor and while paused
                    if want and cash >= price(want):
                        c = want
                    elif cash >= price(FIRM[f][25]) and not (FIRM[f][25] == "T25" and t25_month.get(m, 0) >= T25.PER_MONTH):
                        c = FIRM[f][25]
                elif not held and want and cash - price(want) >= floor(f):
                    c = want
            if c:
                p.evals.append([EvalAccount(S, **CFG[c]["ek"]), c, int(d), 1])
                cash -= price(c)
                if first_pay is None:
                    own_month[m] = own_month.get(m, 0) + 1
                if c == "T25":
                    t25_month[m] = t25_month.get(m, 0) + 1
            keep, kc = [], []
            for fa, c in zip(p.funded, fcfg[f]):
                evn, amt = fa.step(d)
                if amt > 0:
                    cash += PS.SPLIT * amt * (1 - PS.TAX)
                    if first_pay is None:
                        first_pay = mo_of(k)
                if evn is None:
                    keep.append(fa)
                    kc.append(c)
            p.funded, fcfg[f] = keep, kc
            keep = []
            for item in p.evals:
                e, c, d0, n = item
                mm = CFG[c]["monthly"]
                while mm and int(d) >= d0 + 30 * n:
                    cash -= mm
                    n += 1
                item[3] = n
                res = e.step(d)
                if res == "pass":
                    p.ready.append(c)
                elif res is None:
                    keep.append(item)
            p.evals = keep
        made = cash - B
        hist.append(cash)
        low = min(low, made)
        peak = max(peak, made)
        drop = min(drop, made - peak)
        for mo in (12, 24, 36):
            if (S.days[k] - S.days[k0]) / 30.44 <= mo:
                at[mo] = made
        if P.get("xA") is not None and not grown and first_pay is not None and cash >= P["xA"]:
            grown = True
        if first_pay is not None and not held and (grown or P.get("xA") is None):
            if not on["ts"] and trig(P.get("ts_on", "lu5"), k):
                switch_on("ts")
            if not on["tf"] and trig(P.get("tf_on"), k):
                switch_on("tf")
            if not reserve_on and trig(P.get("reserve", "ts5"), k):
                reserve_on = True
                for f in pools:
                    if on[f]:
                        pools[f].total = 10
            if size == 25 and cash >= P.get("x50", 3000.0) and (on["ts"] or P.get("x50_any")):
                size = 50
            elif size == 50 and cash >= P.get("x150", 5400.0):
                size = 150
            for f in pools:
                if on[f]:
                    pools[f].cfg = FIRM[f][size]
        if all(pools[f].empty() for f in pools) and cash < min(price(FIRM[f][25]) for f in pools if on[f]):
            out_at = mo_of(k)
            for mo in (12, 24, 36):   # it stops here: the cash it would have is what it has
                at.setdefault(mo, made)
                if (S.days[k] - S.days[k0]) / 30.44 < mo:
                    at[mo] = made
            break
    return dict(plan=plan, start=str(np.datetime64(int(S.days[k0]), "D")), held_out=int(FL.month(S, k0) > SPLIT_START),
                out_of_money=int(out_at is not None), out_month=out_at if out_at is not None else "",
                first_payout_month=first_pay if first_pay is not None else "", lowest=round(low), deepest_fall=round(drop),
                paused_pct=round(100.0 * paused_n / max(len(hist), 1), 1),
                made_12=round(at[12]), made_24=round(at[24]), made_36=round(at[36]))


PZ = (60, -1500.0, 1)
BASE = dict(B=1000, K=1, open0=5, first=("lu",), floor25=39.7, ts_floor25=500.0, ts_on="lu5", tf_on=None, reserve="ts5",
            x50=3000.0, keep50=3000.0, x150=5400.0, keep150=5400.0)


def plan(**kw):
    return dict(BASE, **kw)


ROUND1 = {
    # his ladder with $1,000 put in once and never topped up (no restart): how often it would need more
    "his ladder, $1k once": plan(),
    "his ladder, $1k once, pause": plan(pause=PZ),
}
for B in (500, 1000):
    for fl in (100.0, 250.0, 500.0):
        for tf in (None, "lu5", "start"):
            for pz in (None, PZ):
                nm = f"${B} once, floor ${fl:.0f}" + ("" if tf is None else f", Tradeify {'with Lucid' if tf == 'start' else 'at 5 Lucid'}") + (", pause" if pz else "")
                ROUND1[nm] = plan(B=B, floor25=fl, ts_floor25=fl, tf_on=tf, pause=pz, first=("lu", "tf") if tf == "start" else ("lu",))
# faster before the first payout: as many Lucid 25Ks as open allows (no monthly limit), at most 2 / 3 / 5 open
for B in (500, 1000):
    for o in (2, 3, 5):
        for tf in (None, "lu5"):
            for pz in (None, PZ):
                ROUND1[f"${B} once, {o} open from day 1, floor $250" + ("" if tf is None else ", Tradeify at 5 Lucid") + (", pause" if pz else "")] = \
                    plan(B=B, K=0, open0=o, floor25=250.0, ts_floor25=250.0, tf_on=tf, pause=pz)

# round 2: a careful start (Lucid 25K only, at most openA evaluations open, until the cash reaches xA), then the ladder;
# below the floor only Lucid keeps one trading; Topstep and Tradeify join at a cash amount
PZ2 = (20, -300.0, 1)
ROUND2 = {"his ladder, $1k once": ROUND1["his ladder, $1k once"], "$1000 once, floor $250": ROUND1["$1000 once, floor $250"],
          "$1000 once, floor $500": ROUND1["$1000 once, floor $500"]}
for oa in (1, 2, 3):
    for xa in (1500.0, 2500.0, 4000.0):
        for fl in (250.0, 500.0):
            for ts in ("lu5", 3000.0):
                for pz in (None, PZ, PZ2):
                    nm = (f"careful: {oa} eval open to ${xa:,.0f}, floor ${fl:.0f}, Topstep " + ("at 5 Lucid" if ts == "lu5" else f"at ${ts:,.0f}")
                          + ("" if pz is None else f", pause {pz[0]}/{pz[1]:,.0f}"))
                    ROUND2[nm] = plan(B=1000, K=0, xA=xa, openA=oa, floor25=fl, ts_floor25=fl, ts_on=ts, keep1="lu", pause=pz)
# round 3: around round 2's best (one Lucid eval open at a time to a cash amount, then the ladder, Topstep at a cash
# amount): the careful stage's end, the floor, Topstep's entry, and Tradeify joining at a cash amount (at the size of the
# time); $500 for a few
ROUND3 = {"his ladder, $1k once": ROUND1["his ladder, $1k once"]}
for B in (1000, 500):
    for xa in ((1500.0, 2000.0, 2500.0, 3000.0) if B == 1000 else (1500.0, 2500.0)):
        for fl in ((250.0, 500.0, 750.0) if B == 1000 else (500.0,)):
            for ts in ((3000.0, 4000.0) if B == 1000 else (3000.0,)):
                for tf in (None, 6000.0, 15000.0):
                    nm = (f"${B}, careful to ${xa:,.0f}, floor ${fl:.0f}, Topstep at ${ts:,.0f}"
                          + ("" if tf is None else f", Tradeify at ${tf:,.0f}"))
                    ROUND3[nm] = plan(B=B, K=0, xA=xa, openA=1, floor25=fl, ts_floor25=fl, ts_on=ts, tf_on=tf, keep1="lu")
# round 4 (Dec 1 2026, with the opening drive at 0.05 ADR, where no plan of round 3 kept every start in money: 4 starts of
# Aug 2020 spent all $1,000 on 19 Lucid 25K evaluations without a payout): more start money, the careful start kept
ROUND4 = {"his ladder, $1k once": ROUND1["his ladder, $1k once"]}
for B in (1250, 1500, 2000):
    ROUND4[f"his ladder, ${B:,} once"] = plan(B=B)
    for xa in (2000.0, 3000.0):
        for tf in (None, 15000.0):
            nm = f"${B}, careful to ${xa:,.0f}, floor $500, Topstep at $3,000" + ("" if tf is None else f", Tradeify at ${tf:,.0f}")
            ROUND4[nm] = plan(B=B, K=0, xA=xa, openA=1, floor25=500.0, ts_floor25=500.0, ts_on=3000.0, tf_on=tf, keep1="lu")
# round 5 (Dec 1 2026, drive at 0.05): at 0.05 his ladder with only a floor ran out far less than at 0.10 ($1,000, floor
# $500: 8 of 205), so his ladder with a floor and more start money, no careful start
ROUND5 = {"his ladder, $1k once": ROUND1["his ladder, $1k once"]}
for B in (1000, 1250, 1500, 2000):
    for fl in (500.0, 750.0, 1000.0):
        ROUND5[f"${B:,} once, floor ${fl:,.0f}"] = plan(B=B, floor25=fl, ts_floor25=fl)
PLANS = {**ROUND1, **ROUND2, **ROUND3, **ROUND4, **ROUND5}


def summarize(rows, names):
    out = []
    for nm in names:
        R = [r for r in rows if r["plan"] == nm]
        pct = lambda v, q: round(float(np.percentile(v, q)))  # noqa: E731
        y1 = [r["made_12"] for r in R]
        y2 = [r["made_24"] - r["made_12"] for r in R]
        y3 = [r["made_36"] - r["made_24"] for r in R]
        t3 = [r["made_36"] for r in R]
        fp = [r["first_payout_month"] for r in R if r["first_payout_month"] != ""]
        row = dict(plan=nm, start_money=PLANS[nm]["B"], starts=len(R), out_of_money=sum(r["out_of_money"] for r in R),
                   out_tuning=sum(r["out_of_money"] for r in R if not r["held_out"]),
                   out_held_out=sum(r["out_of_money"] for r in R if r["held_out"]),
                   held_out_starts=sum(r["held_out"] for r in R),
                   out_months=" ".join(f"{r['start']}:m{r['out_month']}" for r in R if r["out_of_money"]))
        for y, v in ((1, y1), (2, y2), (3, y3)):
            row.update({f"y{y}_p25": pct(v, 25), f"y{y}_median": pct(v, 50), f"y{y}_p75": pct(v, 75)})
        row.update(total36_p10=pct(t3, 10), total36_p25=pct(t3, 25), total36_median=pct(t3, 50), total36_p75=pct(t3, 75),
                   held_out_total36_median=pct([r["made_36"] for r in R if r["held_out"]], 50),
                   deepest_fall_median=pct([r["deepest_fall"] for r in R], 50), deepest_fall_worst=round(min(r["deepest_fall"] for r in R)),
                   first_payout_month_median=round(float(np.median(fp)), 1) if fp else "",
                   paused_pct_median=float(np.median([r["paused_pct"] for r in R])))
        out.append(row)
        print({k: v for k, v in row.items() if k != "out_months"}, flush=True)
    return out


def main(fd, out, rnd="1"):
    PS._init("fut", fd)
    S = PS._S["S"]
    ks = PS.starts(S, PS.FUT_FIRST, "2023-11", every=5)
    names = list({"1": ROUND1, "2": ROUND2, "3": ROUND3, "4": ROUND4, "5": ROUND5}[rnd])
    jobs = [(nm, k) for nm in names for k in ks]
    with get_context("fork").Pool(4) as p:
        rows = p.map(run, jobs, chunksize=8)
    os.makedirs(out, exist_ok=True)
    summ = summarize(rows, names)
    FL.write(os.path.join(out, f"round{rnd}_runs.csv"), rows)
    FL.write(os.path.join(out, f"round{rnd}_summary.csv"), summ)


def heldout(out):
    """The held-out check: plans that never ran out on the tuning starts (Dec 2019 - Nov 2022), ranked by their typical
    3-year total there, and how each did on the held-out starts (Dec 2022 - Nov 2023). Writes heldout.csv."""
    rows = []
    for rnd in ("1", "2", "3", "4", "5"):
        f = os.path.join(out, f"round{rnd}_runs.csv")
        if os.path.exists(f):
            rows += [r for r in csv.DictReader(open(f))]
    by = {}
    for r in rows:
        by.setdefault(r["plan"], {})[r["start"]] = r   # a plan in two rounds is the same runs
    res = []
    for nm, d in by.items():
        R = list(d.values())
        row = dict(plan=nm)
        for part, sel in (("tuning", "0"), ("held_out", "1")):
            X = [r for r in R if r["held_out"] == sel]
            m = lambda key: np.array([float(r[key]) for r in X])  # noqa: E731
            y1, y2, y3 = m("made_12"), m("made_24") - m("made_12"), m("made_36") - m("made_24")
            row.update({f"{part}_starts": len(X), f"{part}_out": sum(r["out_of_money"] == "1" for r in X),
                        f"{part}_y1": round(float(np.median(y1))), f"{part}_y2": round(float(np.median(y2))),
                        f"{part}_y3": round(float(np.median(y3))), f"{part}_total36_median": round(float(np.median(m("made_36")))),
                        f"{part}_total36_p25": round(float(np.percentile(m("made_36"), 25)))})
        res.append(row)
    res.sort(key=lambda r: (r["tuning_out"] > 0, -r["tuning_total36_median"]))
    FL.write(os.path.join(out, "heldout.csv"), res)
    for r in res[:25]:
        print(r, flush=True)


if __name__ == "__main__":
    if sys.argv[3:] == ["heldout"]:
        heldout(sys.argv[2])
    else:
        main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "1")
