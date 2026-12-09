# Round 18 pre-registration: 252 mechanisms, screened with a multiple-testing guard (Dec 8 2026)

Written, committed and pushed before any screening run. The catalogue (the table at the end) is generated from the code
that runs it (r18_mech.py, every rule fixed there; r18_core.py, the data and the trade engine), so the table and the
code are the same thing.

## Why

Mirali (Dec 8): "you tested like what 3 things? i need 250 different mechanisms, your own idea and literature before we
call it dead", and then: "try not to kill real strategies ... use logic to determine if it's a real strategy, even if it
fails the t stat, then run it OOS". So: 252 new rules, one fixed setting each, judged with a family-wise guard, plus a
second tier written now for rules with a forced-flow reason that miss the guard, and an out-of-sample year for both.

## Already covered (not repeated here, listed so the count is honest)

- Round 7 (PREREG_R7): F1 ORB first-candle direction (Zarattini & Aziz); F2 Crabel ORB stop orders with NR4 / NR7 /
  inside-day filters; F3 noise area; F4 last half-hour momentum (Gao, Han, Li & Zhou 2018; Baltussen et al.) with the
  ONFH / ROD / FH / MID / RTH predictors; F5 VWAP trend and reversion; F6 opening gap fade and continuation; F7 Globex
  range breakout and fade; F8 Williams / Crabel volatility breakout; F9 calendar (turn of month, pre-holiday, FOMC day
  and 09:30-14:00, Mondays, Tuesday after a down Monday, Fridays, OPEX, quad witching); F10 daily IBS / RSI(2) / N-day
  high-low / consecutive closes held overnight; F11 402 5-minute indicator configurations (EMA crosses, MACD, RSI,
  Bollinger, Donchian, Supertrend, Keltner, with VWAP / ADX / trend / book filters); F12 ICT Silver Bullet; F13 session
  drift windows and Asia / London breakouts.
- Rounds 10-17: break-even stops, the sigma envelope (B1), MAE stops, correlation scans (VXN, FOMC, calendar), daily
  loss limits and longs-only, the round 16 sleeve sets, round 17's NQ/ES SMT fade, prior-day high/low break, midday
  range break and two eval trades a day.
- Dec 2-3 hunts: overnight 200 EMA hold, Monday long, Williams Oops / %R / weak Friday, VXN band fade, VWAP stretch,
  jump fade, OU zones, volatility-forecast zones, pullback / zone breakout, confirmed fades, trend-day breakout.
- In all, about 500 rule settings before this round. Several round 18 rules are relatives of these (named in their
  source), with a different setting or trigger; none repeats one.

## Data

- Screen: NQ futures 5-minute bars Dec 1 2019 - Nov 20 2026 and ES on the same grid (/home/claude/data_fresh, built by
  prep_fresh.py from the Nov 30 1-minute exports). Half A: sessions before Dec 1 2022; half B: Dec 1 2022 - Nov 20 2026.
  This data has been used by every round since 15, so the screen is in-sample for the book, not for these rules.
- Out of sample: NQ and ES Nov 25 2018 - Nov 29 2019 (about 250 sessions), the part of the same 1-minute exports that
  data_fresh cut off, built by prep_fresh.py with only its start moved (prep_ext.py -> /home/claude/data_ext). None
  of the 252 rules has been run on it. It is not virgin data: the Dec 3 volatility hunts read NQ from Nov 2018, and
  round 10 ran the book's legs on NQ Jan-Jun 2019 (from a 2016-2019 export that is not in this container). Rules with
  long lookbacks (up to 250 sessions) trade little or not at all in it, since the history starts in Nov 2018. That is
  all the untouched data there is: the only other clean test is forward paper trading (or a re-upload of the 2016-2019
  NQ export, which would add Jan 2017 - Nov 2018).

## Each rule's trades

- One MNQ ($2 a point), $1.00 a round turn, entry at the next bar's open after the decision bar, slippage of 1 tick
  (0.25) on market entries, market exits and stops (also reported at 0); a target fills at its price after a 1-tick
  trade-through (research7's _manage). One position at a time, at most 3 trades a session. Half-day sessions are
  skipped. Everything a rule reads is closed at its decision bar.
- Templates (the default where the rule names no other): a signal known before 09:30 enters at the 09:30 open, stop
  0.5 ADR, out at the 15:55 open; an overnight hold enters at the session's first bar (18:00) and exits at the 09:30 open,
  stop 0.5 ADR; an intraday signal enters on the next bar, stop 0.25 ADR, out at the 15:55 open; a 5-minute bar pattern
  stop 0.2 ADR and an indicator signal (signal bars 09:45-15:00) stop 0.25 ADR, both out after 60 minutes. ADR is the
  engine's (the book's).
- Each rule's result is its daily dollars: the sum of its trades' dollars per session, 0 on sessions without one.

## Tier 1: the family-wise guard

A rule is a tier 1 candidate when all three hold at 1 tick:
- G1: mean daily dollars above 0 in half A and in half B.
- G2: it survives the Romano-Wolf step-down (Romano & Wolf 2005), one-sided, at a family-wise error rate of 10% over
  all 252 rules: studentized mean daily dollars, stationary bootstrap of whole sessions (Politis & Romano 1994, mean
  block 5 sessions, the same resampled sessions for every rule so their correlation is kept), 2,000 draws, seed 18.
- G3: at least 100 trades.

Reported, not gating: the Deflated Sharpe Ratio (Bailey & Lopez de Prado 2014) with 252 trials for the top rules; the
Benjamini-Hochberg q-value at 10%; the correlation of the rule's daily dollars with the book's funded daily dollars
(on + pyr + ib at 1 contract, round 17's components); a random-side placebo (200 copies, each trade's side drawn at
random, same entries and exits rules) for every candidate and the top 10 by t.

## Tier 2: plausible but not significant (Mirali's type II point)

Every rule carries a rating written now, in r18_mech.py (RATE, WHY2), before any result exists:
2 = a named reason someone is forced or paid to trade this way that should persist, with published out-of-sample
support (the reason is in the table); 1 = a plausible story without forced flow, or only stock-level evidence;
0 = a chart pattern, an own fitted model or a seasonal with no causal story. 26 rules are rated 2.
A rule rated 2 that is not tier 1 is a tier 2 candidate when, at 1 tick, its mean daily dollars are above 0 in both
halves and it has at least 40 trades (rare forced-flow events, like quarter ends, have fewer than 100). No t floor.

## Out of sample, then the pools

- Every tier 1 and tier 2 candidate runs unchanged on the out-of-sample year. It passes when its mean daily dollars
  at 1 tick are above 0 there with at least 20 trades; with fewer it is "not testable out of sample" and cannot be
  adopted (reported). One year has little power: the t there is reported, and a pass is a sign check, not proof.
