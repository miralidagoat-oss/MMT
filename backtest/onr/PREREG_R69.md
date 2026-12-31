# Round 69: a closer stop instead of no trade in a funded Lucid 25K (written Dec 30 2026, before any run of this file)

## Why
The friend's Claude asked why its engine is faster than this one with the same trades and settings. One rule explains most of it. When a trade's normal stop risks more than what is left, its accounts take
the trade with a closer stop, down to a very small cushion. Here such a trade is skipped, and an account is given up below a cushion of $200. Rounds 45 and 46 changed the size of a trade near the limit, never the stop.

## What I had seen before writing this
A first look (scratch, not judged) on the friend's start years, 1-minute bars, two evaluations a month: average money after 12 months $10,948 / $7,917 / $8,434 against $8,249 / $5,981 / $6,235 (started 2011-13 / 2014-20 / 2021-25)
with both parts of the rule; the closer stop alone $8,613 / $6,044 / $6,913. These years contain the judged ones, so a pass here means "holds in both halves", not new evidence. The rule itself comes from the friend's Claude, unchanged.

## The rule under test (funded Lucid 25K, no overnight trade as since round 68; evaluations unchanged)
- **NOW:** drive (stop 0.35 R), then the first hour's orders (0.25 R), each only if its whole stop fits into what is left of the day's $600, or of the cushion minus $10 if that is less. Given up below a cushion of $200.
- **CLOSER:** the same trades, but a stop that doesn't fit is put as close as it has to be (the commission included) instead of skipping the trade; not below 10 points. Given up below $50. Everything else as now: the add, the stop at the first
  entry then, the trail, the target of the first hour's trade, the times.
- **CLOSER-200:** the closer stop, but still given up below $200. **ONLY-50:** no closer stop, given up below $50. (Which part does it.)
- **CLOSER, daily limit:** the day's money is the cushion minus $10 even when that is more than $600; Lucid's daily loss limit then closes everything at $600.
- Information: given up below $100 and $150; the smallest stop 5 and 20 points.

## Data and business
Round 59's 1-minute bars (futures since Nov 2018), prices at today's index level (28,200), 0.75 tick on market and stop fills, $1.00 a contract, open losses count. One new Lucid 25K evaluation at the start.
- **Yours (judged):** one evaluation every 7 sessions, at most 19, at most five accounts open in all, 252 sessions, 90% of payouts kept, before tax.
- **Two a month** (one every 10.5 sessions), as in the friend's message.
2,000 histories of 20-session blocks from Dec 2019 - Nov 2022 and from Dec 2022 - Nov 2026, with the full edge and with a quarter of it gone (round 60's way: a quarter of the book's average result a contract is taken off every contract entered, in evaluations too).
Information: 2011-13 and 2014-19; every range set to 536 points; 5-minute bars.

## Judged
CLOSER passes if, against NOW, in both halves and with both edges, at your pace: the average money is higher, the share of histories that end below zero is at most 0.5 points higher, and the median day of payout 2 is not later.
If it passes, the user is asked whether it goes into the indicator and the instructions. Nothing changes before that. The bigger accounts and Topstep are not part of this round.

## Correction (added Dec 30 2026, after the runs; nothing above was changed)
"Why" says as a fact that the friend's accounts take such a trade with a closer stop. That stands only in its rules for the one-order version; for its full version it is a guess from the results. And the $50 isn't the friend's number: it is this book's own level for evaluations. The rule tested and the judgement are as written.
Later the same day the friend confirmed it: its full version places the stop closer too, and gives a funded account up below $75.

**Later on Dec 30 2026:** the user first said not now, asked whether the closer stop makes it better, and then said "Add it". It is in the indicator since v2.9, for a funded Lucid 25K only, with 19 points as the smallest stop (`r69_least.py`).
