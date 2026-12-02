#!/usr/bin/env python3
"""A second prop strategy to run beside ONR (asked Dec 2 2026: "hunt for a ONR level prop strategy, hopefully that can
be used aside it").

usage: python3 -I second_prop.py NQ1M_PARQUET OUT_DIR [test]
  NQ1M_PARQUET: the user's two NQ 1-minute files merged (UTC time plus an `et` column, New York time), front contract
  as traded. Only 09:30-16:00 ET is used, so no position crosses a roll; the noise area's prior close is roll-adjusted
  with results_overnight200/overnight200_rolls.csv.

Where the candidates come from. Round 7 (README "Research round 7") already hunted 13 published families, 1,556
configurations, picked on Dec 2019-Dec 2022 and judged once on 2023-Nov 2026. Three survivors are not ONR's own legs:
F1 is the opening drive again (0.49 correlated with the pyramid), so the list is the other two, unchanged:
  F3  noise area: 21-day bands x 1.5 around max/min(open, prior close), checked at 10:00, 10:30 ... 15:30 bar closes,
      filled at the next bar's open, flips at the opposite band, flat at 16:00
  F9  long every Monday from the 09:30 open to the 16:00 open (no stop)
  F3+F9 both at once (on a Monday both legs run; their worst marks add)
No signal setting is re-tuned here. 2023-26 is NOT untouched for these two: round 7 judged them on it, and they are on
this list because they passed it. The only new choices are the prop knobs below, and those are picked on 2019-22 only.

The knobs, the whole list, fixed before any run: contracts 1, 2, 3, 4, 6 MNQ  x  daily stop none / 50% of the max
loss (flatten everything when the day's worst 1-minute mark, costs paid, reaches it; filled there or at a worse minute
open, 1 tick a contract worse) = 10 per strategy, 30 per account. Picked per account by net per eval bought on starts
Dec 2019-Dec 2022 with data cut at Dec 31 2022; then the pick runs once on starts Jan 2023-Nov 2025, data to Nov 2026.

Costs: 1 tick a fill and $1 a round turn per MNQ (as round 7). Accounts (as drift_prop.py / overnight200_prop.py):
Lucid Flex 25K (target $1,250, max loss $1,000, $100 days, cap $1,000, $50.30) and 50K ($3,000, $2,000, $150 days,
cap $2,000, $88.20), each also with the 50% add-on (+$10); Topstep 50K ($3,000 / $2,000, cap $2,000, $95 a month until
passed) and 150K ($9,000 / $4,500, cap $5,000, $229 a month), lock $0 and best day <= 55% of the target profit. Max loss
trails end of day up to the lock and is breached by the day's worst 1-minute mark. A payout needs 5 days >= the
qualifying amount, profit >= $1,000 and above the level after the last one; it takes min(cap, max($500, half)). Lucid
ends after 4 payouts. Net = 90% of payouts - fees. Eval and funded each get a year.
Writes second_prop_design.csv, and with "test" second_prop_test.csv, second_prop_test_runs.csv, second_prop_days.csv.
"""
import os
import sys

import numpy as np
import pandas as pd
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__))
PV, TICK, COMM = 2.0, 0.25, 1.0
ACCTS = {
    "Lucid 25K": dict(target=1250, mll=1000, qday=100, paycap=1000, fee=50.30, monthly=0, pc=0.4, lock=100, maxpay=4),
    "Lucid 25K add-on": dict(target=1250, mll=1000, qday=100, paycap=1000, fee=60.30, monthly=0, pc=0.5, lock=100, maxpay=4),
    "Lucid 50K": dict(target=3000, mll=2000, qday=150, paycap=2000, fee=88.20, monthly=0, pc=0.4, lock=100, maxpay=4),
    "Lucid 50K add-on": dict(target=3000, mll=2000, qday=150, paycap=2000, fee=98.20, monthly=0, pc=0.5, lock=100, maxpay=4),
    "Topstep 50K": dict(target=3000, mll=2000, qday=150, paycap=2000, fee=0, monthly=95, pc=0.55, lock=0, maxpay=10 ** 6),
    "Topstep 150K": dict(target=9000, mll=4500, qday=150, paycap=5000, fee=0, monthly=229, pc=0.55, lock=0, maxpay=10 ** 6),
}
STRATS = ("F3", "F9", "F3+F9")
SIZES = (1, 2, 3, 4, 6)
STOPS = (None, 0.5)
NM = 390  # RTH minutes 09:30..15:59


