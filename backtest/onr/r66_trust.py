#!/usr/bin/env python3
"""Round 66: who can be trusted (PREREG_R66.md). The facts were read on the web on Dec 23 2026; the groups follow from them.

usage: python3 -I r66_trust.py OUT_DIR     -> trust.csv and trust.txt"""
import csv
import os
import sys

# firm: (sells futures evaluations since, year as a number or None = not found, place, $ million of payouts in the last 28-30 days at the two trackers (PipBack, PickAPropFirm),
#        payout complaints per 1,000 payouts at PipBack, Trustpilot score, its reviews, what is wrong with that score or "", takes US residents, this way of trading fits its rules, what to know)
Y, N, Q = True, False, None                                      # yes, no, no page says it clearly (counts as no)
FACTS = {
    "Topstep": ("2012", 2012, "Chicago", (97.5, 88.4), 0.51, 3.5, 15517, "", Y, Y, "The longest record: $1.45 billion paid in all, by its own payout feed. The lowest score of the four, and outages late in 2025."),
    "Lucid": ("April 2025", 2025.3, "Delaware", (92.8, 91.1), 0.55, 4.5, 9410, "", Y, Y, "Your firm. Pays as much as Topstep, by its own payout feed, but is only 20 months old. Since August traders report "
              "payouts refused for \"coordinated trading\", some of them couples on one home network."),
    "Tradeify": ("2024", 2024.5, "Florida", (42.8, 45.2), 2.21, 4.6, 8532, "", Y, Q, "Payouts can be counted on the blockchain. Its pages say both that a trading day runs from 6 PM and that nothing may be held overnight. A bot may be used there only if it is used nowhere else."),
    "MyFundedFutures": ("2023", 2023.5, "Dallas", (20.0, 35.7), 0.26, 4.9, 23832, "", Y, Y, "The fewest payout complaints and the best score of the big ones. Payouts can be counted on the blockchain. It may move you to a live account when it wants to."),
    "Apex": ("2021", 2021.5, "Austin", (7.0, 17.8), 15.97, 4.2, 22371, "", Y, Y, "About 30 times as many payout complaints per payout as Topstep or Lucid. No bots."),
    "Take Profit Trader": ("2021", 2021.5, "Florida", (None, None), None, 4.4, 11646, "", Y, Y, "Nobody outside counts its payouts. The Better Business Bureau shows a \"pattern of complaints\" alert."),
    "Earn2Trade": ("2016", 2016.5, "Wyoming", (None, None), None, 4.5, 5180, "", Y, Y, "Nobody outside counts its payouts. Partner firms pay you. No trade copiers."),
    "OneUp": ("2017", 2017.5, "Delaware", (None, None), None, 4.7, 2867, "", Y, Y, "Nobody outside counts its payouts, and no page names the partners who pay you."),
    "TradeDay": ("2020", 2020.5, "Chicago", (0.94, None), None, 4.5, 1473, "", Y, Y, "Small. Three refused payouts among its newest reviews."),
    "Bulenox": ("2022", 2022.5, "Delaware", (None, None), None, 4.6, 1876, "", Y, Y, "Nobody outside counts its payouts."),
    "BluSky": ("2022", 2022.5, "Florida", (1.47, None), None, 4.6, 1038, "", Y, Y, "Small. At $10,000 of profit every funded account there closes for a review."),
    "Alpha Futures": ("2024", 2024.5, "United Kingdom", (0.59, None), None, 4.3, 6409, "", Y, Y, "In July it closed a plan and first called open payouts void. Eight refused payouts among its newest reviews. No bots."),
    "FundedNext": ("2025", 2025.0, "Dubai", (None, 15.4), None, 4.5, 87246, "", Q, Y, "The score is for the whole brand, mostly forex. No page says clearly that it takes US residents."),
    "FTMO Futures": ("August 2026", 2026.7, "Prague", (None, None), None, 4.8, 60649, "", Y, N, "An old, respected forex firm, but its futures accounts are four months old, and it forbids strategies that rely on overnight exposure."),
    "Top One Futures": ("March 2025", 2025.2, "?", (3.01, None), None, 4.8, 5999, "", Y, Y, "Young and still small."),
    "UProfit": ("?", None, "Delaware", (None, None), None, 3.3, 6560, "", Q, Y, "Seven refused payouts among its newest reviews."),
    "Goat Funded Futures": ("2023", 2023.5, "?", (0.47, None), None, None, 188, "hidden", Q, Q, "Ten of about twenty visible reviews report a refused payout."),
    "Blue Guardian": ("?", None, "?", (2.67, None), None, None, 2182, "hidden", Y, Q, "Eight refused and seven late payouts among its newest reviews."),
    "FuturesElite": ("?", None, "?", (3.47, None), None, None, 439, "hidden", Y, Q, "Trustpilot says it put pressure on reviewers."),
    "E8 Futures": ("2021", 2021.5, "Dallas", (1.71, None), None, None, 3311, "hidden", Y, Q, ""),
    "The Trading Pit": ("?", None, "?", (None, None), None, None, 1102, "hidden", Y, Q, "Four refused payouts among its newest reviews."),
    "FundedHero": ("?", None, "?", (None, None), None, None, 466, "hidden", Q, Q, "Nine refused payouts among its newest reviews."),
    "Aqua Futures": ("?", None, "?", (0.08, None), None, None, 590, "hidden", Y, N, "Its website is reported closed."),
    "Shark": ("?", None, "?", (None, None), None, None, None, "hidden", Y, Q, "Several customers report refused payouts."),
    "IQ Capital": ("September 2025", 2025.7, "?", (1.74, None), None, 4.6, 776, "", Q, Q, "Young. Two refused payouts among its newest reviews."),
    "Phidias": ("?", None, "?", (1.02, None), None, 2.9, 348, "", Y, Q, "Seven refused payouts among its newest reviews."),
    "Funded Family One": ("?", None, "?", (0.70, None), None, 2.9, 3, "", Y, N, "Closes accounts for repeated all-or-nothing trades. No bots."),
    "DayTraders": ("?", None, "?", (0.48, None), None, 4.6, 569, "", Y, Q, ""),
    "Legends": ("December 2025", 2025.9, "?", (0.44, None), None, 3.8, 302, "", Y, Q, "Seven refused payouts among its newest reviews."),
    "Funded Futures Network": ("2022", 2022.5, "New York", (0.13, None), None, 3.3, 590, "", Q, Q, "Eleven unpaid or late payouts among its newest reviews."),
    "Elite Trader Funding": ("?", None, "?", (0.03, None), None, 3.6, 1192, "", Q, Q, "Ten refused payouts among its newest reviews."),
    "TX3": ("August 2025", 2025.6, "?", (None, None), None, 2.9, 4295, "", Y, N, "About eight unpaid or refused payouts among its newest reviews."),
    "TradersLaunch": ("July 2024", 2024.5, "?", (None, None), None, 4.4, 84, "", Y, Q, ""),
    "Blueberry": ("January 2026", 2026.0, "?", (None, None), None, 3.4, 8, "", Y, Q, ""),
    "FunderPro": ("?", None, "?", (None, None), None, None, 12, "", Y, Q, "One customer says three payouts were refused."),
    "Futureify": ("?", None, "?", (None, None), None, 4.0, 45, "", Y, Q, "One forfeited payout among its reviews."),
    "Lvlup": ("?", None, "?", (None, None), None, None, 13, "", Y, N, "Forbids \"all-in trading\"."),
    "Phoenix": ("August 2023", 2023.6, "?", (None, None), None, 4.5, 266, "", Y, Q, ""),
    "Savius": ("?", None, "?", (None, None), None, None, 0, "", Q, Q, "No reviews."),
    "Winbance": ("September 2022", 2022.7, "?", (None, None), None, 4.3, 358, "", Y, Q, "Five unpaid payouts among its reviews."),
    "Papaya": ("?", None, "?", (None, None), None, None, None, "", Y, Q, "No Trustpilot page."),
    "PropEd": ("?", None, "?", (None, None), None, None, None, "", Y, Q, "No Trustpilot page."),
    "Rev One": ("?", None, "?", (None, None), None, None, None, "", Y, Q, "No Trustpilot page today."),
    "Boxcar": ("September 2026", 2026.7, "?", (None, None), None, 4.6, 40, "", Y, Y, "Three months old. Four payouts reported in 40 reviews."),
}
ASK = ("A: sells futures evaluations since December 2024 or earlier", "B: at least $5 million of payouts a month counted outside", "C: at most 3 payout complaints per 1,000 payouts",
       "D: 4.0 or more from at least 1,000 Trustpilot reviews, no warning", "E: takes US residents and allows this way of trading")


