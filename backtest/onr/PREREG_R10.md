# Round 10 pre-registration: moving the stop to break-even (written Dec 3 2026, before any result below)

## Why

The user asked: "check to see if going break even at a point works". That is: once a trade is a set distance in
profit, move its stop to the entry price, so the trade can no longer lose more than the commission. This round tests that
rule on every trade the indicator takes, on the user's original MNQ file (NQFUT.npz / NQFUT_V.npz with the S&P 500
futures input SPXUSD.npz). It uses drive 0.05 (ONR_OD_K=0.05), $1.00 a round turn and no slippage, from Dec 20 2019
(the first session the indicator can trade) to Nov 20 2026.

## The rule

- **The move:** a trade's R is its initial stop distance. When a bar's high (long) or low (short) reaches the entry
  plus t x R in the trade's favour, the stop moves to the entry price. Stopped there, the trade loses only its
  commission.
- **Triggers:** t = 0.5, 1, 1.5, 2 and 3. The same t is used on every leg, as one trading rule. A trigger at or past a
  trade's target never fires, so the trade is unchanged.
- **The legs as built:**
  - **Overnight:** R = 0.5 ADR, no target, out at 09:30.
  - **IB:** R = 0.25 ADR, target 0.5 ADR (2R).
  - **ORB (F1):** R = 0.10 ADR, target 1 ADR (10R).
  - **Evaluations and Combines:** one bracket trade a day (overnight or the 09:35 drive). R is the bracket's stop
    distance (`account.eval_bracket`), and the target is as built.
  - **Pyramid:** it already moves its stop to break-even at its add (+0.15 ADR, about 0.43R) and trails 0.25 ADR
    behind the best price. It keeps that rule in every version above. Reported separately: the pyramid without its
    break-even lock (the trail alone, which reaches the entry at +0.25 ADR).
- **Inside a bar:** 5-minute bars do not show what came first inside a bar, so there are two versions.
  - **Main, "next bar":** the break-even stop works from the bar after the one that reached the trigger. If that bar
    opens past the entry, the stop fills at its open. This is how the engine already handles the pyramid's lock.
  - **Check, "same bar":** the break-even stop also works in the bar that reached the trigger. If that bar also traded
    back to the entry, the trade is out at the entry in that bar, as if the high came first.
  - **In both versions:**
    - the original stop is checked before the target and before the trigger, as built;
    - the IB's stop-entry fill bar keeps its own rule (a stop inside the fill bar counts; the target and the trigger
      count only from the next bar).
- **Unchanged:** contract sizes, the day's budget (each leg still charged its full initial risk), payouts and every
  account rule.

## Measures

1. **Each leg at 1 MNQ a trade:** net $, trades, winners and the trades the move changed. Reported by year and for:
   - half A: Dec 20 2019 – Nov 30 2022;
   - half B: Dec 1 2022 – Nov 20 2026 (the plan's held-out split).
2. **Evaluations:** a Topstep 50K Combine and a Lucid 50K evaluation (40% rule), each started on every session and
   traded alone to its pass or fail. Measured: the pass rate in half A and half B.
3. **Reported, not decided on:**
   - one 50K funded account on every session (`monthly_report.py`'s book, 3 legs and with the ORB leg);
   - Topstep 50K's 5 XFAs + 5 Combines from Dec 20 2019 (`monthly_report.py`'s run, total net);
   - each leg with 1 tick of slippage on every fill.
4. **The plan with the indicator's defaults** (`plan_orb.py`'s "Lucid 50K 40% + ORB on Auto": 205 starts, 36 months
   each, 30% tax). Measured: the 3-year after-tax median, the weak tenth, the broke share and the 52 held-out starts'
   median.
   - It is run at each t with break-even on every funded leg and every evaluation trade.
   - It is run in both bar versions.

## Decision

Break-even at trigger t is recommended only if all three hold:

1. Summed over the overnight, IB and ORB legs at 1 MNQ, the net rises in half A and in half B, in both bar versions.
2. The Topstep 50K Combine and the Lucid 50K evaluation pass rates both rise in half A and in half B, in both bar
   versions.
3. In the plan, the 3-year after-tax median rises in all 205 starts and in the 52 held-out starts, and the broke share
   does not rise, in both bar versions.

If 1 or 2 holds only for some legs or one account type, the plan is also run with break-even on those alone, and rule
3 decides. The pyramid's lock is kept unless removing it passes 1 and 3. If no version passes, the answer is no: keep
the indicator's stops as they are. Every result is reported either way.

## Checks before any result

- **Break-even off, legs:** the new leg code reproduces the published per-contract legs (`r7_accounts.precompute`) on
  every session.
- **Break-even off, accounts:**
  - the Topstep 5+5 run ends at $601,365.02 (`results_topstep_k05/runs.json`);
  - the Combines started on every session reproduce `monthly_report.py`'s counts;
  - the plan reproduces `plan_orb.py`'s "Lucid 50K 40% + ORB on Auto" start by start.
- **Break-even on:** a second implementation, written separately on the raw 5-minute bars found by their timestamps,
  agrees with the main one on every session, trigger and bar version.
