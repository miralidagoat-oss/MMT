# Claude duet: hand-off write-up (Dec 9 2026)

> **Out of date since Dec 23 2026.** This page is the state of Dec 9. Since then: 47 more rounds (21 to 67), a new plan, a funded Lucid 25K, and indicator **v2.8** instead of v2.7.6. Start with *Verdict*, *Your trading day*, *Round 67* and
> *Indicator v2.8* in [`backtest/onr/README.md`](../backtest/onr/README.md); where the two differ, that file is right. How the user wants the work done (below) still holds.

For another Claude (or anyone) picking up this project from the session that ran rounds 10–15. Everything here is in
the repo; the full detail of every result is in `backtest/onr/README.md` (newest first under *Verdict*).

## The project

- The user trades the **ONR Book** indicator (`indicators/onr_book.pine`) on **MNQ, the 5-minute chart**, in Lucid
  prop-firm accounts (Topstep was studied too).
- `backtest/onr/` is a Python replica of the indicator (`engine.py`, `account.py`, `portfolio.py`) plus every
  research round: a pre-registration (`PREREG_R*.md`, committed before any result), a script, and its results under
  `backtest/onr/results_mnq_dec2/`.
- The user's position on Dec 7 2026: a **Lucid Flex 25K evaluation started Dec 1** (40% consistency rule), about
  **+$882** after Dec 7's +$66 trade. A second 25K evaluation is to be bought on Dec 10.

## How the user wants the work done

- Real data and results only, not what they want to hear. Check every result with an independent calculation.
- Write scripts out in the chat, not as downloadable files. Keep answers short and fast.
- $1.00 commission per MNQ round turn. Drive 0.05: set `ONR_OD_K=0.05` on every run.
- New ideas are tested the same way every time: pre-register, screen on half A (before Dec 1 2022), confirm on half B
  (Dec 1 2022 – Nov 20 2026). Nothing changes in the indicator unless it passes.
- Never commit the user's market data (CSV / parquet / npz), the VXN file or downloaded web pages. To rerun anything
  you need the user's MNQ file (`NQFUT.npz`, `NQFUT_V.npz`) and S&P 500 futures input (`SPXUSD.npz`), and for rounds
  13–14 VXN daily closes from Cboe (`VXN_History.csv`).
- Cite web sources with links when web search is used.

## Round 20 (the last round, Dec 9 2026): skip the day trades on Fed decision days

The user's Lucid 25K evaluation took a full loss on Dec 9, an FOMC statement day, and they asked whether skipping Fed
days helps. `PREREG_R20.md` was committed (1b08e97) before any result, then run with `r20_fed.py` ->
`results_mnq_dec2/results_r20/`. The plan's 820 runs take most of the running time.

- **The rule:** on FOMC statement days, no 09:35 drive in evaluations and no pyramid, IB or ORB in funded accounts.
  The overnight trade into the day is unchanged.
- **The bar:**
  1. on the untouched NQ years (Jan 2017 - Jun 2019), the FOMC-day drive trades and the funded day legs both lose;
  2. no evaluation's pass rate falls (MNQ file, both halves);
  3. the plan's medians (all starts and held-out) do not fall and the broke share does not rise.
- **The result:**
  1. Fails. The drive made money on 2017-19's FOMC days (8 of 14 won, +$573). The funded day legs lost (-$433 at
     1 MNQ, every year, p 0.06).
  2. Holds.
  3. Fails. The held-out median went from $236,214 to $230,706.

  Not recommended; the indicator stays v2.7.6.
- **A lead, not a result:** the funded day legs on FOMC days. Test it, pre-registered, on sessions after Nov 20 2026.
- **Checks:** reproduces the Combines (664 of 1,786), the Topstep 5+5 ($601,365.02), the plan (runs_slip0.csv) and
  the 2017-19 pools (at drive 0.10, the setting that file was made with). Every evaluation trade and every FOMC-day
  funded trade agrees with the raw-bar loops.

## Round 19 (Dec 9 2026): a grid search of 10,707 settings; round 18's A09 on the MNQ file

