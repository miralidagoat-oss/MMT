#!/usr/bin/env python3
"""Round 49 (PREREG_R49.md): which evaluation version has the fewest dry stretches, and does flipping to the inverse in
a dry stretch help (part B1 on the funded book, B2 in your evaluation)?

usage: ONR_OD_K=0.05 python3 -I r49_dry.py MNQ_DIR NQ1719_DIR CFD5_DIR OUT_DIR
  MNQ_DIR: data_es (your MNQ file with the S&P 500 futures input, to Nov 20 2026); NQ1719_DIR: the NQ futures 2017-19;
  CFD5_DIR: round 37's 5-minute Nasdaq CFD 2011-16.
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
import r26_pro as R26  # noqa: E402
import r31_timing as R31  # noqa: E402
import r33_simple as R33  # noqa: E402
import r36_r7legs as R36  # noqa: E402
import r44_lit as L  # noqa: E402

R7 = R36.R7
KW = R36.KW
DRY = 15
FOLDERS = ("MNQ", "NQ", "CFD")
PERIODS = ("A", "B", "NQ", "CFD")
FLIPS = [(X, ex) for X in (10, 20, 60) for ex in ("E1", "E2")]
VERSIONS = ["as now", "add-on", "N1", "S1", "T1", "N1 + T1", "Pro P0"] + [f"flip X{X} {ex}" for X, ex in FLIPS]
G = {}


def dstr(d):
    return str(np.datetime64(int(d), "D"))


def side_of(S, d, leg):
    return S.on_side(d) if leg == "on" else S.od_side(d)


# ---------------------------------------------------------------- the regime (your flip idea)
def regime(p_norm, p_inv, X, exit_rule):
    """flipped[t]: session t trades the inverse. Decided from sessions before t only. Into a dry stretch: the rolling sum
    of the last X normal results crosses below 0 (it must have been at 0 or above since the last flip began). Back:
    E1 the flip's own running result since it began is below 0; E2 the rolling sum is back at 0 or above."""
    n = len(p_norm)
    c = np.concatenate([[0.0], np.cumsum(p_norm)])
    flipped = np.zeros(n, bool)
    state, armed, fp = False, False, 0.0
    for t in range(n):
        roll = c[t] - c[t - X] if t >= X else None
        if state and ((exit_rule == "E1" and fp < 0) or (exit_rule == "E2" and roll is not None and roll >= 0)):
            state = False
        if roll is not None and roll >= 0:
            armed = True
        if not state and armed and roll is not None and roll < 0:
            state, armed, fp = True, False, 0.0
        flipped[t] = state
        if state:
            fp += p_inv[t]
    return flipped


def regime_plain(p_norm, p_inv, X, exit_rule):
    """the same rule written again: an explicit list of past results, no cumulative sums"""
    out, hist = [], []
    flipping, seen_nonneg, flip_sum = False, False, 0.0
    for t in range(len(p_norm)):
        r = sum(hist[-X:]) if len(hist) >= X else None
        if flipping:
            if exit_rule == "E1" and flip_sum < 0:
                flipping = False
            if exit_rule == "E2" and r is not None and r >= 0:
                flipping = False
        if r is not None and r >= 0:
            seen_nonneg = True
        if (not flipping) and seen_nonneg and r is not None and r < 0:
            flipping, seen_nonneg, flip_sum = True, False, 0.0
        out.append(flipping)
        if flipping:
            flip_sum += float(p_inv[t])
        hist.append(float(p_norm[t]))
    return np.array(out, bool)


# ---------------------------------------------------------------- evaluation versions
class FlipEval(A.EvalAccount):
    """account.EvalAccount as now, the trade's side reversed on the regime's flipped sessions"""

    def __init__(self, S, flipped=None, pos=None, **kw):
        super().__init__(S, side_override=self._side, **kw)
        self.flipped, self.pos = flipped, pos

    def _side(self, d, leg):
        s = side_of(self.S, d, leg)
        return -s if self.flipped is not None and self.flipped[self.pos[int(d)]] else s


def run_acct(acct, S, k0):
    for k in range(k0, len(S.days)):
        res = acct.step(S.days[k])
        if res == "dead":
            return "fail", k - 1
        if res is not None:
            return res, k
    return "open", len(S.days) - 1


