# Round 50, fixed Dec 14 2026 before any result: N1 with more sleeves, and N1's band tuned

## Why

You asked whether N1 can be improved by giving the evaluation more sleeves. Your point: the book works because it has
several, and the evaluation takes only one trade a day:
- the overnight trade;
- otherwise the 09:35 drive;
- with N1, otherwise the noise area.

What earlier rounds did:
- **Round 39** tried six sleeves one at a time as that third choice: A09, PDL, late-day momentum, the 60-minute ORB,
  the overnight-level failed breakout and the Williams breakout. None held up in all four periods.
- **Round 36:** N1 passed 2019-22 and 2022-26, then failed on 2017-19 and on the CFD 2011-16 years (round 37).

Stacking sleeves on top of N1, and tuning N1's own noise band, are untested.

## Candidates

All are your Lucid 25K Flex evaluation with the 40% rule and the forward test's settings.

**On a quiet session** (no overnight trade, no drive, not a half day), the evaluation takes the sleeve whose entry
comes first:
- an entry at a bar's open counts before a stop entry inside the same bar;
- a remaining tie goes to the fixed order: noise area, A09, PDL, late-day momentum, 60-minute ORB, overnight-level
  failed breakout, Williams breakout.

Each sleeve keeps its own entry and time exit as rounds 36 and 39 built them, with the evaluation's bracket. Still one
trade a session.

| Candidate | Sleeves on a quiet session |
|---|---|
| N1 (reference, judged before) | noise area, band × 1.5 |
| N1 + A09 | noise area, A09 |
| N1 + PDL | noise area, PDL |
| N1 + late-day momentum | noise area, late-day momentum |
| N1 + 60-minute ORB | noise area, 60-minute ORB |
| N1 + overnight-level failed breakout | noise area, overnight-level failed breakout |
| N1 + Williams breakout | noise area, Williams breakout |
| N1 + all six | noise area and all six |
| N1, band × 1.0 / × 1.25 / × 2.0 | noise area with the band at that multiple (× 1.5 as built) |

## Rules (as rounds 36 and 39)

Score = (throughput / as-now's) × (pass rate / as-now's).

- **Rule 1, half A (Dec 20 2019 – Nov 30 2022):**
  - pass rate ≥ as-now's − 0.5 points;
  - throughput ≥ as-now's;
  - score ≥ 1.05.

  The pick is the highest score among the new candidates; N1 itself is not eligible again.
- **Rule 2, confirmation.** The pick must pass all three periods:
  - half B (Dec 1 2022 – Nov 20 2026), NQ 2017-19 and CFD 2011-16;
  - the same tests as rule 1, except throughput only has to be ≥ 95% of as-now's.
- **Your plan.** A confirmed pick goes into every Lucid evaluation of your plan and must pass plan rule 3:
  - more money in at least half of the 205 starts;
  - a median start-by-start difference of at least $0;
  - broke no more than 0.5 points higher;
  - both halves of the starts at least $0.

  A raw-bar check of its trades follows.
- **Dry stretches** (round 49's measure) are reported for every candidate. They are information only.

## Checks

- As now through the new class equals `account.run_eval` on every start of all four periods.
- N1 and the single sleeves reproduce rounds 36, 37 and 39's started and passed counts.
- The earliest-entry choice, written again in plain Python, picks the same sleeve on every quiet session.
