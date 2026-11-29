#!/usr/bin/env python3
"""The book on real NQ futures before the MNQ file: Jan 3 2017 - Jun 28 2019 (the user's NQ export, prep_nq1m.py).

usage: python3 -I nq1719.py NQ_DATA_DIR OUT_DIR
       python3 -I nq1719.py --vs-cfd NQ_DATA_DIR CFD_DATA_DIR OUT_DIR    # writes OUT_DIR/vs_cfd.csv (below)
  NQ_DATA_DIR  NQFUT.npz from prep_nq1m.py (NQ's front contract, 5-minute bars with volume, Dec 20 2016 - Jun 28 2019),
               a copy of it as NQFUT_V.npz (the name research7.py's loader reads), and SPXUSD.npz, the S&P input of the
               overnight score there: the S&P 500 CFD (HistData after spx_clock.py and fill_spx.py), since the S&P 500
               futures export starts on Nov 27 2019
Writes OUT_DIR/legs.json and legs.csv, OUT_DIR/pools.json and pools.csv.

NQ is the same index as MNQ; every leg is traded as MNQ at $2 a point with $1.00 a round turn, sized as the indicator
sizes it (round(350 x size / ADR) contracts in funded accounts). Nothing here was tuned on these years: every setting
is the indicator's (v2.7.2) and round 7's ORB leg as published.
- legs: each funded leg at 1 MNQ, no account rules, by year (2017, 2018, Jan - Jun 2019) and over the window: trades,
  dollars a trade, t on trades in R (the trade's dollars over its planned risk), years up, dollars a session; the
  overnight trade as built (score +/-0.7187, stop 0.5 ADR), the 09:35 pyramid, the IB (the drive's side on drive
  days), the 5-minute ORB leg (round 7's F1) and round 7's volatility breakout (F8, Crabel's stretch: stop orders at the
  open +/- 0.2 x stretch until 13:00, stop 0.25 ADR).
- pools: 5 funded + 5 evaluations, 12 start dates every 5 sessions from Jan 3 2017, run to Jun 28 2019 (2.5 years):
  net to you a year, the worst full year (2017 or 2018), the deepest drop, months with a payout; Topstep 50K (Standard
  payouts, No Activation Fee path), Lucid 50K with the add-on, Lucid 50K with the 40% rule, Lucid 25K with the 40%
  rule; each with and without the funded overnight trade; Topstep 50K also with the ORB leg; and every account with F8
  in place of the overnight trade (round 7's "on->F8", which passed rule 5Y in all three account types on the S&P 500
  futures input and failed with the Lucid add-on on the CFD input: reported here on years no decision used, not
  decided on). Evaluations trade as built. Every fee at the user's prices.
- vs_cfd (--vs-cfd; CFD_DATA_DIR holds NSXUSD.npz, HistData's Nasdaq-100 CFD in 1-minute bars, and SPXUSD.npz): the
  overnight trade (its funded form at 1 MNQ, check_proposals.overnight_trades) and the 5-minute ORB
  (check_proposals.orb_trades) on NQ futures and on the CFD made into 5-minute bars as check_orb_cfd5.py makes them, both
  with the same S&P 500 CFD input, session by session over Jan 3 2017 - Jun 28 2019: by year, the trades on each, the
  sessions both trade the same way and the opposite way, and each one's dollars at 1 MNQ (ORB: also R a trade).
"""
import csv
import json
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r7_accounts as X  # noqa: E402
import research4 as R4  # noqa: E402
import topstep_sim as T  # noqa: E402
from account import USER_ADDON, USER_EVAL  # noqa: E402
from engine import PV  # noqa: E402

FIRST, LAST = "2017-01-03", "2019-06-28"
PER = [("2017 - Jun 2019", "2017-01-01", "2019-12-31")]
FY = {"2017 - Jun 2019": ["2017", "2018"]}
BOOK, SKIP = ("on", "pyr", "ib"), ("pyr", "ib")
ACCTS = ("topstep", "lucid_addon", "lucid40", "lucid25_40")
VARS = {"keep": BOOK, "skip": SKIP, "keep+ORB": BOOK + ("F1",), "skip+ORB": SKIP + ("F1",), "F8 for overnight": ("F8",) + SKIP}


