# Round 63: the best way to use $1,000 of your own money (written Dec 22 2026, before any run)

Your answer to "how much of your own money can you lose completely" is **$1,000**. Round 60's table for limits (`r60_cap.py`) tried three
paces under it, every 3, 5 and 7 sessions, and nothing slower. It also had a flaw that hits small limits hardest.

## The flaw, and the repair

In the first nine months the simulated business bought evaluations with your own money until it held $2,000. When your own money had
reached its limit first, nothing was bought at all, even with $300 or $1,500 of payouts lying there, until the business had $2,000 or
the nine months were over. Nobody would do that. **Repair:** once your own money is at its limit, the business buys from the first payout
on, if it has the price (at least $90, as everywhere else in the plan). Without a limit nothing changes.

Everything that used a limit is run again with the repair: the table of round 60 (`pocket_cap`) and round 62 (limit $3,000), the latter
judged by its own rule.

## What I have already seen

With the flaw, limit $1,000, all sessions, call-ups on, full edge: every 3 / 5 / 7 sessions a typical $111,690 / $111,378 / $114,855 after 3 years, and
32.1% / 28.3% / 23.9% of the histories end with a loss; with a quarter of the edge gone $123 / $4,090 / $16,849 and 50.0% / 47.7% / 42.4%.
Without a limit, every 10 sessions makes less than every 7. Nothing slower was ever run with a limit, and nothing at all with the repair.

## The plans

All start from today's position (one funded Lucid 25K, nothing in the business) with at most $1,000 of your own money from today on: 19
Lucid 25K evaluations at $50.30. 36 months, 2,000 histories a part from blocks of 20 real sessions (seed 603, as in rounds 60 and 62), today's
contract size and firm rules, 0.75 tick, $1.00 a contract, 30% tax. Everything after the first steps is today's plan.

| What changes | Tried |
|---|---|
| Sessions between purchases | 1, 2, 3, 5, **7**, 10, 14, 21 |
| Lucid accounts open at once until the first payout | 1, 2, 3, **5** |
| Who pays after the first payout, in the first nine months | **your own money until the business has $2,000** (or your limit is reached); or payouts first: the business whenever it has the price, your own money only when it hasn't |

8 x 4 x 2 = 64 plans. The reference is today's plan (bold) with the repair.

## The rule

With a limit this small many histories end in a loss, so the middle history says too little: it doesn't see how often the rest fail. This
round therefore compares the **average** money after 36 months over all histories (after tax, own money subtracted, failures included) and the
**share of histories that end with a loss.**

A plan is *better* than the reference in one setting if its average is not lower, its loss share is at most 0.5 points higher, and at least one of the two
is worth a change: an average 3% higher, or a loss share 2 points lower.

- It *qualifies* if it is better on the design histories (blocks of Dec 2019 - Nov 2022) in all four settings: full edge and a quarter of it
  gone, each without and with Topstep's call-up after every $40,000.
- Of those that qualify the one with the highest average (call-ups on, mean of both edges) is *chosen*. If others are within 1% of it, the
  one closest to today's plan is taken: first those that change the fewest of the three things, then the pace nearest to 7.
- It is *confirmed* if it is better in the same four settings on the confirmation histories (Dec 2022 - Nov 2026), and if on the 205 real
  starts (full edge, call-ups on) its average is not lower and its loss share at most 0.5 points higher.

If nothing is confirmed, every 7 sessions stays.

## For information, whatever the result

On histories from all sessions (seed 604), call-ups on: the reference, the chosen plan and every pace with five accounts and your own money first,
with the full edge, a quarter, half and all of it gone; how often the $1,000 is used up, and how often before any payout; the month of the
first payout. The table of round 60 again with the repair, now with every 10 and 14 sessions too.

## Checks

With the switch off the simulator must give round 60's saved tables byte for byte. The switch, the slower paces, the caps and "payouts first" are
checked by the second version of the business in plain Python (`r62_check.py`) on a sample of histories of all 64 plans.

Nothing here changes the forward test, the indicator or the instructions without the user's word.
