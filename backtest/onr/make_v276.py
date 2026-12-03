#!/usr/bin/env python3
"""Indicator v2.7.6 from v2.7.5 (Dec 3 2026): the panel line "Next Topstep Combine" says 150K at the plan's Topstep 150K
step whatever NQ's range (the 150K / 50K range rule is gone), and the texts quote your plan with each edition's defaults
(the ORB leg on Auto; Lucid 50K on the 40% rule in onr_book.pine, with the add-on in onr_book_addon50.pine).

usage: python3 -I make_v276.py REPO_ROOT FUT_DATA_DIR
Every figure comes from results_mnq_dec2/results_plan_orb/ (plan_orb.py) and, for the sessions the range rule could act
on, from NQ's 14-day range in FUT_DATA_DIR. Each edit must find its old text exactly once, and the inputs must be the
committed v2.7.5 files (their sha1s are checked).
"""
import hashlib
import os
import re
import sys
import textwrap

import numpy as np
import pandas as pd

ROOT, FD = sys.argv[1], sys.argv[2]
HERE = os.path.join(ROOT, "backtest", "onr")
sys.path.insert(0, HERE)
R = os.path.join(HERE, "results_mnq_dec2", "results_plan_orb")
SHA = {"onr_book.pine": "2db0ccf24f31b4f916e7984562295f8885ef1714",
       "onr_book_addon50.pine": "91c87aea9eb9d52f24e7051aaaac9a24a7ea63aa"}
PUB, L40 = "published: Lucid 50K add-on, no ORB", "Lucid 50K 40% rule, no ORB"
ED = {
    "onr_book.pine": dict(E="Lucid 50K 40% + ORB on Auto", base=L40,
                          rng="Main edition's defaults: 40% rule + ORB on Auto + range rule",
                          all="Lucid 50K 40% + ORB in every funded account from the start",
                          lucid="Lucid 50K evals on the 40% rule at $88.20"),
    "onr_book_addon50.pine": dict(E="ORB on Auto (Topstep 50K/150K from the 150K step)", base=PUB,
                                  rng="Add-on edition's defaults: add-on + ORB on Auto + range rule",
                                  all="ORB in every funded account from the start",
                                  lucid="Lucid 50K evals with the add-on at $98.20"),
}
runs = {t: pd.read_csv(os.path.join(R, f"runs_slip{t}.csv"), dtype={"start": str}) for t in ("0", "1")}
summ = {t: pd.read_csv(os.path.join(R, f"summary_slip{t}.csv")).set_index("variant") for t in ("0", "1")}


def V(t, v):
    g = runs[t][runs[t].variant == v].set_index("start")
    assert len(g) == 205, (t, v, len(g))
    return g


def paired(t, a, b):
    A = V(t, a)
    B = V(t, b).reindex(A.index)
    d = A.made_36 - B.made_36
    up, down = d[d > 0.5], d[d < -0.5]
    return dict(better=len(up), worse=len(down), med=float(d.median()), mean=float(d.mean()),
                med_up=float(up.median()) if len(up) else 0.0, lost10=int((d < -10000).sum()),
                gained10=int((d > 10000).sum()), worst=float(d.min()), d=d.sort_values(), A=A, B=B)


def k(x):
    return f"${x / 1000:,.1f}k"


def usd(x):
    return f"${x:,.0f}"


def pc(x):
    return f"{float(x):.1f}%"


