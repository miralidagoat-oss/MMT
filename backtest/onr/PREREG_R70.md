# Round 70: the friend's "ONR Morning v1" for Lucid 25K accounts (written Dec 31 2026, before the run)

The user pasted the friend's new indicator and asked how it differs. Before the runs only one thing was looked at: both indicators' trades on the ten trading days of Dec 11 to 31 2026 (this book +$4,109, the friend's +$1,913 on a fresh funded account).

## The friend's rules, from its code
Evaluations and funded accounts take the same trades, never two at once. No overnight trade, no added contract.
- **6:35 AM (09:35 ET):** the drive, if the first 5 minutes moved 0.05 of the range. Stop 0.5 of the range. Once 0.1 of the range ahead the stop goes to the entry, from then on it also follows 0.5 behind the best price. Take-profit for $500, then done for the day.
- **7:30 AM (10:30 ET):** only when flat and the 6:35 trade didn't reach its take-profit: one stop order a tick outside the first hour, on the drive's side; without a drive on the side of the middle that the price is on. Stop 0.25, take-profit 0.5 of the range but at most $500. Cancelled at 10:00 AM, out at 1:00 PM.
- **Money:** a day risks at most $600 or the room left minus $5 (evaluation) or $10 (funded); a stop that doesn't fit goes closer, 10 points at least; a loss of the 6:35 trade counts against the 7:30 order. An evaluation takes no more than it needs to pass. 1 MNQ; evaluations 1,500 / (range in $) contracts, so 2 or more at a range of 500 points or less. An evaluation is given up below $50 of room, a funded account below $75.

## What is compared
One new Lucid 25K evaluation at the start and one every 7 sessions, at most 19, five accounts open, 252 sessions; 2,000 histories of 20-session blocks (seed 69, the ones of round 69), prices at today's level, 1-minute bars, 0.75 tick lost on every market and stop fill, $1.00 a contract, 90% of each payout kept, before tax.
- NOW: this book as it is since v2.9: evaluations with the overnight trade or the drive in a bracket; funded accounts with the drive, the added contract, the first hour, the closer stop (19 points), no overnight trade, down to $50.
- MORNING: the friend's plan for evaluations and funded accounts.
- MORNING-E: the friend's plan in the evaluations only. MORNING-F: in the funded accounts only.

## Judgement
In each of the four cells (Dec 2019 - Nov 2022 and Dec 2022 - Nov 2026, the full edge and a quarter of it gone): a plan passes if its average money is higher than NOW's, the share of histories that end below zero is at most 0.5 points higher, and the median day of payout 2 is not later. It has to pass in all four.
A plan that passes is shown to the user, who decides. Three plans are tried, so one that passes by a hair proves little. Nothing changes in the indicator, the website or the forward test before the user's word.

## Information only (not judged)
Passes and days per evaluation, funded accounts paid at least once, money per account; the years before Dec 2019; both sides with the friend's $1.34 commission; 5-minute bars; the parts of the friend's plan one at a time (without the 6:35 trade, without the 7:30 order, without the move of the stop to the entry).

## Checks
The day is written a second time in plain Python and compared (a) with the friend's own Pine code, run bar by bar on 5-minute bars without slippage, for fresh and for random accounts, and (b) with the fast version on 1-minute bars.
