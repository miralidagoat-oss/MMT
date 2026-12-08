# Round 15 pre-registration: four ideas from the Dec 8 2026 research (written before any result below)

## Why

The user asked (Dec 8 2026) for realistic recommendations after "heavy extensive research", and then: "if you're
researching any strategies run all of them on a backtest and come back with realistic results". The published
strategies found in the research (ORB, intraday momentum, overnight drift, gap fades, VWAP, mean reversion, calendar
effects and 400 indicator mixes) were already run on this file in round 7 (`PREREG_R7.md`, 13 families, 1,556
configurations). Four ideas are new and are tested here:

1. **Topstep's daily loss limit (DLL) at Combine checkout.** Since Jun 2 2026 (sold as limited-time; whether it is still
   offered is not known here), a Combine bought with the DLL ($1,000 / $2,000 / $3,000 at 50K / 100K / 150K) earns an XFA
   whose per-request payout cap is doubled (Standard path $2,000 / $3,000 / $5,000 becomes $4,000 / $6,000 /
   $10,000). In the published Topstep 50K runs (5 XFAs + 5 Combines, last 5 years, first start) 131 of 271 payouts
   (48%) were at the $2,000 cap; at Lucid 50K, 104 of 253 (41%) at its $2,000 cap.
2. **Lucid Flex with its daily loss limit** ($600 / $1,200 / $1,800 / $2,700 by size, reported by third-party pages),
   which since Oct 2026 allows on-demand payouts during the session.
3. **The overnight trade longs only** (short signals skipped), in the evaluation (the 09:35 drive may then trade, as on
   any night without an overnight trade) and in funded accounts. Round 14: the overnight evaluation trade's longs won
   68% / 57% of the time and its shorts 47% / 42% (2019–22 / 2022–26), with no confirmed difference in $.
4. **Starting a Lucid evaluation only after a weak 5 sessions** of the evaluation trade (round 14's weak finding: 25K
   evaluations started after the bottom third passed 47% / 51%, after the top third 32% / 37%).

## Data and costs

As round 14: the user's MNQ file and S&P 500 futures input, 5-minute bars, sessions Dec 20 2019 – Nov 20 2026, drive
0.05, $1.00 a round turn. Every test is run at 0 and at 1 tick of slippage on every fill. Halves where used: A before
Dec 1 2022, B from Dec 1 2022.

## The tests

1. **Topstep DLL.** `topstep_sim.py`'s pool (5 XFAs + 5 Combines, Standard payouts, No Activation Fee path) at 50K and
   150K, 12 start dates in each window (last 5 years; since Dec 2019): as published, and with the DLL (the Combine's
   bracket stop and the XFA's day budget kept inside the DLL, and the doubled cap). Measures as `topstep.csv`: net a year
   (mean of the 12 starts), worst full year, worst 12 months, longest wait for a payout.
   **Worth taking** (where Topstep still offers it) if net a year is higher in both windows at 0 and 1 tick, and the
   worst 12 months are not lower in either window.
2. **Lucid DLL.** Not a strategy: the plan's day budget equals the DLL at every size, so the planned trades are the
   same. Counted: account-days whose loss went past the DLL anyway (stops gapped through or slipped): one 50K funded
   account's days and the evaluation trade's days, at 0 and 1 tick. **A free choice** if that happens on fewer than 1
   in 1,000 days.
3. **Longs only.**
   - Evaluation: Lucid 25K and 50K (the 40% rule) started on every session. Measures: pass rate and passes per 100
     sessions (passes / sessions the evaluations used, round 12's measure), each half.
   - Funded: the Lucid 50K pool (40% rule, each account closed after its 4th payout, $88.20 evaluations) and the
     Topstep 50K pool, 5 + 5, last 5 years and since Dec 2019. Measure: net a year.
   - Control: 100 placebos that skip the same number of overnight signals as the short ones, chosen at random.
   - **Adopt** only if better in both halves (evaluation) or both windows (pools), at 0 and 1 tick, and better than 95
     of the 100 placebos. Round 14 found the long / short difference in this same data, so even a pass is in-sample: it
     would go into the indicator only after the new sessions from Dec 2026 on confirm it.
4. **Evaluation timing.** One Lucid 25K slot (40% rule), started at each of the first 60 sessions in turn: start the
   next evaluation at once when the slot frees, or wait for a session whose last 5 sessions' evaluation-trade $ is at or
   below −$206 (round 14's half-A bottom-third cut). Measures: passes per 100 sessions (waiting counts as time used) and
   evaluations bought per pass, each half. **Recommend** only if both improve in both halves (in-sample, as 3).

## Checks before any result

- Test 1: the published Topstep runs are reproduced (net a year at each start) before any variant is run.
- Test 3: the published Lucid 50K and Topstep 50K pools are reproduced; long-only through the engine's own flag equals
  long-only through a session proxy that hides the short signals (a second, separate route); each placebo hides exactly
  as many signals as there are shorts.
- Test 4: the evaluation outcomes used by the slot simulation (round 14's `evals.csv`) equal a fresh run of the
  engine from the same sessions, and the simulation is computed twice (a loop and a separately written version).

## Decision

Only what passes its rule above is recommended, and nothing enters the indicator from this round without new data.
