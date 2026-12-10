#!/usr/bin/env python3
"""When can you buy the car (asked Dec 10 2026: "how long it would take to afford a 2024 m240i, doesn't have to be
brand new"): startbig.py's starts with the car bought out of the business by friend_ladder8.py's withdrawal rule.

usage: ONR_OD_K=0.05 python3 -I startbig_car.py FUT_DATA_DIR OUT_DIR [SLIP_TICKS] [keep]   (SLIP_TICKS default 0.75)

The car's price is taken out once, the first session the business's spare cash (after the 10% split, every evaluation
and fee and the 30% tax set-aside, so it is money after tax) reaches the price + $5,400, so a 150K's cushion stays and
the plan keeps running (friend_ladder8.py's "take out $X"). Prices: $40,000, $45,000 and $50,000 (a used 2024 BMW M240i
lists at about $37,000-$52,000 in Dec 2026; Kelley Blue Book's fair purchase price is about $42,000, so $45,000 is
roughly that with sales tax and fees). Three ways from startbig.py: your plan now ($3,000 ladder), $10,000 at 50K and
$20,000 at 150K; 205 starts each, 36 months.
Writes OUT_DIR/runs_slip{T}.csv.gz (startbig.py's columns + price, keep, low_after_car) and OUT_DIR/summary_slip{T}.csv.
mclaren (asked Dec 10 2026: "will there ever be a time we can buy a mclaren or a cheap used one for like 100k"): a
$100,000 and a $120,000 car, each with the plan's $5,400 and with $40,000 kept after it; writes runs_mclaren_slip{T}.csv.gz
and summary_mclaren_slip{T}.csv.
keep: the $45,000 car bought only once the business would keep $20,000 or $40,000 after it (instead of $5,400), to
see whether waiting for a bigger cushion avoids the starts where an early purchase dropped the business back to 25K
accounts; writes runs_keep_slip{T}.csv.gz and summary_keep_slip{T}.csv (same checks but the parity run).
Checks (stop on failure): with a price no start reaches, every row equals startbig.py's run of the same way and start
(OUT_STARTBIG/runs_slip{T}.csv.gz) in every shared column; with each car, every month before the one the car was bought
in equals that run (nothing changes before the purchase); the cash adds up with the car taken out (to $2).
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
PRICES = (40000.0, 45000.0, 50000.0)
KEEPS = (20000.0, 40000.0)       # keep mode: the cushion left after the $45,000 car
BIG_PRICES = (100000.0, 120000.0)  # mclaren mode: a used McLaren (12C / 570S), and with tax and fees
BIG_KEEPS = (5400.0, 40000.0)      # mclaren mode: the plan's cushion and the safer $40,000
NEVER = 1e9                       # a price no start reaches: the parity run
WAYS = (0, 4, 11)                 # SB.WAYS: ladder, "50K, $10,000", "150K, $20,000"
for _p in PRICES + (NEVER,):
    F8.SCEN[f"car {_p:.0f}"] = dict(tf=None, tax=0.30, wd=_p)
for _c in KEEPS:
    F8.SCEN[f"car 45000 keep {_c:.0f}"] = dict(tf=None, tax=0.30, wd=45000.0, keep=_c)
for _p in BIG_PRICES:
    for _c in BIG_KEEPS:
        F8.SCEN[f"car {_p:.0f} keep {_c:.0f}"] = dict(tf=None, tax=0.30, wd=_p, keep=_c)

# startbig.py's run (its source, SB._src after its replacements) with the lowest cash after the car recorded
_src = SB._src
_rep = [
    ("spare >= P[\"wd\"] + 5400.0", "spare >= P[\"wd\"] + P.get(\"keep\", 5400.0)"),
    ("    low_cash = spare\n", "    low_cash = spare\n    low_wd = float(\"inf\")\n"),
    ("        low_cash = min(low_cash, spare)\n",
     "        low_cash = min(low_cash, spare)\n        if withdrawn:\n            low_wd = min(low_wd, spare)\n"),
    ("    row[\"low_cash\"] = round(low_cash, 2)\n",
     "    row[\"low_cash\"] = round(low_cash, 2)\n    row[\"low_after_car\"] = round(low_wd, 2) if withdrawn else \"\"\n"),
]
for old, new in _rep:
    assert _src.count(old) == 1, old
    _src = _src.replace(old, new)
_src = _src.replace("def run_big(args):", "def run_car(args):")
exec(_src, F8.__dict__)


def job(a):
    i, scen, price, keep, k = a
    name, size, cash, variant = SB.WAYS[i]
    SB.PO.set_variant(variant)
    SB.G.update(size=size, cash=cash)
    row = F8.run_car((scen, k))
    row.update(way=name, start_size=size, start_cash=cash, variant=variant, price=price, keep=keep)
    return row


def same(va, vb):
    return (str(va) == str(vb)) or (va not in ("", None) and vb not in ("", None)
                                    and abs(float(va) - float(vb)) < 1e-6)


def checks(rows, ref_path):
    ref = {(r["way"], r["start"]): r for r in csv.DictReader(gzip.open(ref_path, "rt"))}
    skip = {"scenario", "withdraw", "withdrawn_month", "with_withdrawal_36", "price", "keep", "low_after_car"}
    bad = 0
    for r in rows:
        b = ref[(r["way"], r["start"])]
        if r["price"] == NEVER:
            assert r["withdrawn_month"] == "", (r["way"], r["start"])
            for c, vb in b.items():
                if c not in skip and not same(r.get(c, ""), vb):
                    bad += 1
                    if bad <= 10:
                        print("PARITY DIFF", r["way"], r["start"], c, r.get(c), vb, flush=True)
            continue
        if r["withdrawn_month"] != "":
            for m in range(1, int(float(r["withdrawn_month"]))):
                if not same(r[f"made_{m}"], b[f"made_{m}"]):
                    bad += 1
                    if bad <= 10:
                        print("BEFORE-CAR DIFF", r["way"], r["start"], m, r[f"made_{m}"], b[f"made_{m}"], flush=True)
        for m in (12, 24, 36):
            biz = float(r[f"evals_{m}"]) - float(r[f"own_{m}"])
            want = r["start_cash"] + 0.9 * 0.7 * float(r[f"gross_{m}"]) - biz
            wm = float(r["withdrawn_month"]) if r["withdrawn_month"] != "" else 1e9
            ok = [want - r["price"]] if wm < m - 0.05 else ([want] if wm > m + 0.05 else [want, want - r["price"]])
            assert min(abs(float(r[f"made_{m}"]) - w) for w in ok) <= 2.0, (r["way"], r["start"], m, r[f"made_{m}"], ok)
    assert bad == 0, f"{bad} differences"
    print(f"checks: with a price no start reaches all {sum(r['price'] == NEVER for r in rows)} runs equal startbig.py's, "
          f"every shared column; with each car every month before the purchase equals startbig.py's run; the cash adds "
          f"up with the car taken out in all {len(rows)} runs", flush=True)


def summarise(rows, ref_path, slip_ticks):
    ref = {(r["way"], r["start"]): r for r in csv.DictReader(gzip.open(ref_path, "rt"))}
    out = []
    for i in WAYS:
        name, _, cash, _ = SB.WAYS[i]
        for price, keep in sorted({(r["price"], r["keep"]) for r in rows}):
            R = [r for r in rows if r["way"] == name and r["price"] == price and r["keep"] == keep]
            mo = np.array([float(r["withdrawn_month"]) for r in R if r["withdrawn_month"] != ""])
            got = len(mo)
            # 3 years with the car: the business's cash + the car, less what you put in; against no car (startbig.py)
            with_car = np.array([float(r["with_withdrawal_36"]) - cash - float(r["own_36"]) for r in R])
            no_car = np.array([float(ref[(name, r["start"])]["made_36"]) - cash - float(ref[(name, r["start"])]["own_36"])
                               for r in R])
            d = with_car - no_car
            low = np.array([float(r["low_after_car"]) for r in R if r["low_after_car"] != ""])
            out.append({
                "way": name, "price": price, "cash kept after the car": keep, "slip_ticks": slip_ticks,
                "starts": len(R), "bought within 36 months": got,
                "month bought median": round(float(np.median(mo)), 1) if got else "",
                "month bought, 9 in 10 by": round(float(np.percentile(mo, 90)), 1) if got else "",
                "month bought, latest": round(float(mo.max()), 1) if got else "",
                "month bought, earliest": round(float(mo.min()), 1) if got else "",
                "3y with the car (car counted) median": round(float(np.median(with_car))),
                "3y without a car median": round(float(np.median(no_car))),
                "starts the car changed": int((np.abs(d) > 1.0).sum()),
                "3y change from the car mean": round(float(d.mean())),
                "3y change from the car p10": round(float(np.percentile(d, 10))),
                "3y change from the car worst": round(float(d.min())),
                "3y change from the car best": round(float(d.max())),
                "lowest cash after the car median": round(float(np.median(low))) if got else "",
                "lowest cash after the car min": round(float(low.min())) if got else "",
                "broke pct with the car": round(100 * float(np.mean([r["broke_restarts"] > 0 for r in R])), 1),
                "broke pct without": round(100 * float(np.mean([int(ref[(name, r["start"])]["broke_restarts"]) > 0
                                                                for r in R])), 1),
            })
    return out


def main(fd, out, slip_ticks=0.75, mode=""):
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
    if mode == "keep":
        jobs = [(i, f"car 45000 keep {c:.0f}", 45000.0, c, k) for i in WAYS for c in KEEPS for k in ks]
    elif mode == "mclaren":
        jobs = [(i, f"car {p:.0f} keep {c:.0f}", p, c, k) for i in WAYS for p in BIG_PRICES for c in BIG_KEEPS
                for k in ks]
    else:
        jobs = [(i, f"car {p:.0f}", p, 5400.0, k) for i in WAYS for p in PRICES + (NEVER,) for k in ks]
    with get_context("fork").Pool(4) as p:
        rows = p.map(job, jobs, chunksize=4)
    tag = f"{slip_ticks:g}"
    here = os.path.dirname(os.path.abspath(__file__))
    ref = os.path.join(here, "results_mnq_dec2", "results_startbig", f"runs_slip{tag}.csv.gz")
    checks(rows, ref)
    os.makedirs(out, exist_ok=True)
    cols = list(rows[0])
    for r in rows:
        cols += [c for c in r if c not in cols]
    pre = f"{mode}_" if mode in ("keep", "mclaren") else ""
    with gzip.GzipFile(os.path.join(out, f"runs_{pre}slip{tag}.csv.gz"), "wb", mtime=0) as gz:
        tx = io.TextIOWrapper(gz, newline="")
        w = csv.DictWriter(tx, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows([r for r in rows if r["price"] != NEVER])
        tx.flush()
        tx.detach()
    summ = summarise([r for r in rows if r["price"] != NEVER], ref, slip_ticks)
    SB.PO.write(os.path.join(out, f"summary_{pre}slip{tag}.csv"), summ)
    for r in summ:
        print(r, flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.75,
         sys.argv[4] if len(sys.argv) > 4 else "")
