# Round 37, pre-registered: N1 on years it has never seen (Dec 12 2026)

Written and committed before any result on these years. Round 36's N1 (the overnight trade, else the 09:35 drive,
else the session's first noise-area entry) passed the evaluation race on 2019-22 and 2022-26 and failed on the NQ
years 2017-19 (38.1% / 5.83 against 40.1% / 6.26). Its plan run (information only) made $260,344 typical against
$238,845. One more untouched stretch exists: the Nasdaq-100 CFD (HistData, the file the project started on), Jan 3
2011 - Dec 30 2016, made into 5-minute bars. Round 7 picked the noise-area setting on 2019-22, so these years are new
to it; the book's own settings were partly designed on them in rounds 1-6, which affects both arms the same way.

## Test (fixed now)

- Data: `NSXUSD.npz` 1-minute bars to Dec 31 2016 made into 5-minute bars (no volume; the noise area does not use
  it); the S&P CFD as the overnight score's input, as in rounds 1-6. Evaluations start on every session from Jan 3
  2011 (after the 14-session range warm-up); the race, bracket, costs and rules exactly as rounds 35-36.
- N1 holds on 2011-16 if: pass rate >= as now - 0.5, throughput >= 95% of as now's, score >= 1.05.
- Pooled untouched years (2011-16 CFD and 2017-19 NQ): pass rate = all passes / all finished evaluations, throughput
  = all slot passes / all slot sessions, each for N1 and as now; the same three conditions.

## Decision (fixed now)

- If N1 holds on 2011-16 and on the pooled untouched years: N1 is recommended as the evaluation's third choice (an
  indicator change, proposed to you before it is made), and the forward test still runs.
- Otherwise N1 stays a lead for the forward test only.

## Information only

The noise-area trades on otherwise idle sessions in each period (A, B, NQ, CFD) with a fixed $600 / $500 bracket at 1
MNQ: count, share won, average dollars; the 09:35 drive's trades the same way for comparison.

## Checks

As now through the class equals `account.run_eval` on every 2011-16 start; the noise area's first entries written
separately agree on every 2011-16 session; the 5-minute bars rebuilt from the 1-minute file by separately written code.
