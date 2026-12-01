#!/usr/bin/env python3
"""The indicator's own backtest at the opening drive's 0.05 ADR (v2.7.4) next to 0.10 (v2.7.3), Dec 1 2026.

usage: python3 -I ind_k05.py DATA_DIR OUT_DIR

report50k.py's continuous funded book (each session traded by a fresh Lucid 50K funded account: $1,200 day budget,
round(700 / ADR) MNQ, $1.00 commission; overnight reversion, opening-drive pyramid, IB breakout with the drive; the ORB
leg is off, as on Auto until the PLAN box) on the MNQ futures file with the S&P 500 futures input, Dec 2019 - Nov 2026.
Only the drive threshold differs between the two runs. Max drawdown = the largest fall of the cumulative daily P&L.
Writes OUT_DIR/ind_k05.csv (overall, by window, by year and by leg).
"""
import csv
import os
import sys

os.environ.setdefault("ONR_NQ_FILE", "NQFUT.npz")
os.environ.setdefault("ONR_NQ_TF", "5")
os.environ.setdefault("ONR_EVAL_FEE_50K", "88.20")
os.environ.setdefault("ONR_EVAL_CONS", "0.5")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import engine as E  # noqa: E402
import report50k as R  # noqa: E402

LEGS = {"on": "overnight", "pyr": "pyramid", "ib": "IB"}


def stats(rec, days):
    p = np.array([x[3] for x in rec])
    if not len(p):
        return dict(trades=0)
    w, lo = p[p > 0], p[p <= 0]
    by = {}
    for d, _, _, v in rec:
        by[d] = by.get(d, 0.0) + v
    cum = np.cumsum([by.get(d, 0.0) for d in days])
    dd = float(np.max(np.maximum.accumulate(np.concatenate([[0.0], cum]))[1:] - cum))
    return dict(trades=len(p), win_pct=round(100 * len(w) / len(p), 1),
                profit_factor=round(w.sum() / -lo.sum(), 2) if lo.sum() < 0 else "",
                net_usd=round(float(p.sum())), avg_trade_usd=round(float(p.mean()), 1), max_drawdown_usd=round(dd))


def main(dd, out):
    S = R.build(dd)
    days = S.days[int(np.searchsorted(S.days, np.datetime64("2019-12-20").astype(int))):]
    split = np.datetime64("2022-12-01").astype(int)
    rows = []
    for k in (0.10, 0.05):
        E.OD_K = k
        rec = R.book(days)
        add = lambda part, sel_rec, sel_days: rows.append(dict(drive_adr=k, part=part, **stats(sel_rec, sel_days)))  # noqa: E731
        add("all Dec 2019 - Nov 2026", rec, days)
        add("Dec 2019 - Nov 2022 (tuning)", [x for x in rec if x[0] < split], days[days < split])
        add("Dec 2022 - Nov 2026 (held out)", [x for x in rec if x[0] >= split], days[days >= split])
        last5 = np.datetime64("2021-11-15").astype(int)
        add("last 5 years (Nov 15 2021 -)", [x for x in rec if x[0] >= last5], days[days >= last5])
        for y in sorted({R.year(d) for d in days}):
            yd = days[np.array([R.year(d) == y for d in days])]
            add(str(y), [x for x in rec if R.year(x[0]) == y], yd)
        for g, name in LEGS.items():
            add("leg: " + name, [x for x in rec if x[1] == g], days)
        print(k, rows[-len(LEGS) - 11:], flush=True)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "ind_k05.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()) + [f for f in rows[-1] if f not in rows[0]])
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
