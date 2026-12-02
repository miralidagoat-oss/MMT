#!/usr/bin/env python3
"""The Globex-only overnight trade (overnight200g.py) on prop accounts (asked Dec 2 2026).

usage: python3 -I overnight200_prop.py OUT_DIR      (reads OUT_DIR/overnight200g_trades.csv)

Rules as the ladder's configurations (friend_ladder8.CFG): Lucid 50K Flex with the 50% add-on, Lucid 150K Flex,
Topstep 50K and 150K. Max loss trails the end-of-day balance up to its lock (Lucid +$100, Topstep $0) and is breached
when a night's lowest 1-minute mark touches it (no stop on the trade). Eval passes at the end of a night with profit
>= max(target, best night / the firm's best-day share). Funded: a payout needs 5 nights of $150+ since the last one,
profit >= $1,000 and above the level after the last payout; it takes min(cap, max($500, half the profit)); the floor
then sits at the lock; Lucid stops after 4 payouts. Net per account = 90% of payouts - eval fees (Lucid one fee,
Topstep monthly until passed). Each start is one eval at a night from Dec 2019 to Nov 2024; the eval gets up to a
year, then the funded account a year. Contracts: 1, 2, 3 MNQ ($2 a round trip each: $1 + 1 tick a side); 1 NQ = 10 MNQ.
Writes overnight200_prop_runs.csv and overnight200_prop_summary.csv.
"""
import os
import sys

import numpy as np
import pandas as pd

ACCTS = {
    "Lucid 50K (add-on)": dict(target=3000, mll=2000, lock=100, pass_cons=0.5, paycap=2000, max_pay=4, fee=98.20, monthly=0),
    "Lucid 150K": dict(target=9000, mll=4500, lock=100, pass_cons=0.4, paycap=3000, max_pay=4, fee=226.10, monthly=0),
    "Topstep 50K": dict(target=3000, mll=2000, lock=0, pass_cons=0.55, paycap=2000, max_pay=10 ** 9, fee=0, monthly=95),
    "Topstep 150K": dict(target=9000, mll=4500, lock=0, pass_cons=0.55, paycap=5000, max_pay=10 ** 9, fee=0, monthly=229),
}
PV, COST = 2.0, 2.0
YEAR = pd.Timedelta(days=365)


def floor_of(peak, A):
    return A["lock"] if peak >= A["mll"] + A["lock"] else peak - A["mll"]


def run_eval(T, i0, n, A):
    pnl = peak = best = 0.0
    end = T.entry_t[i0] + YEAR
    for i in range(i0, len(T.pts)):
        if T.entry_t[i] > end:
            return "expired", i, T.entry_t[i]
        fl = floor_of(peak, A)
        if pnl + n * (T.low_pts[i] * PV - COST) <= fl:
            return "fail", i, T.exit_t[i]
        day = n * (T.pts[i] * PV - COST)
        pnl += day
        best = max(best, day)
        peak = max(peak, pnl)
        if pnl >= max(A["target"], best / A["pass_cons"]):
            return "pass", i, T.exit_t[i]
    return "open", len(T.pts), T.exit_t.iloc[-1]


def run_funded(T, i0, n, A):
    pnl = peak = 0.0
    after = 0.0
    q = npay = 0
    paid = 0.0
    if i0 >= len(T.pts):
        return "open", 0, 0.0
    end = T.entry_t[i0] + YEAR
    for i in range(i0, len(T.pts)):
        if T.entry_t[i] > end:
            return "survived", npay, paid
        fl = A["lock"] if npay else floor_of(peak, A)
        if pnl + n * (T.low_pts[i] * PV - COST) <= fl:
            return "blown", npay, paid
        day = n * (T.pts[i] * PV - COST)
        pnl += day
        peak = max(peak, pnl)
        q += day >= 150
        if q >= 5 and pnl >= 1000 and pnl > after:
            amt = min(A["paycap"], max(500.0, 0.5 * pnl))
            pnl -= amt
            after = pnl
            paid += amt
            npay += 1
            q = 0
            if npay >= A["max_pay"]:
                return "done", npay, paid
    return "open", npay, paid


def main(out):
    N = pd.read_csv(os.path.join(out, "overnight200g_trades.csv"), parse_dates=["entry_t", "exit_t"])
    rows = []
    for filt in ("f_daily", "f_every"):
        T0 = N[N[filt]].reset_index(drop=True)
        T = type("T", (), dict(entry_t=list(T0.entry_t), exit_t=T0.exit_t.reset_index(drop=True),
                               pts=T0.pts.values, low_pts=T0.low_pts.values))()
        nT = len(T0)
        starts = [i for i in range(nT) if T.entry_t[i] < pd.Timestamp("2024-12-01")]
        for an, A in ACCTS.items():
            for n in (1, 2, 3, 10):
                for i0 in starts:
                    ev, j, t_end = run_eval(T, i0, n, A)
                    months = max(1, int(np.ceil((t_end - T.entry_t[i0]).days / 30.4)))
                    fees = A["fee"] + A["monthly"] * months
                    r = dict(filter=filt, account=an, contracts=("1 NQ" if n == 10 else f"{n} MNQ"),
                             start=T.entry_t[i0], half="2019-22" if T.entry_t[i0].year <= 2022 else "2023-24",
                             eval=ev, eval_days=(t_end - T.entry_t[i0]).days, eval_nights=j - i0 + 1, fees=fees)
                    if ev == "pass":
                        fr, npay, paid = run_funded(T, j + 1, n, A)
                        r.update(funded=fr, payouts=npay, paid=paid)
                    else:
                        r.update(funded="", payouts=0, paid=0.0)
                    r["net"] = 0.9 * r["paid"] - fees
                    rows.append(r)
    R = pd.DataFrame(rows)
    R.to_csv(os.path.join(out, "overnight200_prop_runs.csv"), index=False)
    summ = []
    for (f, a, c, h), g in list(R.groupby(["filter", "account", "contracts", "half"])) + \
            [((f, a, c, "all"), g) for (f, a, c), g in R.groupby(["filter", "account", "contracts"])]:
        p = g[g["eval"] == "pass"]
        summ.append(dict(filter=f, account=a, contracts=c, starts=h, n=len(g),
                         pass_pct=round(100 * len(p) / len(g), 1),
                         median_days_to_pass=float(p.eval_days.median()) if len(p) else np.nan,
                         funded_paid_pct=round(100 * (p.payouts > 0).mean(), 1) if len(p) else np.nan,
                         funded_blown_pct=round(100 * (p.funded == "blown").mean(), 1) if len(p) else np.nan,
                         paid_per_funded=round(float(p.paid.mean())) if len(p) else 0,
                         net_per_eval_bought=round(float(g.net.mean())), median_net=round(float(g.net.median()))))
    S = pd.DataFrame(summ).sort_values(["filter", "account", "contracts", "starts"])
    S.to_csv(os.path.join(out, "overnight200_prop_summary.csv"), index=False)
    pd.set_option("display.width", 250)
    print(S[S["filter"] == "f_daily"].to_string(index=False))
    print(S[(S["filter"] == "f_every") & (S.starts == "all")].to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1])
