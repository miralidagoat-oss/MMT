# Round 42, pre-registered: the funded accounts, the biggest lever (Dec 12 2026)

Written and committed before any run. The lever what-if (`lever_whatif.py`) showed funded payouts are about 4 times
more valuable than all the evaluations together (+10% funded payouts = +$40,551 a start over 3 years). This round tries
changes to how the plan's funded accounts trade and withdraw, one at a time, inside your plan (`startbig.py`'s ladder,
205 starts, 36 months, 0.75 tick, $1.00 commission, your prices). Every funded account type in the plan gets the change
(Lucid 25K / 50K / 150K and Topstep 25K / 50K / 150K); the Lucid-only version is reported as information.

## Candidates (fixed now)

- **A, 25% smaller:** contracts and day budget x 0.75 (sizing reference 350 -> 262.5 points, day budget x 0.75).
- **B, 25% bigger:** contracts and day budget x 1.25 (437.5 points, day budget x 1.25).
- **C, smaller near the floor:** `cushion_frac` 0.5 (round 3's rule): the day budget is at most half the cushion above the
  max loss, contracts scaled down with it.
- **D, minimum payouts:** request the $500 minimum each time instead of the most allowed (keeps more cushion).
- **E, add the noise-area leg** (round 7's F3, as built in `r7_accounts.py`) to the funded book.
- **F, add the ORB leg** (round 7's F1, as built) to the funded book from the start.

## Decision (fixed now)

A change is proposed to you if, against the plan as now: more in at least half the 205 starts, median start-by-start
gain >= $0, broke at most 0.5 points worse, and the median gain >= $0 in both halves of the start dates (the first 103
starts and the last 102). If two or more pass, their combination is run next under the same rule. The plan as now must
equal `startbig.py`'s saved ladder in every column.
