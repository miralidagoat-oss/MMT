#!/usr/bin/env python3
"""The M240i on a loan (asked Dec 11 2026: "About the m240i I can just put a down payment and keep paying monthly so
how long would it take for that").

usage: ONR_OD_K=0.05 python3 -I car_loan.py FUT_DATA_DIR OUT_DIR [SLIP_TICKS]       (SLIP_TICKS default 0.75)

startbig.py's three ways (your plan now, $10,000 at 50K, $20,000 at 150K; 205 starts, 36 months) with a $45,000 car
(startbig_car.py's M240i with tax and fees) bought on a 60-month loan out of the business. The down payment is taken
out once, the first session the business's spare cash (after tax) covers it plus what it keeps; from then a payment
leaves every 30.44 days. When the business cannot cover a payment, your pocket pays the rest (counted as money you put
in). Fixed before any result:
  down payment   $5,000 or $10,000
  rate           13.95% a year (Experian's Q3 2026 average for used cars at credit scores 601-660, a middle case):
                 $929.69 a month on $40,000, $813.48 on $35,000 (payment() below)
  kept after the down payment   the plan's $5,400, a year of payments, or $40,000
Writes OUT_DIR/runs_slip{T}.csv.gz and OUT_DIR/summary_slip{T}.csv.
Checks (stop on failure): with a down payment no start reaches, every run equals startbig.py's of the same way and start
in every shared column; with each loan, every month before the down payment equals startbig.py's run; the cash adds up
in every run (the business's cash = start money + 90% x 70% of the payouts - the evaluations and fees it paid - the
down payment - the payments it made, to $2).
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
PRICE, RATE, TERM = 45000.0, 0.1395, 60
DOWNS = (5000.0, 10000.0)
NEVER = 1e9
WAYS = (0, 4, 11)                 # SB.WAYS: ladder, "50K, $10,000", "150K, $20,000"


def payment(loan, rate=RATE, n=TERM):
    r = rate / 12.0
    return loan * r / (1.0 - (1.0 + r) ** -n)


def keeps(down):
    return (("the plan's $5,400", 5400.0), ("a year of payments", round(12 * payment(PRICE - down), 2)),
            ("$40,000", 40000.0))


_src = SB._src
_old = ("        if P[\"wd\"] and not withdrawn and spare >= P[\"wd\"] + 5400.0:\n"
        "            spare -= P[\"wd\"]\n"
        "            withdrawn, wd_month = P[\"wd\"], mo_of(k)\n")
_new = ("        if P[\"wd\"] and not withdrawn and spare >= P[\"wd\"] + P[\"keep\"]:\n"
        "            spare -= P[\"wd\"]\n"
        "            withdrawn, wd_month = P[\"wd\"], mo_of(k)\n"
        "            _LOAN.update(k=k, at=float((S.days[k] - S.days[k0]) / 30.44), next=1)\n"
        "        if withdrawn and _LOAN[\"next\"] <= _LOAN[\"n\"] and S.days[k] - S.days[_LOAN[\"k\"]] >= 30.44 * _LOAN[\"next\"]:\n"
        "            _from_biz = min(_LOAN[\"pay\"], max(spare, 0.0))\n"
        "            spare -= _from_biz\n"
        "            own_total += _LOAN[\"pay\"] - _from_biz\n"
        "            _LOAN[\"log\"].append((float((S.days[k] - S.days[k0]) / 30.44), _from_biz, _LOAN[\"pay\"] - _from_biz))\n"
        "            _LOAN[\"next\"] += 1\n")
assert _src.count(_old) == 1
_src = _src.replace(_old, _new).replace("def run_big(args):", "def run_loan(args):")
exec(_src, F8.__dict__)


def job(a):
    i, down, keep_name, keep, k = a
    name, size, cash, variant = SB.WAYS[i]
    SB.PO.set_variant(variant)
    SB.G.update(size=size, cash=cash)
    pay = payment(PRICE - down)
    F8.SCEN["loan"] = dict(tf=None, tax=0.30, wd=down, keep=keep)
    F8._LOAN = dict(k=None, at=None, next=1, n=TERM, pay=pay, log=[])
    row = F8.run_loan(("loan", k))
    L = F8._LOAN
    row.update(way=name, start_size=size, start_cash=cash, variant=variant, down=down, keep_rule=keep_name, keep=keep,
               pay=round(pay, 2), down_at=L["at"] if L["at"] is not None else "", payments=len(L["log"]),
               paid_by_business=round(sum(x[1] for x in L["log"]), 2), paid_by_pocket=round(sum(x[2] for x in L["log"]), 2),
               short_payments=sum(1 for x in L["log"] if x[2] > 0.005),
               log=";".join(f"{x[0]:.4f}:{x[1]:.2f}:{x[2]:.2f}" for x in L["log"]))
    return row


def same(va, vb):
    return (str(va) == str(vb)) or (va not in ("", None) and vb not in ("", None) and abs(float(va) - float(vb)) < 1e-6)


def checks(rows, ref_path):
    ref = {(r["way"], r["start"]): r for r in csv.DictReader(gzip.open(ref_path, "rt"))}
    skip = {"scenario", "withdraw", "withdrawn_month", "with_withdrawal_36"}
    bad = 0
    for r in rows:
        b = ref[(r["way"], r["start"])]
        if r["down"] == NEVER:
            assert r["down_at"] == "" and r["payments"] == 0
            for c, vb in b.items():
                if c not in skip and not same(r.get(c, ""), vb):
                    bad += 1
            continue
        if r["down_at"] != "":
            for m in range(1, int(r["down_at"])):
                if not same(r[f"made_{m}"], b[f"made_{m}"]):
                    bad += 1
        log = [tuple(map(float, x.split(":"))) for x in r["log"].split(";")] if r["log"] else []
        for m in (12, 24, 36):
            if r["down_at"] != "" and abs(r["down_at"] - m) < 1e-6:
                continue
            down = r["down"] if (r["down_at"] != "" and r["down_at"] <= m) else 0.0
            biz_car = sum(x[1] for x in log if x[0] <= m)
            short = sum(x[2] for x in log if x[0] <= m)
            evals_biz = float(r[f"evals_{m}"]) - (float(r[f"own_{m}"]) - short)
            want = r["start_cash"] + 0.9 * 0.7 * float(r[f"gross_{m}"]) - evals_biz - down - biz_car
            assert abs(float(r[f"made_{m}"]) - want) <= 2.0 + 0.01 * len(log), (r["way"], r["start"], m, r[f"made_{m}"], want)
    assert bad == 0, f"{bad} differences"
    print(f"checks: {sum(r['down'] == NEVER for r in rows)} parity runs equal startbig.py's; every month before the down "
          f"payment equals startbig.py's; the cash adds up in all {len(rows)} runs", flush=True)


def summarise(rows, ref_path, slip_ticks):
    ref = {(r["way"], r["start"]): r for r in csv.DictReader(gzip.open(ref_path, "rt"))}
    out = []
    for i in WAYS:
        name, _, cash, _ = SB.WAYS[i]
        for down in DOWNS:
            for keep_name, keep in keeps(down):
                R = [r for r in rows if r["way"] == name and r["down"] == down and r["keep"] == keep]
                at = np.array([r["down_at"] for r in R if r["down_at"] != ""])
                # what the plan made besides the car: the business's cash at 36 months + the down payment + the payments
                # the business made, against the same start without a car
                d = np.array([float(r["made_36"]) + (r["down"] if r["down_at"] != "" else 0.0) + r["paid_by_business"]
                              - float(ref[(name, r["start"])]["made_36"]) for r in R])
                pocket = np.array([r["paid_by_pocket"] for r in R])
                out.append({"way": name, "down": down, "kept": keep_name, "kept usd": keep, "monthly payment": R[0]["pay"],
                            "starts": len(R), "bought within 36 months": len(at),
                            "month bought median": round(float(np.median(at)), 1) if len(at) else "",
                            "month bought, 9 in 10 by": round(float(np.percentile(at, 90)), 1) if len(at) else "",
                            "month bought, latest": round(float(at.max()), 1) if len(at) else "",
                            "starts where your pocket covered a payment": int((pocket > 0.005).sum()),
                            "pocket for payments median (those starts)": round(float(np.median(pocket[pocket > 0.005])))
                            if (pocket > 0.005).any() else 0,
                            "pocket for payments max": round(float(pocket.max())),
                            "starts the car changed": int((np.abs(d) > 1.0).sum()),
                            "3y change mean": round(float(d.mean())), "3y change worst": round(float(d.min())),
                            "broke pct": round(100 * float(np.mean([r["broke_restarts"] > 0 for r in R])), 1),
                            "broke pct without": round(100 * float(np.mean([int(ref[(name, r["start"])]["broke_restarts"]) > 0
                                                                            for r in R])), 1)})
    return out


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
    jobs = [(i, d, kn, kv, k) for i in WAYS for d in DOWNS for kn, kv in keeps(d) for k in ks]
    jobs += [(i, NEVER, "never", 0.0, k) for i in WAYS for k in ks]
    with get_context("fork").Pool(4) as p:
        rows = p.map(job, jobs, chunksize=4)
    tag = f"{slip_ticks:g}"
    here = os.path.dirname(os.path.abspath(__file__))
    ref = os.path.join(here, "results_mnq_dec2", "results_startbig", f"runs_slip{tag}.csv.gz")
    checks(rows, ref)
    rows = [r for r in rows if r["down"] != NEVER]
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
    summ = summarise(rows, ref, slip_ticks)
    SB.PO.write(os.path.join(out, f"summary_slip{tag}.csv"), summ)
    for r in summ:
        print(r, flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.75)
