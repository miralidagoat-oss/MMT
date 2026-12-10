#!/usr/bin/env python3
"""Ways to grow faster on a pocket budget of about $200 a month (asked Dec 10 2026: "isnt it supposed to be faster tho?
what are ways we can do it faster? if we have a budget of 200 a month").

usage: ONR_OD_K=0.05 python3 -I faster200.py FUT_DATA_DIR OUT_DIR [SLIP_TICKS]      (SLIP_TICKS default 0.75)

start50pace.py showed that 2 Lucid 50K a month was slower than 3 Lucid 25K because the plan opens Topstep only once
Lucid has 5 accounts open, and fewer evaluations a month got there later (month 9.3 against 5.5). So these ways buy
more accounts sooner, every one inside about $200 a month from your pocket (the plan's pocket phase: until the
business has $2,000 after its first payout; a restart starts the same way again). Fixed before any result:
  now                  your plan: 1 Lucid 25K every 7 trading days (about 3 a month, about $151)
  4 Lucid              1 Lucid 25K every 5 trading days, at most 4 a calendar month ($201.20 at most)
  now + full speed     your plan's pocket, then the business buys at full speed: the plan's first-9-months pace for
                       Lucid (one every 7 sessions) is off once the pocket phase ends, so the business buys one a firm
                       a session whenever it has the plan's cash for it (Lucid 25K: $90)
  4 Lucid + full speed
  2 Lucid + 1 Topstep  1 Lucid 25K every 10 trading days (at most 2 a month) and 1 Topstep 25K ($75) a month, Topstep
                       open from day one instead of once Lucid has 5 open ($175.60 a month at most)
  2 Lucid + 1 Topstep + full speed
  2 Lucid 50K + full speed   start50pace.py's 2 Lucid 50K a month (every 10 trading days, at most 2 a month,
                       $176.40) with the business at full speed afterwards: is 50K faster when the business is not
                       held back?
Everything else is the plan (plan_orb.py's "Lucid 50K 40% + ORB on Auto", as startbig.py's ladder): 205 starts every
5 sessions Dec 2019 - Nov 2023, 36 months, 30% tax.
Writes OUT_DIR/runs_slip{T}.csv.gz and OUT_DIR/summary_slip{T}.csv (startbig.py's summary columns, pocket figures,
milestones and a start-by-start comparison with now).
Checks (stop on failure): "now" equals startbig.py's ladder in all 205 starts, every column; no calendar month's
pocket spending passes the way's budget; the cash adds up in every run (to $2).
"""
import csv
import gzip
import io
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import start50pace as P5  # noqa: E402

SB = P5.SB
F8 = P5.F8
G = {}
ST = {}
#       name, Lucid start size, Lucid pace (sessions), Lucid pocket buys a month (None: no cap), full speed, Topstep a month
WAYS = [("now: 3 Lucid 25K a month", 25, 7, None, False, 0),
        ("4 Lucid 25K a month", 25, 5, 4, False, 0),
        ("now, then full speed", 25, 7, None, True, 0),
        ("4 Lucid 25K a month, then full speed", 25, 5, 4, True, 0),
        ("2 Lucid 25K + 1 Topstep 25K a month", 25, 10, 2, False, 1),
        ("2 Lucid 25K + 1 Topstep 25K a month, then full speed", 25, 10, 2, True, 1),
        ("2 Lucid 50K a month, then full speed", 50, 10, 2, True, 0)]

_src = P5._src
_rep = [
    ("        if f == \"lu\" and (st[\"own\"] or (mo_of(k) < 9 and not st[\"big\"])):\n",
     "        if f == \"lu\" and (st[\"own\"] or (mo_of(k) < 9 and not st[\"big\"] and not _FAST())):\n"),
    ("                return (\"pocket\", FIRM[\"lu\"][_LU0()])\n",
     "                return None if _LU_CAPHIT(m) else (\"pocket\", FIRM[\"lu\"][_LU0()])\n"),
    ("            return (\"pocket\", FIRM[\"lu\"][_LU0()]) if size[f] == _LU0() or not latch else None\n",
     "            return (\"pocket\", FIRM[\"lu\"][_LU0()]) if (size[f] == _LU0() or not latch) and not _LU_CAPHIT(m) else None\n"),
    ("        if st[\"own\"]:\n            return None\n        c = p.cfg\n",
     "        if st[\"own\"]:\n            return (\"pocket\", FIRM[f][25]) if (f == \"ts\" and _TS_POCKET_OK(m)) else None\n"
     "        c = p.cfg\n"),
    ("        pools[\"lu\"].cfg = FIRM[\"lu\"][_LU0()]\n", "        pools[\"lu\"].cfg = FIRM[\"lu\"][_LU0()]\n        _TS_START(pools, on)\n"),
    ("                if how == \"pocket\":\n                    own_total += price(c)\n",
     "                if how == \"pocket\":\n                    own_total += price(c)\n                    _POCKET_BUY(f, m, price(c))\n"),
]
for _old, _new in _rep:
    assert _src.count(_old) == 1, _old
    _src = _src.replace(_old, _new)
