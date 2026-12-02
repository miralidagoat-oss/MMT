#!/usr/bin/env python3
"""Larry Williams ideas as a second prop strategy beside ONR (asked Dec 2 2026: "find one better than this [the Monday
trade], maybe williams or something").

usage: python3 -I williams_prop.py NQ1M_PARQUET OUT_DIR [test]

Already tested, so not repeated: Williams' volatility breakout (open +/- k x yesterday's range) is round 7's F8 (failed
after the entry fix) and the pasted W+Z indicator (README: 2019-23 t about 1.0, 2024-26 t 2.3), so 2023-26 is not fresh
for it. His seasonal days (turn of month, pre-holiday, Friday, turnaround Tuesday) were round 7's F9 events; Monday won.
New here, the whole list, fixed before any run (all intraday, 09:30-16:00 ET, flat at 16:00):
  W1 Oops: the open gaps below yesterday's RTH low (by more than 0 or 0.1 ADR) -> buy stop at that low, valid until
     11:00 or 15:30; mirrored for gaps above the high when "both". Stop none or 0.25 ADR from the fill.  16 variants
  W2 Williams %R(N) on RTH daily bars, read at yesterday's close: %R <= -(100-th) -> long from the 09:30 open; with
     "both", %R >= -th -> short. N 2, 5, 10; th 10, 20; long / both; stop none or 0.5 ADR.               24 variants
  W3 Monday long (the trade to beat), only when Friday was a down day (close < open) or %R(2) on Friday <= -50, plus
     every Monday as the control.                                                                         3 variants
Prices across sessions are roll-adjusted (results_overnight200/overnight200_rolls.csv). ADR = mean RTH range of the 14
sessions before. Fills: market at the minute's open, stops at the level or a worse open; 1 tick a fill and $1 a round
turn per MNQ (second_prop.day_path). Pick per family on Dec 2019-Dec 2022: the best t of daily $ at 1 MNQ with at least
30 trades. Each pick then runs once on Jan 2023-Nov 2026. Prop: the same accounts and knobs as second_prop.py (1-6 MNQ x
daily stop none / 50% of the max loss), picked per account on 2019-22 starts, run once on 2023-25 starts, for every
family pick and for the Monday trade, so all are compared the same way.
Writes williams_design.csv, and with "test" williams_test.csv, williams_prop.csv, williams_prop_runs.csv, williams_days.csv.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import second_prop as SP  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def daily(S):
    """RTH daily O/H/L/C, back-adjustment offsets and ADR."""
    M = S["M"]
    n = S["n"]
    H = np.nanmax(np.where(np.isfinite(M["h"]), M["h"], -np.inf), 1)
    L = np.nanmin(np.where(np.isfinite(M["l"]), M["l"], np.inf), 1)
    have = np.isfinite(M["o"]).any(1)
    O = np.array([M["o"][i, np.flatnonzero(np.isfinite(M["o"][i]))[0]] if have[i] else np.nan for i in range(n)])
    C = np.array([M["c"][i, np.flatnonzero(np.isfinite(M["c"][i]))[-1]] if have[i] else np.nan for i in range(n)])
    H[~have] = np.nan; L[~have] = np.nan
    rolls = pd.read_csv(os.path.join(HERE, "results_overnight200", "overnight200_rolls.csv"), parse_dates=["opened_et"])
    rc = np.array([rolls.roll[rolls.opened_et < d].sum() for d in S["dates"]])
    rng = H - L
    adr = np.full(n, np.nan)
    ok = np.flatnonzero(have & S["full"])
    for i in range(n):
        q = np.searchsorted(ok, i)
        if q >= 14:
            adr[i] = rng[ok[q - 14:q]].mean()
    return dict(O=O, H=H, L=L, C=C, rc=rc, adr=adr, have=have)


def prev_idx(dl, i, k):
    """Indices of the k sessions with RTH data before i (oldest first), or None."""
    out = []
    j = i - 1
    while j >= 0 and len(out) < k:
        if dl["have"][j]:
            out.append(j)
        j -= 1
    return out[::-1] if len(out) == k else None


def pct_r(dl, i, N):
    """Williams %R(N) at the close of the last session before i, roll-adjusted to session i's contract."""
    ks = prev_idx(dl, i, N)
    if ks is None:
        return np.nan
    adj = lambda k: dl["rc"][i] - dl["rc"][k]
    hh = max(dl["H"][k] + adj(k) for k in ks)
    ll = min(dl["L"][k] + adj(k) for k in ks)
    c = dl["C"][ks[-1]] + adj(ks[-1])
    return -100.0 * (hh - c) / (hh - ll) if hh > ll else np.nan


