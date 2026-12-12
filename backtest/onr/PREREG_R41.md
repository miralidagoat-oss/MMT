# Round 41, pre-registered: the next-day reversal on crude and the Nasdaq, tested once on 2019-26 (Dec 12 2026)

Written and committed before any 2019-26 result of this rule. Round 40's design-year check
(`r40_reversal_design.py`, 2011-18 only) found the next-day reversal after a big day positive in crude (t +2.6) and the
Nasdaq (t +1.1) and not elsewhere. That came from 12 versions on 11 markets, so it may be luck; the 2019-26 years have
never been used for it.

## The rule (fixed now, the best pooled version on 2011-18)

When the day session's move (open to close: Nasdaq 09:30-16:00, crude 09:00-14:30) is at least 0.75 x ADR, trade
against it at the next day session's open (the first 1-minute bar from 09:30 / 09:00) and hold to 16:40. No stop, no
target. One micro contract (MNQ, MCL), 1 tick of slippage per fill, Lucid's commissions ($1.00 a round turn each).

## Test (once), per market

Jan 2019 - Nov 2026 on the same 1-minute data as round 40: passes if t >= 2.0 (each session's result in ADR units),
at least 5 of the 8 years positive, still positive at 2 ticks a fill, and at least 100 trades. A pass sends it to the
evaluation race and your plan; a fail ends it.
