# Round 16 pre-registration: sleeves, chosen separately for evaluations and funded accounts (written before any result)

## Why

The user asked (Dec 8 2026) to keep hunting for an edge as good as the ONR book, "not a single strategy beating ONR"
but "a set of sleeves, exactly like ONR (different strategies for the eval and different for the funded)". The book is
already such a set: the evaluation trades one bracket a day (the overnight trade, else the 09:35 drive) and the funded
accounts trade three legs (overnight, 09:35 pyramid, IB breakout; the ORB leg is optional). Rounds 7 to 15 tested other
strategies one at a time, as an added leg or a single swap. This round searches every combination of a fixed pool of
components, the evaluation's set and the funded set separately, and judges the result where the money is made: in the
prop pools.

Nothing here is blind. Every session of NQ / MNQ Dec 2019 - Nov 2026 has been looked at in rounds 1-15, the book's own
constants were fit on years that overlap all of them, and three of the components below were picked on 2019-22 in
round 7. The halves split and the placebo bands below limit, but do not remove, the selection bias.

## Data and costs

- The user's MNQ file and S&P 500 futures input (README, "Your original MNQ file") when they are in the container; until
  then, `prep_fresh.py`'s rebuild from the full-size NQ and ES 1-minute exports of Nov 30 (492,965 bars, 1,803 sessions,
  the same span). The code is written and checked on the rebuild; every table is reported with the file it came from.
  If the MNQ file arrives, everything is rerun on it unchanged and the decision is taken on it.
- 5-minute bars, drive 0.05 (`ONR_OD_K=0.05`), $1.00 a round turn, every test at 0 and at 1 tick of slippage per fill.
- Halves: A = sessions before Dec 1 2022, B = Dec 1 2022 - Nov 20 2026 (as rounds 12-15).

## The components

As `r7_accounts.py` precomputes them (per contract, engine conventions), plus two new ones written for this round:

| Name | What | Funded leg | Evaluation trigger |
|---|---|---|---|
| on | the book's overnight trade (score, 18:10 -> 09:30) | 0.5 ADR stop, as built | as built (news nights skipped) |
| od / pyr | the 09:35 opening drive (move >= 0.05 ADR) | the pyramid, as built | the drive's bracket, as built |
| ib | the 10:30 IB breakout, drive side only | as built | (none) |
| F1 | round 7's ORB leg (first 5 minutes' direction, 0.05 ADR) | 0.10 ADR stop, 1 ADR target, to 16:00 | identical to od in an evaluation (same entry, the evaluation's own bracket): not a separate trigger |
| F3 | round 7's noise area (21 days x 1.5, 30-minute checks, gap-adjusted, flips) | as round 7 (0.5 ADR risk charged) | the first segment's entry, at the check's close |
| F9s | Mondays long 09:30 -> 16:00 (round 7's F9) with a 0.5 ADR stop (new: F9 had none and broke drawdown floors) | entry at 09:30, stop 0.5 ADR, out at 16:00 | the 09:35 close on a Monday, as round 7's eval trigger |
| B1 | the user's sigma levels (round 11): a 5-minute close beyond the RTH open x exp(+0.67 s) or x exp(-0.67 s m), s = the last 30 sessions' std of log(RTH close / RTH open), m = min(1.25, 1 + 0.5 (mean down / mean up - 1)) when > 1, else 1; closes from 09:35 to 15:00, market entry at the next bar's open, stop at the RTH open, out at the 15:55 bar's open; at most one trade per side and two a day, never two at once | as described; risk charged = entry to the open | the day's first break (entry at the next bar's open) |

Left out, with the reason: F8 (round 7's stretch breakout: withdrawn Nov 30, its result depends on which side a bar that
touched both levels filled first, which 5-minute bars cannot tell); every other round 7 family (failed out of sample);
the round 11-12 volatility ideas and the trend-day breakout (they live in another harness on the 1-minute file; the
trend-day breakout lost money in its first year).

In a funded account the legs are taken in entry order, each only if its risk fits the day's budget and no taken position
is open on the other side (`r7_accounts.Funded7`, unchanged). An evaluation takes the day's first trigger in time (ties:
on, od, F9s, B1, F3) with the book's bracket (`account.eval_bracket`), managed to 16:00; one trade a day, as the book.

## The search

- **Evaluation sets:** every non-empty subset of {on, od, F9s, B1, F3}: 31. The book is {on, od}.
- **Funded sets:** every non-empty subset of {on, pyr, ib, F1, F3, F9s, B1}: 127. The book is {on, pyr, ib}.
- **Account types** (the user's plan's, `plan_search.CFG`): Lucid 25K and 50K with the 40% rule (each funded account
  closed after its 4th payout, $50.30 / $88.20 evaluations), Topstep 50K and 150K (Standard payouts, No Activation Fee
  path).

### Stage E (evaluations, picks only)

An evaluation started on every session of half A, each traded alone to its end (still open at the end of the data:
left out). Measures: pass rate, passes per 100 sessions used (round 12's measure), cost per pass. Per account type the
**pick** is the set with the most passes per 100 sessions at 0 tick among the sets whose pass rate is at least the
book's. Half B is computed and reported, but the pick is made on A alone.

### Stage F (funded accounts, picks only)

A funded account started every 5th session of half A, each traded alone until it ends (done, blown, abandoned) or the
half's last session. Measures: net per account (90% of payouts), share blown, net per 100 sessions open. Per account
type the **pick** is the set with the highest net per account at 0 tick among the sets whose share blown is no higher
than the book's plus 2 points. Half B is reported; the pick is made on A alone.

### Stage P (the decision: the pools)

5 funded + 5 evaluations (`research4.sim_pool`, one new evaluation a session), 12 start dates (offsets 0, 5, ... 55
sessions) at the start of each half, each run to the half's last session. Per account type four variants: the book; the
evaluation pick with the book's funded legs; the book's evaluation with the funded pick; both picks. Eight placebos of
the book (overnight threshold 0.712 / 0.715 / 0.722 / 0.725, funded size reference 340 / 345 / 355 / 360) set the noise
band: the largest move of the mean of the 12 starts away from the book's, per half and measure.

**Adopt** a variant for an account type only if, in both halves:
- its net a year (mean of the 12 starts) is above the book's by more than the band at 0 tick, and above the book's at
  1 tick;
- its worst 12 months are not below the book's by more than the band at 0 tick.

Also reported, not judged: worst full year, deepest drop, longest wait for a payout, the lowest cash point (cash needed),
evaluations bought, passes, funded accounts, blown accounts.

If a variant is adopted, the user's plan (`friend_ladder8.py`) is rerun with it, descriptively.

## Checks (asserted before any result is written)

1. With the book's legs alone the sleeve accounts give the published account classes' events exactly, in every account
   type (`r7_accounts.check_parity`'s test, extended to the four types and to the multi-trigger evaluation).
2. F9s and B1 per contract are recomputed by a separately written loop over the engine's own session bars
   (`engine.Sessions`, not research7's arrays) and agree on every session to $0.01.
3. Every stage E evaluation outcome (pass / fail and the session it ended) is recomputed from its daily $ by the firm's
   rules written out separately.
4. Every stage P net a year is recomputed from the pool's events by cash code written apart from
   `topstep_sim.cash_flows` / `summarise_run` (calendar dates, Topstep's monthly price on the first session on or after
   every 30 days while a Combine is open, Lucid's flat price, 90% of payouts) and agrees within $1.

## What this cannot show

A pass here is in-sample on years already searched many times. It would be paper-traded on new sessions before it goes
into the indicator, as round 15 did for the 50K longs-only result.
