#!/usr/bin/env python3
"""Round 27 (PREREG_R27.md): LucidPro in your plan (amended: Flex until the first payout, then Pro at 25K).

usage: ONR_OD_K=0.05 python3 -I r27_proplan.py MNQ_DIR OUT_DIR
Writes OUT_DIR/plan_runs.csv.gz and OUT_DIR/decision.txt.
"""
import csv
import gzip
import io
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import r7_accounts as X  # noqa: E402
import startbig as SB  # noqa: E402

F8, FL = SB.F8, SB.F8.FL
SLIP = 0.75 * 0.25
NOCONS = 1e9
PRO_PRICE = {25: 50.30 * 108 / 65, 50: 88.20 * 172 / 115, 150: 226.10 * 365 / 323}
PRO_PAY = {25: (250.0, 1000.0, 1500.0), 50: (500.0, 2000.0, 2500.0), 150: (1000.0, 3000.0, 3500.0)}
FLEX = {25: "L25f", 50: "L50f", 150: "L150f"}
PRO = {25: "L25p", 50: "L50p", 150: "L150p"}
MODES = {  # name: (Pro sizes from the start, Pro sizes from the first payout, price factor)
    "now": ((), (), 1.0),
    "C Flex until the first payout, then Pro 25K": ((), (25,), 1.0),
    "A Pro 25K from the start": ((25,), (), 1.0),
    "B Pro at every size from the start": ((25, 50, 150), (), 1.0),
    "C-all Flex until the first payout, then Pro at every size": ((), (25, 50, 150), 1.0),
    "C with Pro 15% dearer": ((), (25,), 1.15),
    "A with Pro 15% dearer": ((25,), (), 1.15),
}
G = {"log": None}


class ProFunded(X.Funded7):
    """A LucidPro funded account: the plan's funded book and max loss (X.Funded7) with LucidPro's payout rules."""

    count = 0

    def __init__(self, S, **kw):
        super().__init__(S, **kw)
        ProFunded.count += 1
        self.uid = ProFunded.count              # object ids can repeat after an account closes; this does not
        self.goal, self.cap1, self.cap2 = PRO_PAY[self.size]
        self.buffer = self.R["mll"] + 100.0
        self.pay_min = 1e12                     # the parent's own (Flex) payout test never fires

    def step(self, d):
        p0 = self.pnl
        ev, amt = super().step(d)
        p1 = self.pnl
        if ev not in ("blown", "dead"):
            cyc, payable = self.pnl - self.after_pay, self.pnl - self.buffer
            if cyc >= self.goal and self.maxday <= 0.4 * cyc and payable >= 500.0:
                amt = min(self.cap1 if self.npay == 0 else self.cap2, payable)
                self.pnl -= amt
                self.after_pay = self.pnl
                self.npay += 1
                self.q = self.td = 0
                self.maxday = 0.0
                ev = "done" if self.npay >= self.max_pay else None
        if G["log"] is not None:
            G["log"].append((self.uid, self.size, int(d), p0, p1, amt if amt > 0 else 0.0, ev))
        return ev, amt


def make_funded(S, **kw):
    if kw.pop("r27pro", False):
        return ProFunded(S, **kw)
    return SB.PO.FA(S, **kw)


def _hook(pools):
    """At the first payout: the Lucid sizes of this run's mode become LucidPro for every purchase from now on."""
    for sz in G["switch"]:
        if pools["lu"].cfg == FLEX[sz]:
            pools["lu"].cfg = PRO[sz]
        FL.LUCID[sz] = PRO[sz]


def setup_run():
    _old = "if first_pay is None:\n                        first_pay = mo_of(k)\n"
    src = SB._src
    assert src.count(_old) == 1 and src.count("def run_big(args):") == 1
    src = src.replace(_old, _old + "                        _R27_HOOK(pools)\n").replace("def run_big(args):", "def run_big27(args):")
    exec(src, F8.__dict__)
    F8._R27_HOOK = _hook


def configure(mode):
    start, switch, fac = MODES[mode]
    SB.PO.set_variant(SB.BASE)
    for sz in (25, 50, 150):
        f, p = FLEX[sz], PRO[sz]
        F8.CFG[f]["flat"] = G["base_flat"][f]
        F8.CFG[p] = dict(F8.CFG[f], ek=dict(F8.CFG[f]["ek"], cons=1.0, pass_cons=NOCONS),
                         fk=dict(F8.CFG[f]["fk"], r27pro=True), flat=PRO_PRICE[sz] * fac)
        FL.LUCID[sz] = p if sz in start else f
    G["switch"] = switch


def _pjob(a):
    mode, k = a
    configure(mode)
    SB.G.update(size=25, cash=0.0)
    row = F8.run_big27(("his order", k))
    row.update(way="ladder (your plan now)", start_size=25, start_cash=0.0, variant=SB.BASE, mode=mode)
    return row


