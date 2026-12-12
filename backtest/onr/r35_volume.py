#!/usr/bin/env python3
"""Round 35 (PREREG_R35.md): volume. The overnight trade only after heavy days; heavy or light drives only; fading
heavy drives.

usage: ONR_OD_K=0.05 python3 -I r35_volume.py MNQ_DIR NQ1719_DIR OUT_DIR

Heavy day: the RTH session's volume per RTH bar >= the mean of that figure over the 20 earlier sessions with RTH bars.
Heavy drive: the 09:30 bar's volume >= the mean of that bar's volume over the 20 earlier sessions that have it.
No measure (fewer than 20 earlier sessions): the trade is taken as now.
"""
import csv
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import be_test as BT  # noqa: E402
import engine as E  # noqa: E402
import r24_orb as R24  # noqa: E402
import r7_accounts as X  # noqa: E402
import research4 as R4  # noqa: E402

R7 = X.R7
KW = dict(R4.E_KW, size=25, slip=R24.SLIP)
MODES = ["as now", "V1 overnight after heavy days only", "V2 heavy drives only", "V3 light drives only",
         "V4 V1 and V3 together", "V5 fade heavy drives"]
LOOK = 20
G = R24.G


def volume_flags(D):
    """heavy_day[i] and heavy_drive[i] as 1 / 0, or -1 when there is no measure (fewer than LOOK earlier sessions)."""
    rth = np.isfinite(D.O[:, R7.RTH0:R7.RTH1])
    nb = rth.sum(axis=1)
    vsum = np.where(rth, D.V[:, R7.RTH0:R7.RTH1], 0.0).sum(axis=1)
    per_bar = np.where(nb > 0, vsum / np.maximum(nb, 1), np.nan)
    v930 = np.where(np.isfinite(D.O[:, R7.RTH0]), D.V[:, R7.RTH0], np.nan)
    out = []
    for x in (per_bar, v930):
        f = np.full(D.n, -1, np.int64)
        seen = []
        for i in range(D.n):
            if np.isfinite(x[i]):
                if len(seen) >= LOOK:
                    f[i] = int(x[i] >= np.mean(seen[-LOOK:]))
                seen.append(x[i])
        out.append(f)
    prev = np.full(D.n, -1, np.int64)        # the last earlier session with RTH bars (the day the overnight follows)
    last = -1
    for i in range(D.n):
        prev[i] = last
        if nb[i] > 0:
            last = i
    return out[0], out[1], prev


class VolEval(A.EvalAccount):
    """account.EvalAccount.step (non-book branch, line for line) with the volume rules."""

    def __init__(self, S, mode="as now", idx=None, flags=None, **kw):
        super().__init__(S, **kw)
        self.mode, self.idx = mode, idx
        self.hday, self.hdrv, self.prev = flags if flags is not None else (None, None, None)

    def _br(self, adr, cushion):
        return A.eval_bracket(adr, cushion, self.best, self.pnl, self.cons, self.span, self.improved, self.comm, self.size,
                              self.risk_k, R=self.R, dll=self.dll)

    def step(self, d):
        S, r = self.S, self.S.S[d]
        fl = self.lock if self.peak >= self.R["mll"] + self.lock else self.peak - self.R["mll"]
        cushion = self.pnl - fl
        if cushion < 50.0 * self.m:
            return "dead"
        day, traded, adr = 0.0, False, r["adr"]
        mo = self.mode[:2]
        i = self.idx[int(d)] if self.idx is not None else None
        if not np.isnan(adr):
            side = S.on_side(d)
            if side != 0 and mo in ("V1", "V4"):
                p = self.prev[i]
                if p >= 0 and self.hday[p] == 0:          # the day before was light: no overnight trade
                    side = 0
            if side != 0 and not (self.news and A.news_night(d)):
                n, sd, td = self._br(adr, cushion)
                Ev = r["on"]["E"] + side * self.slip
                px, _ = A.bracket_exit(r["on"]["w"], side, Ev, sd, td, self.slip)
                if G.get("log") is not None:
                    G["log"].append(("on", int(d), side, Ev, sd, td, px, n))
                day, traded = (px - Ev) * side * n * A.PV - n * self.comm, True
            if not traded and not (self.improved and A.is_half(d)):
                side = S.od_side(d, self.od_k)
                if side != 0 and mo != "as":
                    h = self.hdrv[i]
                    if mo == "V2" and h == 0:
                        side = 0
                    elif mo in ("V3", "V4") and h == 1:
                        side = 0
                    elif mo == "V5" and h == 1:
                        side = -side
                if side != 0:
                    n, sd, td = self._br(adr, cushion)
                    Ev = r["od"]["E"] + side * self.slip
                    px, _ = A.bracket_exit(r["od"]["w"], side, Ev, sd, td, self.slip)
                    if G.get("log") is not None:
                        G["log"].append(("od", int(d), side, Ev, sd, td, px, n))
                    day, traded = (px - Ev) * side * n * A.PV - n * self.comm, True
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