def answers(g):
    since, year, place, paid, bad, score, n, hidden, us, way, note = FACTS[g]
    return (year is not None and year < 2025, max((x or 0) for x in paid) >= 5, bad is not None and bad <= 3, not hidden and score is not None and score >= 4.0 and (n or 0) >= 1000, us is True and way is True)


def group(g):
    a = answers(g)
    return "trusted" if a[1] and a[2] and sum(a) >= 4 else "second" if a[0] and a[3] and a[4] else "other"


TRUSTED, SECOND, OTHER = (tuple(g for g in FACTS if group(g) == w) for w in ("trusted", "second", "other"))

if __name__ == "__main__":
    out, order = sys.argv[1], {"trusted": 0, "second": 1, "other": 2}
    os.makedirs(out, exist_ok=True)
    rows = []
    for g in sorted(FACTS, key=lambda g: (order[group(g)], -sum(answers(g)), -max((x or 0) for x in FACTS[g][3]))):
        since, year, place, paid, bad, score, n, hidden, us, way, note = FACTS[g]
        say = lambda x: "yes" if x is True else "no" if x is False else "unclear"                                         # noqa: E731
        rows.append(dict(firm=g, group=group(g), yes=sum(answers(g)), **{q[0]: "yes" if a else "no" for q, a in zip(ASK, answers(g))}, since=since, place=place, paid_month_pipback=paid[0], paid_month_pickapropfirm=paid[1],
                         complaints_per_1000=bad, trustpilot="hidden" if hidden else score, reviews=n, us=say(us), this_trading=say(way), note=note))
    with open(os.path.join(out, "trust.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    t = ["\n".join(ASK), "", f"{'firm':26s}{'group':9s} A B C D E  since            paid a month      complaints  Trustpilot"]
    for r in rows:
        p = " / ".join("-" if x is None else f"${x}M" for x in (r["paid_month_pipback"], r["paid_month_pickapropfirm"]))
        t.append(f"{r['firm']:26s}{r['group']:9s} " + " ".join("y" if r[q] == "yes" else "." for q in "ABCDE") + f"  {r['since']:16s} {p:18s}{'-' if r['complaints_per_1000'] is None else r['complaints_per_1000']!s:>9s}   "
                 f"{'-' if r['trustpilot'] is None else r['trustpilot']!s:>6s} from {'-' if r['reviews'] is None else format(r['reviews'], ',')}")
    open(os.path.join(out, "trust.txt"), "w").write("\n".join(t) + "\n")
    print("\n".join(t))
