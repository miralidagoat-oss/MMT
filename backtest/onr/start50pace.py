#!/usr/bin/env python3
"""Starting with 2 Lucid 50K evaluations a month instead of 3 Lucid 25K (asked Dec 10 2026: "so is starting with 2 50ks
a month better than 3 25ks?").

usage: ONR_OD_K=0.05 python3 -I start50pace.py FUT_DATA_DIR OUT_DIR [SLIP_TICKS]      (SLIP_TICKS default 0.75)

Your plan (plan_orb.py's "Lucid 50K 40% + ORB on Auto", as startbig.py's ladder) with its pocket phase changed: your
pocket pays one Lucid 50K evaluation (40% rule, $88.20) every 10 or 11 trading days (2 a month; 21 trading days a
month) instead of one Lucid 25K ($50.30) every 7 (3 a month), until the business has $2,000 after its first payout.
Lucid's size starts at 50K, so the plan's steps become: Topstep 25K once Lucid has 5 open (at 50K); Topstep 50K once
Lucid has 5 open at 50K and $3,000 is spare; Lucid 150K once Topstep has 5 open at 50K and $5,400; Topstep 150K once
Lucid has 5 open at 150K and $5,400 (the ORB leg on Auto from there). The first 9 months' pace applies to Lucid's
purchases as in the plan (every 10 or 11 sessions here), and at 50K the business keeps the plan's $3,000 after a
Lucid purchase, else it buys a Lucid 25K (the plan's rule). A restart starts the same way again (2 Lucid 50K a month
from the pocket). For comparison: 3 Lucid 50K a month (every 7 sessions).
Writes OUT_DIR/runs_slip{T}.csv.gz and OUT_DIR/summary_slip{T}.csv (startbig.py's summary columns + pocket figures).
Checks (stop on failure): the plan as it is equals startbig.py's ladder (= plan_orb.py's) in all 205 starts, every
column; every run's pocket money is a whole number of its starting evaluation's price (the pocket bought only that
evaluation); the cash adds up in every run (to $2).
"""
import csv
import gzip
import io
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import startbig as SB  # noqa: E402

F8 = SB.F8
G = {}
WAYS = [("3 Lucid 25K a month, every 7 trading days (your plan now)", 25, 7),
        ("2 Lucid 50K a month, every 10 trading days", 50, 10),
        ("2 Lucid 50K a month, every 11 trading days", 50, 11),
        ("3 Lucid 50K a month, every 7 trading days (for comparison)", 50, 7)]

_src = SB._src
_rep = [
    ("            if k - last_lu < PACE:\n", "            if k - last_lu < _PACE():\n"),
    ("                return (\"pocket\", FIRM[\"lu\"][25])\n", "                return (\"pocket\", FIRM[\"lu\"][_LU0()])\n"),
    ("            return (\"pocket\", FIRM[\"lu\"][25]) if size[f] == 25 or not latch else None\n",
     "            return (\"pocket\", FIRM[\"lu\"][_LU0()]) if size[f] == _LU0() or not latch else None\n"),
    ("        pools[\"lu\"].N, pools[\"lu\"].total = 5, 5\n",
     "        pools[\"lu\"].N, pools[\"lu\"].total = 5, 5\n        size[\"lu\"] = _LU0()\n"
     "        pools[\"lu\"].cfg = FIRM[\"lu\"][_LU0()]\n"),
    ("        if not on[\"ts\"] and open_at(\"lu\") >= 5 and size[\"lu\"] == 25:\n",
     "        if not on[\"ts\"] and open_at(\"lu\") >= 5 and size[\"lu\"] == _LU0():\n"),
]
for _old, _new in _rep:
    assert _src.count(_old) == 1, _old
    _src = _src.replace(_old, _new)
_src = _src.replace("def run_big(args):", "def run_pace(args):")
exec(_src, F8.__dict__)
F8._LU0 = lambda: G["lu0"]
F8._PACE = lambda: G["pace"]


