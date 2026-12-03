#!/usr/bin/env python3
"""The overnight anomaly on NQ: buy at the RTH close, sell at the next RTH open, only above the 200 EMA (asked Dec 2 2026).

usage: python3 -I overnight200.py NQ1M_A NQ1M_B ES_5M_PARQUET PREP_FRESH_JSON OUT_DIR
  NQ1M_A / NQ1M_B  the user's NQ front-contract 1-minute files (Nov 2018 - Nov 2022, Nov 2022 - Nov 2026; UTC labels)
  ES_5M_PARQUET    ES front-contract 5-minute bars and PREP_FRESH_JSON its rolls (used only to find NQ's rolls)

Trade: long 1 NQ at the close of the last RTH minute before 16:00 ET (12:59 on early closes), out at the open of the next
RTH day's 09:30 minute, weekends and holidays held. Filters, all known at the entry close:
- "daily EMA": that day's RTH close above the 200-day EMA of RTH closes (today's close included);
- "5-min EMA": the 15:55 five-minute bar's close above the 200-bar EMA of 5-minute closes (all session hours);
- "every night": no filter. Buy and hold: long 1 NQ throughout, rolled each quarter.
Both EMAs are seeded with the simple mean of their first 200 values and run on back-adjusted prices.
Rolls: the files are the front contract as traded, so the price jumps at the 18:00 ET open where the vendor switches
contract. NQ's roll night in each expiry month is the 18:00 open, day 5-22, whose gap is least explained by ES's
roll-adjusted move over the same halt (ES x NQ/ES price x 1.2); where the best and second-best nights are within 2x
of each other the ES roll date is used. The roll is that night's unexplained gap and is taken out of the hold.
Costs: $1 round trip a contract and 1 tick slippage each side (NQ $11 a trade, MNQ $2).
Writes overnight200_trades.csv, overnight200_summary.csv, overnight200_years.csv, overnight200_rolls.csv.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

PV = {"NQ": 20.0, "MNQ": 2.0}
COST = {"NQ": 1.0 + 2 * 0.25 * 20.0, "MNQ": 1.0 + 2 * 0.25 * 2.0}
START, END = pd.Timestamp("2019-12-02"), pd.Timestamp("2026-11-30")
SPLIT = pd.Timestamp("2023-01-01")


def load(a, b):
    x = pd.read_parquet(a)
    y = pd.read_parquet(b)
    d = pd.concat([x, y[y.time > x.time.max()]]).sort_values("time").reset_index(drop=True)
    assert d.time.is_unique
    d["et"] = d.time.dt.tz_convert("America/New_York").dt.tz_localize(None)
    return d


def halt_gaps(x):
    m = (x.et.dt.hour * 60 + x.et.dt.minute).values
    i = np.where(m == 18 * 60)[0]
    i = i[i > 0]
    return pd.DataFrame({"gap": x.open.values[i] - x.close.values[i - 1], "px": x.close.values[i - 1]},
                        index=pd.DatetimeIndex(x.et.values[i]))


def nq_rolls(d, es_path, prep_path):
    e = pd.read_parquet(es_path)
    e["et"] = e.time.dt.tz_convert("America/New_York").dt.tz_localize(None)
    esr = {pd.Timestamp(v["opened_et"]): v["gap"] for v in json.load(open(prep_path))["es_rolls"].values()}
    gn, ge = halt_gaps(d), halt_gaps(e)
    ge["adj"] = ge.gap - [esr.get(t, 0.0) for t in ge.index]
    j = gn.join(ge, rsuffix="_es", how="inner")
    j["res"] = j.gap - j.adj * (j.px / j.px_es) * 1.2
    mo, dy = j.index.month, j.index.day
    w = j[np.isin(mo, [3, 6, 9, 12]) & (dy >= 5) & (dy <= 22)].copy()
    w["ym"] = w.index.to_period("M")
    rows = []
    for ym, g in w.groupby("ym"):
        a = g.res.abs().sort_values(ascending=False)
        best = a.index[0]
        es_d = [t for t in esr if t.to_period("M") == ym]
        how = "largest unexplained gap"
        if len(a) > 1 and a.iloc[0] < 2 * a.iloc[1] and es_d and es_d[0] in g.index:
            best, how = es_d[0], "ES roll date (NQ ambiguous)"
        rows.append(dict(opened_et=best, roll=round(float(g.res[best]), 2), gap=float(g.gap[best]), how=how,
                         runner_up=round(float(g.res[a.index[1]]), 2) if len(a) > 1 else np.nan))
    return pd.DataFrame(rows)


def days(d):
    m = (d.et.dt.hour * 60 + d.et.dt.minute).values
    rth = d[(m >= 570) & (m < 960)].copy()
    rth["date"] = rth.et.dt.normalize()
    g = rth.groupby("date")
    out = pd.DataFrame({"open_t": g.et.first(), "open": g.open.first(), "close_t": g.et.last(), "close": g.close.last()})
    return out[out.open_t.dt.hour * 60 + out.open_t.dt.minute == 570]   # a real 09:30 open


def ema(v, n=200):
    out = np.full(len(v), np.nan)
    out[n - 1] = np.mean(v[:n])
    a = 2.0 / (n + 1)
    for i in range(n, len(v)):
        out[i] = a * v[i] + (1 - a) * out[i - 1]
    return out


def stats(p, pv, cost, hold_h=None, span_h=None):
    """p: points per trade (gross). Returns $ figures per contract."""
    net = p * pv - cost
    eq = np.cumsum(net)
    dd = float(np.max(np.maximum.accumulate(np.r_[0, eq])[1:] - eq)) if len(eq) else 0.0
    win, loss = net[net > 0].sum(), -net[net < 0].sum()
    r = dict(trades=len(net), net=round(float(net.sum())), per_trade=round(float(net.mean()), 2),
             win_rate=round(100 * float((net > 0).mean()), 1), pf=round(float(win / loss), 2) if loss else np.inf,
             worst_dd=round(dd))
    if hold_h is not None:
        r["time_in_market_pct"] = round(100 * hold_h / span_h, 1)
    return r


def main(a, b, es_path, prep_path, out):
    d = load(a, b)
    rolls = nq_rolls(d, es_path, prep_path)
    D = days(d)
    # back-adjust: every price before a roll moves by it
    rt = rolls.opened_et.values
    rv = rolls.roll.values

    def later_rolls(ts):
        return np.array([rv[rt > t].sum() for t in ts])
    D["adj_close"] = D.close + later_rolls(D.close_t.values)
    D["ema_d"] = ema(D.adj_close.values)
    # 5-minute bars, all hours, back-adjusted; EMA at the bar holding the RTH close
    b5 = d.set_index("et").close.resample("5min", label="left", closed="left").last().dropna()
    b5 = b5 + later_rolls(b5.index.values)
    e5 = pd.Series(ema(b5.values), index=b5.index)
    last5 = D.close_t.dt.floor("5min")
    D["ema_5"] = e5.reindex(last5.values).values
    D["adj_close5"] = b5.reindex(last5.values).values
    # nights
    N = pd.DataFrame({"entry_t": D.close_t.values[:-1], "entry": D.close.values[:-1], "exit_t": D.open_t.values[1:],
                      "exit": D.open.values[1:], "adj_close": D.adj_close.values[:-1], "ema_d": D.ema_d.values[:-1],
                      "adj_close5": D.adj_close5.values[:-1], "ema_5": D.ema_5.values[:-1],
                      "day_open": D.open.values[:-1]})
    N["roll"] = [rv[(rt > x) & (rt < y)].sum() for x, y in zip(N.entry_t.values, N.exit_t.values)]
    N["pts"] = N.exit - N.entry - N.roll
    N["hours"] = (N.exit_t - N.entry_t).dt.total_seconds() / 3600
    N = N[(N.entry_t >= START) & (N.entry_t < END)].reset_index(drop=True)
    assert N.ema_d.notna().all() and N.ema_5.notna().all()
    N["f_daily"] = N.adj_close > N.ema_d
    N["f_5min"] = N.adj_close5 > N.ema_5
    N["f_every"] = True
    span_h = (N.exit_t.iloc[-1] - N.entry_t.iloc[0]).total_seconds() / 3600
    # buy and hold: the RTH day legs (open->close, no roll inside) plus every night
    Din = D[(D.close_t >= N.entry_t.iloc[0]) & (D.close_t <= N.exit_t.iloc[-1])]
    day_pts = (Din.close - Din.open).iloc[1:]   # the first day's close is the entry
    summ, years = [], []
    for c in ("NQ", "MNQ"):
        pv, cost = PV[c], COST[c]
        for per, m in (("Dec 2019 - Nov 2026", np.ones(len(N), bool)), ("2019-22", (N.entry_t < SPLIT).values),
                       ("2023-26", (N.entry_t >= SPLIT).values)):
            for f, nm in (("f_daily", "above daily 200 EMA"), ("f_5min", "above 5-min 200 EMA"),
                          ("f_every", "every night")):
                k = m & N[f].values
                summ.append(dict(contract=c, period=per, version=nm,
                                 **stats(N.pts.values[k], pv, cost, N.hours.values[k].sum(), span_h * m.mean())))
            # buy and hold over the period: nights + days, 4 rolls a year charged at one round trip each
            nts = N.pts.values[m]
            dsel = day_pts[(day_pts.index >= N.entry_t[m].iloc[0].normalize()) &
                           (day_pts.index <= N.exit_t[m].iloc[-1].normalize())]
            seq = pd.concat([pd.Series(nts, index=N.entry_t[m].values),
                             pd.Series(dsel.values, index=Din.close_t.reindex(dsel.index).values)]).sort_index()
            nroll = int(((rt > N.entry_t[m].iloc[0]) & (rt < N.exit_t[m].iloc[-1])).sum())
            eq = np.cumsum(seq.values * pv)
            dd = float(np.max(np.maximum.accumulate(np.r_[0, eq])[1:] - eq))
            summ.append(dict(contract=c, period=per, version="buy and hold", trades=nroll + 1,
                             net=round(float(seq.sum() * pv - (nroll + 1) * cost)), per_trade=np.nan, win_rate=np.nan,
                             pf=np.nan, worst_dd=round(dd), time_in_market_pct=100.0))
        for y in range(2019, 2027):
            m = (N.entry_t.dt.year == y).values
            for f, nm in (("f_daily", "above daily 200 EMA"), ("f_5min", "above 5-min 200 EMA"),
                          ("f_every", "every night")):
                k = m & N[f].values
                years.append(dict(contract=c, year=y, version=nm, **stats(N.pts.values[k], pv, cost)))
            dy = day_pts[day_pts.index.year == y]
            years.append(dict(contract=c, year=y, version="buy and hold (gross)",
                              net=round(float((N.pts.values[m].sum() + dy.sum()) * pv))))
    os.makedirs(out, exist_ok=True)
    N.to_csv(os.path.join(out, "overnight200_trades.csv"), index=False)
    rolls.to_csv(os.path.join(out, "overnight200_rolls.csv"), index=False)
    pd.DataFrame(summ).to_csv(os.path.join(out, "overnight200_summary.csv"), index=False)
    pd.DataFrame(years).to_csv(os.path.join(out, "overnight200_years.csv"), index=False)
    pd.set_option("display.width", 200)
    print(rolls.to_string())
    print(pd.DataFrame(summ).to_string())
    print(pd.DataFrame(years)[lambda x: x.contract == "NQ"].to_string())


if __name__ == "__main__":
    main(*sys.argv[1:6])
