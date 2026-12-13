#!/usr/bin/env python3
"""Round 48 (PREREG_R48.md): a no-progress exit in the evaluation (part A) and ADR trailing stops on the funded legs
(part B), on the research data to Nov 20 2026.

usage: ONR_OD_K=0.05 python3 -I r48_use.py MNQ_DIR NQ1719_DIR CFD5_DIR OUT_DIR
  MNQ_DIR: your MNQ file to Nov 20 2026; NQ1719_DIR: the NQ futures 2017-19; CFD5_DIR: round 37's 5-minute CFD 2011-16.
Writes OUT_DIR/part_a.csv, part_b.csv and decision.txt. The plan step (a confirmed pick in your plan) is run separately
if anything is confirmed.
"""
import csv
import math
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import be_test as BT  # noqa: E402
import engine as E  # noqa: E402
import r24_orb as R24  # noqa: E402
import r36_r7legs as R36  # noqa: E402
import r7_accounts as X  # noqa: E402
from engine import PV, TK, Win, news_night, sess_cols  # noqa: E402

R7 = X.R7
KW = R36.KW
G = R24.G
TS = {"as now": None}
for _T, _lab in ((990, "10:30"), (1050, "11:30"), (1140, "13:00")):
    for _x in (0.0, 0.10):
        TS[f"drive: out at {_lab} unless {_x:.2f} ADR up"] = ("od", _T, _x)
for _T, _lab in ((360, "00:00"), (600, "04:00")):
    for _x in (0.0, 0.10):
        TS[f"overnight: out at {_lab} unless {_x:.2f} ADR up"] = ("on", _T, _x)
TR = {}
for _a, _d in ((0.25, 0.25), (0.25, 0.5), (0.5, 0.25), (0.5, 0.5), (0.75, 0.25), (0.75, 0.5)):
    TR[f"overnight: trail {_d} ADR once {_a} ADR up"] = ("on", _a, _d)
for _a, _d in ((0.25, 0.25), (0.5, 0.25), (0.5, 0.5)):
    TR[f"IB: no target, trail {_d} ADR once {_a} ADR up"] = ("ib", _a, _d)
PER_B = {"A": ("2019-12-01", "2022-11-30"), "B": ("2022-12-01", "2026-11-20"), "NQ": ("2017-01-01", "2019-06-30"),
         "CFD": ("2011-01-01", "2016-12-31")}
SLIP_LEGS = 0.25                                   # the published legs: one tick a fill


def dint(s):
    return int(np.datetime64(s, "D").astype(np.int64))


# ---------------------------------------------------------------- part A: the no-progress exit
def ts_exit(r, leg, side, E_, sd, td, slip, T, x_pts):
    """engine.bracket_exit on the leg's window, except: at the close of the last bar starting before T (minutes after
    18:00), a trade still open and less than x_pts in its favour exits at the next bar's open."""
    w = r[leg]["w"]
    n = len(w.o)
    t = r["rng"][4]
    e = int(np.searchsorted(t, r[leg]["t"], "left"))
    assert t[e] == r[leg]["t"]
    s = sess_cols(t[e + 1:e + 1 + n])[0]
    jT = int(np.sum(s < T))
    if jT == 0 or jT >= n:
        return E.bracket_exit(w, side, E_, sd, td, slip)
    px, why = E.bracket_exit(Win(w.o[:jT], w.h[:jT], w.l[:jT], w.c[:jT]), side, E_, sd, td, slip)
    if why in ("stop", "target"):
        return px, why
    if (w.c[jT - 1] - E_) * side >= x_pts:
        return E.bracket_exit(Win(w.o[jT:], w.h[jT:], w.l[jT:], w.c[jT:]), side, E_, sd, td, slip)
    return w.o[jT] - side * slip, "no progress"


