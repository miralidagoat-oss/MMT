# Round 14 pre-registration: correlations between everything in the book (written Dec 7 2026, before any result below)

## Why

The user asked (Dec 7 2026), after round 13: "no dude i mean between ANYTHING whether its plan sizes trade length dry
stretch length trade money amount endings times literally everything". Round 13 correlated things known before a trade
with its $. This round correlates every measure of the book with every other: sizes, trade lengths, dry-stretch
lengths, $, how trades and evaluations end, and times. With thousands of pairs, many pass by chance and many are true
by construction, so this file fixes the tables, the measures, the test and how pairs are sorted before any is computed.

## Data

The same as round 13: the user's MNQ file (`NQFUT.npz`, `NQFUT_V.npz`) and the S&P 500 futures input (`SPXUSD.npz`),
5-minute bars, sessions Dec 20 2019 – Nov 20 2026, drive 0.05, $1.00 a round turn, no slippage; VXN daily closes from
Cboe (not committed). Halves: A is before Dec 1 2022, B is Dec 1 2022 – Nov 20 2026, by the trade's session, the
evaluation's first session or the stretch's first session.

## Tables (one row per ...)

1–5. **Trades**, round 13's five sets: the evaluation trade overnight and on the drive (a fresh Lucid 25K bracket
every session), and the funded overnight, pyramid (1 + 1 MNQ) and IB legs at 1 MNQ.
6–7. **Evaluations**: a Lucid 25K and a Lucid 50K evaluation started on every session and traded alone (round 12's
`run_ev`).
8. **Dry stretches of the evaluation trade**: its cumulative $ (one bracket every session); a stretch runs from a
   session that sets a new high to the session that first beats it. Stretches still open on Nov 20 2026 are left out.
9. **Losing streaks of the evaluation trade**: runs of consecutive losing evaluation trades.
10. **Dry stretches of the funded book**: the same as 8 on the sum of the three funded legs at 1 MNQ each session.

## Measures

**Before** (known when the trade, evaluation or stretch starts) and **after** (known only later).

Trades (each set):
- before: session number (time), weekday, month, day of the month, entry time of day (varies only for the IB), ADR
  (points), VXN, long (1/0), contracts (the evaluation bracket's), stop distance (points), target distance (points;
  the evaluation and the IB), the previous trade's $, its length and whether it won, losses in a row, sessions since
  the set's cumulative $ last made a new high (the dry stretch so far), $ below that high, the score with the trade;
- after: net $, the size-free result (funded: R = $ / the first stop's $ with commission; evaluation: $ rounded to
  $25), won (1/0), how it ended (target / stop / time; the pyramid: first stop / moved stop / time), its length
  (minutes from the entry bar's close to the exit bar's close), exit time of day, MAE and MFE / ADR, giveback (MFE
  minus the final move, / ADR), the pyramid's add (1/0), the realized range / ADR (the night's for the overnight sets,
  the 09:30–16:00 session's for the others) and the realized trend with the trade / ADR (the 09:30–16:00 close minus
  open; for the overnight sets, the session that follows the trade).

Evaluations (each size):
- before: session number, weekday, month, ADR, VXN, sessions since the evaluation trade's cumulative $ last made a new
  high, $ below that high, the previous session's evaluation-trade $, the last 5 sessions' evaluation-trade $;
- after: passed (1/0), failed (1/0, abandoned included), sessions used, trades taken, the deepest drop from its own
  high ($), best day $, worst day $, the first day's $, the first 3 sessions' $, losing days, the best day's share of
  the final profit (passed evaluations).

Stretches (tables 8 and 10):
- before: session number, month, ADR and VXN at the stretch's first session, the previous stretch's length and depth;
- after: length (sessions), trades, depth ($), sessions to the low, sessions from the low to the new high, the margin
  of the new high over the old ($).

Losing streaks (table 9):
- before: session number, month, ADR and VXN at the streak's first trade, the winning streak before it (trades), the
  previous losing streak's length;
- after: length (trades), sessions spanned, $ lost, the winning streak after it.

A measure that takes one value in a half (or is missing on more than half the rows) is dropped from that table.

## The test (the same as round 13's)

- Spearman's rank correlation for every pair of measures within a table, on the rows that have both.
- A pair needs at least 30 rows in each half, and a yes/no measure at least 15 rows in its smaller group in each half.
- **Screen, half A:** two-sided permutation p < 0.05 (10,000 shuffles).
- **Confirm, half B:** one-sided permutation p in the screened direction; Benjamini–Hochberg at 10% across all screened
  pairs of all tables except the definitional ones (below); and a one-sided circular-shift p < 0.05 (rows in time
  order).
- **Major** means confirmed.

## How pairs are sorted (fixed now)

- **Definitional:** two measures of the same thing, or one computed from the other by the rules: $ / size-free result
  / won; the exit dummies with each other; length / exit time of day; ADR / contracts / stop and target distance; the
  previous trade's $ / its win / losses in a row; passed / failed; a stretch's length / trades / sessions to the low /
  sessions from the low; a streak's length / sessions spanned. Reported, not tested for discovery (left out of
  Benjamini–Hochberg).
- **Predictive:** a before measure with an after measure. Only these could change a decision before a trade. A
  predictive pair counts as a **finding** only if it is major on a size-free outcome (anything but $, giveback, MAE /
  MFE in $, or depth in $). A major predictive pair on $ alone is reported as size.
- **Co-occurring:** two after measures (how outcomes go together: e.g. length and $).
- **Context:** two before measures.

## Decision

Findings only. Nothing in the indicator changes from this round; a rule built on a finding would be a new round,
written down first, with its own hold-out.

## Checks before any result

- The trades: the evaluation trades' exits equal round 12's raw-bar loop's; the funded legs' $, MAE and MFE equal
  round 12's `funded_trades`; every trade's exit time computed a second way, by a separately written walk over the raw
  bars, agrees; the evaluation bracket's contracts come out whole.
- The evaluations: each result equals round 12's separately written Lucid rules (`lucid`).
- The stretches and streaks computed a second way (pandas) agree.
- Spearman two ways and Benjamini–Hochberg two ways agree.
