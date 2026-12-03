#!/usr/bin/env python3
"""month18_mnq.py: the plan without the pause, read at month 18 on your original MNQ file (Dec 2 2026). month18.py's
reading (Dec 2, the rebuild), on results_mnq_dec2/'s runs, which record month 18 since friend_ladder8.py does.

usage: python3 -I month18_mnq.py RESULTS_DIR > RESULTS_DIR/month18.txt   (RESULTS_DIR: results_mnq_dec2)

before tax = pre_tax_18 - own_18 (90% of payouts minus every eval and fee, minus what the pocket paid by month 18);
after tax = before tax less 30% of it when above $0; set-aside = made_18 - own_18 (the ladder's own, stricter reading).
Rows: friend_ladder8.py's "his order" (205 starts, every 5th session Dec 2019 - Nov 2023, no slippage, no edge cut);
forecast2.py's "1 + fills 0.75 tick" without the pause on the 2023 starts (the setup of month18.py's table); and the
forecast without the pause, its six runs weighted as forecast2.py does (edge 0 / 15 / 30% at 0.25 / 0.5 / 0.25, two
draws each), with forecast.wq's weighted percentiles. A start counts where it has 18 months (months_run >= 17.5).
Unweighted 80% ranges use np.percentile, as month18.py.
"""
import sys

import numpy as np
import pandas as pd

R = sys.argv[1]


def wq(vals, wts, q):                      # forecast.py's weighted quantile
    o = np.argsort(vals)
    v, w = np.asarray(vals)[o], np.asarray(wts)[o]
    c = (np.cumsum(w) - 0.5 * w) / w.sum()
    return float(np.interp(q, c, v))


def m(x):
    return ("-$" if x < 0 else "$") + f"{abs(x):,.0f}"


def readings(g):
    pre = (g.pre_tax_18 - g.own_18).to_numpy(float)
    net = pre - 0.3 * np.maximum(pre, 0.0)
    sa = (g.made_18 - g.own_18).to_numpy(float)
    return pre, net, sa


def cells(pre, net, sa, w=None):
    if w is None:                          # unweighted rows: np.percentile, as month18.py
        w = np.ones(len(pre))
        q = lambda v, p: float(np.percentile(v, 100 * p))  # noqa: E731
    else:                                  # the pooled forecast: forecast2.py's weighted quantile
        q = lambda v, p: wq(v, w, p)  # noqa: E731
    pc = lambda v, x: 100.0 * float(np.sum(w * (v >= x)) / w.sum())  # noqa: E731
    return (f"{m(q(pre, .5))} ({m(q(pre, .1))} - {m(q(pre, .9))}), {pc(pre, 35000):.0f}% / {pc(pre, 45000):.0f}% | "
            f"{m(q(net, .5))} ({m(q(net, .1))} - {m(q(net, .9))}), {pc(net, 35000):.0f}% / {pc(net, 45000):.0f}% | "
            f"{m(q(sa, .5))}, {pc(sa, 35000):.0f}%")


L = pd.read_csv(f"{R}/results_friend_ladder8_k05/runs.csv")
h = L[L.scenario == "his order"]
F = pd.read_csv(f"{R}/results_forecast_k05_nopause/forecast2_runs.csv", low_memory=False)
F = F[F.months_run >= 17.5]
print("| Month 18, no pause | Starts | Before tax: median (80% range), reach $35k / $45k "
      "| After tax: median (80% range), reach $35k / $45k | Set-aside reading: median, reach $35k |")
print("|---|---|---|---|---|")
for lab, g in (("Backtest, every 5th session Dec 2019 - Nov 2023", h),
               ("Backtest, Dec 2019 - Nov 2022 starts", h[h.start < "2022-12-01"]),
               ("Backtest, Dec 2022 - Nov 2023 starts", h[h.start >= "2022-12-01"])):
    print(f"| {lab} | {len(g)} | {cells(*readings(g))} |")
u = F[(F.scenario == "1 + fills 0.75 tick") & (F.start >= "2023-01-01") & (F.start < "2024-01-01")]
print(f"| 2023 starts, every session, 0.75 tick, no edge cut | {len(u)} | {cells(*readings(u))} |")
mix = [(0.25 / 2, "2 + late nights (draw 1)"), (0.25 / 2, "2b + late nights (draw 2)"),
       (0.5 / 2, "3 + edge cut 15% (draw 1)"), (0.5 / 2, "3b + edge cut 15% (draw 2)"),
       (0.25 / 2, "edge cut 30% (draw 1)"), (0.25 / 2, "edge cut 30% (draw 2)")]
parts = [(wt, F[F.scenario == sc]) for wt, sc in mix]
assert all(len(g) == len(parts[0][1]) > 0 for _, g in parts), [len(g) for _, g in parts]
pre = np.concatenate([readings(g)[0] for _, g in parts])
net = np.concatenate([readings(g)[1] for _, g in parts])
sa = np.concatenate([readings(g)[2] for _, g in parts])
w = np.concatenate([np.full(len(g), wt / len(g)) for wt, g in parts])
print(f"| The forecast: every session from Jan 2023, 0.75 tick, edge cut 0 / 15 / 30% | {len(parts[0][1])} | "
      f"{cells(pre, net, sa, w)} |")
own = h.own_18.median()
print(f"\npocket by month 18, backtest median: {m(own)}; forecast step-1 starts {u.start.min()} - {u.start.max()}")
