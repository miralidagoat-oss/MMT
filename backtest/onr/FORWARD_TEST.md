# Forward test, fixed Dec 12 2026: two leads on sessions no test has seen

The research data ends on Nov 20 2026. Every session after it is new. Two leads from rounds 31 and 33 failed their
pre-registered rules but did well somewhere; the only clean test left is to follow them, unchanged, on new sessions.

## What is followed (exactly as in the rounds; nothing is tuned from here on)

- **Baseline:** your Lucid 25K Flex evaluation as now (`account.run_eval`, 0.75 tick, $1.00 commission).
- **Lead 1, failed-drive reversal** (round 33, S1): the evaluation as now, except that when the 09:35 drive's stop is
  hit on a bar starting before 12:00 the position is reversed at the stop's fill with a new bracket from the cushion
  left, held to 16:00 (`r33_simple.SimpleEval`).
- **Lead 2, buy after a drawdown** (round 31, T1): evaluations as now, started only on sessions when the evaluation
  trade series (each session's trade at a fresh bracket) is $600 or more under its last high (`r31_timing.allowed`).

## What is reported (`forward_track.py`, run on each data update)

For evaluations started on new sessions (Nov 23 2026 onward): started, passed, failed, still open, pass rate of the
finished ones; for lead 1, the day-by-day difference of its first-day trade against the baseline's; for lead 2, which
new sessions qualified. Each run appends to `results_mnq_dec2/results_forward/forward_log.txt`.

## When it is judged (fixed now)

After 120 new sessions (about June 2027) with at least 60 finished evaluations per arm:
- a lead **earns a full test** only if its finished pass rate is at least 5 points above the baseline's on the new
  sessions (lead 1 also with day-by-day results at least as good in total);
- a lead that earns it then goes through your plan exactly as in its round. Before that, nothing changes, and no
  setting of either lead is touched.

## Data each run needs

The data folder needs your NQ bars and the S&P input through the latest session: NQ from your 1-minute export
(`append_1m.py append`), the S&P input from Yahoo's ES bars (`append_yahoo.py`), as for `data_dec10u`.

## Amendment, Dec 12 2026 (rounds 36-37), written before any new-session result of it was looked at

- **Lead 3, N1** (round 36): the evaluation as now, plus on sessions with no overnight trade and no drive (not half
  days) the session's first noise-area entry with the same bracket, held to 16:00 (`r36_r7legs.R36Eval`, mode N1).
  It passed the race on 2019-22 and 2022-26 and failed on 2017-19 and on the 2011-16 CFD years (round 37); its gain is
  mostly speed, so it is judged on speed as the race is.
- **Judged** at the same time as the others (120 new sessions, at least 60 finished evaluations per arm): it earns a
  full test only if its passes per 100 sessions of finished evaluations are at least 1.05 times the baseline's and its
  finished pass rate is no more than 0.5 points below the baseline's.