class TSEval(A.EvalAccount):
    """account.EvalAccount.step (the branch these settings use, line for line) with the no-progress exit on one leg."""

    def __init__(self, S, cand=None, **kw):
        super().__init__(S, **kw)
        assert self.book_mult == 0 and not self.ib_fallback and self.side_override is None and self.thr is None
        assert self.max_days is None and not self.on_long_only and tuple(self.legs) == ("on", "od")
        self.cand = cand

    def _br(self, adr, cushion):
        return A.eval_bracket(adr, cushion, self.best, self.pnl, self.cons, self.span, self.improved, self.comm, self.size,
                              self.risk_k, R=self.R, dll=self.dll)

    def _exit(self, r, leg, side, E_, sd, td, adr):
        if self.cand is not None and self.cand[0] == leg:
            return ts_exit(r, leg, side, E_, sd, td, self.slip, self.cand[1], self.cand[2] * adr)
        return E.bracket_exit(r[leg]["w"], side, E_, sd, td, self.slip)

    def step(self, d):
        S, r = self.S, self.S.S[d]
        if self.d0 is None:
            self.d0 = int(d)
        fl = self.lock if self.peak >= self.R["mll"] + self.lock else self.peak - self.R["mll"]
        cushion = self.pnl - fl
        if cushion < 50.0 * self.m:
            return "dead"
        day, traded = 0.0, False
        adr = r["adr"]
        if not np.isnan(adr):
            side = S.on_side(d)
            if side != 0 and not (self.news and news_night(d)):
                n, sd, td = self._br(adr, cushion)
                E_ = r["on"]["E"] + side * self.slip
                px, _ = self._exit(r, "on", side, E_, sd, td, adr)
                day = (px - E_) * side * n * PV - n * self.comm
                traded = True
            if not traded and not (self.improved and A.is_half(d)):
                side = S.od_side(d, self.od_k)
                if side != 0:
                    n, sd, td = self._br(adr, cushion)
                    E_ = r["od"]["E"] + side * self.slip
                    px, _ = self._exit(r, "od", side, E_, sd, td, adr)
                    day = (px - E_) * side * n * PV - n * self.comm
                    traded = True
        self.trades += traded
        self.pnl += day
        if traded:
            self.best = max(self.best, day)
        if self.pnl <= fl:
            return "fail"
        self.peak = max(self.peak, self.pnl)
        if self.pnl >= max(self.R["target"], self.best / self.pass_cons):
            return "pass"
        return None


def run_one(S, k0, cand):
    acct = TSEval(S, cand=cand, **KW)
    for k in range(k0, len(S.days)):
        res = acct.step(S.days[k])
        if res == "dead":
            return "fail", k - 1, k - k0
        if res is not None:
            return res, k, k - k0 + 1
    return "open", len(S.days) - 1, len(S.days) - k0


def job_a(a):
    """round 36's job, line for line, with this round's evaluation"""
    period, name = a
    S = G[period + "_S"]
    ks_ = R24.period_ks(S, period)
    res = {k: run_one(S, k, TS[name]) for k in ks_}
    if name == "as now":
        for k in ks_:
            r = A.run_eval(S, k, **KW)
            assert (r["result"], r["k_end"]) == res[k][:2], (period, k, r, res[k])
    fin = [v for v in res.values() if v[0] != "open"]
    pas = [v[2] for v in fin if v[0] == "pass"]
    tp = ts = 0
    for off in range(20):
        s = start = ks_[0] + off
        last, p = None, 0
        while s in res and res[s][0] != "open":
            p += res[s][0] == "pass"
            last = res[s][1]
            s = res[s][1] + 1
        if last is not None:
            tp, ts = tp + p, ts + last - start + 1
    return dict(period=period, candidate=name, started=len(fin), passed=len(pas), pass_pct=round(100 * len(pas) / len(fin), 2),
                chain_passes=tp, chain_sessions=ts, throughput=round(100 * tp / ts, 3), sessions_to_pass=float(np.median(pas)))


# ---------------------------------------------------------------- part B: the trailing stop
def trail_exit(o, h, l, c, side, E_, sd0, a_pts, d_pts, td_pts, slip):
    """bar by bar as engine.pyramid's trail: the stop first (an open past it fills at the open), then the target (a tick
    through), then the best price and, once it is a_pts in the trade's favour, the stop at d_pts behind it (never back)."""
    stp = E_ - side * sd0
    best = E_
    for j in range(len(o)):
        if (side == 1 and l[j] <= stp) or (side == -1 and h[j] >= stp):
            op = o[j]
            px = op if (side == 1 and op <= stp) or (side == -1 and op >= stp) else stp
            return px - side * slip, "stop", j
        if np.isfinite(td_pts):
            if (side == 1 and h[j] >= E_ + td_pts + TK) or (side == -1 and l[j] <= E_ - td_pts - TK):
                return E_ + side * td_pts, "target", j
        fav = h[j] if side == 1 else l[j]
        if (fav - best) * side > 0:
            best = fav
        if (best - E_) * side >= a_pts:
            ts = best - side * d_pts
            if (ts - stp) * side > 0:
                stp = ts
    return c[-1] - side * slip, "time", len(o) - 1


