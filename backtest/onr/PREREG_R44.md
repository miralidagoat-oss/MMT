# Round 44, pre-registered: published strategies as a low-correlation portfolio (Dec 12 2026)

Written and committed before any run. You asked for three published strategies with a Sharpe ratio of about 0.8 each and
low correlation. Note first: Sharpe ratios do not add. Three uncorrelated 0.8 strategies at equal risk combine to about
0.8 x sqrt(3) = 1.39; about 2 needs some six of them, or three at about 1.15.

Each strategy is taken as its paper states it (no tuning here), traded inside Lucid's rules (flat by 16:40, re-entered
at 18:05 when a position spans days; approved CME products), on round 40's 1-minute data, with Lucid's commissions and
1 tick of slippage on every market or stop fill. Results are in risk units (each session's result in ADR units, so every
market and year counts the same); Sharpe = mean / standard deviation x sqrt(252) of the daily series.

## The strategies (fixed now)

1. **Overnight drift** (Cooper, Cliff & Gulen 2008; Kelly & Clark 2011; Boyarchenko, Larsen & Whelan 2023): long the S&P
   and the Nasdaq from 18:05 to 09:30 every session.
2. **Time-series momentum** (Moskowitz, Ooi & Pedersen 2012): in each of the 11 markets, the sign of its 12-month
   return at the start of each month, held every session of the month from 18:05 to 16:40, equal risk per market.
3. **Intraday momentum** (Gao, Han, Li & Zhou 2018): the S&P's and the Nasdaq's move from the prior 16:00 close to 10:00,
   traded in its direction from 15:30 to 16:00.
4. **Turn of the month** (Lakonishok & Smidt 1988; McConnell & Xu 2008): long the S&P and the Nasdaq in the sessions of
   the month's last trading day and the next month's first three, 18:05 to 16:40.
5. **Opening range breakout** (Zarattini & Aziz 2023): the first 5-minute candle's direction (09:30-09:35) on the Nasdaq
   and the S&P, entered at 09:35, stop at the candle's other end, target 10 times the risk, out at 16:00.
6. **Noise area** (Zarattini, Aziz & Barbon 2024): bands around max / min(09:30 open, prior close) at 1 x the 14-day
   average move from the open to that time; checked on the 30-minute closes 10:00-15:30; in on a close outside, out on a
   check back inside the band or at 16:00 (price only: the paper's VWAP trail needs volume these files lack); S&P and
   Nasdaq.
7. **Volatility-managed long** (Moreira & Muir 2017): long the S&P every session 18:05-16:40, sized by the inverse of the
   previous month's daily variance (scaled to the market's long-run average).

## Decision (fixed now)

A strategy qualifies if its Sharpe is at least 0.8 on both 2011-18 and 2019-26. Among qualifiers, the portfolio is the
set (equal risk on 2011-18) with the best 2011-18 Sharpe whose pairwise correlations are all at most 0.3; its 2019-26
Sharpe is the test. Every strategy's Sharpe by period, the correlation table and, for reference, your book's own legs on
the MNQ file (2019-26) are reported. If fewer than three qualify, the best honest combination is reported as such.

## Checks

Each strategy's trades re-walked by the separately written exit rule; three strategies written again in plain Python
equal the kernels on every session.