def run_one(S, idx, flags, k0, mode):
    acct = VolEval(S, mode=mode, idx=idx, flags=flags, **KW)
    for k in range(k0, len(S.days)):
        res = acct.step(S.days[k])
        if res == "dead":
            return "fail", k - 1, k - k0
        if res is not None:
            return res, k, k - k0 + 1
    return "open", len(S.days) - 1, len(S.days) - k0


def job(a):
    period, mode = a
    S, idx, flags = G[period + "_S"], G[period + "_idx"], G[period + "_flags"]
    ks_ = R24.period_ks(S, period)
    res = {k: run_one(S, idx, flags, k, mode) for k in ks_}
    if mode == "as now":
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
    return dict(period=period, candidate=mode, started=len(fin), passed=len(pas), pass_pct=round(100 * len(pas) / len(fin), 2),
                chain_passes=tp, chain_sessions=ts, throughput=round(100 * tp / ts, 3), sessions_to_pass=float(np.median(pas)))


def raw_flags(dd, days):
    """The volume measures again, written separately from the raw volume file (bar start = minutes since 1970 on New
    York's wall clock): a bar from 18:00 on belongs to the next calendar day's session; RTH = bars starting 09:30-15:55."""
    z = np.load(os.path.join(dd, "NQFUT_V.npz"))
    t, v = z["t"].astype(np.int64), z["v"].astype(float)
    mod = t % 1440
    sess = t // 1440 + (mod >= 1080)
    rows = {}
    for s_, m_, v_ in zip(sess.tolist(), mod.tolist(), v.tolist()):
        if 570 <= m_ < 960:
            a = rows.setdefault(s_, [0.0, 0, None])
            a[0] += v_
            a[1] += 1
            if m_ == 570:
                a[2] = v_
    hday, hdrv, prev = {}, {}, {}
    hist_d, hist_o, last = [], [], None
    for s_ in days:
        prev[s_] = last
        a = rows.get(s_)
        if a is not None:
            pb = a[0] / a[1]
            hday[s_] = (1 if pb >= sum(hist_d[-LOOK:]) / LOOK else 0) if len(hist_d) >= LOOK else -1
            hist_d.append(pb)
            last = s_
            if a[2] is not None:
                hdrv[s_] = (1 if a[2] >= sum(hist_o[-LOOK:]) / LOOK else 0) if len(hist_o) >= LOOK else -1
                hist_o.append(a[2])
    return hday, hdrv, prev


def check_flags(D, dd, flags):
    hday, hdrv, prev = raw_flags(dd, [int(d) for d in D.days])
    n = 0
    for i, d in enumerate(D.days.tolist()):
        p = prev[d]
        assert (flags[2][i] == -1) == (p is None) and (p is None or int(D.days[flags[2][i]]) == p), (d, p)
        if d in hday:
            assert flags[0][i] == hday[d], (d, flags[0][i], hday[d])
        else:
            assert flags[0][i] == -1
        if d in hdrv:
            assert flags[1][i] == hdrv[d], (d, flags[1][i], hdrv[d])
        else:
            assert flags[1][i] == -1
        n += 1
    return n


def raw_check(fd, mode):
    import mae_test as M
    M.init(fd)
    S, D = M.G["S"], M.G["D"]
    idx = {int(d): i for i, d in enumerate(D.days)}
    flags = volume_flags(D)
    hday, hdrv, prev = raw_flags(fd, [int(d) for d in D.days])
    A.bracket_exit = M.G["orig_bx"]
    G["log"] = []
    k0 = BT.live_mask(D)[1]
    days = [str(np.datetime64(int(d), "D")) for d in S.days]
    slip, n_tr, n_ev = R24.SLIP, 0, 0
    mo = mode[:2]
    for k in [k for k in range(k0, len(S.days)) if days[k] >= R24.SPLIT]:
        del G["log"][:]
        res, k_end, _ = run_one(S, idx, flags, k, mode)
        day_pnl, traded = {}, set()
        pos = {int(d): j for j, d in enumerate(S.days[k:])}
        for rec in G["log"]:
            leg, d, side, Ev, sd, td, px, n = rec[:8]
            # the side again from the raw volume measures
            if leg == "on" and mo in ("V1", "V4"):
                assert prev[d] is None or hday.get(prev[d], -1) != 0, (d, "overnight after a light day")
            if leg == "od":
                s0 = S.od_side(d, KW.get("od_k"))
                h = hdrv.get(d, -1)
                assert s0 != 0 and side == (-s0 if (mo == "V5" and h == 1) else s0), (d, side, s0, h)
                assert not (mo == "V2" and h == 0) and not (mo in ("V3", "V4") and h == 1), (d, h)
            rr = M.ref_eval_exit(d, leg, side, sd, td, slip)
            assert abs(rr[0] - Ev) < 1e-9 and abs(rr[1] - px) < 1e-9, (days[k], leg, rr, Ev, px)
            day_pnl[pos[d]] = (rr[1] - Ev) * side * n * A.PV - n * A.COMM_RT
            traded.add(pos[d])
            n_tr += 1
        got = R24.by_hand(A.RULES[25], 100.0, 0.4, None, 1.0, day_pnl, traded, [int(d) for d in S.days[k:]])
        assert got == (res, k_end - k), (days[k], got, res, k_end - k)
        n_ev += 1
    G["log"] = None
    return (f"raw bars: {n_tr} trades of {mode} in the {n_ev} evaluations started in half B agree on the raw bars and the "
            f"raw volume; all {n_ev} results re-derived with Lucid's rules written out separately agree")


