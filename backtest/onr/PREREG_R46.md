# Round 46, pre-registered: each funded day's size for the best payout rate per slot (Dec 12 2026)

Written and committed before any run. Round 45's policies maximized payouts per account and parked accounts near
trouble; with 10 funded slots that collapsed your plan. This round's objective is what your plan earns from a slot.

## The objective (fixed now)

For each funded account type, the long-run rate per slot: (expected payouts to you over the account's life - C) /
(expected sessions the account lives + T0), where C = the cost of getting such an account (the evaluation's price / 0.41,
the evaluation's pass rate as now: Lucid 25K $50.30, 50K $88.20, 150K $226.10; Topstep 25K $75, 50K $95, 150K $229 a
month) and T0 = 15 sessions to get it. Solved by Dinkelbach's method: start from the rate of the plan's sizing as it is;
then, 6 times, solve the dynamic programme maximizing expected payouts - rate x sessions alive (a cost per day alive,
discount 0.9995 for convergence; same states, actions k in {0, 0.5, 1, 1.5, 2} and day-result distribution as round 45),
measure the new policy's payouts and sessions on one account opened every 5 sessions of Dec 2019 - Nov 2022, and update
the rate.

## Test and decision (fixed now)

The final policy in every funded account of your plan, against the plan as now: proposed to you only if more in at least
half the 205 starts, median start-by-start gain >= $0, broke at most 0.5 points worse, and median gain >= $0 in both
halves of the start dates.

## Checks

The plan as now equals `startbig.py`'s ladder; the policy account with k = 1 everywhere equals it; the programme with the
day cost on a small grid equals a separately written plain-Python value iteration.