Two sessions worked this branch on Dec 8-9. The other one pushed rounds 16-18 (`PREREG_R16.md`-`PREREG_R18.md`,
`r16_*` - `r18_*`, `results_fresh_r16/` - `results_fresh_r18/`, on `prep_fresh.py`'s rebuild of NQ data, not the
user's MNQ file); this one's search became round 19 to avoid a name clash.

- **Round 19** (`PREREG_R19.md`, `r19_search.py` -> `results_mnq_dec2/results_r19/`; self-test then screen, about 3
  minutes): 13 families on the MNQ file, research7's strict fills; picked on Dec 2019 - Dec 2022, judged once on Jan
  2023 - Nov 20 2026. Nothing passed (round 7's five tests for new legs; a paired test against the leg as built for
  new versions of the overnight trade, IB, drive and ORB leg; Benjamini-Hochberg across families). The ORB leg as
  built was its family's pick. Near miss: late-day momentum, `N1|ref:ro|T:15:00|X:15:30|q:0.2|mom|stop:0.0`, failed
  only t >= 2 (1.97): watch it, unchanged, on sessions after Nov 20 2026. Checks: parity of the as-built settings with
  the book's legs, the fill rules, research7._manage against a plain-Python manager on 3,000 random paths, the
  look-ahead test in both directions (a calendar look-ahead was found and fixed before any result), and every pick
  recomputed by separately written Python.
- **A09 on the MNQ file:** round 18's screen and account test rerun unchanged on the user's files
  (`results_mnq_dec2/results_r18_on_mnq/`): A09 is again the only rule past the Romano-Wolf guard (t 3.45 vs 3.11) and
  passes round 18's account rule as a funded add-on in Lucid 50K, Topstep 50K and Topstep 150K (not Lucid 25K at 1 tick);
  `r19_a09_check.py` matches all 1,718 trades with separately written code. Picked on the same years and weak in its one
  untouched year: the advice is to paper-trade it as a funded add-on, not to add it yet.

## Round 15 (Dec 8 2026): four ideas from the recommendations research

The user asked for realistic recommendations after heavy research, and for every strategy found to be backtested.
The published strategies (ORB, intraday momentum, overnight drift, gap fades, VWAP, mean reversion, calendar days,
indicator mixes) were round 7 (only the 5-minute ORB helped in the accounts; it is the indicator's ORB leg). Four new
ideas were pre-registered in `backtest/onr/PREREG_R15.md` and run by `backtest/onr/r15_tests.py`
(`results_mnq_dec2/results_r15/`, about 15 minutes on 4 cores) at 0 and 1 tick:

- **Topstep's optional daily loss limit at Combine checkout** (it doubles the XFA payout cap): worth taking at 150K
  (the same trades, cap $5,000 → $10,000: +$6,662 to +$16,847 a year, worst 12 months better in every case; at 1 tick
  the worst calendar year is lower), not at 50K (its $1,000 limit cuts the day's legs: about $13,000 a year less since
  Dec 2019). Only new Combines with the limit chosen at checkout qualify; whether Topstep still runs the offer is not
  known. The indicator quotes the normal caps.
- **Lucid's daily loss limit** ($600 / $1,200): not free by the pre-registered count (the evaluation stop sits right at
  the limit, so 1 tick of slippage ends $0.50 a contract past it; 50K funded days pass it by the commission on 1.8 in
  1,000 account-days). Every overshoot of more than $50 came from the limit-down nights of Mar 9 and 16 2020. In money
  it changes a few dollars; the user's Lucid accounts have it on (cheaper, on-demand payouts).
- **The overnight trade longs only:** no in funded accounts (worse at Lucid in all four columns, no better than 100
  random-skip placebos at either firm) and no in 25K evaluations. 50K evaluations passed the rule (both halves, both
  ticks, above 96–100 of 100 placebos) but in-sample (round 14 found the long/short gap in the same data): rerun the
  50K evaluation sweep on the sessions after Nov 20 2026 alone once a year of them exists (about Dec 2027); adopt for
  50K evaluations only if long only beats as built on both measures there.
- **Starting an evaluation only after a weak 5 sessions:** no (33–39% fewer passes for the time, 2–14% fewer
  evaluations per pass).

Checks: the published Topstep and Lucid pools reproduced at every start date, round 12's evaluation figures exactly,
the long-only switch equal to a hide-the-shorts session copy, every evaluation equal to Lucid's rules written out
separately, round 14's evaluations equal to a fresh run, the timing simulation two ways, and all 32 pool net-a-year
figures recomputed with separate cash code (`r15_check.py`). Nothing changes in the indicator (still v2.7.6).

## Round 14: everything against everything

The user asked for correlations "between ANYTHING whether its plan sizes trade length dry stretch length trade money
amount endings times literally everything". Pre-registered in `backtest/onr/PREREG_R14.md`; script
`backtest/onr/everything_scan.py`; results `backtest/onr/results_mnq_dec2/results_all_r14/`.

- **What was correlated:** within each of 10 tables, every measure with every other (Spearman): the 5 trade sets
  (evaluation overnight 443, evaluation drive 968, funded overnight 591, pyramid 1,295, IB 1,081), Lucid 25K and 50K
  evaluations started on every session (1,787 each), the evaluation trade's dry stretches (167) and losing streaks
  (358), and the funded book's dry stretches (207). Sizes, lengths, $, endings (target / stop / time), entry and exit
  times, MAE / MFE, the market (ADR, VXN), the calendar and the book's own state.
- **The bar:** two-sided permutation p < 0.05 in 2019–22, then in 2022–26 a one-sided permutation p,
  Benjamini–Hochberg at 10% and a circular-shift p < 0.05. Checks against round 12's trades and Lucid rules, a raw-bar
  walk for every exit, and pandas for Spearman, stretches and streaks all passed. The headline numbers were computed
  again from the CSVs by a separate script.
- **Counts:** 2,553 pairs; 953 passed the screen (about 124 by chance); **608 held up**. Nearly all are built in
  (a long trade is a time exit; a deep dry stretch is a long one; a failed evaluation had a deep drop).
- **89 findings** (something known in advance predicting a size-free outcome). 84 are about a trade's range, length
  and how it ended, not whether it wins; 2 say a high ADR makes an evaluation take more sessions:
  - VXN predicts a wider night relative to ADR (+0.37 / +0.42), more brackets hit and shorter trades;
  - a high ADR predicts a narrower next session relative to ADR (volatility falls back), so wide brackets end at time
    more often (evaluation drive: 21% / 11% of trades in the narrowest-stop third, 53% / 53% in the widest);
  - the overnight trades' longs come on wider nights (range / ADR 0.87–0.90 against 0.56–0.62 for shorts) and end
    sooner; a high overnight score likewise means wider nights and more targets, but not more wins in 2022–26.
- **The ones about winning:**
  - the evaluation overnight trade's longs won 68% / 57% and its shorts 47% / 42% (2019–22 / 2022–26). Mean $ per
    trade: longs +$145 / +$14, shorts −$18 / −$32, but the $ and per-risk difference did not confirm in 2022–26. NQ
    rose through both halves.
  - a Lucid 25K evaluation started after a strong 5 sessions of the evaluation trade (above +$534) passed
    32% / 37%; after a weak 5 (−$206 or less) 47% / 51%. The 50K showed the same direction but missed the
    circular-shift test (p 0.070), and neighbouring evaluations share most of their trades. **Weak.**
- **Nothing predicts dry stretches or losing streaks.** Nothing known at their start (session number, month, ADR,
  VXN, the previous stretch, the winning streak before) predicts their length or depth.
- **For a running evaluation (co-occurring, 25K):** after 3 sessions, below $0 passed 21% / 18.5%, $1–500 46.5% /
  50%, above $500 77% / 81%; a losing first day 23% / 27%, a winning one 53% / 57.5%.
- **Plan sizes:** an evaluation started on every session passed 41.2% / 43.6% (25K) and 35.6% / 39.3% (50K), median
  6 sessions.
- **Decision:** nothing in the indicator changes. A rule built on the evaluation finding would be a new round,
  written down first, tested on data it has not seen.

## For the user's psychology (descriptive, from round 14's files)

- The last trades don't predict the next: in 2022–26 the evaluation trade won 57% after a win, 55% after a loss,
  51–53% after 2 or more losses in a row.
- Losing streaks: 58% are one trade, 24% two, 10% three, 7% four or more. The longest was 11 (from Apr 9 2026,
  −$3,502). Nothing known at a streak's start predicts its length.
- Dry stretches: half end within 3 sessions, 1 in 10 lasts 19 or more. The longest was 412 sessions (Apr 2023 – Nov
  2024): break-even trading, and 25K evaluations started in it passed 36% against 49% at other times in 2022–26.
  Nothing known at the start tells a short one from a long one.
- Evaluations fail more often than they pass (25K: 41–44% passed, about 2.3–2.4 evaluations per pass). A losing first
  day: 23–27% passed; above $500 after 3 sessions: 77–81%.
- Nothing tested predicts winning per dollar risked: weekday, month, VXN, ADR, the score, the side, the trades before.

## Dec 8 2026: everything rerun, the code checked, website v40

- **Rerun:** `backtest/onr/rerun_all.sh FD LD VXN_CSV` runs every Reproduce block (54 steps, then the indicator's rebuild and the website's builders; about 25 minutes). On
  Dec 8 every committed result came out byte for byte the same, except 38 per-start run files that gained 8 month-18
  columns (their other values unchanged). `scale_sizes.py` and `drive_sweep.py` reuse saved runs, so to rerun them
  for real, point them at empty folders (README, "Everything rerun"). The data files rebuild identically from the user's parquet files.
- **One README mistake fixed:** the v39 Reproduce block ran `topstep_charts.py` without `ONR_RESULTS_DIR` /
  `ONR_RESULTS_SUFFIX`, so it read an old folder and stopped at its own check.
- **Code:** no errors (ruff pyflakes rules on 118 scripts; both Pine editions parse clean; `make_v276.py` rebuilds the
  indicator byte for byte; every quoted figure checked by `site_v39.py`).
- **Indicator:** still v2.7.6, unchanged.
- **Website v40** (https://claude.ai/artifact/88XNfz6hF39nrXEm1snxS6, a Data artifact whose page and datasets live in
  its store): a Research tab built by `backtest/onr/site_v40.py` (7 datasets; `site_v40/` holds the page and the
  manifest of all 46 datasets with their uploads).
- **Website v41** (Dec 10, same link): rounds 19 and 20 open the Research tab (`site_v41.py`, 5 new datasets checked a
  second way; harness passed on all 51 files; page, script and new files read back byte for byte).
- **Website v42** (Dec 10, same link): every test since the plan on the Research tab (adds round 15 and the other
  session's rounds 16-18 via `site_v42.py`, 1 dataset); `site_v39.py` / `site_v40.py` rebuild all 46 older files byte
  for byte, so every page is current; harness passed on all 52 files; page and new file read back byte for byte.

## Rounds 10–13 in one line each

- Round 13 (Dec 7): each trade against about 60 things known before entry. 6 confirmed, all volatility and all trade
  size in $; none per dollar risked. Nothing changes.
- Round 12 (Dec 7): MAE stops (a stop at the 90th percentile of winners' adverse excursion): less money everywhere.
  Keep the stops.
- Round 11 (Dec 6): the volatility envelope describes the session well but doesn't improve the trades.
- Round 10 (Dec 3): moving the stop to break-even: no.

## Rerun round 14 (about a minute)

```bash
cd backtest/onr
ONR_OD_K=0.05 python3 -I everything_scan.py DIR_WITH_NQFUT_AND_SPXUSD_NPZ VXN_History.csv results_mnq_dec2/results_all_r14
```

## Open items

- Nothing pending from the user after round 20.
- About Dec 2027: round 19's late-day momentum pick on the new sessions, unchanged; A09's paper-trade record.
- About Dec 2027: round 20's lead, the funded day legs on FOMC days, as a pre-registered test on the new sessions.
- About Dec 2027: round 15's 50K-evaluation long-only check on the new sessions (rule above).
- If the user reaches the Topstep 150K step while Topstep still doubles the caps for the daily loss limit: an
  indicator setting for the doubled payout cap.
- Optional, only if asked: an indicator "panel position" input; other markets (S&P 500, crude, gold against NQ) with a
  coin-flip baseline.
