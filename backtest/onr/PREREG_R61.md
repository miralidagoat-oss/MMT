# Round 61, fixed Dec 22 2026 before any account result: round 59's survivors in your accounts

## What survived round 59, and what did not

* **Gold's night range breakout (René Balke, YouTube) is the find.** High and low of 01:05-04:05 London; a buy stop and a sell
  stop at them until 15:00 London, one trade a day; stop 1% of the price; out at 16:55 London. No setting of it was tuned
  here.
* The opposite-of-a-grid results came mostly from the fill assumption (`notes_before_test.txt`). With honest fills only the Nasdaq
  version with 0.2-ADR steps still makes money, and it misses the test bar with cautious ones (t 1.55).
* Silver 18:00-19:00 was a quirk of spot quotes: real silver futures show t 0.88.
* Six Nasdaq rules passed as part of the 20 best: Kaufman efficiency ratio, Choppiness, Keltner, point and figure (all on 60-minute
  bars with the 1.5 / 3 ATR bracket), DeMark's second pivot level, and simply long from 18:00 to 09:30.

Already seen before this file: every survivor's results per session, gold's by year, side and neighbouring settings, and that
real gold futures (Yahoo, 2.4 years) agree with the spot file. Not seen: any of them inside an evaluation, a funded account or
the plan.

## Prices, costs

* Everything at today's contract size: each session's prices times 28,200 / the Nasdaq's price that day, and 3,612 / gold's. (The
  published plan on this basis: typical 3 years $285,831, broke 2.9%.) History as it was is reported beside it.
* MNQ as in the plan: $1.00 a round turn and 0.75 tick a side. MGC (micro gold, $10 a dollar of gold): $1.60 commission and 2 ticks
  a side, $5.60 a round turn.
* Stop orders fill at the level or the open beyond it; stops before targets inside a minute; in the entry minute only the stop
  counts.

## Accounts (Lucid 25K rules first; other sizes scale by maximum loss, m = maximum loss / $1,000)

Evaluation styles, one trade a day at most:

* **E0** the book as now.
* **E1** gold alone, n x m micros (n = 1, 2, 3): stop the nearer of 1% and the book's own limit (min($600 m, cushion - $5 m)); target
  the book's own ($500 m at most, by the best-day rule).
* **E2** the book's overnight trade when it has a signal, otherwise gold as in E1; the 09:35 drive only if gold did not fill.

Funded styles:

* **F0** the book as now.
* **F1** gold alone, floor(g x m) micros, at least 1 (g = 1 or 1.5): stop the nearer of 1% and what the day's room allows (the book's
  room: min($600 m, cushion - $10 m)); no target.
* **F2** the book with gold between the overnight trade and the drive (time order), at F1's size, only if its full 1% stop fits in what
  is left of the room; the drive and the first-hour breakout then need what is left.

The six Nasdaq rules: **E1** with the book's bracket on their first signal of the day, and **F2** (their own stops and targets, the
book's number of contracts, in time order).

## Measures and choices

* One slot, always filled: evaluation, funded account, new evaluation. Its net money a session (90% of payouts minus fees), passes per
  100 evaluation sessions, payouts per funded account.
* n and g are chosen on sessions through Nov 2022 (gold alone: from 2011; with the book: from Dec 2019). Confirmation: Dec 2022 on.
* A Nasdaq rule goes on to the plan only if its slot makes more than the book's in both parts.

## The plan (205 starts, 36 months, `r60_sim.py`), against the plan as now

* **S1** gold alone in every account; **S2** every other purchase is a gold-alone account, the rest the book; **S3** E2 and F2 in every
  account; **S4** the best evaluation style and the best funded style of the choice above, everywhere.
* Pass (plan rule 3): more money in at least half of the 205 starts, the median difference above zero in both halves of the
  starts, broke at most 0.5 points higher.
* Then, for information: the same with half of gold's edge, with none of it, and on history as it was.

Nothing enters the forward test, the indicator or your instructions without your word.
