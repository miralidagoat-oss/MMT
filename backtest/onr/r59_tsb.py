#!/usr/bin/env python3
"""Round 59, for information: the eight YouTube strategies that a third-party tester (Trader's Second Brain) found profitable over its three
years, as coded here from their descriptions, over those three years and over the years before.
usage: r59_tsb.py RUNS_DIR RESULTS_DIR"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r59_lib as L  # noqa: E402
from r59_engine import dn  # noqa: E402

OUT, RES = sys.argv[1:3]
WANT = (("Silver Bullet, first gap after 10:00 (NQ)", "NQ", "first gap after 10:00"), ("gold time range (GC)", "GC", "gold time range"),
        ("10/30 EMA pullback, Heikin-Ashi (NQ)", "NQ", "pullback with Heikin-Ashi"), ("15-minute ORB, 2R (NQ)", "NQ", "15-minute ORB, 2R"),
        ("9:30 gap scalp (NQ)", "NQ", "9:30 gap scalp"), ("CCI pullback (NQ)", "NQ", "CCI back through 100 on a 10/30"),
        ("15-minute ORB, VWAP, 1R (NQ)", "NQ", "15-minute ORB, 1R, VWAP"), ("15-minute ORB, 1-hour EMA (NQ)", "NQ", "15-minute ORB on 15-minute closes"))
out = []


def say(s=""):
    print(s, flush=True)
    out.append(s)


say("result after costs in average day's ranges a year, t, and gains / losses by session")
say(f"{'strategy as coded here':74s} {'version':14s} | {'2011 - Nov 2023':>26s} | {'Dec 2023 - Nov 2026':>26s}")
R = {}
for lab, mk, find in WANT:
    if mk not in R:
        R[mk] = L.Runs(OUT, mk, "2011-01-01", "2026-12-31")
    r = R[mk]
    n = r.net(1)
    hit = [i for i, k in enumerate(r.keys) if k[0] in ("yt", "book") and find.lower() in k[1].lower()]
    if not hit:
        say(f"{lab}: not found")
    for i in hit:
        z = []
        for q in (r.days < dn("2023-12-01"), r.days >= dn("2023-12-01")):
            x = n[i, q]
            up, dnw = x[x > 0].sum(), -x[x < 0].sum()
            z.append(f"{x.mean() * 252:+7.1f}  t {float(L.tstat(x)):+5.2f}  PF {up / max(dnw, 1e-9):4.2f}")
        say(f"{r.keys[i][1][:74]:74s} {str(r.keys[i][3])[:14]:14s} | {z[0]:>26s} | {z[1]:>26s}")
open(os.path.join(RES, "tsb.txt"), "w").write("\n".join(out) + "\n")
