# Round 51, fixed Dec 14 2026 before any result: the noise book as its own strategy, step 1 (does it have an edge across periods?)

## Why

You asked for N1's noise area and its sleeves to be built as a complete strategy of their own, tested and tuned the way
the ONR book was, because the noise band "has lasted decades". Our record so far:
- **The paper** (Zarattini, Aziz & Barbon 2024) shows SPY 2007-2024.
- **Round 44** ran it as the paper states (14-day bands × 1, checked every 30 minutes, out when the close is back inside
  the band) on the S&P and Nasdaq. It made Sharpe −0.18 on 2011-18 and +0.67 on 2019-26.
- **Round 7** passed it on 2023-26 on your MNQ file.

It has never been tuned as a book of its own, with one sleeve per market.

This is **step 1: does the noise book have an edge across periods?** If it passes, step 2 designs its own evaluation
and funded accounts and puts it through your plan, as a new pre-registered round. Step 2 must also respect Lucid's ban
on hedging across accounts in correlated markets, because the book can hold the opposite side to ONR's.

## Data and costs

Round 40's 1-minute data, January 2011 – November 2026:
- the Nasdaq CFD, repaired in the daylight-saving mismatch weeks against real futures;
- the S&P CFD, gold and crude.

Costs are Lucid's commissions and one tick of slippage on every fill. Results are in ADR units per session, with
sessions that have no trade counted as 0. The sleeves are equal risk: the book's day is the average of its markets'
days, as round 44 did.

- **Design:** January 2011 – December 2018.
- **Test:** January 2019 – November 2026, run once for the final settings only. It is split into 2019-22 and 2023-26.

## The sleeve (one per market: Nasdaq, S&P, gold, crude)

**Bands:** upper = max(09:30 open, previous close) × (1 + m × σ), and lower = min(open, previous close) × (1 − m × σ).
- σ at each check time is the mean |close at that time / 09:30 open − 1| over the last L full sessions.

**Entry:** at a check, a close above the upper band goes long at the next bar's open; below the lower band goes short.

**Exit**, at a later check (re-entry is allowed after an exit), or at 16:00:
- **band:** the close is back inside the band (the paper's basic rule; round 44);
- **trail:** the close is back past the band or the session's average price since 09:30, whichever is nearer (the
  paper's VWAP stop, with the time-weighted average because the CFD has no real volume);
- **hold:** never at a check; out at 16:00 only.

**Grid:** L = 10, 14 or 21; m = 0.75, 1.0, 1.25 or 1.5; checks every 30 minutes (10:00-15:30) or every 60 minutes
(10:00-15:00); exit band, trail or hold. That makes 72 settings per market.

## Rules

- **Pick per market, on design only.** The setting with the best robust score: the median design Sharpe of the
  setting and its neighbours (L or m one step away, same checks and exit).
- **A sleeve passes** if its pick makes Sharpe ≥ 0.5 over the test, and a positive Sharpe in both 2019-22 and 2023-26.
- **The noise book** is the passing sleeves at equal risk. **It passes step 1** if its test Sharpe is ≥ 1.0 and
  positive in both halves.
- **Reported:** the paper's own setting on every market (round 44's), and each sleeve's and the book's daily
  correlation with the ONR book on 2019-26.

## Checks

- The kernel at the paper's setting (L 14, m 1, every 30 minutes, band exit) equals round 44's `s_noise` on every
  session of every market. The S&P + Nasdaq Sharpes of −0.18 and +0.67 are reproduced.
- Every pick's trades are walked again by round 40's separately written exit rule (`check_log`) and add up to the
  kernel's results.
- The time-weighted average and σ, written again in plain Python, agree on a sample of sessions.
