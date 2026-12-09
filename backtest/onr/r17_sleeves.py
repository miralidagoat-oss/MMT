#!/usr/bin/env python3
"""Round 17 (PREREG_R17.md): new sleeve components, searched only in sets that hold at least one of them.

usage: ONR_OD_K=0.05 python3 -I r17_sleeves.py FUT_DATA_DIR OUT_DIR
  FUT_DATA_DIR holds NQFUT.npz, NQFUT_V.npz and SPXUSD.npz (the user's MNQ + S&P files, or prep_fresh.py's rebuild)

New components (one fixed setting each; decision on a closed bar, market entry at the next bar's open, out at the
15:55 bar's open, stop at the level or the gapped open):
  SMT  NQ makes a new RTH high on a bar closing 10:05-15:00 while ES does not -> short (new low / ES not -> long);
       the day's first signal; stop 0.10 ADR beyond NQ's new extreme
  PDL  a close beyond the prior RTH session's high (long) / low (short), bars closing 09:35-15:00, one trade per side,
       two a day, never two at once; stop 0.25 ADR; not on the sessions dated 3 and 2 days before a quarterly expiry Friday
  MID  the high / low of the bars 11:30-13:25; the first close beyond it on bars closing 13:35-15:00; stop at its midpoint
  x2   (evaluations) after the overnight trade, the day's first RTH trigger too, sized on the account as it then stands
Stages E, F, P, the picks and the adopt rule are round 16's (r16_sleeves.py), on round 17's sets.
Writes: legs.json, components.csv, stage_e.csv, stage_f.csv, picks.json, stage_p.csv, pool_events.json.gz, summary.txt
"""
import csv
import datetime as dt
import gzip
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import account as A  # noqa: E402
import engine as EN  # noqa: E402
import plan_search as PS  # noqa: E402
import r16_sleeves as B  # noqa: E402
import research4 as R4  # noqa: E402
import research7 as R7  # noqa: E402
import topstep_sim as T  # noqa: E402
from account import COMM_RT, eval_bracket, is_half  # noqa: E402
from engine import PV, bracket_exit, news_night  # noqa: E402

TICK, TYPES, G = B.TICK, B.TYPES, B.G
NEW = ("SMT", "PDL", "MID")
EVAL_POOL = ("on", "od", "F9s", "B1", "F3") + NEW
FUND_POOL = ("on", "pyr", "ib", "F1", "F3", "F9s", "B1") + NEW
BOOK_E, BOOK_F = B.BOOK_E, B.BOOK_F
TIE = dict(B.TIE, SMT=5, PDL=6, MID=7)
RTH_TRIG = ("od", "F9s", "B1", "F3") + NEW


def eval_sets():
    base = B.subsets(EVAL_POOL)
    out = [s for s in base if any(x in NEW for x in s)]
    out += [s + ("x2",) for s in base if "on" in s and any(x in RTH_TRIG for x in s)]
    return out


def fund_sets():
    return [s for s in B.subsets(FUND_POOL) if any(x in NEW for x in s)]


