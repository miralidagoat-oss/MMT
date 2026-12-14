# Round 57, fixed Dec 14 2026 before any result: no 09:35 drive in a pullback

## Why

Dec 14 (`r47_why2.py`, your MNQ file, Dec 2019 to Nov 20 2026): when the S&P was 5% or more below its recent high, the
evaluation's 09:35 drive averaged about $0 a trade (−$8 at 5-10% below, −$4 at 10% or more), against +$52 to +$61 in
smaller dips. The averages carry errors of ±$50 and more.

That idea came from the MNQ file, so the MNQ file cannot confirm it. It is tested on the years it has not seen: the
Nasdaq-100 CFD 2011-16 (round 37's 5-minute data) and NQ futures 2017-19. Your plan runs on the MNQ file, so the plan
step is a money check, not independent evidence.

## The rule

- A session is a **pullback** when the S&P's last day-session close before it is at least 5% below the highest such
  close of the 60 sessions up to it (day sessions of any length, as in `r47_why2.py`).
- On a pullback session the 09:35 drive is not traded. The overnight trade and everything else are unchanged.

## Arm E: the evaluations

- **Step 1, the race:** your Lucid 25K Flex evaluation (0.75 tick a fill), started on every session, scored as in rounds
  36-37.
  - Score = (throughput / as now's) × (pass rate / as now's).
  - It passes on **both** CFD 2011-16 and NQ 2017-19 if the pass rate is at least as now's − 0.5 points, the throughput
    at least 95% of as now's, and the score at least 1.05.
- **Information only:** the race on the MNQ file's halves A and B.

## Arm F: the funded accounts

- **The leg:** the 09:35 drive with its pyramid, per trade at 1 MNQ (round 44's legs, ADR units).
- **Step 1:** it passes only if all three hold:
  - on both CFD 2011-16 and NQ 2017-19, the pullback drives average less than the other drives;
  - pooled, the pullback drives average below 0;
  - the pooled Welch t of the other drives minus the pullback drives is at least 2.0.

## Step 2 (each arm that passes step 1): your plan

- **Where the rule applies:**
  - Arm E: every evaluation in your plan (startbig's ladder, 205 starts, 36 months).
  - Arm F: every funded account.
- **Plan rule 3 against the plan as now:**
  - more money in at least half the starts;
  - a median difference of at least $0;
  - broke no more than 0.5 points higher;
  - both halves of the starts at least $0.
- If both arms pass alone, they are also run together and must pass together.

## Checks

- The race's as now reproduces round 37's figures:
  - CFD 39.68% / 4.969;
  - NQ 40.13% / 6.255;
  - halves A and B 40.94% / 6.439 and 43.61% / 6.690.
- The pullback flags are computed again in plain Python from the raw S&P bars on 50 random sessions per period.
- On every pullback session with a drive and no overnight trade, a fresh evaluation with the rule takes no trade, and
  one without it does.
- The plan as now, and the new account classes with the rule off, equal startbig's ladder in every column.