def wrap(text, first, cont="//          ", width=120):
    # a month name stays on the line of the day or year after it ("Dec 1", "Dec 2019"): \x00 holds them together
    text = re.sub(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (?=\d)", "\\1\x00", text)
    out = textwrap.wrap(text, width=width, initial_indent=first, subsequent_indent=cont, break_on_hyphens=False,
                        break_long_words=False)
    return "\n".join(ln.replace("\x00", " ") for ln in out) + "\n"


def sub_once(s, old, new):
    n = s.count(old)
    assert n == 1, (n, old[:100])
    return s.replace(old, new)


# the sessions the range rule could act on: NQ's 14-day range below 151 points (plan_search.RANGE_150)
import plan_search as PS  # noqa: E402

PS._init("fut", FD)
S = PS._S["S"]
low = [str(np.datetime64(int(d), "D")) for d in S.days if not np.isnan(S.S[d]["adr"]) and S.S[d]["adr"] < PS.RANGE_150]
assert PS.RANGE_150 == 151.0 and low
last_low = pd.Timestamp(low[-1]).strftime("%b %-d %Y")
n_early = sum(x < "2021-10-01" for x in low)          # the low-range sessions of 2019-2021 (none Oct 2021 - Apr 2023)
assert not any("2021-10-01" <= x < "2023-05-01" for x in low)
early_span = f"{pd.Timestamp(low[0]).strftime('%b %Y')} - Sep 2021"

pub0 = summ["0"].loc[PUB]
for fn, ed in ED.items():
    path = os.path.join(ROOT, "indicators", fn)
    s = open(path, encoding="utf-8").read()
    assert hashlib.sha1(s.encode("utf-8")).hexdigest() == SHA[fn], f"{fn} is not the committed v2.7.5"
    e0, e1 = summ["0"].loc[ed["E"]], summ["1"].loc[ed["E"]]
    b0, b1 = summ["0"].loc[ed["base"]], summ["1"].loc[ed["base"]]
    a0, a1 = summ["0"].loc[ed["all"]], summ["1"].loc[ed["all"]]
    orb0, orb1 = paired("0", ed["E"], ed["base"]), paired("1", ed["E"], ed["base"])
    rr = paired("0", ed["rng"], ed["E"])
    worst4 = rr["d"].index[:4]
    n_with = [int(rr["A"].at[x, "n_T150n"]) for x in worst4]
    n_wo = [int(rr["B"].at[x, "n_T150n"]) for x in worst4]
    lucid = paired("0", "Lucid 50K 40% + ORB on Auto", "ORB on Auto (Topstep 50K/150K from the 150K step)")
    assert lucid["med"] < 0 and lucid["worse"] > lucid["better"], lucid   # the add-on ahead in more starts, by a little
    g0 = V("0", ed["E"])
    lv = [float(np.median(g0[f"cash_{x}k_month"].dropna())) for x in (15, 30, 50, 100)]
    # the same shares go broke with and without the leg (the leg starts after the plan's fragile first year)
    assert (e0["broke pct"], e1["broke pct"], e0["held-out broke pct"], e1["held-out broke pct"]) == \
        (b0["broke pct"], b1["broke pct"], b0["held-out broke pct"], b1["held-out broke pct"])
    span = lambda a, b: f"{a} or {b}" if b - a == 1 else (f"{a}" if a == b else f"{a} to {b}")  # noqa: E731

    # 1. titles and the version line
    s = sub_once(s, 'indicator("ONR Book v2.7.5', 'indicator("ONR Book v2.7.6')
    s = sub_once(s, 'table.cell(T, 0, 0, "ONR Book v2.7.5', 'table.cell(T, 0, 0, "ONR Book v2.7.6')   # the panel's title
    if fn == "onr_book.pine":
        s = sub_once(s, "// ONR BOOK v2.7.5 (2026-12-02). Chart:", "// ONR BOOK v2.7.6 (2026-12-03). Chart:")
    else:
        s = sub_once(s, "// ONR BOOK v2.7.5, 50% CONSISTENCY ADD-ON EDITION (2026-12-02). Chart:",
                     "// ONR BOOK v2.7.6, 50% CONSISTENCY ADD-ON EDITION (2026-12-03). Chart:")
    # 2. the v2.7.6 note
    note = wrap("v2.7.6: the panel line \"Next Topstep Combine\" says 150K at your plan's Topstep 150K step whatever NQ's "
                "range: the 150K / 50K range rule (50K while the NQ ADR is below 151) is gone, and YOUR PLAN below quotes "
                "the plan with this edition's defaults (the ORB leg on Auto). In the plan's backtest "
                "(backtest/onr/plan_orb.py) the rule could act only while NQ's 14-day range was below 151 points "
                f"({len(low)} sessions in the data, {n_early} of them {early_span}, the last on {last_low}). It changed "
                f"{rr['better'] + rr['worse']} of 205 starts: {rr['better']} made more (typically {usd(rr['med_up'])}), "
                f"{rr['worse']} made less, {rr['lost10']} of them more than $10k less (up to {k(-rr['worst'])}: in the "
                f"worst four the 50K accounts it bought held all 5 of Topstep's funded slots and all 5 waiting places "
                f"to the end, so they bought {span(min(n_with), max(n_with))} 150K Combines in 3 years instead of "
                f"{span(min(n_wo), max(n_wo))}; backtest/onr/plan_orb_trace.py); on average it cost {k(-rr['mean'])} a "
                f"start.", "// ")
    s = sub_once(s, "// v2.7.5: no rule changed.", note + "// v2.7.5: no rule changed.")
    # 3. YOUR PLAN
    old_steps = "Topstep 150K once Lucid\n//          has 5 open at 150K and $5,400 (tick the PLAN box then)."
    assert s.count(old_steps) == 1
    i0 = s.index("// YOUR PLAN (Dec 1 2026;")
    i1 = s.index('original MNQ file") is not in these figures.\n', i0) + len('original MNQ file") is not in these figures.\n')
    old_par = s[i0:i1]
    flat = " ".join(ln[2:].strip() for ln in old_par.rstrip("\n").split("\n"))
    head = flat[:flat.index("Backtest on your MNQ file with the S&P 500 futures input, drive 0.05, the book's three legs")]
    head = head.replace("Topstep 150K once Lucid has 5 open at 150K and $5,400 (tick the PLAN box then).",
                        "Topstep 150K once Lucid has 5 open at 150K and $5,400 (tick the PLAN box then: Topstep's size is "
                        "then 150K whatever NQ's range, and on Auto the ORB leg starts in Topstep 50K / 150K XFAs).")
    assert head.startswith("YOUR PLAN (Dec 1 2026;") and "Topstep's size is then 150K whatever NQ's range" in head
    body = (f"Backtest on your MNQ file with the S&P 500 futures input, drive 0.05, 205 starts every 5 sessions Dec 2019 "
            f"- Nov 2023, 36 months each, with this edition's defaults ({ed['lucid']}, the ORB leg on Auto; "
            f"backtest/onr/plan_orb.py): your pocket typically {usd(e0['pocket median'])} (1 start in 10 above "
            f"{usd(e0['pocket p90'])}), {pc(e0['broke pct'])} went broke (the business ran dry and the pocket started "
            f"again); typical years 1 / 2 / 3 after tax {k(e0['y1 median'])} / {k(e0['y2 median'])} / "
            f"{k(e0['y3 median'])}, {k(e0['3y after tax median'])} in 3 years (weak tenth {k(e0['3y after tax p10'])}). "
            f"Spare cash typically reaches $15k / $30k / $50k / $100k at months {lv[0]:.1f} / {lv[1]:.1f} / {lv[2]:.1f} / "
            f"{lv[3]:.1f}. The 52 held-out starts (Dec 2022 - Nov 2023): {k(e0['held-out 3y after tax median'])}, "
            f"{pc(e0['held-out broke pct'])} broke. At 1 tick of slippage on every fill: {k(e1['3y after tax median'])} "
            f"(weak tenth {k(e1['3y after tax p10'])}), {pc(e1['broke pct'])} broke, held-out "
            f"{k(e1['held-out 3y after tax median'])} with {pc(e1['held-out broke pct'])} broke (the same shares go broke "
            f"without the ORB leg). Start by start the ORB leg made more than the same plan without it in "
            f"{orb0['better']} of 205 starts, by a median {k(orb0['med'])} in 3 years ({orb1['better']} and "
            f"{k(orb1['med'])} at 1 tick). Without it (the book's three legs; friend_ladder8.py, with the add-on at Lucid "
            f"50K): {k(pub0['3y after tax median'])} (weak tenth {k(pub0['3y after tax p10'])}; $194.6k at 38% tax), "
            f"held-out {k(pub0['held-out 3y after tax median'])}. At Lucid 50K the 40% rule and the add-on make no real "
            f"difference (with the ORB leg the add-on was ahead in {lucid['worse']} of 205 starts; the median difference "
            f"was {usd(-lucid['med'])} in 3 years). Tradeify from month 12 (without the ORB leg): $347.1k typical (bad tenth $154.2k), "
            f"but 6.3% broke against 1.0%, so it is left out. The funded pause of Dec 1 (README \"Your original MNQ "
            f"file\") is not in these figures.")
    s = s[:i0] + wrap(head + body, "// ") + s[i1:]
    # 4. the PLAN box's tooltip
    s = sub_once(s, "Tick this when you reach that step: the panel line 'Next Topstep Combine' then says 150K while NQ's "
                    "14-day range (the NQ ADR line) is at least 151 points, else 50K (below 151 points a 150K XFA's legs are "
                    "capped at 10 MNQ, so it trades no more than a 100K). Accounts already open keep their size; set Account "
                    "size to each account's own size. With the ORB leg on Auto, ticking this also starts it in Topstep 50K / "
                    "150K XFAs. The plan's backtest ran without the ORB leg (the book's three legs); the leg's own test at "
                    "drive 0.05 is in its tooltip.",
                 "Tick this when you reach that step: the panel line 'Next Topstep Combine' then says 150K whatever NQ's "
                 "range (v2.7.6: the 150K / 50K range rule is gone; in the plan's backtest it cost more than $10k in "
                 f"{rr['lost10']} of 205 starts). Accounts already open keep "
                 "their size; set Account size to each account's own size. With the ORB leg on Auto, ticking this also "
                 "starts it in Topstep 50K / 150K XFAs; the plan's backtest with this edition's defaults made "
                 f"{k(e0['3y after tax median'])} after tax in 3 years for a typical start (header YOUR PLAN).")
    # 5. the ORB leg's tooltip
    s = sub_once(s, "add-on $57.8k -> $66.6k. Your plan's backtest ran without it. Before 2021",
                 "add-on $57.8k -> $66.6k. In your plan on Auto (from the Topstep 150K step) it made more than the same "
                 f"plan without it in {orb0['better']} of 205 starts, by a median {k(orb0['med'])} in 3 years "
                 f"({orb1['better']} and {k(orb1['med'])} at 1 tick of slippage); on in every funded account from the start "
                 f"(Lucid and Topstep 25K too) more starts went broke: {pc(a0['broke pct'])} against "
                 f"{pc(b0['broke pct'])}, and {pc(a1['broke pct'])} against {pc(b1['broke pct'])} at 1 tick "
                 "(backtest/onr/plan_orb.py). Before 2021")
    # 6. the panel line: 150K at the plan's step, whatever the range
    s = sub_once(s, ''' : na(adr) ? "warming up (needs the NQ ADR)" : not plan150 ? "your plan's step''',
                 ''' : not plan150 ? "your plan's step''')
    s = sub_once(s, ''' : adr >= 151.0 ? "150K (NQ ADR " + str.tostring(adr, "#") + " >= 151: a 150K XFA trades at full size)" : "50K (NQ ADR " + str.tostring(adr, "#") + " < 151: a 150K XFA would be capped at 10 MNQ a leg)"''',
                 ''' : "150K (your plan's 150K step, whatever NQ's range" + (na(adr) or adr >= 151.0 ? ")" : "; NQ ADR " + str.tostring(adr, "#") + " < 151: a 150K XFA's legs are capped at 10 MNQ until it rises)")''')
    s = sub_once(s, "table.cell(T, 1, 11, nextTs, text_color = TS and plan150 and not na(adr) ? color.yellow : color.white",
                 "table.cell(T, 1, 11, nextTs, text_color = TS and plan150 ? color.yellow : color.white")
    open(path, "w", encoding="utf-8").write(s)
    print(f"{fn}: v2.7.6 written, {len(s.splitlines())} lines; plan {k(e0['3y after tax median'])} (weak tenth "
          f"{k(e0['3y after tax p10'])}), ORB vs none {orb0['better']}/205 {k(orb0['med'])}; range rule lost >$10k in "
          f"{rr['lost10']}, mean {k(rr['mean'])}")
