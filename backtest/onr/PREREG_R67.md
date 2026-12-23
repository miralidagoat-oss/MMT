# Round 67: how much to leave in the account at a payout (written Dec 23 2026, before any run)

The user: "Add everything to the indicator and website ... make no mistakes check for everything and all errors".

## Why
While adding Topstep's static 100K and 150K to the indicator I read the payout rule of the plan again. Every account of the plan is paid as soon as its rules allow: from $1,000 of profit on, half of it. After its first payout the
loss limit of a Topstep account sits at $0. A 150K static account that is paid $500 at a balance of $1,000 keeps $500, which is less than the $1,200 at which the plan gives an account up. So the plan's own rule throws a $6,000
account away for a $500 payout. The figures of round 66 contain that mistake; it makes them too low, not too high.

## What I had seen before
Round 65's one-account table: for Lucid's 50K, 100K and 150K and all of Topstep's accounts the best choice **for one account** was to leave the whole maximum loss above the floor at every payout (picked on the design half, from
nothing / half / all); for Lucid's 25K it was to be paid at once. Round 65 also found that a first account should be paid at once when $1,000 has to last. No plan with Lucid and Topstep was ever run with money left in the account.

## The rule under test
A payout is asked for only when at least $500 can be paid (Lucid, Topstep; half of the balance at most, up to the cap) **and** K x the account's maximum loss stays above the loss limit after it; the amount is what is above that.
K = 0 is the plan as it is. K = 0.25, 0.5 or 1.

## The setups (12), all on round 66's new plan (Lucid 25K, 50K, 150K; Topstep static 25K, 100K, 150K)
- **big static:** only Topstep's static 100K and 150K;
- **Topstep:** all three Topstep accounts;
- **from step 3:** every account except the two 25K ones (Lucid 50K and 150K, Topstep static 100K and 150K);
- **every account.**

## Judged
Same data, trades, blocks of 20 sessions, 36 months, 2,000 histories a part, tax, own money and rule as round 66. A setup passes if it is better than the new plan (the average not lower, the share that ends with a loss at most 0.5
points higher, and an average 3% higher or a loss share 2 points lower) with the full edge and with a quarter of it gone, on the design histories (Dec 2019 - Nov 2022) and then on the confirmation histories (Dec 2022 - Nov 2026).
**The choice:** the passing setup with the highest average on the design histories (mean of both edges). If none passes, payouts stay as they are.
The confirmation half has been used before, so a pass means "holds in both halves", not new evidence.

## T2: the smallest payout worth asking for (added Dec 23 2026 after T1's result, before any run of it)
T1 chose: every account except the two 25K ones keeps its whole maximum loss above the loss limit at a payout. With it a payout can be as small as $500. Lucid closes an account after its fourth payout, so a small one there may waste one
of four. On top of T1's choice, for one group of accounts at a time, a payout is asked for only when at least this much can be paid (now $500 everywhere):
- Lucid 25K (cap $1,000): $750, $1,000;
- Lucid 50K and 150K (caps $2,000, $3,000): 50%, 75% or 100% of the cap;
- Topstep static 25K (cap $4,000): $1,000, $2,000;
- Topstep static 100K and 150K (caps $10,000, $12,000): 20% or 40% of the cap.
Then all groups that have a passing setup together, each with its best one. Same histories and the same rule as T1, against T1's choice. **The choice:** the passing setup (the combination included) with the highest average on the design
histories. If none passes, $500 stays.
