#!/usr/bin/env python3
"""Round 9 follow-up: the trade-by-trade export another assistant asked for, to find where its engine and ours split on
the blind rebuild ("ONR-B"), and how far our 2024-26 figures move under other readings of the blind settings.

usage: python3 -I r9_compare.py export FUT_DATA_DIR OUT_DIR [YYYY-MM]    # every trade of a month, 1 MNQ a leg
       python3 -I r9_compare.py readings FUT_DATA_DIR OUT_DIR           # 2024-26 daily Sharpe, other readings
       python3 -I r9_compare.py cutoff FUT_DATA_DIR OUT_DIR             # the overnight cutoff, fixed vs expanding
       python3 -I r9_compare.py dll FUT_DATA_DIR OUT_DIR                # Lucid's $600 soft daily limit at 25K
       python3 -I r9_compare.py nights FUT_DATA_DIR OUT_DIR             # the blind overnight nights of 2024-26
       python3 -I r9_compare.py driveib FUT_DATA_DIR OUT_DIR            # drive + IB per session, Mar 2021 - Dec 2023
       python3 -I r9_compare.py f8 FUT_DATA_DIR OUT_DIR                 # round 7's F8, every trade on the MNQ file
       python3 -I r9_compare.py outcomes FUT_DATA_DIR OUT_DIR           # paid months and dry spells: book, skip, F8

export: one row per trade of each version ("blind60" = ONR-B with ONR's 60-minute IB, as round 9 ran it; "asbuilt" =
the book; "their_reading" = ONR-B with the other assistant's reading of its settings, see VER), 1 MNQ a leg (each
repeated add one more contract), $1.00 a round turn, prices and times as the engine fills them (5-minute bars; market entries
at the event bar's close; stops at the stop or the bar's open if it gapped through; IB targets need a 1-tick
trade-through). Each row's P&L is the engine's own (engine.funded_on / pyramid / ib_breakout), and the exit bar found
here must give the same P&L. taken_50k / taken_25k: whether a fresh funded account's daily risk budget ($1,200 at
50K, $600 at 25K; round 9's rule: the overnight trade's risk is reserved first, capped to the budget in the blind
version, then each leg in entry order if its risk still fits) would have taken the trade at 1 MNQ a leg.
"""
import csv
import datetime as dt
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r7_accounts as X  # noqa: E402
import r9_honest as H  # noqa: E402
import research7 as R7  # noqa: E402
from account import COMM_RT, funded_size, is_half  # noqa: E402
from engine import PV, funded_on, ib_breakout, pyramid, sess_cols  # noqa: E402

VER = {"blind60": dict(k=0.05, stop=0.50, add=0.10, trail=0.50, thr=H.THR_B, on_stop=1.0),
       "asbuilt": dict(k=0.10, stop=0.35, add=0.15, trail=0.25, thr=None, on_stop=0.5),
       # ONR-B read the other assistant's way (readings' "all three together"): one more contract at every further
       # 0.10 ADR of open profit, the IB only on days with a drive (on its side), the overnight stop capped at $600 a contract
       "their_reading": dict(k=0.05, stop=0.50, add=0.10, trail=0.50, thr=H.THR_B, on_stop=1.0, on_cap=600.0, multi=True,
                             ib_drive_only=True)}


def usd(x):
    """-$124.00 / $2,290.05"""
    return ("-" if x < 0 else "") + f"${abs(x):,.2f}"


def clock(d, j, end=False):
    """NY wall-clock time of 5-minute slot j of session d (the bar's open; its close with end=True)."""
    t = int(d) * 1440 - 360 + 5 * j + (5 if end else 0)
    return str(np.datetime64(t, "m")).replace("T", " ")


def _pyr(O, H_, L, C, i, s, A_, stop, add, trail):
    """engine.pyramid (fix_gap) on the 5-minute arrays with its add and exit: (add slot, add price, exit slot, exit
    price, reason, P&L of 1 contract)."""
    E1 = C[i, 186]
    stp = E1 - s * stop * A_
    best = E1
    ents, add_at = [E1], (None, None)
    pnl = lambda px: sum((px - e) * s for e in ents) * PV - len(ents) * COMM_RT  # noqa: E731
    for j in range(187, 264):
        if np.isnan(O[i, j]):
            continue
        if (s == 1 and L[i, j] <= stp) or (s == -1 and H_[i, j] >= stp):
            op = O[i, j]
            px = op if (s == 1 and op <= stp) or (s == -1 and op >= stp) else stp
            return add_at + (j, px, "stop" if len(ents) == 1 and stp == E1 - s * stop * A_ else "stop/trail", pnl(px))
        fav = H_[i, j] if s == 1 else L[i, j]
        if (fav - best) * s > 0:
            best = fav
        if len(ents) == 1 and (best - E1) * s >= add * A_:
            lvl = E1 + s * add * A_
            gap = (s == 1 and O[i, j] > lvl) or (s == -1 and O[i, j] < lvl)
            ents.append(O[i, j] if gap else lvl)
            add_at = (j, ents[-1])
            if (E1 - stp) * s > 0:
                stp = E1
        ts = best - s * trail * A_
        if (ts - stp) * s > 0:
            stp = ts
    for j in range(263, 186, -1):
        if not np.isnan(O[i, j]):
            break
    return add_at + (j, C[i, j], "time 16:00", pnl(C[i, j]))