# ------------------------------------------------------------------------------------------------ data
def sessions(path):
    d = pd.read_parquet(path, columns=["et", "open", "high", "low", "close"])
    et = d["et"]
    mm = et.dt.hour * 60 + et.dt.minute
    r = d[(mm >= 570) & (mm < 960)].copy()
    r["date"] = r["et"].dt.normalize()
    r["m"] = (r["et"].dt.hour * 60 + r["et"].dt.minute - 570).astype(int)
    dates = np.array(sorted(r["date"].unique()))
    n = len(dates)
    M = {k: np.full((n, NM), np.nan) for k in ("o", "h", "l", "c")}
    di = np.searchsorted(dates, r["date"].values)
    for k, col in (("o", "open"), ("h", "high"), ("l", "low"), ("c", "close")):
        M[k][di, r["m"].values] = r[col].values
    # 5-minute bars
    O5 = np.full((n, 78), np.nan); H5 = O5.copy(); L5 = O5.copy(); C5 = O5.copy(); F5 = np.full((n, 78), -1)
    for k in range(78):
        blk = slice(5 * k, 5 * k + 5)
        o, h, l, c = M["o"][:, blk], M["h"][:, blk], M["l"][:, blk], M["c"][:, blk]
        have = np.isfinite(o)
        anyb = have.any(1)
        first = np.argmax(have, 1)
        last = 4 - np.argmax(have[:, ::-1], 1)
        rows = np.arange(n)
        O5[anyb, k] = o[rows, first][anyb]
        C5[anyb, k] = c[rows, last][anyb]
        H5[anyb, k] = np.nanmax(np.where(have, h, -np.inf), 1)[anyb]
        L5[anyb, k] = np.nanmin(np.where(have, l, np.inf), 1)[anyb]
        F5[anyb, k] = 5 * k + first[anyb]
    nb = np.isfinite(O5).sum(1)
    full = nb == 78
    # roll-adjusted prior close: the prior session's last RTH close + any roll opened in between
    rolls = pd.read_csv(os.path.join(HERE, "results_overnight200", "overnight200_rolls.csv"), parse_dates=["opened_et"])
    lastc = np.array([C5[i, np.flatnonzero(np.isfinite(C5[i]))[-1]] if nb[i] else np.nan for i in range(n)])
    pc = np.full(n, np.nan)
    dts = pd.DatetimeIndex(dates)
    for i in range(1, n):
        if not nb[i - 1]:
            continue
        adj = rolls.roll[(rolls.opened_et > dts[i - 1]) & (rolls.opened_et < dts[i])].sum()
        pc[i] = lastc[i - 1] + adj
    return dict(dates=dts, M=M, O5=O5, H5=H5, L5=L5, C5=C5, F5=F5, full=full, pc=pc, n=n)


def noise_sig(S, lb=21):
    op = S["O5"][:, 0]
    mv = np.abs(S["C5"] / op[:, None] - 1.0)
    sg = np.full(mv.shape, np.nan)
    for k in range(78):
        vi = np.flatnonzero(np.isfinite(mv[:, k]) & S["full"])
        cs = np.r_[0.0, np.cumsum(mv[vi, k])]
        for i in range(S["n"]):
            q = np.searchsorted(vi, i)
            if q >= lb:
                sg[i, k] = (cs[q] - cs[q - lb]) / lb
    return sg


