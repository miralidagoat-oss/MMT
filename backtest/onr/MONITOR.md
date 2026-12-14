# The broken-meter, fixed Dec 14 2026 before it is run on any session

You asked to find out as early as possible whether the strategy has stopped working ("we aren't wasting a day"). A
fixed date such as the forward test's 120 sessions wastes days either way. This meter is updated after every session,
and it trips the first day the evidence crosses a line set now.

## What it watches

The book's daily result: the overnight trade, the 09:35 drive with its pyramid and the IB breakout at 1 MNQ, with
Lucid's commission and a tick a fill, in ADR units (round 44's `book_legs`, every session with an ADR, 0 on a session
with no trade). It carries the most information per session of everything measured (Dec 14 check): about 255 sessions
on average to tell the backtest's edge from none, against 541 trades for the evaluation trade alone and 674 / 1,504
sessions for the drive's or the overnight signal's raw strength.

## How it moves

- **Working** means the backtest's average day (Dec 2019 to Nov 20 2026, your MNQ file). **Broken** means an average
  day of 0. The day-to-day spread is the backtest's in both.
- Each session adds the log of how much more likely its result is under "broken" than under "working" (normal
  likelihoods). A day below half the average day pushes the meter up; a better day pushes it down.
- The meter never goes below 0 (Page's CUSUM). It starts at 0 on Nov 23 2026, the first session after the research data.

## The stop line

- It is set so that a working strategy trips it by bad luck only once every 5 years on average (1,260 sessions). This
  is measured by resampling the backtest's own days in 20-session blocks (2,000 paths).
- **If the meter reaches the line:** stop buying evaluations, and everything gets a full recheck before you trade it
  again.
- **Reported each time:**
  - the meter;
  - the line;
  - how fast the line is reached, from the same resampling:
    - if the edge is gone (every day shifted down by the average day);
    - if the strategy has turned into a loser (shifted down by twice the average day).

## Checks

- The book's daily results equal round 44's published legs on every session to Nov 20.
- The meter is computed again with a plain loop.
- The false-alarm rate and the detection times are reported with their resampling error.