- Candidates that pass go into the account pools, round 16's way: funded = the book + the rule in round 16's account types, eval = on + 09:35 drive + the rule, and both; 8 placebos for the
  noise band; adopt when, in both halves, net a year beats the book by more than the band at 0 tick, beats it at 1 tick,
  and worst 12 months is not below the book's minus the band. A rule is adopted only if it passes the pools AND the
  out-of-sample sign check. If none reaches the pools, the 5 rules with the best full-sample t that are positive in
  both halves are run through the pools as exploratory, labelled so, and cannot be adopted.

## Checks (all must pass before results are reported)

1. Look-ahead: the data cut at 7 moments (session k from slot s on, and every later session), the data context
   rebuilt from the cut arrays, and every rule's specs for sessions k-40..k (session k only for decisions before s)
   compared with the uncut run.
2. Fills: every trade's entry, stop, target and exit recomputed from the engine's own bars by separate code.
3. The guard: the Romano-Wolf first step checked against a separately coded single-step max-t at the same draws.
4. Pools: cash checked with r16_check.check_pools.

## Progress

Results go to Mirali in batches (families D-O, P-U, X-I, C-Z: counts passing G1, tier 2 and nominal t > 2 per batch),
then the guard over all 252, the out-of-sample year, the pools and the verdict.

## The catalogue

Rating: 2 / 1 / 0 as in tier 2; the reason is given for every 2. Family letters: D daily structure, O overnight, P the open, M timing, V volatility, U volume, X NQ vs ES, A price action, R intraday reversion, I 5-minute indicators, C calendar and events, N overnight holds, Q statistical, L levels, Z other own ideas.

