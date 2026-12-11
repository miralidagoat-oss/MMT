# Round 21, pre-registered: a better way to pass the evaluation (Dec 11 2026)

Asked: "just find a better eval passing strategy. thats the biggest goal you have to do". Written and committed before
any result of this round.

## What the evaluation is now

One bracket trade a session (`account.EvalAccount`, the indicator's EVAL phase): the 18:10 overnight trade when the
overnight score fires (not into Thursday or first-Friday 08:30 news), else the 09:35 opening drive (the first five
minutes moved at least 0.05 ADR). The bracket risks up to $600 x (max loss / $1,000) and aims for up to 40% of the
profit target ($500 at Lucid 25K), sized to 1 MNQ at Lucid 25K at today's ranges: a 300-point stop and a 250-point
target. The trailing $1,000 max loss means two losses from a high end it; three wins pass it. At the eval trade's 56%
win rate, "three wins before two losses" is 41%, close to the 42.5% observed (`eval_risk.py`, 0.75 tick).

## Candidates (54 settings, fixed now)

Every combination of:
- **legs** (3): as now (overnight, else drive); drive only (no overnight trade in the evaluation); as now, else the
  10:30 IB breakout with the same bracket on a session with neither (round 6's `ib_fallback`).
- **the evaluation's drive threshold** (3): 0.05 ADR (as now), 0.10, 0.15 (funded accounts keep 0.05).
- **bracket caps** (6), as (stop cap x, target cap x): (1, 1) as now; (0.75, 1); (0.53, 1) (three losses fit inside
  $1,000); (1, 0.84) (target $420, three wins still pass); (0.75, 0.84); (0.53, 0.84).

## Data and measures

- Your MNQ file (Dec 2019 - Nov 20 2026) at 0.75 tick a fill, $1.00 commission, drive 0.05 elsewhere. A Lucid 25K
  evaluation (40% rule) started on every session, traded alone to its pass or fail; open ones at the end dropped.
- **Half A** (selection): evaluations started Dec 20 2019 - Nov 30 2022. **Half B**: Dec 1 2022 - Nov 20 2026.
  **Untouched**: your NQ futures Jan 3 2017 - Jun 28 2019, used by no decision of this round.
- Measures per setting and period: pass rate; **throughput** = passes per 100 sessions of one slot (an evaluation
  started, the next one the session after it ends; 20 chains starting on the period's first 20 sessions); sessions to
  pass and to fail (median); the share over within 5 sessions.

## Decision rules (fixed now)

1. **Selection on half A:** among the 53 settings other than as-now, those with throughput at least as-now's and a pass
   rate at least 2 points above as-now's; the pick is the one with the highest pass rate (ties: higher throughput). If
   none qualifies, the round ends: no better evaluation found.
2. **Confirmation:** the pick must, in half B and on the untouched NQ years, pass at least 2 points more often than
   as-now and keep at least 95% of as-now's throughput.
3. **Your plan:** `startbig.py`'s ladder (205 starts, 36 months, 0.75 tick) with the pick on Lucid's evaluations
   (Topstep's Combines as now): it must make more than as-now in at least half of the starts, with a median start-by-start
   difference of $0 or more, and broke no more than 0.5 points above as-now's. Reported also with the pick on every
   evaluation, for information.
4. Only if 1-3 hold does the indicator change; otherwise the best settings are reported as leads, not adopted.

## Checks

- As-now reproduces `account.run_eval` exactly on every start of every period, and the plan as-now reproduces
  `startbig.py`'s ladder in every column.
- The bracket caps: the evaluation's stop and target in $ are printed for one session per cap pair and checked against
  the formula.
- The pick's evaluation trades are recomputed on the raw bars (`mae_test.ref_eval_exit`) on every traded session of
  half B: same entry and exit.
