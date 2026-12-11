# Round 32, pre-registered: CPI mornings in the evaluation's news rule (Dec 11 2026)

Part of the "do not stop" series; LucidFlex 25K as it is. Written before any result.

## Why this

The evaluation already skips its overnight trade into Thursday's jobless claims and the first Friday's jobs report
(08:30 ET). The monthly CPI release (also 08:30 ET) is one of the largest scheduled movers and is not in the rule.
Dates: `cpi_dates.txt` (BLS release archive and schedule, Jan 2017 - Dec 2026).

## Candidates (fixed now)

- **N1** no overnight trade into a CPI morning (the session whose 08:30 has the CPI release), as the rule does for the
  jobs report; the 09:35 drive can still trade that session.
- **N2** no 09:35 drive on CPI sessions (the overnight rule as now).
- **N3** both.

## Rules (as round 25), against the evaluation as now

Score = (throughput / as-now's) x (pass rate / as-now's). Half A: pass rate >= as-now - 0.5, throughput >= as-now's,
score >= 1.05; pick = highest score. Half B and the NQ years: the same with throughput >= 95%. Then your plan
(`startbig.py`'s ladder) with the pick in every evaluation (it is a news rule, as the existing one): more in at least
half of the starts, median >= $0, broke <= as now + 0.5.

## Checks

As now through the class equals `account.run_eval` on every start; the CPI sessions found are listed per year.
