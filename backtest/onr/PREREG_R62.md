# Round 62: what your own money should buy first, and in what order the firms come (written Dec 22 2026, before any run)

Round 60 took the order of the plan as given: your pocket buys Lucid 25K evaluations, Topstep's 25K joins when five Lucid accounts
are open, and so on. It only tried how fast to buy. Its own table of account types (`results_r60/value.txt`) shows that other
accounts bring more per $1 of fees than the Lucid 25K, so the order itself has to be tested.

## The plans

All start from today's position (one funded Lucid 25K, nothing in the business), run 36 months on the histories of round 60 (seed 603,
blocks of 20 sessions, 2,000 a part), with today's contract size and firm rules, 0.75 tick, $1.00 a contract, 30% tax.

**What the pocket buys,** each at about the same money a session ($14.95-17.64; the Lucid 25K every 3 sessions costs $16.77):

| Pocket buys | Every | Firm that comes first |
|---|---|---|
| Lucid 25K, $50.30 | 3 sessions | Lucid |
| Lucid 50K, $88.20 | 5 | Lucid |
| Topstep 25K static, $75 (at most 5 a month) | 5 | Topstep |
| Topstep 50K without the daily limit, $95 a month (at most 5 a month) | 6 | Topstep |
| Topstep 50K with the daily limit, $85 a month | 5 | Topstep |
| Topstep 150K without the daily limit, $229 a month (at most 5 a month) | 14 | Topstep |

**What the second firm starts with:** Lucid first: Topstep's 25K static, 50K without or 50K with the daily limit. Topstep first: the
Lucid 25K.

**When the second firm joins:** when the first has five accounts open (as now), or right after the first payout, as soon as the business
has the price and $500.

That makes 6 x 2 = 12 plans with Lucid first and 4 x 2 = 8 with Topstep first. The reference is today's order at round 60's pace: Lucid
25K every 3 sessions, Topstep's 25K at five open.

**The same for all:** the pocket pays until the business has $2,000 after its first payout, with at most five accounts of the first
firm open until then; monthly bills of the pocket's Combines are the pocket's as long as it pays. After that the steps of the plan, with the
firms' places exchanged when Topstep is first: the first firm goes up when the second has five open and there is $3,000 (50K) or $5,400
(150K), the second when the first has five open one step higher. Topstep's 50K and 150K are bought with the daily loss limit from that step
on (V1 of round 60). The ORB leg goes on at Topstep's 150K step. An evaluation of the first step that the business buys needs its price
and $500 (the reference: its price, at least $90, as published).

**Your own money is limited to $3,000,** because round 60 assumed a pocket that always pays again.

## The rule

A plan is *chosen* if on the design histories (blocks of Dec 2019 - Nov 2022), without and with Topstep's call-up after every $40,000, it
makes more money than the reference in at least half of the histories, the median difference is above zero, and the share of histories that
ends below zero (own money counted) is at most 0.5 points higher. Of those that qualify the one with the largest median difference with
call-ups goes on. It is *confirmed* if all of this holds again on the confirmation histories (Dec 2022 - Nov 2026) and on the 205 real
starts with call-ups, there also in both halves of the starts (median difference above zero).

If nothing is confirmed, the order of the plan stays as it is.

## For information, whatever the result

The reference and the best plan of each kind under own-money limits of $1,000, $2,000, $3,000 and none, and with a quarter, half and all of
the edge gone; months to the first payout; own money needed; and what is left when Topstep, or Lucid, ends it for good after $50,000.

## Checks

The simulator's new switches must leave every published figure of round 60 unchanged. The new orders are checked by a second version of
the business, written in plain Python, on a sample of histories of every plan.

Nothing here changes the forward test, the indicator or the instructions without the user's word.