def month_trades(D, month):
    S = D.S
    O, H_, L, C = D.O, D.H, D.L, D.C
    rows = []
    for i, d in enumerate(D.days):
        d = int(d)
        if str(np.datetime64(d, "D"))[:7] != month or d not in S.S or np.isnan(D.adr[i]):
            continue
        A_ = D.adr[i]
        date = str(np.datetime64(d, "D"))
        for ver, p in VER.items():
            day = []
            # overnight: 18:10 the evening before -> 09:30
            side = S.on_side(d) if p["thr"] is None else S.on_side(d, p["thr"])
            if side != 0:
                r = S.S[d]["on"]
                j0 = int(sess_cols(np.array([r["t"]]))[0][0] // 5)
                dist = min(p["on_stop"] * A_, p["on_cap"] / PV) if "on_cap" in p else p["on_stop"] * A_
                pnl = funded_on(S, d, side, 0.0, dist / A_, n=1, comm=COMM_RT)[0]
                px, why, jj = R7._manage(O, H_, L, C, i, side, r["E"], r["E"] - side * dist, np.nan, j0 + 1, 186, 2, 1)
                assert abs((px - r["E"]) * side * PV - COMM_RT - pnl) < 1e-6, (d, ver, "on")
                day.append(dict(date=date, version=ver, leg="overnight", side="BUY" if side == 1 else "SELL",
                                signal=f"score {S.S[d]['score']:+.4f}", adr=round(A_, 2), entry_time=clock(d, j0, True),
                                entry_price=r["E"], adds=0, add_time="", add_price="", stop_points=round(dist, 2), target_points="",
                                exit_time=clock(d, jj, True) if why in (0, 3) else clock(d, jj) + " bar",
                                exit_price=round(px, 2), exit_reason="stop" if why == 1 else "time 09:30", pnl_usd=round(pnl, 2),
                                risk_usd=round(dist * PV, 2), key=float(j0) - 400.0, sd=side, xkey=float(jj) - 400.0))
            half = is_half(d)
            sd = S.od_side(d, p["k"])
            if sd != 0 and not half:
                if p.get("multi"):
                    adds, jx, px, why, pnl = _pyr_multi_trade(O, H_, L, C, i, sd, A_, p["stop"], p["add"], p["trail"])
                    pnl2 = _pyr_multi(O, H_, L, C, i, sd, A_, p["stop"], p["add"], p["trail"])
                    pnl3 = H._pyr_multi_exit(O, H_, L, C, i, sd, A_, p["stop"], p["add"], p["trail"])[1]
                    assert abs(pnl - pnl2) < 1e-6 and abs(pnl - pnl3) < 1e-6, (d, ver, "pyr", pnl, pnl2, pnl3)
                else:
                    pnl = pyramid(S, d, sd, 0.0, stop=p["stop"], add=p["add"], trail=p["trail"], n=1, comm=COMM_RT, fix_gap=True)[0]
                    ja, pa, jx, px, why, pnl2 = _pyr(O, H_, L, C, i, sd, A_, p["stop"], p["add"], p["trail"])
                    assert abs(pnl - pnl2) < 1e-6, (d, ver, "pyr", pnl, pnl2)
                    adds = [] if ja is None else [(ja, pa)]
                mv = (C[i, 186] - S.S[d]["rOpen"]) / A_
                day.append(dict(date=date, version=ver, leg="pyramid", side="BUY" if sd == 1 else "SELL",
                                signal=f"first 5 min {mv:+.3f} ADR", adr=round(A_, 2), entry_time=clock(d, 186, True),
                                entry_price=C[i, 186], adds=len(adds), add_time="; ".join(clock(d, ja)[11:] + " bar" for ja, _ in adds),
                                add_price="; ".join(f"{pa:.2f}" for _, pa in adds), stop_points=round(p["stop"] * A_, 2), target_points="",
                                exit_time=clock(d, jx, True) if why.startswith("time") else clock(d, jx) + " bar", exit_price=round(px, 2),
                                exit_reason=why, pnl_usd=round(pnl, 2), risk_usd=round(p["stop"] * A_ * PV, 2), key=186.9, sd=sd,
                                xkey=jx + 0.5 if not why.startswith("time") else 263.9))
            if "ib" in S.S[d] and not half and (sd != 0 or not p.get("ib_drive_only")):
                res = ib_breakout(S, d, 0.0, stop=0.25, tgt=0.50, n=1, comm=COMM_RT, only_side=sd)
                if res is not None and res[1] != "both-skip":
                    ib = S.S[d]["ib"]
                    buy, sell = ib["H"] + 0.25, ib["L"] - 0.25
                    s_, j, E = R7._stop_entry(O, H_, L, i, buy if sd >= 0 else np.nan, sell if sd <= 0 else np.nan, 198, 227)
                    assert s_ == res[2]
                    if res[1] == "stop-fillbar":
                        px, why, jj = E - s_ * 0.25 * A_, 1, j
                    else:
                        px, why, jj = R7._manage(O, H_, L, C, i, s_, E, E - s_ * 0.25 * A_, E + s_ * 0.50 * A_, j, 264, 1, 1)
                    assert abs((px - E) * s_ * PV - COMM_RT - res[0]) < 1e-6, (d, ver, "ib", px, E, res)
                    day.append(dict(date=date, version=ver, leg="IB", side="BUY" if s_ == 1 else "SELL",
                                    signal=f"range {ib['L']:.2f}-{ib['H']:.2f}" + ("" if sd == 0 else " (drive's side only)"),
                                    adr=round(A_, 2), entry_time=clock(d, j) + " bar", entry_price=round(E, 2), adds=0, add_time="", add_price="",
                                    stop_points=round(0.25 * A_, 2), target_points=round(0.50 * A_, 2),
                                    exit_time=clock(d, jj) + " bar" if why in (1, 2) else clock(d, jj, True), exit_price=round(px, 2),
                                    exit_reason={1: "stop", 2: "target"}.get(why, "time 16:00"), pnl_usd=round(res[0], 2),
                                    risk_usd=round(0.25 * A_ * PV, 2), key=j + 0.5, sd=s_, xkey=jj + 0.5 if why in (1, 2) else 263.9))
            # a fresh funded account's daily risk budget at 1 MNQ a leg, in entry order (round 9's rule)
            for lab, budget in (("taken_50k", 1200.0), ("taken_25k", 600.0)):
                used, taken = 0.0, []
                for t in sorted(day, key=lambda x: x["key"]):
                    rk = t["risk_usd"]
                    if t["leg"] == "overnight" and ver != "asbuilt":
                        rk = min(rk, budget)          # the blind overnight stop is capped to the budget
                    ok = used + rk <= budget + 1e-9 and not any(ts != t["sd"] and tk <= t["key"] < tx for tk, ts, tx in taken)
                    t[lab] = "yes" if ok else "no (budget)" if used + rk > budget + 1e-9 else "no (opposite position)"
                    if ok:
                        used += rk
                        taken.append((t["key"], t["sd"], t["xkey"]))
                    if t["leg"] == "overnight" and ver != "asbuilt" and rk < t["risk_usd"]:
                        cap = funded_on(S, d, t["sd"], 0.0, budget / PV / A_, n=1, comm=COMM_RT)[0]
                        t[lab] += f" (stop capped to ${budget:,.0f}: P&L {usd(cap)})"
            rows += day
    return rows


FIELDS = ["date", "version", "leg", "side", "signal", "adr", "entry_time", "entry_price", "adds", "add_time", "add_price", "stop_points",
          "target_points", "exit_time", "exit_price", "exit_reason", "pnl_usd", "risk_usd", "taken_50k", "taken_25k"]


def export(fd, out, month="2026-10"):
    D = H.init(fd)
    rows = month_trades(D, month)
    os.makedirs(out, exist_ok=True)
    for ver in VER:
        with open(os.path.join(out, f"trades_{month}_{ver}.csv"), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore", lineterminator="\n")
            w.writeheader()
            w.writerows([r for r in rows if r["version"] == ver])
    summ = {}
    for ver in VER:
        R = [r for r in rows if r["version"] == ver]
        s = {leg: dict(trades=sum(1 for r in R if r["leg"] == leg), pnl_usd=round(sum(r["pnl_usd"] for r in R if r["leg"] == leg), 2))
             for leg in ("overnight", "pyramid", "IB")}
        s["all"] = dict(trades=len(R), pnl_usd=round(sum(r["pnl_usd"] for r in R), 2))
        for lab in ("taken_50k", "taken_25k"):
            s[lab] = dict(trades=sum(1 for r in R if r[lab].startswith("yes")),
                          blocked=sum(1 for r in R if r[lab].startswith("no")))
        summ[ver] = s
    sessions = sorted({r["date"] for r in rows})
    summ["sessions_with_a_trade"] = len(sessions)
    json.dump(summ, open(os.path.join(out, f"trades_{month}_summary.json"), "w"), indent=1)
    print(json.dumps(summ, indent=1))


# ------------------------------------------------------------------------------------------------ other readings
def _pyr_multi(O, H_, L, C, i, s, A_, stop, add, trail):
    """'add every 0.10 ADR' read as repeated adds: one more contract at each further 0.10 ADR of open profit, the stop
    to breakeven at the first add, then the trail."""
    E1 = C[i, 186]
    stp = E1 - s * stop * A_
    best = E1
    ents = [E1]
    pnl = lambda px: sum((px - e) * s for e in ents) * PV - len(ents) * COMM_RT  # noqa: E731
    last = 186
    for j in range(187, 264):
        if np.isnan(O[i, j]):
            continue
        last = j
        if (s == 1 and L[i, j] <= stp) or (s == -1 and H_[i, j] >= stp):
            op = O[i, j]
            return pnl(op if (s == 1 and op <= stp) or (s == -1 and op >= stp) else stp)
        fav = H_[i, j] if s == 1 else L[i, j]
        if (fav - best) * s > 0:
            best = fav
        while (best - E1) * s >= len(ents) * add * A_:
            lvl = E1 + s * len(ents) * add * A_
            gap = (s == 1 and O[i, j] > lvl) or (s == -1 and O[i, j] < lvl)
            ents.append(O[i, j] if gap else lvl)
            if (E1 - stp) * s > 0:
                stp = E1
        ts = best - s * trail * A_
        if (ts - stp) * s > 0:
            stp = ts
    return pnl(C[i, last])


def _pyr_multi_trade(O, H_, L, C, i, s, A_, stop, add, trail):
    """_pyr_multi with its adds and exit: ([(add slot, add price), ...], exit slot, exit price, reason, P&L)."""
    E1 = C[i, 186]
    stp0 = stp = E1 - s * stop * A_
    best = E1
    ents, adds = [E1], []
    pnl = lambda px: sum((px - e) * s for e in ents) * PV - len(ents) * COMM_RT  # noqa: E731
    last = 186
    for j in range(187, 264):
        if np.isnan(O[i, j]):
            continue
        last = j
        if (s == 1 and L[i, j] <= stp) or (s == -1 and H_[i, j] >= stp):
            op = O[i, j]
            px = op if (s == 1 and op <= stp) or (s == -1 and op >= stp) else stp
            return adds, j, px, "stop" if stp == stp0 else "stop/trail", pnl(px)
        fav = H_[i, j] if s == 1 else L[i, j]
        if (fav - best) * s > 0:
            best = fav
        while (best - E1) * s >= len(ents) * add * A_:
            lvl = E1 + s * len(ents) * add * A_
            gap = (s == 1 and O[i, j] > lvl) or (s == -1 and O[i, j] < lvl)
            ents.append(O[i, j] if gap else lvl)
            adds.append((j, ents[-1]))
            if (E1 - stp) * s > 0:
                stp = E1
        ts = best - s * trail * A_
        if (ts - stp) * s > 0:
            stp = ts
    return adds, last, C[i, last], "time 16:00", pnl(C[i, last])


def readings(fd, out):
    """2024 - Nov 20 2026 (and Dec 2019 - Dec 2023), 1 MNQ a leg, no account rules: the blind rebuild as round 9 read it,
    and under each other reading of its settings, alone and together."""
    D = H.init(fd)
    S = D.S
    O, H_, L, C = D.O, D.H, D.L, D.C
    B = VER["blind60"]
    cols = {}
    days = []
    for i, d in enumerate(D.days):
        d = int(d)
        if d not in S.S or np.isnan(D.adr[i]):
            continue
        A_ = D.adr[i]
        days.append(d)
        half = is_half(d)
        sd = S.od_side(d, B["k"])
        side = S.on_side(d, B["thr"])
        on = funded_on(S, d, side, 0.0, 1.0, n=1, comm=COMM_RT)[0] if side else 0.0
        on_cap = funded_on(S, d, side, 0.0, min(1.0, 300.0 / A_), n=1, comm=COMM_RT)[0] if side else 0.0
        pyr = pyr_m = 0.0
        if sd != 0 and not half:
            pyr = pyramid(S, d, sd, 0.0, stop=B["stop"], add=B["add"], trail=B["trail"], n=1, comm=COMM_RT, fix_gap=True)[0]
            pyr_m = _pyr_multi(O, H_, L, C, i, sd, A_, B["stop"], B["add"], B["trail"])
        ib = ib_d = 0.0
        if "ib" in S.S[d] and not half:
            res = ib_breakout(S, d, 0.0, stop=0.25, tgt=0.50, n=1, comm=COMM_RT, only_side=sd)
            ib = res[0] if res is not None and res[1] != "both-skip" else 0.0
            ib_d = ib if sd != 0 else 0.0
        for name, v in (("as read in round 9", on + pyr + ib),
                        ("repeated adds every 0.10 ADR", on + pyr_m + ib),
                        ("no IB on days without a drive", on + pyr + ib_d),
                        ("overnight stop capped at $600 a contract", on_cap + pyr + ib),
                        ("all three together", on_cap + pyr_m + ib_d),
                        ("as read, without the overnight trade", pyr + ib)):
            cols.setdefault(name, []).append(v)
    iso = np.array([str(np.datetime64(d, "D")) for d in days])
    res = {}
    for w, a, b in (("2024 - Nov 20 2026", "2024-01-01", "2026-12-31"), ("Dec 2019 - Dec 2023", "2019-12-01", "2023-12-31")):
        m = (iso >= a) & (iso <= b)
        for name, v in cols.items():
            x = np.array(v)[m]
            sh = x.mean() / x.std(ddof=1)
            res[f"{name} | {w}"] = dict(sessions=int(m.sum()), usd_per_day=round(float(x.mean()), 2), daily_sharpe=round(float(sh), 3),
                                        t=round(float(sh * np.sqrt(len(x))), 2))
    json.dump(res, open(os.path.join(out, "readings.json"), "w"), indent=1)
    for k, v in res.items():
        print(k, v)


def cutoff(fd, out):
    """The blind overnight trade's cutoff: round 9's fixed H.THR_B (the 0.80 quantile of |score| on the S&P sessions
    before 2024) against the other assistant's expanding cutoff (the 0.80 quantile of every earlier night's |score|,
    from Feb 2011 on our S&P input). The leg alone at 1 MNQ, stop 1.0 ADR, no day budget, per window: trades, dollars,
    dollars a trade and a session, t on trades; and the expanding cutoff on a few dates."""
    D = H.init(fd)
    S = D.S
    keys = np.array(sorted(k for k, v in S.score_raw.items() if not np.isnan(v)))
    vals = np.abs(np.array([S.score_raw[k] for k in keys]))
    days = [int(d) for d in S.days if int(d) in S.S]
    thr = {d: float(np.quantile(vals[: np.searchsorted(keys, d)], 0.80)) for d in days}
    rows = {}
    for d in days:
        if np.isnan(S.S[d]["adr"]):
            continue
        for name, t in (("fixed", H.THR_B), ("expanding", thr[d])):
            sd = S.on_side(d, t)
            rows.setdefault(name, {})[d] = (sd, funded_on(S, d, sd, 0.0, 1.0, n=1, comm=COMM_RT)[0] if sd else 0.0)
    res = {}
    for w, a, b in (("2021-2023", "2021-01-01", "2023-12-31"), ("2024 - Nov 20 2026", "2024-01-01", "2026-12-31"),
                    ("Dec 2019 - Dec 2023", "2019-12-01", "2023-12-31")):
        for name, R in rows.items():
            ds = [d for d in R if a <= str(np.datetime64(d, "D")) <= b]
            tr = np.array([R[d][1] for d in ds if R[d][0] != 0])
            res[f"{name} | {w}"] = dict(sessions=len(ds), trades=int(len(tr)), usd=round(float(tr.sum()), 2),
                                        usd_per_trade=round(float(tr.mean()), 2), usd_per_session=round(float(tr.sum() / len(ds)), 2),
                                        t=round(float(tr.mean() / tr.std(ddof=1) * np.sqrt(len(tr))), 2),
                                        same_side_as_fixed=int(sum(1 for d in ds if R[d][0] == rows["fixed"][d][0] != 0)))
    marks = {}
    for iso in ("2021-01-04", "2024-01-02", "2025-01-02", "2026-01-02", "2026-10-26"):
        d = int(np.datetime64(iso, "D").astype(int))
        d = min(x for x in days if x >= d)
        marks[str(np.datetime64(d, "D"))] = dict(expanding_cutoff=round(thr[d], 4), score=round(float(S.S[d]["score"]), 4))
    res["cutoff on"] = marks
    json.dump(res, open(os.path.join(out, "cutoff.json"), "w"), indent=1)
    for k, v in res.items():
        print(k, v)


# ------------------------------------------------------------------------------------------------ Lucid's daily limit
def _leg_path(H_, L, i, s, ents, j_first, jx, pnl, stopped, ncol, lag=0):
    """A leg's value per contract at every 5-minute slot of the session: 0 before its first bar; then the open P&L at
    each bar's worst price; at the exit bar the realized P&L if it was stopped, else the lower of the open value and
    the realized P&L; after it, the realized P&L (commission included). ents: (slot, price, filled inside that bar).
    lag 0 counts a fill inside a bar from that bar (as if the bar's worst price came after it: the worst order); lag 1
    from the next bar (the best order). 5-minute bars cannot tell which."""
    v = np.zeros(ncol)
    prev = 0.0
    for j in range(j_first, jx + 1):
        if np.isnan(L[i, j]):
            v[j] = prev
            continue
        w = L[i, j] if s == 1 else H_[i, j]
        ow = sum(s * (w - e) * PV for ja, e, inside in ents if ja + (lag if inside else 0) <= j)
        v[j] = ow if j < jx else (pnl if stopped else min(ow, pnl))
        prev = v[j]
    v[jx + 1:] = pnl
    return v


HALTS = set()


def _day(D, i, d, ver, n, rule, room=600.0):
    """One session of a fresh funded Lucid 25K account (budget $600, n MNQ a leg) under a day rule ("risk": the
    indicator's, each leg's planned risk held all day; "net": the other assistant's, open risk + new risk - the day's
    realized P&L must fit): the legs taken, the day's P&L and its value path (realized + open, worst prices)."""
    S = D.S
    O, H_, L, C = D.O, D.H, D.L, D.C
    p = VER[ver]
    A_ = D.adr[i]
    ncol = O.shape[1]
    legs = []                                     # (key, xkey, side, risk $, pnl $ per contract, path per contract)
    side = S.on_side(d) if p["thr"] is None else S.on_side(d, p["thr"])
    if side != 0:
        r = S.S[d]["on"]
        j0 = int(sess_cols(np.array([r["t"]]))[0][0] // 5)
        dist = p["on_stop"] * A_ if ver == "asbuilt" else min(p["on_stop"] * A_, room / (n * PV))
        if ver != "asbuilt" or dist * PV * n <= room:
            pnl = funded_on(S, d, side, 0.0, dist / A_, n=1, comm=COMM_RT)[0]
            if ver == "asbuilt":
                assert abs(pnl - H.LEGS["asbuilt"][d]["on"][side]) < 1e-6, (d, "on")
            px, why, jj = R7._manage(O, H_, L, C, i, side, r["E"], r["E"] - side * dist, np.nan, j0 + 1, 186, 2, 1)
            if abs((px - r["E"]) * side * PV - COMM_RT - pnl) > 1e-6:
                # the limit-down halts of March 2020 (Mar 9, 13, 16): the night's bars end early and the engine prices
                # the exit after the halt; the path runs to the halt and the realized P&L is the engine's
                assert why == 3 and str(np.datetime64(d, "D"))[:7] == "2020-03", (d, why)
                HALTS.add(str(np.datetime64(d, "D")))
            legs.append((float(j0) - 400.0, float(jj) - 400.0, side, dist * PV, pnl,
                         *(_leg_path(H_, L, i, side, [(j0 + 1, r["E"], False)], j0 + 1, jj, pnl, why == 1, ncol, g) for g in (0, 1))))
    half = is_half(d)
    sd = S.od_side(d, p["k"])
    src = "asbuilt" if ver == "asbuilt" else "B60"
    if sd != 0 and not half:
        ja, pa, jx, px, why, pnl = _pyr(O, H_, L, C, i, sd, A_, p["stop"], p["add"], p["trail"])
        ref = H.LEGS[src][d]["pyr"]
        assert ref is not None and abs(ref[4] - pnl) < 1e-6 and ref[2] == sd, (d, ver, "pyr")
        ents = [(187, C[i, 186], False)] + ([(ja, pa, True)] if ja is not None else [])
        legs.append((ref[0], ref[5], sd, p["stop"] * A_ * PV, pnl,
                     *(_leg_path(H_, L, i, sd, ents, 187, jx, pnl, not why.startswith("time"), ncol, g) for g in (0, 1))))
    if "ib" in S.S[d] and not half:
        res = ib_breakout(S, d, 0.0, stop=0.25, tgt=0.50, n=1, comm=COMM_RT, only_side=sd)
        if res is not None and res[1] != "both-skip":
            ib = S.S[d]["ib"]
            s_, j, E = R7._stop_entry(O, H_, L, i, ib["H"] + 0.25 if sd >= 0 else np.nan, ib["L"] - 0.25 if sd <= 0 else np.nan, 198, 227)
            if res[1] == "stop-fillbar":
                px, why, jj = E - s_ * 0.25 * A_, 1, j
            else:
                px, why, jj = R7._manage(O, H_, L, C, i, s_, E, E - s_ * 0.25 * A_, E + s_ * 0.50 * A_, j, 264, 1, 1)
            ref = H.LEGS[src][d]["ib"]
            assert ref is not None and abs(ref[4] - res[0]) < 1e-6 and ref[2] == s_, (d, ver, "ib")
            legs.append((ref[0], ref[5], s_, 0.25 * A_ * PV, res[0],
                         *(_leg_path(H_, L, i, s_, [(j, E, True)], j, jj, res[0], why == 1, ncol, g) for g in (0, 1))))
    # the budget, in entry order (the overnight first, as the pools take it)
    taken, used = [], 0.0
    for key, xk, sd_, rk1, pnl, path, path1 in sorted(legs, key=lambda x: x[0]):
        rk = rk1 * n
        if rule == "net" and taken:
            real = sum(t[4] * n for t in taken if t[1] <= key)
            ok = sum(t[3] * n for t in taken if t[1] > key) + rk - real <= room + 1e-9
        else:
            ok = used + rk <= room + 1e-9
        if not ok or any(t[2] != sd_ and t[0] <= key < t[1] for t in taken):
            continue
        used += rk
        taken.append((key, xk, sd_, rk1, pnl, path, path1))
    if not taken:
        return 0.0, None, None, []
    return n * sum(t[4] for t in taken), n * sum(t[5] for t in taken), n * sum(t[6] for t in taken), taken


def dll(fd, out):
    """Lucid Flex 25K with the daily loss limit on (the user's accounts): a $600 soft limit on realized plus open P&L
    over the session from 18:00, which flattens everything and locks the account out until the next session. The
    indicator's day budget holds at most $600 of planned risk at 25K and every leg's loss stops at its stop, so the
    limit can only be touched as a stop fills, or by commission or a gap. Checked on every session of the MNQ file for a
    fresh funded 25K account (budget $600, contracts by ADR as the pools size them), as built and blind, under the
    indicator's rule and the other assistant's: the lowest realized-plus-open value inside each session (5-minute bars,
    open legs at each bar's worst price), the sessions that reach -$600, and what flattening there would change."""
    D = H.init(fd)
    S = D.S
    res = {}
    for ver in ("asbuilt", "blind60"):
        for rule in ("risk", "net"):
            low, worst, touch, ndays, near = 0.0, None, [], 0, 0
            for i, d in enumerate(D.days):
                d = int(d)
                if d not in S.S or np.isnan(D.adr[i]):
                    continue
                n = funded_size(D.adr[i], 350.0, nmax=10)
                pnl, val, val1, taken = _day(D, i, d, ver, n, rule)
                if val is None:
                    continue
                ndays += 1
                vmin, vmin1 = float(val.min()), float(val1.min())
                if vmin < low:
                    low, worst = vmin, (str(np.datetime64(d, "D")), round(vmin, 2), round(pnl, 2), n, len(taken))
                near += vmin <= -550.0
                if vmin <= -600.0:
                    iso = str(np.datetime64(d, "D"))
                    kind = ("halt night" if iso in HALTS else "at a stop (the day ends there, commission over $600)"
                            if pnl <= vmin + 0.01 else "in the best order the session stays above -$600" if vmin1 > -600.0
                            else "below -$600 in either order, then recovered")
                    touch.append(dict(date=iso, contracts=n, lowest_worst_order=round(vmin, 2), lowest_best_order=round(vmin1, 2),
                                      day_pnl=round(pnl, 2), kind=kind))
            kinds = {}
            for t in touch:
                kinds[t["kind"]] = kinds.get(t["kind"], 0) + 1
            # flattening at -$600: a day ending below it gains the difference; a day that recovered after touching it
            # would lose the recovery (counted only where the touch holds in the best order too)
            gain = sum(-600.0 - t["day_pnl"] for t in touch if t["day_pnl"] < -600.0)
            lost = sum(-600.0 - t["day_pnl"] for t in touch if t["day_pnl"] > -600.0 and t["lowest_best_order"] <= -600.0)
            unsure = sum(-600.0 - t["day_pnl"] for t in touch if t["day_pnl"] > -600.0 and t["lowest_best_order"] > -600.0)
            res[f"{ver} | {rule}"] = dict(sessions_with_a_leg=ndays, lowest_value=round(low, 2), lowest_session=worst,
                                         sessions_at_or_below_550=int(near), sessions_reaching_600=len(touch), by_kind=kinds,
                                         flattening_gain_usd=round(gain, 2), flattening_cost_usd=round(lost, 2),
                                         cost_if_the_worst_order_is_right_usd=round(unsure, 2), reaching=touch)
            print(ver, rule, res[f"{ver} | {rule}"], flush=True)
    res["halt nights (exit priced by the engine)"] = sorted(HALTS)
    json.dump(res, open(os.path.join(out, "dll.json"), "w"), indent=1)


def nights(fd, out):
    """The blind overnight trade, 2024 - Nov 20 2026, for the other assistant to find the nights its S&P feed drops:
    every night's score (overnight_scores_2024_26.csv) and every trade (overnight_trades_2024_26.csv) at round 9's fixed
    cutoff (H.THR_B): 1 MNQ, stop 1.0 ADR, no day budget, out at 09:30, $1.00 a round turn, actual prices."""
    D = H.init(fd)
    S = D.S
    O, H_, L, C = D.O, D.H, D.L, D.C
    sc, tr, raw = [], [], []
    for i, d in enumerate(D.days):
        d = int(d)
        iso = str(np.datetime64(d, "D"))
        if d not in S.S or iso < "2024-01-01" or np.isnan(D.adr[i]):
            continue
        score = S.S[d]["score"]
        side = S.on_side(d, H.THR_B)
        sc.append(dict(date=iso, score="" if np.isnan(score) else round(float(score), 4), traded="BUY" if side == 1 else "SELL" if side == -1 else ""))
        if side != 0:
            r = S.S[d]["on"]
            A_ = D.adr[i]
            j0 = int(sess_cols(np.array([r["t"]]))[0][0] // 5)
            pnl = funded_on(S, d, side, 0.0, 1.0, n=1, comm=COMM_RT)[0]
            px, why, jj = R7._manage(O, H_, L, C, i, side, r["E"], r["E"] - side * A_, np.nan, j0 + 1, 186, 2, 1)
            assert abs((px - r["E"]) * side * PV - COMM_RT - pnl) < 1e-6
            raw.append(pnl)
            tr.append(dict(date=iso, entry=clock(d, j0, True), score=round(float(score), 4), side="BUY" if side == 1 else "SELL",
                           adr=round(A_, 2), entry_price=r["E"], exit=clock(d, jj, True) if why != 1 else clock(d, jj) + " bar",
                           exit_price=round(px, 2), exit_reason="stop" if why == 1 else "time 09:30", pnl_usd=round(pnl, 2)))
    for name, rows in (("overnight_scores_2024_26.csv", sc), ("overnight_trades_2024_26.csv", tr)):
        with open(os.path.join(out, name), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    tot = round(float(sum(raw)), 2)
    ref = json.load(open(os.path.join(out, "cutoff.json")))["fixed | 2024 - Nov 20 2026"]      # r9_compare.py cutoff, same input
    assert len(tr) == ref["trades"] and abs(tot - ref["usd"]) < 0.01, (len(tr), tot, ref)
    print(len(sc), "nights,", sum(1 for r in sc if r["score"] == ""), "without a score;", len(tr), "trades,", tot, flush=True)
    # 1 MNQ a leg in the other assistant's window (Mar 2021 - Dec 2023), actual prices, no budget and $600 (its rule)
    LG = {"asbuilt": H.LEGS["asbuilt"], "B60": H.LEGS["B60"]}
    unit = {}
    for lim, room in (("none", 1e9), ("risk", 600.0), ("net", 600.0)):
        for tag, on in (("with", "blind"), ("without", None)):
            x = [H.unit_day(S, LG, int(d), "B60", on, "risk" if lim == "none" else lim, room)[0]
                 for d in D.days if int(d) in S.S and not np.isnan(S.S[int(d)]["adr"]) and "2021-03-01" <= str(np.datetime64(int(d), "D")) <= "2023-12-31"]
            unit[f"blind | {lim} | {tag} | Mar 2021 - Dec 2023"] = dict(sessions=len(x), usd_per_day=round(float(np.mean(x)), 2))
    json.dump(unit, open(os.path.join(out, "unit_mar2021.json"), "w"), indent=1)
    for k, v in unit.items():
        print(k, v)


# ------------------------------------------------------------------------------------------------ Nov 29: two exports
DRIVE_IB_FIELDS = ["date", "pyramid_usd", "add_filled", "ib_side", "ib_entry_time", "ib_usd", "day_usd", "drive", "first_5min_adr",
                   "adr", "pyr_entry_price", "add_time", "add_price", "pyr_exit_time", "pyr_exit_price", "pyr_exit_reason",
                   "ib_low", "ib_high", "ib_entry_price", "ib_exit_time", "ib_exit_price", "ib_exit_reason", "note"]


def drive_ib(fd, out, a="2021-03-01", b="2023-12-31"):
    """Every session of Mar 2021 - Dec 2023 (the other assistant's window) at 1 MNQ a leg: the blind rebuild's drive
    pyramid and ONR's 60-minute IB as round 9 ran them ("blind60"), no overnight trade, no day budget, $1.00 a round
    turn, no slippage; one row per session, days without a trade included. Each leg's P&L is the engine's own
    (engine.pyramid with fix_gap / engine.ib_breakout), each day equals r9_honest.unit_day without the overnight trade
    and with no budget, and the window's mean equals unit_mar2021.json's "blind | none | without"."""
    D = H.init(fd)
    S = D.S
    O, H_, L, C = D.O, D.H, D.L, D.C
    p = VER["blind60"]
    LG = {"asbuilt": H.LEGS["asbuilt"], "B60": H.LEGS["B60"]}
    rows, days, fb, fb_raw, by_exit, by_month = [], [], [], [], {}, {}
    n = dict(drive_days=0, adds=0, ib_trades=0, ib_stop_in_fill_bar=0, ib_both_in_one_bar=0, ib_no_fill=0, half_days=0)
    tot = dict(pyramid=0.0, ib=0.0, half_day_legs_not_traded=0.0)
    for i, d in enumerate(D.days):
        d = int(d)
        date = str(np.datetime64(d, "D"))
        if not (a <= date <= b) or d not in S.S or np.isnan(S.S[d]["adr"]):
            continue
        A_ = D.adr[i]
        assert A_ == S.S[d]["adr"]
        half = is_half(d)
        sd = S.od_side(d, p["k"])
        lg = LG["B60"][d]
        mv = (C[i, 186] - S.S[d]["rOpen"]) / A_ if "rOpen" in S.S[d] else np.nan
        r = {k: "" for k in DRIVE_IB_FIELDS}
        r.update(date=date, drive="BUY" if sd == 1 else "SELL" if sd == -1 else "none",
                 first_5min_adr=round(float(mv), 4) if np.isfinite(mv) else "", adr=round(A_, 2))
        x_pyr = x_ib = 0.0
        if half:
            n["half_days"] += 1
            r["note"] = "half day: no pyramid or IB (the indicator's rule)"
            tot["half_day_legs_not_traded"] += sum(lg[k][4] for k in ("pyr", "ib") if lg[k] is not None)
        if sd != 0 and not half:
            x_pyr = pyramid(S, d, sd, 0.0, stop=p["stop"], add=p["add"], trail=p["trail"], n=1, comm=COMM_RT, fix_gap=True)[0]
            ja, pa, jx, px, why, pnl2 = _pyr(O, H_, L, C, i, sd, A_, p["stop"], p["add"], p["trail"])
            assert abs(x_pyr - pnl2) < 1e-6 and abs(x_pyr - lg["pyr"][4]) < 1e-6, (date, x_pyr, pnl2, lg["pyr"])
            n["drive_days"] += 1
            n["adds"] += ja is not None
            # the add bar also traded at or through the entry, where the breakeven stop the add sets would sit: a
            # 5-minute bar cannot say whether that came before or after the add (the engine assumes before)
            if ja is not None and ((sd == 1 and L[i, ja] <= C[i, 186]) or (sd == -1 and H_[i, ja] >= C[i, 186])):
                n["add_bar_back_to_entry"] = n.get("add_bar_back_to_entry", 0) + 1
            r.update(add_filled="yes" if ja is not None else "no", pyr_entry_price=C[i, 186],
                     add_time="" if ja is None else clock(d, ja)[11:] + " bar", add_price="" if ja is None else f"{pa:.2f}",
                     pyr_exit_time=clock(d, jx, True)[11:] if why.startswith("time") else clock(d, jx)[11:] + " bar",
                     pyr_exit_price=round(px, 2), pyr_exit_reason=why)
        else:
            r["add_filled"] = ""
        if "ib" in S.S[d] and not half:
            ib = S.S[d]["ib"]
            r.update(ib_low=ib["L"], ib_high=ib["H"])
            res = ib_breakout(S, d, 0.0, stop=0.25, tgt=0.50, n=1, comm=COMM_RT, only_side=sd)
            if res is None:
                n["ib_no_fill"] += 1
                assert lg["ib"] is None
                r["note"] = "IB: no fill 10:30-13:00" + ("" if sd == 0 else " (drive's side only)")
            elif res[1] == "both-skip":
                n["ib_both_in_one_bar"] += 1
                assert lg["ib"] is None
                r["note"] = "IB: both stop orders inside one 5-minute bar, no trade"
            else:
                buy, sell = ib["H"] + 0.25, ib["L"] - 0.25
                s_, j, E = R7._stop_entry(O, H_, L, i, buy if sd >= 0 else np.nan, sell if sd <= 0 else np.nan, 198, 227)
                assert s_ == res[2]
                if res[1] == "stop-fillbar":
                    px, why, jj = E - s_ * 0.25 * A_, 1, j
                    n["ib_stop_in_fill_bar"] += 1
                    p2, w2, j2 = R7._manage(O, H_, L, C, i, s_, E, E - s_ * 0.25 * A_, E + s_ * 0.50 * A_, j + 1, 264, 0, 1)
                    fb.append(dict(date=date, side="BUY" if s_ == 1 else "SELL", fill_bar=clock(d, j)[11:], bar_open=O[i, j],
                                   bar_high=H_[i, j], bar_low=L[i, j], bar_close=C[i, j], entry=round(E, 2), adr=round(A_, 2),
                                   stop=round(E - s_ * 0.25 * A_, 2), target=round(E + s_ * 0.50 * A_, 2), ib_usd=round(res[0], 2),
                                   from_next_bar_exit={1: "stop", 2: "target"}.get(w2, "time 16:00"),
                                   from_next_bar_usd=round((p2 - E) * s_ * PV - COMM_RT, 2)))
                    fb_raw.append((res[0], (p2 - E) * s_ * PV - COMM_RT))
                else:
                    px, why, jj = R7._manage(O, H_, L, C, i, s_, E, E - s_ * 0.25 * A_, E + s_ * 0.50 * A_, j, 264, 1, 1)
                x_ib = res[0]
                assert abs((px - E) * s_ * PV - COMM_RT - x_ib) < 1e-6 and abs(x_ib - lg["ib"][4]) < 1e-6, (date, x_ib, lg["ib"])
                n["ib_trades"] += 1
                r.update(ib_side="BUY" if s_ == 1 else "SELL", ib_entry_time=clock(d, j)[11:] + " bar", ib_entry_price=round(E, 2),
                         ib_exit_time=clock(d, jj)[11:] + " bar" if why in (1, 2) else clock(d, jj, True)[11:],
                         ib_exit_price=round(px, 2),
                         ib_exit_reason=("stop in the fill bar" if res[1] == "stop-fillbar" else "stop") if why == 1
                         else "target" if why == 2 else "time 16:00")
                e_ = by_exit.setdefault(r["ib_exit_reason"], [0, 0.0])   # the engine's unrounded dollars
                e_[0] += 1
                e_[1] += x_ib
        day = H.unit_day(S, LG, d, "B60", None, "risk", 1e9)[0]
        assert abs(day - (x_pyr + x_ib)) < 1e-6, (date, day, x_pyr, x_ib)
        tot["pyramid"] += x_pyr
        tot["ib"] += x_ib
        bm = by_month.setdefault(date[:7], dict(pyramid_usd=0.0, ib_usd=0.0, drive_days=0, adds=0, ib_trades=0))
        bm["pyramid_usd"] += x_pyr
        bm["ib_usd"] += x_ib
        bm["drive_days"] += int(sd != 0 and not half)
        bm["adds"] += int(r["add_filled"] == "yes")
        bm["ib_trades"] += int(r["ib_side"] != "")
        days.append(day)
        # the day as the sum of the two rounded legs, so that every row adds up as printed
        r.update(pyramid_usd=round(x_pyr, 2), ib_usd=round(x_ib, 2), day_usd=round(round(x_pyr, 2) + round(x_ib, 2), 2))
        rows.append(r)
    ref = json.load(open(os.path.join(out, "unit_mar2021.json")))["blind | none | without | Mar 2021 - Dec 2023"]
    mean = float(np.mean(days))
    assert len(days) == ref["sessions"] and round(mean, 2) == ref["usd_per_day"], (len(days), mean, ref)
    tag = f"{a[:7]}_{b[:7]}"
    with open(os.path.join(out, f"drive_ib_{tag}.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=DRIVE_IB_FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(out, f"drive_ib_{tag}_fillbar_stops.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(fb[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(fb)
    assert sum(v[0] for v in by_exit.values()) == n["ib_trades"] and abs(sum(v[1] for v in by_exit.values()) - tot["ib"]) < 1e-6
    for k_ in ("drive_days", "adds", "ib_trades"):
        assert sum(v[k_] for v in by_month.values()) == n[k_], k_
    assert abs(sum(v["pyramid_usd"] for v in by_month.values()) - tot["pyramid"]) < 1e-6
    assert abs(sum(v["ib_usd"] for v in by_month.values()) - tot["ib"]) < 1e-6
    summ = dict(window=f"{a} to {b}", sessions=len(days), usd_total=round(float(np.sum(days)), 2), usd_per_session=round(mean, 4),
                pyramid_usd=round(tot["pyramid"], 2), ib_usd=round(tot["ib"], 2), counts=n,
                ib_by_exit={k: dict(trades=v[0], usd=round(v[1], 2)) for k, v in sorted(by_exit.items())},
                fill_bar_stops_from_next_bar=dict(trades=len(fb), usd=round(sum(y for _, y in fb_raw), 2),
                                                  as_stopped_usd=round(sum(x_ for x_, _ in fb_raw), 2)),
                csv_column_sums=dict(pyramid_usd=round(sum(r_["pyramid_usd"] for r_ in rows), 2),
                                     ib_usd=round(sum(r_["ib_usd"] for r_ in rows), 2),
                                     day_usd=round(sum(r_["day_usd"] for r_ in rows), 2),
                                     note="the CSV's leg dollars are rounded to the cent row by row (stops and targets are not "
                                          "on the tick) and day_usd is their sum, so its columns sum a few cents off the "
                                          "engine's unrounded totals above"),
                by_month={k_: {x: (round(y, 2) if isinstance(y, float) else y) for x, y in v.items()} for k_, v in sorted(by_month.items())},
                half_days_if_traded=dict(legs_usd=round(tot["half_day_legs_not_traded"], 2),
                                         usd_per_session=round((float(np.sum(days)) + tot["half_day_legs_not_traded"]) / len(days), 4)),
                checks="every pyramid equals engine.pyramid (fix_gap) and every IB engine.ib_breakout to the cent; every day equals "
                       "r9_honest.unit_day without the overnight trade and with no budget; the mean equals unit_mar2021.json")
    json.dump(summ, open(os.path.join(out, f"drive_ib_{tag}_summary.json"), "w"), indent=1)
    print(json.dumps(summ, indent=1))


F8_ID = "F8|stretch|k0.2|until13:00|stop_0.25adr"
F8_FIELDS = ["date", "period", "side", "open_0930", "stretch", "buy_stop", "sell_stop", "fill_bar", "entry_price", "stop_price",
             "exit_time", "exit_price", "exit_reason", "pnl_usd", "risk_usd", "adr", "half_day", "screen_pnl_usd"]


def f8(fd, out):
    """Round 7's F8 (the selected configuration, F8_ID) trade by trade on the user's MNQ file. pnl_usd: as the account
    pools trade it (r7_accounts.precompute) at 1 MNQ, no slippage, $1.00 a round turn, out at the 15:55 bar's close;
    screen_pnl_usd: the screen's convention (research7.k_f8: 1 tick on each fill, out at the 16:00 bar's open). The
    pools skip half days; the screen does not. The screen's design and out-of-sample totals are checked against
    results_r7/all_configs.json."""
    D = H.init(fd)
    P = R7.Inputs(D)
    S = D.S
    O, H_, L, C = D.O, D.H, D.L, D.C
    legs = X.G["legs"]
    cfg = [c for c in R7.configs() if c["id"] == F8_ID]
    assert len(cfg) == 1
    rr = R7.run(P, cfg[0])
    scr = R7.net_pts(rr, R7.SLIP1) * PV
    st = P.f8x["stretch"]
    rows = []
    for i, d in enumerate(D.days):
        d = int(d)
        lg = legs.get(d)
        pool = lg["F8"] if lg is not None else []
        if not pool and rr["rt"][i] == 0:
            continue
        A_, op, X_ = D.adr[i], O[i, 186], st[i]
        buy = math.ceil((op + 0.2 * X_) / 0.25) * 0.25
        sell = math.floor((op - 0.2 * X_) / 0.25) * 0.25
        s_, j, px = R7._stop_entry(O, H_, L, i, buy, sell, 187, 227)
        assert s_ != 0 and rr["rt"][i] == 1 and len(pool) == 1 and rr["side"][i] == s_ and rr["es"][i] == j and rr["ep"][i] == px, (d, s_, pool)
        key, nm, s2, rk, pnl, xk = pool[0]
        assert s2 == s_ and key == j + 0.5 and abs(rk - 0.25 * A_ * PV) < 1e-9
        ex, why, jj = R7._manage(O, H_, L, C, i, s_, px, px - s_ * 0.25 * A_, np.nan, j, 264, 1, 1)
        assert abs((ex - px) * s_ * PV - COMM_RT - pnl) < 1e-6, (d, ex, px, pnl)
        date = str(np.datetime64(d, "D"))
        per = "design" if date <= R7.DESIGN_END else "out of sample" if R7.OOS_START <= date <= R7.OOS_END else "neither"
        rows.append(dict(date=date, period=per,
                         side="BUY" if s_ == 1 else "SELL", open_0930=op, stretch=round(float(X_), 4), buy_stop=buy, sell_stop=sell,
                         fill_bar=clock(d, j)[11:], entry_price=px, stop_price=round(px - s_ * 0.25 * A_, 4),
                         exit_time=clock(d, jj)[11:] + " bar" if why == 1 else clock(d, jj, True)[11:],
                         exit_price=round(float(ex), 4), exit_reason={1: "stop", 0: "time 16:00"}.get(why, "session end (half day)"),
                         pnl_usd=round(pnl, 2), risk_usd=round(0.25 * A_ * PV, 2), adr=round(A_, 2), half_day="yes" if is_half(d) else "",
                         screen_pnl_usd=round(float(scr[i]), 2)))
    ref = {r["id"]: r for r in json.load(open(os.path.join(os.path.dirname(out.rstrip("/")) or ".", "results_r7", "all_configs.json")))}[F8_ID]
    for per, lab in (("design", "design"), ("oos", "out of sample")):
        got = sum(r["screen_pnl_usd"] for r in rows if r["period"] == lab)
        assert abs(got - ref[per]["usd_1mnq"]) < 0.05 * ref[per]["trades"] + 0.01, (per, got, ref[per]["usd_1mnq"])
        assert sum(1 for r in rows if r["period"] == lab) == ref[per]["trades"], (per, ref[per]["trades"])
    with open(os.path.join(out, "f8_trades.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=F8_FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    by = {}
    for r in rows:
        y = r["date"][:4]
        b = by.setdefault(y, dict(trades=0, pool_usd=0.0, screen_usd=0.0))
        b["trades"] += 1
        b["pool_usd"] += r["pnl_usd"]
        b["screen_usd"] += r["screen_pnl_usd"]
    summ = dict(config=F8_ID, trades=len(rows), half_day_trades=sum(1 for r in rows if r["half_day"]),
                stops=sum(1 for r in rows if r["exit_reason"] == "stop"),
                by_year={y: {k: round(v, 2) if isinstance(v, float) else v for k, v in b.items()} for y, b in sorted(by.items())},
                design=dict(trades=ref["design"]["trades"], t=round(ref["design"]["t"], 2), screen_usd=round(ref["design"]["usd_1mnq"], 2)),
                out_of_sample=dict(trades=ref["oos"]["trades"], t=round(ref["oos"]["t"], 2), screen_usd=round(ref["oos"]["usd_1mnq"], 2)))
    json.dump(summ, open(os.path.join(out, "f8_trades_summary.json"), "w"), indent=1)
    print(json.dumps(summ, indent=1))


OUT_VAR = {"book": dict(), "skip": dict(legs=("pyr", "ib")), "on->F8": dict(legs=("F8", "pyr", "ib")),
           "ib->F8": dict(legs=("on", "pyr", "F8"))}


def _unpaid_run(flags):
    """Longest run of consecutive calendar months without a payout (flags: True = paid)."""
    best = cur = 0
    for f in flags:
        cur = 0 if f else cur + 1
        best = max(best, cur)
    return best


def _outcome_job(a):
    """One pool run (round 7's classes, last 5 years): its net a year, worst full year, paid months, gaps between payouts,
    payouts, funded accounts and the daily standard deviation of its cash."""
    import research4 as R4
    import topstep_sim as T
    from account import USER_ADDON, USER_EVAL
    vname, acct, off = a
    S = X.G["D"].S
    ek, fk = X.kwargs(acct, OUT_VAR[vname], 0.0)
    k0 = X.start_k(S, "5y", off)
    ev = R4.sim_pool(S, 5, 10, k0, len(S.days), ek, fk)
    if acct == "topstep":
        cash = T.cash_flows(S, k0, ev, "noact", 50)
    else:
        cash = T.cash_flows(S, k0, ev, "standard", 50, fee_per_buy=USER_EVAL[50] + (USER_ADDON if acct == "lucid_addon" else 0.0))
    per, fy = X.WINDOWS["5y"]
    res = T.summarise_run(S, k0, cash, ev, per, fy)
    p = res["periods"]["last 5y"]
    cal = [T.iso(S, k) for k in range(k0, len(S.days))]
    _, a_, b_ = per[0]
    idx = [i for i, d in enumerate(cal) if a_ <= d <= b_]
    i0, i1 = idx[0], idx[-1]
    pays = sorted({k - k0 for k, kind, _, _ in ev if kind == "payout" and i0 <= k - k0 <= i1})
    pts = [dt.date.fromisoformat(cal[i0])] + [dt.date.fromisoformat(cal[i]) for i in pays] + [dt.date.fromisoformat(cal[i1])]
    gaps = [(pts[j + 1] - pts[j]).days / 30.44 for j in range(len(pts) - 1)]
    x = np.asarray(cash[i0:i1 + 1], float)
    # the other assistant's calendar-month measure: a month is paid if any account of the pool is paid in it; the
    # longest run of unpaid months, over the window and in every 12-month window started monthly (r141's design)
    months = sorted({cal[i][:7] for i in range(i0, i1 + 1)})
    paid = {cal[i][:7] for i in pays}
    flags = [m in paid for m in months]
    w12 = [_unpaid_run(flags[q:q + 12]) for q in range(len(flags) - 11)]
    return a, dict(M=p["M"], W=p["W"], months_paid=p["months_paid"], gap=p["gap"], dry4=sum(g >= 4.0 for g in gaps),
                   payouts=sum(1 for k, kind, _, _ in ev if kind == "payout" and i0 <= k - k0 <= i1), sd_day=float(x.std(ddof=1)),
                   run=_unpaid_run(flags), p_run4_12m=float(np.mean([r >= 4 for r in w12])))


def outcomes(fd, out):
    """The other assistant's Lucid outcome measures on our 5 + 5 pools (last 5 years, 12 start dates): the book, the book
    without the funded overnight trade, and F8 in place of it. A dry spell is a stretch of 4 x 30.44 days or longer
    from the window's start or a payout to the next payout or the window's end, counted on the pool (any account's
    payout ends it). Net a year and the worst full year are checked against results_r7/accounts.csv and
    results_site_r8/skip_pools.csv."""
    from multiprocessing import get_context
    import research4 as R4
    X.init(fd, 0.0)
    jobs = [(v, a, o) for v in OUT_VAR for a in X.ACCTS for o in R4.OFFSETS]
    with get_context("fork").Pool(4) as pool:
        res = pool.map(_outcome_job, jobs, chunksize=3)
    agg = {}
    for (v, a, o), r in res:
        agg.setdefault((v, a), []).append(r)
    summ = {}
    for (v, a), rs in agg.items():
        summ[f"{v} | {a}"] = dict(starts=len(rs), net_per_year=round(float(np.mean([r["M"] for r in rs]))),
                                  worst_full_year=round(float(np.mean([r["W"] for r in rs]))),
                                  months_with_payout_pct=round(float(np.mean([r["months_paid"] for r in rs])), 1),
                                  longest_gap_months=round(float(np.mean([r["gap"] for r in rs])), 1),
                                  longest_gap_months_max=round(float(np.max([r["gap"] for r in rs])), 1),
                                  dry_spells_4m=round(float(np.mean([r["dry4"] for r in rs])), 2),
                                  payouts=round(float(np.mean([r["payouts"] for r in rs])), 1),
                                  pool_daily_sd_usd=round(float(np.mean([r["sd_day"] for r in rs])), 1),
                                  unpaid_months_longest_run=round(float(np.mean([r["run"] for r in rs])), 2),
                                  p_unpaid_run_4m_in_12m_windows_pct=round(100.0 * float(np.mean([r["p_run4_12m"] for r in rs])), 1),
                                  # each start's own figure, starts 0, 5, ... 55 sessions after Nov 15 2021
                                  by_start=dict(dry_spells_4m=[r["dry4"] for r in rs], unpaid_months_longest_run=[r["run"] for r in rs],
                                                longest_gap_months=[round(r["gap"], 2) for r in rs]))
    here = os.path.dirname(os.path.abspath(__file__))
    acc = {(r["variant"], r["account"]): r for r in csv.DictReader(open(os.path.join(here, "results_r7", "accounts.csv")))}
    for v in ("book", "on->F8", "ib->F8"):
        for a in X.ACCTS:
            s_ = summ[f"{v} | {a}"]
            assert (s_["net_per_year"], s_["worst_full_year"]) == (int(acc[(v, a)]["net_5y"]), int(acc[(v, a)]["worst_year_5y"])), (v, a)
    sk = {r["id"]: r for r in csv.DictReader(open(os.path.join(here, "results_site_r8", "skip_pools.csv")))}
    for a, k in (("topstep", "topstep-book"), ("lucid40", "lucid40-book"), ("lucid_addon", "lucid_addon-book")):
        s_ = summ[f"skip | {a}"]
        assert (s_["net_per_year"], s_["worst_full_year"]) == (int(sk[k]["without_5y"]), int(sk[k]["without_worst"])), a
    json.dump(summ, open(os.path.join(out, "f8_outcomes.json"), "w"), indent=1)
    print(json.dumps(summ, indent=1))


_CNT = {}


def _counting_step(self, d):
    """r7_accounts.Funded7.step's leg choice with counters (offered, taken, refused by the budget, refused for a position
    open on the other side); it then runs the real step, and refusals() checks the pool's events are unchanged."""
    from account import is_half as _half
    c = _CNT
    S, r = self.S, self.S.S[d]
    m = self.m
    fl = self.lock_after_pay if self.npay > 0 else (self.lock if self.peak >= self.R["mll"] + self.lock else self.peak - self.R["mll"])
    cushion = self.pnl - fl
    if cushion >= self.abandon * m and not np.isnan(r["adr"]):
        room = min(self.day_budget * m, cushion - 10.0 * m)
        used, adr = 0.0, r["adr"]
        half = self.improved and _half(d)
        n = X.funded_size(adr, self.adr_ref * m, nmax=self.R["fundmax"])
        lg = X.G["legs"][int(d)]
        c["funded_days"] = c.get("funded_days", 0) + 1
        c["room_below_full"] = c.get("room_below_full", 0) + int(room < self.day_budget * m)

        def bump(nm, what):
            e_ = c.setdefault(nm, dict(offered=0, taken=0, refused_budget=0, refused_other_side=0))
            e_[what] += 1
        if "on" in self.r7legs:
            side = S.on_side(d) if self.thr is None else S.on_side(d, self.thr)
            rk = self.on_stop * adr * PV * n
            if side != 0 and not (self.on_long_only and side < 0):
                bump("on", "offered")
                if used + rk <= room:
                    used += rk
                    bump("on", "taken")
                else:
                    bump("on", "refused_budget")
        items = []
        if "pyr" in self.r7legs and not half and lg["pyr"] is not None:
            items.append(lg["pyr"])
        if "ib" in self.r7legs and not half and lg["ib"] is not None:
            items.append(lg["ib"])
        for nm in ("F1", "F3", "F8", "F9"):
            if nm in self.r7legs and not half:
                items += lg[nm]
        items.sort(key=lambda x: x[0])
        taken = []
        for key, nm, side, rk1, _, xkey in items:
            bump(nm, "offered")
            if used + rk1 * n > room:
                bump(nm, "refused_budget")
            elif any(ts != side and tk <= key < tx for tk, ts, tx in taken):
                bump(nm, "refused_other_side")
            else:
                used += rk1 * n
                taken.append((key, side, xkey))
                bump(nm, "taken")
    return X.Funded7._real_step(self, d)


def refusals(fd, out):
    """For the other assistant's budget question: in our 5 + 5 pools (the first start, Nov 15 2021, to Nov 20 2026), how
    often each funded leg is offered, taken, refused by the day budget, or refused because a taken position is open on
    the other side, for the book, the book without the overnight trade, and F8 in place of it; and F8 against the
    drive on the sessions that have both (last 5 years, full sessions)."""
    import research4 as R4
    from account import is_half as _half
    X.init(fd, 0.0)
    S = X.G["D"].S
    k0 = X.start_k(S, "5y", 0)
    X.Funded7._real_step = X.Funded7.step
    res = {}
    try:
        for v in ("book", "skip", "on->F8"):
            for a in X.ACCTS:
                ek, fk = X.kwargs(a, OUT_VAR[v], 0.0)
                X.Funded7.step = X.Funded7._real_step
                ev0 = R4.sim_pool(S, 5, 10, k0, len(S.days), ek, fk)
                _CNT.clear()
                X.Funded7.step = _counting_step
                ev1 = R4.sim_pool(S, 5, 10, k0, len(S.days), ek, fk)
                assert ev0 == ev1, (v, a)
                c = {k: (dict(v_) if isinstance(v_, dict) else v_) for k, v_ in _CNT.items()}
                for nm, e_ in c.items():
                    if isinstance(e_, dict):
                        assert e_["offered"] == e_["taken"] + e_["refused_budget"] + e_["refused_other_side"], (v, a, nm)
                        e_["taken_pct"] = round(100.0 * e_["taken"] / e_["offered"], 1)
                c["room_below_full_pct"] = round(100.0 * c["room_below_full"] / c["funded_days"], 1)
                res[f"{v} | {a}"] = c
    finally:
        X.Funded7.step = X.Funded7._real_step
    lo, hi = np.datetime64("2021-11-15").astype(int), np.datetime64("2026-11-20").astype(int)
    both = same = f8n = drives = 0
    pp, ff = [], []
    for d, lg in X.G["legs"].items():
        if not (lo <= d <= hi) or _half(d):
            continue
        f8_ = lg["F8"][0] if lg["F8"] else None
        f8n += int(f8_ is not None)
        drives += int(lg["pyr"] is not None)
        if f8_ is not None and lg["pyr"] is not None:
            both += 1
            same += int(f8_[2] == lg["pyr"][2])
            pp.append(lg["pyr"][4])
            ff.append(f8_[4])
    res["F8 against the drive, Nov 15 2021 - Nov 20 2026, full sessions"] = dict(
        f8_trades=f8n, drive_days=drives, both=both, f8_on_the_drives_side=same,
        pnl_correlation_on_those_days=round(float(np.corrcoef(pp, ff)[0, 1]), 3))

    # the three RTH legs against a full day budget, session by session (no account path, no cushion): Lucid 25K
    # (n = round(350 / ADR), 1-10, $600) and Lucid 50K (n = round(700 / ADR), 1-20, $1,200); the pools' leg choice
    def choose(lg, n, room, legs):
        items = [lg[k] for k in ("pyr", "ib") if k in legs and lg[k] is not None] + (list(lg["F8"]) if "F8" in legs else [])
        items.sort(key=lambda x: x[0])
        used, taken, fate = 0.0, [], {}
        for key, nm, side, rk1, _, xkey in items:
            if used + rk1 * n > room:
                fate[nm] = "refused_budget"
            elif any(ts != side and tk <= key < tx for tk, ts, tx in taken):
                fate[nm] = "refused_other_side"
            else:
                used += rk1 * n
                taken.append((key, side, xkey))
                fate[nm] = "taken"
        return fate
    full = {}
    for lab, a_, b_ in (("2021-23", "2021-01-01", "2023-12-31"), ("2024-26", "2024-01-01", "2026-11-20")):
        lo_, hi_ = np.datetime64(a_).astype(int), np.datetime64(b_).astype(int)
        ds = sorted(d for d in X.G["legs"] if lo_ <= d <= hi_ and not _half(d) and not np.isnan(S.S[d]["adr"]))
        for size, ref, cap, room in ((25, 350.0, 10, 600.0), (50, 700.0, 20, 1200.0)):
            nn = {d: X.funded_size(S.S[d]["adr"], ref, nmax=cap) for d in ds}
            ibd = [d for d in ds if X.G["legs"][d]["ib"] is not None]
            all3 = [d for d in ibd if X.G["legs"][d]["pyr"] is not None and X.G["legs"][d]["F8"]]
            e_ = dict(full_sessions=len(ds), median_adr=round(float(np.median([S.S[d]["adr"] for d in ds])), 1),
                      three_legs_over_budget_pct=round(100.0 * float(np.mean([0.85 * PV * nn[d] * S.S[d]["adr"] > room for d in ds])), 1),
                      sessions_with_an_ib_fill=len(ibd), with_the_pyramid_and_f8_too=len(all3))
            for v, legs in (("f8_for_the_overnight_trade", ("pyr", "F8", "ib")), ("without_the_overnight_trade", ("pyr", "ib"))):
                f_ = [choose(X.G["legs"][d], nn[d], room, legs)["ib"] for d in ibd]
                e_[f"ib_{v}"] = {k: round(100.0 * f_.count(k) / len(f_), 1) for k in ("taken", "refused_budget", "refused_other_side")}
            f3 = [choose(X.G["legs"][d], nn[d], room, ("pyr", "F8", "ib"))["ib"] for d in all3]
            e_["ib_refused_budget_when_all_three_pct"] = round(100.0 * f3.count("refused_budget") / len(f3), 1)
            full[f"{size}K {lab}"] = e_
    last = max(d for d in X.G["legs"] if not np.isnan(S.S[d]["adr"]))
    full["last session"] = dict(date=str(np.datetime64(last, "D")), adr=round(float(S.S[last]["adr"]), 1),
                                n_25k=X.funded_size(S.S[last]["adr"], 350.0, nmax=10))
    res["the three RTH legs at a full day budget, full sessions"] = full
    json.dump(res, open(os.path.join(out, "f8_budget.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


# ------------------------------------------------------------------------------------------------ Nov 30: F8's entry
# research7._stop_entry treats a bar that touches both stop levels as "no trade" even when the bar OPENED beyond one of
# them; a live stop order is filled at that open, before the bar trades anywhere else. The corrected entry below fills
# at the open first; only a bar that opens between the levels and touches both stays "no trade" (its order is unknown).
def _stop_entry_gap_first_py(O, H, L, i, buy, sell, j0, j1):
    for j in range(j0, j1 + 1):
        if np.isnan(O[i, j]):
            continue
        o, bok, sok = O[i, j], not np.isnan(buy), not np.isnan(sell)
        if bok and o >= buy:
            return 1, j, o
        if sok and o <= sell:
            return -1, j, o
        hu, hd = bok and H[i, j] >= buy, sok and L[i, j] <= sell
        if hu and hd:
            return 0, -2, np.nan
        if hu:
            return 1, j, buy
        if hd:
            return -1, j, sell
    return 0, -1, np.nan


def _f8_kernel_gap_first():
    """research7.k_f8 with the corrected entry, compiled on first use."""
    from numba import njit
    RTH0, RTH1, single = R7.RTH0, R7.RTH1, R7._single
    entry = njit(_stop_entry_gap_first_py)

    @njit
    def k_f8_gf(O, H, L, C, adr, X_, k, cut, smode, flip, g, rt, sf, side, es, ep):
        for i in range(O.shape[0]):
            A = adr[i]
            op = O[i, RTH0]
            if np.isnan(A) or np.isnan(X_[i]) or np.isnan(op):
                continue
            buy = math.ceil((op + k * X_[i]) / 0.25) * 0.25
            sell = math.floor((op - k * X_[i]) / 0.25) * 0.25
            s0, j, px = entry(O, H, L, i, buy, sell, RTH0 + 1, cut - 1)
            if s0 == 0:
                continue
            dist = ((px - op) * s0) if smode == 0 else 0.25 * A
            if dist < 0.25:
                continue
            s = -s0 if flip else s0
            single(O, H, L, C, i, s, px, dist, 0.0, j, RTH1, 1, 1, g, rt, sf, side, es, ep)
    return k_f8_gf


def _f8_side_pts(D, i, s, px, j, xmode):
    """One F8 side from its fill: points net of the screen's costs (xmode 0: 1 tick a fill and $1.00/RT) or gross
    (xmode 1, the pools' convention, costs added by the caller)."""
    A_ = D.adr[i]
    ex, _, _ = R7._manage(D.O, D.H, D.L, D.C, i, s, px, px - s * 0.25 * A_, np.nan, j, 264, 1, xmode)
    return (ex - px) * s - (1.0 if xmode == 0 else 0.0)


def _f8_ambiguous_entry(rule):
    """The corrected entry, with a bar that opens between the levels and touches both (a live OCO fills one side;
    5-minute bars cannot say which) given to the side whose level is nearer the bar's open ("nearer"; a tie goes to
    the worse side) or to the worse of the two sides ("worse", a lower bound). For the pools: reads X.G["D"]."""
    def entry(O, H, L, i, buy, sell, j0, j1):
        for j in range(j0, j1 + 1):
            if np.isnan(O[i, j]):
                continue
            o, bok, sok = O[i, j], not np.isnan(buy), not np.isnan(sell)
            if bok and o >= buy:
                return 1, j, o
            if sok and o <= sell:
                return -1, j, o
            hu, hd = bok and H[i, j] >= buy, sok and L[i, j] <= sell
            if hu and hd:
                D = X.G["D"]
                up, dn = _f8_side_pts(D, i, 1, buy, j, 1), _f8_side_pts(D, i, -1, sell, j, 1)
                worse = 1 if up <= dn else -1
                s_ = worse if rule == "worse" or (buy - o) == (o - sell) else (1 if (buy - o) < (o - sell) else -1)
                return s_, j, buy if s_ == 1 else sell
            if hu:
                return 1, j, buy
            if hd:
                return -1, j, sell
        return 0, -1, np.nan
    return entry


def f8fix(fd, out):
    """F8 with the corrected entry: (1) the published pick as built and corrected, with the skipped sessions counted;
    (2) the 60 F8 configurations re-screened, the same design-period selection and the same out-of-sample rule as
    research7.decide; (3) our 5 + 5 pools (last 5 years, 12 starts) with the corrected F8 leg. The as-built kernel must
    reproduce results_r7/all_configs.json and the book's pools must equal results_r9/f8_outcomes.json."""
    from multiprocessing import get_context
    import research4 as R4
    res = {}
    D = R7.load(fd)
    P = R7.Inputs(D)
    O, H_, L, C = D.O, D.H, D.L, D.C
    here = os.path.dirname(os.path.abspath(__file__))
    pub = {r["id"]: r for r in json.load(open(os.path.join(here, "results_r7", "all_configs.json")))}
    # (1) the published pick, session by session
    Xs = P.f8x["stretch"]
    skipped = opened = 0
    opened_usd = []
    for i in range(D.n):
        if np.isnan(D.adr[i]) or np.isnan(Xs[i]) or np.isnan(O[i, 186]):
            continue
        op = O[i, 186]
        buy, sell = math.ceil((op + 0.2 * Xs[i]) / 0.25) * 0.25, math.floor((op - 0.2 * Xs[i]) / 0.25) * 0.25
        if R7._stop_entry(O, H_, L, i, buy, sell, 187, 227)[0] != 0:
            continue
        s_, j, px = _stop_entry_gap_first_py(O, H_, L, i, buy, sell, 187, 227)
        hit = [j_ for j_ in range(187, 228) if not np.isnan(O[i, j_]) and (H_[i, j_] >= buy or L[i, j_] <= sell)]
        if hit and H_[i, hit[0]] >= buy and L[i, hit[0]] <= sell:
            skipped += 1
            if s_ != 0:
                opened += 1
                ex, _, _ = R7._manage(O, H_, L, C, i, s_, px, px - s_ * 0.25 * D.adr[i], np.nan, j, 264, 1, 0)
                opened_usd.append(((ex - px) * s_ - 0.5) * PV - COMM_RT)    # the screen's costs: $1.00/RT + 1 tick a fill
    res["the published pick, sessions skipped as both levels in one bar"] = dict(
        sessions_with_a_signal_bar_touching_both=skipped, of_which_the_bar_opened_beyond_a_level=opened,
        their_pnl_at_the_screen_costs_usd=round(float(np.sum(opened_usd)), 2),
        per_trade_usd=round(float(np.mean(opened_usd)), 2), winners_pct=round(100.0 * float(np.mean(np.array(opened_usd) > 0)), 1))
    # (1b) the published pick with the bars that open between the levels and touch both skipped, given to the nearer
    # side, or charged the worse side; screen convention, t in ADR units over research7.stats' sessions
    br = {}
    for lab, mask in (("design", D.design), ("out of sample", D.oos)):
        idx = [i for i in range(D.n) if mask[i] and np.isfinite(D.adr[i])]
        for rule in ("skip", "nearer", "worse"):
            pts, amb = [], []
            for i in idx:
                p_ = None
                if np.isfinite(Xs[i]) and np.isfinite(O[i, 186]):
                    op = O[i, 186]
                    buy, sell = math.ceil((op + 0.2 * Xs[i]) / 0.25) * 0.25, math.floor((op - 0.2 * Xs[i]) / 0.25) * 0.25
                    for j in range(187, 228):
                        if np.isnan(O[i, j]):
                            continue
                        o = O[i, j]
                        if o >= buy or o <= sell:
                            p_ = _f8_side_pts(D, i, 1 if o >= buy else -1, o, j, 0)
                            break
                        hu, hd = H_[i, j] >= buy, L[i, j] <= sell
                        if hu and hd:
                            if rule != "skip":
                                up, dn = _f8_side_pts(D, i, 1, buy, j, 0), _f8_side_pts(D, i, -1, sell, j, 0)
                                near = up if (buy - o) < (o - sell) else dn if (o - sell) < (buy - o) else min(up, dn)
                                p_ = min(up, dn) if rule == "worse" else near
                            amb.append(0.0 if p_ is None else p_)
                            break
                        if hu or hd:
                            p_ = _f8_side_pts(D, i, 1 if hu else -1, buy if hu else sell, j, 0)
                            break
                pts.append(0.0 if p_ is None else p_)
            pts = np.array(pts)
            x_ = pts / np.array([D.adr[i] for i in idx])
            br[f"{lab} | {rule}"] = dict(sessions=len(idx), usd_1mnq=round(float(pts.sum() * PV), 2),
                                         usd_per_session=round(float(pts.sum() * PV / len(idx)), 2),
                                         t_adr=round(float(x_.mean() / x_.std(ddof=1) * math.sqrt(len(x_))), 2),
                                         ambiguous_bars=len(amb), ambiguous_usd=round(float(np.sum(amb) * PV), 2))
    assert abs(br["out of sample | skip"]["usd_1mnq"] - 11344.17) < 0.05
    res["the published pick, ambiguous bars skipped / nearer side / worse side"] = br
    # (2) the F8 family re-screened
    orig = R7.k_f8
    fam = [c for c in R7.configs() if c["fam"] == "F8"]
    screens = {}
    try:
        for conv, kern in (("as built", orig), ("gap first", _f8_kernel_gap_first())):
            R7.k_f8 = kern
            rows = []
            for c in fam:
                r = R7.run(P, c)
                rows.append(dict(c=c, r=r, design=R7.stats(D, r, D.design), oos=R7.stats(D, r, D.oos), oos2=R7.stats(D, r, D.oos, slip=2 * R7.SLIP1)))
            if conv == "as built":
                for x in rows:
                    q = pub[x["c"]["id"]]
                    assert (x["design"]["trades"], x["oos"]["trades"]) == (q["design"]["trades"], q["oos"]["trades"])
                    assert abs(x["design"]["t"] - q["design"]["t"]) < 1e-9 and abs(x["oos"]["t"] - q["oos"]["t"]) < 1e-9
            cand = sorted([x for x in rows if x["design"]["trades"] >= 60], key=lambda x: -x["design"]["t"])
            best = cand[0]
            o = best["oos"]
            yrs = [o["by_year"].get(y, 0.0) for y in (2023, 2024, 2025, 2026)]
            ctl = R7.control(D, P, best["c"], best["r"], np.random.default_rng(20261127))
            rule = dict(P1_oos_t_at_least_2=bool(o["t"] >= 2.0), P2_three_of_four_years_up=bool(sum(y > 0 for y in yrs) >= 3),
                        P3_beats_its_control=bool((ctl is None) or (np.isfinite(ctl[1]) and ctl[0] > ctl[1])),
                        P4_two_tick_net_positive=bool(best["oos2"]["net_adr"] > 0), P5_thirty_trades=bool(o["trades"] >= 30))
            pick = [x for x in rows if x["c"]["id"] == F8_ID][0]
            screens[conv] = dict(
                top5=[dict(id=x["c"]["id"], design_t=round(x["design"]["t"], 2), design_trades=x["design"]["trades"],
                           oos_t=round(x["oos"]["t"], 2), oos_trades=x["oos"]["trades"], oos_usd_1mnq=round(x["oos"]["usd_1mnq"], 2))
                      for x in cand[:5]],
                selected=best["c"]["id"], selected_oos_years_adr=[round(y, 2) for y in yrs], rule=rule, passes=all(rule.values()),
                published_pick=dict(design_t=round(pick["design"]["t"], 2), design_trades=pick["design"]["trades"],
                                    design_usd_1mnq=round(pick["design"]["usd_1mnq"], 2), oos_t=round(pick["oos"]["t"], 2),
                                    oos_trades=pick["oos"]["trades"], oos_usd_1mnq=round(pick["oos"]["usd_1mnq"], 2),
                                    oos_usd_per_session=round(pick["oos"]["usd_1mnq"] / pick["oos"]["sessions"], 2)))
    finally:
        R7.k_f8 = orig
    assert screens["as built"]["selected"] == F8_ID and screens["as built"]["passes"]
    res["F8 family re-screened"] = screens
    # (3) the pools with the corrected F8 leg
    real = R7._stop_entry
    R7._stop_entry = _stop_entry_gap_first_py
    try:
        X.init(fd, 0.0)
        jobs = [(v, a, o_) for v in OUT_VAR for a in X.ACCTS for o_ in R4.OFFSETS]
        with get_context("fork").Pool(4) as pool:
            rr = pool.map(_outcome_job, jobs, chunksize=3)
    finally:
        R7._stop_entry = real
    agg = {}
    for (v, a, o_), r in rr:
        agg.setdefault((v, a), []).append(r)
    po = json.load(open(os.path.join(here, "results_r9", "f8_outcomes.json")))
    pools = {}
    for (v, a), rs in agg.items():
        m_ = lambda k: float(np.mean([r[k] for r in rs]))  # noqa: E731
        e_ = dict(net_per_year=round(m_("M")), worst_full_year=round(m_("W")), months_with_payout_pct=round(m_("months_paid"), 1),
                  dry_spells_4m=round(m_("dry4"), 2), longest_gap_months=round(m_("gap"), 1),
                  p_unpaid_run_4m_in_12m_windows_pct=round(100.0 * m_("p_run4_12m"), 1), pool_daily_sd_usd=round(m_("sd_day"), 1))
        if v in ("book", "skip"):    # no F8 in them: must equal the published pools
            q = po[f"{v} | {a}"]
            assert (e_["net_per_year"], e_["months_with_payout_pct"], e_["longest_gap_months"]) == \
                (q["net_per_year"], q["months_with_payout_pct"], q["longest_gap_months"]), (v, a)
        pools[f"{v} | {a}"] = e_
    res["pools, last 5 years, 12 starts, F8 corrected"] = pools
    # (3b) F8 in place of the overnight trade with the ambiguous bars given to the nearer side or the worse side
    pb = {}
    for rule in ("nearer", "worse"):
        R7._stop_entry = _f8_ambiguous_entry(rule)
        try:
            X.init(fd, 0.0)
            jobs = [("on->F8", a, o_) for a in X.ACCTS for o_ in R4.OFFSETS]
            with get_context("fork").Pool(4) as pool:
                rr = pool.map(_outcome_job, jobs, chunksize=3)
        finally:
            R7._stop_entry = real
        for a in X.ACCTS:
            rs = [r for (v, a2, o_), r in rr if a2 == a]
            pb[f"on->F8 | {a} | {rule}"] = dict(net_per_year=round(float(np.mean([r["M"] for r in rs]))),
                                               months_with_payout_pct=round(float(np.mean([r["months_paid"] for r in rs])), 1),
                                               dry_spells_4m=round(float(np.mean([r["dry4"] for r in rs])), 2))
    res["pools, F8 in place of the overnight trade, ambiguous bars nearer / worse"] = pb
    json.dump(res, open(os.path.join(out, "f8_gapfirst.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "export":
        export(sys.argv[2], sys.argv[3], *(sys.argv[4:5] or ["2026-10"]))
    elif sys.argv[1] == "cutoff":
        cutoff(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "dll":
        dll(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "nights":
        nights(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "driveib":
        drive_ib(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "f8":
        f8(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "outcomes":
        outcomes(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "refusals":
        refusals(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "f8fix":
        f8fix(sys.argv[2], sys.argv[3])
    else:
        readings(sys.argv[2], sys.argv[3])