def on_trail(S, d, side, slip, a, dd):
    r = S.S[d]
    A_ = r["adr"]
    w = r["on"]["w"]
    E_ = r["on"]["E"] + side * slip
    if len(w.o) == 0:
        return -A.COMM_RT
    px, _, _ = trail_exit(w.o, w.h, w.l, w.c, side, E_, 0.5 * A_, a * A_, dd * A_, np.inf, slip)
    return (px - E_) * side * PV - A.COMM_RT


def ib_trail(S, d, slip, a, dd, only_side, tgt):
    """engine.ib_breakout line for line, the exit by trail_exit (tgt in ADR, inf = no target)"""
    r = S.S[d]
    if "ib" not in r:
        return None
    o, h, l, c, t = r["rng"]
    ib = r["ib"]
    A_ = r["adr"]
    buy, sell = ib["H"] + TK, ib["L"] - TK
    for j in range(ib["arm"] + 1, ib["end"] + 1):
        hu = h[j] >= buy and only_side >= 0
        hd = l[j] <= sell and only_side <= 0
        if hu and hd:
            return None
        if hu or hd:
            side = 1 if hu else -1
            E_ = (max(buy, o[j]) if hu else min(sell, o[j])) + side * slip
            if (side == 1 and E_ - l[j] >= 0.25 * A_) or (side == -1 and h[j] - E_ >= 0.25 * A_):
                return -0.25 * A_ * PV - A.COMM_RT - slip * PV
            sl_ = slice(j + 1, ib["eod"] + 1)
            px, _, _ = trail_exit(o[sl_], h[sl_], l[sl_], c[sl_], side, E_, 0.25 * A_, a * A_, dd * A_,
                                  tgt * A_ if np.isfinite(tgt) else np.inf, slip)
            return (px - E_) * side * PV - A.COMM_RT
    return None


def legs_b(dd, per):
    """per session of the period (round 44's book legs): ADR unit, as-built overnight and IB, and every candidate's"""
    X.init(dd, SLIP_LEGS)
    legs, D = X.G["legs"], X.G["D"]
    S = D.S
    lo, hi = dint(per[0]), dint(per[1])
    rows = []
    for i, d in enumerate(D.days.tolist()):
        if not (lo <= d <= hi) or d not in legs or not np.isfinite(D.adr[i]):
            continue
        lg = legs[d]
        u = D.adr[i] * 2.0
        side = int(D.on_side[i])
        on0 = lg["on"][side] if side != 0 and side in lg["on"] else None
        ib0 = lg["ib"][4] if lg["ib"] is not None else None
        rec = dict(day=d, u=u, on=on0, ib=ib0, cand={})
        if on0 is not None:                             # the trail off equals the published leg
            chk = on_trail(S, d, side, SLIP_LEGS, np.inf, 0.0)
            assert abs(chk - on0) < 1e-9, (d, chk, on0)
        sd = int(D.od_side[i])
        if ib0 is not None:
            chk = ib_trail(S, d, SLIP_LEGS, np.inf, 0.0, sd, 0.5)
            assert chk is not None and abs(chk - ib0) < 1e-9, (d, chk, ib0)
        for name, (leg, a, dd_) in TR.items():
            if leg == "on":
                rec["cand"][name] = on_trail(S, d, side, SLIP_LEGS, a, dd_) if on0 is not None else None
            else:
                rec["cand"][name] = ib_trail(S, d, SLIP_LEGS, a, dd_, sd, np.inf) if ib0 is not None else None
        rows.append(rec)
    return rows, D


