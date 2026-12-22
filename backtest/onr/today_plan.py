#!/usr/bin/env python3
"""What the book asks for on the next session: the average range, the dollar risk of each trade at 1 MNQ, which trades fit a
fresh Lucid 25K funded account's $600 day, and the overnight signal. Checks the day's schedule told to the user.

usage: ONR_OD_K=0.05 python3 -I today_plan.py DATA_DIR OUT_DIR   (DATA_DIR as rebuild_1m.py / append_yahoo.py write it)
"""
import itertools
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import topstep_sim as T  # noqa: E402

PV, THR = 2.0, 0.7187


def main():
    dd, out = sys.argv[1:3]
    S = T.load("fut", dd)
    last = int(S.days[-1])
    full = [d for d in sorted(S.rth) if S.rth[d]["nb"] >= 13]
    use = [d for d in full if d <= last][-14:]
    adr = float(np.mean([S.rth[d]["h"] - S.rth[d]["l"] for d in use]))
    assert abs(adr - S.adr[last + 1]) < 1e-9  # engine.adr_by_session's own figure for the day after
    sk = [d for d in sorted(S.score_raw) if d <= last]
    lines = [f"after the session of {np.datetime64(last, 'D')}: the average range of the last 14 full sessions is {adr:,.2f} points (${adr * PV:,.0f} at 1 MNQ)",
             f"contracts a leg on a funded 25K: max(1, round(350 / {adr:.0f})) = {max(1, int(350.0 / adr + 0.5))}"]
    risk = {"overnight": 0.5 * adr * PV, "drive": 0.35 * adr * PV, "first hour (IB)": 0.25 * adr * PV}
    lines.append("risk a trade: " + ", ".join(f"{k} ${v:,.0f}" for k, v in risk.items()))
    lines.append("in points: overnight stop {:.0f}; drive stop {:.0f}, second contract at +{:.0f}, trail {:.0f}; IB stop {:.0f}, target {:.0f}; the drive needs a first 5 minutes of {:.0f}".format(
        *(f * adr for f in (0.5, 0.35, 0.15, 0.25, 0.25, 0.5, 0.05))))
    for n in (2, 3):
        for c in itertools.combinations(risk, n):
            s = sum(risk[x] for x in c)
            lines.append(f"  {' + '.join(c)}: ${s:,.0f} -> {'fits' if s <= 600 else 'does not fit'} a $600 day")
    lines.append("largest range (whole points, 1 contract a leg) at which they fit $600: overnight alone {:.0f}, drive alone {:.0f}, drive + IB {:.0f}, overnight + IB {:.0f}, overnight + drive {:.0f}, all three {:.0f}".format(
        *(math.floor(600 / (PV * f)) for f in (0.5, 0.35, 0.60, 0.75, 0.85, 1.10))))
    lines.append(f"under {350 / 1.5:.1f} points a leg is 2 contracts or more, and the sums rise with them")
    lines.append("overnight signals (score of the S&P's session, at least 0.7187 in size to trade; the trade enters that evening, a Friday's on Sunday):")
    for d in sk[-7:]:
        sc = S.score_raw[d]
        side = "BUY" if sc >= THR else "SELL" if sc <= -THR else "none"
        nxt = d + 1 + (2 if np.datetime64(d, "D").astype(object).weekday() == 4 else 0)
        a = S.adr.get(nxt, adr if d == sk[-1] else np.nan)
        lines.append(f"  {np.datetime64(d, 'D')}: score {sc:+.3f} -> {side}" + (f"; range {a:,.0f}, risk ${0.5 * a * PV:,.0f} -> {'fits' if 0.5 * a * PV <= 600 else 'does not fit'} a fresh funded 25K" if side != "none" else ""))
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "today.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    assert E.OD_K == 0.05
    main()
