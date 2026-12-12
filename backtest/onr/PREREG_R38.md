# Round 38, pre-registered: the three leads together (Dec 12 2026)

Written and committed before any run of the combinations. You asked whether the three leads can be used. Each failed
its own pre-registered test somewhere: lead 1 (S1, round 33: reverse when the 09:35 drive is stopped before noon) on
2019-22; lead 2 (T1, round 31: start a Lucid evaluation only when the evaluation trade series is $600 or more under its
high) on 2017-19; lead 3 (N1, round 36: the noise-area entry on sessions with no overnight trade and no drive) on
2017-19 and the 2011-16 CFD years. Each stays exactly as built; nothing is re-tuned.

## Candidates (fixed now)

- **C1 = N1 + S1:** the overnight trade; else the drive, reversed at its stop when stopped on a bar starting before
  12:00 (S1 as built); else the first noise-area entry (N1 as built).
- **C2 = N1 + T1:** N1's evaluation, started only on T1 sessions (T1's trade series as built, from the evaluation as
  now).
- **C3 = N1 + S1 + T1.**
Also reported, for reference: as now, N1, S1 and T1 alone. S1 and T1 have never been run on the 2011-16 CFD years.

## Measures and periods

The race as in rounds 25-37 (Lucid 25K Flex, today's bracket, 0.75 tick, $1.00 commission), on 2019-22 (A), 2022-26
(B), NQ 2017-19 and the CFD 2011-16 (round 37's file). With T1, chains wait for allowed sessions (round 31's way) and
the pass rate counts evaluations started on allowed sessions. The plan: `startbig.py`'s ladder, 205 starts, with the
candidate in every Lucid evaluation (T1 gates Lucid purchases, round 31's way).

## Decision (fixed now)

A combination is proposed for your use only if, against as now, it holds in all four periods (pass rate >= as now -
0.5, throughput >= 95% of as now's, score >= 1.05) and passes the plan rule (more in >= half the starts, median >= $0,
broke <= as now + 0.5 points). If more than one does, the one with the highest plan median wins. Otherwise nothing
changes and the forward test decides. Passing would still not be a clean out-of-sample result: every period has
already been seen by at least one of the leads; only S1 and T1 on 2011-16 are new.

## Checks

The combined class with its parts switched off equals `account.run_eval`, with only S1 on equals round 33's S1, and
with only N1 on equals round 36's N1, on every start of every period; the plan as now equals `startbig.py`'s ladder in
every column.
