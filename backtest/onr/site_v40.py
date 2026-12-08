#!/usr/bin/env python3
"""Website v40 (Dec 8 2026): v39's 39 files (site_v39.py) plus a Research page: rounds 10 to 14, and the evaluation
trade's losing streaks, dry stretches, next trades and evaluation starts (round 14's files).

usage: python3 -I site_v40.py OUT_DIR PAGE_DIR
  OUT_DIR   the 7 CSV files the Research page attaches (results_mnq_dec2/results_site_v40)
  PAGE_DIR  the page (site_v40): v39's index.html with the Research tab added; app.js and onr.css as v39's
Every figure is read or computed from a committed result file:
  results_be_r10 (round 10), results_env_r11 (11), results_mae_r12 (12), results_corr_r13 (13), results_all_r14 (14).
Checks (asserted before anything is written):
  - each derived table is computed a second way: the next trade (pandas shift / a loop), the losing streaks (round 14's
    table / runs counted from its trades), the dry stretches (round 14's table / new highs of the trades' running
    total), the evaluation starts (pandas / a loop);
  - the README's typed figures for rounds 10 to 14 equal these files' values as the README rounds them;
  - every number the page names in tests_numbers.csv is used by the page, and every one the page uses is here.
"""
import csv
import itertools
from decimal import ROUND_HALF_UP, Decimal
import os
import re
import shutil
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results_mnq_dec2")
CUT = "2022-12-01"
END = "2026-11-20"
PERIOD = {"A": "Dec 2019 to Nov 2022", "B": "Dec 2022 to Nov 2026"}
README = re.sub(r"\s+", " ", open(os.path.join(HERE, "README.md"), encoding="utf-8").read())
DUET = re.sub(r"\s+", " ", open(os.path.join(HERE, "..", "..", "claude_duet", "README.md"), encoding="utf-8").read())


def need(text, where=README):
    """A typed figure: the README (or the hand-off) must say exactly this."""
    assert re.sub(r"\s+", " ", text) in where, f"not in the README as typed: {text!r}"


