# Round 30, pre-registered: hold the evaluation's overnight trade into the day (Dec 11 2026)

Part of the "do not stop" series; LucidFlex 25K as it is, same price, same signals. Written before any result.

## Why this

The evaluation's overnight trade (18:10 entry, today's bracket: about a 300-point stop and a 250-point target at
1 MNQ) must close at 09:30. The overnight range is often smaller than the bracket, so many of these trades end at 09:30
at a small profit or loss, which uses a session without moving the race. Held into the day session, more of them reach
the stop or the target. (Round 19 timed the funded overnight leg's exit by profit per trade; this is the evaluation's
bracket in the race.)

## Candidates (fixed now)

The evaluation as now, except that the overnight trade (when taken) is held, with the same bracket, until:
- **H1** 10:00, **H2** 12:00, **H3** 16:00 (the drive is still not traded on those sessions, as now).
Windows are built from the session's own bars (the 18:05 bar's close to the last bar before the exit time); with the
exit at 09:30 they equal the engine's own overnight window (checked).

## Rules (as round 25), against the evaluation as now

Score = (throughput / as-now's) x (pass rate / as-now's). Half A: pass rate >= as-now - 0.5, throughput >= as-now's,
score >= 1.05; pick = highest score. Half B and the NQ years: the same with throughput >= 95%. Then your plan
(`startbig.py`'s ladder) with the pick on every Lucid evaluation: more in at least half of the starts, median >= $0,
broke <= as now + 0.5.

## Checks

As now through the class equals `account.run_eval`; the 09:30 window built from the bars equals the engine's on every
session; the pick's half-B trades recomputed on the raw bars by a separately written walk.
