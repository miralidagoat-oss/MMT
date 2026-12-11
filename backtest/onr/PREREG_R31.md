# Round 31, pre-registered: when to start an evaluation (Dec 11 2026)

Part of the "do not stop" series; LucidFlex 25K as it is, same price, same trades. Only the day an evaluation is
started changes, by information known at that session's start. Written before any result.

## Why this

Earlier (the "starting inside a dry stretch" analysis) plans started while the evaluation trade was below its last high
did better within the same year (+$40,055, p 0.011). If the trade's results mean-revert, evaluations started in dry
stretches should pass more often.

## Candidates (fixed now)

"The trade series" = each session's evaluation trade at a fresh Lucid 25K bracket (overnight, else the 09:35 drive;
$0 on sessions without one), known up to the previous session.
- **T1** start only when the series' running total is at least $600 under its last high.
- **T2** start only when the series' last trade lost.
- **T3** start only when its last two trades lost.
- **T4** start only when ADR is above its median of the previous 60 sessions; **T5** only when below.
A slot that may not start waits for the next session that allows it.

## Rules (as round 25), against starting on every session

Pass rate over the evaluations each rule starts; throughput = passes per 100 sessions of one slot (20 chains, waiting
sessions counted). Score = (throughput / as-now's) x (pass rate / as-now's). Half A: pass rate >= as-now - 0.5,
throughput >= as-now's, score >= 1.05; pick = highest score. Half B and the NQ years: the same with throughput >= 95%.
Then your plan (`startbig.py`'s ladder) buying Lucid evaluations only on the pick's days: more in at least half of the
starts, median >= $0, broke <= as now + 0.5.

## Checks

The trade series is `account.EvalAccount`'s first trade from a fresh start on every session (the same code); the
evaluations themselves are `account.run_eval`.