_src = _src.replace("def run_pace(args):", "def run_fast(args):")
exec(_src, F8.__dict__)


def _lu_caphit(m):
    return G["cap"] is not None and ST["n"].get(("lu", m), 0) >= G["cap"]


def _ts_pocket_ok(m):
    return G["ts"] > 0 and ST["n"].get(("ts", m), 0) < G["ts"]


def _ts_start(pools, on):
    if G["ts"] > 0:
        on["ts"] = True
        pools["ts"].N, pools["ts"].total = 5, 5


def _pocket_buy(f, m, usd):
    ST["n"][(f, m)] = ST["n"].get((f, m), 0) + 1
    ST["usd"][m] = ST["usd"].get(m, 0.0) + usd


F8._FAST = lambda: G["fast"]
F8._LU_CAPHIT = _lu_caphit
F8._TS_POCKET_OK = _ts_pocket_ok
F8._TS_START = _ts_start
F8._POCKET_BUY = _pocket_buy


def budget(i):
    _, lu0, _, cap, _, ts = WAYS[i]
    return None if cap is None else cap * F8.price(F8.FIRM["lu"][lu0]) + ts * F8.price(F8.FIRM["ts"][25])


def job(a):
    i, k = a
    name, lu0, pace, cap, fast, ts = WAYS[i]
    SB.PO.set_variant(SB.BASE)
    SB.G.update(size=25, cash=0.0)
    P5.G.update(lu0=lu0, pace=pace)
    G.update(cap=cap, fast=fast, ts=ts)
    ST.clear()
    ST.update(n={}, usd={})
    row = F8.run_fast(("his order", k))
    row.update(way=name, start_size=25, start_cash=0.0, variant=SB.BASE, lucid_start=lu0, pace=pace,
               pocket_cap=cap if cap is not None else "", full_speed=fast, topstep_pocket=ts,
               pocket_max_a_month=round(max(ST["usd"].values()) if ST["usd"] else 0.0, 2))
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
        i = [w[0] for w in WAYS].index(r["way"])
        b = budget(i)
        if b is not None:
            assert r["pocket_max_a_month"] <= b + 0.01, (r["way"], r["start"], r["pocket_max_a_month"], b)
        for m in (12, 24, 36):
            biz = float(r[f"evals_{m}"]) - float(r[f"own_{m}"])
            want = 0.9 * 0.7 * float(r[f"gross_{m}"]) - biz
            assert abs(float(r[f"made_{m}"]) - want) <= 2.0, (r["way"], r["start"], m)
    print(f"checks: 'now' equals startbig.py's ladder in all 205 starts, every column; no month's pocket spending passed "
          f"its way's budget; the cash adds up in all {len(rows)} runs", flush=True)


def main(fd, out, slip_ticks=0.75):
    slip = 0.25 * slip_ticks
    SB.PO.X.init(fd, slip)
    F8.PS._init("fut", fd)
    F8.FundedAccount = SB.PO.FA
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    SB.PO.G["slip"] = slip
    SB.PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    SB.PO.set_variant(SB.BASE)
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
    SB.WAYS = [(w[0], 25, 0.0, SB.BASE) for w in WAYS]   # startbig.summarise reads its WAYS
    summ = SB.summarise(rows, slip_ticks)
    base = {r["start"]: r for r in rows if r["way"] == WAYS[0][0]}

    def mine(r, m):
        return float(r[f"made_{m}"]) - float(r[f"own_{m}"])

    for s in summ:
        R = [r for r in rows if r["way"] == s["way"]]
        own = np.array([float(r["own_money"]) for r in R])
        d36 = np.array([mine(r, 36) - mine(base[r["start"]], 36) for r in R])
        d12 = np.array([mine(r, 12) - mine(base[r["start"]], 12) for r in R])
        s.update({"pocket p90": round(float(np.percentile(own, 90))),
                  "pocket over $3,000 (starts)": int((own > 3000).sum()),
                  "pocket most in a month": round(max(r["pocket_max_a_month"] for r in R), 2)})
        for c in ("month_topstep_25k", "month_topstep_150k", "cash_15k_month", "cash_30k_month"):
            v = [float(r[c]) for r in R if r[c] != ""]
            s[f"{c} median"] = round(float(np.median(v)), 1) if v else ""
        s.update({"3y better than now (starts)": int((d36 > 0).sum()), "3y vs now median": round(float(np.median(d36))),
                  "y1 better than now (starts)": int((d12 > 0).sum()), "y1 vs now median": round(float(np.median(d12)))})
    SB.PO.write(os.path.join(out, f"summary_slip{tag}.csv"), summ)
    for r in summ:
        print(r, flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.75)