# ------------------------------------------------------------------------------------------------ ES on NQ's grid
def es_grid(dd, D):
    z = np.load(os.path.join(dd, "SPXUSD.npz"))
    t, h, l = z["t"].astype(np.int64), z["h"], z["l"]
    s, day = EN.sess_cols(t)
    assert np.all(s % 5 == 0)
    k = np.searchsorted(D.days, day)
    ok = (k < D.n) & (D.days[np.minimum(k, D.n - 1)] == day) & (s // 5 < R7.NS)
    EH, EL = np.full((D.n, R7.NS), np.nan), np.full((D.n, R7.NS), np.nan)
    EH[k[ok], s[ok] // 5] = h[ok]
    EL[k[ok], s[ok] // 5] = l[ok]
    return EH, EL


def no_pdl_days(D):
    """Sessions dated 3 and 2 days before a March / June / September / December third Friday."""
    out = set()
    for y in range(2005, 2030):
        for m in (3, 6, 9, 12):
            tf = R7.third_friday(y, m)
            out |= {(tf - dt.timedelta(days=3)).isoformat(), (tf - dt.timedelta(days=2)).isoformat()}
    return out


# ------------------------------------------------------------------------------------------------ the new legs
def _entry(O, i, j):
    return next((q for q in range(j + 1, 253) if not np.isnan(O[i, q])), None)


def smt_signal(D, EH, EL, i):
    """(decision slot, side, NQ extreme) of the day's first SMT signal, or None."""
    H, L = D.H, D.L
    nh = nl = eh = el = np.nan
    for j in range(186, 252):
        if np.isnan(H[i, j]):
            continue
        sig = []
        if j >= 192 and np.isfinite(EH[i, j]) and np.isfinite(nh) and np.isfinite(eh):
            if H[i, j] > nh and not EH[i, j] > eh:
                sig.append((-1, H[i, j]))
            if L[i, j] < nl and not EL[i, j] < el:
                sig.append((1, L[i, j]))
        nh, nl = np.fmax(nh, H[i, j]), np.fmin(nl, L[i, j])
        if np.isfinite(EH[i, j]):
            eh, el = np.fmax(eh, EH[i, j]), np.fmin(el, EL[i, j])
        if len(sig) == 1:
            return j, sig[0][0], sig[0][1]
        # an outside bar diverging both ways gives no signal
    return None


def smt_trade(D, i, sg, slip):
    O, H, L, C = D.O, D.H, D.L, D.C
    j, side, x = sg
    e = _entry(O, i, j)
    if e is None:
        return None
    stop = x - side * 0.10 * D.adr[i]
    E0 = O[i, e] + side * slip
    ex, why, jj = R7._manage(O, H, L, C, i, side, E0, stop, np.nan, e, 263, 0, 0)
    return j, side, e, E0, stop, ex - side * slip, int(why), int(jj)


def pdl_breaks(D, i, prev):
    """[(slot, side)] of every close beyond the prior RTH high / low, in time order (both sides)."""
    C = D.C
    U, Dn = D.rh[prev], D.rl[prev]
    out = []
    for j in range(186, 252):
        if np.isnan(C[i, j]):
            continue
        if C[i, j] > U:
            out.append((j, 1))
        elif C[i, j] < Dn:
            out.append((j, -1))
    return out


def pdl_trades(D, i, prev, slip):
    O, H, L, C = D.O, D.H, D.L, D.C
    A_ = D.adr[i]
    out, used, busy = [], set(), -1
    for j, side in pdl_breaks(D, i, prev):
        if side in used:
            continue
        used.add(side)
        if len(out) >= 2 or busy > j:
            continue
        e = _entry(O, i, j)
        if e is None:
            continue
        E0 = O[i, e] + side * slip
        stop = E0 - side * 0.25 * A_
        ex, why, jj = R7._manage(O, H, L, C, i, side, E0, stop, np.nan, e, 263, 0, 0)
        out.append((j, side, e, E0, stop, ex - side * slip, int(why), int(jj)))
        busy = jj
    return out


def mid_signal(D, i):
    H, L, C = D.H, D.L, D.C
    hh, ll = H[i, 210:234], L[i, 210:234]
    if not np.isfinite(hh).any():
        return None
    U, Dn = np.nanmax(hh), np.nanmin(ll)
    for j in range(234, 252):
        if np.isnan(C[i, j]):
            continue
        if C[i, j] > U:
            return j, 1, 0.5 * (U + Dn)
        if C[i, j] < Dn:
            return j, -1, 0.5 * (U + Dn)
    return None


def mid_trade(D, i, sg, slip):
    O, H, L, C = D.O, D.H, D.L, D.C
    j, side, mid = sg
    e = _entry(O, i, j)
    if e is None:
        return None
    E0 = O[i, e] + side * slip
    ex, why, jj = R7._manage(O, H, L, C, i, side, E0, mid, np.nan, e, 263, 0, 0)
    return j, side, e, E0, mid, ex - side * slip, int(why), int(jj)


def _item(nm, tr):
    j, s, e, E, stop, ex, why, jj = tr
    return (j + 0.9, nm, s, abs(E - stop) * PV, (ex - E) * s * PV - COMM_RT, jj + 0.5 if why == 1 else 263.0)


def precompute17(D, P, slip, EH, EL):
    legs = B.precompute16(D, P, slip)
    O = D.O
    skip = no_pdl_days(D)
    prev, last = {}, -1
    for i in range(D.n):
        prev[i] = last
        if D.has_rth[i]:
            last = i
    for i, d in enumerate(D.days):
        rec = legs.get(int(d))
        if rec is None:
            continue
        rec.update(SMT=[], PDL=[], MID=[], ev_SMT=None, ev_PDL=None, ev_MID=None)
        if np.isnan(D.adr[i]):
            continue
        sg = smt_signal(D, EH, EL, i)
        if sg is not None:
            tr = smt_trade(D, i, sg, slip)
            if tr is not None:
                rec["SMT"] = [_item("SMT", tr)]
                rec["ev_SMT"] = (sg[0] + 0.9, sg[1], O[i, tr[2]], tr[2], 0)
        p = prev[i]
        if p >= 0 and D.iso[i] not in skip:
            rec["PDL"] = [_item("PDL", tr) for tr in pdl_trades(D, i, p, slip)]
            br = pdl_breaks(D, i, p)
            if br:
                j, s = br[0]
                e = _entry(O, i, j)
                if e is not None:
                    rec["ev_PDL"] = (j + 0.9, s, O[i, e], e, 0)
        sg = mid_signal(D, i)
        if sg is not None:
            tr = mid_trade(D, i, sg, slip)
            if tr is not None:
                rec["MID"] = [_item("MID", tr)]
                rec["ev_MID"] = (sg[0] + 0.9, sg[1], O[i, tr[2]], tr[2], 0)
    return legs


# ------------------------------------------------------------------------------------------------ the accounts
class Funded17(B.Funded16):
    EXTRA = ("F1", "F3", "F9s", "B1") + NEW


class Eval17(B.Eval16):
    """Round 16's evaluation with the new triggers and x2 (the overnight trade, then the day's first RTH trigger)."""

    def _trade(self, d, nm, side, adr, cushion, best, pnl):
        r, lg = self.S.S[d], G["legs"].get(int(d))
        n, sd, td = eval_bracket(adr, cushion, best, pnl, self.cons, self.span, self.improved,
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
        return (px - E) * side * n * PV - n * self.comm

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
            on, rth = None, []
            if "on" in self.triggers:
                side = S.on_side(d) if self.thr is None else S.on_side(d, self.thr)
                if side != 0 and not (self.news and news_night(d)):
                    on = side
            if not half:
                if "od" in self.triggers:
                    side = S.od_side(d, self.od_k)
                    if side != 0:
                        rth.append((186.9, TIE["od"], "od", side))
                if lg is not None:
                    if "F9s" in self.triggers and lg["ev_F9"] is not None:
                        rth.append((186.9, TIE["F9s"], "F9s", 1))
                    for nm in ("B1", "F3") + NEW:
                        e = lg.get("ev_" + nm)
                        if nm in self.triggers and e is not None:
                            rth.append((e[0], TIE[nm], nm, e[1]))
            first = min(rth) if rth else None
            if on is not None:
                day = self._trade(d, "on", on, adr, cushion, self.best, self.pnl)
                traded = True
                if "x2" in self.triggers and first is not None:
                    pnl, best = self.pnl + day, max(self.best, day)
                    if pnl > fl and pnl - fl >= 50.0 * self.m and pnl < max(self.R["target"], best / self.pass_cons):
                        day += self._trade(d, first[2], first[3], adr, pnl - fl, best, pnl)
            elif first is not None:
                day = self._trade(d, first[2], first[3], adr, cushion, self.best, self.pnl)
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


# ------------------------------------------------------------------------------------------------ settings
def init(dd, slip):
    D = R7.load(dd)
    P = R7.Inputs(D)
    EH, EL = es_grid(dd, D)
    G["D"], G["slip"], G["ES"] = D, slip, (EH, EL)
    G["legs"] = precompute17(D, P, slip, EH, EL)
    R4.FundedAccount, R4.EvalAccount = Funded17, Eval17
    B.Funded16, B.Eval16 = Funded17, Eval17   # r16's jobs (run_eval, f_job, p_job) build round 17's accounts
    G["S"] = D.S
    G["H"] = B.halves(D.S)
    return D


def _worker_init(dd, slip):
    if G.get("slip") != slip:
        init(dd, slip)


def pmap(jobs, dd, slip, fn, chunks=2):
    from multiprocessing import get_context
    with get_context("fork").Pool(4, initializer=_worker_init, initargs=(dd, slip)) as p:
        return p.map(fn, jobs, chunksize=chunks)


# ------------------------------------------------------------------------------------------------ checks
def check_parity(D, Eval16, Funded16):
    """Round 17's accounts on round 16's sets = round 16's accounts (pools: book sets, both halves' first start, every type;
    evaluations: every round 16 evaluation set from 12 spread starts, every type, daily $ identical)."""
    S = D.S
    for typ in TYPES:
        ek, fk = B.kwargs(typ, G["slip"])
        for half in ("A", "B"):
            k0, k1 = G["H"][half]
            mine = R4.sim_pool(S, 5, 10, k0, k1, ek, fk)
            R4.FundedAccount, R4.EvalAccount = A.FundedAccount, A.EvalAccount
            ref = R4.sim_pool(S, 5, 10, k0, k1, {k: v for k, v in ek.items() if k != "triggers"},
                              {k: v for k, v in fk.items() if k != "r7legs"})
            R4.FundedAccount, R4.EvalAccount = Funded17, Eval17
            assert len(mine) == len(ref) and all(x[:3] == y[:3] and abs(x[3] - y[3]) < 1e-6 for x, y in zip(mine, ref)), (typ, half)
        ks = np.linspace(T.first_tradable(S), len(S.days) - 300, 12).astype(int)
        for e_set in B.subsets(B.EVAL_POOL):
            e = dict(ek, triggers=e_set)
            for k in ks:
                a, b = Eval17(S, **e), Eval16(S, **e)
                for q in range(int(k), len(S.days)):
                    ra, rb = a.step(S.days[q]), b.step(S.days[q])
                    assert ra == rb and a.daily == b.daily, (typ, e_set, k, q)
                    if ra is not None:
                        break
        for f_set in B.subsets(B.FUND_POOL)[::9]:
            f = dict(fk, r7legs=f_set)
            a, b = Funded17(S, **f), Funded16(S, **f)
            for q in range(int(ks[0]), len(S.days)):
                ra, rb = a.step(S.days[q]), b.step(S.days[q])
                assert ra == rb and a.pnl == b.pnl, (typ, f_set, q)
                if ra[0] is not None:
                    break
        print(f"parity ({typ}): book pools = published classes; every round 16 evaluation set and 15 funded sets = round 16's accounts", flush=True)


# ------------------------------------------------------------------------------------------------ per-component stats
def components(D, out):
    lg = G["legs"]
    kb = int(np.searchsorted(D.days, np.datetime64(B.SPLIT_DAY).astype(int)))
    rows = []
    book, comp = {}, {nm: {} for nm in NEW}
    for i, d in enumerate(D.days):
        rec = lg.get(int(d))
        if rec is None or np.isnan(D.adr[i]):
            continue
        side = D.S.on_side(int(d))
        b = rec["on"][side] if side != 0 else 0.0
        b += sum(x[4] for x in (rec["pyr"], rec["ib"]) if x is not None and not is_half(int(d)))
        book[i] = b
        for nm in NEW:
            comp[nm][i] = sum(x[4] for x in rec[nm]) if not is_half(int(d)) else 0.0
    for nm in NEW:
        for h, sel in (("A", lambda i: i < kb), ("B", lambda i: i >= kb)):
            tr = [x[4] for i, d in enumerate(D.days) if sel(i) and int(d) in lg and lg[int(d)].get(nm) and not is_half(int(d))
                  for x in lg[int(d)][nm]]
            ii = [i for i in book if sel(i)]
            a, b = np.array([comp[nm][i] for i in ii]), np.array([book[i] for i in ii])
            rows.append(dict(component=nm, half=h, trades=len(tr), win_pct=round(100.0 * np.mean(np.array(tr) > 0), 1),
                             usd_per_trade=round(float(np.mean(tr)), 2), usd_total=round(float(np.sum(tr))),
                             corr_with_book_daily=round(float(np.corrcoef(a, b)[0, 1]), 3)))
    with open(os.path.join(out, "components.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return rows


# ------------------------------------------------------------------------------------------------ main
def main(dd, out):
    os.makedirs(out, exist_ok=True)
    Eval16, Funded16 = B.Eval16, B.Funded16
    D = init(dd, 0.0)
    S = D.S
    check_parity(D, Eval16, Funded16)
    legs = {}
    for slip in (0.0, TICK):
        lg = precompute17(D, R7.Inputs(D), slip, *G["ES"]) if slip else G["legs"]
        legs[str(slip)] = {str(d): {nm: [[x[2], x[4]] for x in v[nm]] for nm in NEW if v.get(nm)}
                           for d, v in lg.items() if any(v.get(nm) for nm in NEW)}
    json.dump(legs, open(os.path.join(out, "legs.json"), "w"))
    comp = components(D, out)
    lines = [f"data: {dd}", f"halves: A {T.iso(S, G['H']['A'][0])} .. {T.iso(S, G['H']['A'][1] - 1)}, "
             f"B {T.iso(S, G['H']['B'][0])} .. {T.iso(S, G['H']['B'][1] - 1)}"]
    lines += [f"component {r['component']} half {r['half']}: {r['trades']} trades, {r['win_pct']}% win, ${r['usd_per_trade']} a trade "
              f"per contract (0 tick), correlation with the book's daily $ {r['corr_with_book_daily']}" for r in comp]
    print("\n".join(lines), flush=True)

    # ---- stage E
    e_sets = [BOOK_E] + eval_sets()
    res0 = dict(pmap([(t, e, h) for t in TYPES for e in e_sets for h in ("A", "B")], dd, 0.0, B.e_job, 4))
    print("stage E (0 tick) done", flush=True)
    picks = {}
    for t in TYPES:
        b = res0[(t, BOOK_E, "A")]
        br = b["passes"] / (b["passes"] + b["fails"])
        ok = [e for e in e_sets if (lambda r: r["passes"] / (r["passes"] + r["fails"]) >= br)(res0[(t, e, "A")])]
        picks.setdefault(t, {})["E"] = max(ok, key=lambda e: (100.0 * res0[(t, e, "A")]["passes"] / res0[(t, e, "A")]["used"], e == BOOK_E))
    res1 = dict(pmap([(t, e, h) for t in TYPES for e in {BOOK_E, picks[t]["E"]} for h in ("A", "B")], dd, TICK, B.e_job))
    with open(os.path.join(out, "stage_e.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["type", "set", "half", "slip_ticks", "evaluations", "passes", "pass_pct", "passes_per_100_sessions", "cost_per_pass_usd", "book", "pick"])
        for (t, e, h), r in sorted(list(res0.items()) + [((k[0], k[1], k[2] + "|1"), v) for k, v in res1.items()]):
            hh, sl = (h.split("|") + ["0"])[:2]
            nn = r["passes"] + r["fails"]
            w.writerow([t, "+".join(e), hh, sl, nn, r["passes"], round(100.0 * r["passes"] / nn, 2), round(100.0 * r["passes"] / r["used"], 3),
                        round(B.cost_per_pass(t, r), 2), int(e == BOOK_E), int(e == picks[t]["E"])])

    # ---- stage F
    f_sets = [BOOK_F] + fund_sets()
    rf0 = dict(pmap([(t, f, h) for t in TYPES for f in f_sets for h in ("A", "B")], dd, 0.0, B.f_job, 4))
    print("stage F (0 tick) done", flush=True)
    for t in TYPES:
        bb = rf0[(t, BOOK_F, "A")]["blown"]
        ok = [f for f in f_sets if rf0[(t, f, "A")]["blown"] <= bb + 2.0]
        picks[t]["F"] = max(ok, key=lambda f: (rf0[(t, f, "A")]["net"], f == BOOK_F))
    rf1 = dict(pmap([(t, f, h) for t in TYPES for f in {BOOK_F, picks[t]["F"]} for h in ("A", "B")], dd, TICK, B.f_job))
    with open(os.path.join(out, "stage_f.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["type", "set", "half", "slip_ticks", "accounts", "net_per_account_usd", "blown_pct", "net_per_100_sessions_usd", "still_open", "book", "pick"])
        for sl, rr in ((0, rf0), (1, rf1)):
            for (t, f, h), r in sorted(rr.items()):
                w.writerow([t, "+".join(f), h, sl, r["accounts"], round(r["net"]), round(r["blown"], 1), round(r["per100"], 1), int(r["open"]),
                            int(f == BOOK_F), int(f == picks[t]["F"])])
    json.dump({t: {k: list(v) for k, v in p.items()} for t, p in picks.items()}, open(os.path.join(out, "picks.json"), "w"), indent=1)
    lines.append("picks (half A): " + "; ".join(f"{t}: eval {'+'.join(p['E'])}, funded {'+'.join(p['F'])}" for t, p in picks.items()))
    print(lines[-1], flush=True)

    # ---- stage P (round 16's, unchanged)
    def variants(t):
        pe, pf = picks[t]["E"], picks[t]["F"]
        return [("book", BOOK_E, BOOK_F), ("eval pick", pe, BOOK_F), ("funded pick", BOOK_E, pf), ("both picks", pe, pf)]
    jobs0 = [(t, lab, e, f, None, h, o) for t in TYPES for lab, e, f in variants(t) for h in ("A", "B") for o in R4.OFFSETS]
    jobs0 += [(t, "placebo " + pl, BOOK_E, BOOK_F, pl, h, o) for t in TYPES for pl in B.PLACEBOS for h in ("A", "B") for o in R4.OFFSETS]
    jobs1 = [(t, lab, e, f, None, h, o) for t in TYPES for lab, e, f in variants(t) for h in ("A", "B") for o in R4.OFFSETS]
    p0 = pmap(jobs0, dd, 0.0, B.p_job)
    p1 = pmap(jobs1, dd, TICK, B.p_job)
    print("stage P done", flush=True)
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