def kwargs(acct, legs):
    if acct == "topstep":
        ek, fk = T.ek(50), T.fk(50, "standard")
    elif acct == "lucid25_40":
        ek, fk = dict(R4.E_KW, size=25), dict(R4.F_KW, size=25, max_pay=4)
    else:
        ek = dict(R4.E_KW, cons=0.5) if acct == "lucid_addon" else dict(R4.E_KW)
        fk = dict(R4.F_KW, max_pay=4)
    ek, fk = dict(ek, slip=0.0, r7trigger=None), dict(fk, slip=0.0, r7legs=legs)
    return ek, fk


def cash(S, k0, ev, acct):
    if acct == "topstep":
        return T.cash_flows(S, k0, ev, "noact", 50)
    fee = {"lucid_addon": USER_EVAL[50] + USER_ADDON, "lucid40": USER_EVAL[50], "lucid25_40": USER_EVAL[25]}[acct]
    return T.cash_flows(S, k0, ev, "standard", 50, fee_per_buy=fee)


def job(a):
    v, acct, off = a
    S = X.G["D"].S
    ek, fk = kwargs(acct, VARS[v])
    k0 = int(np.searchsorted(S.days, np.datetime64(FIRST).astype(int))) + off
    ev = R4.sim_pool(S, 5, 10, k0, len(S.days), ek, fk)
    res = T.summarise_run(S, k0, cash(S, k0, ev, acct), ev, PER, FY)["periods"][PER[0][0]]
    return a, dict(M=res["M"], W=res["W"], D=res["D"], months_paid=res["months_paid"], evals_yr=res["evals_yr"])


def legs(D):
    S = D.S
    L = X.G["legs"]
    rows = {}
    for i, d in enumerate(D.days):
        d = int(d)
        iso = str(np.datetime64(d, "D"))
        if not FIRST <= iso <= LAST or d not in L or np.isnan(D.adr[i]):
            continue
        A_ = D.adr[i]
        y = iso[:4]
        rows.setdefault("sessions", {}).setdefault(y, 0)
        rows["sessions"][y] += 1
        side = S.on_side(d)
        if side != 0 and side in L[d]["on"]:
            rows.setdefault("overnight", []).append((y, L[d]["on"][side], L[d]["on"][side] / (0.5 * A_ * PV)))
        for nm in ("pyr", "ib"):
            x = L[d][nm]
            if x is not None:
                rows.setdefault(nm, []).append((y, x[4], x[4] / x[3]))
        for k in ("F1", "F8"):
            for x in L[d][k]:
                rows.setdefault(k, []).append((y, x[4], x[4] / x[3]))
    out = {}
    names = {"overnight": "overnight trade (as built)", "pyr": "09:35 pyramid", "ib": "IB breakout", "F1": "5-minute ORB (round 7's F1)",
             "F8": "volatility breakout (round 7's F8)"}
    for k, lab in names.items():
        v = rows.get(k, [])
        for w, ys in (("2017", ("2017",)), ("2018", ("2018",)), ("Jan - Jun 2019", ("2019",)), ("2017 - Jun 2019", ("2017", "2018", "2019"))):
            t = [x for x in v if x[0] in ys]
            if not t:
                continue
            usd = np.array([x[1] for x in t])
            rr = np.array([x[2] for x in t])
            sess = sum(rows["sessions"].get(y, 0) for y in ys)
            yrs = [y for y in ys if any(x[0] == y for x in t)]
            up = sum(1 for y in yrs if sum(x[1] for x in t if x[0] == y) > 0)
            out[f"{lab} | {w}"] = dict(trades=len(t), usd=round(float(usd.sum()), 2), usd_per_trade=round(float(usd.mean()), 2),
                                      usd_per_session=round(float(usd.sum() / sess), 2), r_per_trade=round(float(rr.mean()), 3),
                                      t=round(float(rr.mean() / (rr.std(ddof=1) / np.sqrt(len(rr)))), 2) if len(rr) > 1 else None,
                                      years_up=f"{up} of {len(yrs)}")
    return out


