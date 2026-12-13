#!/usr/bin/env python3
"""Round 47 follow-up (information, Dec 13 2026): why the evaluations started Nov 16 - Dec 10 2026 failed.

Traces your Lucid 25K evaluation as now (account.EvalAccount with the forward test's settings) day by day for every start
from Nov 16 2026, and compares a fresh evaluation's day results on the new sessions with all sessions before.

usage: ONR_OD_K=0.05 python3 -I r47_why.py MNQ_DIR OUT_DIR      (MNQ_DIR: the forward test's data folder)
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import be_test as BT  # noqa: E402
import engine as E  # noqa: E402
import r36_r7legs as R36  # noqa: E402
from engine import news_night  # noqa: E402

R7 = R36.R7
KW = R36.KW
FIRST_TRACE, FIRST_NEW = "2026-11-16", "2026-11-23"


def dstr(d):
    return str(np.datetime64(int(d), "D"))


def leg_of(S, d):
    """which trade the evaluation takes on session d (as EvalAccount.step decides with these settings)"""
    r = S.S[d]
    if np.isnan(r["adr"]):
        return "-"
    if S.on_side(d) != 0 and not news_night(d):
        return "overnight"
    if not A.is_half(d) and S.od_side(d, None) != 0:
        return "drive"
    return "-"


def kind(day, traded):
    if not traded:
        return "no trade"
    if day >= 495.0:
        return "target"
    if day <= -595.0:
        return "stop"
    return "small win" if day > 0 else "small loss"


def main(fd, out):
    assert E.OD_K == 0.05 and A.COMM_RT == 1.0
    D = R7.load(fd)
    S = D.S
    days = [int(d) for d in S.days]
    iso = [dstr(d) for d in days]
    k0 = BT.live_mask(D)[1]
    lines = ["Round 47 follow-up (information): why the evaluations started from Nov 16 2026 failed",
             "your Lucid 25K evaluation as now: one trade a day (the overnight trade, else the 09:35 drive), stop at most "
             "$600 (less when the cushion is smaller), target at most $500 (the 40% best-day rule: $1,250 x 0.4)", ""]
    # a fresh evaluation's first day on every session: new sessions against all before
    cnt = {"old": {}, "new": {}}
    for k in range(k0, len(days)):
        a = A.EvalAccount(S, **KW)
        a.step(S.days[k])
        g = "new" if iso[k] >= FIRST_NEW else "old"
        kd = kind(a.pnl, a.trades > 0)
        cnt[g][kd] = cnt[g].get(kd, 0) + 1
    order = ("target", "small win", "small loss", "stop", "no trade")
    for g, lab in (("old", f"all {sum(cnt['old'].values())} sessions Dec 2019 - Nov 20 2026"),
                   ("new", f"the {sum(cnt['new'].values())} new sessions")):
        c = cnt[g]
        n = sum(c.values())
        tr = n - c.get("no trade", 0)
        lines.append(f"a fresh evaluation's day, {lab}: " + ", ".join(f"{kd} {100 * c.get(kd, 0) / n:.0f}%" for kd in order)
                     + f"; of the days with a trade, target {100 * c.get('target', 0) / tr:.0f}% and stop "
                     f"{100 * c.get('stop', 0) / tr:.0f}%")
    lines.append("")
    # day-by-day traces
    lines.append("each evaluation started from Nov 16 2026, day by day: date leg result (P&L so far; cushion left "
                 "above the trailing max loss)")
    for k in [k for k in range(k0, len(days)) if iso[k] >= FIRST_TRACE]:
        a = A.EvalAccount(S, **KW)
        parts, res, peak_pnl = [], None, 0.0
        for kk in range(k, len(days)):
            d = S.days[kk]
            prev, prev_tr = a.pnl, a.trades
            res = a.step(d)
            if res == "dead":
                parts.append(f"{iso[kk][5:]} not traded: cushion under $50")
                break
            fl = a.lock if a.peak >= a.R["mll"] + a.lock else a.peak - a.R["mll"]
            day = a.pnl - prev
            lg = leg_of(S, d) if a.trades > prev_tr else "-"
            peak_pnl = max(peak_pnl, a.pnl)
            parts.append(f"{iso[kk][5:]} {lg} {day:+.0f} ({a.pnl:+.0f}; {a.pnl - fl:.0f})")
            if res in ("pass", "fail"):
                break
        out_ = {"pass": "PASSED", "fail": "FAILED (hit the max loss)", "dead": "FAILED (cushion too small to trade)",
                None: "open"}[res]
        lines.append(f"  start {iso[k]}: {out_}; best P&L reached {peak_pnl:+.0f} of the $1,250 needed")
        lines.append("    " + "; ".join(parts))
    txt = "\n".join(lines) + "\n"
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "eval_why.txt"), "w").write(txt)
    print(txt, end="")


if __name__ == "__main__":
    main(*sys.argv[1:3])
