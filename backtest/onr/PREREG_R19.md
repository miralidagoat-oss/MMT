# Round 19 pre-registration: a large search for legs that beat or join the ONR book (written 2026-12-09, before any result)

## Why

The user asked (Dec 9 2026): "Do a huge search, grid search and everything to find potential strategies to add to ONR
that beat its current strings." Round 7 (`PREREG_R7.md`) ran 13 published families (1,556 configurations) on this
file; only the 5-minute ORB (F1) helped inside the accounts and it is the indicator's ORB leg. This round searches
far wider: 13 new families, about 11,000 configurations. Nine are new legs that could be added (N1-N9). Four are new
versions of the book's own legs that could replace them (N10-N13: the overnight trade, the IB, the 09:35 drive and the
ORB leg), each grid containing the leg exactly as built. Nothing below is changed after a result is seen. A change that
proves necessary (a rule that cannot be computed) is added at the end under a dated heading, with the reason.

## Data and execution (as round 7, fixed)

- The user's MNQ 5-minute file (`NQFUT_V.npz`, equal to `NQFUT.npz`), sessions Dec 20 2019 - Nov 20 2026, research7's
  `Data` (roll-adjusted prior levels, RTH VWAP from 09:30, the engine's ADR, the book's overnight and drive sides at
  drive 0.05). N8 also reads the S&P 500 futures 1-minute bars (`SPXUSD.npz`), within each session only.
