# Round 60: how to scale the money up - the rules, fixed before any variant is run

Written Dec 22 2026. Known before writing: the published plan and its older variants (README), and from round 61 what the plan as it is
makes at today's contract size, on the 205 starts and on resampled histories. No variant below has been run.

## What is simulated

- The whole business (`r60_sim.py`, equal to the published code to the cent), at today's contract size (every session x 28,200 /
  the Nasdaq of that day), 0.75 tick a fill, $1.00 a round turn, 30% of every payout set aside for tax, nothing taken out.
- The start is the user's real position on Dec 22 2026: one funded Lucid 25K, no money in the business yet, evaluations bought
  from the pocket.
- **Histories:** the seven years are one path, so every plan runs on 2,000 resampled histories of 36 months: random blocks of 20
  real sessions in a row. Two sets: **design** = blocks from Dec 2 2019 - Nov 30 2022, **confirmation** = blocks from Dec 1 2022 -
  Nov 20 2026. Every plan sees the same histories. Beside them the 205 real starts.
- **Firm rules as they are today**, among them Topstep's limits since Dec 16 2026: 5 Combines a month without a daily loss limit,
  20 with one, 5 a month of each static size and of the 250K Freedom, 20 Challenges of each type.
- **Topstep's call-up** ("traders average over $40K in lifetime payouts before being called up"): every plan runs twice, without a
  call-up, and with one after every $40,000 of payouts there: all funded accounts at Topstep close, nothing is paid for them, new
  ones after 14 days (the cautious reading: the final payout's size is not published).

## Step 1: what one account of every type is worth

For all types (Lucid 25K / 50K / 150K; Topstep 25K static, 50K and 150K without and with the daily limit, 50K / 100K / 150K static,
250K Freedom, "Best" 5K - 50K, Challenges $500 - $9,000; Tradeify 25K / 50K / 150K): pass rate, sessions, payouts, money a funded
account, net money per evaluation bought, per $1 of fees, and per session of a slot that is always filled. 2,000 histories a part.

## Step 2: changes to the plan, one at a time

| | Change |
|---|---|
| V1 | Topstep 50K and 150K Combines **with** the daily loss limit (cheaper, payout caps doubled, 20 a month) |
| V2 | Topstep's static 50K and 150K |
| V3 | V1, and the 250K Freedom as Topstep's last step |
| V4 | a Lucid 25K from the pocket every 5 sessions instead of 7 |
| V5 | every 3 sessions |
| V6 | every 10 sessions |
| V7 | the pocket stops paying when the business has $1,000 (now $2,000) |
| V8 | no 50K step: 25K straight to 150K at $5,400 |
| V9 | Topstep Challenges beside everything else, once the 50K step is reached: the type with the best net money per $1 of fees in the design part among those of $1,500 and more; $3,000 kept on hand |
| V10 | Tradeify from month 12 |
| V11 | gold's night range breakout (round 61) in every other account from the 50K step up |
| V12 | twice the cash kept on hand before a 50K / 150K purchase |
| V13 | half of it |

**Judged** without and with call-ups: a change is *chosen* if on the design histories, in both settings, it makes more money in at
least half of them, the median difference is above zero, and the share that goes broke is at most 0.5 points higher. It is
*confirmed* if the same holds on the confirmation histories. V4 - V7 spend more or less of the user's own money: their difference
counts after the pocket money. The confirmed changes are put together (of changes that exclude each other, the one with the larger
median difference in the design part) and the **combined plan** must pass the same test against today's plan on the confirmation
histories, and on the 205 real starts.

V10 stays information only, whatever it makes: its terms forbid one bot across firms. V11 also needs to make more with half of gold's
edge gone, because gold was picked from 683 strategies.

## Step 3: what can go wrong (today's plan and the combined plan)

Edge faded by 25%, 50%, 100% from the first day; Lucid closing every funded account after each $100,000 of payouts (30 days'
pause); one firm gone for good after $50,000 of payouts there; everything together with half the edge.

## Step 4: after the firms' limits - ten years

The combined plan with call-ups for 10 years on histories from all sessions. The business keeps $20,000; the rest goes each month
either into an index fund (7% a year) or into the user's own futures account that trades the funded book without caps at 1 MNQ a leg
per $20,000 (a cautious size) or per $10,000, 30% tax on gains, for the full edge, half and none. Reported: typical, worst and best
tenth after 3, 5, 10 years, and the share of histories that reach $100,000, $1 million, $10 million.

Nothing here changes the forward test, the indicator or the instructions without the user's word.

## Added after step 1 and before step 2 (Dec 22 2026; no plan had been run)

Step 1 showed that a Topstep account lives much longer when less is taken out of it (the 150K without the daily limit pays at most
$5,000 at a time and is worth more than the one with it, which pays up to $10,000), and that Topstep's 25K static makes more per $1 of
fees than Lucid's 25K. So three more changes, judged like the others:

| | Change |
|---|---|
| V14 | V1, but payouts stay at the old sizes (at most $2,000 at 50K, $5,000 at 150K) |
| V15 | V14, then the 250K Freedom as the last step, payouts of at most $10,000 |
| V16 | Topstep's 25K static as soon as the business has $575, not only when five Lucid accounts are open |

V1, V2, V3, V14 and V15 exclude each other.
