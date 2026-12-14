# Round 54, fixed Dec 14 2026 before any result: the strategy factory (600 mechanisms on 6 markets)

## Why

You pointed out that about 30 strategy families is narrow; most researchers try hundreds of mechanisms. This round
builds mechanisms from building blocks: an entry idea × a condition × an exit, giving 25 × 6 × 4 = 600 per market. It
runs them on six markets, 3,600 tests in all, under Lucid's rules: intraday or the overnight session, flat by 16:40.

Testing more ideas finds more lucky ones, so the luck filter is set from all 3,600 at once. The 2019-26 test is used
once.

## Building blocks

All times are relative to each market's day session (d0 to d1):
- Nasdaq and S&P: 09:30-16:00;
- gold: 08:20-13:30;
- crude: 09:00-14:30;
- euro and pound: 08:20-15:00.

"Morning" is d0 + 60 minutes, "midday" is d0 + 180 minutes, and "the cut" is d0 + 210 minutes.

**Entries (25).**

*Breakouts* (stop orders a tick beyond the range, working until the cut; the Asian range's until d0):
1. the first 30 minutes' range;
2. the first 60 minutes' range;
3. the previous day session's range;
4. the overnight range (18:00 to d0);
5. the Asian range (18:00 to 03:00).

*Fades of the first touch* (in at the next bar's open, the other way, until the cut):

6. of the first 30 minutes' range;
7. of the previous day's high or low;
8. of the overnight high or low.

*Directional market orders:*

9. gap continuation at d0, when the gap is 0.1 ADR or more;
10. gap fade, under the same condition;
11. overnight-move continuation at d0;
12. overnight-move fade at d0;
13. morning momentum, the side of d0 → morning, in at morning;
14. morning reversal;
15. midday momentum, the side of d0 → midday, in at midday;
16. midday reversal;
17. previous-day continuation at d0 (the side of its close minus its open);
18. previous-day reversal;
19. multi-day trend at d0 (the previous close against its 20-day average);
20. multi-day mean reversion at d0 (the 2-day RSI of daily closes below 15 is long, above 85 short);
21. close-location continuation at d0 (the previous close in the top quarter of its range is long, the bottom quarter
    short);
22. close-location reversal;
23. opening outside the previous range, continuation at d0;
24. opening outside the previous range, fade at d0;
25. cross-market continuation at d0: the side of the other index's overnight move (the S&P's for the Nasdaq, the
    Nasdaq's for the S&P, the S&P's for gold, crude, the euro and the pound).

**Conditions (6):**
- none;
- high volatility (ADR at or above its 60-session median);
- low volatility;
- up-trend (previous close above its 20-day average);
- down-trend;
- after a narrow day (NR4).

**Exits (4):**
- out at d1, no stop;
- out at d1 with a 0.25 ADR stop;
- out at d1 with a 0.25 ADR stop and a 0.5 ADR target;
- out at the cut with a 0.25 ADR stop.

**Markets (6):** the Nasdaq, S&P, gold, crude, euro and pound, on round 40's 1-minute data with Lucid's commissions
and a tick of slippage a fill, in ADR units per session.

## Protocol

**Design 2011-18: the luck filter.** A setting needs t ≥ 3.0, and a t above the 95th percentile of the largest t among
all 3,600 when every session's results get a random sign. That is 400 draws, with one sign per day shared by all
tests.

**Test 2019 – November 13 2026, once.** Only filter survivors are tested. One passes if t ≥ 2.0 and it is positive in
both 2019-22 and 2023-26.

**Reported:**
- the 20 best design mechanisms, with their test results (information);
- how many mechanisms reach design t ≥ 2 and ≥ 3, against what luck alone gives.

**Next step:** a passing mechanism goes to step 2 (a sleeve with ONR, or a book of its own) in a new round.

## Checks

- Every survivor's trades, and those of 30 randomly chosen mechanisms, are walked again by round 40's exit rule.
- The building blocks are computed again in plain Python on 50 random sessions per market: the ranges, the gap, the
  overnight move, the 20-day average, the 2-day RSI, the close location, NR4 and the volatility median.
