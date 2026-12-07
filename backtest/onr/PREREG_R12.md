# Round 12 pre-registration: MAE stops (written Dec 7 2026, before any result below)

## Why

The user asked (Dec 7 2026): "what is the mae? can we use the mae to limit our losses". MAE, the maximum adverse
excursion (Sweeney, *Campaign Trading*, 1996), is the furthest a trade moves against its entry before it closes. The
usual way to use it: look at how far the winners went against you. If nearly all winners stay within some distance, a
stop just beyond it cuts the losers short and keeps most of the winners. This round measures the MAE of every trade the
indicator takes and tests that stop.

## Data

- The same files as rounds 10 and 11: the user's MNQ file (`NQFUT_V.npz`, with `NQFUT.npz`) and the S&P 500 futures
  input (`SPXUSD.npz`), 5-minute bars, sessions to Nov 20 2026. Drive 0.05 (`ONR_OD_K=0.05`), $1.00 a round turn.
- **Halves:** A (tuning) is every session before Dec 1 2022; B (held out) is Dec 1 2022 – Nov 20 2026. Every percentile
  below comes from half A alone.
- **Already seen:**
  - On Dec 5 2026 (all sessions to Dec 3 2026), the 25K evaluation's drive stop was capped at $500 / $400 / $300 / $200,
    with the same contracts and target. The pass rate went from 42.0% to 46.3% at $300, but passes per 100 sessions of
    an evaluation slot fell from 5.6 to 4.6. So the evaluation's drive part is not blind.
  - Earlier rounds rejected a smaller evaluation risk (round 3, C: stop and target × 0.75) and break-even stops
    (round 10). Wider overnight stops (0.75 / 1.0 ADR) were not adopted.
  - No MAE was computed before this file.

## MAE, as measured

- A trade's MAE is the largest distance price went against the entry, from the entry to the exit. It is in points,
  from the 5-minute bars: lows for a long, highs for a short. It includes the exit bar, and for a stop-order entry (the
  IB) its fill bar, as the engine's stop rule does. MFE is the same in the trade's favour.
- Both are also given in ADR (the indicator's 14-session RTH range).
- A winner is a trade with net $ > 0 as built, commission included.

## Trades

1. **The evaluation trade:** a fresh Lucid 25K evaluation's bracket (40% rule).
   - It is the 18:10 overnight trade on its score side (not on news nights), else the 09:35 drive (not on half days).
   - Stop $600 with commission, target $500, contracts from the bracket's own sizing.
2. **The funded legs at 1 MNQ,** as the plan's funded accounts take them (round 10's legs):
   - overnight: stop 0.5 ADR, out at 09:30;
   - pyramid: stop 0.35 ADR, add at +0.15 with the stop to break-even, trail 0.25;
   - IB: stop 0.25 ADR, target 0.5 ADR, on the drive's side on drive days.

## The rule

- For each leg (evaluation overnight, evaluation drive, funded overnight, pyramid, IB), q90 is the 90th percentile of
  MAE / ADR among half A's winners.
- **The MAE stop:** stop distance = min(the stop as built, q90 × ADR). Contracts, target, entry, exit time, the
  pyramid's add and trail and everything else stay as built. An evaluation's contracts are sized as built, from the
  $600 stop.
- Reported, deciding nothing: q80 and q95; at q90, the evaluation's overnight and drive changed one at a time.

## Measures, in half A and half B

- **Evaluations:**
  1. the evaluation trade's net $ over every session;
  2. a Lucid 25K evaluation (40% rule) started on every session, traded alone to its pass or fail. Measured: passes
     per 100 sessions of one evaluation slot, the pass rate, and sessions to a pass (median). An evaluation still open
     at the end of the data counts its sessions, not a pass. Lucid 50K is reported the same way.
- **Funded:** each leg's net $ at 1 MNQ.
- Each at no slippage (main), and with 1 tick on every market and stop fill.

## Decision

- **Evaluations:** they get the MAE stop only if passes per 100 slot-sessions and the evaluation trade's net $ both
  rise in half A and in half B, at no slippage and at 1 tick.
- **Funded legs:** a leg's MAE stop goes on to an account test only if the leg's net $ rises in both halves at no
  slippage and at 1 tick. That account test would be written down first.
- Otherwise the indicator keeps its stops. Every result is reported either way.

## Checks before any result

- MAE and every exit are computed a second way, by a separately written bar-by-bar loop over the raw 5-minute bars
  found by their timestamps. Both ways agree on every trade.
- With the MAE stop off, the patched evaluation exits equal `engine.bracket_exit` on every call, and every evaluation's
  result equals the unpatched engine's. The funded legs equal `r7_accounts.precompute`'s on every session.
- At every q, the funded legs equal the engine's own functions run with that stop.
- Every evaluation is re-derived with Lucid's rules written out separately, and agrees.
