#!/usr/bin/env python3
"""Round 18 stage 2 (PREREG_R18.md): the candidates that passed the out-of-sample sign check, in the account pools.

usage: ONR_OD_K=0.05 python3 -I r18_pools.py DATA_DIR OUT_DIR RULE [RULE ...]
Per account type (round 16's four): the book; funded = the book + the rule; eval = on + 09:35 drive + the rule; both;
8 placebos of the book for the noise band; both halves, 12 start offsets, 0 and 1 tick. Adopt rule as round 16's.
Each rule trades as in the screen (r18_core.simulate) at the account's slippage, sized by the account: funded items go
through round 16's budget and opposite-side rules (with the book's overnight trade counted as held 18:10-09:30, so an
overnight rule never holds against it); an eval trigger is traded with the eval's own bracket (an overnight rule out at
the 09:30 open, an RTH rule at the session's end, as round 17's triggers).
Writes OUT/stage_p.csv, OUT/pool_events.json.gz, OUT/summary.txt."""
import csv
import gzip
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r16_sleeves as B  # noqa: E402
import r17_sleeves as S17  # noqa: E402
import r18_core as C  # noqa: E402
import r18_mech  # noqa: E402,F401  (registers the rules)
import research4 as R4  # noqa: E402
import research7 as R7  # noqa: E402
from account import eval_bracket, funded_size, is_half  # noqa: E402
from engine import PV  # noqa: E402

G, TICK, TYPES = B.G, B.TICK, B.TYPES
BOOK_E, BOOK_F = B.BOOK_E, B.BOOK_F
CAND = ()


def precompute18(D, P, slip, x):
    legs = B.precompute16(D, P, slip)
    byid = {m["id"]: m for m in C.MECH}
    for i, d in enumerate(D.days):
        rec = legs.get(int(d))
        if rec is None:
            continue
        for nm in CAND:
            rec[nm], rec["ev_" + nm] = [], None
        if np.isnan(D.adr[i]) or is_half(int(d)) or not x.has[i]:
            continue
        for nm in CAND:
            sp = C.specs_of(byid[nm], i)
            trs = C.simulate(x, i, sp, slip)
            rec[nm] = [(jd + 0.9, nm, s, abs(E0 - st) * PV, usd, jj + 0.5) for jd, s, e, E0, st, tg, px, why, jj, usd in trs]
            if trs:
                jd, s, e = trs[0][:3]
                jx = [q for q in sp if q[0] == jd and q[1] == s][0][5]
                rec["ev_" + nm] = (jd + 0.9, s, x.O[i, e], e, 0, jx)
    return legs


class Funded18(B.Funded16):
    EXTRA = ("F1", "F3", "F9s", "B1")

    def step(self, d):
        """Funded16.step with the round 18 rules' items, and the book's overnight trade among the held positions."""
        S, r = self.S, self.S.S[d]
        m = self.m
        if self.npay > 0:
            fl = self.lock_after_pay
        else:
            fl = self.lock if self.peak >= self.R["mll"] + self.lock else self.peak - self.R["mll"]
        cushion = self.pnl - fl
        if cushion < self.abandon * m:
            return "dead", 0.0
        room = min(self.day_budget * m, cushion - 10.0 * m)
        used = day = 0.0
        adr = r["adr"]
        half = self.improved and is_half(d)
        if not np.isnan(adr):
            n = funded_size(adr, self.adr_ref * m, nmax=self.R["fundmax"])
            lg = G["legs"][int(d)]
            taken = []
            if "on" in self.r7legs:
                side = S.on_side(d) if self.thr is None else S.on_side(d, self.thr)
                rk = self.on_stop * adr * PV * n
                if side != 0 and used + rk <= room:
                    day += n * lg["on"][side]
                    used += rk
                    taken.append((2.0, side, 186.5))
            items = []
            if not half:
                for nm in ("pyr", "ib"):
                    if nm in self.r7legs and lg[nm] is not None:
                        items.append(lg[nm])
                for nm in self.EXTRA + CAND:
                    if nm in self.r7legs:
                        items += lg[nm]
            items.sort(key=lambda x: x[0])
            for key, nm, side, rk1, pnl1, xkey in items:
                rk = rk1 * n
                if used + rk > room:
                    continue
                if any(ts != side and tk <= key < tx for tk, ts, tx in taken):
                    continue
                day += n * pnl1
                used += rk
                taken.append((key, side, xkey))
        self.pnl += day
        if self.pnl <= fl:
            return "blown", 0.0
        self.peak = max(self.peak, self.pnl)
        if day >= self.R["qday"]:
            self.q += 1
        if day != 0.0:
            self.td += 1
            self.maxday = max(self.maxday, day)
        if self.pay_path == "days":
            ready = self.q >= 5
        else:
            cyc = self.pnl - self.after_pay
            ready = self.td >= self.pay_days and cyc > 0 and self.maxday <= self.pay_cons * cyc
        if ready and self.pnl >= 2 * self.pay_min and (not self.cycle_rule or self.pnl > self.after_pay):
            amt = min(self.R["paycap"], max(self.pay_min, 0.5 * self.pnl)) if self.payout_max else self.payout_amt
            self.pnl -= amt
            self.after_pay = self.pnl
            self.npay += 1
            self.q = self.td = 0
            self.maxday = 0.0
            return ("done" if self.npay >= self.max_pay else None), max(amt, 1e-9)
        return None, 0.0


