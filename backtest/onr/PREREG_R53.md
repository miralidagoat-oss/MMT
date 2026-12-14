# Round 53, fixed Dec 14 2026 before any result: eight strategy families never coded here

## Why

Rounds 40-52 found nothing durable besides ONR's legs and the Nasdaq noise area. You asked for a strategy we haven't
coded. These eight families are each from a published paper or a classic trading book, and none is in rounds 1-52:
- round 40's 11 families;
- round 7's 13;
- round 44's 7;
- rounds 17-19 and 39's levels, gaps, retraces and breakouts.

## The families (grids fixed here)

**1. Pre-FOMC drift** (Lucca & Moench 2015).
- Markets: S&P, Nasdaq.
- Long on FOMC announcement days, from the session's start (18:05 the evening before), 09:30 or 12:00, to 13:55.
- 3 settings per market.

**2. Pre-holiday drift** (Ariel 1990).
- Markets: S&P, Nasdaq.
- Long on the last session before an NYSE holiday, from 18:05 or 09:30, to 16:00 or 16:40.
- 4 per market.

**3. Month-end rebalancing** (Harvey, Mazzoleni & Melone 2025).
- Markets: S&P, Nasdaq.
- On the last K sessions of the month (K = 1, 2 or 3), trade against the month's move so far, through the previous
  session's close, when that move is at least q (0% or 2%). The market's own move stands in for the stock-bond gap.
- From 09:30 to 16:00, or 18:05 to 16:40.
- 12 per market.

**4. London-open breakout.**
- Markets: Nasdaq, S&P, gold, crude, the euro (6E) and the pound (6B).
- The range is the 00:00-03:00 high and low. Stop orders a tick beyond it work from 03:00 until either:
  - 09:30, then out at 11:30; or
  - 11:30, then out at 16:00.
- Stop at the range's other side or at 0.25 ADR. Target none, 1× or 2× the stop.
- 12 per market.

**5. Narrow-range and inside-day breakout** (Crabel 1990).
- Markets: Nasdaq, S&P, gold, crude.
- After an NR7, NR4 or inside day (day-session range), stop orders work at the first 5, 15 or 30 minutes' range,
  until 13:00.
- Stop at the other side; out at the day's end.
- 9 per market.

**6. Intraday periodicity** (Heston, Korajczyk & Sadka 2010).
- Markets: Nasdaq, S&P, gold, crude.
- In each half-hour of the day session, trade the side of that half-hour's summed returns over the last 1, 5 or 20
  full sessions. In at the half-hour's start, out at its end.
- 3 per half-hour per market.

**7. Volatility-spike reversal.**
- Markets: S&P with Cboe's VIX; Nasdaq with Cboe's VXN.
- Long the next session when the index's last close either:
  - rose by at least 10%;
  - rose by at least 20%; or
  - closed above its 252-day 90th percentile.
- From 09:30 to 16:00, or 18:05 to 16:40.
- 6 per market.

**8. Nasdaq-S&P spread reversion** (pairs trading, Gatev, Goetzmann & Rouwenhorst 2006).
- At checks every 15 or 30 minutes from 10:00: z is the Nasdaq's move since 09:30 minus the S&P's, in units of its
  20-session standard deviation at that time.
- When |z| ≥ 1.5, 2.0 or 2.5: sell the leader and buy the laggard at equal ADR risk. Out when z crosses 0, or at 16:00.
- 6 settings.
- Before any live use, Lucid's rules on holding both sides of correlated markets in one account must be checked.

## Protocol (as round 40)

**Data:**
- round 40's 1-minute data: the Nasdaq, S&P, gold and crude CFDs, and the euro and pound from stage 2, January 2011 –
  November 2026;
- Cboe's daily VIX and VXN closes, downloaded Dec 14 2026.

**Costs and units:** Lucid's commissions and a tick of slippage per fill, with results in ADR units per session. The
spread is the sum of both legs.

**Design, 2011-18.**
- Each setting gets its t.
- **Family-wise guard:** t ≥ 3.0, and above the 95th percentile of the largest t among all settings when every
  session's results get a random sign. That is 400 draws, with one sign per day shared by all settings.

**Test, once, 2019 – November 13 2026.**
- Only settings that pass the guard are tested.
- One passes if t ≥ 2.0 and it is positive in both 2019-22 and 2023-26.

**Reported for information:** each family's best design setting and its test.

**Next step:** a passing setting goes to step 2 (a sleeve with ONR, or a book of its own) in a new round.

## Checks

- Every family run through round 40's single-trade engine has its trades walked again by `check_log`.
- The spread family is written again in plain Python and agrees on every session.
- FOMC days are 8 a year and NYSE holidays 9 to 10 a year, by count.
- The VIX and VXN dates are aligned to the session before each trade.
