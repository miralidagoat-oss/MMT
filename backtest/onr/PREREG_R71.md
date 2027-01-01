# Round 71: a plan with nothing to do between 7:35 AM and 3:10 PM Pacific (written Dec 31 2026, before the judged run)

**The question.** ONR Morning v1 was meant for days on which nobody can look at the market during the day. But it needs somebody: the stop has to go to the entry when the price gets 0.1 of the range ahead, an order has to be cancelled at 10:00 AM, and what is open has to be
closed at 1:00 PM. Is there something better for such days?

**What is allowed.** Somebody looks at the platform at 6:35 AM and at 7:30 AM and not again before 3:10 PM. After that only what runs by itself: a stop, a target, a trailing stop, a stop that goes to the entry by itself at a set profit, and an entry order that cancels itself at a set
time. What is still open at 1:45 PM is closed by Lucid ("Any open positions will be automatically closed by Lucid Trading at 4:45 PM EST ... Holding a position past this time does not result in a failed account",
https://support.lucidtrading.com/en/articles/11404729-allowed-trading-times, dated Aug 26 2026). The data ends at 1:40 PM, so the test closes there.

**The plans.** Evaluations are this book's in all of them (3:10 PM, else 6:35 AM, one bracket), the morning trade left until Lucid closes it. They differ in the funded Lucid 25K:

| Name | 6:35 AM | 7:30 AM |
|---|---|---|
| **ONE-NUMBER (the candidate)** | one contract, trailing stop of 0.25 of the average range from the first second. No second contract, no target | one stop order a tick outside the first hour, on the 6:35 trade's side, without one on the side of the half of the first hour the price is in; the same trailing stop of 0.25; cancels itself at 10:00 |
| BOOK-PLATFORM | as in v2.9, but the first contract's stop goes to the entry by itself 0.15 ahead; the second order waits until 7:30, its stop is at the first entry and trails | as in v2.9 (both sides without a 6:35 signal, one cancels the other) |
| BOOK-PLAIN | the same with plain trailing stops of 0.25 for both contracts; at 7:30 somebody moves them to the first entry if the second one is in and the price is ahead | as in v2.9 |
| TRAIL-AND-TARGET | as ONE-NUMBER | one order as in ONE-NUMBER, with a fixed stop of 0.25 and a target of 0.5 |
| MORNING-ALONE | ONR Morning v1, its stop moved only at 7:30 if it is due by then | its order is never cancelled, everything stays until Lucid closes it |

Against them: **MORNING**, ONR Morning v1 exactly as in its code, with somebody there all day. For information BOOK, this book's v2.9 with somebody there all day.

**How the candidate was found.** On 2011 to Nov 2019 only: 1,120 settings of the funded day (trail, first stop, second contract, a stop that goes to the entry, target, one or both sides, the order's expiry, the time of the exit) and 50 of the evaluation. Settings with a stop that
goes to the entry 0.1 ahead looked best, and lost it all when the order of the prices inside a minute is assumed to be the worst possible one. So the choice was made in that worst case. There ONE-NUMBER with 0.25 was the best of the simple ones in both old periods together.
Its number is the one this book already uses twice. Nothing was found for the evaluations that isn't paid for with more losing histories.

**What has been seen of the judged years.** Round 48 had trailing stops for the 7:30 order on them (5-minute bars, sums of trades): with 0.25 from 0.25 ahead on, 9.7 of 17.6 average ranges less in Dec 2019 - Nov 2022 and 1.8 of 20.5 less after that. Round 58 had the 6:35 trade without the second
contract (worse), round 70 BOOK's with stops that nobody moves, and MORNING. So these years are not untouched, and what was seen speaks against the candidate. ONE-NUMBER itself has not been run on them.

**The run.** As in round 70: one evaluation every 7 sessions, at most 19, five accounts open, 252 sessions, 2,000 histories a cell in blocks of 20 days (the same ones for every plan), prices at today's level, $1.00 a contract, 0.75 ticks a fill, 90% of the payouts, before tax. Four cells: Dec 2019 - Nov 2022 and
Dec 2022 - Nov 2026, with the full edge and with a quarter of it gone.

**The rule.** A plan is better than the morning plan if in all four cells
1. its average is higher than MORNING's, although MORNING has somebody there all day,
2. at most 0.5 points more of its histories end below zero, and
3. its average is still higher when both are run in the worst case inside each minute.

**Which one.** Of those that pass, the one with the highest average over the four cells in the worst case. If ONE-NUMBER is within 5% of it, ONE-NUMBER, because it is two orders a day and nothing else. If none passes, nothing is recommended in place of the morning plan, and that is said.

**For information, not judged:** MORE in `r71_free.py` (the 7:30 order not cancelled, both sides, only one of the two trades, no 3:10 PM trade, other trail widths), every fill half a point worse, and the old years.

Nothing here enters the indicator, the plan, the website or the forward test without the user's word.
