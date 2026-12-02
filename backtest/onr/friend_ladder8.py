#!/usr/bin/env python3
"""Your friend's order of steps (asked Dec 1 2026), with the start that came out best in friend_ladder7.py ("pocket pays
until the business has $2,000"), at the opening drive 0.05 and with the 50K fix.

usage: ONR_OD_K=0.05 python3 -I friend_ladder8.py FUT_DATA_DIR OUT_DIR

His order: Lucid 25Ks (1-5), then Topstep 25Ks (1-5), then Lucid 50Ks (1-5), then Topstep 50Ks (1-5), then Lucid 150Ks,
then Topstep 150Ks; a third firm (Tradeify) joins, probably in year 2.

The model (each step's trigger is ours; he gave the order, not the triggers):
  start     for the first 9 months one Lucid eval every 7 trading days (sessions). Your pocket pays (a Lucid 25K, $50.30)
            until the business's spare cash first reaches $2,000 after the first payout; from then on the business pays
            when it has $90 (Lucid 25K rule) or the eval's own rule at a bigger size, and the pocket fills only the gaps
            at the 25K stage. Topstep and Tradeify are bought by the business only.
  steps     "5 open" = 5 accounts of that firm at its current size, counting evaluations, passed and funded accounts.
              Topstep 25K on      when Lucid has 5 open (25K)
              Lucid -> 50K        when Topstep has 5 open (25K) and the spare cash is $3,000 or more
              Topstep -> 50K      when Lucid has 5 open at 50K and the spare cash is $3,000 or more
              Lucid -> 150K       when Topstep has 5 open at 50K and the spare cash is $5,400 or more
              Topstep -> 150K     when Lucid has 5 open at 150K and the spare cash is $5,400 or more
              Tradeify 25K on     at month 12 (year 2), if the scenario has it, and not before the first payout
              Tradeify -> 50K     when Tradeify has 5 open (25K) and Topstep is at 50K or more, cash $3,000 or more
              Tradeify -> 150K    when Tradeify has 5 open at 50K and Topstep is at 150K, cash $5,400 or more
            A firm's new evaluations are at its current size; accounts already open keep theirs. Each firm: 5 funded at
            once; 5 accounts open in all until Topstep has 5 open, then 5 funded + 5 evaluations (friend_ladder.py).
  buying    as friend_ladder.py "thin" with the 50K fix: at 25K the business buys when it has $90 (Lucid), $225 and
            $500 on hand after the price (Topstep), $150 (Tradeify); at 50K it keeps $3,000 on hand after the price, at
            150K $5,400; when that blocks, the firm buys its 25K under the 25K rule. One purchase a firm a session;
            Topstep 25K at most 5 a month. Topstep's monthly fees while a Combine is open are paid too.
  restart   nothing open at any firm and nothing affordable: the ladder starts over from your pocket (one Lucid 25K
            every 7 sessions until the next payout); "broke" = the spare cash was under $50.30 then.
  cash      90% of each payout to you, then the tax set-aside (TAX) is put aside; "made" = the spare cash after it.
  withdraw  optional: X taken out once, the first time the spare cash reaches X + $5,400 (so the business keeps a 150K's
            cushion); "made" then counts the business's cash only, and `with_withdrawal` adds X back.
Starts every 5 sessions, Dec 2019 - Nov 2023 (205), each 36 months; Tradeify at list prices (ladder_search.py).
Writes runs.csv and summary.csv.
"""
import csv
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import friend_ladder as FL  # noqa: E402
import ladder_search as LS  # noqa: E402   (adds Tradeify F25 / F50 / F150)
import plan_search as PS  # noqa: E402
import engine as E  # noqa: E402
import topstep25k as T25  # noqa: E402
from account import EvalAccount, FundedAccount  # noqa: E402

CFG = PS.CFG
FIRM = LS.FIRM          # {"lu": {25: "L25f", ...}, "ts": {...}, "tf": {...}}
H = 36
PACE = 7
CONFIGS = ("L25f", "L50a", "L150f", "T25", "T50n", "T150n", "F25", "F50", "F150")
LEVELS = (15000.0, 30000.0, 50000.0, 100000.0)

SCEN = {
    "his order":                      dict(tf=None, tax=0.30, wd=None),
    "his order, Tradeify year 2":     dict(tf=12, tax=0.30, wd=None),
    "his order, 38% tax":             dict(tf=None, tax=0.38, wd=None),
    "his order, Tradeify year 2, 38% tax": dict(tf=12, tax=0.38, wd=None),
}
for _x in LEVELS:
    for _tf in (None, 12):
        SCEN[f"take out ${_x / 1000:.0f}k" + (", Tradeify year 2" if _tf else "")] = dict(tf=_tf, tax=0.30, wd=_x)


