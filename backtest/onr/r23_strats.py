#!/usr/bin/env python3
"""Round 23 (PREREG_R23.md): a different strategy in the evaluation race.

usage: ONR_OD_K=0.05 python3 -I r23_strats.py screen MNQ_DIR NQ1719_DIR OUT_DIR
       ONR_OD_K=0.05 python3 -I r23_strats.py plan MNQ_DIR OUT_DIR "NAME"      (a candidate in your plan)

screen: features and signals for every session of your MNQ file and the NQ 2017-19 years, the triple-barrier models
fitted on half A, the look-ahead and fit checks, then the 15 candidates and as-now (checked against account.run_eval on
every start) as Lucid 25K evaluations started on every session of half A, half B and the NQ years; rules 1-2 and, for a
pick, its half-B trades on the raw bars. Writes OUT_DIR/models.txt, OUT_DIR/candidates.csv, OUT_DIR/decision.txt.
plan: rule 3 (startbig.py's ladder, 205 starts, 0.75 tick) with NAME on Lucid's evaluations; appends to decision.txt.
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
import r7_accounts as X  # noqa: E402
import research4 as R4  # noqa: E402
from engine import Win  # noqa: E402

R7 = X.R7
SPLIT = "2022-12-01"
SLIP = 0.75 * 0.25
COMM = A.COMM_RT
TAUS = (0.50, 0.55, 0.60)
RTH0, RTH1 = R7.RTH0, R7.RTH1
F_DAY = ("d5", "gap", "onpos", "r1", "clv1", "rng1", "r5", "r20", "score", "monday", "friday")
F_ON = ("r1", "clv1", "rng1", "r5", "r20", "score", "monday", "friday")
SIGNED = ("d5", "gap", "onpos", "r1", "clv1", "r5", "r20", "score")       # times the trade's side in the meta models
NAMES = (["as now", "A1 always long 09:35", "A2 gap fade 09:35", "A3 time-series momentum 09:35",
          "A4 intraday momentum 10:00", "A5 turn of the month", "A6 short-term reversal 09:35",
          "B1 overnight, else gap fade", "B2 overnight, else intraday momentum", "B3 overnight, else long 09:35"]
         + [f"C learned day trade {t:.2f}" for t in TAUS] + [f"C meta-labeled book {t:.2f}" for t in TAUS])
G = {"w10": {}}


# ------------------------------------------------------------------------------------------------ features and signals
def feats(D, i):
    """Session i's features known at 18:10 (F_ON) and, when its 09:30 bar exists, at 09:35 (F_DAY); None with fewer
    than 20 earlier sessions."""
    a = D.adr[i]
    if not np.isfinite(a):
        return None
    js, j = [], i - 1
    while j >= 0 and len(js) < 20:
        if D.has_rth[j] and np.isfinite(D.pc[j]):
            js.append(j)
        j -= 1
    if len(js) < 20:
        return None
    j1 = js[0]
    rg = D.rh[j1] - D.rl[j1]
    sc = D.S.S[int(D.days[i])]["score"]
    f = dict(r1=(D.rc[j1] - D.pc[j1]) / a, clv1=((D.rc[j1] - D.rl[j1]) / rg - 0.5) if rg > 0 else 0.0, rng1=rg / a,
             r5=sum(D.rc[j] - D.pc[j] for j in js[:5]) / a, r20=sum(D.rc[j] - D.pc[j] for j in js) / a,
             score=0.0 if np.isnan(sc) else float(sc), monday=float(D.monday[i]), friday=float(D.friday[i]))
    if np.isfinite(D.ro[i]) and np.isfinite(D.C[i, RTH0]) and np.isfinite(D.pc[i]):
        hi, lo = D.H[i, :RTH0], D.L[i, :RTH0]
        ok = np.isfinite(hi)
        onh, onl = (hi[ok].max(), lo[ok].min()) if ok.any() else (np.nan, np.nan)
        f.update(d5=(D.C[i, RTH0] - D.ro[i]) / a, gap=(D.ro[i] - D.pc[i]) / a,
                 onpos=((D.ro[i] - onl) / (onh - onl) - 0.5) if (ok.any() and onh > onl) else 0.0)
    return f


def m10_of(D, i):
    """The move from the prior close to 10:00 (the 09:55 bar's close) in ADR, or nan."""
    c10, a = D.C[i, RTH0 + 5], D.adr[i]
    return (c10 - D.pc[i]) / a if (np.isfinite(c10) and np.isfinite(D.pc[i]) and np.isfinite(a)) else np.nan


def session_info(D):
    S, out = D.S, []
    for i, d in enumerate(D.days):
        d = int(d)
        r = S.S[d]
        so = sd = 0
        day_ok = False
        if not np.isnan(r["adr"]):
            so = S.on_side(d)
            so = so if (so != 0 and not A.news_night(d)) else 0
            if not A.is_half(d) and "od" in r:
                day_ok = True
                sd = S.od_side(d, 0.05)
                o, h, l, c = (M[i, RTH0 + 6:RTH1] for M in (D.O, D.H, D.L, D.C))
                ok = np.isfinite(c)
                if np.isfinite(D.C[i, RTH0 + 5]) and ok.any():
                    G["w10"][d] = (D.C[i, RTH0 + 5], Win(o[ok], h[ok], l[ok], c[ok]))
        out.append(dict(i=i, d=d, so=so, sd=sd, day_ok=day_ok, f=feats(D, i), m10=m10_of(D, i), tom=bool(D.tom[i])))
    return out


def trade(S, d, leg, side, sl, tp, R, slip=SLIP, comm=COMM):
    """The evaluation's bracket (account.eval_bracket's contracts and commission) on leg 'on' (18:10), 'od' (09:35) or
    'w10' (10:00 to 16:00): net $."""
    r = S.S[d]
    n = int(max(1.0, min(float(R["evalmax"]), math.floor((sl + tp) / (1.0 * r["adr"] * A.PV) + 0.5))))
    sl = sl - n * comm
    if leg == "w10":
        c10, w = G["w10"][int(d)]
        E0 = c10 + side * slip
    else:
        w, E0 = r[leg]["w"], r[leg]["E"] + side * slip
    G["last_trade"] = (leg, int(d), n)
    px, _ = A.bracket_exit(w, side, E0, sl / (n * A.PV), tp / (n * A.PV), slip)
    return (px - E0) * side * n * A.PV - n * comm


# ------------------------------------------------------------------------------------------------ the models
def fit_logit(Xs, y, lam=1.0):
    Z = np.column_stack([np.ones(len(Xs)), Xs])
    w = np.zeros(Z.shape[1])
    P = lam * np.eye(Z.shape[1])
    P[0, 0] = 0.0
    for _ in range(100):
        p = 1.0 / (1.0 + np.exp(-Z @ w))
        step = np.linalg.solve(Z.T @ (Z * (p * (1 - p))[:, None]) + P, Z.T @ (p - y) + P @ w)
        w -= step
        if np.abs(step).max() < 1e-12:
            return w
    raise RuntimeError("logistic fit did not converge")


def grad_check(Xs, y, w, lam=1.0, h=1e-5):
    """Separately written: central differences of the penalized negative log-likelihood at w."""
    def nll(v):
        z = v[0] + Xs @ v[1:]
        return float(np.sum(np.logaddexp(0.0, z) - y * z) + 0.5 * lam * np.sum(v[1:] ** 2))
    g = []
    for j in range(len(w)):
        e = np.zeros(len(w))
        e[j] = h
        g.append((nll(w + e) - nll(w - e)) / (2 * h))
    return float(np.abs(g).max())


class Logit:
    def __init__(self, rows, y, lam=1.0):
        Xr = np.array(rows, float)
        self.mu, self.sd = Xr.mean(axis=0), Xr.std(axis=0)
        self.sd[self.sd == 0] = 1.0
        Xs = (Xr - self.mu) / self.sd
        self.w = fit_logit(Xs, np.array(y, float), lam)
        self.gmax = grad_check(Xs, np.array(y, float), self.w, lam)
        self.n, self.rate = len(y), float(np.mean(y))

    def p(self, row):
        return float(1.0 / (1.0 + np.exp(-(self.w[0] + ((np.array(row, float) - self.mu) / self.sd) @ self.w[1:]))))


def row(f, keys, side=1):
    return [(side * f[k] if k in SIGNED else f[k]) for k in keys]


def fit_models(S, info, ks):
    """The triple-barrier models on half A: P(win) of a fresh bracket long / short at 09:35; of the overnight trade
    (features at 18:10, signed by its side); of the 09:35 drive (features at 09:35, signed by its side)."""
    R = A.RULES[25]
    L, Sh, On, Od = ([], []), ([], []), ([], []), ([], [])
    for k in ks:
        s = info[k]
        f, d = s["f"], s["d"]
        if f is None:
            continue
        if s["day_ok"] and "d5" in f:
            for (xs, ys), side in ((L, 1), (Sh, -1)):
                xs.append(row(f, F_DAY))
                ys.append(trade(S, d, "od", side, 600.0, 500.0, R) > 0)
        if s["so"] != 0:
            On[0].append(row(f, F_ON, s["so"]))
            On[1].append(trade(S, d, "on", s["so"], 600.0, 500.0, R) > 0)
        if s["sd"] != 0 and "d5" in f:
            Od[0].append(row(f, F_DAY, s["sd"]))
            Od[1].append(trade(S, d, "od", s["sd"], 600.0, 500.0, R) > 0)
    return {k: Logit(*v) for k, v in (("long", L), ("short", Sh), ("on", On), ("od", Od))}


def build_signals(info, M):
    """Candidate name -> {session day: [(leg, side), ...] in priority order}."""
    sig = {n: {} for n in NAMES}
    sgn = lambda x: 1 if x > 0 else (-1 if x < 0 else 0)  # noqa: E731
    for s in info:
        d, f, so, sd = s["d"], s["f"], s["so"], s["sd"]
        f935 = f is not None and "d5" in f and s["day_ok"]
        on = [("on", so)] if so != 0 else []
        a1 = [("od", 1)] if s["day_ok"] else []
        a2 = [("od", -sgn(f["gap"]))] if (f935 and abs(f["gap"]) >= 0.10) else []
        a4 = [("w10", sgn(s["m10"]))] if (s["day_ok"] and d in G["w10"] and np.isfinite(s["m10"]) and abs(s["m10"]) >= 0.05) else []
        L = {"as now": on + ([("od", sd)] if sd != 0 else []), "A1 always long 09:35": a1, "A2 gap fade 09:35": a2,
             "A3 time-series momentum 09:35": [("od", sgn(f["r20"]))] if (f935 and f["r20"] != 0) else [],
             "A4 intraday momentum 10:00": a4, "A5 turn of the month": a1 if s["tom"] else [],
             "A6 short-term reversal 09:35": [("od", -sgn(f["r1"]))] if (f935 and f["r1"] != 0) else [],
             "B1 overnight, else gap fade": on + a2, "B2 overnight, else intraday momentum": on + a4,
             "B3 overnight, else long 09:35": on + a1}
        pl = M["long"].p(row(f, F_DAY)) if f935 else 0.0
        ps = M["short"].p(row(f, F_DAY)) if f935 else 0.0
        p_on = M["on"].p(row(f, F_ON, so)) if (so != 0 and f is not None) else 1.0      # no features yet: as now
        p_od = M["od"].p(row(f, F_DAY, sd)) if (sd != 0 and f935) else 1.0
        for t in TAUS:
            L[f"C learned day trade {t:.2f}"] = on + ([("od", 1 if pl >= ps else -1)] if (f935 and max(pl, ps) >= t) else [])
            L[f"C meta-labeled book {t:.2f}"] = ([("on", so)] if (so != 0 and p_on >= t) else []) + \
                ([("od", sd)] if (sd != 0 and p_od >= t) else [])
        for n in NAMES:
            sig[n][d] = [x for x in L[n] if x[1] != 0]
    return sig


# ------------------------------------------------------------------------------------------------ the evaluation
class StratEval:
    """account.EvalAccount (Lucid, improved, today's bracket) taking each session the first trade of its strategy's list."""

    def __init__(self, S, sig, size=25, slip=SLIP, comm=COMM, cons=0.4, lock=100.0, **_):
        self.S, self.sig, self.slip, self.comm, self.cons, self.lock = S, sig, slip, comm, cons, lock
        self.R = A.RULES[size]
        self.m = self.R["mll"] / 1000.0
        self.pnl = self.peak = self.best = 0.0
        self.trades = 0

    def step(self, d):
        S, r, R, m = self.S, self.S.S[d], self.R, self.m
        fl = self.lock if self.peak >= R["mll"] + self.lock else self.peak - R["mll"]
        cushion = self.pnl - fl
        if cushion < 50.0 * m:
            return "dead"
        day, traded = 0.0, False
        if not np.isnan(r["adr"]):
            for leg, side in self.sig.get(int(d), ()):
                need = max(R["target"], self.best / self.cons)
                tp = max(20.0 * m, min(R["target"] * self.cons * 1.0, max(need - self.pnl, 0.0) + 15.0 * m))
                day = trade(S, d, leg, side, min(600.0 * m * 1.0, cushion - 5.0 * m), tp, R, self.slip, self.comm)
                traded = True
                break
        self.trades += traded
        self.pnl += day
        if traded:
            self.best = max(self.best, day)
        if self.pnl <= fl:
            return "fail"
        self.peak = max(self.peak, self.pnl)
        if self.pnl >= max(R["target"], self.best / self.cons):
            return "pass"
        return None


def run_one(S, k0, sig):
    acct = StratEval(S, sig)
    for k in range(k0, len(S.days)):
        res = acct.step(S.days[k])
        if res == "dead":
            return "fail", k - 1, k - k0
        if res is not None:
            return res, k, k - k0 + 1
    return "open", len(S.days) - 1, len(S.days) - k0


def period_ks(S, period):
    days = [str(np.datetime64(int(d), "D")) for d in S.days]
    k0 = G[period + "_k0"]
    if period == "A":
        return [k for k in range(k0, len(days)) if days[k] < SPLIT]
    if period == "B":
        return [k for k in range(k0, len(days)) if days[k] >= SPLIT]
    return list(range(k0, len(days)))


def job(a):
    period, name = a
    S = G[period + "_S"]
    sig = G["sig_nq" if period == "NQ" else "sig"][name]
    ks_ = period_ks(S, period)
    res = {k: run_one(S, k, sig) for k in ks_}
    if name == "as now":
        for k in ks_:
            r = A.run_eval(S, k, **dict(R4.E_KW, size=25, slip=SLIP))
            assert (r["result"], r["k_end"]) == res[k][:2], (period, k, r, res[k])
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
    trades = sum(1 for k in ks_ if sig.get(int(S.days[k])))
    return dict(period=period, candidate=name, started=len(fin), passed=len(pas),
                pass_pct=round(100 * len(pas) / len(fin), 2) if fin else float("nan"), chain_passes=tp, chain_sessions=ts,
                throughput=round(100 * tp / ts, 3) if ts else float("nan"), sessions_to_pass=med(pas),
                sessions_to_fail=med(fai), over_within_5_pct=round(100 * np.mean([v[2] <= 5 for v in fin]), 1) if fin else float("nan"),
                sessions_with_a_signal_pct=round(100 * trades / len(ks_), 1))


def pr(r):
    return 100.0 * r["passed"] / r["started"] if r["started"] else float("nan")


def th(r):
    return 100.0 * r["chain_passes"] / r["chain_sessions"] if r["chain_sessions"] else 0.0


# ------------------------------------------------------------------------------------------------ checks
def lookahead_check(fd, info, n_each=8, seed=23):
    """Features and signals of randomly drawn sessions recomputed from the data cut at each decision time."""
    rng = np.random.default_rng(seed)
    full = {s["d"]: s for s in info}
    pool = [s["d"] for s in info if s["f"] is not None and "d5" in s["f"] and s["day_ok"]]
    S0 = G["A_S"]
    n = 0
    def adr_at(Dc, d):
        """The ADR rule (engine.adr_by_session) written again on the cut data: the mean range of the last 14 full RTH
        sessions before d. (The loader's own table ends the day after the cut data's last session, so a Monday cut on
        Sunday evening has none.)"""
        full_s = [x for x in sorted(Dc.rth) if Dc.rth[x]["nb"] >= 13 and x < d]
        return float(np.mean([Dc.rth[x]["h"] - Dc.rth[x]["l"] for x in full_s[-14:]])) if len(full_s) >= 14 else np.nan
    for d in rng.choice(pool, n_each, replace=False):
        d = int(d)
        for when, cut, keys in (("18:10", d * 1440 - 350, F_ON), ("09:35", d * 1440 + 575, F_DAY), ("10:00", d * 1440 + 600, ())):
            Dc = R7.load(fd, cut_t=cut)
            i = int(np.flatnonzero(Dc.days == d)[0])
            a = adr_at(Dc, d)
            assert abs(a - S0.S[d]["adr"]) < 1e-9, (d, when, "adr", a, S0.S[d]["adr"])
            Dc.adr[i] = a
            Dc.S.S[d]["adr"] = a
            fc = feats(Dc, i)
            for k in keys:
                assert abs(fc[k] - full[d]["f"][k]) < 1e-9, (d, when, k, fc[k], full[d]["f"][k])
                n += 1
            if when == "18:10":
                so = Dc.S.on_side(d)
                assert (so if (so != 0 and not A.news_night(d)) else 0) == full[d]["so"], (d, "on side")
            if when == "09:35":
                assert Dc.S.od_side(d, 0.05) == S0.od_side(d, 0.05) and Dc.S.S[d]["adr"] == S0.S[d]["adr"], (d, "drive")
            if when == "10:00":
                assert abs(m10_of(Dc, i) - full[d]["m10"]) < 1e-12, (d, "10:00 move")
            n += 1
    return (f"check: no look-ahead: {n} features and signals of {n_each} random sessions recomputed from the data cut at 18:10 / "
            f"09:35 / 10:00 agree (the ADR recomputed on the cut data by the rule written again, equal to the full data's)")


def lucid25_by_hand(day_pnl, traded, n_sessions):
    pnl = peak = best = 0.0
    for j in range(n_sessions):
        floor = 100.0 if peak >= 1100.0 else peak - 1000.0
        if pnl - floor < 50.0:
            return "fail", j - 1
        pnl += day_pnl.get(j, 0.0)
        if j in traded:
            best = max(best, day_pnl[j])
        if pnl <= floor:
            return "fail", j
        peak = max(peak, pnl)
        if pnl >= max(1250.0, best / 0.4):
            return "pass", j
    return "open", n_sessions - 1


def raw_check(fd, sig):
    """The strategy's trades in every evaluation started in half B on the raw bars, and its results by hand."""
    import mae_test as M
    M.init(fd)
    S, orig = M.G["S"], M.G["orig_bx"]
    log = []

    def exit_logged(w, side, E0, sd, td, slip=0.0):
        px, why = orig(w, side, E0, sd, td, slip)
        log.append(G["last_trade"] + (side, E0, sd, td, slip, px))
        return px, why

    def ref_w10(d, side, sd, td, slip):
        sm, bars = BT.ref_session(M.G["D"], M.G["idx"][d])
        e = int(np.flatnonzero(sm == 955)[0])
        E0 = bars[e][3] + side * slip
        return (E0,) + M.ref_walk([b for b, m in zip(bars, sm) if 960 <= m <= 1315], side, E0, sd, td, slip)
    A.bracket_exit = exit_logged
    k0 = BT.live_mask(M.G["D"])[1]
    days = [str(np.datetime64(int(d), "D")) for d in S.days]
    pos = {int(d): k for k, d in enumerate(S.days)}
    n_tr, n_ev, legs = 0, 0, {}
    for k in [k for k in range(k0, len(S.days)) if days[k] >= SPLIT]:
        del log[:]
        res, k_end, _ = run_one(S, k, sig)
        day_pnl, traded = {}, set()
        for leg, d, n, side, E0, sd, td, sl, px in log:
            r = ref_w10(d, side, sd, td, sl) if leg == "w10" else M.ref_eval_exit(d, leg, side, sd, td, sl)
            assert abs(r[0] - E0) < 1e-9 and abs(r[1] - px) < 1e-9, (days[k], leg, r, E0, px)
            j = pos[d] - k
            assert j not in traded
            day_pnl[j] = (r[1] - E0) * side * n * 2.0 - n * 1.0
            traded.add(j)
            n_tr += 1
            legs[leg] = legs.get(leg, 0) + 1
        assert lucid25_by_hand(day_pnl, traded, len(S.days) - k) == (res, k_end - k), (days[k], res)
        n_ev += 1
    A.bracket_exit = orig
    return (f"raw bars: the pick's {n_tr} trades ({', '.join(f'{v} {k}' for k, v in sorted(legs.items()))}) in the {n_ev} "
            f"evaluations started in half B recomputed on the raw bars agree; all {n_ev} results re-derived with Lucid's "
            f"rules written out separately agree")


# ------------------------------------------------------------------------------------------------ screen
def prepare(fd, fd_nq):
    for period, dd in (("A", fd), ("B", fd), ("NQ", fd_nq)):
        if period == "B":
            G["B_S"], G["B_k0"], G["B_D"] = G["A_S"], G["A_k0"], G["A_D"]
            continue
        D = R7.load(dd)
        G[period + "_D"], G[period + "_S"], G[period + "_k0"] = D, D.S, BT.live_mask(D)[1]
    G["info"], G["info_nq"] = session_info(G["A_D"]), session_info(G["NQ_D"])
    M = fit_models(G["A_S"], G["info"], period_ks(G["A_S"], "A"))
    G["models"] = M
    G["sig"], G["sig_nq"] = build_signals(G["info"], M), build_signals(G["info_nq"], M)
    return M


def screen(fd, fd_nq, out):
    assert E.OD_K == 0.05 and COMM == 1.0, "run with ONR_OD_K=0.05 and $1.00 commission"
    os.makedirs(out, exist_ok=True)
    M = prepare(fd, fd_nq)
    lines = [lookahead_check(fd, G["info"])]
    mtxt = []
    for k, keys in (("long", F_DAY), ("short", F_DAY), ("on", F_ON), ("od", F_DAY)):
        m = M[k]
        assert m.gmax < 1e-5, (k, m.gmax)
        mtxt.append(f"{k}: {m.n} half-A sessions, {100 * m.rate:.1f}% won; intercept {m.w[0]:+.3f}; "
                    + ", ".join(f"{c} {v:+.3f}" for c, v in zip(keys, m.w[1:])))
    lines.append("check: every logistic fit has a zero gradient by separately written finite differences (largest "
                 f"{max(m.gmax for m in M.values()):.1e})")
    open(os.path.join(out, "models.txt"), "w").write("\n".join(mtxt) + "\n")
    with get_context("fork").Pool(4) as p:
        rows = p.map(job, [(per, n) for per in ("A", "B", "NQ") for n in NAMES], chunksize=1)
    with open(os.path.join(out, "candidates.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    lines.append("check: as-now (the strategy-driven evaluation with the book's signals) equals account.run_eval on every "
                 "start of half A, half B and the NQ years")
    by = {(r["period"], r["candidate"]): r for r in rows}
    now = {per: by[(per, "as now")] for per in ("A", "B", "NQ")}
    for per in ("A", "B", "NQ"):
        r = now[per]
        lines.append(f"as now, {per}: {r['passed']} of {r['started']} passed ({pr(r):.2f}%), {th(r):.3f} passes per 100 slot "
                     f"sessions, sessions to pass {r['sessions_to_pass']:g} / fail {r['sessions_to_fail']:g}, over within 5 "
                     f"sessions {r['over_within_5_pct']}%, a trade on {r['sessions_with_a_signal_pct']}% of sessions")
    A_rows = [r for r in rows if r["period"] == "A" and r["candidate"] != "as now"]
    for r in sorted(A_rows, key=lambda r: -pr(r)):
        b, q = by[("B", r["candidate"])], by[("NQ", r["candidate"])]
        lines.append(f"  {r['candidate']}: A {pr(r):.2f}% / {th(r):.3f}; B {pr(b):.2f}% / {th(b):.3f}; NQ {pr(q):.2f}% / "
                     f"{th(q):.3f}; trades on {r['sessions_with_a_signal_pct']}% of sessions")
    cand = [r for r in A_rows if th(r) >= th(now["A"]) and pr(r) >= pr(now["A"]) + 2.0]
    lines.append(f"rule 1 (half A): {len(cand)} of {len(A_rows)} candidates keep the throughput and pass 2+ points more")
    if cand:
        best = sorted(cand, key=lambda r: (-pr(r), -th(r)))[0]
        ok = True
        for per in ("B", "NQ"):
            r = by[(per, best["candidate"])]
            c1, c2 = pr(r) >= pr(now[per]) + 2.0, th(r) >= 0.95 * th(now[per])
            ok &= c1 and c2
            lines.append(f"rule 2, {per}: {best['candidate']} passed {pr(r):.2f}% against {pr(now[per]):.2f}% "
                         f"({'holds' if c1 else 'fails'}), throughput {th(r):.3f} against {th(now[per]):.3f} ({'holds' if c2 else 'fails'})")
        lines.append(f"pick: {best['candidate']}; rules 1-2: " + ("the pick goes to the plan (rule 3)" if ok else "it fails confirmation: no change"))
        lines.append(raw_check(fd, G["sig"][best["candidate"]]))
    else:
        lines.append("rule 1 fails: no candidate qualifies on half A; the round ends with no better strategy found")
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "screen":
        screen(sys.argv[2], sys.argv[3], sys.argv[4])
