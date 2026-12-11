# Round 25, pre-registered: tight brackets with more contracts in the evaluation (Dec 11 2026)

Part of the "do not stop until something works" series (round 24 onwards). Written and committed before any result.

## Why this

Round 24: the ORB's geometry (stop 0.10 ADR, target at the daily cap) in the drive's direction passed far more Lucid
25K evaluations than today's bracket in every period (65-78% against 40-44%), but 6-9x more slowly, because at 1 MNQ
its losses barely dent the cushion. Today's bracket is always 1-2 MNQ (contracts follow the range by formula), so no
earlier round could test a tight stop with more contracts, which risks as much per trade as today but keeps the tight
stop's edge. That is this round.

## Candidates (fixed now), on Lucid 25K, Lucid 50K and Topstep 50K (each with its own rules, as the plan uses them)

The "tight drive" trade: at 09:35, the drive's direction when the first five minutes moved at least 0.05 ADR (not half
days); n MNQ; stop s x ADR; target = the evaluation's daily cap split over the n contracts (cap / (n x $2) points), at
most 1 ADR, and cut to what is still needed plus $15 x m; n cut to what fits inside the cushion less $5 x m (and the
daily loss limit); none if not even 1 fits. Grid: s in {0.08, 0.10, 0.15, 0.20, 0.30}; n (at 25K, scaled by the max
loss / $1,000 elsewhere) in {1, 2, 3, 4}; with or without the overnight trade first (as now). 40 per type, 120 in all.

## Rules (changed from rounds 21-24: faster at the same pass rate now counts)

Measures as before (pass rate; throughput = passes per 100 sessions of one slot, 20 chains; sessions; share over in 5).
Score = (throughput / as-now's) x (pass rate / as-now's).
1. **Selection on half A (Dec 20 2019 - Nov 30 2022), per type:** a candidate qualifies if its pass rate is at least
   as-now's - 0.5 points, its throughput at least as-now's, and its score at least 1.05. The pick is the highest score.
2. **Confirmation:** in half B (Dec 1 2022 - Nov 20 2026) and on the NQ years (Jan 12 2017 - Jun 28 2019) the pick
   again has a pass rate at least as-now's - 0.5, throughput at least 95% of as-now's, and a score at least 1.05.
3. **Your plan:** `startbig.py`'s ladder (205 starts, 36 months, 0.75 tick) with every confirmed pick on its type:
   more than as-now in at least half of the starts, a median start-by-start difference of $0 or more, broke no more
   than 0.5 points above.
4. Only if 1-3 hold does anything change.

## Checks

As-now reproduces `account.run_eval` per type on every start; every confirmed pick's half-B trades recomputed on the raw
bars and its results re-derived with the type's rules written out separately; the plan as now reproduces `startbig.py`.