def price(c):
    return CFG[c]["flat"] + CFG[c]["monthly"]


def run(args):
    name, k0 = args
    P = SCEN[name]
    tax = P["tax"]
    S = PS._S["S"]
    k_end = min(len(S.days), int(np.searchsorted(S.days, S.days[k0] + H * 30.44)))
    mo_of = lambda k: round(float((S.days[k] - S.days[k0]) / 30.44), 1)  # noqa: E731
    pools, fcfg, size, on = {}, {}, {}, {}
    st = dict(own=True, reserve=False)
    spare = 0.0
    own_total = 0.0
    latch = False
    last_lu = -10 ** 9
    t25_month = {}
    first_pay = None
    restarts, broke = 0, 0
    when = {}
    at, pre_at, gross_at, ev_at, own_at = {}, {}, {}, {}, {}
    gross = tax_cum = 0.0
    ev_n, ev_usd = {}, {}
    lvl = {x: None for x in LEVELS}
    withdrawn, wd_month = 0.0, None
    max_open = max_funded = 0
    low_after = 0.0

    def start_ladder():
        for f in ("lu", "ts", "tf"):
            pools[f] = PS.Pool(S, FIRM[f][25], 0, 0)
            fcfg[f] = []
            size[f] = 25
            on[f] = False
        pools["lu"].N, pools["lu"].total = 5, 5
        on["lu"] = True
        st.update(own=True, reserve=False)
    start_ladder()

    def open_n(p):
        return len(p.funded) + len(p.evals) + len(p.ready)

    def open_at(f):   # accounts of firm f at its current size
        c = FIRM[f][size[f]]
        return sum(x == c for x in fcfg[f]) + sum(e[1] == c for e in pools[f].evals) + sum(x == c for x in pools[f].ready)

    def need(f, c):
        p = pools[f]
        pr = price(c) + sum(CFG[e[1]]["monthly"] for e in p.evals)
        s = [k for k, v in FIRM[f].items() if v == c][0]
        if s == 150:
            return pr + 5400.0
        if s == 50:
            return pr + 3000.0
        return max(90.0, pr) if f == "lu" else (max(225.0, pr + 500.0) if f == "ts" else max(150.0, pr))

    def can_buy(f, k, m):
        p = pools[f]
        if not on[f] or open_n(p) >= p.total:
            return None
        if f == "lu" and (st["own"] or mo_of(k) < 9):
            if k - last_lu < PACE:
                return None
            if st["own"]:
                return ("pocket", FIRM["lu"][25])
            c = p.cfg
            if latch and spare >= need(f, c):
                return ("biz", c)
            if latch and size[f] > 25 and spare >= need(f, FIRM[f][25]):
                return ("biz", FIRM[f][25])
            return ("pocket", FIRM["lu"][25]) if size[f] == 25 or not latch else None
        if st["own"]:
            return None
        c = p.cfg
        if c == "T25" and t25_month.get(m, 0) >= T25.PER_MONTH:
            return None
        if spare >= need(f, c):
            return ("biz", c)
        if size[f] > 25:
            c25 = FIRM[f][25]
            if c25 == "T25" and t25_month.get(m, 0) >= T25.PER_MONTH:
                return None
            if spare >= need(f, c25):
                return ("biz", c25)
        return None

    for k in range(k0, k_end):
        d, m = S.days[k], FL.month(S, k)
        for f in ("lu", "ts", "tf"):
            p = pools[f]
            if not on[f]:
                continue
            while p.ready and len(p.funded) < p.N:
                c = p.ready.pop(0)
                p.funded.append(FundedAccount(S, **CFG[c]["fk"]))
                fcfg[f].append(c)
            b = can_buy(f, k, m)
            if b:
                how, c = b
                p.evals.append([EvalAccount(S, **CFG[c]["ek"]), c, int(d), 1])
                if how == "pocket":
                    own_total += price(c)
                else:
                    spare -= price(c)
                ev_n[c] = ev_n.get(c, 0) + 1
                ev_usd[c] = ev_usd.get(c, 0.0) + price(c)
                if f == "lu":
                    last_lu = k
                if c == "T25":
                    t25_month[m] = t25_month.get(m, 0) + 1
            keep, kc = [], []
            for fa, c in zip(p.funded, fcfg[f]):
                evn, amt = fa.step(d)
                if amt > 0:
                    spare += PS.SPLIT * amt * (1 - tax)
                    tax_cum += PS.SPLIT * amt * tax
                    gross += amt
                    if first_pay is None:
                        first_pay = mo_of(k)
                    st["own"] = False
                if evn is None:
                    keep.append(fa)
                    kc.append(c)
            p.funded, fcfg[f] = keep, kc
            keep = []
            for item in p.evals:
                e, c, d0, n = item
                mm = CFG[c]["monthly"]
                while mm and int(d) >= d0 + 30 * n:
                    spare -= mm
                    ev_usd[c] = ev_usd.get(c, 0.0) + mm
                    n += 1
                item[3] = n
                res = e.step(d)
                if res == "pass":
                    p.ready.append(c)
                elif res is None:
                    keep.append(item)
            p.evals = keep
        max_open = max(max_open, sum(open_n(pools[f]) for f in pools))
        max_funded = max(max_funded, sum(len(pools[f].funded) for f in pools))
        if first_pay is not None:
            low_after = min(low_after, spare)
            if not latch and spare >= 2000.0:
                latch = True
                when.setdefault("biz_2000", mo_of(k))
        for x in LEVELS:
            if lvl[x] is None and spare >= x:
                lvl[x] = mo_of(k)
        if P["wd"] and not withdrawn and spare >= P["wd"] + 5400.0:
            spare -= P["wd"]
            withdrawn, wd_month = P["wd"], mo_of(k)
        for mo in (12, 18, 24, 36):
            if (S.days[k] - S.days[k0]) / 30.44 <= mo:
                at[mo], pre_at[mo], gross_at[mo], ev_at[mo] = spare, spare + tax_cum, gross, sum(ev_usd.values())
                own_at[mo] = own_total
        if st["own"]:
            continue
        lu, ts, tf = pools["lu"], pools["ts"], pools["tf"]
        if not on["ts"] and open_at("lu") >= 5 and size["lu"] == 25:
            on["ts"] = True
            ts.N, ts.total = 5, (10 if st["reserve"] else 5)
            when.setdefault("topstep_25k", mo_of(k))
        if on["ts"] and not st["reserve"] and open_n(ts) >= 5:
            st["reserve"] = True
            for f in pools:
                if on[f]:
                    pools[f].total = 10
            when.setdefault("reserve_evals", mo_of(k))
        if P["tf"] is not None and not on["tf"] and mo_of(k) >= P["tf"]:
            on["tf"] = True
            tf.N, tf.total = 5, (10 if st["reserve"] else 5)
            when.setdefault("tradeify_25k", mo_of(k))
        steps = (("lu", 25, 50, on["ts"] and size["ts"] == 25 and open_at("ts") >= 5, 3000.0, "lucid_50k"),
                 ("ts", 25, 50, size["lu"] == 50 and open_at("lu") >= 5, 3000.0, "topstep_50k"),
                 ("lu", 50, 150, size["ts"] == 50 and open_at("ts") >= 5, 5400.0, "lucid_150k"),
                 ("ts", 50, 150, size["lu"] == 150 and open_at("lu") >= 5, 5400.0, "topstep_150k"),
                 ("tf", 25, 50, on["tf"] and open_at("tf") >= 5 and size["ts"] >= 50, 3000.0, "tradeify_50k"),
                 ("tf", 50, 150, open_at("tf") >= 5 and size["ts"] == 150, 5400.0, "tradeify_150k"))
        for f, s0, s1, cond, cash_min, tag in steps:
            if size[f] == s0 and on[f] and cond and spare >= cash_min:
                size[f] = s1
                pools[f].cfg = FIRM[f][s1]
                when.setdefault(tag, mo_of(k))
        if mo_of(k) >= 9 and all(pools[f].empty() for f in pools) and not any(can_buy(f, k, m) for f in pools):
            restarts += 1
            broke += spare < price(FIRM["lu"][25])
            when.setdefault("first_restart", mo_of(k))
            start_ladder()
    row = dict(scenario=name, start=str(np.datetime64(int(S.days[k0]), "D")), tax=tax, tradeify_from=P["tf"] or "",
               withdraw=P["wd"] or 0, withdrawn_month=wd_month if wd_month is not None else "",
               first_payout_month=first_pay if first_pay is not None else "", restarts=restarts, broke_restarts=broke,
               own_money=round(own_total, 2), lowest_after_first_payout=round(low_after),
               max_accounts_open=max_open, max_funded=max_funded)
    row.update({f"month_{t}": when.get(t, "") for t in ("biz_2000", "topstep_25k", "reserve_evals", "lucid_50k", "topstep_50k",
                                                       "lucid_150k", "topstep_150k", "tradeify_25k", "tradeify_50k",
                                                       "tradeify_150k", "first_restart")})
    row.update({f"cash_{x / 1000:.0f}k_month": lvl[x] if lvl[x] is not None else "" for x in LEVELS})
    for mo in (12, 18, 24, 36):
        row.update({f"made_{mo}": round(at[mo]), f"pre_tax_{mo}": round(pre_at[mo]), f"gross_{mo}": round(gross_at[mo]),
                    f"evals_{mo}": round(ev_at[mo]), f"own_{mo}": round(own_at[mo], 2)})
    row["with_withdrawal_36"] = round(at[36] + withdrawn)
    row.update({f"n_{c}": ev_n.get(c, 0) for c in CONFIGS})
    row.update({f"usd_{c}": round(ev_usd.get(c, 0.0)) for c in CONFIGS})
    return row