def r0(x):
    """Whole dollars, half away from zero, from the value to the cent (so -1,651.50 is -1,652 whatever float noise)."""
    return int(Decimal(f"{x:.2f}").quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def rh(x, nd):
    """Half-up rounding to nd decimals of the value as written (0.125 -> 0.13, as the README and the page round it)."""
    return float(Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


def usd(v):
    return f"${v:,.0f}" if v >= 0 else f"-${-v:,.0f}"


def rd(*p):
    return pd.read_csv(os.path.join(RES, *p))


def half(dates):
    d = pd.Series(dates).astype(str)
    assert (d <= END).all()
    return np.where(d < CUT, "A", "B")


# ------------------------------------------------------------------------------------------------ rounds 10 to 14
def tests_numbers():
    N = []

    def add(i, v, unit, note):
        N.append(dict(id=i, value=v, unit=unit, note=note))

    # round 10: break-even stops (legs at 1 MNQ: overnight + IB + ORB; the plan's 52 held-out starts)
    legs = rd("results_be_r10", "legs.csv")
    lg = legs[legs.leg == "on+ib+F1"].set_index("version")["net_all"]
    plan = rd("results_be_r10", "plan_summary.csv").set_index("version")
    r10 = [lg["as built"], lg["BE 0.5R next"], lg["BE 1R next"]]
    p10 = [plan.loc[v, "held-out 3y after tax median"] for v in ("as built", "BE 0.5R next", "BE 1R next")]
    need(f"made {usd(r10[0])} as built, {usd(r10[1])} at 0.5R and {usd(r10[2])} at 1R (main bar rule)")
    need(f"of {usd(p10[0])} as built, {usd(p10[1])} at 0.5R and {usd(p10[2])} at 1R")
    assert all(lg[v] < lg["as built"] for v in lg.index if v.startswith("BE") and v.split()[1] in ("0.5R", "1R", "1.5R", "2R"))
    for k, v, n in zip(("built", "05", "1"), r10, ("as built", "break-even at 0.5R", "break-even at 1R")):
        add(f"r10_legs_{k}", r0(float(v)), "usd", f"round 10: overnight + IB + ORB at 1 MNQ, Dec 2019 - Nov 2026, {n}")
    for k, v, n in zip(("built", "05", "1"), p10, ("as built", "break-even at 0.5R", "break-even at 1R")):
        add(f"r10_plan_{k}", int(v), "usd", f"round 10: the plan's 52 held-out starts, typical 3 years after tax, {n}")

    # round 11: the volatility envelope (VXN against the ADR as the scale of the moves; trading rules)
    h1 = rd("results_env_r11", "h1_scale.csv")
    pv = {w: float(h1[(h1.window == w) & (h1.proxy == "RV") & (h1.half == "B")]["p_ADR"].iloc[0]) for w in ("ON", "OPEN", "DRIVE")}
    need(f"(p {pv['ON']:.3f} and {pv['OPEN']:.3f}). It did not do so for the drive trade's window (p {pv['DRIVE']:.2f})")
    add("r11_p_night", f"{pv['ON']:.3f}", "raw", "round 11: p, VXN against the ADR, the night's move, Dec 2022 - Nov 2026")
    add("r11_p_open", f"{pv['OPEN']:.3f}", "raw", "round 11: p, the first half hour's move")
    add("r11_p_drive", f"{pv['DRIVE']:.2f}", "raw", "round 11: p, the drive trade's window")
    h5 = rd("results_env_r11", "h5_trading.csv")
    h5 = h5[h5.slip_ticks == 0].set_index(["variant", "half"])["evaltrade_net"]
    ch = {(v, h): r0(float(h5[(v, h)] - h5[("as built", h)])) for v in ("(a) drive trigger on the envelope",
                                                                          "(b) VXN as the scale everywhere") for h in "AB"}
    a, b = "(a) drive trigger on the envelope", "(b) VXN as the scale everywhere"
    need(f"made {usd(-ch[(a, 'A')])} less on the evaluation trade in 2019–22 and {usd(-ch[(a, 'B')])} less in 2022–26")
    need(f"VXN as the scale everywhere made {usd(-ch[(b, 'A')])} and {usd(-ch[(b, 'B')])} less there")
    for (v, h), x in ch.items():
        add(f"r11_{v[1]}_{h}", x, "usd", f"round 11: change on the evaluation trade, {v}, {PERIOD[h]}")

    # round 12: stops at the winners' 90% MAE line
    prof = rd("results_mae_r12", "mae_profile.csv")
    w = prof[prof.leg.isin(["evaluation overnight", "evaluation drive"]) & (prof.group == "winners")]["mae_adr_p50"]
    lo, hi = rh(w.min(), 2), rh(w.max(), 2)
    need("winners went a median 0.13 ADR against you")
    assert lo == 0.13 and hi in (0.13, 0.14), (lo, hi)
    st = rd("results_mae_r12", "mae_stops.csv").set_index("leg")["q90 (ADR)"]
    q_on, q_od = rh(st["evaluation overnight"], 2), rh(st["evaluation drive"], 2)
    need(f"90% of them stayed within {q_on:.2f} ADR overnight and {q_od:.2f} ADR on the drive")
    ev = rd("results_mae_r12", "evals.csv")
    et = ev[(ev.measure == "evaluation trade (25K bracket, every session)") & (ev.slip_ticks == 0)].set_index("version")
    e12 = {h: r0(float(et.loc["q90", f"net_{h}"] - et.loc["as built", f"net_{h}"])) for h in "AB"}
    need(f"{usd(-e12['A'])} less on the evaluation trade in 2019–22 and {usd(-e12['B'])} less in 2022–26")
    l25 = ev[(ev.measure == "Lucid 25K evaluation (40%)") & (ev.slip_ticks == 0)].set_index(["version", "half"])["passes_per_100_sessions"]
    pp = {(v, h): rh(l25[(v, h)], 2) for v in ("as built", "q90") for h in "AB"}
    need(f"fell from {pp[('as built', 'A')]:.2f} to {pp[('q90', 'A')]:.2f} and from {pp[('as built', 'B')]:.2f} to {pp[('q90', 'B')]:.2f}")
    add("r12_win_lo", lo, "ratio", "round 12: the evaluation trade's winners, median MAE / ADR, lowest of 4 (overnight / drive, 2 halves)")
    add("r12_win_hi", hi, "ratio", "round 12: the same, highest of 4")
    add("r12_q90_on", q_on, "ratio", "round 12: 90% of the overnight evaluation trade's winners stayed within (ADR)")
    add("r12_q90_od", q_od, "ratio", "round 12: the same on the drive")
    for h in "AB":
        add(f"r12_eval_{h}", e12[h], "usd", f"round 12: change on the evaluation trade with the 90% stop, {PERIOD[h]}")
        add(f"r12_pass_{h}_built", pp[("as built", h)], "ratio", f"round 12: Lucid 25K passes per 100 sessions of one slot, as built, {PERIOD[h]}")
        add(f"r12_pass_{h}_q90", pp[("q90", h)], "ratio", f"round 12: the same with the 90% stop, {PERIOD[h]}")

    # round 13: each trade against about 60 things known before entry
    sc = rd("results_corr_r13", "scan.csv")
    t13 = int(sc.tested.sum())
    s13 = int((sc.screened == True).sum())  # noqa: E712
    m13 = int((sc.major == True).sum())  # noqa: E712
    need(f"{t13} pairs were tested. {s13} passed the screen in 2019–22, where about {round(0.05 * t13)} would pass by chance. {m13} held up in 2022–26")
    add("r13_pairs", t13, "count", "round 13: pairs tested")
    add("r13_screened", s13, "count", "round 13: passed the Dec 2019 - Nov 2022 screen")
    add("r13_chance", round(0.05 * t13), "count", "round 13: about this many would pass by chance (5%)")
    add("r13_major", m13, "count", "round 13: held in Dec 2022 - Nov 2026")

    # round 14: everything against everything
    pr = rd("results_all_r14", "pairs.csv")
    nd = pr[pr.definitional == False]  # noqa: E712
    disc = nd[nd.screened == True]  # noqa: E712
    major = disc[disc.major == True]  # noqa: E712
    fnd = major[major.finding == True]  # noqa: E712
    how = fnd[~fnd.b.isin(["won", "size-free result", "passed", "failed", "sessions used", "trades"])]
    need(f"{len(pr):,} pairs. {len(disc)} passed the screen in 2019–22, where about {round(0.05 * len(nd))} would pass by chance. {len(major)} held up in 2022–26")
    need(f"{len(fnd)} were something known in advance predicting a size-free outcome. {len(how)} are about a trade's range")
    tr = rd("results_all_r14", "trades.csv")
    on = tr[tr.table == "eval overnight"].copy()
    on["h"] = half(on.date)
    w0 = {(h, s): 100 * float(on[(on.h == h) & (on.long == s)]["won"].mean()) for h in "AB" for s in (1, 0)}
    wr = {key: round(v, 1) for key, v in w0.items()}
    need(f"longs won {w0[('A', 1)]:.0f}% / {w0[('B', 1)]:.0f}% of the time and its shorts {w0[('A', 0)]:.0f}% / {w0[('B', 0)]:.0f}%")
    p25 = pr[(pr.table == "25K evaluations") & (pr.a == "last 5 sessions' evaluation trade $") & (pr.b == "passed")].iloc[0]
    assert bool(p25.finding)
    ev14 = rd("results_all_r14", "evals.csv")
    e25 = ev14[ev14.table == "25K evaluations"].dropna(subset=["last 5 sessions' evaluation trade $", "passed"]).copy()
    e25["h"] = half(e25.date)
    xa = e25[e25.h == "A"]["last 5 sessions' evaluation trade $"]
    c1, c2 = np.quantile(xa, 1 / 3), np.quantile(xa, 2 / 3)
    for h in "AB":   # the scan's thirds, a second way, from the file's values (rounded to 6 decimals)
        x = e25[e25.h == h]
        # several evaluations share the 5-session total at the bottom cut (-$206), and in the scan's unrounded totals
        # float noise puts 3 of them on the other side: the bottom third's rate differs by 0.3 points, nothing else
        assert abs(x[x["last 5 sessions' evaluation trade $"] <= c1].passed.mean() - p25[f"{h}_low_mean"]) < 0.004
        assert abs(x[x["last 5 sessions' evaluation trade $"] > c2].passed.mean() - p25[f"{h}_high_mean"]) < 1e-4
    hp = {f"{h}_{g}": 100 * float(p25[f"{h}_{g}_mean"]) for h in "AB" for g in ("low", "high")}
    need(f"(above +${c2:,.0f}) passed {hp['A_high']:.0f}% / {hp['B_high']:.0f}% of the time, and one started after a weak 5 "
         f"(−${-c1:,.0f} or less) {hp['A_low']:.0f}% / {hp['B_low']:.0f}%")
    for k, v, u, n in (("pairs", len(pr), "count", "pairs"), ("screened", len(disc), "count", "passed the screen (not definitional)"),
                       ("chance", round(0.05 * len(nd)), "count", "about this many by chance"), ("major", len(major), "count", "held"),
                       ("findings", len(fnd), "count", "known in advance -> a size-free outcome"),
                       ("range", len(how), "count", "of them about a trade's range, length or ending")):
        add(f"r14_{k}", v, u, f"round 14: {n}")
    for h in "AB":
        add(f"r14_long_{h}", wr[(h, 1)], "pct", f"round 14: overnight evaluation trade, longs won, {PERIOD[h]}")
        add(f"r14_short_{h}", wr[(h, 0)], "pct", f"round 14: shorts won, {PERIOD[h]}")
        add(f"r14_weak_{h}", round(100 * float(p25[f"{h}_low_mean"]), 1), "pct", f"round 14: 25K passed after a weak 5 sessions, {PERIOD[h]}")
        add(f"r14_strong_{h}", round(100 * float(p25[f"{h}_high_mean"]), 1), "pct", f"round 14: 25K passed after a strong 5 sessions, {PERIOD[h]}")
    add("r14_weak_cut", r0(float(c1)), "usd", "round 14: a weak 5 sessions: this much or less (half A's bottom third)")
    add("r14_strong_cut", r0(float(c2)), "usd", "round 14: a strong 5 sessions: above this (half A's top third)")
    return N


# ------------------------------------------------------------------------------------------------ the evaluation trade
def eval_trade():
    """The evaluation trade as the user trades it: one bracket a session, overnight or on the drive, in session order."""
    tr = rd("results_all_r14", "trades.csv")
    ev = tr[tr.table.isin(["eval overnight", "eval drive"])].sort_values("session number").reset_index(drop=True)
    assert ev["session number"].is_unique
    ev["h"] = half(ev.date)
    return ev


def next_trade(ev):
    w = (ev["$"] > 0).astype(int).to_numpy()
    prev = pd.Series(w).shift(1)                                                          # way 1: pandas
    run1 = pd.Series(1 - w).groupby((pd.Series(w) == 1).cumsum()).cumsum().shift(1).fillna(0).astype(int).to_numpy()
    run2, k = [], 0                                                                       # way 2: a loop
    for x in w:
        run2.append(k)
        k = 0 if x == 1 else k + 1
    assert np.array_equal(run1, np.array(run2))
    ev = ev.assign(prev_won=prev, run=run2)
    rows = []
    for h in "AB":
        x = ev[(ev.h == h) & ev.prev_won.notna()]
        for key, lab, m in (("win", "a win", x.prev_won == 1), ("loss", "a loss", x.prev_won == 0),
                            ("loss2", "2 losses in a row", x.run == 2), ("loss3", "3 or more losses in a row", x.run >= 3)):
            s = x[m]
            rows.append(dict(id=f"{h}|{key}", period=PERIOD[h], after=lab, trades=len(s),
                             won_pct=round(100 * float((s["$"] > 0).mean()), 1), mean_usd=r0(float(s["$"].mean()))))
    r = {x["id"]: x for x in rows}
    need(f"won {r['B|win']['won_pct']}% after a win, {r['B|loss']['won_pct']}% after a loss, {r['B|loss2']['won_pct']}% after 2 losses in a row and {r['B|loss3']['won_pct']}% after 3 or more in 2022–26")
    return rows


def losing_streaks(ev):
    sk = rd("results_all_r14", "streaks.csv")
    # second way: runs of losing trades ($ <= 0) counted from the trades
    pn, dt = ev["$"].to_numpy(), ev.date.astype(str).to_numpy()
    runs = []
    for lost, g in itertools.groupby(range(len(pn)), key=lambda j: pn[j] <= 0):
        g = list(g)
        if lost:
            runs.append((dt[g[0]], len(g), float(pn[g].sum())))
    assert [r[1] for r in runs] == list(sk["length (trades)"]), "streak lengths differ"
    assert np.allclose([r[2] for r in runs], sk["$ lost"]), "streak $ differ"
    sk["h"] = half(sk.date)
    rows = []
    for key, x in (("all", sk), ("A", sk[sk.h == "A"]), ("B", sk[sk.h == "B"])):
        L = x["length (trades)"]
        lw = x.loc[L.idxmax()]
        rows.append(dict(id=key, period="Dec 2019 to Nov 2026" if key == "all" else PERIOD[key], streaks=len(x),
                         one_pct=round(100 * float((L == 1).mean()), 1), two_pct=round(100 * float((L == 2).mean()), 1),
                         three_pct=round(100 * float((L == 3).mean()), 1), four_plus_pct=round(100 * float((L >= 4).mean()), 1),
                         longest=int(L.max()), longest_start=str(lw.date)[:10], longest_sessions=int(lw["sessions spanned"]),
                         longest_lost_usd=r0(float(lw["$ lost"])),
                         median_cost_usd=-r0(float(x["$ lost"].median())), p90_cost_usd=-r0(float(x["$ lost"].quantile(0.1))),
                         worst_cost_usd=-r0(float(x["$ lost"].min()))))
    a = rows[0]
    need(f"{a['one_pct']:.0f}% one trade, {a['two_pct']:.0f}% two, {a['three_pct']:.0f}% three, {a['four_plus_pct']:.0f}% four or more. The longest: {a['longest']} from Apr 9 2026 ({a['longest_sessions']} sessions, −{usd(-a['longest_lost_usd'])})")
    assert (round(a["one_pct"]), round(a["two_pct"]), round(a["three_pct"]), round(a["four_plus_pct"])) == (58, 24, 10, 7)
    assert a["longest_start"] == "2026-04-09"
    return rows


def dry_stretches(ev):
    sx = rd("results_all_r14", "stretches.csv")
    s = sx[sx.table == "evaluation trade dry stretches"].copy()
    # second way: strict new highs (above 0 and every earlier value) of the trades' running total, by session number
    c = ev["$"].cumsum().to_numpy()
    sn = ev["session number"].to_numpy()
    hi = [j for j in range(len(c)) if c[j] > max(0.0, c[:j].max() if j else 0.0)]
    assert sorted(np.diff(sn[hi]).tolist()) == sorted(s["length (sessions)"].astype(int).tolist()), "lengths differ"
    assert np.allclose(sorted(c[a] - c[a:b].min() for a, b in zip(hi[:-1], hi[1:])), sorted(s["depth ($)"])), "depths differ"
    s["h"] = half(s.date)
    rows = []
    for key, x in (("all", s), ("A", s[s.h == "A"]), ("B", s[s.h == "B"])):
        L = x["length (sessions)"]
        rows.append(dict(id=key, period="Dec 2019 to Nov 2026" if key == "all" else PERIOD[key], stretches=len(x),
                         median_sessions=int(rh(L.median(), 0)), p75_sessions=int(rh(L.quantile(0.75), 0)),
                         p90_sessions=int(rh(L.quantile(0.9), 0)),
                         longest_sessions=int(L.max()), ge10_pct=round(100 * float((L >= 10).mean()), 1),
                         ge20_pct=round(100 * float((L >= 20).mean()), 1)))
    a = rows[0]
    need(f"median {a['median_sessions']:.0f} sessions, 90% within {a['p90_sessions']:.0f}; {a['ge10_pct']:.0f}% lasted 10 sessions or more and {a['ge20_pct']:.0f}% 20 or more")
    # the longest one, and the 25K evaluations started inside it
    top = s.loc[s["length (sessions)"].idxmax()]
    k0 = int(top["session number"]) - 1
    k1 = k0 + int(top["length (sessions)"])
    inside = ev[(ev["session number"] > k0) & (ev["session number"] <= k1)]
    end = ev[ev["session number"] == k1]
    assert len(end) == 1 and end["$"].iloc[0] > 0
    e14 = rd("results_all_r14", "evals.csv")
    e25 = e14[e14.table == "25K evaluations"]
    m = (e25["session number"] > k0) & (e25["session number"] <= k1)
    restB = e25[~m & (e25.date >= CUT)]
    longest = dict(id="longest", start=str(top.date)[:10], end=str(end.date.iloc[0])[:10], sessions=int(top["length (sessions)"]),
                   trades=len(inside), won_pct=round(100 * float((inside["$"] > 0).mean()), 1), mean_usd=r0(float(inside["$"].mean())),
                   depth_usd=r0(float(top["depth ($)"])), low_after_sessions=int(top["sessions to the low"]),
                   evals_inside=int(m.sum()), passed_inside_pct=round(100 * float(e25[m].passed.mean()), 1),
                   passed_rest_pct=round(100 * float(restB.passed.mean()), 1))
    L = longest
    need(f"{L['sessions']} sessions, Apr 21 2023 – Nov 21 2024 ({L['trades']} trades, {L['won_pct']}% won, +${L['mean_usd']} a trade on average, ${L['depth_usd']:,} down at its low {L['low_after_sessions']} sessions in)")
    need(f"passed {L['passed_inside_pct']}% ({L['evals_inside']}) against {L['passed_rest_pct']}% in the rest of 2022–26")
    assert (L["start"], L["end"]) == ("2023-04-21", "2024-11-21")
    return rows, [longest]


def eval_start():
    e14 = rd("results_all_r14", "evals.csv")
    e = e14[e14.table == "25K evaluations"].copy()
    e["h"] = half(e.date)
    buckets = (("first day $", "First day", (("lost", "a losing first day", lambda v: v < 0), ("zero", "no trade or $0", lambda v: v == 0),
                                              ("won", "a winning first day", lambda v: v > 0))),
               ("first 3 sessions $", "First 3 sessions", (("neg", "below $0", lambda v: v < 0), ("zero", "$0", lambda v: v == 0),
                                                            ("up500", "$1 to $500", lambda v: 0 < v <= 500), ("over500", "above $500", lambda v: v > 500))))
    rows = []
    for col, measure, bs in buckets:
        for key, lab, f in bs:
            for h in "AB":
                x = e[(e.h == h) & e[col].notna()]
                sel = x[x[col].map(f)]
                n2 = sum(1 for v in x[col] if f(v))                                         # a loop, the second way
                p2 = sum(1 for v, p in zip(x[col], x.passed) if f(v) and p == 1)
                assert n2 == len(sel) and (n2 == 0 or abs(p2 / n2 - sel.passed.mean()) < 1e-12)
                rows.append(dict(id=f"{key}|{col}|{h}", measure=measure, start=lab, period=PERIOD[h], evaluations=len(sel),
                                 passed_pct=round(100 * float(sel.passed.mean()), 1) if len(sel) else ""))
    r = {x["id"]: x for x in rows}
    need(f"after 3 sessions, below $0 passed {r['neg|first 3 sessions $|A']['passed_pct']:.0f}% / {r['neg|first 3 sessions $|B']['passed_pct']}%", DUET)
    need(f"a losing first day {r['lost|first day $|A']['passed_pct']:.0f}% / {r['lost|first day $|B']['passed_pct']:.0f}%, a winning one {r['won|first day $|A']['passed_pct']:.0f}% / {r['won|first day $|B']['passed_pct']}%", DUET)
    sizes = []
    for t, size in (("25K evaluations", "Lucid 25K"), ("50K evaluations", "Lucid 50K")):
        x0 = e14[e14.table == t].copy()
        x0["h"] = half(x0.date)
        for h in "AB":
            x = x0[x0.h == h]
            ps = x.passed.to_numpy()
            assert abs(ps.sum() / len(ps) - ps.mean()) < 1e-12
            sizes.append(dict(id=f"{size}|{h}", size=size, period=PERIOD[h], evaluations=len(x), passed_pct=round(100 * float(ps.mean()), 1),
                              per_pass=round(1.0 / float(ps.mean()), 2), sessions_median=float(np.median(x["sessions used"])),
                              sessions_passed_median=float(np.median(x[x.passed == 1]["sessions used"])),
                              sessions_failed_median=float(np.median(x[x.passed == 0]["sessions used"]))))
    s = {x["id"]: x for x in sizes}
    need(f"passed {s['Lucid 25K|A']['passed_pct']}% / {s['Lucid 25K|B']['passed_pct']}% (25K) and {s['Lucid 50K|A']['passed_pct']}% / "
         f"{s['Lucid 50K|B']['passed_pct']}% (50K), median {s['Lucid 25K|A']['sessions_median']:.0f} sessions", DUET)
    assert (s["Lucid 25K|A"]["passed_pct"], s["Lucid 25K|B"]["passed_pct"], s["Lucid 50K|A"]["passed_pct"], s["Lucid 50K|B"]["passed_pct"]) == (41.2, 43.6, 35.6, 39.3)
    return rows, sizes


# ------------------------------------------------------------------------------------------------ the page
TAB = ('<button type="button" role="tab" class="onr-tab" id="tab-details" aria-controls="details" aria-selected="false" '
       'tabindex="-1">Details</button>\n')
TAB_NEW = TAB + ('<button type="button" role="tab" class="onr-tab" id="tab-research" aria-controls="research" '
                 'aria-selected="false" tabindex="-1">Research</button>\n')


def k(i, unit=None):
    u = f' data-unit="{unit}"' if unit else ""
    return f'<b data-draw="kpi" data-source="tests_numbers" data-field="value" data-where="id={i}"{u}>—</b>'


def kl(i, field, unit):
    return f'<b data-draw="kpi" data-source="longest_dry" data-field="{field}" data-where="id=longest" data-unit="{unit}">—</b>'


def ks(i, field, unit):
    return f'<b data-draw="kpi" data-source="eval_sizes" data-field="{field}" data-where="id={i}" data-unit="{unit}">—</b>'


RESEARCH = f"""<section class="onr-page" id="research" role="tabpanel" aria-labelledby="tab-research" tabindex="-1" hidden>
<div class="onr-pagehead">
<h2>Research since the plan was set</h2>
<p class="onr-muted">Five more tests on your MNQ and S&amp;P 500 futures files, Dec 3 to Dec 7 2026. Each was written down before it was run and judged on two periods, Dec 2019 to Nov 2022 and Dec 2022 to Nov 2026. None changed the indicator: v2.7.6 is still the version to use.</p>
</div>
<div class="onr-block" id="research-tests">
<h3 id="research-tests-h">The five tests</h3>
<ol class="onr-list">
<li><b>Moving the stop to break-even (Dec 3): no.</b> Once a trade was 0.5 to 3 times its first risk in profit, its stop moved to the entry. Every trigger up to 2 times made less. The overnight, IB and ORB legs at 1 MNQ made {k("r10_legs_built", "usd")} as built, {k("r10_legs_05", "usd")} with the move at 0.5 times and {k("r10_legs_1", "usd")} at 1 times. In your plan's 52 held-out starts, a typical 3 years after tax was {k("r10_plan_built", "usd")} as built, {k("r10_plan_05", "usd")} at 0.5 times and {k("r10_plan_1", "usd")} at 1 times. The move cuts more winners than it saves losers.</li>
<li><b>The volatility envelope (Dec 6): it describes the session, but doesn't improve the trades.</b> From Dec 2022, VXN (the Nasdaq-100's implied volatility) forecast the size of the night's move and of the first half hour's better than the daily range (p = {k("r11_p_night", "raw")} and {k("r11_p_open", "raw")}), but not the drive trade's window (p = {k("r11_p_drive", "raw")}). As trading rules both versions made less on the evaluation trade: the drive trigger on the envelope {k("r11_a_A", "usd")} in 2019 to 2022 and {k("r11_a_B", "usd")} from Dec 2022, and VXN as the scale everywhere {k("r11_b_A", "usd")} and {k("r11_b_B", "usd")}. The daily range stays.</li>
<li><b>Stops at the winners' 90% line (Dec 7): no.</b> The evaluation trade's winners went a median {k("r12_win_lo", "ratio")} to {k("r12_win_hi", "ratio")} of the daily range against you before they won, and 90% of them stayed within {k("r12_q90_on", "ratio")} of it overnight and {k("r12_q90_od", "ratio")} on the drive. A stop at that line changed the evaluation trade by {k("r12_eval_A", "usd")} in 2019 to 2022 and {k("r12_eval_B", "usd")} from Dec 2022, and Lucid 25K passes per 100 sessions of one slot fell from {k("r12_pass_A_built", "ratio")} to {k("r12_pass_A_q90", "ratio")} and from {k("r12_pass_B_built", "ratio")} to {k("r12_pass_B_q90", "ratio")}. The stops stay.</li>
<li><b>Each trade against what was known before it (Dec 7): nothing to act on.</b> {k("r13_pairs", "count")} pairs of a trade set and one of about 60 things known before its entry: the calendar, volatility, trend, the score and its parts, streaks, volume and the side. {k("r13_screened", "count")} passed the 2019 to 2022 screen, where about {k("r13_chance", "count")} would by chance, and {k("r13_major", "count")} held from Dec 2022. All of them were volatility, and all were about a trade's size in dollars, not whether it works.</li>
<li><b>Everything against everything (Dec 7): one weak finding.</b> {k("r14_pairs", "count")} pairs of every measure of the book: trades, evaluations, dry stretches and losing streaks. {k("r14_screened", "count")} passed the screen, where about {k("r14_chance", "count")} would by chance, and {k("r14_major", "count")} held, nearly all true by construction (a long trade is one that ran to the clock). Of the {k("r14_findings", "count")} where something known in advance predicted a result per dollar risked, {k("r14_range", "count")} are about a trade's range, length and how it ended, not whether it wins. The overnight evaluation trade's longs won {k("r14_long_B", "pct")} of the time from Dec 2022 and its shorts {k("r14_short_B", "pct")} ({k("r14_long_A", "pct")} and {k("r14_short_A", "pct")} in 2019 to 2022), but longs did not make clearly more money from Dec 2022. A Lucid 25K evaluation started after a strong 5 sessions of the evaluation trade (more than {k("r14_strong_cut", "usd")}) passed {k("r14_strong_B", "pct")} of the time from Dec 2022, and one started after a weak 5 ({k("r14_weak_cut", "usd")} or less) {k("r14_weak_B", "pct")} ({k("r14_strong_A", "pct")} and {k("r14_weak_A", "pct")} in 2019 to 2022). That one is weak: the 50K showed the same but missed the test that allows for overlapping evaluations.</li>
</ol>
</div>
<div class="onr-block" id="research-streaks">
<h3 id="research-streaks-h">Losing streaks, dry stretches and the next trade</h3>
<p>The evaluation trade as you trade it: one bracket a session, overnight or on the drive, Dec 20 2019 to Nov 20 2026. Nothing known when a losing streak or a dry stretch started (the date, the daily range, VXN, the streak before it) told how long it would last.</p>
<h4 id="research-next-h">The next trade, after what came before</h4>
<div class="onr-tablewrap">
<table class="onr-table" data-source="next_trade" data-row-key="id" aria-labelledby="research-next-h">
<thead><tr><th data-field="after" data-fmt="text" class="onr-left">After</th><th data-field="trades" data-fmt="num">Trades</th><th data-field="won_pct" data-fmt="pct">Won</th><th data-field="mean_usd" data-fmt="usd">Average per trade</th></tr></thead>
<tbody data-draw="rtab" data-group="period"></tbody>
</table>
</div>
<p class="onr-muted">In 2019 to 2022, trades after losses won more often; from Dec 2022 they did not. Since that did not hold, the last trades are no guide to the next one: take each signal at the same size.</p>
<h4 id="research-streak-h">Losing streaks (a loss is $0 or less)</h4>
<div class="onr-tablewrap">
<table class="onr-table" data-source="losing_streaks" data-row-key="id" aria-labelledby="research-streak-h">
<thead><tr><th data-field="period" data-fmt="text" class="onr-left">Period</th><th data-field="streaks" data-fmt="num">Streaks</th><th data-field="one_pct" data-fmt="pct">1 loss</th><th data-field="two_pct" data-fmt="pct">2</th><th data-field="three_pct" data-fmt="pct">3</th><th data-field="four_plus_pct" data-fmt="pct">4 or more</th><th data-field="longest" data-fmt="num">Longest</th><th data-field="median_cost_usd" data-fmt="usd">Typical cost</th><th data-field="p90_cost_usd" data-fmt="usd">1 in 10 cost at least</th><th data-field="worst_cost_usd" data-fmt="usd">Worst cost</th></tr></thead>
<tbody data-draw="rtab"></tbody>
</table>
</div>
<h4 id="research-dry-h">Dry stretches (sessions from a high of the running total to the first session above it)</h4>
<div class="onr-tablewrap">
<table class="onr-table" data-source="dry_stretches" data-row-key="id" aria-labelledby="research-dry-h">
<thead><tr><th data-field="period" data-fmt="text" class="onr-left">Period</th><th data-field="stretches" data-fmt="num">Stretches</th><th data-field="median_sessions" data-fmt="num">Half ended within</th><th data-field="p75_sessions" data-fmt="num">3 in 4 within</th><th data-field="p90_sessions" data-fmt="num">9 in 10 within</th><th data-field="longest_sessions" data-fmt="num">Longest</th><th data-field="ge10_pct" data-fmt="pct">10 sessions or more</th><th data-field="ge20_pct" data-fmt="pct">20 or more</th></tr></thead>
<tbody data-draw="rtab"></tbody>
</table>
</div>
<p>The longest ran from {kl("longest", "start", "date")} to {kl("longest", "end", "date")}: {kl("longest", "sessions", "count")} sessions and {kl("longest", "trades", "count")} trades. {kl("longest", "won_pct", "pct")} of them won, about break-even ({kl("longest", "mean_usd", "usd")} a trade on average), and at its low, {kl("longest", "low_after_sessions", "count")} sessions in, the running total was {kl("longest", "depth_usd", "usd")} down. Lucid 25K evaluations started during it passed {kl("longest", "passed_inside_pct", "pct")} of the time, against {kl("longest", "passed_rest_pct", "pct")} in the rest of Dec 2022 to Nov 2026. From inside a dry stretch there was no telling a short one from a long one.</p>
</div>
<div class="onr-block" id="research-evals">
<h3 id="research-evals-h">How an evaluation's start goes</h3>
<p>A Lucid evaluation (the 40% rule) started on every session and traded alone. Failing is the usual result: at 25K that is about {ks("Lucid 25K|A", "per_pass", "ratio")} evaluations for each pass in 2019 to 2022 and {ks("Lucid 25K|B", "per_pass", "ratio")} from Dec 2022. A failed evaluation is the cost of the attempt, not a sign that something went wrong.</p>
<div class="onr-tablewrap">
<table class="onr-table" data-source="eval_sizes" data-row-key="id" aria-label="Lucid evaluations started on every session">
<thead><tr><th data-field="period" data-fmt="text" class="onr-left">Started</th><th data-field="evaluations" data-fmt="num">Evaluations</th><th data-field="passed_pct" data-fmt="pct">Passed</th><th data-field="sessions_median" data-fmt="num">Sessions, median</th><th data-field="sessions_passed_median" data-fmt="num">Passed ones</th><th data-field="sessions_failed_median" data-fmt="num">Failed ones</th></tr></thead>
<tbody data-draw="rtab" data-group="size"></tbody>
</table>
</div>
<h4 id="research-start-h">Lucid 25K: passed, by how the start went</h4>
<div class="onr-tablewrap">
<table class="onr-table" data-source="eval_start" data-row-key="id" aria-labelledby="research-start-h">
<thead><tr><th data-field="start" data-fmt="text" class="onr-left">After</th><th data-field="period" data-fmt="text" class="onr-left">Started</th><th data-field="evaluations" data-fmt="num">Evaluations</th><th data-field="passed_pct" data-fmt="pct">Passed</th></tr></thead>
<tbody data-draw="rtab" data-group="measure"></tbody>
</table>
</div>
<p class="onr-muted">How the first days go is not something you choose, so it changes no rule; it says how much a bad start lowers the odds, and why a new evaluation after a bad start is part of the plan.</p>
</div>
</section>
"""


def build_page(page_dir, used_ids):
    src = os.path.join(HERE, "site_v39")
    os.makedirs(page_dir, exist_ok=True)
    html = open(os.path.join(src, "index.html"), encoding="utf-8").read()
    assert html.count(TAB) == 1
    html = html.replace(TAB, TAB_NEW)
    assert html.count('<section class="onr-page" id="details"') == 1
    i = html.rfind("</section>")   # the Details page is the last one; the page's wrapper closes after it
    assert i > html.find('<section class="onr-page" id="details"') > 0 and html[i:].count("<section") == 0
    html = html[:i + len("</section>")] + "\n" + RESEARCH.rstrip("\n") + html[i + len("</section>"):]
    assert html.count('id="research"') == 1 and html.count("tab-research") == 2
    for f in ("app.js", "onr.css"):
        shutil.copyfile(os.path.join(src, f), os.path.join(page_dir, f))
    open(os.path.join(page_dir, "index.html"), "w", encoding="utf-8").write(html)
    named = set(re.findall(r'data-source="tests_numbers" data-field="value" data-where="id=([A-Za-z0-9_]+)"', html))
    assert named == used_ids, (sorted(named - used_ids), sorted(used_ids - named))
    return html


def write(out, name, rows):
    with open(os.path.join(out, name), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main(out, page_dir):
    os.makedirs(out, exist_ok=True)
    N = tests_numbers()
    ev = eval_trade()
    nt = next_trade(ev)
    ls = losing_streaks(ev)
    ds, longest = dry_stretches(ev)
    es, sizes = eval_start()
    ids = {r["id"] for r in N}
    assert len(ids) == len(N)
    build_page(page_dir, ids)
    for name, rows in (("tests_numbers.csv", N), ("next_trade.csv", nt), ("losing_streaks.csv", ls), ("dry_stretches.csv", ds),
                       ("longest_dry.csv", longest), ("eval_start.csv", es), ("eval_sizes.csv", sizes)):
        write(out, name, rows)
    print(f"checks passed; wrote 7 files to {out} and the page to {page_dir}")
    for name, rows in (("tests_numbers", N), ("next_trade", nt), ("losing_streaks", ls), ("dry_stretches", ds), ("longest_dry", longest),
                       ("eval_start", es), ("eval_sizes", sizes)):
        print(f"\n{name}:")
        for r in rows:
            print("  " + " | ".join(f"{k}={v}" for k, v in r.items() if k != "note"))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
