#!/usr/bin/env python3
"""When can you buy a C7, with every evaluation fee deducted from your taxed payouts, in the starts that began like
yours? (asked Dec 15 2026: "assume we optimize our taxes and deduct all evals. Check for starts which started exactly
like mine"). Information only.

usage: ONR_OD_K=0.05 python3 -I car_c7.py FUT_DATA_DIR OUT_DIR [CARS TAG]   (FUT_DATA_DIR: data_es)
       CARS e.g. 30000:5400,30000:40000 and TAG free30k: $30,000 taken out to use freely (asked Dec 15 2026: "how much
       until I have 30 thousand laying around for free use")
- Your plan: startbig.py's ladder (205 starts, 36 months, 0.75 tick), with startbig_car.py's purchase rule: the car is
  taken out of the business once, the first session its spare cash reaches the price + the cash kept after it.
- A C7 with 60,000-70,000 miles listed at about $37,600-43,000 (Dec 15 2026): $40,000 and $45,000 with tax and fees,
  keeping $5,400 (the plan's minimum) or $40,000 (the safer choice) after it.
- Tax: the plan sets aside 30% of your 90% share of each payout. With the fees deducted, every evaluation fee and
  Topstep monthly fee you pay (from your pocket or the business) builds a deduction that the next payouts use up before
  any tax is set aside (a loss carried forward, as an approximation of deducting all evaluations).
- Starts like yours: your first 16 evaluation trades (Nov 18 - Dec 14 2026) lost $2,219 with 7 wins. A start counts as
  like yours when the evaluation's first 16 trades from its first session (a fresh Lucid 25K Flex bracket each, the
  indicator's list) lost $2,000 or more; a looser set uses $1,000.
Checks: with the deduction off, the runs equal startbig_car.py's saved runs for the same car and cushion where they
exist, and startbig.py's ladder with no car; the cash adds up before tax (start + 90% of the payouts - the business's
evaluation fees - the car) in every run, and the tax set aside lies between 30% of (90% of the payouts - every fee)
and 30% of 90% of the payouts.
"""
import csv
import gzip
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import r31_timing as R31  # noqa: E402
import startbig_car as SC  # noqa: E402

SB = SC.SB
F8 = SC.F8
CARS = ((40000.0, 5400.0), (40000.0, 40000.0), (45000.0, 5400.0), (45000.0, 40000.0))
START = (11, 16)                    # your start: mid-November 2026 (month, day) for the calendar dates
for _p, _k in CARS + ((SC.NEVER, 5400.0),):
    for _d in (False, True):
        F8.SCEN[f"c7 {_p:.0f} keep {_k:.0f} ded {int(_d)}"] = dict(tf=None, tax=0.30, wd=_p, keep=_k, ded=_d)

_src = SC._src.replace("def run_car(args):", "def run_c7(args):")
_rep = [
    ("    gross = tax_cum = 0.0\n", "    gross = tax_cum = 0.0\n    bank_ded = 0.0\n"),
    ("                ev_usd[c] = ev_usd.get(c, 0.0) + price(c)\n",
     "                ev_usd[c] = ev_usd.get(c, 0.0) + price(c)\n                bank_ded += price(c)\n"),
    ("                    ev_usd[c] = ev_usd.get(c, 0.0) + mm\n",
     "                    ev_usd[c] = ev_usd.get(c, 0.0) + mm\n                    bank_ded += mm\n"),
    ("                    spare += PS.SPLIT * amt * (1 - tax)\n                    tax_cum += PS.SPLIT * amt * tax\n",
     "                    inc_ = PS.SPLIT * amt\n"
     "                    ded_ = min(bank_ded, inc_) if P.get(\"ded\") else 0.0\n"
     "                    bank_ded -= ded_\n"
     "                    spare += inc_ - tax * (inc_ - ded_)\n"
     "                    tax_cum += tax * (inc_ - ded_)\n"),
]
for old, new in _rep:
    assert _src.count(old) == 1, old
    _src = _src.replace(old, new)
exec(_src, F8.__dict__)