class Eval18(S17.Eval17):
    def _trade(self, d, nm, side, adr, cushion, best, pnl):
        if nm not in CAND:
            return super()._trade(d, nm, side, adr, cushion, best, pnl)
        lg = G["legs"][int(d)]
        n, sd, td = eval_bracket(adr, cushion, best, pnl, self.cons, self.span, self.improved,
                                 self.comm, self.size, self.risk_k, R=self.R, dll=self.dll)
        _, _, E0, j0, emode, jx = lg["ev_" + nm]
        E = E0 + side * self.slip
        D = G["D"]
        if jx <= 186:
            px, why, _ = R7._manage(D.O, D.H, D.L, D.C, lg["i"], side, E, E - side * sd, E + side * td, j0, jx, emode, 0)
        else:
            px, why, _ = R7._manage(D.O, D.H, D.L, D.C, lg["i"], side, E, E - side * sd, E + side * td, j0, 264, emode, 1)
        if why != 2:
            px -= side * self.slip
        return (px - E) * side * n * PV - n * self.comm


def init(dd, slip):
    global CAND
    CAND = tuple(G["cand"])
    S17.NEW = CAND
    for k, nm in enumerate(CAND):
        S17.TIE[nm] = 10 + k
    D, arr, meta = C.load(dd)
    x = C.build(arr, meta)
    C.G["x"], C.G["meta"] = x, meta
    P = R7.Inputs(D)
    G["D"], G["slip"] = D, slip
    S17.G["legs"] = G["legs"] = precompute18(D, P, slip, x)
    R4.FundedAccount, R4.EvalAccount = Funded18, Eval18
    B.Funded16, B.Eval16 = Funded18, Eval18
    G["S"] = D.S
    G["H"] = B.halves(D.S)
    return D


def _worker_init(dd, slip, cand):
    G["cand"] = cand
    if G.get("slip") != slip:
        init(dd, slip)


def pmap(jobs, dd, slip, fn):
    from multiprocessing import get_context
    with get_context("fork").Pool(4, initializer=_worker_init, initargs=(dd, slip, G["cand"])) as p:
        return p.map(fn, jobs, chunksize=2)


