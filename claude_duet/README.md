# Claude duet: hand-off write-up (Dec 7 2026)

For another Claude (or anyone) picking up this project from the session that ran rounds 10–14. Everything here is in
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

## Round 14 (the last round): everything against everything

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

- Nothing pending from the user after round 14.
- Optional, only if asked: an indicator "panel position" input; other markets (S&P 500, crude, gold against NQ) with a
  coin-flip baseline.
