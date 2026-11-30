#!/usr/bin/env python3
"""Your friend's ladder (his plan of Nov 25 2026, as you described it on Nov 30) in plan_search.py's account pools, on
your MNQ file with the S&P 500 futures input.

usage: python3 -I friend_ladder.py FUT_DATA_DIR OUT_DIR [--pause]

The ladder as modelled. The amounts are from his Nov 25 plan; what it does not pin down is marked [assumed]:
  1. Lucid 25K evals (40% rule, $50.30) paid from your own pocket, K a calendar month (K = 1, 2 or 3), up to 5 Lucid
     25Ks open at once, until the first payout. The business starts at $0 and goes below it by what you put in.
  2. From the first payout, payouts pay for everything (30% of each set aside for tax, as in your plan): a new Lucid 25K
     whenever the spare cash is at least $90.
  3. Topstep 25K (Labs Static: $75 once, at most 5 bought a month) once 5 Lucid 25Ks have been open at once [assumed
     trigger; his plan says about Jul 2027]: one bought when the spare cash is at least $225 with $500 kept on hand.
  4. Reserve evals (each firm up to 5 funded + 5 evals instead of 5 accounts) once 5 Topstep accounts have been open at
     once [assumed trigger; his plan says about Sep-Oct 2027].
  5. 50Ks for every new eval (Lucid 50K with the add-on [assumed], Topstep 50K on the No Activation Fee path) once the
     spare cash reaches $3,000 [his $3k business reserve; the trigger is assumed], each bought keeping $3,000 on hand.
  6. 150Ks for every new eval (Topstep 150K; Lucid 150K at the assumed $226.10, 40% rule) once all 5 Topstep XFAs are
     50Ks and the spare cash reaches $5,400 (his amount), each bought keeping $5,400 on hand.
  Reading "reserve first" instead keeps $3,000 on hand for every purchase from the first payout on (his "keep a $3k
  business reserve" before "pay for evals"), $5,400 from the 150K step.
  Left out: the third firm (its rules are not known) and his skipping of the overnight trade in funded accounts; every
  account trades the indicator's defaults (the overnight trade kept, the book's three legs).
  Restart: when nothing is trading and the spare cash cannot pay for a new eval under these rules, the ladder starts
  over at step 1: Lucid 25K evals from your pocket, K a month, until the next payout.
Starts every 5 sessions, Dec 2019 - Nov 2023 (205), each followed for 36 months.
Writes runs.csv (one row per start and version) and summary.csv.
--pause: the same, each version also with pause_test.py's pause rule (from the first payout, no purchase and no step
up while the spare cash made less than T over the last W sessions; "keep 1": a firm with nothing open may still buy
one) for W = 20, 40, 60 sessions and T = $0, -$500, -$1,500; writes pause_runs.csv and pause_summary.csv.
"""
import csv
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plan_search as PS  # noqa: E402
import topstep25k as T25  # noqa: E402
from account import EvalAccount, FundedAccount  # noqa: E402

CFG = PS.CFG
CFG["T25"] = dict(ek=T25.ek(), fk=T25.fk("standard"), monthly=0.0, flat=T25.PRICE, act=0.0)
LUCID = {25: "L25f", 50: "L50a", 150: "L150f"}
TOPSTEP = {25: "T25", 50: "T50n", 150: "T150n"}
H = 36
LINE = -250.0


def month(S, k):
    return str(np.datetime64(int(S.days[k]), "D"))[:7]