| id | family | source | the rule (one fixed setting) | rating |
|---|---|---|---|---|
| D01 | D daily structure -> next RTH | close-location momentum (practice) | prior close in the top 20% of its range -> long; bottom 20% -> short | 1 |
| D02 | D daily structure -> next RTH | IBS reversal (Pagonidis) held in RTH; mirror of D01 | prior close in the top 20% -> short; bottom 20% -> long | 2 (short-term liquidity provision: index closes at the extreme of the day revert (IBS; Pagonidis 2013), market makers paid to absorb) |
| D03 | D daily structure -> next RTH | outside day (Williams) | prior range engulfs the one before -> trade the side of the prior close vs its midpoint | 1 |
| D04 | D daily structure -> next RTH | inside day (Crabel) | prior day inside the one before -> trade the overnight move's side (09:25 close vs prior close) | 1 |
| D05 | D daily structure -> next RTH | wide-range day reversal (practice) | prior range > 1.5 ADR -> fade the prior day's open-to-close direction | 1 |
| D06 | D daily structure -> next RTH | trend-day continuation (practice) | prior range > 1 ADR and close in its top / bottom 10% -> follow | 1 |
| D07 | D daily structure -> next RTH | 2-day momentum | sign of the last 2 sessions' close-to-close move -> follow | 1 |
| D08 | D daily structure -> next RTH | weekly momentum | sign of the last 5 sessions' close-to-close move -> follow | 1 |
| D09 | D daily structure -> next RTH | time-series momentum 1 month (Moskowitz, Ooi & Pedersen 2012) | sign of the 20-session return -> follow | 2 (time-series momentum: slow-moving capital and hedgers' underreaction (Moskowitz, Ooi & Pedersen 2012; a century in Hurst, Ooi & Pedersen 2017)) |
| D10 | D daily structure -> next RTH | time-series momentum 3 months (Moskowitz et al.) | sign of the 60-session return -> follow | 2 (time-series momentum, 3 months (as D09)) |
| D11 | D daily structure -> next RTH | time-series momentum 6 months (Moskowitz et al.) | sign of the 120-session return -> follow | 2 (time-series momentum, 6 months (as D09)) |
| D12 | D daily structure -> next RTH | short-term reversal (Lehmann 1990; Jegadeesh 1990); mirror of D08 | sign of the 5-session return -> fade | 2 (weekly reversal paid to liquidity providers (Lehmann 1990; Nagel 2012)) |
| D13 | D daily structure -> next RTH | 200-day average trend filter (Faber 2007) | prior close above its 200-session mean -> long, below -> short | 2 (long-term trend following across asset classes (Faber 2007; Hurst, Ooi & Pedersen 2017)) |
| D14 | D daily structure -> next RTH | 50-day average trend | prior close above its 50-session mean -> long, below -> short | 1 |
| D15 | D daily structure -> next RTH | golden cross (practice) | 50-session mean above the 200-session mean -> long, below -> short | 1 |
| D16 | D daily structure -> next RTH | 20-day breakout (Donchian / turtles) held in RTH | prior close the highest of 20 closes -> long, the lowest -> short | 1 |
| D17 | D daily structure -> next RTH | 52-week high nearness (George & Hwang 2004) | prior close within 2% of the 250-session high -> long | 2 (anchoring to the 52-week high delays the reaction to good news (George & Hwang 2004)) |
| D18 | D daily structure -> next RTH | three higher highs and lows (practice) | 3 sessions of higher highs and higher lows -> long; lower and lower -> short | 1 |
| D19 | D daily structure -> next RTH | smash day reversal (Williams) | prior close below the low before it -> first close above the prior high 09:35-12:00 -> long; mirror | 1 |
| D20 | D daily structure -> next RTH | key reversal day (practice) | prior made a lower low and closed above the close before -> long; mirror | 1 |
| D21 | D daily structure -> next RTH | unfilled gap continuation (practice) | prior session gapped > 0.2 ADR and never filled -> follow the gap | 1 |
| D22 | D daily structure -> next RTH | close beyond the prior range (practice) | prior close above the high before it -> long; below the low -> short | 1 |
| D23 | D daily structure -> next RTH | 2-day streak continuation | 2 up closes -> long, 2 down -> short | 1 |
| D24 | D daily structure -> next RTH | volatility expansion reversal | 5-session mean range > 1.2 x the 20-session mean -> fade the prior day's direction | 1 |
| D25 | D daily structure -> next RTH | volatility contraction continuation | 5-session mean range < 0.8 x the 20-session mean -> follow the prior day's direction | 1 |
| D26 | D daily structure -> next RTH | last-hour carry to the next day | sign of the prior session's 15:00-16:00 move -> follow next RTH | 1 |
| D27 | D daily structure -> next RTH | close vs VWAP (practice) | prior RTH close above its final VWAP -> long, below -> short | 1 |
| D28 | D daily structure -> next RTH | NR7 then overnight direction (Crabel) | prior range the narrowest of 7 -> trade the overnight move's side | 1 |
| D29 | D daily structure -> next RTH | doji after a run (practice) | prior body < 10% of range after a 2-session move > 0.5 ADR -> fade that move | 1 |
| D30 | D daily structure -> next RTH | weekly range position reversal | prior close in the top 20% of the 5-session range -> short; bottom 20% -> long | 1 |
| D31 | D daily structure -> next RTH | weekly breakout (practice) | prior close above the previous calendar week's high -> long; below its low -> short | 1 |
| D32 | D daily structure -> next RTH | monthly breakout (practice) | prior close above the previous calendar month's high -> long; below its low -> short | 1 |
| D33 | D daily structure -> next RTH | 2nd-order Markov chain of daily signs (own) | P(up | last two signs) over 250 sessions > 0.55 -> long, < 0.45 -> short | 0 |
| D34 | D daily structure -> next RTH | weekday seasonality, rolling (own) | sign of the mean RTH open-to-close of the last 52 same-weekday sessions | 0 |
| D35 | D daily structure -> next RTH | trading-day-of-month seasonality, rolling (own) | sign of the mean RTH open-to-close on this trading day of the month over 24 months | 0 |
| D36 | D daily structure -> next RTH | high-volume day reversal (Campbell, Grossman & Wang 1993) | prior RTH volume > 1.5 x its 20-session mean -> fade the prior day | 2 (a heavy-volume move is liquidity demand and reverses (Campbell, Grossman & Wang 1993; Llorente et al. 2002)) |
| D37 | D daily structure -> next RTH | low-volume day continuation (Campbell et al.) | prior RTH volume < 0.7 x its 20-session mean -> follow the prior day | 2 (a light-volume move is informed and continues (Campbell, Grossman & Wang 1993; Llorente et al. 2002)) |
| D38 | D daily structure -> next RTH | 20-day range position momentum | prior close in the top 10% of the 20-session range -> long; bottom 10% -> short | 1 |
| D39 | D daily structure -> next RTH | daily RSI(14) trend (Wilder) | RSI(14) of daily closes > 60 -> long, < 40 -> short | 1 |
| D40 | D daily structure -> next RTH | two gaps in a row reversal (practice) | the last two sessions both gapped up > 0.1 ADR -> short; both down -> long | 1 |
| O01 | O overnight structure -> RTH | overnight trend continuation (practice) | 09:25 close vs prior RTH close > +0.3 ADR -> long at 09:30, < -0.3 ADR -> short | 1 |
| O02 | O overnight structure -> RTH | overnight-intraday tug of war (Lou, Polk & Skouras 2019); mirror of O01 | 09:25 close vs prior close > +0.3 ADR -> short, < -0.3 ADR -> long | 2 (different clienteles trade at night and by day, so the two legs tug against each other (Lou, Polk & Skouras 2019)) |
| O03 | O overnight structure -> RTH | overnight close location | 09:25 close in the top 20% of the night's range -> long; bottom 20% -> short | 1 |
| O04 | O overnight structure -> RTH | Asia and Europe agree (own) | 18:00-02:00 and 02:00-09:25 moves both > 0.05 ADR the same way -> follow | 1 |
| O05 | O overnight structure -> RTH | London Judas swing (ICT practice) | 02:00-05:00 trades above the Asia high and 09:25 closes back below it -> short; mirror | 0 |
| O06 | O overnight structure -> RTH | night takes both prior extremes | the night trades above the prior high and below the prior low -> fade the night's move | 1 |
| O07 | O overnight structure -> RTH | failed overnight breakout (practice) | night below the prior low, 09:25 back above it -> long; mirror | 1 |
| O08 | O overnight structure -> RTH | open vs overnight midpoint (practice) | 09:30 open above the night's midpoint -> long at 09:35, below -> short | 1 |
| O09 | O overnight structure -> RTH | heavy-volume night continuation | overnight volume > 1.3 x its 20-session mean -> follow the night (09:25 vs prior close) | 1 |
| O10 | O overnight structure -> RTH | 08:30 release bar continuation (practice) | 08:30 bar range > 0.15 ADR -> follow its direction 08:35-10:00 | 1 |
| O11 | O overnight structure -> RTH | 08:30 release bar reversal (practice) | 08:30 bar range > 0.15 ADR -> fade its direction 09:30-11:00 | 1 |
| O12 | O overnight structure -> RTH | pre-open drift into the open (practice) | 09:00-09:25 move > 0.1 ADR -> follow 09:30-10:00 | 1 |
| O13 | O overnight structure -> RTH | evening gap fade (own) | 18:00 open vs prior RTH close beyond 0.1 ADR -> fade 18:05-20:00 | 1 |
| O14 | O overnight structure -> RTH | evening first-hour continuation (own) | 18:00-19:00 move > 0.1 ADR -> follow to 02:00 | 1 |
| O15 | O overnight structure -> RTH | London opening range breakout (practice) | first close beyond the 03:00-03:30 range by 06:00 -> follow to 09:25, stop at the other side | 1 |
| O16 | O overnight structure -> RTH | Tokyo opening drive (own) | 20:00-20:30 direction -> follow to 02:00 | 1 |
| O17 | O overnight structure -> RTH | Asia move faded in RTH (own) | 18:00-02:00 move > 0.1 ADR -> fade at 09:30 | 1 |
| O18 | O overnight structure -> RTH | Europe move carried into RTH (own) | 02:00-09:25 move > 0.2 ADR -> follow at 09:30 | 1 |
| O19 | O overnight structure -> RTH | quiet night, failed first break (own) | night inside the prior range -> fade the first RTH close beyond the prior range by 12:00 | 1 |
| O20 | O overnight structure -> RTH | wide night exhaustion (own) | night range > 0.6 ADR -> fade the night's move (09:25 vs prior close) at 09:30 | 1 |
| P01 | P opening dynamics | opening bar overreaction fade (practice) | 09:30 bar range > 0.2 ADR -> fade its direction 09:35-10:30 | 1 |
| P02 | P opening dynamics | three same-colour opening bars (practice) | 09:30, 09:35, 09:40 bars all up -> long at 09:45; all down -> short | 1 |
| P03 | P opening dynamics | gap reversal confirmed (practice) | gap > 0.15 ADR and 09:30-09:45 moves > 0.1 ADR against it -> follow the reversal | 1 |
| P04 | P opening dynamics | open-test-drive (Dalton) | gap; the first 15 minutes test the prior close, then 09:45 closes beyond the open in the gap's direction -> follow | 1 |
| P05 | P opening dynamics | open-rejection-reverse (Dalton) | first 30 minutes go beyond the night's high and 10:00 closes back inside -> short; mirror | 1 |
| P06 | P opening dynamics | thin opening drive fade (own) | 09:30-09:45 move > 0.15 ADR on volume below its 20-session mean -> fade to 11:00 | 1 |
| P07 | P opening dynamics | 10 o'clock reversal (practice) | 09:30-10:00 move > 0.15 ADR -> fade 10:00-11:00 | 1 |
| P08 | P opening dynamics | gap filled, continue (practice) | the gap fills within 30 minutes -> follow the fill's direction from the bar that fills | 1 |
| P09 | P opening dynamics | open is the extreme (Dalton open-drive) | at 10:00 the open is still the day's low -> long; still the high -> short | 1 |
| P10 | P opening dynamics | wide opening range fade (own) | 09:30-09:45 range > 0.4 ADR -> fade its move to 11:00 | 1 |
| P11 | P opening dynamics | open at the prior day's middle (own) | open within the middle 20% of the prior range -> fade the first 0.15 ADR move from the open, target the open | 1 |
| P12 | P opening dynamics | second-bar engulfing (practice) | 09:35 bar opposite in colour to 09:30 and engulfing its body -> follow the 09:35 bar | 1 |
| M01 | M intraday timing | lunch reversal (practice) | 10:00-11:30 move > 0.2 ADR -> fade 11:30-13:30 | 1 |
| M02 | M intraday timing | afternoon continuation (own) | 09:30-13:30 move > 0.1 ADR -> follow 13:30-15:00 | 1 |
| M03 | M intraday timing | 14:00 reversal on non-FOMC days (own) | not an FOMC day: 09:30-14:00 move > 0.3 ADR -> fade 14:00-15:55 | 1 |
| M04 | M intraday timing | power hour follows early afternoon (own) | 13:00-15:00 move > 0.05 ADR -> follow 15:00-15:55 | 1 |
| M05 | M intraday timing | trend-day identification at 10:30 (practice) | at 10:30 range >= 0.3 ADR and |close - open| >= 80% of it -> follow to 15:55 | 1 |
| M06 | M intraday timing | late-day new extreme continuation (practice) | first close beyond the day's range after 13:00 -> follow | 1 |
| M07 | M intraday timing | late-day new extreme reversal; mirror of M06 | first close beyond the day's range after 13:00 -> fade | 1 |
| M08 | M intraday timing | failed new extreme (practice) | a new day high 10:30-14:30 followed within 3 bars by a close back below the old high -> short; mirror | 1 |
| M09 | M intraday timing | intraday periodicity 10:00-10:30 (Heston, Korajczyk & Sadka 2010) | sign of the mean 10:00-10:30 move of the last 20 sessions -> trade it today | 2 (institutions split orders at the same times each day (Heston, Korajczyk & Sadka 2010)) |
| M10 | M intraday timing | intraday periodicity 12:00-12:30 (Heston et al.) | sign of the mean 12:00-12:30 move of the last 20 sessions -> trade it today | 2 (as M09) |
| M11 | M intraday timing | intraday periodicity 14:30-15:00 (Heston et al.) | sign of the mean 14:30-15:00 move of the last 20 sessions -> trade it today | 2 (as M09) |
| M12 | M intraday timing | overnight periodicity (Heston et al.) | sign of the mean 18:00-09:30 move of the last 20 nights -> hold tonight | 2 (as M09, overnight) |
| M13 | M intraday timing | weekday persistence, short window (own) | sign of the mean RTH move of the last 8 same-weekday sessions | 1 |
| M14 | M intraday timing | early extreme holds (practice) | the day's high set 09:30-10:00 and not exceeded by 12:00 -> short 12:00-15:55; low -> long | 1 |
| M15 | M intraday timing | noon midpoint side (own) | at 12:00 the close above the morning range's midpoint (by > 0.05 ADR) -> long to 15:55; below -> short | 1 |
| V01 | V volatility state | wide first hour reversal (own) | first-hour range > 0.6 ADR -> fade the 10:30 move from the open | 1 |
| V02 | V volatility state | narrow first hour continuation (own) | first-hour range < 0.3 ADR -> follow the 10:30 move from the open | 1 |
| V03 | V volatility state | range-spike bar reversal (practice) | 5-minute range > 3 x the last 12 bars' mean (and > 0.08 ADR) -> fade it for 60 minutes | 1 |
| V04 | V volatility state | range-spike bar continuation; mirror of V03 | 5-minute range > 3 x the last 12 bars' mean -> follow it for 60 minutes | 1 |
| V05 | V volatility state | squeeze breakout (practice) | 6 bars each < half the prior 20 bars' mean range, then a close beyond their range within 6 bars -> follow 60 minutes | 1 |
| V06 | V volatility state | exhausted range by 13:00 (own) | day range >= 1.2 ADR at 13:00 -> trade back toward the range's midpoint | 1 |
| V07 | V volatility state | late expansion of a quiet day (own) | day range < 0.5 ADR at 13:00 -> follow the first close beyond the day's range | 1 |
| V08 | V volatility state | gap fade after a volatile day (Garman-Klass) | prior day's Garman-Klass variance > 1.5 x its 20-session mean -> fade the gap at 09:35, target the prior close | 1 |
| V09 | V volatility state | first-hour realized volatility shock (own) | first-hour 5-minute return s.d. > 1.5 x its 20-session mean -> fade the 10:30 move to 12:00 | 1 |
| U01 | U volume and volume profile | volume climax at the extreme (practice) | bar volume > 3 x the last 20 bars' mean on a new day high -> short 60 minutes; new low -> long | 1 |
| U02 | U volume and volume profile | volume-confirmed breakout (practice) | close beyond the last 12 bars' range on volume > 2 x the 20-bar mean -> follow 60 minutes | 1 |
| U03 | U volume and volume profile | thin new extreme fade (practice) | a new day high on volume below the 20-bar mean -> short 60 minutes; new low -> long | 1 |
| U04 | U volume and volume profile | heavy first hour = trend day (Dalton) | first-hour volume > 1.5 x its 20-session mean -> follow the 10:30 move from the open | 1 |
| U05 | U volume and volume profile | light first hour = range day (Dalton) | first-hour volume < 0.7 x its 20-session mean -> fade the first close beyond the first hour's range | 1 |
| U06 | U volume and volume profile | price up on falling volume (practice) | 6-bar rise > 0.1 ADR with a falling volume slope -> short 60 minutes; mirror | 1 |
| U07 | U volume and volume profile | bar-delta proxy of the first hour (own) | sum of sign(close - open) x volume over 09:30-10:30 > 0 -> long at 10:30; < 0 -> short | 1 |
| U08 | U volume and volume profile | delta divergence at a new extreme (own) | after 11:00 a new day high with cumulative bar-delta below its level at the previous high -> short; mirror | 1 |
| U09 | U volume and volume profile | open vs prior POC (Steidlmayer market profile) | 09:30 open above the prior day's point of control -> long at 09:35; below -> short | 0 |
| U10 | U volume and volume profile | 80% rule (Dalton) | open outside the prior value area, then two 30-minute closes inside it -> trade to the far edge | 1 |
| U11 | U volume and volume profile | value-area edges fade (Dalton) | open inside the prior value area -> fade the first close beyond an edge, target the POC | 1 |
| U12 | U volume and volume profile | acceptance outside value (Dalton) | open outside the prior value area and the first hour never trades back in -> follow away from value | 1 |
| U13 | U volume and volume profile | naked POC magnet (practice) | prior POC untouched by 10:00 and within 0.5 ADR -> trade toward it, target it | 1 |
| U14 | U volume and volume profile | closing-imbalance proxy carried overnight (own) | prior 15:45-15:55 move on volume > 2 x its 20-session mean -> hold its direction 18:00-09:30 | 1 |
| U15 | U volume and volume profile | heavy up day, overnight follow-through (own) | prior RTH up with volume > 1.3 x its 20-session mean -> long 18:00-09:30 | 1 |
| U16 | U volume and volume profile | volume share above VWAP (own) | 10:00-12:00: > 70% of volume traded above VWAP -> long 12:00-15:55; < 30% -> short | 1 |
| X01 | X NQ vs ES | relative-strength persistence (own) | NQ beats ES by > 0.1% from 09:30 to 10:30 -> long NQ to 15:55; trails by > 0.1% -> short | 1 |
| X02 | X NQ vs ES | relative-strength reversal; mirror of X01 | NQ beats ES by > 0.1% at 10:30 -> short NQ; trails -> long | 1 |
| X03 | X NQ vs ES | ES leads NQ (lead-lag, Hasbrouck 1995 style) | ES 5-minute return > 0.1% while NQ's < half of it -> NQ in ES's direction for 30 minutes | 1 |
| X04 | X NQ vs ES | NQ/ES spread mean reversion (pairs trading, Gatev et al. 2006) | 20-session NQ-minus-ES RTH return z-score vs 120 sessions > 2 -> short NQ; < -2 -> long | 2 (arbitrage capital pulls two indices that share most of their stocks back together (Gatev, Goetzmann & Rouwenhorst 2006)) |
| X05 | X NQ vs ES | NQ/ES decoupling (own) | 09:30-11:30 5-minute return correlation < 0.6 -> fade NQ's 09:30-11:30 move | 1 |
| X06 | X NQ vs ES | reverse SMT: NQ fails to confirm ES (own) | after 10:00 ES makes a new RTH high and NQ does not -> short NQ; new low -> long | 1 |
| X07 | X NQ vs ES | SMT at the prior day's extremes (ICT practice) | NQ trades above its prior high while ES stays below its own -> short; mirror | 1 |
| X08 | X NQ vs ES | overnight SMT at the prior extremes (ICT practice) | night: NQ above its prior high, ES not above its own -> short at 09:30; mirror | 1 |
| X09 | X NQ vs ES | gap divergence, NQ follows ES (own) | NQ and ES gap opposite ways (NQ > 0.05 ADR) -> trade NQ in ES's direction at 09:35 | 1 |
| X10 | X NQ vs ES | ES's opening direction for NQ (own) | ES's 09:30-09:45 move -> trade NQ that way at 09:45 | 1 |
| X11 | X NQ vs ES | beta residual reversal (statistical arbitrage, Avellaneda & Lee 2010) | NQ 09:30-12:00 return minus 20-session beta x ES's beyond 0.3% -> fade to 15:55 | 2 (as X04, on the beta residual (Avellaneda & Lee 2010)) |
| X12 | X NQ vs ES | ES-led overnight catch-up (own) | ES's night return beats NQ's by > 0.2% -> long NQ at 09:30; trails by > 0.2% -> short | 1 |
| A01 | A price action | pin bar at the day's extreme (practice) | new day high (after 10:00) with an upper wick > 2/3 of the bar -> short 60 minutes; mirror | 1 |
| A02 | A price action | 30-minute engulfing at the day's extreme (practice) | a 30-minute bar engulfing the previous one's body at the day high (bearish) -> short 60 minutes; mirror | 1 |
| A03 | A price action | three-bar reversal (practice) | bar j-1 makes a new day high and bar j closes below bar j-2's low -> short 60 minutes; mirror | 1 |
| A04 | A price action | three inside bars breakout (practice) | 3 bars inside a mother bar, then the first close beyond the mother bar within 6 bars -> follow 60 minutes | 1 |
| A05 | A price action | failed 1-hour breakout trap (practice) | close beyond the last 12 bars' range, then within 3 bars a close back inside -> fade 60 minutes, stop beyond the excursion | 1 |
| A06 | A price action | double top / bottom at the day's extreme (practice) | a retest within 0.05 ADR of the day high after >= 6 bars and a 0.15 ADR pullback, red bar -> short 60 minutes; mirror | 1 |
| A07 | A price action | higher low then break of the swing high (Dow structure) | after 11:00, a 3-bar swing low above the day low, then a close above the last swing high -> long; mirror | 1 |
| A08 | A price action | ABC pullback in a morning trend (practice) | 10:30 move > 0.3 ADR; a 38% pullback of the leg; then a close beyond the prior bar's high (low) -> follow | 1 |
| A09 | A price action | fair value gap retrace with the trend (ICT practice) | a 3-bar gap in the day's direction (10:00-14:00), price trades back into it and closes beyond its far edge -> follow, stop past the gap | 0 |
| A10 | A price action | order-block retest (ICT practice) | a displacement bar (body > 0.15 ADR); its last opposite bar retested and held -> follow, stop past the block | 0 |
| A11 | A price action | equal highs / lows swept (ICT liquidity sweep) | two 3-bar swing highs within 0.02 ADR, then a bar above both closing below the lower -> short 60 minutes; mirror | 1 |
| A12 | A price action | first-hour break and retest (practice) | after a close beyond the first hour's range, a later bar retests the level and closes beyond it -> follow, stop 0.1 ADR past the level | 1 |
| A13 | A price action | round-number fade (Osler 2003) | after 10:00 the first touch of a 100-point level -> fade from the side it came, stop 0.1 ADR, 60 minutes | 2 (stop-loss and take-profit orders cluster at round numbers: take-profits stop moves there (Osler 2003)) |
| A14 | A price action | round-number break (Osler 2003) | a close through a 100-point level -> follow 60 minutes | 2 (stop orders just beyond round numbers make moves through them run (Osler 2003, 2005)) |
| A15 | A price action | afternoon midpoint reclaim (own) | after 12:00 the first close crossing the day's midpoint -> follow | 1 |
| A16 | A price action | 30-minute Heikin-Ashi colour change (practice) | a completed 30-minute Heikin-Ashi bar changes colour -> follow 60 minutes | 0 |
| R01 | R intraday mean reversion | stretch from the open, back to it (practice) | a close >= 0.5 ADR from the 09:30 open (09:45-14:00) -> fade, target the open | 1 |
| R02 | R intraday mean reversion | stretch from the prior close (practice) | a close >= 1 ADR from the prior RTH close -> fade to 15:55 | 1 |
| R03 | R intraday mean reversion | five rising closes fade (practice) | 5 rising 5-minute closes in a row -> short 60 minutes; 5 falling -> long | 1 |
| R04 | R intraday mean reversion | five rising closes continuation; mirror of R03 | 5 rising closes -> long 60 minutes; 5 falling -> short | 1 |
| R05 | R intraday mean reversion | big hourly bar reversal (practice) | a completed hourly bar (from 09:30) with range > 0.4 ADR -> fade it 60 minutes | 1 |
| R06 | R intraday mean reversion | morning exhaustion (own) | before 12:00 the close is > 0.75 ADR above the day's low -> short; > 0.75 ADR below the high -> long | 1 |
| R07 | R intraday mean reversion | both prior extremes taken (own) | by 14:00 the day has traded beyond both the prior high and low -> trade toward the day's midpoint | 1 |
| R08 | R intraday mean reversion | neutral day (Dalton) | after 13:00 the first hour's range has been extended both ways -> trade toward the day's midpoint | 1 |
| R09 | R intraday mean reversion | stretch from the night's midpoint (own) | a close >= 0.6 ADR from the overnight midpoint -> fade, target the midpoint | 1 |
| R10 | R intraday mean reversion | 2-sigma time-of-day band fade (own) | |close / open - 1| beyond 2 s.d. of the same time's values over 20 sessions -> fade, target the open | 1 |
| I01 | I 5-minute indicators not in round 7 | Parabolic SAR (Wilder 1978) | SAR(0.02, 0.2) flips -> follow | 0 |
| I02 | I 5-minute indicators not in round 7 | CCI(20) trend (Lambert 1980) | CCI crosses above +100 -> long; below -100 -> short | 0 |
| I03 | I 5-minute indicators not in round 7 | CCI(20) extreme reversal (Lambert) | CCI back inside from beyond +200 -> short; from below -200 -> long | 0 |
| I04 | I 5-minute indicators not in round 7 | Stochastic(14,3) cross in the extremes (Lane) | %K crosses above %D below 20 -> long; below %D above 80 -> short | 0 |
| I05 | I 5-minute indicators not in round 7 | Aroon(25) (Chande 1995) | Aroon-up crosses above Aroon-down while above 70 -> long; mirror | 0 |
| I06 | I 5-minute indicators not in round 7 | TRIX(15) (Hutson) | TRIX crosses zero -> follow | 0 |
| I07 | I 5-minute indicators not in round 7 | Chande momentum oscillator(14) (Chande & Kroll 1994) | CMO crosses above +50 -> long; below -50 -> short | 0 |
| I08 | I 5-minute indicators not in round 7 | Money flow index(14) extremes (Quong & Soudack) | MFI crosses below 20 -> long; above 80 -> short | 0 |
| I09 | I 5-minute indicators not in round 7 | Chaikin money flow(20) | CMF crosses above +0.1 -> long; below -0.1 -> short | 0 |
| I10 | I 5-minute indicators not in round 7 | OBV leads price (Granville 1963) | OBV at a new 20-bar high while price is not -> long; new low -> short | 0 |
| I11 | I 5-minute indicators not in round 7 | Force index(13) (Elder 1993) | EMA(13) of price change x volume crosses zero -> follow | 0 |
| I12 | I 5-minute indicators not in round 7 | Hull moving average(20) turn (Hull 2005) | HMA turns up -> long; turns down -> short | 0 |
| I13 | I 5-minute indicators not in round 7 | Ichimoku cloud break (Hosoda) | close crosses above the cloud (9/26/52, plotted 26 ahead) -> long; below -> short | 0 |
| I14 | I 5-minute indicators not in round 7 | Vortex indicator(14) (Botes & Siepman 2010) | VI+ crosses above VI- -> long; below -> short | 0 |
| I15 | I 5-minute indicators not in round 7 | Elder ray (Elder 1989) | EMA(13) rising and bear power negative but rising -> long; EMA falling and bull power positive but falling -> short | 0 |
| I16 | I 5-minute indicators not in round 7 | KST (Pring) | KST crosses its 9-bar signal line -> follow | 0 |
| I17 | I 5-minute indicators not in round 7 | linear-regression trend (practice) | 12-bar regression slope with R^2 > 0.7 starts -> follow its sign | 0 |
| I18 | I 5-minute indicators not in round 7 | Kaufman efficiency ratio (Kaufman 1995) | 12-bar efficiency ratio rises above 0.6 -> follow the 12-bar direction | 0 |
| I19 | I 5-minute indicators not in round 7 | accumulation/distribution divergence (Chaikin) | price at a new 24-bar high while the A/D line is not -> short; mirror | 0 |
| I20 | I 5-minute indicators not in round 7 | Ultimate oscillator (Williams 1985) | UO(7,14,28) crosses below 30 -> long; above 70 -> short | 0 |
| I21 | I 5-minute indicators not in round 7 | Chaikin oscillator (3,10) | EMA(3) - EMA(10) of the A/D line crosses zero -> follow | 0 |
| I22 | I 5-minute indicators not in round 7 | Awesome oscillator (Williams) | SMA(5) - SMA(34) of the bars' midpoints crosses zero -> follow | 0 |
| I23 | I 5-minute indicators not in round 7 | Fisher transform(10) (Ehlers 2002) | Fisher crosses back below +1.5 -> short; above -1.5 -> long | 0 |
| I24 | I 5-minute indicators not in round 7 | Chandelier exit flip (LeBeau) | the close crosses the 22-bar, 3-ATR chandelier line -> follow the new side | 0 |
| I25 | I 5-minute indicators not in round 7 | Mass index reversal bulge (Dorsey 1992) | mass index rises above 27 then falls below 26.5 -> trade against the 9-bar EMA's direction | 0 |
| C01 | C calendar and scheduled events not in round 7 | jobs-report bar continuation (practice) | first Friday of the month: the 08:30 bar's direction -> follow 08:35-11:00 | 1 |
| C02 | C calendar and scheduled events not in round 7 | jobs-report move faded in RTH (practice) | first Friday: 08:30-09:25 move > 0.1 ADR -> fade at 09:30 | 1 |
| C03 | C calendar and scheduled events not in round 7 | post-FOMC day reversal (practice) | the session after an FOMC day: fade the FOMC day's 14:00-16:00 move (> 0.1 ADR) | 1 |
| C04 | C calendar and scheduled events not in round 7 | FOMC first-15-minute continuation (practice) | FOMC day: the 14:00-14:15 move -> follow 14:15-15:55 | 1 |
| C05 | C calendar and scheduled events not in round 7 | FOMC knee-jerk reversal (practice) | FOMC day: the 14:00-14:30 move -> fade 14:30-15:55 | 1 |
| C06 | C calendar and scheduled events not in round 7 | quarter-end rebalancing (Harvey et al. 2021, pension rebalancing) | last 2 sessions of a quarter: trade against the quarter-to-date move | 2 (pensions and balanced funds must rebalance at quarter end against the quarter's move (Harvey, Mazzoleni & Melone 2021)) |
| C07 | C calendar and scheduled events not in round 7 | month-end rebalancing flow (own) | last session of a month: trade 15:00-15:55 against the month-to-date move | 2 (as C06, month end) |
| C08 | C calendar and scheduled events not in round 7 | options-expiry week strength (Stivers & Sun 2013) | Monday-Thursday of the monthly expiry week -> long RTH | 2 (dealers' option hedging in expiry week (Ni, Pearson & Poteshman 2005; Stivers & Sun 2013)) |
| C09 | C calendar and scheduled events not in round 7 | week after expiry weakness (practice) | the 5 weekdays after the monthly expiry Friday -> short RTH | 1 |
| C10 | C calendar and scheduled events not in round 7 | VIX settlement Wednesday (practice) | the Wednesday 30 days before next month's expiry Friday -> long RTH | 1 |
| C11 | C calendar and scheduled events not in round 7 | after a market holiday (Ariel 1990, the other side) | the first session after a weekday market holiday -> long RTH | 1 |
| C12 | C calendar and scheduled events not in round 7 | Halloween / sell in May (Bouman & Jacobsen 2002) | November-April -> long RTH every session | 1 |
| C13 | C calendar and scheduled events not in round 7 | Santa Claus rally (Hirsch) | the last 5 sessions of December and the first 2 of January -> long RTH | 1 |
| C14 | C calendar and scheduled events not in round 7 | January's first five days (Hirsch) | the first 5 sessions of January -> long RTH | 1 |
| C15 | C calendar and scheduled events not in round 7 | September weakness (practice) | September -> short RTH every session | 1 |
| C16 | C calendar and scheduled events not in round 7 | Monday after quarterly expiry (practice) | the Monday after a March / June / September / December expiry Friday -> long RTH | 1 |
| C17 | C calendar and scheduled events not in round 7 | Friday afternoon reversal (practice) | Fridays: 09:30-14:00 move > 0.2 ADR -> fade 14:00-15:55 | 1 |
| C18 | C calendar and scheduled events not in round 7 | Monday gap fade (practice) | Mondays: gap > 0.1 ADR -> fade at 09:35, target the prior close | 1 |
| C19 | C calendar and scheduled events not in round 7 | pre-FOMC drift (Lucca & Moench 2015) | the session before an FOMC statement day -> long RTH | 2 (risk resolution before the statement (Lucca & Moench 2015)) |
| C20 | C calendar and scheduled events not in round 7 | FOMC cycle even weeks (Cieslak, Morse & Vissing-Jorgensen 2019) | sessions 0-4, 10-14, 20-24, 30-34 after the last FOMC day -> long RTH | 2 (the Fed's intermeeting communication cycle (Cieslak, Morse & Vissing-Jorgensen 2019)) |
| C21 | C calendar and scheduled events not in round 7 | Monday after a down week (practice) | Monday after a week whose last close is below the previous week's -> long RTH | 1 |
| N01 | N overnight holds (18:00 -> 09:30) | last-hour momentum carried overnight (own) | prior 15:00-16:00 move > 0.05 ADR -> hold its direction overnight | 1 |
| N02 | N overnight holds (18:00 -> 09:30) | trend day carried overnight (own) | prior range > 0.8 ADR and close in its top 10% -> long overnight; bottom 10% -> short | 1 |
| N03 | N overnight holds (18:00 -> 09:30) | close at the low, overnight bounce (near the book's overnight trade) | prior close in the bottom 10% of its range -> long overnight | 1 |
| N04 | N overnight holds (18:00 -> 09:30) | heavy-volume day carried overnight (own) | prior RTH volume > 1.3 x its 20-session mean -> hold the day's direction overnight | 1 |
| N05 | N overnight holds (18:00 -> 09:30) | overnight drift above the 20-day mean (Boyarchenko et al. 2023, filtered) | prior close above its 20-session mean -> long overnight | 2 (dealers carry inventory overnight and are paid for it (Boyarchenko, Larsen & Whelan 2023)) |
| N06 | N overnight holds (18:00 -> 09:30) | Asia fades a big RTH day (own) | prior RTH move > 0.5 ADR -> fade it 18:00-02:00 | 1 |
| N07 | N overnight holds (18:00 -> 09:30) | London follows Asia (own) | 18:00-02:00 move > 0.1 ADR -> follow 02:00-09:30 | 1 |
| N08 | N overnight holds (18:00 -> 09:30) | London fades Asia; mirror of N07 | 18:00-02:00 move > 0.1 ADR -> fade 02:00-09:30 | 1 |
| N09 | N overnight holds (18:00 -> 09:30) | the night after FOMC (practice) | after an FOMC day -> long overnight | 1 |
| N10 | N overnight holds (18:00 -> 09:30) | NQ catches up to ES overnight (own) | prior RTH: ES beat NQ by > 0.3% -> long NQ overnight; trailed by > 0.3% -> short | 1 |
| Q01 | Q statistical and learned (own ideas, walk-forward) | adaptive morning-to-afternoon autocorrelation (own) | corr of 09:30-12:00 vs 12:00-15:55 moves over 20 sessions beyond +-0.2 -> trade 12:00 by sign(corr) x today's morning | 0 |
| Q02 | Q statistical and learned (own ideas, walk-forward) | variance-ratio regime (Lo & MacKinlay 1988) | 20-session VR(30m/5m) > 1.1 -> follow the 10:30 move; < 0.9 -> fade it | 0 |
| Q03 | Q statistical and learned (own ideas, walk-forward) | k-nearest-neighbour day classifier (own, walk-forward) | 5 features at 10:30; the 25 nearest of the last 250 sessions vote the rest of the day's sign -> follow | 0 |
| Q04 | Q statistical and learned (own ideas, walk-forward) | logistic regression day model (own, walk-forward) | logistic fit on the last 250 sessions' 10:30 features; P(up) > 0.55 -> long, < 0.45 -> short | 0 |
| Q05 | Q statistical and learned (own ideas, walk-forward) | Gaussian naive Bayes on the night (own, walk-forward) | 5 overnight features; P(RTH up) from the last 250 sessions > 0.55 -> long at 09:30, < 0.45 -> short | 0 |
| Q06 | Q statistical and learned (own ideas, walk-forward) | analogue first hours (own, walk-forward) | the 20 past first hours (of 250) most correlated with today's -> trade the sign of their mean rest-of-day | 0 |
| Q07 | Q statistical and learned (own ideas, walk-forward) | low permutation entropy first hour (Bandt & Pompe 2002) | first-hour permutation entropy below its 60-session 20th percentile -> follow the 10:30 move | 0 |
| Q08 | Q statistical and learned (own ideas, walk-forward) | half-hour Markov persistence (own) | per half-hour, P(next half hour same sign) over 60 sessions > 0.6 -> follow, < 0.4 -> fade; the first such boundary, 30 minutes | 0 |
| Q09 | Q statistical and learned (own ideas, walk-forward) | Kalman local-linear trend at 10:30 (own) | local linear trend filter on 09:30-10:30 closes; slope > 2 s.e. -> follow | 0 |
| Q10 | Q statistical and learned (own ideas, walk-forward) | Hurst exponent regime (Hurst; Mandelbrot) | R/S Hurst of the last 20 sessions' 5-minute returns > 0.55 -> follow the 10:30 move; < 0.45 -> fade it | 0 |
| Q11 | Q statistical and learned (own ideas, walk-forward) | extreme gap z-score (own) | gap z-score vs the last 60 sessions' gaps beyond 2 -> fade at 09:35, target the prior close | 0 |
| Q12 | Q statistical and learned (own ideas, walk-forward) | negative skew regime (own) | skewness of the last 20 RTH returns < -0.5 -> long RTH | 1 |
| Q13 | Q statistical and learned (own ideas, walk-forward) | buy the drawdown regime (own) | prior close > 10% below the 250-session high -> long RTH | 1 |
| Q14 | Q statistical and learned (own ideas, walk-forward) | MAX effect (Bali, Cakici & Whitelaw 2011), intraday | prior session's largest 5-minute gain > 3 x its median |5-minute return| -> short RTH | 1 |
| Q15 | Q statistical and learned (own ideas, walk-forward) | overnight return persistence (Lou, Polk & Skouras 2019) | mean close-to-09:30 move of the last 20 sessions > 0 -> long overnight; < 0 -> short | 2 (overnight clientele persistence (Lou, Polk & Skouras 2019)) |
| Q16 | Q statistical and learned (own ideas, walk-forward) | intraday return persistence (Lou, Polk & Skouras 2019) | mean RTH open-to-close of the last 20 sessions > 0 -> long RTH; < 0 -> short | 2 (intraday clientele persistence (Lou, Polk & Skouras 2019)) |
| Q17 | Q statistical and learned (own ideas, walk-forward) | jump-day continuation (own) | prior session had a 5-minute move > 5 x its median |move| -> follow that move's sign next RTH | 1 |
| Q18 | Q statistical and learned (own ideas, walk-forward) | realized semivariance reversal (Barndorff-Nielsen et al. 2010) | prior downside semivariance > 1.5 x upside -> long RTH; upside > 1.5 x downside -> short | 1 |
| L01 | L levels not in rounds 7-17 | prior high / low first-touch fade (practice) | first touch of the prior high 09:45-14:00 -> short, stop 0.15 ADR above it, 60 minutes; prior low -> long | 1 |
| L02 | L levels not in rounds 7-17 | prior-close magnet (practice) | at 10:00 the prior close untouched and within 0.3 ADR -> trade toward it, target it | 1 |
| L03 | L levels not in rounds 7-17 | floor-trader pivots R1 / S1 fade (practice) | first touch of R1 = 2P - L -> short; S1 = 2P - H -> long; stop 0.15 ADR past it, 60 minutes | 0 |
| L04 | L levels not in rounds 7-17 | floor-trader pivots R2 / S2 breakout (practice) | first close above R2 = P + range -> long; below S2 = P - range -> short | 0 |
| L05 | L levels not in rounds 7-17 | Camarilla H3 / L3 fade (Camarilla equation) | first touch of close +- 1.1 x range / 4 -> fade, stop 0.15 ADR past it, 60 minutes | 0 |
| L06 | L levels not in rounds 7-17 | Camarilla H4 / L4 breakout (Camarilla equation) | first close beyond close +- 1.1 x range / 2 -> follow | 0 |
| L07 | L levels not in rounds 7-17 | weekly open magnet (practice) | at 10:00 the week's first RTH open within 0.5 ADR and untouched today -> trade toward it, target it | 1 |
| L08 | L levels not in rounds 7-17 | prior week's high / low intraday breakout (practice) | first close beyond the previous calendar week's high / low -> follow | 1 |
| L09 | L levels not in rounds 7-17 | prior month's high / low intraday breakout (practice) | first close beyond the previous calendar month's high / low -> follow | 1 |
| L10 | L levels not in rounds 7-17 | prior week's close cross (practice) | first close crossing the previous week's last close -> follow | 1 |
| L11 | L levels not in rounds 7-17 | prior day's midpoint side at 10:00 (practice) | 10:00 close above the prior range's midpoint -> long; below -> short | 1 |
| L12 | L levels not in rounds 7-17 | prior day's final VWAP cross (practice) | first close crossing the prior session's closing VWAP -> follow | 1 |
| L13 | L levels not in rounds 7-17 | 09:30 open retest (practice) | after 10:30 a bar dips to the open and closes above it (from above) -> long; mirror | 1 |
| L14 | L levels not in rounds 7-17 | gap edge holds (practice) | open above the prior high: the first bar to test the prior high and close above it -> long, stop 0.1 ADR below; mirror | 1 |
| Z01 | Z other own ideas | range completes 1 ADR (own) | the bar that first takes the day's range to 1 ADR -> follow its side | 1 |
| Z02 | Z other own ideas | early half-ADR move continuation (own); competing with R01 | before 12:00 a close >= 0.5 ADR from the open -> follow | 1 |
| Z03 | Z other own ideas | three strong hourly closes (own) | three hourly bars in a row closing in the top 25% of their range -> long; bottom 25% -> short | 1 |
| Z04 | Z other own ideas | daily distance from the 20-day mean in ADRs (own) | prior close > 2 ADR above its 20-session mean -> short RTH; below -> long | 1 |
| Z05 | Z other own ideas | rising opens (own) | 3 RTH opens each above the one before -> long RTH; each below -> short | 1 |
| Z06 | Z other own ideas | gap with the weekly trend (own) | gap > 0.1 ADR in the direction of the 5-session move -> follow at 09:35 | 1 |
| Z07 | Z other own ideas | gap against the weekly trend (own); competing with Z06 | gap > 0.1 ADR against the 5-session move -> fade it at 09:35 | 1 |
| Z08 | Z other own ideas | two-day range breakout by 10:00 (own) | 10:00 close above both prior sessions' highs -> long; below both lows -> short | 1 |
| Z09 | Z other own ideas | Monday sets the week (practice) | Tuesday-Friday: trade the side of this week's Monday RTH move | 1 |
| Z10 | Z other own ideas | quiet night, faded first move (own) | night range < 0.25 ADR -> fade the first 0.2 ADR move from the open before 12:00, target the open | 1 |
| Z11 | Z other own ideas | yesterday's last extreme (own) | the prior session's high came after its low -> long RTH; low after high -> short | 1 |
| Z12 | Z other own ideas | NQ and ES confirm a late extreme (own) | after 14:00 both NQ and ES make new RTH highs on the same bar -> long; both new lows -> short | 1 |
| Z13 | Z other own ideas | afternoon VWAP reclaim after a one-sided day (own) | price on one side of VWAP 10:30-13:00, then the first close across it after 13:00 -> follow | 1 |
| Z14 | Z other own ideas | down-morning reclaim (own) | at 12:00 the high came before the low and the close is above the morning midpoint -> long; mirror | 1 |
