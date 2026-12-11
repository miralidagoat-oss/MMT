#!/usr/bin/env python3
"""Round 26 (PREREG_R26.md): the LucidPro evaluation (no consistency rule) with strategies built for it, against your
LucidFlex evaluation as now, at 25K and 50K.

usage: ONR_OD_K=0.05 python3 -I r26_pro.py screen MNQ_DIR NQ1719_DIR OUT_DIR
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
import r7_accounts as X  # noqa: E402
import research4 as R4  # noqa: E402

SLIP = R24.SLIP
NOCONS = 1e9                                   # pass_cons for "no consistency rule": best day / 1e9 never binds
SIZES = (25, 50)
CANDS = ["Flex as now", "P0 Pro, book with the whole target", "P1 Pro, ORB 1", "P2 Pro, ORB 2", "P3 Pro, ORB 3",
         "P4 Pro, overnight else ORB 1", "P5 Pro, overnight else ORB 2"]
G = R24.G


def flex_kw(size):
    return dict(R4.E_KW, size=size, slip=SLIP)


class ProEval(A.EvalAccount):
    """A LucidPro evaluation (account.EvalAccount's bookkeeping: end-of-day trailing max loss locked at +$100, abandon
    under $50 x m; pass at the target with no consistency rule) trading the ORB, alone or after the overnight trade."""

    def __init__(self, S, k_orb=1, overnight=False, **kw):
        super().__init__(S, pass_cons=NOCONS, **kw)
        self.k_orb, self.overnight = k_orb, overnight

    def step(self, d):
        S, r = self.S, self.S.S[d]
        fl = self.lock if self.peak >= self.R["mll"] + self.lock else self.peak - self.R["mll"]
        cushion = self.pnl - fl
        if cushion < 50.0 * self.m:
            return "dead"
        day, traded, adr, m = 0.0, False, r["adr"], self.m
        if not np.isnan(adr):
            so = S.on_side(d)
            so = so if (so != 0 and not (self.news and A.news_night(d))) else 0
            sd = 0 if (self.improved and A.is_half(d)) else S.od_side(d, self.od_k)
            if self.overnight and so != 0:            # today's bracket; with no consistency rule, the best day is not used
                n, sdist, td = A.eval_bracket(adr, cushion, 0.0, self.pnl, 0.4, self.span, self.improved, self.comm,
                                              self.size, 1.0, R=self.R)
                E0 = r["on"]["E"] + so * self.slip
                px, _ = A.bracket_exit(r["on"]["w"], so, E0, sdist, td, self.slip)
                if G.get("log") is not None:
                    G["log"].append(("on", int(d), so, E0, sdist, td, self.slip, px, n))
                day, traded = (px - E0) * so * n * A.PV - n * self.comm, True
            elif sd != 0:
                risk1 = (0.10 * adr + self.slip) * A.PV + self.comm
                n = min(int(round(self.k_orb * m)), int(math.floor((cushion - 5.0 * m) / risk1)))
                if n >= 1:
                    td = min(1.0 * adr, (max(self.R["target"] - self.pnl, 0.0) + 15.0 * m) / (n * A.PV))
                    E0 = r["od"]["E"] + sd * self.slip
                    px, _ = A.bracket_exit(r["od"]["w"], sd, E0, 0.10 * adr, td, self.slip)
                    if G.get("log") is not None:
                        G["log"].append(("od", int(d), sd, E0, 0.10 * adr, td, self.slip, px, n))
                    day, traded = (px - E0) * sd * n * A.PV - n * self.comm, True
        self.trades += traded
        self.pnl += day
        if traded:
            self.best = max(self.best, day)
        if self.pnl <= fl:
            return "fail"
        self.peak = max(self.peak, self.pnl)
        if self.pnl >= self.R["target"]:
            return "pass"
        return None


def make(S, size, name):
    if name == "Flex as now":
        return A.EvalAccount(S, **flex_kw(size))
    if name.startswith("P0"):
        return A.EvalAccount(S, **dict(flex_kw(size), cons=1.0, pass_cons=NOCONS))
    k = int(name[-1])
    return ProEval(S, k_orb=k, overnight=name.startswith(("P4", "P5")), **flex_kw(size))


def run_one(S, k0, size, name):
    acct = make(S, size, name)
    for k in range(k0, len(S.days)):
        res = acct.step(S.days[k])
        if res == "dead":
            return "fail", k - 1, k - k0
        if res is not None:
            return res, k, k - k0 + 1
    return "open", len(S.days) - 1, len(S.days) - k0


def job(a):
    period, size, name = a
    S = G[period + "_S"]
    ks_ = R24.period_ks(S, period)
    res = {k: run_one(S, k, size, name) for k in ks_}
    if name == "Flex as now":
        for k in ks_:
            r = A.run_eval(S, k, **flex_kw(size))
            assert (r["result"], r["k_end"]) == res[k][:2], (period, size, k, r, res[k])
    fin = [v for v in res.values() if v[0] != "open"]
    pas = [v[2] for v in fin if v[0] == "pass"]
    fai = [v[2] for v in fin if v[0] == "fail"]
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
    med = lambda v: float(np.median(v)) if v else float("nan")  # noqa: E731
    return dict(period=period, size=size, candidate=name, started=len(fin), passed=len(pas),
                pass_pct=round(100 * len(pas) / len(fin), 2) if fin else float("nan"), chain_passes=tp, chain_sessions=ts,
                throughput=round(100 * tp / ts, 3) if ts else float("nan"), sessions_to_pass=med(pas), sessions_to_fail=med(fai),
                over_within_5_pct=round(100 * np.mean([v[2] <= 5 for v in fin]), 1) if fin else float("nan"))


def raw_check(fd, size, name):
    import mae_test as M
    M.init(fd)
    S = M.G["S"]
    A.bracket_exit = M.G["orig_bx"]
    G["log"] = []
    probe = make(S, size, name)
    k0 = BT.live_mask(M.G["D"])[1]
    days = [str(np.datetime64(int(d), "D")) for d in S.days]
    n_tr = n_ev = 0
    for k in [k for k in range(k0, len(S.days)) if days[k] >= R24.SPLIT]:
        del G["log"][:]
        res, k_end, _ = run_one(S, k, size, name)
        day_pnl, traded = {}, set()
        pos = {int(d): j for j, d in enumerate(S.days[k:])}
        for leg, d, side, E0, sd, td, sl, px, n in G["log"]:
            r = M.ref_eval_exit(d, leg, side, sd, td, sl)
            assert abs(r[0] - E0) < 1e-9 and abs(r[1] - px) < 1e-9, (days[k], leg, r, E0, px)
            j = pos[d]
            day_pnl[j] = day_pnl.get(j, 0.0) + (r[1] - E0) * side * n * A.PV - n * R24.COMM
            traded.add(j)
            n_tr += 1
        got = R24.by_hand(probe.R, probe.lock, NOCONS, None, probe.m, day_pnl, traded, [int(d) for d in S.days[k:]])
        assert got == (res, k_end - k), (size, name, days[k], got, res, k_end - k)
        n_ev += 1
    G["log"] = None
    return (f"raw bars: {size}K {name}: {n_tr} trades in the {n_ev} evaluations started in half B recomputed on the raw bars "
            f"agree; all {n_ev} results re-derived with Pro's rules written out separately agree")


def screen(fd, fd_nq, out):
    assert E.OD_K == 0.05 and R24.COMM == 1.0
    os.makedirs(out, exist_ok=True)
    for period, dd in (("A", fd), ("NQ", fd_nq)):
        D = X.R7.load(dd)
        G[period + "_S"], G[period + "_k0"] = D.S, BT.live_mask(D)[1]
    G["B_S"], G["B_k0"] = G["A_S"], G["A_k0"]
    with get_context("fork").Pool(4) as p:
        rows = p.map(job, [(per, sz, n) for per in ("A", "B", "NQ") for sz in SIZES for n in CANDS], chunksize=1)
    with open(os.path.join(out, "candidates.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    pr, th = R24.pr, R24.th
    by = {(r["period"], r["size"], r["candidate"]): r for r in rows}
    lines = ["check: the Flex baseline equals account.run_eval on every start; P0 is account.EvalAccount itself"]
    picks = []
    for sz in SIZES:
        now = {per: by[(per, sz, "Flex as now")] for per in ("A", "B", "NQ")}
        score = lambda r, per: (th(r) / th(now[per])) * (pr(r) / pr(now[per]))  # noqa: E731
        lines.append(f"{sz}K: Flex as now A {pr(now['A']):.2f}% / {th(now['A']):.3f}; B {pr(now['B']):.2f}% / {th(now['B']):.3f}; "
                     f"NQ {pr(now['NQ']):.2f}% / {th(now['NQ']):.3f}")
        for n in CANDS[1:]:
            a, b, q = (by[(per, sz, n)] for per in ("A", "B", "NQ"))
            lines.append(f"  {n}: A {pr(a):.2f}% / {th(a):.3f} ({score(a, 'A'):.3f}); B {pr(b):.2f}% / {th(b):.3f} "
                         f"({score(b, 'B'):.3f}); NQ {pr(q):.2f}% / {th(q):.3f} ({score(q, 'NQ'):.3f}); sessions to pass "
                         f"{a['sessions_to_pass']:g} / fail {a['sessions_to_fail']:g} (A)")
        qual = sorted([by[("A", sz, n)] for n in CANDS[1:] if pr(by[("A", sz, n)]) >= pr(now["A"]) - 0.5
                       and th(by[("A", sz, n)]) >= th(now["A"]) and score(by[("A", sz, n)], "A") >= 1.05],
                      key=lambda r: -score(r, "A"))
        lines.append(f"  rule 1 ({sz}K): {len(qual)} qualify")
        if not qual:
            continue
        best, ok = qual[0], True
        for per in ("B", "NQ"):
            r = by[(per, sz, best["candidate"])]
            c1 = pr(r) >= pr(now[per]) - 0.5 and th(r) >= 0.95 * th(now[per]) and score(r, per) >= 1.05
            ok &= c1
            lines.append(f"  rule 2 ({sz}K, {per}): {best['candidate']} {pr(r):.2f}% against {pr(now[per]):.2f}%, "
                         f"{th(r):.3f} against {th(now[per]):.3f}, score {score(r, per):.3f} -> {'holds' if c1 else 'fails'}")
        lines.append(f"  pick ({sz}K): {best['candidate']} -> " + ("confirmed" if ok else "fails confirmation"))
        if ok:
            picks.append((sz, best["candidate"]))
    for sz, n in picks:
        if not n.startswith("P0"):
            lines.append(raw_check(fd, sz, n))
    lines.append("confirmed picks: " + ("; ".join(f"{sz}K={n}" for sz, n in picks) if picks else "none: the round ends"))
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    screen(sys.argv[2], sys.argv[3], sys.argv[4])
