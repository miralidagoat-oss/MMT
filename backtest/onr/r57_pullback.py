#!/usr/bin/env python3
"""Round 57 (PREREG_R57.md), step 1: no 09:35 drive in a pullback (the S&P 5% or more below its 60-session high).

usage: ONR_OD_K=0.05 python3 -I r57_pullback.py MNQ_DIR NQ1719_DIR CFD5_DIR OUT_DIR
  MNQ_DIR data_es (information only: the idea came from it); NQ1719_DIR and CFD5_DIR decide.
Arm E: the evaluation race (Lucid 25K Flex, 0.75 tick) with and without the rule. Arm F: the funded drive with its
pyramid per trade (round 44's legs) on pullback sessions against the others.
"""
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
import r33_simple as R33  # noqa: E402
import r44_lit as L  # noqa: E402
import r56_strength as R56  # noqa: E402

R7 = R33.R7
KW = R33.KW
PULL = -5.0
G = R24.G
FIRST_CFD = "2011-01-03"
PUBLISHED = {"A": (40.94, 6.439), "B": (43.61, 6.690), "NQ": (40.13, 6.255), "CFD": (39.68, 4.969)}   # round 37
FUNDED_PER = {"CFD": ("2011-01-01", "2016-12-31"), "NQ": ("2017-01-01", "2019-06-30"),
              "MNQ A": ("2019-12-01", "2022-11-30"), "MNQ B": ("2022-12-01", "2026-11-20")}


def drawdowns(S):
    """per session: the S&P's last day-session close before it against the highest of the 60 up to it, in %"""
    sk = sorted(S.srth)
    sc = np.array([S.srth[k]["c"] for k in sk])
    out = {}
    for d in S.days.tolist():
        j = int(np.searchsorted(sk, d)) - 1
        out[int(d)] = 100.0 * (sc[j] / sc[max(0, j - 59):j + 1].max() - 1.0) if j >= 0 else 0.0
    return out


def plain_drawdowns(dd, days):
    """the same from the raw S&P bars with plain loops: each day session's last close (09:30-16:00 bars)"""
    z = np.load(os.path.join(dd, "SPXUSD.npz"))
    t, c = z["t"].astype(np.int64).tolist(), z["c"].tolist()
    close = {}
    for k in range(len(t)):
        s = ((t[k] % 1440) - 1080) % 1440
        if 930 <= s < 1320:
            close[(t[k] + 360) // 1440] = c[k]
    keys = sorted(close)
    out = {}
    for d in days:
        prev = [x for x in keys if x < d]
        if not prev:
            continue
        win = [close[x] for x in prev[-60:]]
        out[d] = 100.0 * (win[-1] / max(win) - 1.0)
    return out


def override(S, pull):
    def f(d, leg):
        if leg == "on":
            return S.on_side(d)
        return 0 if pull[int(d)] else S.od_side(d)
    return f


def job(a):
    period, skip = a
    S = G[period + "_S"]
    ks_ = R24.period_ks(S, period)
    kw = dict(KW, side_override=G[period + "_ovr"]) if skip else KW
    res = {}
    for k in ks_:
        r = A.run_eval(S, k, **kw)
        res[k] = (r["result"], r["k_end"], r["days"])
    fin = [v for v in res.values() if v[0] != "open"]
    pas = [v[2] for v in fin if v[0] == "pass"]
    tp = ts = 0
    for off in range(20):                                     # round 36's chain method (r33_simple.job)
        s = start = ks_[0] + off
        last, p = None, 0
        while s in res and res[s][0] != "open":
            p += res[s][0] == "pass"
            last = res[s][1]
            s = res[s][1] + 1
        if last is not None:
            tp, ts = tp + p, ts + last - start + 1
    return dict(period=period, skip=skip, started=len(fin), passed=len(pas), pr=100.0 * len(pas) / len(fin),
                th=100.0 * tp / ts, med=float(np.median(pas)) if pas else float("nan"))


def welch(a, b):
    a, b = np.asarray(a), np.asarray(b)
    return float((a.mean() - b.mean()) / math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)))


