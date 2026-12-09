#!/usr/bin/env python3
"""Round 16 (PREREG_R16.md): sleeves chosen separately for evaluations and funded accounts.

usage: ONR_OD_K=0.05 python3 -I r16_sleeves.py FUT_DATA_DIR OUT_DIR
  FUT_DATA_DIR holds NQFUT.npz, NQFUT_V.npz and SPXUSD.npz (the user's MNQ file, or prep_fresh.py's rebuild)

Components: the book's (on, od / pyr, ib), round 7's F1 and F3 (r7_accounts.precompute), and two new ones:
  F9s  Mondays long 09:30 -> 16:00 with a 0.5 ADR stop (funded); the 09:35 close on a Monday (evaluation)
  B1   the user's sigma levels (round 11): a 5-minute close (09:35-15:00) beyond the RTH open x exp(+0.67 s) or
       x exp(-0.67 s m), market entry at the next bar's open, stop at the RTH open, out at the 15:55 bar's open;
       at most one trade per side and two a day, never two at once
Stage E: every evaluation set (31) x 4 account types, an evaluation started on every session of each half, traded alone.
Stage F: every funded set (127) x 4 account types, a funded account started every 5th session of each half, traded
         alone until it ends or the half's last session.
Stage P: 5 + 5 pools, 12 starts per half, the book / the picks / 8 placebos; the pre-registered rule.
Checks asserted before anything is written: parity of the book-only sleeve accounts with the published classes in every
account type (pools and single evaluations); every evaluation's outcome recomputed from its daily $ by the firm's rules
written apart. r16_check.py recomputes the new legs from the engine's bars and every pool's net a year from its events.
Writes: legs.json, stage_e.csv, stage_f.csv, picks.json, stage_p.csv, pool_events.json.gz, summary.txt
"""
import csv
import gzip
import itertools
import json
import math
import os
import sys
from multiprocessing import get_context

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import account as A  # noqa: E402
import plan_search as PS  # noqa: E402
import r7_accounts as X  # noqa: E402
import research4 as R4  # noqa: E402
import research7 as R7  # noqa: E402
import topstep_sim as T  # noqa: E402
from account import COMM_RT, USER_EVAL, eval_bracket, funded_size, is_half  # noqa: E402
from engine import PV, bracket_exit, news_night  # noqa: E402

TICK = 0.25
SPLIT_DAY = "2022-12-01"
TYPES = ("L25f", "L50f", "T50n", "T150n")
EVAL_POOL = ("on", "od", "F9s", "B1", "F3")
FUND_POOL = ("on", "pyr", "ib", "F1", "F3", "F9s", "B1")
BOOK_E, BOOK_F = ("on", "od"), ("on", "pyr", "ib")
TIE = {"on": 0, "od": 1, "F9s": 2, "B1": 3, "F3": 4}
PLACEBOS = {"thr 0.712": dict(thr=0.712), "thr 0.715": dict(thr=0.715), "thr 0.722": dict(thr=0.722),
            "thr 0.725": dict(thr=0.725), "size 340": dict(adr_ref=340.0), "size 345": dict(adr_ref=345.0),
            "size 355": dict(adr_ref=355.0), "size 360": dict(adr_ref=360.0)}
G = X.G   # shared with r7_accounts.Funded7: D, legs, slip


def subsets(pool):
    return [tuple(c) for r in range(1, len(pool) + 1) for c in itertools.combinations(pool, r)]


# ------------------------------------------------------------------------------------------------ the new components
def sigma_levels(D):
    """Per session index: (up level, down level) from the 30 sessions before it with an RTH open and close."""
    ok = np.isfinite(D.ro) & np.isfinite(D.rc)
    lr = np.where(ok, np.log(np.where(ok, D.rc, 1.0) / np.where(ok, D.ro, 1.0)), np.nan)
    idx = np.flatnonzero(ok)
    out = {}
    for q in range(30, len(idx)):
        i = idx[q]
        w = lr[idx[q - 30:q]]
        sig = w.std(ddof=1)
        up, dn = w[w > 0], w[w < 0]
        ratio = (np.abs(dn).mean() / up.mean()) if len(up) and len(dn) else 1.0
        m = min(1.25, 1 + 0.5 * (ratio - 1)) if ratio > 1 else 1.0
        out[i] = (D.ro[i] * math.exp(0.67 * sig), D.ro[i] * math.exp(-0.67 * sig * m))
    return out


