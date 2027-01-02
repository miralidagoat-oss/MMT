# Round 72: does the plan work in wild markets and in wars? (written Jan 2 2027, before the first result)

The user asked it on the day after the US and Israel resumed their strikes on Iran (Jan 1 2027). **Information only:** whatever comes out, no rule of the plan changes from it. Wars are few, and volatility has been looked at before (round 11, the volatility
filters of Dec 1). A change would need a round of its own, with its own rule.

**What is counted, for every full session from Jan 2011 to Nov 20 2026** (round 59's 1-minute bars, today's price level, $1.00 and 0.75 tick a fill, as always)
- the funded day of the normal plan (v2.9) and of BUSY DAY (v3.0), each in a Lucid 25K that starts every day fresh;
- the trade of a fresh evaluation, as both plans take it;
- in dollars, and size-free: the day's points for one contract divided by the average range (ADR).

**How wild a day is:** the last close of VXN (Cboe, the Nasdaq-100's implied volatility) before the session, five groups of equal size over all sessions. And VIX in levels people know: under 15, 15 to 20, 20 to 30, 30 and more.

**War, three ways**
1. All military attacks since 2011 in two tables of LPL Research (Mar 4 2026), with the tables' own dates, so that I don't choose: Crimea Feb 20 2014, bombing of Syria Apr 7 2017, North Korea missile crisis Jul 28 2017, Saudi Aramco drone strike Sep 14 2019,
   Iranian general killed Jan 3 2020, Russia / Ukraine Feb 17 2022, Israel-Hamas war Oct 7 2023, Iran attacks Israel Apr 14 2024, US and Israeli attacks on Iran Jun 21 2025, Iran's supreme leader killed Feb 28 2026. Left out from the same tables: the Boston
   bombing, Brexit and the withdrawal from Afghanistan. Counted: the first session on or after the date, the first 5 and the first 20.
2. Caldara and Iacoviello's daily geopolitical risk index (newspaper articles about wars and threats of war), its 7-day average of the day before the session, five groups of equal size.
3. The hot phase of the 2026 Iran war, Mar 2 to Apr 7 2026.

**What I will call different**
- Volatility and the risk index: the top group's average day, size-free, minus the average of the other four, with a bootstrap of blocks of 20 sessions. A difference only if it is two standard errors or more, else "no clear difference".
- The ten wars: their average window against 10,000 draws of ten random windows of the same length. Different below the 5th or above the 95th percentile.
- **The accounts:** 2,000 histories of 252 sessions made only of sessions of one volatility group (blocks of 20), one evaluation every 7 sessions, at most 19: average money, histories below zero, passed, paid once. With the full edge and with a quarter of it gone.
- **Worse fills:** in the wildest group every market and stop fill 2 points worse.

**Checks:** the days again with the order-by-order engine of round 71, and the groups and windows again in plain Python from the raw files.
