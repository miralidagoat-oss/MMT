#!/usr/bin/env python3
"""What a funded Lucid 25K really trades each day under the indicator's risk budget (audit, Dec 22 2026).

usage: ONR_OD_K=0.05 python3 -I funded_day.py DATA_DIR OUT_DIR [skip]      (DATA_DIR: rebuild_1m.py's folder, to Nov 20 2026)
skip (Dec 30 2026, round 68): the same accounts without the overnight trade -> funded_day_skip.txt
One fresh funded account from every session Dec 2019 - May 2026, the plan's settings (ladder_search.CFG["L25f"]: overnight, 09:35 pyramid,
IB; day budget min($600, cushion - $10); the drive's side of the IB only after a drive), 0.75 tick, $1.00 a contract.
 - trades a day and each leg's share of the profit, by the day's average range (ADR)
 - the same accounts if both IB orders were placed every day and the budget ignored (what the assistant wrongly said on
   Dec 17), against the rule
Every account's P&L is added up again from the recorded trades and payouts.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import engine as E  # noqa: E402
import ladder_search as LS  # noqa: E402
import research7 as R7  # noqa: E402

BANDS = ((0, 233), (233, 353), (353, 400), (400, 500), (500, 600), (600, 9999))      # 1 MNQ from an ADR of 233.4 up
NOTE = {233: "2 or more MNQ", 353: "1 MNQ from here up; overnight + drive fit", 400: "overnight + IB or drive + IB fit", 500: "drive + IB fit",
        600: "one trade a day fits", 9999: "the overnight trade never fits, one of drive / IB does"}


class NoBudget(A.FundedAccount):
    """the same account without the day budget and with both IB orders every day"""

    def step(self, d):
        S, r = self.S, self.S.S[d]
        m = self.m
        fl = self.lock_after_pay if self.npay > 0 else (self.lock if self.peak >= self.R["mll"] + self.lock else self.peak - self.R["mll"])
        if self.pnl - fl < self.abandon * m:
            return "dead", 0.0
        day = 0.0
        adr = r["adr"]
        half = self.improved and A.is_half(d)
        if not np.isnan(adr):
            n = A.funded_size(adr, self.adr_ref * m, nmax=self.R["fundmax"])
            side = S.on_side(d)
            if side != 0:
                p, _ = A.funded_on(S, d, side, self.slip, self.on_stop, n=n, comm=self.comm)
                day += p
                self.record.append((d, "on", side, p))
            side = S.od_side(d)
            if side != 0 and not half:
                p, _ = A.pyramid(S, d, side, self.slip, n=n, comm=self.comm, fix_gap=self.improved)
                day += p
                self.record.append((d, "pyr", side, p))
            if "ib" in r and not half:
                res = A.ib_breakout(S, d, self.slip, n=n, comm=self.comm, only_side=0)
                if res is not None and res[1] != "both-skip":
                    day += res[0]
                    self.record.append((d, "ib", res[2], res[0]))
        return self.settle(day, fl)

    def settle(self, day, fl):
        self.pnl += day
        if self.pnl <= fl:
            return "blown", 0.0
        self.peak = max(self.peak, self.pnl)
        self.q += day >= self.R["qday"]
        if self.q >= 5 and self.pnl >= 2 * self.pay_min and (not self.cycle_rule or self.pnl > self.after_pay):
            amt = min(self.R["paycap"], max(self.pay_min, 0.5 * self.pnl)) if self.payout_max else self.payout_amt
            self.pnl -= amt
            self.after_pay = self.pnl
            self.npay += 1
            self.q = 0
            return ("done" if self.npay >= self.max_pay else None), max(amt, 1e-9)
        return None, 0.0


def life(S, cls, k0, kw):
    rec = []
    a = cls(S, record=rec, **kw)
    pays, days = [], []
    for k in range(k0, len(S.days)):
        d = S.days[k]
        n0 = len(rec)
        ev, amt = a.step(d)
        if ev == "dead":
            break
        days.append((int(d), [x[1] for x in rec[n0:]], [x[3] for x in rec[n0:]]))
        if amt > 0:
            pays.append(amt)
        if ev is not None:
            break
    else:
        ev = "open"
    assert abs(sum(x[3] for x in rec) - sum(pays) - a.pnl) < 1e-6
    return ev, pays, days


def main(dd, out, skip=""):
    assert E.OD_K == 0.05 and skip in ("", "skip")
    os.makedirs(out, exist_ok=True)
    S = R7.load(dd).S
    kw = {k: v for k, v in LS.CFG["L25f"]["fk"].items() if k != "r7legs"}
    kw["slip"] = 0.1875
    if skip:
        kw["legs"] = ("pyr", "ib")
    assert kw["ib_with_drive"] and kw["improved"] and kw["max_pay"] == 4 and kw["payout_max"] and kw["cycle_rule"], kw
    iso = [str(np.datetime64(int(d), "D")) for d in S.days]
    starts = [k for k, s in enumerate(iso) if "2020-01-02" <= s <= "2026-05-29"]
    L = [f"A funded Lucid 25K started on each of {len(starts):,} sessions ({iso[starts[0]]} to {iso[starts[-1]]}); settings {kw}", ""]
    res = {}
    for nm, cls in (("the rule", A.FundedAccount), ("both IB orders every day, no budget", NoBudget))[:1 if skip else 2]:
        res[nm] = [life(S, cls, k, kw) for k in starts]
    R = res["the rule"]
    adr = {int(d): S.S[d]["adr"] for d in S.days}
    allday = [(d, t, p) for _, _, days in R for d, t, p in days if not np.isnan(adr[d])]
    legs = ("on", "pyr", "ib")
    nm3 = dict(on="overnight", pyr="drive", ib="IB")

    def line(sel, lab, share=False):
        n = len(sel)
        nt = [len(t) for _, t, _ in sel]
        s = {g: sum(x for _, t, p in sel for q, x in zip(t, p) if q == g) for g in legs}
        c = {g: sum(q == g for _, t, _ in sel for q in t) for g in legs}
        al = sum(s.values())
        return (f"  {lab}: {n:,} account-days; {np.mean(nt):.2f} trades a day (0 on {100 * np.mean([x == 0 for x in nt]):.0f}%, 1 on "
                f"{100 * np.mean([x == 1 for x in nt]):.0f}%, 2 on {100 * np.mean([x == 2 for x in nt]):.0f}%, 3 on "
                f"{100 * np.mean([x == 3 for x in nt]):.0f}%); days with an " + ", ".join(f"{nm3[g]} {100 * c[g] / n:.0f}%" for g in legs)
                + f"; {al / n:+.1f} $ a day (" + ", ".join(f"{nm3[g]} {s[g] / n:+.1f}" for g in legs) + ")"
                + (f" = " + ", ".join(f"{nm3[g]} {100 * s[g] / al:.0f}%" for g in legs) + " of the profit" if share else ""))
    L.append("Trades a day and what each leg brought, the rule (ADR in index points):")
    L.append(line(allday, "all", True))
    for lo, hi in BANDS:
        sel = [x for x in allday if lo < adr[x[0]] <= hi]
        if len(sel) > 200:
            L.append(line(sel, f"ADR {lo}-{hi} ({NOTE[hi]})" if hi < 9000 else f"ADR over {lo} ({NOTE[hi]})"))
    first = [(d, t, p) for _, _, days in R for d, t, p in days[:20] if 500 < adr[d] <= 600]
    L.append(line(first, "ADR 500-600, an account's first 20 sessions"))
    recent = [k for k, s in enumerate(iso) if s >= "2025-12-01" and s <= "2026-11-20"]
    one = []
    for k in recent:
        d = S.days[k]
        if not np.isnan(adr[int(d)]):
            rec = []
            A.FundedAccount(S, record=rec, **kw).step(d)
            one.append((int(d), [x[1] for x in rec], [x[3] for x in rec]))
    L.append(line(one, "a fresh account on each session Dec 2025 - Nov 2026"))
    L.append("")
    for nm, rows in res.items():
        fin = [x for x in rows if x[0] != "open"]
        n = np.array([len(p) for _, p, _ in fin])
        g = np.array([sum(p) for _, p, _ in fin])
        ln = np.array([len(d) for _, _, d in fin])
        L.append(f"{nm}: {len(fin):,} finished accounts; no payout {100 * np.mean(n == 0):.1f}%, at least one {100 * np.mean(n >= 1):.1f}%, all four "
                 f"{100 * np.mean(n == 4):.1f}%; {n.mean():.2f} payouts, ${g.mean():,.0f} an account before the split (${0.9 * g.mean():,.0f} your 90%); "
                 f"median life {np.median(ln):.0f} sessions; ended without a payout after a median {np.median(ln[n == 0]):.0f} sessions")
    if not skip:
        a, b = ({k: sum(p) for k, (e, p, _) in zip(starts, res[nm]) if e != "open"} for nm in res)
        both = [k for k in a if k in b]
        df = np.array([b[k] - a[k] for k in both])
        w = 60
        blk = [df[i:i + w].mean() for i in range(0, len(df) - w + 1, w)]
        L.append(f"  no budget minus the rule, per account: {df.mean():+,.0f} $ (blocks of {w} starts: {np.mean(np.array(blk) > 0) * 100:.0f}% above 0, "
                 f"standard error about {np.std(blk, ddof=1) / len(blk) ** 0.5:,.0f})")
    L.append("check: every account's end balance equals its recorded trades minus its payouts")
    txt = "\n".join(L) + "\n"
    open(os.path.join(out, "funded_day_skip.txt" if skip else "funded_day.txt"), "w").write(txt)
    print(txt)


if __name__ == "__main__":
    main(*sys.argv[1:4])
