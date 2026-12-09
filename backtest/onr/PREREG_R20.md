# Round 20: skip the day trades on Fed decision days (pre-registration, Dec 9 2026)

Written and committed before any result below is computed. The one look already taken is listed under *Why*.

## Why

On Dec 9 2026, an FOMC statement day (statement 14:00 ET, press conference 14:30), your Lucid 25K evaluation took a
full loss. After that loss I looked at the backtest. This was a description, not a test. It used `corr_scan.py`'s trade
lists on your MNQ file, Dec 2019 - Nov 2026, which has 55 FOMC statement days:

- The evaluation's 09:35 drive, at a fresh Lucid 25K bracket, took 32 trades on FOMC days. 12 won, for -$5,927 in
  total (-$185 a trade). On other days it took 936 trades: 58% won, +$48.8 a trade. Half A: 14 trades, -$138.9 a
  trade. Half B: 18 trades, -$221.2 a trade.
- The funded day legs at 1 MNQ:
  - the 09:35 pyramid: 40 trades, -$1,145, 18% winners (other days: +$26.8 a trade, 29%);
  - the IB: 31 trades, -$2,144, 23% winners (other days: +$22.9 a trade, 46%).
- The overnight trades into FOMC days are out at 09:30, before the statement. They made money: the evaluation's 10
  trades +$2,236, the funded 11 trades +$1,812 at 1 MNQ.

Round 13 (`PREREG_R13.md`) had "FOMC day" on its list. It was tested only for the pyramid, because the other sets had
too few trades, and it did not hold up there (one-sided p 0.22 in half B).

These numbers were seen before this file was written, so your MNQ file cannot confirm the rule. The decision rests on
the NQ futures years no decision has used, and on the accounts.

## The rule ("Fed skip")

On an FOMC statement day, meaning the last day of a scheduled FOMC meeting with the statement at 14:00 ET:

- **Evaluations:** no 09:35 drive trade. The overnight trade that ends at 09:30 that morning is unchanged. No other
  trade is taken instead.
- **Funded accounts:** no 09:35 pyramid, no IB breakout, and no ORB leg where it is on. The overnight trade that ends
  at 09:30 that morning is unchanged.
- **Unchanged:** the overnight trade entered at 18:10 on the FOMC day (it belongs to the next session), sizes, the
  day's budget, payouts and every account rule.

The dates come from two files:
- `fomc_dates.txt`: 2019-2026, read Nov 27 2026.
- `fomc_dates_2017_2018.txt`: the Fed's `fomchistorical2017.htm` and `fomchistorical2018.htm`, read Dec 9 2026.

Unscheduled meetings are not on either list, since they can't be known in advance.

## Data

- **Your MNQ file**, with the S&P 500 futures input, drive 0.05, $1.00 a round turn:
  - half A: Dec 20 2019 - Nov 30 2022;
  - half B: Dec 1 2022 - Nov 20 2026.
  - These years were seen (above).
- **Your NQ futures export**, Jan 3 2017 - Jun 28 2019 (`prep_nq1m.py`; the S&P input there is the S&P 500 CFD, as
  `nq1719.py` runs it). It has 20 FOMC statement days. No decision has used these years, and nothing about FOMC days
  in them was looked at before this file.

## Measures

1. **Trades on FOMC days**, and what the skip changes (minus their net):
   - the evaluation's 09:35 drive at a fresh Lucid 25K bracket (`mae_test.eval_series`'s trade, the one
     `corr_scan.py` scanned);
   - the funded day legs at 1 MNQ: the 09:35 pyramid, the IB and the ORB leg (`r7_accounts.precompute`'s legs, as
     `nq1719.py` and `be_test.py` read them).
   - These are reported on the MNQ file by half and on Jan 2017 - Jun 2019. Each comes with trades, winners, net and
     a permutation p: 10,000 draws of the same number of that leg's other-day trades in the same window, and the share
     whose net is at or below the FOMC days'.
   - Also reported: where each FOMC-day evaluation trade ended (stop, target or 16:00) and whether its exit bar started
     before 14:00 or at or after 14:00.
