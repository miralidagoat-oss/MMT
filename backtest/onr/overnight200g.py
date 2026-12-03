#!/usr/bin/env python3
"""The overnight anomaly on NQ, Globex session only: buy at the 18:00 ET reopen, sell at the next 09:30 ET open, only
when the last RTH close was above the daily 200 EMA (asked Dec 2 2026; prop firms must be flat before the 5pm break).

usage: python3 -I overnight200g.py NQ1M_A NQ1M_B ES_5M_PARQUET PREP_FRESH_JSON OUT_DIR
Same files, rolls, EMA and costs as overnight200.py. Entry: the open of the session's first minute (18:00 ET, Sunday to
Thursday evenings); exit: the open of the next RTH day's 09:30 minute; sessions that do not open at 18:00 or have no
09:30 open are skipped. The vendor's rolls fall on an 18:00 open, so no trade spans one. The filter reads the last RTH
close (back-adjusted) against the 200-day EMA of RTH closes, both known before the reopen. Worst drawdown counts each
night's lowest 1-minute low between entry and exit (the mark a prop firm's drawdown sees), not only the exits.
Writes overnight200g_trades.csv, overnight200g_summary.csv, overnight200g_years.csv.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import overnight200 as O  # noqa: E402


def stats(p, low, pv, cost):
    net = p * pv - cost
    eq0 = np.r_[0, np.cumsum(net)[:-1]]                # equity before each trade
    worst = eq0 + np.minimum(low * pv - cost, net)      # lowest mark inside each trade
    peak = np.maximum.accumulate(np.r_[0, np.cumsum(net)])[:-1]
    dd = float(np.max(peak - worst)) if len(net) else 0.0
    ddx = float(np.max(np.maximum.accumulate(np.r_[0, np.cumsum(net)])[1:] - np.cumsum(net))) if len(net) else 0.0
    w, l = net[net > 0].sum(), -net[net < 0].sum()
    return dict(trades=len(net), net=round(float(net.sum())), per_trade=round(float(net.mean()), 2) if len(net) else 0,
                win_rate=round(100 * float((net > 0).mean()), 1) if len(net) else 0,
                pf=round(float(w / l), 2) if l else np.inf, worst_dd_intranight=round(dd), worst_dd_exits=round(ddx),
                worst_night=round(float((low * pv - cost).min())) if len(net) else 0)


def main(a, b, es_path, prep_path, out):
    d = O.load(a, b)
    rolls = O.nq_rolls(d, es_path, prep_path)
    rt, rv = rolls.opened_et.values, rolls.roll.values
    D = O.days(d)
    D["adj_close"] = D.close + np.array([rv[rt > x].sum() for x in D.close_t.values])
    D["ema_d"] = O.ema(D.adj_close.values)
    et = d.et.values
    mins = (d.et.dt.hour * 60 + d.et.dt.minute).values
    i18 = np.where(mins == 18 * 60)[0]
    t18 = et[i18]
    lo = d.low.values
    op = d.open.values
    rows = []
    open_idx = pd.Series(np.arange(len(d)), index=d.et)
    for dd_, r in D.iterrows():
        x = np.searchsorted(t18, r.open_t.to_datetime64()) - 1
        if x < 0:
            continue
        e_i = i18[x]
        if (r.open_t - pd.Timestamp(t18[x])) > pd.Timedelta(hours=16):   # the reopen must be this session's
            continue
        x_i = open_idx[r.open_t]
        prev = D[D.close_t < pd.Timestamp(t18[x])]
        if not len(prev):
            continue
        p = prev.iloc[-1]
        E = op[e_i]
        rows.append(dict(entry_t=pd.Timestamp(t18[x]), entry=E, exit_t=r.open_t, exit=r.open,
                         pts=r.open - E, low_pts=lo[e_i:x_i].min() - E,
                         last_close=p.adj_close, ema_d=p.ema_d))
    N = pd.DataFrame(rows)
    N = N[(N.entry_t >= O.START) & (N.entry_t < O.END)].reset_index(drop=True)
    assert N.ema_d.notna().all()
    N["f_daily"] = N.last_close > N.ema_d
    N["f_every"] = True
    summ, years = [], []
    for c in ("NQ", "MNQ"):
        pv, cost = O.PV[c], O.COST[c]
        for per, m in (("Dec 2019 - Nov 2026", np.ones(len(N), bool)), ("2019-22", (N.entry_t < O.SPLIT).values),
                       ("2023-26", (N.entry_t >= O.SPLIT).values)):
            for f, nm in (("f_daily", "above daily 200 EMA"), ("f_every", "every night")):
                k = m & N[f].values
                summ.append(dict(contract=c, period=per, version=nm, **stats(N.pts.values[k], N.low_pts.values[k], pv, cost)))
        for y in range(2019, 2027):
            m = (N.entry_t.dt.year == y).values
            for f, nm in (("f_daily", "above daily 200 EMA"), ("f_every", "every night")):
                k = m & N[f].values
                years.append(dict(contract=c, year=y, version=nm, **stats(N.pts.values[k], N.low_pts.values[k], pv, cost)))
    os.makedirs(out, exist_ok=True)
    N.to_csv(os.path.join(out, "overnight200g_trades.csv"), index=False)
    pd.DataFrame(summ).to_csv(os.path.join(out, "overnight200g_summary.csv"), index=False)
    pd.DataFrame(years).to_csv(os.path.join(out, "overnight200g_years.csv"), index=False)
    pd.set_option("display.width", 220)
    print(pd.DataFrame(summ).to_string())
    print(pd.DataFrame(years)[lambda x: x.contract == "NQ"].to_string())
    print("entry weekday counts:", N.entry_t.dt.day_name().value_counts().to_dict())


if __name__ == "__main__":
    main(*sys.argv[1:6])
