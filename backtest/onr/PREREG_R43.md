# Round 43, pre-registered: a "today's market" hunt, picked on 2019-22 and tested once on 2023-26 (Dec 12 2026)

Written and committed before any run. Round 40 (picked on 2011-18, tested on 2019-26) found nothing, but some edges
(the noise area, the ORB) work in the 2020s market and not before. This round looks for edges inside today's market:
the same 11 families, grids, data, fills, costs, guard and deep stage as round 40 (`r40_hunt.py`), on all 11 markets
(Nasdaq, S&P, gold, crude, 6E, 6J, 6B, 6A, 6C, 6S, micro silver) and every ordered market pair.

## Changes from round 40 (fixed now)

- **Design** Jan 2019 - Dec 2022; **test** Jan 2023 - Nov 2026, run once for the final settings only.
- Test pass: t >= 2.0; at least 3 of the 4 years positive; still positive at 2 ticks a fill; at least 100 trades.
- Design minimum 150 trades, guard (t >= 3.0 and above the family's 95th percentile random-sign maximum, 400 draws), deep
  stage and walk-forward (re-picked each year from 2021 on) as round 40.

## Caveats stated now

The Nasdaq's 2019-26 years have been used in many earlier rounds (7-39), so a Nasdaq result here is not clean; the
other 10 markets have not been searched on these years. An edge that only works in today's market can stop when the
market changes, so a survivor goes to the evaluation race, the plan and the forward test before any money.
