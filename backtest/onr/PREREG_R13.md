# Round 13 pre-registration: a correlation scan of the book's trades (written Dec 7 2026, before any result below)

## Why

The user asked (Dec 7 2026), for the Lucid 25K evaluation they started on Dec 1: "can you find correlations, I want to
find any major correlations between anything regarding the book". A scan of many things at once always finds some
by chance: at p < 0.05, about 1 test in 20 "works" on pure noise. So this file fixes the list of things, the test, and
the bar a correlation must clear to be called major, before any of them is computed.

## Data

- The same files as rounds 10–12: the user's MNQ file (`NQFUT.npz`, and `NQFUT_V.npz` for volume) and the S&P 500
  futures input (`SPXUSD.npz`), 5-minute bars, sessions to Nov 20 2026. Drive 0.05 (`ONR_OD_K=0.05`), $1.00 a round
  turn.
- VXN (Nasdaq-100 implied volatility) daily closes from Cboe (`VXN_History.csv`, downloaded Dec 7 2026, not committed).
- FOMC statement days: the last day of each scheduled meeting, from the Federal Reserve's calendar pages
  (`fomccalendars.htm` for 2021–2027, `fomchistorical2019.htm` and `fomchistorical2020.htm`, read Dec 7 2026).
  Unscheduled meetings, notation votes and the cancelled March 2020 meeting are left out. The dates are written into
  the script.
- **Halves:** A (screen) is every session before Dec 1 2022; B (confirm) is Dec 1 2022 – Nov 20 2026.

## Already seen (so these are not blind)

- Volatility filters (Dec 1 2026, on the rebuild data): ADR against its year median, 10-session realized volatility,
  the last 5 sessions' range against the last 60, and yesterday's range against the ADR did not sort the days the same
  way in 2019–22 and 2023–26.
- Round 7: the NQ's own 09:30–16:00 move on Mondays averaged +40.8 points in 2023–26 and +22.4 in 2020–22 (tested as
  its own trade, not against the book's trades).
- Round 11: VXN forecast the size of the moves better than the ADR, but not their direction.
- Dec 7 2026 (the dry-stretch questions): the evaluation trade after a win won 55.0% of the time, after a loss 58.3%
  (lag-1 correlation −0.047, inside the noise). Evaluations started with the record at its high passed less often
  (−15.4 points, circular-shift p 0.01).
- Round 12: the trades' MAE.
- Nothing else below has been correlated with the book's trades before.

## Trades (the outcomes)

