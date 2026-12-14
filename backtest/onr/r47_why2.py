#!/usr/bin/env python3
"""Why the evaluation trades lost from Nov 18 to Dec 14 2026 (asked Dec 14: "so why is it getting cooked so much").
Information only, nothing is changed.

usage: ONR_OD_K=0.05 python3 -I r47_why2.py DATA_DIR OUT_DIR    (DATA_DIR: data_dec14, your file + Yahoo's Dec 11 / 14)
Each session's evaluation trade from a fresh Lucid 25K Flex account (no slippage, as the indicator's list), its side,
how it ended, and the market around it; against Dec 2019 - Nov 20 2026:
- how often the full stop is hit, and how often 16 trades hold 8 or more stops;
- the trades by how far the S&P's last close was below its highest close of the 60 sessions before (a pullback);
- NQ's average daily range as a share of its price, now and before.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import engine as E  # noqa: E402
import r31_timing as R31  # noqa: E402
import research7 as R7  # noqa: E402

END = "2026-11-20"
N = 16
BUCKETS = (("at its high", 0.0, None), ("0-2% below", -2.0, 0.0), ("2-5% below", -5.0, -2.0),
           ("5-10% below", -10.0, -5.0), ("10% or more below", None, -10.0))


def main(dd, out):
    assert E.OD_K == 0.05
    os.makedirs(out, exist_ok=True)
    D = R7.load(dd)
    S = D.S
    end = int(np.datetime64(END, "D").astype(np.int64))
    kw = dict(R31.KW, slip=0.0)
    sk = sorted(S.srth)
    sc = np.array([S.srth[k]["c"] for k in sk])
    rows = []
    for i, d in enumerate(S.days.tolist()):
        r = S.S[d]
        if not np.isfinite(r["adr"]):
            continue
        a = A.EvalAccount(S, **kw)
        a.step(d)
        if a.trades == 0:
            continue
        on = S.on_side(d) != 0 and not E.news_night(d)
        side = S.on_side(d) if on else S.od_side(d)
        j = int(np.searchsorted(sk, d)) - 1                    # the S&P's last full session before the trade
        dd_ = 100.0 * (sc[j] / sc[max(0, j - 59):j + 1].max() - 1.0)
        prev = 100.0 * (sc[j] / sc[j - 1] - 1.0)
        how = "target" if a.pnl > 490 else ("stop" if a.pnl < -590 else "time")
        adrp = 100.0 * D.adr[i] / D.rc[i] if np.isfinite(D.rc[i]) else np.nan
        rows.append(dict(d=d, leg="overnight" if on else "09:35 drive", side=side, pnl=a.pnl, how=how, dd=dd_, prev=prev,
                         adrp=adrp))
    h = [x for x in rows if x["d"] <= end]
    last = rows[-N:]
    L = [f"Your last {N} evaluation trades (a fresh Lucid 25K Flex bracket, no slippage):"]
    for x in last:
        L.append(f"  {np.datetime64(int(x['d']), 'D')}  {x['leg']:11s} {'BUY ' if x['side'] > 0 else 'SELL'} {x['pnl']:+7.1f} "
                 f"{x['how']:6s} | S&P the day before {x['prev']:+.1f}%, {x['dd']:+.1f}% from its 60-session high")
    q = np.mean([x["how"] == "stop" for x in h])
    k = sum(x["how"] == "stop" for x in last)
    pr = sum(math.comb(N, j) * q ** j * (1 - q) ** (N - j) for j in range(k, N + 1))
    w = np.convolve(np.array([x["how"] == "stop" for x in h], float), np.ones(N), "valid")
    L.append(f"full stop hit: {k} of {N}, against {100 * q:.1f}% of {len(h):,} trades from Dec 2019 to {END}; {k} or more "
             f"in {N} independent trades: {100 * pr:.1f}%; in {100 * np.mean(w >= k):.1f}% of the past {N}-trade stretches "
             f"(the most: {int(w.max())})")
    for lg in ("overnight", "09:35 drive"):
        ll = [x for x in last if x["leg"] == lg]
        hh = [x for x in h if x["leg"] == lg]
        L.append(f"  {lg}: {len(ll)} of the {N} ({sum(x['side'] > 0 for x in ll)} buys), won {sum(x['pnl'] > 0 for x in ll)}, "
                 f"stopped {sum(x['how'] == 'stop' for x in ll)}, net {sum(x['pnl'] for x in ll):+,.0f}; before: won "
                 f"{100 * np.mean([x['pnl'] > 0 for x in hh]):.1f}%, stopped {100 * np.mean([x['how'] == 'stop' for x in hh]):.1f}%, "
                 f"average {np.mean([x['pnl'] for x in hh]):+.1f} a trade")
    L.append("")
    L.append(f"The trades by how far the S&P was below its 60-session high (Dec 2019 to {END}); now "
             f"{rows[-1]['dd']:+.1f}%:")
    for lg in ("overnight", "09:35 drive"):
        for nm, lo, hi in BUCKETS:
            m = [x for x in h if x["leg"] == lg and (lo is None or x["dd"] > lo) and (hi is None or x["dd"] <= hi)]
            if nm == "at its high":
                m = [x for x in h if x["leg"] == lg and x["dd"] >= -1e-9]
            elif hi == 0.0:
                m = [x for x in m if x["dd"] < -1e-9]
            p = np.array([x["pnl"] for x in m])
            L.append(f"  {lg:11s} {nm:18s}: {len(m):4d} trades ({sum(x['side'] > 0 for x in m)} buys), average {p.mean():+6.1f} "
                     f"(error {p.std(ddof=1) / math.sqrt(len(p)):.0f}), won {100 * np.mean(p > 0):.0f}%, stopped "
                     f"{100 * np.mean([x['how'] == 'stop' for x in m]):.0f}%")
    a = np.array([x["adrp"] for x in h if np.isfinite(x["adrp"])])
    L.append("")
    L.append(f"NQ's average daily range (14 sessions) now {rows[-1]['adrp']:.2f}% of its price: higher than "
             f"{100 * np.mean(a < rows[-1]['adrp']):.0f}% of the trade days from Dec 2019 to {END}")
    txt = "\n".join(L) + "\n"
    open(os.path.join(out, "why_now.txt"), "w").write(txt)
    print(txt, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:3])