def ledger_check(starts):
    """LucidPro payouts re-derived from each Pro account's daily $ by a separately written ledger (sample runs)."""
    G["log"] = []
    n_acc = n_pay = 0
    for mode in ("A Pro 25K from the start", "B Pro at every size from the start"):
        for k in starts:
            del G["log"][:]
            _pjob((mode, k))
            by = {}
            for rec in G["log"]:
                by.setdefault(rec[0], []).append(rec)
            for recs in by.values():
                size = recs[0][1]
                goal, cap1, cap2 = PRO_PAY[size]
                buf = A.RULES[size]["mll"] + 100.0
                after = maxday = 0.0
                npay = 0
                for _, _, d, p0, p1, amt, ev in recs:
                    if ev in ("blown", "dead"):
                        assert amt == 0.0
                        break
                    day = p1 - p0
                    if day != 0.0:
                        maxday = max(maxday, day)
                    cyc, pay = p1 - after, p1 - buf
                    want = min(cap1 if npay == 0 else cap2, pay) if (cyc >= goal and maxday <= 0.4 * cyc and pay >= 500.0) else 0.0
                    assert abs(want - amt) < 1e-9, (size, d, want, amt)
                    if want > 0:
                        after, maxday, npay = p1 - want, 0.0, npay + 1
                        n_pay += 1
                n_acc += 1
    G["log"] = None
    return f"check: {n_pay} LucidPro payouts in {n_acc} Pro funded accounts of sample runs re-derived by a separately written ledger agree"


def main(fd, out):
    os.makedirs(out, exist_ok=True)
    SB.PO.X.init(fd, SLIP)
    F8.PS._init("fut", fd)
    F8.FundedAccount = make_funded
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f", "L25p", "L50p", "L150p")
    SB.PO.G["slip"] = SLIP
    SB.PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    G["base_flat"] = {c: F8.CFG[c]["flat"] for c in FLEX.values()}
    setup_run()
    S = F8.PS._S["S"]
    starts = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)
    with get_context("fork").Pool(4) as p:
        rows = p.map(_pjob, [(m, k) for m in MODES for k in starts], chunksize=4)
    here = os.path.dirname(os.path.abspath(__file__))
    ref = {r["start"]: r for r in csv.DictReader(gzip.open(os.path.join(
        here, "results_mnq_dec2", "results_startbig", "runs_slip0.75.csv.gz"), "rt")) if r["way"] == "ladder (your plan now)"}
    bad = sum(1 for r in rows if r["mode"] == "now" for c, vb in ref[r["start"]].items()
              if not ((str(r.get(c, "")) == vb) or (vb != "" and r.get(c, "") != "" and abs(float(r[c]) - float(vb)) < 1e-6)))
    assert bad == 0, f"{bad} cells differ from startbig.py"
    lines = ["check: the plan as now (205 runs, through the round 27 run with its first-payout hook) equals startbig.py's "
             "ladder in every column", ledger_check(starts[::40])]
    f = lambda R, c: np.array([float(r[c]) for r in R])  # noqa: E731
    R = {m: sorted([r for r in rows if r["mode"] == m], key=lambda r: r["start"]) for m in MODES}
    made = {m: f(R[m], "made_36") - f(R[m], "own_36") for m in MODES}
    y1 = {m: f(R[m], "made_12") - f(R[m], "own_12") for m in MODES}
    broke = {m: 100 * np.mean(f(R[m], "broke_restarts") > 0) for m in MODES}
    for m in MODES:
        if m == "now":
            lines.append(f"now: 3 years typical ${np.median(made[m]):,.0f}; year 1 ${np.median(y1[m]):,.0f}; broke {broke[m]:.1f}%; "
                         f"first payout month {np.median(f(R[m], 'first_payout_month')):.1f}")
            continue
        d = made[m] - made["now"]
        lines.append(f"{m}: 3 years typical ${np.median(made[m]):,.0f}; more than now in {int((d > 0).sum())} of {len(d)}, median "
                     f"difference {np.median(d):+,.0f}, average {d.mean():+,.0f}; year 1 ${np.median(y1[m]):,.0f}; broke "
                     f"{broke[m]:.1f}%; first payout month {np.median(f(R[m], 'first_payout_month')):.1f}")
    C, Am = "C Flex until the first payout, then Pro 25K", "A Pro 25K from the start"
    dC = made[C] - made["now"]
    okC = (dC > 0).mean() >= 0.5 and np.median(dC) >= 0 and broke[C] <= broke["now"] + 0.5
    lines.append(f"rule 3 (variant C against now): more in {int((dC > 0).sum())} of 205, median {np.median(dC):+,.0f}, broke "
                 f"{broke[C]:.1f}% against {broke['now']:.1f}% -> {'holds' if okC else 'fails'}")
    dA = made[Am] - made[C]
    okA = (dA > 0).mean() >= 0.6 and np.median(dA) >= 10000 and broke[Am] <= broke["now"] + 0.5
    lines.append(f"variant A against C (a lot better?): more in {int((dA > 0).sum())} of 205, median {np.median(dA):+,.0f}, broke "
                 f"{broke[Am]:.1f}% -> {'yes' if okA else 'no'}")
    cols = list(rows[0])
    for r in rows:
        cols += [c for c in r if c not in cols]
    with gzip.GzipFile(os.path.join(out, "plan_runs.csv.gz"), "wb", mtime=0) as gz:
        tx = io.TextIOWrapper(gz, newline="")
        w = csv.DictWriter(tx, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        tx.flush()
        tx.detach()
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