def hold(S, i, side, m0, px0, stop_d):
    """A position from minute m0 at px0 to 16:00, with an optional stop stop_d points away. Returns a leg."""
    M = S["M"]
    o, h, l, c = M["o"][i], M["h"][i], M["l"][i], M["c"][i]
    okc = np.flatnonzero(np.isfinite(c))
    end_px = c[okc[-1]]
    if stop_d is not None:
        stp = px0 - side * stop_d
        for m in range(m0, SP.NM):
            if np.isnan(o[m]):
                continue
            if m > m0 and ((side == 1 and o[m] <= stp) or (side == -1 and o[m] >= stp)):
                return (side, m0, px0, m, o[m])
            if (side == 1 and l[m] <= stp) or (side == -1 and h[m] >= stp):
                return (side, m0, px0, max(m, m0 + 1), stp)
    return (side, m0, px0, SP.NM, end_px)


def legs_for(S, dl, c):
    n = S["n"]
    M = S["M"]
    out = [[] for _ in range(n)]
    for i in range(n):
        A = dl["adr"][i]
        if not dl["have"][i] or np.isnan(A):
            continue
        ks = prev_idx(dl, i, 1)
        if ks is None:
            continue
        k = ks[0]
        adj = dl["rc"][i] - dl["rc"][k]
        f0 = np.flatnonzero(np.isfinite(M["o"][i]))[0]
        if f0 > 10:
            continue
        op = M["o"][i, f0]
        fam = c["fam"]
        stop_d = None if c["stop"] == 0 else c["stop"] * A
        if fam == "W1":
            pl, ph = dl["L"][k] + adj, dl["H"][k] + adj
            side = 0
            if op < pl - c["gap"] * A:
                side, lvl = 1, pl
            elif c["sides"] == "both" and op > ph + c["gap"] * A:
                side, lvl = -1, ph
            if side == 0:
                continue
            for m in range(f0, c["until"]):
                if np.isnan(M["o"][i, m]):
                    continue
                if (side == 1 and M["h"][i, m] >= lvl) or (side == -1 and M["l"][i, m] <= lvl):
                    px = max(M["o"][i, m], lvl) if side == 1 else min(M["o"][i, m], lvl)
                    out[i].append(hold(S, i, side, m, px, stop_d))
                    break
        elif fam == "W2":
            r = pct_r(dl, i, c["N"])
            if np.isnan(r):
                continue
            side = 1 if r <= -(100 - c["th"]) else (-1 if (c["sides"] == "both" and r >= -c["th"]) else 0)
            if side:
                out[i].append(hold(S, i, side, f0, op, stop_d))
        elif fam == "W3":
            if S["dates"][i].weekday() != 0:
                continue
            ok = c["filt"] == "every"
            if c["filt"] == "fri_down":
                ok = dl["C"][k] < dl["O"][k]
            elif c["filt"] == "fri_r2":
                ok = pct_r(dl, i, 2) <= -50
            if ok:
                out[i].append(hold(S, i, 1, f0, op, None))
    return out


def configs():
    out = []
    for gap in (0.0, 0.1):
        for until, un in ((90, "11:00"), (360, "15:30")):
            for st in (0.0, 0.25):
                for sides in ("long", "both"):
                    out.append(dict(fam="W1", id=f"W1|gap{gap}|until{un}|stop{st}|{sides}", gap=gap, until=until, stop=st, sides=sides))
    for N in (2, 5, 10):
        for th in (10, 20):
            for sides in ("long", "both"):
                for st in (0.0, 0.5):
                    out.append(dict(fam="W2", id=f"W2|N{N}|th{th}|{sides}|stop{st}", N=N, th=th, sides=sides, stop=st))
    for f in ("every", "fri_down", "fri_r2"):
        out.append(dict(fam="W3", id=f"W3|monday|{f}", filt=f, stop=0.0))
    return out


