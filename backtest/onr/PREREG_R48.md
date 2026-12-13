# Round 48, fixed Dec 13 2026 before any result: a no-progress exit in the evaluation, and ADR trailing stops on the funded legs

## Why

You asked whether the trade profile can be used in our favour. Round 12's profile of the evaluation's trades found two
things:
- Losing trades rarely go far your way first. Their best point is a median 0.13-0.17 ADR in their favour.
- Winners often dip first. A quarter of them dip more than 0.26 ADR before winning.

Earlier rounds used these findings, and each failed:
- round 10: break-even stops;
- round 12: MAE stops;
- round 25: tight brackets;
- round 34: pullback limit entries.

Two uses are untested:
- **A. A no-progress exit in the evaluation.** A trade that hasn't moved your way by a set time is more likely a loser,
  so it exits before it can hit the full stop. In the evaluation, a smaller loss leaves room for the next trade.
- **B. An ADR trailing stop on the funded legs, where wins are not capped.** This covers the overnight trade (held to
  09:30, no target) and the IB trade (with its target replaced by the trail).

Only the research data to Nov 20 2026 is used. The forward test's new sessions stay untouched.

## Part A: the evaluation

The evaluation is your Lucid 25K Flex with the 40% rule, otherwise as now: the forward test's settings, 0.75 tick on
market and stop fills, $1.00 commission.

**The rule.** At the close of the last bar before time T, the trade exits at the next bar's open (0.75 tick slippage)
if both:
- it is still open;
- its close is less than x × ADR beyond its fill price in its favour.

Otherwise it is managed as now, and stops or targets hit before T work as now.

**Candidates:**
- The 09:35 drive (held to 16:00): T = 10:30, 11:30 or 13:00, and x = 0 or 0.10. That makes 6.
- The overnight trade (18:10 to 09:30): T = 00:00 or 04:00, and x = 0 or 0.10. That makes 4.

**Rules, per leg** (as rounds 25, 34 and 36). Score = (throughput / as-now's) × (pass rate / as-now's).
- **Half A** (Dec 20 2019 – Nov 30 2022): pass rate ≥ as-now's − 0.5 points, throughput ≥ as-now's, and score ≥ 1.05.
  The pick is the highest score.
- **Half B** (Dec 1 2022 – Nov 20 2026) **and NQ 2017-19:** the same, except throughput only has to be ≥ 95% of
  as-now's.
- **Your plan:** a confirmed pick goes into every Lucid evaluation in your plan. It must pass plan rule 3:
  - more money in at least half of the 205 starts;
  - a median start-by-start difference of at least $0;
  - broke no more than 0.5 points higher;
  - both halves of the starts at least $0.
- If both legs' picks are confirmed, the plan also runs them together. The adopted version is the one that passes rule
  3 with the higher typical result.

## Part B: the funded legs

Measured at 1 MNQ, with one tick a fill and $1.00 commission, in ADR units.

**The trailing stop.** Once the best price since entry is a × ADR in the trade's favour, the stop follows it at d × ADR
behind and never loosens. It is checked bar by bar in the same order as the pyramid's trail:
1. the stop (an open past it fills at the open);
2. the target, where there is one;
3. the best price and the trail, for the next bar.

**Candidates:**
- **Overnight** (stop 0.5 ADR, out at 09:30, no target): (a, d) = (0.25, 0.25), (0.25, 0.5), (0.5, 0.25), (0.5, 0.5),
  (0.75, 0.25) or (0.75, 0.5). That makes 6.
- **IB** (stop 0.25 ADR, the 0.5 ADR target removed, out at 16:00): (a, d) = (0.25, 0.25), (0.5, 0.25) or (0.5, 0.5).
  That makes 3.

The sessions are round 44's book legs: the overnight trade on its score side, and the IB on the drive's side.

**Rules, per leg.**
- **The pick:** the candidate with the largest gain in net over the leg as built on half A, if the gain is positive.
- **Confirmation:** the gain must also be positive on half B, NQ 2017-19 and the Nasdaq CFD 2011-16.
- **Your plan:** a confirmed pick goes into your plan under rule 3. If both legs confirm, they also run together, as in
  part A.

## Checks

- **With the change off:**
  - the evaluation class equals `account.run_eval` on every start of every period;
  - the trailing manager equals the published legs (`r7_accounts`' precompute) on every session, for the overnight
    trade on both sides and for the IB.
- **A second implementation**, written separately over the raw 5-minute bars found by their timestamps, equals the
  main one for every candidate on every session. That covers the evaluation trade's exit with a fresh bracket, and the
  funded legs.