# ---------------------------------------------------------------- separately written checks over the raw bars
def raw_window(t, o, h, l, c, i0, i1, t_entry, end_min, tf):
    """bars of the session after the entry bar, through the first bar starting at or after end_min - tf"""
    s = ((t[i0:i1] % 1440) - 1080) % 1440
    idx = [i0 + k for k in range(i1 - i0) if t[i0 + k] > t_entry]
    last = next((i0 + k for k in range(i1 - i0) if s[k] >= end_min - tf), i1 - 1)
    return [i for i in idx if i <= last]


def raw_bracket_ts(bars, t, o, h, l, c, side, E_, sd, td, slip, T, x_pts):
    stop, tgt = E_ - side * sd, E_ + side * (td + TK)
    for k, i in enumerate(bars):
        sm = ((t[i] % 1440) - 1080) % 1440
        if T is not None and sm >= T and k > 0:
            prev = bars[k - 1]
            if ((t[prev] % 1440) - 1080) % 1440 < T and (c[prev] - E_) * side < x_pts:
                return o[i] - side * slip
        lo_hit = l[i] <= stop if side == 1 else h[i] >= stop
        if lo_hit:
            return (o[i] if (side == 1 and o[i] <= stop) or (side == -1 and o[i] >= stop) else stop) - side * slip
        if (side == 1 and h[i] >= tgt) or (side == -1 and l[i] <= tgt):
            return E_ + side * td
    return c[bars[-1]] - side * slip


def raw_trail(bars, o, h, l, c, side, E_, sd0, a_pts, d_pts, slip):
    stop, best = E_ - side * sd0, E_
    for i in bars:
        if (side == 1 and l[i] <= stop) or (side == -1 and h[i] >= stop):
            return (o[i] if (side == 1 and o[i] <= stop) or (side == -1 and o[i] >= stop) else stop) - side * slip
        best = max(best, h[i]) if side == 1 else min(best, l[i])
        if (best - E_) * side >= a_pts:
            stop = max(stop, best - d_pts) if side == 1 else min(stop, best + d_pts)
    return c[bars[-1]] - side * slip


def check_a(D, lines, label):
    """the fresh-bracket evaluation trade of every session, every candidate: ts_exit against the raw-bar loop"""
    S = D.S
    tf = S.tf
    n_chk = 0
    for d in S.days:
        d = int(d)
        r = S.S[d]
        adr = r["adr"]
        if np.isnan(adr):
            continue
        acct = A.EvalAccount(S, **KW)
        n, sd, td = A.eval_bracket(adr, 1000.0, 0.0, 0.0, acct.cons, acct.span, acct.improved, acct.comm, acct.size,
                                   acct.risk_k, R=acct.R)
        side = S.on_side(d)
        leg = None
        if side != 0 and not news_night(d):
            leg = "on"
        elif not A.is_half(d) and S.od_side(d) != 0:
            leg, side = "od", S.od_side(d)
        if leg is None or len(r[leg]["w"].o) == 0:
            continue
        o, h, l, c, t = r["rng"]
        bars = raw_window(t, o, h, l, c, r["i0"], r["i1"], r[leg]["t"], 930 if leg == "on" else 1320, tf)
        assert len(bars) == len(r[leg]["w"].o), (d, leg, len(bars), len(r[leg]["w"].o))
        E_ = r[leg]["E"] + side * KW["slip"]
        for name, cand in TS.items():
            if cand is not None and cand[0] != leg:
                continue
            T, x = (cand[1], cand[2] * adr) if cand is not None else (None, 0.0)
            p1 = ts_exit(r, leg, side, E_, sd, td, KW["slip"], T, x)[0] if cand is not None else \
                E.bracket_exit(r[leg]["w"], side, E_, sd, td, KW["slip"])[0]
            p2 = raw_bracket_ts(bars, t, o, h, l, c, side, E_, sd, td, KW["slip"], T, x)
            assert abs(p1 - p2) < 1e-9, (label, d, name, p1, p2)
            n_chk += 1
    lines.append(f"check ({label}): the evaluation trade's exit with a fresh bracket, written again over the raw bars, "
                 f"equals the main one on {n_chk} session-candidate pairs")