def b1_trades(D, i, lv, slip):
    """The day's B1 trades: [(decision slot, side, entry slot, entry, exit, why, exit slot)], engine $ not applied."""
    O, H, L, C = D.O, D.H, D.L, D.C
    U, Dn = lv
    stop = D.ro[i]
    out, used, busy = [], set(), -1
    for j in range(186, 252):                        # bars closing 09:35 ... 15:00
        if np.isnan(C[i, j]):
            continue
        x = C[i, j]
        side = 1 if x > U else (-1 if x < Dn else 0)
        if side == 0 or side in used:
            continue
        used.add(side)
        if len(out) >= 2 or busy > j:
            continue
        e = next((q for q in range(j + 1, 253) if not np.isnan(O[i, q])), None)
        if e is None:
            continue
        E0 = O[i, e] + side * slip
        ex, why, jj = R7._manage(O, H, L, C, i, side, E0, stop, np.nan, e, 263, 0, 0)
        out.append((j, side, e, E0, ex - side * slip, int(why), int(jj)))
        busy = jj
    return out


def precompute16(D, P, slip):
    legs = X.precompute(D, P, slip)
    lv = sigma_levels(D)
    O, H, L, C = D.O, D.H, D.L, D.C
    for i, d in enumerate(D.days):
        d = int(d)
        rec = legs.get(d)
        if rec is None:
            continue
        A_ = D.adr[i]
        rec.update(F9s=[], B1=[], ev_B1=None, ev_F3=None)
        if np.isnan(A_):
            continue
        if D.monday[i] and np.isfinite(C[i, 185]):
            E0 = C[i, 185] + slip
            ex, why, jj = R7._manage(O, H, L, C, i, 1, E0, E0 - 0.5 * A_, np.nan, 186, 264, 2, 1)
            rec["F9s"] = [(185.9, "F9s", 1, 0.5 * A_ * PV, (ex - slip - E0) * PV - COMM_RT, jj + 0.5 if why == 1 else 263.9)]
        if i in lv:
            tr = b1_trades(D, i, lv[i], slip)
            rec["B1"] = [(j + 0.9, "B1", s, abs(E - D.ro[i]) * PV, (ex - E) * s * PV - COMM_RT, jj + 0.5 if why == 1 else 263.0)
                         for j, s, e, E, ex, why, jj in tr]
            first = next(((j, s) for j in range(186, 252) for s in (1, -1)
                          if np.isfinite(C[i, j]) and ((s == 1 and C[i, j] > lv[i][0]) or (s == -1 and C[i, j] < lv[i][1]))), None)
            if first is not None:
                j, s = first
                e = next((q for q in range(j + 1, 253) if not np.isnan(O[i, q])), None)
                if e is not None:
                    rec["ev_B1"] = (j + 0.9, s, O[i, e], e, 0)
        if rec["F3"]:
            k0, _, s, _, _, _ = rec["F3"][0]
            j = int(round(k0 - 0.9))
            rec["ev_F3"] = (k0, s, C[i, j], j + 1, 2)
    return legs


# ------------------------------------------------------------------------------------------------ the accounts
class Funded16(X.Funded7):
    """r7_accounts.Funded7 with any subset of FUND_POOL (legs in entry order, budget and opposite-side rules unchanged)."""
    EXTRA = ("F1", "F3", "F9s", "B1")   # the per-session item lists a funded set may hold (round 17 adds its own)

    def step(self, d):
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
            if "on" in self.r7legs:
                side = S.on_side(d) if self.thr is None else S.on_side(d, self.thr)
                rk = self.on_stop * adr * PV * n
                if side != 0 and used + rk <= room:
                    day += n * lg["on"][side]
                    used += rk
            items = []
            if not half:
                for nm in ("pyr", "ib"):
                    if nm in self.r7legs and lg[nm] is not None:
                        items.append(lg[nm])
                for nm in self.EXTRA:
                    if nm in self.r7legs:
                        items += lg[nm]
            items.sort(key=lambda x: x[0])
            taken = []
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


