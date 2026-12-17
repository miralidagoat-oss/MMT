# Round 58, fixed Dec 17 2026 before any result: the funded drive as a simple bracket

## Why

You asked for a simpler funded account. The 09:35 drive in funded accounts is a pyramid: a second contract added at
+0.15 ADR, the stop moved to break-even, then a 0.25 ADR trailing stop, held to 16:00. It needs watching all morning.
The simple version is one bracket order set at entry, as in the evaluation.

## The simple drive

Same entry (09:35, the first 5 minutes' side, |move| >= 0.05 ADR), same contracts and the same 0.35 ADR first stop, no add,
no trailing: a **target of 0.7 ADR** (2R), else out at 16:00. Information only: targets 0.5 and 1.0 ADR.

## Data

The data rebuilt on Dec 17 from your 1-minute NQ and S&P exports (`rebuild_1m.py`; the older CFD and 2017-19 folders did
not survive the move to a new machine). 1 tick a fill, Lucid's commission.

## Step 1 (information): per trade at 1 MNQ

The pyramid against the simple drive, average result in ADR units and Sharpe, in two halves: Nov 2018 - Nov 2022 and
Dec 2022 - Nov 2026.

## Step 2 (decides): your plan

startbig's ladder (205 starts, 36 months, 0.75 tick), the simple drive in every funded account against the pyramid, both on
the rebuilt data. It is adopted only if it passes plan rule 3: more money in at least half the starts, a median difference
of at least $0, broke no more than 0.5 points higher, both halves of the starts at least $0. Either way the cost is
reported, so you can judge whether the simplicity is worth it.

## Checks

The simple drive's exits are walked again bar by bar and agree with engine.bracket_exit on every trade; the plan with the
pyramid on the rebuilt data is the reference both versions share.
