# Round 24, pre-registered: the ORB leg inside the evaluation (Dec 11 2026)

Asked: "just find something that works ... on any market, on anything at all ... do not stop". Written and committed
before any result of this round. This is the first of a series of rounds; each is judged by its own fixed rules, and
the running count of everything tried is kept in the README.

## Why this

The ORB leg (09:35, the first five minutes' direction when they moved at least 0.05 ADR, stop 0.10 ADR, target 1 ADR =
10R, out at 16:00) is the strongest out-of-sample edge this project has found (round 7 and round 19: t 2.20 on
2023-26 at 1 tick, +0.29R a trade on NQ 2017-19, +0.33R on the CFD 2011-20). It has never been tested with its own
exits inside an evaluation: the indicator keeps it out ("never in an eval"), because at Lucid 25K a 10R win is far over
the $500 daily cap; round 7's "eval+F1" only put the evaluation's bracket on its signal. At Lucid 50K / 150K and at
Topstep the caps are larger. Per unit of risk its edge is several times the evaluation bracket's (about +0.3R against
+0.03-0.05R), which by the goal-reaching literature (round 22) should help the race if the lumpy wins do not undo it.

## Candidates (fixed now), on each of the plan's six evaluation types

Lucid 25K / 50K / 150K (40% rule), Topstep 25K (static max loss, $500 daily limit, 90 days), Topstep 50K / 150K; each
with its own rules exactly as the plan uses them (`plan_search.CFG[...]["ek"]`). Per evaluation type:
- **O1, the ORB only:** each session with the ORB signal (not half days): n MNQ, stop 0.10 ADR, target 1 ADR, cut to
  the evaluation's daily cap (target x the consistency share) and to what is still needed plus $15 x m; n = the largest
  number whose 1 ADR win fits under the cap (at least 1), fewer if n stops would not fit inside the cushion less $5 x m
  (and the daily loss limit); none if not even 1 fits.
- **O2, the overnight trade, else the ORB:** the evaluation's overnight trade as now; on sessions without it, O1's
  trade in place of the 09:35 drive.
- **O3, the book plus the ORB:** the evaluation as now (overnight, else the drive) and O1's trade as well, the
  bracket's stop cap reduced by the ORB's possible loss so the day's worst case stays inside the cushion less $5 x m.

## Data, measures, decision rules (as round 21), per evaluation type

- MNQ file, 0.75 tick a fill, $1.00 commission; an evaluation started on every session and traded alone; open ones
  dropped. Half A (selection) = starts Dec 20 2019 - Nov 30 2022; half B = Dec 1 2022 - Nov 20 2026; untouched = NQ
  Jan 12 2017 - Jun 28 2019.
- Measures: pass rate; throughput (passes per 100 sessions of one slot, 20 chains); sessions to pass and to fail; the
  share over within 5 sessions.
1. **Selection on half A:** throughput at least as-now's and a pass rate at least 2 points above; the pick is the
   highest pass rate (ties: throughput). None: as now for that type.
2. **Confirmation:** in half B and on the NQ years the pick passes at least 2 points more often and keeps at least 95%
   of as-now's throughput.
3. **Your plan:** `startbig.py`'s ladder (205 starts, 36 months, 0.75 tick) with every confirmed pick on its
   evaluation type at once: more than as-now in at least half of the starts, a median start-by-start difference of $0
   or more, broke no more than 0.5 points above.
4. Only if 1-3 hold does the indicator change.

## Checks

- The race class with "as now" reproduces `account.run_eval` with each type's own rules on every start of every period.
- Every confirmed pick's half-B trades recomputed on the raw bars (`mae_test.ref_eval_exit`) and its results
  re-derived with the type's rules written out separately.
- The plan as now reproduces `startbig.py`'s ladder in every column.
