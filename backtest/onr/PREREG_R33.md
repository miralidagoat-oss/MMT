# Round 33, pre-registered: three simple day trades not tested before in this project (Dec 12 2026)

Asked: "so get a strategy nobody has tried. simple". Nobody can know what nobody has tried; these three are simple and
were not tested in any earlier round (in the evaluation or as legs). Written and committed before any result.

## Candidates (fixed now), each replacing only the evaluation's 09:35 drive (the overnight trade as now)

Lucid 25K Flex, 40% rule, today's bracket (stop cap $600, target cap $500, what is still needed + $15), 0.75 tick a
fill, $1.00 commission.
- **S1, failed-drive reversal:** the drive as now; if its stop is hit on a bar starting before 12:00, the position is
  reversed at the stop's fill (a stop-and-reverse) with a new bracket from the cushion left after that loss, held to
  16:00. At most one reversal a day; the day's result is the sum.
- **S2, drive with a noon exit:** the drive as now, but closed at the 11:55 bar's close if neither the stop nor the
  target was hit.
- **S3, 15-minute drive:** the direction of the move from the 09:30 open to 09:45 when it is at least 0.05 ADR, entered
  at 09:45 and held to 16:00 (not on half days).

## Rules (as round 25), against the evaluation as now

Score = (throughput / as-now's) x (pass rate / as-now's). Half A (Dec 20 2019 - Nov 30 2022): pass rate >= as-now -
0.5, throughput >= as-now's, score >= 1.05; pick = highest score. Half B (Dec 1 2022 - Nov 20 2026) and the NQ years
(Jan 12 2017 - Jun 28 2019): the same with throughput >= 95%. Then your plan (`startbig.py`'s ladder) with the pick in
every Lucid evaluation: more in at least half of the starts, median >= $0, broke <= as now + 0.5.

## Checks

As now through the class equals `account.run_eval`; the pick's half-B trades recomputed on the raw bars by a
separately written walk and its results re-derived with Lucid's rules written out separately.
