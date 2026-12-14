# Round 56, fixed Dec 14 2026 before any result: ONR's trades by signal strength

## Why

You asked for better ONR trades. Earlier rounds already tried, on ONR's own legs:
- stops, break-even and trailing exits, and time stops;
- entry timing and pullback entries;
- volatility filters;
- the overnight cutoff;
- sizing by account state.

None asked whether each leg's edge grows with the strength of its own signal. If it does, the weakest signals can be
skipped or the strongest sized up, improving the trades themselves.

## The legs and their strength

ONR's three funded legs at 1 MNQ, as round 44's book legs (Lucid's commission and a tick a fill), results in ADR units
per trade:
- **Overnight trade** (on its score side, |score| ≥ 0.7187). Strength = |score| at 18:10.
- **09:35 drive with its pyramid** (|first 5 minutes| ≥ 0.05 ADR). Strength = |first 5 minutes' move| / ADR.
- **IB breakout** (on the drive's side). Strength = narrowness, where a smaller IB range / ADR counts as stronger
  (Crabel's narrow range).

## Periods

The Nasdaq CFD 2011-16, NQ futures 2017-19, and your MNQ file in two halves: A (Dec 2019 – Nov 2022) and B (Dec 2022 –
Nov 2026), from `data_es`.

## Step 1: does strength matter? (per leg)

- In each period, the leg's trades are split into thirds by strength, using that period's own cut points.
- **Strength matters** for a leg if both hold:
  - the strong third's mean result per trade beats the weak third's in all four periods;
  - a pooled Welch t-test of strong against weak, over all four periods' trades, gives t ≥ 2.0.

## Step 2 (only for a leg that passes): your plan

The cut points are fixed from the trades before 2019 (CFD 2011-16 and NQ 2017-19 together), so nothing is taken from
the years the plan is judged on. Two versions of the leg run in every funded account of your plan (startbig's ladder,
205 starts):
- **V1:** skip the weak third.
- **V2:** size the weak third at 0.5×, the middle at 1× and the strong at 1.5×. Contracts are rounded, at least 1, and
  within the account's limits.

Each version must pass plan rule 3 against the plan as now:
- more money in at least half of the 205 starts;
- a median start-by-start difference of at least $0;
- broke no more than 0.5 points higher;
- both halves of the starts at least $0.

The adopted version is the one that passes with the higher typical result. If both legs pass step 1, they are combined
only if each passes alone.

## Checks

- The legs equal the published legs (`r7_accounts`' precompute) on every session.
- The strength values are computed again in plain Python on 50 random trades per leg and period.
- The plan as now equals startbig's ladder.