def main(fd, fd_nq, out):
    assert E.OD_K == 0.05
    os.makedirs(out, exist_ok=True)
    lines = []
    for period, dd in (("A", fd), ("NQ", fd_nq)):
        D = R7.load(dd)
        G[period + "_S"], G[period + "_k0"] = D.S, BT.live_mask(D)[1]
        G[period + "_idx"] = {int(d): i for i, d in enumerate(D.days)}
        G[period + "_flags"] = volume_flags(D)
        nchk = check_flags(D, dd, G[period + "_flags"])
        f0, f1 = G[period + "_flags"][:2]
        lines.append(f"check ({'MNQ file' if period == 'A' else 'NQ 2017-19'}): the volume measures of all {nchk} sessions "
                     f"recomputed from the raw volume file agree; heavy days {np.mean(f0[f0 >= 0]):.3f}, heavy drives "
                     f"{np.mean(f1[f1 >= 0]):.3f} of sessions with a measure")
    for k in ("S", "k0", "idx", "flags"):
        G["B_" + k] = G["A_" + k]
    with get_context("fork").Pool(4) as p:
        rows = p.map(job, [(per, mo) for per in ("A", "B", "NQ") for mo in MODES], chunksize=1)
    with open(os.path.join(out, "candidates.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    by = {(r["period"], r["candidate"]): r for r in rows}
    pr, th = R24.pr, R24.th
    now = {per: by[(per, "as now")] for per in ("A", "B", "NQ")}
    score = lambda r, per: (th(r) / th(now[per])) * (pr(r) / pr(now[per]))  # noqa: E731
    lines.append("check: as now through the class equals account.run_eval on every start")
    lines += [f"as now, {per}: {pr(now[per]):.2f}% / {th(now[per]):.3f}" for per in ("A", "B", "NQ")]
    names = [m for m in MODES if m != "as now"]
    for mo in names:
        a, b, qq = (by[(per, mo)] for per in ("A", "B", "NQ"))
        lines.append(f"  {mo}: A {pr(a):.2f}% / {th(a):.3f} ({score(a, 'A'):.3f}); B {pr(b):.2f}% / {th(b):.3f} ({score(b, 'B'):.3f}); "
                     f"NQ {pr(qq):.2f}% / {th(qq):.3f} ({score(qq, 'NQ'):.3f})")
    qual = sorted([by[("A", mo)] for mo in names if pr(by[("A", mo)]) >= pr(now["A"]) - 0.5 and th(by[("A", mo)]) >= th(now["A"])
                   and score(by[("A", mo)], "A") >= 1.05], key=lambda r: -score(r, "A"))
    lines.append(f"rule 1: {len(qual)} qualify")
    if qual:
        best, ok = qual[0], True
        for per in ("B", "NQ"):
            r = by[(per, best["candidate"])]
            c1 = pr(r) >= pr(now[per]) - 0.5 and th(r) >= 0.95 * th(now[per]) and score(r, per) >= 1.05
            ok &= c1
            lines.append(f"rule 2, {per}: {best['candidate']} {pr(r):.2f}% / {th(r):.3f}, score {score(r, per):.3f} -> {'holds' if c1 else 'fails'}")
        lines.append(f"pick: {best['candidate']} -> " + ("confirmed (the plan comes next)" if ok else "fails confirmation"))
        if ok:
            lines.append(raw_check(fd, best["candidate"]))
    else:
        lines.append("no candidate qualifies on half A: the round ends")
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
