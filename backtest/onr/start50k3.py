#!/usr/bin/env python3
"""What happens if you start at 50K with your $3,000 (asked Dec 10 2026: "what happens if we start 50k accounts").

usage: ONR_OD_K=0.05 python3 -I start50k3.py FUT_DATA_DIR OUT_DIR [SLIP_TICKS]      (SLIP_TICKS default 0.75)

startbig.py's "50K" start (Lucid 50K on the 40% rule and Topstep 50K from day one, 5 funded + 5 evaluations at each
firm, the plan's steps to 150K from there, the ORB leg on Auto from Topstep's 150K step) with $3,000 in the business.
The plan keeps $3,000 spare after every 50K purchase, so with $3,000 it cannot buy a single 50K evaluation and buys
25K ones instead; the cushion is therefore also lowered to $1,000 and to $0 (buy 50K evaluations while the price and
a month of every open Combine are covered). Everything else as in startbig.py: no pocket until a restart; a restart
(everything closed and nothing affordable) starts the pocket ladder again and its pocket money counts as money you
put in; "broke" = a restart with under $50.30 spare.
Writes OUT_DIR/runs_slip{T}.csv.gz and OUT_DIR/summary_slip{T}.csv (startbig.py's summary columns).
Checks (stop on failure): with the plan's $3,000 cushion and $10,000 the runs equal startbig.py's "50K, $10,000" start
by start in every column; the cash adds up in every run (to $2).
"""
import csv
import gzip
import io
import os
import sys
from multiprocessing import get_context

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import startbig as SB  # noqa: E402

F8 = SB.F8
G = {}
# (name, start cash, cushion kept after a 50K purchase)
WAYS = [("50K, $3,000, cushion $3,000 (the plan's)", 3000.0, 3000.0),
        ("50K, $3,000, cushion $1,000", 3000.0, 1000.0),
        ("50K, $3,000, cushion $0", 3000.0, 0.0),
        ("check: 50K, $10,000, cushion $3,000", 10000.0, 3000.0)]

_src = SB._src
_old = "        if s == 50:\n            return pr + 3000.0\n"
assert _src.count(_old) == 1
_src = _src.replace(_old, "        if s == 50:\n            return pr + _CUSHION50()\n")
_src = _src.replace("def run_big(args):", "def run_50k3(args):")
exec(_src, F8.__dict__)
F8._CUSHION50 = lambda: G["c50"]


def job(a):
    i, k = a
    name, cash, c50 = WAYS[i]
    SB.PO.set_variant(SB.BASE)
    SB.G.update(size=50, cash=cash)
    G["c50"] = c50
    row = F8.run_50k3(("his order", k))
    row.update(way=name, start_size=50, start_cash=cash, variant=SB.BASE, cushion50=c50)
    return row


def checks(rows, ref_path):
    ref = {r["start"]: r for r in csv.DictReader(gzip.open(ref_path, "rt")) if r["way"] == "50K, $10,000"}
    R = [r for r in rows if r["way"].startswith("check:")]
    assert len(R) == len(ref) == 205
    bad = 0
    for r in R:
        for c, vb in ref[r["start"]].items():
            if c in ("way",):
                continue
            va = r.get(c, "")
            if not ((str(va) == vb) or (vb != "" and va != "" and abs(float(va) - float(vb)) < 1e-6)):
                bad += 1
                if bad <= 10:
                    print("PARITY DIFF", r["start"], c, va, vb, flush=True)
    assert bad == 0, f"{bad} cells differ"
    for r in rows:
        for m in (12, 24, 36):
            biz = float(r[f"evals_{m}"]) - float(r[f"own_{m}"])
            want = r["start_cash"] + 0.9 * 0.7 * float(r[f"gross_{m}"]) - biz
            assert abs(float(r[f"made_{m}"]) - want) <= 2.0, (r["way"], r["start"], m)
    print(f"checks: with the plan's cushion and $10,000 all 205 runs equal startbig.py's '50K, $10,000' in every column; "
          f"the cash adds up in all {len(rows)} runs", flush=True)


def main(fd, out, slip_ticks=0.75):
    slip = 0.25 * slip_ticks
    SB.PO.X.init(fd, slip)
    F8.PS._init("fut", fd)
    F8.FundedAccount = SB.PO.FA
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    SB.PO.G["slip"] = slip
    SB.PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    S = F8.PS._S["S"]
    ks = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)
    with get_context("fork").Pool(4) as p:
        rows = p.map(job, [(i, k) for i in range(len(WAYS)) for k in ks], chunksize=4)
    tag = f"{slip_ticks:g}"
    here = os.path.dirname(os.path.abspath(__file__))
    checks(rows, os.path.join(here, "results_mnq_dec2", "results_startbig", f"runs_slip{tag}.csv.gz"))
    os.makedirs(out, exist_ok=True)
    rows = [r for r in rows if not r["way"].startswith("check:")]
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
    SB.WAYS = [(n, 50, c, SB.BASE) for n, c, _ in WAYS[:3]]   # startbig.summarise reads its WAYS
    summ = SB.summarise(rows, slip_ticks)
    SB.PO.write(os.path.join(out, f"summary_slip{tag}.csv"), summ)
    for r in summ:
        print(r, flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.75)