def job(a):
    folder, version = a
    g = G[folder]
    S, D, idx, noise = g["S"], g["D"], g["idx"], g["noise"]
    out = {}
    for k in g["ks"]:
        if version == "as now":
            r = A.run_eval(S, k, **KW)
            out[k] = (r["result"], r["k_end"])
        elif version == "add-on":
            r = A.run_eval(S, k, **dict(KW, cons=0.5))
            out[k] = (r["result"], r["k_end"])
        elif version == "N1":
            out[k] = R36.run_one(S, idx, D, noise, k, R36.MODES[1])[:2]
        elif version == "S1":
            out[k] = R33.run_one(S, D, idx, k, "S1 failed-drive reversal")[:2]
        elif version == "Pro P0":
            out[k] = R26.run_one(S, k, 25, "P0 Pro, book with the whole target")[:2]
        elif version == "flip off":
            out[k] = run_acct(FlipEval(S, flipped=None, pos=g["pos"], **KW), S, k)
        else:
            X, ex = version.split()[1:]
            fl = g["flip_regime"][(int(X[1:]), ex)]
            out[k] = run_acct(FlipEval(S, flipped=fl, pos=g["pos"], **KW), S, k)
    return folder, version, out


# ---------------------------------------------------------------- the dry-stretch measure
def dry_stats(res, ks):
    """res {start index: (result, end index)} over the starts ks (in order)"""
    fin = [(k, res[k]) for k in ks if res[k][0] != "open"]
    passes = sorted({ke for _, (r, ke) in fin if r == "pass"})
    gaps = np.diff(passes) if len(passes) > 1 else np.array([], int)
    span = ks[-1] - ks[0] + 1
    dry = gaps[gaps >= DRY]
    runs, cur = [], 0
    for _, (r, _) in fin:
        if r == "fail":
            cur += 1
        else:
            if cur:
                runs.append(cur)
            cur = 0
    if cur:
        runs.append(cur)
    return dict(started=len(fin), passed=sum(r == "pass" for _, (r, _) in fin),
                dry_per250=len(dry) * 250.0 / span, dry_share=float(dry.sum()) / span if len(dry) else 0.0,
                longest_gap=int(gaps.max()) if len(gaps) else span, fail_runs15_per250=sum(x >= DRY for x in runs) * 250.0 / max(len(fin), 1),
                span=span)


def dry_stats_plain(res, ks):
    """the dry stretches written again: walk the sessions one by one, counting the sessions since the last pass"""
    pass_days = set(ke for k in ks for (r, ke) in [res[k]] if r == "pass")
    last, count, inside = None, 0, 0
    for s in range(min(ks), max(max(pass_days, default=0), max(ks)) + 1):
        if s in pass_days:
            if last is not None and s - last >= DRY:
                count += 1
                inside += s - last
            last = s
    span = max(ks) - min(ks) + 1
    return count * 250.0 / span, inside / span