def main(fd, fd_nq, fd_cfd, out):
    assert E.OD_K == 0.05
    os.makedirs(out, exist_ok=True)
    lines = ["Round 57, step 1 (PREREG_R57.md): no 09:35 drive when the S&P is 5% or more below its 60-session high", ""]
    rng = np.random.default_rng(57)
    n_plain = n_skip = 0
    for period, dd in (("A", fd), ("NQ", fd_nq), ("CFD", fd_cfd)):
        D = R7.load(dd)
        S = D.S
        k0 = BT.live_mask(D)[1]
        days = [str(np.datetime64(int(d), "D")) for d in S.days]
        if period == "CFD":
            k0 = max(k0, next(k for k, s in enumerate(days) if s >= FIRST_CFD))
        dds = drawdowns(S)
        pull = {d: v <= PULL for d, v in dds.items()}
        G[period + "_S"], G[period + "_k0"], G[period + "_dd"], G[period + "_pull"] = S, k0, dds, pull
        G[period + "_ovr"] = override(S, pull)
        G[period + "_dir"] = dd
        # check: the drawdowns again from the raw S&P bars, 50 random sessions
        pick = [int(S.days[k]) for k in rng.choice(np.arange(k0, len(S.days)), 50, replace=False)]
        pl = plain_drawdowns(dd, pick)
        assert all(abs(pl[d] - dds[d]) < 1e-9 for d in pick), period
        n_plain += len(pick)
        # check: on every pullback session with a drive and no overnight trade the rule takes no trade, as now does
        for k in range(k0, len(S.days)):
            d = S.days[k]
            on = S.on_side(d) != 0 and not A.news_night(d)
            if not pull[int(d)] or on or S.od_side(d) == 0 or A.is_half(d) or np.isnan(S.S[int(d)]["adr"]):
                continue
            a0, a1 = A.EvalAccount(S, **KW), A.EvalAccount(S, **dict(KW, side_override=G[period + "_ovr"]))
            a0.step(d)
            a1.step(d)
            assert a0.trades == 1 and a1.trades == 0 and a1.pnl == 0.0, (period, days[k])
            n_skip += 1
        share = 100.0 * np.mean([pull[int(S.days[k])] for k in range(k0, len(S.days))])
        lines.append(f"{period}: {len(S.days) - k0:,} sessions from {days[k0]}; pullback sessions {share:.1f}%")
    for k in ("S", "k0", "dd", "pull", "ovr", "dir"):
        G["B_" + k] = G["A_" + k]
    lines.append(f"check: the drawdowns computed again from the raw S&P bars agree on {n_plain} random sessions")
    lines.append(f"check: on all {n_skip:,} pullback sessions with a drive and no overnight trade, a fresh evaluation with "
                 f"the rule takes no trade and one without it trades")
    with get_context("fork").Pool(4) as p:
        rows = p.map(job, [(per, sk) for per in ("A", "B", "NQ", "CFD") for sk in (False, True)], chunksize=1)
    by = {(r["period"], r["skip"]): r for r in rows}
    for per, (pr0, th0) in PUBLISHED.items():
        r = by[(per, False)]
        assert (round(r["pr"], 2), round(r["th"], 3)) == (pr0, th0), (per, r)
    lines.append("check: as now reproduces round 37's race in all four periods (A, B, NQ, CFD)")
    lines.append("")
    lines.append("Arm E, the evaluation race (pass rate % / throughput = passes per 100 sessions of chained evaluations):")
    ok_e = True
    for per in ("CFD", "NQ", "A", "B"):
        r0, r1 = by[(per, False)], by[(per, True)]
        sc = (r1["th"] / r0["th"]) * (r1["pr"] / r0["pr"])
        ok = r1["pr"] >= r0["pr"] - 0.5 and r1["th"] >= 0.95 * r0["th"] and sc >= 1.05
        decides = per in ("CFD", "NQ")
        if decides:
            ok_e &= ok
        lines.append(f"  {per}{' (decides)' if decides else ' (information: the idea came from it)'}: as now {r0['pr']:.2f}% / "
                     f"{r0['th']:.3f}; no drive in a pullback {r1['pr']:.2f}% / {r1['th']:.3f}; score {sc:.3f}"
                     + (f" -> {'passes' if ok else 'fails'}" if decides else ""))
    lines.append(f"  arm E: {'PASSES step 1 -> your plan' if ok_e else 'fails step 1'}")
    lines.append("")
    lines.append("Arm F, the funded drive with its pyramid per trade at 1 MNQ (ADR units; costs in): pullback / other")
    W = {"pull": [], "other": []}
    ok_f = True
    for per, (a, b) in FUNDED_PER.items():
        dd = {"CFD": fd_cfd, "NQ": fd_nq}.get(per, fd)
        L.book_legs(dd)                                   # r7_accounts.init(dd, 0.25)
        tr = R56.trades((a, b))[0]["drive"]
        dds = drawdowns(R7_S())
        pv = [v for d, v, _ in tr if dds[int(d)] <= PULL]
        ov = [v for d, v, _ in tr if dds[int(d)] > PULL]
        decides = per in ("CFD", "NQ")
        if decides:
            ok_f &= np.mean(pv) < np.mean(ov)
            W["pull"] += pv
            W["other"] += ov
        lines.append(f"  {per}{'' if decides else ' (information)'}: {np.mean(pv):+.4f} ({len(pv)} trades) / {np.mean(ov):+.4f} "
                     f"({len(ov)}) -> pullback {'below' if np.mean(pv) < np.mean(ov) else 'NOT below'} the others")
    t = welch(W["other"], W["pull"])
    mp = float(np.mean(W["pull"]))
    ok_f = ok_f and mp < 0 and t >= 2.0
    lines.append(f"  pooled CFD + NQ: pullback average {mp:+.4f} ({len(W['pull'])} trades); Welch t (other minus pullback) "
                 f"{t:+.2f} -> arm F {'PASSES step 1 -> your plan' if ok_f else 'fails step 1'}")
    lines.append("")
    lines.append("decision, step 1: " + ("; ".join(x for x, y in (("arm E passes", ok_e), ("arm F passes", ok_f)) if y)
                                         or "neither arm passes; nothing goes to your plan and nothing changes"))
    txt = "\n".join(lines) + "\n"
    open(os.path.join(out, "step1.txt"), "w").write(txt)
    print(txt, flush=True)


def R7_S():
    import r7_accounts as X
    return X.G["D"].S


if __name__ == "__main__":
    main(*sys.argv[1:5])