2. **Evaluations:** a Lucid 25K evaluation (40% rule; your account), a Lucid 50K evaluation (40% rule) and a Topstep
   50K Combine. Each is started on every session and traded alone to its pass or fail, with and without the skip.
   Measured: the pass rate in half A and half B on the MNQ file. The pass rate over Jan 2017 - Jun 2019 is reported.
3. **Reported, not decided on:**
   - one 50K funded account on every session (`monthly_report.py`'s book: 3 legs, and with the ORB leg), by half;
   - Topstep 50K's 5 XFAs + 5 Combines from Dec 20 2019, total net;
   - `nq1719.py`'s Jan 2017 - Jun 2019 pools (5 funded + 5 evaluations, 12 starts): Topstep 50K with and without the
     ORB leg, Lucid 50K add-on, Lucid 50K 40%, Lucid 25K 40%. Net a year and the worst full year;
   - the plan with the skip in the evaluations alone and in the funded accounts alone.
4. **The plan with the indicator's defaults** (`plan_orb.py`'s "Lucid 50K 40% + ORB on Auto": 205 starts, 36 months,
   30% tax), as built and with the skip in every evaluation and funded account. Measured: the 3-year after-tax median,
   the weak tenth, the broke share and the 52 held-out starts' median.

## Decision

The Fed skip is recommended only if all three hold. It would then become an indicator switch, on by default.

1. **Untouched years:** in Jan 2017 - Jun 2019, the evaluation's 09:35 drive trades on FOMC days lost money in total.
   So did the funded day legs (pyramid + IB + ORB at 1 MNQ, summed).
2. **Evaluations (MNQ file):** with the skip, the pass rate is not lower in half A or in half B for any of the three
   evaluations.
3. **The plan (MNQ file):** with the skip, the 3-year after-tax median is not lower in all 205 starts or in the 52
   held-out starts, and the broke share is not higher.

Otherwise the answer is no, and the indicator stays as it is. Every result is reported either way.

Even if all three hold, the evidence is thin. Test 1 rests on about 20 days, and tests 2 and 3 run on the years that
suggested the rule. The write-up will say so.

## Checks before any result

- **The skip off:**
  - the evaluation trades equal `mae_test.eval_series`'s on every session;
  - the Topstep 50K Combines started on every session give 664 passes of 1,786 (`monthly_report.py`);
  - the Topstep 5+5 run ends at $601,365.02 (`results_topstep_k05/runs.json`);
  - the plan equals `results_plan_orb/runs_slip0.csv` start by start;
  - the 2017 - Jun 2019 pools equal `results_nq1719/pools.csv`.
- **The skip on:**
  - no evaluation takes a 09:35 trade on an FOMC day;
  - no funded account's legs hold a pyramid, IB or ORB trade on an FOMC day;
  - every other session's trades are unchanged.
- **The FOMC lists:** 55 statement days fall in the MNQ file's sessions (as `corr_scan.py` counts) and 20 in
  Jan 2017 - Jun 2019. Each is a weekday with a regular session in the data.
- **A second calculation:** the skip's change to the trade-level net is recomputed separately, in plain Python from
  the bars' trade lists. It must equal minus the FOMC-day net.

## Note (Dec 9 2026, added during the run; no decision rule changes)

The first 2017 - Jun 2019 pools run stopped on its parity check. `results_nq1719/pools.csv` was made on Nov 29 2026,
when the drive's setting was 0.10 ADR. It moved to 0.05 on Dec 1 (commit 6420cdb).

So the parity check now runs at `ONR_OD_K=0.10`, the setting that file was made with. The comparison itself (as built
against the Fed skip) runs at 0.05, like everything else in this round.

This note was written after the trade-level, evaluation and plan results were seen. It concerns a check of the code,
not the decision, which stays as written above.