# ---------------------------------------------------------------- main
def main(fd, fd_nq, fd_cfd, out):
    assert E.OD_K == 0.05 and A.COMM_RT == 1.0
    os.makedirs(out, exist_ok=True)
    lines = ["Round 49 (PREREG_R49.md)", ""]
    book = {}
    for folder, dd, per in (("MNQ", fd, ("2019-12-01", "2026-11-20")), ("NQ", fd_nq, ("2017-01-01", "2019-06-30")),
                            ("CFD", fd_cfd, ("2011-01-01", "2016-12-31"))):
        # the funded book's daily series (round 44 / 47), for B1
        b = L.book_legs(dd)
        s_ = L.in_period(b["book: all three"], per)
        days_b = np.array(sorted(s_), np.int64)
        book[folder] = (days_b, np.array([s_[int(d)] for d in days_b]))
        if folder == "MNQ":
            sh = L.sharpe(list(L.in_period(b["book: all three"], ("2019-12-01", "2026-11-13")).values()))
            assert f"{sh:.2f}" == "1.86", sh
        D = R7.load(dd)
        S = D.S
        k0 = BT.live_mask(D)[1]
        days = [int(d) for d in S.days]
        if folder == "CFD":
            k0 = max(k0, next(k for k, d in enumerate(days) if dstr(d) >= "2011-01-03"))
        ks = list(range(k0, len(days)))
        g = dict(S=S, D=D, idx={int(d): i for i, d in enumerate(D.days)}, noise=R36.noise_entries(D), ks=ks,
                 pos={d: k for k, d in enumerate(days)}, days=days)
        g["t1"] = R31.allowed(S)["T1 $600 under the high"]
        # the evaluation's day series for B2: a fresh evaluation's first day, normal and flipped, every session
        x = np.zeros(len(days))
        y = np.zeros(len(days))
        for k in range(len(days)):
            a0 = A.EvalAccount(S, **KW)
            a0.step(S.days[k])
            x[k] = a0.pnl
            a1 = FlipEval(S, flipped=np.ones(len(days), bool), pos=g["pos"], **KW)
            a1.step(S.days[k])
            y[k] = a1.pnl
        g["x"], g["y"] = x, y
        g["flip_regime"] = {}
        for X, ex in FLIPS:
            r1 = regime(x, y, X, ex)
            assert np.array_equal(r1, regime_plain(x, y, X, ex)), (folder, X, ex)
            g["flip_regime"][(X, ex)] = r1
        G[folder] = g
        print(f"{folder}: {len(days)} sessions {dstr(days[0])} - {dstr(days[-1])}, starts from {dstr(days[k0])}", flush=True)
    lines.append("check: the regime written again in plain Python gives the same flipped sessions for all 6 candidates in "
                 "every folder (evaluation series); round 44's MNQ Sharpe +1.86 reproduced from the book's daily series")

    jobs = [(f, v) for f in FOLDERS for v in VERSIONS if v not in ("T1", "N1 + T1")] + [(f, "flip off") for f in FOLDERS]
    with get_context("fork").Pool(4) as p:
        got = p.map(job, jobs, chunksize=1)
    res = {(f, v): o for f, v, o in got}
    for f in FOLDERS:
        assert res[(f, "flip off")] == res[(f, "as now")], f
    lines.append("check: the flipped evaluation with the flip off equals as now on every start of every folder; as now "
                 "is account.run_eval itself")

    def period_ks(period):
        f = "MNQ" if period in ("A", "B") else period
        g = G[f]
        ks = g["ks"]
        if period == "A":
            ks = [k for k in ks if dstr(g["days"][k]) < R24.SPLIT]
        elif period == "B":
            ks = [k for k in ks if dstr(g["days"][k]) >= R24.SPLIT]
        return f, ks

    stats = {}
    for period in PERIODS:
        f, ks = period_ks(period)
        t1 = G[f]["t1"]
        for v in VERSIONS:
            if v == "T1":
                r_, kk = res[(f, "as now")], [k for k in ks if t1[k]]
            elif v == "N1 + T1":
                r_, kk = res[(f, "N1")], [k for k in ks if t1[k]]
            else:
                r_, kk = res[(f, v)], ks
            st = dry_stats(r_, kk)
            p1, p2 = dry_stats_plain(r_, kk)
            assert abs(p1 - st["dry_per250"]) < 1e-9 and abs(p2 - st["dry_share"]) < 1e-9, (period, v)
            stats[(period, v)] = st
    lines.append("check: the dry stretches written again (session by session) agree with the main measure everywhere")

    # reproduce the earlier rounds' pass counts
    want = {("A", "as now"): (762, 312), ("B", "as now"): (1025, 447), ("NQ", "as now"): (628, 252), ("CFD", "as now"): (1517, 602),
            ("A", "add-on"): (762, 327), ("B", "add-on"): (1025, 453), ("NQ", "add-on"): (628, 260),
            ("A", "N1"): (762, 319), ("B", "N1"): (1025, 515), ("NQ", "N1"): (628, 239), ("CFD", "N1"): (1517, 587),
            ("A", "S1"): (762, 283), ("B", "S1"): (1025, 433), ("NQ", "S1"): (628, 291),
            ("A", "T1"): (527, 230), ("B", "T1"): (764, 375), ("NQ", "T1"): (405, 129),
            ("A", "Pro P0"): (762, 355), ("B", "Pro P0"): (1025, 466), ("NQ", "Pro P0"): (633, 260)}
    bad = {k: (stats[k]["started"], stats[k]["passed"], w) for k, w in want.items() if (stats[k]["started"], stats[k]["passed"]) != w}
    assert not bad, bad
    lines.append(f"check: the earlier rounds' started / passed counts reproduced exactly in all {len(want)} cells (rounds 26, "
                 f"28, 31, 33, 36, 37)")

    # table and part A / B2 decision
    rows = []
    lines.append("")
    lines.append(f"Dry stretches ({DRY}+ sessions with no evaluation passing) per 250 sessions; share of sessions inside them; "
                 f"longest gap; pass rate. Periods: A (2019-22), B (2022-26), NQ 2017-19, CFD 2011-16")
    for v in VERSIONS:
        cells = []
        for period in PERIODS:
            st = stats[(period, v)]
            cells.append(f"{period} {st['dry_per250']:.2f} ({100 * st['dry_share']:.0f}%, {st['longest_gap']}, "
                         f"{100 * st['passed'] / st['started']:.1f}%)")
            rows.append(dict(version=v, period=period, **{k: (round(x, 4) if isinstance(x, float) else x) for k, x in st.items()}))
        lines.append(f"  {v}: " + "; ".join(cells))
    with open(os.path.join(out, "dry_stretches.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    qual = [v for v in VERSIONS if v != "as now" and all(stats[(p, v)]["dry_per250"] <= 0.7 * stats[(p, "as now")]["dry_per250"]
                                                         for p in PERIODS)]
    lines.append(f"decision, parts A and B2: {len(qual)} version(s) have at most 70% of as-now's dry stretches in all four "
                 f"periods" + (": " + ", ".join(qual) + " -> your plan (rule 3) comes next" if qual else " -> nothing changes"))

    # B1: the funded book
    lines.append("")
    lines.append("B1, the flip on the funded book (net in ADR units at 1 MNQ; the flipped trades' extra costs ignored):")
    b1 = {}
    for f in FOLDERS:
        days_b, p = book[f]
        for X, ex in FLIPS:
            fl = regime(p, -p, X, ex)
            assert np.array_equal(fl, regime_plain(p, -p, X, ex))
            b1[(f, X, ex)] = (days_b, np.where(fl, -p, p), fl)
    tot = {}
    for period in PERIODS:
        f = "MNQ" if period in ("A", "B") else period
        days_b, p = book[f]
        m = np.ones(len(days_b), bool)
        if period == "A":
            m = np.array([dstr(d) < R24.SPLIT for d in days_b])
        elif period == "B":
            m = np.array([dstr(d) >= R24.SPLIT for d in days_b])
        tot[(period, "plain")] = float(p[m].sum())
        for X, ex in FLIPS:
            _, q, fl = b1[(f, X, ex)]
            tot[(period, X, ex)] = float(q[m].sum())
            plain_loop = 0.0
            for i in np.flatnonzero(m):
                plain_loop += -p[i] if fl[i] else p[i]
            assert abs(plain_loop - tot[(period, X, ex)]) < 1e-9
            tot[(period, X, ex, "share")] = float(fl[m].mean())
    lines.append("  plain book: " + ", ".join(f"{p_} {tot[(p_, 'plain')]:+.2f}" for p_ in PERIODS))
    for X, ex in FLIPS:
        lines.append(f"  flip X{X} {ex}: " + ", ".join(f"{p_} {tot[(p_, X, ex)]:+.2f} ({100 * tot[(p_, X, ex, 'share')]:.0f}% flipped)"
                                                   for p_ in PERIODS))
    best = max(FLIPS, key=lambda c: tot[("A", c[0], c[1])])
    if tot[("A", best[0], best[1])] <= tot[("A", "plain")]:
        lines.append("  decision B1: no flip beats the plain book on half A -> nothing changes")
    else:
        ok = all(tot[(p_, best[0], best[1])] > tot[(p_, "plain")] for p_ in ("B", "NQ", "CFD"))
        lines.append(f"  decision B1: pick flip X{best[0]} {best[1]} (half A {tot[('A', best[0], best[1])]:+.2f} against "
                     f"{tot[('A', 'plain')]:+.2f}) -> " + ("CONFIRMED (your plan comes next)" if ok else "fails confirmation"))
    lines.append("check: B1's totals summed again session by session agree; its regime written again agrees")
    txt = "\n".join(lines) + "\n"
    open(os.path.join(out, "decision.txt"), "w").write(txt)
    print(txt, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:5])