def job(a):
    scen, price, keep, ded, k = a
    name, size, cash, variant = SB.WAYS[0]
    SB.PO.set_variant(variant)
    SB.G.update(size=size, cash=cash)
    row = F8.run_c7((scen, k))
    row.update(way=name, start_size=size, start_cash=cash, variant=variant, price=price, keep=keep, ded=ded)
    return row


def first16(S):
    """per session: the first 16 evaluation trades from that session (fresh Lucid 25K Flex brackets, 0.75 tick)"""
    x = []
    for d in S.days.tolist():
        a = A.EvalAccount(S, **R31.KW)
        a.step(d)
        x.append(a.pnl if a.trades else None)
    out = {}
    for i in range(len(x)):
        t = [v for v in x[i:] if v is not None][:16]
        out[i] = (sum(t), sum(v > 0 for v in t)) if len(t) == 16 else None
    return out


def cal(month):
    m0, d0 = START
    tot = (m0 - 1) + d0 / 30.44 + month
    y = 2026 + int(tot // 12)
    mm = int(tot % 12)
    return f"{['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][mm]} {y}"


def main(fd, out, cars=None, tag="c7"):
    """cars: "PRICE:KEEP,PRICE:KEEP" for other amounts taken out (e.g. "30000:5400,30000:40000" for $30,000 of money to
    use freely); tag names the output files"""
    global CARS
    if cars:
        CARS = tuple((float(a), float(b)) for a, b in (x.split(":") for x in cars.split(",")))
        for _p, _k in CARS:
            for _d in (False, True):
                F8.SCEN[f"c7 {_p:.0f} keep {_k:.0f} ded {int(_d)}"] = dict(tf=None, tax=0.30, wd=_p, keep=_k, ded=_d)
    os.makedirs(out, exist_ok=True)
    slip = 0.75
    SB.PO.X.init(fd, slip * 0.25)
    F8.PS._init("fut", fd)
    F8.FundedAccount = SB.PO.FA
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    SB.PO.G["slip"] = slip * 0.25
    SB.PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    S = F8.PS._S["S"]
    starts = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)
    jobs = [(f"c7 {p:.0f} keep {kp:.0f} ded {int(dd)}", p, kp, dd, k) for p, kp in CARS + ((SC.NEVER, 5400.0),)
            for dd in (False, True) for k in starts]
    with get_context("fork").Pool(4) as pool:
        rows = pool.map(job, jobs, chunksize=4)
    here = os.path.dirname(os.path.abspath(__file__))
    rd = os.path.join(here, "results_mnq_dec2")
    ref_sb = {r["start"]: r for r in csv.DictReader(gzip.open(os.path.join(rd, "results_startbig", "runs_slip0.75.csv.gz"), "rt"))
              if r["way"] == "ladder (your plan now)"}
    ref_car = {}
    for f in ("runs_slip0.75.csv.gz", "runs_keep_slip0.75.csv.gz"):
        for r in csv.DictReader(gzip.open(os.path.join(rd, "results_startbig_car", f), "rt")):
            if r["way"] == "ladder (your plan now)":
                ref_car[(float(r["price"]), float(r["keep"]), r["start"])] = r
    skip = {"scenario", "price", "keep", "ded", "low_after_car"}
    n_par = n_car = 0
    for r in rows:
        if r["ded"]:
            continue
        if r["price"] == SC.NEVER:
            b = ref_sb[r["start"]]
            skip2 = skip | {"withdraw", "withdrawn_month", "with_withdrawal_36"}
            bad = [c for c, vb in b.items() if c not in skip2 and not SC.same(r.get(c, ""), vb)]
            assert not bad, (r["start"], bad[:5])
            n_par += 1
        elif (r["price"], r["keep"], r["start"]) in ref_car:
            b = ref_car[(r["price"], r["keep"], r["start"])]
            bad = [c for c, vb in b.items() if c not in skip and c in r and not SC.same(r.get(c, ""), vb)]
            assert not bad, (r["start"], r["price"], r["keep"], bad[:5])
            n_car += 1
    for r in rows:                                    # the cash adds up before tax; the tax set aside is in range
        wm = float(r["withdrawn_month"]) if r["withdrawn_month"] != "" else 1e9
        g, ev, own = float(r["gross_36"]), float(r["evals_36"]), float(r["own_36"])
        car = r["price"] if wm < 36 + 0.05 else 0.0
        pre = r["start_cash"] + 0.9 * g - (ev - own) - car
        assert abs(float(r["pre_tax_36"]) - pre) <= 2.0 or abs(float(r["pre_tax_36"]) - pre - car) <= 2.0, (r["start"], r["scenario"])
        tx = float(r["pre_tax_36"]) - float(r["made_36"])
        lo = 0.3 * max(0.0, 0.9 * g - ev) if r["ded"] else 0.3 * 0.9 * g
        assert lo - 2.0 <= tx <= 0.3 * 0.9 * g + 2.0, (r["start"], r["scenario"], tx, lo)
    f16 = first16(S)
    like2 = {str(np.datetime64(int(S.days[k]), "D")) for k in starts if f16[k] and f16[k][0] <= -2000.0}
    like1 = {str(np.datetime64(int(S.days[k]), "D")) for k in starts if f16[k] and f16[k][0] <= -1000.0}
    L = ["When the plan can buy a C7, with every evaluation fee deducted from your taxed payouts (information only)",
         f"check: with the deduction off, {n_par} runs equal startbig.py's ladder (no car) and {n_car} equal startbig_car.py's "
         f"saved runs, every shared column",
         f"check: in all {len(rows):,} runs the cash adds up before tax and the tax set aside is within its bounds",
         f"starts like yours (first 16 evaluation trades down $2,000 or more): {len(like2)} of {len(starts)}: "
         + ", ".join(sorted(like2)),
         f"looser (down $1,000 or more): {len(like1)} of {len(starts)}", ""]
    f = lambda R, c: np.array([float(r[c]) for r in R])  # noqa: E731
    for p, kp in CARS:
        L.append(f"${p:,.0f} taken out, ${kp:,.0f} kept after it (month bought after your start: typical / 9 in 10 by / latest; "
                 f"calendar from mid-November 2026):")
        for lab, keep_set in (("all 205 starts", None), (f"starts like yours ({len(like2)})", like2),
                              (f"looser set ({len(like1)})", like1)):
            for dd in (False, True):
                R = [r for r in rows if r["price"] == p and r["keep"] == kp and r["ded"] == dd
                     and (keep_set is None or r["start"] in keep_set)]
                mo = np.array([float(r["withdrawn_month"]) for r in R if r["withdrawn_month"] != ""])
                if not len(mo):
                    L.append(f"  {lab}, {'fees deducted' if dd else 'as now (no deduction)'}: never within 36 months")
                    continue
                L.append(f"  {lab}, {'fees deducted' if dd else 'as now (no deduction)'}: bought in {len(mo)} of {len(R)}; "
                         f"{np.median(mo):.1f} ({cal(np.median(mo))}) / {np.percentile(mo, 90):.1f} "
                         f"({cal(np.percentile(mo, 90))}) / {mo.max():.1f}")
        L.append("")
    R0 = [r for r in rows if r["price"] == SC.NEVER and not r["ded"]]
    R1 = [r for r in rows if r["price"] == SC.NEVER and r["ded"]]
    m0, m1 = f(R0, "made_36") - f(R0, "own_36"), f(R1, "made_36") - f(R1, "own_36")
    L.append(f"no car: 3 years typical ${np.median(m0):,.0f} as now, ${np.median(m1):,.0f} with the fees deducted "
             f"(tax set aside typical ${np.median(f(R0, 'pre_tax_36') - f(R0, 'made_36')):,.0f} -> "
             f"${np.median(f(R1, 'pre_tax_36') - f(R1, 'made_36')):,.0f})")
    R2 = [r for r in R1 if r["start"] in like2]
    if R2:
        m2 = f(R2, "made_36") - f(R2, "own_36")
        L.append(f"  starts like yours, fees deducted, no car: 3 years typical ${np.median(m2):,.0f} (lowest "
                 f"${m2.min():,.0f}); year 1 typical ${np.median(f(R2, 'made_12') - f(R2, 'own_12')):,.0f}")
    txt = "\n".join(L) + "\n"
    open(os.path.join(out, f"{tag}.txt"), "w").write(txt)
    with gzip.open(os.path.join(out, "runs.csv.gz" if tag == "c7" else f"runs_{tag}.csv.gz"), "wt", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(txt, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:5])