def legs(S, sig):
    """Per session: F3 and F9 legs as (side, entry minute, entry price, exit minute, exit price); entry price is the fill
    minute's open, exit the fill minute's open (or 16:00 = the 15:59 close); held minutes are [entry, exit)."""
    out = {"F3": [[] for _ in range(S["n"])], "F9": [[] for _ in range(S["n"])]}
    O5, C5, F5, M = S["O5"], S["C5"], S["F5"], S["M"]
    op = O5[:, 0]
    up = np.maximum(op, S["pc"])
    dn = np.minimum(op, S["pc"])
    for i in range(S["n"]):
        okc = np.flatnonzero(np.isfinite(M["c"][i]))
        if not len(okc):
            continue
        end_m, end_px = NM, M["c"][i, okc[-1]]
        if np.isfinite(up[i]):
            pos, e_m, e_px = 0, 0, 0.0
            for q in range(12):
                k = 5 + 6 * q
                c = C5[i, k]
                if np.isnan(c) or np.isnan(sig[i, k]):
                    continue
                ub, lb = up[i] * (1 + 1.5 * sig[i, k]), dn[i] * (1 - 1.5 * sig[i, k])
                want = pos
                if pos == 0:
                    want = 1 if c > ub else (-1 if c < lb else 0)
                elif pos == 1 and c < lb:
                    want = -1
                elif pos == -1 and c > ub:
                    want = 1
                if want != pos:
                    nxt = np.flatnonzero(np.isfinite(O5[i, k + 1:]))
                    if not len(nxt):
                        break
                    jn = k + 1 + nxt[0]
                    fm, px = F5[i, jn], O5[i, jn]
                    if pos != 0:
                        out["F3"][i].append((pos, e_m, e_px, fm, px))
                    pos, e_m, e_px = want, fm, px
            if pos != 0:
                out["F3"][i].append((pos, e_m, e_px, end_m, end_px))
        if S["dates"][i].weekday() == 0 and np.isfinite(O5[i, 0]) and F5[i, 0] <= 10:
            out["F9"][i].append((1, F5[i, 0], O5[i, 0], end_m, end_px))
    return out


def day_path(S, L, i, n, stop):
    """One session's $ result and worst mark for n MNQ a leg, costs in, with an optional daily stop ($ > 0)."""
    if not L:
        return 0.0, 0.0, 0
    M = S["M"]
    o, h, l = M["o"][i], M["h"][i], M["l"][i]
    real = 0.0
    worst = 0.0
    lg = sorted(L, key=lambda x: x[1])
    ev = sorted({x[1] for x in lg} | {x[3] for x in lg})
    open_ = []
    for m in range(NM + 1):
        # exits and entries at this minute's open
        if m in ev:
            for x in list(open_):
                if x[3] == m:
                    real += n * ((x[4] - x[2]) * x[0] - 2 * TICK) * PV - n * COMM
                    open_.remove(x)
            for x in lg:
                if x[1] == m:
                    open_.append(x)
        if m == NM or not open_ or np.isnan(o[m]):
            continue
        mark = real + sum(n * (((l[m] if x[0] == 1 else h[m]) - x[2]) * x[0] - 2 * TICK) * PV - n * COMM for x in open_)
        worst = min(worst, mark)
        if stop is not None and mark <= -stop:
            at_open = real + sum(n * ((o[m] - x[2]) * x[0] - 2 * TICK) * PV - n * COMM for x in open_)
            res = min(-stop, at_open) - len(open_) * n * TICK * PV
            return res, min(worst, res), 1
    return real, min(worst, real), 0


def series(S, LG, strat, n, stop):
    pn = np.zeros(S["n"]); lo = np.zeros(S["n"]); act = np.zeros(S["n"], bool)
    for i in range(S["n"]):
        L = (LG["F3"][i] if "F3" in strat else []) + (LG["F9"][i] if "F9" in strat else [])
        if L:
            pn[i], lo[i], _ = day_path(S, L, i, n, stop)
            act[i] = True
    return pn, lo, act


