# Round 52, fixed Dec 14 2026 before any result: a second book around the noise area, built from entire other strategies

## Why

You clarified that by sleeves you meant entire other strategies, as the ONR book holds three different ones: the
overnight trade, the drive and the IB. So this round builds a second book the way ONR's legs were put together:
- the noise area as its core;
- other complete strategies as sleeves, chosen because they add to the book and move apart from what is already in
  it;
- built on 2011-18 and judged once on 2019-26.

## The core

The noise area on the Nasdaq at the paper's own setting: 14 sessions, band × 1, checked every 30 minutes, out back
inside the band. Round 51 found that tuning didn't help, and this setting made +0.27 on 2011-18 and +0.90 on 2019-26.

## The candidates (each as already built, not tuned again)

- **Round 40's grid:** every stage-1 setting, 2,540 of them, across 11 families on the Nasdaq, S&P, gold and crude:
  - opening range breakouts;
  - intraday momentum;
  - overnight;
  - opening gaps;
  - mean reversion;
  - trend following;
  - prior-day levels;
  - scheduled events;
  - time of day and weekday;
  - volatility breakouts;
  - across markets.

  A setting is kept as a candidate only if its own design t is ≥ 2.0 on 2011-18.
- **Round 44's other six published strategies**, on the markets round 44 ran them: overnight drift, time-series
  momentum, intraday momentum, turn of the month, the opening range breakout and the volatility-managed long. Each is
  kept only if its design Sharpe is > 0.

Data, costs and units are as rounds 40, 44 and 51: 1-minute bars, Lucid's commissions, one tick a fill, results in ADR
units per session.

## The build (on 2011-18 only)

The book is the equal-risk average of its sleeves' daily results. A sleeve's day with no session or no trade counts
as 0.

Start with the core. At each step, add the candidate that raises the book's design Sharpe the most, if all of these
hold:
- it raises the Sharpe by at least 0.05;
- its daily correlation with every sleeve already in is at most 0.30 on 2011-18;
- it is not the same family and market as a sleeve already in.

The build stops at 6 sleeves or when no candidate qualifies.

## The test (once, January 2019 – November 13 2026)

The book **passes step 1** if all of these hold:
- its Sharpe is ≥ 1.0;
- it is positive in both 2019-22 and 2023-26;
- it beats the core alone on the test.

Also reported: each sleeve's test Sharpe, and the book's daily correlation with the ONR book on 2019-26.

If the book passes, step 2 follows as a new pre-registered round: its own evaluation and funded accounts, your plan,
and Lucid's ban on hedging across accounts in correlated markets.

## Checks

- Round 40's design t is reproduced for all 2,540 settings (`design_all.csv`, to 3 decimals).
- The core equals round 51's Nasdaq paper setting.
- The greedy build, written again in plain Python, picks the same sleeves in the same order.