- Strict fills (research7's conventions): decisions on closed bars; market orders at the next bar's open; stop orders
  fill at the level, or at the open when a bar opens beyond it (gap first; research7's known `_stop_entry` error is
  not used); a bar that touches both OCO levels without opening beyond either is no trade; limits need a 1-tick
  trade-through and fill at the limit; the stop wins a bar holding both stop and target; in a stop or limit entry's
  fill bar the stop counts and the target does not; time exits at the open of the first bar at or after the exit time;
  a session that ends early exits at its last close. Every trade ends inside its session (by 16:00 at the latest).
- Costs: $1.00 a round turn (0.5 point) and 1 tick (0.25 point) of slippage on every market and stop fill, none on
  limit fills (entries) or targets; stress test at 2 ticks.
- Measure: net points / that session's ADR per session (0 on a session without a trade); t = mean / sd x sqrt(N) over
  the sessions with a finite ADR; $ at 1 MNQ shown.
- Periods: design Dec 20 2019 - Dec 30 2022; out of sample (OOS) Jan 3 2023 - Nov 20 2026 (research7's split).

## The families (every grid fixed here; `r19_search.py`'s `configs()` builds them in this order and asserts the count)

Times are ET. ADR multiples are of that session's ADR. "Exit 16:00" means the open of the 16:00 bar.

**Additions**
- **N1 Momentum / reversal map** (Gao et al. generalised; round 7's F4 tried 15:00 / 15:30 only). Signal: the price at
  decision time T (the close of the bar ending at T) minus a reference (the prior RTH close, roll-adjusted; the
  session's first 18:00 bar's open; the 09:30 open), in ADR. If |signal| >= q, trade T -> exit with the signal
  (momentum) or against it (reversal). T in RTH: 09:35, 09:45, 10:00, 10:30, 11:00, 11:30, 12:00, 12:30, 13:00, 13:30,
  14:00, 14:30, 15:00, 15:30 (all three references); T overnight: 03:00, 06:00, 08:30, 09:00, 09:30 (prior close and
  18:00 open). Exits: T + 30 min, T + 60 min, T + 120 min, 16:00 (overnight T: T + 30, T + 60, 09:30 when later than T,
  16:00; duplicates and exits after 16:00 dropped). q: 0, 0.1, 0.2, 0.35, 0.5. Stop: none or 0.25 ADR.
- **N2 Opening range breakout with stop orders** (round 7's F2 used the faulty stop entry). OR = 09:30 to 09:30 + L,
  L in 5, 10, 15, 30, 45, 60 min. Buy stop 1 tick above the OR high, sell stop 1 tick below its low (OCO), live from
  the end of the OR until U (11:00, 13:00, 15:00). Stop: the other side of the OR (1 tick beyond), the OR's middle,
  0.10, 0.20 or 0.30 ADR from the fill. Target: none, 1, 1.5, 2 or 3 x the stop distance. Filter: none; OR width <= 0.25
  ADR; OR width > 0.25 ADR; only the book's overnight side (no trade when it has none); only the opening gap's side
  (09:30 open vs the prior close; no trade on no gap). Exit 16:00.
- **N3 Prior levels.** Level pairs: the prior RTH high / low (roll-adjusted); the overnight high / low (18:00-09:30
  bars); the prior RTH close as both. Action: breakout (stop order 1 tick beyond); fade (limit at the level); failed
  breakout (a bar trades beyond the level and a later bar closes back inside: enter against at the next open). Only
  levels on the far side of the 09:30 open count. Entries from 09:30 (failed breakout: 09:35) until 11:00, 13:00 or
  15:00. Stop 0.10, 0.20 or 0.30 ADR; target none, 1 or 2 x the stop distance; exit 16:00.
- **N4 VWAP.** (a) Pullback: from T0 (10:00, 10:30, 11:00) until U (13:00, 15:00), after N (3, 6, 12) bar closes in a
  row above the VWAP, a buy limit at the last bar's VWAP (mirrored below); stop 0.10, 0.15 or 0.25 ADR; target none,
  1, 2 or 3 x the stop. (b) Band fade: a bar close at least b ADR (0.3, 0.4, 0.5, 0.7) above (below) the VWAP -> short
  (long) at the next open, target the VWAP at the signal, stop 0.15, 0.25 or 0.35 ADR, signals from T0 (10:00, 10:30,
  11:00) until U (13:00, 15:30). One trade a session; exit 16:00.
- **N5 Bar patterns, fade or follow.** Triggers after a bar closes: N closes in a row lower / higher (N 3, 4, 5, 6);
  the session's 5-minute RSI(2) of RTH closes <= x or >= 100 - x (x 5, 10); the move over the last M bars (3, 6, 12)
  >= k ADR (0.2, 0.3, 0.4). Trade against (fade) or with (follow) at the next open, signals from 09:45, 10:00 or 11:00
  until 12:00 or 15:00, held 3, 6 or 12 bars, stop 0.15 or 0.25 ADR. First signal of the session only.
- **N6 Overnight structure.** (a) Asia range (18:00-02:00, 20:00-02:00, 18:00-03:00 bars): breakout (stop orders) or
  fade (limits) at its edges, live until 06:00 or 08:00; exit 08:30 or 09:30; stop the other side (breakout) / the
  range's width (fade), 0.15 or 0.25 ADR; target none, 1 or 2 x the stop. (b) The 08:30 bar: when |close - open| >= q
  ADR (0.03, 0.06, 0.10), follow or fade at 08:35; exit 09:00, 09:30, 10:00 or 11:00; stop 0.10 or 0.20 ADR.
- **N7 Calendar and events** (round 7's F9 was long only, two windows). Events: FOMC day, the session before and after
  it, NFP (the first Friday of the month: an approximation, stated), monthly options expiry, quarterly expiry, turn of
  the month (last session and first 3), pre-holiday, post-holiday, each weekday, month end, month start. Windows:
  18:10-09:30, 09:30-16:00, 09:30-12:00, 12:00-16:00, 14:00-16:00, 15:00-16:00. Long or short; stop none or 0.5 ADR.
- **N8 NQ against the S&P 500 futures.** Relative strength from the 09:30 opens to T (NQ's return minus ES's, over
  NQ's ADR in return terms); if |RS| >= q (0.05, 0.1, 0.2), long NQ when it is stronger (follow) or short (fade); T
  10:00, 10:30, 11:00, 12:00, 13:00, 14:00, 15:00; exit T + 60 min or 16:00; stop none or 0.25 ADR.
- **N9 Afternoon range.** Range 11:30-13:30, 12:00-13:30, 12:00-14:00 or 13:00-14:00 bars; breakout (stop orders) or
  fade (limits) at its edges until 15:00 or 15:30; stop the other side, the middle, 0.10 or 0.20 ADR; target none, 1
  or 2 x the stop; exit 16:00.
- For fades (N6a, N9), "the other side" and "the middle" mean a stop the range's width and half its width beyond
  the entry.

**Replacements (each grid holds the leg as built)**
- **N10 The overnight trade's timing.** The book's overnight side (score at the 0.7187 threshold). Entry at the open
  after the bar ending at 18:10 (as built), 19:00, 20:00, 22:00, 00:00, 02:00, 03:00 or 06:00; exit 02:00, 03:00,
  06:00, 08:30, 09:30 (as built), 10:00, 11:00 or 16:00, after the entry; stop 0.5 ADR (as built), 0.35, 0.75, 1.0 or
  none; target none (as built), 1 or 2 x the stop.
- **N11 The IB.** IB 09:30 + 30, 45, 60 (as built) or 90 min; stop orders 1 tick beyond it live until 12:00, 13:00 (as
  built) or 15:00; side: the drive's (as built; both OCO when there is no drive), both, or against the drive; stop 0.25
  ADR (as built), 0.15, 0.35, the other side, the middle; target 0.5 ADR (as built), 0.35, 0.75, 1.0 or none; exit 16:00.
- **N12 The 09:35 drive and pyramid.** Drive measured at 09:35 (as built), 09:40, 09:45 or 10:00 (close minus the 09:30
  open, >= k ADR, k 0.05 as built or 0.10); entry at the next open; stop 0.35 ADR (as built), 0.25 or 0.50; add one at
  +0.15 ADR (as built), none, +0.10 or +0.25 (the stop then to breakeven); trail 0.25 ADR (as built), 0.35, 0.50 or none;
  exit 16:00.
- **N13 The ORB leg (F1).** OR 5 (as built), 10 or 15 min; its direction when |move| >= f ADR (0, 0.05 as built, 0.10,
  0.15); entry at the next open; stop 0.05, 0.10 (as built), 0.15 or 0.20 ADR; target 5, 10 (as built), 20 x the stop
  or none; exit 16:00.

**Counts (from `configs()`):** 10,707 configurations: N1 3,620; N2 2,250; N3 243; N4 288; N5 1,080; N6 264; N7 384;
N8 156 (at T 15:00, T + 60 min is 16:00: one exit); N9 192; N10 754 (no target without a stop); N11 900; N12 384; N13 192.

## Picking and judging (one look at the OOS sessions per family)

- **Pick:** in each family, the configuration with the highest design-period t among those with at least 60 design
  trades (N7: 30); ties by configuration order. The picks are written to `selection.json` before any OOS number is
  computed.
- **Additions (N1-N9), round 7's five tests on OOS:** P1 t >= 2; P2 at least 3 of 2023, 2024, 2025, 2026 positive; P3
  above the 95th percentile of 400 random-side copies (each trade's opposite side simulated; N7: 400 sets of random
  sessions of the same count, holding the same window); P4 positive at 2 ticks; P5 at least 30 trades. All five ->
  **survivor**.
- **Replacements (N10-N13):** if the pick is the leg as built, the leg stays. Otherwise the pick against the as-built
  leg, session by session on OOS: Q1 paired t >= 2 on the difference; Q2 the difference positive in at least 3 of 2023,
  2024, 2025, 2026; Q3 the difference positive at 2 ticks; Q4 at least 30 trades. All four -> **survivor**.
- **Reported for every family:** the probability of backtest overfitting (CSCV, 16 blocks) over its grid, the deflated
  Sharpe ratio against its own grid and the whole round, the median design t of its one-field neighbours, and
  Benjamini-Hochberg at 10% across the 13 families' OOS one-sided p-values (P1's t, or Q1's for replacements).

## The account test (survivors only)

- Accounts: Lucid 50K (40% rule, each account closed after its 4th payout, $88.20 evaluations), baseline the book;
  Topstep 50K and 150K (5 XFAs + 5 Combines, Standard payouts, No Activation Fee path), baseline the book and the ORB
  leg (the indicator's Auto setup at those sizes). 12 start dates in each window: the last 5 years (with "early", Dec
  2019 - Nov 14 2021, from the starts since Dec 2019) and OOS (starts from Jan 3 2023). 0 and 1 tick.
- An addition joins the funded legs (r7_accounts' rules: legs in entry order, taken when their risk fits the day's
  budget and no taken position is open on the other side; risk = the stop distance, 0.5 ADR without a stop; sized like
  the other legs). A replacement swaps the leg it replaces.
- Rule (round 7's rule 5Y and an OOS check): with the noise band = the largest change among the 8 placebo variants
  (overnight threshold 0.712, 0.715, 0.722, 0.725; size reference 340, 345, 355, 360), (a) over the last 5 years, net a
  year up by more than the band with the worst full year not down by more than the band (or the worst year up by more
  than the band with net not down by more than it), at 0 and at 1 tick; (b) early: net and worst year not down by more
  than the band; (c) OOS starts: net a year above the baseline at 0 and 1 tick. Judged per account type.

## Decision

- A survivor that passes the account test in an account type is a **candidate** there.
- A candidate goes into the indicator only if its family also passes Benjamini-Hochberg at 10%, or, failing that,
  once the same OOS tests pass on the sessions after Nov 20 2026 alone (run when at least 250 new sessions exist).
- Nothing else changes the indicator.

## Checks before any result (asserted)

1. The as-built configurations of N10, N11, N12 and N13 equal research7's strict book legs (overnight, IB, pyramid)
   and round 7's F1 configuration session by session.
2. Hand-made bars through every fill rule (gap-first stop entries, limit trade-through, targets, time exits).
3. Look-ahead: research7's 7 data cuts inside sessions; every configuration rerun on the cut data; every entry made
   before a cut identical (slot, side, price).
4. Independent recomputation: each family's pick recomputed by separately written plain-Python code (signal and fills)
   on every session; per-session results equal.

## Dec 9 2026, before any result: a fix the look-ahead test found

The first self-test run failed check 3: three N7 flags (the session before an FOMC day, the turn of the month and a
month's last session) were computed from whether a next session exists in the data, so a data cut changed them. The
exchange calendar and the FOMC schedule are published in advance, so every N7 flag now comes from the full calendar of
the bar file (`calendar_flags`), and check 3 now compares entries in both directions (an entry before the cut in either
run must be identical in the other). With that, the self-test passes: 28,346 entries checked, none different.

## Dec 9 2026, before any result: renamed from round 16 to round 19

When this plan was first pushed, another session had already pushed its own rounds 16, 17 and 18 to this branch
(`PREREG_R16.md` there is its sleeve search). This search was renamed round 19 (`PREREG_R19.md`, `r19_search.py`,
results in `results_mnq_dec2/results_r19/`); nothing else in it changed.
