#!/usr/bin/env python3
"""A Lucid 25K / 50K strategy from the overnight drift (asked Dec 2 2026). Designed and picked on 2019-22 only.

usage: python3 -I drift_prop.py NIGHTS_PKL OUT_DIR [test]
  NIGHTS_PKL: the Globex nights (18:00 ET reopen -> next 09:30 ET open) as 1-minute paths, built from the user's NQ
  1-minute files by the scratch step that also wrote overnight200g_trades.csv; fields entry_t, f_daily (last RTH close
  above the daily 200 EMA), adr (mean full-session range of the 14 sessions before), t, o, h, l, c.

What 2019-22 showed (hours.py, above-EMA nights, mean move per hour in % of ADR): the drift sits in 18:00-03:00 ET
(+2.5% of ADR in all), 03:00-07:00 adds about nothing, and 07:00-09:30 gives back -0.7%. Every t-statistic is below
2.3, so the hour split is weak evidence; the variants below are the whole list, fixed before any run:
  exit 03:00, 07:00 or 09:30 ET  x  stop 0.25 or 0.50 ADR below entry  x  wide-night filter off / on
  (on = skip the night when ADR > 1.25 x its median over the previous 250 nights) = 12 variants.
Always: long only, enter at the 18:00 reopen (Sunday-Thursday), only above the daily 200 EMA. Contracts: floor(20% of
the max loss / (stop in $ per MNQ)), at least 1 (the night is skipped if even 1 MNQ risks more than 40% of the max loss).
Stop fills 1 tick past the stop or at a worse gap open; costs $2 a round trip per MNQ ($1 + 1 tick a side).
Lucid Flex: 25K target $1,250, max loss $1,000, $100 qualifying days, payout cap $1,000, eval $50.30; 50K target
$3,000, max loss $2,000, $150 days, cap $2,000, eval $88.20; the 50% add-on +$10 (best day <= 50% of profit instead of
40%). Max loss trails end-of-day up to +$100 and is breached by a night's lowest mark; a payout needs 5 qualifying
days, profit >= $1,000 and above the level after the last payout, takes min(cap, max($500, half)); 4 payouts end the
account. Net per eval = 90% of payouts - fee. Starts every night; eval and funded each get a year; the design runs
stop at Dec 31 2022, the test runs start in 2023 and use data to Nov 27 2026.
Writes drift_prop_design.csv (2019-22, all 12 variants x 4 accounts) and, with "test", drift_prop_test.csv (the pick
per account, 2023-26, run once).
"""
import os
import pickle
import sys

import numpy as np
import pandas as pd

PV, COST, TICK = 2.0, 2.0, 0.25
ACCTS = {"25K": dict(target=1250, mll=1000, qday=100, paycap=1000, fee=50.30, pc=0.4),
         "25K add-on": dict(target=1250, mll=1000, qday=100, paycap=1000, fee=60.30, pc=0.5),
         "50K": dict(target=3000, mll=2000, qday=150, paycap=2000, fee=88.20, pc=0.4),
         "50K add-on": dict(target=3000, mll=2000, qday=150, paycap=2000, fee=98.20, pc=0.5)}
EXITS = {"03:00": 180, "07:00": 420, "09:30": 570}
STOPS = (0.25, 0.50)
WIDE = (False, True)
LOCK = 100.0


def night_trades(nights, exit_min, stop_k, wide):
    """Per night: (entry time, pts per MNQ after slippage excl. commission, lowest mark pts, stop pts) or skipped."""
    adr = np.array([x["adr"] for x in nights])
    med = pd.Series(adr).rolling(250, min_periods=120).median().shift(1).values
    out = []
    for i, x in enumerate(nights):
        if not x["f_daily"]:
            continue
        if wide and not np.isnan(med[i]) and x["adr"] > 1.25 * med[i]:
            continue
        t = pd.DatetimeIndex(x["t"])
        mm = t.hour * 60 + t.minute
        after_mid = t >= x["entry_t"].normalize() + pd.Timedelta(days=1)
        k = np.where(after_mid & (mm >= exit_min))[0]
        j = k[0] if len(k) else len(t)                     # exit at this minute's open (or the 09:30 open)
        E = x["o"][0] + TICK
        sd = stop_k * x["adr"]
        stp = E - sd
        hit = np.where(x["l"][:j] <= stp)[0]
        if len(hit):
            q = hit[0]
            px = min(x["o"][q], stp) - TICK
            low = px - E
            pts = px - E
        else:
            px = (x["o"][j] if j < len(x["o"]) else x["o"][-1]) - TICK
            low = min(x["l"][:j].min() - E, px - E) if j else px - E
            pts = px - E
        out.append((x["entry_t"], pts, low, sd))
    return out


