# Round 34, pre-registered: limit-order pullback entries, and the pre-market move (Dec 12 2026)

Part of the "keep hunting" series. Written and committed before any result.

## Candidates (fixed now), each changing only the evaluation's 09:35 drive (the overnight trade as now)

Lucid 25K Flex, 40% rule, today's bracket (stop cap $600, target cap $500, what is still needed + $15) measured from
the fill, 0.75 tick on market and stop fills, $1.00 commission.
- **P1, pullback limit 0.05 ADR:** on a drive session (first five minutes >= 0.05 ADR), a limit order 0.05 ADR better
  than the 09:35 price in the drive's direction, good until the 10:25 bar; filled when a bar trades one tick through
  it (no slippage on the limit); if the fill bar also reaches the stop, it is stopped there; then managed to 16:00.
  No fill, no trade.
- **P2, pullback limit 0.10 ADR:** the same at 0.10 ADR.
- **M1, the pre-market move:** at 09:35, the direction of the move from 08:30 to the 09:30 open when it is at least
  0.05 ADR (instead of the first five minutes), entered at 09:35 and held to 16:00.

## Rules (as round 25), against the evaluation as now

Score = (throughput / as-now's) x (pass rate / as-now's). Half A (Dec 20 2019 - Nov 30 2022): pass rate >= as-now -
0.5, throughput >= as-now's, score >= 1.05; pick = highest score. Half B and the NQ years: the same with throughput >=
95%. Then your plan with the pick in every Lucid evaluation (more in >= half the starts, median >= $0, broke <= +0.5).

## Checks

As now through the class equals `account.run_eval`; the pick's half-B trades recomputed on the raw bars by a
separately written loop and its results re-derived with Lucid's rules written out separately.