As built, no slippage, each trade's net $ with commission:
1. **evaluation overnight:** the evaluation trade (a fresh Lucid 25K bracket every session, round 12's) when it is the
   18:10 overnight trade;
2. **evaluation drive:** the same, when it is the 09:35 drive trade;
3. **funded overnight** at 1 MNQ (stop 0.5 ADR, out at 09:30);
4. **pyramid** at 1 + 1 MNQ;
5. **IB** at 1 MNQ.

Sets 3–5 are taken as the funded accounts take them (round 10's legs). Evaluations as a whole are not scanned: an
evaluation's result is the sum of its trades.

## Things (the features)

Each is known before its trade's entry:
- the overnight trades' (18:10) from the sessions before;
- the 09:35 trades' also from the night and the first 5 minutes;
- the IB's also from 09:30–10:30.

"With the trade" means a signed value times the trade's side (+1 long, −1 short), so a positive value is in the trade's
direction. A trade's session is the day of the RTH session it belongs to: a Sunday-evening overnight trade is
Monday's.

**Calendar**
- weekday (5 yes/no) and month (12 yes/no);
- the first 3 sessions of a month; the last 2 sessions of a month;
- options-expiry Friday (the third Friday); options-expiry week (its Monday–Friday);
- FOMC statement day; the session after one;
- the first session after a market holiday (a weekday with no session); the last session before one or before a half
  day;
- jobs-report Friday (a Friday on the 1st–7th).

**Volatility**
- the ADR in points;
- the ADR against its mean over the 100 sessions before;
- the prior session's RTH range / ADR;
- VXN (the last close before the session) and its change over 5 VXN days (points);
- VXN's implied daily move (VXN / 100 / √252 × the prior RTH close) / ADR;
- 09:35 and IB trades: the night's range (18:00–09:30) / ADR; the 09:30–09:35 move's size / ADR;
- IB trades: the 09:30–10:30 range / ADR.

**Price and trend** (with the trade, except the 250-session high)
- the prior session's RTH return (close to close) / ADR;
- the 5- and 20-session returns / ADR;
- the prior RTH close against its 50-session average / ADR;
- how far the prior close is below the 250-session RTH high / ADR;
- the prior session's close location in its range, minus 0.5;
- NQ's prior-session return minus the S&P's (both in %), over the ADR in % of the prior close;
- overnight trades: the entry price against the prior RTH close / ADR;
- 09:35 and IB trades: the gap (the RTH open against the prior RTH close) / ADR.

**The score** (the indicator's S&P signal)
- the score with the trade (for the overnight trades, its size);
- overnight trades: each of its 14 standardized parts, with the trade;
- 09:35 and IB trades: the night's overnight side with the trade (+1 the same, −1 opposite, 0 no signal), and that
  morning's funded overnight trade $ (0 if none).

**The book's own state** (each set's own series of trades)
- the previous trade won (yes/no);
- losses in a row before this trade;
- $ below the series' running high;
- sessions since the previous trade.

**Volume**
- the prior session's RTH volume against its 20-session average;
- 09:35 and IB trades: the night's volume against its 20-session average.

**Side:** long (yes/no).

A feature is tested in a set only if both halves have at least 30 trades with it. A yes/no feature also needs at least
15 trades in its smaller group in each half.

## The test

- **The correlation:** Spearman's rank correlation between the feature and the trade's net $.
- **Screen, half A:** two-sided p < 0.05, by permutation (10,000 shuffles of the trades' $).
- **Confirm, half B:** each screened pair is tested again in half B.
  - one-sided permutation p in the screened direction;
  - Benjamini–Hochberg at 10% across all screened pairs of all five sets;
  - and a one-sided circular-shift p < 0.05: the trades' $ shifted in time order against the feature by every offset,
    which keeps each series' own runs.
- **Major** means confirmed. Each major correlation is reported with:
  - its correlation in both halves;
  - $ per trade and the win rate in the feature's top and bottom thirds (cut points from half A), or in its yes and no
    groups.
- Everything else is reported too: every pair's correlation and p in each half, and over all sessions with
  Benjamini–Hochberg across all pairs (descriptive, deciding nothing).

## How the legs move together (descriptive, deciding nothing)

- Same session: Spearman between the legs' $ on sessions where both traded (funded overnight, pyramid, IB).
- Lag 1: each set's trade against its next trade.
- Each by half, with a permutation p.

## Decision

- A major correlation is a finding only. It changes nothing in the indicator by itself: a rule built on it would be a
  new round, written down first, with its own hold-out.
- If none is confirmed, the answer is that nothing on this list predicts the book's trades beyond chance.

## Checks before any result

- The trades: round 12's raw-bar loop re-run on every evaluation trade; the funded legs equal
  `r7_accounts.precompute`'s.
- The price and volume features computed a second way, by a separately written pandas pipeline over the raw bars,
  agree on every session: ADR, the prior session's return, range and close location, the 5-, 20- and 50-session
  figures, the 250-session high, the night's range, the 09:30–09:35 move, the gap, the IB range and both volume
  ratios.
- Every feature is computed from bars that end at or before its trade's entry bar, and its session's calendar.
- Spearman two ways (own ranks and pandas) agree. Benjamini–Hochberg two ways agree. The permutation p is compared
  with the t-approximation (reported).
