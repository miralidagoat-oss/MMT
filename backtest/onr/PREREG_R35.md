# Round 35, pre-registered: volume (Dec 12 2026)

Part of the "keep hunting" series. Written and committed before any result. Every rule tested so far used prices and
the calendar only; this round uses traded volume, which both data files carry (the MNQ file Dec 2019 - Nov 2026 and
the NQ export 2017-19; no zero-volume 09:30 bars in either).

## The ideas

- Campbell, Grossman & Wang (1993) and Llorente, Michaely, Saar & Wang (2002): in large, widely held stocks and
  indexes, price moves made on heavy volume are mostly liquidity and hedging trades and tend to reverse; moves on light
  volume reverse less. So the overnight trade (which fades the day) should work better after a heavy day, and a heavy
  opening drive should be more likely to fail.
- Zarattini, Barbon & Aziz (2024) trade opening-range breakouts only in stocks with unusually heavy volume in the first
  five minutes ("in play"). The opposite prediction for the drive.

## Measures (fixed now)

- Heavy day: the RTH session's volume per RTH bar is at least the mean of the same figure over the 20 sessions before
  it (sessions with RTH bars).
- Heavy drive: the 09:30-09:35 bar's volume is at least the mean of that bar's volume over the 20 sessions before it.
- Both are known before the trade (the overnight enters at 18:10 after the day; the drive enters at 09:35 after the
  bar). A session without 20 earlier sessions trades as now.

## Candidates (fixed now)

Lucid 25K Flex, 40% rule, today's bracket (stop cap $600, target cap $500, what is still needed + $15), 0.75 tick on
market and stop fills, $1.00 commission. One trade a session as now: the overnight trade if it is taken, otherwise the
09:35 drive.
- **V1, overnight after heavy days only:** the overnight trade only when the day before it was heavy; otherwise the
  session falls to the drive.
- **V2, heavy drives only:** the drive only when its bar was heavy (no trade otherwise).
- **V3, light drives only:** the drive only when its bar was light (no trade otherwise).
- **V4, V1 and V3 together.**
- **V5, fade heavy drives:** a light drive is traded in its direction as now; a heavy drive is traded against it (same
  entry, bracket and exit rules).

## Rules (as rounds 25-34), against the evaluation as now

Score = (throughput / as-now's) x (pass rate / as-now's). Half A (Dec 20 2019 - Nov 30 2022): pass rate >= as-now -
0.5, throughput >= as-now's, score >= 1.05; pick = highest score. Half B (Dec 1 2022 - Nov 20 2026) and the NQ years
(2017-19): the same with throughput >= 95%. Then your plan with the pick in every Lucid evaluation (more in >= half the
starts, median >= $0, broke <= +0.5 points). You stay on Lucid Flex until the first payout.

## Checks

As now through the class equals `account.run_eval` on every start; the volume measures recomputed from the raw volume
file by separately written code for every session; the pick's half-B trades recomputed on the raw bars and its results
re-derived with Lucid's rules written out separately.