def run(args):
    K, reading, k0, *rest = args
    pause = rest[0] if rest else None
    hist, paused_n = [], 0
    held = False
    S = PS._S["S"]
    k_end = min(len(S.days), int(np.searchsorted(S.days, S.days[k0] + H * 30.44)))
    mo_of = lambda k: round(float((S.days[k] - S.days[k0]) / 30.44), 1)  # noqa: E731
    st = dict(spare=0.0, own=True, size=25, ts_on=False, reserve_evals=False)
    pools = {}
    fcfg = {}  # the account type of each funded account, by pool

    def start_ladder():
        pools["lu"] = PS.Pool(S, LUCID[25], 5, 5)
        pools["ts"] = PS.Pool(S, TOPSTEP[25], 0, 0)
        fcfg["lu"], fcfg["ts"] = [], []
        st.update(own=True, size=25, ts_on=False, reserve_evals=False)
    start_ladder()
    own_month, t25_month = {}, {}
    first_pay = None
    restarts, restart_months = 0, []
    low_before = low_after = 0.0
    below_after = None   # the first month the spare cash is below -$250 after the first payout
    fell_back = False    # ... after having been at $0 or above since the first payout
    back_above = False
    when = {}
    at = {}

    def keep_on_hand():
        if st["size"] == 150:
            return 5400.0
        if st["size"] == 50 or (reading == "reserve first"):
            return 3000.0
        return None   # the 25K stage of the thin reading: $90 (Lucid) and $225 with $500 on hand (Topstep)

    def need(name, p, c):
        price = CFG[c]["flat"] + CFG[c]["monthly"] + sum(CFG[e[1]]["monthly"] for e in p.evals)
        r = keep_on_hand()
        if r is not None:
            return price + r
        return max(90.0, price) if name == "lu" else max(225.0, price + 500.0)

    def can_buy(name, p, m):
        if not p.N or len(p.funded) + len(p.evals) + len(p.ready) >= p.total:
            return None
        c = p.cfg
        if c == "T25" and t25_month.get(m, 0) >= T25.PER_MONTH:
            return None
        if st["own"]:
            if name == "lu" and own_month.get(m, 0) < K:
                return "own"
            return None
        if held and len(p.funded) + len(p.evals) + len(p.ready) >= pause[2]:
            return None   # paused: a losing stretch
        return "biz" if st["spare"] >= need(name, p, c) else None

    for k in range(k0, k_end):
        d, m = S.days[k], month(S, k)
        held = bool(pause) and first_pay is not None and not st["own"] and len(hist) > pause[0] and \
            hist[-1] - hist[-1 - pause[0]] < pause[1]
        paused_n += held
        paid = 0.0
        for name in ("lu", "ts"):
            p = pools[name]
            while p.ready and len(p.funded) < p.N:
                c = p.ready.pop(0)
                p.funded.append(FundedAccount(S, **CFG[c]["fk"]))
                fcfg[name].append(c)
            how = can_buy(name, p, m)
            if how:
                c = p.cfg
                p.evals.append([EvalAccount(S, **CFG[c]["ek"]), c, int(d), 1])
                st["spare"] -= CFG[c]["flat"] + CFG[c]["monthly"]
                if how == "own":
                    own_month[m] = own_month.get(m, 0) + 1
                if c == "T25":
                    t25_month[m] = t25_month.get(m, 0) + 1
            keep, kc = [], []
            for f, c in zip(p.funded, fcfg[name]):
                evn, amt = f.step(d)
                if amt > 0:
                    st["spare"] += PS.SPLIT * amt * (1 - PS.TAX)
                    paid += amt
                if evn is None:
                    keep.append(f)
                    kc.append(c)
            p.funded, fcfg[name] = keep, kc
            keep = []
            for item in p.evals:
                e, c, d0, n = item
                mm = CFG[c]["monthly"]
                while mm and int(d) >= d0 + 30 * n:
                    st["spare"] -= mm
                    n += 1
                item[3] = n
                res = e.step(d)
                if res == "pass":
                    p.ready.append(c)
                elif res is None:
                    keep.append(item)
            p.evals = keep
        if paid > 0:
            if first_pay is None:
                first_pay = mo_of(k)
            st["own"] = False
        sp = st["spare"]
        hist.append(sp)
        if first_pay is None:
            low_before = min(low_before, sp)
        else:
            low_after = min(low_after, sp)
            if sp >= 0:
                back_above = True
            if sp < LINE and below_after is None:
                below_after = (mo_of(k), str(np.datetime64(int(d), "D")))
                fell_back = back_above
        for mo in (12, 24, 36):
            if (S.days[k] - S.days[k0]) / 30.44 <= mo:
                at[mo] = sp
        if st["own"]:
            continue
        lu, ts = pools["lu"], pools["ts"]
        if held:   # paused: no step up, and no restart (with nothing trading the check clears after W sessions)
            continue
        open_n = lambda p: len(p.funded) + len(p.evals) + len(p.ready)  # noqa: E731
        if not st["ts_on"] and open_n(lu) >= 5:
            ts.N, ts.total = 5, 5
            st["ts_on"] = True
            when.setdefault("topstep", mo_of(k))
        if st["ts_on"] and not st["reserve_evals"] and open_n(ts) >= 5:
            lu.total = ts.total = 10
            st["reserve_evals"] = True
            when.setdefault("reserve_evals", mo_of(k))
        if st["size"] == 25 and st["ts_on"] and sp >= 3000.0:
            st["size"] = 50
            lu.cfg, ts.cfg = LUCID[50], TOPSTEP[50]
            when.setdefault("50k", mo_of(k))
        if st["size"] == 50 and len(fcfg["ts"]) >= 5 and all(c == TOPSTEP[50] for c in fcfg["ts"]) and sp >= 5400.0:
            st["size"] = 150
            lu.cfg, ts.cfg = LUCID[150], TOPSTEP[150]
            when.setdefault("150k", mo_of(k))
        # nothing trading and nothing affordable: the business has run out; the ladder starts over from your pocket
        if all(p.empty() for p in (lu, ts)) and not (can_buy("lu", lu, m) or can_buy("ts", ts, m)):
            restarts += 1
            restart_months.append(mo_of(k))
            start_ladder()
    return dict(K=K, reading=reading, pause=pause_name(pause), paused_pct=round(100.0 * paused_n / max(len(hist), 1), 1),
                start=str(np.datetime64(int(S.days[k0]), "D")),
                first_payout_month=first_pay if first_pay is not None else "",
                own_money_before_first_payout=round(-low_before, 2), lowest_after_first_payout=round(low_after, 2),
                below_250_after_first_payout=below_after[1] if below_after else "",
                below_250_month=below_after[0] if below_after else "", fell_back=int(fell_back),
                restarts=restarts, first_restart_month=restart_months[0] if restart_months else "",
                topstep_month=when.get("topstep", ""), k50_month=when.get("50k", ""), k150_month=when.get("150k", ""),
                made_12=round(at[12]), made_24=round(at[24]), made_36=round(at[36]))


