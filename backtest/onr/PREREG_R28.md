# Round 28, pre-registered: Flex with the 50% add-on at 25K (and 50K) (Dec 11 2026)

Part of the "do not stop until something works" series; you stay on LucidFlex, so this round keeps Flex and changes
only the evaluation's consistency rule you buy. Written and committed before any result.

## Why this

Lucid's LucidFlex evaluation article: "Pass in as few as 3 days with 40% consistency, or 2 days with the 50% consistency
add-on" ($10 more at your prices). With the add-on the bracket's target cap is 50% of the profit target ($625 at 25K),
so two wins (and a small last trade) pass instead of three. The funded account is the same LucidFlex funded account.
The add-on was judged long ago on the CFD data at 50K (no gain) and used in old budget plans at 25K, but never in the
evaluation race on your MNQ file nor as your plan's 25K step.

## Candidates (fixed now)

- **F25a:** Lucid 25K Flex with the add-on (`plan_search.CFG["L25a"]`: the book's evaluation as now, cons 0.5), against
  L25f as now.
- **F50a:** Lucid 50K Flex with the add-on (`L50a`), against L50f as now (information for rule 3's variant B).

## Rules (as round 25, against the same size's 40% evaluation as now)

Score = (throughput / baseline's) x (pass rate / baseline's).
1. Half A (Dec 20 2019 - Nov 30 2022): pass rate >= baseline - 0.5 points, throughput >= baseline's, score >= 1.05.
2. Half B (Dec 1 2022 - Nov 20 2026) and the NQ years (Jan 12 2017 - Jun 28 2019): the same, throughput >= 95%.
3. Your plan (`startbig.py`'s ladder, 205 starts, 36 months, 0.75 tick), variant A: the plan's Lucid 25K evaluations
   with the add-on at $60.30 (if F25a is confirmed): more in at least half of the starts, median start-by-start
   difference >= $0, broke <= as now + 0.5. Variant B (information): the add-on at 25K and at 50K ($98.20).

## Checks

Both are `account.EvalAccount` itself (`account.run_eval` with each config's own settings); the plan as now reproduces
`startbig.py`'s ladder.