def job(a):
    i, k = a
    name, lu0, pace = WAYS[i]
    SB.PO.set_variant(SB.BASE)
    SB.G.update(size=25, cash=0.0)
    G.update(lu0=lu0, pace=pace)
    row = F8.run_pace(("his order", k))
    row.update(way=name, start_size=25, start_cash=0.0, variant=SB.BASE, lucid_start=lu0, pace=pace)
    return row


def checks(rows, ref_path):
    ref = {r["start"]: r for r in csv.DictReader(gzip.open(ref_path, "rt")) if r["way"] == "ladder (your plan now)"}
    R = [r for r in rows if r["way"] == WAYS[0][0]]
    assert len(R) == len(ref) == 205
    bad = 0
    for r in R:
        for c, vb in ref[r["start"]].items():
            if c == "way":
                continue
            va = r.get(c, "")
            if not ((str(va) == vb) or (vb != "" and va != "" and abs(float(va) - float(vb)) < 1e-6)):
                bad += 1
                if bad <= 10:
                    print("PARITY DIFF", r["start"], c, va, vb, flush=True)
    assert bad == 0, f"{bad} cells differ"
    for r in rows:
        p = F8.price(F8.FIRM["lu"][r["lucid_start"]])
        n = float(r["own_money"]) / p
        assert abs(n - round(n)) < 1e-6, (r["way"], r["start"], r["own_money"], p)
        for m in (12, 24, 36):
            biz = float(r[f"evals_{m}"]) - float(r[f"own_{m}"])
            want = 0.9 * 0.7 * float(r[f"gross_{m}"]) - biz
            assert abs(float(r[f"made_{m}"]) - want) <= 2.0, (r["way"], r["start"], m)
    print(f"checks: the plan as it is equals startbig.py's ladder in all 205 starts, every column; every run's pocket "
          f"money is a whole number of its starting evaluation's price; the cash adds up in all {len(rows)} runs",
          flush=True)


def main(fd, out, slip_ticks=0.75):
    slip = 0.25 * slip_ticks
    SB.PO.X.init(fd, slip)
    F8.PS._init("fut", fd)
    F8.FundedAccount = SB.PO.FA
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    SB.PO.G["slip"] = slip
    SB.PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    SB.PO.set_variant(SB.BASE)      # FIRM["lu"][50] is the 40% rule's L50f before any price is read
    S = F8.PS._S["S"]
    ks = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)
    with get_context("fork").Pool(4) as p:
        rows = p.map(job, [(i, k) for i in range(len(WAYS)) for k in ks], chunksize=4)
    tag = f"{slip_ticks:g}"
    here = os.path.dirname(os.path.abspath(__file__))
    checks(rows, os.path.join(here, "results_mnq_dec2", "results_startbig", f"runs_slip{tag}.csv.gz"))
    os.makedirs(out, exist_ok=True)
    cols = list(rows[0])
    for r in rows:
        cols += [c for c in r if c not in cols]
    with gzip.GzipFile(os.path.join(out, f"runs_slip{tag}.csv.gz"), "wb", mtime=0) as gz:
        tx = io.TextIOWrapper(gz, newline="")
        w = csv.DictWriter(tx, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        tx.flush()
        tx.detach()
    SB.WAYS = [(n, 25, 0.0, SB.BASE) for n, _, _ in WAYS]   # startbig.summarise reads its WAYS
    summ = SB.summarise(rows, slip_ticks)
    for s in summ:
        own = np.array([float(r["own_money"]) for r in rows if r["way"] == s["way"]])
        s.update({"pocket p90": round(float(np.percentile(own, 90))), "pocket over $3,000 (starts)": int((own > 3000).sum())})
    SB.PO.write(os.path.join(out, f"summary_slip{tag}.csv"), summ)
    for r in summ:
        print(r, flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.75)
