# Round 36, pre-registered: round 7's other out-of-sample passes, in the evaluation race (Dec 12 2026)

Part of the "keep hunting" series. Written and committed before any result. Round 7 searched 1,556 published
day-trading configurations and three passed its out-of-sample test (Jan 2023 - Nov 2026): the ORB (round 24 put it in
the evaluation), the noise-area breakout (F3) and long every Monday (F9). F3 and F9 have never been tried in the
evaluation race.

## The strategies, exactly as round 7 picked them on 2019-2022 (`research7.py`, not re-tuned)

- **Noise area (Zarattini, Aziz & Barbon 2024):** bands around max / min(09:30 open, prior close) at 1.5 x the average
  absolute move from the open to that time of day over the 21 previous full sessions; checked on the 30-minute closes
  from 10:00 to 15:30; the first close outside a band enters at the next bar's open in that direction.
- **Mondays:** long on Mondays.

## Candidates (fixed now)

Lucid 25K Flex, 40% rule, today's bracket (stop cap $600, target cap $500, what is still needed + $15) from the fill,
held to 16:00 at the latest, 0.75 tick on market and stop fills, $1.00 commission, one trade a session.
- **N1, the noise area as a third choice:** the overnight trade, else the 09:35 drive, else the session's first
  noise-area entry.
- **N2, the noise area instead of the drive:** the overnight trade, else the first noise-area entry.
- **M1, Mondays long:** the overnight trade, else on Mondays long at 09:35 (the drive's entry and window), else the
  drive as now.

## Rules (as rounds 25-35), against the evaluation as now

Score = (throughput / as-now's) x (pass rate / as-now's). Half A (Dec 20 2019 - Nov 30 2022): pass rate >= as-now -
0.5, throughput >= as-now's, score >= 1.05; pick = highest score. Half B (Dec 1 2022 - Nov 20 2026) and the NQ years
(2017-19): the same with throughput >= 95%. Then your plan with the pick in every Lucid evaluation (more in >= half the
starts, median >= $0, broke <= +0.5 points). You stay on Lucid Flex until the first payout.

Known limit: round 7's roll offsets for the prior close start in 2019, so on the 8 roll sessions of 2017-18 the
noise-area anchor uses the unadjusted prior close.

## Checks

As now through the class equals `account.run_eval` on every start; the noise-area first entries recomputed for every
session from the bars by separately written code; the pick's half-B trades recomputed on the raw bars and its results
re-derived with Lucid's rules written out separately.
