# Round 49, fixed Dec 14 2026 before any result: shorter dry stretches, and flipping to the inverse in a dry stretch

## Why

You asked for strategies that don't make you sit through dry stretches like the current one, where 15 or more
evaluation starts failed in a row. You also proposed an idea, in your words:

> use inflections, like a rolling x of the pnl of onr ... when it goes into a dry stretch flip on a strategy that
> inverses onr until that goes negative and then bring onr back

The evaluation versions built in earlier rounds were judged on pass rate and speed, never on dry stretches. Your flip
idea has not been tested directly. Round 47 found no reliable memory in the results, which predicts that the flip
loses. It is tested anyway, with its rules fixed here.

**Data:** the research data only:
- your MNQ file to Nov 20 2026, split into half A (Dec 20 2019 – Nov 30 2022) and half B (Dec 1 2022 – Nov 20 2026);
- NQ futures 2017-19;
- the Nasdaq CFD 2011-16 (round 37's 5-minute file).

## The dry-stretch measure (for every evaluation version)

- A new evaluation is started on every session; the T1 versions start only on their allowed sessions. This is your
  Lucid 25K Flex evaluation as now, unless the version says otherwise.
- A **pass session** is the session on which a started evaluation passes.
- A **dry stretch** is a gap of 15 or more sessions between consecutive pass sessions within a period.
- **Reported per version and period:**
  - dry stretches per 250 sessions (the decision measure);
  - the share of sessions spent inside them;
  - the longest gap;
  - runs of 15+ failed starts per 250 starts (round 47's measure);
  - the pass rate.

## Part A: evaluation versions already built

| Version | What it is |
|---|---|
| As now | Your Lucid 25K evaluation today |
| Add-on | The 50% consistency add-on (round 28) |
| N1 | Round 36: noise-area entries on sessions with no other trade |
| S1 | Round 33: failed-drive reversal |
| T1 | Round 31: start only when the evaluation trade series is $600+ under its high |
| N1 + T1 | N1, started only on T1's sessions |
| Pro P0 | Round 26: LucidPro, the book with the whole target (information; its funded side made much less in round 27) |

**Rule:**
- A version **qualifies** if its dry stretches per 250 sessions are at most 70% of as-now's in every one of the four
  periods (half A, half B, NQ 2017-19, CFD 2011-16).
- A qualifier then goes into your plan (startbig's ladder, as rounds 36-46). It must pass plan rule 3:
  - more money in at least half of the 205 starts;
  - a median start-by-start difference of at least $0;
  - broke no more than 0.5 points higher;
  - both halves of the starts at least $0.
- The pick is the qualifier passing rule 3 with the fewest dry stretches pooled over the four periods.
- If nothing qualifies, nothing changes, and the table shows what each version would trade off.

## Part B: your flip idea

**The regime**, decided each session from information up to the previous session only:
- **Into a dry stretch:** the rolling sum of the last X sessions of the normal series crosses below 0. From the next
  session on, the inverse is traded instead.
- **Back to normal**, by one of two exit rules:
  - **E1 (your rule):** the flip's own running P&L since it started goes below 0;
  - **E2:** the normal series' rolling sum is back at 0 or above.
- A new flip needs a new crossing below 0, so after an E1 exit the rolling sum must first get back to 0 or above.
- **Candidates:** X = 10, 20 or 60 sessions, times exit E1 or E2. That makes 6.

**B1, the funded book.** The book's daily series is round 47's three legs at 1 MNQ, in ADR units. The inverse of a
session is minus its result. The flipped trades' extra costs are ignored, which favours the idea.
- **The pick:** the candidate with the highest net on half A, if it beats the plain book there.
- **Confirmation:** it must beat the plain book on half B, NQ 2017-19 and CFD 2011-16.

**B2, your evaluation.**
- On the regime's flipped sessions, every open evaluation takes its trade on the opposite side, with the same
  bracket.
- The regime comes from the series of a fresh evaluation's day results, normal and flipped, known to the previous
  session.
- The same 6 candidates are scored with Part A's measure and rule.

## Checks

- **"As now"** equals `account.run_eval` on every start of every period.
- **Each earlier version** reproduces its own round's pass counts on the periods that round ran:
  - add-on: round 28;
  - N1: rounds 36 and 37;
  - S1: round 33;
  - T1: round 31;
  - Pro P0: round 26.
- **The dry-stretch measure**, the regime and the B1 totals are written again in plain Python and agree with the main
  code.
- **The flipped evaluation**, with the flip switched off, equals as now on every start.
