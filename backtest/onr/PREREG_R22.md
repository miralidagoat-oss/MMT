# Round 22, pre-registered: a race-optimal evaluation (Dec 11 2026)

Asked: "then find another mechanism from literature or not based on this exact same race." Written and committed before
any result of this round.

## The race

A Lucid 25K evaluation (40% rule) passes at +$1,250 with no day above 40% of the profit. It fails at the trailing max
loss: $1,000 under the highest end-of-day balance, fixed at +$100 once that high reaches +$1,100. Under $50 of cushion
before a session it is abandoned. Today it takes one bracket a session: the overnight trade, else the 09:35 drive
(first five minutes >= 0.05 ADR); stop = min($600, cushion - $5); target = min($500, what is still needed + $15). With
the trade's 56% winners that is "three wins before two losses", about 41% (round 21).

## The literature it rests on

- Dubins & Savage (1965), Pestien & Sudderth (1985): to reach a goal before ruin, bold play is optimal in an
  unfavourable game and timid play in a favourable one; in a favourable game the fastest way to the goal maximizes the
  growth rate. When the odds depend on the fortune, as here (the trailing floor, the capped target, signals of
  different quality), neither need be optimal.
- Grossman & Zhou (1993): with a floor that trails the high, risk in proportion to the cushion above the floor.
- Renewal-reward and semi-Markov decision processes (Fox 1966, Lippman 1971): with evaluations run back to back in a
  slot, passes per session = P(pass) / E[sessions an evaluation lasts]. The policies that maximize
  P(pass) - lambda x E[sessions] give the highest pass rate attainable at each speed (Dinkelbach's parametric method).

## Candidates (29, fixed now)

1. **Race-optimal policies (25).** For lambda = 0.01 x 1.15^i, i = 0..24, the policy that maximizes
   P(pass) - lambda x E[sessions] in a model of the race built from half A's sessions (below), solved exactly by policy
   iteration. In every state of the race (balance, high) and for each kind of signal (the overnight trade; a drive whose
   first five minutes moved 0.05-0.10 ADR; a drive of 0.10 ADR or more), the policy either skips the signal or takes it
   with one bracket from a menu: stop $25 to $975 in $25 steps (never more than the cushion less $5), target $50 to
   $500 in $25 steps; contracts by the evaluation's formula. As now: the drive is the session's trade only when no
   overnight trade was taken, never on half days, and the overnight trade is not taken into Thursday / first-Friday
   08:30 news.
2. **Cushion-proportional stops (4), Grossman-Zhou.** Stop = k x (cushion - $5) for k = 0.4, 0.5, 0.6, 0.8; target and
   signals as now.

## The model (race-optimal policies only)

- Each of half A's sessions is one equally likely draw: whether its overnight signal fires, its drive kind, and the $
  result of every menu bracket on that session (the engine's bracket exit, 0.75 tick a fill, $1.00 commission).
- State: the balance and the high in $25 steps (the high capped where the floor stops moving); a session's $ result
  moves the balance by its value rounded to $25.
- The overnight decision is taken before the drive's kind is known; the drive decision with it known.
- Every policy is then run on the real order of sessions (not the model) for every measure and rule below.

## Data, measures and decision rules (as round 21)

- Your MNQ file at 0.75 tick a fill and $1.00 commission; a Lucid 25K evaluation started on every session and traded
  alone; open ones at the end dropped. Half A (selection, and the model): starts Dec 20 2019 - Nov 30 2022. Half B: Dec 1
  2022 - Nov 20 2026. Untouched: your NQ futures, Jan 12 2017 (the first session with a 14-session range) - Jun 28 2019.
- Measures: pass rate; throughput (passes per 100 sessions of one slot, 20 chains); sessions to pass and to fail; the
  share over within 5 sessions.
1. **Selection on half A:** throughput at least as-now's and a pass rate at least 2 points above as-now's; the pick is
   the highest pass rate (ties: higher throughput). None: the round ends.
2. **Confirmation:** in half B and on the NQ years the pick passes at least 2 points more often than as-now and keeps
   at least 95% of as-now's throughput.
3. **Your plan:** `startbig.py`'s ladder (205 starts, 36 months, 0.75 tick) with the pick on Lucid's evaluations
   (40% rule) at every size: a race-optimal pick with the same lambda, its model rebuilt from half A for Lucid 50K and
   150K with their rules (stops and the state step x max loss / $1,000; targets as the same shares of 40% of the profit
   target); a Grossman-Zhou pick with the same k. Topstep's Combines as now. It must make more than as-now in at least
   half of the starts, with a median start-by-start difference of $0 or more, and go broke no more than 0.5 points
   more often. Also with the pick on every evaluation, for information.
4. Only if 1-3 hold does the indicator change; otherwise the best policies are reported as leads, not adopted.

## Checks

- The policy-driven evaluation with the as-now policy reproduces `account.run_eval` on every start of every period.
- The solver: for every race-optimal policy, P(pass) and E[sessions] from the linear solve agree with a Monte Carlo of
  the same model (200,000 evaluations) within 4 standard errors; on a small synthetic race, the solver's optimal values
  agree with a separately written value iteration.
- The plan as now reproduces `startbig.py`'s ladder in every column.
- The pick's trades in half B recomputed on the raw bars (`mae_test.ref_eval_exit`) and its results re-derived with
  Lucid's rules written out separately.