# ------------------------------------------------------------------------------------------------ accounts
@njit(cache=True)
def _sim(day, pn, lo, act, start_hi, data_hi, target, mll, qday, paycap, pc, lock, maxpay):
    """For each start index s < start_hi (days are calendar-day numbers): eval then funded, a year each."""
    ns = start_hi
    st = np.zeros(ns, np.int64)      # 0 open/expired, 1 pass, 2 fail
    edays = np.zeros(ns)
    fs = np.zeros(ns, np.int64)      # 0 open/survived, 1 blown, 2 four payouts
    npay = np.zeros(ns, np.int64)
    paid = np.zeros(ns)
    for s in range(ns):
        eq = 0.0; peak = 0.0; best = 0.0
        i = s
        end = day[s] + 365
        status = 0
        while i < data_hi and day[i] <= end:
            if act[i]:
                fl = lock if peak >= mll + lock else peak - mll
                if eq + lo[i] <= fl:
                    status = 2
                    break
                eq += pn[i]
                best = max(best, pn[i])
                peak = max(peak, eq)
                if eq >= max(target, best / pc):
                    status = 1
                    i += 1
                    break
            i += 1
        st[s] = status
        edays[s] = day[min(i, data_hi) - 1] - day[s]
        if status != 1:
            continue
        eq = 0.0; peak = 0.0; after = 0.0; q = 0; k = 0; pd_ = 0.0; f = 0
        if i >= data_hi:
            continue
        end = day[i] + 365
        while i < data_hi and day[i] <= end:
            if act[i]:
                fl = lock if (k > 0 or peak >= mll + lock) else peak - mll
                if eq + lo[i] <= fl:
                    f = 1
                    break
                eq += pn[i]
                peak = max(peak, eq)
                if pn[i] >= qday:
                    q += 1
                if q >= 5 and eq >= 1000 and eq > after:
                    amt = min(paycap, max(500.0, 0.5 * eq))
                    eq -= amt
                    after = eq
                    pd_ += amt
                    k += 1
                    q = 0
                    if k >= maxpay:
                        f = 2
                        break
            i += 1
        fs[s] = f; npay[s] = k; paid[s] = pd_
    return st, edays, fs, npay, paid


def run_acct(S, pn, lo, act, A, start_lo, start_hi_date, data_hi_date):
    day = ((S["dates"] - pd.Timestamp("1970-01-01")).days).values.astype(np.int64)
    dates = S["dates"]
    s_lo = int(np.searchsorted(dates, start_lo))
    s_hi = int(np.searchsorted(dates, start_hi_date, side="right"))
    d_hi = int(np.searchsorted(dates, data_hi_date, side="right"))
    st, ed, fs, npay, paid = _sim(day, pn, lo, act, s_hi, d_hi, A["target"], A["mll"], A["qday"], A["paycap"], A["pc"],
                                  A["lock"], A["maxpay"])
    R = pd.DataFrame(dict(start=dates[:s_hi], eval=np.array(["open", "pass", "fail"])[st], eval_days=ed,
                          funded=np.where(st == 1, np.array(["open", "blown", "4 payouts"])[fs], ""), payouts=npay,
                          paid=paid)).iloc[s_lo:].reset_index(drop=True)
    months = np.maximum(1, np.ceil(R.eval_days / 30.4))
    R["fees"] = A["fee"] + A["monthly"] * months
    R["net"] = 0.9 * R.paid - R.fees
    return R


def summarize(R):
    p = R[R["eval"] == "pass"]
    return dict(starts=len(R), pass_pct=round(100 * len(p) / len(R), 1),
                median_days_to_pass=float(p.eval_days.median()) if len(p) else np.nan,
                funded_paid_pct=round(100 * (p.payouts > 0).mean(), 1) if len(p) else np.nan,
                funded_blown_pct=round(100 * (p.funded == "blown").mean(), 1) if len(p) else np.nan,
                four_payouts_pct=round(100 * (p.funded == "4 payouts").mean(), 1) if len(p) else np.nan,
                paid_per_funded=round(float(p.paid.mean())) if len(p) else 0,
                net_per_eval=round(float(R.net.mean()), 1), median_net=round(float(R.net.median()), 1),
                share_net_positive=round(100 * (R.net > 0).mean(), 1))