def check_b(D, rows, lines, label):
    S = D.S
    tf = S.tf
    n_chk = 0
    for rec in rows:
        d = rec["day"]
        r = S.S[d]
        A_ = r["adr"]
        o, h, l, c, t = r["rng"]
        i = int(np.flatnonzero(D.days == d)[0])
        side = int(D.on_side[i])
        if rec["on"] is not None and len(r["on"]["w"].o):
            bars = raw_window(t, o, h, l, c, r["i0"], r["i1"], r["on"]["t"], 930, tf)
            E_ = r["on"]["E"] + side * SLIP_LEGS
            for name, (leg, a, dd_) in TR.items():
                if leg != "on":
                    continue
                px = raw_trail(bars, o, h, l, c, side, E_, 0.5 * A_, a * A_, dd_ * A_, SLIP_LEGS)
                v = (px - E_) * side * PV - A.COMM_RT
                assert abs(v - rec["cand"][name]) < 1e-9, (label, d, name, v, rec["cand"][name])
                n_chk += 1
        if rec["ib"] is not None:
            f = E.ib_entry(S, d, int(D.od_side[i]))
            if f is None:
                continue
            s_, E0, j = f
            E_ = E0 + s_ * SLIP_LEGS
            if (s_ == 1 and E_ - l[j] >= 0.25 * A_) or (s_ == -1 and h[j] - E_ >= 0.25 * A_):
                continue                                 # stopped in the fill bar: the published rule, unchanged
            bars = raw_window(t, o, h, l, c, r["i0"], r["i1"], t[j], 1320, tf)
            for name, (leg, a, dd_) in TR.items():
                if leg != "ib":
                    continue
                px = raw_trail(bars, o, h, l, c, s_, E_, 0.25 * A_, a * A_, dd_ * A_, SLIP_LEGS)
                v = (px - E_) * s_ * PV - A.COMM_RT
                assert abs(v - rec["cand"][name]) < 1e-9, (label, d, name, v, rec["cand"][name])
                n_chk += 1
    lines.append(f"check ({label}): the trailing legs written again over the raw bars equal the main ones on {n_chk} "
                 f"trade-candidate pairs; with the trail off they equal the published legs on every session")


