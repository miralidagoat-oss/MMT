# Round 68: one order a day until the second payout? (written Dec 30 2026, before any run)

The user pasted a suggestion from the friend's Claude: until the second payout, trade one 07:30 Pacific order a day, the same in evaluations
and funded accounts; no overnight trade, no pyramid, no separate funded rules. It asks for a rerun with this book. Its own figures (medians, to the
second payout): 99 trading days against 94 on 2021-26, and $4,092 against $5,225 after 12 months.

## Compared (Lucid 25K Flex, $50.30, 0.75 tick a market fill, $1.00 a contract, prices scaled to today's index level)
- **FULL:** the indicator as it is. Evaluation: overnight trade, else the drive. Funded: overnight, drive with the second contract, first hour.
- **FULL-ON:** the same without the overnight trade in funded accounts (the friend's version).
- **SIMPLE:** the pasted rules, both account kinds. 10:30 ET, not on half days: one stop order a tick outside 09:30-10:30, on the side of the first five
  minutes (0.05 R or more), else the side of the hour's midpoint the price is on. Stop 0.25 R, target 0.5 R and at most $500, risk at most $600 or the
  room to the loss limit; cancelled 13:00 ET, out 16:00 ET. 1 contract; evaluations with R <= 500 round(1500 / 2R).
- **SIMPLE+DRIVE:** with the optional 09:35 trade as written.
- **MIX-A:** evaluations as FULL, funded as SIMPLE. **MIX-B:** evaluations as SIMPLE, funded as FULL.
- **FULL, 1 in 4 trades missed** at random (information: what complexity may cost).

## Business
As in the message: one new evaluation, no funded account, then one evaluation every 10.5 sessions (two a month), all at $50.30, at most five
accounts open, 252 sessions, 90% of payouts kept, no tax. Second cadence (information): the user's own, one every 7 sessions, at most 19.
Every session of Dec 2019 - Nov 2026 with 252 sessions after it is a start; and 2,000 histories of 20-session blocks from each half.
The older years (2011-19, price feed of round 59) are shown as information.

**Open losses count:** an account ends when the worst open price of any bar reaches the loss limit; also run with closed results only, to see the
difference the message warns about.

## Judged
SIMPLE is worth recommending until the second payout if, on the histories of both halves, its median days to payout 2 are at most 10% longer than
FULL's and its average money after 252 sessions at most 10% lower. If it misses, FULL stays the recommendation and SIMPLE is described as
the easier choice with its price. MIX-A and MIX-B are reported the same way.
Nothing in the indicator, the website or the forward test changes without the user's word.