class Eval16(A.EvalAccount):
    """One bracket a day on the first trigger in time among `triggers` (ties: TIE), the book's bracket; daily $ kept."""

    def __init__(self, S, triggers=BOOK_E, **kw):
        kw.pop("r7trigger", None)
        super().__init__(S, **kw)
        self.triggers = tuple(triggers)
        self.daily = []
        assert self.book_mult == 0 and not self.ib_fallback and self.side_override is None and not self.on_long_only

    def step(self, d):
        S, r = self.S, self.S.S[d]
        if self.d0 is None:
            self.d0 = int(d)
        if self.max_days is not None and int(d) - self.d0 >= self.max_days:
            return "fail"
        fl = self.lock if self.peak >= self.R["mll"] + self.lock else self.peak - self.R["mll"]
        cushion = self.pnl - fl
        if cushion < 50.0 * self.m:
            return "dead"
        day, traded = 0.0, False
        adr = r["adr"]
        if not np.isnan(adr):
            half = self.improved and is_half(d)
            lg = G["legs"].get(int(d))
            cand = []
            if "on" in self.triggers:
                side = S.on_side(d) if self.thr is None else S.on_side(d, self.thr)
                if side != 0 and not (self.news and news_night(d)):
                    cand.append((-1.0, TIE["on"], "on", side))
            if not half:
                if "od" in self.triggers:
                    side = S.od_side(d, self.od_k)
                    if side != 0:
                        cand.append((186.9, TIE["od"], "od", side))
                if lg is not None:
                    if "F9s" in self.triggers and lg["ev_F9"] is not None:
                        cand.append((186.9, TIE["F9s"], "F9s", 1))
                    for nm in ("B1", "F3"):
                        e = lg["ev_" + nm]
                        if nm in self.triggers and e is not None:
                            cand.append((e[0], TIE[nm], nm, e[1]))
            if cand:
                _, _, nm, side = min(cand)
                n, sd, td = eval_bracket(adr, cushion, self.best, self.pnl, self.cons, self.span, self.improved,
                                         self.comm, self.size, self.risk_k, R=self.R, dll=self.dll)
                if nm in ("on", "od"):
                    E = r[nm]["E"] + side * self.slip
                    px, _ = bracket_exit(r[nm]["w"], side, E, sd, td, self.slip)
                else:
                    if nm == "F9s":
                        _, E0, j0, emode = lg["ev_F9"]
                    else:
                        _, _, E0, j0, emode = lg["ev_" + nm]
                    E = E0 + side * self.slip
                    D = G["D"]
                    px, why, _ = R7._manage(D.O, D.H, D.L, D.C, lg["i"], side, E, E - side * sd, E + side * td, j0, 264, emode, 1)
                    if why != 2:
                        px -= side * self.slip
                day = (px - E) * side * n * PV - n * self.comm
                traded = True
        self.trades += traded
        self.pnl += day
        self.daily.append(day)
        if traded:
            self.best = max(self.best, day)
        if self.pnl <= fl:
            return "fail"
        self.peak = max(self.peak, self.pnl)
        if self.pnl >= max(self.R["target"], self.best / self.pass_cons):
            return "pass"
        return None


def rules_outcome(daily, R, lock, pass_cons, m):
    """Written apart from EvalAccount: the firm's rules on a list of daily $ -> ('pass' | 'fail' | 'dead' | None, sessions).
    Trailing end-of-day max loss R['mll'] from the peak, stopping at `lock` above the start once the peak reaches mll + lock;
    abandoned ('dead', not traded) before a session when less than $50 x m is left; pass at the target or best day / pass_cons."""
    bal, top, best = 0.0, 0.0, 0.0
    for q in range(len(daily) + 1):
        floor = lock if top >= R["mll"] + lock else top - R["mll"]
        if bal - floor < 50.0 * m:
            return "dead", q
        if q == len(daily):
            break
        x = daily[q]
        bal += x
        if x != 0.0:
            best = max(best, x)
        if bal <= floor:
            return "fail", q + 1
        top = max(top, bal)
        if bal >= max(R["target"], best / pass_cons):
            return "pass", q + 1
    return None, len(daily)