# ---------------------------------------------------------------- main
def main(fd, fd_nq, fd_cfd, out):
    assert E.OD_K == 0.05 and A.COMM_RT == 1.0
    os.makedirs(out, exist_ok=True)
    lines = ["Round 48 (PREREG_R48.md)", ""]
    # part A
    for period, dd in (("A", fd), ("NQ", fd_nq)):
        D = R7.load(dd)
        G[period + "_S"], G[period + "_k0"], G[period + "_D"] = D.S, BT.live_mask(D)[1], D
        check_a(D, lines, "MNQ file" if period == "A" else "NQ 2017-19")
    for k in ("S", "k0", "D"):
        G["B_" + k] = G["A_" + k]
    with get_context("fork").Pool(4) as p:
        rows = p.map(job_a, [(per, nm) for per in ("A", "B", "NQ") for nm in TS], chunksize=1)
    with open(os.path.join(out, "part_a.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    by = {(r["period"], r["candidate"]): r for r in rows}
    pr, th = R24.pr, R24.th
    now = {per: by[(per, "as now")] for per in ("A", "B", "NQ")}
    score = lambda r, per: (th(r) / th(now[per])) * (pr(r) / pr(now[per]))  # noqa: E731
    lines.append("check: the evaluation as now through this round's class equals account.run_eval on every start")
    lines.append("")
    lines.append("Part A, the no-progress exit (pass rate / passes per 100 slot sessions (score)):")
    lines += [f"  as now, {per}: {pr(now[per]):.2f}% / {th(now[per]):.3f}" for per in ("A", "B", "NQ")]
    for leg_lab, leg in (("drive", "od"), ("overnight", "on")):
        names = [nm for nm, c in TS.items() if c is not None and c[0] == leg]
        for nm in names:
            a, b, q = (by[(per, nm)] for per in ("A", "B", "NQ"))
            lines.append(f"  {nm}: A {pr(a):.2f}% / {th(a):.3f} ({score(a, 'A'):.3f}); B {pr(b):.2f}% / {th(b):.3f} "
                         f"({score(b, 'B'):.3f}); NQ {pr(q):.2f}% / {th(q):.3f} ({score(q, 'NQ'):.3f})")
        qual = sorted([by[("A", nm)] for nm in names if pr(by[("A", nm)]) >= pr(now["A"]) - 0.5
                       and th(by[("A", nm)]) >= th(now["A"]) and score(by[("A", nm)], "A") >= 1.05],
                      key=lambda r: -score(r, "A"))
        lines.append(f"  {leg_lab}, rule 1 (half A): {len(qual)} qualify")
        if qual:
            best, ok = qual[0], True
            for per in ("B", "NQ"):
                r = by[(per, best["candidate"])]
                c1 = pr(r) >= pr(now[per]) - 0.5 and th(r) >= 0.95 * th(now[per]) and score(r, per) >= 1.05
                ok &= c1
                lines.append(f"  {leg_lab}, rule 2, {per}: {best['candidate']} {pr(r):.2f}% / {th(r):.3f}, score "
                             f"{score(r, per):.3f} -> {'holds' if c1 else 'fails'}")
            lines.append(f"  {leg_lab} pick: {best['candidate']} -> " + ("CONFIRMED (your plan comes next)" if ok else "fails confirmation"))
        else:
            lines.append(f"  {leg_lab}: nothing qualifies on half A")
    # part B
    lines.append("")
    lines.append("Part B, ADR trailing stops on the funded legs (net in ADR units at 1 MNQ; change against the leg as built):")
    res_b, out_rows = {}, []
    for per, dd in (("A", fd), ("B", fd), ("NQ", fd_nq), ("CFD", fd_cfd)):
        rows_b, D = legs_b(dd, PER_B[per])
        check_b(D, rows_b, lines, {"A": "MNQ half A", "B": "MNQ half B", "NQ": "NQ 2017-19", "CFD": "CFD 2011-16"}[per])
        base_on = sum(r_["on"] / r_["u"] for r_ in rows_b if r_["on"] is not None)
        base_ib = sum(r_["ib"] / r_["u"] for r_ in rows_b if r_["ib"] is not None)
        res_b[(per, "overnight as built")] = base_on
        res_b[(per, "IB as built")] = base_ib
        for name, (leg, a, dd_) in TR.items():
            v = sum(r_["cand"][name] / r_["u"] for r_ in rows_b if r_["cand"][name] is not None)
            res_b[(per, name)] = v
            out_rows.append(dict(period=per, candidate=name, net=round(v, 4), as_built=round(base_on if leg == "on" else base_ib, 4),
                                 change=round(v - (base_on if leg == "on" else base_ib), 4),
                                 trades=sum(1 for r_ in rows_b if r_["cand"][name] is not None)))
    with open(os.path.join(out, "part_b.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out_rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out_rows)
    for leg_lab, leg, base in (("overnight", "on", "overnight as built"), ("IB", "ib", "IB as built")):
        lines.append("  " + leg_lab + " as built: " + ", ".join(f"{per} {res_b[(per, base)]:+.2f}" for per in PER_B))
        names = [nm for nm, c in TR.items() if c[0] == leg]
        for nm in names:
            lines.append(f"  {nm}: " + ", ".join(f"{per} {res_b[(per, nm)] - res_b[(per, base)]:+.2f}" for per in PER_B))
        gains = {nm: res_b[("A", nm)] - res_b[("A", base)] for nm in names}
        pick = max(gains, key=gains.get)
        if gains[pick] <= 0:
            lines.append(f"  {leg_lab}: no candidate gains on half A")
            continue
        ok = all(res_b[(per, pick)] - res_b[(per, base)] > 0 for per in ("B", "NQ", "CFD"))
        lines.append(f"  {leg_lab} pick: {pick} (half A {gains[pick]:+.2f}) -> " +
                     ("CONFIRMED (your plan comes next)" if ok else "fails confirmation (" + ", ".join(
                         f"{per} {res_b[(per, pick)] - res_b[(per, base)]:+.2f}" for per in ("B", "NQ", "CFD")) + ")"))
    txt = "\n".join(lines) + "\n"
    open(os.path.join(out, "decision.txt"), "w").write(txt)
    print(txt, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:5])
