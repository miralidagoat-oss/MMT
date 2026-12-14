# Round 55, fixed Dec 14 2026 before any result: rules driven by non-price information

## Why

Rounds 40-54 tested thousands of rules built from the traded market's own price bars. You asked for rules that are not
price patterns. Each rule below takes its signal from information outside the traded market's bars:
- the options market (Cboe's volatility indexes);
- trader positioning (CFTC Commitments of Traders);
- rates, credit and the dollar (Yahoo daily closes of the 10-year yield, the HYG high-yield bond ETF and the dollar
  index);
- Bitcoin's weekend move;
- scheduled flows (options expiration, futures roll, quarter-end).

FRED could not be reached from here, so Yahoo's series stand in.

## Data and timing

**Sources:**
- Cboe's VIX, VIX3M, VIX9D, VVIX and SKEW daily closes (downloaded Dec 14 2026);
- the CFTC's futures-only Traders in Financial Futures and Disaggregated reports, 2010-2026;
- Yahoo daily closes of ^TNX, HYG, DX-Y.NYB and BTC-USD.

**Timing:**
- A session uses the last close dated before its day.
- A COT report (positions on a Tuesday, published that Friday) is used from the session 6 days after its date.

**Trading:** round 40's 1-minute data and single-trade engine, Lucid's costs, results in ADR units. The trades are
market orders, in one of two windows:
- **day:** from the day session's start to its end (S&P and Nasdaq 09:30-16:00; gold 08:20-13:30; crude 09:00-14:30);
- **session:** from 18:05 to 16:40.

Each rule below runs in both windows unless it says otherwise.

## The rules (126)

**1. The options market** (S&P and Nasdaq; the VIX ratios are used for both)
- 1a. Calm term structure: VIX / VIX3M below 0.80, 0.85 or 0.90 → long.
- 1b. Inverted term structure: VIX / VIX3M above 1.00 or 1.05 → long (fear passing).
- 1c. Short-term stress: VIX9D / VIX above 1.00 or 1.10 → long.
- 1d. Vol-of-vol spike: VVIX up at least 10% or 15% in a day → long.
- 1e. SKEW above its 252-day 90th percentile → short; SKEW below its 10th percentile → long.

**2. Positioning (CFTC)**
- 2a. Leveraged funds' net position as a share of open interest, in E-mini S&P (for the S&P) and E-mini Nasdaq-100
  (for the Nasdaq). In the top 10% or 20% of its last 156 weeks → short; in the bottom → long.
- 2b. Asset managers' weekly change in that net share. In the top 20% or 10% of its last 52 weeks → long; in the
  bottom → short.
- 2c. Managed money's net share in gold and crude, contrarian as in 2a, at 10% or 20%.

**3. Rates, credit and the dollar**
- 3a. The 10-year yield moved by 5 or 8 bp or more: down → long the S&P, Nasdaq and gold; up → short.
- 3b. HYG fell by 0.5% or 1.0% or more → short the S&P and Nasdaq; rose by as much → long.
- 3c. The dollar index rose by 0.4% or 0.7% or more → short gold and crude; fell by as much → long.

**4. Bitcoin's weekend move.** Friday's close to Sunday's close, on UTC daily bars, at least 0%, 2% or 4% → the same
side on Monday's day session, for the S&P and Nasdaq.

**5. Scheduled flows** (S&P and Nasdaq)
- 5a. Monthly options-expiration week (Monday to Friday of the third Friday's week) → long.
- 5b. The week after expiration → short.
- 5c. Quarterly (triple-witching) expiration week → long.
- 5d. Roll week (the week before the quarterly expiration week) → long.
- 5e. VIX expiration day (the Wednesday 30 days before the next month's third Friday) → long.
- 5f. Quarter-end (the last two sessions of March, June, September and December) → long.

## Protocol (as rounds 40 and 53)

**Design, 2011-18: the luck filter.** A rule needs t ≥ 3.0, and a t above the 95th percentile of the largest t among
all 126 rules when every session's results get a random sign. That is 400 draws, with one sign per day shared by all
rules.

**Test, once, 2019 – November 13 2026.** Only filter survivors are tested. One passes if t ≥ 2.0 and it is positive in
both 2019-22 and 2023-26.

**Reported for information:** each family's best design rule.

**Next step:** a passing rule goes to step 2 in a new round.

## Checks

- Every survivor's trades, and each family's best rule's trades, are walked again by round 40's exit rule.
- The signal each session uses is looked up again in plain Python on 50 random sessions per market: the Cboe ratios,
  the COT shares and ranks, the yield, HYG and dollar moves, Bitcoin's weekend move and the calendar flags.
- The COT parsing has one report a week per market, with no gap over 3 weeks.
