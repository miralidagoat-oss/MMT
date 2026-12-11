# Round 26, pre-registered: the LucidPro evaluation (no consistency rule) with strategies built for it (Dec 11 2026)

Part of the "do not stop until something works" series. Written and committed before any result.

## Why this

Lucid's help center (LucidPro evaluation article, Aug 26 2026; drawdown article): the LucidPro evaluation has the same
profit target and max loss as LucidFlex ($1,250 / $1,000 at 25K, $3,000 / $2,000 at 50K), an end-of-day trailing max
loss that locks at +$100, no time limit, and **no consistency rule** ("Pass the evaluation in one trading day"); the
daily loss limit is optional ($1,200 at 50K, none at 25K). LucidFlex's evaluation has the 40% rule. The 40% rule is
what cut the ORB's 10R wins off in rounds 24-25: without it one ORB win of about 1 ADR at 1 MNQ passes a 25K
evaluation. Prices are not part of the rules (Lucid's pricing page refused automated reading); cost per pass is
reported when prices are found.

## Candidates (fixed now), on a LucidPro evaluation at 25K and at 50K (no daily loss limit)

The baseline is your evaluation as it is: LucidFlex (40% rule), as now, same size.
- **P0** the book's evaluation logic on Pro rules: the bracket's target cap is the whole profit target (no 40% cap),
  passing at the target.
- **P1 / P2 / P3** the ORB only: at 09:35 in the drive's direction (first five minutes >= 0.05 ADR, not half days),
  1 / 2 / 3 MNQ x (max loss / $1,000), stop 0.10 ADR, target the smaller of 1 ADR and what is still needed plus
  $15 x m; contracts cut to what fits inside the cushion less $5 x m; out at 16:00.
- **P4 / P5** the overnight trade as now (today's bracket), else P1's / P2's ORB.

## Rules (as round 25), per size, against LucidFlex as now

Score = (throughput / baseline's) x (pass rate / baseline's).
1. Half A (Dec 20 2019 - Nov 30 2022): pass rate >= baseline - 0.5 points, throughput >= baseline's, score >= 1.05;
   the pick is the highest score.
2. Half B (Dec 1 2022 - Nov 20 2026) and the NQ years (Jan 12 2017 - Jun 28 2019): the pick again has pass rate >=
   baseline - 0.5, throughput >= 95% of the baseline's and score >= 1.05.
3. A confirmed pick then goes to your plan in a follow-up round that models LucidPro's funded accounts (their own
   payout rules: 40% consistency per payout cycle, $250 / $500 profit goal, $1,000 then $1,500 caps at 25K, and so on),
   pre-registered before it runs. Nothing changes before that.

## Checks

The baseline reproduces `account.run_eval` on every start; P0 is `account.EvalAccount` itself with the Pro rules; the
ORB strategies' half-B trades are recomputed on the raw bars and their results re-derived with Pro's rules written out
separately (for every confirmed pick).
