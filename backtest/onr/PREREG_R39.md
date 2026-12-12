# Round 39, pre-registered: the six strategies never run in today's evaluation race (Dec 12 2026)

Written and committed before any run. You asked to hunt through every profitable strategy that has not been in the
current race (Lucid 25K Flex, today's bracket, $50.30). Six are left; each is taken exactly as its round built it, for
its entry (side, entry bar, entry price) and its time exit; the evaluation's bracket (stop cap $600, target cap $500,
what is still needed + $15) replaces its own stop and target, as in rounds 33-38.

## The six (fixed now)

1. **A09** (round 18, fair-value-gap retrace with the day's direction): `r19_a09_check.a09` (the separately written
   version that matched round 18's file trade for trade); entry at the next bar's open; out by 15:55.
2. **PDL** (round 17): the session's first 5-minute close beyond the prior RTH high (long) or low (short) on bars closing
   09:35-15:00, not on the 2 sessions before a quarterly expiry; entry at the next bar's open; out by 15:55.
3. **Late-day momentum** (round 19's N1 pick `N1|ref:ro|T:15:00|X:15:30|q:0.2|mom|stop:0.0`): the move from the 09:30
   open at 15:00 is at least 0.2 ADR -> with it at 15:00; out at 15:30.
4. **60-minute ORB with stop orders** (round 19's N2 pick `N2|or60|until13:00|stop:0.3adr|tgt2.0R|with_gap`): stop
   orders at the first hour's high or low on the gap's side until 13:00; out at 16:00.
5. **Overnight-level failed breakout** (round 19's N3 pick `N3|on|failed|until15:00|stop0.1|tgt0.0R`): a bar trades
   beyond the overnight high / low and a later bar closes back inside -> against it at the next open; out at 16:00.
6. **Williams breakout** (the W+Z indicator): stop orders at the 09:30 open +/- 0.3 x the prior RTH range; the first
   bar through a level fills at the level or the gapped open; a bar through both levels = no trade; out at 16:00.

Stop-order fills (4, 6): if the fill bar also reaches the evaluation's stop, it is stopped there (as rounds 33-34).
Market entries at a bar's open include that bar. Time exits at the close of the last bar before the exit time.

## Candidates (12) and the race

For each strategy X: **X as a third choice** (the overnight trade, else the 09:35 drive, else X) and **X instead of the
drive** (the overnight trade, else X). One trade a session; 0.75 tick on market and stop fills, $1.00 commission.

## Rules (fixed now)

Score = (throughput / as-now's) x (pass rate / as-now's). Selection on 2019-22 (A): pass rate >= as now - 0.5,
throughput >= as now's, score >= 1.05; pick = highest score. Confirmation on 2022-26 (B), NQ 2017-19 and the CFD
2011-16 (round 37's file): pass rate >= as now - 0.5, throughput >= 95% of as now's, score >= 1.05 in each. Then your
plan with the pick in every Lucid evaluation (more in >= half the 205 starts, median >= $0, broke <= as now + 0.5
points). You stay on Lucid Flex until the first payout.

## Checks

As now through the class equals `account.run_eval` on every start of every period; strategies 3-5 from round 19's
kernels equal round 19's separately written `py_run` on every session of every file; the pick's trades recomputed on the
raw bars by separately written code, and its results re-derived with Lucid's rules written out separately.