PAUSES = [(w, t, 1) for w in (20, 40, 60) for t in (0.0, -500.0, -1500.0)]


def pause_name(pz):
    return "no pause" if not pz else f"keep 1: {pz[0]} sessions below ${pz[1]:,.0f}"


def summarize(rows, keys):
    summ = []
    for pz, r, K in keys:
        R = [x for x in rows if x["K"] == K and x["reading"] == r and x["pause"] == pz]
        pct = lambda v, q: round(float(np.percentile(v, q)))  # noqa: E731
        y1 = [x["made_12"] for x in R]
        y2 = [x["made_24"] - x["made_12"] for x in R]
        y3 = [x["made_36"] - x["made_24"] for x in R]
        own = [x["own_money_before_first_payout"] for x in R]
        fp = [x["first_payout_month"] for x in R if x["first_payout_month"] != ""]
        row = dict(pause=pz, reading=r, evals_a_month=K, starts=len(R),
                   first_payout_month_median=round(float(np.median(fp)), 1) if fp else "",
                   own_money_before_payout_median=pct(own, 50), own_money_before_payout_250_pct=round(100 * np.mean(np.array(own) >= 250), 1),
                   below_250_after_payout=sum(x["below_250_after_first_payout"] != "" for x in R),
                   below_250_after_payout_pct=round(100 * np.mean([x["below_250_after_first_payout"] != "" for x in R]), 1),
                   fell_back_below_250_pct=round(100 * np.mean([x["fell_back"] for x in R]), 1),
                   restarted=sum(x["restarts"] > 0 for x in R), restarted_pct=round(100 * np.mean([x["restarts"] > 0 for x in R]), 1),
                   paused_pct_median=float(np.median([x["paused_pct"] for x in R])))
        for y, v in ((1, y1), (2, y2), (3, y3)):
            row.update({f"y{y}_p25": pct(v, 25), f"y{y}_median": pct(v, 50), f"y{y}_p75": pct(v, 75)})
        for mo in (12, 24, 36):
            t = [x[f"made_{mo}"] for x in R]
            row.update({f"total{mo}_p10": pct(t, 10), f"total{mo}_p25": pct(t, 25), f"total{mo}_median": pct(t, 50), f"total{mo}_p75": pct(t, 75)})
        summ.append(row)
        print(row, flush=True)
    return summ


def write(path, rows):
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main(fd, out, with_pause=False):
    PS._init("fut", fd)
    S = PS._S["S"]
    ks = PS.starts(S, PS.FUT_FIRST, "2023-11", every=5)
    pauses = [None] + (PAUSES if with_pause else [])
    jobs = [(K, r, k, pz) for pz in pauses for r in ("thin", "reserve first") for K in (1, 2, 3) for k in ks]
    with get_context("fork").Pool(4) as p:
        rows = p.map(run, jobs, chunksize=8)
    os.makedirs(out, exist_ok=True)
    keys = [(pause_name(pz), r, K) for pz in pauses for r in ("thin", "reserve first") for K in (1, 2, 3)]
    summ = summarize(rows, keys)
    pre = "pause_" if with_pause else ""
    write(os.path.join(out, pre + "runs.csv"), rows)
    write(os.path.join(out, pre + "summary.csv"), summ)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], "--pause" in sys.argv)