def stats(S, pn, act, lo, hi):
    m = act & (S["dates"] >= lo) & (S["dates"] <= hi)
    x = pn[m]
    if len(x) < 2:
        return dict(trades=int(len(x)), usd_1mnq=round(float(x.sum())), t=np.nan, years_pos="")
    yrs = pd.Series(x, index=S["dates"][m].year).groupby(level=0).sum()
    return dict(trades=int(len(x)), usd_1mnq=round(float(x.sum())), t=round(float(x.mean() / x.std(ddof=1) * np.sqrt(len(x))), 2),
                years_pos=f"{int((yrs > 0).sum())} of {len(yrs)}")


def ser(S, L, n, stop):
    pn = np.zeros(S["n"]); lo = np.zeros(S["n"]); act = np.zeros(S["n"], bool)
    for i in range(S["n"]):
        if L[i]:
            pn[i], lo[i], _ = SP.day_path(S, L[i], i, n, stop)
            act[i] = True
    return pn, lo, act


def main(pq, out, test=False):
    S = SP.sessions(pq)
    dl = daily(S)
    t0, d_end, t_lo, s_end, T_end = (pd.Timestamp(x) for x in
                                     ("2019-12-01", "2022-12-31", "2023-01-01", "2025-11-28", "2026-11-28"))
    os.makedirs(out, exist_ok=True)
    rows, LEGS = [], {}
    for c in configs():
        L = legs_for(S, dl, c)
        LEGS[c["id"]] = L
        pn, _, act = ser(S, L, 1, None)
        rows.append(dict(family=c["fam"], id=c["id"], **{f"design_{k}": v for k, v in stats(S, pn, act, t0, d_end).items()}))
    D = pd.DataFrame(rows)
    D.to_csv(os.path.join(out, "williams_design.csv"), index=False)
    pd.set_option("display.width", 250)
    elig = D[D.design_trades >= 30]
    picks = elig.loc[elig.groupby("family").design_t.idxmax()]
    print(picks.to_string(index=False))
    if not test:
        return
    T = []
    for p in picks.itertuples():
        pn, _, act = ser(S, LEGS[p.id], 1, None)
        T.append(dict(family=p.family, id=p.id, design_t=p.design_t, **{f"test_{k}": v for k, v in stats(S, pn, act, t_lo, T_end).items()}))
    # the Monday trade itself, as the benchmark (second_prop's F9 = W3 every Monday)
    T = pd.DataFrame(T)
    T.to_csv(os.path.join(out, "williams_test.csv"), index=False)
    print(T.to_string(index=False))
    cand = list(picks.id)
    if "W3|monday|every" not in cand:
        cand.append("W3|monday|every")
    prow, runs, cache = [], [], {}
    for cid in cand:
        for an, A in SP.ACCTS.items():
            best = None
            for nn in SP.SIZES:
                for sk in SP.STOPS:
                    key = (cid, nn, None if sk is None else sk * A["mll"])
                    if key not in cache:
                        cache[key] = ser(S, LEGS[cid], nn, key[2])
                    pn, lo, act = cache[key]
                    s = SP.summarize(SP.run_acct(S, pn, lo, act, A, t0, d_end, d_end))
                    if best is None or s["net_per_eval"] > best[0]["net_per_eval"]:
                        best = (s, nn, sk, key)
            s, nn, sk, key = best
            pn, lo, act = cache[key]
            R = SP.run_acct(S, pn, lo, act, A, t_lo, s_end, T_end)
            prow.append(dict(strategy=cid, account=an, contracts=nn, daily_stop="none" if sk is None else "50% of max loss",
                             design_net_per_eval=s["net_per_eval"], **SP.summarize(R),
                             **{f"start{y}_net": round(float(R.net[R.start.dt.year == y].mean()), 0) for y in (2023, 2024, 2025)}))
            runs.append(R.assign(strategy=cid, account=an))
    P = pd.DataFrame(prow)
    P.to_csv(os.path.join(out, "williams_prop.csv"), index=False)
    pd.concat(runs).to_csv(os.path.join(out, "williams_prop_runs.csv"), index=False)
    print(P.to_string(index=False))
    days = pd.DataFrame(dict(date=S["dates"].strftime("%Y-%m-%d")))
    for cid in cand:
        pn, lo, act = ser(S, LEGS[cid], 1, None)
        days[cid] = np.where(act, pn, np.nan)
        days[cid + "|side"] = [LEGS[cid][i][0][0] if LEGS[cid][i] else 0 for i in range(S["n"])]
    days.to_csv(os.path.join(out, "williams_days.csv"), index=False)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], len(sys.argv) > 3 and sys.argv[3] == "test")
