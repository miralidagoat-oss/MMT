# Round 59, fixed Dec 22 2026 before any result: every strategy type the web has to offer

## Why

You asked to look all over the internet and test everything there is. Rounds 7 to 55 tested about 20,000 settings of some 30
strategy types plus 252 "mechanisms" and 126 non-price rules; nothing beat luck and then held on years it had not seen. This
round codes the named strategies themselves, by their published rules and default settings, instead of families with tuned
settings: TradingView's popular scripts, the textbooks, 70 of the most-watched YouTube strategies, ICT / smart-money teaching,
Edgeful's reports, Quantified Strategies' free rules, academic papers, Market Profile, calendar and moon rules, volatility
indexes, dealer gamma and dark-pool numbers, grids, martingales, and machine learning.

## The catalogue (r59_sys, r59_more, r59_yt, r59_book, r59_daily, r59_ml)

| part | named strategies | how each one is run |
|---|---:|---|
| chart systems (moving averages, trend followers, oscillators, bands, Ehlers, volume, structure, candles, patterns, recipes) | 268 | 5, 15, 60-minute bars in the day session, 15 and 60-minute around the clock; own exit, or a bracket of 1.5 ATR stop / 3 ATR target; also daily bars (own exit, or 5 days) |
| YouTube strategies by Trader's Second Brain's written rules | 69 | exactly as written there |
| books, pivots, sessions, ICT, first hour, gaps, Market Profile, papers, times of day, events, sister markets, grids | 209 | as described, clock times in New York |
| daily, swing, calendar, sentiment and volatility rules | 134 | positions held 18:00 to 16:40 and taken again (nothing over the 17:00 break) |
| machine learning (ridge, logistic, random forest, boosted trees, neural network, nearest neighbours; two of them also as one model for all markets) | 8 | retrained every January on the years before, 60-minute trades |

That is 688 named strategies in 25,244 versions; every version is also tested as its exact opposite, so about 50,000 tests.
Settings are the published defaults; nothing is tuned.

Not testable here, so not claimed: order-book, footprint and tick-by-tick methods (no such data), options, stocks, round-number
levels (the prices are back-adjusted), and anything held through the 17:00 break.

## Markets and data

NQ, ES, gold, silver, euro, pound, yen, Nov 2010 - Nov 2026, 1-minute. NQ and ES are your real futures from Nov 2018 and the
index CFD before (HistData); the other five are spot prices (HistData) all the way. Volume is real for NQ and ES from Nov 2018;
everywhere else the minute's own price range stands in for it.

## Unit and costs

Results are per session in average day ranges (ADR, 14 sessions), one contract a trade. Every round turn pays today's cost as a
share of the ADR: commission plus one tick each way (NQ 0.32%, ES 1.16%, gold 0.91%, silver 1.32%, euro 3.1%, pound 4.9%, yen
4.4%). Limit orders fill only when price trades through them; stops are checked before targets inside a minute.
**Excess** = result after costs minus what the same side earned on average in the same clock window in the same four-year block,
so "always long in a bull market" scores zero. Rules that claim a drift at a time of day or on a calendar date are judged on
the plain result after costs instead. In every case the plain result after costs must be positive too.

## Years

Design: 2011-2022. Test, opened once: Jan 2023 - Nov 2026. The program that chooses reads nothing after Dec 31 2022, and its
picks are committed before the test is opened. Tests need at least 50 active days in the design years (40 in route R).

## Routes (all of them are run and reported)

* **A, single tests.** Excess t in 2011-22 above the luck line: the 95th percentile, over 400 draws, of the best t among all
  tests when every calendar day's result gets a random sign (one sign a day for all tests and markets).
* **P, pooled.** Each named strategy, and each family, averaged over all its markets and time frames with equal risk; its own
  luck line.
* **R, recent market.** Designed on 2019-22 only, with its own luck line, in case the market has changed for good.
* **B, portfolio.** Everything with t >= 2 that made money in 2011-14, 2015-18 and 2019-22, the best version per strategy and
  market, as one equal-risk portfolio: one test.
* **C, the 20 best** different strategies, tested together.
* **W, walk-forward.** Every January 2015-2026 the 20 best versions of the last four years are traded for a year.

## Pass

A, P, R, C: excess t >= 1.65 in the test years, money after costs in 2023-24 and in 2025-26, and Benjamini-Hochberg at 10%
inside the route. B: the same for its one series. W: t >= 2 over 2015-26 and positive in 2023-26.

## A survivor then has to

1. come out the same when an independent plain-Python program walks its trades bar by bar;
2. add to the book in your accounts: more evaluations passed or more paid per funded account, at real dollar costs;
3. pass plan rule 3 (more money in at least half of the 205 starts, broke no more than 0.5 points higher, both halves).

Nothing enters the forward test without your word.

## For information only

* All named strategies in one table: design years, test years, best version.
* How much of a good past carries over (correlation of design and test results).
* The eight YouTube strategies that held up in Trader's Second Brain's own three-year test, over the same three years and before.

## Checks done before this file

* The trade engine against a plain-Python walk: 9 order types, 260 random sessions each, no difference.
* The indicators against pandas: largest error 1.5e-10.
* Look-ahead: prices and volume replaced by random ones from a random minute on (sister markets too); 35,900 comparisons,
  about 15 million entries, none changed before the cut. It caught one mistake (the stand-in for missing volume), since fixed.