# ------------------------------------------------------------------------------------------------ settings
def kwargs(typ, slip, e_set=BOOK_E, f_set=BOOK_F, plac=None):
    c = PS.CFG[typ]
    ek, fk = dict(c["ek"], slip=slip, triggers=e_set), dict(c["fk"], slip=slip, r7legs=f_set)
    if plac:
        if "thr" in plac:
            ek["thr"] = fk["thr"] = plac["thr"]
        if "adr_ref" in plac:
            fk["adr_ref"] = plac["adr_ref"]
    return ek, fk


def halves(S):
    k0 = T.first_tradable(S)
    kb = int(np.searchsorted(S.days, np.datetime64(SPLIT_DAY).astype(int)))
    return {"A": (k0, kb), "B": (kb, len(S.days))}


def init(dd, slip):
    D = R7.load(dd)
    P = R7.Inputs(D)
    G["D"], G["slip"] = D, slip
    G["legs"] = precompute16(D, P, slip)
    R4.FundedAccount, R4.EvalAccount = Funded16, Eval16
    G["S"] = D.S
    G["H"] = halves(D.S)
    return D


def _worker_init(dd, slip):
    if G.get("slip") != slip:   # a forked worker already holds the parent's data at the parent's slippage
        init(dd, slip)


# ------------------------------------------------------------------------------------------------ stage E
def run_eval(S, k, ek, k_end=None):
    k_end = len(S.days) if k_end is None else k_end
    acct = Eval16(S, **ek)
    for q in range(k, k_end):
        res = acct.step(S.days[q])
        if res == "dead":
            return "fail", q - k, acct
        if res is not None:
            return res, q - k + 1, acct
    return "open", k_end - k, acct


