# Round 47, fixed Dec 13 2026 before any result below was computed: is the book broken, and does it do worse after a hot stretch?

## Why

You asked:
1. Is the strategy broken, or is it cooling off after a hot streak?
2. Statistically, does it do badly after a hot stretch?

Rounds 45-46 also said, without testing it directly, that the book's results "come in streaks". This round tests that
claim.

**Known before writing this:** the forward test (`FORWARD_TEST.md`, run through Dec 10 2026) shows 0 of 10 finished
baseline evaluations passed on the 14 new sessions, Nov 23 to Dec 10 2026, with 4 still open. Nothing else below has been
computed. No setting of the book or the plan changes in this round.

## What is measured (`r47_health.py`)

- **Daily series.** Each session's result for the book's three funded legs added together, as in round 44
  (`r44_lit.book_legs`): the overnight trade, the 09:35 drive with its pyramid, and the IB breakout.
  - Size: 1 MNQ, with $1.00 commission and one tick a fill.
  - Units: ADR units, where one unit is the session's 14-session average range at 1 MNQ.
  - A session with no trade counts as 0.
- **Periods:**
  - Nasdaq CFD 2011-16: round 37's 5-minute file, Jan 2011 to Dec 2016.
  - NQ futures: Jan 2017 to Jun 2019.
  - Your MNQ file: Dec 2019 to Dec 10 2026, from the data folder the forward test uses. The research data runs to Nov 20;
    Nov 23 on is new.
- **Evaluations.** Your Lucid 25K Flex evaluation as now (`account.run_eval` with the forward test's settings), started
  on every session from each period's first allowed start. Each start's result is pass, fail or open.

## Q1: is the recent stretch outside the book's normal range?

The reference is your MNQ file up to Nov 20 2026. All three periods pooled are a second reference.

1. **Windows.** Take the sum of the last 14 sessions (the new ones), and of the last 20, 60, 120 and 250 sessions, all
   ending Dec 10. Give each sum's percentile among all overlapping windows of the same length that end on or before
   Nov 20 2026.
2. **Before the new sessions.** Do the same for the 60 and 120 sessions ending Nov 20 2026. This shows whether the
   stretch before them was hot.
3. **Drawdown.** Measure the drawdown on Dec 10: the depth below the last high of the cumulative sum, and the sessions
   since that high. Compare it with every completed drawdown before Nov 20 (deepest point; sessions from high to
   recovery).
4. **Evaluations.** Take the current run of failed starts, ending at the last finished start (open starts are left out).
   Compare it with the runs of failed starts in each period: the longest run, and how often a run at least this long
   began, per 250 starts.
5. **How long it takes to tell.** Work out the number of sessions needed to tell a book with no edge from the book's MNQ
   edge, one-sided 95% confidence with 80% power, from the MNQ mean and standard deviation to Nov 20.

**Rules:**
- A window below the 5th percentile of its length is **unusual**; below the 1st, **very unusual**.
- The book is said to be **showing signs of breaking** only if one of these holds on the MNQ reference:
  - at least two of the 60-, 120- and 250-session windows are unusual;
  - the current drawdown is deeper than every completed drawdown before.
- Otherwise the recent results are **within the book's normal range**.

## Q2: does the book do worse after a hot stretch?

1. **Day-to-day link.** Autocorrelation of the daily series at lags 1-10, and the Ljung-Box Q(10) p-value, for each
   period.
2. **Block to block.** Split each period into consecutive, non-overlapping 20-session blocks from its first session.
   Correlate each block's sum with the next block's, per period and pooled (pairs stay within a period).
3. **After a hot or cold stretch.**
   - A session is **hot** when its trailing L-session sum is in the top 20% of its period's trailing sums, and **cold**
     when it is in the bottom 20%. L is 20 or 60.
   - Compare the sum of the next H sessions after hot sessions with the period's average next-H sum. H is 20 or 60, and
     the next window starts on the following session. Do the same after cold sessions.
   - Pooled: the mean of the within-period differences over all hot (or cold) sessions of the three periods.
   - Significance: 2,000 shuffles of each period's sessions. A shuffle keeps the same results in random order, which
     removes any link from one stretch to the next. The p-value is two-sided.
4. **Evaluations.** Compare the finished pass rate of evaluations started on hot sessions with that of the other starts,
   for L = 20 and 60, per period and pooled. The 95% interval of the difference comes from a block bootstrap of start
   sessions: 60-session blocks, 2,000 draws, resampled within each period.

**Rules:**
- **Worse after a hot stretch:** the pooled after-hot difference (3) is negative with p < 0.05 for at least 3 of the 4
  (L, H) pairs, and negative in every period for those pairs.
- **Streaks:** the pooled after-hot difference is positive with p < 0.05 for at least 3 of the 4 pairs and positive in
  every period, or the same holds for the after-cold difference with the sign reversed (worse after cold).
- **No reliable link:** anything else. A hot or cold stretch then says nothing about the next.
- Serial dependence is called present only if the Ljung-Box p-value (1) is below 0.05 in at least 2 of the 3 periods.
- The rounds 45-46 sentence that the book's results "come in streaks" stands only if the outcome is **streaks**.
  Otherwise the README is corrected.

## Checks

- Round 44's figures are reproduced from the daily series:
  - MNQ file to Nov 13 2026: Sharpe +1.86;
  - CFD 2011-16: +0.39;
  - NQ 2017-19: +0.12.
- The evaluations of the new sessions equal the forward test's csv: results and sessions used.
- Every statistic is written again in plain Python loops and agrees with the numpy version to 1e-9: window sums and
  percentiles, drawdowns, runs, autocorrelations, block correlations, and the hot/cold next-window means.