def main(fd, out):
    os.makedirs(out, exist_ok=True)
    D, P = X.init(fd, 0.0)
    S = D.S
    first = str(np.datetime64(int(S.days[0]), "D"))
    last = str(np.datetime64(int(S.days[-1]), "D"))
    print(f"NQ sessions {first} - {last}: {len(S.days)}", flush=True)
    lg = legs(D)
    json.dump(lg, open(os.path.join(out, "legs.json"), "w"), indent=1)
    with open(os.path.join(out, "legs.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["leg", "window", "trades", "usd", "usd_per_trade", "usd_per_session", "r_per_trade", "t", "years_up"])
        for k, v in lg.items():
            leg, win = k.split(" | ")
            w.writerow([leg, win, v["trades"], v["usd"], v["usd_per_trade"], v["usd_per_session"], v["r_per_trade"], v["t"], v["years_up"]])
    for k, v in lg.items():
        print(k, v, flush=True)
    jobs = [(v, a, off) for a in ACCTS for v in VARS if a == "topstep" or "ORB" not in v for off in R4.OFFSETS]
    with get_context("fork").Pool(4) as p:
        res = p.map(job, jobs, chunksize=2)
    agg = {}
    for (v, a, off), r in res:
        agg.setdefault((a, v), []).append(r)
    tab = []
    for (a, v), rs in agg.items():
        tab.append(dict(account=a, version=v, starts=len(rs), net_per_year=round(float(np.mean([r["M"] for r in rs]))),
                        worst_full_year=round(float(np.mean([r["W"] for r in rs]))), deepest_drop=round(float(np.mean([r["D"] for r in rs]))),
                        months_with_payout_pct=round(float(np.mean([r["months_paid"] for r in rs])), 1),
                        evals_per_year=round(float(np.mean([r["evals_yr"] for r in rs])), 1)))
    json.dump(tab, open(os.path.join(out, "pools.json"), "w"), indent=1)
    with open(os.path.join(out, "pools.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(tab[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(tab)
    for r in tab:
        print(r, flush=True)


def vs_cfd(nq_dir, cfd_dir, out):
    import check_proposals as CP
    from check_orb_cfd5 import to5
    from engine import Sessions, load_npz
    os.makedirs(out, exist_ok=True)
    F = T.load("fut", nq_dir)
    assert open(os.path.join(nq_dir, "SPXUSD.npz"), "rb").read() == open(os.path.join(cfd_dir, "SPXUSD.npz"), "rb").read(), \
        "the two runs must read the same S&P 500 input"
    C = Sessions(to5(load_npz(os.path.join(cfd_dir, "NSXUSD.npz"))), load_npz(os.path.join(cfd_dir, "SPXUSD.npz")), tf=5)
    lo, hi = (int(np.datetime64(x).astype(int)) for x in (FIRST, LAST))
    rows = []
    for leg, fn in (("overnight trade (funded form)", lambda S: {d: (1 if u is not None else 0, u) for d, u in CP.overnight_trades(S)}),
                    ("5-minute ORB (round 7's F1)", lambda S: {d: (s, u, r) for d, s, u, r in CP.orb_trades(S)})):
        a, b = fn(F), fn(C)
        if leg.startswith("overnight"):   # the side of each overnight trade, from the session's signal
            a = {d: (F.on_side(d), v[1]) for d, v in a.items()}
            b = {d: (C.on_side(d), v[1]) for d, v in b.items()}
        for w, ys in (("2017", ("2017",)), ("2018", ("2018",)), ("Jan - Jun 2019", ("2019",)), ("2017 - Jun 2019", ("2017", "2018", "2019"))):
            keep = lambda x: {d: v for d, v in x.items() if lo <= d <= hi and str(np.datetime64(d, "D"))[:4] in ys}  # noqa: E731
            fa, cb = keep(a), keep(b)
            both = set(fa) & set(cb)
            row = dict(leg=leg, window=w, futures_trades=len(fa), cfd_trades=len(cb),
                       same_side=sum(1 for d in both if fa[d][0] == cb[d][0]), opposite=sum(1 for d in both if fa[d][0] == -cb[d][0]),
                       futures_usd=round(sum(v[1] for v in fa.values()), 2), cfd_usd=round(sum(v[1] for v in cb.values()), 2))
            if leg.startswith("5-minute"):
                row.update(futures_r=round(float(np.mean([v[2] for v in fa.values()])), 3), cfd_r=round(float(np.mean([v[2] for v in cb.values()])), 3))
            rows.append(row)
            print(row, flush=True)
    cols = ["leg", "window", "futures_trades", "cfd_trades", "same_side", "opposite", "futures_usd", "cfd_usd", "futures_r", "cfd_r"]
    with open(os.path.join(out, "vs_cfd.csv"), "w", newline="") as fh:
        w_ = csv.DictWriter(fh, fieldnames=cols, lineterminator="\n")
        w_.writeheader()
        w_.writerows(rows)


if __name__ == "__main__":
    if sys.argv[1] == "--vs-cfd":
        vs_cfd(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        main(sys.argv[1], sys.argv[2])