def e_job(a):
    typ, e_set, half = a
    S = G["S"]
    c = PS.CFG[typ]
    ek, _ = kwargs(typ, G["slip"], e_set=e_set)
    R_ = ek.get("rules") or A.RULES[ek["size"]]
    lock = ek.get("lock", 100.0)
    pc = ek.get("pass_cons") or ek.get("cons", 0.4)
    m = R_["mll"] / 1000.0
    k0, k1 = G["H"][half]
    passes = fails = used = 0
    fee = 0.0
    for k in range(k0, k1):
        res, n_used, acct = run_eval(S, k, ek)
        if res == "open":
            continue
        chk, q = rules_outcome(acct.daily, R_, lock, pc, m)
        assert ("fail" if chk == "dead" else chk) == res and q == n_used, (typ, e_set, k, res, n_used, chk, q)
        passes += res == "pass"
        fails += res == "fail"
        used += n_used
        if c["flat"]:
            fee += c["flat"]
        else:   # Topstep: the month's price at the start and again every 30 calendar days while it is open
            last = int(S.days[k + max(n_used, 1) - 1])
            fee += c["monthly"] * ((last - int(S.days[k])) // 30 + 1)
    return a, dict(passes=passes, fails=fails, used=used, fee=fee)


def cost_per_pass(typ, r):
    return r["fee"] / max(r["passes"], 1)


# ------------------------------------------------------------------------------------------------ stage F
def f_job(a):
    typ, f_set, half = a
    S = G["S"]
    _, fk = kwargs(typ, G["slip"], f_set=f_set)
    k0, k1 = G["H"][half]
    net = blown = open_ = alive = 0.0
    n = 0
    for k in range(k0, k1, 5):
        acct = Funded16(S, **fk)
        paid = 0.0
        end = None
        for q in range(k, k1):
            evn, amt = acct.step(S.days[q])
            if evn == "dead":
                end = "abandoned"
                alive += q - k
                break
            paid += amt if amt > 0 else 0.0
            if evn is not None:
                end = evn
                alive += q - k + 1
                break
        if end is None:
            alive += k1 - k
            open_ += 1
        blown += end == "blown"
        net += 0.9 * paid
        n += 1
    return a, dict(accounts=n, net=net / n, blown=100.0 * blown / n, per100=100.0 * net / alive, open=open_)


# ------------------------------------------------------------------------------------------------ stage P
def p_job(a):
    typ, label, e_set, f_set, plac, half, off = a
    S = G["S"]
    ek, fk = kwargs(typ, G["slip"], e_set, f_set, PLACEBOS.get(plac) if plac else None)
    k0, k1 = G["H"][half]
    k0 += off
    ev = R4.sim_pool(S, 5, 10, k0, k1, ek, fk)
    c = PS.CFG[typ]
    size = int(typ[1:-1])
    if c["flat"]:
        cash = T.cash_flows(S, k0, ev, "standard", size, fee_per_buy=c["flat"])
    else:
        cash = T.cash_flows(S, k0, ev, "noact", size)
    a_iso, b_iso = T.iso(S, k0), T.iso(S, k1 - 1)
    fy = {"A": ["2020", "2021"], "B": ["2023", "2024", "2025"]}[half]
    r = T.summarise_run(S, k0, cash, ev, [("h", a_iso, b_iso)], {"h": fy})
    p = r["periods"]["h"]
    out = dict(M=p["M"], W=p["W"], worst12=p["worst12"], D=p["D"], gap=p["gap"], cash_low=float(np.cumsum(cash[:k1 - k0]).min()),
               bought=r["evals"]["bought"], passed=r["evals"]["passed"], funded=r["funded"]["started"],
               blown=sum(kind == "end:blown" for _, kind, _, _ in ev))
    return a, out, ev


# ------------------------------------------------------------------------------------------------ checks
def check_parity(S):
    """Book-only sleeve accounts = the published classes, in every account type: pools (both halves' first start) and
    single evaluations from 40 spread start sessions."""
    for typ in TYPES:
        ek, fk = kwargs(typ, G["slip"])
        ek0 = {k: v for k, v in ek.items() if k != "triggers"}
        fk0 = {k: v for k, v in fk.items() if k != "r7legs"}
        for half in ("A", "B"):
            k0, k1 = G["H"][half]
            mine = R4.sim_pool(S, 5, 10, k0, k1, ek, fk)
            R4.FundedAccount, R4.EvalAccount = A.FundedAccount, A.EvalAccount
            ref = R4.sim_pool(S, 5, 10, k0, k1, ek0, fk0)
            R4.FundedAccount, R4.EvalAccount = Funded16, Eval16
            assert len(mine) == len(ref) and all(x[:3] == y[:3] and abs(x[3] - y[3]) < 1e-6 for x, y in zip(mine, ref)), (typ, half)
        for k in np.linspace(T.first_tradable(S), len(S.days) - 300, 40).astype(int):
            a = run_eval(S, int(k), ek)
            b = A.run_eval(S, int(k), **ek0)
            assert a[0] == b["result"] or (a[0] == "fail" and b["result"] == "fail"), (typ, k, a[0], b)
            assert a[1] == b["days"] or a[0] == "open", (typ, k, a[1], b)
        e7 = dict(ek0, r7trigger="F9")
        for k in np.linspace(T.first_tradable(S), len(S.days) - 300, 40).astype(int):
            a = run_eval(S, int(k), dict(ek, triggers=("on", "od", "F9s")))
            acct = X.Eval7(S, **e7)
            b = None
            for q in range(int(k), len(S.days)):
                r_ = acct.step(S.days[q])
                if r_ is not None:
                    b = ("fail" if r_ == "dead" else r_, q - int(k) + (0 if r_ == "dead" else 1))
                    break
            assert b is None and a[0] == "open" or (a[0], a[1]) == b, (typ, k, a[:2], b)
        print(f"parity ({typ}): book-only pools in both halves and 40 single evaluations identical to the published classes; on+od+F9s evaluations identical to round 7's eval+F9", flush=True)


# ------------------------------------------------------------------------------------------------ main
def pmap(jobs, dd, slip, fn, chunks=2):
    with get_context("fork").Pool(4, initializer=_worker_init, initargs=(dd, slip)) as p:
        return p.map(fn, jobs, chunksize=chunks)


def main(dd, out):
    os.makedirs(out, exist_ok=True)
    D = init(dd, 0.0)
    S = D.S
    check_parity(S)
    # the new legs, for r16_check.py (both slippages)
    legs = {}
    for slip in (0.0, TICK):
        lg = precompute16(D, R7.Inputs(D), slip) if slip else G["legs"]
        legs[str(slip)] = {str(d): dict(F9s=[x[4] for x in v["F9s"]], B1=[[x[2], x[4]] for x in v["B1"]])
                           for d, v in lg.items() if v.get("F9s") or v.get("B1")}
    json.dump(legs, open(os.path.join(out, "legs.json"), "w"))
    lines = [f"data: {dd}", f"halves: A {T.iso(S, G['H']['A'][0])} .. {T.iso(S, G['H']['A'][1] - 1)}, "
             f"B {T.iso(S, G['H']['B'][0])} .. {T.iso(S, G['H']['B'][1] - 1)}"]

    # ---- stage E (0 tick: every set; 1 tick: the book and the picks)
    e_sets = subsets(EVAL_POOL)
    res0 = dict(pmap([(t, e, h) for t in TYPES for e in e_sets for h in ("A", "B")], dd, 0.0, e_job))
    print("stage E (0 tick) done", flush=True)
    picks = {}
    for t in TYPES:
        b = res0[(t, BOOK_E, "A")]
        br = b["passes"] / (b["passes"] + b["fails"])
        ok = [e for e in e_sets if (lambda r: r["passes"] / (r["passes"] + r["fails"]) >= br)(res0[(t, e, "A")])]
        picks.setdefault(t, {})["E"] = max(ok, key=lambda e: (100.0 * res0[(t, e, "A")]["passes"] / res0[(t, e, "A")]["used"], e == BOOK_E))
    res1 = dict(pmap([(t, e, h) for t in TYPES for e in {BOOK_E, picks[t]["E"]} for h in ("A", "B")], dd, TICK, e_job))
    with open(os.path.join(out, "stage_e.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["type", "set", "half", "slip_ticks", "evaluations", "passes", "pass_pct", "passes_per_100_sessions", "cost_per_pass_usd", "book", "pick"])
        for (t, e, h), r in sorted(list(res0.items()) + [((k[0], k[1], k[2] + "|1"), v) for k, v in res1.items()]):
            hh, sl = (h.split("|") + ["0"])[:2]
            nn = r["passes"] + r["fails"]
            w.writerow([t, "+".join(e), hh, sl, nn, r["passes"], round(100.0 * r["passes"] / nn, 2), round(100.0 * r["passes"] / r["used"], 3),
                        round(cost_per_pass(t, r), 2), int(e == BOOK_E), int(e == picks[t]["E"])])

    # ---- stage F
    f_sets = subsets(FUND_POOL)
    rf0 = dict(pmap([(t, f, h) for t in TYPES for f in f_sets for h in ("A", "B")], dd, 0.0, f_job, 4))
    print("stage F (0 tick) done", flush=True)
    for t in TYPES:
        bb = rf0[(t, BOOK_F, "A")]["blown"]
        ok = [f for f in f_sets if rf0[(t, f, "A")]["blown"] <= bb + 2.0]
        picks[t]["F"] = max(ok, key=lambda f: (rf0[(t, f, "A")]["net"], f == BOOK_F))
    rf1 = dict(pmap([(t, f, h) for t in TYPES for f in {BOOK_F, picks[t]["F"]} for h in ("A", "B")], dd, TICK, f_job))
    with open(os.path.join(out, "stage_f.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["type", "set", "half", "slip_ticks", "accounts", "net_per_account_usd", "blown_pct", "net_per_100_sessions_usd", "still_open", "book", "pick"])
        for sl, rr in ((0, rf0), (1, rf1)):
            for (t, f, h), r in sorted(rr.items()):
                w.writerow([t, "+".join(f), h, sl, r["accounts"], round(r["net"]), round(r["blown"], 1), round(r["per100"], 1), int(r["open"]),
                            int(f == BOOK_F), int(f == picks[t]["F"])])
    json.dump({t: {k: list(v) for k, v in p.items()} for t, p in picks.items()}, open(os.path.join(out, "picks.json"), "w"), indent=1)
    lines.append("picks (half A): " + "; ".join(f"{t}: eval {'+'.join(p['E'])}, funded {'+'.join(p['F'])}" for t, p in picks.items()))

    # ---- stage P
    def variants(t):
        pe, pf = picks[t]["E"], picks[t]["F"]
        v = [("book", BOOK_E, BOOK_F), ("eval pick", pe, BOOK_F), ("funded pick", BOOK_E, pf), ("both picks", pe, pf)]
        return v
    jobs0 = [(t, lab, e, f, None, h, o) for t in TYPES for lab, e, f in variants(t) for h in ("A", "B") for o in R4.OFFSETS]
    jobs0 += [(t, "placebo " + pl, BOOK_E, BOOK_F, pl, h, o) for t in TYPES for pl in PLACEBOS for h in ("A", "B") for o in R4.OFFSETS]
    jobs1 = [(t, lab, e, f, None, h, o) for t in TYPES for lab, e, f in variants(t) for h in ("A", "B") for o in R4.OFFSETS]
    p0 = pmap(jobs0, dd, 0.0, p_job)
    p1 = pmap(jobs1, dd, TICK, p_job)
    print("stage P done", flush=True)
    events = {}
    agg = {}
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
        band = {(h, m): max(abs(mean[(t, "placebo " + pl, h, 0)][m] - mean[(t, "book", h, 0)][m]) for pl in PLACEBOS)
                for h in ("A", "B") for m in ("M", "worst12")}
        for lab, e, f in variants(t):
            okv = True
            for h in ("A", "B"):
                b0, x0 = mean[(t, "book", h, 0)], mean[(t, lab, h, 0)]
                b1, x1 = mean[(t, "book", h, 1)], mean[(t, lab, h, 1)]
                ok_h = (x0["M"] - b0["M"] > band[(h, "M")]) and (x1["M"] > b1["M"]) and (x0["worst12"] - b0["worst12"] >= -band[(h, "worst12")])
                okv &= ok_h
                rows.append(dict(type=t, variant=lab, eval_set="+".join(e), funded_set="+".join(f), half=h,
                                 net_year=round(x0["M"]), change=round(x0["M"] - b0["M"]), band=round(band[(h, "M")]),
                                 net_year_1tick=round(x1["M"]), change_1tick=round(x1["M"] - b1["M"]),
                                 worst12=round(x0["worst12"]), change_worst12=round(x0["worst12"] - b0["worst12"]), band_worst12=round(band[(h, "worst12")]),
                                 worst_full_year=round(x0["W"]), deepest_drop=round(x0["D"]), longest_wait_months=round(x0["gap"], 1),
                                 cash_low=round(x0["cash_low"]), evals_bought=round(x0["bought"], 1), passes=round(x0["passed"], 1),
                                 funded=round(x0["funded"], 1), blown=round(x0["blown"], 1)))
            if lab != "book":
                verdict[(t, lab)] = "ADOPT" if okv else "no"
    with open(os.path.join(out, "stage_p.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]) + ["verdict"], lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow(dict(r, verdict=verdict.get((r["type"], r["variant"]), "")))
    for t in TYPES:
        for lab, e, f in variants(t):
            if lab == "book":
                continue
            ra, rb = [r for r in rows if r["type"] == t and r["variant"] == lab]
            lines.append(f"{t} {lab:12s} [{'+'.join(e)} | {'+'.join(f)}]: A {ra['change']:+,} (band {ra['band']:,}, 1 tick {ra['change_1tick']:+,}, "
                         f"worst12 {ra['change_worst12']:+,}); B {rb['change']:+,} (band {rb['band']:,}, 1 tick {rb['change_1tick']:+,}, "
                         f"worst12 {rb['change_worst12']:+,}) -> {verdict[(t, lab)]}")
    open(os.path.join(out, "summary.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
