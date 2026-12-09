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