def per_mnq(S, pn, act, lo_d, hi_d):
    m = act & (S["dates"] >= lo_d) & (S["dates"] <= hi_d)
    x = pn[m]
    return dict(days=int(m.sum()), usd_1mnq=round(float(x.sum())), t=round(float(x.mean() / x.std(ddof=1) * np.sqrt(len(x))), 2))


def main(pq, out, test=False):
    S = sessions(pq)
    sig = noise_sig(S)
    LG = legs(S, sig)
    os.makedirs(out, exist_ok=True)
    t0, d_end, t_lo, s_end, T_end = (pd.Timestamp(x) for x in
                                     ("2019-12-01", "2022-12-31", "2023-01-01", "2025-11-28", "2026-11-28"))
    rows = []
    cache = {}
    for strat in STRATS:
        p1, _, a1 = series(S, LG, strat, 1, None)
        base = dict(strategy=strat, **{f"design_{k}": v for k, v in per_mnq(S, p1, a1, t0, d_end).items()})
        for an, A in ACCTS.items():
            for n in SIZES:
                for sk in STOPS:
                    key = (strat, n, None if sk is None else sk * A["mll"])
                    if key not in cache:
                        cache[key] = series(S, LG, strat, n, key[2])
                    pn, lo, act = cache[key]
                    R = run_acct(S, pn, lo, act, A, t0, d_end, d_end)
                    rows.append(dict(base, account=an, contracts=n, daily_stop=("none" if sk is None else f"{sk:.0%} of max loss"),
                                     **summarize(R)))
    D = pd.DataFrame(rows)
    D.to_csv(os.path.join(out, "second_prop_design.csv"), index=False)
    pd.set_option("display.width", 260)
    picks = D.loc[D.groupby("account").net_per_eval.idxmax()]
    print(picks.to_string(index=False))
    best_by_strat = D.loc[D.groupby(["account", "strategy"]).net_per_eval.idxmax()]
    print(best_by_strat[["account", "strategy", "contracts", "daily_stop", "pass_pct", "funded_paid_pct", "net_per_eval"]].to_string(index=False))
    if not test:
        return
    trows, runs = [], []
    for p in picks.itertuples():
        A = ACCTS[p.account]
        sk = None if p.daily_stop == "none" else 0.5 * A["mll"]
        pn, lo, act = cache[(p.strategy, p.contracts, sk)]
        R = run_acct(S, pn, lo, act, A, t_lo, s_end, T_end)
        p1, _, a1 = series(S, LG, p.strategy, 1, None)
        trows.append(dict(account=p.account, strategy=p.strategy, contracts=p.contracts, daily_stop=p.daily_stop,
                          design_net_per_eval=p.net_per_eval,
                          **{f"test_{k}": v for k, v in per_mnq(S, p1, a1, t_lo, T_end).items()}, **summarize(R)))
        runs.append(R.assign(account=p.account, strategy=p.strategy, contracts=p.contracts, daily_stop=p.daily_stop))
    T = pd.DataFrame(trows)
    T.to_csv(os.path.join(out, "second_prop_test.csv"), index=False)
    pd.concat(runs).to_csv(os.path.join(out, "second_prop_test_runs.csv"), index=False)
    print(T.to_string(index=False))
    # per-session 1-MNQ results for the overlap step and the independent check
    days = pd.DataFrame(dict(date=S["dates"].strftime("%Y-%m-%d")))
    for strat in ("F3", "F9"):
        p1, l1, a1 = series(S, LG, strat, 1, None)
        days[strat] = np.where(a1, p1, np.nan)
        days[strat + "_low"] = np.where(a1, l1, np.nan)
        days[strat + "_side"] = [LG[strat][i][0][0] if LG[strat][i] else 0 for i in range(S["n"])]
        days[strat + "_segments"] = [len(LG[strat][i]) for i in range(S["n"])]
    days.to_csv(os.path.join(out, "second_prop_days.csv"), index=False)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], len(sys.argv) > 3 and sys.argv[3] == "test")
