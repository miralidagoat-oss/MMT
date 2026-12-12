# Round 45, pre-registered: how hard to trade each funded day, from the account's state (Dec 12 2026)

Written and committed before any run. Every search for a better signal has come back empty; the biggest lever in your
plan is the funded payouts (`lever_whatif.py`), and round 42 showed that fixed size changes all hurt. This round lets the
size depend on where the account stands, which is how prop-firm payout rules differ from ordinary trading.

## The model (fixed now)

- For each funded account type in your plan (Lucid Flex 25K / 50K / 150K, Topstep 25K / 50K / 150K), with its own rules
  as `account.FundedAccount` / `r7_accounts.Funded7` hold them (max loss and its trail and lock, the floor after a
  payout, qualifying day, payout minimum and cap, maximum payouts, abandon level):
  - the book's day result at the plan's base size (overnight trade, pyramid, IB, full day budget), every session of
    Dec 2019 - Nov 2022 (the design half of your plan's years), as the day-result distribution;
  - each day a size multiplier k from {0, 0.5, 1, 1.5, 2} on the book's contracts (rounded, at least 1 when k > 0, at most
    the account's maximum; k = 0 skips the day), chosen from the state (profit, the trailing floor's state, qualifying
    days in the payout cycle, payouts taken) to maximize the expected payouts to you (90%), by dynamic programming.
  - Three objectives, fixed now: discount 0.995 a trading day; discount 0.998; no discount over 250 trading days.

## Test and decision (fixed now)

Each of the three policies in every funded account of your plan (`startbig.py`'s ladder, 205 starts, 36 months),
against the plan as now. A policy is proposed to you if: more in at least half the starts, median start-by-start gain
>= $0, broke at most 0.5 points worse, and median gain >= $0 in both halves of the start dates. If more than one passes,
the highest median gain.

## Checks

The plan as now equals `startbig.py`'s saved ladder; the policy account with k = 1 everywhere equals the plan as now; the
dynamic programme on a small grid equals a separately written plain-Python value iteration.
