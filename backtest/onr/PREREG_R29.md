# Round 29, pre-registered: the evaluation on MES, and MNQ or MES (Dec 11 2026)

Part of the "do not stop" series. Same evaluation (LucidFlex 25K, 40% rule, $50.30), same rules, another market:
Lucid's evaluations can trade MES (micro S&P 500, $5 a point) as well as MNQ. Written before any result.

## Why this

Your evaluation trades NQ with an overnight signal computed from the S&P 500, so the S&P itself is the natural second
market; and on about 21% of sessions your evaluation trades nothing (no overnight signal, no 0.05 ADR drive), where
MES's own drive may fire. No extra cost, no account change.

## Candidates (fixed now)

Today's bracket in $ (stop cap $600, target cap $500), contracts by the evaluation's formula with each market's point
value ($2 MNQ, $5 MES), 0.75 tick a fill, $1.00 commission per micro, one trade a session:
- **M1, MES as now:** the evaluation's logic on MES (the overnight score as now, the drive on MES's first five minutes
  >= 0.05 of MES's ADR).
- **M2, MNQ as now, else the MES drive** on sessions where MNQ has no trade.
- **M3, MES as now, else the MNQ drive.**

Data: MNQ as before; MES = S&P 500 futures 5-minute (Dec 2019 - Nov 2026), the overnight score from the same long S&P
input as your MNQ runs; untouched years: NQ futures with the S&P 500 CFD (1-minute, cut to 5-minute bars) as MES,
Jan 12 2017 - Jun 28 2019.

## Rules (as round 25), against MNQ as now

Score = (throughput / baseline's) x (pass rate / baseline's). Half A: pass rate >= baseline - 0.5, throughput >=
baseline's, score >= 1.05; the pick is the highest score. Half B and the NQ years: the same, throughput >= 95%. Then
your plan (`startbig.py`'s ladder) with the pick on every Lucid evaluation: more in at least half of the starts,
median start-by-start difference >= $0, broke <= as now + 0.5.

## Checks

MNQ as now through the mixed-market class reproduces `account.run_eval` on every start; the pick's half-B trades are
recomputed on the raw bars of each market and its results re-derived with Lucid's rules written out separately.