def pct(v, q):
    return round(float(np.percentile(v, q))) if len(v) else ""


def main(fd, out):
    PS._init("fut", fd)
    S = PS._S["S"]
    ks = PS.starts(S, PS.FUT_FIRST, "2023-11", every=5)
    jobs = [(n, k) for n in SCEN for k in ks]
    with get_context("fork").Pool(4) as p:
        rows = p.map(run, jobs, chunksize=8)
    os.makedirs(out, exist_ok=True)
    summ = []
    for n in SCEN:
        R = [r for r in rows if r["scenario"] == n]
        f = lambda c: np.array([float(r[c]) for r in R if r[c] != ""])  # noqa: E731
        y = {i: (f(f"made_{12 * i}") - (f(f"made_{12 * (i - 1)}") if i > 1 else 0)) for i in (1, 2, 3)}
        yp = {i: (f(f"pre_tax_{12 * i}") - (f(f"pre_tax_{12 * (i - 1)}") if i > 1 else 0)) for i in (1, 2, 3)}
        row = dict(scenario=n, drive_adr=E.OD_K, starts=len(R),
                   broke_pct=round(100 * float(np.mean([r["broke_restarts"] > 0 for r in R])), 1),
                   restarted_pct=round(100 * float(np.mean([r["restarts"] > 0 for r in R])), 1),
                   below_0_after_first_payout_pct=round(100 * float(np.mean([r["lowest_after_first_payout"] < 0 for r in R])), 1),
                   pocket_median=pct(f("own_money"), 50), pocket_p90=pct(f("own_money"), 90), pocket_max=round(float(f("own_money").max())),
                   first_payout_month_median=round(float(np.median(f("first_payout_month"))), 1),
                   max_accounts_open_median=pct(f("max_accounts_open"), 50), max_accounts_open_max=round(float(f("max_accounts_open").max())),
                   max_funded_median=pct(f("max_funded"), 50))
        for i in (1, 2, 3):
            row.update({f"y{i}_median": pct(y[i], 50), f"y{i}_p10": pct(y[i], 10),
                        f"y{i}_pre_tax_median": pct(yp[i], 50), f"y{i}_pre_tax_p10": pct(yp[i], 10)})
        row.update(total36_median=pct(f("made_36"), 50), total36_p10=pct(f("made_36"), 10),
                   with_withdrawal_36_median=pct(f("with_withdrawal_36"), 50), with_withdrawal_36_p10=pct(f("with_withdrawal_36"), 10),
                   pre_tax36_median=pct(f("pre_tax_36"), 50), gross36_median=pct(f("gross_36"), 50), evals36_median=pct(f("evals_36"), 50))
        for x in LEVELS:
            v = f(f"cash_{x / 1000:.0f}k_month")
            row.update({f"cash_{x / 1000:.0f}k_month_median": round(float(np.median(v)), 1) if len(v) else "",
                        f"cash_{x / 1000:.0f}k_month_p90": round(float(np.percentile(v, 90)), 1) if len(v) else "",
                        f"cash_{x / 1000:.0f}k_reached_pct": round(100 * len(v) / len(R), 1)})
        v = f("withdrawn_month")
        row.update(withdrawn_pct=round(100 * len(v) / len(R), 1),
                   withdrawn_month_median=round(float(np.median(v)), 1) if len(v) else "",
                   withdrawn_month_p90=round(float(np.percentile(v, 90)), 1) if len(v) else "")
        for t in ("biz_2000", "topstep_25k", "lucid_50k", "topstep_50k", "lucid_150k", "topstep_150k", "tradeify_25k",
                  "tradeify_50k", "tradeify_150k"):
            v = f(f"month_{t}")
            row[f"{t}_month_median"] = round(float(np.median(v)), 1) if len(v) else ""
        summ.append(row)
        print(row, flush=True)
    FL.write(os.path.join(out, "runs.csv"), rows)
    FL.write(os.path.join(out, "summary.csv"), summ)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
