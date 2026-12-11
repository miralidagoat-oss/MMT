# Round 23, pre-registered: a different strategy in the evaluation race (Dec 11 2026)

Asked: "i meant a different strategy" (another strategy, from the literature or not, for the same evaluation race).
Written and committed before any result of this round.

## The race (unchanged)

Lucid 25K, 40% rule: +$1,250 before the trailing $1,000 floor. One bracket a session with today's bracket (stop
min($600, cushion - $5), target min($500, still needed + $15)), 0.75 tick a fill, $1.00 commission. What changes is
the strategy that picks each session's trade: when, and which way.

## Candidates (15, fixed now)

Each is a list of trades in priority order; the session takes the first that fires. Day trades are never taken on
half days. "The overnight trade" is the evaluation's as now (the score at 18:10, not into Thursday / first-Friday news).

**A. Published rules, the evaluation's only trade (6)**
- A1 Always long at 09:35 (the index drift; the control).
- A2 Gap fade at 09:35: against the gap (09:30 open against the prior 16:00 close) when it is at least 0.10 ADR
  (overnight and intraday returns pull in opposite directions: Lou, Polk & Skouras 2019).
- A3 Time-series momentum at 09:35: the sign of the last 20 sessions' close-to-close change (Moskowitz, Ooi &
  Pedersen 2012).
- A4 Intraday momentum at 10:00: the sign of the move from the prior close to 10:00 when it is at least 0.05 ADR, held
  to 16:00 (Gao, Han, Li & Zhou 2018: the first half-hour from the prior close predicts the rest of the day's end).
- A5 Turn of the month: long at 09:35 on the month's last session and its first three, nothing otherwise (Lakonishok
  & Smidt 1988).
- A6 Short-term reversal at 09:35: against the prior session's close-to-close change.

**B. The overnight trade kept, the 09:35 drive replaced (3)**
- B1 the overnight trade, else A2; B2 the overnight trade, else A4; B3 the overnight trade, else A1.

**C. Models of the race's own outcome (6): triple-barrier labels and meta-labeling (Lopez de Prado 2018)**
- Label: whether a fresh evaluation bracket ($600 stop, $500 target, held to the trade's end) made money.
- Model: logistic regression, ridge penalty 1 on standardized features (intercept free), fitted by Newton's method on
  half A's sessions only.
- Features at 09:35: the first five minutes' move, the gap, the 09:30 open's place in the overnight range, the prior
  session's change, close location and range, the last 5 and 20 sessions' change (all in ADR), the overnight score,
  Monday, Friday. At 18:10: the same without the first three.
- C1-C3 "Learned day trade": the overnight trade, else at 09:35 the side whose modelled chance of winning is higher,
  if it is at least 0.50 / 0.55 / 0.60.
- C4-C6 "Meta-labeled book": the evaluation as now, but the overnight trade only when its modelled chance is at least
  0.50 / 0.55 / 0.60, else the drive only when its own is (separate models for the two, features signed by the side).

## Data, measures and decision rules (as round 21)

- MNQ file; half A (selection, and the models' fitting) = evaluations started Dec 20 2019 - Nov 30 2022; half B = Dec 1
  2022 - Nov 20 2026; untouched = NQ Jan 12 2017 - Jun 28 2019. A Lucid 25K evaluation started on every session,
  traded alone; open ones dropped.
- Measures: pass rate; throughput (passes per 100 sessions of one slot, 20 chains); sessions to pass and to fail; the
  share over within 5 sessions.
1. **Selection on half A:** throughput at least as-now's and a pass rate at least 2 points above; the pick is the
   highest pass rate (ties: throughput). None: the round ends.
2. **Confirmation:** in half B and on the NQ years the pick passes at least 2 points more often than as-now and keeps
   at least 95% of as-now's throughput.
3. **Your plan:** `startbig.py`'s ladder (205 starts, 36 months, 0.75 tick) with the pick on Lucid's evaluations at
   every size, Topstep's Combines as now: more than as-now in at least half of the starts, a median start-by-start
   difference of $0 or more, broke no more than 0.5 points above. Also on every evaluation, for information.
4. Only if 1-3 hold does the indicator change; otherwise the best strategies are reported as leads.

## Checks

- As-now through the strategy-driven evaluation reproduces `account.run_eval` on every start of every period.
- No look-ahead: every feature and signal of randomly drawn sessions is recomputed from the data cut at its decision
  time (nothing at or after 18:10 / 09:35 / 10:00 exists) and agrees.
- The logistic fits: a separately written finite-difference gradient of the penalized likelihood is zero at every fit.
- The pick's half-B trades recomputed on the raw bars (18:10 and 09:35 entries by `mae_test.ref_eval_exit`, 10:00
  entries by a separately written walk) and its results re-derived with Lucid's rules written out separately.