def sim(tr, A, t_end, d_end=None):
    """Rolling starts over the nights in tr (list of (t, pts, low, sd)); returns per-start dicts."""
    t = np.array([a[0] for a in tr], dtype="datetime64[ns]")
    risk = 0.2 * A["mll"]
    n = np.array([max(1, int(risk // (a[3] * PV))) for a in tr])
    ok = np.array([a[3] * PV <= 2 * risk for a in tr])
    pnl = np.where(ok, n * (np.array([a[1] for a in tr]) * PV - COST), 0.0)
    low = np.where(ok, n * (np.array([a[2] for a in tr]) * PV - COST), 0.0)
    yr = np.timedelta64(365, "D")
    d_end = t_end if d_end is None else d_end
    res = []
    for i0 in range(len(t)):
        if t[i0] > t_end:
            break
        # eval
        eq = peak = best = 0.0
        status, i = "open", i0
        while i < len(t) and t[i] <= min(d_end, t[i0] + yr):
            fl = LOCK if peak >= A["mll"] + LOCK else peak - A["mll"]
            if eq + low[i] <= fl:
                status = "fail"
                break
            eq += pnl[i]
            best = max(best, pnl[i])
            peak = max(peak, eq)
            i += 1
            if eq >= max(A["target"], best / A["pc"]):
                status = "pass"
                break
        r = dict(start=pd.Timestamp(t[i0]), eval=status, days=(t[min(i, len(t) - 1)] - t[i0]) / np.timedelta64(1, "D"),
                 funded="", payouts=0, paid=0.0)
        if status == "pass" and i < len(t):
            f0 = t[i]
            eq = peak = after = paid = 0.0
            q = npay = 0
            fs = "open"
            while i < len(t) and t[i] <= min(d_end, f0 + yr):
                fl = LOCK if (npay or peak >= A["mll"] + LOCK) else peak - A["mll"]
                if eq + low[i] <= fl:
                    fs = "blown"
                    break
                eq += pnl[i]
                peak = max(peak, eq)
                q += pnl[i] >= A["qday"]
                if q >= 5 and eq >= 1000 and eq > after:
                    amt = min(A["paycap"], max(500.0, 0.5 * eq))
                    eq -= amt
                    after = eq
                    paid += amt
                    npay += 1
                    q = 0
                    if npay >= 4:
                        fs = "done"
                        break
                i += 1
            r.update(funded=fs, payouts=npay, paid=paid)
        r["net"] = 0.9 * r["paid"] - A["fee"]
        res.append(r)
    return res


def summarize(R):
    p = R[R["eval"] == "pass"]
    return dict(starts=len(R), pass_pct=round(100 * len(p) / len(R), 1),
                median_days_to_pass=float(p.days.median()) if len(p) else np.nan,
                funded_paid_pct=round(100 * (p.payouts > 0).mean(), 1) if len(p) else np.nan,
                funded_blown_pct=round(100 * (p.funded == "blown").mean(), 1) if len(p) else np.nan,
                four_payouts_pct=round(100 * (p.funded == "done").mean(), 1) if len(p) else np.nan,
                paid_per_funded=round(float(p.paid.mean())) if len(p) else 0,
                net_per_eval=round(float(R.net.mean()), 1), median_net=round(float(R.net.median()), 1))


def main(pkl, out, test=False):
    nights = pickle.load(open(pkl, "rb"))
    nights = [x for x in nights if x["entry_t"] >= pd.Timestamp("2019-12-01")]
    rows = []
    D_END = np.datetime64("2022-12-31")
    design = [x for x in nights if x["entry_t"] < pd.Timestamp("2023-01-01")]
    for ex, em in EXITS.items():
        for sk in STOPS:
            for w in WIDE:
                tr = night_trades(design, em, sk, w)
                ppc = np.mean([a[1] * PV - COST for a in tr])
                for an, A in ACCTS.items():
                    R = pd.DataFrame(sim(tr, A, D_END))
                    rows.append(dict(exit=ex, stop_adr=sk, wide_filter=w, account=an, nights=len(tr),
                                     per_mnq_night=round(ppc, 2), **summarize(R)))
    S = pd.DataFrame(rows)
    os.makedirs(out, exist_ok=True)
    S.to_csv(os.path.join(out, "drift_prop_design.csv"), index=False)
    pd.set_option("display.width", 250)
    print(S.to_string(index=False))
    if not test:
        return
    picks = S.loc[S.groupby("account").net_per_eval.idxmax()]
    trows = []
    T_END = np.datetime64("2026-11-28")
    test_n = [x for x in nights if x["entry_t"] >= pd.Timestamp("2023-01-01")]
    for p in picks.itertuples():
        tr = night_trades(test_n, EXITS[p.exit], p.stop_adr, p.wide_filter)
        R = pd.DataFrame(sim(tr, ACCTS[p.account], np.datetime64("2025-11-28"), T_END))  # starts to Nov 2025
        trows.append(dict(exit=p.exit, stop_adr=p.stop_adr, wide_filter=p.wide_filter, account=p.account,
                          per_mnq_night=round(np.mean([a[1] * PV - COST for a in tr]), 2),
                          design_net_per_eval=p.net_per_eval, **summarize(R)))
        R.to_csv(os.path.join(out, f"drift_prop_test_runs_{p.account.replace(' ', '_')}.csv"), index=False)
    T = pd.DataFrame(trows)
    T.to_csv(os.path.join(out, "drift_prop_test.csv"), index=False)
    print(T.to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], len(sys.argv) > 3 and sys.argv[3] == "test")