def main(dd, out, *cand):
    os.makedirs(out, exist_ok=True)
    G["cand"] = cand
    D = init(dd, 0.0)
    B.check_parity(D.S)
    R4.FundedAccount, R4.EvalAccount = Funded18, Eval18
    print("parity with the published accounts: ok", flush=True)
    lines = [f"data: {dd}; rules: {', '.join(cand)}"]

    def variants():
        v = [("book", BOOK_E, BOOK_F)]
        for nm in cand:
            v += [(f"funded +{nm}", BOOK_E, BOOK_F + (nm,)), (f"eval +{nm}", BOOK_E + (nm,), BOOK_F),
                  (f"both +{nm}", BOOK_E + (nm,), BOOK_F + (nm,))]
        return v
    V = variants()
    jobs0 = [(t, lab, e, f, None, h, o) for t in TYPES for lab, e, f in V for h in ("A", "B") for o in R4.OFFSETS]
    jobs0 += [(t, "placebo " + pl, BOOK_E, BOOK_F, pl, h, o) for t in TYPES for pl in B.PLACEBOS for h in ("A", "B") for o in R4.OFFSETS]
    jobs1 = [(t, lab, e, f, None, h, o) for t in TYPES for lab, e, f in V for h in ("A", "B") for o in R4.OFFSETS]
    p0 = pmap(jobs0, dd, 0.0, B.p_job)
    print("0 tick done", flush=True)
    p1 = pmap(jobs1, dd, TICK, B.p_job)
    print("1 tick done", flush=True)
    events, agg = {}, {}
    for sl, res in ((0, p0), (1, p1)):
        for a, r, ev in res:
            t, lab, e, f, pl, h, o = a
            agg.setdefault((t, lab, h, sl), []).append(r)
            if not lab.startswith("placebo"):
                events[f"{t}|{lab}|{h}|{o}|{sl}"] = ev
    json.dump(events, gzip.open(os.path.join(out, "pool_events.json.gz"), "wt"))
    mean = {k: {m: float(np.mean([x[m] for x in v])) for m in v[0]} for k, v in agg.items()}
    rows, verdict = [], {}
    for t in TYPES:
        band = {(h, m): max(abs(mean[(t, "placebo " + pl, h, 0)][m] - mean[(t, "book", h, 0)][m]) for pl in B.PLACEBOS)
                for h in ("A", "B") for m in ("M", "worst12")}
        for lab, e, f in V:
            okv = True
            for h in ("A", "B"):
                b0, x0 = mean[(t, "book", h, 0)], mean[(t, lab, h, 0)]
                b1, x1 = mean[(t, "book", h, 1)], mean[(t, lab, h, 1)]
                okv &= (x0["M"] - b0["M"] > band[(h, "M")]) and (x1["M"] > b1["M"]) and (x0["worst12"] - b0["worst12"] >= -band[(h, "worst12")])
                rows.append(dict(type=t, variant=lab, eval_set="+".join(e), funded_set="+".join(f), half=h,
                                 net_year=round(x0["M"]), change=round(x0["M"] - b0["M"]), band=round(band[(h, "M")]),
                                 net_year_1tick=round(x1["M"]), change_1tick=round(x1["M"] - b1["M"]),
                                 worst12=round(x0["worst12"]), change_worst12=round(x0["worst12"] - b0["worst12"]),
                                 band_worst12=round(band[(h, "worst12")]), worst_full_year=round(x0["W"]), deepest_drop=round(x0["D"]),
                                 evals_bought=round(x0["bought"], 1), passes=round(x0["passed"], 1), funded=round(x0["funded"], 1),
                                 blown=round(x0["blown"], 1)))
            if lab != "book":
                verdict[(t, lab)] = "ADOPT" if okv else "no"
    with open(os.path.join(out, "stage_p.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]) + ["verdict"], lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow(dict(r, verdict=verdict.get((r["type"], r["variant"]), "")))
    for t in TYPES:
        for lab, e, f in V[1:]:
            ra, rb = [r for r in rows if r["type"] == t and r["variant"] == lab]
            lines.append(f"{t} {lab:12s}: A {ra['change']:+,} (band {ra['band']:,}, 1 tick {ra['change_1tick']:+,}, worst12 "
                         f"{ra['change_worst12']:+,}); B {rb['change']:+,} (band {rb['band']:,}, 1 tick {rb['change_1tick']:+,}, "
                         f"worst12 {rb['change_worst12']:+,}) -> {verdict[(t, lab)]}")
    for t in TYPES:
        for h in ("A", "B"):
            lines.append(f"{t} book half {h}: net a year {mean[(t, 'book', h, 0)]['M']:,.0f}")
    open(os.path.join(out, "summary.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
