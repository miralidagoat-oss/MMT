# ONR Book: independent review and MNQ backtest (2026-11-17)

Review of `indicators/onr_book.pine` (v1 as received, commit `77b0f72`), the v2.1 fixes and the v2.2 research round, with a Python replica of
the script's exact logic (`engine.py`, `account.py`, `portfolio.py`) run on 2011–2026 minute data and on real MNQ
futures, including several Lucid accounts side by side.

## Verdict

- **Rounds 72 and 73 (Jan 2 2027, the day after the US and Israel resumed their strikes on Iran): in wild markets the evaluations do as well as ever, a funded day is worth about half as much, size-free, and a war by itself makes no clear difference.** No rule changes.
  - Real wild years still made money: a year started in 2020 $9,725 with the normal plan and $6,798 with BUSY DAY, one started in 2022 $6,312 and $4,828; all starts $8,119 and $5,710.
  - A rest for funded accounts while VXN is above 26 passed its test, and it is **not** recommended: the test shuffled the market in blocks of 20 sessions, real wild stretches last up to 121, and in the real order of the days little of the gain is left.
- **Indicator v3.0 (Dec 31 2026): round 71's two orders are in, on the user's word, as a switch: BUSY DAY.** It is on when the file is new. On a funded Lucid 25K the panel then shows one trade at 6:35 AM, one order at 7:30 AM, when to cancel it, and nothing else. Switched off, every trade and every instruction is the same as in v2.9.
  - One year at your pace made $6,202 and $6,671 on average with it (Dec 2019 - Nov 2022, Dec 2022 - Nov 2026), the normal plan $7,142 and $7,912: untick it on days on which somebody can follow the market until 1:00 PM. *Indicator v3.0* below.
- **Round 71 (Dec 31 2026): for days on which nobody can look between 7:35 AM and 3:10 PM there is something better than ONR Morning v1: two orders in the morning, then nothing.** 6:35 AM one contract with a trailing stop of 0.25 of the range, 7:30 AM one stop order with a stop of 0.25 and a target of 0.5, cancelled at a last look before 10:00.
  - One year at your pace, average money: $5,541 and $6,194 (Dec 2019 - Nov 2022, Dec 2022 - Nov 2026). Morning v1 left alone after 7:35 makes $3,316 and $5,030, watched until 8:15 $4,908 and $6,123. This book with somebody there until 1:00 PM still makes the most, $7,142 and $7,912. *Round 71* below; in the indicator since v3.0.
- **Round 70 (Dec 31 2026): the friend's new indicator, "ONR Morning v1", for Lucid 25Ks. Its code does what it says, and the plan is simpler, but it makes 22 to 38% less than this book. It misses the rule, nothing changes.**
  - One year at your pace, average money: $4,462 against $7,142 (Dec 2019 - Nov 2022) and $5,954 against $7,912 (Dec 2022 - Nov 2026). The difference comes from the funded accounts: this book's second contract and its open end catch the big days, the friend's $500 target doesn't. In the evaluations the two are about equal (-15% and +15%).
  - Every year since 2011, one funded account that starts every day fresh: 15 of 16 years made money, $6,947 on average, 2015 lost $7,098. This book's plan, counted the same way, made money in all 16, $12,457 on average. *Every year of ONR Morning v1* below, and on the website (v48) with every trade.
  - The friend's own engine had the same order on Dec 30. Six mistakes in its code or its instructions; on a 1-minute or 5-minute chart only one of them can change a trade, a balance typed in between 6:35 and 7:30. *Round 70* below.
- **A data error of mine, found on Dec 30 2026 by comparing the user's chart with my numbers:** Yahoo's Nasdaq bars change to the next futures contract in the middle of the session of Dec 14. That day looked 229 points smaller than it was, and the average range came out 16 points too small in everything written from Dec 15 on: 553 points after Dec 21, not 536, and 544 after Dec 30, not 527.
  - The indicator on the chart was right all along. The backtests end on Nov 20 and aren't touched. *A data error on Dec 14* below.
- **Indicator v2.9 (Dec 30 2026): the closer stop of round 69 is in, on the user's word ("Add it"), for a funded Lucid 25K only.** A funded 25K, at Lucid and at Topstep, now skips the 3:10 PM trade without a switch. No other account's trades have changed. *Indicator v2.9* below.
  - Every trade, every row of the panel and every instruction was checked against a second calculation: 61,829 trades of 31 settings and 42,483 comparisons of the panel, 0 differ.
- **Round 69 (Dec 30 2026): a closer stop instead of no trade in a funded Lucid 25K passes. In the indicator since v2.9.**
  - This book skips a trade whose stop no longer fits into the day's money, and gives an account up below a cushion of $200. The friend's rules for its one-order version put the stop closer instead. Its full version does the same, down to a cushion of $75 (confirmed on Dec 30), and that explains most of the gap between the two engines.
  - One year at your pace, average money: +12% / +14% (Dec 2019 - Nov 2022 / Dec 2022 - Nov 2026), +10% / +11% with a quarter of the edge gone. Fewer histories end below zero, and payout 2 comes 4 to 9 sessions sooner. The closer stop alone loses money; it needs both parts. With every fill 0.5 or 1 point a side worse the gain stays +10 to +17%. The friend's engine finds it too, from 2014 on.
- **Indicator v2.8.1 and website v45 (Dec 30 2026): the panel's "Next step" only names trades the account really takes, and the website's funded day has no 3:10 PM trade any more.** No trade has changed. Replaced by v2.9 and *Website v46* the same day.
- **Round 68 (Dec 30 2026): one order a day until the second payout? It misses the rule, but one part of the friend's version holds: Lucid 25K funded accounts do better without the overnight trade.**
  - After 12 months, two evaluations a month: the whole book $4,941 / $5,426 on average (Dec 2019 - Nov 2022 / Dec 2022 - Nov 2026), one order a day $5,263 / $4,743, the whole book without the funded overnight trade $5,854 / $7,107.
  - In the whole three-year plan too: without the overnight trade in funded Lucid 25Ks the average is 6.5% / 12.8% higher, and 15.2% / 9.1% of the histories end with a loss instead of 19.5% / 16.2%.
  - The indicator does it by itself for a funded 25K, at Lucid and at Topstep (v2.9). The bigger accounts keep the overnight trade.
- **Round 67 and indicator v2.8 (Dec 23 2026): round 66's plan is the plan now, the bigger accounts are paid later, and the indicator does both.**
  - A mistake of the plan itself: it took every payout as soon as allowed, which left the big accounts without a cushion. From step 3 on each account now keeps its whole maximum loss after a payout. $171,589 on average in three years instead
    of $140,259, 17.5% of the histories end with a loss. With a quarter of the edge gone $89,656 instead of $71,210, 36.1%.
  - Ask for a payout at: Lucid 25K and Topstep static 25K $1,000, Lucid 50K $3,600, Topstep static 100K $8,000, Lucid 150K $6,850, Topstep static 150K $10,800.
  - TradingView's free plan shows CME futures 10 minutes late. How to trade on time without paying: *Indicator v2.8* below.
  - The indicator's trades equal the backtest's: 57,319 trades of 29 settings, 0 days differ.
- **Round 66 (Dec 23 2026): the best firm you can also trust is Lucid, where you already are; the new plan has two other accounts at Topstep.** All of it on one page, with the months at all 44 firms: `results_mnq_dec2/results_r66/plan_and_firms.html`.
  - Four firms pass a check of age, counted payouts, complaints, reviews and rules: Topstep, Lucid, Tradeify, My Funded Futures. $1,000 at Lucid alone makes $72,753 on average in three years, at the others $6,384 to $33,473. Lucid is only 20 months
    old; Topstep, the plan's second firm, has the longest record.
  - New plan: Lucid 25K → Topstep static 25K → Lucid 50K → Topstep static 100K → Lucid 150K → Topstep static 150K. $140,259 on average instead of $121,199, 17.6% of the histories end with a loss instead of 17.8%. With a quarter of the edge gone $71,210 instead of $60,206, 36.1% instead of 35.9%.
  - On average: first payout in month 1.9, $10,000 in month 12.7, $30,000 in month 17.5, $100,000 in month 24.5 (95, 83, 80 and 66 of 100 get there within three years).
  - Last step, not before month 14 and only with $30,000 spare: Tradeify's Select 300K, +8 to +12% in the careful reading. Its rules on overnight trades and bots must be cleared with its support first.
  - The user took it on Dec 23 2026 (*Round 67*). The forward test is unchanged.
- **Round 65 (Dec 23 2026): the strategy at 42 other futures prop firms. Only Boxcar beats Lucid as your first purchase, and only if it pays.** 472 account types went through each firm's own rules
  and prices, 133 plans were tried as your first purchase. All firms on one page: `results_mnq_dec2/results_r65/all_firms.html`.
  - Boxcar's Flex 25K has Lucid Flex's rules, costs $45 instead of $50.30 and allows five payouts an account. Bought first, 10 to 13% of the 3-year histories end with a loss instead of 16 to 20%.
  - It opened on Sep 28 2026 and has no audited payout record. If it refused your first payout, 32 to 40% would end with a loss. So keep buying Lucid, and look at Boxcar again at the end of
    February. Waiting is cheap: with a switch then instead of today it is 12 to 14% instead of 10 to 13%, if it pays.
  - The most money per $1 of fees: FTMO Futures, Goat Funded Futures, Funded Family One, FunderPro, Topstep. A few accounts that live for years make most of it, and most of these firms have rules or a record that speak against them.
  - A third firm can come later, from about month 14 with $15,000: 19 plans of 14 firms pass a weaker test. Leads only; nothing to decide now.
- **Round 64 (Dec 23 2026, for information): what makes more, and what costs the most.** Missed trades cost by far the most: one in ten takes
  14% off the average 3 years, never being there in the morning takes all of it.
  - The 7:30 AM orders must be in at 7:30: 35% of those trades fire within 5 minutes. When you are late, up to 15 minutes in the morning and an hour at 3:10 PM,
    still take the trade, at the market price.
  - Worth the most later: Topstep's daily limit from its 50K step on (+27%; since round 66 the plan uses Topstep's static accounts there instead), the evaluation fees off your taxable income (+18%), and a third firm with Lucid's
    rules, if the edge holds (+42%). A bot pays for itself if it saves you one trade in 38.
- **Round 63 (Dec 22 2026): your $1,000. One Lucid 25K evaluation every 7 trading days, at most 19 from your own money, and payouts pay first.** 63
  other ways to use it were tested and none passes the rule; you chose payouts first, which missed it by a little.
  - Until the first payout nothing changes. After it, 30% of every payout goes aside for tax and the rest buys the next evaluation whenever it is
    $90 or more. Your own money only steps in when it is less.
  - With the edge of 2019-26 a typical 3 years make $119,737, and 17.8% of the histories end with a loss (your own money first: 21.8%). With a
    quarter of the edge gone it is $30,920 and 35.9%, with half gone a lost $876 and 60.8%.
  - My first figures for small limits were wrong, mostly too low: the simulated business stopped buying when your own money was used up, even
    with a payout in hand. The advice for every limit is the same.
- **Why a typical 3 years was about $239,000 before Dec 22 2026 and $119,737 after it ($175,417 since round 67):** the strategy's trades are the same. Topstep's two rules take
  about $116,000, the old way of calculating (one good path instead of many) $44,000 and your $1,000 limit $13,000. See *Why the 3-year figure fell*.
- **Everything checked again (Dec 22 2026): the indicator, the backtest and the plan's code hold. Some of my answers did
  not.**
  - On a funded account the first-hour orders go on both sides only when there was no drive. After a drive, only on the
    drive's side.
  - At today's range (536 points a day) a funded Lucid 25K takes one trade a day, the first that shows up.
  - The plan's worst case was too rosy: on 2,000 reshuffled histories the worst tenth makes $23,248 in 3 years, not about
    $124,000. See *Everything checked again* and *Your trading day*.
- **Round 60 (Dec 22 2026): how to scale. Buy evaluations as fast as the money you can lose allows, and Topstep's 50K and
  150K with its daily loss limit.**
  - With $5,000 you can lose, buy a Lucid evaluation every 3 trading days instead of 7. With $3,000 every 5. With $2,000 or
    less stay at every 7.
  - With a pocket that always pays again, every 3 instead of every 7 lifts the typical 3 years from $132,570 to $158,906. With a
    hard limit of $1,000 (every 7, payouts first) they are $119,737, and 18% of the histories end with a loss.
  - Every 3 days with a quarter of the edge gone makes $79,583, with half gone $18,519, with none it loses $4,049.
  - The prop firms level off at about $75,000-100,000 a year. Getting really rich takes your own money compounding outside
    them, and an edge that lasts.
- **Topstep's new rules (Dec 22 2026): the website's $69,077 a year can't be bought as shown any more.**
  - Since Dec 16 only 5 Combines a month can be bought without the daily loss limit, 20 with it.
  - With the limit the same setup keeps most of its income ($67,760 against $82,706 on the rebuilt data); without it,
    $35,415.
- **Round 62 (Dec 22 2026): what your own money should buy first. Twenty orders, none passes: the Lucid 25K stays first.**
- **Round 61 (Dec 22 2026): gold's night range breakout and six Nasdaq rules in your accounts. None is worth adding.**
- **Round 59 (Dec 22 2026): 683 strategies from all over the web, 49,460 tests. Almost nothing works after costs.**
  - 17% of the versions made money in 2011-22, 24% in 2023-26, 10% in both.
  - The best survivor is gold's night range breakout: 13 of 16 years up on spot prices, and the same result on real
    futures since July 2024.
- **Website v43 (Dec 22 2026): it opens with your trading day and your $1,000 step by step, Research lists every correction, and Pictures shows
  every page as a picture.** See *Website v43* below.
- **Round 58 (Dec 17 2026): the funded drive as a simple bracket instead of the pyramid fails badly; the pyramid stays.**
  - In your plan (corrected rebuilt data, Dec 22), the typical 3 years fell from $283,950 to $81,435, and broke rose from
    2.0% to 12.7%.
  - The pyramid's add and trailing stop are what catch the big trend days that pay for the drive.
- **Round 57 (Dec 14 2026): skipping the 09:35 drive in a pullback fails, so nothing changes.**
  - A pullback here means the S&P is 5% or more below its 60-session high.
  - Evaluations: on the years the idea hadn't seen, fewer passes per 100 sessions. Scores were 0.871 (2011-16) and 0.883
    (2017-19), where 1.05 was needed.
  - Funded accounts: the drive was weaker in pullbacks in all four periods, but not clearly (t +1.18, where 2.0 was
    needed). On your MNQ file it still made money in them.
- **The broken-meter (updated Dec 30 2026): at 0 of 2.203, so keep going.**
  - It watches the book's daily result and updates after every session. Its stop line is set so a working strategy
    trips it only once every 5 years.
  - If the edge were gone, it would most likely trip within about 8 months (median 177 sessions). If the strategy had
    turned into a loser, within about 4 months (median 87).
  - Since Nov 20 the book made +5.62 ADR units in 27 sessions (+0.208 a session, against +0.065 in the backtest). Dec 17
    alone was +3.09 of that.
- **Round 56 (Dec 14 2026): sorting ONR's trades by signal strength changes nothing.**
  - Only the overnight trade's edge grows with its signal. The strong third beats the weak third in all four periods
    (t +2.52); the drive and the IB don't.
  - In your plan, both uses lose money: skipping weak signals (median −$11,554 per start) and sizing by strength
    (median −$24,104, broke 4.9% instead of 3.4%).
- **Round 55 (Dec 14 2026): 126 rules driven by non-price information find nothing.**
  - The sources: the options market, CFTC positioning, rates, credit and the dollar, Bitcoin's weekend, and scheduled
    flows.
  - Only 2 rules reach t ≥ 2 on 2011-18 (best +2.05), against the luck filter's 3.19.
- **Round 54 (Dec 14 2026): the strategy factory finds nothing.**
  - 600 mechanisms (25 entries × 6 conditions × 4 exits) on 6 markets, 3,600 tests in all.
  - Only 11 reach t ≥ 2 on 2011-18, where luck alone gives about 82: costs push almost every simple mechanism below
    zero.
  - The closest are the Nasdaq morning momentum ONR already trades, and a weak gold Asian-range breakout.
- **Round 53 (Dec 14 2026): eight strategy families never coded here (305 settings) find nothing.**
  - The best design t was +2.50, against the luck filter's 3.54.
  - Closest out of sample: the pre-FOMC drift, flat on 2011-18 and t +2.11 on 2019-26.
- **Round 52 (Dec 14 2026): a second book around the noise area, built from entire other strategies, fails.**
  - Of 2,540 strategy settings and six published strategies, only 8 had an edge on 2011-18.
  - The one sleeve the build added, a crude-oil opening-range breakout, lost money after 2019 and cut the book to
    +0.29, against +0.86 for the noise core alone.
- **Round 51 (Dec 14 2026): the noise area as its own book fails step 1.**
  - On the Nasdaq it is a real and lasting edge: positive on 2011-18 and on 2019-26 (+0.68 tuned, +0.90 at the paper's
    setting).
  - It does not carry to the S&P, gold or crude, so the book is the Nasdaq sleeve alone, short of the 1.0 bar and of
    ONR's +1.86.
- **Round 50 (Dec 14 2026): more sleeves on N1's quiet sessions fail, and so does tuning its band.**
  - They make evaluations faster everywhere, and 2022-26 looks good for every version.
  - On 2017-19 and 2011-16 the extra trades lower the pass rate, so nothing passes all four periods.
  - N1 stays a lead in the forward test.
- **Round 49 (Dec 14 2026): no evaluation version shortens dry stretches without costing money, and your flip idea
  loses.**
  - As now, about 40% of sessions sit inside a dry stretch: 15 or more sessions with no evaluation passing, 4-5 a year.
  - LucidPro cuts these by a third to two thirds, but it makes much less in your plan.
  - Flipping to the inverse in a dry stretch made less money in every version.
- **Round 48 (Dec 13 2026): using the trade profile fails again, and nothing changes.**
  - A no-progress exit in the evaluation passes some evaluations more often, but it makes all of them slower, and no
    version qualifies.
  - ADR trailing stops cut the funded overnight trade's profit in most periods.
- **Round 47 (Dec 13 2026): no sign the book is broken.**
  - The trades made money over the 14 new sessions: +1.45 ADR units, better than 62% of such stretches.
  - That came after a hot autumn: the 60 sessions to Nov 20 beat 97.8% of 60-session stretches.
  - The 0-of-10 evaluations is a run of failed starts that happens about 3 times a year.
  - A hot stretch says nothing reliable about the next one: there is no memory day to day or month to month.
  - Fourteen sessions cannot tell either way; that takes about 1.8 years.
- **Rounds 45-46 (Dec 12 2026): sizing each funded day by the account's state makes your plan far worse.**
  - Method: dynamic programming, first for payouts per account, then for payouts per slot.
  - Result: $13k-$46k against $238,845, so the plan's sizing stays as it is.
  - Their first write-up said the book's results come in streaks. Round 47 found no reliable streaks, so that reason is
    withdrawn and the cause is open.
- **Round 44 (Dec 12 2026): seven published strategies, run as their papers state them under Lucid's rules, all fall
  short of a 0.8 Sharpe after costs (best: the noise area +0.67 on 2019-26); your book's three legs together make +1.86
  on 2019-26 (+0.39 / +0.12 before 2019). See *Round 44*.**
- **Rounds 42-43 (Dec 12 2026): no change to the funded accounts beats the plan as it is (bigger, smaller,
  cushion sizing, minimum payouts, extra legs), and a today's-market hunt (2019-22 picks, 2023-26 test, 11 markets)
  found nothing that passes; closest: the Nasdaq 60-minute opening breakout (t 1.59 on 2023-26). See *Rounds 42-43*.**
- **Rounds 40-41 (Dec 12 2026): under Lucid's rules only, about 7,400 settings on 11 markets (indices, gold, crude,
  currencies, silver) and every bar size from 1 to 60 minutes found nothing that beats luck on 2011-18 and holds on
  2019-26; see *Rounds 40-41* below.**
- **Rounds 24-39 (Dec 11-12 2026): the "do not stop" series; two ideas pass the evaluation race, and both make less in
  your plan; the indicator stays v2.7.6.** You asked to keep going until something works, on anything at all.
  - The ORB leg inside the evaluation passes far more often (Lucid 25K 78% / 65% / 56%), but 6-9 times more slowly.
  - Tight brackets with more contracts (120 settings) found nothing.
  - A LucidPro evaluation (no consistency rule) traded with the whole target passes as often and twice as fast (25K:
    45.5% against 43.6% on 2022-26, at 1.8x the passes per day). But LucidPro's funded payout rules and higher price
    make your plan earn far less: $169,387 against $238,845 your way (Flex until the first payout), broke 21.5%.
  - Flex with the 50% add-on passes slightly more and faster at 25K, but the extra $10 per evaluation costs more than
    it saves: $219,838 against $238,845, broke 17.6% against 3.4%.
  - The S&P (MES) instead of NQ passes less often; holding the overnight trade to 16:00 nearly qualified and makes
    less in your plan; evaluations started after a loss pass more often, but waiting for those days costs more time
    than it gains; a CPI news rule changes nothing; three simple new day trades (round 33) and new entries (pullback limits, the pre-market move, round 34) do not
    qualify; volume rules (round 35, the first rules here that use traded volume) do not qualify either.
  - Closest so far (round 36): adding round 7's noise-area breakout on sessions the evaluation would sit out passes the
    race on 2019-22 and 2022-26 and makes $260,344 typical in your plan against $238,845 (information only), but it
    fails on the untouched 2017-19 NQ years and on the 2011-16 CFD years (round 37), so it is a lead, followed on new
    sessions in the forward test with the two earlier leads.
  - The three leads together (round 38) do worse than N1 alone: N1 + the failed-drive reversal makes $234,597, N1 +
    the drawdown start rule $261,450 but 3.9% broke, all three $224,772 and 6.3% broke; none holds in all four periods.
  - The six profitable strategies never run in today's race (round 39: A09, PDL, late-day momentum, the 60-minute ORB,
    the overnight-level failed breakout, the Williams breakout) do not qualify either: A09 in place of the drive passed
    51.2% on 2019-22 and then 42.3% / 36.4% / 38.0% in the three later checks.
  - Your plan needs cheap passes, and your $50.30 Flex 25K evaluation as traded now is still the best found (about
    305 candidates across rounds 21-39). A cheaper evaluation does help a little: at $45.50 instead of $50.30 the
    typical 3 years is $243,476 and no start goes broke. See *Rounds 24-39* below.
- **Round 23 (Dec 11 2026): 15 different strategies in the evaluation race; none beats the book's evaluation trade;
  the indicator stays v2.7.6.** You meant a different strategy. `PREREG_R23.md` fixed 15 before any run, each on the
  same race:
  - 6 published rules: always long, gap fade, time-series momentum, intraday momentum at 10:00, turn of the month,
    short-term reversal;
  - 3 hybrids with the overnight trade;
  - 6 machine-learning models of the race's own outcome (triple-barrier labels and meta-labeling).

  The results:
  - No published rule beats the book in any period.
  - The pick on Dec 2019 - Nov 2022 (the overnight trade, else 10:00 momentum: 50.9% passed against 40.9%) fell to
    36.3% against 43.6% on Dec 2022 - Nov 2026, and 31.8% against 40.1% on NQ 2017-19.
  - The models predict almost nothing about the day's side. Their strictest filter passed 55.7% on 2022-26 but is 4-5
    times slower.

  See *Round 23* below.
- **Round 22 (Dec 11 2026): a race-optimal evaluation from the gambling and drawdown literature fails too; the
  indicator stays v2.7.6.** You asked for another mechanism built on the same race. `PREREG_R22.md` fixed 29
  candidates before any run:
  - 25 policies solved exactly on a model of the race from Dec 2019 - Nov 2022, choosing in every state the stop, the
    target, and whether to take each kind of signal;
  - 4 Grossman-Zhou rules (stop in proportion to the cushion).

  The results:
  - The one policy that qualified on Dec 2019 - Nov 2022 (45.1% passed against 40.9%, and faster) failed on Dec 2022 -
    Nov 2026 (44.5% against 43.6%, 9% slower) and on NQ 2017-19 (38.1% against 40.1%).
  - Bold play (risk nearly the whole cushion; any loss ends the evaluation that day) makes 24-41% more passes per 100
    sessions in every period, at a 1-4 point lower pass rate. In your plan it makes far less: $181,934 against
    $238,845 typically over 3 years, and year 1 $2,528 against $7,011.
  - With round 21 (calmer evaluations: year 1 up, 3 years down in most starts), your evaluation sits where your plan
    makes the most. See *Round 22* below.
- **Round 21 (Dec 11 2026): no better way to pass the evaluation; the indicator stays v2.7.6.** You asked for a better
  way to pass the evaluation. `PREREG_R21.md` fixed 54 settings before any run: which trades the evaluation takes (as
  now; the 09:35 drive only; as now, else the 10:30 IB breakout), its drive threshold (0.05 as now, 0.10, 0.15) and
  smaller bracket caps (stop x0.75 or x0.53, target x0.84). A Lucid 25K evaluation was started on every session, at
  0.75 tick.
  - None qualifies on Dec 2019 - Nov 2022: every setting that passes 2+ points more often than yours is slower. Yours
    passes 40.9% / 43.6% / 40.1% (Dec 2019 - Nov 2022 / Dec 2022 - Nov 2026 / NQ 2017-19), about one pass every 15
    to 16 sessions of one slot.
  - The simplest lead, the drive threshold at 0.10 in the evaluation only, passes 43.7% / 54.0% / 47.9%, and fewer
    evaluations are over within 5 sessions (28.7% / 29.5% / 24.1% against 44.2% / 44.8% / 37.9%). But it makes
    19-28% fewer passes per 100 sessions. In your plan (for information) year 1 is higher ($9,295 against $7,011),
    but over 3 years 126 of 205 start dates make less, by a median $9,102. Smaller stops pass up to about 50% but cut
    the speed by about half: with the smallest one the typical start makes $69,961 less.
  - Rounds 3, 16 and 17 and the smaller-risk test found the same thing: your plan pays for the evaluation's speed. Not
    adopted. See *Round 21* below.
- **Starting bigger (Dec 10 2026): about $10,000 in the business makes year 1 a big year in the backtest, but that
  money dips hard first.** You asked how much you need to start with to be making big money already. Your plan's year
  1 is small ($7,011 typically after tax and after paying back your pocket, at 0.75 tick) because it reaches the 150K
  accounts only around month 13. `startbig.py` starts the same plan on day one at Lucid + Topstep 50K or 150K with
  $4,000 to $50,000 in the business (205 starts, 36 months, 0.75 tick):
  - $10,000 at 50K (the plan's steps reach 150K in about two weeks): year 1 typically $74,099, years 2 and 3 $169,311
    and $179,132, 3 years $423,618. None of the 205 starts went broke or lost money over 3 years.
  - $20,000 at 150K: year 1 $112,757, 3 years $519,653. Past $30,000 year 1 hardly grows.
  - The start money dips first: with $10,000 by $5,944 in a typical start, and to almost nothing in the worst. 21 of
    the 205 starts were down at the end of year 1.
  - With your $3,000: opening 50K accounts at once made less and ran dry more often (8.8% to 17.1% broke). All
    $3,000 in on day one under the plan's rules made $35,113 in year 1, but 1 start in 5 needed more pocket money (up
    to $1,861 more). See *Starting at 50K with your $3,000*.
  - The car (a used 2024 M240i, about $45,000 with tax and fees): month 17.6 typically on your plan, 8.7 with $10,000
    at 50K, 5.5 with $20,000 at 150K. Keeping $40,000 in the business after it (2-3 months later) leaves the plan as
    it was in all but 0-2 of 205 starts. See *The car*.
  - 2 Lucid 50K a month instead of your 3 Lucid 25K: made less in about 2 starts in 3 (typically about $26,000 less
    over 3 years); your plan's pace stays. See *Starting with 2 Lucid 50K a month*.
  - Faster on about $200 a month: 4 Lucid 25K a month ($201.20 at most) beat your plan in 128 of 205 starts
    (Topstep 150K at month 11.1 against 12.7; 4.4% broke against 3.4%). Letting the business buy at full speed made
    it run dry far more often. See *Faster on about $200 a month*.
  - A used McLaren (about $100,000), with $40,000 kept in the business after it: month 24.3 typically on your plan
    (not within 3 years in 14 of 205 starts), 15.4 with $10,000 at 50K, 12.3 with $20,000 at 150K. See *The McLaren*.
  - The very first evaluation hardly decides a run: 12 of the 21 best runs failed theirs, and all 21 started in
    2020. See *The very first evaluation of the best runs*.
  - The M240i on a loan ($5,000 down, 60 months at 13.95%, $929.69 a month): month 17.0 typically on your plan with
    $40,000 kept in the business after the down payment (paying cash: 20.5). See *The M240i on a loan*.

  See *Starting bigger* below.
- **Website v41 and v42 (Dec 10 2026): every test since the plan is on the Research tab, and every other page is
  current.**
  - v41 added rounds 19 and 20.
  - v42 added round 15 and the other session's rounds 16 to 18, and rebuilt all 46 older data files from today's
    results: each is identical to what the site serves.

  See *Website v42* and *Website v41* below.
- **Round 20 (Dec 9 2026): skipping the day trades on Fed decision days fails its test; the indicator stays v2.7.6.**
  Your evaluation took a full loss on Dec 9, an FOMC statement day. The indicator never skipped those days; its one
  news rule only skips the evaluation's overnight trade into 08:30 news. On your MNQ file the 09:35 drive had lost on
  FOMC days (12 of 32 won, -$5,927 at the Lucid 25K bracket), but that was found after the loss. So `PREREG_R20.md` set
  the bar before any new result:
  - the untouched NQ years (Jan 2017 - Jun 2019) had to show the same losses;
  - no evaluation's pass rate could fall;
  - the plan could not do worse.

  The results:
  - On the untouched years the drive made money on FOMC days: 8 of 14 won, +$573. The funded day legs lost there too:
    -$433 at 1 MNQ over 46 trades, in every year (p 0.06).
  - On your MNQ file the skip raised every evaluation's pass rate in both halves. But the plan's 52 held-out starts did
    worse: the median fell from $236,214 to $230,706, and 3.8% went broke against 1.9%.
  - Two of the three rules fail, so nothing changes. A skip in funded accounts alone is a lead, not a result. See
    *Round 20* below.
- **Round 19 (Dec 9 2026): a grid search of 10,707 settings found nothing that beats or joins the book; round 18's one
  candidate holds up on your MNQ file but is not proven.** You asked for a huge search for strategies that beat the
  current legs. `PREREG_R19.md` fixed 13 families before any result: 9 new legs (momentum and reversal at every time of
  day, opening ranges, prior highs and lows, VWAP, bar patterns, overnight ranges, calendar events, NQ against the
  S&P 500, the afternoon range) and new versions of the overnight trade, the IB, the drive and the ORB leg.
  - No new leg passed round 7's five tests on 2023-26, no version of the book's legs beat the leg as built, and no
    family passed Benjamini-Hochberg: nothing goes to the accounts and nothing changes. The ORB leg as built was its
    own family's best.
  - Near miss: late-day momentum (the day's move at least 0.2 ADR at 15:00, traded 15:00-15:30) passed four tests and
    missed t >= 2 by 0.03. Watch list only: the same rule, unchanged, on the sessions after Nov 20 2026.
  - Round 18's A09 (another session's search; a fair-value-gap retrace with the day's direction), rerun on your file:
    again the only one of 252 rules past its guard (t 3.45), and as a funded add-on it passes round 18's account rule in
    Lucid 50K, Topstep 50K and Topstep 150K. A separately written version matches all 1,718 trades. It was picked on
    these same years and its one untouched year made a fifth as much: paper-trade it before adding it. The indicator
    stays v2.7.6. See *Round 19* below.
- **Round 17 (Dec 8 2026): three new components and two trades a day in the evaluation; one Topstep 50K funded set
  passes, but not because of the new parts, and it changes nothing in your plan.** `PREREG_R17.md` fixed one setting
  each before any run: SMT (NQ makes a new RTH high or low on a bar closing 10:05-15:00 while ES does not, faded), PDL
  (a close beyond the prior RTH high / low, followed), MID (a close beyond the 11:30-13:25 range after 13:30) and x2 (the
  evaluation takes the overnight trade and then the day's first RTH trigger). Only sets holding one of them were
  searched (351 evaluation, 896 funded).
  - Alone, per contract: SMT +$0.99 / -$6.29 a trade (A / B), PDL +$9.40 / +$8.00, MID +$8.49 / -$7.67.
  - No evaluation pick passes, x2 included: each passes more often in half A and less often (as a share) in half B.
  - Topstep 50K funded on+pyr+ib+F1+F3+MID passes (+$23,700 / +$15,000 a year vs bands $9,000 / $6,800, also at 1
    tick), and so does it with the evaluation pick. But MID lowers half B against book+F1+F3 (pools $91,814 vs
    $98,646 a year, looked at after the rule): the gain is round 7's F1 and F3, which round 16's pick rule passed over.
  - In your plan it moves the 3-year median by -$2,100 / +$100 (his order) and -$10,200 / -$1,500 (Tradeify year 2).
  - On the rebuild, the second sleeve search on the same years; nothing is blind. The indicator stays v2.7.6.
- **Round 16 (Dec 8 2026): sleeves for the evaluation and the funded accounts searched as a set; one pass, on the
  rebuild only, and it does not carry through your plan.** You asked for an edge "as a set of sleeves, exactly like ONR
  (different strategies for the eval and different for the funded)". `PREREG_R16.md` fixed the search before any run:
  31 evaluation sets from {on, od, F9s, B1, F3} and 127 funded sets from {on, pyr, ib, F1, F3, F9s, B1}, picked on
  Dec 2019 - Nov 2022 per account type and judged in the pools in both halves against 8 placebos.
  - No evaluation set beats the book's (overnight, else the 09:35 drive) in any account type.
  - One funded set passes: Topstep 150K funded accounts trading the book plus the ORB leg, the noise area and your
    0.67 sigma break (+$95,000 to +$102,000 a year in the pools in both halves, noise band $12,500 - $28,000, also
    at 1 tick). Lucid 25K / 50K and Topstep 50K: nothing passes.
  - In your plan (friend_ladder8, descriptive) it moves the 3-year median by +$21,000 or -$14,000 (with Tradeify)
    and makes the worst starts about $22,000 - $26,000 worse: Topstep 150K comes in only around month 12.
  - On `prep_fresh.py`'s rebuild, not your MNQ file; nothing here is blind. The indicator stays v2.7.6. See *Round 16*.
- **Round 15 (Dec 8 2026): one firm option worth taking at 150K; nothing for the indicator.** You asked for realistic
  recommendations and for every strategy idea to be backtested. The published strategies the research found are round
  7's (only the 5-minute ORB helped in the accounts: it is the ORB leg). Four new ideas, pre-registered in
  `PREREG_R15.md`, were run at 0 and 1 tick:
  - Topstep's daily loss limit at checkout, which doubles the XFA payout cap: worth taking at 150K (the same trades,
    the cap $5,000 → $10,000: +$6,662 to +$16,847 a year and a better worst 12 months in every case), not at 50K (its
    $1,000 limit cuts the day's trades: about $13,000 a year less since Dec 2019). **Out of date since Dec 16 2026: take it at
    50K too, because without it only 5 Combines a month can be bought. See *Topstep's new rules*.**
  - Lucid's daily loss limit: not free by the count written before the test, because the evaluation's stop sits right
    at the limit and 1 tick of slippage ends $0.50 a contract past it. Every larger overshoot came from the limit-down
    nights of Mar 9 and 16 2020. Keep it on your accounts.
  - The overnight trade longs only: no for funded accounts (worse at Lucid, no better than random skips at either
    firm) and for 25K evaluations. 50K evaluations passed the rule, but in-sample: checked again after a year of new
    sessions.
  - Starting an evaluation only after a weak 5 sessions: no (33–39% fewer passes for the time).
  - The indicator stays v2.7.6. See *Round 15* below.
- **Everything rerun, the code checked and the website updated (Dec 8 2026; website v40).** You asked for the website
  updated, everything run again, and every error and mistake checked.
  - Your data: `NQFUT.npz`, `NQFUT_V.npz` and `SPXUSD.npz`, rebuilt from your two parquet files, came out identical,
    array for array.
  - Every result: the README's Reproduce blocks (now one script, `rerun_all.sh`) were rerun in place: 54 steps.
    Every committed result file came out byte for byte the same, except four run files (`forecast2_runs.csv` and three
    pause `*_runs.csv`) that now carry 8 month-18 columns the code has written since Dec 2; every value they already
    had is unchanged. The two studies that reuse saved runs (the account sizes and the drive sweep) were also rerun
    from empty folders: the same, except the drive sweep's 34 per-start ladder files, which gained the same 8
    columns.
  - One mistake, in this README: the v39 Reproduce block ran `topstep_charts.py` without `ONR_RESULTS_DIR` and
    `ONR_RESULTS_SUFFIX`, so it read the old `results_topstep/` folder and stopped at its own check. With them it passes
    and gives the committed files. Fixed.
  - The code, no errors: ruff's pyflakes rules on all 118 Python scripts found no undefined name, syntax error or
    redefinition. 25 leftovers (13 unused imports, 11 unused variables, 1 f-string without a value) change no result,
    and the 84 helper functions defined inside loops are each used inside their own loop. Both indicator editions parse
    with no undeclared, reassigned or doubly declared name, and a line-by-line read found no error. `make_v276.py`
    rebuilds both from v2.7.5 and the rerun results byte for byte, and `site_v39.py` confirms every figure they quote.
  - The indicator stays v2.7.6: rounds 10 to 14 changed nothing.
  - Website v40 adds a Research tab: rounds 10 to 14, the evaluation trade's losing streaks, dry stretches and next
    trades, and how an evaluation's start goes (7 new datasets, `site_v40.py`). See *Everything rerun and the website
    v40* below.
- **Everything against everything (round 14, Dec 7 2026): nothing to act on; one weak evaluation finding.** The test
  was pre-registered in `PREREG_R14.md`. Every measure of the book was correlated with every other: the five trade
  sets (sizes, lengths, $, how they ended, entry and exit times), Lucid 25K and 50K evaluations started on every
  session, the evaluation trade's and the funded book's dry stretches, and the evaluation trade's losing streaks.
  - 2,553 pairs. 953 passed the screen in 2019–22, where about 124 would pass by chance. 608 held up in 2022–26.
  - Nearly all of the 608 are built in: a long trade is a time exit, a deep dry stretch is a long one, a failed
    evaluation had a deep drop.
  - 89 were something known in advance predicting a size-free outcome. 84 are about a trade's range, length and how
    it ended (its bracket hit or the clock), not whether it wins: high VXN, an overnight long and a high score all
    come with wider nights, more brackets hit and shorter trades. 2 say a high ADR makes an evaluation take longer.
  - The ones about winning:
    - the overnight evaluation trade's longs won 68% / 57% of the time and its shorts 47% / 42% (2019–22 / 2022–26),
      but the $ difference did not hold in 2022–26;
    - a Lucid 25K evaluation started after a strong 5 sessions of the evaluation trade (above +$534) passed 32% /
      37% of the time, and one started after a weak 5 (−$206 or less) 47% / 51%. The 50K showed the same
      but missed the bar on the test that allows for overlapping evaluations, so this one is weak.
  - Nothing known at the start of a dry stretch or a losing streak predicts its length or depth.
  - Nothing in the indicator changes. See *Round 14* below.
- **A correlation scan of the book's trades (round 13, Dec 7 2026): nothing to act on.** The test was pre-registered
  in `PREREG_R13.md`. Every trade of the evaluation (overnight and drive) and of the funded legs (overnight, pyramid,
  IB) was checked against about 60 things known before its entry: weekday, month, FOMC, options expiry, holidays, ADR,
  VXN, trend, the score and its 14 parts, streaks, drawdown, volume and side.
  - 255 pairs were tested. 40 passed the screen in 2019–22, where about 13 would pass by chance. 6 held up in
    2022–26, all volatility: the ADR or VXN with the pyramid, the IB and the evaluation drive.
  - All 6 are about the trade's size in dollars, not whether it works:
    - the funded stops are in ADR, so a high ADR makes every trade bigger, win or lose;
    - the evaluation bracket uses fewer contracts at a high ADR, so a target nets a few dollars more after
      commission.
  - Per dollar risked (the evaluation trade: $ rounded to $25), every one of them is gone. On that measure, none of
    the 42 pairs that passed a screen held at p < 0.05 in both halves.
  - Nothing in the indicator changes. See *Round 13* below.
- **MAE stops (round 12, Dec 7 2026): no.** The test was pre-registered in `PREREG_R12.md`. MAE (maximum adverse
  excursion) is how far a trade went against you before it closed.
  - The evaluation trade's winners went a median 0.13 ADR against you (about 90 points at Dec 3's ADR of 690). 90% of
    them stayed within 0.36 ADR overnight and 0.42 ADR on the drive (249 and 288 points). Its losers went a median
    0.42–0.55 ADR.
  - A stop at that 90% line (the stop as built or 0.36 / 0.42 ADR, whichever is tighter) made less everywhere:
    - $14,706 less on the evaluation trade in 2019–22 and $1,396 less in 2022–26;
    - Lucid 25K passes per 100 sessions of one slot fell from 5.99 to 4.28 and from 6.31 to 5.23;
    - every funded leg made less in both halves. The 80% and 95% lines lost too.
  - Each winner it cut swung about $740 the wrong way; each loser it shortened saved about $75.
  - The evaluation's 299.5-point stop is 0.43 ADR today, just past the winners' 90% line. Keep the stops. See
    *Round 12* below.
- **The volatility envelope (round 11, Dec 6 2026): it describes the session well, but it doesn't improve the trades.**
  The test was pre-registered in `PREREG_R11.md`. VXN (Nasdaq-100 implied volatility), spread over the session by a
  time-of-day variance profile, gives an expected-move envelope and a displacement z.
  - From Dec 2022 to Nov 2026, VXN forecast the size of the night's and the first half hour's moves better than the
    indicator's ADR (p 0.013 and 0.004). It did not do so for the drive trade's window (p 0.20).
  - The profile puts the envelope in the right place through the day.
  - No drift helped. z didn't predict the direction of the rest of the session. A big z predicted a bigger rest of the
    session: 1.5 to 1.8 times its envelope.
  - As trading rules, both versions lost:
    - the drive trigger on the envelope made $3,090 less on the evaluation trade in 2019–22 and $1,353 less in 2022–26;
    - VXN as the scale everywhere made $1,652 and $7,466 less there, and $12,105 and $10,279 less in funded 25K days.
  - Keep the ADR. See *Round 11* below.
- **Moving the stop to break-even (round 10, Dec 3 2026): no.** The test was pre-registered in `PREREG_R10.md`: once
  a trade is 0.5, 1, 1.5, 2 or 3 times its first risk in profit, its stop moves to the entry.
  - On the legs, every trigger up to 2R made less: overnight + IB + ORB at 1 MNQ made $52,366 as built, $22,071 at
    0.5R and $38,166 at 1R (main bar rule). 3R changes few trades (+$190).
  - In the plan, every trigger made less in the 52 held-out starts: a typical 3 years after tax of $236,214 as built,
    $13,772 at 0.5R and $62,694 at 1R ($266,619, $95,990 and $199,602 over all 205 starts).
  - The move cuts more winners than it saves losers.
  - In evaluations it raises the pass rate at 0.5R, but each evaluation lasts longer, so fewer pass a month.
  - The pyramid keeps its own break-even at its add. See *Round 10* below.
- **Every month of the backtest (Dec 3 2026).** One 50K account's trades (Dec 20 2019 to Nov 20 2026) were up in 57 of
  84 months: +$162,294 in all, with a worst month of −$5,827 (Nov 2023) and six months without a gain from Oct 2023
  to Mar 2024. Topstep's 5 XFAs + 5 Combines were up in 66 of 84 months, never had a 12-month stretch below
  +$13,301, and once went six months without a payout. The model does not include Topstep's call-up to a live
  account (round 60 now does). With the ORB leg the same 5 XFAs lived from Jan 2020 to the end with balances near $60,000, so the
  Topstep + ORB figures depend on that missing rule more than the three-leg figures do. See "Every month of the
  backtest" below.
- **Your plan with the indicator's defaults, and indicator v2.7.6 (Dec 3 2026).** Run with the indicator's defaults
  on your files (drive 0.05, 205 starts, 30% tax), the main edition (Lucid 50K on the 40% rule, the ORB leg on Auto) has
  a typical $266,619 after 3 years (weak tenth $150,040; held-out starts $236,214). The add-on edition has $261,648
  ($145,723; $237,274) and the published three-leg plan $248,259. At 1 tick of slippage on every fill: $228,775 /
  $225,580 against $216,622. Start by start the ORB leg made more than the same plan without it in 150 (main) and 148
  (add-on) of 205 starts, a median $19,513 / $21,261 more, and the same shares went broke (1.0%; 2.0% at 1 tick). The
  40% rule and the add-on make no real difference. v2.7.5's 150K / 50K range rule cost more than $10k in 30 (main) / 31
  (add-on) starts, up to $166,661, and $16,296 / $15,968 a start on average, so v2.7.6 drops it: the panel says 150K at
  the plan's 150K step whatever NQ's range. See *Your plan with the indicator's defaults* below.
- **The website (v39, Dec 3 2026) shows your files at drive 0.05.** v38 showed the Nov 28 figures at 0.10. Every
  dataset was rerun, and the plan tab now shows the plan with the indicator's defaults. The stress test is now like for
  like: with 2x commission and 1 tick of slippage on every fill, on the same 5 start dates, Topstep 50K's 5 + 5 pool
  made 5.2% less ($71,537 → $67,820 a year) and Lucid 50K's with the add-on 20.0% less ($60,418 → $48,325). The old
  figures set each stressed median of 5 starts beside a normal median of 10, which made the stress look free at Topstep
  ($67,714 against $67,820). See *The website (v39)* and *The stress test, like for like* below.
- **Your original MNQ file again (Dec 2 2026): the Dec 1-2 results rerun on it.** The Dec 1-2 sections below were run
  on a rebuild from full-size NQ and ES 1-minute exports, not on your MNQ file, and on your files almost every figure is
  lower. At drive 0.05, one funded 50K account made $165,709 from Dec 20 2019 to Nov 20 2026 ($78,865 in the tuning
  years, $86,844 held out). Over the last 5 years the Topstep 50K pool makes $69,077 a year (the rebuild: $83,135) and
  the Lucid 50K pool $60,600 with the 40% rule ($70,405). Keep 0.05: 0.07 beats it in both periods, but within the
  noise. Your plan (his order, 30% tax, no pause): a typical start has $248,259 after 3 years (the rebuild: $334,856),
  and 1.0% of starts go broke. At month 18 the 2023 starts at 0.75 tick have a typical $38,254 after tax (the rebuild:
  $46,456) and 55% reach $35,000; that median is fragile, so read the shares. In the forecast the pause halves the
  3-year median ($89,021 with it, $183,183 without), so it stays out of the plan. Indicator v2.7.5 quotes these
  figures; no rule changed. See *Your original MNQ file (Dec 2 2026)* below.
- **Every drive setting (Dec 2 2026, on the rebuild; rerun on your file above): keep 0.05.** 34 settings from 0 to
  0.50. On the rebuild none beat 0.05 in both the tuning and the held-out years, and 0.05 got the first payout soonest
  (a median 47 days). On your file 0.07 beats 0.05 in both, by $352 and $2,993 (t 0.06 and 0.44: noise), and 0.05
  still gets the first payout soonest (50 days). On both, 0.05 to 0.08 are tied within noise and above 0.12 results
  fall clearly in both periods. See *Every opening drive setting* below.
- **The opening drive at 0.05 ADR (Dec 1 2026, on the rebuild; these start plans were not rerun on your file), your
  rerun:** at 0.05 your $1,000 start plan runs out in 4 of 205 starts; $1,250 with the careful start to $3,000 runs
  out in none (typical 3 years $183,618 against $194,175 at 0.10), and his ladder makes more ($268,402 against
  $205,245). See *The opening drive at 0.05 ADR* below. Defaults stayed 0.10 until v2.7.4 moved them to 0.05 the same
  day.
- **Your start plan (Dec 1 2026, on the rebuild, not rerun on your file; your plan replaced it the same evening): it
  replaced the slow start.** $1,000 put in once, one Lucid 25K eval at a time until the pot reaches $2,000, then buy
  only while $500 stays, Topstep from $3,000. On his 205 starts it never ran out of money and a typical start made
  $194,175 in 3 years. See *Your start plan* below.
- **Correction (Nov 30 2026): round 7's F8 does not pass.** The other assistant found that our stop-order entry
  (`research7._stop_entry`) counted a 5-minute bar that touched both of F8's levels as "no trade" even when the bar had
  opened beyond one of them, where a live stop order is filled at that open before anything else. On your MNQ file that
  skipped 251 sessions a live order would have traded, all in the 09:35 bar, and they lost $22,193 at the screen's
  costs (-$88 a trade, 10% winners). With the entry corrected (`r9_compare.py f8fix` → `results_r9/f8_gapfirst.json`)
  the published setting makes $11,344 out of sample instead of $27,261 ($11.28 a session, t 1.42 instead of
  3.45), and re-screening all 60 F8 settings, round 7's own rule picks `F8|adr|k0.6|until15:30|stop_open`, which
  fails out of sample (t 1.68 against the required 2.0). So F8 is not a survivor, and every F8 figure below (round 7's
  table and account tests, the NQ 2017-19 pools, the exports for the other engine and their outcome table) is as
  first run, with the wrong entry. In our pools F8 in place of the overnight trade now makes $54,481 / $48,906 / $94,116 a year
  at Lucid 40% / Lucid add-on / Topstep 50K, against $54,137 / $56,295 / $70,630 without the overnight trade, with fewer paid
  months at both Lucid accounts. That is still an upper bound: on 165 sessions (79 design, 86 out of sample) the 09:35 bar opened between
  the levels and touched both, which the corrected entry counts as no trade, while a live OCO fills one side. Given
  to the side nearer the bar's open, the out-of-sample result is $9,583 (t 1.09); charged the worse side,
  -$716 (t -0.13); the other assistant's 1-minute data puts it near $8 a session (t about 1.0). In the
  pools F8 in place of the overnight trade then makes $42,108 / $44,775 / $85,248 a year (nearer side) or
  $30,831 / $30,185 / $60,616 (worse side). Nothing you trade changes: F8 was never in the indicator or the plan, the book's IB,
  which uses the same kind of orders, never had a bar touching both its levels on your file (0 of 1,298 sessions),
  and the ORB leg enters at market.
- **Your MNQ file and real S&P 500 futures (Nov 23-28 2026):** every published figure comes from your futures files and nothing else for prices: your MNQ file (Dec 2019 - Nov 20 2026) for every trade and, since Nov 28, your S&P 500 futures file for the overnight signal's S&P input (it was an S&P 500 CFD). Over the last 5 years your Topstep plan (50K, 5 XFAs + 5 Combines, Standard payouts, No Activation Fee path) made $71,651 a year after every cost, worst full year $39,333, and your Lucid plan (5 funded + 5 evals with the add-on, each closed after its 4th payout) $58,958. These are at drive 0.10; at 0.05, the indicator's setting since v2.7.4, they are $69,077 (worst full year $49,362) and $57,822 (see *Your original MNQ file* above). On the CFD input they were $73,075 ($47,523) and $58,262: the score is 99.86% correlated across the two inputs, but the pools follow one path and a few overnight trades that cross the cutoff move them. See *Your MNQ file and real S&P 500 futures* below. The next two bullets give what the futures changed; the round 7 to 9 bullets after them are as first published, on the S&P 500 CFD input, and the rest are the research's findings on its earlier series.
- **The research rechecked on the S&P 500 futures (Nov 28 2026):** the decisions of rounds 7 to 9 hold. The 5-minute ORB leg passes rule 5Y at Topstep 50K and 150K on both S&P inputs (where the indicator's Auto runs it), though no longer at Lucid (at drive 0.05 on your files it passes at all four Topstep sizes and at Lucid too; Auto is unchanged); round 7's F8 in place of the overnight trade is now the one change that passes in all three account types (on the CFD it failed with the Lucid add-on), so it is reported, not adopted (withdrawn Nov 30 2026: F8's entry was wrong, see the correction above); skipping the funded overnight trade still fails rule 5Y in every pool, on the as-built book and on round 9's blind rebuild; round 8's actual-loss charge is still not adopted. Your plan moved: its Topstep 150K step is now $26,000 (indicator v2.7.3), and a slow start from $1,000 without the ORB leg ran out of money in 12 of 153 starts (2 on the CFD). Skipping the overnight trade in that slow start ran out in 0 (keeping it, 12), but made less for a typical start and ran out more often in the $500 Lucid 25K starts (66.8% against 53.2%). See *Real S&P 500 futures: the research rechecked* below.
- **NQ futures before your MNQ file (Jan 2017 - Jun 2019, Nov 28 2026):** on your NQ export the overnight trade lost money (-$602 at 1 MNQ over 204 trades; on the CFD for the same sessions -$565), while the 09:35 pyramid, the IB breakout and the ORB leg made money, and every 5 + 5 pool made money in every full year. Nothing was tuned on these years and no decision changes. See *NQ futures before your MNQ file* below.
- **Research round 7 (Nov 27 2026; as first published, on the S&P 500 CFD input; rechecked on the futures above):** 1,556 configurations of 13 published strategy families on your MNQ file, picked on
  2019-2022 and judged once on 2023-2026. Four passed (a 5-minute ORB, the noise area, Crabel's stretch breakout,
  Mondays); three are the book's own intraday-momentum edge. In the prop pools, only adding the 5-minute ORB as a fourth
  funded leg passes rule 5Y in all three account types. Indicator v2.7 adds it as an optional leg, on by default for
  Topstep 50K and 150K only. See "Research round 7" below.
- **Research round 8 (Nov 28 2026; as first published, on the S&P 500 CFD input; rechecked on the futures above):** charging the overnight trade only its actual loss (variant AL) passed the
  pre-registered rule in Topstep 150K and Lucid 50K with the add-on but failed Topstep 50K; not adopted. See "Research
  round 8" below.
- **Research round 9 (Nov 28 2026; as first published, on the S&P 500 CFD input; rechecked on the futures above):** another assistant's blind rebuild of the book (settings re-chosen on data before
  2024) was run in our pools. Skipping the funded overnight trade fails there too, in all three accounts tested
  (Topstep 50K, Lucid 50K add-on, Lucid 25K), so the trade stays. On our data the blind rebuild made 79-93% of the
  as-built book's 2024-26 daily Sharpe at 1 MNQ a leg. See "Research round 9" below. Follow-ups: the other engine's
  weaker blind rebuild came from its IB (the first break on either side every day); with the indicator's IB the two
  engines nearly agree. Skipping the overnight trade in your own plan ran out of money more often and made less in
  every start size, and under the other engine's day-limit rule our pools still keep the trade at both Lucid sizes
  (see "Round 9 follow-up" and "Round 9 follow-up 2").
- **Your plan rerun with the ORB leg (Nov 28 2026; indicator v2.7.2; as first published, on the S&P 500 CFD input; rechecked on the futures above):** with the leg in Topstep 50K / 150K XFAs from
  day one, the full plan made more ($310,621 for a typical start after 3 years against $259,137), but a slow start
  with $1,000 ran out of money in 21 of 153 starts against 2 without the leg. Switched on once the spare cash reaches
  $25,000 (the plan's 150K step), it made the most in both: $313,381 for a typical start (worst start $223,013), and
  in the slow start 2 run-outs, as without it, and $322,035 after 4 years against $285,452. Indicator v2.7.2's Auto
  waits for that step. See "Your plan with the ORB leg" below.
- **Overfitting:** no knife-edge. Every parameter tested degrades smoothly and keeps its sign in both halves; the
  09:35 entry time is the most "picked" choice. What is fitted is the research narrative: several header numbers
  were measured on the same data the rules were chosen on, and some do not reproduce (table below).
- **The big v1 problem was sizing, not signals:** funded legs were always 1 MNQ. When NQ's daily range was 30–100
  points (2011–2019) that risked $30–$100 a trade, could not make $100 qualifying days, and payouts stalled for
  years. That is what the "14-month dry spell" mostly measured. v2 sizes funded legs by ADR (still 1 MNQ today).
- **Second real mistake (found in the multi-account review):** the 09:35 pyramid and the 10:30 IB breakout could point
  opposite ways. Inside one account that is long and short at once (impossible in a netted futures account, ~1 day a
  year); across copy-traded accounts, an eval's 09:35 trade against a funded account's IB short is the cross-account
  hedging Lucid prohibits (~22 days a year). v2.1 places the IB order only on the drive's side on drive days.
- **The last 5 years first** (Nov 15 2021 – Nov 13 2026, the window now given priority): 5 funded 50K accounts with
  5 evals in reserve netted $49,103 a year at the $115 list price, and $51,566 at the user's $88.20 discount price.
  Every full year was positive; the worst was 2023 ($11,081, or $13,010 at $88.20), when only 23% of evals passed.
  - Rounds 3–5 re-scored on these 5 years: none of 18 changes passed.
  - Round 6 (no overnight trade, or the eval's IB breakout in its place) did not pass either.
  - See "The last 5 years first", "Research round 6" and "At your eval price" below.
- **Real NQ futures (Nov 19):** on a user-supplied 5-year NQ futures file (repaired, gap to Nov 2026 filled), the
  strategy holds up: about $61k a year for 5 funded + 5 evals over the last 5 years, worst 12 months +$22k (40%) /
  +$32k (add-on). The CFD it was built on matched the futures trade by trade, except that the CFD misses parts of
  Feb-Jul 2023, which made 2023 look worse than it was. On futures the 50% add-on passes more evals and pays sooner,
  but its income gain shrinks to about +$0.3k a year. The website, the indicator's panel and its live alarm bands
  now use these futures results. See "Real NQ futures" below.
- **Lucid's move-to-live rule (Nov 19):** 5 funded + 5 evals is already Lucid's maximum (10 accounts per household,
  at most 5 funded). But Lucid moves a trader live after a Flex account's 5th payout, closing every sim account, and
  the earlier pool figures let accounts cycle instead. Under the rule the maximum makes about $48k a year on real
  futures (not $62k). Closing each account right after its 4th payout keeps the pool cycling: about $58.8k, if Lucid
  does not move you live for other reasons. See "Lucid's move-to-live rule" below.
- **New Lucid prices (Nov 23):** $88.20 a 50K eval and $50.30 a 25K eval, the add-on $10 more. Every Lucid figure was
  rerun: the Lucid plan now makes about $58.5k a year (it was $59.3k), and Topstep's figures do not change. Starting
  with only $500, one Lucid 25K eval at a time (40% rule) ran out of money least often of 8 ways in. See "New Lucid
  prices" below.
- **Final review (Nov 18):** the indicator and the backtest match line by line. The indicator's tooltips now give 50K
  numbers and its live alarm uses the last 5 years. One new finding: Lucid's paid 50% consistency add-on raised
  5 funded + 5 evals by about $11.9k a year over the last 5 years before its own price (+$4.3k a year in 2011–21).
  By rule 5Y it is worth buying below about $16 an eval. See "Final review" below.
- **Last 4 years only** (Nov 2022 – Nov 2026): same conclusions; 5 funded 50K accounts with
  max-allowed payouts netted ~$51k a year (25K: ~$32k), with 2023 the drought year. See "Last 4 years only" below.
- **Dry spells cannot be removed completely.** About half of them were times the strategy itself lost money; the
  other half were times it made money but the eval kept failing. More accounts run as an eval pool fix much of the
  second kind (longest gap 12 → 8 months in 2011–18, 8 → 6.5 in 2019–26) but nothing fixes the first kind.

## Everything checked again, and what was wrong (Dec 22 2026; `audit_quotes.py`, `funded_day.py`, `today_plan.py`, `meter_update.py`, `r60_check.py` → `results_mnq_dec2/results_audit/`)

You asked for every mistake. The indicator, the backtest and the plan's code came through: no bug that changes a
published result. The new money simulator of rounds 60 to 62 had two, both fixed the same day (see "Numbers that were off").
Some things I told you in chat since Dec 14, some website text and two firm rules were wrong too. Corrections first.

**Do this differently** (all from my answers of Dec 17):

| What I said | What is right |
|---|---|
| Place a buy and a sell stop at 7:30 AM every funded day (the first-hour breakout, "IB") | Both sides only when there was no 09:35 drive. On a drive day only the drive's side, and only if it still fits the day's $600 |
| The funded account takes the drive on every drive day, and the first-hour trade too | On a fresh Lucid 25K at today's range (553 points a day; written as 536 until Dec 30) only **one** trade a day fits: the overnight trade if there is a signal, else the drive, else the first-hour orders |
| The overnight trade is over the funded $600 budget "on most nights" right now | True for the sessions of Nov 23 to Dec 14, so through the evening of Sunday Dec 13 (range 629-770 points). Wrong on the day I said it (569 points, $569 of risk; written as 553 until Dec 30). The funded chart should show BUY on the evenings of Dec 14, 15 and 16 and SELL on Dec 21. If it doesn't, an input is off (see *Your trading day*) |
| An entry that is minutes late: skip it | Up to 15 minutes late in the morning (an hour at 3:10 PM) take it at the market price, with the stop and the target measured from your own fill. After half an hour in the morning, skip it (found on Dec 23, see *Round 64*) |
| Rest the pyramid's second contract as a stop order | Fine, but cancel it if the first contract is stopped. Once it fills, the stop covers both contracts, and the 0.25 ADR trail runs from the first entry on, not from the add |

**Numbers that were off:**

| What I said | The recount |
|---|---|
| A funded account brings "$830 for about $120 in" | That was before the 90% split and on the first rebuild. It is $775, of which $698 is yours. 44% of funded 25Ks pay at least once, 56% never do, 11% pay all four times |
| A typical 3 years make about $239,000 (every section before Dec 22) | $119,737 with the plan and the rules of Dec 22, $175,417 with the plan since Dec 23. See *Why the 3-year figure fell* |
| The plan's worst tenth after 3 years: about $124,000 (more in older sections) | Far too rosy. The 205 starts overlap, so they are really one seven-year path. On 2,000 histories reshuffled in blocks of 20 real sessions: typical 3 years $186,987, worst tenth **$23,248**, broke 4.8% |
| Topstep's 5 funded accounts and 5 Combines make $69,077 a year (the website's front page) | Since Dec 16 it can't be bought like that any more: see *Topstep's new rules* |
| Topstep's call-up to a live account can't be declined | Since Dec 17 you choose between Live, a final payout to a brokerage and a final payout in cash. All funded accounts there still close at once |
| The broken-meter "has been drifting down" | I hadn't run it. It stood at 0.452 on Dec 16, fell to 0 on Dec 17 and has stayed near it |
| A day like Dec 17's drive | One as big comes once a year (7 in 7 years), 80% as big 2.9 times a year, half as big 11.4 times a year. Those 11 days make 182% of the drive's profit; all other drives together lose |
| The 3-year figures of rounds 60 to 62 as first written (the morning of Dec 22, also on the first Scaling page) | Each random history stopped 7 trading days before its 36 months were over (770 days instead of 777), so they were mostly 1 to 3% too low, at most 8%. Rerun in full: every verdict is the same. Year 1, year 2, the ten years and the 205 real starts weren't touched |
| Round 60: with a $1,000 limit on your own money, a typical 3 years make $114,855 and 23.9% of the histories end with a loss | $119,977 and 21.8%. Once your own money was used up, the simulated business bought nothing until it had $2,000, even with a payout in hand. Every figure for a limit up to $3,000 is rerun; the advice is the same (round 63) |
| Round 58: the plan falls from $271,508 to $66,998 with a simple bracket | $283,950 to $81,435 on the corrected data. Same verdict: the pyramid stays |
| Dec 17's $1,500-2,000 is "most of the way" to a payout | The money is the easy part. A payout needs 5 separate days of $100 or more |

Small ones: funded accounts that never pay live a median 9 sessions (I said 10); of the accounts that end by losses, 63%
do so before any payout (I said 62%); after 3 wins in a row the 4th wins 57% of the time (I said 58%); the financing test covered 36 months and no
insurance; "the strategy started around mid-November" was my assumption, not a measurement.

**Two flaws in code, neither in your plan:**
- `friend_ladder8.py`'s Tradeify variant could skip its 50K step ($361,166 as coded, $357,088 as written).
- The cautious forecast took its edge cut like a fee instead of a worse price. It hardly matters: with 15% of the edge
  gone the 205 starts make $191,198 instead of $200,752, with 30% gone $89,599 instead of $91,374. The forecast stands.

**What held up:**
- **The rebuilt data.** 596 of 597 overnight trades are the same as in your original files, the S&P score agrees on
  every one, and the three legs' daily results correlate 0.988 (+123.3 against +118.1 units over 7 years). The first
  rebuild of Dec 17 had missed the S&P's contract changes before Dec 2022; that is fixed.
- **The plan's code.** Written a second time from the bars (`r60_sim.py`): 142,960 brackets and 45,100 plan figures
  compared, 0 differ.
- **The evaluation trade.** 1,411 trades, 56.4% won, +$37.8 on average; longest winning streak 16, longest losing 11.
  Streaks are no longer than chance makes them (runs test z +1.20).
- **The rules at Lucid** were read again on its own help pages: they match the plan.

**What stays inexact:** your original MNQ and S&P 5-minute files are gone (the machine was replaced), so everything new
runs on the rebuild from your 1-minute NQ and ES files. Uploading the originals again would make it exact.

## Why the 3-year figure fell (Dec 23 2026; `why_3y.py` → `results_mnq_dec2/results_audit/why_3y.txt`)

You asked why a typical 3 years went from around $250,000 to around $130,000. The strategy is the same, trade for trade. The old figure was too
optimistic, and Topstep changed its rules. One change after another:

| Change | Typical 3 years | Difference |
|---|---|---|
| The old calculation ($238,845 on your original MNQ file, this on the file rebuilt in December) | $283,950 | |
| Today's contract size | $285,831 | +$1,881 |
| Topstep sells only 5 Combines a month without its daily loss limit (since Dec 16 2026) | $226,665 | −$59,166 |
| Your funded account is there from the start | $232,753 | +$6,088 |
| 2,000 reshuffled histories instead of 205 starts that overlap | $189,074 | −$43,679 |
| Topstep's call-up: after every $40,000 of payouts all funded accounts there close, new ones 14 days later | $132,570 | −$56,504 |
| At most $1,000 of your own money | $119,977 | −$12,593 |
| Payouts first: the plan until Dec 23 | $119,737 | −$241 |
| Topstep's static 100K and 150K instead of its monthly 50K and 150K (*Round 66*) | $141,077 | +$21,340 |
| The bigger accounts are paid later (*Round 67*): the plan now | $175,417 | +$34,340 |

- **Topstep is most of it.** Take its two rules out of the plan until Dec 23 and a typical 3 years is $232,023. The purchase limit is a fact, and Topstep's daily
  loss limit gets around it (20 Combines a month; $149,047 with it from the 50K step on). The call-up is Topstep's decision: "after every $40,000,
  with nothing paid for the closed accounts" is the cautious reading of its "over $40K in lifetime payouts before being called up". Without any
  call-up that plan makes $165,521.
- **The old way was too rosy.** The 205 starts overlap, so they all live through the same seven years, and those were good ones.
- **The $1,000 limit costs little in the middle, but it is why 17.8% of that plan's histories end with a loss (17.5% now).** Without a limit 2.3% do, and then up to
  $4,678 of your own money is needed.
- The size of a step depends on the order. The total doesn't.

**Checks:** every published figure above comes out again (the last two rows are from rounds 66 and 67, checked there). Six of the plans were run on 40 histories each with the second version in plain Python: 0 of 240 differ.

## A data error on Dec 14 2026 (found Dec 30 2026; `append_yahoo.py contract`, `range_check.py` → `results_mnq_dec2/results_audit/range_check.txt`)

The user sent a screenshot of the chart with v2.9. The trades were the same as mine, but its +$530 and its last trailing stop of 27,763.24 only fit an average range of 531 points on Dec 30, and I had 514.

- **The cause:** the bars after the user's files come from Yahoo's NQ=F. That symbol changed from the December to the March contract between 11:15 and 11:30 New York time on Dec 14, 283 points higher, in a bar in which the market fell. The day's range came out at 533.75 points; in one contract it was 762.75.
- **What was wrong because of it:** the average range of the sessions after it, by 16 points: 536 → 553 after Dec 21, 527 → 544 after Dec 30, and every stop, trigger and risk that I gave from it, 3% too small. The broken-meter's Dec 14 had a first-hour trade that never happened: +5.54 → +5.62 ADR units since Nov 23.
- **What wasn't:** the indicator on the user's chart, the S&P 500 scores (that series was joined correctly), and every backtest and plan, which end on Nov 20. The runs "at today's range" of 536 points (rounds 64, 68 and 69) were for information and weren't rerun.
- **The repair:** the whole session of Dec 14 comes from the March contract's own bars now. `append_yahoo.py contract` does this for every such session and then compares each new day's range with the index's.
- **The same check for every day since 2010:** in the 5-minute file (1,761 days since Dec 2019) only Dec 14 was too small by more than 10%; Mar 9 2020 and Jul 21 2025 are larger than the index's day. In the 1-minute history 22 of 3,990 days are off, 9 of them on quarterly expiry Fridays and none in 2021 to 2024; I haven't looked into them one by one.

## A funded Lucid 25K's day since Dec 30 2026 (`today_plan.py`, `funded_day.py`, `funded_day_closer.py` → `results_mnq_dec2/results_audit/today_dec30.txt`, `funded_day_skip.txt`, `funded_day_closer.txt`)

The numbers are for the average range after Dec 30: 544 points, $1,087 on one MNQ (corrected in the evening of Dec 30; 527 before). The indicator's row "Size and stops now" has the current ones. Times are Pacific.

| Time | What | At a range of 544 points, 1 MNQ |
|---|---|---|
| 6:35 AM | The drive, if the price is at least 0.05 of the range away from the 6:30 open: with it, stop 0.35, a second contract at +0.15 with the stop then at the first entry, from 6:40 on a trail 0.25 behind the best price, out at 1:00 PM | needs 27.25 points; stop 190 points = $380, add at +82, trail 136 |
| 7:30 AM | The first hour's orders one tick outside its high and low. Without a drive on both sides, one cancels the other; after a drive only on its side | stop 136 points = $272, target 272; after a drive stop 109 points = $219 |
| 10:00 AM | Cancel the orders that haven't filled | |
| 1:00 PM | Everything out | |
| 3:10 PM | Nothing (*Round 68*) | |

- **The closer stop (*Round 69*):** a stop that doesn't fit into what is left of the day's $600 goes as close as it has to, 19 points at least. After a drive at this range $220 is left, so the 7:30 order's stop is 109 points instead of 136. The day's money is the cushion minus $10 once the cushion is under $610.
- **The account is traded down to a cushion of $50,** not $200. Below it: stop, the next evaluation that passes takes its place.
- **A day can cost the whole $600.** Without the closer stop most days risked one trade, $380 at this range.
- **In the indicator (v2.9):** set Phase to FUNDED, the rest is automatic. An evaluation still takes the 3:10 PM trade.
- Over the backtest such an account took 1.21 trades a day, and 1.27 with a range of 500-600 points. 53% of them pay at least once, 47% never do, 16% pay all four times. On average $931 is yours, and half are over within 25 sessions.
  Without the closer stop, on the same 1-minute bars: 1.20 and 0.62 trades a day, 47% paid at least once, 12% all four times, $754, 20 sessions (`funded_day_closer.py`; 134 of the accounts checked in plain Python, 0 differ).
- **The price of it:** with a range of 500-600 points 14% of the days lose $300 or more, the worst one $485; without the closer stop none did.
- The next section is the day as it was written on Dec 22, with the overnight trade and the range of Dec 21.

## Your trading day, in Pacific time (Dec 22 2026; `today_plan.py` → `results_mnq_dec2/results_audit/today.txt`)

Checked line by line against the indicator's code (`onr_book.pine`, v2.7.6 and v2.8: the same trades). ADR = the average range of the last 14 full
sessions: 536 points after Dec 21, which is $1,073 on one MNQ. **Corrected Dec 30 2026: it was 553 points; every distance and risk in this section is 3% too small** (*A data error on Dec 14*). The row "Size and stops now" shows these distances for the account on the chart.

**An evaluation (Lucid 25K), at most one trade a day:**

| Time (PT) | What |
|---|---|
| 3:10 PM, Sunday to Thursday | The overnight trade if the panel shows BUY or SELL: up to a $500 target, a $600 stop, out at 6:30 AM. Not on Wednesday evenings, and not on the evening before the first Friday of the month |
| 6:35 AM, Monday to Friday | The drive, only if there was no overnight trade: the same bracket, out at 1:00 PM |

**A funded account:**

| Time (PT) | What | At today's range, 1 MNQ |
|---|---|---|
| 3:10 PM | The overnight trade if the panel shows one: stop 0.5 ADR, no target, out at 6:30 AM | stop 268 points = $536 |
| 6:35 AM | The drive, if the first 5 minutes moved at least 0.05 ADR (27 points): stop 0.35 ADR, a second contract at +0.15 ADR with the stop then at the first entry, a trail 0.25 ADR behind the best price, out at 1:00 PM | stop 188 points = $375, add at +80, trail 134 |
| 7:30-10:00 AM | The first hour's high and low (IB): a stop order one tick outside, stop 0.25 ADR, target 0.5 ADR, out at 1:00 PM. Both sides only if there was no drive, else the drive's side only | stop 134 points = $268, target 268 |

- **A funded Lucid 25K since Dec 30 2026 (*Round 68* and *Round 69*, the section above):** 6:35 AM the drive; 7:30 AM the first-hour orders, after a drive with a closer stop when the range is above 500 points; 10:00 AM cancel
  what hasn't filled; 1:00 PM everything out; nothing at 3:10 PM. At a range of 536 points a drive comes on 75% of the full days and a first-hour trade on another 22%.
- **The same account with BUSY DAY on (since v3.0, *Indicator v3.0* below):** 6:35 AM the drive with a trailing stop of 0.25 ADR and no second contract; 7:30 AM one order on one side; at the last look, 8:15 AM, cancel it if it hasn't filled; then nothing, Lucid closes the rest at 1:45 PM.
- **The $600 rule decides which of them you take,** in that order: a trade is only taken if its stop still fits what is left
  of the day's $600 (less when the cushion is smaller). Money isn't freed when a trade closes.
- **At today's range only one a day fits.** Drive + first hour fit once the range is 500 points or less, overnight + first
  hour at 400, overnight + drive at 352, all three at 272. (That is with one contract a trade; under 233 points it is two or
  more, and the sums rise with them.) Over the backtest a funded 25K took 1.33 trades a day, and 0.81 with a range of
  500-600 points: about 4 a week.
- Everything must be closed by 1:45 PM PT (Lucid's rule). On half days there is no drive and no first-hour trade.
- **Lucid's $600 daily loss limit** (the cheaper choice at checkout) equals this budget, so it costs you nothing.
- **Late, or missed one?** Up to 15 minutes late in the morning (an hour at 3:10 PM) take it at the market price, with the stop and the target measured
  from your own fill. The 7:30 AM orders must go in at 7:30: a third of them fire within 5 minutes (*Round 64*).
- **On TradingView's free plan the chart is 10 minutes late,** so its signals are too. Trade by the clock and read the prices on your trading platform: *Indicator v2.8*
  says how for each of the three times.
- **Reminders for free:** phone alarms at 3:08 PM (Sunday to Thursday: the overnight trade) and, Monday to Friday, 6:28 AM
  (close it at 6:30), 6:33 AM (the drive), 7:28 AM (the first-hour orders), 9:58 AM (cancel the ones that haven't filled by
  10:00) and 12:58 PM (close everything at 1:00).
  The same six times as a calendar file with alarms, up to June 30 2027 and without the holidays:
  `results_mnq_dec2/results_r64/onr_reminders.ics` (`r64_reminders.py`; all 777 reminders match an exchange calendar, and the holiday rule
  all 1,523 real sessions since 2021). On a Mac, open the file and add it to a new calendar, so that you can switch it off in one go.

**A funded 25K never shows an overnight trade** (since v2.9 without a switch). **If a bigger account shows none although the score is past 0.72,** check the inputs: Prop firm, Account size, Phase "FUNDED", "50K and bigger, and LIVE: skip the overnight trade" off, and "P&L now",
"Highest P&L at the end of a day so far" and "FUNDED: P&L right after the last payout" at 0 on a fresh account.

**Holidays:** Thursday Dec 24 is a half day (futures close at 10:15 AM PT): no drive, no first hour. Friday Dec 25 is
closed; trading is back Sunday Dec 27 at 3 PM PT. No session on the evening of Dec 31 and none on Jan 1; back Sunday Jan 3.

## Round 73: should a funded account rest while the market is wild? (Jan 2 2027; `PREREG_R73.md`, `r73_pause.py`, `r72_check.py` → `results_mnq_dec2/results_r73/`)

**No.** Round 72 below showed a funded day worth half as much in the wildest fifth of sessions, so a rest was tested with rules of its own: a funded Lucid 25K doesn't trade if VXN's last close is above a limit, the evaluations go on, and one tiny trade every 20 sessions keeps the account open (Lucid closes one without a trade for 30 days).

**It passed the rule that was written down before**
- One period left out at a time, the limit was 26 every time. There the rest made more money in all four periods: +11.4%, +10.7%, +4.2%, +17.2% with the normal plan, +14.8%, +14.7%, +14.2%, +12.9% with BUSY DAY, with as many losing histories as before (+0.4 and -0.1 points).
- With a quarter of the edge gone +27% and +30%.
- The same rest at 100 wrong times made -8.3% on average and +12.6% at best, the real one +13.7%. Even when every wrong time may choose its best limit of the eight, none of the 100 is better.

**Why it isn't recommended all the same.** I found it while looking at single years afterwards: in 2022 VXN closed above 26 before 229 of 250 sessions, in 2020 before 211 of 251. The histories are made of blocks of 20 sessions, so in them a wild stretch is over soon and the resting accounts are soon back in better days. The longest real stretches with every close above 26 lasted 121, 90 and 75 sessions.

| The days come in ... | Rest above 26, normal plan / BUSY DAY | above 28 | above 40 |
|---|---|---|---|
| blocks of 20 sessions (as judged) | +19.0% / +22.1% | +4.6% / +9.1% | +5.7% / +4.0% |
| blocks of 60 | +12.5% / +17.8% | -4.0% / +8.1% | +5.9% / +4.8% |
| blocks of 120 | +10.3% / +13.8% | -4.7% / +6.6% | +5.6% / +6.9% |
| blocks of 250 | +5.5% / +8.2% | -12.6% / -0.4% | +7.2% / +12.8% |
| **their real order, a year from every start day** | +4.3% / +6.3% | -13.5% / -0.2% | +6.9% / +12.4% |

- The longer the blocks, the smaller the gain, and in the real order +4% and +6% are left, which depend on the limit: at 28 the same rest loses money with the normal plan. A rule that is good at 26 and bad at 28 isn't one to trust.
- **The mistake is mine, in the test's rules,** not in the code: a rest had to be judged on stretches as long as the real ones. It matters only for rules that wait for other times; round 71 and the rounds before it compare plans on the same days.
- **A real panic is another matter.** After VXN closes above 40 (60 sessions since 2011, 42 of them in 2020) a fresh funded day lost $164 with the normal plan and $138 with BUSY DAY, at a range of 1,051 points, where a quarter of it is half a 25K's maximum loss. Resting above 40 is ahead in every version of the test. That is mostly one crash, so it is a precaution, not a result.

**Checks:** without a rest the engine gives round 71's years again. 1,024 whole years in plain Python, half of them in the real order of the days, with and without the rest: 0 differ.

```bash
ONR_OD_K=0.05 python3 -I r73_pause.py R59_DATA_DIR VOL_DIR WORK_DIR grid0          # grid0-3; then shift0-3 26, free0-3, real, long0-3, judge
```

## Round 72: does the plan work in wild markets and in wars? (Jan 2 2027, information; `PREREG_R72.md`, `r72_wild.py`, `r72_check.py` → `results_mnq_dec2/results_r72/`)

The user asked it on the day after the US and Israel resumed their strikes on Iran ([NPR](https://www.npr.org/2027/01/01/nx-s1-6099077/us-israel-strike-iran), [Axios](https://www.axios.com/2027/01/01/us-strikes-iran-major-combat)). The groups, the list of wars and what would count as a difference were written down before the first result.

**By volatility: VXN, the Nasdaq-100's implied volatility, at the last close before the session.** A funded Lucid 25K and an evaluation that start every day fresh, 3,958 full sessions from Jan 2011 to Nov 20 2026, today's price level, after costs:

| VXN's last close | Sessions | Range at today's prices | A funded day, normal plan | ... BUSY DAY | The same in ranges (normal / BUSY DAY) | Evaluation trades won | An evaluation trade |
|---|---|---|---|---|---|---|---|
| under 15.9 (calmest fifth) | 788 | 241 | $37 | $24 | 0.050 / 0.031 | 53% of 600 | $27 |
| 15.9 to 18.4 (2nd) | 795 | 301 | $43 | $26 | 0.062 / 0.039 | 58% of 611 | $49 |
| 18.4 to 21.2 (3rd) | 788 | 347 | $56 | $38 | 0.083 / 0.055 | 55% of 608 | $33 |
| 21.2 to 26.7 (4th) | 795 | 436 | $80 | $57 | 0.096 / 0.068 | 57% of 639 | $45 |
| over 26.7 (wildest fifth) | 792 | 646 | $31 | $12 | 0.030 / 0.016 | 60% of 633 | $60 |
| **all** | 3958 | 394 | $50 | $31 | 0.064 / 0.042 | 57% of 3091 | $43 |

- **Evaluations:** no clear difference (+1.0 standard errors, better if anything). They size their contracts by the range and always risk the same dollars.
- **Funded accounts: worse in the wildest fifth,** by 0.043 and 0.033 ranges a day (-2.6 and -2.7 standard errors), in each of the three periods since 2011. In dollars the difference is not clear, because the moves are bigger too.
- **It is the 6:35 trade that fades** (0.014 ranges a day instead of 0.049 with the normal plan, 0.005 instead of 0.028 with BUSY DAY), the 7:30 trade doesn't clearly (`why.txt`). The small account adds to it: a stop of a quarter of the range costs $121 on one MNQ in the calmest fifth and $323 in the wildest, out of $1,000.
- With every market and stop fill 2 points worse the wildest fifth still makes $16 and $2 a day.
- By VIX (normal plan / BUSY DAY a day): VIX under 15 $38 / $24, evaluations 55%; 15 to 20 $65 / $45, evaluations 56%; 20 to 30 $54 / $38, evaluations 59%; 30 and more $5 / -$31, evaluations 62%.

**Accounts, 252 sessions made only of sessions of one group** (average money / below zero, before tax)

| A year made only of ... | Normal plan | BUSY DAY | ... with a quarter of the edge gone | Evaluations passed | Funded accounts paid once |
|---|---|---|---|---|---|
| calmest fifth | $6,681 / 9.7% | $6,378 / 9.2% | $4,494 / 18.1%, $4,297 / 16.9% | 43.0% | 52.0% / 59.5% |
| 2nd | $8,485 / 8.5% | $7,116 / 10.9% | $6,114 / 14.3%, $4,978 / 16.3% | 44.2% | 55.7% / 57.9% |
| 3rd | $7,875 / 8.6% | $6,163 / 12.7% | $5,790 / 14.3%, $4,425 / 18.1% | 44.0% | 54.3% / 54.7% |
| 4th | $10,885 / 3.4% | $10,387 / 3.8% | $7,904 / 7.8%, $7,772 / 7.9% | 43.6% | 63.1% / 65.4% |
| wildest fifth | $4,081 / 17.2% | $2,941 / 19.1% | $2,050 / 32.8%, $1,711 / 29.8% | 47.1% | 34.1% / 35.5% |
| all sessions | $7,572 / 9.4% | $6,430 / 9.7% | $5,327 / 16.7%, $4,545 / 15.7% | 44.5% | 52.2% / 53.6% |

Such a year is harder than any real one. A year started on a real day, in the real order, made with the normal plan and with BUSY DAY: 2020 $9,725 and $6,798, 2021 $10,743 and $8,609, 2022 $6,312 and $4,828; the average of all starts since 2011 is $8,119 and $5,710.

**Wars.** All military attacks since 2011 in two tables of LPL Research ([Mar 4 2026](https://www.investing.com/analysis/iran-escalation-how-markets-have-reacted-to-geopolitical-events-200676076)), with the tables' dates:

| Attack | First session | VXN before | Normal plan: first day / 20 days | BUSY DAY: first day / 20 days | Evaluation trades, 20 days |
|---|---|---|---|---|---|
| Crimea | 2014-02-20 | 16.3 | -$53 / $1,454 | -$135 / $768 | $1,842 |
| Bombing of Syria | 2017-04-07 | 12.7 | $0 / -$178 | $0 / $14 | $1,443 |
| North Korea missile crisis | 2017-07-28 | 15.9 | -$227 / $867 | -$227 / $454 | $1,403 |
| Saudi Aramco drone strike | 2019-09-16 | 18.1 | $15 / $1,406 | $50 / $1,148 | $2,676 |
| Iranian general killed | 2020-01-03 | 16.0 | -$285 / -$500 | $13 / $566 | $1,940 |
| Russia / Ukraine | 2022-02-17 | 29.4 | $682 / $4,010 | $682 / $2,365 | $4,008 |
| Israel-Hamas war | 2023-10-09 | 21.4 | -$119 / -$1,612 | -$119 / -$1,230 | -$653 |
| Iran attacks Israel | 2024-04-15 | 20.4 | $194 / $1,053 | $194 / $851 | -$497 |
| US and Israel attack Iran | 2025-06-23 | 22.2 | -$295 / $1,342 | -$136 / $873 | $1,427 |
| Iran's leader killed, the war | 2026-03-02 | 24.5 | $33 / -$2,003 | $169 / -$1,640 | $304 |

- **No clear difference anywhere:** the average first day, first 5 and first 20 days lie between the 18th and the 91st percentile of ten random windows, for both plans and the evaluations. The evaluations made money in 8 of the 10.
- **The daily geopolitical risk index** (Caldara and Iacoviello, 7-day average up to the day before): the fifth with the most war news isn't clearly different either (-1.1 and -1.3 standard errors; evaluations 0.0).
- **The one hard war was the last one.** From Mar 2 to Apr 7 2026, 26 sessions, a funded account that starts every day fresh lost $1,940 with the normal plan and $1,811 with BUSY DAY, as bad as the worst 3 to 5% of all such stretches since Dec 2022. The evaluations won 15 of 24 in the same weeks and made $2,420.

**Now:** VXN closed at 23.60 on Dec 31, VIX at 17.69, the day before the strikes: in the fourth group, the best one so far. The average range of 539 points is higher than on 83% of the sessions.

**Checks:** all 3,958 days again order by order with the older checking engines, four results each, 0 differ; the groups, wars and weeks again from the raw files with plain loops, 70 printed lines, 0 differ.

Data: VXN and VIX from [Cboe](https://cdn.cboe.com/api/global/us_indices/daily_prices/VXN_History.csv), the risk index downloaded from https://www.matteoiacoviello.com/gpr.htm on January 2, 2027. None of it is committed.

```bash
ONR_OD_K=0.05 python3 -I r72_wild.py R59_DATA_DIR VOL_DIR GPR_CSV OUT.txt days          # days, wars, why, years0-5, pause0-3 (the first look at a rest)
ONR_OD_K=0.05 python3 -I r72_check.py days R59_DATA_DIR VOL_DIR GPR_CSV WORK_DIR 0/4    # then groups, years 0/4, real 0/4
```

## Indicator v3.0 (Dec 31 2026; `indicators/onr_book.pine`; `pine_busy.py`, `pine_panel.py`, `pine_check.py`, `alarm30.py` → `results_mnq_dec2/results_ind30/`)

One indicator for both plans. The new switch **BUSY DAY** stands at the end of group 1 and is on; "your last look (PT)" below it is 8:15 AM and can be 7:45 to 10:00. It works on Lucid's 25K accounts, evaluation and funded; on every other account the panel says so and shows the normal plan.

**A funded Lucid 25K on a busy day**

| Time (PT) | What the panel says | At a range of 539 points, 1 MNQ |
|---|---|---|
| 6:35 AM | Trade 1: if the first 5 minutes moved 0.05 ADR or more, that way at the market with a **trailing** stop of 0.25 ADR. No target, no second contract | the first 5 minutes 27.00 points; stop 134.75 points (539 ticks), $270 |
| 7:30 AM | Order 2: one stop order a tick outside the first hour, on trade 1's side; without one a buy if the price is in the upper half of the first hour, else a sell. Stop 0.25 ADR, target 0.5 ADR | stop 134.75 points, $270; target 269.75 points (1079 ticks) |
| 8:15 AM | Cancel order 2 if it hasn't filled. Then nothing | |
| 1:45 PM | Lucid closes what is still open | |

- **On an almost empty account,** when 0.25 ADR no longer fits into the day's money, the panel asks for a NORMAL stop that stays where it is, as close as it has to be, 19 points or more (*Round 71*, the table about it). The 7:30 order after such a trade is left out, or gets what is left.
- **An evaluation** trades as always, 3:10 PM, else 6:35 AM. Its morning trade is left alone until Lucid closes it, as round 71 tested it, not closed at 1:00 PM.
- **Distances are in points and in ticks,** because an order ticket asks for one or the other.
- **The 7:30 order's side is only named once that bar has closed.** Before, the panel says how to choose it.
- **The list of the last 30 trades, the lines on the chart and the live alarm** follow the switch. The alarm has levels of its own for busy days (`alarm30.py`, made like v2.9's: after 20 trading days $542 is the middle, yellow below -$1,000, red below -$1,542). Whoever changes the switch from day to day gets levels that fit only roughly.
- **The switch off is v2.9:** the same trades, alerts, lines and instructions.
- The two new inputs are the last in the code, so TradingView keeps the settings of v2.9.

**Checked on the committed file**
- **Off, against v2.9's own code:** 1,356 runs, 36 of them through the whole history, every kind of account: trades, alerts, labels, boxes and both tables, 0 differ. The older checks again: 62,674 trades of 31 settings and 4,179 trades of 800 random accounts against the backtest, 42,483 comparisons of the panel, 0 differ.
- **On, against a second calculation in plain Python:** 22,653 funded and 3,419 evaluation trades with their 65,016 alerts, word for word, on 5-minute and on 1-minute bars, fresh and half-empty accounts, all six last looks: 0 days differ.
- **The panel on busy days:** 71,649 comparisons at 6,000 random moments since 2019, late charts and bars that are still forming among them, 0 differ.
- **22 mistakes planted one at a time** (the trail forgotten, the wrong half of the first hour, a last look five minutes late, ticks counted as points ...): every one is noticed.
- The second parser (pynescript) reads the whole file. **Not checked: TradingView's own compiler.** It took v2.9; this file is 6% longer and uses nothing that v2.9 doesn't use.

```bash
ONR_OD_K=0.05 python3 -I pine_busy.py trades DATA_DIR ../../indicators/onr_book.pine OUT.txt 0/4       # also: off (with the old file at the end), texts, mistakes
```

## Round 71: a plan with nothing to do between 7:35 AM and 3:10 PM (Dec 31 2026; `PREREG_R71.md`, `r71_free.py`, `r71_more.py`, `r71_check.py` → `results_mnq_dec2/results_r71/`)

The user asked for something better than ONR Morning v1 for days on which nobody can look at the market. Morning v1 needs somebody: the stop goes to the entry when the price is 0.1 of the range ahead, an order is cancelled at 10:00 AM, and everything is closed at 1:00 PM Pacific.

**The plan that came out (TRAIL-AND-TARGET).** On a funded Lucid 25K, one contract each:
1. **6:35 AM:** the same signal as always (the first five minutes moved 0.05 of the range or more), at the market, with a **trailing stop of 0.25 of the range**. No second contract, no target.
2. **7:30 AM:** one stop order a tick outside the first hour, on the 6:35 trade's side, without one on the side of the half of the first hour the price is in. **Stop 0.25, target 0.5.** It is placed whether or not the first trade is still open.
3. **A last look before 10:00 AM** (8:00 is early enough): an order that hasn't filled is cancelled. After that nothing. Lucid closes what is open at 1:45 PM.

Evaluations stay as they are: 3:10 PM, else 6:35 AM, one bracket, left alone.

**The result (judged; one evaluation every 7 sessions, at most 19, 252 sessions, 2,000 histories a cell, before tax)**

| Average money / histories below zero | 2019-22, full edge | 2019-22, a quarter gone | 2022-26, full edge | 2022-26, a quarter gone | Worst case inside a minute, the four averages |
|---|---|---|---|---|---|
| Morning v1, somebody there until 1:00 PM | $4,462 / 18.9% | $2,755 / 27.8% | $5,954 / 11.5% | $4,178 / 17.2% | $2,248 / $1,203 / $3,189 / $1,887 |
| Morning v1, left alone after 7:35 | $3,316 / 21.2% | $2,479 / 27.4% | $5,030 / 12.6% | $3,965 / 17.5% | $3,316 / $2,479 / $5,030 / $3,965 |
| **Two orders, then nothing (TRAIL-AND-TARGET)** | $5,541 / 10.6% | $3,620 / 17.7% | $6,194 / 9.2% | $4,312 / 16.1% | $5,494 / $3,608 / $6,009 / $4,156 |
| This book, its stops moved by the platform (BOOK-PLATFORM) | $5,840 / 11.9% | $3,376 / 25.1% | $7,342 / 8.6% | $5,037 / 15.2% | $4,791 / $2,537 / $6,394 / $4,270 |
| This book with plain trailing stops (BOOK-PLAIN) | $4,350 / 20.9% | $2,926 / 30.1% | $6,334 / 10.8% | $4,545 / 17.2% | $4,214 / $2,800 / $6,160 / $4,388 |
| The candidate: every stop trails (ONE-NUMBER) | $5,233 / 10.4% | $3,010 / 20.8% | $6,260 / 10.1% | $4,190 / 17.8% | $5,086 / $2,885 / $5,918 / $3,899 |
| This book, somebody there until 1:00 PM | $7,142 / 8.8% | $4,331 / 18.6% | $7,912 / 6.8% | $5,358 / 11.7% | $6,607 / $3,913 / $7,406 / $5,001 |

- **Two plans pass the rule in all four cells: two orders, and this book run by the platform.** The rule then takes the one with the higher average in the worst case inside a minute: two orders, $4,817 against $4,498. In the normal way of counting this book is ahead, $5,399 against $4,917, but it needs up to four linked orders a day.
- **The candidate itself fails,** by a hair: in the last cell 0.6 points more of its histories end below zero than Morning v1's, 0.5 was the limit.
- **Against Morning v1 left alone** two orders make +67% / +46% / +23% / +9% (the four cells), in the older years +68% and +114%. Against Morning v1 with somebody there until 1:00 PM: +24% / +31% / +4% / +3%.
- **The fairest comparison** (added later, in the next table): Morning v1 watched from 6:35 to 8:15 and then left alone, against two orders whose second one is cancelled at 8:15 if it hasn't filled. Two orders make +20% / +24% / +8% / +8%, in the older years +2% and +27%, and fewer of their histories end below zero in every period (11.7% against 13.2%, 9.9% against 14.8%, 9.4% against 19.5%, 9.4% against 11.3%).
- **It doesn't replace this book.** With somebody there until 1:00 PM the book makes more; two orders make -22% / -16% / -22% / -20% against it. The two can be mixed day by day, a day doesn't know what was traded the day before.
- **More tuning doesn't help:** 498 more settings, each time chosen on three of the four periods and looked at on the fourth, were on average 1% ahead of two orders there or 9% behind them, depending on how they are chosen (`more_settings.txt`).

**When to cancel the 7:30 order (information, added after the judged run).** The test assumed that it cancels itself at 10:00. On a prop firm's account that may not work, see below. It doesn't have to:

| The 7:30 order is cancelled ... | 2011-13 | 2014-19 | 2019-22 | 2022-26 | 2019-22, a quarter gone | 2022-26, a quarter gone |
|---|---|---|---|---|---|---|
| at 7:45 | $3,960 | $6,223 | $6,531 | $6,521 | $4,367 | $4,533 |
| at 8:00 | $4,628 | $7,378 | $5,564 | $6,427 | $3,533 | $4,498 |
| at 8:15 | $5,248 | $7,147 | $5,877 | $6,631 | $3,830 | $4,625 |
| at 8:30 | $5,230 | $6,998 | $5,337 | $6,762 | $3,557 | $4,748 |
| at 9:00 | $6,127 | $6,978 | $5,259 | $6,489 | $3,446 | $4,498 |
| at 10:00, as tested | $6,206 | $7,169 | $5,541 | $6,194 | $3,620 | $4,312 |
| never | $6,085 | $6,475 | $5,232 | $5,451 | $3,368 | $3,663 |
| (no 7:30 order at all) | $3,900 | $7,366 | $4,795 | $5,327 | $2,736 | $3,677 |
| (Morning v1, somebody there until 8:15) | $5,137 | $5,636 | $4,908 | $6,123 | $3,088 | $4,286 |
| (Morning v1, left alone) | $3,685 | $3,345 | $3,316 | $5,030 | $2,479 | $3,965 |

**What an almost empty account does at 6:35 (information, added with the indicator's v3.0; `low0-5`).** A platform's trailing stop has one distance. As judged, a stop that had to go closer stayed there until the price had run far enough and then followed 0.25 behind, which takes a second order. Average money / below zero, the 7:30 order cancelled at 8:15:

| When 0.25 of the range doesn't fit, the 6:35 stop is ... | 2011-13 | 2014-19 | 2019-22 | 2022-26 | 2019-22, a quarter gone | 2022-26, a quarter gone |
|---|---|---|---|---|---|---|
| closer at first, then 0.25 behind the best price (as judged; two orders, one after the other) | $5,248 / 11.7% | $7,147 / 9.9% | $5,877 / 9.4% | $6,631 / 9.4% | $3,830 / 16.4% | $4,625 / 16.7% |
| **closer, and it stays there (BUSY DAY in v3.0)** | $5,177 / 11.6% | $6,704 / 11.1% | $6,202 / 8.4% | $6,671 / 8.9% | $4,058 / 15.8% | $4,607 / 16.2% |
| closer, and it trails at that distance | $5,170 / 12.1% | $7,165 / 9.7% | $5,534 / 10.5% | $6,446 / 10.0% | $3,475 / 19.1% | $4,448 / 17.4% |
| no 6:35 trade then | $5,478 / 11.2% | $6,609 / 10.6% | $5,249 / 11.6% | $6,402 / 10.1% | $3,385 / 19.3% | $4,453 / 16.2% |

- The worst case inside a minute, the same rows: $4,962 / $6,663 / $5,818 / $6,405 / $3,824 / $4,441; $4,902 / $6,320 / $6,132 / $6,454 / $4,018 / $4,467; $4,802 / $6,375 / $5,222 / $5,957 / $3,337 / $4,135; $5,214 / $6,185 / $5,191 / $6,171 / $3,335 / $4,264.
- **v3.0 has the plain fixed stop:** one order, nothing to change later, and in the six columns between 6% less and 6% more than the judged rule. A trailing stop at the closer distance is the weakest of these three in five of the six columns, in the worst case too. It was chosen after looking at this table, and most of its differences are small.

**Every year, one funded 25K that starts every day fresh** (1 MNQ, every day at today's Nasdaq level, after costs; 2026 until Nov 20)

| Year | Two orders | This book by the platform | Morning v1, left alone | Morning v1, somebody there | This book, somebody there |
|---|---|---|---|---|---|
| 2011 | $11,850 | $11,478 | $9,008 | $8,033 | $12,641 |
| 2012 | $9,708 | $13,689 | $6,499 | $7,891 | $12,119 |
| 2013 | $6,643 | $8,122 | $7,481 | $7,468 | $7,891 |
| 2014 | $15,063 | $22,173 | $8,877 | $9,039 | $23,593 |
| 2015 | −$300 | $873 | −$7,593 | −$7,098 | $1,153 |
| 2016 | $10,017 | $13,798 | $3,388 | $6,127 | $12,487 |
| 2017 | $6,936 | $10,984 | $7,438 | $6,517 | $9,450 |
| 2018 | $7,086 | $12,467 | $6,591 | $10,949 | $11,709 |
| 2019 | $9,131 | $12,570 | $6,288 | $5,801 | $13,188 |
| 2020 | $7,127 | $3,144 | $9,990 | $6,271 | $4,550 |
| 2021 | $8,163 | $14,387 | $6,971 | $4,776 | $14,553 |
| 2022 | $13,970 | $22,007 | $10,909 | $13,506 | $25,455 |
| 2023 | $6,592 | $7,038 | $754 | $685 | $8,434 |
| 2024 | $9,067 | $14,117 | $13,360 | $8,997 | $15,157 |
| 2025 | $9,725 | $12,164 | $10,623 | $9,513 | $10,589 |
| 2026 | $9,848 | $13,567 | $6,934 | $11,459 | $13,165 |
| **All** | $140,627 | $192,578 | $107,519 | $109,934 | $196,135 |

**More information (2011-13 / 2014-19 / 2019-22 / 2022-26)**
- **Late at 6:35,** at the market, the stop measured from the own fill: 1 minute -13% / -24% / -1% / +5%, 5 minutes -19% / -18% / +5% / +8%, 15 minutes +14% / -38% / +13% / +6%. It can cost up to a third; the periods don't agree.
- **No 3:10 PM trade** in the evaluations: +10% / -15% / -17% / +8%.
- **A platform that moves the stop to the entry by itself 0.1 ahead isn't a good idea.** In the worst case inside a minute Morning v1 falls to $2,248 / $1,203 / $3,189 / $1,887. By hand after the alert, as its author means it, the stop moves at the end of a minute, which is what round 70 counted.

**What runs without anybody**
- Lucid: "Any open positions will be automatically closed by Lucid Trading at 4:45 PM EST" and "Holding a position past this time does not result in a failed account" ([Lucid](https://support.lucidtrading.com/en/articles/11404729-allowed-trading-times), Aug 26 2026). The test closes at 1:40 PM Pacific, the last minute of the data.
- Tradovate's own trailing stops, stops and targets run on its servers, with the computer off; scheduled cancels do on live accounts, not on "demo and prop-firm accounts" ([CrossTrade](https://crosstrade.io/docs/tradovate/order-types-and-exits), a third party). Nothing from Tradovate itself was found about it.
- From TradingView's order panel there is no trailing stop on Tradovate ([TradingView](https://in.tradingview.com/support/solutions/43000703849)); it has to be placed in Tradovate.

**Two mistakes of mine, found by checking, and what they changed.** The first judged run took money for the second contract's risk from the 7:30 order on the wrong days, and its worst case forgot that a second contract can be filled and stopped in the same minute. With both repaired this book run by the platform went from $4,963 over $4,906
to $4,498 in the worst case, and two orders ($4,817, untouched by either) became the winner. Which plans pass didn't change.

**Checks**
- The new engine gives this book's funded day (12,354 random accounts), its evaluation (4,118 days) and 800 whole years each of this book and Morning v1 again, 0 differ.
- `r71_check.py` plays every order minute by minute in plain Python, as a platform would, and keeps the accounts, purchases and payouts a second time: 27,839 account days of four plans and 1,280 whole years, 0 differ, two of the other times of cancelling and the exact plan of v3.0 (in the worst case too) among them. The 6:35 signal again from the raw minutes: 0 of 4,058 days differ.

```bash
ONR_OD_K=0.05 python3 -I r71_free.py R59_DATA_DIR OUT.txt judged0        # judged0-3, old0-1, cancel0-5, low0-5, days, same
ONR_OD_K=0.05 python3 -I r71_check.py R59_DATA_DIR OUT.txt 0/4
ONR_OD_K=0.05 python3 -I r71_more.py R59_DATA_DIR WORK_DIR 0/4          # four parts, then: r71_more.py sum WORK_DIR OUT.txt
```

It is in the indicator since v3.0 (BUSY DAY), not on the website and not in the forward test.

## Every year of ONR Morning v1 (Dec 31 2026; `r70_years.py`, `r70_tables.py`, `r70_flaws.py` → `results_mnq_dec2/results_r70/years/`)

The user asked for all years and all backtested data of the friend's indicator on the website, without mistakes. Every full trading day from Jan 3 2011 to Dec 31 2026 was run with its rules: 3,983 days, 4,451 trades.

**How the money is counted:** one funded Lucid 25K that starts every day fresh, 1 MNQ, as the indicator draws its trades. Every day is replayed with the Nasdaq at 28,200 that morning, because a move of 1% was worth $46 on one MNQ in 2011 and $562 in 2026. 0.75 tick lost on every market and stop fill, $1.00 a contract. "Your plan" is this book's funded Lucid 25K (v2.9) counted the same way. Even: within $15 of nothing, as the indicator counts.

| Year | Days | Trades | Won / even / lost | 6:35 trade | 7:30 order | In all | An evaluation instead | Deepest drop | Your plan |
|---|---|---|---|---|---|---|---|---|---|
| 2011 | 251 | 270 | 86 / 101 / 83 | $1,591 | $6,442 | **$8,033** | $10,129 | $3,494 | $12,641 |
| 2012 | 247 | 266 | 79 / 109 / 78 | $2,390 | $5,501 | **$7,891** | $11,640 | $2,005 | $12,119 |
| 2013 | 249 | 277 | 85 / 114 / 78 | $4,306 | $3,161 | **$7,468** | $18,635 | $2,115 | $7,891 |
| 2014 | 248 | 274 | 87 / 103 / 84 | $9,546 | −$506 | **$9,039** | $12,598 | $1,770 | $23,593 |
| 2015 | 250 | 267 | 60 / 103 / 104 | −$4,053 | −$3,046 | **−$7,098** | −$9,959 | $9,508 | $1,153 |
| 2016 | 251 | 261 | 80 / 100 / 81 | $4,802 | $1,325 | **$6,127** | $10,078 | $1,283 | $12,487 |
| 2017 | 245 | 282 | 86 / 121 / 75 | $4,185 | $2,333 | **$6,517** | $15,734 | $1,235 | $9,450 |
| 2018 | 248 | 288 | 91 / 110 / 87 | $10,749 | $200 | **$10,949** | $10,290 | $2,750 | $11,709 |
| 2019 | 249 | 264 | 74 / 115 / 75 | $3,829 | $1,972 | **$5,801** | $13,307 | $2,670 | $13,188 |
| 2020 | 251 | 288 | 88 / 104 / 96 | $7,348 | −$1,077 | **$6,271** | $6,809 | $4,325 | $4,550 |
| 2021 | 251 | 292 | 86 / 114 / 92 | $1,802 | $2,973 | **$4,776** | $1,619 | $2,370 | $14,553 |
| 2022 | 250 | 281 | 95 / 115 / 71 | $7,871 | $5,635 | **$13,506** | $12,139 | $1,720 | $25,455 |
| 2023 | 248 | 277 | 69 / 122 / 86 | −$321 | $1,007 | **$685** | $2,460 | $3,129 | $8,434 |
| 2024 | 249 | 290 | 86 / 129 / 75 | $2,548 | $6,449 | **$8,997** | $17,200 | $2,786 | $15,157 |
| 2025 | 247 | 294 | 93 / 119 / 82 | $4,079 | $5,434 | **$9,513** | $13,278 | $2,206 | $10,589 |
| 2026 | 249 | 280 | 94 / 118 / 68 | $7,144 | $5,526 | **$12,670** | $17,257 | $2,379 | $16,348 |
| **All** | 3,983 | 4,451 | 1,339 / 1,797 / 1,315 | $67,814 | $43,330 | **$111,144** | $163,213 | $9,508 | $199,318 |

- **15 of 16 years made money,** $6,947 on average; 2015 lost $7,098. This book made money in all 16, $12,457 on average, and more than the friend's plan in every year but 2020.
- **Trades:** 30.1% won, 40.4% ended about even, 29.5% lost; $25 on average. Most lost ones in a row: 13, most won ones: 12 (even ones left out).
- **Days:** 33% made money, 28% made $100 or more, 10% lost $300 or more. Worst day −$600, best day $499. 70% of 192 months made money.
- **The longest dry stretch:** $9,508 down from 2015-01-16 to 2015-12-28, made up on 2017-07-05. This book's deepest drop is as deep, $9,558.
- **At a range of 500 to 600 points, as now:** $49 a day on average over 350 days, 10.6% of them lose $300 or more.

**Evaluations and funded accounts, by the year they were started in.** One of each started on every session; "a year of buying" is one evaluation every 7 sessions, at most 19, over 252 sessions, 90% of the payouts, before tax. 2026: starts until Oct 26, the last one of which everything is decided.

| Started in | Evaluations that pass | Funded that pay at least once | To you from a funded one | A year of buying, average | Such years below zero | Your plan: evaluations pass | Funded that pay | To you | A year, average | Below zero |
|---|---|---|---|---|---|---|---|---|---|---|
| 2011 | 48.4% | 51.2% | $553 | $2,159 | 20.5% | 54.3% | 52.3% | $832 | $8,536 | 1.9% |
| 2012 | 49.4% | 52.9% | $704 | $4,466 | 0.0% | 38.2% | 55.6% | $864 | $4,670 | 2.3% |
| 2013 | 54.7% | 72.1% | $1,409 | $12,831 | 0.0% | 50.0% | 66.3% | $1,289 | $15,257 | 0.0% |
| 2014 | 52.1% | 78.6% | $1,220 | $6,462 | 26.1% | 56.0% | 68.1% | $1,769 | $15,889 | 0.0% |
| 2015 | 25.5% | 6.9% | $62 | −$285 | 74.5% | 48.3% | 46.7% | $756 | $3,660 | 17.8% |
| 2016 | 50.4% | 77.1% | $748 | $6,208 | 0.0% | 51.2% | 64.3% | $720 | $3,036 | 5.0% |
| 2017 | 54.4% | 74.2% | $1,199 | $8,372 | 0.0% | 42.1% | 62.7% | $1,057 | $8,460 | 1.2% |
| 2018 | 44.2% | 58.1% | $977 | $7,027 | 8.5% | 48.1% | 38.8% | $950 | $7,946 | 10.9% |
| 2019 | 49.2% | 52.3% | $713 | $7,473 | 0.0% | 34.9% | 58.5% | $903 | $5,304 | 0.0% |
| 2020 | 53.3% | 51.0% | $663 | $3,288 | 14.3% | 43.2% | 43.6% | $818 | $9,725 | 3.1% |
| 2021 | 37.5% | 45.9% | $648 | $2,617 | 2.7% | 33.2% | 54.8% | $1,476 | $10,743 | 0.0% |
| 2022 | 50.0% | 46.9% | $590 | $3,389 | 7.4% | 42.2% | 45.3% | $903 | $6,312 | 13.2% |
| 2023 | 34.1% | 30.2% | $361 | $2,652 | 36.8% | 31.4% | 44.6% | $878 | $3,893 | 1.2% |
| 2024 | 58.7% | 66.8% | $1,114 | $10,250 | 0.8% | 52.1% | 64.9% | $1,262 | $13,800 | 0.4% |
| 2025 | 51.2% | 43.8% | $582 | $4,343 | 10.1% | 48.8% | 46.9% | $610 | $3,684 | 3.5% |
| 2026 | 56.6% | 71.7% | $1,286 | – | – | 46.7% | 63.2% | $1,166 | – | – |
| **All** | 48.0% | 54.8% | $796 | $5,414 | 13.4% | 45.0% | 54.7% | $1,014 | $8,054 | 4.0% |

- By accounts the friend's plan was ahead in 3 of 15 start years (2016, 2019, 2025), this book in 12.

**A fixed copy.** The six mistakes of *Round 70* are corrected in a copy of the indicator, "ONR Morning v1 fixed". It is on the website, not in this repository, because the indicator isn't ours. Nothing else was changed: it makes the same trades as v1. The friend's Claude says that its v1.1 fixes the same six; that version hasn't been seen here.

**Checks**
- The friend's own code ran bar by bar over all 16 years: 4,201 trades against the rules in plain Python, none differs in side, contracts, prices, minute or ending. (At the data's own prices, without scaling.)
- Every day of the table twice, in plain Python and in the fast version: 3,983 days, 0 differ. 360 evaluations, 360 funded accounts and 120 years of buying in plain Python: 0 differ.
- The fixed copy: 46,534 trades of random accounts and the same 4,201 trades, 0 differ. Each mistake tried again, 58 checks, none fails. The words on its panel for 7,164 random accounts at 6:35 and 7:30 AM against a second calculation: 0 differ. Seven mistakes planted in the panel: all noticed.
- Its holidays, half days and weekends from 2011 to 2031 against this book's calendar: 7,667 days, 0 differ.
- **Caught on the way:** the 1-minute file is back-adjusted. Its old prices are a constant factor above the real ones, 21% in 2011 and nothing since September 2026. Moves in percent are right, so nothing at today's price level changes, but the prices of old trades would have been wrong. So the list of all trades has none; the last 60 trades come from the 5-minute file, whose prices are real.
- Nov 23 to Dec 31 2026 runs on 5-minute bars, everything before on 1-minute bars. Until Nov 23 2018 the prices are a price feed's, then the Nasdaq future's. Dec 31 from Yahoo: the same bars as the March contract's, its range 3.1% above the index's.

```bash
ONR_OD_K=0.05 python3 -I r70_years.py trades R59_DATA_DIR DATA_DIR WORK_DIR 0/4       # four parts, then the same with accounts; code ... FRIENDS_FILE.pine and again are the checks
ONR_OD_K=0.05 python3 -I r70_years.py tables R59_DATA_DIR DATA_DIR WORK_DIR 4 results_mnq_dec2/results_r70/years INDEX_DAILY.json INDEX_LAST.json
ONR_OD_K=0.05 python3 -I r70_flaws.py fixed R59_DATA_DIR FIXED_FILE.pine OUT_DIR DATA_DIR 0/4
ONR_OD_K=0.05 python3 -I r70_flaws.py panel DATA_DIR FIXED_FILE.pine OUT_DIR 0/4
```

## Round 70: the friend's "ONR Morning v1" for Lucid 25Ks (Dec 31 2026; `PREREG_R70.md`, `r70_morning.py`, `r70_check.py`, `r70_flaws.py` → `results_mnq_dec2/results_r70/`)

The user pasted the friend's new indicator and asked how it differs. Its code isn't in this repository, because it isn't ours. It is the simple plan that the friend's Claude suggested on Dec 30 (*Round 68*, "simple with 6:35"), now for up to six accounts on one panel.

| | This book (v2.9) | ONR Morning v1 |
|---|---|---|
| Evaluation | one trade a day: 3:10 PM, else 6:35 AM | the same trades as the funded account, nothing at 3:10 PM |
| 6:35 AM | stop 0.35, a second contract at +0.15 with both stops then at the first entry, trail 0.25, no target | one contract, stop 0.5, to the entry once 0.1 ahead, then a trail of 0.5, take-profit $500 |
| 7:30 AM | without a 6:35 trade orders on both sides, else on its side; stop 0.25, target 0.5 | one order, only when flat and the 6:35 trade didn't reach its take-profit; without a signal on the side of the middle where the price is; stop 0.25, target 0.5 but at most $500 |
| Two trades at once | yes | never |
| Risk a day | $600, or the room minus $10 | the same (evaluations minus $5) |
| Given up below | $50 of room (evaluations $50) | $75 (evaluations $50) |

(Stops in average ranges. Both measure the range the same way: 543.54 points after Dec 30.)

**The result (judged; one evaluation every 7 sessions, at most 19, 252 sessions, 1-minute bars, 2,000 histories a cell, before tax)**

| Average money / histories below zero / payout 2 after | 2019-22, full edge | 2019-22, a quarter gone | 2022-26, full edge | 2022-26, a quarter gone |
|---|---|---|---|---|
| This book | $7,142 / 8.8% / 63 | $4,331 / 18.6% / 81 | $7,912 / 6.8% / 59 | $5,358 / 11.7% / 69 |
| Morning v1 everywhere | $4,462 / 18.9% / 82 | $2,755 / 27.8% / 97 | $5,954 / 11.5% / 68 | $4,178 / 17.2% / 79 |
| ... only in evaluations | $6,087 / 16.7% / 77 | $3,636 / 26.2% / 97 | $9,060 / 6.6% / 57 | $6,302 / 12.2% / 69 |
| ... only in funded accounts | $4,525 / 14.1% / 71 | $2,918 / 21.2% / 86 | $5,322 / 11.8% / 71 | $3,823 / 17.1% / 80 |

- **None of the three passes** (it takes all four cells). Everywhere: 0 of 4. Only in funded accounts: 0 of 4. Only in evaluations: 2 of 4, both in 2022-26. Which years the friend's rules were chosen on is one of the questions to its Claude.
- **Older years (information):** everywhere +1% in 2011-13 and -32% in 2014-19; only in evaluations +13% and -7%; only in funded accounts -9% and -33%.
- **One funded day with the whole $1,000 of room, Dec 2019 - Nov 2026:** $55 against $32 on average. The difference is $22.5 with a standard error of $8.5 (2014-19: $25.6 and $7.4; 2011-13: $9.0 and $9.5).
- **Other settings:** with the friend's commission of $1.34 -38% and -25%, on 5-minute bars -32% and -14%.
- **Without the 3:10 PM trade (information):** somebody who never takes it, so that every evaluation trades 6:35 AM only, still makes more with this book than with Morning v1: $5,641 / $3,297 / $7,960 / $5,795 in the four judged cells, $6,570 in 2011-13 (about the same) and $6,814 in 2014-19. The 3:10 PM trade
  itself was worth 21 to 24% in Dec 2019 - Nov 2022 and nothing since Dec 2022.
- **Counted the friend's way** (*Round 69*; every start day, 2011-13 / 2014-20 / 2021-25), payout 2 and median money: this book 77 / 77 / 77 and $9,404 / $7,924 / $6,893, Morning v1 83 / 90 / 94 and $5,929 / $5,395 / $4,481. The friend's engine had 82 / 74 / 69 and $7,140 / $8,980 / $7,206 against 85 / 81 / 92 and $6,145 / $5,435 / $4,735 for the same two plans on Dec 30.

**Moving the stop by hand (information).** Both plans need somebody who moves a stop to the entry. In the friend's plan that moment comes on 87 to 89% of the 6:35 trades, half of the time within 5 to 8 minutes, 9 times of 10 within 48 to 86.

| Average money, stop moved ... | 2019-22 | 2022-26 | 2011-13 | 2014-19 |
|---|---|---|---|---|
| Morning v1, at once | $4,521 | $5,832 | $6,099 | $5,424 |
| ... 1 or 2 minutes late | $4,416 / $4,445 | $6,733 / $6,472 | $5,896 / $5,636 | $5,385 / $4,927 |
| ... 5 or 10 minutes late | $3,339 / $1,938 | $5,236 / $5,439 | $4,750 / $5,316 | $4,422 / $4,365 |
| ... never | $2,393 | $4,098 | $3,869 | $3,653 |
| This book, at once | $7,142 | $7,911 | $6,498 | $7,978 |
| ... 5 or 10 minutes late | $6,508 / $6,101 | $7,675 / $7,411 | $6,285 / $6,246 | $7,866 / $7,729 |
| ... never | $5,306 | $6,782 | $5,603 | $7,256 |

- "A minute or two late is fine", as the friend's header says, holds. Ten minutes doesn't. This book loses less, because its trail runs on the platform without anybody.
- The friend's trail after the stop has been moved makes no difference (within 2% in all four periods), whether it runs all the time, only when an alert names it, or never. It could go.
- Neither of its two trades carries the plan in every period: without the 6:35 trade it makes +22% / -9% / +43% / -39%, without the 7:30 order -16% / -37% / -51% / +33% (2019-22 / 2022-26 / 2011-13 / 2014-19).

**Mistakes found in it, each one confirmed by running its code** (`r70_flaws.py`; 1-minute and 5-minute bars since Nov 2018)
1. **A lost alert.** If the price gets 0.1 of the range ahead in the last bar before 7:30, the 7:30 alert ("still in, no order") replaces "MOVE THE STOP TO YOUR ENTRY". On a 5-minute chart 18 of 1,268 times (two more at 1:00 PM, where it doesn't matter), on a 1-minute chart 1 of 1,269.
2. **The words and the code differ.** If the price is already back behind the entry, the text says to leave the stop where it is; the code gets out at the next bar's open. On a 1-minute chart 19 of 1,497 trades, on a 5-minute chart 117 of 1,498. In money it makes little difference on 1-minute bars: within 2% since 2014, -7% in 2011-13.
3. **Good Friday isn't in its calendar.** On the evening of Mar 25 2027 the panel says "tomorrow 6:35 AM", and CME is closed that day. Its half days are the same as here, 183 from 2011 to 2031.
4. **Charts of 2, 3 and 4 minutes give other trades.** 6:35 isn't the end of a bar there, so the signal comes at 6:36: another one on 407 of 1,961 days. On a 4-minute chart the bar with the 6:30 open is missed: 853 days and 37% less money. Only 1 and 5 minutes work.
5. **A balance typed between the two trades counts the loss twice.** The tooltip says to update it "after the trade has closed". For an account with $700 of room, whose 6:35 trade lost and which had a 7:30 order, the order disappeared on 6 of 22 days. It should say: after 1:00 PM.
6. **No warning on a late chart.** With TradingView's free data the 6:35 signal arrives at 6:45 and looks as if it were on time.
- The text as pasted has 3,989 hard spaces (from the app it was copied out of). TradingView may refuse them; the file itself is probably clean.

**Worth taking from it:** all accounts on one panel, each with its own size, stop, target and room. Here every account needs its own copy of the indicator.

**Checks**
- The friend's own code, run bar by bar (`pine_run.py`, which now also reads what that file uses), against its rules written a second time in plain Python: 29,250 trades on 5-minute bars and 17,284 on 1-minute bars, fresh and random accounts, 0 days differ. Twelve rules changed one at a time: every change is noticed.
- The fast version against plain Python: 3,744 trades with slippage, late stops and the three trails, 0 days differ. Whole years of evaluations, funded accounts and payouts: 480, 0 differ, for all four ways and for this book without 3:10 PM.
- A mistake of mine on the way: the first run of the late stops had the same result for 0 to 10 minutes in the newer years, because a "not yet" marker was smaller than the bar numbers there. Fixed, and the delay is part of the plain check since then.
- Both plans in one person's accounts would never have held opposite positions (Nov 2018 - Nov 2026), so Lucid's rule against hedging across accounts isn't touched.

```bash
ONR_OD_K=0.05 python3 -I r70_morning.py R59_DATA_DIR OUT.txt judged0        # judged0-3, old0-1, comm0-1, bars0-1, late0-3, friend, days
ONR_OD_K=0.05 python3 -I r70_check.py pine DATA_DIR FRIENDS_FILE.pine OUT.txt 0/4        # with R59_DATA_DIR: 1-minute bars
ONR_OD_K=0.05 python3 -I r70_check.py fast R59_DATA_DIR OUT.txt
ONR_OD_K=0.05 python3 -I r70_check.py business R59_DATA_DIR OUT.txt 0/4
ONR_OD_K=0.05 python3 -I r70_flaws.py chart R59_DATA_DIR FRIENDS_FILE.pine OUT_DIR 5 0/4        # then: frames OUT_DIR, rest R59_DATA_DIR FRIENDS_FILE.pine OUT_DIR DATA_DIR
```

## Round 69: a closer stop instead of no trade (Dec 30 2026; `PREREG_R69.md`, `r69_closer.py`, `r69_check.py` → `results_mnq_dec2/results_r69/`)

The friend's Claude asked why its engine is 21 to 25 days faster to the second payout with this book's settings, although the trades agree. Its rules for the one-order version say: "If the normal stop would risk more, place it closer from the start."
Its full version does this too, down to a cushion of $75 (a guess when this was written, confirmed later that day). The $50 is this book's own level for evaluations; $75 comes out the same, see below.

**The rule.** NOW: a funded trade is only taken if its whole stop fits into what is left of the day's $600 (or of the cushion minus $10, if that is less), and an account is given up below a cushion of $200. CLOSER: a stop that doesn't fit is put as close as it has to
be, and the account is traded down to a cushion of $50. Everything else stays: the add, the trail, the targets, the times, the evaluations.

One new Lucid 25K evaluation at the start, then one every 7 sessions (at most 19, five accounts open), 252 sessions, no funded overnight trade, 1-minute bars, 2,000 histories a half, before tax:

| | Edge | Payout 2 after | Average money | Ends below zero | Average against NOW |
|---|---|---|---|---|---|
| Dec 2019 - Nov 2022 | full | 72 → 63 sessions | $6,374 → $7,116 | 11.5% → 8.8% | +12% |
| | a quarter gone | 88 → 81 | $3,909 → $4,305 | 20.4% → 18.7% | +10% |
| Dec 2022 - Nov 2026 | full | 65 → 59 | $6,915 → $7,900 | 8.9% → 6.8% | +14% |
| | a quarter gone | 73 → 69 | $4,845 → $5,354 | 15.3% → 11.8% | +11% |

- **It passes the rule written before the run** (average higher, at most 0.5 points more losing histories, payout 2 not later, in both halves and with both edges). The years had been seen in a first look, so this says "holds in both halves", not "new evidence".
- **It needs both parts.** The closer stop with the account still given up below $200 loses 5 to 16%. Giving up at $50 without the closer stop changes little (+1 to +8%), because hardly any trade fits then. Below $100 instead of $50 it is +6 to +11%, below $150 about nothing.
- **Why it works:** an account close to its limit costs nothing more when it is lost, but it can still recover to a payout. Skipping its trades throws that chance away.
- **Older years, information:** 2011-13 +11%, 2014-19 +22%. **Every range at 536 points:** +40% / +23%, because at that range many trades don't fit.
- **5-minute bars, information:** −2% / +7%. They count a close stop as hit too often: the first hour's trade with a stop of 60 points is "stopped" in the very bar it is filled in 23.4% of the time, on 1-minute bars 3.2% (the price was there before the entry).
  This was first read as "it needs clean fills". That was wrong: worse fills hardly change the gain, see below.
- **In practice:** after a 6:35 trade at a range of 544 points, $220 of the $600 is left, so the 7:30 order gets a stop of 109 points instead of 136. With a cushion of $300 the drive's stop is 144.5 points instead of 190.
- **Not part of it:** the bigger accounts, Topstep, the three-year plan. The user said not now first and "Add it" later on Dec 30: it is in the indicator since v2.9, for a funded Lucid 25K only.
- **The smallest stop is 19 points in the indicator,** 10 in the test. With a cushion of $50 one MNQ still gets 19.5, so nothing is lost: +12% / +11% / +14% / +11% in the four cells above, the same as with 10, 20 or 30 points (`r69_least.py` → `least.txt`).

**Checks:** the evaluation, the funded account, the purchases and the payouts were written a second time in plain Python, bar by bar: 480 histories, 0 differ in any payout or dollar.

### Why the two engines differ (information; `r69_gap.py` → `gap.txt`)

The friend's figures come from 1-minute bars, the tables of round 68 from 5-minute ones. Its start years and its way of counting (two payouts on a day count once, a passed evaluation waits for a funded place), medians of every start day, started 2011-13 / 2014-20 / 2021-25:

| | Sessions to payout 2 | Money after 12 months |
|---|---|---|
| **Full book, no funded overnight:** the friend | 82 / 74 / 69 | $7,140 / $8,980 / $7,206 |
| here, 5-minute bars | 80 / 108 / 92 | $6,745 / $4,803 / $4,193 |
| here, 1-minute bars | 80 / 94 / 88 | $6,873 / $5,925 / $4,397 |
| here, 1-minute bars and the closer stop | 77 / 78 / 77 | $9,404 / $7,881 / $6,889 |
| **One order and the 06:35 trade:** the friend | 85 / 81 / 92 | $6,145 / $5,435 / $4,735 |
| here, 1-minute bars | 83 / 88 / 93 | $6,354 / $5,150 / $4,669 |
| **07:30 order only:** the friend | 73 / 135 / 108 | $7,032 / $1,882 / $5,611 |
| here, 1-minute bars | 78 / 163 / 115 | $7,645 / $1,317 / $4,780 |

- **The drive counts from 0.05 of the range,** as in the indicator.
- **The 07:30 order alone, its own list of figures** (the friend / here, 1-minute bars): evaluations pass 58 / 47 / 47% and 57 / 48 / 48%; paid out on average $9,344 / $4,125 / $7,272 and $9,299 / $3,733 / $6,988; days with a payout 12.2 / 5.2 / 8.4 and 12.3 / 4.5 / 7.8.
- **First not explained, then found to be counted differently (below):** 49% of its funded accounts started in 2014-20 are paid at least once with the 07:30 order alone, 36% here. Still open: $831 of the median in 2021-25, although the average paid out differs by 4%: payouts come in steps of $450 to $900, so a median jumps. Ten of this engine's rules changed one at a time didn't close either.

### The friend's exact rule, and worse fills (Dec 30 2026, information; `r69_reply.py` → `reply_*.txt`)

Its second message gave the rule word for word: all trades of a day together risk $600, or the cushion minus $10 if that is less; a stop that doesn't fit goes where the trade risks exactly what is left; under $50 left no trade; a funded account is given up below $75.
Average money after 12 months against skipping the trade and giving up below $200, its start days and its way of counting (started 2011-13 / 2014-20 / 2021-25):

| | The friend's engine | This engine |
|---|---|---|
| Closer stop, still given up below $200 | −15 / −4 / −1% | +4 / +2 / +11% |
| Trade skipped, down to $75 | −7 / −5 / −1% | −4 / +5 / +10% |
| **Both** | **−2 / +28 / +27%** | **+26 / +32 / +35%** |
| Both, every fill 0.5 points a side worse | −3 / +23 / +31% | +18 / +43 / +32% |

At your pace, on round 69's own histories (Dec 2019 - Nov 2022 / Dec 2022 - Nov 2026), both together with a cushion of $75: +10% / +14%; every fill 0.5 points a side worse +11% / +16%, 1 point worse +10% / +13%. With $50: +12% / +14%, +11% / +17%, +12% / +14%.

- **Two engines written separately agree since 2014,** real futures included. In 2011-13, the oldest price feed, they don't: −2% there, +26% here.
- **Funded accounts paid at least once, the 07:30 order alone.** The friend opens one on every start day and follows it to its end; the 36% here only counted what happened inside the 12 months. Counted its way: 75 / 46 / 52% here, 63 / 49 / 53% there. By start year from 2014 to 2020:
  94 / 33 / 50 / 48 / 32 / 28 / 36% here, 90 / 39 / 62 / 52 / 34 / 24 / 43% there. With a flat $500 target 2014-20 falls to 43% here and 46% there.

**Checks:** the unchanged rule gives round 69's judged averages again ($6,374 and $6,915), and the closer stop down to $50 comes within $5 of round 69's. The share of paid accounts was counted a second time with round 68's own funded account, stepped from plain Python: the same in every year.

## Indicator v2.9 (Dec 30 2026; `indicators/onr_book.pine`; `pine_panel.py`, `pine_check.py`, `alarm29.py` → `results_mnq_dec2/results_ind29/`)

**What it does differently**
- **The closer stop** on a funded Lucid 25K (*Round 69*), with the account traded down to a cushion of $50. The new input "FUNDED Lucid 25K: closer stop when the normal one doesn't fit" is on; off, the account trades as in v2.8.1 without the overnight trade.
- **A funded 25K skips the 3:10 PM trade by itself,** at Lucid and at Topstep. The old switch is only for the bigger accounts and LIVE now ("50K and bigger, and LIVE: skip the overnight trade") and stays off.
- **The alarm's levels of the two 25K accounts** follow the new rules (`alarm29.py`). The other nine accounts keep theirs.
- All other accounts make the same trades as in v2.8.1, to the cent.

**What the panel says differently**
- "Next step", "Last instruction", "Size and stops now" and "Open now" are the first rows, and every one has exact points, also for the first hour after a drive. Times are Pacific, in the list of trades too.
- An order on a bar that has not closed yet says "WAIT until this bar has closed, it can still change". Before, the drive's BUY or SELL showed from 6:30 on as if it were final.
- The drive's trigger is shown in full ticks, rounded up: 26.50 points where 0.05 of the range is 26.36. Until v2.8.1 it was rounded to the nearest tick (26.25 there), which can be a tick too small.
- "Last instruction" starts empty at 3:00 PM PT. Until v2.8.1 it still showed the day before, with its prices.
- On a late chart the panel no longer names 7:30 orders on an evaluation, or trades on half days.
- An evaluation's "day's money" is the sum its stop really uses (up to $5 more than shown before, once the cushion is under $610).
- The row "Skipped overnight signals" is gone.

**The inputs** are in the same places as in v2.8 and v2.8.1. The new one is the last in the code, so TradingView keeps the settings of the older ones; on the screen it stands under 5.

**Checked on the committed file**
- 61,829 trades of 31 settings against the backtest, 0 days differ, 48 orders with a closer stop among them (its paths walked bar by bar in plain Python, `r69_check.py`); 800 random accounts, 4,197 trades, 0 days differ, 507 orders with a closer stop among them.
- The panel against a second calculation: 42,483 comparisons, 0 differ. New: "Last instruction", its alert and "Open now" word for word after 3:10 PM, 6:35 and 7:30 AM of real sessions, also with the bar still forming. "Next step" at 2,400 moments of real sessions names exactly the trades the code itself took that day.
- Sixteen mistakes planted one at a time (a wrong smallest stop, a forgotten commission, the overnight trade back in, two missing words, a wrong minute ...): every one is noticed (`pine_mistakes.py`).
- Every name exists before it is used, nothing is left over, and the second parser (pynescript) reads the whole file. **TradingView's own compiler takes it too:** the user saved it there without an error.

## Indicator v2.8.1 (Dec 30 2026; `indicators/onr_book.pine`; `pine_panel.py`, `pine_check.py` → `results_mnq_dec2/results_ind281/`)

**No trade has changed.** What changed is what the panel says:
- **"Next step" only names trades this account takes.** Until v2.8 it said "Missed the overnight trade? ... you can still take it" every evening from 3:10 to 4:10 PM PT: also on a funded account that skips the trade, on evenings an evaluation skips, and without a signal. In the morning it said "Missed the drive?" on days
  without one, and it spoke of the first-hour orders although they no longer fitted into the day's money after a drive. Now it says that there is none, and why.
- **"Today's eval trigger"** no longer offers the 3:10 PM trade before 08:30 news.
- The text of "FUNDED / LIVE: skip the overnight trade" says that it belongs on for a funded 25K (*Round 68*). Its default is still off.
- The inputs are the same ones in the same places as in v2.8.

**Checked on the committed file**
- 57,319 trades of 29 settings against the backtest, 0 days differ; 400 random accounts, 2,184 trades, 0 days differ.
- Every row of the panel against a second calculation: 31,445 comparisons, 0 differ. New is a test on 2,398 moments of real sessions with random accounts, on time and 10 minutes late: the whole "Next step", and that it names exactly the trades the indicator's own code took that day.
- The second parser (pynescript) reads the whole file. **Not checked: TradingView's own compiler.**
- The test found two slips of the new text before it was finished (the last five minutes before 7:30, and a chart that still ends in the last session). Both are fixed.

## Round 68: one order a day until the second payout? (Dec 30 2026; `PREREG_R68.md`, `r68_simple.py`, `r68_check.py` → `results_mnq_dec2/results_r68/`)

The user pasted a suggestion from the friend's Claude: until the second payout one 07:30 Pacific breakout order a day, the same in evaluations and funded accounts, instead of this book. Its rules are in the pre-registration.

One Lucid 25K evaluation at the start and two a month after it, 252 sessions, 2,000 histories a half, prices at today's index level, 90% of payouts kept, before tax. Each cell: Dec 2019 - Nov 2022 / Dec 2022 - Nov 2026.

| | Sessions to payout 1 | to payout 2 | Money, typical | Money, average | End with a loss |
|---|---|---|---|---|---|
| The whole book (the indicator as set) | 64 / 58 | 102 / 93 | $4,020 / $4,417 | $4,941 / $5,426 | 10% / 10% |
| The same, no overnight trade in funded accounts | 62 / 55 | 96 / 83 | $4,898 / $6,195 | $5,854 / $7,107 | 7% / 5% |
| One order a day, 07:30 | 66 / 77 | 101 / 112 | $3,742 / $3,208 | $5,263 / $4,743 | 13% / 18% |
| One order a day and the 06:35 trade | 66 / 55 | 108 / 84 | $3,061 / $5,306 | $4,242 / $6,655 | 14% / 7% |
| Evaluations as now, funded accounts one order a day | 61 / 63 | 99 / 94 | $3,358 / $3,886 | $4,375 / $4,915 | 10% / 9% |
| The whole book, 1 trade in 4 missed | 72 / 64 | 116 / 102 | $3,545 / $3,772 | $4,505 / $4,853 | 14% / 12% |

- **One order a day misses the rule** (payout 2 at most 10% later, average money at most 10% lower, in both halves): 2022-26 is 20% later and 13% lower. In 2014-19 it made $2,234 against $5,115, in 2011-13 $8,234 against $5,879. It depends more on the years.
- **Without the funded overnight trade** passes in both halves (+$913 and +$1,681, each many standard errors from zero on the same histories). Why: the trade risks half the average range. At today's level that uses up most of the $600 for the day, and on
  most of those sessions the drive and the first hour no longer fit. At the actual, lower prices of 2019-22 the overnight trade was worth keeping (−$324 without it), so older rounds were not wrong; the market grew out of the $600.
  Every session's range set to 400 / 536 / 620 points: 2019-22 −$683 / +$657 / $0, 2022-26 +$1,553 / +$2,236 / $0 without it (above 590 points it never fits anyway).
- **At exactly today's range (536 points)** one order a day made more than the whole book in both halves ($6,544 / $5,489 against $4,371 / $4,298), with as many or more losing histories (12% / 17% against 12% / 12%). This was not the judged run. Without the funded overnight trade
  the whole book made $5,028 / $6,534 there with 9% / 6%.
- **Open losses:** the book's daily budget already keeps the open loss inside the room to the limit. Counting them changes 4 and 11 of 2,000 histories and the average by $2 and $8.
- **Not shown in this table:** Topstep, the bigger Lucid accounts and the 36-month plan; they are below. The published plan figures keep the funded overnight trade on.

Checks: the whole book against `account.py`, 18,585 account days, 0 differ; the pasted rules written a second time from the session bars, 10,734 settings, 0 differ; the whole business in plain Python, 240 histories, 0 differ.

### In the whole plan (Dec 30 2026, information, run after the result above; `r68_plan.py` → `plan.txt`)

Round 67's plan and histories, 36 months, after 30% tax. Funded accounts of the named kind skip the overnight trade, evaluations don't. Average three years against the plan now, and the share of histories that ends with a loss:

| Without it in | 2019-22 | a quarter gone | 2022-26 | a quarter gone | Better everywhere |
|---|---|---|---|---|---|
| Lucid 25K | +6.5%, 19.5 → 15.2% | +12.9%, 40.1 → 33.2% | +12.8%, 16.2 → 9.1% | +12.2%, 30.4 → 22.8% | **yes** |
| Topstep static 25K | +6.7%, 17.2% | +13.0%, 36.5% | +4.9%, 14.4% | +7.5%, 27.0% | yes |
| both 25K accounts | +11.6%, 14.1% | +23.6%, 31.7% | +15.6%, 8.9% | +17.7%, 21.9% | yes |
| Lucid 50K and 150K | −5.1%, 19.5% | −7.1%, 39.9% | not run | not run | no |
| Topstep static 100K and 150K | +1.9%, 19.3% | +1.7%, 39.8% | not run | not run | no |
| every funded account | +7.2%, 14.1% | +16.0%, 31.5% | +33.0%, 8.8% | +35.2%, 21.7% | yes |

So the switch belongs on for a funded 25K at both firms. For the bigger accounts 2019-22 says no and 2022-26 yes; they keep the trade for now.

### The message's own table and years (Dec 30 2026, information only; `check5.txt`, `check7.txt`)

Every start day with 252 sessions after it, medians, prices at today's level. "Full" is the friend's version (no funded overnight trade), "simple" takes the 06:35 trade as well, as in the message's table. Each cell: message / here.

| Started | Payout 2, full | Payout 2, simple | Money, full | Money, simple | Here: 07:30 order alone |
|---|---|---|---|---|---|
| 2011-13 | 164 / 79 | 137 / 83 | $1,500 / $6,745 | $1,644 / $5,850 | 76, $7,286 |
| 2014-20 | 124 / 99 | 90 / 93 | $3,860 / $4,803 | $5,067 / $3,760 | 158, $857 |
| 2021-26 (here to Nov 2025) | 99 / 90 | 94 / 92 | $5,225 / $4,275 | $4,092 / $3,997 | 109, $4,048 |

- **2021-26 agrees. 2011-13 does not:** both versions are about twice as fast here. `check7.txt` has every trade kind's average result, so that the friend's Claude can see whether the gap is in the trades or in the account rules.
- **Every range at 536 points, all start days 2011-25:** the 07:30 order alone reaches payout 2 after 107 sessions, with the 06:35 trade after 113 (the message: 106 and 118). The friend's full version needs 90, this book 103. Average money
  $5,544 / $4,441 / $5,866 / $4,526, ending with a loss 13% / 19% / 5% / 9%.
- **Missed trades:** the friend's full version with 1 trade in 4 missed makes $5,143 / $5,939 on average (Dec 2019 - Nov 2022 / Dec 2022 - Nov 2026), with 1 in 2 missed $4,411 / $4,729; the 07:30 order with none missed $5,263 / $4,743.
  One order a day is the better choice for somebody who would miss more than about a quarter (first half) to a half (second half) of the trades.
- **The message's list of what to prepare for holds here** (07:30 order alone, range 536): 72% of the evaluations never pay out, 45.7% of the trades win, 6.5 losing days a month, a longest losing run of 5 before payout 2, about $850 left after payout 2.

## Round 67: when to take a payout, and the plan from now on (Dec 23 2026; `PREREG_R67.md`, `r67_payouts.py`, `r67_check.py` → `results_mnq_dec2/results_r67/`)

You said: "Add everything to the indicator and website ... make no mistakes check for everything and all errors". With that round 66's plan is the plan. While building it into the indicator I found a mistake in the plan itself, tested the
repair and put it in.

### The mistake

The plan took every payout as soon as the firm's rules allowed one. After a payout the loss limit of a Topstep account sits at $0. A static 150K paid $500 at a balance of $1,000 is left with $500, and the plan gives such an account up below $1,200:
it threw a $6,000 cushion away for a $500 payout. Round 66's figures for the new plan contain that mistake, and it made them too low.

### The rule now

The two 25K accounts are still paid as soon as they may be. **Every account from step 3 on keeps its whole maximum loss above the loss limit after a payout, and asks only for a payout that is worth it:** 75% of the cap at Lucid, 40% at Topstep.
In practice, with five qualifying days since the last payout and the balance above where it was right after it:

| Step | Account | Price | Buy it when | Ask for a payout from this profit on | What it pays |
|---|---|---|---|---|---|
| 1 | Lucid 25K | $50.30 | now: one every 7 trading days, at most five open | $1,000 | $500, up to $1,000 from $2,000 on |
| 2 | Topstep static 25K | $75 once | five Lucid accounts are open and $575 is there | $1,000 | $500, up to $4,000 from $8,000 on |
| 3 | Lucid 50K | $88.20 | five Topstep accounts are open, $3,000 stays after buying | $3,600 | $1,500, up to $2,000 from $4,100 on |
| 4 | Topstep static 100K | $199 once | five Lucid 50K are open, $3,000 stays | $8,000 | $4,000, up to $10,000 from $20,000 on |
| 5 | Lucid 150K | $226.10 | five Topstep 100K are open, $5,400 stays | $6,850 | $2,250, up to $3,000 from $7,600 on |
| 6 | Topstep static 150K | $279 once | five Lucid 150K are open, $5,400 stays | $10,800 | $4,800, up to $12,000 from $24,000 on |

"Pays" is before the firm's 10%. Lucid's accounts are closed after their fourth payout, so that Lucid doesn't move you to a live account. The indicator's row "Next payout" does all of this for the account on the chart.

### The plan from now on

1. **One Lucid 25K evaluation every 7 trading days through Sep 20 2027,** whoever pays. After that one as soon as a place is free, at most one a day.
2. **Until the first payout your own money pays:** never more than $1,000 in all (19 evaluations, counted from Dec 22 2026) and never more than five Lucid accounts open. Evaluations and funded accounts both count as open.
3. **From the first payout on payouts pay first.** 30% of each goes aside for tax. The rest buys the next evaluation whenever $90 of it is there; if it isn't, your own money does, within the $1,000.
4. **Go up one step at a time,** when five accounts of the step before are open and the money is there (table above). With five Topstep accounts open, up to ten accounts may be open at each firm: five funded ones and five evaluations. If the money for a
   bigger account isn't there, buy that firm's 25K instead. Topstep sells at most five of each static size a month.
5. **Keep $20,000 in the business and move the rest out every month.**
6. Later, if you want: Tradeify's Select 300K, not before month 14 and only with $30,000 spare (*Round 66*). Decide then.

No opening-range (ORB) trade any more. If the broken-meter trips, stop buying and check everything again.

**When each step comes.** Your funded Lucid 25K is there from the first day. First number: the average month of the histories that get there. In brackets: how many of 100 do within three years. Last: the month by which half of *all* histories are there.

| Step | Full edge | A quarter gone | Half gone |
|---|---|---|---|
| The first payout: from here on payouts pay first | 1.9 (95), 1.4 | 2.1 (90), 1.9 | 2.3 (86), 2.3 |
| Your own money is back | 2.1 (93), 1.4 | 2.2 (87), 1.9 | 2.5 (81), 2.3 |
| Topstep static 25K | 5.3 (92), 5.6 | 5.9 (86), 7.2 | 6.4 (79), 9.0 |
| Lucid 50K | 8.5 (84), 9.1 | 9.5 (70), 11.4 | 10.1 (52), 20.1 |
| Topstep static 100K | 11.2 (84), 10.7 | 12.0 (68), 13.8 | 12.7 (50) |
| Lucid 150K | 13.6 (83), 13.7 | 14.9 (65), 18.1 | 15.5 (44) |
| Topstep static 150K | 15.3 (82), 15.5 | 16.6 (65), 20.0 | 17.3 (42) |
| **$1,000** made | 4.8 (88), 4.6 | 5.3 (76), 6.0 | 5.5 (63), 8.6 |
| **$5,000** made | 10.0 (83), 10.7 | 11.4 (66), 14.7 | 12.3 (47) |
| **$10,000** made | 12.7 (83), 13.2 | 14.7 (64), 19.0 | 15.8 (42) |
| **$30,000** made | 17.0 (80), 17.8 | 19.1 (58), 26.8 | 20.3 (33) |
| **$50,000** made | 19.6 (78), 20.9 | 21.8 (55), 31.8 | 22.9 (28) |
| **$100,000** made | 23.8 (72), 27.0 | 25.6 (43) | 26.9 (19) |

**What an average month makes,** after 30% tax and all fees, the typical history in brackets:

| Edge | Year 1 | Year 2 | Year 3 |
|---|---|---|---|
| The full edge | $1,036 ($401) | $5,670 ($4,847) | $7,594 ($7,402) |
| A quarter gone | $537 ($117) | $2,933 ($582) | $4,002 ($1,774) |
| Half gone | $252 (−$18) | $1,209 ($0) | $1,484 ($0) |

**The money by month,** more than you put in:

| Edge |  | Month 3 | Month 6 | Month 9 | Month 12 | Month 18 | Month 24 | Month 30 | Month 36 |
|---|---|---|---|---|---|---|---|---|---|
| Full edge | average | $799 | $2,791 | $6,191 | $12,430 | $40,362 | $80,466 | $124,308 | $171,589 |
| Full edge | typical | $207 | $1,124 | $2,810 | $4,817 | $26,862 | $70,277 | $122,430 | $175,417 |
| A quarter gone | average | $500 | $1,603 | $3,410 | $6,438 | $20,546 | $41,636 | $64,527 | $89,656 |
| A quarter gone | typical | $120 | $469 | $1,116 | $1,399 | $4,200 | $12,235 | $31,304 | $60,475 |
| Half gone | average | $266 | $869 | $1,821 | $3,030 | $9,256 | $17,535 | $26,036 | $35,342 |
| Half gone | typical | −$77 | $120 | $264 | −$221 | −$543 | −$871 | −$875 | −$877 |

**Against the plans before it.** Each cell: average / typical; the last column: how many histories end with a loss, in the same order.

| Histories | Edge | The plan until Dec 23 | Round 66's plan, paid as soon as allowed | The plan now | Ends with a loss |
|---|---|---|---|---|---|
| Dec 2019 - Nov 2026 | full | $121,199 / $119,737 | $140,259 / $141,077 | $171,589 / $175,417 | 17.8% / 17.6% / 17.5% |
|  | a quarter gone | $60,206 / $30,920 | $71,210 / $42,742 | $89,656 / $60,475 | 35.9% / 36.1% / 36.1% |
|  | half gone | $22,708 / −$876 | $27,590 / −$876 | $35,342 / −$877 | 60.8% / 60.4% / 60.5% |
| Dec 2019 - Nov 2022 | full | $127,678 / $131,850 | $145,078 / $151,053 | $180,206 / $190,912 | 19.6% / 19.9% / 19.5% |
|  | a quarter gone | $57,302 / $18,300 | $68,311 / $29,151 | $88,740 / $50,519 | 40.1% / 40.5% / 40.1% |
|  | half gone | $17,500 / −$884 | $22,648 / −$884 | $30,587 / −$883 | 69.2% / 69.5% / 68.3% |
| Dec 2022 - Nov 2026 | full | $121,758 / $122,690 | $139,686 / $140,582 | $166,979 / $172,514 | 15.7% / 16.0% / 16.2% |
|  | a quarter gone | $65,099 / $46,328 | $77,991 / $57,146 | $93,729 / $74,071 | 29.5% / 29.9% / 30.4% |
|  | half gone | $29,560 / $996 | $36,430 / $228 | $42,229 / −$98 | 48.5% / 49.6% / 50.2% |
| Dec 2019 - Nov 2026, one trade in ten missed | full | $104,811 / $100,441 | $121,114 / $120,582 | $150,533 / $156,840 | 20.4% / 20.7% / 20.8% |
|  | a quarter gone | $51,456 / $14,913 | $61,497 / $23,777 | $77,690 / $35,546 | 39.1% / 38.8% / 39.0% |
| the 205 real starts | full | $129,984 / $154,021 | $165,666 / $192,703 | $187,854 / $212,106 | 16.6% / 16.6% / 16.6% |

The 205 real starts are one a week from Dec 2019 to Nov 2023, each followed by the real sessions as they came. They overlap, so they are far fewer independent cases than 205.

- **Plan with the second row, not the first.** Strategies usually weaken after they are found. With a quarter of the edge gone the typical history makes $60,475 and 36.1% end with a loss.
- **The payout rule makes the big accounts last longer; it does not make the start safer.** The first payout, your own money back and the first $10,000 come when they came before. The gain starts with step 3.
- The tables of round 66 on a third firm, on firms that disappear and on single firms were made with payouts as soon as allowed.

### What another limit on your own money would change

For information; the plan stays at $1,000 and every 7 trading days. The plan now, on the same 2,000 histories, with another limit and another pace of buying Lucid evaluations in the first nine months (`r67_more.py` → `limits.csv`; `by_month.csv` has the plan's money after
each of the 36 months). Each pair: the typical three years, and how many histories end with a loss.

| Your limit | The edge | Every 3 trading days |  | Every 5 |  | Every 7, the plan |  |
|---|---|---|---|---|---|---|---|
| $500 | As in 2019-26 | −$366 | 51.0% | $116,635 | 42.2% | $132,407 | 37.0% |
|  | A quarter gone | −$388 | 64.7% | −$381 | 61.7% | −$375 | 56.5% |
|  | Half gone | −$401 | 81.0% | −$396 | 77.8% | −$392 | 75.4% |
| $1,000 | As in 2019-26 | $181,357 | 29.7% | $185,786 | 22.2% | $175,417 | 17.5% |
|  | A quarter gone | $13,338 | 47.2% | $42,176 | 42.0% | $60,475 | 36.1% |
|  | Half gone | −$887 | 68.8% | −$881 | 64.1% | −$877 | 60.5% |
| $1,500 | As in 2019-26 | $206,429 | 18.2% | $195,526 | 11.7% | $185,728 | 8.6% |
|  | A quarter gone | $81,102 | 34.8% | $82,731 | 28.6% | $83,880 | 23.4% |
|  | Half gone | −$1,378 | 58.5% | −$1,371 | 53.3% | $1,017 | 48.9% |
| $2,000 | As in 2019-26 | $216,492 | 11.0% | $198,658 | 6.6% | $187,408 | 4.4% |
|  | A quarter gone | $104,330 | 25.7% | $97,883 | 19.7% | $90,982 | 16.4% |
|  | Half gone | −$139 | 50.1% | $3,519 | 44.6% | $4,861 | 39.9% |
| $3,000 | As in 2019-26 | $220,264 | 4.3% | $200,220 | 2.1% | $187,623 | 2.2% |
|  | A quarter gone | $121,907 | 12.8% | $104,856 | 10.9% | $92,926 | 10.5% |
|  | Half gone | $18,105 | 36.2% | $16,374 | 33.4% | $11,224 | 31.2% |
| $5,000 | As in 2019-26 | $221,138 | 1.1% | $200,220 | 1.2% | $187,623 | 2.1% |
|  | A quarter gone | $125,224 | 6.4% | $104,965 | 7.7% | $92,992 | 9.7% |
|  | Half gone | $36,415 | 25.0% | $23,440 | 26.9% | $12,490 | 29.3% |
| No limit | As in 2019-26 | $221,138 | 1.0% | $200,220 | 1.1% | $187,623 | 2.1% |
|  | A quarter gone | $125,461 | 5.7% | $104,965 | 7.7% | $92,992 | 9.7% |
|  | Half gone | $37,344 | 23.2% | $23,440 | 26.5% | $12,490 | 29.3% |

- **$2,000 or less: stay at every 7. $3,000: every 5. $5,000: every 3.** The same answer as with the plan before (*Round 63*). Faster buying brings the first payout sooner, but with a small limit the money is often gone before it comes.
- With $1,000 the three paces make about the same on average ($171,443, $176,336 and $171,589). Every 7 loses least often and has the best typical history once the edge is weaker.
- Never raise the limit because the last few evaluations failed.

### The tests

T1: how much of the maximum loss stays above the loss limit at a payout, on round 66's plan. Average in percent, share of losses in points, against being paid as soon as allowed. A setup must be better on both halves, with the full edge and with a quarter
of it gone (better: the average not lower, at most 0.5 points more losses, and an average 3% higher or 2 points fewer losses).

| Accounts | Stays in | 2019-22 | a quarter gone | 2022-26 | a quarter gone | Passes |
|---|---|---|---|---|---|---|
| Topstep's static 100K and 150K | a quarter | +2.3%, −0.2 | +3.4%, −0.2 | not run | not run | no |
| Topstep's static 100K and 150K | half | +5.4%, −0.2 | +6.7%, −0.2 | +6.5%, −0.1 | +6.4%, −0.1 | yes |
| Topstep's static 100K and 150K | all of it | +12.8%, −0.4 | +16.1%, −0.1 | +10.7%, −0.1 | +10.5%, +0.3 | yes |
| All Topstep accounts | a quarter | +2.3%, −0.2 | +3.4%, −0.2 | not run | not run | no |
| All Topstep accounts | half | +5.4%, −0.2 | +6.7%, −0.2 | +6.5%, −0.1 | +6.4%, −0.1 | yes |
| All Topstep accounts | all of it | +12.0%, +0.1 | +14.5%, +0.1 | +11.1%, −0.3 | +12.3%, −0.7 | yes |
| Every account from step 3 on | a quarter | +3.9%, −0.3 | +5.9%, −0.5 | +3.0%, −0.1 | +3.6%, +0.0 | yes |
| Every account from step 3 on | half | +7.9%, +0.0 | +10.5%, −0.5 | +8.6%, −0.1 | +8.8%, +0.0 | yes |
| **Every account from step 3 on** | all of it | +13.5%, −0.3 | +18.0%, −0.4 | +9.6%, +0.2 | +9.3%, +0.5 | **chosen** |
| Every account | a quarter | +3.9%, −0.3 | +5.9%, −0.5 | +3.0%, −0.1 | +3.6%, +0.0 | yes |
| Every account | half | +6.6%, +0.5 | +10.7%, −0.8 | +7.8%, +0.7 | +7.6%, +1.1 | no |
| Every account | all of it | +7.6%, +4.4 | +7.5%, +5.9 | not run | not run | no |

Eight of the twelve pass. The rule was the highest average on 2019-22 among them.

T2: the smallest payout worth asking for, on top of T1's choice:

| Asked for only | 2019-22 | a quarter gone | 2022-26 | a quarter gone | Passes |
|---|---|---|---|---|---|
| Lucid 25K at least 75% of the cap | −1.8%, +2.1 | −2.6%, +3.1 | not run | not run | no |
| Lucid 25K at least 100% of the cap | −4.6%, +4.9 | −7.3%, +5.8 | not run | not run | no |
| Lucid 50K and 150K at least 50% of the cap | +2.0%, −0.1 | +2.5%, +0.2 | not run | not run | no |
| Lucid 50K and 150K at least 75% of the cap | +3.5%, +0.1 | +4.1%, +0.4 | +3.1%, +0.1 | +3.6%, +0.1 | **yes** |
| Lucid 50K and 150K at least 100% of the cap | +3.5%, −0.1 | +3.5%, +0.1 | +2.9%, +0.0 | +2.9%, +0.4 | no |
| Topstep static 25K at least 25% of the cap | −1.0%, +0.1 | +0.4%, −0.5 | not run | not run | no |
| Topstep static 25K at least 50% of the cap | −10.0%, −0.8 | −9.9%, −0.6 | not run | not run | no |
| Topstep static 100K and 150K at least 20% of the cap | +2.5%, −0.2 | +3.8%, −0.2 | not run | not run | no |
| Topstep static 100K and 150K at least 40% of the cap | +5.9%, −0.3 | +7.2%, −0.5 | +6.2%, −0.1 | +6.7%, −0.2 | **yes** |
| **Both together: the rule now** | +9.4%, −0.1 | +10.1%, −0.1 | +9.1%, +0.1 | +10.0%, +0.0 | **chosen** |

- **The 25K accounts stay as they were:** waiting there costs money and more histories end with a loss, because the first payouts pay for everything that follows.
- **The later half of the data had been used before,** so a pass means "holds in both halves", not new evidence.

**Checks.** The payout rules in plain Python against the fast version: 80 rules, 9,600 accounts, 13,543 payouts, 0 differ. The whole business in plain Python: 28 setups, 224 histories, 36,064 figures, 0 differ. The plans of the limit table: 21 plans, 210 histories, 30,450 figures, 0 differ.

### Reproduce

```bash
cd backtest/onr
FD=../../data_res     # NQFUT.npz, NQFUT_V.npz and SPXUSD.npz (Round 47, Reproduce)
export ONR_OD_K=0.05
RD=../../r59_data     # round 59's folder (daily files; r60_scale.py reads one of them)
O=results_mnq_dec2/results_r67
for J in test least road; do python3 -I r67_payouts.py $J $FD $RD $O; done
python3 -I r67_check.py accounts $FD $RD $O 120
for i in 0 1 2; do python3 -I r67_check.py plans $FD $RD $O 8 $i 3 & done; wait
python3 -I r67_more.py run $FD $RD $O          # by_month.csv, limits.csv
for i in 0 1 2; do python3 -I r67_more.py check $FD $RD $O 5 $i 3 & done; wait
```

## Indicator v2.8 (Dec 23 2026; `indicators/onr_book.pine`; `pine_check.py`, `pine_panel.py`, `alarm28.py` → `results_mnq_dec2/results_ind28/`)

**At Lucid and at Topstep's static 25K the trades are the same as in v2.7.6.** Only Topstep's monthly accounts, which the plan no longer buys, trade differently: the opening-range leg is gone, and the 50K keeps to its $1,000 daily limit. What is new is around the trades.

**New**
- Topstep's static 50K, 100K and 150K: target, maximum loss, daily limit, contracts and payouts.
- "Daily loss limit: bought with it" as an input. It only matters for Topstep's monthly 50K ($1,000 a day instead of $1,200).
- "Your plan: buy": what to buy at your step, the price, the pace and the next of the 19 dates.
- "Next payout": the balance to ask at, how much, and how many qualifying days are missing (*Round 67*).
- "Size and stops now": contracts and distances in points before the trade comes, and which trades still fit into the day.
- "Next step" knows weekends, holidays, half days with their closing time (1:00 or 1:15 PM ET), Good Fridays and the evenings an evaluation skips.
- The live alarm has its own levels for every account type (11 of them) instead of one line scaled from the 50K.
- Warnings: the chart's data are late, no new prices, or the chart isn't NQ or MNQ.
- The inputs are in six numbered groups. Only the first three matter from day to day.

**What was wrong or out of date in v2.7.6**
- It didn't know the static 50K, 100K and 150K, and gave Topstep's monthly 50K a $1,200 day where the daily limit is $1,000.
- Its header and plan rows were those of Dec 1: another order, prices and steps, and headline figures that can't be bought any more since Topstep's rules of Dec 16.
- It showed a payout as soon as the firm allowed one, also at the big accounts (the mistake above).
- The score row said "BUY tonight" on evenings an evaluation skips, and all day long although it still showed the evening before.
- "Next step" ignored holidays. The live alarm was one line for all sizes.
- If "P&L now" was above the highest value typed in, the loss limit didn't follow it.
- It never said that the free chart is late.

**Found Dec 30 2026 and fixed in v2.8.1:** from 3:10 to 4:10 PM PT "Next step" said "Missed the overnight trade? ... you can still take it at the market price" also on accounts that skip it. The text only; no trade was affected.

**Not used any more:** the opening-range leg and its inputs, and the second edition with Lucid's 50% add-on (the add-on is an input). The old files are in `indicators/legacy/`.

**Checked on the committed file**
- `pine_run.py` runs the indicator's own code bar by bar. 29 settings (every account, evaluation and funded, with and without the daily limit), Dec 2019 - Nov 2026: 57,319 trades against the backtest, 0 days differ.
- 400 random accounts in the middle of their lives, with other balances, best days and payouts: 2,184 trades, 0 days differ.
- Every row of the panel against a second calculation (`pine_panel.py`): 25,917 comparisons, 0 differ. It covers 2,177 moments of the exchange's calendar to Dec 2029, 1,500 random accounts, the payout rule, the plan's dates and the warnings. The closing times it names are those of all 62 shortened sessions since Dec 2019.
- The syntax: `pine_run.py` reads only what it knows, and a second parser (pynescript) reads the whole file. Every name is declared before it is used, and none is a reserved word.
- **Not checked: TradingView's own compiler.** It only runs inside TradingView, with an account.
- The first version of the day (commit `4672ceb`) had a flaw in the new warning: a late chart that was loaded between 3:02 and 3:10 PM PT said NO NEW PRICES, because the closed hour before counted as well. The clock now starts when the market opens.
- One day in the seven years is outside every calendar rule: Jan 9 2025, a day of mourning, when the exchange stopped at 9:30 AM ET. The panel then says NO NEW PRICES.

**On TradingView's free plan the chart is 10 minutes late.** "All CME Group's data is available for free on TradingView with a 10-minute delay" (https://www.tradingview.com/cme/). Real time is $7 a month for private users, and "to add data, you first need to have one of our
paid plans" (https://www.tradingview.com/pricing/). I should have told you on the first day. What it costs, at 1 MNQ and today's range:

| Trade | On time | 10 minutes late, at the market |
|---|---|---|
| 3:10 PM, funded / evaluation | $30 / $27 | $37 / $19 (no real difference) |
| 6:35 AM, funded / evaluation | $61 / $32 | $49 / $25 |
| 7:30 AM orders, a day | $31 | $23, or $13 if what has already gone is left out |

Every 6:35 AM trade 10 minutes late takes 33% off the average three years of the old plan, 47% with a quarter of the edge gone (*Round 64*). **The way out without paying:**
- **3:10 PM:** the score is final from 1:30 PM PT (1:40 on a late chart). The panel then gives the side, the contracts and the distances. At 3:10 enter on your trading platform, whose prices are live.
- **6:35 AM:** compare the price on your trading platform with the 6:30 open. Up by the panel's drive trigger or more: BUY. Down by it: SELL. In between: no trade.
- **7:30 AM:** the orders go one tick outside the highest and lowest price since 6:30, read off your trading platform.
- Stops and targets count from your own fill.

**For your funded Lucid 25K:** Prop firm "Lucid Flex", Phase "FUNDED", Account size "25K", the step "Start: no payout yet", and in group 2 the account's numbers. TradingView stores inputs by their place, so remove the old indicator from the chart before you add this one.

**Rebuild and check:**

```bash
cd backtest/onr
FD=../../data_res     # as in Round 67
export ONR_OD_K=0.05
python3 -I alarm28.py $FD results_mnq_dec2/results_ind28
for q in 0 1 2; do python3 -I pine_check.py $FD ../../indicators/onr_book.pine years /tmp/years_$q.txt $q/3 & done; wait
python3 -I pine_check.py $FD ../../indicators/onr_book.pine states /tmp/states.txt
for q in 0 1 2 3; do python3 -I pine_panel.py $FD ../../indicators/onr_book.pine /tmp/panel_$q.txt $q/4 & done; wait
```

## Round 66: the best firm you can also trust, the new plan, and the months (Dec 23 2026; `PREREG_R66.md`, `r66_trust.py`, `r66_run.py`, `r66_check.py`, `r66_page.py` → `results_mnq_dec2/results_r66/`)

You asked which firm is the absolute best and can also be trusted, for the best backtested results, for the new plan, and for the average months at all of them. Everything on one page, to sort and read on a phone:
`results_mnq_dec2/results_r66/plan_and_firms.html`. You took the plan on Dec 23 2026, and round 67 changed one thing in it: when the bigger accounts are paid. **All figures of the new plan in this
section are still with payouts as soon as allowed; the current ones stand in *Round 67*.** The forward test is unchanged.

### The short answer

- **The best firm you can trust is Lucid, where you already are.** Four of the 44 firms pass the check: Topstep, Lucid, Tradeify and My Funded Futures. With your $1,000 at one of them alone, 2022-26, Lucid makes $72,753 on
  average in three years and 15.7% of the histories end with a loss. Tradeify: $33,473 and 15.4%. Topstep: $30,402 and 23.3%. My Funded Futures: $6,384 and 32.6%.
  It stays the best when the strategy gets weaker: with a quarter of its edge gone Lucid makes $40,103, the others $3,594 to $15,882, and Lucid loses least often (27.8%).
- **Lucid has one weak spot: it is only 20 months old.** Topstep has the longest record (since 2012). So the plan starts at Lucid and adds Topstep as soon as five Lucid accounts are open.
- **What is new in the plan:** at Topstep the static 100K and then the static 150K follow the static 25K, instead of the monthly 50K and 150K. Over all seven years that makes $140,259 on average instead of $121,199, and 17.6% of the
  histories end with a loss instead of 17.8%. The first of the two comes in month 11 on average; until then nothing changes.
- **When, on average:** the first payout in month 1.9, your own money back in month 2.1, $10,000 in month 12.7, $30,000 in month 17.5, $100,000 in month 24.5.
  95, 93, 83, 80 and 66 of 100 histories get that far within three years; the months are the average of those that do.
- **What an average month makes:** $1,010 in the first year, $4,708 in the second, $5,970 in the third.
- **A third firm can wait.** Of the trusted ones a single account passes: Tradeify's Select 300K, not before month 14 and only with $30,000 spare (on average that is month 18). It adds 8 to 12% if Tradeify closes your accounts after ten payouts, which
  its rules allow, and 42 to 63% if it doesn't. Two of its rules have to be cleared with its support first. Nothing to decide now.
- **All of it assumes that the edge lasts.** With a quarter of it gone the plan makes $71,210 on average, the typical history $42,742, and 36.1% end with a loss. With half gone 60.4% do.

### Who can be trusted

Five questions, answered from the web on Dec 23 2026: **A** it has sold futures evaluations since December 2024 or earlier; **B** an outside tracker counted at least $5 million of payouts in the last 28 to 30 days; **C** at most 3 payout
complaints per 1,000 payouts; **D** at least 4.0 on Trustpilot from at least 1,000 reviews, without a warning for fake or pressured reviews; **E** it takes people in the United States and its rules allow this way of trading. **Trusted** (bold) =
B and C and at least four of the five. The others in the table meet A, D and E, but their counted payouts are too small, nobody outside counts them, or the complaints are too many. The rule was written after the facts had been seen: it is a yardstick, not a test.

| Firm | Since | Paid out in 28 to 30 days (two trackers) | Complaints per 1,000 payouts | Trustpilot | A | B | C | D | E | What to know |
|---|---|---|---|---|---|---|---|---|---|---|
| **MyFundedFutures** | 2023 | $20.0M / $35.7M | 0.26 | 4.9 from 23,832 | yes | yes | yes | yes | yes | The fewest payout complaints and the best score of the big ones. Payouts can be counted on the blockchain. It may move you to a live account when it wants to. |
| **Topstep** | 2012 | $97.5M / $88.4M | 0.51 | 3.5 from 15,517 | yes | yes | yes | **no** | yes | The longest record: $1.45 billion paid in all, by its own payout feed. The lowest score of the four, and outages late in 2025. |
| **Lucid** | April 2025 | $92.8M / $91.1M | 0.55 | 4.5 from 9,410 | **no** | yes | yes | yes | yes | Your firm. Pays as much as Topstep, by its own payout feed, but is only 20 months old. Since August traders report payouts refused for "coordinated trading", some of them couples on one home network. |
| **Tradeify** | 2024 | $42.8M / $45.2M | 2.21 | 4.6 from 8,532 | yes | yes | yes | yes | **no** | Payouts can be counted on the blockchain. Its pages say both that a trading day runs from 6 PM and that nothing may be held overnight. A bot may be used there only if it is used nowhere else. |
| Apex | 2021 | $7.0M / $17.8M | 15.97 | 4.2 from 22,371 | yes | yes | **no** | yes | yes | About 30 times as many payout complaints per payout as Topstep or Lucid. No bots. |
| BluSky | 2022 | $1.5M / - | - | 4.6 from 1,038 | yes | **no** | **no** | yes | yes | Small. At $10,000 of profit every funded account there closes for a review. |
| TradeDay | 2020 | $0.9M / - | - | 4.5 from 1,473 | yes | **no** | **no** | yes | yes | Small. Three refused payouts among its newest reviews. |
| Alpha Futures | 2024 | $0.6M / - | - | 4.3 from 6,409 | yes | **no** | **no** | yes | yes | In July it closed a plan and first called open payouts void. Eight refused payouts among its newest reviews. No bots. |
| Take Profit Trader | 2021 | - / - | - | 4.4 from 11,646 | yes | **no** | **no** | yes | yes | Nobody outside counts its payouts. The Better Business Bureau shows a "pattern of complaints" alert. |
| Earn2Trade | 2016 | - / - | - | 4.5 from 5,180 | yes | **no** | **no** | yes | yes | Nobody outside counts its payouts. Partner firms pay you. No trade copiers. |
| OneUp | 2017 | - / - | - | 4.7 from 2,867 | yes | **no** | **no** | yes | yes | Nobody outside counts its payouts, and no page names the partners who pay you. |
| Bulenox | 2022 | - / - | - | 4.6 from 1,876 | yes | **no** | **no** | yes | yes | Nobody outside counts its payouts. |

- **What these numbers can't do.** Both trackers earn commissions from the firms. The payouts of Topstep and Lucid come from the firms' own feeds; those of Tradeify and My Funded Futures can be seen on the blockchain. A good record is about the past.
- **My Funded Futures** is the only one with five times yes, but this strategy makes little there: its safest account reaches $10,000 in 35 of 100 histories and $30,000 never.
- **Lucid's critics:** [Trader Review](https://www.trader-review.io/reviews/lucid-trading) (Oct 7) read the 250 newest reviews with one or two stars: 73% report a closed account and 28% a lost payout, and since August dozens report a ban for "coordinated
  trading" when a payout was due. Of the latest 200 reviews 96% are positive. Lucid limits a *household* to 10 accounts in all, at most 5 of them funded: nobody else in your home should trade there, and nobody else should log in to yours.
- **Tradeify's E is open:** its pages say both that a trading day runs from 6 PM to 5 PM and that nothing may be held overnight. Before you ever buy there, ask its support in writing whether a trade from 6:10 PM to 9:30 AM is allowed. A bot is
  allowed there only if you use it at no other firm.
- **My Funded Futures** writes "no overnight" for its Rapid plan and means the daily close: "All positions must be closed before the daily session close". Its hours run from 6 PM to 4:10 PM, so the overnight trade fits.
- **Everybody else:** 32 more firms are too young, too small, have a hidden Trustpilot score, or don't clearly take US residents. FTMO is an old, respected forex firm, but its futures accounts are four months old and it forbids strategies that rely on
  overnight exposure. Boxcar, last round's best on paper, is three months old. All 44 stand in `trust.txt`.

### Your $1,000 at one firm alone

Nothing funded at the start, payouts pay for more, 36 months, after 30% tax, own money subtracted, 2,000 histories a half. Two starts, picked on 2019-22: the *safest* and the one with the *highest average*. First payout and $10,000: average month,
and in brackets how many of 100 histories get there.

| Firm | Start | Picked as | 2022-26: average / typical | A month | Ends with a loss | 2019-22: average / typical | Ends with a loss | First payout | $10,000 |
|---|---|---|---|---|---|---|---|---|---|
| **Tradeify** | Miami static, daily limit 10K | safest | $33,473 / $14,219 | $930 | 15.4% | $38,716 / $21,724 | 10.7% | 1.2 (98) | 15.8 (59) |
| **Lucid** | Flex 25K | safest | $72,753 / $70,423 | $2,021 | 15.7% | $78,844 / $78,131 | 20.1% | 2.5 (94) | 14.7 (84) |
| **Topstep** | static 25K | safest | $30,402 / $17,051 | $844 | 23.3% | $31,132 / $14,652 | 27.6% | 2.4 (88) | 11.0 (62) |
| **MyFundedFutures** | Builder 50K | safest | $6,384 / $7,232 | $177 | 32.6% | $7,590 / $8,259 | 27.0% | 2.6 (74) | 28.0 (35) |
| Alpha Futures | Static 10K | safest | $15,054 / $4,836 | $418 | 32.8% | $20,850 / $17,733 | 15.1% | 3.2 (88) | 17.2 (41) |
| Apex | intraday 50K | safest | $33,408 / $23,614 | $928 | 37.5% | $58,463 / $56,274 | 24.8% | 3.5 (76) | 15.2 (61) |
| OneUp | 10 days 25K | safest | $81,826 / $65,646 | $2,273 | 38.5% | $97,533 / $94,338 | 34.4% | 2.4 (71) | 10.4 (62) |
| Earn2Trade | Access 50K | safest | $16,392 / $7,146 | $455 | 42.4% | $17,798 / $5,606 | 46.8% | 1.9 (85) | 17.3 (57) |
| BluSky | Launch 50K | safest | $20,519 / $11,344 | $570 | 46.1% | $13,637 / $1,815 | 49.1% | 2.7 (71) | 13.0 (54) |
| TradeDay | Quick Pay intraday 50K | safest | $24,927 / $4,337 | $692 | 46.9% | $29,280 / $12,745 | 42.2% | 2.9 (82) | 13.9 (54) |
| Bulenox | Qualification, end of day 50K | safest | $8,849 / −$702 | $246 | 51.6% | $19,046 / $18,478 | 31.8% | 3.2 (65) | 18.7 (45) |
| Take Profit Trader | end of day 50K | safest | $53,257 / −$838 | $1,479 | 67.7% | $83,849 / −$765 | 53.1% | 1.6 (60) | 8.9 (35) |
| **Lucid** | Flex 50K | highest average | $74,607 / $74,384 | $2,072 | 30.4% | $86,026 / $92,235 | 32.5% | 2.0 (86) | 10.8 (70) |
| **Topstep** | static 100K | highest average | $126,386 / $1,205 | $3,511 | 49.5% | $162,439 / $37,667 | 41.9% | 1.7 (59) | 5.2 (48) |
| **Tradeify** | Select 40%, Flex payouts 50K | highest average | $72,381 / −$879 | $2,011 | 54.7% | $86,925 / −$865 | 52.6% | 1.9 (68) | 8.4 (48) |
| **MyFundedFutures** | Rapid, daily limit 50K | highest average | $22,627 / −$944 | $629 | 67.2% | $26,550 / −$905 | 51.9% | 2.1 (66) | 12.2 (39) |
| Alpha Futures | Static 15K | highest average | $37,820 / $40,390 | $1,051 | 26.7% | $34,322 / $37,387 | 25.2% | 2.1 (86) | 11.5 (72) |
| Apex | intraday 50K | highest average | $33,408 / $23,614 | $928 | 37.5% | $58,463 / $56,274 | 24.8% | 3.5 (76) | 15.2 (61) |
| TradeDay | Quick Pay intraday 50K | highest average | $24,927 / $4,337 | $692 | 46.9% | $29,280 / $12,745 | 42.2% | 2.9 (82) | 13.9 (54) |
| OneUp | 10 days 50K | highest average | $78,247 / $29,717 | $2,174 | 47.9% | $98,916 / $91,200 | 38.1% | 2.2 (62) | 8.4 (53) |
| Bulenox | Momentum, end of day 50K | highest average | $11,540 / −$854 | $321 | 58.1% | $25,732 / $20,181 | 39.0% | 3.0 (59) | 17.6 (40) |
| Earn2Trade | Gauntlet Mini 50K | highest average | $18,595 / −$749 | $517 | 58.1% | $24,714 / $9,219 | 49.4% | 2.1 (59) | 12.3 (42) |
| BluSky | Launch static 200K | highest average | $20,003 / −$670 | $556 | 62.5% | $20,443 / −$687 | 61.3% | 2.4 (60) | 12.1 (38) |
| Take Profit Trader | end of day 50K | highest average | $53,257 / −$838 | $1,479 | 67.7% | $83,849 / −$765 | 53.1% | 1.6 (60) | 8.9 (35) |

Topstep's static 100K has the highest average of the trusted firms, but it costs $199 a try: about every second history loses the $1,000. That is why the plan buys it later, from payouts.

**The same four with a weaker edge** (information): average, and how many histories end with a loss.

| Firm | Safest start | 2022-26, full edge | a quarter gone | half gone | 2019-22, full edge | a quarter gone | half gone |
|---|---|---|---|---|---|---|---|
| **Lucid** | Flex 25K | $72,753, 15.7% | $40,103, 27.8% | $19,563, 42.5% | $78,844, 20.1% | $35,193, 38.7% | $11,535, 64.8% |
| **Tradeify** | Miami static, daily limit 10K | $33,473, 15.4% | $15,882, 30.1% | $4,921, 47.1% | $38,716, 10.7% | $27,204, 17.2% | $16,610, 28.5% |
| **Topstep** | static 25K | $30,402, 23.3% | $13,944, 35.0% | $5,963, 50.1% | $31,132, 27.6% | $13,757, 41.9% | $4,045, 61.2% |
| **MyFundedFutures** | Builder 50K | $6,384, 32.6% | $3,594, 46.0% | $1,784, 57.8% | $7,590, 27.0% | $4,264, 41.0% | $1,925, 57.5% |

Lucid makes the most in five of the six columns. On 2019-22 Tradeify's Miami 10K loses clearly less often, and with half of the edge gone it makes more there. On 2022-26 it does neither. It is a limited edition, sold in batches, and Tradeify's rule on
overnight trades is not clear. So it is no reason to change.

### Whose account your own money should buy (judged)

Every size of every plan of Tradeify and My Funded Futures as the first purchase (64 setups with both payout habits), against Lucid first and that firm third; and five of Topstep's accounts first with Lucid second, against the plan as it is.
2019-22, difference in brackets. **None passes, so your own money keeps buying Lucid's 25K.** Shown are Topstep's five and, for the other two, the start with the highest average and the one with the fewest losses.

| Your own money buys | Full edge: average | Ends with a loss | A quarter gone: average | Ends with a loss | Passes |
|---|---|---|---|---|---|
| Topstep static 25K | $119,809 (−6%) | 29.8% (+10.2) | $55,676 (−3%) | 48.4% (+8.4) | no |
| Topstep static 50K | $108,435 (−15%) | 45.1% (+25.4) | $50,843 (−11%) | 60.9% (+20.8) | no |
| Topstep static 100K | $132,094 (+4%) | 41.1% (+21.5) | $72,510 (+26%) | 53.0% (+13.0) | no |
| Topstep daily-limit 50K | $175,406 (+37%) | 20.6% (+1.0) | $91,814 (+60%) | 37.8% (−2.3) | no |
| Topstep daily-limit 50K, without the offer | $169,101 (+32%) | 20.7% (+1.1) | $88,048 (+54%) | 38.5% (−1.6) | no |
| Tradeify Select 40%, Flex payouts 50K | $174,242 (−15%) | 47.9% (+28.0) | $76,496 (−11%) | 66.1% (+25.4) | no |
| Tradeify Miami static, daily limit 10K | $145,763 (−12%) | 10.8% (−8.9) | $77,631 (+1%) | 21.1% (−18.9) | no |
| MyFundedFutures Rapid, daily limit 50K | $100,071 (−31%) | 46.1% (+26.3) | $37,932 (−38%) | 69.2% (+28.6) | no |
| MyFundedFutures Builder 50K | $83,018 (−37%) | 24.0% (+4.5) | $37,814 (−36%) | 39.9% (−0.3) | no |

- Tradeify's Miami 10K looks safer here, but not on the untouched half: in 2022-26 it ended with a loss 0.6 points less often than Lucid first with 21% less money, and with a quarter of the edge gone 2.9 points more often (round 65).
- **The tempting one is Topstep's 50K with the daily limit.** With it as the first purchase the average is higher, and the loss share only about a point (2019-22). My rule allows half a point. Its other half shows why:
  2022-26 28.1% of the histories end with a loss instead of 15.7%, with a quarter of the edge gone 46.2% instead of 29.5%.

### Which accounts at Topstep (judged)

45 setups: three starts, nine pairs of bigger accounts, those with a daily limit with and without the doubled payout caps (a "limited time offering" that Topstep can end any day). A setup must beat the plan as it is on both halves, with the full edge and with
a quarter of it gone. Difference to the plan as it is: average in percent, share of losses in points.

| Topstep's accounts | Doubled caps | Average, 2019-22 | 2019-22 | a quarter gone | 2022-26 | a quarter gone | Passes |
|---|---|---|---|---|---|---|---|
| static 25K, then daily-limit 50K, daily-limit 100K | offer | $145,851 | +14%, −0.1 | +20%, +0.4 | +14%, +0.2 | +17%, +0.5 | yes |
| static 25K, then daily-limit 50K, static 150K | offer | $145,355 | +14%, +0.1 | +19%, −0.1 | +14%, +0.2 | +19%, +0.4 | yes |
| static 25K, then static 100K, static 150K | no offer | $145,078 | +14%, +0.3 | +19%, +0.5 | +15%, +0.3 | +20%, +0.5 | **chosen** |
| static 25K, then daily-limit 50K, static 150K | no offer | $144,906 | +14%, +0.0 | +18%, +0.1 | +14%, +0.2 | +18%, +0.3 | yes |
| static 25K, then daily-limit 50K, daily-limit 100K | no offer | $141,841 | +11%, −0.1 | +16%, +0.5 | +9%, +0.3 | +11%, +0.4 | yes |
| static 25K, then static 50K, static 100K | no offer | $134,516 | +5%, +0.2 | +11%, +0.3 | +9%, +0.2 | +14%, +0.4 | yes |
| daily-limit 50K, then daily-limit 50K, daily-limit 150K | offer | $193,167 | +51%, +0.9 | +64%, +0.8 | not run | not run | no |
| daily-limit 50K, then static 100K, static 150K | offer | $186,359 | +46%, +0.8 | +66%, +0.2 | not run | not run | no |
| daily-limit 50K, then static 100K, static 150K | no offer | $179,824 | +41%, +0.7 | +61%, +0.3 | not run | not run | no |
| daily-limit 50K, then daily-limit 50K, daily-limit 150K | no offer | $178,969 | +40%, +1.1 | +50%, +1.1 | not run | not run | no |
| static 25K, then daily-limit 50K, daily-limit 150K | offer | $166,051 | +30%, +0.2 | +30%, +0.7 | not run | not run | no |
| static 25K, then daily-limit 50K, daily-limit 150K | no offer | $155,599 | +22%, +0.0 | +21%, +0.7 | not run | not run | no |
| static 50K, then static 100K, static 150K | no offer | $152,223 | +19%, +3.4 | +26%, +4.7 | not run | not run | no |

- **Chosen: static 25K, then static 100K, then static 150K.** The rule was the highest average on 2019-22 among those that pass without the offer.
- They cost one payment ($199 and $279) instead of a monthly fee, the loss limit stays where it is until the first payout, and one payout can be up to $10,000 and $12,000. Topstep says its Labs accounts are "now available all the time".
- They have a fixed daily loss limit of $2,000 and $3,000. The plan's daily budget ($2,400 and $3,600) has to stay under it; the indicator knows these two sizes since v2.8. The opening-range trade is not used on them, so it stays off for good.
- Starting at Topstep with the 50K with a daily limit instead of the static 25K makes more ($163,235 over all seven years), but more histories end with a loss: 2022-26 19.1% instead of 16.0%, with a quarter of the edge
  gone 34.2% instead of 29.9%.

### A third firm

Every plan of Tradeify and My Funded Futures as the third firm, 40 setups, bought from month 14 on and only from money above $15,000 or $30,000, on top of Lucid and the new accounts at Topstep. Each must be better in every reading, on both halves, with the full
edge and with a quarter of it gone. **One account passes: Tradeify's Select 300K with $30,000 spare.** Difference to the same plan without it: average in percent, share of losses in points.

| Tradeify Select 300K, from month 14, with $30,000 spare | 2019-22 | a quarter gone | 2022-26 | a quarter gone |
|---|---|---|---|---|
| as its rules read: five payouts an account, and so on | $230,824 (+59%), +0.0 | $97,324 (+42%), +0.2 | $227,383 (+63%), +0.1 | $116,610 (+50%), +0.1 |
| careful: after 10 payouts in all Tradeify closes everything | $160,630 (+11%), +0.0 | $73,402 (+8%), +0.2 | $156,008 (+12%), +0.1 | $85,774 (+10%), +0.1 |
| as its rules read, without the overnight trade | $230,740 (+59%), −0.1 | $96,736 (+42%), +0.1 | $248,658 (+78%), +0.1 | $128,147 (+64%), +0.1 |

- The account: $399 with December's code ($570 without it), target $14,000, maximum loss $8,000, daily limit $4,000, at most three funded at once.
- **The careful row is the one to count on.** Tradeify may move you to a live account after ten payouts in all; every simulated account closes then, and what is unpaid is lost.
- **It does not help a weaker market's typical history:** with a quarter of the edge gone that makes $45,180 instead of $57,146 (2022-26) and $17,847 instead of $29,151 (2019-22). The gain comes from the good histories.
- **Two questions for Tradeify's support, in writing, before buying:** is a trade from 6:10 PM to 9:30 AM ET allowed (its pages say yes and no; without that trade the account still passes), and may you use a bot there that also trades at other
  firms (its pages say no)?
- By my rule it is the last step of the plan. It changes nothing before there are $30,000 spare, so decide then.
- None of the others gains 3% in the careful reading; the next best is My Funded Futures' Builder 50K (+2.6% and +1.8%).
- **From the second group** (64 setups) two accounts pass as well: Earn2Trade's Gauntlet Mini 50K (+9 to +13%, careful about +5%) and OneUp's 50K with ten days (+33 to +45%, careful +3 to +6%). Nobody outside counts what these two pay, so they stay out of the plan.

### The new plan, with the average months

Today's funded Lucid 25K is there from the first day. First number: the average month of the histories that get there. In brackets: how many of 100 do within three years. Last: the month by which half of *all* histories are there (missing if fewer
than half are). Dec 2019 - Nov 2026, 2,000 histories.

| Step | Full edge | A quarter gone | Half gone |
|---|---|---|---|
| The first payout: from here on payouts pay first | 1.9 (95), 1.4 | 2.1 (90), 1.9 | 2.3 (86), 2.3 |
| Topstep static 25K | 5.3 (92), 5.6 | 5.9 (86), 7.2 | 6.4 (79), 9.0 |
| Lucid 50K | 8.5 (84), 9.1 | 9.5 (70), 11.4 | 10.1 (52), 20.1 |
| Topstep static 100K | 11.2 (84), 10.6 | 12.1 (68), 13.8 | 12.7 (50) |
| Lucid 150K | 13.6 (83), 13.5 | 14.8 (66), 18.0 | 15.4 (44) |
| Topstep static 150K | 15.0 (83), 15.0 | 16.3 (65), 19.6 | 17.0 (43) |
| **$1,000** made | 4.8 (88), 4.6 | 5.3 (76), 6.0 | 5.5 (63), 8.6 |
| **$5,000** made | 10.0 (83), 10.6 | 11.4 (67), 14.3 | 12.2 (47) |
| **$10,000** made | 12.7 (83), 13.1 | 14.6 (65), 18.7 | 15.6 (42) |
| **$30,000** made | 17.5 (80), 18.4 | 19.5 (57), 29.3 | 20.4 (31) |
| **$50,000** made | 20.2 (77), 21.9 | 22.2 (51), 35.0 | 23.3 (25) |
| **$100,000** made | 24.5 (66), 29.4 | 26.3 (36) | 27.3 (14) |

**What to do at each step.** Until the first payout: one Lucid 25K every 7 trading days from your own money, never more than $1,000 in all and never more than five open. After it: set 30% of every payout aside for tax and buy the next evaluation from
the rest whenever $90 or more is there, still one Lucid every 7 trading days through Sep 20 2027 and after that as soon as a place is free. With five Lucid accounts open (evaluations count as open), buy Topstep's static 25K too. With five of those open, up to ten accounts may be open at each firm: five funded ones and five evaluations. From then on go up
one size at a time, always when five accounts of the last step are open, and only with the spare money of the old plan: $3,000 for Lucid 50K and Topstep 100K, $5,400 for Lucid 150K and Topstep 150K.

**What an average month makes** (after 30% tax and all fees; the typical history in brackets). The rows of single firms: nothing funded at the start, 2022-26.

|  | Year 1 | Year 2 | Year 3 |
|---|---|---|---|
| **The new plan**, the full edge | $1,010 ($424) | $4,708 ($3,773) | $5,970 ($5,570) |
| **The new plan**, a quarter gone | $529 ($119) | $2,373 ($364) | $3,032 ($850) |
| **The new plan**, half gone | $254 (−$18) | $955 ($0) | $1,090 ($0) |
| Lucid alone, Flex 25K | $595 ($382) | $2,426 ($1,744) | $3,042 ($2,646) |
| Tradeify alone, Miami static, daily limit 10K | $488 ($232) | $1,037 ($260) | $1,264 ($328) |
| Topstep alone, static 25K | $733 ($416) | $1,083 ($217) | $717 ($0) |
| MyFundedFutures alone, Builder 50K | $136 ($120) | $202 ($187) | $193 ($128) |

**The money by month**, more than you put in:

| Edge |  | Month 3 | Month 6 | Month 9 | Month 12 | Month 18 | Month 24 | Month 30 | Month 36 |
|---|---|---|---|---|---|---|---|---|---|
| Full edge | average | $800 | $2,813 | $6,116 | $12,121 | $36,798 | $68,621 | $102,926 | $140,259 |
| Full edge | typical | $207 | $1,124 | $2,875 | $5,083 | $23,895 | $57,132 | $99,440 | $141,077 |
| A quarter gone | average | $500 | $1,630 | $3,408 | $6,352 | $18,591 | $34,832 | $51,958 | $71,210 |
| A quarter gone | typical | $120 | $469 | $1,117 | $1,431 | $4,339 | $8,635 | $21,168 | $42,742 |
| Half gone | average | $266 | $885 | $1,859 | $3,054 | $8,449 | $14,511 | $20,719 | $27,590 |
| Half gone | typical | −$77 | $120 | $264 | −$218 | −$523 | −$870 | −$875 | −$876 |

**Against the plan as it is:**

| Histories | Edge | Plan as it is: average / typical | New plan: average / typical | Ends with a loss: as it is | New |
|---|---|---|---|---|---|
| Dec 2019 - Nov 2026 | full | $121,199 / $119,737 | $140,259 / $141,077 | 17.8% | 17.6% |
|  | a quarter gone | $60,206 / $30,920 | $71,210 / $42,742 | 35.9% | 36.1% |
|  | half gone | $22,708 / −$876 | $27,590 / −$876 | 60.8% | 60.4% |
| Dec 2019 - Nov 2022 | full | $127,678 / $131,850 | $145,078 / $151,053 | 19.6% | 19.9% |
|  | a quarter gone | $57,302 / $18,300 | $68,311 / $29,151 | 40.1% | 40.5% |
|  | half gone | $17,500 / −$884 | $22,648 / −$884 | 69.2% | 69.5% |
| Dec 2022 - Nov 2026 | full | $121,758 / $122,690 | $139,686 / $140,582 | 15.7% | 16.0% |
|  | a quarter gone | $65,099 / $46,328 | $77,991 / $57,146 | 29.5% | 29.9% |
|  | half gone | $29,560 / $996 | $36,430 / $228 | 48.5% | 49.6% |
| Dec 2019 - Nov 2026, one trade in ten missed | full | $104,811 / $100,441 | $121,114 / $120,582 | 20.4% | 20.7% |
|  | a quarter gone | $51,456 / $14,913 | $61,497 / $23,777 | 39.1% | 38.8% |
| the 205 real starts | full | $129,984 / $154,021 | $165,666 / $192,703 | 16.6% | 16.6% |

The 205 real starts are one start a week from Dec 2019 to Nov 2023, each followed by the real sessions as they came. They overlap, so they are far fewer independent cases than 205.

### If a firm disappears (information)

One day the firm closes, or bans you: every account there and every unpaid profit is gone. Without Lucid, Topstep's accounts go on alone, or start in its place with what is left of your $1,000. 2022-26; average, and the share of histories that end with a loss.

| Who disappears | New plan: average, ends with a loss | a quarter of the edge gone | Lucid alone | a quarter gone |
|---|---|---|---|---|
| nobody | $139,686, 16.0% | $77,991, 29.9% | $76,309, 12.7% | $42,908, 23.6% |
| Lucid in month 3 | $46,406, 20.4% | $22,942, 32.0% | $1,010, 33.9% | $728, 39.4% |
| Lucid in month 6 | $50,507, 16.9% | $24,822, 28.9% | $2,653, 20.2% | $1,851, 27.8% |
| Lucid in month 12 | $56,745, 17.2% | $30,216, 29.0% | $7,266, 16.8% | $4,757, 27.1% |
| Lucid in month 24 | $96,325, 16.1% | $53,640, 29.0% | $36,391, 13.1% | $20,877, 23.4% |
| Topstep in month 3 | $75,981, 12.7% | $42,788, 23.9% | - | - |
| Topstep in month 6 | $77,189, 13.3% | $42,497, 24.6% | - | - |
| Topstep in month 12 | $81,345, 14.8% | $44,942, 26.4% | - | - |
| Topstep in month 24 | $107,169, 15.7% | $58,810, 28.7% | - | - |

- **Losing Lucid early is the worst case:** in month 3 the share of losses goes from 16.0% to 20.4%, in month 12 it is 17.2% and the average falls to $56,745. A second firm helps: with Lucid alone the same month 12 leaves
  $7,266.
- **Topstep's end costs less:** in month 12 the average falls to $81,345, and the share of losses does not rise (14.8%).
- What helps in both cases: take every payout on the first day you can. Money inside an account is the firm's until it is paid.

### Near misses, and Topstep calling earlier (information)

Added after the judged tests had been seen, so that you can see the price of the safety rule. Average, and the share of histories that end with a loss.

| Setup | 2019-22 | a quarter gone | 2022-26 | a quarter gone |
|---|---|---|---|---|
| the plan as it is | $127,678, 19.6% | $57,302, 40.1% | $121,758, 15.7% | $65,099, 29.5% |
| the new plan | $145,078, 19.9% | $68,311, 40.5% | $139,686, 16.0% | $77,991, 29.9% |
| Topstep starts with the daily-limit 50K, then as in the new plan, no offer | $179,824, 20.3% | $92,010, 40.4% | $156,316, 19.1% | $89,327, 34.2% |
| Topstep starts with the daily-limit 50K, then that and the static 150K, no offer | $181,754, 20.4% | $92,112, 40.4% | $156,210, 19.0% | $88,387, 34.9% |
| your own money buys Topstep's daily-limit 50K, Lucid second, no offer | $169,101, 20.7% | $88,048, 38.5% | $126,861, 28.1% | $66,740, 46.2% |
| the same, and then as in the new plan, no offer | $187,651, 20.6% | $100,428, 38.2% | $142,289, 28.2% | $76,976, 46.6% |
| static 25K, then daily-limit 50K, daily-limit 150K, no offer | $155,599, 19.6% | $69,341, 40.8% | $137,034, 15.8% | $71,565, 30.9% |
| Topstep starts with the daily-limit 50K, then as in the new plan, offer | $186,359, 20.4% | $95,364, 40.2% | $162,069, 18.9% | $92,994, 33.9% |
| Topstep starts with the daily-limit 50K, then that and the static 150K, offer | $188,333, 20.4% | $95,726, 40.2% | $162,170, 18.8% | $92,185, 34.4% |
| your own money buys Topstep's daily-limit 50K, Lucid second, offer | $175,406, 20.6% | $91,814, 37.8% | $131,595, 27.7% | $69,387, 46.0% |
| the same, and then as in the new plan, offer | $192,484, 20.4% | $103,153, 38.5% | $147,510, 27.6% | $80,796, 46.0% |
| static 25K, then daily-limit 50K, daily-limit 150K, offer | $166,051, 19.8% | $74,347, 40.8% | $148,335, 15.8% | $77,532, 31.1% |
| the plan as it is, Topstep calls you up never | $203,391, 19.6% | $89,413, 40.0% | $177,041, 15.6% | $93,846, 29.3% |
| the new plan, Topstep calls you up never | $196,786, 19.9% | $93,120, 40.4% | $187,694, 16.0% | $106,852, 29.8% |
| the plan as it is, Topstep calls you up after $20,000 paid | $111,991, 19.8% | $49,024, 40.3% | $105,658, 15.8% | $56,030, 29.8% |
| the new plan, Topstep calls you up after $20,000 paid | $127,017, 20.0% | $58,143, 40.6% | $121,540, 16.0% | $66,448, 30.2% |
| the plan as it is, Topstep calls you up after $10,000 paid | $98,013, 20.2% | $41,622, 40.8% | $91,099, 16.1% | $47,807, 30.5% |
| the new plan, Topstep calls you up after $10,000 paid | $111,611, 20.0% | $49,335, 41.6% | $104,476, 16.4% | $56,417, 31.1% |
| the plan as it is, Topstep calls you up after $5,000 paid | $87,924, 20.8% | $35,489, 42.1% | $80,862, 16.4% | $41,404, 31.6% |
| the new plan, Topstep calls you up after $5,000 paid | $99,078, 20.8% | $42,134, 42.1% | $92,475, 16.6% | $48,512, 32.1% |

- **The rule was right to refuse the faster starts:** on the untouched half they end with a loss much more often, not a little.
- **Topstep's call-up** is decided by its live team. The plan assumes it after $40,000 of payouts. After $20,000, $10,000 and $5,000 the new plan makes $122,189, $105,573 and $93,122 on average over all seven years, never called up $191,895. The share of losses moves by about a
  point at most. With earlier call-ups the new accounts stay 13 to 19% better than the old ones; if Topstep never calls, the difference is −3 to +6%.

### The months at all 44 firms

Your $1,000 at that firm alone, its safest start, nothing funded at the start, 2022-26. Every step: the average month of the histories that get there, and how many of 100 do. The start with the highest average and the years 2019-22 stand in `months.csv`.
**Bold** = trusted. A short time to the first payout means little if few get there or if the firm does not pay.

| Firm | Start | Average | A month | Loses | first funded account | first payout | own money back | $1,000 | $5,000 | $10,000 | $30,000 | $50,000 | $100,000 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Tradeify** | Miami static, daily limit 10K | $33,473 | $930 | 15.4% | 0.6 (100) | 1.2 (98) | 1.7 (93) | 4.7 (87) | 11.9 (71) | 15.8 (59) | 21.7 (42) | 25.4 (32) | 30.1 (9) |
| **Lucid** | Flex 25K | $72,753 | $2,021 | 15.7% | 0.8 (100) | 2.5 (94) | 2.8 (92) | 5.3 (87) | 10.6 (85) | 14.7 (84) | 20.9 (73) | 23.6 (64) | 28.6 (36) |
| **Topstep** | static 25K | $30,402 | $844 | 23.3% | 1.0 (99) | 2.4 (88) | 2.9 (83) | 4.8 (78) | 8.3 (69) | 11.0 (62) | 18.9 (41) | 23.4 (27) | 29.3 (6) |
| **MyFundedFutures** | Builder 50K | $6,384 | $177 | 32.6% | 0.9 (98) | 2.6 (74) | 2.9 (71) | 7.1 (68) | 18.6 (63) | 28.0 (35) | never | never | never |
| Alpha Futures | Static 10K | $15,054 | $418 | 32.8% | 1.0 (100) | 3.2 (88) | 4.4 (77) | 7.6 (68) | 13.4 (52) | 17.2 (41) | 25.1 (22) | 27.7 (8) | never |
| Apex | intraday 50K | $33,408 | $928 | 37.5% | 1.0 (100) | 3.5 (76) | 3.6 (75) | 6.5 (68) | 11.5 (63) | 15.2 (61) | 22.5 (51) | 27.0 (31) | 30.7 (8) |
| OneUp | 10 days 25K | $81,826 | $2,273 | 38.5% | 1.0 (100) | 2.4 (71) | 2.5 (70) | 3.3 (66) | 7.2 (62) | 10.4 (62) | 17.4 (58) | 20.6 (55) | 25.6 (42) |
| Earn2Trade | Access 50K | $16,392 | $455 | 42.4% | 0.8 (99) | 1.9 (85) | 2.3 (74) | 4.4 (66) | 10.0 (60) | 17.3 (57) | 26.5 (32) | 30.3 (10) | never |
| BluSky | Launch 50K | $20,519 | $570 | 46.1% | 2.3 (84) | 2.7 (71) | 2.8 (68) | 3.9 (63) | 8.2 (56) | 13.0 (54) | 23.5 (39) | 28.6 (17) | never |
| TradeDay | Quick Pay intraday 50K | $24,927 | $692 | 46.9% | 1.3 (100) | 2.9 (82) | 3.2 (74) | 4.9 (65) | 9.8 (57) | 13.9 (54) | 21.1 (42) | 25.2 (28) | 29.9 (5) |
| Bulenox | Qualification, end of day 50K | $8,849 | $246 | 51.6% | 0.6 (100) | 3.2 (65) | 3.3 (64) | 7.1 (54) | 13.3 (49) | 18.7 (45) | 29.2 (12) | 31.8 (1) | never |
| Take Profit Trader | end of day 50K | $53,257 | $1,479 | 67.7% | 0.8 (94) | 1.6 (60) | 1.7 (54) | 2.4 (47) | 5.9 (38) | 8.9 (35) | 15.4 (32) | 18.5 (30) | 23.4 (26) |
| Boxcar | Flex 40% 25K | $87,051 | $2,418 | 10.8% | 0.8 (100) | 2.6 (96) | 2.9 (94) | 5.4 (91) | 10.5 (89) | 14.3 (89) | 20.5 (80) | 23.1 (71) | 28.0 (45) |
| UProfit | Day Soft 50K | $3,779 | $105 | 27.5% | 0.8 (100) | 3.6 (77) | 4.0 (75) | 11.9 (71) | 25.7 (42) | 30.2 (4) | never | never | never |
| Funded Futures Network | STEADY 25K | $42,443 | $1,179 | 28.5% | 1.0 (100) | 3.0 (88) | 3.3 (83) | 5.6 (76) | 11.5 (72) | 15.9 (70) | 22.8 (60) | 26.7 (47) | 31.6 (10) |
| FTMO Futures | Pro 50K | $73,493 | $2,041 | 29.7% | 0.8 (98) | 2.5 (72) | 2.5 (72) | 2.7 (72) | 5.2 (70) | 7.9 (70) | 15.1 (70) | 20.5 (67) | 28.0 (35) |
| Blue Guardian | Reserve, daily limit 25K | $59,844 | $1,662 | 32.6% | 0.8 (100) | 2.4 (87) | 2.8 (83) | 5.2 (74) | 10.4 (69) | 14.5 (67) | 20.9 (57) | 23.7 (52) | 28.4 (30) |
| FuturesElite | Elite 25K | $62,129 | $1,726 | 32.9% | 0.8 (100) | 2.4 (87) | 2.8 (81) | 5.0 (73) | 10.0 (69) | 14.4 (68) | 20.9 (57) | 23.4 (52) | 28.2 (32) |
| Goat Funded Futures | end of day 50K | $13,382 | $372 | 37.0% | 0.8 (100) | 5.5 (72) | 7.1 (70) | 10.7 (64) | 17.4 (59) | 21.6 (52) | 28.8 (16) | 31.7 (1) | never |
| FunderPro | Beginner 50K | $15,183 | $422 | 37.9% | 0.9 (100) | 2.6 (77) | 3.4 (72) | 7.2 (64) | 13.1 (61) | 18.9 (58) | 29.3 (18) | 31.2 (1) | never |
| Funded Family One | RAW 50K | $52,447 | $1,457 | 38.8% | 0.9 (96) | 2.1 (75) | 2.4 (70) | 3.4 (65) | 6.5 (62) | 8.9 (61) | 16.2 (61) | 22.6 (57) | 30.6 (18) |
| Aqua Futures | Flex 40% 50K | $77,342 | $2,148 | 41.2% | 0.9 (99) | 2.0 (79) | 2.2 (73) | 3.8 (66) | 7.6 (61) | 10.9 (60) | 17.4 (57) | 20.8 (53) | 26.8 (42) |
| Shark | LITE 50K | $65,658 | $1,824 | 45.2% | 0.8 (100) | 2.6 (71) | 2.8 (66) | 4.4 (60) | 7.8 (56) | 10.2 (55) | 16.3 (54) | 20.7 (53) | 28.4 (38) |
| IQ Capital | Core 50K | $12,542 | $348 | 45.4% | 0.9 (100) | 4.6 (65) | 4.9 (64) | 10.7 (56) | 17.7 (51) | 21.7 (45) | 29.2 (17) | 31.3 (2) | never |
| The Trading Pit | Prime 50K | $89,482 | $2,486 | 46.0% | 0.9 (98) | 2.1 (73) | 2.4 (66) | 3.5 (61) | 6.6 (56) | 9.4 (55) | 15.5 (53) | 18.9 (51) | 24.7 (44) |
| FundedNext | Flex 50K | $71,930 | $1,998 | 46.6% | 1.0 (99) | 2.3 (73) | 2.6 (67) | 4.1 (61) | 7.6 (56) | 11.2 (55) | 18.0 (51) | 20.7 (48) | 25.7 (38) |
| Legends | Apprentice 50K | $9,640 | $268 | 48.1% | 0.6 (100) | 3.7 (70) | 5.0 (66) | 9.1 (55) | 16.1 (50) | 22.1 (39) | 29.1 (12) | 30.9 (2) | never |
| Rev One | Flex 50K | $30,749 | $854 | 50.8% | 0.7 (99) | 1.5 (82) | 1.7 (76) | 3.2 (67) | 8.2 (57) | 12.7 (54) | 20.4 (45) | 24.7 (35) | 30.4 (10) |
| Top One Futures | Elite ACCESS 50K | $13,580 | $377 | 51.7% | 0.6 (100) | 2.9 (68) | 3.2 (66) | 6.8 (55) | 13.4 (48) | 18.0 (46) | 27.7 (24) | 30.6 (6) | never |
| TX3 | Core 50K | $124,439 | $3,457 | 54.2% | 0.9 (98) | 2.6 (58) | 2.8 (55) | 3.5 (52) | 6.3 (48) | 8.9 (47) | 14.0 (45) | 16.7 (45) | 21.0 (42) |
| Phidias | Fundamental 50K | $9,084 | $252 | 55.7% | 0.7 (97) | 4.0 (53) | 4.0 (53) | 9.3 (47) | 15.9 (42) | 19.6 (38) | 29.3 (11) | 32.7 (1) | never |
| FundedHero | ZERO, 2 steps 50K | $25,819 | $717 | 56.8% | 1.7 (93) | 2.4 (75) | 2.4 (75) | 4.2 (66) | 11.0 (49) | 15.5 (44) | 21.9 (36) | 25.8 (28) | 30.5 (8) |
| Lvlup | Account, monthly 25K | $26,548 | $737 | 57.3% | 0.8 (100) | 2.9 (61) | 3.4 (55) | 6.0 (48) | 11.5 (44) | 14.5 (41) | 22.5 (34) | 26.2 (22) | 26.9 (6) |
| DayTraders | intraday 25K | $5,847 | $162 | 61.5% | 0.7 (100) | 4.5 (69) | 5.2 (60) | 8.7 (48) | 16.3 (39) | 22.3 (31) | 30.4 (6) | 31.5 (1) | never |
| E8 Futures | Signature 50K | $5,609 | $156 | 63.1% | 0.6 (97) | 2.8 (56) | 6.4 (50) | 10.6 (41) | 16.6 (36) | 21.3 (30) | 29.1 (7) | 32.2 (2) | never |
| TradersLaunch | Static 25K | $4,309 | $120 | 76.8% | 1.1 (94) | 1.8 (76) | 2.3 (56) | 4.3 (40) | 11.3 (22) | 15.6 (15) | 22.5 (8) | 26.5 (4) | never |
| Futureify | Flex 50K | $7,499 | $208 | 79.2% | 0.9 (95) | 2.1 (37) | 2.2 (34) | 5.4 (27) | 11.9 (21) | 16.3 (20) | 24.3 (14) | 29.1 (7) | never |
| Phoenix | Classic 50K | $516 | $14 | 81.5% | 0.8 (99) | 2.1 (75) | 2.4 (58) | 5.0 (38) | 14.1 (23) | 22.7 (12) | never | never | never |
| Elite Trader Funding | end of day 50K | −$133 | −$4 | 92.2% | 0.8 (100) | 3.4 (67) | 3.8 (57) | 7.8 (29) | 19.3 (10) | 25.3 (4) | never | never | never |
| Blueberry | Ascent 50K | −$781 | −$22 | 97.4% | 0.6 (99) | 2.4 (41) | 2.5 (38) | 4.0 (24) | 12.2 (8) | 20.0 (2) | never | never | never |
| Papaya | One 50K | −$603 | −$17 | 98.2% | 0.8 (98) | 2.1 (41) | 2.1 (41) | 3.2 (27) | 8.8 (11) | 14.5 (5) | 22.6 (1) | never | never |
| Savius | Static 150K | −$881 | −$24 | 100.0% | 1.4 (10) | 1.6 (8) | 1.8 (6) | 2.1 (3) | never | never | never | never | never |
| PropEd | Standard 150K | −$703 | −$20 | 100.0% | 0.4 (61) | 1.3 (15) | 1.3 (15) | 1.3 (15) | 4.1 (1) | never | never | never | never |
| Winbance | Flex 15K | −$934 | −$26 | 100.0% | 1.1 (99) | 5.9 (14) | never | never | never | never | never | never | never |

*A month* is what the three years make on average, divided by 36.

### What a backtest can't tell you

- Whether a firm pays, changes its rules or closes. Every number above assumes that it pays by the rules it had on Dec 19-23 2026.
- Whether the edge lasts. The half and quarter columns are there for that; the forward test is judged about June 2027.
- What you miss. One trade in ten missed takes 14% off the new plan's average ($121,114 instead of $140,259).
- The two halves have been looked at in earlier rounds. So "passes on both halves" is weaker than a test on data nobody has seen.

### What went wrong on the way

- **Tradeify's 300K account** passed the first run of the third-firm test. Before believing it I read its rules again on four pages: at most three can be funded at once, not five, and it costs $399 with December's code, not $368.
- **Tradeify's and My Funded Futures' evaluations:** the loss limit never stops following the balance there; my code, and so last round's table, stopped it at $100 above the start. Both firms' numbers were a little too good. Their best 50K accounts now make
  $5.92 per $1 of fees instead of $6.04 (Tradeify Select 30%) and $6.64 instead of $6.77 (My Funded Futures Builder). Round 65's verdict on the first purchase stays; its three leads at My Funded Futures as a third firm are replaced by the test above. All tests of this round with these two firms were run again.
- **Lucid's evaluation does stop there:** its [own page](https://support.lucidtrading.com/en/articles/12945815-lucidflex-drawdown) says the limit "locks at the initial balance plus $100" in evaluations and funded accounts alike.
- **At nine more firms** no page says whether an evaluation's loss limit stops at $100 above the start (Apex, Blue Guardian, Boxcar, Bulenox, Elite Trader Funding, Funded Futures Network, FundedNext, Legends, Top One Futures); my code lets it stop. If it doesn't, their best accounts make 0 to 4% less per $1 of
  fees (the most at FundedNext: $5.11 instead of $5.35). None of the nine is trusted or in the plan.
- **Apex** changed its activation fees in December ($79 and $99); its rows were run again. **My Funded Futures** allows only three funded Rapid accounts since Dec 8 (five with a daily limit).

### Checks

- **A second version of the whole business in plain Python**, written from the rules and not from the fast code: 575 setups (every one of this round), 2,300 histories of 36 months, 370,300 figures (money, own money, payouts and fees of every month, and the day
  of every step): 0 differ. 160 of these histories have a firm disappearing, in 227 the third firm calls the trader up for good.
- **Every new or corrected account on its own**, in plain Python: 59 account types, 47,200 accounts, 45,548 payouts: 0 differ.
- **The plan as it is** gives the figures of the earlier rounds to the dollar: rounds 63 and 64 on all seven years, with a quarter of the edge gone, and with one trade in ten missed; round 65 on both halves. 42 firms alone also give round 65's figures
  (1,574 compared; left out are those whose rules or fees were corrected: Apex, My Funded Futures).
- **The second version found two mistakes in the fast one**, and both were fixed: a firm that is gone could still be marked as taking a step up, and BluSky's own call-up at $10,000 of profit was taken for the end of all business there. No number of the plan changes.
- **Every test was run once more with the final code:** all files are the same to the last digit, except BluSky's 24 rows in the careful reading (none passed before, none passes now) and the month of one step at Tradeify after it has closed the accounts, which no table here uses.

### Sources (read Dec 23 2026)

- **Payouts and complaints:** [PipBack, 30 days](https://pipback.com/leaderboard/payouts) with its pages on [Lucid](https://pipback.com/firms/lucid-trading), [Topstep](https://pipback.com/firms/topstep), [Tradeify](https://pipback.com/firms/tradeify),
  [My Funded Futures](https://pipback.com/firms/myfundedfutures), [Apex](https://pipback.com/firms/apex-trader-funding), [Take Profit Trader](https://pipback.com/firms/takeprofittrader) and [FundedNext](https://pipback.com/firms/fundednext-futures);
  [PickAPropFirm, 28 days](https://pickapropfirm.com/futures/payouts/) with its pages on [Lucid](https://pickapropfirm.com/futures/prop-firms/lucid-trading/), [My Funded Futures](https://pickapropfirm.com/futures/prop-firms/my-funded-futures/),
  [Tradeify](https://pickapropfirm.com/futures/prop-firms/tradeify/) and [Apex](https://pickapropfirm.com/futures/prop-firms/apex-trader-funding/). Both earn commissions from the firms.
- **Reviews (Trustpilot):** [Topstep](https://www.trustpilot.com/review/topstep.com), [Lucid](https://www.trustpilot.com/review/lucidtrading.com), [Tradeify](https://www.trustpilot.com/review/tradeify.co),
  [My Funded Futures](https://www.trustpilot.com/review/myfundedfutures.com), [Apex](https://www.trustpilot.com/review/apextraderfunding.com), [Take Profit Trader](https://www.trustpilot.com/review/takeprofittrader.com),
  [Earn2Trade](https://www.trustpilot.com/review/earn2trade.com), [OneUp](https://www.trustpilot.com/review/oneuptrader.com), [TradeDay](https://www.trustpilot.com/review/tradeday.com), [Bulenox](https://www.trustpilot.com/review/bulenox.com),
  [BluSky](https://www.trustpilot.com/review/blusky.pro), [Alpha Futures](https://www.trustpilot.com/review/alpha-futures.com), [UProfit](https://www.trustpilot.com/review/uprofit.com),
  [Elite Trader Funding](https://www.trustpilot.com/review/elitetraderfunding.com), [FundedNext](https://www.trustpilot.com/review/fundednext.com), [Phidias](https://www.trustpilot.com/review/www.phidiaspropfirm.com),
  [DayTraders](https://www.trustpilot.com/review/daytraders.com), [FTMO](https://www.trustpilot.com/review/ftmo.com), [Goat](https://www.trustpilot.com/review/goatfundedfutures.com), [Aqua](https://www.trustpilot.com/review/aquafutures.io),
  [E8](https://www.trustpilot.com/review/e8markets.com), [FuturesElite](https://www.trustpilot.com/review/futureselite.com), [Top One](https://www.trustpilot.com/review/toponefutures.com),
  [Blue Guardian](https://www.trustpilot.com/review/blueguardian.com), [Legends](https://www.trustpilot.com/review/thelegendstrading.com), [IQ Capital](https://www.trustpilot.com/review/iqcapital.io),
  [The Trading Pit](https://www.trustpilot.com/review/thetradingpit.com), [Funded Futures Network](https://www.trustpilot.com/review/fundedfuturesnetwork.com), [Funded Family One](https://www.trustpilot.com/review/fundedfamilyone.com),
  [TradersLaunch](https://www.trustpilot.com/review/traderslaunch.com), [Blueberry](https://www.trustpilot.com/review/blueberryfutures.com), [FundedHero](https://www.trustpilot.com/review/fundedhero.com),
  [Futureify](https://www.trustpilot.com/review/futureify.com), [Phoenix](https://www.trustpilot.com/review/phoenixtraderfunding.com), [Savius](https://www.trustpilot.com/review/savius.com),
  [Winbance](https://www.trustpilot.com/review/winbance.com), [TX3](https://www.trustpilot.com/review/tx3funding.com), [Boxcar](https://www.trustpilot.com/review/boxcartrading.com). For the others no page was found.
- **Lucid's critics:** [Trader Review](https://www.trader-review.io/reviews/lucid-trading); **its terms:** [BestProps](https://bestprops.com/rules/lucid-trading-rules/). **Topstep's countries:** [BestProps](https://bestprops.com/topstep-restricted-countries/).
  Payout records of many firms: [BestProps](https://bestprops.com/best-prop-firms-that-actually-pay-out/), [PropNavi](https://propnavi.io/en/ranking/), [Prop Firm Trend](https://propfirmtrend.com/comprehensive-firm-list), [Damn Prop Firms](https://damnpropfirms.com/futures-prop-firms/).
- **Topstep's accounts:** [pricing](https://www.topstep.com/pricing/), [Labs](https://www.topstep.com/labs), [Labs rules](https://help.topstep.com/en/articles/15520357-topstep-labs),
  [funded accounts](https://help.topstep.com/en/articles/8284215-express-funded-account-parameters), [payouts](https://help.topstep.com/en/articles/8284233-topstep-payout-policy),
  [daily limit](https://help.topstep.com/en/articles/10490293-daily-loss-limit-in-the-trading-combine-and-express-funded-account), [purchase limits](https://help.topstep.com/en/articles/10370307-reset-purchase-limits)
- **My Funded Futures' accounts:** [Rapid 25K](https://help.myfundedfutures.com/en/articles/14116402-rapid-plan-25k-a-comprehensive-look), [Rapid 50K](https://help.myfundedfutures.com/en/articles/13134709-rapid-plan-50k-a-comprehensive-look),
  [Rapid EOD with a daily limit](https://help.myfundedfutures.com/en/articles/18337038-rapid-eod-with-dll-a-detailed-look), [trading hours](https://help.myfundedfutures.com/en/articles/9558251-permitted-times-to-trade),
  [prohibited practices](https://help.myfundedfutures.com/en/articles/8444599-fair-play-and-prohibited-trading-practices), [live accounts](https://help.myfundedfutures.com/en/articles/13134718-understanding-rapid-live)
- **Tradeify's accounts** (its own help pages refuse automated reading): [ProEA, rules](https://proea.app/en/blog/tradeify-rules) and [payouts](https://proea.app/en/blog/tradeify-payout-rules), [Copilink](https://copilink.com/prop-firms/tradeify),
  [Prop Trading Vibes](https://proptradingvibes.com/blog/tradeify-multiple-accounts), [Hello Weekends](https://www.helloweekends.com/firms/tradeify/rules), [Nexafinity](https://nexafinity.com/en/learn/tradeify-trading-hours-overnight-holding),
  [EpicCTrader on the Miami plan](https://epicctrader.com/prop-firms/tradeify-miami/), [BestProps](https://bestprops.com/rules/tradeify-rules/)
- **The second group:** Apex [rule changes](https://pickapropfirm.com/futures/prop-firm-rule-changes/apex-trader-funding/); OneUp [evaluation](https://help.oneuptrader.com/article/387-what-are-the-rules-of-the-evaluation),
  [funded rules](https://help.oneuptrader.com/article/372-funded-trader-rules), [payouts](https://help.oneuptrader.com/article/376-profit-info), [history](https://bestprops.com/what-is-oneup-trader/), [review](https://propfirmrated.com/reviews/oneup-trader);
  Earn2Trade [facts](https://truebroker.net/brokers/earn2trade/); Alpha Futures [July 2026](https://www.financemagnates.com/forex/ninjatrader-and-alpha-futures-breakup-turns-bitter-exposing-a-big-industry-risk/);
  BluSky [review](https://velotrade.com/blog/blusky-review), [facts](https://tradingfinder.com/props/blusky/)

## Round 65: the strategy at 42 other futures prop firms (Dec 23 2026; `PREREG_R65.md`, `r65_firms.py`, `r65_sim.py`, `r65_run.py`, `r65_check.py`, `r65_page.py` → `results_mnq_dec2/results_r65/`)

You asked how the strategy does at all other prop firms and which are the best. So far only Lucid, Topstep and Tradeify had been tested. This round puts the same trades through the published rules and prices of every
futures prop firm whose rules could be read: 44 firms with Lucid and Topstep, 141 plans, 472 account types. Nothing in your plan, the indicator or the forward test changes. All firms on one page, to sort
and read on a phone: `results_mnq_dec2/results_r65/all_firms.html`.

**Corrected in round 66 (the same day).** At Tradeify and My Funded Futures an evaluation's loss limit never stops following the balance; the tables below let it stop at $100 above the start. So these two firms' rows are a little too good: per $1 of
fees their accounts up to 50K make 0 to 3% less in 2022-26 (up to 8% less in 2019-22), the bigger ones 2 to 17% (up to 22%). Tradeify's 300K account also costs $399, not $368, and only three can be funded at once. Apex's rows are too low, because its
fees fell in December (its best account: $12.64 per $1 of fees instead of $10.79). The order of the best firms and the verdict stay. Round 66's page has the corrected numbers: `results_mnq_dec2/results_r66/plan_and_firms.html`.

### The short answer

- **One of 133 plans beats Lucid as your first purchase on paper: Boxcar's Flex 25K.** It has Lucid Flex's rules, costs $45 instead of $50.30 and allows five payouts an account. Bought first, 10.1% of the histories end with a
  loss instead of 15.7% (2019-22: 12.9% instead of 19.6%). It passes on both halves, with the full edge and with a quarter of it gone; nothing else passes even the first step.
- **But only if it pays, and nobody knows that yet.** It opened on Sep 28 2026. If it refused your first payout, 31.7% of the histories would end with a loss, even if you went straight back to Lucid (2019-22: 40.3%). So Lucid is the safer first
  purchase as soon as you think that a refusal is likelier than about 24 to 27 in 100. So far about six customers report a payout and one a refused one.
- **What I would do:** keep buying Lucid now, and look at Boxcar again at the end of February: is there a public payout record, does the price still hold, are the rules the same? If yes, buy there from then on. Waiting costs little:
  switching then instead of today, 11.5% of the histories end with a loss instead of 10.1% (2019-22: 14.1% instead of 12.9%). You decide.
- **Everything else is worse as the first purchase.** The highest average is TX3 Core 50K's, but 36.8% of its histories end with a loss. The closest of the others is Goat Funded Futures Flex, daily limit 50K: +10% on average and +1.6 points of losses, at
  a firm with many reports of refused payouts.
- **Most money per $1 of fees:** FTMO Futures, Goat Funded Futures, Funded Family One, FunderPro, Topstep, Shark, Lvlup, Aqua Futures, The Trading Pit, IQ Capital, TX3. The same eleven lead in 2019-22 and in 2022-26, in another order. Most of them state no limit to the payouts of an account, and a few
  accounts that live for years make most of the money. With five payouts an account at most the first five are FTMO Futures ($24.00), IQ Capital ($21.69), Goat Funded Futures ($14.90), Apex ($10.79), Lvlup ($10.18); Boxcar makes $7.55 and Lucid $7.53. Most of them have
  rules or a record that speak against them, see *The firms themselves*.
- **A third firm** can come later, from about month 14 and with $15,000 in the business: 19 plans of 14 firms pass, with +8% to +57% on average and about the same chance of a loss. That is weak evidence, and it hardly
  helps the typical history if the edge weakens. Nothing to decide now.
- **45 of the 472 account types lose money** with this strategy, 64 with a quarter of the edge gone. At PropEd, Savius and Winbance all of them do.

### Every firm's best account

One evaluation is bought; if it passes, the funded account is traded until it is lost, closed by the firm, or six years are over. 6,000 histories a half; the first columns come from Dec 2022 - Nov 2026.

| Firm | Its best account | Price | It ever pays you | Made per evaluation | Per $1 of fees | 2019-22 | A quarter gone | Half gone | With 5 payouts at most | Bots | Takes US residents |
|---|---|---|---|---|---|---|---|---|---|---|---|
| FTMO Futures | Pro 50K | $111.20, then $139 a month | 22.6% | $11,207 | $92.23 | $35.65 | $52.72 | $13.87 | $24.00 | yes | yes |
| Goat Funded Futures | Flex, daily limit 50K | $63 | 16.2% | $3,594 | $57.05 | $41.25 | $15.70 | $7.18 | $10.06 | yes | not on its list of refused countries |
| Funded Family One | RAW 50K | $119.20 | 23.4% | $5,706 | $47.87 | $54.69 | $22.26 | $9.38 | $6.53 | no | yes |
| FunderPro | Mid-Level 50K | $89 a month + $129 when passed | 17.0% | $6,447 | $45.02 | $50.23 | $21.24 | $8.07 | $6.80 | yes | yes |
| Topstep | monthly 50K | $95 a month | 13.1% | $3,774 | $39.49 | $87.38 | $17.92 | $7.27 | $5.73 | yes | yes |
| Shark | LITE 100K | $55.65 + $177.45 when passed | 11.7% | $4,077 | $38.38 | $39.11 | $14.38 | $5.02 | $4.75 | with limits | yes |
| Lvlup | Account, monthly 150K | $285.60, then $476 a month + $476 when passed | 14.0% | $16,828 | $36.32 | $60.91 | $17.03 | $6.19 | $10.18 | yes | yes |
| Aqua Futures | Flex 40% 50K | $89 | 14.0% | $2,547 | $28.62 | $23.62 | $7.72 | $3.23 | $6.14 | no | yes |
| The Trading Pit | Prime 150K | $289 | 13.1% | $7,106 | $24.59 | $47.35 | $9.94 | $3.27 | $2.18 | with limits | yes |
| IQ Capital | Core 50K | $49 + $129 when passed | 12.2% | $2,052 | $21.69 | $27.70 | $10.69 | $4.00 | own limit | yes | not on its list of refused countries |
| TX3 | Prestige 150K | $297 | 10.9% | $6,347 | $21.37 | $45.54 | $8.04 | $3.06 | $3.19 | no | yes |
| Apex | end of day 50K | $59.90 + $139 when passed | 15.0% | $1,223 | $10.79 | $12.28 | $7.31 | $4.12 | own limit | no | yes |
| Futureify | Flex 50K | $116.35 | 6.3% | $1,166 | $10.02 | $15.99 | $3.46 | $0.91 | $2.30 | yes | yes |
| UProfit | Day Soft 50K | $78, then $130 a month | 12.8% | $711 | $8.98 | $12.45 | $5.44 | $2.59 | own limit | no | not on its list of refused countries |
| Boxcar | Flex 40% 50K | $88 | 16.6% | $665 | $7.55 | $7.20 | $5.28 | $3.14 | the same | yes | yes |
| Blue Guardian | Elite 50K | $139 | 12.7% | $1,048 | $7.54 | $9.52 | $4.49 | $2.37 | the same | no | yes |
| Lucid | Flex, all 5 payouts 50K | $88.20 | 16.6% | $665 | $7.53 | $7.18 | $5.26 | $3.13 | the same | yes | yes |
| MyFundedFutures | Builder 50K | $92 | 13.8% | $623 | $6.77 | $8.70 | $4.10 | $2.36 | the same | yes | yes |
| Phidias | Fundamental 50K | $116 | 11.9% | $760 | $6.55 | $9.95 | $4.33 | $2.03 | the same | no | yes |
| Alpha Futures | Static 15K | $95 | 21.7% | $612 | $6.45 | $8.15 | $4.54 | $3.10 | the same | no | yes |
| OneUp | 10 days 50K | $75 a month + $75 when passed | 10.5% | $648 | $6.42 | $9.27 | $4.23 | $2.65 | $5.34 | not stated | not on its list of refused countries |
| Tradeify | Select 30%, Flex payouts 50K | $102 | 15.1% | $616 | $6.04 | $6.24 | $3.93 | $2.07 | the same | with limits | yes |
| Funded Futures Network | MAX 25K | $45.90 | 14.4% | $258 | $5.62 | $7.37 | $3.32 | $1.78 | the same | with limits | not on its list of refused countries |
| FundedNext | Flex 50K | $84.99 | 14.5% | $454 | $5.35 | $6.67 | $3.31 | $1.85 | the same | yes | not on its list of refused countries |
| TradeDay | Fast Pass 50K | $99 | 14.1% | $507 | $5.12 | $7.13 | $3.08 | $1.41 | the same | with limits | yes |
| FuturesElite | Elite 50K | $112 | 16.4% | $552 | $4.93 | $4.89 | $3.41 | $1.97 | the same | no | yes |
| Legends | Elite 40% 50K | $90 | 13.7% | $408 | $4.54 | $5.27 | $2.95 | $1.44 | the same | not stated | yes |
| Bulenox | Momentum, end of day 50K | $100.10 | 12.3% | $444 | $4.44 | $6.52 | $2.74 | $1.22 | the same | yes | yes |
| DayTraders | intraday 50K | $70 + $5 when passed | 7.3% | $316 | $4.41 | $5.78 | $2.11 | $0.60 | $3.83 | yes | yes |
| E8 Futures | Signature 50K | $128 | 14.0% | $501 | $3.91 | $4.72 | $2.40 | $1.12 | the same | no | yes |
| Top One Futures | Elite ACCESS 100K | $39 + $259 when passed | 12.8% | $452 | $3.65 | $3.72 | $2.64 | $1.47 | the same | no | yes |
| BluSky | Propel 25K | $105 a month | 14.3% | $380 | $3.57 | $3.22 | $2.35 | $1.29 | own limit | yes | yes |
| Take Profit Trader | end of day 50K | $125.40 a month | 15.3% | $436 | $3.42 | $4.65 | $2.18 | $1.43 | $2.20 | with limits | yes |
| Earn2Trade | Access 50K | $99 | 17.7% | $252 | $2.54 | $2.53 | $1.79 | $1.01 | the same | yes | yes |
| Rev One | Flex 100K | $205 | 24.3% | $469 | $2.29 | $2.68 | $1.38 | $0.97 | the same | yes | yes |
| FundedHero | ZERO, 2 steps 150K | $135.45 | 11.2% | $259 | $1.91 | $2.55 | $1.06 | $0.60 | the same | no | not stated |
| TradersLaunch | Premium, 60% split 100K | $69.30 | 14.5% | $128 | $1.85 | $0.99 | $1.10 | $0.65 | $1.31 | with limits | yes |
| Phoenix | Classic 50K | $89.60 | 14.4% | $56 | $0.63 | $0.91 | $0.34 | $0.01 | the same | no | yes |
| Elite Trader Funding | end of day 100K | $48.70, then $487 a month + $257 when passed | 13.0% | $70 | $0.51 | $0.69 | $0.25 | $0.01 | the same | no | not stated |
| Papaya | One 50K | $121.44, then $202.40 a month | 8.9% | $35 | $0.29 | $0.33 | −$0.03 | −$0.33 | the same | yes | yes |
| Blueberry | Ascent 50K | $98 | 6.2% | $5 | $0.05 | $0.24 | −$0.25 | −$0.45 | $0.05 | with limits | yes |
| PropEd | Standard 50K | $175 | 8.5% | −$41 | −$0.23 | −$0.23 | −$0.42 | −$0.60 | the same | no | yes |
| Savius | Static 150K | $179 | 1.3% | −$151 | −$0.85 | −$0.87 | −$0.89 | −$0.91 | own limit | no | not stated |
| Winbance | Flex 15K | $57 + $47 when passed | 1.0% | −$65 | −$0.95 | −$0.91 | −$0.96 | −$0.96 | −$0.94 | no | yes |

*It ever pays you*: the chance that one bought evaluation brings a payout. *Made per evaluation* and *per $1 of fees*: your share of all payouts less the fees. *With 5 payouts at most*: every account ends after its
fifth payout. *Own limit*: the firm itself ends an account after a number of payouts. The best account is picked on 2022-26, which flatters it a little; 2019-22 stands beside it. The order among
the first eleven changes from one half to the other, so one place more or less means little.

### $1,000 at one firm alone

Your $1,000 buys evaluations at that firm only, nothing is funded at the start, payouts pay for more, 36 months, after 30% tax, 2,000 histories a half, columns without a year: 2022-26. Every size was tried as the first
purchase; two are shown, picked on 2019-22: the **safest** (among those that end with a loss at most 0.5 points more often than Lucid's 25K the one with the highest average; if there is none, the one with the fewest
losses) and the one with the **highest average**. For information, not judged.

| Firm | Its safest start | Average | Typical | Ends with a loss | 2019-22: average | Loss | With 5 payouts at most: average | Loss | Its start with the highest average | Average | Ends with a loss | 2019-22: average | Loss |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Boxcar | Flex 40% 25K, paid soon | $87,051 | $86,265 | 10.8% | $95,695 | 13.4% | own limit |  | Flex 40% 50K | $80,667 | 36.6% | $99,532 | 35.0% |
| Tradeify | Miami static, daily limit 10K | $33,473 | $14,219 | 15.4% | $38,716 | 10.7% | own limit |  | Select 40%, Flex payouts 50K | $78,749 | 53.3% | $96,392 | 51.0% |
| Lucid | Flex 25K, paid soon | $72,753 | $70,423 | 15.7% | $78,844 | 20.1% | own limit |  | Flex 50K, paid soon | $74,607 | 30.4% | $86,026 | 32.5% |
| Topstep | static (Labs) 25K, paid soon | $30,402 | $17,051 | 23.3% | $31,132 | 27.6% | own limit |  | static (Labs) 100K | $126,386 | 49.5% | $162,439 | 41.9% |
| UProfit | Day Soft 50K | $3,779 | $4,024 | 27.5% | $5,163 | 18.6% | own limit |  | Day Soft 100K | $5,619 | 50.8% | $10,851 | 40.0% |
| Funded Futures Network | STEADY 25K, paid soon | $42,443 | $40,864 | 28.5% | $56,466 | 20.3% | own limit |  | STEADY 50K, paid soon | $48,112 | 31.3% | $62,291 | 25.9% |
| FTMO Futures | Pro 50K, paid soon | $73,493 | $81,672 | 29.7% | $74,055 | 35.6% | $81,644 | 29.7% | the same | | | | |
| MyFundedFutures | Builder 50K | $6,522 | $7,376 | 32.0% | $7,836 | 26.1% | own limit |  | Rapid end of day, daily limit 50K | $15,550 | 63.6% | $18,625 | 54.4% |
| Blue Guardian | Reserve, daily limit 25K, paid soon | $59,844 | $45,774 | 32.6% | $74,465 | 31.2% | own limit |  | Reserve, daily limit 50K | $67,818 | 44.8% | $93,476 | 37.5% |
| Alpha Futures | Static 10K | $15,054 | $4,836 | 32.8% | $20,850 | 15.1% | own limit |  | Static 15K | $37,820 | 26.7% | $34,322 | 25.2% |
| FuturesElite | Elite 25K, paid soon | $62,129 | $46,736 | 32.9% | $68,280 | 37.2% | own limit |  | Elite 50K, paid soon | $61,083 | 48.9% | $74,473 | 48.6% |
| Goat Funded Futures | end of day 50K, paid soon | $13,382 | $10,511 | 37.0% | $23,617 | 20.5% | $12,195 | 37.0% | Flex, daily limit 50K, paid soon | $82,646 | 23.6% | $92,425 | 23.2% |
| FunderPro | Beginner 50K, paid soon | $15,183 | $16,066 | 37.9% | $15,801 | 34.4% | $20,301 | 39.2% | Mid-Level 150K | $37,317 | 81.2% | $73,699 | 73.1% |
| OneUp | 10 days 25K | $81,826 | $65,646 | 38.5% | $97,533 | 34.4% | $70,910 | 38.6% | 10 days 50K | $78,247 | 47.9% | $98,916 | 38.1% |
| Funded Family One | RAW 50K | $52,447 | $62,081 | 38.8% | $55,503 | 35.0% | $46,671 | 39.3% | the same | | | | |
| Aqua Futures | Flex 40% 50K, paid soon | $77,342 | $64,525 | 41.2% | $87,533 | 40.7% | $50,921 | 42.0% | the same | | | | |
| Earn2Trade | Access 50K, paid soon | $16,392 | $7,146 | 42.4% | $17,798 | 46.8% | own limit |  | Gauntlet Mini 50K | $18,595 | 58.1% | $24,714 | 49.4% |
| Apex | intraday 50K | $30,112 | $16,774 | 42.7% | $54,128 | 28.2% | own limit |  | the same | | | | |
| Shark | LITE 50K | $65,658 | $66,189 | 45.2% | $69,931 | 43.9% | $44,826 | 47.1% | LITE 150K | $59,287 | 62.6% | $83,965 | 52.5% |
| IQ Capital | Core 50K, paid soon | $12,542 | $5,618 | 45.4% | $16,569 | 35.6% | own limit |  | Flex 50K | $31,851 | 62.5% | $46,286 | 54.8% |
| The Trading Pit | Prime 50K | $89,482 | $51,081 | 46.0% | $111,299 | 45.1% | $49,603 | 48.0% | the same | | | | |
| BluSky | Launch 50K | $20,519 | $11,344 | 46.1% | $13,637 | 49.1% | own limit |  | Launch static 200K | $20,003 | 62.5% | $20,443 | 61.3% |
| FundedNext | Flex 50K | $71,930 | $22,864 | 46.6% | $93,172 | 42.9% | own limit |  | the same | | | | |
| TradeDay | Quick Pay intraday 50K | $24,927 | $4,337 | 46.9% | $29,280 | 42.2% | own limit |  | the same | | | | |
| Legends | Apprentice 50K | $9,640 | $2,347 | 48.1% | $21,298 | 28.3% | own limit |  | Elite 40% 50K, paid soon | $20,444 | 48.5% | $30,979 | 41.4% |
| Rev One | Flex 50K | $30,749 | −$877 | 50.8% | $34,298 | 46.7% | own limit |  | the same | | | | |
| Bulenox | Qualification, end of day 50K | $8,849 | −$702 | 51.6% | $19,046 | 31.8% | own limit |  | Momentum, end of day 50K, paid soon | $11,540 | 58.1% | $25,732 | 39.0% |
| Top One Futures | Elite ACCESS 50K, paid soon | $13,580 | −$609 | 51.7% | $19,202 | 44.2% | own limit |  | Elite Daily 50K | $26,776 | 48.2% | $26,599 | 50.2% |
| TX3 | Core 50K | $124,439 | −$886 | 54.2% | $211,823 | 41.1% | $76,945 | 54.9% | the same | | | | |
| Phidias | Fundamental 50K | $9,084 | −$860 | 55.7% | $16,176 | 43.1% | own limit |  | Fundamental 150K | $7,063 | 72.2% | $18,580 | 54.9% |
| FundedHero | ZERO, 2 steps 50K | $25,819 | −$895 | 56.8% | $32,668 | 49.2% | own limit |  | the same | | | | |
| Lvlup | Account, monthly 25K | $26,548 | −$738 | 57.3% | $35,656 | 45.1% | $43,736 | 58.5% | Account, monthly 100K, paid soon | $49,314 | 80.2% | $104,044 | 66.8% |
| DayTraders | intraday 25K | $5,847 | −$900 | 61.5% | $12,760 | 42.6% | $5,753 | 61.6% | static 100K | $3,169 | 88.1% | $15,572 | 66.3% |
| E8 Futures | Signature 50K | $5,609 | −$840 | 63.1% | $9,405 | 53.9% | own limit |  | Signature 100K | $2,930 | 84.4% | $11,796 | 69.1% |
| Take Profit Trader | end of day 50K | $53,257 | −$838 | 67.7% | $83,849 | 53.1% | $27,019 | 72.3% | the same | | | | |
| TradersLaunch | Static 25K | $4,309 | −$880 | 76.8% | $4,877 | 71.9% | $845 | 82.8% | the same | | | | |
| Futureify | Flex 50K, paid soon | $7,499 | −$931 | 79.2% | $11,806 | 72.8% | $4,360 | 82.7% | the same | | | | |
| Phoenix | Classic 50K | $516 | −$954 | 81.5% | $1,152 | 77.5% | own limit |  | the same | | | | |
| Elite Trader Funding | end of day 50K | −$133 | −$804 | 92.2% | $1,056 | 81.8% | own limit |  | the same | | | | |
| Blueberry | Ascent 50K | −$781 | −$980 | 97.4% | −$624 | 96.2% | −$781 | 97.4% | Ascent 100K | −$804 | 99.5% | −$547 | 98.1% |
| Papaya | One 50K | −$603 | −$972 | 98.2% | −$343 | 97.5% | own limit |  | Signature 150K | −$638 | 99.4% | $68 | 97.6% |
| PropEd | Standard 150K | −$703 | −$730 | 100.0% | −$697 | 100.0% | own limit |  | the same | | | | |
| Savius | Static 150K | −$881 | −$895 | 100.0% | −$891 | 100.0% | own limit |  | the same | | | | |
| Winbance | Flex 15K | −$934 | −$939 | 100.0% | −$931 | 100.0% | −$934 | 100.0% | the same | | | | |

### Another firm first (tests B and B2)

Your own money buys the other firm's account instead of Lucid's; Topstep comes second and Lucid third. It is compared with Lucid first and that firm third. Better means: the average not lower, the share that ends with a loss at
most 0.5 points higher, and either an average 3% higher or a loss share 2 points lower, with the full edge and with a quarter of it gone. *Paid soon*: payouts as soon as the firm allows, as in your plan; else the payout
choice that is best for one account there. The candidates of test B, picked on 2019-22 by money per $1:

| Firm and account | Full edge: average | Loss share | A quarter gone: average | Loss share | With 5 payouts an account: average, full / quarter gone | Better by the rule |
|---|---|---|---|---|---|---|
| Shark LITE 150K | $174,927 (−10%) | 47.2% (+27.4) | $91,354 (+5%) | 62.3% (+22.1) | −23% / −18% | no |
| TX3 Prestige 150K | $170,276 (−36%) | 69.5% (+49.7) | $75,579 (−32%) | 81.2% (+40.5) | −48% / −49% | no |
| Lvlup Account, monthly 100K, paid soon | $167,325 (−36%) | 62.5% (+42.8) | $78,315 (−28%) | 75.9% (+35.4) | −32% / −27% | no |
| Funded Family One RAW 50K | $159,710 (−1%) | 33.1% (+13.5) | $85,361 (+16%) | 48.0% (+7.9) | −6% / +8% | no |
| FunderPro Mid-Level 150K | $133,594 (−40%) | 69.3% (+49.5) | $60,134 (−34%) | 79.0% (+38.3) | −46% / −44% | no |
| Funded Family One Prime 100K | $127,146 (−24%) | 50.0% (+30.3) | $63,365 (−15%) | 61.5% (+21.3) | −26% / −18% | no |
| Goat Funded Futures Flex 150K | $126,924 (−36%) | 64.8% (+45.0) | $60,684 (−29%) | 76.8% (+35.9) | −49% / −53% | no |
| The Trading Pit Prime 150K | $121,497 (−46%) | 72.9% (+53.0) | $55,478 (−40%) | 83.7% (+42.8) | −61% / −67% | no |
| Goat Funded Futures end of day 50K, paid soon | $94,233 (−34%) | 17.4% (−2.2) | $45,901 (−26%) | 36.5% (−3.9) | −30% / −26% | no |
| FTMO Futures Growth 50K, paid soon | $94,028 (−36%) | 32.9% (+13.2) | $46,932 (−27%) | 50.4% (+10.0) | −25% / −24% | no |

Test B2 tries every size of all 133 plans (430 sizes) with the full edge on 2019-22 (the twelve highest averages, then every plan that ends with a loss less often than Lucid first):

| Bought first | Average | Against Lucid first and this firm third | Ends with a loss | Difference in points |
|---|---|---|---|---|
| TX3 Core 50K | $316,716 | +6% | 36.8% | +17.1 |
| TX3 Prestige 50K, paid soon | $218,332 | −18% | 49.9% | +30.0 |
| Boxcar Flex 40% 50K | $205,725 | +6% | 31.1% | +11.3 |
| OneUp 10 days 50K | $203,410 | +3% | 33.2% | +13.5 |
| The Trading Pit Prime 50K | $203,090 | −9% | 41.1% | +21.2 |
| Goat Funded Futures Flex, daily limit 50K, paid soon | $202,771 | +10% | 21.3% | +1.6 |
| Boxcar Flex 50% 50K | $199,274 | +3% | 34.1% | +14.2 |
| Blue Guardian Reserve, daily limit 50K | $196,202 | +2% | 34.4% | +14.5 |
| FundedNext Flex 50K | $191,120 | −5% | 38.1% | +18.3 |
| Tradeify Select 40%, Flex payouts 50K | $185,126 | −13% | 46.8% | +26.9 |
| Tradeify Select 30%, Flex payouts 50K | $181,702 | −16% | 47.3% | +27.6 |
| Aqua Futures Flex 40% 50K, paid soon | $181,409 | −6% | 37.4% | +17.5 |
| Tradeify Miami static, daily limit 10K | $145,763 | −12% | 10.8% | −8.9 |
| Funded Futures Network MAX 25K | $99,623 | −27% | 9.8% | −9.8 |
| Goat Funded Futures end of day 50K, paid soon | $94,233 | −34% | 17.4% | −2.2 |

Only one size passes that and goes on:

| Boxcar Flex 40% 25K first, paid soon | Average | Against Lucid first and Boxcar third | Ends with a loss | Difference in points | Better |
|---|---|---|---|---|---|
| 2019-22, the full edge | $204,780 | +6% | 12.9% | −6.9 | yes |
| 2019-22, a quarter of the edge gone | $92,269 | +11% | 31.4% | −9.0 | yes |
| 2022-26, the full edge | $187,761 | +5% | 10.1% | −5.8 | yes |
| 2022-26, a quarter of the edge gone | $99,716 | +11% | 22.1% | −7.9 | yes |

Why the untouched half matters: six starts ended with a loss at least 2 points less often than Lucid first in 2019-22 (Alpha Futures Static 10K, Boxcar Flex 40% 25K, Funded Futures Network MAX 25K, Goat Funded Futures end of day 50K, Tradeify Growth Gauntlet 10K, Tradeify Miami static, daily limit 10K). In 2022-26 only Boxcar's still does (−5.8 points). Tradeify's Miami 10K, a limited offer, ties
(−0.6 points) with 21% less money, and the other four end with a loss 7 to 17 points more often. Boxcar's lead is no luck of the draw: it is the same account at a lower price.

### Boxcar first: what it depends on

For information, not judged. With Boxcar first, Lucid becomes the third firm; that adds to the average, so compare the averages only among the Boxcar rows and the shares of losses everywhere.

| | Full edge, 2022-26: average | Loss | 2019-22: average | Loss | A quarter gone, 2022-26: average | Loss | 2019-22: average | Loss |
|---|---|---|---|---|---|---|---|---|
| **Lucid first, as now** ($50.30, four payouts an account) | $121,758 | 15.7% | $127,678 | 19.6% | $65,099 | 29.5% | $57,302 | 40.1% |
| **Boxcar first, and it pays** ($45, five payouts) | $187,761 | 10.1% | $204,780 | 12.9% | $99,716 | 22.1% | $92,269 | 31.4% |
| **Boxcar refuses your first payout**, then Lucid with the rest of the $1,000 | $93,364 | 31.7% | $88,687 | 40.3% | $45,339 | 49.1% | $33,657 | 62.9% |
| **Lucid until the end of February, then Boxcar, and it pays** | $184,343 | 11.5% | $201,657 | 14.1% | $96,674 | 22.9% | $90,293 | 33.2% |
| Every second purchase at Boxcar, and it never pays | $104,839 | 26.1% | $104,525 | 33.3% | $52,040 | 44.4% | $44,246 | 53.7% |
| Boxcar first, four payouts an account | $177,312 | 10.2% | $193,181 | 13.2% | $92,006 | 22.6% | $84,123 | 32.1% |
| Boxcar first, two payouts an account | $127,978 | 13.2% | $139,253 | 18.2% | $61,482 | 26.4% | $54,206 | 38.0% |
| Boxcar first, one payout an account | $70,220 | 23.8% | $73,467 | 32.6% | $29,587 | 42.5% | $22,522 | 56.0% |
| Boxcar first; at $10,000 of payouts in all it closes every account there, new ones two weeks later | $99,277 | 11.8% | $110,685 | 15.4% | $45,189 | 25.7% | $39,452 | 36.6% |
| The same at $2,500 | $69,174 | 20.4% | $69,593 | 26.3% | $28,712 | 37.5% | $20,082 | 52.2% |
| Boxcar first at $50.30 | $172,561 | 15.6% | $187,232 | 19.2% | $87,552 | 29.9% | $78,527 | 40.0% |
| Boxcar first at $55 | $160,841 | 19.1% | $175,129 | 23.2% | $78,875 | 34.8% | $69,796 | 45.6% |
| Boxcar first at $76, its price without a code | $114,389 | 37.0% | $122,053 | 41.3% | $46,852 | 56.9% | $37,126 | 68.1% |
| Lucid first at $45 | $133,153 | 10.2% | $142,089 | 13.0% | $74,038 | 22.0% | $67,719 | 32.1% |
| Lucid first at $40 | $143,347 | 6.7% | $152,507 | 9.0% | $83,477 | 16.0% | $77,542 | 25.8% |
| Lucid first at $55 | $112,715 | 18.9% | $117,979 | 23.3% | $57,829 | 34.4% | $50,697 | 46.2% |

- **Waiting is cheap.** If you buy at Lucid until the end of February (seven evaluations) and only then at Boxcar, the chance of a loss is 11.5% (2019-22: 14.1%), with a switch today 10.1% (2019-22: 12.9%), with Lucid all the way
  15.7% (2019-22: 19.6%). So two months cost 0.9 to 1.9 points and keep 74 to 89% of the gain (the four cases of the table); after four months it is 11.9% (2019-22: 15.0%). If these months show whether it
  pays, buying there today is better only for someone who is at least 92 to 96% sure of it.
- **It wins by its price.** At Lucid's $50.30 it would end with a loss in 15.6% (2019-22: 19.2%), close to Lucid's own 15.7% (2019-22: 19.6%); at $55 in 19.1% (2019-22: 23.2%), at $76, its price without a code, in 37.0% (2019-22: 41.3%).
  Lucid at $45 would do about as well as Boxcar: 10.2% (2019-22: 13.0%). So a better code for Lucid is worth as much as the switch.
- **Fewer payouts an account** hurt only at the end: four payouts 10.2% (2019-22: 13.2%), two 13.2% (2019-22: 18.2%), one 23.8% (2019-22: 32.6%).
- **An early move to a live account** closes everything there. At $10,000 of payouts in all the average falls from $187,761 to $99,277, and the chance of a loss is 11.8% (2019-22: 15.4%);
  at $2,500 it is 20.4% (2019-22: 26.3%).
- **A refused first payout is what hurts.** You would ask for it after 2.2 months and $225 of your own money (typical; 2019-22: 2.4 months, $270). If it is refused and you go back to Lucid with what is left, the
  chance of a loss is 31.7% (2019-22: 40.3%); with a quarter of the edge gone 49.1% (2019-22: 62.9%).
- **How likely may a refusal be?** By the chance of a loss Lucid is the better first purchase as soon as a refusal is likelier than 24 to 27 in 100 (the four cases of the table); by the average, 25 to 34 in 100. Lucid refuses payouts too, so what
  counts is how much likelier it is at Boxcar.
- **Buying at both in turn** is no way out: if every second purchase goes to Boxcar and it never pays, the chance of a loss is 26.1% (2019-22: 33.3%).

### A third firm later (tests A to A4)

The third firm joins your plan from month 14 with $15,000. In A its first accounts were bought without a reserve: every candidate raised the average and also the loss share, by +1.8 to +10.0 points (+3.3 to +14.6 with a quarter
of the edge gone). A2 kept the plan's own reserves: +0.2 to +1.3 and +0.8 to +2.7 points. A3 pays it only from money above $15,000: +0.1 to +0.6 and +0.5 to +1.0 points; 0.5 is allowed. A3's table (2019-22):

| Firm and account | Full edge: average | Loss share | A quarter gone: average | Loss share | With 5 payouts an account: average, full / quarter gone | Better by the rule |
|---|---|---|---|---|---|---|
| TX3 Core 150K | $297,991 (+133%) | 19.7% (+0.1) | $128,182 (+124%) | 40.6% (+0.6) | +87% / +82% | no |
| Tradeify Select 300K | $273,223 (+114%) | 19.8% (+0.2) | $111,516 (+95%) | 40.8% (+0.7) | the same | no |
| TX3 Prestige 150K | $265,124 (+108%) | 19.9% (+0.3) | $111,543 (+95%) | 40.7% (+0.6) | +65% / +56% | no |
| Lvlup Account, monthly 100K, paid soon | $259,968 (+104%) | 19.8% (+0.2) | $108,296 (+89%) | 40.6% (+0.5) | +101% / +87% | yes |
| Shark FLASH, daily limit 150K | $244,498 (+92%) | 19.9% (+0.3) | $94,663 (+65%) | 40.8% (+0.8) | +40% / +22% | no |
| Lvlup Account, one-time 100K, paid soon | $242,822 (+90%) | 20.1% (+0.5) | $93,879 (+64%) | 40.9% (+0.9) | +85% / +60% | no |
| Shark FLASH 150K | $233,343 (+83%) | 20.0% (+0.4) | $86,771 (+51%) | 41.0% (+1.0) | +29% / +8% | no |
| The Trading Pit Prime 150K | $222,772 (+74%) | 19.9% (+0.3) | $92,660 (+62%) | 40.9% (+0.8) | +38% / +24% | no |
| FunderPro Professional 150K | $221,946 (+74%) | 19.8% (+0.2) | $82,978 (+45%) | 41.0% (+0.9) | +62% / +37% | no |
| Aqua Futures Flex 50% 150K | $197,979 (+55%) | 19.8% (+0.2) | $84,645 (+48%) | 41.0% (+0.9) | +33% / +24% | no |
| Goat Funded Futures Flex 150K | $196,822 (+54%) | 19.8% (+0.2) | $85,108 (+48%) | 40.9% (+0.8) | +35% / +27% | no |

One of the 11 plans passes in 2019-22: Lvlup's monthly 100K account (+104% on average, +0.2 points; a quarter of the edge gone +89%, +0.5).
On the untouched 2022-26 it misses by a little: +90% and +0.1 points, but with a quarter of the edge gone +0.8 points. So none passes. All of them do the
same thing: they raise the average a lot (+53% to +133%) and hardly change the chance of a loss. But with a quarter of the edge gone the typical history gets worse with every one of them: $5,222 to $12,846 instead of $18,300.

A4 is A3's rule for every plan. It is weaker evidence, because both halves had been seen with the full edge before it was written. Every firm's plan with the highest average on 2022-26, against your plan as it is, full edge:

| Firm | Account it starts with | 2022-26: average | Loss share in points | 2019-22: average | Loss share in points |
|---|---|---|---|---|---|
| Tradeify | Select 300K | +121% | +0.2 | +114% | +0.2 |
| TX3 | Core 150K | +110% | +0.2 | +133% | +0.1 |
| Lvlup | Account, monthly 100K, paid soon | +90% | +0.1 | +104% | +0.2 |
| Boxcar | Payout 50%, funded intraday 150K | +67% | +0.2 | +79% | +0.1 |
| Shark | FLASH, daily limit 150K | +64% | +0.2 | +92% | +0.3 |
| The Trading Pit | Prime 150K | +62% | +0.2 | +74% | +0.3 |
| Take Profit Trader | end of day 50K | +60% | +0.2 | +61% | +0.3 |
| OneUp | 10 days 50K | +57% | +0.1 | +54% | +0.1 |
| FunderPro | Mid-Level 150K | +56% | +0.3 | +75% | +0.2 |
| Blue Guardian | Zero 100K | +56% | +0.1 | +63% | +0.2 |
| FundedNext | Flex 50K | +52% | +0.2 | +57% | +0.3 |
| Alpha Futures | Advanced 50K | +52% | +0.2 | +50% | +0.4 |
| Goat Funded Futures | GOAT Daily 50K | +50% | +0.2 | +55% | +0.2 |
| Aqua Futures | Flex 50% 150K | +50% | +0.1 | +55% | +0.2 |
| FTMO Futures | Pro 100K, paid soon | +44% | +0.1 | +39% | +0.0 |
| FuturesElite | Elite 50K | +42% | +0.1 | +48% | +0.2 |
| Funded Family One | RAW 50K | +30% | +0.1 | +27% | −0.1 |
| Funded Futures Network | STEADY 50K, paid soon | +26% | +0.0 | +29% | +0.1 |
| IQ Capital | Flex 50K | +25% | +0.1 | +30% | +0.1 |
| FundedHero | ZERO, 2 steps 50K | +25% | +0.0 | +24% | +0.1 |
| Apex | end of day 100K | +22% | +0.2 | +31% | +0.3 |
| Rev One | Flex 100K | +21% | +0.2 | +19% | +0.2 |
| TradeDay | Quick Pay end of day 50K | +20% | +0.1 | +21% | +0.1 |
| BluSky | Launch static 200K | +17% | +0.0 | +16% | +0.1 |
| Legends | Elite 50% 50K, paid soon | +17% | +0.1 | +21% | +0.3 |
| Earn2Trade | Gauntlet Mini 50K | +16% | +0.0 | +16% | −0.1 |
| MyFundedFutures | Rapid end of day, daily limit 50K | +14% | +0.1 | +12% | +0.1 |
| Top One Futures | Elite Daily 50K | +14% | +0.1 | +14% | +0.2 |
| TradersLaunch | Static 25K | +9% | +0.2 | +6% | +0.3 |
| Bulenox | Momentum, end of day 50K, paid soon | +7% | +0.1 | +13% | +0.1 |
| DayTraders | static 150K | +6% | +0.0 | +13% | +0.0 |
| Phidias | Fundamental 50K | +6% | +0.1 | +10% | +0.0 |
| Futureify | Flex 50K, paid soon | +3% | +0.2 | +10% | +0.4 |
| UProfit | Day Soft 100K | +3% | −0.1 | +5% | −0.1 |
| E8 Futures | Signature 50K | +1% | +0.2 | +6% | +0.1 |
| Elite Trader Funding | end of day 50K | −1% | −0.1 | +0% | +0.2 |
| Phoenix | Classic 50K | −7% | +0.1 | −4% | +0.1 |
| Winbance | Flex 15K | −9% | −0.1 | −8% | −0.1 |
| Papaya | Signature 150K | −11% | +0.3 | −4% | +0.2 |
| Blueberry | Ascent 100K | −15% | +0.2 | −10% | +0.3 |
| PropEd | Standard 100K | −25% | +0.3 | −19% | +0.3 |
| Savius | Static 150K | −26% | +0.3 | −25% | +0.4 |

104 of 133 plans are better than your plan as it is with the full edge in 2019-22; those were judged. 52 pass everything in 2019-22 and 19 of these, from 14 firms, in 2022-26 as well (average in
2022-26 with the full edge): OneUp (10 days: +57%); Shark (LITE: +52%); Boxcar (Flex 40%: +46%); Goat Funded Futures (Flex, daily limit: +44%); FTMO Futures (Pro, Growth: +13% to +44%); Funded Family One (RAW: +30%); Funded Futures Network (STEADY: +26%); FundedHero (ZERO, 2 steps: +25%); BluSky (Launch static, Propel static: +8% to +17%); Alpha Futures (Static: +16%); Earn2Trade (Gauntlet Mini: +16%); MyFundedFutures (Rapid end of day, daily limit, Rapid end of day, Pro: +10% to +14%); Top One Futures (Elite Daily, Elite ACCESS: +11% to +14%); Legends (Apprentice: +11%).
They add +8% to +57% on average with the full edge and +3% to +51% with a quarter of it gone, and move the chance of a loss by −0.2 to +0.5 points. The money comes from the good histories: with a
quarter of the edge gone the typical history of 2019-22 gets better with one of them only (Alpha's: $19,895 instead of $18,300). These are leads, not findings. The choice can wait until the plan gets
there, and whether a firm has paid until then says more than its place in this list.

### The firms themselves

Every number above assumes that a firm pays by its own rules. What its own pages and its customers say (read on Dec 22-23 2026):

| Firm | For it | Against it |
|---|---|---|
| FTMO Futures | A large, old forex prop firm from Prague; US clients go through a Delaware company ([who can join](https://ftmo.com/en/futures/faq/who-can-join-ftmo-futures/): not from Arkansas, Delaware, Louisiana, Montana or South Carolina); bots allowed; 90% to you | Futures only since a beta on Aug 31 2026 ([Finance Magnates](https://www.financemagnates.com/forex/prop-firm-ftmo-launches-futures-beta/)), and "still has zero payout track record" there ([Damn Prop Firms](https://damnpropfirms.com/futures-prop-firms/ftmo/), Sep 26). Its [forbidden practices](https://ftmo.com/en/futures/forbidden-trading-practices/) name "any strategy that relies on or benefits from overnight market exposure", overleveraging, account rolling and an evaluation traded in another manner than the funded account. The [monthly price](https://ftmo.com/en/futures/faq/how-does-the-payment-for-the-evaluation-work-is-it-one-time-fee-or-a-subscription/) runs on after a failed evaluation until you cancel it; touching the daily limit ends the account |
| Goat Funded Futures | $63 once, bots allowed, but only on a computer of your own: [no rented server](https://help.goatfundedfutures.com/account-security.html) | Payouts only on eight days a month, 3% of each is kept. "Disproportionate all-in bets on a single position, account rolling" may count as gambling, and a big day followed by small trades just to reach the winning days can cost the payout or the account ([its rules](https://help.goatfundedfutures.com/en/articles/14111227-what-strategies-are-prohibited)). Many reports of refused payouts ([Trustpilot](https://www.trustpilot.com/review/goatfundedfutures.com), [Damn Prop Firms](https://damnpropfirms.com/prop-firms/goat-funded-futures-review/)); a Hong Kong company |
| Funded Family One | A California company since 2024 (before: Funded Futures Family), 4.1 of 5 from 4,146 reviews ([El Trader Financiado](https://www.eltraderfinanciado.com/en/review/funded-family-one)), one price, no monthly fee on RAW | A trade that wins or loses 80% of the loss limit is "all or nothing" there. One is allowed, repeated ones across accounts are "account rolling": all accounts closed, no payout ([its rule](https://intercom.help/funded-futures-family/en/articles/17709039-all-or-nothing-trading-and-account-rolling)). Your evaluation trade there would aim at up to 100% of it. Every account is reviewed before every payout; no bots |
| FunderPro Futures | Publishes its numbers; bots allowed | $89 a month and $129 more when you pass. 3.9 of 5 from only 12 reviews; one of Aug 19 2026 says three payouts were refused for trading only one market ([Trustpilot](https://uk.trustpilot.com/review/funderprofutures.com)), and this strategy trades only the Nasdaq. A company from Malta |
| Shark Futures | $53 and a 5% fee for every size, the activation fee only after you pass | Trustpilot shows no rating "due to a breach of our guidelines" and removed fake reviews; several customers report refused $1,500 payouts from October to December ([Trustpilot](https://www.trustpilot.com/review/sharkfutures.com)). One trade may bring at most half of what a pass or a payout needs ([its rules](https://help.sharkfutures.com/en/articles/13964118-prohibited-trading-practices)). Closed after 7 days without a trade; if you are chosen for a live account, the others close and unpaid profit is lost. Bots only with its approval. From Lithuania |
| Lvlup | No report of a refused payout found | Only 13 reviews ([Trustpilot](https://uk.trustpilot.com/review/lvlupfutures.com)) and no independent payout record. [Its rules](https://lvlupfutures.com/rules) forbid "all-in trading" and an "artificial high-risk method used only to pass the Evaluation". The code covers the first month only |
| Aqua Futures | One price, no monthly fee | No bots, a hard daily limit, 3% of each payout is kept. Its [rules](https://intercom.help/aquafutures-help-center/en/articles/15863742-prohibited-trading-strategies) forbid all-or-nothing trades, account rolling and "purchasing excessive numbers of accounts"; several refused payouts in 2026 ([Trustpilot](https://uk.trustpilot.com/review/aquafutures.io?page=4)). Saint Lucia and Dubai |
| The Trading Pit | One price, a payout every 7 days, from Liechtenstein; 3.7 to 4.2 of 5 from about 900 reviews ([Trustpilot](https://ie.trustpilot.com/review/thetradingpit.com)) | More than 40% of the profit from one trade or day and small trades after it is "account rolling" there ([its rules](https://support.thetradingpit.com/en/articles/836071-futures-prime-rules)). 30 days to pass; closed after 21 days without a trade; in and out by 2:55 PM Chicago time |
| IQ Capital | One price; 4.6 to 4.7 of 5 ([Trustpilot](https://nz.trustpilot.com/review/iqcapital.io)) | "Excessive position sizing or aggressive overtrading that does not match the account size" may close the account ([its rules](https://support.iqcapital.io/en/articles/15001521-prohibited-trading-practices)). Closed after 8 days without a trade; you may be moved to a live account after $25,000. Its loss limits stand only on comparison sites. Dubai and Saint Lucia |
| TX3 Futures | Exact rules on [its help center](https://faq.tx3futures.com/help/tx3-futures/what-is-prestige); one price, no activation fee named on its plan pages | No bots. Buying many evaluations in a short time and letting some fail is "churning", and "risking a large portion of capital on a single trade" is gambling: refused payouts, bans ([1](https://faq.tx3futures.com/help/tx3-futures/account-rolling-churning), [2](https://faq.tx3futures.com/help/tx3-futures/gambling-behavior)). 3.0 of 5 from 4,312 reviews ([Trustpilot](https://nl.trustpilot.com/review/www.tx3funding.com)) |
| Boxcar | Lucid Flex's rules at a lower price (25K $45, 50K $88) and five payouts an account; a New York company that publishes all its prices and rules as data; bots, copying between your own accounts, also at other firms, and flipping are allowed; US residents are taken. 4.5 of 5 from 41 reviews, and about six customers report payouts, some within hours ([Trustpilot](https://www.trustpilot.com/review/boxcartrading.com)) | Opened on Sep 28 2026, no audited payout record ([The Industry Spread](https://theindustryspread.com/boxcar-trading-review-payout-caps-before-live-capital/), Dec 10). Five payouts are "a maximum, not a guaranteed minimum": it may move you to a live account earlier, which closes all simulated accounts, and their profit is lost ([its rules](https://boxcartrading.com/data/rules.md)). A customer writes that an earned payout was refused in December "because the company wanted to offer me a live account". Its prices changed twice in December and its live rules on Dec 23 ([its log](https://boxcartrading.com/data/v1/changes.json)). It runs on Rithmic, not on Tradovate. There is a page to trade in the browser with TradingView's charts ([platforms](https://boxcartrading.com/support/supported-platforms)); whether it takes the first hour's OCO orders is not stated |

**Rules that could be used against this way of trading.** The plan buys one evaluation after another and risks up to 60% of the loss limit on one trade. Many firms forbid that in words like "account rolling", "churning" or "all or nothing"
(the table above; Alpha Futures and The Trading Pit too). Most of these rules leave the decision to the firm, and it is usually made when you ask for a payout.
- **Lucid:** its [rule pages](https://support.lucidtrading.com/en/collections/12931279-rules-and-guidelines) name nothing of the kind. Bots, copying between your own accounts and news trades are allowed
  ([Other Trading Activities](https://support.lucidtrading.com/en/articles/11404728-other-trading-activities)). Its terms of use could not be read. 4.5 of 5 from about 9,400 reviews, 10% of them with
  one star. In the 80 reviews of Dec 9-16 that I read, 13 customers report a payout, some within minutes, and 3 write that they were banned when one was due (for "chargeback activity", for logins from several
  devices, once without a clear reason); 3 more are unclear ([Trustpilot](https://www.trustpilot.com/review/lucidtrading.com?page=2), pages 2 to 5). At Boxcar it is about 6 to 1. **So the reviews do not show that Boxcar refuses more
  often than Lucid;** they are few, though, and angry customers write more often. Keep your accounts on your own device and let nobody else log in.
- **Topstep, the plan's second firm, does:** it calls "repeatedly hitting the Maximum Loss Limit in one account and switching to another to repeat high-risk attempts" *account stacking* and also names "excessive purchases of Trading
  Combines" ([Prohibited Conduct](https://help.topstep.com/en/articles/10296582-prohibited-conduct), [strategies](https://help.topstep.com/en/articles/10305426-prohibited-trading-strategies-at-topstep)). The
  consequences go from a warning to a closed account and a refused payout. That risk is not in any of my numbers, those of the earlier rounds included.
- **Prop firms also close.** Between 80 and 100 of them may have disappeared in 2024 alone ([Finance Magnates](https://www.financemagnates.com/forex/exclusive-80-100-prop-firms-wiped-out-in-2024s-industry-collapse/), an estimate). One more
  reason not to be among the first customers of a firm that is three months old.
- **How many get that far, by the firms' own numbers:** FunderPro says 10% of its challenges are passed and Tradeify 17%, of whom 28.5% got a payout (both quoted by [TradingLookup](https://tradinglookup.com/prop-firms/us-futures/)),
  [Earn2Trade](https://www.earn2trade.com/non-us/gauntlet-mini) 9% in 2025, [UProfit](https://uprofit.com/help/uprofit-soft-payout-policy-52063548100500) 22% in one quarter of 2024. The backtest passes 24 to 41% at four of five account types. Theirs are
  all their customers with every kind of trading, but it is a reminder of what usually happens.

### Where a rule or a price can be read in two ways

Money made per $1 of fees, 2022-26. The main table always takes the reading that is worse for you, or the price a new customer pays now.

| Account | As in the table | At the list price | Other readings of what is unclear |
|---|---|---|---|
| FTMO Futures Pro 50K | $92.23 | $74.87 | without the overnight trade: $97.95; and the older 5 days: $93.14; older rules: 5 days, no best-day rule: $26.66; the code covers every month: $93.84 |
| Goat Funded Futures Flex, daily limit 50K | $57.05 | $22.15 | none |
| Funded Family One RAW 50K | $47.87 | $38.09 | floor stays after a payout: $68.81 |
| FunderPro Mid-Level 50K | $45.02 | no code used | 50% of all profit: $11.99 |
| Shark LITE 100K | $38.38 | no code used | activation of another table: $44.55; without the lucky-shot rule: $69.61 |
| Lvlup Account, monthly 150K | $36.32 | $25.45 | the code covers every month: $36.44 |
| Aqua Futures Flex 40% 50K | $28.62 | $19.76 | soft daily limit: $27.55 |
| The Trading Pit Prime 150K | $24.59 | no code used | higher caps: $7.57; no time limit: $25.15; flat around big news: $24.25; activation $129: $21.60 |
| IQ Capital Core 50K | $21.69 | no code used | no payout limit: $25.22; no best-day rule: $17.51 |
| TX3 Prestige 150K | $21.37 | $10.18 | 5 days of $150: $19.66; activation $149: $18.62 |
| Apex end of day 50K | $10.79 | $1.04 | none |
| Futureify Flex 50K | $10.02 | $6.16 | floor stops at the start: $21.38 |
| UProfit Day Soft 50K | $8.98 | $5.03 | the code covers every month: $9.04 |
| Boxcar Flex 40% 50K | $7.55 | $4.93 | 4 payouts, as in the plan at Lucid: $6.40 |

FTMO's rule against "overnight market exposure" would cost nothing in the backtest: without the overnight trade its account makes $97.95 per $1, with it $92.23.

### What was left out

- **Plans without an evaluation** (instant funding: Lucid Direct, Alpha Direct, Tradeify Lightning, Goat Instant, TX3 Instant, BoxcarFunded and others). They cost hundreds of dollars an account (Boxcar's 25K $230, Alpha's $349: five to seven
  Lucid evaluations), so $1,000 buys too few tries.
- **Plans whose rules or prices could not be read in full:** Funded Family One Prime and Premier+ 25K/150K, Goat Access, Aqua Daily and Flex without a daily limit, Top One Elite ACCESS Static and Intraday, E8 Zero Starter and 150K, DayTraders Spark and 300K,
  MyFundedFutures Pro One Day, Earn2Trade Trader Career Path and Gauntlet Mini 100-200K, TradersLaunch Static 100K and Legacy NYC, Elite Trader Funding Fast Track and Diamond Hands, Funded Futures Network 250K and Express, IQ Capital Core with a
  limit per position, Savius 50K/100K, Winbance beyond 15K.
- **Firms whose rules could not be read in full, or that sold no futures evaluation:** The5ers, Hola Prime, Swiss Firmup, Purdia, Legacy Funded Futures, Nextproptrader, Leeloo, PropShopTrader, BrightFunded, Vest, FundingTicks, FTUK, TickTick.
- **Not in any number:** whether a firm pays, taxes at another firm, a change of its rules, and what happens after you are moved to a live account (the account ends there in the test).

### What went wrong on the way

Rules and prices came from comparison sites first, and some were out of date or incomplete. Before believing a result I read the firms' own pages and tested the test itself. Five times that changed something:
- **BluSky** looked better than Lucid as the first purchase until its own help pages showed other prices, payout steps and an account review at $10,000 of profit. With them it makes a third less.
- **21 of the 42 other firms** had at least one wrong rule or price in my code. All were corrected.
- **Shark, Funded Family One, IQ Capital and TX3** had rules in their help articles that I had missed. Shark's rule against a "lucky shot" (one trade may bring at most half of what a pass or a payout needs) took it from the best plan as a third firm down to
  the middle, and TX3 turned out to have a second plan.
- **Boxcar's prices** were not on the pages I had read, so Lucid's stood in the code. Its own data file has them: its Flex costs less than Lucid's, and it sells more plans than I had.
- **The test itself was unfair to the other firms.** An exact copy of Lucid Flex, entered as if it were another firm, must tie with Lucid. It lost: 4.6% less on average and 3.6 points more losses. The other
  firms' first accounts kept their whole loss limit in the account (best for one account), while Lucid's are paid as soon as the rules allow (best when $1,000 has to last). Now every plan runs both ways, and the copy ties
  (−1.0%, −0.2 points). That is how Boxcar's lead came out.

After every correction all tests were run again from the start with the same rule for judging. All of it stands in `PREREG_R65.md`, with what had been seen before each correction.

### Checks

- **Against the old code:** with neutral settings the new account code gives exactly what the code of the earlier rounds gives, on 84,000 accounts of 14 types and on 400 whole 36-month histories.
- **A second version in plain Python,** written from the rules and not from the fast code, was run against it: 21,804 accounts with 21,067 payouts (all 472 account types, all other readings, and once more with the worst price of a bar first),
  1,596 histories of 36 months in 399 setups with 231,420 figures, 864 histories with a refused first payout (526 refusals) and 608 with a switch to another firm later on. Nothing differs anywhere.
- **Boxcar's numbers:** 1,484 numbers of its 36 account types agree with the firm's own data file, and its 36 types went through the plain version once more with ten times the histories (8,640 accounts, 6,637 payouts, 0 differ).
- **The other firms' numbers did not move** when Boxcar's were corrected: 2,616 rows of the one-account table are the same to the last digit.

### Sources for the rules and prices (read Dec 19-23 2026)

- **FTMO:** [objectives](https://ftmo.com/en/futures/trading-objectives-and-rules/), [comparison](https://ftmo.com/en/futures/comparison-table/), [withdrawals](https://ftmo.com/en/futures/faq/how-do-i-withdraw-my-payout-from-a-sim-funded-account/),
  [live accounts](https://ftmo.com/en/futures/faq/how-does-the-transfer-to-a-live-funded-account-work/), [codes](https://dealpropfirm.com/ftmo-futures/pricing)
- **Goat:** [plans](https://help.goatfundedfutures.com/plans.html), [Flex](https://help.goatfundedfutures.com/en/articles/14888545-flex-challenge-specifications-rules-and-payouts),
  [end of day](https://help.goatfundedfutures.com/en/articles/14095302-eod-challenge-specifications-rules-and-payouts), [payouts](https://help.goatfundedfutures.com/payouts.html), [refused countries](https://help.goatfundedfutures.com/get-started.html)
- **Funded Family One:** [plans](https://fundedfamilyone.com/plans/), [RAW](https://intercom.help/funded-futures-family/en/articles/19011284-raw-evaluation), [funded](https://intercom.help/funded-futures-family/en/articles/19011345-raw-funded-account),
  [payouts](https://intercom.help/funded-futures-family/en/articles/19011363-raw-payout-requirements), [drawdown](https://intercom.help/funded-futures-family/en/articles/19013113-raw-drawdown),
  [Prime](https://intercom.help/funded-futures-family/en/articles/15715050-prime-payout-requirements), [Premier+](https://intercom.help/funded-futures-family/en/articles/15811464-premier-payout-requirements),
  [Velocity](https://intercom.help/funded-futures-family/en/articles/15878902-velocity-payout-requirements), [terms](https://fundedfamilyone.com/terms-and-conditions/)
- **FunderPro:** [Mid-Level](https://support.funderprofutures.com/en/articles/709492-everything-you-need-to-know-about-the-mid-level-challenge), [rewards](https://support.funderprofutures.com/en/articles/709498-funderpro-futures-reward-rules-and-requirements),
  [trading rules](https://support.funderprofutures.com/en/articles/709496-funderpro-futures-trading-rules-at-a-glance)
- **Shark:** [LITE](https://help.sharkfutures.com/en/articles/17326690-lite-account), [FLASH](https://help.sharkfutures.com/en/articles/17326683-flash-account), [PACE](https://help.sharkfutures.com/en/articles/17326674-pace-account)
- **Lvlup:** [evaluation](https://lvlupfutures.com/evaluation), [rules](https://lvlupfutures.com/rules). **Aqua:** [Flex](https://intercom.help/aquafutures-help-center/en/articles/18597529-flex-daily-loss),
  [payouts](https://intercom.help/aquafutures-help-center/en/articles/16941660-payout-policy). **The Trading Pit:** [rules](https://support.thetradingpit.com/en/articles/836071-futures-prime-rules),
  [rewards](https://support.thetradingpit.com/en/articles/836079-futures-prime-rewards)
- **IQ Capital:** [Core](https://support.iqcapital.io/en/articles/15005697-performance-reward-core-core-dll), [Rapid](https://support.iqcapital.io/en/articles/16987970-performance-rewards-rapid-futures),
  [drawdown](https://support.iqcapital.io/en/articles/15001850-max-drawdown-end-of-day), [inactivity](https://support.iqcapital.io/en/articles/17722897-account-durations-and-inactivity), [QTPPro](https://qtppro.com/tools/prop-firm-finder/iqcapital)
- **TX3:** [Core](https://www.tx3futures.com/en/tx3-core), [Prestige](https://www.tx3futures.com/en/tx3-prestige), [Prestige payouts](https://faq.tx3futures.com/help/tx3-futures/prestige-payouts),
  [Core payouts](https://faq.tx3futures.com/help/tx3-futures/core-payouts), [hours](https://faq.tx3futures.com/help/tx3-futures/trading-hours-and-permitted-trading-times)
- **Topstep:** [payouts](https://help.topstep.com/en/articles/8284233-topstep-payout-policy), [prices](https://help.topstep.com/en/articles/14289835-topstep-pricing-and-payment-questions). **Tradeify:** [plans](https://tradeify.co/select-plan),
  [payouts](https://thepropfirmguide.com/tradeify-payouts/), [Growth Gauntlet](https://pipback.com/news/tradeify-new-growth-gauntlet-replaces-growth)
- **Apex:** [QTPPro](https://qtppro.com/tools/prop-firm-finder/apex), [CrossTrade](https://crosstrade.io/prop-firms/apex-trader-funding), [PipBack](https://pipback.com/firms/apex-trader-funding).
  **UProfit:** [payouts](https://uprofit.com/help/uprofit-soft-payout-policy-52063548100500), [countries](https://uprofit.com/help/-restricted-countries-41564123018772). **Futureify:** [accounts](https://futureify.com/faqs/general-rules/account-parameters-overview/),
  [payouts](https://futureify.com/faqs/flex-plan/flex-plan-payout-policy/)
- **Blue Guardian:** [Elite](https://blueguardian.com/faq/articles/18426760-elite-account-rules), [Reserve](https://blueguardian.com/faq/articles/18426756-reserve-account-rules), [Zero](https://blueguardian.com/faq/articles/18446026-zero-account-rules).
  **MyFundedFutures:** [Builder](https://myfundedfutures.com/plans/builder), [payouts](https://help.myfundedfutures.com/en/articles/13745661-payout-policy-overview-best-and-fastest-prop-firm-payouts). **Phidias:** [rules](https://phidiaspropfirm.com/rules),
  [accounts](https://phidiaspropfirm.com/accounts)
- **Alpha Futures:** [payouts](https://help.alpha-futures.com/en/articles/9492051-payout-policy), [2026 rules](https://alpha-futures.com/posts/alpha-futures-payout-rules-2026), [Static](https://alpha-futures.com/posts/ops-003-static-plan-2026).
  **OneUp:** [evaluation](https://help.oneuptrader.com/article/387-what-are-the-rules-of-the-evaluation), [funded](https://help.oneuptrader.com/article/372-funded-trader-rules). **Funded Futures Network:** [plans](https://fundedfuturesnetwork.com/),
  [questions](https://fundedfuturesnetwork.com/faq)
- **FundedNext:** [Flex](https://helpfutures.fundednext.com/en/articles/18732222-fundednext-futures-flex), [Rapid Pro](https://helpfutures.fundednext.com/en/articles/18568699-fundednext-futures-rapid-pro),
  [Rapid Daily](https://helpfutures.fundednext.com/en/articles/18568768-fundednext-futures-rapid-daily). **TradeDay:** [plans](https://tradeday.com),
  [Quick Pay](https://tradeday.freshdesk.com/support/solutions/articles/103000353468-quick-pay-funded-sim-path-to-live-trading). **FuturesElite:** [rules](https://faq.futureselite.com/en/articles/17584185-elite-rules-at-a-glance),
  [payouts](https://faq.futureselite.com/en/articles/17584271-elite-payouts)
- **Legends:** [BestProps](https://bestprops.com/prop-firms/legends-trading/), [QTPPro](https://qtppro.com/tools/prop-firm-finder/legends). **Bulenox:** [prices](https://bulenox.com/accounts-pricing), [help](https://bulenox.com/help-center/master).
  **DayTraders:** [intraday](https://daytraders.com/help/articles/17684700-trail-payouts), [end of day](https://daytraders.com/help/articles/17684739-eod-payouts), [all accounts](https://daytraders.com/help/articles/18688099-payout-rules-for-all-accounts)
- **E8:** [Signature](https://helpfutures.e8markets.com/en/articles/11755943-e8-signature), [payouts](https://helpfutures.e8markets.com/en/articles/15272556-everything-about-payouts-when-how-how-fast). **Top One:** [plans](https://www.toponefutures.com/),
  [ACCESS](https://help.toponefutures.com/en/articles/14595161-elite-access-payout-requirements). **BluSky:** [Launch](https://help.blusky.pro/en/articles/16300846-launch-plans-phases-rules-and-costs),
  [payouts](https://help.blusky.pro/en/articles/12292284-sim-funded-payout-rewards), [review](https://help.blusky.pro/en/articles/17286518-called-up-to-live-go-live-or-take-the-buyout)
- **Take Profit Trader:** [plans](https://takeprofittrader.com/), [codes](https://takeprofittradercouponcode.com/). **Earn2Trade:** [Gauntlet Mini](https://www.earn2trade.com/non-us/gauntlet-mini),
  [withdrawals](https://help.earn2trade.com/en/articles/5452472-what-is-the-withdrawal-policy-for-the-trader-career-path-gauntlet-mini). **Rev One:** [rules](https://revonetrading.com/rules). **FundedHero:** [plans](https://fundedherofutures.com/).
  **TradersLaunch:** [prices](https://traderslaunch.com/pricing), [rules](https://traderslaunch.com/futures/rules), [payouts](https://traderslaunch.com/payout-rules)
- **Phoenix:** [Classic](https://phoenixtraderfunding.com/classic-accounts). **Elite Trader Funding:** [payouts](https://elitetraderfunding.app/help/how-do-payouts-work), [end of day](https://elitetraderfunding.app/help/how-the-end-of-day-plan-works).
  **Papaya:** [futures](https://papayafunding.com/futures). **Blueberry:** [Ascent](https://help.blueberryfutures.com/en/articles/12916577-ascent-account-specs-rules-targets). **PropEd:** [plans](https://propedcapital.com/plans),
  [payouts](https://propedcapital.com/faq/payouts-profit-splits). **Savius:** [rules](https://docs.savius.com/faq/what-are-the-rules-of-the-savius-evaluation), [payouts](https://docs.savius.com/faq/how-do-payouts-work-on-the-savius-evaluation).
  **Winbance:** [plans](https://www.winbance.com/). **Boxcar:** [all prices and rules as data](https://boxcartrading.com/data), [as text](https://boxcartrading.com/data/rules.md)
- **On Boxcar's payout record:** [Trustpilot](https://www.trustpilot.com/review/boxcartrading.com), [The Industry Spread](https://theindustryspread.com/boxcar-trading-review-payout-caps-before-live-capital/),
  [SelectPropFirms](https://selectpropfirms.com/boxcar-trading-first-look/), [FirmScopes](https://firmscopes.com/firms/boxcar-trading), [Compare Futures Prop](https://comparefuturesprop.com/firms/boxcar-trading)
- **Comparison tables used to find the firms:** [TradingLookup](https://tradinglookup.com/prop-firms/us-futures/), [QTPPro](https://qtppro.com/tools/prop-firm-finder), [TheGodFunded](https://thegodfunded.com/en/firms/). Dates of the US jobs report:
  [Bureau of Labor Statistics](https://www.bls.gov/bls/news-release/empsit.htm)

## Round 64, for information: what makes more, and what costs the most (Dec 23 2026; `r64_levers.py` → `results_mnq_dec2/results_r64/`)

You asked what I recommend for making more money. This takes the plan as it is (round 63: one Lucid 25K every 7 trading days, $1,000 of your own
money at most, payouts first, Topstep's call-up on) and changes one thing at a time, on the same 2,000 histories of 36 months, so that a difference
comes from the change and not from luck. After 30% tax, your own money subtracted. Nothing is judged here, and nothing in the plan changes.

| Change, one at a time | Full edge: average | Typical | Loss | A quarter gone: average | Typical | Loss |
|---|---|---|---|---|---|---|
| **The plan as it is** | **$121,199** | **$119,737** | **17.8%** | **$60,206** | **$30,920** | **35.9%** |
| You miss 5% of the trades | $112,468 (−7%) | $110,338 | 18.9% | $53,894 (−10%) | $17,410 | 37.9% |
| You miss 10% of the trades | $104,811 (−14%) | $100,441 | 20.4% | $51,456 (−15%) | $14,913 | 39.1% |
| You miss 20% of the trades | $87,281 (−28%) | $77,790 | 25.1% | $42,967 (−29%) | $5,381 | 42.6% |
| You miss 30% of the trades | $71,605 (−41%) | $57,996 | 27.7% | $34,968 (−42%) | $3,374 | 46.4% |
| You miss 50% of the trades | $41,903 (−65%) | $14,668 | 37.7% | $20,490 (−66%) | −$870 | 54.4% |
| Never there at 3:10 PM | $113,216 (−7%) | $113,017 | 17.4% | $61,358 (+2%) | $39,400 | 33.1% |
| Never there at 6:35 AM | $12,459 (−90%) | −$151 | 50.9% | $5,950 (−90%) | −$878 | 64.3% |
| Never there at 7:30-10 AM | $52,321 (−57%) | $33,489 | 31.6% | $22,750 (−62%) | −$861 | 51.9% |
| Never there at all in the morning | $1,151 (−99%) | −$392 | 70.5% | $437 (−99%) | −$573 | 79.3% |
| You miss 10% of the trades, made up | $106,962 (−12%) | $104,183 | 20.2% | $52,046 (−14%) | $16,057 | 39.0% |
| You miss 20% of the trades, made up | $92,912 (−23%) | $88,914 | 23.2% | $45,943 (−24%) | $8,377 | 41.2% |
| You miss 30% of the trades, made up | $76,726 (−37%) | $62,081 | 26.2% | $38,421 (−36%) | $4,121 | 45.3% |
| Never there at 3:10 PM, made up | $125,707 (+4%) | $126,011 | 15.0% | $64,257 (+7%) | $42,995 | 32.0% |
| Never there at 6:35 AM, made up | $12,672 (−90%) | −$868 | 56.1% | $6,139 (−90%) | −$882 | 67.5% |
| Every 6:35 AM trade 5 minutes late | $75,913 (−37%) | $63,184 | 28.2% | $30,804 (−49%) | −$867 | 52.1% |
| Every 6:35 AM trade 10 minutes late | $81,047 (−33%) | $66,327 | 30.1% | $31,933 (−47%) | −$869 | 54.2% |
| Every 6:35 AM trade 15 minutes late | $76,055 (−37%) | $57,049 | 32.5% | $29,713 (−51%) | −$868 | 53.1% |
| Every 6:35 AM trade 30 minutes late | $26,738 (−78%) | −$871 | 55.9% | $7,523 (−88%) | −$890 | 77.6% |
| Every 6:35 AM trade 60 minutes late | $7,512 (−94%) | −$889 | 77.2% | $697 (−99%) | −$900 | 93.2% |
| An evaluation costs $71.86 | $98,861 (−18%) | $89,934 | 34.9% | $41,738 (−31%) | −$859 | 58.5% |
| An evaluation costs $40.24 | $131,539 (+9%) | $129,050 | 9.6% | $68,741 (+14%) | $52,582 | 23.3% |
| An evaluation costs $35.21 | $136,200 (+12%) | $132,495 | 5.5% | $73,490 (+22%) | $60,359 | 16.0% |
| An evaluation costs $30.18 | $140,017 (+16%) | $136,196 | 3.2% | $77,822 (+29%) | $66,196 | 10.3% |
| An evaluation costs $25.15 | $142,736 (+18%) | $137,491 | 1.2% | $81,612 (+36%) | $70,248 | 5.1% |
| $1,500 of your own money at most | $130,090 (+7%) | $127,750 | 9.0% | $67,108 (+11%) | $48,764 | 23.6% |
| $2,000 of your own money at most | $133,090 (+10%) | $129,187 | 4.5% | $70,199 (+17%) | $55,657 | 16.9% |
| $3,000 of your own money at most | $134,245 (+11%) | $129,789 | 2.5% | $72,228 (+20%) | $58,069 | 10.7% |
| Topstep's daily limit from the 50K step on | $153,887 (+27%) | $149,047 | 17.6% | $73,133 (+21%) | $27,722 | 36.4% |
| 25% of a payout for tax instead of 30% | $139,196 (+15%) | $141,252 | 16.1% | $71,376 (+19%) | $46,706 | 33.4% |
| A third firm with Lucid's rules from month 14 on, with $15,000 | $172,706 (+42%) | $164,804 | 19.2% | $80,105 (+33%) | $19,449 | 38.6% |
| The daily limit, and you miss 10% of the trades | $130,796 (+8%) | $124,735 | 21.1% | $62,833 (+4%) | $10,660 | 39.1% |
| The daily limit and a third firm | $203,134 (+68%) | $199,028 | 19.2% | $92,359 (+53%) | $16,116 | 40.0% |
| The daily limit and $2,000 of your own money | $168,868 (+39%) | $161,997 | 4.5% | $85,163 (+41%) | $60,058 | 17.1% |
| The evaluation fees come off your taxable income | $142,625 (+18%) | $146,615 | 10.8% | $76,824 (+28%) | $53,889 | 20.4% |

In brackets: against the plan. Loss: the share of histories that end with less than was put in. The changes carry a sampling error of 1 to 3
points, and all of them rest on the same seven years of prices.

- **Missed trades cost the most.** There are three times a day (Pacific): 3:10 PM the overnight trade, 6:35 AM the drive, 7:30-10:00 AM the first
  hour's orders. Miss one trade in ten at random and the average 3 years lose 14%; one in five, 28%. Without the first hour's orders it
  is 57%, and whoever is never there in the morning keeps next to nothing (−$392 in the typical history). The 3:10 PM trade
  matters least (−7% with the full edge, +2% with a quarter gone).
- **Why so much?** The drive wins 28% of the time, and the best tenth of the drives makes more than twice all the money the drive makes: the other
  nine tenths lose. Nobody knows in the morning which one it is.
- **A missed trade doesn't use up the day.** An evaluation that missed its overnight trade can take the next morning's drive, and a funded account can
  use the risk of the missed trade for the next one ("made up" in the table). That wins back 1 to 6 points. The indicator can't know that you missed it.
- **The 3:10 PM trade stays, but it is the one to miss when you can't make all three.** Over all years it costs little to leave it out, but the halves of the data
  disagree (below).
- **A bot** costs about $65 to $95 a month. One missed trade in twenty costs $8,730 in the average 3 years ($6,312 with a quarter of the
  edge gone), so a bot pays for itself if it saves you about one trade in 38.
- **Keep every receipt.** If the evaluation fees come off your taxable income, the average rises by 18% (28% with a quarter gone). The plan
  puts 30% of every payout aside and deducts nothing. Whether you can deduct them is a question for a tax professional, at the first payout.
- **Topstep's daily loss limit from its 50K step on** (about month 9): +27% on average, +21% with a quarter gone, though the typical history
  is a little lower there ($27,722 against $30,920).
- **A third firm** (here an invented one with Lucid's accounts and rules, from month 14 on and with $15,000 in the business): +42% on average with the
  full edge, but with a quarter gone the typical history falls from $30,920 to $19,449. Tradeify's own terms make less (round 60).
- **A cheaper evaluation** is worth more than it looks, because $1,000 then buys more tries: at $40.24 instead of $50.30 9.6% of the histories end with
  a loss instead of 17.8%, at $35.21 5.5%. On Dec 23 $50.30 (daily limit on, no code) was the lowest price found
  ([ThePropFirmGuide](https://thepropfirmguide.com/lucid-trading/)); with the public codes it was $51.80 to $54.20
  ([SpicyFutures](https://spicyfutures.com/lucidflex-promo-code/), [PropFirmTrader](https://propfirmtrader.com/offers/lucid-trading),
  [DealPropFirm](https://dealpropfirm.com/december-deals), which also says that Lucid has no Christmas sale). Buying ahead in a sale has a limit: Lucid deletes an account
  that hasn't made or lost at least $1 in a trade for 30 days ([Lucid](https://support.lucidtrading.com/en/articles/11404632-inactivity-policy)).
- **More of your own money** makes a loss less likely, not smaller: with $2,000 4.5% of the histories end with one instead of 17.8% (a quarter gone: 16.9%
  instead of 35.9%), but then up to $1,960 is gone instead of $955.

**Does it hold in each half of the data?** Mostly. Only the 3:10 PM trade changes sides, and how much 5 minutes cost is uncertain (2,000 histories a half;
trades missed at random on the real starts are the average of 20 draws):

| Against the plan's average, full edge | Months from Dec 2019 to Nov 2022 | Months from Dec 2022 to Nov 2026 | The 205 real starts |
|---|---|---|---|
| You miss 10% of the trades | −17% | −15% | −22% |
| Never there at 7:30-10 AM | −59% | −54% | −66% |
| Never there at 3:10 PM | −34% | +11% | +3% |
| The same, made up | −25% | +29% | −18% |
| Every 6:35 AM trade 5 minutes late | −65% | −13% | −40% |
| 30 minutes late | −70% | −84% | −98% |
| Topstep's daily limit from the 50K step on | +30% | +22% | +28% |

With a quarter of the edge gone the two halves say the same. The real starts are too few to say anything there (they even make more when trades are missed).

**How late can you be?** (`r64_late.py`, 1-minute Nasdaq futures, Dec 2019 to Nov 2026; one MNQ at today's range of 536 points after costs, average a trade, for the
7:30 AM orders average a day; the stop and the target are always measured from the price you get):

| Late by | 3:10 PM, funded | 3:10 PM, evaluation | 6:35 AM, funded | 6:35 AM, evaluation | 7:30 AM orders: what already fired is skipped | what already fired is taken at the market price |
|---|---|---|---|---|---|---|
| On time | $30 | $27 | $61 | $32 | $31 | $31 |
| 1 minute | $26 | $29 | $52 | $28 | $21 | $32 |
| 5 minutes | $25 | $20 | $47 | $23 | $16 | $30 |
| 15 minutes | $35 | $18 | $51 | $26 | $10 | $20 |
| 30 minutes | $29 | $17 | $14 | $20 | $8 | $16 |
| 60 minutes | $23 | $16 | $1 | $22 | $2 | $17 |

- **3:10 PM:** up to an hour late hardly matters (no difference in the table is beyond chance).
- **6:35 AM:** 1 to 15 minutes late costs the funded drive roughly a fifth, give or take as much; half an hour late leaves $14 of $61, an hour late nothing (both
  beyond chance). The evaluation's bracket still makes $20 of $32 half an hour late. In the plan a fifth less a trade becomes a third less money, because
  it grows on itself.
- **7:30 AM:** 18% of these trades fire in the first minute and 35% in the first five, and they are at least as good as the rest. Orders that go in at 7:35 make half as
  much. So have them ready at 7:29 and send them at 7:30 (on the days your panel shows them). If a level has already gone, a market order in that direction keeps nearly all of it. The
  same in 2011-18, years that were never used for a setting: $16 a day at 5 minutes late, $22 with the market order, $24 on time.
- **Don't wait for the old price.** A limit order at the price of 6:35 fills in 86% of the cases but misses the best days: $25 a trade at 5 minutes late, against
  $47 at the market price.
- **So, when you are late:** up to 15 minutes in the morning, up to an hour at 3:10 PM, take it at the market price with the stop and the target measured from your own
  fill. After half an hour in the morning, skip it. On Dec 17 I said to skip an entry that is minutes late; that was wrong.

**Checks:** 10 histories of each of the 34 ways at three sizes of the edge against a second version of the plan in plain Python, on the untouched data (150,960 figures,
the day a second and a third firm join included): 0 differ. The plan as it is and Topstep's daily limit give round 63's published figures again. The late morning
trades were run again on the plan's own 5-minute MNQ bars, the 7:30 AM orders with separate code: 5 minutes late $42 instead of $58 at 6:35 AM, and $14 instead of $29 a day
at 7:30 AM, $28 with the market order.

## Round 63: the best way to use your $1,000 (Dec 22 2026; `PREREG_R63.md`, `r63_thousand.py`, `r63_check.py` → `results_mnq_dec2/results_r63/`)

You said $1,000 is what you can lose completely. That is 19 Lucid 25K evaluations at $50.30 ($955.70), counted from Dec 22. 64 ways to use
them were tested, all from where you are now: a purchase every 1 to 21 trading days; at most 1, 2, 3 or 5 Lucid accounts open until the
first payout; and after it either your own money first (until the business has $2,000) or payouts first. With a limit this small the middle
history says too little, so the rule, fixed before any run, compares the average over all histories, failures included, and the share that ends
with a loss. A plan had to be at least as good as today's on both and clearly better on one (3% more, or 2 points fewer losses) in all four settings:
the full edge and a quarter of it gone, each with and without Topstep's call-up.

**None of the other 63 ways passes, so the pace stays: one Lucid 25K every 7 trading days, at most 5 Lucid accounts open until the first
payout.** The closest miss was to let payouts pay first after that, at the same pace. You chose it on Dec 22, so it is the plan:

1. **Until the first payout nothing changes.** Your own money buys the evaluations.
2. **From the first payout on payouts pay first.** 30% of each goes aside for tax. The rest buys the next evaluation, still one every 7 trading
   days, whenever it is $90 or more. Your own money only steps in when it is less.
3. **Never more than $1,000 of your own money in all:** 19 evaluations.

What $1,000 does that way (2,000 histories of 36 months from all sessions, call-ups on, after tax, your own money subtracted; the last column is
the plan until Dec 22, your own money first until the business has $2,000):

| The edge | Average | Typical | 1 in 10 below | 1 in 10 above | Never a payout | Ends with a loss | The same, your own money first |
|---|---|---|---|---|---|---|---|
| As in 2019-26 | $121,199 | $119,737 | −$894 | $245,758 | 5.0% | 17.8% | 21.8% |
| A quarter gone | $60,206 | $30,920 | −$916 | $169,433 | 9.7% | 35.9% | 40.5% |
| Half gone | $22,708 | −$876 | −$956 | $93,698 | 14.0% | 60.8% | 64.7% |
| None left | $655 | −$898 | −$956 | −$867 | 27.9% | 92.8% | 93.8% |

- **Why it wasn't chosen by the rule, and why it is still the better order for you.** It ended with a loss 3 to 4 points less often in all four
  settings, but in one of them its average was 1.6% lower, so it failed the rule. On the later years (2022-26) it was better in all four (1.0%
  to 2.8% more on average, about 4 points fewer losses), and on the 205 real starts 16.6% instead of 22.4% ended with a loss, with 5.8% more on
  average. I looked at those years after the test, so this is strong information, not proof.
- **It leaves your own money alone.** In the middle history it used $402 of your own money instead of $905. After the first payout it needed more
  of it in 33% of the histories, the old way in 97%.
- **The pace was judged once more with payouts first as the plan to beat:** none of the other 63 ways is better in all four settings. The closest
  (every 3 with 1 account open, every 5 with 1 or 2 open, all payouts first) are better in two.
- **Faster loses more often, slower makes less.** With the full edge, every 3 instead of every 7 ends with a loss in 29.5% instead of
  17.8%, and the typical 3 years are $118,271. Every 14 ends with one in 13.5%, but makes $103,938.
- **The $1,000 is a bet on the edge.** With half of it gone the typical result is a lost $876, with none left 93% lose. No way of buying
  changes that.
- **The dates.** Bought on Dec 22, the next ones are due on Jan 4, Jan 13, Jan 22 and Feb 2 (half days count). Without any payout the 19th
  and last is bought about June 21 2027.

**When each step comes with your $1,000** (every 7 trading days, payouts first: the share of histories that get there within 36 months, and the middle
month of those that do):

| Step | It starts when | Full edge | A quarter gone | Half gone |
|---|---|---|---|---|
| The first payout: from here on payouts pay first | a funded account has 5 days of $100 or more | 95%, month 1.3 | 90%, month 1.5 | 86%, month 1.8 |
| Topstep 25K static ($75) | 5 Lucid accounts are open and the business can pay | 93%, month 4.9 | 86%, month 5.9 | 79%, month 7.2 |
| Lucid 50K | 5 Topstep accounts are open, $3,000 spare | 84%, month 8.1 | 70%, month 9.1 | 52%, month 9.9 |
| Topstep 50K | 5 Lucid accounts are open at 50K, $3,000 spare | 84%, month 9.3 | 69%, month 10.6 | 50%, month 11.6 |
| Lucid 150K | 5 Topstep accounts are open at 50K, $5,400 spare | 83%, month 12.2 | 67%, month 13.6 | 45%, month 14.0 |
| Topstep 150K, and the ORB leg on | 5 Lucid accounts are open at 150K, $5,400 spare | 83%, month 13.7 | 66%, month 15.0 | 44%, month 15.5 |
| *Made a month, after tax: year 1 / 2 / 3* | | $434 / $3,174 / $4,553 | $132 / $333 / $361 | −$18 / $0 / $0 |

- The first year is slow even when it works: after 6 months 24% of the full-edge histories are below what was put in, after 12 months 23%.
- The big accounts come 0.2 to 1 month later than with your own money first, because less money goes in, but 2 to 4 more histories in 100 get there.
- With Topstep's daily limit from the 50K step on, a typical 3 years make $149,047 instead of $119,737, and the last two steps come a little
  sooner. With a quarter of the edge gone the average rises too ($73,133 against $60,206), but the middle history falls ($27,722 against $30,920).

**Ten years with your $1,000** (every 7 trading days, payouts first, call-ups on, 30% tax, nothing ever spent; typical, and in brackets how many
histories reach $1 million; for information, looked at after the test):

| What you do with the money that leaves the business | Full edge | A quarter gone | Half gone | None left |
|---|---|---|---|---|
| Keep it as cash | $644,679 (3%) | $332,424 (0%) | −$880 (0%) | −$900 (0%) |
| Index fund, 7% a year on average | $764,284 (30%) | $379,970 (4%) | −$879 (0%) | −$900 (0%) |
| **Half index fund, half own futures account** | **$2,366,572 (79%)** | **$630,090 (38%)** | **−$879 (3%)** | **−$900 (0%)** |
| All in the own account, 1 MNQ a leg per $20,000 | $8,804,242 (82%) | $1,040,425 (53%) | −$880 (10%) | −$901 (0%) |
| The same per $10,000 | $24,581,348 (82%) | $2,493,115 (61%) | −$881 (18%) | −$901 (0%) |

- Half and half reaches $1 million in 79% of the full-edge histories and in 38% with a quarter of the edge gone. Most of the others run out of your
  money early. Round 60 below says 96% and 55%: that is a pocket that can always pay again, buying every 3 sessions.
- With your own money first it was 76% and 36%.
- The warning of round 60 holds here too: don't read the millions as a forecast.

**What your $1,000 should buy first, tried again with payouts first** (round 62's twenty orders, the money spent about as fast as one Lucid 25K every 7
trading days; for information): none of the 19 others passes round 62's rule. Starting with a bigger account or at Topstep ended with a loss in 29.4% to
65.0% of the histories, the Lucid 25K in 17.6%. The closest is the same as in round 62: Topstep's 50K with the daily limit right after the first payout
makes $179,995 instead of $149,047 in the typical history, but ends with a loss in 20.2% instead of 17.6% (a quarter of the edge gone: 41.1%
instead of 36.4%). It is worth another look when the first payout is there.

**The flaw this round found.** In rounds 60 and 62 the simulated business bought nothing once your own money was used up, until it had $2,000 or the
first nine months were over, even with a payout in hand. Nobody would do that, and it made small limits look worse than they are. With $1,000 at every 7 a typical
3 years were $114,855 with 23.9% losses; repaired they are $119,977 with 21.8%. Tables without a limit aren't touched. Rounds 60 and 62 below carry
the repaired figures.

**Checks:** a second version of the business in plain Python against the simulator, on 12 histories of every plan in both parts and three
settings (714,816 figures, the limit reached in 2,941 histories): 0 differ. With the repair switched off round 60's saved table of risks comes out
byte for byte, and in the rerun table of limits every row without a limit is unchanged. This round's table and the table of limits agree on
the 20 plans they share. The ten-year run gives round 60's own ten-year figures again when it gets round 60's plan, and the second version agrees on
120 histories of ten years (57,840 figures, `r63_check.py ten`).
Payouts first was checked the same way after you chose it (`r63_check.py first`): the road map on 144 histories, the table of limits on 216 and the first
purchase on 240, with the day of every step (90,004 figures): 0 differ. The reruns gave every old figure again.

## Round 60: how to scale the money up (Dec 22 2026; `PREREG_R60.md`, `r60_sim.py`, `r60_scale.py` → `results_mnq_dec2/results_r60/`)

You asked for the best way to scale. The whole business was simulated from where you really are: one funded Lucid 25K, no
money in the business, today's contract size, today's firm rules, 0.75 tick on every fill, 30% of every payout set aside for
tax. Every plan ran on the same 2,000 histories of 36 months, made from random blocks of 20 real sessions, twice (blocks of
2019-22 to choose, blocks of 2022-26 to confirm), and on the 205 real starts. The sixteen changes were fixed in writing
before any plan was run. (The tables below are the rerun of later that day: the first run's histories stopped 7 trading days before the 36
months were over, which made its 3-year figures mostly 1 to 3% too low. No verdict changed.)

**The plan that came out:**

1. **Your own money buys Lucid 25K evaluations, at the pace your limit allows** (next table): every 3 trading days with
   $5,000 you can lose, every 5 with $3,000, every 7 (as now) with $2,000 or less, with at most 5 Lucid accounts open until the
   first payout.
2. **From the first payout on payouts pay first** (your choice, round 63), in the order you already have: Topstep 25K, Lucid 50K, Topstep 50K,
   Lucid 150K, Topstep 150K. This section's tests were made the old way: your own money until the business has $2,000 after its first payout.
3. **Buy Topstep's 50K and 150K Combines with the daily loss limit.**
4. **Keep $20,000 in the business and move the rest out every month.** The firms' accounts are capped; money you own isn't.
5. **If the broken-meter trips, stop buying and recheck everything.** Don't quit for good because of it.

**First decide how much of your own money you can lose** (`r60_cap.py … first` → `results_r63/pocket_cap_first.csv`; a hard limit on everything your
pocket ever pays; payouts first; call-ups on; "loss" is the share of histories that end the 3 years with less than you put in):

| The edge | Your limit | Every 3: 3 years | Loss | Every 5: 3 years | Loss | Every 7 (as now): 3 years | Loss |
|---|---|---|---|---|---|---|---|
| As in 2019-26 | $500 | −$364 | 50.5% | $70,391 | 41.9% | $84,360 | 37.4% |
|  | $1,000 | $118,271 | 29.5% | $126,218 | 21.7% | $119,737 | 17.8% |
|  | $2,000 | $147,008 | 11.2% | $138,610 | 6.8% | $129,187 | 4.5% |
|  | $3,000 | $151,071 | 4.5% | $139,766 | 2.5% | $129,789 | 2.5% |
|  | $5,000 | $152,146 | 1.4% | $139,798 | 1.6% | $129,789 | 2.3% |
|  | No limit | $152,146 | 1.3% | $139,798 | 1.6% | $129,789 | 2.3% |
| A quarter gone | $500 | −$388 | 64.6% | −$380 | 61.7% | −$376 | 56.5% |
|  | $1,000 | $4,507 | 47.1% | $19,290 | 42.0% | $30,920 | 35.9% |
|  | $2,000 | $60,276 | 25.9% | $60,025 | 20.0% | $55,657 | 16.9% |
|  | $3,000 | $73,991 | 13.5% | $65,094 | 11.7% | $58,069 | 10.7% |
|  | $5,000 | $76,422 | 7.0% | $65,272 | 8.6% | $58,410 | 9.8% |
|  | No limit | $76,712 | 6.3% | $65,272 | 8.6% | $58,410 | 9.8% |
| Half gone | $500 | −$402 | 81.5% | −$397 | 78.6% | −$392 | 75.8% |
|  | $1,000 | −$888 | 69.3% | −$881 | 64.3% | −$876 | 60.8% |
|  | $2,000 | −$120 | 50.1% | $3,056 | 44.5% | $3,807 | 40.4% |
|  | $3,000 | $6,328 | 36.0% | $6,301 | 33.5% | $6,137 | 31.4% |
|  | $5,000 | $14,239 | 25.4% | $9,868 | 26.8% | $6,653 | 29.5% |
|  | No limit | $15,256 | 23.8% | $10,100 | 26.5% | $6,653 | 29.5% |

- **A small limit is a real risk.** With $1,000 and the full edge, almost 1 history in 5 ends with a loss at every 7 sessions, and 3 in 10 at
  every 3. Faster buying brings the first payout sooner, but the money is often gone before it comes.
- **$5,000: every 3 beats every 7 on both counts. $3,000: every 5 is the middle way. $2,000 or less: every 7.** Your limit is $1,000,
  so round 63 tested 64 ways to use it: every 7 stays.
- **Payouts first is the order for a small limit.** With $3,000 or less it never ends with a loss more often than your own money first at these paces.
  With $5,000 at every 3 your own money first makes 4.3% more ($158,749 against $152,146) at about the same risk, so look at the order again if your limit ever
  changes. The table with your own money first is in `results_r60/pocket_cap.txt`.
- **Slower than every 7 isn't better either.** With $1,000 every 10 makes $111,499 (14.6% end with a loss) and every 14 $103,938 (13.5%);
  with a quarter of the edge gone $27,154 (34.8%) and $23,457 (33.1%).
- With no edge left the money is lost at every pace: 72% to 97% of the histories end with a loss, whatever the limit.
- **The first version of this table (earlier on Dec 22, your own money first) was wrong for small limits.** Once your own money was used up, the
  simulated business bought nothing until it had $2,000 or the first nine months were over, even with a payout in hand. Repaired, every 7 with $1,000
  makes $119,977 instead of $114,855 and ends with a loss in 21.8% instead of 23.9%. From $2,000 on hardly anything changes, and the advice is the same.
- **Every other table of this section assumes a pocket that always pays again** while nothing is open, and your own money first. At every 3 sessions that took
  at most $2,968 in 9 of 10 histories, $10,513 in the worst.
- Buying every 7 from your own money and every 3 once payouts pay was tested too: no difference (the median history makes $0 more).
- The first version of this section (earlier on Dec 22) recommended every 3 to everyone, without saying that it needs a deep pocket.

**The sixteen changes** (typical difference in what you have after 3 years against today's plan; no call-ups):

| Change | On 2019-22 | On 2022-26 | Goes broke, 2022-26 (now 4.2%) | |
|---|---|---|---|---|
| **A Lucid 25K every 3 sessions** | **+$24,523** | **+$19,445** | **2.6%** | **passes, and on the 205 real starts too** |
| Every 5 sessions | +$5,571 | +$6,393 | 3.1% | passes |
| Every 10 sessions | −$5,061 | −$6,517 | 6.3% | worse |
| Topstep with the daily limit | +$77,235 | +$62,807 | 4.9% | misses by 0.1 points of "broke" |
| The same, payouts kept at the old sizes | +$59,586 | +$46,551 | 5.0% | misses the same way |
| Topstep's static 50K and 150K | −$4,617 | +$6,613 | 4.5% | mixed |
| With the daily limit, then the 250K Freedom | +$18,945 | +$37,225 | 4.9% | misses the same way |
| Old payout sizes, then the 250K Freedom | +$17,665 | +$34,394 | 4.9% | misses the same way |
| Topstep's 25K as soon as there is $575 | $0 | $0 | 4.7% | no difference |
| Twice / half the cash kept on hand | −$1,073 / $0 | $0 / $0 | 3.8% / 5.5% | no difference |
| Payouts take over once the business has $1,000, not $2,000 | $0 | $0 | 4.5% | no difference |
| From 25K straight to 150K | −$47 | −$232 | 4.2% | no difference |
| Gold in every other big account | −$45,651 | −$19,464 | 4.4% | worse |
| Topstep's Challenges on the side | −$52,796 | −$52,078 | 9.9% | much worse |
| Tradeify from month 12 | +$64,697 | +$57,069 | 14.3% | no: broke three times as often, and its terms forbid one bot across firms |

The daily limit missed the pass mark alone. On top of the faster pace it passes in all four settings (+$33,251 to +$94,293),
and it is the only way to buy more than 5 Combines a month at Topstep. I looked at that combination after the test, so read it
as strong information, not proof. It isn't needed before about month 7.

**The indicator has an input for that since v2.8** ("Daily loss limit: bought with it"). With the daily loss limit a Topstep 50K may lose $1,000 a day;
v2.7.6 planned with $1,200 there. At 100K and 150K the day's risk ($1,800 and $2,700) is already inside the limit ($2,000
and $3,000), and Topstep's 25K static has its own setting. The plan doesn't use these accounts any more (*Round 66*).

**How fast to buy, if your pocket can always pay again** (Topstep's call-up on; the last column with half of the edge gone):

| A Lucid 25K every | From your pocket, dearest month | From your pocket in all: typical / 9 in 10 at most | Year 1 | 3 years | Worst tenth | Broke | 3 years at half the edge |
|---|---|---|---|---|---|---|---|
| session | $604 | $1,408 / $3,622 | $20,212 | $165,221 | $54,346 | 2.2% | $26,479 |
| 2 sessions | $503 | $1,358 / $3,270 | $18,825 | $161,623 | $48,911 | 2.4% | $23,299 |
| **3 sessions** | **$352** | **$1,257 / $2,968** | **$15,315** | **$158,906** | **$46,385** | **2.6%** | **$18,519** |
| 4 sessions | $302 | $1,182 / $2,414 | $12,125 | $148,475 | $40,560 | 3.6% | – |
| 5 sessions | $252 | $1,107 / $2,168 | $9,660 | $144,975 | $35,028 | 3.8% | $11,861 |
| 7 sessions (so far) | $201 | $905 / $1,811 | $6,009 | $132,570 | $22,308 | 5.2% | $7,178 |
| 10 sessions | $151 | $754 / $1,509 | $3,614 | $121,339 | $14,939 | 5.9% | – |

Every 3 sessions instead of every 7 costs your pocket about $350 more in all in a typical history ($1,257 instead of $905),
and about $1,150 more in a bad one ($2,968 instead of $1,811). The first payout comes sooner, so the extra stays small. At
most 10 Lucid accounts may exist at once, 5 of them funded.

**What to expect** (after tax and pocket money, Topstep's call-up on, nothing spent):

| The edge | Plan | Year 1 | 2 years | 3 years | Worst tenth | Best tenth | Loses money in 3 years |
|---|---|---|---|---|---|---|---|
| As in 2019-26 | As now | $6,009 | $60,179 | $132,570 | $22,308 | $248,559 | 2.0% |
| | **Every 3 sessions** | **$15,315** | **$80,608** | **$158,906** | **$46,385** | **$275,358** | **1.0%** |
| | + Topstep's daily limit | $15,427 | $98,636 | $202,121 | $46,089 | $359,285 | 1.0% |
| A quarter gone | Every 3 sessions | $4,849 | $35,069 | $79,583 | $2,329 | $194,763 | 6.7% |
| | + Topstep's daily limit | $4,701 | $36,491 | $96,088 | $1,316 | $248,407 | 7.5% |
| Half gone | Every 3 sessions | $1,428 | $4,643 | $18,519 | −$3,660 | $122,645 | 24.2% |
| | + Topstep's daily limit | $1,353 | $4,361 | $16,857 | −$3,677 | $161,303 | 25.7% |
| All gone | Every 3 sessions | −$2,053 | −$3,031 | −$4,049 | −$8,012 | $13,782 | 72.8% |

**These figures move a little with the random histories** (`r60_seeds.py`). On twelve other sets of 2,000 random histories the typical 3 years of
"every 3" came out between $156,989 and $163,442. The order of the plans was the same in all of them. The ten-year table below
uses its own set, so its 3 years differ from this table's ($162,940 against $158,906).

Plan with the "quarter gone" rows. The book's Sharpe was +1.86 since 2019, but +0.39 in 2011-16 and +0.12 in 2017-19, and
strategies usually weaken after they are found.

**The road map** (every 3 sessions, + Topstep's daily limit; the typical month each step is reached, counted from today, and in
brackets the month by which 9 in 10 histories are there):

| Step | It starts when | Full edge | A quarter gone | Half gone |
|---|---|---|---|---|
| Lucid 25K ($50.30) every 3 trading days | now | – | – | – |
| The first payout | a funded account has 5 days of $100 or more | 1.3 (4.4) | 1.5 (5.1) | 1.9 (6.2) |
| Topstep 25K static ($75) | 5 Lucid accounts are open and the business can pay | 1.5 (4.5) | 1.7 (5.3) | 2.1 (6.3) |
| Your pocket stops paying | the business has $2,000 | 4.0 (9.6) | 5.0 (12.6) | 6.3 (18.1) |
| Lucid 50K | 5 Topstep accounts are open, $3,000 spare | 5.2 (12.1) | 6.6 (17.0) | 9.0 (26.0) |
| Topstep 50K, with the daily limit | 5 Lucid accounts are open at 50K, $3,000 spare | 7.3 (14.8) | 8.8 (20.3) | 11.3 (30.0) |
| Lucid 150K | 5 Topstep accounts are open at 50K, $5,400 spare | 9.0 (17.3) | 10.7 (24.5) | 14.1 (after 36) |
| Topstep 150K, with the daily limit; the ORB leg on | 5 Lucid accounts are open at 150K, $5,400 spare | 10.4 (19.3) | 12.5 (27.4) | 16.4 (after 36) |
| Money leaves the business every month | it holds more than $20,000 | – | – | – |
| *Made a month, after tax: year 1 / 2 / 3* | | $1,286 / $6,166 / $7,694 | $392 / $2,140 / $3,417 | $113 / $257 / $345 |

"Open" counts evaluations and funded accounts together. Each typical year is the middle of its own list, so the three don't add
up to the typical 3 years. About 4 months in 10 end lower than they began, and the longest run
of such months is typically 5.

**What can go wrong besides the edge** (every 3 sessions, + Topstep's daily limit; typical 3 years, $202,121 without it):

| | 3 years | Worst tenth |
|---|---|---|
| Lucid closes all funded accounts after each $100,000 paid | $180,952 | $40,079 |
| Topstep ends it for good after $50,000 | $125,953 | $44,387 |
| Lucid ends it for good after $50,000 | $117,246 | $31,115 |
| Half the edge, and Lucid ends it at $50,000 | $16,167 | −$3,587 |

- **The firms can say no, and this plan leans on them.** Topstep bans "excessive purchases of Trading Combines or Resets" and
  "account stacking": "repeatedly hitting the Maximum Loss Limit in one account and switching to another to repeat high-risk
  attempts". It gives no number and decides itself. Buying a new Combine whenever one fails can look like that. Lucid may move
  you to a live account after "a significant amount" of payouts.
- **All accounts trade the same signals.** They win and lose on the same days, so ten accounts are one bet, ten times as big.
- Payouts already received are yours. That is why the money should leave the business every month.

**Ten years** (every 3 sessions with a pocket that can always pay again, call-ups on, 30% tax, nothing ever spent; typical, worst tenth in brackets;
with your $1,000 see round 63):

| What you do with the money that leaves the business | Full edge | A quarter gone | Half gone | All gone |
|---|---|---|---|---|
| Keep it as cash | $705,402 ($493,091) | $434,633 ($229,728) | $210,459 ($21,532) | −$11,081 |
| Index fund, 7% a year on average | $866,776 ($524,189) | $519,866 ($253,562) | $244,889 ($26,393) | −$11,040 |
| **Half index fund, half own futures account** | **$2,946,561 ($1,385,587)** | **$1,023,820 ($347,904)** | **$300,894 ($24,153)** | **−$11,381** |
| All in the own account, 1 MNQ a leg per $20,000 | $12,344,780 ($3,476,414) | $2,047,793 ($439,005) | $327,320 ($18,294) | −$12,857 |
| The same per $10,000 | $28,203,730 ($14,724,885) | $8,824,256 ($597,619) | $325,296 ($6,208) | −$14,119 |

- **The prop firms alone don't make you filthy rich.** They level off at about $75,000 a year after tax, about $100,000
  with Topstep's daily limit, because the number of accounts, their size and the call-ups are capped.
- **Compounding your own money is what could.** Half and half reaches $1 million in 96% of the full-edge histories and in
  55% with a quarter of the edge gone.
- **Expect deep falls:** the money outside the firms typically falls 28% from its high at some point with half and half, 37% in
  the index fund alone, 35% at 1 MNQ per $20,000 and 57% at 1 MNQ per $10,000. The index fund makes the S&P's real moves here, shifted to
  7% a year (`r60_index.py`); the first version counted a steady 7% that never falls.
- **Don't read the millions as a forecast.** They need ten more years as good as the last seven, no spending, and fills that
  don't get worse as the size grows.

**Putting your own money in at the start** (net of it; every 3 sessions):

| In the business on day one | Year 1 | 3 years | Worst tenth | 3 years at half the edge | Worst tenth at half the edge |
|---|---|---|---|---|---|
| Nothing | $15,315 | $158,906 | $46,385 | $18,519 | −$3,660 |
| $1,000 | $17,965 | $163,671 | $49,168 | $19,297 | −$4,077 |
| $3,000 | $20,862 | $165,624 | $52,536 | $22,961 | −$5,052 |
| $5,000, both firms at 50K | $38,925 | $187,198 | $72,677 | $33,043 | −$5,874 |
| $10,000, both at 50K | $43,094 | $197,334 | $77,484 | $40,489 | −$10,175 |
| $20,000, both at 150K | $58,147 | $206,899 | $87,456 | $47,988 | −$18,629 |

Your own money mostly buys speed in year 1, and it is what you lose if the edge is gone. Nothing here needs it.

**Quitting for good when the broken-meter trips** costs more than it saves unless the edge is completely gone:

| The edge | Never stop: 3 years | Stop for good: 3 years | Histories in which it trips |
|---|---|---|---|
| Full | $158,906 | $137,592 | 30% |
| A quarter gone | $79,583 | $36,332 | 55% |
| Half gone | $18,519 | $798 | 80% |
| All gone | −$4,049 | −$1,301 | 99% |

**Checks:** the simulator equals the published plan code on 142,960 brackets and 45,100 plan figures; 7,800 ten-year figures and
60 meter stops recomputed in plain Python; 0 differ. The limit on your own money: never passed, and a history that stays under it
ends exactly as without one. The index fund: with a steady 7% all 40,000 ten-year rows come out as before.

## Round 62: what your own money should buy first (Dec 22 2026; `PREREG_R62.md`, `r62_order.py`, `r62_check.py` → `results_mnq_dec2/results_r62/`)

Round 60 took the order of the plan as given. But bigger accounts bring more per $1 of fees than the Lucid 25K, so the order itself had to
be tested: six first purchases for your own money (each about $15-18 a session), the second firm's first account, and the moment it joins.
Twenty orders, with a hard limit of $3,000 on your own money. The rule was fixed first: more money in at least half of the histories, a median
difference above zero, and a loss at most 0.5 points more often, on 2019-22 and then on 2022-26 and on the 205 real starts.

**None passes. The Lucid 25K stays the first purchase, and the plan's order stays as it is.** Six orders qualified on 2019-22. The best of
them buys Topstep's 50K with the daily limit right after the first payout, instead of Topstep's 25K static when five Lucid accounts are open.
On 2022-26 it made more ($7,451 in the middle), but it ended with a loss in 8.3% against 5.6% of the histories.
On the real starts it was $17,967 better, and 2.0% against 0.5% ended with a loss. (All of this is the rerun with round 63's repair, see above.
Before it, five orders qualified and the figures were slightly different, with the same verdict.)

For information (all sessions, call-ups on, Topstep's daily limit from the 50K step on; from the third row on the best of each kind):

| Your own money buys | Year 1 | 3 years | Ends with a loss | 3 years, a quarter of the edge gone | Ends with a loss |
|---|---|---|---|---|---|
| Lucid 25K every 3 sessions, Topstep 25K static at five open (the plan's order) | $15,427 | $199,556 | 6.5% | $87,405 | 17.8% |
| Lucid 25K every 3, Topstep 50K with the daily limit after the first payout | $24,758 | $219,746 | 7.3% | $111,635 | 22.1% |
| Lucid 50K every 5 | $27,832 | $219,807 | 15.4% | $107,531 | 31.2% |
| Topstep 25K static every 5 | $17,177 | $191,855 | 10.0% | $79,579 | 25.0% |
| Topstep 50K without the daily limit every 6 | $22,870 | $204,953 | 10.6% | $93,022 | 23.2% |
| Topstep 50K with the daily limit every 5 | $26,487 | $215,992 | 10.7% | $108,103 | 25.9% |
| Topstep 150K without the daily limit every 14 | $15,263 | $162,384 | 29.3% | −$2,428 | 53.2% |

- **A 50K account first (Lucid's or Topstep's) makes more in the typical history, and loses your money about twice as often.** Every
  failure eats more of the limit. Topstep's 25K or 150K first is worse on both counts.
- **With a limit of $1,000 the gap is wider** (the same paces): starting with a bigger account or at Topstep
  ended with a loss in 43.2% to 64.4% of the histories, the Lucid 25K in 31.5%.
- **With a pocket that always pays again the second row is the better plan:** $221,615 against $202,121 in a typical 3 years, with a loss in
  1.0% of the histories either way. So the second firm's first account is worth another look when the first payout is there. That is
  information looked at after the test, not proof.

**Checks:** a second version of the business in plain Python against the simulator: 20 orders x 2 parts x 3 settings x 12 histories, and the mixed
pace of round 60 on 60 histories each (262,800 figures): 0 differ. The simulator's new switches leave every saved table of round 60 unchanged,
byte for byte.

## Topstep's new rules, and the website's front page (Dec 22 2026; `ts_limits.py` → `results_mnq_dec2/results_r60/ts_limits.txt`)

Topstep changed several rules on Dec 16 and 17 2026 (its own help pages, read Dec 22):

- **Purchases a calendar month:** 20 Combines bought with the daily loss limit, only 5 without it; 5 of each static size
  and 5 of the 250K Freedom; 20 Challenges of each type; 2 resets per account a day.
- **With the daily loss limit** ($1,000 / $2,000 / $3,000 at 50K / 100K / 150K, on the funded account too) a Combine costs
  $10 / $20 / $30 less, and for now the payout caps are doubled.
- **The call-up to a live account** is still Topstep's decision and still closes all your funded accounts there at once. But
  since Dec 17 you choose: a live account, a final payout to a brokerage, or a final payout in cash and 14 days' wait. The
  size of those final payouts isn't published. Topstep says traders average over $40,000 of payouts before it happens.
- **New account types:** Static 25K / 50K / 100K / 150K ($75 / $149 / $199 / $279 once), 250K Freedom ($499), "Best"
  ($79-$799, 80% to you, $50,000 for life) and Challenges ($49-$599).

**The front page's number no longer works as shown.** $69,077 a year from five 50K funded accounts needs about 7 Combines a
month, and in 48% of its months it bought more than the 5 now allowed. The same business under the new rules (last 5 years,
mean of 12 start dates, on the rebuilt data; $ a year, worst full year in brackets):

| | 50K | 100K | 150K |
|---|---|---|---|
| As published, no limit | $82,706 ($64,067) | $110,283 ($78,355) | $182,147 ($122,558) |
| 5 Combines a month, as soon as possible | $35,415 ($11,528) | $22,681 (−$8,940) | $41,258 (−$9,240) |
| 5 a month, spread out | $37,653 ($26,232) | $24,694 ($9,968) | $79,020 ($28,414) |
| **With the daily loss limit, 20 a month** | **$67,760 ($52,218)** | **$112,407 ($80,435)** | **$185,529 ($125,858)** |
| The same, with a call-up after every $40,000 | $51,165 ($30,174) | $70,547 ($36,861) | $86,063 ($35,108) |

- **So buy Topstep's Combines with the daily loss limit.** At 100K and 150K it changes no trade, because the plan never risks
  that much in a day. At 50K it cuts some trades and is still far better than 5 Combines a month. Round 15's "not at 50K"
  is out of date.
- **A call-up would cost a quarter of the income at 50K and more than half at 150K,** with nothing counted for the final
  payout.
- **Read these as "about".** The same setup makes $69,077 on your MNQ file and $82,706 on the nearly identical rebuild. That
  20% is the noise of one seven-year path.

**Checks:** without limits the pool equals `research4.sim_pool` event for event at all three sizes; never more purchases
than allowed in a month; no funded account within 14 days of a call-up.

## Round 61: gold and the Nasdaq rules in your accounts (Dec 22 2026; `PREREG_R61.md`, `r61_gold.py`, `r61_rules.py` → `results_mnq_dec2/results_r61/`)

Round 59's survivors, put into real accounts at real costs. **Nothing changes in your plan.**

**Gold's night range breakout** (René Balke): the high and low of 01:05-04:05 London time (5:05-8:05 PM PT); a buy stop at
the high and a sell stop at the low until 15:00 London (7 AM PT), one trade a day, stop 1% of the price, out at 16:55 London
(8:55 AM PT). It made money in 13 of 16 years on spot gold, and on real futures it made nearly the same since July 2024
(+$2,324 an ounce against +$2,403 over 589 sessions).

**In one account that is always full,** gold earns about as much as the book (net $ a session, 2019-22 / 2022-26):

| Account | The book | Gold alone (best size) |
|---|---|---|
| Lucid 25K | +9.87 / +14.25 | +17.39 / +9.92 |
| Lucid 50K | +25.36 / +27.36 | +38.68 / +29.26 |
| Lucid 150K | +47.17 / +40.52 | +46.29 / +33.08 |
| Topstep 150K | +135.68 / +91.58 | +124.35 / +54.42 |

**In your whole plan it loses** (today's prices, Topstep's new limits, 36 months):

| Plan | Typical 3 years, 205 real starts | Broke | Typical 3 years, 2,000 reshuffled histories | Worst tenth | Broke |
|---|---|---|---|---|---|
| **As now** | **$226,665** | **3.4%** | **$186,987** | **$23,248** | **4.8%** |
| Every other account trades gold | $122,392 | 5.4% | $177,553 | $56,147 | 2.8% |
| Gold inside every account | $12,316 | 11.7% | $112,595 | $1,368 | 13.0% |
| Gold everywhere | $8,722 | 31.7% | $67,066 | −$385 | 14.2% |
| The best style of each account | $81,685 | 22.0% | $129,166 | $3,133 | 13.7% |

- **Gold in every other account is a cushion, not a booster.** On reshuffled histories the bad cases get better ($56,147
  instead of $23,248 in the worst tenth) and the typical one a little worse. It made more in only 38 of 205 real starts and
  933 of 2,000 histories, so it fails the rule.
- **It needs all of its edge.** With half of it the mix makes $102,390, with none $47,819. Gold was picked from 683
  strategies, so some of its past is luck.

**Six Nasdaq rules** that passed round 59 (Kaufman's efficiency ratio, Choppiness, Keltner, point and figure, DeMark, the
long overnight), as the evaluation or as a fourth funded trade: **none is worth adding.**

- **The efficiency ratio** passes the rule, but by a hair: it adds $412 in the middle on the 205 real starts and $0 on
  1,000 reshuffled histories.
- **Choppiness** makes more: $9,021 in the middle and more in 141 of 205 real starts, $9,478 and 618 of 1,000 on the
  reshuffled histories. But it fails the rule, because the plan goes broke in 4.4% of the real starts instead of 3.4%. It is the first one
  to look at again if you ever want a fourth funded trade.
- **Keltner and DeMark** make a little more on the reshuffled histories and fail on the real starts. In no account did the other two
  make more than the book in both periods.

**Checks:** gold's 4,128 sessions walked again from the raw 1-minute file: 62 differ, by a median $1.92 an ounce, 54 of them
in Feb-Jul 2023, where the free price file misses about 30% of its minutes. 6,000 brackets, 840 evaluations and 840 funded
accounts against plain Python: 0 differ.

## Round 59: every strategy type the web has to offer (Dec 22 2026; `PREREG_R59.md`, `r59_*.py` → `results_mnq_dec2/results_r59/`)

You asked to look all over the internet and test everything there is. 683 named strategies were coded by their published
rules and default settings, in 24,730 versions (bar sizes, day session or around the clock, exits) on seven markets:
Nasdaq, S&P, gold, silver, euro, pound and yen, 2011 to 2026. Every version was also tested as its exact opposite: 49,460
tests. The rules, the luck filter and the pass mark were committed first; the choice used 2011-22 only; 2023-26 was opened
once.

**The short answer: almost nothing on the web works after costs.**

- **As published, 17% of the versions made money after costs in 2011-22, 24% in 2023-26, 10% in both.**
- Averaged over its markets and bar sizes, 38 of 683 strategies made money in both periods. Only 5 clearly beat simply
  holding the same side (t of 1.65 or more) in 2011-22, and none of those 5 did it again.
- 481 of 49,460 tests reached t 2. Pure chance gives 1,136: costs push most strategies below zero.

| Family | Strategies | Made money in both periods |
|---|---|---|
| YouTube strategies, by their written rules | 69 | 0 |
| Moving averages | 57 | 1 |
| Times of day | 53 | 2 |
| Daily mean reversion (RSI 2, triple RSI, down days) | 49 | 14 |
| First hour, opening range, gaps | 38 | 0 |
| Oscillators | 36 | 0 |
| Daily trend | 34 | 1 |
| Books (Williams, Raschke, Crabel, Pruitt and others) | 31 | 0 |
| Candlesticks | 29 | 0 |
| Bands and channels | 28 | 0 |
| Trend followers (Supertrend, Turtle and others) | 27 | 0 |
| Pivots and levels | 25 | 1 |
| Swings and market structure | 23 | 0 |
| Calendar | 22 | 2 |
| ICT and sessions | 21 | 0 |
| VIX, dealer gamma, dark pools | 21 | 15 |
| Chart patterns | 17 | 0 |
| Trend strength | 16 | 0 |
| Volume | 16 | 0 |
| Recipes, papers, Market Profile, machine learning, Quantified Strategies, Ehlers, events, sister markets, grids | 71 | 2 |

The VIX and daily mean-reversion rules made money mostly because they are long stocks in a rising market. Against simply
being long, 2 of these 70 stood out in 2011-22 and 2 in 2023-26, never the same one twice.

**What got through the one-time test (2023-26):**

| Route | Tested | Passed | What it is |
|---|---|---|---|
| A: single tests above the luck line | 9 | 5 | The opposite of a grid (Nasdaq 2×, gold 2×), silver 18:00-19:00 |
| P: one strategy over all markets | 3 | 2 | The opposite of a grid |
| R: designed on 2019-22 only | 2 | 0 | – |
| C: the 20 best | 20 | 9 | Gold's night range, Kaufman's efficiency ratio, Choppiness, Keltner, point and figure, DeMark, the long overnight, a grid opposite, silver |
| B: 299 rules as one portfolio | 1 | 1 | t +2.59 |
| W: every January the 20 best of the last 4 years | 1 | 1 | t +6.48 over 2015-26, but +2.92 without the grids and silver |

**What survived a second look:**
- **The grid opposites were mostly an assumption about fills.** With the most careful fills only the Nasdaq version with
  0.2 ADR steps still makes money (t 1.55; with middling ones 2.13): it follows the move away from the open, like the
  drive you already trade.
- **Silver 18:00-19:00 isn't real:** it comes from the spot quote after the daily break. On silver futures it is gone (t 0.88).
- **Gold's night range is real enough to test in accounts** (round 61). Spot prices and real futures give nearly the same
  results: a correlation of 0.954 over 589 sessions since July 2024 (hourly bars), 0.996 over the 25 with 5-minute bars.
- **The rest follow the Nasdaq's trend during the day,** long and short alike, plus one that simply buys it every
  evening. They went into round 61 too.
- **A portfolio of hundreds of rules does work** (t 2.5 after costs in 2023-26), but it needs some 290 rules on seven
  markets at once, far beyond a prop account's contract limits.

**The eight YouTube strategies that won Trader's Second Brain's own three-year test,** coded by its written rules (ADR a
year after costs):

| Strategy | 2011 - Nov 2023 | Dec 2023 - Nov 2026 (its test period) |
|---|---|---|
| Gold time range breakout | +13.2 (t 4.01) | +22.7 (t 3.21) |
| 15-minute ORB, 2R | +2.2 (t 0.95) | +11.4 (t 2.44) |
| 15-minute ORB, 1R, VWAP rising | −1.2 (t −0.61) | +10.7 (t 2.78) |
| 15-minute ORB, 1-hour EMA, 1.5R | +1.4 (t 0.84) | +7.4 (t 2.12) |
| CCI pullback, 2R | 0.0 (t 0.03) | +2.8 (t 1.67) |
| 10/30 EMA pullback, Heikin-Ashi | −2.5 (t −1.27) | +2.2 (t 0.54) |
| 9:30 gap scalp | +1.2 (t 1.29) | −1.6 (t −0.87) |
| ICT Silver Bullet | +0.8 (t 0.57) | −4.0 (t −1.41) |

Opening-range breakouts worked in the last three years and not in the thirteen before. Only gold holds in both.

**Not testable here:** order book, footprint and tick methods (no such data), options, single stocks, round-number levels
(the prices are back-adjusted), and anything held through the 17:00 ET break. 5 of the 688 strategies in the catalogue
traded on fewer than 50 days in twelve years, too few to judge.

**Checks:** the engine against a plain-Python walk (9 order types, 260 sessions each, 0 differ); look-ahead tested with
35,900 comparisons (one mistake found and fixed before any result); the passed rules walked again bar by bar in separate
code (at most 2 of 4,099 sessions differ).

## Starting bigger: how much to start with to make the big money from year 1 (Dec 10 2026; `startbig.py`, `startbig_check.py`, `startbig_trace.py` → `results_mnq_dec2/results_startbig/`)

You asked: "How much should I need to start with to already be making big money". Your plan starts from your pocket at
Lucid 25K and climbs by its steps, so its year 1 is small: it typically reaches Topstep's 150K step at month 12.7
(0.75 tick). `startbig.py` runs the same plan with the indicator's main-edition defaults (`plan_orb.py`'s "Lucid 50K
40% + ORB on Auto": his order, 30% tax, 205 starts every 5 sessions Dec 2019 - Nov 2023, 36 months each), started three
ways:
- **Ladder:** the plan as it is. Your pocket pays a Lucid 25K every 7 sessions until the business has $2,000 after its
  first payout.
- **50K with $X:** $X in the business on day one; Lucid 50K (40% rule, $88.20) and Topstep 50K ($95 a month) at once,
  5 funded + 5 evaluations at each firm. The plan's steps from there: Lucid to 150K once Topstep has 5 open at 50K and
  $5,400 is spare, then Topstep to 150K; the ORB leg on Auto from that step.
- **150K with $X:** $X on day one; Lucid 150K ($226.10) and Topstep 150K ($229 a month), 5 funded + 5 evaluations at
  each firm, and the ORB leg in Topstep's XFAs from the start (the PLAN box ticked on day one).

Buying is the plan's: one purchase a firm a session while the business has the price plus its cushion ($3,000 at 50K,
$5,400 at 150K, with a month of every open Combine), else that firm's 25K. The pocket's pace (one Lucid every 7
sessions in the first 9 months) is off in the 50K and 150K starts, since the money is already there. Everything closed
and nothing affordable: the pocket restarts the ladder, as in the plan (in the big starts at any month). "Made" is the
business's cash after the 10% split, every evaluation and fee and the 30% tax set-aside, less everything you put in
(the start money and any pocket money), so the ladder's year 1 here is its published one less its pocket.

**0.75 tick of slippage on every fill** (`summary_slip0.75.csv`). Typical is the median of the 205 starts; "1 in 10
below" is the 10th percentile; the dip is how far the business's cash fell below the start money at its lowest;
broke is a restart with under $50.30 spare.

| Start | You put in | Year 1 | Year 1, 1 in 10 below | Years 2 / 3 | 3 years (1 in 10 below) | Start money's dip: typical / worst | Broke |
|---|---|---|---|---|---|---|---|
| Ladder (your plan now) | $905 typical, $2,414 at most | $7,011 | -$762 | $111,847 / $147,032 | $238,845 ($152,247) | - | 3.4% |
| $4,000 at 50K | $4,000 (+ pocket after a restart, at most $5,760) | $42,400 | $319 | $154,128 / $175,926 | $376,360 ($249,288) | $2,620 / $3,960 | 8.8% |
| $6,000 at 50K | $6,000 (+ pocket after a restart, at most $6,905) | $57,842 | -$61 | $156,727 / $186,738 | $406,890 ($251,991) | $3,681 / $5,958 | 1.0% |
| $8,000 at 50K | $8,000 (+ pocket after a restart, at most $8,453) | $69,056 | -$650 | $161,977 / $177,994 | $398,846 ($264,446) | $4,583 / $7,950 | 0.5% |
| $10,000 at 50K | $10,000 | $74,099 | $297 | $169,311 / $179,132 | $423,618 ($275,186) | $5,944 / $9,942 | 0.0% |
| $15,000 at 50K | $15,000 | $89,070 | -$4,568 | $170,100 / $189,133 | $471,287 ($291,114) | $10,022 / $14,762 | 0.0% |
| $20,000 at 50K | $20,000 | $108,110 | -$9,681 | $176,622 / $192,003 | $477,737 ($319,699) | $13,506 / $19,476 | 0.0% |
| $6,000 at 150K | $6,000 (+ pocket after a restart, at most $6,503) | $42,828 | -$420 | $174,563 / $175,435 | $413,977 ($273,618) | $2,978 / $5,959 | 2.9% |
| $8,000 at 150K | $8,000 (+ pocket after a restart, at most $8,453) | $49,555 | -$2,482 | $176,523 / $177,994 | $426,302 ($273,568) | $4,567 / $7,952 | 0.5% |
| $10,000 at 150K | $10,000 (+ pocket after a restart, at most $10,453) | $60,308 | -$4,409 | $178,515 / $181,936 | $452,137 ($272,823) | $6,249 / $9,949 | 0.0% |
| $15,000 at 150K | $15,000 | $83,780 | -$5,198 | $192,646 / $187,029 | $498,607 ($287,899) | $10,726 / $14,830 | 0.0% |
| $20,000 at 150K | $20,000 | $112,757 | -$9,509 | $193,814 / $194,496 | $519,653 ($296,214) | $14,724 / $19,507 | 0.0% |
| $30,000 at 150K | $30,000 | $135,391 | -$14,613 | $202,195 / $201,533 | $531,800 ($336,414) | $16,709 / $28,240 | 0.0% |
| $50,000 at 150K | $50,000 | $142,409 | -$25,051 | $217,058 / $221,739 | $536,174 ($371,388) | $16,709 / $47,277 | 0.0% |

- **How fast:** with $10,000 at 50K the plan took its Topstep 150K step at month 0.5 and the first payout came at
  month 1.4 (the ladder: 12.7 and 2.2). Months 1-6 made $13,318 and months 7-12 $53,668 (the ladder: $801 and $5,568).
  With $20,000 at 150K: $32,803 and $73,923.
- **Losing first years:** the business keeps buying evaluations through a bad stretch, and the more cash it has the
  more it buys, so more starts are down at the end of year 1 as the start money grows: 28 of 205 in the ladder, 21 with
  $10,000 at 50K, 31 with $20,000 at 150K, 40 with $50,000 at 150K. None of the 205 starts lost money over 3 years, in
  any way.
- **How low the cash went:** under $1,000 at some point in 18 starts with $10,000 at 50K, 9 with $20,000 at 150K, none
  with $30,000 or more.

**No slippage** (`summary_slip0.csv`):

| Start | You put in | Year 1 | Year 1, 1 in 10 below | Years 2 / 3 | 3 years (1 in 10 below) | Start money's dip: typical / worst | Broke |
|---|---|---|---|---|---|---|---|
| Ladder (your plan now) | $805 typical, $2,213 at most | $8,406 | $17 | $116,828 / $148,747 | $265,211 ($148,832) | - | 1.0% |
| $4,000 at 50K | $4,000 (+ pocket after a restart, at most $5,760) | $43,363 | $237 | $150,751 / $164,627 | $387,414 ($258,274) | $2,560 / $3,958 | 8.3% |
| $6,000 at 50K | $6,000 (+ pocket after a restart, at most $6,905) | $57,715 | $208 | $157,923 / $169,540 | $417,340 ($267,078) | $3,632 / $5,958 | 1.0% |
| $8,000 at 50K | $8,000 (+ pocket after a restart, at most $8,453) | $75,034 | $77 | $162,750 / $176,841 | $435,431 ($291,824) | $4,591 / $7,950 | 0.5% |
| $10,000 at 50K | $10,000 (+ pocket after a restart, at most $10,402) | $81,248 | -$1,533 | $176,485 / $178,318 | $447,182 ($309,636) | $5,845 / $9,945 | 0.0% |
| $15,000 at 50K | $15,000 | $93,727 | -$2,642 | $178,951 / $182,732 | $476,526 ($317,444) | $9,893 / $14,934 | 0.0% |
| $20,000 at 50K | $20,000 | $106,102 | -$5,730 | $179,343 / $189,096 | $487,342 ($327,391) | $12,897 / $19,547 | 0.0% |
| $6,000 at 150K | $6,000 (+ pocket after a restart, at most $6,503) | $49,513 | -$283 | $174,977 / $180,171 | $420,715 ($291,709) | $2,687 / $5,954 | 2.4% |
| $8,000 at 150K | $8,000 (+ pocket after a restart, at most $8,453) | $66,220 | -$2,151 | $178,279 / $185,055 | $452,306 ($305,840) | $4,267 / $7,955 | 0.0% |
| $10,000 at 150K | $10,000 (+ pocket after a restart, at most $10,453) | $80,006 | -$4,055 | $178,658 / $181,342 | $461,668 ($304,882) | $6,174 / $9,952 | 0.0% |
| $15,000 at 150K | $15,000 (+ pocket after a restart, at most $15,252) | $110,020 | -$5,105 | $186,477 / $181,342 | $510,142 ($314,432) | $10,514 / $14,947 | 0.0% |
| $20,000 at 150K | $20,000 | $123,852 | -$5,684 | $187,187 / $185,144 | $518,573 ($309,486) | $14,487 / $19,490 | 0.0% |
| $30,000 at 150K | $30,000 | $138,510 | -$16,178 | $194,513 / $201,534 | $553,336 ($326,404) | $14,795 / $28,224 | 0.0% |
| $50,000 at 150K | $50,000 | $145,395 | -$24,654 | $245,085 / $227,409 | $553,534 ($410,598) | $14,795 / $47,073 | 0.0% |

**1 tick of slippage on every fill** (`summary_slip1.csv`):

| Start | You put in | Year 1 | Year 1, 1 in 10 below | Years 2 / 3 | 3 years (1 in 10 below) | Start money's dip: typical / worst | Broke |
|---|---|---|---|---|---|---|---|
| Ladder (your plan now) | $905 typical, $2,414 at most | $6,092 | -$881 | $99,062 / $127,229 | $227,367 ($113,078) | - | 2.0% |
| $4,000 at 50K | $4,000 (+ pocket after a restart, at most $5,760) | $40,926 | -$11 | $138,228 / $154,800 | $363,188 ($216,431) | $2,613 / $3,960 | 9.3% |
| $6,000 at 50K | $6,000 (+ pocket after a restart, at most $6,805) | $45,955 | $573 | $144,802 / $171,879 | $386,079 ($230,656) | $3,667 / $5,960 | 2.0% |
| $8,000 at 50K | $8,000 (+ pocket after a restart, at most $8,453) | $64,979 | -$1,025 | $145,504 / $171,591 | $387,685 ($252,019) | $4,655 / $7,950 | 0.5% |
| $10,000 at 50K | $10,000 | $76,371 | -$1,906 | $148,064 / $170,140 | $407,604 ($249,500) | $5,944 / $9,959 | 0.0% |
| $15,000 at 50K | $15,000 | $92,048 | -$5,792 | $159,401 / $177,104 | $455,205 ($258,818) | $10,054 / $14,644 | 0.0% |
| $20,000 at 50K | $20,000 | $112,687 | -$9,745 | $164,009 / $174,411 | $470,336 ($254,757) | $13,694 / $19,511 | 0.0% |
| $6,000 at 150K | $6,000 (+ pocket after a restart, at most $6,503) | $39,639 | -$537 | $160,340 / $171,469 | $389,245 ($233,182) | $2,888 / $5,954 | 2.4% |
| $8,000 at 150K | $8,000 (+ pocket after a restart, at most $8,453) | $44,914 | -$2,600 | $161,615 / $171,935 | $404,675 ($249,810) | $4,481 / $7,955 | 0.5% |
| $10,000 at 150K | $10,000 (+ pocket after a restart, at most $10,453) | $57,892 | -$4,420 | $162,163 / $175,185 | $433,566 ($248,328) | $6,250 / $9,945 | 0.0% |
| $15,000 at 150K | $15,000 | $83,600 | -$7,160 | $178,334 / $180,556 | $485,731 ($260,675) | $10,628 / $14,830 | 0.0% |
| $20,000 at 150K | $20,000 | $110,714 | -$10,655 | $184,870 / $178,269 | $494,225 ($255,106) | $14,863 / $19,549 | 0.0% |
| $30,000 at 150K | $30,000 | $140,780 | -$17,211 | $191,643 / $185,679 | $502,367 ($257,198) | $16,616 / $28,286 | 0.0% |
| $50,000 at 150K | $50,000 | $146,426 | -$25,690 | $209,568 / $217,947 | $512,363 ($397,859) | $16,616 / $47,116 | 0.0% |

**Why years 2 and 3 are higher too.** Year 3 is the same calendar year in every way of a start. The big starts' year
3 moves with the ladder's (correlation 0.85-0.86 at 0.75 tick, over the 196 starts where the ladder had reached
Topstep 150K by month 24) but is higher: a median $23,318 more a start with $10,000 at 150K (`startbig_check.py`).
`startbig_trace.py` follows every payout in 21 of the starts (every 10th) at 0.75 tick. Topstep XFAs stay open until
they fail, so in year 3 the ladder's Topstep slots still hold some of the 25K and 50K XFAs it opened on the way up. Its
Topstep 150K XFAs opened in years 1 and 2 paid $43,382 a start in year 3, against $118,464 with $15,000 at 150K, where
every Topstep XFA is 150K. Year-3 payouts to you: $267,860 against $345,641.

**Checks:**
- The ladder equals `plan_orb.py`'s "Lucid 50K 40% + ORB on Auto" in all 205 starts, in every column the two share,
  at 0, 0.75 and 1 tick (`startbig.py` stops otherwise).
- In all 2,870 runs at each slippage the cash adds up at months 12, 24 and 36: the business's cash = the start money
  + 90% x 70% of the payouts - what the business paid for evaluations and fees (to $2).
- No pocket money in a 50K or 150K start without a restart; every 150K start bought both firms' 150K on its first
  session.
- `startbig_check.py` recomputes every summary column from the runs with pandas: all match at all three slippages.
- `startbig_trace.py` from the repository gives the same year-3 payouts as the first trace (scratch copy).

**What it means for you:**
- About $10,000 is where a big start pays. Started at 50K it made $74,099 in year 1 typically at 0.75 tick, against
  $7,011, and no start went broke. $20,000 started at 150K made $112,757. Past $30,000 year 1 hardly grows ($135,391 at
  $30,000, $142,409 at $50,000): the plan runs at most 5 funded accounts at each firm.
- Below $10,000 some starts ran dry: 8.8% with $4,000 at 50K, 2.9% with $6,000 at 150K, 0.5% with $8,000 at either
  size.
- The start money can be lost: with $10,000 to $30,000 it fell by more than half in a typical start before the
  payouts caught up, and to almost nothing in the worst one.
- These are backtests. The cautious forecast (`forecast2.py`) was not run on these starts; for your plan now it was
  less than half of the backtest after tax ($99,438 against $239,700 in 3 years). A weaker edge should cost a big start
  more in its first months, since its failed evaluations cost more (not tested).

### Reproduce

```bash
cd backtest/onr
FD=../../data_es   # NQFUT.npz, SPXUSD.npz and NQFUT_V.npz, as in "Your original MNQ file" -> Reproduce
O=results_mnq_dec2/results_startbig
for T in 0.75 0 1; do ONR_OD_K=0.05 python3 -I startbig.py $FD $O $T; done
gzip -n -f $O/runs_slip*.csv   # committed gzipped
python3 -I startbig_check.py $O 0.75 0 1
ONR_OD_K=0.05 python3 -I startbig_trace.py $FD 10 0.75
```

## The car: when the plan can buy a used 2024 BMW M240i (Dec 10 2026; `startbig_car.py` → `results_mnq_dec2/results_startbig_car/`)

You asked how long it would take to afford a 2024 M240i, not necessarily new. On Dec 10 2026 used ones were listed at
about $37,000 to $52,000 (Carfax, Kelley Blue Book, Autotrader, Edmunds, Carvana); Kelley Blue Book's fair purchase
price for the coupe was $42,040, so $45,000 is roughly that with sales tax and fees (it depends on your state).
`startbig.py`'s runs (0.75 tick) with the car bought out of the business by `friend_ladder8.py`'s withdrawal rule:
the price is taken out once, the first session the business's spare cash reaches the price + $5,400 (a 150K's cushion,
so the plan keeps running). The spare cash is after the 10% split, every evaluation and fee and the 30% tax
set-aside, so the car is paid with money after tax. Three ways: your plan now ($3,000 ladder), $10,000 at 50K and
$20,000 at 150K; 205 starts each, 36 months. Every start bought the car within the 36 months at every price.

**When the car is bought** (months after the start: typical / 9 in 10 by / latest; `summary_slip0.75.csv`):

| Start | $40,000 | $45,000 | $50,000 |
|---|---|---|---|
| Ladder (your plan now) | 17.1 / 27.5 / 32.9 | 17.6 / 28.0 / 33.1 | 17.9 / 28.5 / 33.1 |
| $10,000 at 50K | 8.2 / 15.4 / 22.4 | 8.7 / 15.7 / 22.4 | 9.0 / 17.8 / 25.1 |
| $20,000 at 150K | 4.7 / 15.0 / 23.3 | 5.5 / 16.0 / 23.3 | 6.2 / 16.3 / 23.7 |

**What buying it did to the next 3 years.** With $5,400 left after the car, the business had too little to keep
buying 150K evaluations through a bad stretch in some starts, so it fell back to 25K ones for months. In the worst
start of $20,000 at 150K (Nov 15 2022, the car at month 3.3) the business had $252,284 plus the car after 3 years
against $554,660 without it. Counting the car as money made, the $45,000 car changed the 3-year result in 34, 43 and
30 of the 205 starts (ladder, $10,000 at 50K, $20,000 at 150K): by -$6,708, -$9,156 and -$7,615 a start on average,
the worst -$134,024, -$223,191 and -$257,376 (a few starts did better by chance of timing).

**Waiting for a bigger cushion** (`startbig_car.py ... keep`, `summary_keep_slip0.75.csv`): the $45,000 car bought
only once the business keeps $20,000 or $40,000 after it.

| Start | Keeps after the car | Bought: typical / 9 in 10 by / latest (month) | Starts the car changed | Average change | Worst |
|---|---|---|---|---|---|
| Ladder (your plan now) | $20,000 | 18.7 / 29.3 / 34.5 | 9 | -$3,723 | -$161,009 |
| Ladder (your plan now) | $40,000 | 20.5 / 30.6 / 35.5 | 2 | -$1,087 | -$161,009 |
| $10,000 at 50K | $20,000 | 10.2 / 18.7 / 25.6 | 7 | -$4,853 | -$195,975 |
| $10,000 at 50K | $40,000 | 11.7 / 19.4 / 26.3 | 0 | $0 | $0 |
| $20,000 at 150K | $20,000 | 6.5 / 16.6 / 23.9 | 8 | -$3,849 | -$178,671 |
| $20,000 at 150K | $40,000 | 7.8 / 17.6 / 24.7 | 1 | +$1 | $0 |

Keeping $40,000 after the car costs 2 to 3 months and leaves the plan as it was in all but 2 of the 205 starts in the
ladder (Oct 1 2021: -$61,910; Feb 14 2022: -$161,009), none with $10,000 at 50K and 1 with $20,000 at 150K ($154
better).

**Checks:**
- With a price no start reaches, all 615 runs equal `startbig.py`'s run of the same way and start, in every shared
  column (`startbig_car.py` stops otherwise).
- With each car, every month before the purchase equals `startbig.py`'s run of the same start: nothing changes
  before the car.
- The cash adds up with the car taken out in all 2,460 runs (and in the 1,230 of the keep runs): the business's cash
  = the start money + 90% x 70% of the payouts - the evaluations and fees it paid - the car (to $2).
- After the keep mode was added, the default runs were made again: the same 1,845 rows, every cell identical (one
  column added, `keep`).

### A C7, with every evaluation fee deducted, in starts that began like yours (Dec 15 2026; `car_c7.py` → `results_mnq_dec2/results_car_c7/`)

A C7 with 60,000-70,000 miles was listed at about $37,600-43,000 on Dec 15 2026, so about $40,000-45,000 with tax
and fees. The model has two changes:
- **Tax:** every evaluation and Topstep monthly fee you pay builds a deduction. Your next payouts use it up before any
  tax is set aside, like a loss carried forward. It approximates "deduct all evaluations"; your real tax depends on
  where you live.
- **Starts like yours:** your first 16 evaluation trades (Nov 18 to Dec 14 2026) lost $2,219 with 7 wins. A start
  counts as like yours when its first 16 evaluation trades lost $2,000 or more: 19 of the 205. They come from about
  five stretches (Nov 2020, Oct 2021, Apr 2022, Apr-Jul 2023), so they are fewer independent cases than 19.

**When the $45,000 car is bought** (months after the start: typical / 9 in 10 by; the calendar counts from mid-November
2026):

| Starts | Cash kept after the car | As now | Fees deducted |
|---|---|---|---|
| All 205 | $5,400 | 17.6 / 28.0 | 16.4 (Mar 2028) / 24.5 (Dec 2028) |
| All 205 | $40,000 | 20.5 / 30.6 | 19.3 (Jun 2028) / 28.6 (Apr 2029) |
| Like yours (19) | $5,400 | 17.9 / 26.9 | 16.9 (Apr 2028) / 24.3 (Nov 2028) |
| Like yours (19) | $40,000 | 25.0 / 29.3 | 19.6 (Jul 2028) / 28.7 (Apr 2029) |

The $40,000 car comes 0.3-0.5 months sooner. With no car, deducting the fees lifts the typical 3 years from
$238,845 to $294,988, because the plan reinvests the tax it no longer sets aside: the typical tax set aside falls from
$144,168 to $126,818. In the starts like yours, the typical 3 years is $277,851 (lowest $148,848), but year 1 is
only $1,374.

**Checks:**
- With the deduction off, 205 runs equal startbig.py's ladder and 615 equal this section's saved car runs, in every
  shared column.
- In all 2,050 runs the cash adds up before tax, and the tax set aside lies between its bounds.

**$30,000 to use freely** (`car_c7.py ... 30000:5400,30000:40000 free30k` → `free30k.txt`): the first session the
business can pay you $30,000 and still keep its cushion. Months after the start: typical / 9 in 10 by, fees deducted;
the calendar counts from mid-November 2026.

| Starts | Kept after it | Fees deducted | As now |
|---|---|---|---|
| All 205 | $5,400 | 15.0 (Feb 2028) / 21.4 (Aug 2028) | 16.0 / 24.9 |
| All 205 | $40,000 | 17.9 (May 2028) / 27.5 (Mar 2029) | 19.2 / 29.9 |
| Like yours (19) | $5,400 | 15.9 (Mar 2028) / 19.7 (Jul 2028) | 16.3 / 22.4 |
| Like yours (19) | $40,000 | 18.8 (Jun 2028) / 27.7 (Mar 2029) | 20.7 / 28.8 |

### Financing a $40,000 car inside the plan (Dec 15 2026; `fin_car.py` → `results_mnq_dec2/results_fin_car/`)

The car is financed at 6% (a top credit score), with evaluation fees deducted from your taxed payouts. The down payment
and every monthly payment come out of the business's spare cash. The grid has 36 setups: $4,000 / $8,000 / $16,000
down, 48 / 60 / 72 months, and $5,400 / $10,000 / $20,000 / $40,000 of cash left after the down payment. A setup is
safe when no payment drove the cash below $0 in any of the 205 starts.

**The safe setups that come earliest** (months: typical in the starts like yours):

| Setup | Payment | Spare cash needed | Car typically | 3-year cost |
|---|---|---|---|---|
| $4,000 down, 60 months, $10,000 left | $696 | $14,000 | month 13.8 (Jan 2028) | $45,759 |
| $16,000 down, 60 months, $5,400 left | $464 | $21,400 | month 14.7 (Feb 2028) | $43,839 |
| $16,000 down, 48 months, $5,400 left | $564 | $21,400 | month 14.7 (Feb 2028) | $43,055 |

- **The 3-year cost** is the typical business cash given up, counting the payments still owed after month 36. It is
  about the car plus its interest, so the payments didn't slow the plan's growth in the typical start.
- **Setups that fail:** $4,000 or $8,000 down with only $5,400 left ran short in 4 to 17 of the 205 starts. None of
  the starts like yours ran short.

### Reproduce

```bash
cd backtest/onr
FD=../../data_es   # NQFUT.npz, SPXUSD.npz and NQFUT_V.npz, as in "Your original MNQ file" -> Reproduce
O=results_mnq_dec2/results_startbig_car
ONR_OD_K=0.05 python3 -I startbig_car.py $FD $O 0.75        # after startbig.py's runs (above)
ONR_OD_K=0.05 python3 -I startbig_car.py $FD $O 0.75 keep
```

## Starting at 50K with your $3,000 (Dec 10 2026; `start50k3.py` → `results_mnq_dec2/results_start50k3/`)

You asked what happens if you start with 50K accounts. `startbig.py` (above) started at Lucid 50K + Topstep 50K with
$4,000 to $20,000. With your $3,000 the plan's own rule ($3,000 kept spare after every 50K purchase) buys no 50K
evaluation at first: the business buys 25K ones at full speed (one a firm a session) until it has $3,000 spare.
`start50k3.py` runs that, and the same start with the cushion lowered to $1,000 and to $0, so that the business opens
50K accounts at once. 0.75 tick, 205 starts, 36 months. "More pocket" counts the starts where the business ran dry
and the pocket started the ladder again, so you put in more than the start money.

| Start | You put in: typical / most | Year 1 (1 in 10 below) | Years 2 / 3 | 3 years (1 in 10 below) | Starts that needed more pocket | Broke |
|---|---|---|---|---|---|---|
| Your plan now ($3,000 pocket ladder) | $905 / $2,414 | $7,011 (-$762) | $111,847 / $147,032 | $238,845 ($152,247) | 0 above $3,000 | 3.4% |
| $3,000 in on day one, the plan's $3,000 cushion | $3,000 / $4,861 | $35,113 ($697) | $143,981 / $169,512 | $369,380 ($206,511) | 39 | 3.4% |
| $3,000 at 50K, $1,000 cushion | $3,000 / $4,962 | $32,669 ($488) | $144,569 / $168,153 | $386,265 ($195,342) | 62 | 17.1% |
| $3,000 at 50K, no cushion | $3,000 / $4,962 | $29,484 (-$361) | $134,450 / $160,375 | $376,715 ($168,684) | 76 | 8.8% |
| $4,000 at 50K (`startbig.py`) | $4,000 / $5,760 | $42,400 ($319) | $154,128 / $175,926 | $376,360 ($249,288) | 30 | 8.8% |
| $6,000 at 50K (`startbig.py`) | $6,000 / $6,905 | $57,842 (-$61) | $156,727 / $186,738 | $406,890 ($251,991) | 14 | 1.0% |
| $10,000 at 50K (`startbig.py`) | $10,000 / $10,000 | $74,099 ($297) | $169,311 / $179,132 | $423,618 ($275,186) | 0 | 0.0% |

**What it means for you:**
- With $3,000, opening 50K accounts at once made less and ran dry more often than keeping the plan's cushion: year 1
  $29,484 to $32,669 against $35,113, broke 8.8% to 17.1% against 3.4%.
- The plan's own rule with all $3,000 in on day one made five times your plan's year 1 ($35,113 against $7,011) at the
  same broke rate, because the business buys 25K accounts at full speed instead of one Lucid every 7 sessions. But all
  of the money is at risk from day one: the business's cash fell to $701 typically before the payouts caught up, and
  39 of the 205 starts (1 in 5) ran dry and needed more pocket money, up to $1,861 more ($4,861 in all). Your plan now
  never needed more than $2,414.
- 50K accounts from day one pay off from about $6,000 (1.0% broke) and needed no extra pocket from $10,000.

**Checks:** with the plan's cushion and $10,000, all 205 runs equal `startbig.py`'s "50K, $10,000" in every column;
the cash adds up in all 820 runs (to $2).

### Reproduce

```bash
cd backtest/onr
FD=../../data_es   # NQFUT.npz, SPXUSD.npz and NQFUT_V.npz, as in "Your original MNQ file" -> Reproduce
ONR_OD_K=0.05 python3 -I start50k3.py $FD results_mnq_dec2/results_start50k3 0.75   # after startbig.py's runs
```

## Starting with 2 Lucid 50K a month instead of 3 Lucid 25K (Dec 10 2026; `start50pace.py` → `results_mnq_dec2/results_start50pace/`)

You asked whether starting with 2 Lucid 50K evaluations a month beats 3 Lucid 25K. Your plan's pocket pays one Lucid
25K ($50.30) every 7 trading days, about 3 a month ($151). `start50pace.py` changes only that: one Lucid 50K (40% rule,
$88.20) every 10 or 11 trading days, 2 a month ($176), until the business has $2,000 after its first payout. Lucid's
size starts at 50K, so Topstep 25K comes once Lucid has 5 open at 50K, and Topstep 50K once there is also $3,000 spare.
3 Lucid 50K a month ($265) is shown for comparison. 0.75 tick, 205 starts, 36 months, after tax and after paying back
the pocket.

| Start | Pocket: typical / 1 in 10 above / most | Year 1 | Years 2 / 3 | 3 years (1 in 10 below) | Against your plan, start by start (3 years) | Broke |
|---|---|---|---|---|---|---|
| 3 Lucid 25K a month (your plan now) | $905 / $1,408 / $2,414 | $7,011 | $111,847 / $147,032 | $238,845 ($152,247) | - | 3.4% |
| 2 Lucid 50K a month, every 10 trading days | $970 / $1,764 / $2,999 | $3,414 | $86,670 / $130,129 | $212,289 ($130,684) | better in 66 of 205, median -$27,482 | 1.0% |
| 2 Lucid 50K a month, every 11 trading days | $882 / $1,588 / $3,616 | $3,161 | $91,341 / $131,823 | $208,869 ($119,911) | better in 68 of 205, median -$25,051 | 1.5% |
| 3 Lucid 50K a month, every 7 trading days | $1,058 / $2,470 / $2,646 | $4,888 | $107,996 / $148,239 | $246,916 ($154,740) | better in 93 of 205, median -$1,573 | 0.0% |

- 2 Lucid 50K a month made less than your plan in about 2 starts in 3: typically about $26,000 less over 3 years and
  about half the first year. It reached Topstep's 150K step later (month 14.0-14.2 against 12.7). It ran dry less
  often (1.0-1.5% against 3.4%), but in 2 starts its pocket went past $3,000 (up to $3,616).
- 3 Lucid 50K a month was about even with your plan (better in 93 of 205 starts) and never ran dry, but it takes about
  $265 a month from the pocket instead of $151.
- Your plan's 3 Lucid 25K a month stays.

**Checks:** the plan as it is equals `startbig.py`'s ladder (so `plan_orb.py`'s) in all 205 starts, every column;
every run's pocket money is a whole number of its starting evaluation's price (the pocket bought only that
evaluation); the cash adds up in all 820 runs (to $2).

### Reproduce

```bash
cd backtest/onr
FD=../../data_es   # NQFUT.npz, SPXUSD.npz and NQFUT_V.npz, as in "Your original MNQ file" -> Reproduce
ONR_OD_K=0.05 python3 -I start50pace.py $FD results_mnq_dec2/results_start50pace 0.75   # after startbig.py's runs
```

## Faster on about $200 a month (Dec 10 2026; `faster200.py` → `results_mnq_dec2/results_faster200/`)

You asked: "isn't it supposed to be faster? What are ways we can do it faster, with a budget of $200 a month?" 2 Lucid
50K a month was slower than your 3 Lucid 25K (*Starting with 2 Lucid 50K a month*, below) because your plan opens
Topstep only once Lucid has 5 accounts open, and fewer evaluations a month got there later: at month 9.3 typically
against 5.5, so Topstep's 150K step came at 14.0 against 12.7, and year 1's payouts were $16,367 against $25,706.
Speed comes from how many accounts are open, not their size. `faster200.py` tries six ways to open more accounts
sooner, each inside about $200 a month from your pocket, fixed before any result: more Lucid 25K a month; 2 Lucid 25K
and 1 Topstep 25K a month with Topstep open from day one; and each with the business at full speed once the pocket
phase ends (the plan's first-9-months pace, one Lucid every 7 sessions, off: one a firm a session whenever the business
has the plan's cash for it). The pocket phase is the plan's: until the business has $2,000 after its first payout.
0.75 tick, 205 starts, 36 months, after tax and after paying back the pocket.

| Way | Pocket a month | Pocket: typical / most | Year 1 | Years 2 / 3 | 3 years (1 in 10 below) | Against your plan, start by start (3 years) | First payout / Topstep opens / Topstep 150K (month) | Broke |
|---|---|---|---|---|---|---|---|---|
| Now: 3 Lucid 25K a month | about $151 | $905 / $2,414 | $7,011 | $111,847 / $147,032 | $238,845 ($152,247) | - | 2.2 / 5.5 / 12.7 | 3.4% |
| 4 Lucid 25K a month | $201.20 at most | $1,056 / $3,018 | $8,456 | $129,155 / $149,147 | $270,908 ($158,110) | better in 128 of 205, median $2,961 | 1.9 / 2.9 / 11.1 | 4.4% |
| Now, then full speed | about $151 | $604 / $2,364 | $2,167 | $56,667 / $146,817 | $199,151 ($103,578) | better in 91 of 205, median -$2,683 | 2.2 / 2.3 / 15.5 | 11.2% |
| 4 Lucid 25K a month, then full speed | $201.20 at most | $654 / $2,314 | $4,650 | $87,931 / $163,153 | $271,634 ($142,119) | better in 123 of 205, median $3,554 | 1.9 / 1.9 / 12.8 | 17.1% |
| 2 Lucid 25K + 1 Topstep 25K a month | $175.60 at most | $928 / $2,736 | $5,023 | $115,807 / $136,746 | $262,856 ($129,101) | better in 90 of 205, median -$482 | 2.0 / day one / 12.8 | 1.5% |
| 2 Lucid 25K + 1 Topstep 25K a month, then full speed | $175.60 at most | $677 / $2,332 | $2,624 | $73,221 / $148,850 | $204,678 ($119,717) | better in 88 of 205, median -$5,632 | 2.0 / day one / 15.4 | 11.7% |
| 2 Lucid 50K a month, then full speed | $176.40 at most | $617 / $2,558 | $4,308 | $96,182 / $146,170 | $254,215 ($134,375) | better in 97 of 205, median -$2,927 | 2.2 / 8.2 / 13.5 | 7.8% |

- **4 Lucid 25K a month (one every 5 trading days, at most 4 in a calendar month, $201.20) was the fastest way inside
  the budget.** Topstep opened at month 2.9 instead of 5.5 and its 150K step came at 11.1 instead of 12.7; year 1 made
  $8,456 against $7,011, and it beat your plan over 3 years in 128 of the 205 starts. It ran dry a little more often
  (4.4% against 3.4%), and 3 starts needed more than $3,000 from the pocket (up to $3,018).
- **Full speed after the pocket phase never helped:** the business spent its cash as fast as it came, its first year
  was smaller in every form, and it ran dry in 7.8% to 17.1% of starts (restarted in 33.7% to 55.6%). At best it
  matched the same pocket pace over 3 years (4 Lucid a month: $271,634 against $270,908, but 17.1% broke against
  4.4%). The plan's first-9-months pace is what keeps the business from running dry.
- **2 Lucid + 1 Topstep 25K a month** ran dry least (1.5%) but was about even with your plan over 3 years (better in
  90 of 205 starts) and smaller in year 1.
- The big jump in speed comes from money up front, not from the monthly pace: $3,000 in the business on day one made
  $35,113 in year 1 (*Starting at 50K with your $3,000*).

**Checks:** "now" equals `startbig.py`'s ladder (so `plan_orb.py`'s) in all 205 starts, every column; no calendar
month's pocket spending passed its way's budget in any run; the cash adds up in all 1,435 runs (to $2).

### Reproduce

```bash
cd backtest/onr
FD=../../data_es   # NQFUT.npz, SPXUSD.npz and NQFUT_V.npz, as in "Your original MNQ file" -> Reproduce
ONR_OD_K=0.05 python3 -I faster200.py $FD results_mnq_dec2/results_faster200 0.75   # after startbig.py's runs
```

## The McLaren: a used one for about $100,000 (Dec 10 2026; `startbig_car.py ... mclaren` → `results_mnq_dec2/results_startbig_car/summary_mclaren_slip0.75.csv`)

You asked whether there will ever be a time you can buy a McLaren, a cheap used one for about $100,000. On Dec 10
2026 the cheapest used McLaren, the MP4-12C, typically sold for about $92,000 at auction (the middle half of 22 sales
$81,400 to $116,038; dealer listings from $84,159, averaging $113,155), and a 570S for about $113,100 (Hypercars,
CarGurus). `startbig_car.py`'s mclaren mode buys a $100,000 car, and a $120,000 one (with sales tax and fees, or a
570S), out of the business by the same rule as the M240i above: the price is taken out the first session the
business's spare cash (after tax) reaches the price plus what it keeps (the plan's $5,400, or the safer $40,000).
0.75 tick, 205 starts, 36 months.

| Start | Car | Keeps after it | Bought within 3 years | Month bought: typical / 9 in 10 by / latest | Starts the car changed | Average change over 3 years | Worst | Broke |
|---|---|---|---|---|---|---|---|---|
| Your plan now ($3,000 ladder) | $100,000 | $5,400 | 203 of 205 | 22.4 / 31.6 / 35.4 | 57 | -$6,010 | -$127,274 | 3.4% |
| Your plan now ($3,000 ladder) | $100,000 | $40,000 | 191 of 205 | 24.3 / 32.8 / 36.0 | 3 | -$764 | -$73,713 | 3.4% |
| Your plan now ($3,000 ladder) | $120,000 | $5,400 | 199 of 205 | 23.5 / 32.8 / 35.8 | 62 | -$7,072 | -$119,506 | 3.4% |
| Your plan now ($3,000 ladder) | $120,000 | $40,000 | 186 of 205 | 24.9 / 34.2 / 36.0 | 3 | -$1,061 | -$96,116 | 3.4% |
| $10,000 at 50K | $100,000 | $5,400 | 205 of 205 | 13.3 / 20.5 / 28.4 | 56 | -$16,386 | -$185,732 | 0.0% |
| $10,000 at 50K | $100,000 | $40,000 | 205 of 205 | 15.4 / 22.2 / 29.7 | 16 | -$12,385 | -$185,732 | 0.0% |
| $10,000 at 50K | $120,000 | $5,400 | 205 of 205 | 14.8 / 21.8 / 29.5 | 48 | -$14,955 | -$162,096 | 0.0% |
| $10,000 at 50K | $120,000 | $40,000 | 205 of 205 | 17.0 / 25.7 / 34.0 | 5 | -$3,182 | -$151,637 | 0.0% |
| $20,000 at 150K | $100,000 | $5,400 | 205 of 205 | 9.5 / 18.8 / 25.6 | 28 | -$9,974 | -$203,515 | 0.0% |
| $20,000 at 150K | $100,000 | $40,000 | 205 of 205 | 12.3 / 20.1 / 27.2 | 0 | $0 | $0 | 0.0% |
| $20,000 at 150K | $120,000 | $5,400 | 205 of 205 | 10.9 / 19.9 / 27.0 | 31 | -$12,781 | -$215,994 | 0.0% |
| $20,000 at 150K | $120,000 | $40,000 | 205 of 205 | 13.1 / 21.3 / 28.3 | 6 | -$5,331 | -$209,810 | 0.0% |

- On your plan now, with $40,000 kept after it, the $100,000 car came at month 24.3 typically, and in 14 of the 205
  starts not within the 3 years (the $120,000 one: month 24.9, not within 3 years in 19).
- $10,000 at 50K: month 15.4 typically, though the purchase still changed 16 starts (worst -$185,732); $20,000 at
  150K: month 12.3, and keeping $40,000 left its runs exactly as they were in all 205 starts.
- With the plan's $5,400 the car came about 2 months sooner but changed the next years in 28 to 62 starts, by up to
  -$215,994.
- Caution: the cautious forecast (the strategy up to 30% weaker, `forecast2.py`) left your plan's business with a
  typical $99,438 after tax after 3 years, less than the $140,000 the car and its cushion need.

**Checks:** with each car every month before the purchase equals `startbig.py`'s run of the same start; the cash adds
up with the car taken out in all 2,460 runs (to $2). (The parity run with a price no start reaches is in the default
mode above.)

### Reproduce

```bash
cd backtest/onr
FD=../../data_es   # NQFUT.npz, SPXUSD.npz and NQFUT_V.npz, as in "Your original MNQ file" -> Reproduce
ONR_OD_K=0.05 python3 -I startbig_car.py $FD results_mnq_dec2/results_startbig_car 0.75 mclaren
```

## The very first evaluation of the best runs (Dec 10 2026; `first_eval.py` → `results_mnq_dec2/results_first_eval/`)

You asked what the very first evaluation looked like in the really good runs. `first_eval.py` replays the first
evaluation of each of your plan's 205 starts (the Lucid 25K on the 40% rule its pocket buys on the start session),
session by session with the plan's settings at 0.75 tick, and ranks the starts by the plan's 3 years after tax less the
pocket (`startbig.py`'s ladder).

| Runs | 3 years, typical | First evaluation passed | Sessions to pass / to fail, typical | First trade won |
|---|---|---|---|---|
| Best 21 (top tenth) | $492,841 | 9 of 21 (43%) | 7 / 6 | 15 of 21 |
| Middle 163 | $238,845 | 62 of 163 (38%) | 7 / 7 | 100 of 163 |
| Worst 21 (bottom tenth) | $130,660 | 8 of 21 (38%) | 6 / 5 | 15 of 21 |
| All 205 | $238,845 | 79 of 205 (39%) | 7 / 6 | 130 of 205 |

- **The first evaluation hardly told the good runs from the bad ones.** 12 of the 21 best runs failed theirs (out
  after -$117 to -$997, within 4 to 15 sessions), and the best runs passed it about as often as the worst. Starts
  whose first evaluation passed made $273,857 in 3 years typically against $221,248 (a difference of $52,609,
  permutation p 0.037): a small tilt, and the market behind both is the same.
- **What the best 21 shared was when they started:** all 21 started in 2020 (Jan 7 to Oct 7), so their first years
  ran through 2020-21.
- **The best run** (start Aug 12 2020, $565,078): four 09:35 drive trades, all won (+$497.00, +$35.25, +$332.25,
  +$397.50), passed on its 7th session with +$1,262.
- **The best run whose first evaluation failed** (start Feb 25 2020, $514,698, 3rd of 205): an overnight long +$495.00,
  an overnight long -$601.50, a 09:35 drive short -$394.63, then out with under $50 of room left (-$501.13); its
  first payout still came at month 2.3.

**Check:** the plan itself was run for every start with its evaluations recorded; its first evaluation's result,
number of sessions and final P&L equal the replay in all 205 starts.

### Reproduce

```bash
cd backtest/onr
FD=../../data_es   # NQFUT.npz, SPXUSD.npz and NQFUT_V.npz, as in "Your original MNQ file" -> Reproduce
ONR_OD_K=0.05 python3 -I first_eval.py $FD results_mnq_dec2/results_first_eval 0.75   # after startbig.py's runs
```

## How rough the ride is (Dec 10 2026; `rough_patches.py`, from saved results)

You asked whether this comes with a lot of emotional turmoil. The losing and the waiting in the saved results:
- **Most evaluations fail:** about 6 in 10 (Lucid 25K passed 41.2% / 43.6% in halves A / B, Lucid 50K 35.6% / 39.3%;
  *Round 13*), and 126 of the plan's 205 very first evaluations failed (*The very first evaluation of the best runs*).
  The plan buys 485 evaluations in 3 years typically (356 to 695).
- **Funded accounts: most trades lose, the winners are larger.** One 50K funded account won 1,045 of 2,619 trades
  (39.9%) from Dec 2019 to Nov 2026. By leg (`results_all_r14/trades.csv`): the pyramid won 28.5% of 1,295 trades,
  averaging +$314 against -$90; the IB 45.4% of 1,081, +$195 against -$125; the overnight trade 49.9% of 591, +$205
  against -$174.
- **Evaluations: the other way round, most trades win and the winners are smaller.** The evaluation trade at Lucid 25K
  won 57.4% of 968 drive trades, averaging +$432 against -$487 (typically +$497 against -$600: the 40% rule caps a
  day's gain near $500), and 54.2% of 443 overnight trades, +$336 against -$332.
- **Losing months:** that account lost money in 27 of 84 months (32%), at most 6 in a row; its worst month -$5,827,
  its best +$10,447 (+$162,294 in all).
- **The evaluation trade's streaks** (*Round 13*): the longest losing streak was 11 trades (-$3,502, from Apr 9 2026),
  and its longest dry stretch ran from Apr 21 2023 to Nov 21 2024, when Lucid 25K evaluations passed 36.2%.
- **Your plan's business** (205 starts, 0.75 tick, month ends): its money fell in 13 of 36 months typically (18 or
  more in 1 start in 10); it spent up to 9 months below its last high typically (12 or more in 1 in 10, 20 at worst);
  its biggest drop from a high was $18,134 typically ($50,522 or more in 1 in 10, $52,254 at worst).
- Nothing known at the start of a dry stretch or a losing streak predicted its length or depth (*Round 13*).
- **Now** (`flat_now.py`, your MNQ file with the sessions to Dec 3 2026 appended; every session to Nov 20 equals round
  14's trades): the evaluation trade made a new high on Nov 17 2026 and was $1,004 below it on Dec 3, 12 sessions
  later (+$499, -$600, +$499, +$499, -$600, +$499 on the sessions it traded after Nov 20). The funded book also made
  a new high on Nov 17 and was $716 below it on Nov 20. Half of the evaluation trade's dry stretches ended within 3
  sessions and 9 in 10 within 19 (*Round 13*).
- **To Dec 10 2026** (`append_yahoo.py`: Yahoo's free NQ=F / ES=F 5-minute bars appended after your files' last
  session, Dec 3): Dec 4 -$600, Dec 7 +$67.50, Dec 8 +$77.00, Dec 9 -$600 (the full loss you took), Dec 10 +$499.
  On Dec 10 the evaluation trade was $1,560 below its Nov 17 high, 17 sessions in. Of the 167 closed dry stretches
  since Dec 2019, 19 (11%) reached 17 sessions; of those, 11 ended within 30 sessions, 14 within 60, and 5 ran 100 or
  more (the longest 412, from Apr 21 2023). 17 of 167 went $1,560 or more below their high.
- **On your own NQ export to Dec 10** (`append_1m.py`: your `NASDAQ100_futures_1m_2026-12-04_2026-12-14.parquet`, which
  runs from Dec 3 18:00 to Dec 10 16:59 New York time, as 5-minute bars; the same conversion rebuilds your Nov 20 - Dec 3
  bars exactly; the S&P 500 input after Dec 3 is still Yahoo's ES=F): the same trades to the cent but Dec 7 (+$65.50)
  and Dec 8 (+$77.50), and on Dec 10 the evaluation trade is $1,562 below its Nov 17 high, 17 sessions in. Your bars
  and Yahoo's differ by 0.75 points typically (99% within 5.82).
- **Is it normal?** (`recent_check.py`, `pass_windows.py`, on that file) The last 10 sessions made +$339, in the middle
  of every 10-session window since Dec 2019 (51.9% did as badly or worse); the last 20 made -$531 (22.3% did as badly or
  worse). Lucid 25K evaluations started Oct 15 - Dec 10 passed 8 and failed 29 (4 still open): 21.6% against 42.6% for
  all finished evaluations before. 15.1% of 8-week windows since Dec 2019 passed as few or fewer, in 10 separate earlier
  periods (Nov 2020 - Feb 2021, Jul 2021, Nov 2021 - Feb 2022, Dec 2022, May - Aug 2023, Oct - Dec 2023, Feb 2024,
  Apr - May 2024, May 2025, Apr 2026). A Lucid 25K evaluation started Dec 1 (0.75 tick): -$600.38, +$499.00, -$600.38,
  -$293.62, out of room before Dec 8; one started Dec 10: +$499.00 on its first session.
- **Is the edge broken?** (asked Dec 11 2026) Nothing in the data says so yet, and a few weeks cannot say either way:
  the evaluation trade made a new all-time high on Nov 17 2026 and 2026 was up to Nov 20 (+$8,516; the funded book
  +$16,716); the dip since is ordinary by every measure above; on years nothing was tuned on (NQ futures Jan 2017 - Jun
  2019) Lucid 25K evaluations passed 40.45% and the pyramid, IB and ORB legs made money in all 3 years (the overnight
  trade lost: -$602 at 1 MNQ, 1 of 3 years up; *NQ futures before your MNQ file*); round 9's blind rebuild kept 79-93%
  of the daily Sharpe in 2024-26. A line drawn now, from the 167 closed dry stretches: 5 (3.0%) lasted 100 sessions or
  more and 7 (4.2%) went more than $3,000 below their high. Still below the Nov 17 high on Apr 9 2027 (the 100th
  session, counting sessions as the file does: Thanksgiving's short session is one; first written as Apr 12, which
  skipped it), or more than $3,000 below it before then, would be rarer than 97% of the history: the point to stop
  adding evaluations and rerun the tests.
- **Four wins in a row** (the evaluation trade's 1,411 trades, Dec 2019 - Nov 2026; 56.4% won, 40.5% won $400 or more,
  0.79 trades a session): 58 runs of 4 or more wins in a row (8.4 a year; the longest 16), any 4 trades in a row were all
  wins 10.2% of the time, and from a random trade the next such run was complete after 14 trades typically (9 in 10
  within 39). With every win $400 or more (what clears $1,562 in four trades): 27 runs (3.9 a year), 3.1% of 4-trade
  windows, typically 33 trades away (9 in 10 within 105).
- **Starting inside a dry stretch** (`start_in_dry.py`, your plan's 205 starts at 0.75 tick): 184 began below the
  evaluation trade's last high, so that is the usual case. The 131 that began 10 or more sessions into a dry stretch
  (as your first evaluation did, on Dec 1 2026) made $229,228 in 3 years typically against $295,659 for the other 74,
  but those 74 include 12 starts of 2020 that began at a high, the best years of the file; compared inside the same
  start year they made $40,055 more on average (permutation within years p 0.011: more in 2021 and 2023, a little
  less in 2020 and 2022). Year 1 $7,685 against $5,596; broke 3.8% against 2.7%; first evaluation passed 40% against
  36%. The 121 that began $1,000 or more below the high: $29,136 more inside the same year (p 0.058).
- **Waiting for the dry stretch to end before starting** (`wait_test.py`, your plan's 205 starts at 0.75 tick; the wait
  starts the same plan on the session after the evaluation trade passes its last high; both measured 36 months after
  the original start, every original start checked against `startbig.py`): of the 130 starts 10 or more sessions into
  a dry stretch, the wait lasted 2.8 months typically (1 in 10 longer than 15.5, the longest 18.4), and waiting made
  $168,596 by the same date typically against $230,017 for starting at once: more in 22 of 130 starts, $74,737 less on
  average (p < 0.001). Year 1 $1,860 against $7,662. It did avoid every run-dry: 0.0% broke against 3.8%. Over every
  start: $57,694 less on average, more in 38 of 205; starts $1,000 or more below the high: $83,991 less, more in 16 of
  121, broke 0.0% against 3.3%.
- **Smaller evaluation trades** (`eval_risk.py`; risk x0.75 / x0.5 scales the bracket's $600 stop cap and its target
  cap): Lucid 25K evaluations started on every session passed 42.5% / 39.0% / 44.3% (x1 / x0.75 / x0.5), lasted 7 / 11
  / 21 sessions to pass and 6 / 9 / 17 to fail, and were over within 5 sessions 37.0% / 13.2% / 1.4% of the time. In
  your plan, x0.5 on every evaluation made $43,904 in 3 years typically against $238,845 (20.5% broke; Topstep's
  Combines pay a monthly fee, so longer evaluations cost more); on Lucid's evaluations only (a follow-up written after
  those results) x0.75 made $178,036 and x0.5 $146,279 (17.6% broke). Not adopted.
- **When it ends:** of the 19 earlier dry stretches that lasted 17 sessions, 6 ended by session 25 (Dec 22 2026 for
  this one), 11 by session 30 (Dec 30), 12 by 40 (Jan 14 2027), 14 by 60 (Feb 11) and 5 lasted 100 or more (lengths 18,
  18, 21, 25, 25, 25, 26, 26, 27, 28, 28, 34, 45, 59, 100, 101, 108, 148, 412).
- **How far Yahoo's bars can be trusted:** where both exist (Nov 20 to Dec 3), 6 of the 8 sessions gave the same
  evaluation trade on Yahoo's bars as on yours. The two that did not: Nov 27 (Yahoo lacks most of the Thanksgiving
  half day's bars: 43 against 159) and Dec 1 (-$12 against -$600: one midnight bar differs by about 20 points, enough
  to decide a stop). Built from your files to Nov 20 and Yahoo after, Dec 10 is $1,970 below the high, 16 sessions in.

```bash
cd backtest/onr
python3 -I rough_patches.py results_mnq_dec2 0.75
ONR_OD_K=0.05 python3 -I flat_now.py ../../data_dec results_mnq_dec2/results_all_r14/trades.csv   # the file to Dec 3
# to Dec 10: Yahoo's chart JSON for NQ=F and ES=F (interval=5m, range=1mo) saved as NQ_5m.json / ES_5m.json in YDIR
python3 -I append_yahoo.py ../../data_dec YDIR ../../data_dec10
ONR_OD_K=0.05 python3 -I flat_now.py ../../data_dec10 results_mnq_dec2/results_all_r14/trades.csv
# your NQ export to Dec 10 in place of Yahoo's NQ (the S&P 500 input stays Yahoo's): check the conversion, append
python3 -I append_1m.py check NASDAQ100_futures_1m_2026-11-20_2026-12-04.parquet ../../data_dec/NQ_new.npz
python3 -I append_1m.py append ../../data_dec NASDAQ100_futures_1m_2026-12-04_2026-12-14.parquet ../../data_dec10u
cp ../../data_dec10/SPXUSD.npz ../../data_dec10u/
for s in flat_now.py recent_check.py pass_windows.py; do ONR_OD_K=0.05 python3 -I $s ../../data_dec10u $( [ $s = flat_now.py ] && echo results_mnq_dec2/results_all_r14/trades.csv ); done
```

## The M240i on a loan (Dec 11 2026; `car_loan.py` → `results_mnq_dec2/results_car_loan/`)

You asked how long it would take with a down payment and monthly payments instead of paying cash. `car_loan.py` buys
the $45,000 M240i (*The car*, above) on a 60-month loan out of the business: the down payment leaves the first session
the business's spare cash (after tax) covers it plus what it keeps, then a payment every 30.44 days; when the business
cannot cover a payment your pocket pays the rest. Rate 13.95% a year (Experian's Q3 2026 average for used cars at
credit scores 601-660): $929.69 a month with $5,000 down, $813.48 with $10,000 down. Fixed before any result: $5,000
or $10,000 down; kept after the down payment the plan's $5,400, a year of payments ($11,156 / $9,762) or $40,000. 0.75
tick, 205 starts, 36 months. "Change over 3 years" is the business's cash at month 36 plus the down payment and the
payments it made, against the same start with no car: what the car cost the plan beyond the money that went into it.

| Start | Down | Kept after it | Month bought: typical / 9 in 10 by / latest | Starts where your pocket paid | Change over 3 years: average | Worst | Broke (no car) |
|---|---|---|---|---|---|---|---|
| Your plan now | $5,000 | the plan's $5,400 | 11.8 / 18.3 / 24.9 | 26 (up to $8,009) | -$41,230 | -$289,157 | 9.3% (3.4%) |
| Your plan now | $5,000 | a year of payments | 13.4 / 20.5 / 27.1 | 7 (up to $3,962) | -$12,875 | -$179,801 | 3.9% (3.4%) |
| Your plan now | $5,000 | $40,000 | 17.0 / 27.3 / 32.9 | 0 | -$4,650 | -$180,423 | 3.4% (3.4%) |
| Your plan now | $10,000 | the plan's $5,400 | 13.3 / 20.5 / 27.1 | 10 (up to $5,272) | -$26,202 | -$248,059 | 4.9% (3.4%) |
| Your plan now | $10,000 | a year of payments | 14.3 / 21.5 / 28.3 | 6 (up to $3,167) | -$10,594 | -$192,042 | 3.9% (3.4%) |
| Your plan now | $10,000 | $40,000 | 17.5 / 27.8 / 33.1 | 0 | -$5,131 | -$173,413 | 3.4% (3.4%) |
| $10,000 at 50K | $5,000 | the plan's $5,400 | 3.2 / 10.3 / 15.9 | 12 (up to $6,743) | -$23,309 | -$285,852 | 1.5% (0.0%) |
| $10,000 at 50K | $5,000 | a year of payments | 4.1 / 11.4 / 19.2 | 8 (up to $1,269) | -$13,733 | -$285,852 | 0.0% (0.0%) |
| $10,000 at 50K | $5,000 | $40,000 | 8.1 / 15.4 / 22.4 | 0 | -$4,993 | -$282,081 | 0.0% (0.0%) |
| $10,000 at 50K | $10,000 | the plan's $5,400 | 3.9 / 11.0 / 19.2 | 10 (up to $2,049) | -$24,836 | -$322,017 | 0.0% (0.0%) |
| $10,000 at 50K | $10,000 | a year of payments | 4.4 / 12.0 / 19.5 | 7 (up to $1,020) | -$16,441 | -$301,646 | 0.0% (0.0%) |
| $10,000 at 50K | $10,000 | $40,000 | 8.7 / 15.7 / 22.4 | 0 | -$5,677 | -$296,107 | 0.0% (0.0%) |
| $20,000 at 150K | $5,000 | the plan's $5,400 | 0.0 / 0.0 / 0.0 | 57 (up to $12,323) | -$72,347 | -$433,411 | 17.6% (0.0%) |
| $20,000 at 150K | $5,000 | a year of payments | 0.0 / 0.0 / 0.0 | 57 (up to $12,323) | -$72,347 | -$433,411 | 17.6% (0.0%) |
| $20,000 at 150K | $5,000 | $40,000 | 4.7 / 14.9 / 23.3 | 0 | -$4,663 | -$236,461 | 0.0% (0.0%) |
| $20,000 at 150K | $10,000 | the plan's $5,400 | 0.0 / 0.0 / 0.0 | 76 (up to $10,355) | -$109,322 | -$429,217 | 16.1% (0.0%) |
| $20,000 at 150K | $10,000 | a year of payments | 2.4 / 11.1 / 21.0 | 5 (up to $2,617) | -$16,301 | -$219,220 | 1.0% (0.0%) |
| $20,000 at 150K | $10,000 | $40,000 | 5.5 / 15.9 / 23.3 | 0 | -$4,992 | -$286,754 | 0.0% (0.0%) |

- On your plan now, the safe way (keep $40,000 after the down payment) buys it at month 17.0 to 17.5 typically, against
  20.5 paying cash with $40,000 kept: about 3 months sooner. No start needed your pocket for a payment, and the broke
  rate was unchanged.
- Keeping a year of payments buys it at month 13.4 to 14.3, but in 6 or 7 starts the business could not cover a
  payment (your pocket paid up to $3,962), the plan made about $11,000 to $13,000 less on average, and 3.9% went broke
  against 3.4%.
- Buying as soon as the down payment and $5,400 are there is the worst: 26 starts needed your pocket (up to $8,009) and
  9.3% went broke with $5,000 down. With $20,000 at 150K, that rule and the year-of-payments rule with $5,000 down both
  buy on day one out of the start money itself (17.6% broke).
- The monthly payment for $40,000 over 60 months at Experian's Q3 2026 used-car averages: $780.03 (6.36%, scores
  781+), $827.43 (8.85%, 661-780), $929.69 (13.95%, 601-660), $1,038.50 (19.04%, 501-600); with $10,000 down $682.52,
  $724.00, $813.48 and $908.69. Interest over the 5 years at 13.95% with $5,000 down: $15,781.

**Checks:** with a down payment no start reaches, all 615 runs equal `startbig.py`'s; with each loan every month
before the down payment equals `startbig.py`'s run; the cash adds up in all 4,305 runs (to $2).

### Reproduce

```bash
cd backtest/onr
FD=../../data_es   # NQFUT.npz, SPXUSD.npz and NQFUT_V.npz, as in "Your original MNQ file" -> Reproduce
ONR_OD_K=0.05 python3 -I car_loan.py $FD results_mnq_dec2/results_car_loan 0.75   # after startbig.py's runs
```

## What-if: give up an evaluation whose first trade is a full loss (Dec 15 2026; `giveup_whatif.py` → `results_mnq_dec2/results_giveup/`)

You asked, out of curiosity, what happens if an evaluation that opens with a full loss is replaced at once. An
evaluation like that still passes about 1 time in 5. In this what-if it is counted as failed right after that trade, and
the plan buys a replacement under its own rules (information only).

**The race** (your Lucid 25K Flex evaluation; pass rate / passes per 100 sessions in one slot / evaluations bought per
pass):

| Period | As now | Give up and replace |
|---|---|---|
| MNQ 2019-22 | 40.9% / 6.44 / 2.37 | 35.7% / 6.70 / 2.64 |
| MNQ 2022-26 | 43.6% / 6.69 / 2.22 | 38.5% / 7.37 / 2.50 |
| NQ 2017-19 | 40.1% / 6.26 / 2.17 | 36.6% / 6.09 / 2.38 |
| CFD 2011-16 | 39.7% / 4.97 / 2.65 | 35.5% / 5.70 / 2.96 |

A slot passes a little faster in three of the four periods, but each pass costs about 11% more in evaluations ($14 more
at $50.30 each).

**Your plan** (startbig's ladder, 205 starts, the rule in every evaluation):

| | As now | Give up and replace |
|---|---|---|
| Typical 3 years | $238,845 | $148,254 |
| Year 1 | $7,011 | $3,498 |
| Broke | 3.4% | 3.9% |
| Spent on evaluations | $88,974 | $98,053 |

Start by start, giving up made more money in only 22 of 205 starts, with a median of −$71,839. Money, not the number of
accounts, limits what the plan can buy, so a given-up evaluation is often not replaced at once. Its 1-in-5 chance is
simply lost, and at 150K that chance is expensive.

**Checks:** with the rule off, every evaluation equals `account.run_eval`, and the plan as now equals startbig's ladder
in every column.

## Round 58: the funded drive as a simple bracket (Dec 17 2026; `PREREG_R58.md`, `r58_bracket.py` → `results_mnq_dec2/results_r58/`)

You asked for a simpler funded account. The simple drive uses the same entry, contracts and 0.35 ADR first stop as the
pyramid, but no add and no trailing: a fixed target, else out at 16:00. It ran on the data rebuilt on Dec 17 from your
1-minute exports (`rebuild_1m.py`); the older CFD and 2017-19 folders didn't survive a move to a new machine.

**Corrected Dec 22 2026:** the first rebuild had left the S&P's contract changes before Dec 2022 in. The tables are from the
corrected data (`results_audit/r58_rerun_corrected_data.txt`); the verdict is the same.

**Per trade at 1 MNQ** (ADR units: average / Sharpe):

| | Pyramid | Target 0.5 | Target 0.7 | Target 1.0 |
|---|---|---|---|---|
| Nov 2018 - Nov 2022 (552 drives) | +0.049 / 1.74 | +0.007 / 0.27 | +0.017 / 0.59 | +0.034 / 1.08 |
| Dec 2022 - Nov 2026 (758 drives) | +0.053 / 1.76 | +0.034 / 1.35 | +0.033 / 1.17 | +0.042 / 1.36 |

**Your plan** (startbig's ladder, 205 starts, every funded account):

| Drive | Typical 3 years | More in | Median change | Broke | Year 1 |
|---|---|---|---|---|---|
| Pyramid (as now) | $283,950 | – | – | 2.0% | $6,551 |
| Target 0.5 | $128,336 | 19 of 205 | −$176,985 | 18.0% | $1,033 |
| **Target 0.7 (decides)** | **$81,435** | **8 of 205** | **−$209,578** | **12.7%** | **−$61** |
| Target 1.0 | $126,658 | 38 of 205 | −$146,739 | 6.8% | $2,022 |

**Result: it fails; the pyramid stays.** The pyramid's second contract and trailing stop catch the rare big trend days.
About 12 a year make more than the drive's whole profit, and a fixed target cuts them off.

**Check:** every simple-drive exit, walked again bar by bar, agrees with `engine.bracket_exit` (3,930 trades).

## Round 57: no 09:35 drive in a pullback (Dec 14 2026; `PREREG_R57.md`, `r57_pullback.py` → `results_mnq_dec2/results_r57/`)

**Why:** in round 47's follow-up 4, the evaluation's drive averaged about $0 a trade on your MNQ file when the S&P was
5% or more below its 60-session high, against +$52 to +$61 in smaller dips. That idea came from the MNQ file, so only
the years it hadn't seen decide: the Nasdaq-100 CFD 2011-16 and NQ futures 2017-19. The MNQ file is shown for
information only.

**The rule:** on a pullback session (the S&P's last close at least 5% below its highest of the last 60 sessions), the
09:35 drive isn't traded. That is 15-20% of sessions. The overnight trade and everything else stay the same.

**Arm E, the evaluations.** The race for your Lucid 25K Flex evaluation, as in rounds 36-37 (pass rate / passes per
100 sessions of chained evaluations):

| Period | As now | No drive in a pullback | Score (1.05 needed) |
|---|---|---|---|
| CFD 2011-16 (decides) | 39.68% / 4.969 | 37.05% / 4.637 | 0.871, fails |
| NQ 2017-19 (decides) | 40.13% / 6.255 | 41.88% / 5.293 | 0.883, fails |
| MNQ 2019-22 (information) | 40.94% / 6.439 | 46.19% / 5.443 | 0.954 |
| MNQ 2022-26 (information) | 43.61% / 6.690 | 46.28% / 6.453 | 1.024 |

**Arm F, the funded drive with its pyramid,** per trade at 1 MNQ (ADR units, costs in):

| Period | In a pullback | Other sessions |
|---|---|---|
| CFD 2011-16 (decides) | −0.016 (149 trades) | +0.024 (873) |
| NQ 2017-19 (decides) | +0.001 (87) | +0.022 (358) |
| MNQ 2019-22 (information) | +0.040 (179) | +0.047 (378) |
| MNQ 2022-26 (information) | +0.018 (82) | +0.056 (675) |

The decision needed the pooled CFD + NQ figures: the pullback drives averaged −0.010 (236 trades), and the Welch t of
the other drives minus the pullback drives was +1.18, where 2.0 was needed.

**Result: neither arm passes, so nothing goes to your plan and nothing changes.**

**What it shows:**
- **In the evaluations, skipping the drive slows them down.** They pass a little more often in three of four periods,
  but sitting out 15-20% of sessions costs more time than the better pass rate saves. Passes per 100 sessions fell by
  3.5% to 15.5% in all four periods.
- **In the funded accounts, the drive really is weaker in pullbacks, but not reliably enough to drop.** It was weaker
  in all four periods, but on the untouched years the gap is within chance. On your MNQ file the drive still made money
  in pullbacks, so skipping it would have given that up.

**Checks:**
- The drawdowns were computed again from the raw S&P bars on 150 random sessions.
- On all 300 pullback sessions with a drive and no overnight trade, an evaluation with the rule took no trade and one
  without it traded.
- As now reproduces round 37's race in all four periods.

## The broken-meter (Dec 14 2026; `MONITOR.md`, `broken_monitor.py` → `results_mnq_dec2/results_monitor/`)

You didn't want to wait weeks, months or years to learn whether the strategy is broken. No test can know in days: the
edge on a typical day is small next to the day's noise. What can be done is to use every session's evidence, the day
it comes, against a stop line fixed in advance (`MONITOR.md`, committed before the meter was run).

**What carries the most evidence per session** (Dec 2019 to Nov 20 2026). The figure is the average number needed to
tell "as backtested" from "no edge" with 90% confidence either way:

| Measure | Needed on average |
|---|---|
| The book's daily result (3 legs) | 255 sessions |
| The evaluation trade | 541 trades |
| The drive's signal strength × the rest of the day | 674 sessions |
| The overnight score × the night's move | 1,504 sessions |

**The meter:**
- **What it watches:** the book's daily result (3 legs at 1 MNQ, costs in, ADR units).
- **How it moves:** it goes up on days below half the backtest's average day and down on better days, and never
  below 0 (Page's CUSUM).
- **The stop line, 2.203:** it is set so that a working strategy trips it once every 5 years on average (14% chance
  in any one year). This was measured by resampling the backtest's own days in 20-session blocks.
- **If the line is reached:** stop buying evaluations, and recheck everything.

**How fast it catches a break** (2,000 resampled paths each):

| If... | Median sessions to the line | 90% within |
|---|---|---|
| the edge is gone (every day lower by the average day) | 177 (about 8 months) | 405 |
| the strategy has turned into a loser (every day lower by twice the average day) | 87 (about 4 months) | 154 |

**Now (Nov 23 to Dec 30, 27 sessions; from Dec 11 on Yahoo's bars, provisional; `meter_update.py`):**
- The book made +5.62 ADR units: +0.208 a session, against +0.065 in the backtest. +3.09 of it came on Dec 17.
- The meter stood at 0.321 on Dec 14 and 0.452 on Dec 16, fell to 0 on Dec 17 and is at 0 again after Dec 30, so keep going. (Until the evening of Dec 30 the session of Dec 14 had two contracts in it: 0.375, 0.505 and +5.54 were said before.)
- The evaluation's 16 trades to Dec 14 lost $2,219. The three since then made +$1,227 (Dec 15 to 17; no trade on Dec 18
  and 21).

**Checks:**
- The book's daily results on the updated file equal the research data's on all 1,789 sessions to Nov 20.
- The meter was computed again with plain arithmetic.
- The false-alarm time has a resampling error of 26 sessions, and the detection medians have 95% ranges of 168-183 and
  85-89.

**To update it**, rerun `broken_monitor.py` on the file with the newest sessions appended.

## Round 56: ONR's trades by signal strength (Dec 14 2026; `PREREG_R56.md`, `r56_strength.py`, `r56_plan.py` → `results_mnq_dec2/results_r56/`)

You asked for better ONR trades. Earlier rounds already tried stops, exits, entry timing, filters and sizing by account
state. This round asks something new: **does each leg's edge grow with the strength of its own signal?** If it does,
weak signals could be skipped or strong ones sized up.

The legs are round 44's, at 1 MNQ with Lucid's commission and a tick a fill. Results are in ADR units per trade.
- **Overnight trade:** strength = |score| at 18:10.
- **09:35 drive:** strength = |first 5 minutes' move| / ADR.
- **IB breakout:** strength = narrowness (a smaller IB range / ADR counts as stronger).

### Step 1: does strength matter?

In each period the leg's trades are split into thirds by strength. A leg passes if the strong third beats the weak
third in all four periods, and the pooled Welch t is at least 2.0.

Each cell shows the weak third's mean → the strong third's mean:

| Leg | CFD 2011-16 | NQ 2017-19 | MNQ 2019-22 | MNQ 2023-26 | Pooled t | Passes |
|---|---|---|---|---|---|---|
| Overnight trade | −0.002 → +0.035 | −0.127 → +0.060 | −0.022 → +0.098 | +0.024 → +0.039 | +2.52 | yes |
| 09:35 drive | −0.002 → +0.021 | −0.027 → +0.100 | +0.095 → +0.036 | −0.005 → +0.063 | +1.64 | no |
| IB breakout | +0.018 → −0.025 | +0.000 → +0.002 | +0.054 → −0.018 | +0.066 → +0.027 | −2.63 | no |

- **Only the overnight trade passes.** A higher |score| means a better trade in every period.
- **The drive fails** in 2019-22, where the weak third did best.
- **For the IB, narrow ranges did worse,** the opposite of the narrow-range idea. That direction was not the one
  tested, so it is information only.

### Step 2: the overnight trade by strength in your plan

The thirds' cut points were fixed from the trades of CFD 2011-16 and NQ 2017-19 (to June 2019): weak ≤ 0.856 < middle
≤ 1.086 < strong. Two versions ran in every funded account of your plan (startbig's ladder, 205 starts, 36 months). The
evaluations are unchanged.
- **V1:** skip the weak third.
- **V2:** 0.5× contracts on the weak third, 1× on the middle, 1.5× on the strong. Contracts are rounded, at least 1, at
  most the account's maximum, and inside the day's risk room. A strong trade that doesn't fit at 1.5× takes the most
  contracts that fit, never fewer than the plan's own size.

| Version | Typical 3 years | More in | Median change | First / second half of starts | Broke | Year 1 | Plan rule 3 |
|---|---|---|---|---|---|---|---|
| As now | $238,845 | – | – | – | 3.4% | $7,011 | – |
| V1: skip the weak third | $222,858 | 94 of 205 | −$11,554 | +$9,184 / −$26,117 | 3.4% | $7,273 | fails |
| V2: size by strength | $235,471 | 65 of 205 | −$24,104 | −$51,131 / −$15,233 | 4.9% | $5,441 | fails |

**Result: neither version passes, and the overnight trade stays as it is.**

**Why the per-trade edge doesn't turn into money.** With the fixed cut points, the 2019-26 overnight trades split
like this (mean per trade, number of trades):

| Overnight trades | Weak | Middle | Strong |
|---|---|---|---|
| 2019-22 | −0.055 (66) | +0.023 (91) | +0.095 (109) |
| 2023-26 | +0.013 (104) | +0.006 (117) | +0.032 (104) |

- **The weak third made money in 2023-26.** Skipping it helps the early starts, but the plan makes most of its money
  in the later years, when the business is biggest. This fits V1 gaining in the first half of the starts and losing
  in the second.
- **The strong third's edge in 2023-26 is small** (+0.032 ADR units a trade). Each extra contract still
  risks a 0.5 ADR stop. In accounts with a drawdown limit, V2's bigger strong trades blow up more accounts: broke
  rises from 3.4% to 4.9%.

**Checks:**
- Each leg's results equal round 44's published legs on all 11,922 leg-sessions of the four periods, and round 44's
  per-leg Sharpes are reproduced.
- The strength was computed again in plain Python from the raw bars on 600 random trades (50 per leg and period). The
  overnight score was rebuilt from the S&P bars (the 14 features of the last full session), and the ADR from the
  traded market's bars.
- The pooled Welch t was computed again with plain sums from the saved trades (`trades.csv`).
- The plan as now, and the new account class with its rule switched off, equal startbig's ladder in every column for
  all 205 starts.
- The versions' contract rule, written again separately, agrees on 661,920 cases.

## Round 55: rules driven by non-price information (Dec 14 2026; `PREREG_R55.md`, `r55_nonprice.py` → `results_mnq_dec2/results_r55/`)

You asked for rules that are not price patterns. 126 rules take their signal from outside the traded market's bars,
each in a day window and an 18:05-16:40 session window:

| Family | Information | Rules |
|---|---|---|
| Options market | Cboe's VIX / VIX3M term structure (calm or inverted), VIX9D / VIX, VVIX spikes, SKEW extremes | 44 |
| Positioning | CFTC: leveraged funds' net share of open interest (contrarian), asset managers' weekly flow (with it), managed money in gold and crude (contrarian) | 24 |
| Rates, credit, dollar | Yahoo: the 10-year yield's daily move, HYG's move, the dollar index's move | 28 |
| Bitcoin's weekend | Friday's to Sunday's close, the same side on Monday | 6 |
| Scheduled flows | Options-expiration week and the week after, triple witching, roll week, VIX expiration day, quarter-end | 24 |

Each rule was judged on 2011-18 against a luck filter computed from all 126: t ≥ 3.0 and above the random-sign
maximum's 95th percentile, which came to 3.19. Only survivors would have been tested once on 2019-26. FRED could not be
reached from here, so Yahoo's daily series stand in for the rates, credit and dollar data.

**Result: no rule passes, and nothing is tested.** Only 2 of the 126 reach design t ≥ 2, and the best is +2.05.

The closest rules, for information only:

| Rule | Design t (2011-18) | Test t (2019-26) | 2019-22 / 2023-26 (ADR units) |
|---|---|---|---|
| Leveraged funds' Nasdaq position at a 3-year extreme, contrarian (session) | +2.05 | +0.52 | +10.7 / −0.1 |
| Calm VIX term structure (VIX / VIX3M < 0.9), long the Nasdaq (session) | +2.01 | +0.02 | +10.6 / −10.0 |
| Calm VIX term structure (< 0.8), long the Nasdaq (day) | +1.68 | +1.19 | +6.8 / −1.2 |
| HYG down or up 1%, same side on the Nasdaq (day) | +1.56 | −0.11 | −0.2 / −0.5 |
| Managed money in gold at an extreme, contrarian (day) | +1.46 | +0.90 | −2.3 / +18.7 |
| Triple-witching week, long the S&P (day) | +1.11 | −0.97 | −5.9 / −4.2 |
| Bitcoin's weekend, Nasdaq on Monday (best of six) | −0.01 | −0.05 | −0.2 / −0.2 |

**What it shows.**
- **This kind of information doesn't produce a stable edge.** It is public, slow (daily or weekly) and widely
  watched. The edges are small, and none holds on both sides of 2019.
- **Bitcoin's weekend says nothing about Monday's index session.**
- **The scheduled-flow effects** (expiration weeks, roll, quarter-end) are not there after costs.

**Checks:**
- The CFTC reports are parsed with no gap over 21 days: 856 weeks for the S&P and Nasdaq, 884 for gold and crude.
- The signals each session uses, looked up again with plain loops, agree on 503 random session-rule pairs: the Cboe
  ratio, the COT rank, the yield and dollar moves, Bitcoin's weekend and the expiration week.
- 3,801 trades of each family's best rule are walked again by round 40's exit rule.

## Round 54: the strategy factory, 600 mechanisms on 6 markets (Dec 14 2026; `PREREG_R54.md`, `r54_factory.py` → `results_mnq_dec2/results_r54/`)

You pointed out that about 30 strategy families is narrow, and that most researchers try hundreds of mechanisms. This
round builds them from building blocks:
- **25 entries:**
  - 5 breakouts: the first 30 and 60 minutes, the previous day, the overnight range and the Asian range;
  - 3 first-touch fades;
  - gap, overnight-move, morning, midday and previous-day continuation and reversal;
  - the 20-day trend;
  - the 2-day RSI;
  - close location;
  - opening outside the previous range, continuation and fade;
  - a cross-market overnight signal.
- **6 conditions:** any day, high or low volatility, up- or down-trend, after an NR4.
- **4 exits:** the day end with no stop, the same with a 0.25 ADR stop, a stop and a 0.5 ADR target, or out at the cut.

That makes 600 mechanisms on each of the Nasdaq, S&P, gold, crude, euro and pound: 3,600 tests, with Lucid's costs on
round 40's 1-minute data. One luck filter covers all of them.

**Result: nothing passes, and nothing is tested.**
- **The filter needed 4.05,** the 95th percentile of the largest t when every session's result gets a random sign.
- **The best design t was +2.87.**
- **Only 11 of 3,600 mechanisms reached t ≥ 2,** and none reached 3. Luck alone would give about 82 and 5. Trading
  costs push almost every simple mechanism below zero, so the whole spread of results sits under what chance would
  give.

The 20 best are in `decision.txt`, all mechanisms in `mechanisms.csv`. The ones that stayed positive after 2019
(information only):

| Mechanism | Design t (2011-18) | Test t (2019-26) | 2019-22 / 2023-26 (ADR units) |
|---|---|---|---|
| Nasdaq: morning momentum, high volatility, 0.25 ADR stop | +2.59 | +1.38 | +12.3 / +3.9 |
| Nasdaq: morning momentum, high volatility, stop and target | +1.77 | +1.92 | +11.6 / +7.7 |
| Gold: Asian-range breakout, any day, out at the day end | +2.33 | +1.39 | +18.9 / +25.4 |

**What it shows.**
- **Nasdaq morning momentum** is the one family that keeps coming back across rounds 7, 19, 40, 51 and here. ONR's
  09:35 drive and the noise area already trade it.
- **Gold's Asian-range breakout** is positive on both sides of 2019, but far from significant.
- **The cost of trading is the main obstacle.** With realistic costs, a simple rule has to clear about 2-3 ticks a
  trade before it can show an edge. Almost none of 3,600 do on these markets.

**Checks:**
- The ranges, the gap, the 20-day average, the 2-day RSI, NR4 and the volatility median, written again in plain
  Python, agree on 50 random sessions of every market.
- The vectorised t equals round 40's `tstat` on 50 random mechanisms.
- 57,342 trades of 30 random mechanisms are walked again by round 40's exit rule.

## Round 53: eight strategy families never coded here (Dec 14 2026; `PREREG_R53.md`, `r53_new.py`, `fomc_dates_2011_2016.txt` → `results_mnq_dec2/results_r53/`)

You asked for a strategy we haven't coded. Eight families from papers and classic trading books, none of them in
rounds 1-52, 305 settings in all:
1. pre-FOMC drift;
2. pre-holiday drift;
3. month-end rebalancing;
4. the London-open breakout;
5. narrow-range and inside-day breakouts;
6. intraday periodicity;
7. volatility-spike reversal (Cboe's VIX and VXN);
8. Nasdaq-S&P spread reversion.

They run on round 40's 1-minute data (Nasdaq, S&P, gold, crude, euro, pound) with Lucid's costs. Each setting is
judged on 2011-18 by round 40's family-wise guard: t ≥ 3.0 and above the random-sign maximum's 95th percentile, which
came to 3.54. Only survivors would have been tested once on 2019-26.

**Result: the best design t of all 305 settings is +2.50, so nothing passes and nothing is tested.** Each family's best
2011-18 setting, with its 2019-26 figures for information only:

| Family | Best 2011-18 setting | Design t | Test t | 2019-22 / 2023-26 (ADR units) |
|---|---|---|---|---|
| Pre-FOMC drift (Lucca & Moench 2015) | Nasdaq, long from 18:05 the evening before to 13:55 | +0.15 | +2.11 | +4.8 / +4.4 |
| Pre-holiday drift (Ariel 1990) | Nasdaq, 09:30 to 16:40 | +1.43 | +0.09 | +3.6 / −3.2 |
| Month-end rebalancing (Harvey et al. 2025) | Nasdaq, last session, against a 2%+ month | +2.50 | +0.57 | −2.1 / +5.5 |
| London-open breakout | Gold, 03:00-09:30 orders, stop at the range | +2.02 | +0.74 | +9.0 / +10.7 |
| Narrow-range / inside-day breakout (Crabel 1990) | Gold, inside day, 5-minute range | +1.34 | −0.45 | +3.6 / −6.4 |
| Intraday periodicity (Heston et al. 2010) | Crude, 12:00 half-hour, 20 sessions | −1.85 | −4.28 | −17.3 / −19.3 |
| Volatility-spike reversal | Nasdaq, VXN up 10%+, 18:05 to 16:40 | +1.47 | +0.91 | +3.1 / +6.7 |
| Nasdaq-S&P spread reversion (pairs trading) | Every 30 minutes, z 2.5 | −3.71 | −2.14 | −6.4 / −0.6 |

**What it shows:**
- **Pre-FOMC drift** did nothing on 2011-18 and made money on 2019-26, at only 8 trades a year. An edge that comes and
  goes like that doesn't pass.
- **The London breakout on gold and the volatility-spike reversal** were positive in both test halves, but too weak to
  count.
- **Intraday periodicity loses in every setting after costs.**
- **On spread reversion,** the leader kept leading.

**Data notes:**
- **Pre-holiday sessions are often thin or gappy in the CFD file,** so only 4-10 a year are complete enough to trade.
- **Round 40's news-event family never saw early FOMC and CPI dates.** Its date files start in 2019 (FOMC) and 2017
  (CPI), so its FOMC and CPI windows had no 2011-18 events to be judged on. This round adds the 2011-16 FOMC dates,
  taken from the Federal Reserve's history pages (`fomc_dates_2011_2016.txt`).

**Checks:**
- 9,125 trades of every family's best setting are walked again by round 40's exit rule.
- The spread family, written again in plain Python, agrees on every session of all 6 settings.
- NYSE holidays (8-10 a year) and FOMC sessions (7-9 a year) are counted for every full year.
- Each session uses the last VIX or VXN close dated before its day.

## Round 52: a second book around the noise area, from entire other strategies (Dec 14 2026; `PREREG_R52.md`, `r52_book.py` → `results_mnq_dec2/results_r52/`)

You clarified that sleeves meant entire other strategies, as ONR holds three different ones.

**The setup.**
- **The core:** the noise area on the Nasdaq at the paper's setting.
- **The candidates:**
  - every one of round 40's 2,540 strategy settings (11 families on the Nasdaq, S&P, gold and crude) with a design
    t ≥ 2.0 on 2011-18;
  - round 44's six other published strategies, if positive on 2011-18.
- **The build, on 2011-18:** each step adds the candidate that raises the book's Sharpe most. It must raise it by at
  least 0.05, its daily correlation with every sleeve already in must be at most 0.30, and it must not be the same
  family and market as one already in. At most 6 sleeves.
- **The test:** 2019-26, once.

**What came in.**
- Only 8 of the 2,540 settings had a design t ≥ 2.0. Pure chance would give about 60, so costs drag almost every
  setting down.
- None of the six published strategies was positive on 2011-18.

**The build added one sleeve:** a 1-minute opening-range breakout on crude oil (out after an hour, a 0.25 ADR stop).

| | Design 2011-18 | Test 2019-26 | 2019-22 | 2023-26 |
|---|---|---|---|---|
| Noise core alone | +0.27 | +0.86 | +0.86 | +0.86 |
| Crude-oil ORB sleeve | | −0.28 | −0.15 | −0.41 |
| The book (both, equal risk) | +0.78 | **+0.29** | +0.39 | +0.19 |

**Decision.** The book makes +0.29, below 1.0 and below the core alone, so it fails step 1. Its daily correlation with
ONR is +0.15.

**What it shows.** Crude's intraday momentum, strong before 2019, turned against it afterwards, as in round 51. Among
everything tested, only the noise area on the Nasdaq (and ONR's own legs) held up on both sides of 2019. A second book
has nothing durable to be built from.

**Checks:**
- Round 40's design t is reproduced for all 2,540 settings.
- Round 44's six published strategies reproduce its Sharpes.
- The core equals round 44's `s_noise` on every Nasdaq session and reproduces round 51's +0.27 and +0.90.
- The greedy build, written again in plain Python, picks the same sleeves in the same order.

## Round 51: the noise book as its own strategy, step 1 (Dec 14 2026; `PREREG_R51.md`, `r51_noisebook.py` → `results_mnq_dec2/results_r51/`)

You asked for N1's noise area to be built as a complete strategy of its own, with sleeves, tuned and judged like the
ONR book, because the noise band "has lasted decades".

**The setup.**
- **Sleeves:** one noise-area sleeve per market (Nasdaq, S&P, gold, crude), on round 40's 1-minute data, January 2011 –
  November 2026.
- **Settings:** 72 per market:
  - lookback 10, 14 or 21 sessions;
  - band × 0.75 to × 1.5;
  - checks every 30 or 60 minutes;
  - exit back inside the band, a trail at the band or the session's average price, or hold to 16:00.
- **Pick:** on 2011-18, by the median Sharpe of a setting and its neighbours.
- **Test:** 2019-26, once.

Sharpe after Lucid's costs and a tick a fill, ADR units:

| Market | Pick (2011-18) | Design 2011-18 | Test 2019-26 | 2019-22 | 2023-26 | Paper's setting, test | With ONR |
|---|---|---|---|---|---|---|---|
| Nasdaq | 21 sessions, × 1.5, hourly, band exit | +0.89 (64 of 72 settings positive) | **+0.68** | +0.73 | +0.62 | +0.90 | +0.19 |
| S&P | 21, × 1.5, hourly, trail | +0.16 (17 of 72) | +0.15 | +0.24 | +0.06 | +0.38 | +0.14 |
| Gold | 10, × 1.5, half-hourly, band | −0.12 (0 of 72) | +0.08 | +0.03 | +0.12 | +0.14 | −0.01 |
| Crude | 21, × 1.5, half-hourly, hold | +0.79 (61 of 72) | −0.76 | −0.38 | −1.10 | −1.01 | −0.01 |

**Decision.** Only the Nasdaq sleeve passes; it needed a test Sharpe ≥ 0.5 and both halves positive. The book is
therefore the Nasdaq sleeve alone, at +0.68, against the 1.0 the rule asks for, so it fails step 1. Step 2 (its own
evaluation, funded accounts and your plan) is not run. All four picks together make −0.02 on the test.

**What it shows:**
- **On the Nasdaq the noise band is a real and lasting edge.** It is positive in nearly every setting on 2011-18, and
  positive in both halves of 2019-26.
- **The edge is modest.** It is weaker than ONR's +1.86 on the same years, though steadier than ONR before 2019
  (+0.1 to +0.4).
- **Tuning did not help.** The paper's own setting beat the pick on 2019-26 (+0.90 against +0.68).
- **It does not travel.** The S&P was weak, gold had no edge, and crude's 2011-18 edge reversed.
- **As a separate prop business** it was tried on Dec 2 ("A second prop strategy beside ONR"): +$43 to +$279 per
  evaluation bought.
- **Its best use so far** is inside ONR's evaluation on quiet sessions (N1), which the forward test is following.

**Checks:**
- At the paper's setting the kernel equals round 44's `s_noise` on every session of all four markets, and round 44's
  S&P + Nasdaq Sharpes are reproduced (−0.18 and +0.67).
- 6,467 trades of the picks are walked again by round 40's exit rule and add up to the kernel.
- σ and the average price, written again in plain Python, agree on 40 sessions of every market.

## Round 50: N1 with more sleeves, and N1's band tuned (Dec 14 2026; `PREREG_R50.md`, `r50_sleeves.py` → `results_mnq_dec2/results_r50/`)

You asked whether N1 can be made to work by giving the evaluation more sleeves, as the book has.

**The setup.** On a quiet session (no overnight trade, no drive, not a half day), the evaluation takes the first sleeve
to fire. The choice is among the noise area and one or all of round 39's six sleeves, each with its own entry and time
exit and the evaluation's bracket. N1's own noise band was also tried at × 1.0, × 1.25 and × 2.0.

Each cell gives pass rate / passes per 100 slot sessions (score against as now), then dry stretches per 250 sessions.

| Version | Half A (2019-22) | Half B (2022-26) | NQ 2017-19 | CFD 2011-16 |
|---|---|---|---|---|
| As now | 40.9% / 6.44; 4.27 | 43.6% / 6.69; 4.63 | 40.1% / 6.26; 4.72 | 39.7% / 4.97; 5.27 |
| N1 (round 36) | 41.9% / 7.23 (1.15); 3.94 | 50.2% / 7.08 (1.22); 4.14 | 38.1% / 5.83 (0.88); 3.54 | 38.7% / 5.57 (1.09); 4.94 |
| N1 + A09 | 41.1% / 7.06 (1.10); 4.27 | 49.7% / 8.33 (1.42); 3.89 | 37.4% / 6.70 (1.00); 3.54 | 38.4% / 6.76 (1.32); 4.28 |
| N1 + PDL | 37.5% / 6.23 (0.89); 2.95 | 45.5% / 8.17 (1.27); 3.41 | 34.9% / 6.42 (0.89); 3.15 | 37.9% / 6.43 (1.24); 5.10 |
| N1 + late-day momentum | 42.9% / 7.24 (1.18); 3.28 | 49.5% / 7.08 (1.20); 4.38 | 39.0% / 5.99 (0.93); 3.94 | 37.4% / 5.57 (1.06); 4.61 |
| N1 + 60-minute ORB | 40.6% / 6.98 (1.07); 3.28 | 49.2% / 7.38 (1.24); 3.89 | 39.0% / 6.80 (1.06); 2.76 | 36.5% / 5.57 (1.03); 4.61 |
| N1 + overnight-level failed breakout | 39.5% / 7.33 (1.10); 4.59 | 43.3% / 7.18 (1.07); 4.38 | 38.5% / 6.92 (1.06); 3.54 | 38.6% / 6.43 (1.26); 4.61 |
| N1 + Williams breakout | 37.0% / 6.93 (0.97); 3.61 | 45.5% / 8.17 (1.27); 3.41 | 41.1% / 6.48 (1.06); 3.94 | 36.6% / 6.36 (1.18); 4.61 |
| N1 + all six | 37.3% / 6.27 (0.89); 3.94 | 42.2% / 7.77 (1.13); 3.41 | 38.4% / 7.13 (1.09); 2.76 | 36.9% / 6.82 (1.28); 4.77 |
| N1, band × 1.0 | 40.2% / 7.06 (1.08); 4.27 | 50.1% / 7.58 (1.30); 4.63 | 41.2% / 6.63 (1.09); 3.94 | 36.8% / 5.83 (1.09); 4.77 |
| N1, band × 1.25 | 40.9% / 7.05 (1.10); 4.27 | 49.4% / 7.18 (1.21); 4.38 | 40.3% / 6.09 (0.98); 3.94 | 36.6% / 5.36 (1.00); 4.94 |
| N1, band × 2.0 | 41.1% / 6.84 (1.07); 4.27 | 47.3% / 7.48 (1.21); 4.38 | 40.9% / 6.15 (1.00); 3.94 | 39.9% / 5.29 (1.07); 4.61 |

**Decision.** 5 of the 10 new versions qualify on half A.
- The pick, N1 + late-day momentum (score 1.18), holds on half B (1.20).
- It fails on NQ 2017-19 (39.0% against 40.1%, score 0.93) and on the CFD 2011-16 years (37.4% against 39.7%).
- None of the other qualifiers would pass all three confirmations either.
- Nothing changes.

**The pattern, the same as rounds 36-39:**
- **More sleeves make evaluations faster in every period.** Throughput rises by up to 30%.
- **The extra trades are weaker on 2017-19 and 2011-16,** so the pass rate falls there by 1-3 points.
- **2022-26 flatters every version,** with pass rates of 42-50% against 43.6%.
- **Dry stretches:** the best mixes cut them by 10-40% in some periods, and none in all four.

N1 stays as it is, as lead 3 of the forward test. New sessions are the fair judge.

**Checks:**
- As now, run through the class, equals `account.run_eval` on every start.
- 32 started and passed counts from rounds 36, 37 and 39 are reproduced exactly.
- The earliest-entry choice, written again, agrees on every session with an entry: 1,774 (MNQ), 630 (NQ) and 1,550
  (CFD).
- The noise area at × 1.5 equals round 36's entries.
- Round 19's kernels equal their separately written versions.

## Round 49: dry stretches, and flipping to the inverse in a dry stretch (Dec 14 2026; `PREREG_R49.md`, `r49_dry.py` → `results_mnq_dec2/results_r49/`)

You asked for strategies without dry stretches like the current one. You also asked whether to flip to the inverse of
the strategy when a rolling window of its P&L goes into a dry stretch, until the flip itself goes negative.

**The data:** `data_es`, MNQ halves A and B to Nov 20 2026; NQ futures 2017-19; the Nasdaq CFD 2011-16.

**The measure:** a new evaluation is started on every session. A dry stretch is a gap of 15 or more sessions between
evaluations passing.

**Part A: the evaluation versions already built.** Each cell gives dry stretches per 250 sessions, then the share of
sessions inside one, the longest gap and the pass rate.

| Version | Half A (2019-22) | Half B (2022-26) | NQ 2017-19 | CFD 2011-16 |
|---|---|---|---|---|
| As now | 4.27 (37%, 42, 40.9%) | 4.63 (40%, 49, 43.6%) | 4.72 (44%, 45, 40.1%) | 5.27 (53%, 64, 39.7%) |
| 50% add-on | 4.27 (36%, 40, 42.9%) | 5.11 (40%, 35, 44.2%) | 4.72 (39%, 41, 41.4%) | 5.43 (52%, 49, 39.7%) |
| N1 | 3.94 (34%, 41, 41.9%) | 4.14 (33%, 30, 50.2%) | 3.54 (38%, 45, 38.1%) | 4.94 (50%, 49, 38.7%) |
| S1 | 4.59 (39%, 42, 37.1%) | 4.38 (38%, 49, 42.2%) | 3.94 (34%, 45, 46.3%) | 5.27 (51%, 64, 39.1%) |
| T1 | 5.61 (52%, 47, 43.6%) | 5.11 (46%, 49, 49.1%) | 5.96 (58%, 46, 31.9%) | 5.63 (56%, 64, 38.9%) |
| N1 + T1 | 5.28 (49%, 46, 44.0%) | 4.87 (40%, 30, 55.5%) | 6.36 (64%, 46, 29.4%) | 5.13 (53%, 49, 39.2%) |
| LucidPro (P0) | 1.64 (11%, 21, 46.6%) | 2.68 (20%, 27, 45.5%) | 2.76 (23%, 25, 41.1%) | 3.62 (34%, 66, 41.9%) |

- **As now, dry stretches are normal.** About 4-5 a year, and 37-53% of sessions sit inside one.
- **LucidPro is the only version at or under 70% of as-now's in all four periods** (38-69%). It passes in about 3
  sessions instead of 6-7, because its evaluation has no consistency rule. But in your plan it makes much less. Round 27
  ran this same evaluation in the same plan: $184,972 against $238,845, more in only 36 of 205 starts, broke 7.8%
  against 3.4%. Its funded accounts pay only from profit above the first $1,600, and it costs about 1.6 times as much.
  So it fails plan rule 3, and nothing changes.
- **N1 cuts dry stretches by 6-25%.** That is short of the 30% the rule asks for. It made more in your plan in round 36
  (information), and it is being followed in the forward test.
- **T1 has more dry stretches.** It starts fewer evaluations.

**Part B1: the flip on the funded book.** Net in ADR units at 1 MNQ. The flipped trades' extra costs are ignored,
which favours the idea.

| Version | Half A | Half B | NQ 2017-19 | CFD 2011-16 |
|---|---|---|---|---|
| Plain book | +51.45 | +65.22 | +2.54 | +20.69 |
| Flip, 10-session window, out when the flip loses | +11.89 | +5.61 | −18.90 | −1.64 |
| Flip, 10-session window, out when the window is back at 0 | +7.74 | +16.65 | +5.07 | +20.07 |
| Flip, 20-session window, out when the flip loses | +23.71 | +35.91 | −8.41 | −2.11 |
| Flip, 20-session window, out when the window is back at 0 | +12.05 | +45.60 | −1.70 | −8.10 |
| Flip, 60-session window, out when the flip loses | +45.94 | +53.39 | −8.04 | −8.95 |
| Flip, 60-session window, out when the window is back at 0 | +48.86 | +50.77 | −12.13 | +7.55 |

- No flip beats the plain book on half A, so nothing goes further.
- This is what round 47 predicted. The results have no memory, so the sessions after a dry stretch keep the
  strategy's usual edge, and trading the inverse gives that edge away.

**Part B2: the flip in your evaluation.** The same 6 regimes were applied to the evaluation's trade direction.
- Pass rates fell to 26-42%, against 40-44% as now.
- No version cut dry stretches by 30% in all four periods. The 10- and 20-session flips had more dry stretches in
  most periods.

**Zero-correlation strategies.** These were searched in round 44 (published strategies) and rounds 40 and 43 (11
markets, any timeframe). The book's own three legs are already close to zero correlation with each other (−0.05 to
+0.18). Nothing else held up across periods.

**Checks:**
- The earlier rounds' started and passed counts are reproduced exactly in all 20 cells (rounds 26, 28, 31, 33, 36 and
  37).
- The flipped evaluation with the flip off equals as now on every start of every folder.
- The regime and the dry stretches, written again in plain Python, agree.
- B1's totals, summed again session by session, agree.
- Round 44's MNQ Sharpe of +1.86 is reproduced from the book's daily series.

## Round 48: a no-progress exit in the evaluation, and ADR trailing stops on the funded legs (Dec 13 2026; `PREREG_R48.md`, `r48_use.py` → `results_mnq_dec2/results_r48/`)

You asked whether the trade profile can be used in our favour: losers rarely go your way first, and winners often dip
first. Rounds 10, 12, 25 and 34 had already used it (break-even stops, MAE stops, tight brackets, pullback limits), and
all four failed. This round tried the two uses left, on the research data to Nov 20 2026 only.

**Part A: a no-progress exit in the evaluation. It fails: nothing qualifies on half A.** At a set time, a trade that is
not yet x ADR in its favour exits at the next bar's open.

| Candidate | Half A: pass rate / passes per 100 slot sessions (score) | Half B | NQ 2017-19 |
|---|---|---|---|
| As now | 40.94% / 6.44 | 43.61% / 6.69 | 40.13% / 6.26 |
| Drive, out at 10:30 unless up | 42.91% / 4.98 (0.81) | 44.88% / 5.60 (0.86) | 34.71% / 4.80 (0.66) |
| Drive, out at 10:30 unless 0.10 ADR up | 46.33% / 5.02 (0.88) | 44.68% / 5.01 (0.77) | 35.19% / 4.00 (0.56) |
| Drive, out at 11:30 unless up | 44.36% / 4.85 (0.82) | 40.98% / 5.79 (0.81) | 39.81% / 5.51 (0.87) |
| Drive, out at 11:30 unless 0.10 ADR up | 41.21% / 4.85 (0.76) | 43.32% / 5.40 (0.80) | 43.11% / 5.77 (0.99) |
| Drive, out at 13:00 unless up | 40.42% / 6.02 (0.92) | 43.71% / 6.47 (0.97) | 41.56% / 6.15 (1.02) |
| Drive, out at 13:00 unless 0.10 ADR up | 40.29% / 6.15 (0.94) | 43.51% / 6.50 (0.97) | 42.99% / 6.32 (1.08) |
| Overnight, out at 00:00 unless up | 33.60% / 5.17 (0.66) | 43.90% / 5.84 (0.88) | 35.09% / 5.66 (0.79) |
| Overnight, out at 00:00 unless 0.10 ADR up | 33.86% / 5.18 (0.67) | 43.71% / 5.80 (0.87) | 35.25% / 5.66 (0.80) |
| Overnight, out at 04:00 unless up | 35.96% / 6.10 (0.83) | 43.51% / 6.57 (0.98) | 35.89% / 5.47 (0.78) |
| Overnight, out at 04:00 unless 0.10 ADR up | 36.09% / 5.97 (0.82) | 42.93% / 6.17 (0.91) | 36.36% / 5.50 (0.80) |

- **Some versions pass more often, but every version is slower.** The best pass rate was the drive out at 10:30 unless
  0.10 ADR up: 46.3% against 40.9% on half A. An evaluation that cuts its losers early lives longer without passing more
  often per session, so throughput falls: 5.02 against 6.44 for that version. No version reached a score of 1.05 on
  half A.
- **Cutting the overnight trade at midnight or 04:00 lowers the pass rate:** 34-36% against 40.9%.

**Part B: ADR trailing stops on the funded legs. It fails.** Each figure is the change in net against the leg as built,
in ADR units at 1 MNQ, shown as half A / half B / NQ 2017-19 / CFD 2011-16.

| Candidate | Change in net |
|---|---|
| Overnight as built (net, not a change) | +8.85 / +5.46 / −10.09 / +6.17 |
| Overnight, trail 0.25 once 0.25 up | −6.79 / −11.17 / +2.62 / −4.38 |
| Overnight, trail 0.5 once 0.25 up | −2.81 / −5.97 / +2.77 / −2.48 |
| Overnight, trail 0.25 once 0.5 up | +0.88 / −7.32 / +1.47 / −1.38 |
| Overnight, trail 0.5 once 0.5 up | −0.98 / −4.60 / +1.25 / −1.07 |
| Overnight, trail 0.25 once 0.75 up | −1.75 / −1.95 / +1.43 / −2.60 |
| Overnight, trail 0.5 once 0.75 up | −2.19 / −2.32 / +0.56 / −2.20 |
| IB as built (net, not a change) | +17.63 / +20.54 / +4.61 / −4.05 |
| IB, no target, trail 0.25 once 0.25 up | −9.73 / −1.84 / −2.96 / +5.04 |
| IB, no target, trail 0.25 once 0.5 up | −0.41 / +4.21 / +1.91 / +5.15 |
| IB, no target, trail 0.5 once 0.5 up | −0.76 / +0.90 / +4.08 / +4.15 |

- **Overnight.** The half-A pick (trail 0.25 ADR once 0.5 ADR up, +0.88) loses on half B (−7.32) and on the CFD years
  (−1.38). The overnight moves need room, and a trail gets shaken out by ordinary swings.
- **IB.** No version gains on half A, so none is picked. The closest was no target with a 0.25 ADR trail once 0.5 ADR
  up: it lost 0.41 on half A and gained in the other three periods. Under the rule it fails, and with nine versions
  tried, one doing well in three periods can be chance.

**Checks:**
- The evaluation as now, run through this round's class, equals `account.run_eval` on every start.
- The no-progress exit, written again over the raw bars, equals the main one on 8,991 session-candidate pairs (MNQ)
  and 3,113 (NQ 2017-19).
- The trailing legs, written again over the raw bars, equal the main ones on 15,153 trade-candidate pairs. With the
  trail off they equal the published legs on every session.

As pre-registered, nothing goes to the plan and nothing changes.

**Correction (Dec 14 2026).** This round first ran its MNQ half on `data_mnq`. That folder holds your MNQ file with the
older S&P input, not the S&P 500 futures input the rounds use (`data_es`, "Your original MNQ file"). Rerun on
`data_es`:
- the evaluation as now matches rounds 26-37 (40.94% / 6.439 on half A);
- every decision is unchanged;
- the tables above now show the `data_es` figures. The IB figures did not change, because the IB doesn't use the S&P
  input.

## Round 47: is the book broken, and does it do worse after a hot stretch? (Dec 13 2026; `PREREG_R47.md`, `r47_health.py` → `results_mnq_dec2/results_r47/`)

The forward test's first 14 new sessions (Nov 23 to Dec 10 2026) passed 0 of 10 finished evaluations. This round asks two
things:
1. Does that mean the book is broken?
2. Does the book do worse after a hot stretch?

**What was tested:**
- the book's three funded legs at 1 MNQ, in ADR units, with costs included;
- three periods: the Nasdaq CFD 2011-16, NQ futures 2017-19, and your MNQ file Dec 2019 to Dec 10 2026;
- your Lucid 25K evaluation, started on every session.

**Is it broken? No sign of it.** Under the pre-registered rule, the recent results are within the book's normal range.
- **The trades.** Over the 14 new sessions they made +1.45 ADR units, better than 62% of all 14-session stretches on the
  MNQ file. The book is 0.49 below its Nov 23 high; 74 of 128 earlier drawdowns were deeper.
- **The stretch before was hot.** The 60 sessions to Nov 20 beat 97.8% of 60-session stretches (September +5.73,
  November +6.24).
- **The evaluations.** 15 starts in a row have failed (Nov 16 to Dec 4).
  - This happens about 3 times a year in every period: 2.8-3.5 runs of 15 or more per 250 starts.
  - The longest runs were 47 (MNQ), 44 (NQ 2017-19) and 60 (CFD).
  - Starts next to each other share most of their sessions, so one rough patch fails every evaluation open during it.
  - In the new sessions a fresh evaluation's day ended +$499 five times and -$600 four times. That is about break-even,
    and in a race to the target before the loss limit, break-even fails most starts, even though the trades as a whole
    made money.
  - November 2026 was one of the book's best months, yet only 5 of 21 evaluations started in it passed.
- **How long it takes to tell.** Telling a book with no edge from this edge (one-sided 95%, power 80%) takes about 449
  sessions, or 1.8 years. Fourteen sessions say almost nothing either way.

**Does it do worse after a hot stretch? No reliable link** (pre-registered rule).
- **Day to day:** autocorrelations at lags 1-10 are all within ±0.09. Ljung-Box p is 0.61 (CFD), 0.23 (NQ) and 0.96
  (MNQ).
- **Month to month** (consecutive 20-session blocks): correlations −0.19, +0.03 and +0.04; pooled −0.003 (195 pairs).
- **After a hot stretch** (top 20% of the trailing 20 or 60 sessions):
  - The next 20 or 60 sessions were a little weaker in the pooled figures, by 0.25 to 0.61 ADR units. A typical stretch
    makes +0.51 over 20 sessions and +1.51 over 60.
  - None of these is significant (shuffle p 0.21-0.70).
  - They don't hold in every period: on your MNQ file, results after a hot stretch were the same or better in 3 of the 4
    tests.
- **Evaluations started after a hot stretch** passed 38.4% against 41.7% with a trailing 20 (95% interval of the
  difference −11.4 to +5.0 points), and 40.6% against 41.0% with a trailing 60.

**Correction to rounds 45-46.** Their write-up said the book's results come in streaks. Under this round's rule that is
not supported, and their section is corrected.

**Added after the results (information, not pre-registered).** The longest and deepest drawdowns in the real order were
compared with 2,000 random orders of the same sessions.
- Five of the six figures are ordinary (percentiles 23-89).
- The exception is the MNQ file's deepest drawdown: 16.04 ADR units, from Sep 15 2023 to a low on Mar 26 2024, recovered
  Oct 31 2024 (291 sessions). It is deeper than 99% of the random orders: one genuinely bad patch, not short streaks.
- Before 2019 the same rules were much weaker: Sharpe +0.39 in 2011-16 and +0.12 in 2017-19, against +1.86 on your MNQ
  file, with flat stretches of 784 and 427 sessions.

**Checks:**
- Round 44's Sharpes are reproduced from the daily series (+0.39, +0.12, +1.86).
- The evaluations of the 14 new sessions equal the forward test's csv.
- Every statistic, written again in plain Python, agrees with the numpy version (largest difference 1.2e-13).
- One check failed on the first run and was fixed before any result was printed. The plain version compared a window
  with its own copy summed in another order (a difference of 1e-13), which moved a percentile by 0.13 points. Both
  versions now count sums within 1e-9 as equal.

**One reading of the rule's wording.** "Evaluations started on hot sessions" was read as starts whose previous session is
hot, so the stretch ends the day before the start and no start's own result is inside its stretch.

**Follow-up (Dec 13 2026, information; `r47_wait.py` → `waiting.txt`): how long dips like the current one lasted
before.**
- **Evaluations.** In the 49 earlier runs that reached 15 failed starts in a row:
  - a start passed after a median of 3 more failed ones;
  - within the next 5 starts in 57% of runs, within 10 in 67%, within 20 in 84%;
  - the longest went 45 more (CFD 2011-16; 32 on your MNQ file).
  - At $50.30 a 25K evaluation, the extra cost is $150.90 for the median run, $1,378 for the 90th percentile and
    $2,263.50 for the longest.
  - These counts are for one start every session, as in the forward test. Evaluations run one at a time overlap less, so
    a bad patch fails fewer of them.
- **The trades.** Of the 34 earlier drawdowns still under their high 13 sessions on:
  - the median reached a new high 18 sessions later;
  - 53% within 20 more sessions, 79% within 60;
  - the longest took 771 more (CFD 2011-14; 278 on your MNQ file, the 2023-24 one).
- **These are typical waits, not a forecast.** The results have no memory (above), so the next session's odds are the same
  whatever came before.
- **How often per year** (`waiting.txt`, the year-by-year table). These are runs of failed starts, counted in the year
  they began. On your MNQ file in 2020-25, a typical year has:
  - about 6 runs of 10 or more (4-8);
  - about 3 runs of 15 or more (1-5);
  - about 1 run of 20 or more (0-3);
  - a run of 30 or more about every other year (2020: 30, 2021: 41, 2023: 47).

  2026 had four runs of 15 or more before the one that began Nov 16. The years 2011-19 looked the same or a little
  worse.

**Follow-up 2 (Dec 13 2026, information; `r47_why.py` → `eval_why.txt`): why the evaluations started from Nov 16
failed.** They all failed the same way: two full losses came close together before three wins.

**How the evaluation trades:**
- One trade a day, inside a $1,000 trailing max loss.
- The stop is at most $600. The target is at most $500, because the 40% best-day rule caps a day at $1,250 × 0.4.
- After one full loss only $400 is left. The next stop must fit inside it, and a second loss leaves $5, too little to
  trade.

**What happened:**
- **Nov 18-20:** three losing days in a row ended every evaluation open then.
- **Nov 25 to Dec 9:** a loss came every 2 to 4 sessions (Nov 25, Dec 1, Dec 4, Dec 7, Dec 9), so no evaluation got
  three wins first. Two reached +$998, $252 short.
- **How unusual it was:** on the days it traded in the new sessions, a fresh evaluation hit the full stop 36% of the
  time (4 of 11), against 25% before. At a 25% rate, that happens about 1 time in 3. It hit the target 45% of the time,
  against 39% before.
- **The tighter stop after a loss** shows on Dec 7. The same drive trade lost $294 in evaluations with $298 left, and
  made $65 in those with more room.

**Follow-up 3 (Dec 14 2026, information; `last30.py` → `last30.txt`): the indicator's "last 30 trades" line.** You saw
about −$2,100 on it. The line sums the last 30 evaluation trades (fewer if the chart's history is shorter) at the firm
and size set in the indicator's inputs. It was rebuilt here through Dec 14, using Yahoo's bars for Dec 11 and 14 (provisional; Yahoo has no 18:00 or 18:05 bar on
Dec 13).

| Indicator setting (EVAL) | Last 30 trades | Won | That bad or worse, 2019-26 | Typical 30 trades | Worst |
|---|---|---|---|---|---|
| Lucid Flex 25K (your evaluations) | −$414 | 17 | 21.6% of the time, 7.8 stretches a year | +$1,403 | −$7,101 |
| Lucid Flex 50K | −$664 | 16 | 27.9%, 7.4 a year | +$2,296 | −$14,701 |
| Topstep 25K | −$2,196 | 12 | 13.0%, 3.9 a year | +$928 | −$6,552 |
| Topstep 50K (the indicator's default) | +$1,626 | 16 | 45.2%, 9.1 a year | +$2,180 | −$16,048 |
| Topstep 150K | −$5,385 | 13 | 23.0%, 6.7 a year | +$4,213 | −$34,811 |

- ~~Your −$2,100 most likely comes from the Topstep 25K setting.~~ **Corrected the same evening:** that was wrong.
  Your list holds 16 trades, not 30, because the 5-minute chart's history starts around Nov 17 (TradingView's bar
  limit). It reads "16 trades, won 7". The Lucid 25K Flex rebuild of the last 16 trades (Nov 18 to Dec 14) also gives
  7 won and −$2,219, so your panel is on your Lucid evaluation.
- **The 16 trades against history:** 16 trades at −$2,219 or worse came in 5.3% of the 16-trade windows from Dec
  2019 to Nov 2026: 15 separate stretches, about 2 a year. Typical 16 trades: +$685. The worst: −$5,281.
- **Wins:** 7 of 16, where the evaluation trade's win rate of 56.4% (1,411 trades) gives 9. Two losses ($600) turned
  into wins ($499) would make the 16 trades about even (−$21).
- **After 16 trades this bad,** the next 30 averaged +$235 and were up 59% of the time, against +$1,118 and 73% after
  any 16.
- **The 15-minute chart** isn't a check: the indicator is built for 1- to 5-minute charts and says "Use a 1-5 minute
  chart" above that.

**Follow-up 4 (Dec 14 2026, information; `r47_why2.py` → `why_now.txt`): why those 16 trades lost.**
- **Half hit the full stop:** 8 of 16, against 24.9% of the 1,411 trades before. 8 or more stops in 16 trades came in
  2.1% of past 16-trade stretches; the most was 10.
- **The overnight trade bought all 9 times,** because it buys after the S&P falls. Four times the fall carried on
  overnight into the stop (Nov 18, Nov 20, Nov 25, Dec 11). It was stopped 15.8% of the time before.
- **The 09:35 drive was stopped 4 of 7 times,** when the opening move reversed. It was stopped 29.1% of the time
  before.
- **The market:**
  - The S&P was 10.2% below its highest close of the previous 60 sessions.
  - NQ's average daily range is 2.40% of its price, higher than on 88% of days since Dec 2019.
  - The S&P fell 3.5% on Nov 20 and 2.9% on Dec 10.
- **In past pullbacks the trades made less** (average a trade, Dec 2019 to Nov 20 2026):
  - 5-10% below the high: the overnight trade +$14 and the drive −$8. At 0-5% below, they made +$58 to +$62 and +$52
    to +$61.
  - 10% or more below: the overnight trade +$124 (43 trades) and the drive −$4.
  - Each average has an error of ±$21 to ±$66, so these are hints, not findings.

**Follow-up 5 (Dec 15 2026, information; `first_trade.py` → `results_mnq_dec2/results_first_trade/`): the pass rate by
how the evaluation's first trade ended.** An evaluation was started on every session; only finished ones count. Each
evaluation's result equals `account.run_eval`'s.

| First trade | MNQ 2019-26 | NQ 2017-19 | CFD 2011-16 |
|---|---|---|---|
| Full loss (−$600 stop) | 20.7% (444) | 16.3% (135) | 16.4% (385) |
| Partial loss (time exit) | 33.8% (317) | 33.1% (145) | 32.7% (318) |
| Partial win, +$1 to +$199 | 43.8% (194) | 33.3% (78) | 33.8% (154) |
| Partial win, +$200 to +$489 | 59.0% (117) | 52.9% (102) | 57.4% (564) |
| Full win (+$499 target) | 56.8% (715) | 60.7% (168) | 61.5% (96) |
| All evaluations | 42.5% (1,787) | 40.1% (628) | 39.7% (1,517) |
- **Every setting is within its normal range.** In the Lucid 25K evaluation, 30 trades at −$2,100 or worse came 13
  separate times from Dec 2019 to Nov 2026, about 2 a year.
- **After such a stretch,** the next 30 trades averaged +$193 and were up 60% of the time, against +$1,101 and 73%
  after any 30 trades. With only 13 such stretches, that gap may well be chance.
- **Checks:** the rebuilt series equals the research data's on every session to Nov 20, and the window sums and
  percentiles were computed again with plain loops.

## Round 46: each funded day's size for the best payout rate per slot (Dec 12 2026; `PREREG_R46.md`, `r46_rate.py` → `results_mnq_dec2/results_r46/`)

Round 45's objective with the slot's time and the replacement cost put in: maximize (payouts to you - the cost of a new
account) / (sessions alive + 15 to get one), by Dinkelbach's method from the plan's rate as it is, 6 updates. One fix
during the run, before the plan test, found on the design years: half or one-and-a-half size cannot scale a 1-contract
position, so each size now uses the day results the account actually gets at that size (contracts rounded, legs that no
longer fit the budget dropped) instead of a scaled copy.

The measured rate per slot-session fell at every update instead of rising (Lucid 25K: $19.60 as it is, $4.58 after;
Lucid 50K $38.30 to $7.05; Lucid 150K $63.04 to $11.64; Topstep 25K $22.55 to $10.15; Topstep 50K $66.35 to $55.47;
only Topstep 150K rose, $107.26 to $123.45), because the policies again keep accounts alive 3-5 times longer for about
the same payouts. In your plan: $20,083 typical against $238,845, 0 of 205 better; it fails.

**What rounds 45-46 show:** sizing each funded day by the account's state, in the two ways tried here, made your plan
far worse. The plan's sizing stays: full size, and an account near its max loss is given up and replaced.

The checks passed:
- the programme with the day cost equals a separately written value iteration;
- the plan as now, and the policy account at k = 1, equal `startbig.py`'s ladder.

**Correction (Dec 13 2026, round 47).** This paragraph first gave a reason: the book's results come in streaks, so
nursing a struggling account holds a slot for little. Round 47 tested that directly and found no reliable streaks. There
is no day-to-day or month-to-month memory, and a hot or cold stretch says nothing about the next. That explanation is
withdrawn.

Why the programme's policies did badly is not established. Two candidates, neither measured:
- **Its model of the account.** For example, a day's result at a given size does not depend on how much room the account
  has left.
- **A flaw in round 46's rate measurement (`measure`).** Accounts still open at the end of the design years were cut off
  there and counted as finished. This undercounts slow-paying accounts, and it fed each update's day cost.

So whether some sizing by account state could beat the plan is open, not settled.

## Round 45: each funded day's size from the account's state (Dec 12 2026; `PREREG_R45.md`, `r45_dp.py`, `r45_diag.py` → `results_mnq_dec2/results_r45/`)

A dynamic programme chose, for every funded account type in your plan and every state (profit, the trail's state,
qualifying days in the payout cycle, payouts taken), a size from 0 / 0.5 / 1 / 1.5 / 2 times the book's, to maximize the
expected payouts per account (discounted 0.995 or 0.998 a day, or undiscounted over 250 days), from the book's day results
on Dec 2019 - Nov 2022. In your plan all three policies collapse: $13,303 / $12,442 / $46,220 typical over 3 years against
$238,845, 0 of 205 starts better. Why (`r45_diag.py`, one account opened every 5 sessions): the policies park accounts
near trouble (no trading that day), so a Lucid account lives 424-685 sessions instead of about 24 for about the same
payouts ($782 against $812 at 25K; $2,062 against $1,557 at 50K); with 10 funded slots, parked accounts block new ones.
The objective ignored the value of a slot-day and the cost of replacing an account; round 46 puts both in. Checks: the
programme on a small grid equals a separately written plain-Python value iteration (difference 0); the plan as now and
the policy account with k = 1 everywhere equal `startbig.py`'s ladder in every column.

## Round 44: published strategies as a low-correlation portfolio (Dec 12 2026; `PREREG_R44.md`, `r44_lit.py`, `r44_book_cfd.py` → `results_mnq_dec2/results_r44/`)

You asked for three published strategies of about 0.8 Sharpe each with low correlation, adding up to about 2. Sharpe
ratios do not add: three uncorrelated 0.8 strategies at equal risk make about 1.39 (0.8 x sqrt(3)); about 2 needs some six
of them, or three at about 1.15. Seven strategies were run exactly as their papers state them, inside Lucid's rules (flat
by 16:40, re-entered at 18:05 for anything held across days), on round 40's 1-minute data with Lucid's commissions and a
tick of slippage a fill; Sharpe on each session's result in risk units:

| Strategy (paper) | Sharpe 2011-18 | Sharpe 2019-26 |
|---|---|---|
| Noise area (Zarattini, Aziz & Barbon 2024), S&P + Nasdaq | -0.18 | +0.67 |
| Overnight drift (Cooper, Cliff & Gulen 2008; Boyarchenko et al. 2023) | -0.12 | +0.61 |
| Opening range breakout (Zarattini & Aziz 2023) | -0.45 | +0.49 |
| Turn of the month (Lakonishok & Smidt 1988; McConnell & Xu 2008) | -0.08 | +0.45 |
| Volatility-managed long (Moreira & Muir 2017), S&P | -0.25 | +0.17 |
| Time-series momentum (Moskowitz, Ooi & Pedersen 2012), 11 markets | -0.87 | -0.68 |
| Intraday momentum (Gao, Han, Li & Zhou 2018) | -2.58 | -1.37 |

None reaches 0.8 in either period, so the pre-registered portfolio is empty. Daily re-entry costs hurt the multi-day
strategies (momentum pays a round trip every session in every market; the currencies' are the largest), and the 30-minute
intraday momentum trade is smaller than its costs. Correlations are low (all under 0.40 on 2011-18).

**Your book, for comparison** (its three funded legs at 1 MNQ, same costs and units):

| Book's legs | 2011-16 (Nasdaq CFD) | 2017-19 (NQ futures) | 2019-26 (your MNQ file) |
|---|---|---|---|
| Overnight trade | +0.29 | -1.21 | +0.52 |
| 09:35 drive (pyramid) | +0.48 | +0.54 | +1.43 |
| IB breakout | -0.17 | +0.45 | +1.32 |
| All three | +0.39 | +0.12 | +1.86 |

The legs are nearly uncorrelated (-0.05 to +0.18), so on 2019-26 your book is already about the "three low-correlation
strategies adding to about 2" asked for, and better than every published strategy tested. Like the published day-trading
strategies, its strength belongs to the 2020s market: before 2019 it was about +0.1 to +0.4.

Checks: 22,753 trades of the six trade-by-trade strategies re-walked by the separately written exit rule; overnight
drift, intraday momentum and the opening range breakout written again in plain Python equal the kernels on every S&P
session.

## Rounds 42-43: the funded accounts, and a "today's market" hunt (Dec 12 2026; `PREREG_R42.md`, `PREREG_R43.md`, `r42_funded.py`, `r40_hunt.py run3` → `results_mnq_dec2/results_r42/`, `results_r43/`)

**Round 42: six changes to the plan's funded accounts** (every funded type; your plan, 205 starts, 36 months). None
passes; the funded book as it is sits at its sweet spot:

| Change (every funded account) | Typical 3 years | More in (of 205) | Median a start | Broke |
|---|---|---|---|---|
| As now | $238,845 | | | 3.4% |
| 25% bigger (contracts and day budget) | $232,379 | 94 | -$6,026 | 6.3% |
| Add the noise-area leg | $223,438 | 103 | +$1,150 (halves +$44,439 / -$56,997) | 7.8% |
| 25% smaller | $177,408 | 27 | -$75,135 | 3.9% |
| Add the ORB leg from the start | $176,839 | 57 | -$33,843 | 5.4% |
| Smaller near the max loss (round 3's cushion rule) | $99,359 | 0 | -$143,844 | 2.9% |
| Minimum payouts ($500 each) | $31,059 | 0 | -$209,090 | 1.5% |

Payouts are capped in number, so taking the most allowed each time is worth far more than the cushion it would keep;
smaller trading slows every payout; bigger trading breaks more accounts. Lucid-only versions are in `summary.csv`.
Checks: the plan as now, and the new cushion class with its rule off, equal `startbig.py`'s ladder in every column.

**Round 43: today's market** (round 40's families and engine, all 11 markets and every pair, 7,356 settings; picked on
2019-22, tested once on 2023-26). Two picks passed the guard; both fail the test:
- the Nasdaq's 60-minute opening range breakout (stop orders at the first hour's high / low until 3 hours later, stop
  0.25 ADR, target 2R): design t 3.09, test t 1.59 (778 trades, +$7.66 a trade at 1 micro, 3 of 4 years up). The same
  edge as round 19's near-miss (t 1.81 then); positive in today's market, not strong enough;
- the yen following an extreme close overnight to 16:40: design t 3.08, test t 0.38.
Checks: 852,166 trades re-walked, independent code (S&P, pound) equal on every session, 726 entries unchanged with later
bars removed. The Nasdaq's 2019-26 years were used in earlier rounds, so its result is not clean either way.

## Rounds 40-41: a broad and deep hunt under Lucid's rules only (Dec 12 2026; `PREREG_R40.md`, `PREREG_R41.md`, `r40_data.py`, `r40_engine.py`, `r40_hunt.py`, `r40_fx_prep.py`, `r40_reversal_design.py`, `r41_reversal_test.py` → `results_mnq_dec2/results_r40/`, `results_r41/`)

You set Lucid's rules as the only limits (help center, read Dec 12 2026): approved CME products only (no Treasuries,
VIX, crypto or micro currencies), flat by 4:45 PM ET, news trading, bots and trade copiers allowed, no high-frequency
trading, no microscalping (over half the profit from trades held 5 seconds or less), no hedging across accounts.

**The data:** 1-minute bars 2010-2026 for 11 Lucid markets: the Nasdaq (MNQ), S&P (MES), gold (MGC), crude (MCL),
the six currency futures (6E, 6J, 6B, 6A, 6C, 6S) and micro silver (SIL), all HistData price feeds (crude filled from
Dukascopy). Checked against real futures: the S&P feed 0.997 (5-minute moves, 2019-26), the Nasdaq feed 0.997
(2017-19); the Nasdaq feed against your MNQ file was 0.914 until a repair: in the US/European clock-change weeks from
2020 on, some sessions are labelled an hour early (164 sessions compared with real futures, 38 moved an hour, 11
dropped; after it 0.990-0.999 in every year). The currency and silver files are on New York time (not EST as
HistData's notes say), with 23-29 weeks per market an hour early; moved, and checked against gold (correlation in those
weeks 0.01-0.04 before, 0.22-0.68 after, 0.28-0.74 in normal weeks).

**The search:** 11 families (opening range breakouts at each market's own open, intraday momentum, overnight, opening
gaps, mean reversion on 1 / 5 / 15-minute bars, trend following on 5-60-minute bars, prior-day levels, scheduled events,
time of day and weekday, volatility breakouts, one market's move traded in another) on every market: 2,540 settings in
stage 1 (indices, gold, crude), 4,816 in stage 2 (currencies, silver, every new pair). Picked on 2011-18 with a guard
for the number of settings tried (t at least 3.0 and above the 95th percentile of the family's best t when every
session's result takes a random sign), refined, then tested once on 2019-26.

**Result: no pick passed the guard in either stage, so the test years were never used.** Strongest: the Nasdaq
volatility breakout (t 2.28 against a guard of 2.39), crude's 1-minute opening breakout (2.20 against 2.93); in stage 2
nothing above 1.37 (long the euro on Mondays). Most families' best settings lose money after Lucid's commissions and a
tick of slippage (mean reversion t -1.0 to -3.8, prior-day breakouts, S&P and gold opening breakouts). CPI, payrolls and
FOMC events cannot reach 150 trades on 2011-18 (and the repo's CPI and FOMC dates start in 2017 and 2019).

**Round 41:** fading a big day the next day looked positive on 2011-18 in crude (t +2.57, 7 of 8 years) and the Nasdaq
(t +1.05) out of 132 versions tried (`r40_reversal_design.py`, design years only). Tested once on 2019-26 with the rule
fixed first: crude t +0.33 ($4 a trade, slightly negative at 2 ticks), the Nasdaq t +0.78 with 3 of 8 years up. Both fail.

**Checks** (all passed): 290,205 (stage 1) and 535,250 (stage 2) trades re-walked by a separately written exit rule
with every fill checked against the raw bars; five families written again in plain Python equal the kernels on every
session; 264 and 462 sampled entries unchanged with every bar after the entry removed; round 41's rule written again
equals the kernel on every session.

## What to optimize: each lever by 10% in your plan (Dec 12 2026; `lever_whatif.py` → `results_mnq_dec2/results_levers/`)

A what-if, not a strategy test: your plan (startbig.py's ladder, 205 starts, 36 months) with one thing changed by 10%.
Where the money is, for the typical start: funded payouts $533,953 come in; evaluation fees $88,974 go out (Lucid 150K
$49,742 and Topstep 150K $37,556 of it; the Lucid 25K Flex only $2,314); $379,734 before tax; $238,845 yours after tax.

| Change | Typical 3 years | Per start (median) | More in (of 205) | Broke |
|---|---|---|---|---|
| As now | $238,845 | | | 3.4% |
| The Lucid 25K evaluation 10% cheaper (same cost per pass as passing ~11% more often) | $240,619 | +$146 | 166 | 0.0% |
| The 150K evaluations 10% cheaper | $256,155 | +$8,195 | 196 | 3.4% |
| Every evaluation 10% cheaper | $268,964 | +$10,889 | 184 | 0.5% |
| Every funded payout 10% bigger | $294,192 | +$40,551 | 196 | 2.9% |

What it means: the funded accounts' payouts are by far the biggest lever (about 4 times all the evaluations together),
then the 150K evaluations (98% of the evaluation fees); the 25K Flex evaluation that rounds 21-39 worked on matters for
not going broke at the start, not for the money. A cheaper price stands in for a higher pass rate's cost effect only,
so it understates the speed effect of passing more often.

## Rounds 24-39: the "do not stop until something works" series (Dec 11-12 2026; `PREREG_R24.md` ... `PREREG_R39.md`, `r24_orb.py`, `r25_tight.py`, `r26_pro.py`, `r27_proplan.py`, `r28_addon.py`, `r29_mes.py`, `r30_hold.py`, `r31_timing.py`, `r32_cpi.py`, `r33_simple.py`, `r34_entry.py`, `r35_volume.py`, `r36_r7legs.py`, `r37_cfd.py`, `r38_combo.py`, `r39_six.py` → `results_mnq_dec2/results_r24/` ... `results_r39/`)

You asked to keep going until something works, on any market or anything at all. Each round was pre-registered and
committed before any result, picked on Dec 2019 - Nov 2022 (half A), confirmed on Dec 2022 - Nov 2026 (half B) and the
untouched NQ 2017-19 years, then run in your plan. From round 25 the race rule also counts "faster at the same pass rate":
score = (throughput / as-now's) x (pass rate / as-now's), at least 1.05 with the pass rate no more than 0.5 points under.

**Round 24: the ORB leg inside the evaluation** (its own exits: stop 0.10 ADR, target 1 ADR or the daily cap), on the
plan's six evaluation types. It passes far more often in every period and every type, but 6-9 times more slowly, so
nothing qualifies:

| Evaluation | As now: pass rate A / B / NQ, passes per 100 slot sessions | ORB only: pass rate A / B / NQ, passes per 100 slot sessions |
|---|---|---|
| Lucid 25K | 40.9% / 43.6% / 40.1%; 6.44 / 6.69 / 6.26 | 78.0% / 65.1% / 55.9%; 0.73 / 1.19 / 1.09 (58 sessions to pass) |
| Topstep 50K | 36.1% / 37.8% / 36.5%; 6.27 / 6.43 / 6.73 | 64.4% / 66.3% / 46.5%; 1.71 / 1.12 / 1.79 |

In your plan (information only) ORB-only Lucid evaluations make $98,738 against $238,845 typically over 3 years (0 of
205 starts make more; the first payout moves from month 2.2 to 6.6). Lucid allows 10 accounts at most, 5 of them funded,
so slow evaluations clog the slots; Topstep has no cap but bills monthly.

**Round 25: tight brackets with more contracts** (stop 0.08-0.30 ADR, 1-4 MNQ, target the daily cap; 120 candidates on
Lucid 25K / 50K and Topstep 50K). One qualified on half A (Lucid 50K) and failed both confirmations. Nothing else
qualified.

**Round 26: the LucidPro evaluation** (Lucid's help center: same target and max loss as Flex, no consistency rule in the
evaluation). Your own evaluation logic with the bracket's target at the whole profit target passed confirmation at 25K:

| Lucid 25K | Pass rate A / B / NQ | Passes per 100 slot sessions A / B / NQ | Sessions to pass (A) |
|---|---|---|---|
| Flex as now | 40.9% / 43.6% / 40.1% | 6.44 / 6.69 / 6.26 | 7 |
| Pro, the book with the whole target | 46.6% / 45.5% / 41.1% | 12.63 / 12.10 / 10.65 | 3 |

At 50K it failed (half B 38.4% against 39.1%).

**Round 27: LucidPro in your plan** (amended before any result with your rule: Flex until the first payout, Pro from the
start only if a lot better). LucidPro funded accounts pay only from profit above the initial max loss + $100 ($1,600 of
profit before the first payout at 25K), with a 40% rule in every payout cycle, and Pro costs about 1.6x Flex
(third-party prices; Lucid's page refused automated reading). Every version makes much less:

| Your plan, 3 years | Typical | Starts making more | Median start by start | Broke |
|---|---|---|---|---|
| **Flex as now** | **$238,845** | - | - | 3.4% |
| Flex until the first payout, then Pro 25K (your way) | $169,387 | 27 of 205 | -$64,619 | 21.5% |
| Pro 25K from the start | $184,972 | 36 of 205 | -$48,001 | 7.8% |
| Pro at every size from the start | $125,988 | 8 of 205 | -$103,119 | 8.3% |

The Pro payouts were re-derived by a separately written ledger (420 payouts in 451 accounts agree).

**Round 28: Flex with the 50% add-on** ($10 more; two winning days instead of three; the same Flex funded account).
At 25K it passes the race:

| Lucid 25K Flex | Pass rate A / B / NQ | Passes per 100 slot sessions A / B / NQ |
|---|---|---|
| 40% rule (now) | 40.9% / 43.6% / 40.1% | 6.44 / 6.69 / 6.26 |
| 50% add-on | 42.9% / 44.2% / 41.4% | 6.68 / 8.01 / 6.64 |

But in your plan it makes less: $219,838 against $238,845 typically, 79 of 205 starts more, median -$2,602, broke 17.6%
against 3.4%, year 1 $4,944 against $7,011. The extra $10 per evaluation costs more than the small pass-rate gain saves
while your pocket pays. At 50K it failed the race (half B 37.6% against 39.1%).

**Round 29: the same evaluation on MES** (micro S&P 500; Lucid evaluations can trade it at no extra cost; your
overnight signal comes from the S&P anyway). Your evaluation's logic passes less often on the S&P: 34.7% / 35.9% / 35.7%
against 40.9% / 43.6% / 40.1% on MNQ. Adding MES's drive on the sessions where MNQ has no trade helped only in half B
(44.7%, 7.10 passes per 100 slot sessions) and hurt in the other two. Nothing qualified.

**Round 30: holding the evaluation's overnight trade into the day.** Held to 16:00 it was faster in two periods and
passed more often in two: 40.2% / 44.4% / 43.3% at 7.00 / 6.62 / 6.80 passes per 100 slot sessions, against 40.9% /
43.6% / 40.1% at 6.44 / 6.69 / 6.26. It missed rule 1 by 0.3 of a point (half A's pass rate may be at most 0.5 under).
In your plan (information only) it makes much less: $187,945 against $238,845 typically, 19 of 205 starts more. Held to
10:00 or 12:00 did not qualify either.

**Round 31: when to start an evaluation** (the evaluation unchanged; a start only on days allowed by information to the
previous session). Evaluations started right after the evaluation trade lost pass more often in every period (43.5% /
47.7% / 41.1% against 40.9% / 43.6% / 40.1%): its results mean-revert. But waiting for such days costs a slot's time, so
no rule qualified (after a loss: 4.89 / 6.03 / 5.34 passes per 100 slot sessions against 6.44 / 6.69 / 6.26). In your
plan (information only), buying Lucid evaluations only after a loss makes much less ($172,839); buying them only when the
trade series is $600 or more under its high makes about the same over 3 years ($238,916 against $238,845, 93 of 205
starts more, median -$2,177) with year 1 at $10,374 against $7,011 and 0.5% broke against 3.4%, but that rule passed
only 31.9% of evaluations on the untouched NQ years against 40.1%, so it is a lead, not a result.

**Round 32: CPI mornings in the evaluation's news rule** (BLS release dates in `cpi_dates.txt`). Skipping the overnight
trade into CPI, the drive on CPI sessions, or both, moves the pass rate by under a point either way, differently in each
period (no overnight trade into CPI: 41.9% / 44.5% / 40.1% against 40.9% / 43.6% / 40.1%, at about the same speed).
Nothing qualified.

**Round 33: three simple day trades not tested before** (each replacing only the evaluation's drive). The failed-drive
reversal (a stop-and-reverse when the drive's stop is hit before noon) passed 37.1% / 42.2% / 46.3% at 6.26 / 7.38 /
7.06 passes per 100 slot sessions: worse on 2019-22, faster on 2022-26, better on the untouched 2017-19. The drive with a
noon exit passed 40.4% / 46.6% / 44.2% but more slowly (5.08 / 6.05 / 4.83). The 15-minute drive was worse everywhere.
Nothing qualified on half A.

**Round 34: entering differently.** A limit order for a pullback in the drive's direction (0.05 or 0.10 ADR better than
the 09:35 price, good until 10:25) passed only 27.3% / 27.7% of evaluations on 2019-22 against 40.9% (44.5% / 40.3% on
2022-26, 45.7% / 45.0% on 2017-19, both slower): limit orders fill mostly on the days the move is failing (adverse
selection). Trading the direction of the 08:30-09:30 pre-market move instead of the first five minutes passed 40.2% /
30.6% / 30.3%. Nothing qualified.

**Round 35: volume** (the first rules in this project that use traded volume). Heavy means above the average of the 20
sessions before. Taking the overnight trade only after heavy days (Campbell, Grossman & Wang 1993: heavy-volume moves
in big indexes tend to reverse) passed 39.4% / 44.8% / 44.9% at 6.03 / 6.88 / 6.76 passes per 100 slot sessions:
better on 2022-26 and 2017-19, worse on 2019-22, the selection half, so it does not qualify (a lead only). Drives only
on heavy or only on light opening bars cost too much speed (3.1-4.9). Fading heavy drives was clearly worse (34.7% /
28.1% / 34.7%): heavy opening drives keep going. Nothing qualified.

**Round 36: round 7's other out-of-sample passes in the race.** Round 7's noise-area breakout (Zarattini, Aziz & Barbon;
bands at 1.5 x the 21-session average move from the open, checked every 30 minutes from 10:00, as round 7 picked it) as
a third choice on sessions with no overnight trade and no drive (N1) passed 41.9% / 50.2% / 38.1% at 7.23 / 7.08 / 5.83
passes per 100 slot sessions, against 40.9% / 43.6% / 40.1% at 6.44 / 6.69 / 6.26: it qualified on 2019-22, held on
2022-26 and failed on the untouched 2017-19. In place of the drive (N2) it passed 66.0% on 2019-22 but fell apart later
(45.5% / 30.6%, half the speed). Long on Mondays in place of the drive passed 39.5% / 44.5% / 33.8%. N1 in your plan
(information only, every Lucid evaluation): $260,344 typical over 3 years against $238,845, more in 161 of 205 starts
(median +$16,113), broke 1.5% against 3.4%, year 1 $8,402 against $7,011.

**Round 37: N1 on years it had never seen** (`PREREG_R37.md`, the decision fixed before the run). The Nasdaq-100 CFD
(HistData, the project's first file) made into 5-minute bars, evaluations started Feb 15 2011 - Dec 2016 (the engine's
first tradable session; the plan said Jan 3, a 6-week difference): N1 passed 38.7% at 5.57 against 39.7% at 4.97,
faster but 1.0 point lower (the floor is 0.5), score 1.09; pooled with 2017-19, 38.5% / 5.64 against 39.8% / 5.35, score
1.02. It fails, so it stays a lead (added to the forward test, judged on speed). Why: with a fixed $600 / $500 bracket
at 1 MNQ, the noise-area trades on idle sessions won 70% (+$122 a trade) on 2019-22 and 63% (+$103) on 2022-26, but
52% (+$4) on 2017-19 and 55% (+$5) on 2011-16: the edge belongs to the 2020s market so far.

**Round 38: the three leads together** (`PREREG_R38.md`; you asked whether they can be used). Each lead unchanged, in
the race on all four periods (2019-22 / 2022-26 / 2017-19 / 2011-16 CFD) and in your plan (every Lucid evaluation):

| | Pass rate (four periods) | Passes per 100 slot sessions | Plan: 3 years typical | More in (of 205) | Broke |
|---|---|---|---|---|---|
| As now | 40.9 / 43.6 / 40.1 / 39.7% | 6.44 / 6.69 / 6.26 / 4.97 | $238,845 | | 3.4% |
| N1 alone | 41.9 / 50.2 / 38.1 / 38.7% | 7.23 / 7.08 / 5.83 / 5.57 | $260,344 | 161 | 1.5% |
| S1 alone | 37.1 / 42.2 / 46.3 / 39.1% | 6.26 / 7.38 / 7.06 / 5.87 | $225,089 | 63 | 4.4% |
| T1 alone | 43.6 / 49.1 / 31.9 / 38.9% | 6.02 / 6.52 / 4.33 / 4.88 | $238,916 | 93 | 0.5% |
| N1 + S1 | 38.1 / 45.8 / 44.6 / 37.7% | 7.50 / 7.98 / 7.77 / 6.52 | $234,597 | 111 | 3.9% |
| N1 + T1 | 44.0 / 55.5 / 29.4 / 39.2% | 6.28 / 6.73 / 3.73 / 5.47 | $261,450 | 138 | 3.9% |
| All three | 40.6 / 48.3 / 37.8 / 39.3% | 6.68 / 7.31 / 5.18 / 6.50 | $224,772 | 103 | 6.3% |

No combination holds in all four periods, so nothing changes. S1 and T1 on 2011-16 (their first run there) were close
but below the pass-rate floor (S1 39.1% at 5.87, T1 38.9% at 4.88, against 39.7% at 4.97). Adding S1 makes evaluations
faster but fail more often, which costs money in the plan; adding T1 to N1 earns about the same as N1 with more broke
starts. Of the three, N1 alone remains the only one that earns more without more risk on 2019-26, and it still fails
on 2011-19.

**Round 39: the six profitable strategies never run in today's race** (`PREREG_R39.md`; you asked to hunt through all
of them). Each exactly as its round built it for its entry and time exit, with the evaluation's bracket: A09 (round 18),
PDL (round 17), round 19's three near-misses (late-day momentum, the 60-minute ORB with stop orders, the overnight-level
failed breakout) and the W+Z indicator's Williams breakout; each as a third choice (the overnight trade, else the
drive, else it) and in place of the drive, on 2019-22 / 2022-26 / 2017-19 / 2011-16 (score against as now; as now passes
40.9 / 43.6 / 40.1 / 39.7% at 6.44 / 6.69 / 6.26 / 4.97):

| Strategy | As a third choice: pass rates (scores) | In place of the drive: pass rates (scores) |
|---|---|---|
| A09 | 39.5 / 50.7 / 39.0 / 38.6% (1.06 / 1.42 / 0.97 / 1.32) | 51.2 / 42.3 / 36.4 / 38.0% (1.52 / 0.91 / 0.69 / 1.29) |
| PDL | 37.1 / 44.8 / 35.7 / 36.3% (0.90 / 1.16 / 0.93 / 1.11) | 36.8 / 31.7 / 28.4 / 32.5% (0.83 / 0.57 / 0.58 / 0.80) |
| Late-day momentum | 41.6 / 44.6 / 38.9 / 37.7% (1.00 / 1.01 / 1.02 / 0.99) | 59.2 / 33.1 / 17.1 / 24.0% (0.78 / 0.19 / 0.09 / 0.22) |
| 60-minute ORB | 38.5 / 46.7 / 41.2 / 36.0% (1.00 / 1.15 / 1.17 / 1.00) | 51.2 / 45.0 / 34.5 / 32.5% (1.00 / 0.55 / 0.49 / 0.52) |
| Overnight-level failed breakout | 39.5 / 42.4 / 40.1 / 39.1% (1.04 / 1.01 / 1.15 / 1.30) | 41.9 / 30.1 / 26.9 / 36.2% (0.94 / 0.46 / 0.49 / 0.89) |
| Williams breakout | 36.0 / 45.3 / 41.1 / 36.5% (0.95 / 1.25 / 1.03 / 1.20) | 37.5 / 38.4 / 30.9 / 33.8% (0.88 / 0.86 / 0.70 / 1.00) |

Only A09 in place of the drive qualified on 2019-22 (51.2% at 7.84), and it failed all three confirmations, so nothing
changes. As in rounds 36-38, a third choice mostly makes evaluations faster at a similar or slightly lower pass rate;
none is the step up the race needs.

A placebo for scale (`coinflip_eval.py`): the same evaluation with a coin-flip direction on every trade (same sessions,
legs and bracket) passes 35.5% / 33.8% / 32.0% on average over 20 coin flips against your signals' 40.9% / 43.6% /
40.1%; 3, 1 and 1 of the 20 did as well. The signals' edge is real, and much of the pass rate is the bracket and rules.

**What a cheaper evaluation is worth** (`price_whatif.py` → `results_price_whatif/`; a what-if, not a strategy test).
Every idea that passed the race lost in your plan on cost, so: your plan with the Lucid 25K Flex evaluation at lower
prices, everything else as it is. At $45.50 (about Lucid's list price with the optional daily loss limit on, less your
30%, from a third-party price table) the typical 3 years is $243,476 against $238,845, 170 of 205 starts make more
(median +$128 a start), none go broke (3.4% now), and you put in $864 against $905. At $40.00: $245,382, 0% broke.
If your checkout offers the daily loss limit and you bought it off, check the price with it on: your evaluation's
largest planned loss in a day is today's bracket, about $600 at 25K.

**Checks** (all passed): every "as now" reproduces `account.run_eval` with each type's own rules on every start; every
plan "as now" reproduces `startbig.py`'s ladder in every column; round 30's 09:30 window built from the bars equals
the engine's on every session; round 35's volume measures, recomputed from the raw volume file by separately written
code, agree on all 1,803 + 649 sessions; round 36-37's noise-area entries, written separately, agree on every
session of the three files, and round 37's 5-minute CFD bars rebuilt separately agree on every bar; round 38's
combined class with its parts off / only S1 / only N1 equals run_eval / round 33 / round 36 on every start of all four
periods, and T1, S1 and N1 alone reproduce rounds 31, 33, 36 and 37; round 39's three round-19 strategies from round 19's
kernels equal its separately written py_run on every session of all three files; confirmed ORB-type picks' half-B trades were
recomputed on the raw bars and their results re-derived with each type's rules written out separately.

**What it means.** About 305 candidates have now been run in the evaluation race (rounds 21-39). Two passed it (Pro
with the whole target, Flex with the add-on), and both make less in your plan because they cost more. What your plan
needs is cheap passes, and your current $50.30 LucidFlex 25K evaluation, traded as the indicator does, is still the best
found. The indicator stays v2.7.6.

## Round 23: a different strategy in the evaluation race (Dec 11 2026; `PREREG_R23.md`, `r23_strats.py`, `r23_check.py` → `results_mnq_dec2/results_r23/`)

You meant a different strategy for the same race. The race is unchanged: Lucid 25K, today's bracket ($600 stop cap,
$500 target cap), one trade a session. What changes is the strategy that picks each session's trade.

**The test** (`PREREG_R23.md`, commit 9889fd3, before any result): 15 candidates.
- **6 published rules**, each as the evaluation's only trade:
  - always long at 09:35 (the index drift; the control);
  - gap fade at 09:35 (Lou, Polk & Skouras 2019);
  - 20-session time-series momentum (Moskowitz, Ooi & Pedersen 2012);
  - intraday momentum at 10:00, the move from the prior close (Gao, Han, Li & Zhou 2018);
  - turn of the month (Lakonishok & Smidt 1988);
  - short-term reversal.
- **3 hybrids:** the overnight trade, else the gap fade, the 10:00 momentum or long at 09:35.
- **6 models of the race's own outcome** (Lopez de Prado 2018, triple-barrier labels and meta-labeling): logistic
  regressions fitted on half A that predict whether a fresh $600 / $500 bracket wins.
  - A learned day trade: the overnight trade, else the side the model favours, at a threshold of 0.50 / 0.55 / 0.60.
  - A meta-labeled book: the book's trades, each taken only when the model gives it at least 0.50 / 0.55 / 0.60.

**Result: two qualify on Dec 2019 - Nov 2022, and the pick fails in both later periods, so nothing changes.**

| Candidate | Pass rate A / B / NQ | Passes per 100 slot sessions A / B / NQ | Sessions with a trade (A) |
|---|---|---|---|
| **As now** (overnight, else the 09:35 drive) | 40.9% / 43.6% / 40.1% | 6.44 / 6.69 / 6.26 | 79% |
| The pick: overnight, else intraday momentum 10:00 | 50.9% / 36.3% / 31.8% | 7.53 / 5.54 / 5.54 | 93% |
| Learned day trade 0.50 (the other qualifier) | 45.4% / 33.9% / 35.1% | 7.57 / 6.39 / 7.04 | 97% |
| Meta-labeled book 0.60 | 74.4% / 55.7% / 41.5% | 2.58 / 1.25 / 1.48 | 19% |
| Meta-labeled book 0.55 | 54.7% / 35.3% / 49.8% | 4.30 / 3.60 / 4.73 | 46% |
| Meta-labeled book 0.50 | 44.2% / 43.7% / 41.4% | 6.10 / 6.04 / 5.45 | 70% |
| Intraday momentum 10:00 alone | 40.9% / 33.6% / 34.0% | 6.89 / 5.48 / 6.38 | 89% |
| Always long 09:35 | 36.2% / 36.2% / 30.5% | 6.26 / 7.42 / 7.39 | 97% |
| Short-term reversal | 34.8% / 30.9% / 29.1% | 7.59 / 6.03 / 5.30 | 96% |
| Time-series momentum | 32.0% / 28.7% / 28.0% | 6.26 / 6.94 / 7.06 | 96% |
| Gap fade | 26.4% / 33.9% / 33.4% | 4.71 / 4.91 / 6.04 | 77% |
| Turn of the month | 30.7% / 31.0% / 14.8% | 1.48 / 1.80 / 0.99 | 19% |

- **No published rule beats the book in any period.** Even always long passes only 36% / 36% / 31%.
- **Both qualifiers fell apart later.**
  - The pick passed 50.9% on 2019-22, then 36.3% on 2022-26 and 31.8% on 2017-19.
  - The learned day trade passed 45.4%, then 33.9% and 35.1%.
  - The 10:00 momentum worked in the trending markets of 2020-22, not after.
- **The day models predict almost nothing.** Their coefficients are near zero, and in half A 55.5% of long brackets and
  51.0% of short ones won, so the learned side is mostly long.
- **The strictest filter buys pass rate with time.** The meta-labeled book at 0.60 passed 55.7% on 2022-26 and 41.5% on
  2017-19, but it trades on 19% of sessions and is 4-5 times slower. That is round 21's trade-off again.
- The plan check was not run: no pick passed confirmation, and both qualifiers are worse than the book later, in pass
  rate and in speed.

**Checks** (all passed):
- No look-ahead: 176 features and signals of 8 random sessions were recomputed from the data cut at 18:10 / 09:35 /
  10:00, and agree. The ADR was recomputed on the cut data by the rule written again, because the loader's own table
  ends the day after the cut data's last session; it equals the full data's.
- Every logistic fit has a zero gradient by separately written finite differences (largest 5.7e-9).
- As now through the strategy-driven evaluation equals `account.run_eval` on every start of the three periods.
- The pick's 5,871 half-B trades (1,467 overnight, 4,404 at 10:00) were recomputed on the raw 5-minute bars and agree.
  All 1,027 results were re-derived with Lucid's rules written out separately and agree.
- `r23_check.py`: 63 figures of as-now, the pick and the meta-labeled book at 0.60 were recomputed with a separate slot
  loop, and agree.

**What it means.** Rounds 7 and 16-19 searched thousands of strategies for profit per trade. This round put 15 more
straight into the evaluation race. The book's evaluation trade (overnight, else the 09:35 drive) is still the best way
to run the race found so far. The indicator stays v2.7.6.

Reproduce:
```
ONR_OD_K=0.05 python3 -I r23_strats.py screen MNQ_DIR NQ1719_DIR results_mnq_dec2/results_r23
ONR_OD_K=0.05 python3 -I r23_check.py MNQ_DIR NQ1719_DIR results_mnq_dec2/results_r23
```

## Round 22: a race-optimal evaluation (Dec 11 2026; `PREREG_R22.md`, `r22_race.py`, `r22_check.py` → `results_mnq_dec2/results_r22/`)

After round 21 you asked for "another mechanism from literature or not based on this exact same race". The evaluation
is a race: reach +$1,250 before the trailing floor. The literature on such races:
- Dubins & Savage, *How to Gamble If You Must* (1965); Pestien & Sudderth, "Continuous-time red and black" (1985):
  bold play is best in an unfavourable game, timid play in a favourable one, and with odds that depend on where you
  are (the trailing floor, the capped target) neither need be best.
- Grossman & Zhou (1993): with a floor that trails the high, risk in proportion to the cushion above the floor.
- Renewal-reward and semi-Markov decision processes (Fox 1966, Lippman 1971): with evaluations back to back in a slot,
  passes per session = P(pass) / sessions per evaluation, so the policies to look at maximize P(pass) - lambda x sessions.

**The test** (`PREREG_R22.md`, commit e379592, before any result): 29 candidates.
- **25 race-optimal policies**, one for each lambda = 0.01 x 1.15^i (i = 0..24). Each is solved exactly (policy
  iteration) on a model of the race built from half A's 762 sessions. In each of 1,760 states (balance and high, in
  $25 steps) and for each signal (the overnight trade; a drive of 0.05-0.10 ADR; a drive of 0.10 ADR or more) it
  either skips or picks one of 741 brackets (stop $25-$975, target $50-$500).
- **4 Grossman-Zhou rules:** stop = k x (cushion - $5), with k = 0.4 / 0.5 / 0.6 / 0.8.

Every candidate was then run on the real order of sessions. The rules were round 21's: pick on half A (Dec 2019 - Nov
2022), confirm on half B (Dec 2022 - Nov 2026) and the untouched NQ years (2017-19), then your plan.

**Result: one policy qualifies in half A and it fails confirmation, so nothing changes.**

| Candidate | Pass rate A / B / NQ | Passes per 100 slot sessions A / B / NQ | Sessions to fail (A) | Over within 5 sessions A / B / NQ |
|---|---|---|---|---|
| **As now** | 40.9% / 43.6% / 40.1% | 6.44 / 6.69 / 6.26 | 5 | 44.2% / 44.8% / 37.9% |
| The pick (lambda 0.0201) | 45.1% / 44.5% / 38.1% | 7.40 / 6.08 / 5.34 | 4 | 50.0% / 48.0% / 43.8% |
| The slowest (lambda 0.01) | 62.1% / 42.5% / 41.1% | 3.03 / 1.66 / 2.03 | | |
| The model's fastest (lambda 0.0936) | 37.4% / 39.4% / 39.0% | 8.41 / 9.46 / 7.74 | 3 | 68.6% / 69.8% / 62.2% |
| Grossman-Zhou, k 0.6 | 39.2% / 44.7% / 38.4% | 4.26 / 4.73 / 3.33 | | |

- **The pick** passes 4.2 points more often in half A and is faster there. But in half B it passes only 0.9 points more
  and is 9% slower, and on the NQ years it passes 2.1 points less and is 15% slower. It fails both tests in both.
- **The slow policies are the clearest overfit.** The slowest passes 62% in half A (the model said 64%), but 43% and
  41% on the other periods. Its tiny drive stops ($75-$125 with $475 targets) fit half A's particular trades.
- **One effect does hold in every period: bold play.** The model's fastest policy risks almost the whole cushion on
  every trade ($975 stop, $500 target): three wins in a row pass, and any loss ends the evaluation the same day. It
  makes 24-41% more passes per 100 sessions in all three periods, at a pass rate 1-4 points lower. It was not the
  pre-registered pick (it fails rule 1's pass-rate test).
- In your plan (for information; its Lucid 50K and 150K policies were solved the same way) bold play makes much less.
  The typical 3 years is $181,934 against $238,845, with 43 of 205 starts making more, a median of -$46,659 start by
  start and 4.9% broke against 3.4%. Year 1 is $2,528 against $7,011, and the business pays $95,934 in evaluations
  and fees against $87,566.
- The Grossman-Zhou rules do no better: k 0.4-0.6 are 29-64% slower in every period, and k 0.8 passes 3-4 points
  less often.

**Checks** (all passed):
- The solver agrees with a separately written value iteration on a synthetic race (largest difference 1.6e-14).
- All 121,440 moves of the Lucid 25K grid agree with Lucid's rules worked in $.
- Every race-optimal policy's pass rate and length from the solve agree with a Monte Carlo of the model (200,000
  evaluations) within 4 standard errors.
- As now through the policy-driven evaluation equals `account.run_eval` on every start of the three periods. The plan
  as now equals `startbig.py`'s ladder in every column.
- The pick's 5,647 half-B trades and the fastest policy's 3,677 were recomputed on the raw 5-minute bars, and agree.
  All 1,027 results of each were re-derived with Lucid's rules written out separately, and agree.
- `r22_check.py`: 42 figures of as-now and the fastest policy recomputed with a separate slot loop agree.

**What it means.** Rounds 21 and 22 together cover both directions:
- Calmer evaluations (round 21) pass more often but slowly. Your plan makes more in year 1 and less over 3 years in
  most starts.
- Bolder ones (round 22) pass less often but quickly. Your plan makes far less, because every pass costs more fees
  while your pocket is paying for them.
- Tuning the bracket state by state on 2019-22 did not carry over to other years.

Your evaluation already sits where your plan makes the most. The indicator stays v2.7.6.

Reproduce:
```
ONR_OD_K=0.05 python3 -I r22_race.py screen MNQ_DIR NQ1719_DIR results_mnq_dec2/results_r22
ONR_OD_K=0.05 python3 -I r22_race.py plan MNQ_DIR results_mnq_dec2/results_r22 16
ONR_OD_K=0.05 python3 -I r22_check.py MNQ_DIR NQ1719_DIR results_mnq_dec2/results_r22 16
```

## Round 21: a better way to pass the evaluation (Dec 11 2026; `PREREG_R21.md`, `r21_evals.py`, `r21_check.py` → `results_mnq_dec2/results_r21/`)

You asked for a better way to pass the evaluation ("thats the biggest goal"). The evaluation takes one bracket trade a
session: the 18:10 overnight trade, else the 09:35 opening drive (the first five minutes moved at least 0.05 ADR). At
Lucid 25K that is 1 MNQ with a $600 stop and a $500 target, so three wins pass before two losses fail.

**The test** (`PREREG_R21.md`, commit e32a38e, before any result): 54 settings, every mix of
- the trades: as now; the drive only; as now, else the 10:30 IB breakout (round 6's fallback);
- the evaluation's drive threshold: 0.05 (as now), 0.10, 0.15 (funded accounts keep 0.05);
- the bracket caps (stop x, target x): (1, 1) as now; (0.75, 1); (0.53, 1), so three losses fit inside $1,000;
  (1, 0.84), a $420 target, so three wins still pass; (0.75, 0.84); (0.53, 0.84).

A Lucid 25K evaluation (40% rule) started on every session at 0.75 tick and $1.00 commission, traded alone. The pick had
to come from evaluations started Dec 20 2019 - Nov 30 2022 (half A): at least as many passes per 100 sessions of one slot
as now, and a pass rate 2+ points higher. It then had to hold on Dec 2022 - Nov 2026 (half B), on the untouched NQ years
(Jan 12 2017, the first session with a 14-session range, to Jun 28 2019) and in your plan.

**Result: no setting qualifies in half A (0 of 53), so the round ends and nothing changes.** Every setting that passes
more often is slower:

| Setting | Pass rate A / B / NQ | Passes per 100 slot sessions A / B / NQ | Sessions to pass / fail (A) | Over within 5 sessions A / B / NQ |
|---|---|---|---|---|
| **As now** (overnight, else drive 0.05; $600 / $500) | 40.9% / 43.6% / 40.1% | 6.44 / 6.69 / 6.26 | 7 / 5 | 44.2% / 44.8% / 37.9% |
| Drive 0.10 | 43.7% / 54.0% / 47.9% | 4.66 / 5.41 / 4.96 | 9 / 7 | 28.7% / 29.5% / 24.1% |
| Drive 0.10, stop x0.75 ($450) | 48.6% / 48.0% / 42.9% | 3.81 / 3.74 / 3.10 | 14 / 9 | 16.1% / 19.6% / 15.8% |
| Drive 0.10, stop x0.53 ($318), half A's top pass rate | 49.9% / 46.3% / 52.3% | 3.02 / 3.35 / 2.74 | 15 / 12 | 9.6% / 15.0% / 7.6% |
| IB fallback, drive 0.10, stop x0.53 | 46.5% / 45.2% / 42.3% | 3.81 / 4.73 / 4.04 | 11 / 9 | 17.2% / 26.1% / 23.6% |
| Drive only | 31.6% / 44.7% / 39.2% | 4.89 / 6.40 / 6.74 | 6 / 5 | 50.5% / 46.1% / 42.5% |
| IB fallback (drive 0.05), half A's fastest | 36.6% / 46.7% / 37.7% | 6.73 / 7.28 / 6.26 | 5 / 5 | 57.6% / 52.6% / 53.0% |

A stricter drive takes fewer trades, and a smaller stop lets an evaluation survive a third loss, so each evaluation runs
longer. The IB fallback is the only faster one, and it passes less often. Every setting is in `settings_slip0.75.csv`.

**Your plan with the leads (for information only: with no pick, rule 3 decides nothing).** `startbig.py`'s ladder, 205
starts, 36 months, 0.75 tick, with the setting on Lucid's evaluations (Topstep's Combines as now):

| On Lucid's evaluations | 3 years, typical | Starts making more | Difference start by start: median (average) | Broke | Year 1, typical | First payout month |
|---|---|---|---|---|---|---|
| **As now** | $238,845 | - | - | 3.4% | $7,011 | 2.2 |
| Drive 0.10 | $242,759 | 79 of 205 | -$9,102 (-$20,702) | 3.4% | $9,295 | 2.5 |
| Drive 0.10, stop x0.75 | $248,966 | 75 of 205 | -$11,994 (-$25,213) | 3.9% | $9,501 | 2.7 |
| Drive 0.10, stop x0.53 | $150,610 | 15 of 205 | -$69,961 (-$86,110) | 1.0% | $5,521 | 2.8 |

- The first two make more in year 1, and less over 3 years in most starts. Their typical 3-year figure is a little higher
  because each column's middle start is a different date; compared date by date, most starts make less.
- On every evaluation (Topstep's Combines too) each makes far less: a median -$57,648 / -$58,678 / -$144,542 a start.

**Checks** (all passed):
- As now equals `account.run_eval` on every start of the three periods; the plan as now equals `startbig.py`'s ladder in
  every column (in each of the three plan runs).
- The bracket caps for a fresh evaluation on Nov 20 2026 (ADR 685.1 points), checked against the formula: 1 MNQ in every
  case, stop $600 / $450 / $318 (commission inside), target $500 / $420.
- `r21_check.py`: as now and the drive-0.10 lead recomputed with `account.run_eval` itself and a separately written
  session-by-session slot loop; all 42 figures agree.
- The drive-0.10 lead's 5,990 trades in the 1,027 evaluations started in half B recomputed on the raw 5-minute bars
  (round 12's reader): same entries and exits. All 1,027 results re-derived from those trades with Lucid's rules written
  out separately agree.

**What it means.** Your evaluation is already the fastest way to pass of everything tried here, in rounds 3, 16 and 17
and in the smaller-risk test. Its pass rate is set by the trade's edge: at 56% winners with a $600 stop and a $500
target, three wins before two losses is about 41%. Raising it means fewer or smaller trades, and that slows every pass.
The indicator stays v2.7.6. Its drive threshold is one 0.05 for the evaluation and the funded accounts, so an
evaluation-only 0.10 would need a new input.

Reproduce (`MNQ_DIR` = your MNQ file's folder, `NQ1719_DIR` = the NQ 2017-19 folder):
```
ONR_OD_K=0.05 python3 -I r21_evals.py screen MNQ_DIR NQ1719_DIR results_mnq_dec2/results_r21 0.75
ONR_OD_K=0.05 python3 -I r21_evals.py plan MNQ_DIR results_mnq_dec2/results_r21 now,0.10,1.0,1.0 0.75
ONR_OD_K=0.05 python3 -I r21_evals.py plan MNQ_DIR results_mnq_dec2/results_r21 now,0.10,0.75,1.0 0.75
ONR_OD_K=0.05 python3 -I r21_evals.py plan MNQ_DIR results_mnq_dec2/results_r21 now,0.10,0.53,1.0 0.75
ONR_OD_K=0.05 python3 -I r21_evals.py rawcheck MNQ_DIR results_mnq_dec2/results_r21 now,0.10,1.0,1.0 0.75
ONR_OD_K=0.05 python3 -I r21_check.py MNQ_DIR NQ1719_DIR results_mnq_dec2/results_r21
```

## Website v48: every year of the friend's ONR Morning v1 (Dec 31 2026, night; `site_v48.py` → `results_mnq_dec2/results_site_v48/`, `site_v48/`)

- **New tab, ONR Morning:** what it does each day; every year as a chart and a table; the running total; evaluations, funded accounts and a year of buying by start year; all 192 months; a year to pick, with its days, its months and every trade; how its trades ended; weekdays, sides and ranges; round 70 against your plan, also with a late stop; the six mistakes; the fixed copy's whole code with a Copy button; the last 60 trades with prices; the checks. Your plan stands beside it wherever there is money.
- **Only on the private website:** the fixed copy's code and the prices of the last 60 trades (`am_code.csv`, `am_recent.csv`). `site_v48.py` writes them into a folder outside this repository.
- **Research:** round 70. **Indicator:** TradingView took v2.9 without an error when you saved it on Dec 30. **Pictures:** all 13 pages taken again, because every page shows the new tab.
- **A packed page:** one stored document holds at most 262,144 bytes, and the page is 288,763. `pack()` in `site_v48.py` leaves out what nobody sees, such as line breaks between blocks: 258,363 bytes. In a browser both files give the same page, 3,239 elements and 271,558 characters (`site_v48_same.js`); on v47, 24 page views with and without packing had all 24,195 elements in the same place. The next big page needs room first.

**Checked:** the numbers on the new page against the result files and this README while it is built; 42 page views in the real viewer at three widths, light and dark: no error, nothing empty, nothing wider than the screen; each of the 16 years picked: rows, sums, headings and charts, 0 differ; the last 60 trades
against the list that the indicator itself keeps, 0 differ; both Copy buttons give the files exactly (82,726 and 46,333 characters); 216 pictures, none broken; after publishing the three page files and 115 data records were read back, 0 differ.

```bash
cd backtest/onr
ONR_OD_K=0.05 python3 -I site_v48.py results_mnq_dec2/results_site_v48 site_v48 WORK_DIR FIXED_FILE.pine PRIVATE_DIR     # WORK_DIR as in r70_years.py
node site_v48_same.js site_v48
```

## Website v47: the numbers with Dec 14 in one contract (Dec 30 2026, night; `site_v47.py` → `results_mnq_dec2/results_site_v47/`, `site_v47/`)

- **Today:** the range after Dec 30 (544 points), every distance and risk that follows from it, the risk of the last signals, the strategy's result since Nov 23 (+5.62), the calculator's default, and pictures of the page taken again. It says that the indicator's panel is right when the two differ.
- **Research:** the data error under the corrections, and four corrections that quoted a number from it. **Indicator:** one sentence about the old rounding.
- **Checked:** 39 page views in the real viewer without an error, the calculator 11,088 settings, 0 differ, and 3 files and 102 records read back after publishing, 0 differ.

## Website v46: the closer stop and indicator v2.9 (Dec 30 2026, evening; `site_v46.py` → `results_mnq_dec2/results_site_v46/`, `site_v46/`)

- **Today:** up to two trades a day on the funded Lucid 25K, with the first hour's stop after a drive; the drive's trigger in full ticks; the figures of such an account (`funded_day_closer.txt`); the calculator with the closer stop; which inputs to check.
- **Indicator:** v2.9 with its whole code, how to put it over v2.8 or v2.8.1, its inputs and rows, what was wrong in v2.8.1, the alarm's levels of the two 25K accounts.
- **Research:** the closer stop is in, and what it costs; round 69; four corrections. **Your plan:** says that its figures count neither of Dec 30's changes. **Pictures:** these four pages taken again.

**Checked:** in the real viewer all 13 pages at three widths, light and dark: nothing empty, no errors; the Copy button gives the file exactly (82,726 characters); the calculator against `account.py` and round 69's rule for 12 accounts and 11,088 settings, 0 differ; after publishing the
three page files and 102 data records were read back, 0 differ.

```bash
cd backtest/onr
ONR_OD_K=0.05 python3 -I site_v46.py results_mnq_dec2/results_site_v46 site_v46
```

## Website v45: a funded Lucid 25K without the 3:10 PM trade (Dec 30 2026; `site_v45.py` → `results_mnq_dec2/results_site_v45/`, `site_v45/`)

- **Today:** the funded Lucid 25K's day without the overnight trade, the distances and signals after Dec 30, the figures of such an account (`funded_day_skip.txt`), the meter after Dec 30, the calculator without the overnight trade at the two 25K accounts, the settings and the phone alarms.
- **Indicator:** v2.8.1 with its whole code, what was wrong in v2.8, how to put it over v2.8.
- **Research:** Dec 30 with rounds 68 and 69; every round and every correction. **Your plan:** says that its figures still count the funded overnight trade. **Pictures:** these four pages taken again.

`site_v45.py` starts from the committed v44 and replaces its parts; the tables equal this README's typed ones, the code on the page is the indicator's file.

**Checked:** in the real viewer all 13 pages at three widths, light and dark: nothing empty, no errors; the Copy button gives the file exactly (82,657 characters); the calculator against `account.py` for 12 accounts and 8,316 settings, 0 differ; after publishing the
three page files and 102 data records were read back, 0 differ.

```bash
cd backtest/onr
ONR_OD_K=0.05 python3 -I site_v45.py results_mnq_dec2/results_site_v45 site_v45
```

(The site's older builders need the indicator and the meter of their day: check their commit out first.)

## Website v44: the new plan, the indicator with its whole code, and the prop firms (Dec 23 2026; `site_v44.py` → `results_mnq_dec2/results_site_v44/`, `site_v44/`)

You asked for everything to go into the indicator and onto the website. Thirteen tabs now, in this order:

- **Today:** what to do and when, for the plan of Dec 23. New: check first whether your chart is late (TradingView's free plan shows CME futures 10 minutes late), how to trade on time without paying, what being late costs, and every holiday to the end of 2027.
- **Your plan** (new content): the six steps, when to buy what, from which profit to ask for which payout, the average months, what three years can bring, another limit on your own money, and why the typical three years fell from $283,950 to $175,417.
- **Indicator** (new): the whole code of v2.8 with a Copy button, how to put it on the chart, every input, every row of the panel, and the alarm's levels for each kind of account.
- **Prop firms** (new): the 44 firms, which of them can be trusted, and $1,000 at each with its average months.
- **Scaling study, 5-year test, Topstep, Lucid, Every year, Details, Old plan:** the older pages. Each says at its top that it was made with an older plan. "Old plan" is the plan of Dec 3.
- **Research:** 18 wrong statements with the right ones beside them, what makes more and what costs most, rounds 64 to 67, and one table of all 67 rounds (47 lines, because rounds that belong together share one).
- **Pictures:** 190 new pictures of the corrected pages. The ones of Dec 22 still showed the old plan.

`site_v44.py` writes 26 data files (23 new ones; the corrections, the rounds and the pictures are renewed) from the result files of rounds 64 to 67, the audit and the indicator's own code. It stops if a table differs from this README, if an input's or a
row's name isn't in the indicator, if the code on the page isn't the file, or if v43 no longer rebuilds unchanged. The published descriptions of twelve older data files say now which plan they belong to.

**Checked before and after it went live:**
- Every tab at 1200, 760 and 400 pixels, light and dark (78 views): no script error, no empty table, no sideways scrolling.
- The calculator against `account.py`: 12 kinds of account, 8,316 settings, 0 differ. The table of limits on your own money against its file: 378 cells, 0 differ.
- The Copy button in the real viewer: the clipboard holds `indicators/onr_book.pine` character for character. When the browser refuses, the page selects the code for you; with a damaged data file it refuses to copy.
- Read back from the site: the three page files and all 100 data files' records are the ones that were tested.

```bash
cd backtest/onr
ONR_OD_K=0.05 python3 -I site_v44.py results_mnq_dec2/results_site_v44 site_v44
```

## Website v43: your trading day, how to scale, and every correction (Dec 22 2026; `site_v43.py` → `results_mnq_dec2/results_site_v43/`, `site_v43/`)

You asked for the website to be updated completely. It has ten tabs now, in this order:

- **Today** (new, opens first): what to do and when in Pacific time, for an evaluation and for a funded account; what I told you wrong
  on Dec 17; a calculator that says which trades fit on any day, for any account size and cushion; the last seven overnight
  signals and what each made; the inputs to check on the funded chart; free phone alarms; the holidays.
- **Scaling** (new): your $1,000 step by step with payouts first, and the odds for the full edge and for a quarter, half or all of it gone; the plan
  in five steps; the road map and the money month by month for exactly that plan; what another limit on your own money would change. Then the study
  behind it: every buying pace, what to expect with a pocket that always pays again, what can go wrong, ten years, what your own money
  should buy first.
- **Your plan, 5-year test, Topstep, Lucid, Every year, Details:** the pages of v42, corrected. The first step of "Your plan" says payouts first now;
  its figures were made the old way and say so. The old front page is the
  "5-year test" now and says why it can't be bought like that any more. Topstep opens with its rules of December 2026 and
  what each does to the income.
- **Research:** first everything that was wrong, then the web hunt with all 683 strategies one by one, gold, and one table of
  all 63 rounds. The tests of Dec 3 to Dec 9 follow in full.
- **Pictures** (new, you asked for it): every page as a picture, on a computer, on a computer in dark colors and on a phone. They were taken
  fresh from the corrected pages (`site_pictures.py`), because pictures from earlier in the day still showed the wrong $1,000 figures.

`site_v43.py` writes 26 data files (25 new ones and Topstep's changed rules) from the result files of rounds 59 to 63 and of the audit. It stops if a figure isn't in this
README as typed, and checks that v42's data and page still rebuild unchanged.

**Faults of the old pages that are fixed too:**
- Details and Topstep called your 5-minute file the only price data on every page. Today, Scaling and the tests since Dec 17
  run on the rebuild from your 1-minute files, and the pages say so now.
- Details said the first-hour trade goes on the drive's side, without the days that have no drive (both sides then).
- On a phone the table of data files on Details had rows a screen tall, and lists had no bullets or numbers.
- Two Topstep tables wrote their header rows from outside their drawings, against the page's own rules.
- The color legend of the month table said "darker is bigger", which is the wrong way round in the dark theme.

**Checked before it went live:**
- Every tab at 1200, 760 and 400 pixels, light and dark: no script error, no empty table, no sideways scrolling, no broken link.
- The calculator against `account.py`: 6,237 settings, 0 differ. The table of limits on your own money against its file: 378 cells,
  0 differ.
- The published page and its data read back: identical to the build. All 77 data files are there.

The first version (the morning of Dec 22) still had the 3-year figures that stopped 7 trading days early; they were replaced the
same day (see "Everything checked again"). The next one had the wrong figures for small limits on your own money; they were replaced the same
day too (see round 63). Since you chose payouts first, later that day, every table about your $1,000 shows that plan: the odds, the road map, the
months, the limits and the ten years.

```bash
cd backtest/onr
ONR_OD_K=0.05 python3 -I site_v43.py results_mnq_dec2/results_site_v43 site_v43
```

## Website v42: every test since the plan, and every page checked current (Dec 10 2026; `site_v42.py` → `results_mnq_dec2/results_site_v42/`, `site_v42/`)

You asked for the website to be updated completely. The Research tab now has every test since the plan was set,
newest first:
- the Fed-day test and the search (Dec 9, v41);
- the other session's three rounds (Dec 8 to Dec 9: rounds 16 to 18, on its rebuild of the NQ and S&P 500 data, said
  so on the page);
- round 15's four ideas (Dec 8);
- rounds 10 to 14 (Dec 3 to Dec 7).

The page head says the tests run Dec 3 to Dec 9, newest first.

`site_v42.py` writes one new dataset, `dec8_numbers` (30 figures). It reads them from round 15's CSV files and from
rounds 16 and 17's `stage_p.csv` and plan summaries, and checks each against its round's `summary.txt` and the
README's typed figures. It also rebuilds v41's 5 datasets and page and checks they are unchanged.

**The rest of the site is current:**
- `site_v39.py` and `site_v40.py`, rerun today, rebuild all 46 older data files byte for byte;
- the site's 46 data entries point at the same uploads that were read back byte for byte when v40 was published.

Nothing they show has changed since: no round since then changed the indicator or the plan.

**Checks:**
- The page passed the headless-browser harness on all 52 files: 42 drawings run 449 times, every figure equal to its
  cell, no empty table, no error, no broken link, and every page within a 390-pixel phone screen.
- After publishing, the page and the new file were read back from the site, each identical to `site_v42/` and
  `results_site_v42/`.

```bash
cd backtest/onr
python3 -I site_v39.py /tmp/v39 && diff -rq /tmp/v39 results_mnq_dec2/results_site_v39
python3 -I site_v40.py /tmp/v40 /tmp/v40page && diff -rq /tmp/v40 results_mnq_dec2/results_site_v40
python3 -I site_v42.py results_mnq_dec2/results_site_v42 site_v42
```

## Website v41: rounds 19 and 20 on the Research tab (Dec 10 2026; `site_v41.py` → `results_mnq_dec2/results_site_v41/`, `site_v41/`)

You asked for the website to show rounds 19 and 20. The Research tab now opens with them:
- **Skipping the day trades on Fed decision days (Dec 9): no.** Why it was tested, the trades on Fed days in both
  periods, the evaluations' pass rates and the plan, all from round 20's files.
- **A search for new trades (Dec 9): nothing passed.** The 13 families, each with:
  - its pick;
  - its t in both periods, its trades and $ at 1 MNQ;
  - its verdict.

  Then the near miss, and round 18's A09 on your MNQ file.
- The page head now says Dec 3 to Dec 9, and the five earlier tests keep their own heading.

`site_v41.py` builds the 5 new datasets (`dec9_numbers`, `r19_families`, `r20_fed_trades`, `r20_evals`, `r20_plan`) from
the committed result files. It checks each table a second way:
- round 19's picks against `all_configs.csv` and `summary.txt`;
- A09 against `screen.txt` and `oos.txt`;
- the Fed-day trades re-added one by one from `fed_trades.csv`;
- the pass rates against passed / started and `decision.txt`;
- the plan recomputed from its 205 runs.

It also checks the README's typed figures for both rounds against those values. `app.js` gains two table formats (a
percent and a number, each to 2 decimals); nothing else in it changed.

**Checks:**
- The page passed the headless-browser harness on all 51 files: 42 drawings run 417 times, every figure equal to its
  cell, no empty table, no error, no broken link, and every page within a 390-pixel phone screen.
- After publishing, the page, the script and the 5 new files were read back from the site, each identical to
  `site_v41/` and `results_site_v41/`.

```bash
cd backtest/onr
python3 -I site_v41.py results_mnq_dec2/results_site_v41 site_v41
```

## Round 20: skip the day trades on Fed decision days (Dec 9 2026; `PREREG_R20.md`, `r20_fed.py` → `results_mnq_dec2/results_r20/`)

Your Dec 9 evaluation trade took a full loss on an FOMC statement day, and you asked whether skipping Fed days would
make things better. The indicator never skipped them. Its one news rule skips the evaluation's overnight trade into
Thursday's 08:30 jobless claims and into the first-Friday jobs report.

**The rule** (`PREREG_R20.md`, commit 1b08e97, before any result): on an FOMC statement day, an evaluation takes no
09:35 drive trade, and a funded account takes no pyramid, IB or ORB trade.
- The overnight trade into the day is out at 09:30, before the 14:00 statement, and is unchanged.
- The dates come from the Fed's calendars (`fomc_dates.txt`, `fomc_dates_2017_2018.txt`).

**What was seen first:** the trade-level numbers on your MNQ file were looked at after the loss, so they cannot confirm
the rule. The decision rests on two things:
- your NQ futures years Jan 2017 - Jun 2019 (20 FOMC days), which no decision had used;
- the accounts.

**Trades on FOMC days.** The evaluation's trade is at a fresh Lucid 25K bracket; the funded legs are at 1 MNQ. p is the
share of 10,000 random draws of other-day trades that did as badly.

| | MNQ file, Dec 2019 - Nov 2026 (seen) | NQ, Jan 2017 - Jun 2019 (untouched) |
|---|---|---|
| Evaluation 09:35 drive | 32 trades, 12 won, -$5,927 (other days +$48.77 a trade), p 0.002 | 14 trades, 8 won, **+$573** (other days +$64.58 a trade), p 0.42 |
| Funded day legs (pyramid + IB + ORB) | 111 trades, 17 won, -$4,385 (other days +$22.50 a trade), p < 0.0001 | 46 trades, 7 won, -$433 (other days +$4.49 a trade), p 0.06 |
| Pyramid / IB / ORB | -$1,145 / -$2,144 / -$1,095 | -$18 / -$129 / -$286 |
| Overnight trades into FOMC days (unchanged) | evaluation 10 trades +$2,236; funded 11 trades +$1,813 | evaluation 4 trades -$690; funded 5 trades +$43 |

- **By year on the untouched data.** The drive: 2017 -$228 (4 trades), 2018 +$729 (6), Jan - Jun 2019 +$72 (4). The
  funded day legs lost in each year: -$177, -$167 and -$89.
- **Where the FOMC-day drive trades ended:**
  - MNQ file: 18 stops (11 of them in a bar from 14:00 on), 11 targets, 3 at 16:00.
  - 2017-19: 4 stops (2 from 14:00), 6 targets, 4 at 16:00.

**Evaluations.** Each was started on every session and traded alone to its pass or fail. Pass rate as built → with the
skip:

| | half A (2019-22) | half B (2022-26) | Jan 2017 - Jun 2019 |
|---|---|---|---|
| Lucid 25K (40% rule) | 41.21% → 41.99% | 43.61% → 44.00% | 40.45% → 40.22% |
| Lucid 50K (40% rule) | 35.56% → 37.01% | 39.32% → 40.20% | 37.48% → 35.85% |
| Topstep 50K Combine | 36.09% → 37.14% | 37.99% → 38.57% | 36.97% → 37.04% |

**The plan** (`plan_orb.py`'s "Lucid 50K 40% + ORB on Auto": 205 starts, 36 months, after tax):

| | 3-year median | weak tenth | broke | 52 held-out starts: median | held-out broke |
|---|---|---|---|---|---|
| As built | $266,619 | $150,040 | 1.0% | $236,214 | 1.9% |
| Fed skip | $341,549 | $175,318 | 1.0% | $230,706 | 3.8% |
| Skip in the evaluations alone | $262,427 | $154,262 | 0.5% | $215,508 | 1.9% |
| Skip in the funded accounts alone | $312,159 | $176,410 | 0.0% | $234,126 | 0.0% |

**Reported, not decided on:**
- One 50K funded account on every session: the book $162,294 → $171,533; with the ORB leg $215,482 → $227,368.
- Topstep 50K, 5 XFAs + 5 Combines from Dec 2019: $601,365 → $672,630.
- Jan 2017 - Jun 2019, 5 + 5 pools over 12 starts, net a year and worst full year:

  | | as built | with the skip |
  |---|---|---|
  | Topstep 50K | $23,802 / $11,068 | $24,740 / $8,745 |
  | Topstep 50K with the ORB leg | $45,286 / $26,353 | $43,709 / $21,539 |
  | Lucid 50K add-on | $31,547 / $26,354 | $35,444 / $29,097 |
  | Lucid 50K 40% rule | $38,601 / $30,712 | $35,015 / $24,623 |
  | Lucid 25K 40% rule | $14,752 / $10,571 | $21,313 / $19,044 |

**Decision** (`decision.txt`):
1. Fails: the drive made money on FOMC days in the untouched years.
2. Holds: no evaluation's pass rate fell on the MNQ file.
3. Fails: the held-out starts' median is lower.

**Not recommended: the indicator stays v2.7.6.**

What it means:
- The evaluation drive's FOMC-day losses on your MNQ file did not repeat in 2017-19. A Fed-day loss like Dec 9's is
  part of the trade, not a pattern to avoid.
- The funded day legs lost on FOMC days in both windows, including every year of 2017-19 (p 0.06 there). That is a
  lead for funded accounts, not a result: it was not the rule tested, and the plan's held-out starts did not improve
  with it. It needs its own pre-registered test on the sessions after Nov 20 2026.
- There are 8 Fed days a year. If you sit one out by choice, the backtest says it costs or saves little either way.

**Checks**, asserted before anything was written:
- **The FOMC lists:** 55 statement days in the MNQ file's sessions and 20 in Jan 2017 - Jun 2019, each a weekday with
  a regular session.
- **With the skip off:**
  - the evaluation trades equal `mae_test.eval_series`'s (1,411 and 489 trades);
  - the Topstep 50K Combines from every session pass 664 of 1,786;
  - the Topstep 5 + 5 run ends at $601,365.02;
  - the plan equals `results_plan_orb/runs_slip0.csv` in all 205 starts and every column;
  - the 2017-19 pools equal `results_nq1719/pools.csv` at drive 0.10, the setting that file was made with on Nov 29
    (see the note in `PREREG_R20.md`). The comparison runs at 0.05.
- **With the skip on:** the 32 and 14 FOMC-day drive trades are gone and every other session is unchanged, and the
  funded legs lose exactly their FOMC-day day legs.
- **Raw-bar recomputation:** every evaluation trade (1,411 and 489) and every FOMC-day funded day-leg trade (111 and
  46) agrees with the separately written loops.

Reproduce:
```
ONR_OD_K=0.05 python3 -I r20_fed.py mnq DIR_WITH_NQFUT_AND_SPXUSD_NPZ results_mnq_dec2/results_r20
ONR_OD_K=0.05 python3 -I r20_fed.py nq1719 NQ_2017_19_DIR results_mnq_dec2/results_r20
ONR_OD_K=0.10 python3 -I r20_fed.py nq1719 NQ_2017_19_DIR - parity
python3 -I r20_fed.py decide results_mnq_dec2/results_r20
```

## Round 19: a grid search of 10,707 settings for legs that beat or join the book (Dec 9 2026; `PREREG_R19.md`, `r19_search.py` → `results_mnq_dec2/results_r19/`)

You asked for "a huge search, grid search and everything to find potential strategies to add to ONR that beat its
current strings". 13 families were fixed in `PREREG_R19.md` before any result (committed in d89994e, renamed from
round 16 in 61eccde because another session had pushed its own rounds 16-18 to this branch, and pushed before the screen
ran). N1-N9 are new legs; N10-N13 are new versions of the book's own legs (the overnight trade, the IB, the 09:35 drive
and pyramid, the ORB leg), each grid holding the leg exactly as built. Run on your MNQ file with research7's strict fills: decisions on closed bars,
market orders at the next open, stop orders at the level or the gapped open, limits need a 1-tick trade-through, $1.00
a round turn and 1 tick on every market and stop fill. In each family the setting with the best t on Dec 2019 - Dec 2022
was picked, then judged once on Jan 2023 - Nov 20 2026.

| | family (settings) | the pick on 2019-22 | t 2019-22 | t 2023-26 | trades | $ at 1 MNQ 2023-26 | verdict |
|---|---|---|---|---|---|---|---|
| N1 | momentum / reversal map (3,620) | day's move from the 09:30 open >= 0.2 ADR at 15:00 -> with it to 15:30 | 3.93 | 1.97 | 724 | +$5,071 | fails (t < 2 only) |
| N2 | ORB with stop orders (2,250) | 60-minute range, orders until 13:00, gap's side, stop 0.3 ADR, 2R | 3.79 | 1.81 | 471 | +$8,627 | fails |
| N3 | prior levels (243) | overnight high / low failed breakout, stop 0.1 ADR | 1.78 | 0.44 | 802 | +$2,861 | fails |
| N4 | VWAP (288) | pullback to VWAP after 3 closes beyond it, from 11:00 | 2.30 | -0.38 | 752 | -$3,765 | fails |
| N5 | bar patterns (1,080) | 3-bar move >= 0.3 ADR, followed, 11:00-12:00 | 2.26 | -0.62 | 168 | -$15 | fails |
| N6 | overnight structure (264) | 18:00-03:00 range breakout to 06:00, out 09:30 | 1.60 | -1.55 | 763 | -$4,737 | fails |
| N7 | calendar and events (384) | long overnight into a month's first session | 2.94 | -1.32 | 47 | -$2,536 | fails |
| N8 | NQ against the S&P 500 futures (156) | NQ stronger by >= 0.1 ADR at 10:30 -> with it to 16:00 | 2.72 | 1.39 | 598 | +$5,953 | fails |
| N9 | afternoon range (192) | 11:30-13:30 range breakout until 15:30 | 2.49 | 0.20 | 809 | +$238 | fails |
| N10 | the overnight trade's timing (754) | exit at 03:00 instead of 09:30, no stop | 2.00 | 1.43 | 317 | +$5,282 | fails: vs as built, paired t +0.23 |
| N11 | the IB (900) | stop at the IB's middle, target 0.35 ADR | 2.97 | 1.18 | 632 | +$6,120 | fails: vs as built, paired t -2.53 |
| N12 | the drive and pyramid (384) | stop 0.25 ADR, trail 0.5 | 3.08 | 1.66 | 742 | +$12,289 | fails: vs as built, paired t -0.86 |
| N13 | the ORB leg (192) | the leg as built | 3.11 | 2.20 | 742 | +$9,238 | the leg as built is the best |

- **Nothing passed.** No new leg passed the five tests (t >= 2, 3 of 4 years positive, above 95% of 400 random-side
  copies, positive at 2 ticks, 30 trades), and no version of the book's legs beat the leg as built on 2023-26. No family
  passes Benjamini-Hochberg at 10% either. So no account test was run (the plan runs it on survivors only), and nothing
  changes in the indicator.
- **The book's own legs on the same terms (2023-26, 1 tick):** the overnight trade t 0.76, the pyramid 2.85, the IB
  2.64, the ORB leg 2.20; the three book legs together 3.62. The new picks that kept a positive t sit below the pyramid
  and the IB.
- **The near miss, late-day momentum (N1):** when the day has moved at least 0.2 ADR from the 09:30 open by 15:00, trading
  its direction 15:00-15:30 passed four of the five tests (all four years positive, above the random-side copies, +6.9
  ADR at 2 ticks) and missed the fifth by 0.03 (t 1.97). Settings next to it with a larger threshold (0.35 ADR) made more
  in 2023-26 (t up to 3.5), but choosing them now would be choosing on the test years. Round 7's last-hour momentum
  (10:00-15:00 direction traded 15:00-16:00) failed. It is a candidate for new data only: the same pick, unchanged, on
  the sessions after Nov 20 2026.
- **Many settings were strong in both periods because they are the book:** 53 of the 10,707 had t >= 2 in both, 26 of
  them versions of the pyramid, 6 of the IB and 3 of the ORB leg (and 12 late-day momentum settings). Some did better
  than the leg as built in 2023-26 (the ORB leg with a 0.10 ADR threshold: t 3.02 against 2.20), but no family's pick on
  2019-22 did, and picking the 2023-26 winner now would be choosing on the test years.
- **Overfitting measures:** the probability of backtest overfitting over all 10,707 settings is 0.069; the picks'
  deflated Sharpe ratios against their own grids are 0.00 to 0.37, except the versions of the pyramid and the ORB leg
  (0.69 and 0.80).

### Round 18's candidate, A09, on your MNQ file (`r18_screen.py`, `r18_pools.py`, `r19_a09_check.py` → `results_mnq_dec2/results_r18_on_mnq/`)

Another session's round 18 (pushed to this branch while this round was being set up) screened 252 rules under a
family-wise guard on a rebuild of NQ data, not your file, and found one: A09, an ICT "fair value gap" retrace with the
day's direction. In plain terms: on an up day (a bar closing above the RTH open), when a bar between 10:10 and 14:00
leaves a gap (its low above the high two bars earlier), wait for a later bar within 2 hours (by 15:00) to dip into the
gap and close above its bottom; buy at the next open, stop 0.02 ADR below the gap, out at 15:55. Mirrored on down days;
at most one trade a day. Round 18's code was rerun unchanged on your files:

- **The screen:** again the only rule of 252 past the guard, t 3.45 against a critical 3.11 (on the rebuild 3.75 against
  3.09); 1,718 trades, winning 22% of the time; $10.68 a day per contract in Dec 2019 - Nov 2022 and $13.37 from Dec
  2022, at 1 tick (rebuild $13.40 / $13.50).
- **Round 18's account test** (the book in the funded accounts, plus A09): passes in Lucid 50K (+$16,077 / +$12,179 a
  year in the two halves against noise bands of $12,030 / $1,987, also at 1 tick), Topstep 50K (+$26,017 / +$29,760,
  bands $6,661 / $6,295) and Topstep 150K (+$112,239 / +$50,269, bands $26,207 / $28,305); fails Lucid 25K (half B at 1
  tick: -$1,197). On the rebuild it passed Lucid 25K, Topstep 50K and 150K, and failed Lucid 50K. As an evaluation
  trade it fails everywhere, on both data sets.
- **Checked:** `r19_a09_check.py` writes A09 out again from its description with a separately written trade manager
  and equals all 1,718 of round 18's trades on your file (slot, side, entry, stop, exit, $).
- **What it does not settle:** A09 was picked from 252 rules on these same years (the guard allows for those 252, not
  for the more than 12,000 settings all the rounds have tried between them); its one untouched year (Nov 2018 - Nov
  2019, on the rebuild) made a fifth as much (t 0.74); the account test uses the same years. With a daily $ that varies
  by about $147, confirming $12 a day at t 2 takes about 580 new sessions (over 2 years): a few months of paper trading
  can catch a large failure, not prove the edge. Round 18's advice stands: keep v2.7.6, paper-trade A09 as a funded
  add-on before adding it.

### Checks (all passed before any result)

- The as-built settings of N10, N11, N12 and N13 equal research7's strict overnight, IB and pyramid legs and round 7's F1
  on every session (591, 1,127, 1,314 and 1,314 trades).
- Hand-made bars through the fill rules; research7's trade manager equals a separately written plain-Python one on
  3,000 random price paths.
- Look-ahead: the data cut at 7 moments inside sessions, every setting rerun, every entry before a cut identical in
  both directions (28,346 entries). The first run caught three calendar flags (the day before an FOMC day, a month's
  turn and last session) that read the next session in the data; they now come from the full calendar, which is
  published in advance (dated note in the plan, before any result).
- Each family's pick recomputed by separately written plain-Python rules (signals and fills) on every session: equal.

### Reproduce (under a minute for the screen; about 2 minutes with the self-test; round 18's screen about a minute)

```bash
cd backtest/onr
ONR_OD_K=0.05 python3 -I r19_search.py selftest DIR_WITH_NQFUT_V_AND_SPXUSD_NPZ
ONR_OD_K=0.05 python3 -I r19_search.py screen DIR_WITH_NQFUT_V_AND_SPXUSD_NPZ results_mnq_dec2/results_r19
ONR_OD_K=0.05 python3 -I r18_screen.py DIR_WITH_NQFUT_V_AND_SPXUSD_NPZ OUT 4            # round 18, unchanged
ONR_OD_K=0.05 python3 -I r18_pools.py DIR_WITH_NQFUT_V_AND_SPXUSD_NPZ OUT/pools A09
ONR_OD_K=0.05 python3 -I r19_a09_check.py DIR_WITH_NQFUT_V_AND_SPXUSD_NPZ OUT/trades_1.csv.gz
```

## Round 18: about 250 mechanisms under a family-wise guard (Dec 8-9 2026; `PREREG_R18.md`, `r18_core.py`, `r18_mech.py`, `r18_screen.py`, `r18_check.py`, `r18_oos.py`, `r18_pools.py`, `r18_ladder.py` → `results_fresh_r18/`)

Pre-registered and pushed (bc7b96d) before any screen: 252 rules in 15 families (literature and own ideas), each rated 0-2
for prior plausibility before results; screen on NQ Dec 2019 - Nov 2026 (1726 sessions; halves A to Nov 2022, B after),
Romano-Wolf step-down (stationary bootstrap, FWER 10%) plus BH, deflated Sharpe and a 200-copy random-side placebo;
tier 1 = guard + both halves + 100 trades, tier 2 (the user's type II ask) = rated 2 + both halves + 40 trades;
candidates then run on the untouched year Nov 2018 - Nov 2019 (sign check), then round 16's pool adopt rule.

* Screen at 1 tick: 71 of 252 positive in both halves, 11 nominal t>2, **1 passes the guard: A09** (ICT fair value gap
  retrace with the day's direction, 10:00-14:00; rated 0), 1720 trades, $13.40/$13.50 a day per contract A/B, t 3.75,
  placebo p95 $5.38. Tier 2: D09-D13 (trend/TSMOM filters; their placebos sit at the placebo mean, i.e. long bias), X04,
  C20, Q15. Most other high-t rules are "follow the day's direction" variants.
* Checks: look-ahead 0 mismatches in 72,324 rule-session comparisons at 7 cuts (after fixing a Q05 leak, not a
  candidate); fills 0 mismatches in 577,787 trades rebuilt from engine bars; guard step-1 t equals separate max-t (3.092);
  pool cash rebuilt for all 112 pool means within $1.
* Out-of-sample year (238 sessions, 1 tick): A09 +$2.51/day (t 0.74) and Q15 +$2.74 (t 0.51) pass the sign check;
  D09-D13 and C20 lose; X04 has 10 trades. Always-long RTH that year: -$0.27/day. A09 keeps the sign but at a fifth of
  its in-sample size. This year is untouched by these rules but not virgin (Dec 3 vol hunts and round 10 read parts).
* Pools: funded +A09 (and both +A09) ADOPT in L25f, T50n, T150n; not L50f. Eval +A09 fails everywhere; all Q15 variants
  fail.
* Plan (friend_ladder8, funded +A09 in L25f/T50n/T150n vs round 16's book run): 36-month median +$13.7k (his order,
  $348.5k) and +$15.6k (Tradeify year 2, $452.5k); p10 +$52k/+$54k; per start, 31% worse, worst start -$234k (-$425k with
  Tradeify), and the Tradeify worst starts get worse ($7k vs $50k). In-sample on the plan.
* Verdict: A09 is the first rule in 18 rounds to pass a family-wise guard and the pool rule, but it has no prior
  rationale and a weak out-of-sample year. Keep v2.7.6 live; paper-trade A09 as a funded add-on before adding it.

## Round 17: new sleeve components (Dec 8 2026; `PREREG_R17.md`, `r17_sleeves.py`, `r17_check.py`, `r17_ladder.py` → `results_fresh_r17/`)

Run on `prep_fresh.py`'s rebuild, as round 16; rerun unchanged on your MNQ and S&P files when they are here. Nothing is
blind, and this is the second search of sleeve sets on the same years: the placebo band does not correct for that.

```
ONR_OD_K=0.05 python3 -I r17_sleeves.py FUT_DATA_DIR results_fresh_r17     # 4 processes, about 10 minutes
ONR_OD_K=0.05 python3 -I r17_check.py   FUT_DATA_DIR results_fresh_r17
ONR_OD_K=0.05 python3 -I r17_ladder.py  FUT_DATA_DIR results_fresh_r17/ladder T50n book on+pyr+ib+F1+F3+MID
ONR_OD_K=0.05 python3 -I r17_ladder.py  FUT_DATA_DIR results_fresh_r17/ladder T50n on+F9s+B1+F3+SMT+MID+x2 on+pyr+ib+F1+F3+MID
```

Checks, all passed: round 17's accounts on the book's sets give the published classes' pools in every account type,
and on every round 16 evaluation set (12 starts each) and 15 round 16 funded sets give round 16's accounts exactly;
1,518 SMT, 1,550 PDL and 1,183 MID trades rebuilt from the engine's bars (ES read straight from `SPXUSD.npz`, prior
levels from `engine.rth_sessions`) agree to $0.01 at 0 and 1 tick; every evaluation's outcome agrees with the firm's
rules applied to its daily $; all 64 pool means agree with round 16's separate cash code within $1.

Per contract, 0 tick (half A 2019-12 - 2022-11 / half B 2022-12 - 2026-11), correlation with the book's daily $:

| | trades A / B | win % A / B | $ a trade A / B | correlation A / B |
|---|---|---|---|---|
| SMT | 649 / 823 | 24.8 / 23.9 | +0.99 / -6.29 | -0.17 / -0.04 |
| PDL | 649 / 865 | 37.0 / 34.7 | +9.40 / +8.00 | +0.24 / +0.33 |
| MID | 517 / 666 | 47.2 / 42.6 | +8.49 / -7.67 | -0.00 / +0.04 |

Picks on half A and the pools (change in net a year vs the book, noise band; `summary.txt`, `stage_p.csv`):

- Evaluation picks (on+F9s+B1+SMT, on+F9s+B1+F3+SMT+MID, on+F9s+B1+F3+SMT+MID+x2, on+F9s+F3+SMT+x2) pass more often per
  session in half A; in half B their pass rate is below the book's in every type (passes per session too, except
  Topstep 50K's 6.8 vs 6.6 per 100); none passes the pools.
- Funded pick on+pyr+ib+F1+F3+MID (Lucid 50K, Topstep 50K and 150K; Lucid 25K on+ib+F1+F3+F9s+MID):
  Topstep 50K **adopted** (A +$23,671 vs band $9,026, B +$15,049 vs $6,801, 1 tick +$22,007 / +$21,905, worst 12 months
  +$30,456 / -$7,615 within the band); with the evaluation pick too, A +$26,747, B +$17,047, also adopted. Topstep 150K
  fails on half B's worst 12 months (-$52,399 vs band $12,524); Lucid 25K and 50K fail half B.
- Looked at after the rule, Topstep 50K pools (net a year A / B): book $107,291 / $76,764; +F1+F3 $122,344 / $98,646;
  +F1+F3+MID $130,963 / $91,814; +MID $103,388 / $84,644. MID helps one half and hurts the other each time.
- The plan (friend_ladder8, 205 starts, 36-month median after tax; book from round 16): his order $334,856 → $332,734
  (funded pick) / $334,989 (both picks); Tradeify year 2 $436,890 → $426,669 / $435,436; 10th percentiles within
  about $6,300 either way.

Verdict: the rule's pass rests on F1 and F3, not on anything new, and does not reach the plan. Keep v2.7.6.

## Round 16: sleeves for the evaluation and the funded accounts (Dec 8 2026; `PREREG_R16.md`, `r16_sleeves.py`, `r16_check.py`, `r16_ladder.py` → `results_fresh_r16/`)

Run on `prep_fresh.py`'s rebuild of the NQ and ES 1-minute exports (your MNQ 5-minute file and the S&P input are not in
this container); everything is rerun unchanged on your file when it is. Nothing is blind: every session has been looked
at in rounds 1-15, F1 and F3 were picked on 2019-22 in round 7, and B1 (your sigma break) was found on all of 2019-26.

```
ONR_OD_K=0.05 python3 -I r16_sleeves.py FUT_DATA_DIR results_fresh_r16     # 4 processes, a few minutes
ONR_OD_K=0.05 python3 -I r16_check.py   FUT_DATA_DIR results_fresh_r16
ONR_OD_K=0.05 python3 -I r16_ladder.py  FUT_DATA_DIR results_fresh_r16/ladder T150n on+pyr+ib+F1+F3+B1
```

Checks, all passed before anything was written: the book-only sleeve accounts give the published classes' events
exactly in the four account types (pools in both halves, 40 single evaluations), and the on + od + F9s evaluation gives
round 7's eval+F9 exactly; every one of the stage E evaluations' outcomes recomputed from its daily $ by separately
written firm rules; F9s (355 Mondays) and B1 (1,295 trades) rebuilt from the engine's own bars at 0 and 1 tick, equal to
$0.01; all 64 pool means (768 pools) rebuilt from their events with separate cash code, within $1.

**Picks (half A, Dec 20 2019 - Nov 30 2022):**

| Type | Evaluation pick | Funded pick |
|---|---|---|
| Lucid 25K | on + od + F9s + F3 | on + ib + F1 + F3 + F9s |
| Lucid 50K | on + od + F9s + F3 | on + ib + F1 + F3 + F9s |
| Topstep 50K | od + F9s + B1 | on + ib + F1 + F3 + F9s |
| Topstep 150K | od + F9s + B1 | on + pyr + ib + F1 + F3 + B1 |

**The decision (pools, 5 funded + 5 evaluations, mean of 12 starts, net a year vs the book; band = the placebos'):**

| Type | Variant | Half A (band) | Half B (band) | 1 tick A / B | Worst 12 months A / B | |
|---|---|---|---|---|---|---|
| Lucid 25K | funded pick | +10,046 (2,962) | +1,259 (3,286) | +14,675 / -6,197 | +10,061 / -4,751 | no |
| Lucid 50K | funded pick | +4,477 (5,742) | -1,933 (17,052) | -539 / +2,864 | +4,525 / -8,359 | no |
| Topstep 50K | funded pick | +25,245 (9,026) | -6,116 (6,801) | +19,646 / +9,659 | +49,056 / -8,189 | no |
| Topstep 150K | evaluation pick | -36,964 (28,249) | -24,950 (12,524) | -42,111 / +1,215 | +29,581 / -14,060 | no |
| Topstep 150K | **funded pick** | **+101,728** (28,249) | **+95,139** (12,524) | +116,223 / +105,864 | +64,562 / +11,304 | **adopt** |
| Topstep 150K | both picks | +102,554 (28,249) | +83,211 (12,524) | +115,416 / +96,506 | +73,104 / -4,347 | adopt |

Every other evaluation pick and both-picks variant fails (`summary.txt`, `stage_p.csv`). The Topstep 150K book makes
$195,485 / $168,929 a year in the two halves on the rebuild; with the funded pick $297,213 / $264,069, with fewer
evaluations bought (54 vs 321 in A, 123 vs 423 in B: the funded accounts last longer) and a lowest cash point $1,000 higher
in A and $1,800 lower in B.

**Your plan, descriptive** (`r16_ladder.py`: friend_ladder8's "his order", 205 starts, 36 months, after 30% tax; the
rebuild makes more than your MNQ file, so compare the two columns, not with earlier figures):

| Scenario | Book: median / 10th pct | Topstep 150K funded pick: median / 10th pct |
|---|---|---|
| his order | $334,856 / $194,330 | $355,868 / $167,938 |
| his order, Tradeify year 2 | $436,890 / $164,450 | $422,923 / $142,604 |

**Verdict:** no change to the indicator. The one pass is Topstep 150K's funded accounts only, on the rebuild, and in
the plan it is a coin flip on the median and worse for the worst starts. If it holds on your MNQ file, the next step
would be paper-trading the three extra legs on new sessions before any Topstep 150K account trades them.

## Round 15: four ideas from the Dec 8 research (Dec 8 2026; `PREREG_R15.md`, `r15_tests.py` → `results_mnq_dec2/results_r15/`)

You asked for realistic recommendations after heavy research, and for every strategy the research turned up to be
backtested with realistic results. The published strategies it found (the opening range breakout, intraday momentum,
the overnight drift, gap fades, VWAP, mean reversion, calendar days and 402 indicator mixes) were already run on this
file in round 7: 13 families, 1,556 configurations, picked on 2019–22 and judged once on 2023–26 with $1.00 a round
turn and 1 tick on every fill. Only the 5-minute opening range breakout helped inside the accounts, and it is the
indicator's ORB leg. Four ideas were new. They were written into `PREREG_R15.md` and committed before any result, then
run on the MNQ file (Dec 20 2019 – Nov 20 2026, drive 0.05, $1.00 a round turn) at 0 and 1 tick of slippage on every
fill. Halves: A before Dec 1 2022, B from Dec 1 2022.

### 1. Topstep's daily loss limit at checkout, with its doubled payout caps: yes at 150K, no at 50K

*(Dec 22 2026: now yes at 50K too. Since Dec 16 only 5 Combines a month can be bought without the limit, 20 with it. See
*Topstep's new rules*.)*

Since Jun 2 2026 (sold as limited-time; whether it still runs is not known here), a Combine bought with Topstep's
optional daily loss limit ($1,000 at 50K, $3,000 at 150K) earns an XFA whose payout cap is doubled (Standard path:
$2,000 → $4,000 at 50K, $5,000 → $10,000 at 150K). Tested on `topstep_sim.py`'s pool (5 XFAs + 5 Combines, Standard
payouts, No Activation Fee path, 12 start dates per window), with the Combine's stop and the XFA's day budget kept
inside the limit (`topstep_dll.csv`):

| net a year (worst 12 months) | last 5 years, 0 tick | last 5 years, 1 tick | since Dec 2019, 0 tick | since Dec 2019, 1 tick |
|---|---|---|---|---|
| 50K as published | $69,077 ($13,491) | $62,411 ($8,234) | $86,920 ($13,301) | $82,760 ($7,474) |
| 50K with the limit | $69,175 ($15,504) | $64,012 ($6,402) | $74,069 ($15,504) | $69,049 ($6,402) |
| 150K as published | $177,869 ($3,633) | $158,243 ($14,726) | $182,895 ($3,633) | $159,636 ($14,726) |
| 150K with the limit | $194,716 ($28,643) | $168,561 ($41,614) | $194,368 ($28,643) | $166,298 ($41,614) |

- **50K: not worth taking.** The $1,000 limit is below the plan's $1,200 of day risk, so the XFAs take fewer legs
  (the overnight trade and the pyramid no longer fit in one day). The doubled cap hardly matters there: accounts are
  paid as soon as they qualify, before half the balance reaches $2,000 (payouts at the cap 47% → 4%, average payout
  $1,635 → $1,759 over the last 5 years). The Combine passes more often with its smaller stop (40.4% → 45.6%), but
  since Dec 2019 the plan makes about $13,000 a year less, and the worst 12 months are lower at 1 tick.
- **150K: worth taking where Topstep offers it.** The plan's day risk at 150K ($2,700) is already inside $3,000, so
  the trades are the same and only the cap changes. Half the balance often passes $5,000 at that size (33–42% of
  payouts were at the cap): with $10,000 more money leaves the accounts before a bad stretch can take it. Net a year
  +$6,662 to +$16,847 and the worst 12 months higher in all four columns. Not everything is better: over the last 5
  years at 1 tick the worst calendar year is lower ($100,983 → $88,198; at 0 tick higher, $88,063 → $128,985) and the
  deepest drop a little deeper ($22,133 → $24,652).
- Only new Combines with the limit chosen at checkout get the doubled cap (third-party pages; check Topstep's payout
  policy page when you buy). The indicator's payout line quotes the normal caps: at the 150K step it would need a
  setting for the doubled one.

### 2. Lucid's daily loss limit: not "free" by the count written before the test, but only by a few dollars

Lucid's Flex daily loss limit ($600 at 25K, $1,200 at 50K; third-party pages call it soft: trading stops for the
session, the account stays open) is the plan's own day budget, so the planned trades are the same. Counted: traded
account-days that lost more than the limit anyway, for evaluations and funded accounts started on every session,
each traded alone (`dll_days.csv`; per 1,000 traded account-days):

| | traded account-days (0 tick) | past the limit, 0 tick | past the limit, 1 tick | by more than $10 (0 / 1 tick) |
|---|---|---|---|---|
| 25K evaluations | 9,740 | 4 (0.41) | 1,655 (170) | 4 / 4 |
| 25K funded | 38,836 | 31 (0.80) | 30 (0.82) | 10 / 8 |
| 50K evaluations | 9,393 | 4 (0.43) | 1,912 (204) | 4 / 17 |
| 50K funded | 36,652 | 65 (1.77) | 63 (1.81) | 14 / 15 |

- **By the pre-registered rule (fewer than 1 in 1,000 account-days at 0 and 1 tick) it is not a free choice** at
  either size: the evaluations fail at 1 tick, and the 50K funded accounts at both.
- **Why, and what it costs.** The evaluation's stop is set so that a stop-out loses exactly the limit, commission
  included. Filled 1 tick worse, it ends $0.50 a contract past it ($10 at most at 25K, $20 at 50K). A soft limit
  closes the position when the loss reaches the limit, which for these trades is the moment the stop is hit, give or
  take that tick, and the evaluation trades once a session, so nothing later is locked out. The funded overshoots of
  a few dollars are the commission and, at 1 tick, the slippage (the day budget counts the stops, not those). Every
  overshoot of more than $50 (at 0 tick, every one of more than $10) came from two sessions, the limit-down nights of
  Mar 9 and Mar 16 2020, when the price gapped through the stops: no limit could have stopped those. Round 9's intraday
  check (25K funded, every session, every bar) found the limit reached on 2 of 1,694 sessions; flattening at the limit
  would have added $54.71 in all.
- So keeping the limit on (your Lucid 25K accounts have it: it is the cheaper option and allows on-demand payouts)
  cost a few dollars over 7 years in these tests, not trades. Only end-of-day losses were counted at 50K: a day whose
  open loss touched $1,200 a few dollars before the last stop and then recovered was not looked for there. The same
  holds at Topstep 50K with its $1,000 limit (test 1's settings): 2 Combine days past it at 0 tick (Mar 16 2020) and
  23 XFA account-days (all Mar 9 2020).

### 3. The overnight trade longs only: no for funded accounts and 25K evaluations; 50K evaluations wait for new data

Round 14 found the overnight evaluation trade's longs won 68% / 57% of the time and its shorts 47% / 42%. Here the
254 short signals of the 591 were skipped (the 09:35 drive may then trade in an evaluation, as on any night without
an overnight trade). Control: 100 placebos that each skip 254 overnight signals chosen at random (on average 109 of
them shorts). In brackets: how many of the 100 placebos long only beat.

Evaluations started on every session (round 12's measures; `longs_evals.csv`):

| | half A, 0 tick | half B, 0 tick | half A, 1 tick | half B, 1 tick |
|---|---|---|---|---|
| 25K passes per 100 sessions | 5.99 → 6.37 (98) | 6.31 → 6.59 (53) | 5.89 → 6.20 (97) | 6.23 → 6.51 (49) |
| 25K pass rate | 41.2% → 40.8% (92) | 43.6% → 45.8% (71) | 40.7% → 40.2% (90) | 43.0% → 45.3% (72) |
| 50K passes per 100 sessions | 5.09 → 5.87 (100) | 6.07 → 6.38 (99) | 4.96 → 5.84 (100) | 5.96 → 6.31 (100) |
| 50K pass rate | 35.6% → 37.8% (99) | 39.3% → 40.4% (96) | 34.6% → 37.7% (99) | 38.4% → 39.9% (98) |

Pools, net a year, the funded accounts' overnight trade long only (`longs_pools.csv`):

| | last 5 years, 0 tick | last 5 years, 1 tick | since Dec 2019, 0 tick | since Dec 2019, 1 tick |
|---|---|---|---|---|
| Lucid 50K (40%, closed after the 4th payout) | $60,600 → $52,293 (19) | $50,486 → $42,884 (1) | $62,566 → $58,284 (43) | $53,043 → $49,955 (5) |
| Topstep 50K (Standard, No Activation Fee) | $69,077 → $63,472 (13) | $62,411 → $66,845 (44) | $86,920 → $88,509 (53) | $82,760 → $83,744 (66) |

- **Funded accounts: no.** Less money at Lucid in all four columns, and at both firms no better than skipping 254
  random overnight trades (placebo averages $57,302 / $53,337 / $59,173 / $55,007 at Lucid, $73,410 / $68,221 /
  $88,390 / $81,262 at Topstep).
- **25K evaluations: no.** Faster in both halves, but the pass rate fell in 2019–22, and in 2022–26 random skips did
  as well.
- **50K evaluations: passed the rule** (both measures, both halves, 0 and 1 tick, above 96–100 of the 100
  placebos). But the long/short difference was found in this same data (round 14), so this is in-sample, and as
  pre-registered nothing enters the indicator on it. The check, fixed now: once a year of sessions after Nov 20 2026
  exists (about Dec 2027), rerun the 50K evaluation sweep on the new sessions alone; long only goes into 50K
  evaluations only if it beats as built on both measures there. A year can catch a large failure, not prove the gain.
- Shown, not judged (no placebos): long only in the evaluations and the funded accounts together made $53,801 /
  $47,719 / $59,545 / $54,180 at Lucid (less than as built in three columns) and $69,430 / $72,657 / $92,664 /
  $87,608 at Topstep (more in all four): the Combines pass more often, as the 50K evaluations above do.

### 4. Starting an evaluation only after a weak 5 sessions: no

Round 14's weak finding: a 25K evaluation started after the evaluation trade's last 5 sessions totalled −$206 or less
passed 47% / 51% of the time. Here one Lucid 25K slot (40%) was started at each of the first 60 sessions of each half,
either buying the next evaluation as soon as the slot frees, or only on a session whose last 5 total −$206 or less
(about a third of sessions: 256 of 762 in half A, 321 of 1,027 in half B), with the waiting counted as time used
(`timing.csv`):

| | half A, 0 tick | half B, 0 tick | half A, 1 tick | half B, 1 tick |
|---|---|---|---|---|
| passes per 100 sessions | 6.23 → 3.84 | 6.74 → 4.33 | 6.23 → 3.99 | 6.74 → 4.51 |
| evaluations per pass | 2.41 → 2.37 | 2.20 → 1.95 | 2.44 → 2.35 | 2.22 → 1.91 |

Waiting buys 2–14% fewer evaluations per pass but passes 33–39% less often per session, and no start did better
waiting (the 60 starts share most of their evaluations, so that is not 60 separate results, but the gap is large).
Buy the next evaluation when the slot frees.

### Checks (all passed before anything was written)

- The published pools were reproduced at every one of their start dates: Topstep 50K and 150K and the Lucid 50K plan,
  both windows, net a year, worst full year, worst 12 months, longest wait and deepest drop: 72 runs. Their means
  equal `topstep.csv` ($69,077 a year at 50K over the last 5 years) and `lucid_5y.csv` (B5-stop4, $60,600). The
  script's pool, which can give the evaluations and the funded accounts different session data, gives
  `research4.sim_pool`'s events exactly (120 runs).
- Round 12's Lucid 25K and 50K evaluation figures (started, passed, finished, sessions used, passes per 100 sessions,
  pass rate; both halves, 0 and 1 tick) were reproduced exactly.
- Long only through the engine's own switch equals long only through a session copy that hides the short signals,
  on every evaluation's daily $ and every pool event (196 sweeps and pool runs). Each placebo hides exactly 254
  signals.
- Every evaluation of every sweep (737,068) equals Lucid's rules written out separately on its daily $.
- Round 14's 1,787 Lucid 25K evaluations (result, sessions used, last-5 total) equal a fresh run, and the timing
  simulation agrees start by start (480 runs) between a loop over round 14's file and a separately written walk over
  arrays.
- Separately (`r15_check.py`), all 32 net-a-year figures in `topstep_dll.csv` and `longs_pools.csv` (as built,
  with the limit and funded long only) were recomputed from the event lists with cash code written apart from
  `topstep_sim.py`: equal within $1.

### Reproduce (about 15 minutes on 4 cores)

```bash
cd backtest/onr
ONR_OD_K=0.05 python3 -I r15_tests.py DIR_WITH_NQFUT_AND_SPXUSD_NPZ results_mnq_dec2/results_r15
ONR_OD_K=0.05 python3 -I r15_check.py DIR_WITH_NQFUT_AND_SPXUSD_NPZ results_mnq_dec2/results_r15   # the independent check
```

## Everything rerun and the website v40 (Dec 8 2026; `rerun_all.sh`, `site_v40.py` → `results_mnq_dec2/results_site_v40/`, `site_v40/`)

**The data.** `prep_mnq.py` and `research7.py prep` on your MNQ parquet and `prep_es.py` on your S&P 500 futures parquet
rebuilt `NQFUT.npz` (5 arrays), `NQFUT_V.npz` (6) and `SPXUSD.npz` (5): every array equal to the files every result
uses.

**Every result.** `rerun_all.sh` runs the Reproduce blocks of *Your original MNQ file*, *Your plan with the indicator's
defaults*, *Every month* and rounds 10 to 14 in place, five lanes side by side, then the steps that read their results:
54 steps, every one exited 0 once `topstep_charts.py` had its two folder settings (below), then the indicator's rebuild
and the website's two builders. Then `git status`:
- byte for byte the same: every result folder the indicator, the website and rounds 10 to 14 read, including round 10's
  plan runs, the plan's 3 slippage runs with their check, parity and trace, both forecasts' summaries, the reports, the
  Topstep and Lucid pools, the stress test, the monthly tables and rounds 11 to 14;
- four run files gained 8 columns (`own_12`, `made_18`, `pre_tax_18`, `gross_18`, `evals_18`, `own_18`, `own_24`,
  `own_36`): `results_forecast_k05/forecast2_runs.csv` and `results_pauses_k05/{payout,recent,robust}_runs.csv`. They were
  written before `friend_ladder8.py` began recording month 18 (Dec 2, commit `40e6a76`). Their other 81 / 72 columns
  are unchanged, row for row. The new files are committed;
- `scale_sizes.py` reuses its saved runs when the data is unchanged, and `drive_sweep.py` skips settings whose files
  exist, so both were also run into empty folders. The account sizes' 4 files came out byte for byte the same. Of the
  drive sweep's 140 committed files, 106 (every setting's book, the summaries, the noise bands and `drive_check.txt`)
  came out byte for byte the same, and its 34 `ladder_runs_neighbours.csv` gained the same 8 columns with every other
  value unchanged; they are committed too. `overnight_check.txt` is the same.

**One mistake, in this README.** The Reproduce block of *Your plan with the indicator's defaults* ran `topstep_charts.py`
without `ONR_RESULTS_DIR=$O ONR_RESULTS_SUFFIX=_k05`. Without them it reads `results_topstep/` (the Nov 20 run) instead
of `results_mnq_dec2/results_topstep_k05/`, and its own check stops it: the every-year pool's $601,365 against that
folder's $527,961. With them every check passes (the every-year pool equals `topstep_sim.py`'s $601,365) and the 13
files in its folder are the committed ones. The block is fixed, and `rerun_all.sh` has it right.

**The code.**
- ruff, pyflakes rules, on all 118 Python scripts: no undefined name, syntax error or redefinition. 25 leftovers change
  no result: 13 unused imports, 11 unused variables (an accumulator or alias no longer read) and 1 f-string with nothing
  to fill. They are left as they are, since those scripts are the record of their rounds.
- The 84 places where a helper function is defined inside a loop (ruff's B023, a possible late-binding bug) were read
  one by one: each helper is called within the same pass of its loop, so each sees its own loop's values.
- Both indicator editions parse (pynescript) with no undeclared, reassigned or doubly declared name. Read line by line:
  the session clock and its 18:10 / 09:30 / 09:35 / 10:30 / 13:00 / 16:00 events, the holiday, half-day and Good Friday
  rules, the ADR and the score (with their non-repainting requests), the eval bracket and its sizes, the funded legs'
  stops, adds, trails and day budget, the IB orders and the ORB hold-back, the payouts, the panel and the trade list:
  no error found.
- `make_v276.py`, run on the committed v2.7.5 files (commit `d55e5f4`) and the rerun results, rebuilt both editions byte
  for byte, and `site_v39.py`'s checks of every figure and alarm band they quote passed.

**Website v40.** v39 with a 7th tab, Research:
- the five tests since the plan (rounds 10 to 14), each figure from its result file;
- the evaluation trade as you trade it: the next trade after wins and losses, losing streaks, dry stretches and the
  longest one (Apr 21 2023 to Nov 21 2024);
- Lucid evaluations started on every session: the pass rate, evaluations per pass and sessions used by size, and the
  25K pass rate by how the first day and the first 3 sessions went.

`site_v40.py` builds its 7 datasets from round 10 to 14's files. It checks each derived table a second way, and checks
the README's and the hand-off's typed figures against them. Round 14's scan put 3 evaluations tied at the bottom cut
(-$206) on the other side through float noise in its unrounded totals; its bottom-third pass rate is 46.6% / 50.8%
against 46.9% / 51.1% from the file, and the page shows the scan's. The page passed the headless-browser harness on all
46 files: 42 drawings, every figure equal to its cell, no error, no empty table, no broken link, every page within a
390-pixel phone screen. After publishing, the page and the 7 new files were read back byte for byte, and all 46
datasets point at the files `site_v40/datasets.json` names.

```bash
cd backtest/onr
bash rerun_all.sh ../../data_es ../../data_live_es ../../data_es/VXN_History.csv   # about 25 minutes on 4 cores; then git status
ONR_OD_K=0.05 python3 -O scale_sizes.py ../../data_es - /tmp/scale_fresh   # compare with results_mnq_dec2/results_scale_sizes_k05
python3 -I drive_sweep.py all ../../data_es /tmp/drive_fresh --ladder && python3 -I drive_sweep.py noise /tmp/drive_fresh   # compare with results_drive_sweep
```

## Round 14: everything against everything (Dec 7 2026; `PREREG_R14.md`, `everything_scan.py` → `results_mnq_dec2/results_all_r14/`)

You asked for correlations "between ANYTHING whether its plan sizes trade length dry stretch length trade money amount
endings times literally everything". With thousands of pairs, many pass by chance and many are true by construction, so
`PREREG_R14.md` (commit 6d3d221) fixed the tables, the measures, the test and how pairs are sorted before any result.

**Setup**
- Data, halves and test: the same as round 13. Your original MNQ file and the S&P 500 futures input, 5-minute bars,
  sessions Dec 20 2019 – Nov 20 2026, drive 0.05, $1.00 a round turn, no slippage, VXN closes from Cboe (the last
  close before the session). Half A (screen) is before Dec 1 2022, half B (confirm) is Dec 1 2022 – Nov 20 2026.
- Ten tables:
  - trades: the evaluation trade overnight (443) and on the drive (968), a fresh Lucid 25K bracket every session; the
    funded overnight (591), pyramid (1,295) and IB (1,081) legs at 1 MNQ;
  - evaluations: a Lucid 25K and a Lucid 50K evaluation started on every session and traded alone (1,787 each; still
    open on Nov 20 2026 left out);
  - the evaluation trade's dry stretches (167; from a new high of its cumulative $ to the first session above it), its
    losing streaks (358), and the funded book's dry stretches (207).
- Measures (`PREREG_R14.md` has them all): for trades, before entry: session number, weekday, month, day of the month,
  entry time, ADR, VXN, side, contracts, stop and target in points, the previous trade's $, length and result, losses
  in a row, the dry stretch so far, $ below the high, the score; after: $, the size-free result, won, how it ended,
  length, exit time, MAE, MFE and giveback / ADR, the pyramid's add, the realized range and trend / ADR. For
  evaluations: passed, failed, sessions used, trades, deepest drop, best, worst and first day, the first 3 sessions,
  losing days, the best day's share. For stretches and streaks: length, trades, depth, sessions to the low and back,
  the new high's margin, $ lost, the winning streak after.
- The test: Spearman's rank correlation. Screen: two-sided permutation p < 0.05 in A (10,000 shuffles). Confirm in B:
  one-sided permutation p in the same direction, Benjamini–Hochberg at 10% across all screened pairs, and a one-sided
  circular-shift p < 0.05 (which keeps runs of neighbouring rows together, so overlapping evaluations count once).
  Major means confirmed.
- Sorting, fixed in advance: definitional (two measures of the same thing), predictive (known before → known after),
  co-occurring (two outcomes) and context (two things known before). A **finding** is a major predictive pair whose
  outcome is size-free (not $, giveback or depth in $).

**Checks** (all passed before any result was read)
- Every trade equals round 12's: the evaluation trades' exits its raw-bar loop's, the funded legs' $, MAE and MFE its
  `funded_trades`. 4,378 exit bars and endings equal a separately written walk over the raw bars.
- 3,578 evaluations equal round 12's separately written Lucid rules.
- The stretches and streaks equal a vectorised (pandas) computation; Spearman equals pandas' on 5,162 correlations;
  Benjamini–Hochberg computed two ways agrees.
- The headline numbers below were computed again from the CSVs by a separate script (numpy ranks): the same
  correlations, and the same rates by thirds within 2 points (that script cut each half at its own thirds; the scan
  cuts both at half A's).

**Results**

| | pairs | screened in A | major |
|---|---:|---:|---:|
| definitional (not tested for discovery) | 78 | | |
| predictive (before → after) | | 321 | 113 |
| co-occurring (after ~ after) | | 397 | 384 |
| context (before ~ before) | | 235 | 111 |
| all | 2,553 | 953 (about 124 by chance) | 608 |

The 113 major predictive pairs: 24 are on $ alone, which is size (as in round 13: ADR and VXN with the pyramid's, IB's
and drive's $, the evaluations' best day, the funded book's new high's margin). 89 are findings: 84 on a trade's range,
length, exit time, MAE / MFE and how it ended, 1 on won, 2 on passed / failed (one finding, both ways) and 2 on an
evaluation's sessions and trades. Thirds below are cut at half A's values. By what they say:

- **Volatility sets how a trade ends, not whether it wins.** VXN (the last close) predicts the night's range / ADR
  (+0.37 / +0.42 for the evaluation overnight; +0.37 / +0.41 funded), its MFE / ADR, fewer time exits and shorter
  trades. A high ADR predicts a smaller range / ADR next (−0.21 / −0.23 on the drive: volatility falls back to its
  mean), so wide brackets (high ADR, high stop and target in points, few contracts) end at time more often and last
  longer: the evaluation drive ends at time in 21% / 11% of trades in its narrowest-stop third and 53% / 53% in
  its widest. A long previous trade (a quiet day) predicts a smaller range next. None of these predicts won or the size-free result.
- **The side.** The overnight trades' longs come on wider nights (range / ADR 0.87–0.90 against 0.56–0.62 for
  shorts), hit the bracket more and end sooner (evaluation overnight: 650 / 685 minutes against 840 / 852). The
  evaluation overnight's longs won 68% / 57%, its shorts 47% / 42% (major on won). Mean $ per trade: longs +$145 /
  +$14, shorts −$18 / −$32, but long against $ and against the size-free result did not confirm in B (one-sided p
  0.07 and 0.10). NQ rose through both halves. The IB's longs end at time more (32% against 17–19%) and at the
  target less (20–21% against 30%).
- **The score.** A high evaluation-overnight score comes with wider nights and more targets (lowest / highest third:
  28% / 51% of targets in A, 21% / 30% in B), but score against won and the size-free result did not hold in B
  (+0.04, +0.02).
- **Smaller ones.** The IB later in the week ends at time less (Mon–Tue 29% / 35%, Fri 19% / 24%) and is shorter;
  the drive's trade length follows the previous trade's (+0.16 / +0.16); the pyramid lasts longer after losses
  (+0.14 / +0.10); funded overnight MAE / ADR rises a little through the week.
- **Evaluations.** Two findings, both 25K:
  - The last 5 sessions' evaluation-trade $ before the start predicts passing, negatively (−0.13 / −0.11). Passed in
    half A's bottom third of that $ (−$206 or less) against its top third (above +$534): A 46.6% against 32.1%, B
    50.8% against 37.1%. Cut at each half's own thirds: A 46.9% / 43.5% / 32.0% and B 52.9% / 40.7% / 37.1%
    (bottom / middle / top). The 50K: the same direction (−0.15 / −0.09, Benjamini–Hochberg yes) but the
    circular-shift p was 0.070, so it is not major there. Evaluations started on neighbouring sessions share most
    of their trades, which is why the circular-shift test matters: on it the 25K passed with p = 0.031. Weak.
  - A higher ADR at the start means more sessions and trades to finish (25K, B: 5.3 sessions on average in the
    lowest ADR third against 7.0 in the highest), with no change in the pass rate (ADR against passed did not pass
    the screen).

Nothing else known before an evaluation predicts passing: the dry stretch so far (+0.12 / +0.08) passed the screen and
Benjamini–Hochberg but not the circular shift (p 0.29); $ below the high, the previous session's $, VXN and ADR did not
pass the screen.

**Co-occurring (after ~ after), 384 major.** Mostly built in. The ones worth knowing for a running evaluation (25K):
- the first 3 sessions' $ with passing: +0.52 / +0.56. Passed: below $0 after 3 sessions 21% / 18.5%, $1–500 46.5% /
  50%, above $500 77% / 81%;
- the first day: a losing first day 23% / 27%, a winning one 53% / 57.5%;
- losing days with failing: +0.58 / +0.64; passing took longer than failing (median 7 / 6 sessions against 5 / 5).
- Dry stretches: depth and length go together (+0.90 / +0.92), and a long stretch ends with a smaller new high
  (−0.54 / −0.43). Losing streaks: length and $ lost (−0.73 / −0.77).

**Dry stretches and losing streaks: nothing predicts them.** Across the three tables, no predictive pair on a
size-free outcome passed: not the session number, month, ADR, VXN, the previous stretch's length or depth, or the
winning streak before. Of 96 predictive pairs, 6 passed the screen in A; the only 2 that held are ADR and VXN with the
funded book's new high's margin in $, which is size.

**Plan sizes (descriptive, an evaluation started on every session):**

| | passed, A | passed, B | sessions used, median (passed / failed) |
|---|---:|---:|---|
| Lucid 25K | 41.2% (762) | 43.6% (1,025) | 6 (7 / 5) and 6 (6 / 5) |
| Lucid 50K | 35.6% (762) | 39.3% (1,025) | 6 (7 / 5) and 6 (6 / 5) |

**Streaks, dry stretches and the next trade (descriptive, added Dec 7; computed from the CSVs two ways)**
- The next evaluation trade (one bracket a session, in order) won 57.1% after a win, 55.4% after a loss, 51.2% after
  2 losses in a row and 52.7% after 3 or more in 2022–26 (2019–22: 52.5%, 61.8%, 67.2%, 66.7%; the drive's version
  passed the screen but did not hold in 2022–26).
- Losing streaks (358; a loss is $0 or less): 58% one trade, 24% two, 10% three, 7% four or more. The longest: 11
  from Apr 9 2026 (13 sessions, −$3,502) and 7 from Jul 14 2023 (−$3,087). Median $600 lost; 1 in 10 lost $1,417 or
  more.
- Dry stretches (167 closed): median 3 sessions, 90% within 19; 18% lasted 10 sessions or more and 10% 20 or more.
  The longest: 412 sessions, Apr 21 2023 – Nov 21 2024 (322 trades, 53.1% won, +$1 a trade on average, $10,993 down
  at its low 70 sessions in). Lucid 25K evaluations started inside it passed 36.2% (412) against 48.6% in the rest of
  2022–26.

**What it means**
- Almost every strong correlation in the book is arithmetic: how a trade or evaluation is built and scored.
- The things that predict something real (VXN, ADR, side, score) change how a trade ends and how long it lasts, not
  whether it makes money per dollar risked.
- The one finding about passing (start after a weak week, not a strong one) is weak: overlapping evaluations, 25K
  only, and the 50K missed. A rule built on it would be a new round, written down first, with data it has not seen.
- Nothing in the indicator changes.

**Files** (`results_mnq_dec2/results_all_r14/`): `trades.csv`, `evals.csv`, `stretches.csv`, `streaks.csv` (every row
and measure) and `pairs.csv` (every pair: rows, rho and p in each half, screened, Benjamini–Hochberg, circular-shift p,
major, finding, and the thirds' means).

```bash
cd backtest/onr
FD=../../data_es   # NQFUT.npz, NQFUT_V.npz and SPXUSD.npz, as in "Your original MNQ file" -> Reproduce
ONR_OD_K=0.05 python3 -I everything_scan.py $FD $FD/VXN_History.csv results_mnq_dec2/results_all_r14   # asserts its checks first; about 1 minute
```

## Round 13: a correlation scan of the book's trades (Dec 7 2026; `PREREG_R13.md`, `corr_scan.py` → `results_mnq_dec2/results_corr_r13/`)

You asked, for the evaluation you started on Dec 1, whether anything has a major correlation with the book. A scan of
many things always finds some by chance: at p < 0.05, about 1 test in 20 passes on noise. So `PREREG_R13.md` (commit
3c92a71) fixed the list of things, the test and the bar for "major" before any result.

**Setup**
- Data: your original MNQ file and the S&P 500 futures input, 5-minute bars, sessions Dec 20 2019 – Nov 20 2026.
  Drive 0.05, $1.00 a round turn. VXN daily closes from Cboe (not committed). FOMC statement days from the Federal
  Reserve's calendar pages, written into the script.
- Halves: A (screen) is before Dec 1 2022; B (confirm) is Dec 1 2022 – Nov 20 2026.
- The trades, as built, no slippage, each trade's net $ (trades in A / B):
  - the evaluation trade, a fresh Lucid 25K bracket every session (round 12's): 443 overnight (203 / 240) and 968
    drive trades (399 / 569);
  - the funded legs at 1 MNQ: overnight 591 (266 / 325), pyramid 1,295 (552 / 743), IB 1,081 (462 / 619).
- The things, each known before the trade's entry (the full list is in `PREREG_R13.md`):
  - calendar: weekday, month, the first 3 and last 2 sessions of the month, options-expiry Friday and week, FOMC day
    and the day after, after a market holiday, before a holiday or half day, jobs-report Friday;
  - volatility: the ADR, the ADR against its 100-session mean, the prior session's range, VXN and its 5-day change,
    VXN's implied move / ADR, and for the later trades the night's range, the first 5 minutes' move and the IB range;
  - price and trend, in the trade's direction: the prior session's, 5- and 20-session returns, the close against its
    50-session average, the distance below the 250-session high, the prior close's place in its range, NQ against the
    S&P, the gap or the overnight entry against the prior close;
  - the score: its size in the trade's direction; for the overnight trades its 14 parts; for the 09:35 and IB trades
    the night's side and that morning's overnight $;
  - the book's own state: the previous trade won, losses in a row, $ below the running high, sessions since the
    previous trade;
  - volume: the prior session's and the night's against their 20-session averages;
  - the side (long or short).
- A thing was tested in a set when both halves had at least 30 trades with it (yes/no things: at least 15 in the
  smaller group). 255 pairs qualified. Too few trades: FOMC day and after a market holiday in most sets, and several
  months and calendar days for the evaluation overnight trade (`scan.csv`, column `tested`).
- The test: Spearman's rank correlation with the trade's net $.
  - Screen (A): two-sided permutation p < 0.05 (10,000 shuffles).
  - Confirm (B): one-sided permutation p in the screened direction, Benjamini–Hochberg at 10% across all screened
    pairs, and a one-sided circular-shift p < 0.05 (the trades' $ shifted against the thing in time order, which
    keeps their runs).
  - Major means confirmed.

**Verdict: 6 major correlations, all volatility, and all about the trade's size in dollars. None says when a trade
is more likely to work.**

| Set | Tested | Screened in A | Confirmed in B |
|---|---|---|---|
| Evaluation overnight | 49 | 11 | 0 |
| Evaluation drive | 50 | 8 | 1 |
| Funded overnight | 55 | 3 | 0 |
| Pyramid | 51 | 9 | 4 |
| IB | 50 | 9 | 1 |
| All | 255 | 40 (about 13 by chance) | 6 |

- By group, screened / tested: volatility 14 / 37, calendar 7 / 106, the score 6 / 39, state 6 / 20, price and trend
  4 / 40, side 2 / 5, volume 1 / 8.
- In B, 7 screened pairs passed Benjamini–Hochberg. One of them, the pyramid's distance below the 250-session high,
  then failed the circular-shift test (p 0.11).

The 6 (`scan.csv`; the last column was added after the results, see below):

| Set | Thing | Spearman, A / B | B, one-sided p | B, circular p | Size-free, A / B |
|---|---|---|---|---|---|
| Evaluation drive | ADR (points) | +0.148 / +0.179 | 0.0002 | 0.009 | −0.038 / +0.012 |
| Pyramid | ADR (points) | −0.362 / −0.346 | 0.0001 | 0.0013 | +0.034 / +0.009 |
| Pyramid | ADR against its 100-session mean | −0.232 / −0.229 | 0.0001 | 0.0013 | +0.033 / −0.013 |
| Pyramid | VXN | −0.257 / −0.228 | 0.0001 | 0.0013 | +0.000 / +0.020 |
| Pyramid | VXN's implied move / ADR | +0.308 / +0.120 | 0.0006 | 0.035 | −0.039 / +0.032 |
| IB | ADR (points) | −0.140 / −0.118 | 0.0014 | 0.008 | +0.036 / +0.087 |

0.0001 is the floor of 10,000 shuffles. 0.0013 is the circular test's floor on 743 trades.

**Why they are about size** (added after the results, deciding nothing; `posthoc.csv`)
- The funded legs' stops are in ADR. At 1 MNQ, the pyramid's first stop (0.35 ADR) is about $127 at an ADR of 180
  points and $484 at 690. So at a high ADR every trade is bigger in dollars, win or lose.
  - Most pyramid trades lose (about 70%), and about half of the IB's. Bigger dollars push most of their trades down
    the ranking, so the correlation with the ADR is negative. VXN moves with the ADR, so it shows the same.
  - On R, the result per dollar risked ($ / the first stop's $ with commission), all five are gone: the pyramid and
    the ADR +0.034 (p 0.42) and +0.009 (p 0.81); the IB and the ADR +0.036 (p 0.45) and +0.087 (p 0.028, the other
    way from the screen).
  - Per dollar risked, the pyramid's bottom ADR third averaged more than its top third: 0.35 against 0.10 R a trade in
    A, 0.34 against 0.13 in B. Neither gap is beyond chance (p 0.08 and 0.28).
- The evaluation bracket buys more contracts at a low ADR: from 1 to 11 MNQ. Its stop is $600 with commission and
  its target $500 before it, so a target nets $500 less $1 a contract: $489–$497 in the bottom ADR third, $498–$499
  in the top.
  - About 45% of the drive trades end at the target, and Spearman ranks those few dollars. Among the target exits
    alone, the correlation with the ADR is +0.94 / +0.89.
  - With the $ rounded to $25, it is gone: −0.038 (p 0.45) and +0.012 (p 0.77).
  - In dollars, the bottom ADR third made more in A (+$78.50 a trade against −$0.05) and less in B (−$7.72 against
    +$59.03). Neither gap is beyond chance (p 0.18 and 0.35). B's bottom third is only 52 trades, as the ADR has
    risen.
- The same size-free test on all 42 pairs that passed the screen or the all-sessions list below: none has p < 0.05
  in both halves with the same sign.

**Near misses** (screened in A, not confirmed in B)
- VXN with the evaluation overnight trade: +0.221 / +0.131 (B p 0.021, circular 0.063). Size-free: +0.145 / +0.101
  (B p 0.12). Only 8 of B's trades came with VXN in A's top third.
- VXN with the IB: −0.119 / −0.079 (B p 0.025, circular 0.032). It's the size again: +0.015 / +0.049 size-free.
- Long against short on the evaluation overnight trade: +0.280 / +0.097 (B p 0.068).
  - In A, longs made +$145.08 a trade (68.1% won) and shorts −$18.11 (46.7%). In B: +$13.52 (57.5%) and −$31.60
    (41.5%).
  - Skipping the overnight sells was tested as a rule twice before and rejected: round 3 (D, the evaluation) and
    round 5 (S, the funded overnight leg), both inside the noise. It didn't clear the bar here either.
- The score's size on the evaluation overnight trade: +0.204 in A, +0.029 in B (p 0.33). A bigger score didn't mean
  a better overnight trade in 2022–26.
- No weekday, month, FOMC day, options expiry, holiday, gap, trend, score part, streak, drawdown or volume measure
  held up in B.

**Over all sessions** (descriptive, deciding nothing): 13 of the 255 pairs pass Benjamini–Hochberg at 10%. They are
the 7 that passed it in B, plus the evaluation overnight trade with VXN (+0.189) and with long (+0.176), the IB with
the gap in its direction (+0.101) and with VXN's implied move / ADR (+0.095), the pyramid in March (−0.084) and the
evaluation drive in June (−0.092).

**How the legs move together** (descriptive; `legs.csv`, and size-free in `legs_posthoc.csv`, added after the
results). Spearman (p), on net $ / size-free:

| | A | B |
|---|---|---|
| Pyramid and IB, same session | +0.261 (0.0001) / +0.109 (0.062) | +0.110 (0.029) / +0.080 (0.12) |
| Funded overnight and pyramid, same session | −0.060 (0.40) / −0.049 (0.49) | −0.005 (0.94) / +0.027 (0.68) |
| Funded overnight and IB, same session | +0.032 (0.69) / +0.026 (0.74) | −0.127 (0.077) / −0.134 (0.061) |
| Evaluation overnight, each trade against the next | +0.064 (0.36) / +0.078 (0.27) | +0.044 (0.50) / +0.044 (0.50) |
| Evaluation drive, each trade against the next | −0.084 (0.089) / −0.126 (0.012) | +0.031 (0.46) / +0.024 (0.57) |
| Funded overnight, each trade against the next | −0.030 (0.62) / −0.010 (0.86) | −0.011 (0.85) / −0.017 (0.76) |
| Pyramid, each trade against the next | +0.058 (0.18) / −0.070 (0.098) | +0.130 (0.0004) / +0.054 (0.15) |
| IB, each trade against the next | −0.114 (0.014) / −0.097 (0.034) | −0.025 (0.53) / −0.015 (0.73) |

- In dollars, the pyramid and the IB win and lose on the same days more than chance would: both are bigger on
  high-ADR days. Size-free, the link is weaker (+0.11 and +0.08) and inside the noise.
- No set's result predicts its next trade in both halves. The pyramid's +0.130 in B is the ADR again (+0.054, p 0.15,
  size-free).

**Checks**
- Asserted before anything was written:
  - 1,411 evaluation trades' exits equal round 12's raw-bar loop's. 2,967 funded-leg trades equal
    `r7_accounts.precompute`'s.
  - Every price and volume quantity equals a separately written pandas pipeline over the raw bars, on every session
    (1,553–1,803 sessions each).
  - The score equals the mean of its 14 parts on all 1,034 overnight trades.
  - Spearman equals pandas' ranks and Pearson on all 765 (pair, half) correlations. Benjamini–Hochberg computed two
    ways (step-up and adjusted p) gives the same answer.
- Reported: the permutation and t-approximation p's agree on p < 0.05 for every pair (largest gap 0.013).
- A rerun gives the same `scan.csv` and `legs.csv` (seeded). Adding the post-hoc parts after the results didn't
  change either file.

**What it means for you (the Dec 1 evaluation)**
- Nothing on the list predicts whether the evaluation trade works. That covers the weekday, the month, FOMC days,
  options expiry, holidays, VXN, the trend, the score's size and its parts, a losing streak, and how far you are below
  your high.
- The only links that held are mechanical. When the ADR is high, the funded trades are bigger in dollars, and the
  evaluation bracket uses fewer contracts, so its target nets a few dollars more.
- So there's no day to skip and no condition to wait for. Take every signal the indicator gives.
- Nothing in the indicator changes.

```bash
cd backtest/onr
FD=../../data_es   # NQFUT.npz, NQFUT_V.npz and SPXUSD.npz, as in "Your original MNQ file" -> Reproduce
curl -sL -o $FD/VXN_History.csv https://cdn.cboe.com/api/global/us_indices/daily_prices/VXN_History.csv   # not committed
ONR_OD_K=0.05 python3 -I corr_scan.py $FD $FD/VXN_History.csv results_mnq_dec2/results_corr_r13   # asserts its checks first; about 35 s
```

## Round 12: MAE stops (Dec 7 2026; `PREREG_R12.md`, `mae_test.py` → `results_mnq_dec2/results_mae_r12/`)

You asked what the MAE is and whether it can limit the losses. MAE, the maximum adverse excursion (Sweeney, *Campaign
Trading*, 1996), is the furthest a trade moves against its entry before it closes. MFE is the same in its favour. The
usual use: if nearly all winners stay within some distance, a stop just past it cuts the losers short and keeps most
of the winners. `PREREG_R12.md` (commit 64e45fe) set the rule, the measures and the pass rules before any result.

**Setup**
- Data: your original MNQ file and the S&P 500 futures input, 5-minute bars, sessions Dec 20 2019 – Nov 20 2026.
  Drive 0.05, $1.00 a round turn.
- Halves: A (tuning) is before Dec 1 2022; B (held out) is Dec 1 2022 – Nov 20 2026. Every percentile comes from half A.
- MAE and MFE come from the 5-minute bars, from the entry to the exit bar included (for the IB's stop-order entry, its
  fill bar too), in points and in ADR. A winner made money after commission.
- The trades:
  - the evaluation trade: a fresh Lucid 25K bracket (the 18:10 overnight on its score side, else the 09:35 drive;
    stop $600 with commission, target $500);
  - the funded legs at 1 MNQ: overnight (stop 0.5 ADR, out at 09:30), pyramid (stop 0.35 ADR), IB (stop 0.25 ADR,
    target 0.5 ADR).
- The MAE stop: the smaller of the stop as built and q90 × ADR, where q90 is the 90th percentile of half A winners'
  MAE / ADR for that leg. Everything else stays as built.

MAE as built (no slippage), in ADR, half A / half B (`mae_profile.csv`):

| Leg | Winners, median | Winners, 90% within | Losers, median | Losers, 90% within |
|---|---|---|---|---|
| Evaluation overnight | 0.135 / 0.139 | 0.361 / 0.396 | 0.421 / 0.444 | 0.631 / 0.611 |
| Evaluation drive | 0.125 / 0.126 | 0.418 / 0.377 | 0.544 / 0.552 | 0.691 / 0.704 |
| Funded overnight (stop 0.5) | 0.146 / 0.143 | 0.384 / 0.401 | 0.465 / 0.468 | 0.572 / 0.564 |
| Pyramid (stop 0.35) | 0.043 / 0.061 | 0.146 / 0.160 | 0.187 / 0.196 | 0.336 / 0.337 |
| IB (stop 0.25) | 0.122 / 0.125 | 0.211 / 0.200 | 0.274 / 0.272 | 0.339 / 0.339 |

- A loser's MAE can pass its stop: the bar that hits the stop counts to its extreme.
- On the evaluation trade, 32% / 36% of the overnight losers and 70% / 68% of the drive losers hit the full stop.
- At Dec 3's ADR (690 points), the winners' median is about 90 points.

The stops, in ADR (`mae_stops.csv`):

| Leg | As built | q80 | q90 (the rule) | q95 |
|---|---|---|---|---|
| Evaluation overnight | $600 (299.5 points at 1 MNQ; 0.43 ADR on Dec 3) | 0.306 | 0.361 | 0.413 |
| Evaluation drive | the same | 0.296 | 0.418 | 0.489 |
| Funded overnight | 0.5 | 0.314 | 0.384 | 0.423 |
| Pyramid | 0.35 | 0.102 | 0.146 | 0.175 |
| IB | 0.25 | 0.187 | 0.211 | 0.227 |

**Verdict: it fails.**
- The MAE stop lowered the evaluation trade's net and the passes per 100 slot-sessions in both halves.
- It lowered every funded leg's net in both halves.
- Both hold at no slippage and at 1 tick. As pre-registered, no account test follows, and the indicator keeps its stops.

Evaluations, half A / half B, no slippage (`evals.csv`):

| Measure | As built | q90 (the rule) | q80 | q95 |
|---|---|---|---|---|
| Evaluation trade, net (a fresh 25K bracket every session) | $23,605 / $29,342 | $8,899 / $27,946 | $10,097 / $16,078 | $13,984 / $25,348 |
| Lucid 25K, passes per 100 sessions of one slot | 5.986 / 6.308 | 4.281 / 5.231 | 3.418 / 4.238 | 4.826 / 5.573 |
| … counted as round 11 did (see *Checks*) | 5.517 / 5.832 | 3.993 / 4.896 | 3.223 / 3.997 | 4.453 / 5.168 |
| Lucid 25K pass rate | 41.2% / 43.6% | 37.3% / 43.3% | 36.1% / 41.3% | 36.5% / 41.6% |
| Lucid 25K sessions to a pass (median) | 7 / 6 | 8 / 7 | 8 / 8 | 7 / 6 |
| Lucid 50K, passes per 100 sessions of one slot | 5.095 / 6.075 | 4.344 / 4.863 | 3.703 / 3.927 | 4.859 / 5.660 |

- At 1 tick, q90: the evaluation trade −$15,305 / −$1,140; 25K passes per 100 from 5.894 to 4.123 and from 6.233 to
  5.139.
- One evaluation leg at a time (q90; reported, deciding nothing):
  - overnight only: the evaluation trade −$7,027 / −$4,636; 25K passes per 100 5.184 / 5.579;
  - drive only: −$7,680 / +$3,240; 25K passes per 100 5.149 / 5.815. Its pass rate rose (41.2% → 43.4%, 43.6% →
    43.7%), but each evaluation took longer (7 → 8 and 6 → 7 sessions to a pass), so fewer passed per slot. The
    Dec 5 $300 cap on the drive stop did the same.

Funded legs at 1 MNQ, change in net $, half A / half B, no slippage (`legs.csv`):

| Leg (net as built) | q80 | q90 (the rule) | q95 |
|---|---|---|---|
| Overnight ($3,633 / $5,505) | −$3,747 / −$5,376 | −$3,077 / −$4,554 | −$1,671 / −$3,936 |
| Pyramid, 1 + 1 MNQ ($10,900 / $21,570) | −$961 / −$5,549 | −$154 / −$4,046 | +$259 / −$3,942 |
| IB ($9,114 / $12,783) | −$5,308 / −$1,383 | −$2,057 / −$331 | −$781 / −$210 |

At 1 tick the q90 changes are −$3,128 / −$4,533, −$635 / −$3,832 and −$1,878 / −$264.

**Why it loses**
- On the evaluation trade at q90, 535 trades changed:
  - 69 winners were stopped out first. They had made $22,813 and now lost $28,166: about $740 each the wrong way.
  - 466 losers were stopped sooner. −$240,244 became −$205,367: about $75 each saved.
  - Breaking even would take about 10 losers saved per winner cut. It got about 7.
- The funded overnight leg is the same: 32 winners cut ($5,728 → −$7,084) against 186 losers shortened (−$44,146 →
  −$38,965).
- A winner cut turns its gain into a loss at the new stop. A loser stopped sooner saves at most the gap between the
  two stops.
- The evaluation's stop is already near the MAE line: at Dec 3's ADR the q90 stops are 249 points overnight and 288 on
  the drive, against 299.5 as built.

**Checks** (asserted before anything was written)
- MAE, MFE and every exit computed a second way, by a separately written loop over the raw 5-minute bars, agree on:
  1,411 evaluation trades as built, 18,343 across the versions, 55,267 distinct exits inside the evaluation runs and
  23,736 funded-leg trades.
- With the stop off, 84,121 evaluation exits equal `engine.bracket_exit` and 3,578 evaluations equal the unpatched
  engine's. The funded legs equal `r7_accounts.precompute`'s on 2,967 trades.
- At every q, the 23,736 funded-leg trades equal the engine's own functions run with that stop.
- 42,936 evaluations re-derived with Lucid's rules, written out separately, agree.
- Every percentile computed a second way (sort and interpolate) agrees.
- Sessions of a slot:
  - This round counts them as the engine's `run_eval` does. An evaluation abandoned before a session (its cushion
    under 5% of the max loss) isn't traded that session, so the slot is free for the next one. Round 11 counted that
    session.
  - Counted round 11's way, the as-built figures here are 5.517 / 5.832 (25K) and 4.664 / 5.554 (50K), the same as
    round 11's. The evaluation trade's $23,605 / $29,342 match too.
  - The decision is the same under both counts.

**What it means for you**
- MAE is how far a trade goes against you before it ends.
  - Your winners usually dip about 0.13 ADR first (about 90 points now), and 90% of them stay within 0.36–0.42 ADR
    (about 250–290 points).
  - Losers go further: a median 0.42–0.55 ADR, and 7 in 10 drive losers hit the full stop.
- A stop at the winners' MAE line lost money here, in both halves. It cut too many winners that dip and come back.
- So in this backtest, closing a trade by hand when it is 250 points against you does worse than leaving the stop where
  it is.
- The stops stay as built. Nothing in the indicator changes.

```bash
cd backtest/onr
FD=../../data_es   # NQFUT.npz, NQFUT_V.npz and SPXUSD.npz, as in "Your original MNQ file" -> Reproduce
ONR_OD_K=0.05 python3 -I mae_test.py $FD results_mnq_dec2/results_mae_r12   # asserts its checks first; about 20 s
```

## Round 11: the volatility envelope (Dec 6 2026; `PREREG_R11.md`, `env_test.py` → `results_mnq_dec2/results_env_r11/`)

You proposed a framework with three parts:
- options implied volatility for the size of the move;
- a time-of-day variance profile to spread it across the session;
- a drift for direction.

Together they give an expected-move envelope for any part of the session, and a standardized displacement z: how many
envelopes price has moved. `PREREG_R11.md` (commit e9edd0e) set the tests and the pass rules before any result.

**Setup**
- Data: your original MNQ file (5-minute bars, Dec 2 2019 – Nov 20 2026) and Cboe's VXN (Nasdaq-100 30-day implied
  volatility). Each session uses the last VXN close before it opens.
- Halves: A (tuning) is before Dec 1 2022, and every constant is fitted there. B (hold-out) is Dec 1 2022 – Nov 20 2026.
- The envelope for a window, 1 sd: k × VXN / √252 × √(the window's share of a day's variance).
- The k's came out at 0.70–0.78: in half A, realized variance ran at 70–78% of what VXN implied. In half B the day
  session's envelope ran 3–11% narrow and the night's 4–10% wide.
- At Friday's VXN (30.33) and Thursday's NQ close (27,656), 1 sd is:
  - the night (18:10–09:30): ±0.93%, about ±257 points;
  - 09:30–10:00: ±0.54%, about ±149;
  - the drive trade (09:35–16:00): ±1.26%, about ±348. Your 25K evaluation's 300-point stop is about 0.9 sd of it.

The variance profile (half A; each window's share of a day's close-to-close variance; `profile.csv`):

| Window (ET) | Share |
|---|---|
| 18:00–09:30 | 38.1% |
| … of which the 18:00 bar (the move since 17:00, or since Friday) | 4.0% |
| … of which the 08:30 bar | 2.9% |
| 09:30–10:00 | 11.4% |
| 10:00–12:00 | 19.2% |
| 12:00–14:00 | 11.3% |
| 14:00–16:00 | 17.0% |
| 16:00–17:00 | 2.9% |

**Verdict:** H2 passes. H1, H3, H4 and H5 fail.
- Neither trading version beat the indicator's ADR.
- So, as pre-registered, the shuffle control and the plan were not run.
- The indicator stays as it is.

**Checks** (`env_test.py` asserts these before it writes anything)
- Window returns and realized variance were computed a second way (pandas on the raw bars, by timestamp). They agree on
  every session, 1,735 to 1,794 per window. The close-to-close variance (1,802 sessions) and the profile (both halves)
  agree too.
- No look-ahead:
  - every session's VXN close is dated before the session (by 4 days at most, over long weekends);
  - the last close is the previous session's.
- With nothing changed, the patched engine reproduces the engine: the evaluation trade on 1,789 sessions, 1,789 +
  1,789 evaluations and 3,578 funded days.
- Lucid's rules, written out again, agree on every evaluation.
- Rebuilt bar by bar from the raw bars, these all agree:
  - every evaluation trade a version changed (53 for (a), 504 for (b)), plus 200 it didn't change and 200 as built;
  - the funded overnight trade with its stop and size: 1,175 trades as built and 1,179 with (b).
- The Diebold-Mariano and White statistics, computed two ways, agree.

**H1, scale: fails** (`h1_scale.csv`)
- The test is QLIKE loss on each window's realized variance, with Diebold-Mariano (Newey-West, 10 lags).
- "VXN ahead" means VXN forecast better.

| Window | VXN vs ADR, half B | VXN vs the last 21 sessions' realized, half B | VXN vs ADR, half A |
|---|---|---|---|
| Night (18:10–09:30) | VXN ahead, p 0.013 | VXN ahead, p 0.005 | ADR ahead, p 0.82 |
| 09:30–10:00 | VXN ahead, p 0.004 | VXN ahead, p 0.0002 | VXN ahead, p 0.014 |
| Drive (09:35–16:00) | VXN ahead, p 0.20 | VXN ahead, p 0.006 | VXN ahead, p 0.49 |
| 09:30–16:00 (reported) | VXN ahead, p 0.18 | VXN ahead, p 0.008 | VXN ahead, p 0.11 |

- To pass, VXN had to be ahead with p < 0.05 in all three of the night, 09:30–10:00 and the drive window. The drive
  window missed.
- VXN beat recent realized volatility everywhere.
- Over the full day, the indicator's 14-session range was nearly as good as VXN.

**H2, profile: passes** (`h2_profile.csv`, `profile.csv`)
- RMS of z from 09:30 in half B (1 = the right width), with the profile against a flat one:
  - 10:00: 1.03 against 1.64;
  - 12:00: 1.10 against 1.28;
  - 15:30: 1.10 against 1.08.
- Average error: 0.083 with the profile, 0.220 flat.
- With the profile, 66–69% of sessions were inside ±1 envelope and 93–95% inside ±2. A normal distribution gives 68%
  and 95%.
- The night (reported): RMS 0.90–0.96 with the profile, against 0.79–0.96 flat.
- The profile refitted on half B stays within 3.3 points of half A's.

**H3, drift: fails for every candidate** (`h3_drift.csv`). This is the gain in squared standardized error. t is given
for half A, then half B:
- **A constant:** none. At night t −0.49 / +0.09; in the drive window +0.17 / −0.20.
- **The last 20 sessions' average:** worse in both halves, significantly in half B. At night t −1.93 / −3.62; in the drive
  window −3.15 / −2.67.
- **The indicator's own call:** slightly better, not significant. At night t +1.10 / +0.83; in the drive window
  +0.70 / +1.36.

**H4, context: fails for all three** (`h4_context.csv`, `h4_buckets.csv`). The model is y = a + b·z, where b > 0 means
continuation.

| z over | predicts | b, half A | b, half B |
|---|---|---|---|
| the night | 09:30–16:00 | +0.012 (p 0.80) | −0.002 (p 0.96) |
| 09:30–10:00 | 10:00–16:00 | +0.081 (p 0.051) | +0.066 (p 0.058) |
| 09:30–12:00 | 12:00–16:00 | +0.089 (p 0.024) | +0.029 (p 0.36) |

- The first half hour shows a slight continuation in both halves. It is under the bar (p < 0.01 in half A).
- What z does predict is size:
  - after |z| ≥ 2 at 10:00, the rest of the session's variance was 1.67 (half A) and 1.72 (half B) times its envelope;
  - after |z| < 1 it was 0.89;
  - the night and 12:00 show the same pattern: 1.54–1.80 against 0.85–0.96.

**H5, trading: both fail** (`h5_trading.csv`, `h5_drive_days.csv`)
- **(a) The drive trigger on the envelope.**
  - The drive is traded when the first 5-minute bar moved at least 0.28 envelopes.
  - That threshold gives the same 557 half-A drive days as 0.05 ADR.
  - It swapped 17 days for 17 others in half A. In half B it added 29 and dropped 9.
- **(b) VXN as the scale everywhere.**
  - Every rule's ADR is replaced by 0.991 × VXN / √252 × the last close (level-matched on half A).
  - Day to day it ran at 0.73–1.37 times the ADR in half A and 0.78–1.29 in half B (10th to 90th percentile).

Half A / half B, no slippage:

| Measure | As built | (a) | (b) |
|---|---|---|---|
| Evaluation trade, net (a fresh Lucid 25K bracket every session) | $23,605 / $29,342 | $20,515 / $27,989 | $21,954 / $21,876 |
| Lucid 25K, passes per 100 sessions of one slot | 5.517 / 5.832 | 5.451 / 6.217 | 5.537 / 6.066 |
| Lucid 50K, the same | 4.664 / 5.554 | 4.500 / 5.732 | 4.665 / 5.571 |
| A fresh funded 25K account's day, net | $36,133 / $43,914 | $34,859 / $43,740 | $24,027 / $33,635 |
| A fresh funded 50K account's day, net | $78,865 / $86,844 | $73,625 / $86,547 | $53,142 / $61,640 |

- **(a)** made less on the evaluation trade and in funded days in both halves. It passed more evaluations per slot in
  half B only.
- **(b)** passed slightly more evaluations per slot in both halves (at 50K in half A by only 0.001).
  - But it made $7,466 less on the evaluation trade in half B.
  - It made $10,279–$25,723 less in funded days in each half. The funded stops and sizes worked better off the ADR.
- With 1 tick of slippage, the order is the same.

**What it means for you**
- The envelope is a sound way to read the session. Where price sits against it says how big the rest of the day is
  likely to be, not which way it goes.
- It doesn't improve the trades:
  - the indicator's ADR was as good a scale for the stops and sizes, and better in funded days;
  - the 0.05 ADR drive rule was as good a trigger.
- Nothing in the indicator changes.

```bash
cd backtest/onr
FD=../../data_es   # NQFUT.npz, NQFUT_V.npz and SPXUSD.npz, as in "Your original MNQ file" -> Reproduce
curl -sL -o $FD/VXN_History.csv https://cdn.cboe.com/api/global/us_indices/daily_prices/VXN_History.csv   # not committed
ONR_OD_K=0.05 python3 -I env_test.py $FD $FD/VXN_History.csv results_mnq_dec2/results_env_r11   # asserts its checks first
```

## Round 10: moving the stop to break-even (Dec 3 2026; `PREREG_R10.md`, `be_test.py` → `results_mnq_dec2/results_be_r10/`)

You asked whether moving the stop to break-even works once a trade is in profit. `PREREG_R10.md` (commit 9aaa04f)
set the rule, the versions, the measures and the decision before any result.

**Setup**
- Data: your original MNQ file with the S&P 500 futures input, drive 0.05, $1.00 a round turn, no slippage,
  Dec 20 2019 to Nov 20 2026.
- Halves: A is Dec 20 2019 – Nov 30 2022, B is Dec 1 2022 – Nov 20 2026.

**The rule**
- R is a trade's first stop distance: overnight 0.5 ADR, IB 0.25 ADR, ORB 0.10 ADR, an evaluation's bracket stop.
- When a bar reaches the entry + t × R in the trade's favour, the stop moves to the entry.
- t is 0.5, 1, 1.5, 2 or 3, the same on every leg. A trigger at or past the target never fires.
- The pyramid already moves its stop to break-even at its add (+0.15 ADR) and keeps that in every version. "Pyramid
  without its lock" removes it.

**At the Nov 20 ADR (685 points)**
- R is about 343 points on the overnight trade, 171 on the IB and 69 on the ORB.
- 0.5R on the ORB is 34 points. That is about half the median 5-minute bar from 09:35 to 10:00 over the last 60
  sessions (70 points).

**Bar order**
- 5-minute bars don't show what came first inside a bar, so there are two versions.
- "Next bar" (main): the stop moves after the trigger bar closes.
- "Same bar" (check): the trade is also out at the entry in the trigger bar if that bar traded back to it.
- A stop really moved at the trigger fills one way or the other, trade by trade.

**Verdict: no.** No trigger passes any of the three pre-registered rules in both bar versions. Keep the indicator's
stops as they are, and keep the pyramid's break-even at its add.

**Checks** (`be_test.py` asserts these before it writes anything)
- With the move off, the legs equal the published ones on every session: overnight 3,578 (both sides), IB 1,127, ORB
  1,314 and pyramid 1,314.
- A second implementation (a bar-by-bar loop over the raw 5-minute bars, found by their timestamps) equals the main
  one on 73,542 trades: every leg, trigger and bar version.
- With the move off:
  - the evaluation exit equals `engine.bracket_exit` on 8,066 Topstep 50K and 9,393 Lucid 50K trades;
  - the Combines started on every session pass 664 of 1,786;
  - the Topstep 5+5 run ends at $601,365.02;
  - the plan reproduces `results_plan_orb/runs_slip0.csv` in all 205 starts, every column.

**The legs at 1 MNQ a trade** (overnight + IB + ORB, 2,967 trades; `legs.csv`; by year in `legs_years.csv`)

| Version | Half A | Half B | All | All, 1 tick of slippage |
|---|---|---|---|---|
| As built | $22,615 | $29,751 | $52,366 | $49,424 |
| 0.5R, next bar | $10,919 | $11,152 | $22,071 | $18,749 |
| 0.5R, same bar | −$5,370 | −$17,110 | −$22,480 | −$26,238 |
| 1R, next bar | $18,834 | $19,332 | $38,166 | $36,137 |
| 1R, same bar | $291 | −$6,939 | −$6,648 | −$9,489 |
| 1.5R, next bar | $21,932 | $25,807 | $47,738 | $44,595 |
| 1.5R, same bar | $9,835 | $4,629 | $14,464 | $11,089 |
| 2R, next bar | $22,730 | $27,725 | $50,455 | $47,490 |
| 2R, same bar | $15,645 | $15,949 | $31,594 | $28,345 |
| 3R, next bar | $23,739 | $28,818 | $52,556 | $49,442 |
| 3R, same bar | $21,340 | $25,349 | $46,689 | $43,290 |

- **Why it loses:** at 1R (next bar) the move saved 528 losing trades (+$34,396). It also cut 206 trades that went
  on to win: they made $48,257 as built and −$340 with the move. Net: −$14,200. At every trigger, the winners cut were
  worth more than the losers saved.
- **What changes at each trigger:**
  - The overnight trade has no target and rarely goes 1.5R (0.75 ADR) its way: 4 trades change at 1.5R, none at 2R
    or 3R.
  - The IB's target is 2R, so 2R and 3R never fire there.
  - At 2R and 3R only the ORB changes.
- **The ORB in the same-bar version:** its R is 0.10 ADR, so the trigger and the entry often sit inside one 5-minute
  bar. In that version it loses money at 0.5R to 1.5R.
- **The pyramid without its lock:** $29,969 against $32,469 (half A −$1,457, half B −$1,043).

**Evaluations** (one started on every session, traded alone to its pass or fail; `evals.csv`)

The Topstep 150K Combine is a follow-up (`evals_topstep150k.csv`), included because the plan buys most of its
evaluations there. Pass rates, half A / half B:

| Version | Topstep 50K Combine | Lucid 50K (40% rule) | Topstep 150K Combine (follow-up) |
|---|---|---|---|
| As built | 36.1% / 38.0% | 35.6% / 39.3% | 27.0% / 28.2% |
| 0.5R, next bar | 41.7% / 37.4% | 41.1% / 42.2% | 32.7% / 30.0% |
| 0.5R, same bar | 27.7% / 30.3% | 30.3% / 35.0% | 20.2% / 19.5% |
| 1R, next bar | 37.0% / 36.0% | 35.0% / 38.8% | 30.7% / 30.3% |
| 1R, same bar | 36.4% / 35.8% | 34.4% / 38.7% | 28.3% / 28.9% |
| 1.5R to 3R, either bar | 35.0–36.1% / 37.8–38.2% | 34.9–35.6% / 39.2–39.3% | 27.0–27.8% / 28.2–29.1% |

**Passes per evaluation slot** (follow-up; `eval_speed.csv`)
- At 0.5R with the next-bar rule, more evaluations pass, but each one lasts longer. The move turns losing days into
  flat ones, and winning days too.
- The plan runs a fixed number of evaluations at once and buys at most one a session. So what counts is passes per
  evaluation slot, and that falls at every trigger in both bar versions.
- Each cell below gives passes per 100 sessions of one slot, then the pass rate and the sessions an evaluation lasts.

| Version | Topstep 50K | Topstep 150K | Lucid 50K (40%) | Lucid 150K (40%) |
|---|---|---|---|---|
| As built | 6.47 (37.2%, 5.7) | 5.12 (27.7%, 5.4) | 5.64 (37.7%, 6.7) | 4.51 (29.3%, 6.5) |
| 0.5R, next bar | 4.93 (39.2%, 8.0) | 3.95 (31.1%, 7.9) | 4.75 (41.7%, 8.8) | 3.54 (31.1%, 8.8) |
| 0.5R, same bar | 3.58 (29.2%, 8.2) | 2.41 (19.8%, 8.2) | 3.70 (33.0%, 8.9) | 2.43 (21.6%, 8.9) |
| 1R, next bar | 5.97 (36.5%, 6.1) | 4.96 (30.5%, 6.1) | 5.48 (37.2%, 6.8) | 4.26 (29.2%, 6.9) |
| 1R, same bar | 5.92 (36.1%, 6.1) | 4.72 (28.7%, 6.1) | 5.45 (36.9%, 6.8) | 4.22 (28.6%, 6.8) |

**Accounts** (reported, not decided on; `accounts.csv`)

Two runs: one 50K account on every session (`monthly_report.py`'s book), and Topstep 50K's 5 XFAs + 5 Combines from
Dec 20 2019. Each cell is next bar / same bar.

| Version | One 50K account, 3 legs | With the ORB leg | Topstep 5 + 5 |
|---|---|---|---|
| As built | $162,294 | $215,482 | $601,365 (400 payouts) |
| 0.5R | $127,296 / $110,701 | $150,517 / $46,412 | $367,845 / $310,454 |
| 1R | $148,981 / $141,854 | $186,041 / $71,623 | $540,720 / $550,166 |
| 1.5R | $156,535 / $155,817 | $200,962 / $113,564 | $555,466 / $556,360 |
| 2R | $162,294 / $162,294 | $210,059 / $161,052 | $594,139 / $594,044 |
| 3R | $162,294 / $162,294 | $216,235 / $203,333 | $595,631 / $595,631 |
| Pyramid without its lock | $157,612 | $210,800 | $601,997 (406 payouts) |

**The plan with the indicator's defaults** (`plan_summary.csv`)

The plan is "Lucid 50K 40% + ORB on Auto": 205 starts, 36 months each, 30% tax. The move applies to every funded leg
and every evaluation trade. Figures are 3 years after tax. The last column compares each start with the same start
as built: the number of starts that made more, and the median change.

| Version | Typical | Weak tenth | Broke | Held-out: typical, broke | Start by start: more in, median change |
|---|---|---|---|---|---|
| As built | $266,619 | $150,040 | 1.0% | $236,214, 1.9% | – |
| 0.5R, next bar | $95,990 | $9,773 | 0.5% | $13,772, 1.9% | 5 of 205, −$146,714 |
| 0.5R, same bar | $3,555 | $70 | 7.8% | $177, 15.4% | 0, −$247,266 |
| 1R, next bar | $199,602 | $52,796 | 2.4% | $62,694, 9.6% | 35, −$58,905 |
| 1R, same bar | $98,214 | $27,656 | 3.4% | $51,818, 13.5% | 0, −$170,043 |
| 1.5R, next bar | $272,330 | $100,729 | 2.4% | $179,566, 7.7% | 89, −$12,464 |
| 1.5R, same bar | $166,844 | $80,207 | 2.4% | $106,320, 7.7% | 17, −$97,932 |
| 2R, next bar | $251,069 | $140,717 | 1.0% | $214,354, 1.9% | 112, +$3,787 |
| 2R, same bar | $229,468 | $129,730 | 1.0% | $195,046, 1.9% | 23, −$41,476 |
| 3R, next bar | $279,078 | $151,947 | 1.0% | $229,741, 1.9% | 136, +$10,464 |
| 3R, same bar | $250,819 | $141,409 | 1.0% | $206,216, 1.9% | 80, −$6,076 |
| Pyramid without its lock | $205,620 | $88,543 | 2.4% | $192,280, 3.8% | 45, −$35,996 |
| *Follow-up:* evaluations only, 0.5R, next bar | $220,250 | $75,870 | 0.5% | $96,986, 1.9% | 49, −$54,734 |
| *Follow-up:* evaluations only, 0.5R, same bar | $89,435 | $4,072 | 1.5% | $27,086, 3.8% | 3, −$176,345 |
| *Follow-up:* evaluations only, 1R, next bar | $198,520 | $107,250 | 2.0% | $123,870, 5.8% | 76, −$26,047 |
| *Follow-up:* evaluations only, 1R, same bar | $183,028 | $82,647 | 2.0% | $99,356, 5.8% | 64, −$34,729 |

- **"Evaluations only"** keeps the funded legs as built and moves the stop in evaluation trades alone
  (`plan_extra_*.csv`).
- It made less too. At 0.5R (next bar) the plan bought fewer Topstep 150K Combines (a median 148 against 163). Its
  payouts before costs also fell, to a median $501,473 against $576,624.
- The slower evaluations above are the likely reason.

**Against the decision rules**
1. **Legs:** no version raises overnight + IB + ORB in both halves in both bar versions.
   - Closest: 3R next bar (+$1,124 in half A, −$934 in half B) and 2R next bar (+$115, −$2,026).
   - Every same-bar version is lower in both halves.
2. **Evaluations:** no version raises the Topstep 50K and Lucid 50K pass rates in both halves in both bar versions,
   nor either account's alone.
   - 0.5R next bar raises Lucid 50K in both halves, but Topstep 50K only in half A, and the same-bar version lowers
     both.
   - So no partial run was called for. The evaluations-only plan above is a follow-up.
3. **Plan:** no version raises the typical result in all 205 starts and in the 52 held-out starts without more broke
   starts, in both bar versions.
   - The closest is 3R next bar. It made more in 136 of 205 starts, but in only 22 of the 52 held-out starts ($229,741
     against $236,214).
   - The same-bar 3R made less ($250,819).
   - 3R changes 186 ORB trades and a few evaluation trades. So its +$12,459 in all starts and −$6,473 in held-out
     starts show how far the plan moves when a small part of its trading changes.
- **The pyramid keeps its lock:** without it, the pyramid makes less in both halves and the plan's typical 3 years
  fall to $205,620.

```bash
cd backtest/onr
FD=../../data_es   # NQFUT.npz, NQFUT_V.npz and SPXUSD.npz, as in "Your original MNQ file" -> Reproduce
ONR_OD_K=0.05 python3 -I be_test.py $FD results_mnq_dec2/results_be_r10              # asserts its checks first
ONR_OD_K=0.05 python3 -I be_test.py $FD results_mnq_dec2/results_be_r10 evals150     # the follow-ups
ONR_OD_K=0.05 python3 -I be_test.py $FD results_mnq_dec2/results_be_r10 eval_speed
ONR_OD_K=0.05 python3 -I be_test.py $FD results_mnq_dec2/results_be_r10 plan_extra
```

## Every month of the backtest (Dec 3 2026; `monthly_report.py` → `results_mnq_dec2/results_monthly_k05/`)

Every calendar month from Dec 20 2019 (the first session the indicator can trade) to Nov 20 2026, on your original MNQ
file with the S&P 500 futures input, drive 0.05 and $1.00 a round turn. It covers three things:

- One 50K account's trades, with and without the ORB leg: a fresh account each session, with its full $1,200 day
  budget and the indicator's sizes at Topstep's cap of 6 MNQ a leg.
- Topstep 50K's 5 XFAs + 5 Combines in one run from Dec 20 2019 (Standard payouts, No Activation Fee path).
- A Combine started on every session, grouped by the month it started.

`book_monthly.csv` also has Lucid's cap of 20 MNQ, which changes only Dec 2019 to Feb 2020 (Jan 2020: +$5,312
instead of +$2,347), and Lucid 25K.

**One 50K account, the book's three legs**

- Up in 57 of 84 months, +$162,294 in all.
- Best month: Sep 2026, +$10,447. Worst month: Nov 2023, −$5,827.
- Oct 2023 to Mar 2024 was six months in a row without a gain, −$19,621 in all.
- The worst 12 months, Jul 2023 to Jun 2024, lost $7,158.
- With the ORB leg: up in 60 of 84 months, +$215,482. Best month Aug 2023 (+$14,730), worst Jul 2023 (−$5,694).
- These are the trades at 50K size with a full day budget every session. A real 50K account can lose only $2,000
  before it is closed, so a month like Nov 2023 would have cost the account, not $5,827.

**Topstep 5 + 5, the book's legs**

- Up in 66 of 84 months, +$601,365 in all. This equals the "all" window, offset 0, in `results_topstep_k05/runs.json`.
- Best month: Dec 2024, +$19,800. Worst month: Mar 2021, −$2,090.
- No payout for six months, Oct 2023 to Mar 2024.
- The worst 12 months, Jul 2023 to Jun 2024, still made $13,301.
- A month's cash moves in fixed steps set by the payout rule: 5 payouts at the $2,000 cap, after Topstep's 10%, is
  $9,000, and 10 payouts is $18,000.

**Combines**

- 664 of 1,786 passed (37.2%).
- By start month this ranged from 0 of 21 (Apr 2025) to 21 of 21 (Nov 2024).

**How long XFAs live (`xfa_life.csv`)**

The model does not include Topstep's call-up to a live account (`ts_limits.py` of Dec 22 does). These runs show how much that
matters.

- With the book's legs, the longest-lived XFA ran 20.4 months, with 28 payouts and a highest balance of $15,414.
- With the ORB leg, the same 5 XFAs ran from Jan 2020 to the end of the data: 81.7 months, 79–80 payouts each, and
  balances up to $59,490.
- As a result, that run took in no cash from Oct 2023 to Sep 2024. Its 5 XFAs were waiting for a new high before
  their next payout, its 5 passed Combines were waiting for a slot, and so nothing was bought.
- In the runs started on Nov 15 2021 (the published window), XFAs with the ORB leg lived up to 28.1 months (37
  payouts, $23,259), and 6 of them reached 20 payouts or more. With the book's legs the longest was 9.7 months and 14
  payouts.
- So the Topstep + ORB figures depend on this missing rule more than the three-leg figures do: Topstep 50K at
  $97.5k a year, 150K at $208.6k, and the plan's later years, when Topstep 150K runs the ORB leg.
- The monthly business run with the ORB leg is in `topstep_monthly.csv`, but it is not quoted here.

```bash
cd backtest/onr
FD=../../data_es   # NQFUT.npz, NQFUT_V.npz and SPXUSD.npz, as in "Your original MNQ file" -> Reproduce
ONR_OD_K=0.05 python3 -I monthly_report.py $FD results_mnq_dec2/results_monthly_k05   # asserts its 6 checks first
```

## Your plan with the indicator's defaults, and indicator v2.7.6 (Dec 3 2026; `plan_orb.py` → `results_mnq_dec2/results_plan_orb/`)

The plan's published figures (`friend_ladder8.py`, *Your plan on your file* below) trade the book's three legs, with
the add-on at Lucid 50K. The indicator's defaults differ in three ways:
- the ORB leg is on Auto: it runs in Topstep 50K / 150K XFAs once the PLAN box is ticked at the Topstep 150K step;
- the main edition's Lucid 50K evals use the 40% rule at $88.20 (the add-on edition's: the add-on, $98.20);
- v2.7.5's panel line "Next Topstep Combine" said 50K, not 150K, at that step while NQ's 14-day range was below 151
  points (the range rule).

`plan_orb.py` runs the plan with each of these on your original files at drive 0.05: his order, 205 starts every 5
sessions from Dec 2019 to Nov 2023, 36 months each, 30% tax, no pause. It runs at 0, 0.75 and 1 tick of slippage on
every fill of every eval and funded account. It is `friend_ladder8.py` with two hooks:
- at the Topstep 150K step, Auto turns the ORB leg on for new Topstep 50K / 150K XFAs, and for the open ones from the
  next session;
- with the range rule, a new Topstep Combine at that step is 150K while NQ's 14-day range is at least 151 points, else
  50K (`plan_search.py`'s "RANGE:T150n:T50n").

**Checks:**
- At 0 ticks the published variant reproduces `results_friend_ladder8_k05/runs.csv` (his order), every column of
  every start; `plan_orb.py` checks this itself.
- At 0.75 and 1 tick the published variant gives the same rows on the plain account class (`account.FundedAccount`)
  as on `r7_accounts.Funded7` with the book's legs (`plan_orb_parity.py`).
- `plan_orb_check.py` recomputes every summary column from the runs with pandas: all match at all three slippages.
- It also checks that each variant equals its base, start by start, until the plan step where they differ: 8 pairs at
  each slippage, 205 of 205 starts each.
- `plan_orb_trace.py` traces Topstep's pool in the starts where the range rule cost the most (below).

Figures are 3 years after tax. "Broke" is a restart with less spare cash than a Lucid 25K eval: the business ran dry and
the pocket started again. "Held-out" is the 52 starts of Dec 2022 - Nov 2023. The last column compares each start with
the same start in the published plan: the number of starts that made more, and the median of the 205 differences. The
bold rows are the editions' v2.7.6 defaults.

**No slippage** (results_mnq_dec2/results_plan_orb/summary_slip0.csv)

| Variant | 3 years: typical, weak tenth | Years 1 / 2 / 3, typical | Broke / any restart | Pocket: typical, p90 | Held-out starts: typical, broke | Against the published plan, start by start: better in, median change |
|---|---|---|---|---|---|---|
| Published plan: add-on at Lucid 50K, no ORB leg | $248,259, $131,596 | $9,838 / $108,190 / $143,579 | 1.0% / 5.4% | $805, $1,408 | $219,320, 1.9% | - |
| 40% rule at Lucid 50K, no ORB leg | $264,513, $131,970 | $9,412 / $105,149 / $143,579 | 1.0% / 5.4% | $805, $1,408 | $219,032, 1.9% | 86 of 205, -$246 |
| Add-on, no ORB leg, + range rule | $249,646, $133,059 | $9,838 / $103,157 / $143,834 | 1.0% / 5.4% | $805, $1,408 | $219,320, 1.9% | 99 of 205, +$0 |
| 40% rule, no ORB leg, + range rule | $264,513, $132,856 | $9,412 / $102,824 / $143,834 | 1.0% / 5.4% | $805, $1,408 | $219,032, 1.9% | 78 of 205, -$334 |
| **Add-on + ORB on Auto (add-on edition, v2.7.6)** | $261,648, $145,723 | $9,838 / $117,907 / $147,499 | 1.0% / 5.4% | $805, $1,408 | $237,274, 1.9% | 148 of 205, +$21,261 |
| Add-on + ORB in Topstep 50K / 150K from the start | $255,773, $150,683 | $9,791 / $117,294 / $147,499 | 1.0% / 5.4% | $805, $1,408 | $229,288, 1.9% | 152 of 205, +$20,799 |
| Add-on + ORB in every Topstep XFA from the start | $258,059, $130,389 | $11,010 / $121,416 / $127,883 | 1.0% / 5.9% | $855, $1,408 | $221,261, 1.9% | 115 of 205, +$11,444 |
| Add-on + ORB in every funded account (On) | $191,491, $68,705 | $4,182 / $80,173 / $110,874 | 2.9% / 21.0% | $1,207, $1,660 | $213,754, 9.6% | 75 of 205, -$34,854 |
| **40% rule + ORB on Auto (main edition, v2.7.6)** | $266,619, $150,040 | $9,308 / $116,828 / $148,747 | 1.0% / 5.4% | $805, $1,408 | $236,214, 1.9% | 148 of 205, +$20,562 |
| 40% rule + ORB in Topstep 50K / 150K from the start | $267,648, $153,788 | $9,275 / $115,398 / $148,746 | 1.0% / 5.4% | $805, $1,408 | $228,140, 1.9% | 147 of 205, +$20,268 |
| 40% rule + ORB in every funded account (On) | $199,919, $68,392 | $4,448 / $81,811 / $111,824 | 2.9% / 20.5% | $1,207, $1,660 | $213,978, 9.6% | 75 of 205, -$30,223 |
| Add-on + ORB on Auto + range rule (v2.7.5 add-on edition) | $261,731, $145,715 | $9,838 / $111,465 / $145,340 | 1.0% / 5.4% | $805, $1,408 | $237,274, 1.9% | 139 of 205, +$18,548 |
| 40% rule + ORB on Auto + range rule (v2.7.5 main edition) | $266,619, $149,466 | $9,308 / $112,731 / $147,302 | 1.0% / 5.4% | $805, $1,408 | $236,214, 1.9% | 137 of 205, +$16,261 |

**0.75 tick of slippage on every fill** (results_mnq_dec2/results_plan_orb/summary_slip0.75.csv)

| Variant | 3 years: typical, weak tenth | Broke / any restart | Held-out starts: typical, broke | Against the published plan, start by start: better in, median change |
|---|---|---|---|---|
| Published plan: add-on at Lucid 50K, no ORB leg | $220,530, $120,625 | 3.4% / 8.8% | $190,150, 9.6% | - |
| 40% rule at Lucid 50K, no ORB leg | $218,988, $120,881 | 3.4% / 8.8% | $189,012, 9.6% | 92 of 205, -$292 |
| Add-on, no ORB leg, + range rule | $221,181, $121,669 | 3.4% / 8.8% | $190,150, 9.6% | 60 of 205, +$0 |
| 40% rule, no ORB leg, + range rule | $220,278, $121,279 | 3.4% / 8.8% | $189,012, 9.6% | 79 of 205, -$1,137 |
| **Add-on + ORB on Auto (add-on edition, v2.7.6)** | $234,165, $144,744 | 3.4% / 8.8% | $218,517, 9.6% | 164 of 205, +$30,901 |
| Add-on + ORB in Topstep 50K / 150K from the start | $233,975, $144,588 | 3.4% / 8.8% | $218,712, 9.6% | 169 of 205, +$30,647 |
| Add-on + ORB in every Topstep XFA from the start | $240,841, $144,192 | 5.4% / 11.7% | $229,524, 11.5% | 157 of 205, +$36,080 |
| Add-on + ORB in every funded account (On) | $188,089, $63,819 | 6.3% / 22.9% | $200,530, 11.5% | 108 of 205, +$11,296 |
| **40% rule + ORB on Auto (main edition, v2.7.6)** | $239,700, $153,142 | 3.4% / 8.8% | $218,957, 9.6% | 177 of 205, +$32,892 |
| 40% rule + ORB in Topstep 50K / 150K from the start | $233,515, $149,399 | 3.4% / 8.8% | $217,910, 9.6% | 174 of 205, +$29,802 |
| 40% rule + ORB in every funded account (On) | $177,392, $56,553 | 5.4% / 24.9% | $194,541, 9.6% | 99 of 205, -$3,799 |
| Add-on + ORB on Auto + range rule (v2.7.5 add-on edition) | $234,165, $144,987 | 3.4% / 8.8% | $218,517, 9.6% | 144 of 205, +$23,072 |
| 40% rule + ORB on Auto + range rule (v2.7.5 main edition) | $239,739, $153,326 | 3.4% / 8.8% | $218,957, 9.6% | 157 of 205, +$24,105 |

**1 tick of slippage on every fill** (results_mnq_dec2/results_plan_orb/summary_slip1.csv)

| Variant | 3 years: typical, weak tenth | Broke / any restart | Held-out starts: typical, broke | Against the published plan, start by start: better in, median change |
|---|---|---|---|---|
| Published plan: add-on at Lucid 50K, no ORB leg | $216,622, $100,842 | 2.0% / 8.3% | $173,570, 5.8% | - |
| 40% rule at Lucid 50K, no ORB leg | $213,753, $100,114 | 2.0% / 8.3% | $164,582, 5.8% | 80 of 205, -$224 |
| Add-on, no ORB leg, + range rule | $217,024, $100,842 | 2.0% / 8.3% | $173,570, 5.8% | 90 of 205, +$0 |
| 40% rule, no ORB leg, + range rule | $217,018, $100,114 | 2.0% / 8.3% | $164,582, 5.8% | 73 of 205, -$617 |
| **Add-on + ORB on Auto (add-on edition, v2.7.6)** | $225,580, $112,536 | 2.0% / 8.3% | $201,352, 5.8% | 161 of 205, +$33,378 |
| Add-on + ORB in Topstep 50K / 150K from the start | $226,436, $117,060 | 2.0% / 8.3% | $202,474, 5.8% | 164 of 205, +$34,730 |
| Add-on + ORB in every Topstep XFA from the start | $242,127, $120,271 | 3.4% / 10.7% | $214,849, 9.6% | 152 of 205, +$31,772 |
| Add-on + ORB in every funded account (On) | $185,438, $60,096 | 7.8% / 22.0% | $208,986, 11.5% | 117 of 205, +$12,846 |
| **40% rule + ORB on Auto (main edition, v2.7.6)** | $228,775, $114,385 | 2.0% / 8.3% | $192,072, 5.8% | 157 of 205, +$28,630 |
| 40% rule + ORB in Topstep 50K / 150K from the start | $226,362, $119,186 | 2.0% / 8.3% | $191,932, 5.8% | 158 of 205, +$31,564 |
| 40% rule + ORB in every funded account (On) | $198,071, $53,562 | 8.8% / 24.4% | $209,409, 11.5% | 119 of 205, +$12,865 |
| Add-on + ORB on Auto + range rule (v2.7.5 add-on edition) | $225,580, $113,423 | 2.0% / 8.3% | $201,352, 5.8% | 139 of 205, +$18,526 |
| 40% rule + ORB on Auto + range rule (v2.7.5 main edition) | $228,775, $114,869 | 2.0% / 8.3% | $192,072, 5.8% | 137 of 205, +$15,982 |

**The ORB leg on Auto** against the same plan without it, start by start:

| Edition | No slippage: better in, median change (mean) | 0.75 tick | 1 tick |
|---|---|---|---|
| Main (40% rule) | 150 of 205, +$19,513 (+$27,652) | 170, +$32,508 (+$49,572) | 157, +$28,906 (+$40,498) |
| Add-on | 148 of 205, +$21,261 (+$27,857) | 164, +$30,901 (+$42,792) | 161, +$33,378 (+$38,517) |

- The broke and restart shares are the same with and without it at every slippage. It starts at the plan's 150K step
  (a typical month 12.2 in the main edition and 12.3 in the add-on edition), after the fragile first year.
- On in every funded account from the start (the input's "On"), more starts went broke: 2.9% against 1.0% with no
  slippage, 5.4% (main) / 6.3% (add-on) against 3.4% at 0.75 tick, and 8.8% / 7.8% against 2.0% at 1 tick. A fifth
  to a quarter of those starts restarted (20.5% to 24.9%). Keep Auto.

**The range rule cost money, so v2.7.6 drops it.** Added to each edition's defaults, start by start:

| Edition | Slippage | Starts changed | Made more (median gain) | Made less | More than $10k less (worst) | More than $10k more | Mean change |
|---|---|---|---|---|---|---|---|
| Main | 0 | 154 | 113 (+$325) | 41 | 30 (-$166,661) | 2 | -$16,296 |
| Main | 0.75 tick | 146 | 91 (+$402) | 55 | 39 (-$218,539) | 2 | -$25,486 |
| Main | 1 tick | 144 | 88 (+$402) | 56 | 42 (-$197,057) | 3 | -$25,933 |
| Add-on | 0 | 152 | 97 (+$402) | 55 | 31 (-$166,661) | 2 | -$15,968 |
| Add-on | 0.75 tick | 147 | 96 (+$402) | 51 | 35 (-$218,540) | 2 | -$22,931 |
| Add-on | 1 tick | 147 | 88 (+$363) | 59 | 40 (-$197,057) | 3 | -$24,671 |

- Without the ORB leg it did little either way: median change $0 against the published plan.
- It could act only while NQ's 14-day range was below 151 points: 114 sessions of your file, 108 of them from Dec 2019
  to Sep 2021, none from Oct 2021 to Apr 2023, the last on May 23 2024.
- Its four worst starts (Jun 10 to Jul 22 2020) are the same in both editions. The plan reached the 150K step at
  months 12.3 to 13.6, in Jul-Aug 2021, while NQ's range was low, and the rule bought 10 50K Combines there.
- From 1.9-2.0 months after the step to the end of the run, 50K accounts held all 5 of Topstep's funded slots and
  all 5 waiting places. `plan_orb_trace.py` checks this at every session.
- Those runs bought 1 or 2 150K Combines in 3 years, against 80 to 99 without the rule. In the model a Topstep XFA
  does not close after a set number of payouts, and these 50K XFAs did not fail, so the slots never came free.

**40% rule or add-on at Lucid 50K: no real difference.** With the ORB leg on Auto, the 40% rule made more than the
add-on in 80 of 205 starts with no slippage (median change -$282), 103 at 0.75 tick (+$4) and 89 at 1 tick (-$114).
Yet the medians differ by more ($266,619 against $261,648). The 205 results bunch by start year: with the leg, the
2020 starts typically make about $460,000 and the others $194,000 to $237,000. So only 10 to 14 starts lie within
$10,000 of the median, and it moves when a few starts change. Without the leg the 40% rule made less than the add-on
in 119 of 205 starts (median change -$246), yet its median is $16,254 higher. Read the start-by-start counts. Each
edition keeps its own default.

**Month 18** (the plan's own reading, all 205 starts, after tax): the published plan $61,851, with 70.2% of starts at
$35,000 or more. With the ORB leg on Auto: $63,311 (main, 68.8%) and $61,183 (add-on, 68.8%). At 1 tick: $53,181
(65.9%), $56,074 (62.4%) and $55,923 (63.4%). The leg starts around month 12, so it changes little by month 18. These
are not the forecast's month-18 figures above: those are the 2023 starts with the forecast's edge cut, which was not
applied here.

**Not in these figures:** the funded pause (out of the plan), Tradeify (left out: more starts go broke) and the
forecast's edge cut.

### Indicator v2.7.6 (Dec 3 2026; `make_v276.py`)

No trading rule changed. In both editions:
- The panel line "Next Topstep Combine" says 150K at your plan's 150K step, whatever NQ's range. While the NQ ADR is
  below 151 it adds that a 150K XFA's legs are capped at 10 MNQ until the range rises. It no longer waits for the NQ
  ADR before showing your plan's step.
- YOUR PLAN in the header quotes the plan with the edition's defaults: the bold rows above, their 1-tick figures and
  the ORB leg's start-by-start gain. The published three-leg figures stay as the reference.
- The PLAN box's and the ORB input's tooltips say the same, and the header has a v2.7.6 note.
- The panel's title cell says v2.7.6. The first v2.7.6 commit (`311c566`) left it at v2.7.5. `make_v276.py` now
  replaces it too, and rebuilt from the v2.7.5 files it gives the committed files exactly. Both editions still parse,
  and `site_v39.py` still builds the 39 website files unchanged.
- `make_v276.py` takes every figure from the result files. It refuses any input but the committed v2.7.5 files, and
  each text it replaces must appear exactly once.
- Both editions parse with no undeclared, reassigned or doubly declared names. They differ only where they did before:
  the title, Lucid's default and their own figures.

### The website (v39, Dec 3 2026; `site_v39.py` → `results_mnq_dec2/results_site_v39/`, `site_v39/`)

v38 showed the Nov 28 figures at drive 0.10. v39 shows your original files at 0.05, with indicator v2.7.6 and the plan
above. It keeps the same six tabs.
- **Every dataset was rerun** at 0.05 on your MNQ and S&P 500 futures files, with v38's producers: the reports above,
  `export_charts.py`, `make_kpis.py`, `topstep_charts.py` and `site_v23.py`. Three of the 39 files did not change: the
  data table and Topstep's size cap and rules.
- **Three producer changes:**
  - `export_charts.py` checks the last 53 sessions against reference figures for both drive settings. At 0.05 it uses
    `mnq_real50k.py`'s output: 82 trades and +$15,049. At 0.10 the same script reproduces the old table.
  - `site_v23.py` and `topstep_charts.py` read their input folders from `ONR_RESULTS_DIR` and `ONR_RESULTS_SUFFIX`
    (here `results_mnq_dec2` and `_k05`).
  - `topstep_charts.py` checks the one-slot journey's payouts on the events' amounts. Each row shows its payout rounded
    to the cent, and at 0.05 those cents drift by a few over 50 payouts.
- **The plan tab is new.** It has:
  - the plan's steps, with when each came;
  - each edition's versions at 0, 0.75 and 1 tick;
  - the start-by-start comparisons: the ORB leg, the range rule, the 40% rule against the add-on, and the leg in every
    account;
  - the plan as published (`friend_ladder8.py`), with Tradeify from year 2 and at 38% tax.

  Four v38 tables went, all from earlier plans: the $500 / $1,000 budget table, the ORB variants and their steps, and
  the slow start.
- **`site_v39.py` builds the 39 files.**
  - It recomputes every summary figure from `plan_orb.py`'s runs.
  - It reads the figures v2.7.6 quotes, and its alarm arrays, from both Pine files. Each must equal these files' values
    as the indicator rounds them.
  - `site_v39/datasets.json` names each file's source and its upload. 33 files are byte-for-byte copies of result files,
    `live_rule` adds an id column, and 5 are built here.
- **Checks:**
  - The page was drawn in a headless browser on the same 39 files. Each of its 335 drawings matched its file.
  - The page has no empty or unfilled figure, no broken link and no script error.
  - Every tab fits a 390-pixel phone screen.
  - After publishing, the page, its script and all 39 files were read back. Each matched byte for byte.

### The stress test, like for like (`stress_pairs.py` → `results_mnq_dec2/results_stress_pairs_k05/`)

`topstep_report.py` and `report50k.py` report a stress test: 2x commission and 1 tick of slippage on every fill. Its
figure is the median of 5 start dates (0, 3, ..., 12 sessions after Nov 15 2021). The reports set it beside the
normal-cost median of all 10 of their dates. So the two figures are not from the same starts, and the website compared
them that way until v38. At Topstep that read $67,714 normal against $67,820 stressed. `stress_pairs.py` runs both pools
on the same 5 dates. It checks that its stressed runs equal the reports' figures.

| 5 funded + 5 evals, last 5 years | Normal costs, a year | Stressed | Change | Worst 12 months: normal, stressed |
|---|---|---|---|---|
| Topstep 50K, Standard payouts, No Activation Fee path | $71,537 | $67,820 | -5.2% | $13,491, $6,986 |
| Lucid 50K with the add-on, closed after the 4th payout | $60,418 | $48,325 | -20.0% | $4,266, $4,777 |

The money figures are each firm's median of the 5 starts, and the worst 12 months are the worst of the 5. Per start the
stress cost Topstep 5.2, 5.2, 5.2, 5.8 and 13.1%, and Lucid 20.2, 20.2, 20.2, 19.1 and 15.0%.

### Reproduce

```bash
cd backtest/onr
FD=../../data_es   # NQFUT.npz, SPXUSD.npz and NQFUT_V.npz, as in "Your original MNQ file" -> Reproduce below
O=results_mnq_dec2/results_plan_orb
for T in 0 0.75 1; do ONR_OD_K=0.05 python3 -I plan_orb.py $FD $O $T; done
python3 -I plan_orb_check.py $O 0 0.75 1
for T in 0.75 1; do ONR_OD_K=0.05 python3 -I plan_orb_parity.py $FD /tmp/plan_orb_parity $T $O/runs_slip$T.csv; done
ONR_OD_K=0.05 python3 -I plan_orb_trace.py $FD
# indicator v2.7.6 from the committed v2.7.5 files (commit d55e5f4); then compare with git diff
# (in a folder of its own, so that the current onr_book.pine stays as it is; rerun_all.sh does the same)
OLD=/tmp/v276 && mkdir -p $OLD/indicators $OLD/backtest && ln -sfn "$PWD" $OLD/backtest/onr
for F in onr_book onr_book_addon50; do git show d55e5f4:indicators/$F.pine > $OLD/indicators/$F.pine; done
ONR_OD_K=0.05 python3 -I make_v276.py $OLD $FD      # compare with ../../indicators/legacy/ (one comment line differs: 117 and 111 sessions instead of 114 and 108, because your original MNQ file was lost)
# website v39: the site's producers at 0.05 (after the "Your original MNQ file" -> Reproduce block below)
LD=../../data_live_es   # the last 53 sessions, with the whole MNQ file and SPXUSD.npz beside them, as below
O=results_mnq_dec2
export ONR_OD_K=0.05
ONR_MAX_PAY=4 ONR_EVAL_FEE_50K=88.20 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 python3 -O report50k.py $FD $O/results_v23_nqfut_k05 2019-12-20
ONR_MAX_PAY=4 ONR_EVAL_FEE_50K=98.20 ONR_EVAL_CONS=0.5 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 python3 -O report50k.py $FD $O/results_v23_nqfut_addon_k05 2019-12-20
for C in 0.4 0.5; do for M in 4 5; do ONR_EVAL_CONS=$C ONR_MAX_PAY=$M python3 mnq_real50k.py $LD; done; done   # export_charts.py's 0.05 references
ONR_EVAL_FEE_50K=98.20 ONR_EVAL_CONS=0.5 ONR_MAX_PAY=4 ONR_ADDON_FEE_50K=10 python3 export_charts.py $LD $O/results_v23_charts_k05 $FD $O/results_v23_nqfut_5y_addon_k05 $O/results_v23_nqfut_addon_k05
python3 make_kpis.py $O/results_v23_nqfut_5y_addon_k05 $O/results_v23_charts_k05/kpis.csv 'Nov 15 2021 - Nov 20 2026' '2022-2025' $O/results_v23_charts_k05
ONR_RESULTS_DIR=$O ONR_RESULTS_SUFFIX=_k05 python3 topstep_charts.py $LD $FD $O/results_v23_charts_k05 $O/results_topstep_report_k05 $O/results_topstep_site_k05   # (Dec 8: the two folder settings were missing here)
ONR_RESULTS_DIR=$O ONR_RESULTS_SUFFIX=_k05 ONR_MAX_PAY=4 python3 site_v23.py $FD - $LD $O/results_v23_site_k05
ONR_RESULTS_DIR=$O ONR_RESULTS_SUFFIX=_k05 ONR_MAX_PAY=4 python3 site_v23.py --fut-tables $FD $O/results_v23_site_k05 && rm -rf $O/results_v23_site_k05/_fut_tmp
ONR_MAX_PAY=4 ONR_EVAL_FEE_50K=98.20 ONR_EVAL_CONS=0.5 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 python3 -I stress_pairs.py $FD $O/results_topstep_report_k05 $O/results_v23_nqfut_5y_addon_k05 $O/results_stress_pairs_k05
unset ONR_OD_K
python3 -I site_v39.py $O/results_site_v39   # the 39 files the page serves (site_v39/datasets.json), with every check
```

## Your original MNQ file (Dec 2 2026): the Dec 1-2 results rerun on it (`results_mnq_dec2/`)

**Why this rerun.** The Dec 1-2 sections further down, from *Every opening drive setting* to *His income without his
restarts*, and the Dec 2 sections at the end of this README, were run in other sessions on `prep_fresh.py`'s rebuild
(the second-strategy tests on the full-size NQ 1-minute file it is made from). That rebuild is 5-minute bars made from
1-minute exports of the full-size NQ and ES contracts, because your original files were not in those sessions'
containers. NQ and MNQ are separate contracts with their own trades, so their 5-minute bars are not the same, and on
the rebuild the strategy made more. Your original files are in this container again: `NQFUT.npz` from your MNQ parquet
and `SPXUSD.npz` from your S&P 500 futures parquet, as `prep_mnq.py` and `prep_es.py` built them for the Nov 28
results. So every Dec 1-2 result that the indicator or your plan uses was rerun on them.

**The files are the originals.** At the old 0.10 setting they reproduce the published Nov 28 figures exactly:
- one funded 50K account over the last 5 years: 1,779 trades and $20,857 a year;
- the overnight leg by year: 2022 -$1,051, 2023 -$3,519, 2024 +$2,983, 2025 +$129, 2026 +$6,492.

Everything below uses the opening drive at 0.05 ADR (indicator v2.7.4 and later) and $1.00 commission per MNQ round
turn. **Almost every figure is lower than on the rebuild.** The exceptions: the ORB leg at Lucid (it now passes rule
5Y), Topstep 25K Consistency's worst full year ($6,007 against $5,397) and the add-on's eval pass rate (37.4% against
37.0%).

| Last 5 years, 5 funded + 5 evals, net a year | Rebuild (v2.7.4) | Your original files (v2.7.5) |
|---|---|---|
| Topstep 50K / 100K / 150K, Standard (worst full year) | $83,135 ($64,067) / $110,564 ($78,355) / $182,101 ($122,558) | $69,077 ($49,362) / $91,010 ($60,923) / $177,869 ($88,063) |
| Topstep 50K / 100K / 150K, Consistency | $38,138 / $54,491 / $81,262 | $37,507 / $46,504 / $80,995 |
| Topstep 25K Labs, Standard / Consistency (worst full year) | $26,064 ($7,111) / $31,178 ($5,397) | $25,239 ($3,972) / $28,245 ($6,007) |
| Lucid 50K, 40% rule, close after the 4th payout (worst full year; worst 12 months) | $70,405 ($47,968; $26,787) | $60,600 ($44,874; $2,872) |
| Lucid 50K, add-on, close after the 4th payout (worst full year; worst 12 months) | $67,533 ($45,974; $16,640) | $57,822 ($40,308; $4,266) |
| Lucid 50K, 40% rule, going live (worst full year; worst 12 months) | $69,595 ($49,110; $27,140) | $60,601 ($39,536; $3,578) |
| Lucid 50K, add-on, going live (worst full year; worst 12 months) | $68,079 ($43,512; $17,128) | $58,468 ($38,180; $6,308) |
| Lucid 25K / 100K / 150K, 40% rule | $32,826 / $81,992 / $113,724 | $31,984 / $69,710 / $102,272 |
| Lucid 25K / 100K / 150K, add-on | $33,744 / $80,287 / $98,737 | $31,350 / $74,500 / $95,623 |
| Lucid 50K eval pass, 40% rule / add-on | 38.7% / 37.0% | 38.4% / 37.4% |
| Lucid 50K first payout, median days (40% / add-on) | 46 / 45 | 49 / 51 |
| Topstep 25K with the ORB leg (rule 5Y) | $33,362 (PASS) | $29,466 (PASS) |
| Topstep 50K with the ORB leg (rule 5Y) | $98,884 (PASS) | $97,463 (PASS) |
| Topstep 100K with the ORB leg (rule 5Y) | $156,777 (PASS) | $148,065 (PASS) |
| Topstep 150K with the ORB leg (rule 5Y) | $239,393 (PASS) | $208,642 (PASS) |
| Lucid 50K 40% rule with the ORB leg (rule 5Y) | $63,559 (fail) | $67,023 (PASS) |
| Lucid 50K add-on with the ORB leg (rule 5Y) | $59,927 (fail) | $66,586 (PASS) |
| Topstep 50K skipping the overnight trade (rule 5Y) | $89,502 (fail) | $64,442 (fail) |
| Alarm band, one 50K funded account after 250 sessions: median / 5th / 1st percentile | $23,477 / $5,289 / -$1,868 | $21,819 / $3,760 / -$2,978 |

Lucid's worst 12 months is the pool's worst 12 calendar months in a row, averaged over the 12 start dates. On your file
it falls to $2,872 for Lucid 50K with the 40% rule and $4,266 with the add-on (the rebuild: $26,787 and $16,640). The
worst full years are much better: $44,874 and $40,308.

### The opening drive at 0.05 ADR on your file (`results_ind_k05`, `results_drive_sweep`)

One funded 50K account (the indicator's book: a fresh Lucid 50K funded account every session, the ORB leg off),
Dec 20 2019 - Nov 20 2026:

| Drive | Trades | Win % | Profit factor | Net | Max drawdown | Tuning Dec 2019 - Nov 2022 | Held out Dec 2022 - Nov 2026 |
|---|---|---|---|---|---|---|---|
| 0.10 | 2,454 | 42.2% | 1.33 | $148,430 | $21,963 | $65,566, PF 1.34, DD $5,930 | $82,864, PF 1.32, DD $21,963 |
| 0.05 | 2,614 | 39.9% | 1.35 | $165,709 | $21,047 | $78,865, PF 1.39, DD $9,047 | $86,844, PF 1.32, DD $21,047 |

**By year, net at 0.10 → 0.05:**
- 2020: $22,817 → $23,594
- 2021: $21,214 → $28,857
- 2022: $24,978 → $30,170
- 2023: $6,600 → $11,416
- 2024: $27,122 → $25,882
- 2025: $18,174 → $17,173
- 2026 (to Nov 20): $26,442 → $27,533
- Dec 20-31 2019: $1,083 at both

**By leg:**
- The drive fires on 1,314 of 1,789 sessions instead of 870.
- The pyramid goes from 743 trades (PF 1.64, $75,001) to 1,107 (PF 1.54, $97,616).
- The IB breakout goes from 1,120 trades ($55,876) to 916 ($50,540).
- The overnight leg is the same at both settings: 591 trades, $17,553.

**Evals** (Lucid 50K with the add-on, one started every session):
- The pass rate falls from 41.8% to 37.1%.
- A pass takes a median 6 sessions instead of 8.
- The first payout comes a median 50 days after the first eval instead of 53, with 5.3 evals bought on the way instead
  of 4.6. On the rebuild it was 47 days and 4.5 evals, against 55 and 4.8.

**Every setting from 0 to 0.50** (`drive_sweep.py all --ladder`, 34 settings, as in *Every opening drive setting*
below, on your files). The ladder columns are `friend_ladder8.py`'s "his order", with 30% tax and 205 starts. "With the
pause" means the funded accounts sit out while the paper book's last 60 sessions are below $0.

| Drive | Trades | Win % | PF | Net | Max DD | Worst month | Tuning net (PF, DD) | Held-out net (PF, DD) | Eval pass | First payout | Ladder 3 yrs, no pause: median / p10 / broke | With the pause |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.00 | 2,756 | 37.4 | 1.29 | $145,977 | $18,138 | -$5,776 | $74,004 (1.35, $11,016) | $71,973 (1.25, $18,138) | 36.4% | 55 d, 6.8 evals | $126,589 / $61,502 / 4.4% | $9,996 / $1,578 / 11.2% |
| 0.02 | 2,700 | 38.5 | 1.32 | $155,337 | $17,070 | -$5,902 | $70,225 (1.33, $11,463) | $85,113 (1.30, $17,070) | 36.1% | 53 d, 5.2 evals | $150,872 / $80,148 / 3.4% | $151,818 / $36,284 / 0.0% |
| 0.03 | 2,675 | 38.9 | 1.32 | $156,661 | $18,759 | -$6,190 | $71,054 (1.34, $10,091) | $85,606 (1.31, $18,759) | 36.3% | 53 d, 5.3 evals | $184,558 / $69,709 / 5.9% | $178,129 / $36,213 / 1.5% |
| 0.04 | 2,644 | 39.4 | 1.33 | $158,295 | $18,757 | -$5,701 | $71,445 (1.34, $9,582) | $86,850 (1.31, $18,757) | 37.2% | 54 d, 5.2 evals | $234,497 / $125,700 / 5.9% | $165,956 / $56,893 / 2.0% |
| **0.05** | 2,614 | 39.9 | 1.35 | $165,709 | $21,047 | -$5,827 | $78,865 (1.39, $9,047) | $86,844 (1.32, $21,047) | 37.1% | 50 d, 5.3 evals | $248,259 / $131,596 / 1.0% | $297,038 / $155,042 / 0.0% |
| 0.06 | 2,586 | 40.3 | 1.34 | $161,124 | $21,607 | -$5,906 | $78,278 (1.39, $8,352) | $82,846 (1.30, $21,607) | 37.5% | 53 d, 4.7 evals | $217,741 / $77,439 / 7.8% | $179,456 / $77,098 / 2.9% |
| 0.07 | 2,552 | 41.1 | 1.36 | $169,054 | $19,574 | -$5,906 | $79,217 (1.40, $6,679) | $89,837 (1.34, $19,574) | 37.5% | 53 d, 5.0 evals | $221,518 / $101,918 / 3.9% | $214,258 / $118,349 / 0.5% |
| 0.08 | 2,510 | 41.4 | 1.35 | $162,743 | $19,732 | -$5,817 | $75,049 (1.38, $6,364) | $87,695 (1.33, $19,732) | 36.7% | 54 d, 4.8 evals | $181,438 / $63,802 / 6.3% | $192,003 / $75,471 / 1.5% |
| 0.09 | 2,482 | 41.8 | 1.35 | $159,664 | $19,161 | -$5,935 | $72,892 (1.37, $6,132) | $86,772 (1.33, $19,161) | 40.2% | 55 d, 4.9 evals | $209,874 / $121,353 / 9.8% | $179,648 / $55,812 / 2.0% |
| 0.10 | 2,454 | 42.2 | 1.33 | $148,430 | $21,963 | -$5,741 | $65,566 (1.34, $5,930) | $82,864 (1.32, $21,963) | 41.8% | 53 d, 4.6 evals | $209,802 / $107,959 / 2.4% | $161,448 / $62,576 / 2.4% |
| 0.12 | 2,395 | 42.5 | 1.31 | $138,016 | $21,696 | -$5,741 | $60,339 (1.32, $5,830) | $77,677 (1.30, $21,696) | 42.3% | 64 d, 4.5 evals | $212,000 / $126,370 / 1.0% | $177,215 / $112,368 / 0.5% |
| 0.15 | 2,313 | 42.9 | 1.25 | $111,970 | $19,037 | -$5,741 | $57,918 (1.31, $6,446) | $54,051 (1.21, $19,037) | 34.6% | 69 d, 4.9 evals | $59,757 / $4,031 / 13.2% | $67,333 / $2,423 / 2.9% |
| 0.20 | 2,221 | 43.8 | 1.22 | $94,777 | $18,048 | -$5,788 | $54,841 (1.30, $5,428) | $39,936 (1.16, $18,048) | 31.7% | 90 d, 5.8 evals | $10,987 / $79 / 15.6% | $12,421 / $514 / 9.3% |
| 0.25 | 2,146 | 44.5 | 1.21 | $86,416 | $16,972 | -$5,423 | $50,457 (1.28, $5,100) | $35,958 (1.15, $16,972) | 33.0% | 112 d, 6.2 evals | $8,779 / $363 / 4.4% | $7,096 / $67 / 3.4% |
| 0.30 | 2,112 | 44.6 | 1.18 | $74,447 | $16,029 | -$5,108 | $50,072 (1.28, $5,022) | $24,376 (1.10, $16,029) | 36.1% | 108 d, 5.2 evals | $4,270 / $72 / 4.4% | $2,626 / $80 / 7.8% |
| 0.50 | 2,068 | 45.0 | 1.17 | $68,196 | $14,495 | -$4,873 | $43,865 (1.25, $6,459) | $24,331 (1.10, $14,495) | 35.1% | 152 d, 6.9 evals | $766 / $63 / 4.4% | $83 / $56 / 5.9% |

All 34 settings are in `results_drive_sweep/sweep_book.csv` (each period and each leg), `sweep_ladder.csv` and
`sweep_vs_005.csv`.

**What it says: keep 0.05.**
- **The tuning pick:** picking on the tuning years only, the best net and the best daily Sharpe are both at 0.07
  ($79,217, Sharpe 2.23, against 0.05's $78,865 and 2.22). Held out, 0.07 then makes $2,993 more than 0.05 ($89,837
  against $86,844).
- **0.07 is the only setting that beats 0.05 in both periods,** by $352 and $2,993. That is a tie:
  - t 0.06 and 0.44 on the monthly differences;
  - 90% ranges from resampling months of -$8,810 to +$9,275 and -$7,994 to +$13,970;
  - 65 and 97 sessions differ.
- **The neighbour-averaged tuning pick is 0.06.** It makes $587 less than 0.05 in tuning (t -0.19) and $3,998 less held
  out (t -0.76).
- **0.08:** -$3,816 / +$850 (t -0.53 / 0.11).
- **Clearly worse:**
  - 0.10: -$13,299 / -$3,981 (t -1.51 / -0.42).
  - 0.15: -$20,947 / -$32,793 (t -1.76 / -2.00, both ranges below $0).
  - 0.20: -$24,024 / -$46,908 (t -1.63 / -2.60).
  - 0.00: -$4,861 / -$14,871 (t -0.56 / -1.93).
- **Single settings are noisy.** 0.04 makes $7,420 less than 0.05 in tuning (t -2.12) from only 32 changed sessions, and
  $6 more held out.
- **Why keep 0.05.** 0.05 was ONR-B's blind pick (round 9). Moving to 0.07 now would be choosing on all seven years for
  a gain inside the noise.
- **Payouts and the ladder.** 0.05 gets the first payout soonest of all 34 settings (50 days; 0.01 is next at 52). It
  leads the ladder with and without the pause. The ladder's steps and the pause were chosen at 0.05, so that lead is not
  evidence on its own.

**Checked a second way:**
- `drive_check.py` (separate code, `results_drive_sweep/drive_check.txt`) gives, for all 34 settings, the same P&L on
  every session as the engine and the same drive days. The printed totals differ by at most $1 of rounding.
- `overnight_check.py` (new, `overnight_check.txt`) rebuilds the overnight leg from the bars and the indicator's rules
  without `engine.py` or `account.py`: the S&P stretch score, the cutoff, ADR, sizing, the 18:10 entry, the stop and the
  09:30 exit. It finds the same 591 trades as the engine, each on the same side and the same in dollars to the cent:
  $17,552.88 in all. So every leg of the funded book now has a second calculation.

### Indicator v2.7.5 (Dec 2 2026; `make_v275.py`)

No rule changed. Both editions quote every figure above, and their live alarm bands are:
- `results_mnq_dec2/results_v23_nqfut_5y_k05/alarm_bands.csv`;
- with the ORB leg, `results_mnq_dec2/results_r7_k05/v27_alarm_bands.csv`;
- with the overnight trade skipped, `results_mnq_dec2/results_r7_k05/skip_alarm_bands.csv`.

Alarm bands, one 50K funded account after 250 sessions (median / 5th / 1st percentile): $21,819 / $3,760 / -$2,978
(the rebuild: $23,477 / $5,289 / -$1,868).

The eval-width and news-skip tooltips, which v2.7.4 left at 0.10, now give the 0.05 pass rates
(`options50k.py --mnq`).

How it was built: `make_v275.py` treats every passage of v2.7.4 that quotes a figure as a template.
- Filled from the rebuild's folders, each template must give v2.7.4's text exactly. That proves where every figure
  came from.
- Only then is it filled from `results_mnq_dec2/`.
- Sentences that state a result are chosen from the numbers, so they stay true. On your files:
  - the ORB leg passes rule 5Y at all four Topstep sizes and also at Lucid;
  - skipping the overnight trade makes less in both windows in every account, with the ORB leg too.

Auto still runs the ORB leg only at Topstep 50K and 150K. Its choice also rests on the S&P 500 CFD input, which was not
rerun at 0.05. "On" turns the leg on at Lucid.

Both editions parse with no undeclared, reassigned or doubly declared names. Their code lines are v2.7.4's except the
12 alarm-band arrays.

### Your plan on your file (`friend_ladder8.py` → `results_friend_ladder8_k05/`)

The plan is as described in *Your plan (Dec 1 2026, evening)* below: his order, your pocket until the business has
$2,000, and 205 starts every 5 sessions from Dec 2019 to Nov 2023, 36 months each, no pause. "Held-out starts" are the
52 starts from Dec 2022 to Nov 2023. Figures are after tax: the business's cash after the 30% (or 38%) set-aside and
every eval and fee.

| Version | Pocket: typical, p90, max | Broke / any restart | Years 1 / 2 / 3, typical | 3 years: typical, weak tenth | Held-out starts: 3 years typical, broke |
|---|---|---|---|---|---|
| His order, 30% tax | $805, $1,408, $2,213 | 1.0% / 5.4% | $9,838 / $108,190 / $143,579 | $248,259, $131,596 | $219,320, 1.9% |
| + Tradeify from month 12 | $855, $1,559, $2,817 | 6.3% / 12.2% | $9,791 / $150,849 / $192,387 | $347,069, $154,224 | $294,313, 17.3% |
| His order, 38% tax | $855, $1,408, $2,264 | 1.0% / 6.3% | $7,621 / $88,601 / $115,944 | $194,572, $101,585 | $182,748, 3.8% |
| + Tradeify from month 12, 38% tax | $905, $1,640, $2,666 | 4.9% / 16.6% | $7,535 / $106,255 / $144,778 | $245,877, $101,154 | $171,232, 11.5% |

**Before tax and in the business** (30% case):
- A typical start made $392,798 before tax over 3 years, from $549,117 of payouts. Evals cost $93,622.
- The first payout came at a typical 2.1 months.
- The steps came at a typical month 4.9 (Topstep 25K), 7.8 (Lucid 50K), 9.2 (Topstep 50K), 10.8 (Lucid 150K) and 12.3
  (Topstep 150K). The business first reached $2,000 at 5.1.
- Cash in the business, month typical (1 start in 10 later than): $15,000 at 12.5 (19.2), $30,000 at 15.3 (22.6),
  $50,000 at 17.2 (26.9) and $100,000 at 22.5 (30.4).

**Taking money out once** (X, the first time the cash reaches X + $5,400):
- Broke stays 1.0%.
- The 3-year business cash plus what was taken is $234,218 / $231,949 / $231,202 / $229,773 for $15k / $30k / $50k /
  $100k. Taking nothing gives $248,259.

**Tradeify** from month 12 raises the typical start's income, and the chance of going broke with it: 6.3% of all starts
and 17.3% of the held-out starts, against 1.0% and 1.9% without it. It stays out of the plan.

**By start year, with and without the pause** (`pauses.py payouts`, 30% tax; 3 years after tax):

| Starts | n | No pause: 3 years typical (weak tenth, worst) | broke | With the pause: 3 years typical (weak tenth, worst) | broke |
|---|---|---|---|---|---|
| Dec 2019 - Nov 2020 | 49 | $371,048 ($346,430, $338,291) | 0.0% | $354,327 ($318,804, $297,038) | 0.0% |
| Dec 2020 - Nov 2021 | 52 | $235,250 ($133,372, $110,617) | 0.0% | $198,210 ($107,929, $90,219) | 0.0% |
| Dec 2021 - Nov 2022 | 52 | $186,557 ($133,248, $103,700) | 1.9% | $279,366 ($172,071, $105,915) | 0.0% |
| Dec 2022 - Nov 2023 | 52 | $219,320 ($111,869, $99,088) | 1.9% | $234,675 ($189,433, $181,242) | 0.0% |
| All | 205 | $248,259 ($131,596, $99,088) | 1.0% | $297,038 ($155,042, $90,219) | 0.0% |

**The broke starts.** The two that went broke without the pause started Nov 15 2022 and Jan 5 2023. They ran out at
months 13.2 and 10.9 and put in $2,113 and $2,213 of pocket money in all, against a typical $805.

**The 2023 starts.** The starts of Dec 2022 - Nov 2023 had the weakest first year: a typical $1,871 after tax, against
$9,838 for all starts. 19.2% of them restarted at least once, against 5.4% of all starts.

### Month 18 on your file (the plan without the pause; `month18_mnq.py` → `month18.txt`)

`friend_ladder8.py` now records month 18 (the other session's Dec 2 change), so both runs that use it were redone on
your files. Every column they had before is identical, start by start: `results_friend_ladder8_k05/runs.csv` (2,460
rows) and `results_forecast_k05_nopause/forecast2_runs.csv` (13,078 rows). Read as `month18.py` reads it:
- before tax: 90% of payouts minus every eval and fee, minus what your pocket paid by month 18;
- after tax: 30% off that when it is above $0;
- the set-aside reading: the ladder's own (30% of every payout put aside before eval costs).

Nothing is taken out. Month 18 is about June 2028 for a start now.

| Month 18, no pause | Starts | Before tax: median (80% range), reach $35k / $45k | After tax: median (80% range), reach $35k / $45k | Set-aside reading: median, reach $35k |
|---|---|---|---|---|
| Backtest, every 5th session Dec 2019 - Nov 2023 | 205 | $88,359 ($14,846 - $231,322), 76% / 73% | $61,851 ($10,392 - $161,925), 70% / 62% | $54,523, 66% |
| Backtest, Dec 2019 - Nov 2022 starts | 153 | $103,992 ($22,410 - $249,961), 88% / 84% | $72,795 ($15,687 - $174,973), 80% / 72% | $59,923, 75% |
| Backtest, Dec 2022 - Nov 2023 starts | 52 | $25,600 ($1,797 - $115,154), 40% / 40% | $17,920 ($1,258 - $80,607), 40% / 35% | $14,704, 40% |
| 2023 starts, every session, 0.75 tick, no edge cut | 258 | $54,649 ($2,873 - $113,258), 60% / 56% | $38,254 ($2,011 - $79,281), 55% / 43% | $34,599, 50% |
| The forecast: every session from Jan 2023, 0.75 tick, edge cut 0 / 15 / 30% | 628 | $36,693 ($888 - $99,016), 52% / 41% | $25,685 ($622 - $69,311), 37% / 27% | $18,852, 27% |

- **Against the rebuild:** the row to compare with *The plan without the pause, at month 18* at the end of this README
  is "2023 starts, every session, 0.75 tick, no edge cut". On your file a typical start has $38,254 after tax and 55%
  reach $35,000, against $46,456 and 67% on the rebuild.
- **With the edge cut:** the forecast row adds it. A typical start has $25,685 after tax at month 18, and 37% reach
  $35,000.
- **The 2023 starts are the weak ones in every reading:** the backtest's Dec 2022 - Nov 2023 starts have $17,920 after
  tax at month 18, against $72,795 for the 2019-2022 starts.
- **One month-18 median is fragile.** It depends mostly on when in 2023 a start falls: at 0.75 tick the Jan 2023 starts
  have a typical $722 after tax at month 18, the Oct 2023 starts $75,904. Small changes move starts across the step
  where the bigger accounts start paying. In the same run without slippage the 2023 starts' median is lower ($31,651)
  than at 0.75 tick ($38,254), which no real cost can do. Read the shares that reach $35,000 and the ranges, not one
  median.

### The pause on your file (`pauses.py` → `results_pauses_k05/`)

The pause is out of the plan (your decision, Dec 2), and on your files that is the right call: see the forecast below.
These are the Dec 1 pause results rerun on your files.

**One account** (`pauses.py book`: the indicator's own trades; the funded account sits out while the last 60 sessions
are below $0 on paper):

| Period | Net: no pause → pause | Max drawdown | Worst month | Sessions traded |
|---|---|---|---|---|
| Tuning (Dec 2019 - Nov 2022) | $78,865 → $78,064 | $9,047 → $6,046 | -$3,672 → -$3,672 | 96.2% → 82.7% |
| Held out (Dec 2022 - Nov 2026) | $86,844 → $76,077 | $21,047 → $9,318 | -$5,827 → -$4,383 | 96.2% → 81.3% |

**Your ladder: payouts, going broke and each year** (all 205 starts / the 52 starts of Dec 2022 - Nov 2023; "before
tax" is the business's cash with the tax set-aside added back, "after tax" is the business's cash):

| | none, 30% | pause, 30% | none, 38% | pause, 38% |
|---|---|---|---|---|
| funded accounts that reach a payout | 56% / 46% | 63% / 55% | 56% / 46% | 63% / 55% |
| payouts per funded account | 1.35 / 1.10 | 1.44 / 1.26 | 1.34 / 1.09 | 1.44 / 1.26 |
| broke | 1.0% / 1.9% | 0.0% / 0.0% | 1.0% / 3.8% | 0.0% / 0.0% |
| year 1, before / after tax | $17,617 / $9,838 | $16,639 / $8,859 | $18,425 / $7,621 | $17,002 / $6,882 |
| year 2, before / after tax | $166,772 / $108,190 | $163,467 / $105,619 | $164,234 / $88,601 | $156,819 / $84,157 |
| year 3, before / after tax | $222,122 / $143,579 | $218,025 / $139,787 | $211,072 / $115,944 | $210,810 / $112,941 |
| 3 years, before / after tax | $392,798 / $248,259 | $457,956 / $297,038 | $372,282 / $194,572 | $411,975 / $214,542 |
| 3 years after tax, weakest tenth | $131,596 | $155,042 | $101,585 | $98,793 |
| 2023 starts: 3 years before / after tax | $346,072 / $219,320 | $371,054 / $234,675 | $341,019 / $182,748 | $355,738 / $189,455 |

**Only the starts from Jan 2023 on, before tax** (`pauses.py recent`):
- 201 starts, Jan 5 2023 - Nov 17 2026.
- A year counts only where the data covers it: 152 starts have year 1, 100 have year 2 and 48 have all 3 years.

| | no pause | pause |
|---|---|---|
| year 1, typical / weakest tenth | $15,801 / $1,764 | $16,321 / $2,384 |
| year 1 under $1,000 | 7.2% | 3.9% |
| year 2 | $161,542 / $55,912 | $173,570 / $131,070 |
| year 3 | $193,522 / $132,109 | $189,785 / $129,085 |
| 3 years (48 starts) | $346,072 / $188,456 | $371,634 / $301,391 |
| broke (152 starts with a year 1) | 0.7% | 0.0% |
| funded accounts with a payout | 47.3% | 53.8% |
| $15k / $30k / $50k / $100k, month typical | 14.6 / 17.6 / 19.3 / 21.1 | 14.1 / 15.9 / 16.8 / 18.3 |

**Sturdier versions of the 60-session pause** (`pauses.py robust`, before tax):

| rule | paused | 3 years, 2019-2022: typical / weak tenth | 3 years, 2023-2026 | broke 2023-2026 | worst drop, typical 2019-22 / 2023-26 |
|---|---|---|---|---|---|
| no pause | 0.0% | $516,594 / $241,348 | $346,072 / $188,456 | 0.7% | $25,076 / $25,182 |
| 60 sessions below $0 (the pick) | 14.6% | $494,588 / $221,996 | $371,634 / $301,391 | 0.0% | $21,390 / $25,025 |
| vote 40/60/80 | 13.5% | $538,079 / $295,021 | $327,990 / $218,941 | 0.0% | $21,175 / $25,182 |
| any of 40/60/80 | 24.1% | $363,952 / $207,375 | $173,996 / $52,316 | 0.7% | $26,703 / $34,736 |
| all of 40/60/80 | 9.9% | $540,042 / $281,064 | $356,795 / $278,556 | 0.0% | $18,264 / $25,182 |
| average of 40/60/80 | 14.0% | $540,133 / $297,452 | $320,948 / $241,482 | 0.0% | $14,050 / $25,182 |
| 60, restart above $1,000 | 15.9% | $472,955 / $199,839 | $308,158 / $221,036 | 0.0% | $22,289 / $29,364 |
| 60, restart above $2,000 | 17.3% | $453,597 / $191,829 | $193,356 / $164,831 | 2.0% | $24,129 / $26,170 |
| 60, restart after 5 sessions above $0 | 18.0% | $269,717 / $109,400 | $161,486 / $125,112 | 0.7% | $22,253 / $29,364 |
| 60, restart after 10 sessions above $0 | 21.1% | $217,250 / $66,823 | $155,478 / $112,736 | 4.6% | $25,993 / $30,597 |

Every row was tried on the same seven years. "All of 40/60/80" (sit out only while the last 40, 60 and 80 sessions are
all below $0) paused the least and made more than no pause in both start periods here, but it was not run through the
forecast below, which is where the 60-session pause failed.

**The forecast** (`forecast2.py` through `forecast_never_late.py` → `results_forecast_k05_nopause/` and
`results_forecast_k05/`):
- Starts from Jan 2023: 242 with 3 years and 758 with a year 1, before tax.
- Fills are 0.75 tick against you.
- The edge is cut 0 / 15 / 30% with weights 0.25 / 0.5 / 0.25, charged on every contract and on the pause's paper book.
  Per contract entered the edge is $18.69 in the backtest and $17.75 at 0.75 tick, over 2,064 entries.
- The late-night layer needs the 1-minute NQ file, which is not in this container, so every entry is on time here.
- Broke counts every start with a year 1 (758 here, as in `forecast2.py`); the 3-year figures, the 242 with 3 years.

| Before tax, starts from Jan 2023 | Without the pause: most likely (80% range) | mean | With the pause: most likely (80% range) | mean |
|---|---|---|---|---|
| Year 1 | $10,185 ($521 - $39,777) | $15,831 | $8,526 ($239 - $38,639) | $14,634 |
| Year 2 | $72,200 ($22,078 - $158,286) | $80,833 | $45,165 ($15,522 - $150,431) | $66,561 |
| Year 3 | $124,789 ($30,848 - $181,477) | $116,667 | $65,176 ($9,446 - $159,197) | $73,887 |
| 3 years | $183,183 ($56,240 - $327,390) | $191,021 | $89,021 ($34,966 - $322,168) | $145,206 |
| Broke (refilled from your pocket at least once) | 2.7% | | 1.1% | |

| Step by step (3 years, median before tax; broke) | Without the pause | With the pause |
|---|---|---|
| The backtest | $340,666, 0.5% | $371,028, 0.0% |
| + 0.75 tick a fill | $305,085, 1.2% | $316,726, 0.3% |
| + a 15% edge cut (the middle) | $154,266, 4.0% | $67,065, 0.8% |
| a 30% cut instead | $117,429, 1.8% | $94,510, 2.5% |
| the middle at 0.5 tick | $225,380, 2.4% | $68,978, 1.3% |
| the middle at 1 tick | $108,222, 5.0% | $57,306, 1.2% |
| the middle, both firms tighten (prices +25%, payout caps -25%) | $101,379, 9.6% | $42,501, 18.3% |

**What the forecast says about the pause.**
- The pause's paper book carries the same edge cut. With a smaller edge it is below $0 more often: 264, 312 and 373
  sessions are paused at a 0, 15 and 30% cut.
- At a 15% cut the funded accounts sit out through the recoveries. The 3-year median falls to $67,065 with the pause,
  against $154,266 without it.
- With the pause, a 30% cut makes more than a 15% cut ($94,510 against $67,065). The pause's timing decides those
  results more than the edge does.

**So the pause stays out.**
- It helps only when the edge holds in full: in the backtest a typical $297,038 against $248,259 after tax, and no
  broke start against 2 of 205.
- It costs the most when the edge is smaller: in the forecast $89,021 against $183,183 before tax.
- Going broke is cheap by comparison. A broke start puts in a second round of pocket money (the two broke starts put in
  $2,113 and $2,213 in all, against a typical $805). That is far less than the income the pause gave up in the forecast.

### Not rerun on your file

These figures stay as first run on the rebuild:
- `friend_ladder7.py` (his ladder at his pace);
- `ladder_search.py` and `start_money.py` (the start plan, his income without his restarts);
- `friend_ladder.py` and `pause_test.py` (Nov 30);
- `vol_filters.py`;
- `pauses.py ladder` (the 80 rules and the neighbours) and `pauses.py pocket`;
- `forecast.py` and `levers.py` (they need the 1-minute NQ file), and the late-night layer of `forecast2.py`;
- the Dec 2 work at the end of the forecast section and at the end of this README: `paths3.py`, `blind3.py`,
  `blind4.py`, `pause_off_orig.py`, `pause_off_blind.py`, `second_prop.py` and `williams_prop.py`. `month18.py`'s
  "original settings" reading is redone on your file above.

Each of those sections now starts with a note saying so. The website showed the Nov 28 figures at drive 0.10 until v39
(Dec 3 2026), which shows your files at 0.05; see *The website (v39)* above.

### Reproduce

```bash
cd backtest/onr
FD=../../data_es   # NQFUT.npz and SPXUSD.npz as built in the Reproduce block below, plus:
python3 -I research7.py prep MICRONASDAQ100_futures_5m_2019-12-01_2026-11-23.parquet $FD   # NQFUT_V.npz for the r7 scripts
cp MICRONASDAQ100_futures_5m_2019-12-01_2026-11-23.parquet $FD/NQ_futures_5m.parquet   # drive_check.py reads the bars from it
O=results_mnq_dec2
export ONR_OD_K=0.05   # (-O: these scripts assert the 0.10 figures)
ONR_MAX_PAY=4 ONR_EVAL_FEE_50K=98.20 ONR_EVAL_CONS=0.5 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 python3 -O report50k.py $FD $O/results_v23_nqfut_5y_addon_k05 2021-11-15
python3 -O topstep_report.py $FD $O/results_v23_nqfut_5y_addon_k05 $O/results_topstep_report_k05
ONR_MAX_PAY=4 ONR_EVAL_FEE_50K=88.20 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 python3 -O report50k.py $FD $O/results_v23_nqfut_5y_k05 2021-11-15
ONR_EVAL_FEE_50K=88.20 python3 -O live50k.py $FD $O/results_live_fee8820_k05
ONR_EVAL_FEE_50K=88.20 ONR_ADDON_FEE_50K=10 python3 -O live50k.py $FD $O/results_live_fee8820_addon10_k05
python3 -O scale_sizes.py $FD - $O/results_scale_sizes_k05
python3 -O topstep_sim.py $FD - $O/results_topstep_k05 && python3 -O topstep25k.py $FD - $O/results_topstep25k_k05
python3 -I -O r7_v27.py $FD $O/results_r7_k05 && python3 -I -O r7_accounts.py $FD $O/results_r7_k05 && python3 -I -O r7_accounts.py table $O/results_r7_k05 && python3 -I -O r7_skip.py $FD $O/results_r7_k05
python3 -O options50k.py --mnq $FD $O/results_options_mnq_k05
python3 -I friend_ladder8.py $FD $O/results_friend_ladder8_k05
python3 -I ind_k05.py $FD $O/results_ind_k05
python3 -I pauses.py book $FD $O/results_pauses_k05 && python3 -I pauses.py payouts $FD $O/results_pauses_k05 && python3 -I pauses.py recent $FD $O/results_pauses_k05 && python3 -I pauses.py robust $FD $O/results_pauses_k05
mkdir -p $O/results_forecast_k05 $O/results_forecast_k05_nopause
python3 -I forecast_never_late.py . $FD $O/results_forecast_k05 > $O/results_forecast_k05/forecast2.log
python3 -I forecast_never_late.py . $FD $O/results_forecast_k05_nopause --no-pause > $O/results_forecast_k05_nopause/forecast2.log
unset ONR_OD_K
python3 -I drive_sweep.py all $FD $O/results_drive_sweep --ladder && python3 -I drive_sweep.py noise $O/results_drive_sweep
python3 -I drive_check.py $FD $O/results_drive_sweep $(python3 -c "print(' '.join(f'{0.01*i:.2f}' for i in range(31)))") 0.35 0.40 0.50 > $O/results_drive_sweep/drive_check.txt
python3 -I overnight_check.py $FD $O/results_drive_sweep/book_k0.050.json > $O/overnight_check.txt
python3 -I month18_mnq.py $O > $O/month18.txt   # month 18, read as month18.py reads it
# indicator v2.7.5 from v2.7.4 (commit 901416f) and the two sets of folders
mkdir -p /tmp/v274 && git show 901416f:indicators/onr_book.pine > /tmp/v274/onr_book.pine && git show 901416f:indicators/onr_book_addon50.pine > /tmp/v274/onr_book_addon50.pine
python3 -I make_v275.py . $O /tmp/v275 /tmp/v274   # writes both editions; compare with ../../indicators/
```

`drive_sweep.py --ladder` also writes a `pauses.json` into each `ladder_k*` folder; those are not kept here, nor are
the runs' screen logs, except the two forecasts' (`forecast2.log`).

## Your MNQ file and real S&P 500 futures (Nov 23-28 2026): every result

**Every figure in this section (and on the website until v39, Dec 3 2026) comes from your two futures files and nothing else for prices**, at the opening drive of 0.10 ADR (the indicator's setting until v2.7.4; its texts quoted this section until v2.7.3, and v2.7.5 quotes your files at 0.05, see *Your original MNQ file (Dec 2 2026)* above): your MNQ file `MICRONASDAQ100_futures_5m_2019-12-01_2026-11-23.parquet` for every trade (5-minute bars from 2019-12-01 18:00 ET to 2026-11-20 16:55 ET, 492,923 bars, 1,803 sessions, used as recorded), and since Nov 28 2026 your S&P 500 futures file `SP500_futures_5m_2019-11-29_2026-11-28.parquet` for the S&P 500 input of the overnight signal (from 2019-11-27 18:00 ET; the first scores' 60-session lookback before it is the S&P 500 CFD the research used until Nov 28). No trade is on the S&P. The Nasdaq-100 CFD, your earlier NQ export and Yahoo's MNQ bars are not used here; the sections after this one are the history of the research, and their figures are not these files'.

Windows: the **last 5 years** are Nov 15 2021 - Nov 20 2026 (research rule 5Y); **since Dec 20 2019** starts at the file's first tradable session (the 14-day range needs 14 full sessions); full years are 2020-2025 (2019 is Dec 20-31 and 2026 ends Nov 20). Every figure is after your commission of $1.00 per MNQ round turn ($0.50 to enter and $0.50 to exit), the firm's 10% share of each payout and every eval or Combine fee, including the failed ones; money figures are the mean of 12 start dates (Nov 15 2021 and every 5 sessions after it) unless a row says otherwise.

### The file and its checks (`prep_mnq.py`)

- Checked before use: times sorted and on the 5-minute grid, every price on MNQ's 0.25 tick, every bar's high and low around its open and close, no bar in the daily 17:00-18:00 ET halt. Nothing was filled, repaired or adjusted.
- 8 restarts inside a session after 45 minutes or more without a bar (2020-03-16 (4), 2020-03-18 (2), 2020-06-30, 2025-11-28); 63 day sessions with fewer than 78 five-minute bars: 59 holidays and early closes, and 4 days missing a bar or two (2020-03-09, 2020-03-12, 2020-03-16, 2020-03-18).
- It is the front contract as it traded: the price jumps at each quarterly roll, always at a session's 18:00 ET open, when the plan holds nothing; trades and ranges are measured inside a session, so no roll changes a trade.

### The S&P 500 input of the overnight signal: your S&P 500 futures (`prep_es.py`, Nov 28 2026)

`SP500_futures_5m_2019-11-29_2026-11-28.parquet`: the S&P 500 front contract (ES), 5-minute bars from 2019-11-27 18:00 to 2026-11-27 13:10 ET (494,885 bars, 1,810 sessions). Checked as your MNQ file is (`prep_mnq.py`: New York time from UTC with the tz database, times sorted on the 5-minute grid, every price on the 0.25 tick, every bar's high and low around its open and close, no bar in the 17:00-18:00 ET halt); two sessions open later than 18:00 (2020-06-30 20:00:00, 2025-11-28 08:30:00). Then:

1. **Clock**: in every one of the 364 weeks with MNQ, the week's 5-minute moves match MNQ's best at the recorded time (median r 0.915, lowest 0.555 in the week of 2023-12-11; an hour either way, at most 0.13). No week was moved.
2. **Rolls**: the file is the front contract as it traded, so its price jumps at each quarterly roll. The 28 rolls are the lasting changes of the futures' premium over the CFD at a session's 18:00 ET open within 10 days of the expiry, one in each expiry month (from -11.48 to +73.78 points: -11 to -7 from Mar 2020 to Mar 2022, while rates were below the index's dividend yield, then +19 to +74 from Sep 2022 on, with rates above it). Every bar before a roll is shifted by it (back-adjusted), as a continuous contract with back-adjustment is, so the 60-session features see no jump. Outside the roll weeks the largest lasting change across an 18:00 open is -3.09 points (2025-01-16); after the adjustment the premium changes across 18:00 by a median 0.34 points (99% under 2.24, at most 3.09).
3. **The first scores' lookback**: before 2019-11-27 18:00 ET the input is the CFD the research used, shifted by +824.86 points to the futures' level at the join. Each score feature is a difference of prices over a range, so the shift changes no score.

**The score on futures against the CFD's** (1,683 sessions from 2020-02-26, the first with a lookback wholly on futures): correlation 0.9986; the futures' score is higher by 0.023 on average (the difference's standard deviation 0.039), as the futures' carry would make it. The overnight trade as built (|score| >= 0.7187): 564 trades on the CFD, 555 on futures, 540 the same, 24 only on the CFD, 15 only on futures, never opposite (round 9's blind cutoff, 0.8985 on the CFD: 357 / 353, 333 the same). One funded 50K account's overnight trade by year (last 5 years, the account's size):

| Year | Overnight leg, CFD input | Futures input | The account's year, CFD input | Futures input |
|---|---|---|---|---|
| 2021 | -$554 | -$554 | +$1,239 | +$1,239 |
| 2022 | -$936 | -$1,051 | +$24,751 | +$24,978 |
| 2023 | -$2,238 | -$3,519 | +$8,873 | +$6,600 |
| 2024 | +$2,502 | +$2,983 | +$27,396 | +$27,122 |
| 2025 | +$511 | +$129 | +$19,070 | +$18,174 |
| 2026 | +$7,661 | +$6,492 | +$27,605 | +$26,442 |

Since Dec 20 2019 the overnight leg made +$2,605 a year on the CFD input (t 1.18, 87.0 trades a year) and +$2,537 on futures (t 1.16, 85.4 trades a year).

**What the S&P 500 futures changed** (last 5 years, net a year; every row is the same run on the two inputs):

| | CFD input (until Nov 28) | Futures input |
|---|---|---|
| Topstep 50K 5+5 (Standard, No Activation Fee path): net / worst full year | $73,075 / $47,523 | $71,651 / $39,333 |
| Topstep 100K 5+5 (Standard, No Activation Fee path): net / worst full year | $122,070 / $94,944 | $101,620 / $48,521 |
| Topstep 150K 5+5 (Standard, No Activation Fee path): net / worst full year | $136,013 / $41,061 | $155,324 / $21,399 |
| Topstep 25K Labs Static (at most 5 Combines a month): net / worst full year | $32,201 / $10,091 | $31,538 / $7,104 |
| Lucid 50K 5+5, add-on, closed after the 4th payout (your plan): net / worst full year | $58,262 / $40,987 | $58,958 / $37,109 |
| Lucid 50K 5+5, 40% rule, closed after the 4th payout: net / worst full year | $55,669 / $29,081 | $46,408 / $10,854 |
| One funded 50K account trading every session: trades / net a year | 1,784 / $21,730 | 1,779 / $20,857 |
| Eval pass rate, Lucid 50K, 40% rule / add-on (an eval started every session) | 43.4% / 43.2% | 42.7% / 42.9% |
| Your plan, a typical start's 3 years (worst start) | $259,137 ($167,620) | $276,199 ($151,728) |
| Your plan's steps: Lucid 50K / Topstep 150K by range / the car | $11,000 / $25,000 / $51,000 | $11,000 / $26,000 / $52,000 |

Why a score that is 99.9% the same moves some pools this much: an account pool follows one path. In the Lucid 40% pool all 12 start dates have reached the same accounts by 2023 (`results_live_fee8820_addon10/runs.json`), so a trade that crosses the cutoff on one input and not the other changes which evals pass, which funded accounts blow, and everything after. Its 2023 made +$40,740 on the CFD input and +$10,854 on futures: on futures it bought 144 evals that year against 108, 107 failed against 71, and its funded accounts took 20 payouts against 41. The overnight trade itself, one funded account at 1 MNQ, made -$1,010 in 2023 on futures (96 trades) against -$434 on the CFD (95) (`results_r7/proposals.json`). Read every pool figure here as one of several equally likely paths, with the noise bands of the research rounds as a floor on how far a small change can move it. Your plan's Topstep 150K step moved to $26,000 because Topstep 150K's worst fall since Dec 20 2019 is now -$25,384 (it was -$24,468): each step is that setup's worst fall rounded up to the next $1,000.

### Until Nov 28: the S&P 500 CFD input and its repairs (`prep_spx_ext.py`, `spx_clock.py`, `fill_spx.py`)

HistData's `SPXUSD` 1-minute bars (an S&P 500 CFD, the research's own source), then Dukascopy's `USA500IDXUSD` after HistData's last session (Nov 13 2026). Where HistData is complete and on time, its bars are Dukascopy's to the cent. Two repairs:

1. **Clock** (`spx_clock.py`): in the week of 2023-03-13, the week of 2023-03-20, the week of 2025-10-27 HistData's clock was an hour early; each week's bars were moved by the hour that matches its 5-minute moves to MNQ's (2023-03-13: r 0.04 -> 0.93; 2023-03-20: r 0.02 -> 0.93; 2025-10-27: r -0.10 -> 0.94).
2. **Missing day sessions** (`fill_spx.py`, Nov 24 2026): 119 sessions had no full S&P day session behind them (13 half-hour buckets from 09:30 to 16:00), so the backtest skipped the overnight trade after each, and the scores after the long 2023 gap took their 60-session features across it. HistData misses most of the day session from Feb 21 to Jul 28 2023 (as its `NSXUSD` does, see *A defect in the CFD*), its clock is an hour early on 8 days of Mar 2020 (12 of 13 buckets), it has nothing on Nov 30 2020 and 7 buckets on Jan 8 and Jan 12 2024. Each of these sessions is Dukascopy's (UTC day files, so exact New York times), at HistData's level. Checks:
   - on the 54 complete sessions both sources have (the days around each gap, and the Oct 28 2019 clock-change week inside the first scores' 60-session lookback, before your file starts), 100.00% of 70,037 shared minutes are identical to the cent (open, high, low and close), and each replaced alone by Dukascopy's bars keeps its score (largest difference 0.0000; same signal 54 of 54);
   - the filled sessions' 5-minute moves match MNQ's at r = 0.909;
   - every session MNQ has, day session against MNQ at the recorded time and an hour either way: an hour off before the fill on 8 sessions (2020-03-09, 2020-03-12, 2020-03-13, 2020-03-16, 2020-03-17, 2020-03-18, 2020-03-23, 2020-03-24), after it on none;
   - full MNQ day sessions with no S&P score for that evening: 119 before, 0 after.

**What the fill changed** (your Topstep plan, last 5 years; one funded 50K account's overnight trade since Dec 20 2019; both columns at the $1.34 commission of that rerun):

| | Before the fill | After |
|---|---|---|
| Topstep 50K plan, net a year | $70,534 | $72,332 |
| Worst full year | $48,875 | $49,512 |
| Lucid plan (add-on, closed after the 4th payout), net a year | $61,795 | $60,709 |
| Overnight trades a year (one funded account) | 83.1 | 87.0 |
| Overnight trade, net a year / t | +$2,550 / 1.17 | +$2,514 / 1.14 |
| 2023, one funded account: net / overnight leg | +$5,999 / -$2,510 | +$8,392 / -$2,349 |

### The commission: $1.00 per MNQ round turn (Nov 25 2026)

Every result in this section was rerun on Nov 25 2026 (on the CFD input) at your commission: $0.50 to enter and $0.50 to exit one MNQ contract, $1.00 a round turn (it was $1.34, a typical prop-firm all-in rate). The lower commission is in every trade's result, and it also widens each eval bracket's stop a little (the stop leaves room for the commission: at 50K, 2 MNQ, about 0.17 point), so a few evals pass or fail on another day and a 10-account plan's 5-year path shifts a little either way. Those shifts are inside the backtest's noise bands; the trades of one funded account are the same.

| | At $1.34 | At $1.00 |
|---|---|---|
| One funded 50K account trading every session, last 5 years: trades / net a year | 1,784 / $21,357 | 1,784 / $21,730 |
| Eval pass rate, Lucid 50K, 40% rule / add-on (an eval started every session) | 43.1% / 43.2% | 43.4% / 43.2% |
| Topstep 50K plan, net a year / worst full year | $72,332 / $49,512 | $73,075 / $47,523 |
| Topstep 150K plan, net a year | $133,340 | $136,013 |
| Lucid plan (add-on, closed after the 4th payout), net a year | $60,709 | $58,262 |
| Lucid, 40% rule, closed after the 4th payout, net a year | $56,095 | $55,669 |
| Your plan, a typical start's 3 years (worst start) | $262,147 ($177,157) | $259,137 ($167,620) |

### Topstep (`topstep_sim.py`, `topstep25k.py`): 5 XFAs with 5 Combines behind them, one new Combine a session

| Size, payout path (No Activation Fee path) | Net a year | Worst full year | Worst 12 months | Deepest drop | Combines passed | Since Dec 20 2019: net a year / worst full year |
|---|---|---|---|---|---|---|
| 50K, Standard | $71,651 | $39,333 | $34,934 | -$6,745 | 46.1% | $76,780 / $52,115 |
| 50K, Consistency | $37,618 | $27,000 | $0 | -$3,246 | 26.4% | $39,784 / $25,289 |
| 100K, Standard | $101,620 | $48,521 | $29,065 | -$14,453 | 36.0% | $106,679 / $48,521 |
| 100K, Consistency | $47,657 | $36,000 | $0 | -$5,488 | 22.9% | $53,079 / $33,330 |
| 150K, Standard | $155,324 | $21,399 | $20,639 | -$18,320 | 36.4% | $146,009 / $21,399 |
| 150K, Consistency | $78,840 | $54,000 | $0 | -$8,473 | 23.5% | $74,957 / $48,979 |
| 50K, Standard, Standard fee path ($49 a month + $149 activation) | $70,034 | $36,926 | $33,095 | -$6,459 | 46.1% | $75,649 / $51,415 |
| 25K Labs Static, Standard (at most 5 Combines a month) | $31,538 | $7,104 | $5,029 | -$2,412 | 44.0% | $31,376 / $7,104 |
| 25K Labs Static, Consistency (at most 5 a month) | $29,856 | $13,766 | $12,130 | -$2,256 | 40.0% | $32,328 / $12,362 |

Fewer XFAs at 50K (Standard, No Activation Fee path, N XFAs + N Combines, last 5 years): 1: $14,924 a year (worst full year $8,987); 2: $31,162 a year (worst full year $21,864); 3: $41,903 a year (worst full year $25,323); 4: $55,875 a year (worst full year $31,638); 5: $71,651 a year (worst full year $39,333).

### Lucid Flex 50K (`live50k.py`, `scale_sizes.py`, `futures_site.py`): 5 funded + 5 evals

| Plan, last 5 years | Net a year | Worst full year | Worst 12 months | Deepest drop | The pool's evals passed |
|---|---|---|---|---|---|
| Add-on ($98.20 an eval), each account closed after its 4th payout (your plan) | $58,958 | $37,109 | $23,265 | -$8,838 | 46.7% |
| 40% rule ($88.20), closed after the 4th payout | $46,408 | $10,854 | $1,993 | -$8,811 | 42.4% |
| Add-on, Lucid's rules: moved live at the first 5th payout | $60,898 | $38,007 | $23,079 | -$7,267 | 48.3% |
| 40% rule, moved live at the first 5th payout | $41,702 | $10,854 | $1,993 | -$8,811 | 42.9% |

With the 40% rule, closing after the 4th payout made $46,408 a year against $41,702 going live. With the add-on, going live made more, $60,898 against $58,958, with a stronger worst full year ($38,007 against $37,109); that rests on this backtest's simple model of a live account (Lucid moves you live after a 5th payout and closes every sim account), so the indicator still closes each account after its 4th payout by default. The add-on made +$12,550 a year more than the 40% rule; its worst full year was $37,109 against $10,854 (the 40% rule's 2023: +$10,854).

Other sizes (each account closed after its 4th payout; add-on / 40% rule, last 5 years): 25K $29,071 / $29,606 a year; 100K $72,377 / $60,454 a year; 150K $101,966 / $92,763 a year. 1 to 5 funded accounts with as many evals behind them (your Lucid plan's rules: the add-on, each closed after its 4th payout): 1: $12,835; 2: $25,485; 3: $36,108; 4: $45,792; 5: $58,958.

The 50% add-on at $10 an eval: +$12,550 a year against the 40% rule over the last 5 years (+$13,534 if it were free; noise band $9,332), worst full year $37,109 against $10,854; it pays for itself up to $137.46 an eval. Rule 5Y fails at $10: from Dec 20 2019 to Nov 14 2021 the difference was -$4,810 a year (that window's noise band $1,525).

**Eval options** (`options50k.py --mnq`; an eval started on every session, Lucid 50K). The wide bracket stays the best; the 08:30 news skip makes no real difference on your file (42.7% with it against 43.3% without over the last 5 years, 41.6% against 42.4% since Dec 20 2019; it is kept as a risk rule):

| Option | Last 5 years: passed / median sessions | Since Dec 20 2019 |
|---|---|---|
| default (40% rule, wide bracket, news skip) | 42.7% of 1296 / 9 | 41.6% of 1787 / 10 |
| 50% consistency add-on | 42.9% of 1295 / 8 | 41.8% of 1786 / 8 |
| medium bracket x0.75 | 37.5% of 1296 / 7 | 35.2% of 1787 / 7 |
| tight bracket x0.5 | 37.6% of 1296 / 6 | 37.9% of 1787 / 7 |
| no news skip | 43.3% of 1293 / 9 | 42.4% of 1784 / 9 |

### Your plan (`plan_search.py`): 48 monthly start dates from Dec 2019 to Nov 2023, 3 years each

Topstep 50K 5 XFAs + 5 Combines from day one (have about $11,000 ready: the most of your own money any start needed was $10,165); Lucid 50K with the add-on at $11,000 of spare cash; each new Topstep Combine 150K by the range rule at $26,000; the $15,000 car at $52,000: each step once the spare cash covers that setup's own worst fall since Dec 20 2019 (5 funded + 5 evaluations, the worst of 12 start dates, rounded up; Topstep 50K $9,000). A typical start had $276,199 of spare cash after 3 years, after every fee and the 30% tax set-aside (1 start in 10 below $192,877, worst $151,728). Of the plans needing about the same own money, 5 made a little more for a typical start, up to $287,975 (a gap of 4.3%); the plan keeps its rule of a full reserve before each step. Steps reached (months after the start, median / 9 in 10 by / latest): Add Lucid 50K (spare cash $11,000) 5.5 / 10.7 / 15.2; Topstep 150K by the range rule ($26,000) 10.1 / 14.0 / 17.3; The $15,000 car ($52,000) 14.4 / 19.2 / 21.7.

### The last 60 days on real MNQ (`export_charts.py`, `topstep_charts.py`, `mnq_real50k.py`)

Sep 9 - Nov 20 2026 (53 sessions), cut from the same file (`prep_mnq.py --cut`; each session's 14-day range from the file's own earlier sessions, `engine.adr_seed`). One funded 50K account: 77 trades, 45.5% winners, +$15,719 after $166 commission (overnight 19 trades +$2,187, pyramid 25 +$10,990, IB breakout 33 +$2,542). Evals or Combines started every session: 33 of 50 passed. 5 funded + 5 evals made +$9,446 at Lucid (add-on) and +$9,703 at Topstep in those 10 weeks, most of the time spent passing evals.

### The indicator (`indicators/onr_book.pine` and `onr_book_addon50.pine`, v2.7.3)

**Now v2.7.5** (note added Dec 2 2026): v2.7.4 (Dec 1) moved the opening drive to 0.05 ADR, and v2.7.5 (Dec 2) quotes
your files at 0.05 with new alarm bands; see *Indicator v2.7.4* below and *Your original MNQ file (Dec 2 2026)* above.
What follows describes v2.7.3 and earlier.

v2.7.3 (Nov 29 2026) changes no trading rule. It reads the S&P 500 input of the overnight signal from `CME_MINI:ES1!`, back-adjusted at each roll (`ticker.modify(sigSym, backadjustment = backadjustment.on)`), as the backtest now reads your S&P 500 futures file; `OANDA:SPX500USD`, the CFD it read until v2.7.2, still works if you set it (it has no rolls, so the setting does nothing to it). The PLAN box moves to $26,000, the plan's 150K step on the new input, and every quoted figure and the live alarm bands come from the futures rerun: `results_nqfut_5y_addon_fee8820/alarm_bands.csv`, with the ORB leg on `results_r7/v27_alarm_bands.csv`, with the overnight trade skipped `results_r7/skip_alarm_bands.csv`. Each text was rebuilt from the result files by templates that first had to reproduce v2.7.2's text exactly from the CFD-input results. Before v2.7.3:

Both editions quote the figures above, and their live alarm bands are `results_nqfut_5y_addon_fee8820/alarm_bands.csv`. v2.7 (Nov 27 2026) adds the 5-minute ORB leg from research round 7 (see "Indicator v2.7" below), on by default for Topstep 50K and 150K only; with the leg on, the alarm bands are `results_r7/v27_alarm_bands.csv`. v2.7.1 adds an optional switch to skip the overnight trade in funded and live accounts, off by default (see "Checked: two proposals" below). v2.7.2 (Nov 28 2026) makes Auto wait for the plan's 150K step: the leg starts in Topstep 50K / 150K XFAs once "PLAN: my spare cash has reached $25,000" is ticked, and its plan text quotes the rerun (see "Your plan with the ORB leg" below). v2.6.6 (Nov 25 2026) changes no rule: the commission input defaults to your $1.00 per MNQ round turn ($0.50 to enter and $0.50 to exit), and every quoted figure and the alarm bands come from the $1.00 rerun. v2.6.5 (Nov 24) changed no trade either. A check of every session in your file found three that halt early without being in the indicator's half-day list: the Good Fridays of 2021, 2023 and 2026 (Apr 2, Apr 7 and Apr 3), when the jobs report fell on Good Friday and CME traded from 18:00 ET Thursday to 09:15 ET Friday. An overnight trade cannot wait for its 09:30 exit on those mornings, so the panel now says so from the Thursday evening and an alert at 09:05 ET says to close it. The backtest exits it at 09:15, the session's last bar, and so does the indicator's own trade list. The next such Good Friday is Apr 7 2034. The one other early halt in the file, Jan 9 2025 (a national day of mourning), stopped at 09:30 ET, so its 09:30 exit still works.

### The website (v38, Nov 30 2026; `site_v38/`)

**Replaced by v39 on Dec 3 2026** (your files at drive 0.05; see *The website (v39)* above). v38 as published:

Six tabs: Overview, Your plan, Topstep, Lucid, Every year, Details. v38 keeps only what the plan and the indicator use.
It removed the research tab (rounds 7-9, F8 with them), the real-futures tab (its data table is now under Details), NQ
2017-19, the last 53 sessions, the plan's search rounds and car tables, the separate add-on tab, and the 25K, monthly,
request and one-XFA sections; 48 datasets went with them. Each of the 38 left is a result file in this folder, byte for
byte (`site_v38/datasets.json` names it; `live_rule` is `results_live_fee8820_addon10/live_summary.csv` with an id column
added). `site_v38/` holds the page as published (`index.html`, `app.js`, `onr.css`).

### Reproduce

```bash
cd backtest/onr
python3 -I prep_mnq.py MICRONASDAQ100_futures_5m_2019-12-01_2026-11-23.parquet ../../data_mnq/NQFUT.npz
python3 -I prep_mnq.py --cut ../../data_mnq/NQFUT.npz 2026-09-09 ../../data_live_mnq/MNQ_5m_60d.npz   # the last 53 sessions
cp ../../data_mnq/NQFUT.npz* ../../data_live_mnq/   # the whole file beside it: engine.adr_seed's earlier sessions
# the S&P 500 CFD input of Nov 24-27 (the first scores' lookback, and the CFD column above)
python3 -I fetch_dukascopy.py ../../data/duk_spx USA500IDXUSD 2026-11-09 2026-11-20   # the S&P past HistData's end
python3 -I prep_spx_ext.py ../../data ../../data/duk_spx ../../data_mnq/SPXUSD_ext.npz
python3 -I spx_clock.py ../../data_mnq/NQFUT.npz ../../data_mnq/SPXUSD_ext.npz ../../data_mnq/SPXUSD_clock.npz
python3 -I fetch_dukascopy.py ../../data/duk_fill USA500IDXUSD 2023-02-12 2023-08-04
python3 -I fetch_dukascopy.py ../../data/duk_fill USA500IDXUSD 2020-03-01 2020-03-31
python3 -I fetch_dukascopy.py ../../data/duk_fill USA500IDXUSD 2020-11-22 2020-12-07
python3 -I fetch_dukascopy.py ../../data/duk_fill USA500IDXUSD 2024-01-01 2024-01-19
python3 -I fetch_dukascopy.py ../../data/duk_fill USA500IDXUSD 2019-10-27 2019-11-01
python3 -I fill_spx.py ../../data_mnq/SPXUSD_clock.npz ../../data/duk_fill ../../data_mnq/NQFUT.npz ../../data_mnq/SPXUSD.npz
# the S&P 500 futures input (Nov 28): back-adjusted at its rolls, the CFD before Nov 27 2019 18:00 ET
python3 -I prep_es.py SP500_futures_5m_2019-11-29_2026-11-28.parquet ../../data_mnq/SPXUSD.npz ../../data_mnq/NQFUT.npz ../../data_es
cp ../../data_mnq/NQFUT.npz* ../../data_es/
mkdir -p ../../data_live_es && cp ../../data_live_mnq/* ../../data_live_es/ && cp ../../data_es/SPXUSD.npz* ../../data_live_es/
# the CFD history some checks replay (rounds 7-8's proposal and actual-loss checks): HistData's Nasdaq-100 CFD and the S&P CFD above
mkdir -p ../../data_cfd && cp ../../data/NSXUSD.npz ../../data_mnq/SPXUSD.npz ../../data_cfd/
# every result folder (the website's, the indicator texts' and the workbook's), in this order:
FD=../../data_es; LD=../../data_live_es; CFD=../../data_cfd
ONR_MAX_PAY=4 ONR_EVAL_FEE_50K=98.20 ONR_EVAL_CONS=0.5 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 python3 report50k.py $FD results_v23_nqfut_5y_addon 2021-11-15
ONR_MAX_PAY=4 ONR_EVAL_FEE_50K=88.20 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 python3 report50k.py $FD results_v23_nqfut_5y 2021-11-15
ONR_MAX_PAY=4 ONR_EVAL_FEE_50K=98.20 ONR_EVAL_CONS=0.5 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 python3 report50k.py $FD results_v23_nqfut_addon 2019-12-20
ONR_MAX_PAY=4 ONR_EVAL_FEE_50K=88.20 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 python3 report50k.py $FD results_v23_nqfut 2019-12-20
ONR_EVAL_FEE_50K=88.20 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 ONR_EVAL_CONS=0.5 python3 report50k.py $FD results_nqfut_addon_fee8820 2019-12-20 && python3 make_kpis.py results_nqfut_addon_fee8820 results_nqfut_addon_fee8820/kpis.csv 'Dec 20 2019 - Nov 20 2026' '2020-2025'
ONR_EVAL_FEE_50K=88.20 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 python3 report50k.py $FD results_nqfut_fee8820 2019-12-20 && python3 make_kpis.py results_nqfut_fee8820 results_nqfut_fee8820/kpis.csv 'Dec 20 2019 - Nov 20 2026' '2020-2025'
ONR_EVAL_FEE_50K=88.20 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 ONR_EVAL_CONS=0.5 python3 report50k.py $FD results_nqfut_5y_addon_fee8820 2021-11-15 && python3 make_kpis.py results_nqfut_5y_addon_fee8820 results_nqfut_5y_addon_fee8820/kpis.csv 'Nov 15 2021 - Nov 20 2026' '2022-2025'
ONR_EVAL_FEE_50K=88.20 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 python3 report50k.py $FD results_nqfut_5y_fee8820 2021-11-15 && python3 make_kpis.py results_nqfut_5y_fee8820 results_nqfut_5y_fee8820/kpis.csv 'Nov 15 2021 - Nov 20 2026' '2022-2025'
ONR_EVAL_FEE_50K=88.20 python3 futures_site.py $FD results_futsite_fee8820
ONR_EVAL_FEE_50K=88.20 python3 live50k.py $FD results_live_fee8820
ONR_EVAL_FEE_50K=88.20 ONR_ADDON_FEE_50K=10 python3 live50k.py $FD results_live_fee8820_addon10
python3 scale_sizes.py $FD - results_scale_sizes
python3 topstep_sim.py $FD - results_topstep && python3 topstep_sim.py --tables $FD - results_topstep && python3 topstep_months.py $FD - results_topstep
ONR_TS_PAYMIN=125 python3 topstep_sim.py $FD - results_topstep_paymin125 && ONR_TS_PAYMIN=125 python3 topstep_sim.py --tables $FD - results_topstep_paymin125
python3 topstep25k.py $FD - results_topstep25k
python3 topstep_why.py $FD results_topstep_why
python3 startcash.py $FD - results_startcash
ONR_EVAL_FEE_50K=88.20 python3 export_v23.py $FD results_v23_trades_fee8820
ONR_EVAL_FEE_50K=98.20 ONR_EVAL_CONS=0.5 ONR_MAX_PAY=4 ONR_ADDON_FEE_50K=10 python3 export_charts.py $LD results_v23_charts $FD results_v23_nqfut_5y_addon results_v23_nqfut_addon && python3 make_kpis.py results_v23_nqfut_5y_addon results_v23_charts/kpis.csv 'Nov 15 2021 - Nov 20 2026' '2022-2025' results_v23_charts
ONR_MAX_PAY=4 python3 site_v23.py $FD - $LD results_v23_site && ONR_MAX_PAY=4 python3 site_v23.py --fut-tables $FD results_v23_site && rm -rf results_v23_site/_fut_tmp
python3 topstep_report.py $FD results_v23_nqfut_5y_addon results_topstep_report
python3 topstep_charts.py $LD $FD results_v23_charts results_topstep_report results_topstep_site
python3 export_v23_xlsx.py results_v23_trades_fee8820/ONR_v2.3_backtest.xlsx   # then recalculate its formulas (LibreOffice)
python3 mnq_real50k.py $LD && ONR_EVAL_CONS=0.5 ONR_MAX_PAY=4 python3 mnq_real50k.py $LD
python3 plan_search.py $FD - results_plan_search && python3 budget_table.py results_plan_search
python3 topstep_sim.py $FD - /tmp/topstep_verify && python3 -c "import json; a=json.load(open('results_topstep/runs.json')); b=json.load(open('/tmp/topstep_verify/runs.json')); assert a==b; print('runs.json identical')"
python3 options50k.py --mnq $FD results_options_mnq
python3 -I research7.py selftest $FD
python3 -I research7.py screen $FD results_r7
python3 -I research7.py diag $FD results_r7
python3 -I r7_accounts.py $FD results_r7 && python3 -I r7_accounts.py $FD results_r7 --slip 1 && python3 -I r7_accounts.py book $FD results_r7 && python3 -I r7_accounts.py years $FD results_r7 && python3 -I r7_accounts.py table results_r7
python3 -I r7_v27.py $FD results_r7
python3 -I r7_skip.py $FD results_r7
python3 -I r7_ts25k.py $FD results_r7
python3 -I check_proposals.py $FD $CFD results_r7
python3 -I check_actual_loss.py $FD $CFD results_r7
# Dec 1-2, down to the k05 block's "unset ONR_OD_K": run on prep_fresh.py's rebuild (FD set to its output folder),
# which is what these result folders hold. The ones rerun on your files (FD=../../data_es) are in
# results_mnq_dec2/, with their own block in *Your original MNQ file (Dec 2 2026)* above.
python3 -I ind_k05.py $FD results_ind_k05   # indicator v2.7.4: drive 0.05 vs 0.10
ONR_OD_K=0.05 python3 -I friend_ladder7.py $FD results_friend_ladder7_k05_biztarget --fix25 --biz-target   # pocket until $2k / $3k
ONR_OD_K=0.05 python3 -I friend_ladder8.py $FD results_friend_ladder8_k05   # your plan: his order, tax, withdrawals, Tradeify
ONR_OD_K=0.05 python3 -I vol_filters.py book $FD results_vol_filters_k05     # volatility filters and the pause, one account
ONR_OD_K=0.05 python3 -I vol_filters.py ladder $FD results_vol_filters_k05   # the same on your ladder, buying pause, cash buffer
ONR_OD_K=0.05 python3 -I pauses.py book $FD results_pauses_k05              # pause triggers on the one-account paper results
ONR_OD_K=0.05 python3 -I pauses.py ladder $FD results_pauses_k05            # 80 pause rules on your ladder
ONR_OD_K=0.05 python3 -I pauses.py ladder $FD results_pauses_k05 '^funded stop \| roll (40|60|80) '   # the pick's neighbours
ONR_OD_K=0.05 python3 -I pauses.py payouts $FD results_pauses_k05           # the pick: payout rate, broke, each year
ONR_OD_K=0.05 python3 -I pauses.py pocket $FD results_pauses_k05            # pocket until the first payout vs until $2,000
ONR_OD_K=0.05 python3 -I pauses.py recent $FD results_pauses_k05            # starts from Jan 2023 on, before tax
ONR_OD_K=0.05 python3 -I pauses.py robust $FD results_pauses_k05            # sturdier versions of the pause
ONR_OD_K=0.05 python3 -I forecast.py $FD $NQ1M results_forecast_k05           # the forecast ($NQ1M: the 1-minute NQ file, Nov 2022 - Nov 2026)
ONR_OD_K=0.05 python3 -I forecast2.py $FD $NQ1M results_forecast_k05 both     # the corrected forecast, the four levers and the edge check
ONR_OD_K=0.05 python3 -I paths3.py $FD $NQ1M results_forecast_k05           # the same plan on start years 2020-2023 (four paths)
ONR_OD_K=0.05 python3 -I blind3.py $FD results_forecast_k05                  # the plan on the blind rebuild's own trades
ONR_OD_K=0.05 python3 -I blind4.py $FD results_forecast_k05                  # the same, one MNQ per account
python3 -I second_prop.py NQ1M_PARQUET results_second test && python3 -I second_prop_check.py $FD results_second  # a second prop strategy beside ONR (Dec 2 2026)
python3 -I williams_prop.py NQ1M_PARQUET results_williams test && python3 -I williams_check.py $FD results_williams  # Williams ideas against the Monday trade
python3 -I drive_sweep.py all $FD results_drive_sweep --ladder   # every opening drive setting, 0 to 0.50 (about 20 minutes on 4 cores)
python3 -I drive_sweep.py noise results_drive_sweep                 # each setting against 0.05
python3 -I drive_check.py $FD results_drive_sweep $(python3 -c "print(' '.join(f'{0.01*i:.2f}' for i in range(31)))") 0.35 0.40 0.50 > results_drive_sweep/drive_check.txt
# indicator v2.7.4's figures and alarm bands at 0.05 (-O: these scripts assert the 0.10 figures)
export ONR_OD_K=0.05
ONR_MAX_PAY=4 ONR_EVAL_FEE_50K=98.20 ONR_EVAL_CONS=0.5 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 python3 -O report50k.py $FD results_v23_nqfut_5y_addon_k05 2021-11-15
ONR_MAX_PAY=4 ONR_EVAL_FEE_50K=88.20 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 python3 -O report50k.py $FD results_v23_nqfut_5y_k05 2021-11-15
python3 -O topstep_report.py $FD results_v23_nqfut_5y_addon_k05 results_topstep_report_k05
python3 -O scale_sizes.py $FD - results_scale_sizes_k05
python3 -O topstep_sim.py $FD - results_topstep_k05 && python3 -O topstep25k.py $FD - results_topstep25k_k05
ONR_EVAL_FEE_50K=88.20 python3 -O live50k.py $FD results_live_fee8820_k05 && ONR_EVAL_FEE_50K=88.20 ONR_ADDON_FEE_50K=10 python3 -O live50k.py $FD results_live_fee8820_addon10_k05
python3 -I -O r7_v27.py $FD results_r7_k05 && python3 -I -O r7_accounts.py $FD results_r7_k05 && python3 -I -O r7_accounts.py table results_r7_k05 && python3 -I -O r7_skip.py $FD results_r7_k05
unset ONR_OD_K
python3 -I r8_actual_loss.py $FD $CFD results_r7
python3 -I plan_v27.py $FD results_plan_v27 && python3 -I budget_table.py results_plan_v27 && python3 -I plan_v27.py $FD results_plan_v27 --parity && python3 -I plan_v27.py $FD results_plan_v27 --variants && python3 -I plan_v27.py $FD results_plan_v27 --switch-budget && python3 -I plan_v27.py $FD results_plan_v27 --skip
python3 -I r9_honest.py $FD results_r9
python3 -I r9_honest.py unit $FD results_r9
python3 -I r9_honest.py theirs $FD results_r9
python3 -I r9_honest.py limits $FD results_r9
python3 -I r9_honest.py design $FD results_r9
python3 -I r9_honest.py acctlog $FD results_r9 2024-01-02
python3 -I r9_compare.py export $FD results_r9 2026-10 && python3 -I r9_compare.py readings $FD results_r9 && python3 -I r9_compare.py cutoff $FD results_r9 && python3 -I r9_compare.py dll $FD results_r9 && python3 -I r9_compare.py nights $FD results_r9 && python3 -I r9_compare.py driveib $FD results_r9 && python3 -I r9_compare.py f8 $FD results_r9 && python3 -I r9_compare.py outcomes $FD results_r9 && python3 -I r9_compare.py refusals $FD results_r9 && python3 -I r9_compare.py f8fix $FD results_r9
# NQ futures, Jan 2017 - Jun 2019 (the S&P input there is the CFD: the futures file starts in Nov 2019)
python3 -I prep_nq1m.py NASDAQ100_futures_1m_2016-12-21_2019-06-28.parquet ../../data_nq1619/NQFUT.npz
cp ../../data_nq1619/NQFUT.npz ../../data_nq1619/NQFUT_V.npz && cp ../../data_mnq/SPXUSD.npz* ../../data_nq1619/
python3 -I nq1719.py ../../data_nq1619 results_nq1719 && python3 -I nq1719.py --vs-cfd ../../data_nq1619 ../../data_cfd results_nq1719
# the website's plan, ORB-size and alarm-setting tables, and the research and NQ tables it showed until v37
# (reads results_r7, results_r9, results_plan_*, results_nq1719)
python3 -I site_r8.py results_site_r8
```

## Every opening drive setting, 0 to 0.50 (Dec 2 2026; `drive_sweep.py`, `drive_check.py` → `results_drive_sweep/`)

**Run on the rebuild, not your MNQ file** (note added Dec 2 2026). Rerun on your file in *Your original MNQ file (Dec
2 2026)* above: there 0.07 beats 0.05 in both periods, by $352 and $2,993 (t 0.06 and 0.44, inside the noise), 0.05
still gets the first payout soonest (50 days, not 47), and 0.05 stays. In *The data* below: the MNQ file was missing
only from that session's container, and the rebuild's prices are not identical to MNQ's: NQ and MNQ are separate
contracts with their own trades.

**Answer: keep 0.05.** No other setting beats it in both the tuning years (Dec 2019 - Nov 2022) and the held-out years
(Dec 2022 - Nov 2026). The best region is 0.05 to 0.08, and inside it the differences are noise. Above 0.12 results
fall off in both periods, and below 0.04 they fall too.

**The data.** Your 5-minute MNQ file from the Claude Code session is not in this container. These runs use
`prep_fresh.py`'s rebuild from your 1-minute exports of Nov 30: 492,965 5-minute bars and 1,803 sessions against the
original file's 492,923 and 1,803, the same start dates, prices identical to MNQ. On it the 0.05 and 0.10 runs repeat
`results_ind_k05` and `results_pauses_k05` to the dollar. The engine runs on 5-minute bars, and the drive is the 09:30
bar's close against the open, which is exactly what the indicator reads on a 5-minute chart.

**What was run.** 34 settings: 0 to 0.30 in steps of 0.01, then 0.35, 0.40 and 0.50, each in its own process
(`ONR_OD_K` set first, because `research7.py` fixes each day's drive side when it is built). For each: the indicator's
own funded book (a fresh Lucid 50K funded account every session, $1,200 day budget, round(700 / ADR) MNQ, overnight +
pyramid + IB, $1.00 commission); a Lucid 50K eval (50% add-on) started on every session; one account slot from every
session to the first payout (`report50k.py`'s method); and your ladder (`friend_ladder8.py`'s "his order", 30% tax,
205 starts, 36 months) with the plan's pause (funded accounts stop while the paper book's last 60 sessions are below
$0), the pause's paper book being the book at the same setting.

| Drive | Trades | Win % | PF | Net | Max DD | Worst month | Tuning net (PF, DD) | Held-out net (PF, DD) | Eval pass | First payout | Ladder 3 yrs, median / p10 / broke |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.00 | 2,754 | 37.4 | 1.30 | $151,101 | $17,154 | -$5,787 | $76,258 (1.36, $8,961) | $74,843 (1.26, $17,154) | 36.1% | 51 d, 6.0 evals | $17,535 / $3,695 / 9.8% |
| 0.02 | 2,697 | 38.5 | 1.32 | $158,054 | $16,649 | -$5,913 | $74,797 (1.36, $9,078) | $83,257 (1.29, $16,649) | 36.2% | 49 d, 5.8 evals | $149,901 / $37,615 / 2.4% |
| 0.03 | 2,677 | 38.8 | 1.32 | $156,864 | $18,332 | -$6,200 | $68,735 (1.33, $9,471) | $88,130 (1.31, $18,332) | 36.2% | 51 d, 4.8 evals | $122,859 / $5,465 / 2.9% |
| 0.04 | 2,652 | 39.4 | 1.33 | $163,041 | $18,077 | -$5,697 | $72,088 (1.35, $8,588) | $90,953 (1.33, $18,077) | 36.7% | 48 d, 4.6 evals | $229,876 / $128,182 / 0.5% |
| **0.05** | 2,621 | 40.0 | 1.36 | $171,609 | $19,311 | -$5,800 | $80,019 (1.39, $8,118) | $91,590 (1.33, $19,311) | 36.8% | 47 d, 4.5 evals | $314,428 / $198,802 / 0.0% |
| 0.06 | 2,589 | 40.2 | 1.35 | $165,945 | $20,152 | -$5,884 | $80,615 (1.40, $6,534) | $85,330 (1.31, $20,152) | 37.5% | 51 d, 4.8 evals | $240,324 / $90,501 / 2.0% |
| 0.07 | 2,553 | 40.9 | 1.36 | $167,955 | $19,087 | -$6,024 | $78,594 (1.39, $8,663) | $89,361 (1.33, $19,087) | 38.0% | 53 d, 4.9 evals | $254,882 / $124,561 / 1.0% |
| 0.08 | 2,513 | 41.5 | 1.37 | $169,586 | $19,220 | -$5,797 | $77,921 (1.39, $6,236) | $91,665 (1.35, $19,220) | 37.1% | 53 d, 4.7 evals | $159,263 / $81,287 / 4.9% |
| 0.09 | 2,478 | 41.7 | 1.34 | $158,123 | $19,757 | -$5,919 | $70,628 (1.36, $6,004) | $87,495 (1.33, $19,757) | 39.4% | 55 d, 5.4 evals | $143,947 / $51,440 / 2.9% |
| 0.10 | 2,455 | 42.3 | 1.34 | $153,051 | $21,928 | -$5,678 | $67,487 (1.35, $5,731) | $85,564 (1.33, $21,928) | 41.0% | 55 d, 4.8 evals | $141,669 / $77,604 / 4.4% |
| 0.12 | 2,393 | 42.7 | 1.32 | $143,906 | $21,193 | -$5,654 | $62,023 (1.33, $5,452) | $81,883 (1.32, $21,193) | 42.3% | 64 d, 4.7 evals | $241,265 / $147,746 / 1.5% |
| 0.15 | 2,307 | 43.2 | 1.27 | $120,069 | $17,454 | -$5,405 | $60,429 (1.33, $6,260) | $59,640 (1.24, $17,454) | 34.2% | 70 d, 5.0 evals | $79,774 / $26,064 / 2.4% |
| 0.20 | 2,219 | 43.8 | 1.23 | $98,733 | $17,817 | -$5,779 | $55,807 (1.31, $5,254) | $42,926 (1.17, $17,817) | 30.2% | 91 d, 5.8 evals | $18,493 / $1,675 / 10.7% |
| 0.25 | 2,149 | 44.6 | 1.22 | $92,152 | $16,198 | -$5,412 | $51,026 (1.29, $5,110) | $41,126 (1.17, $16,198) | 33.3% | 112 d, 6.3 evals | $9,227 / $202 / 2.9% |
| 0.30 | 2,111 | 44.6 | 1.18 | $76,242 | $15,269 | -$5,097 | $50,752 (1.29, $4,713) | $25,490 (1.11, $15,269) | 35.6% | 118 d, 5.4 evals | $2,599 / $84 / 3.4% |
| 0.50 | 2,068 | 45.1 | 1.17 | $67,665 | $13,713 | -$4,855 | $44,328 (1.25, $5,774) | $23,337 (1.10, $13,713) | 33.9% | 156 d, 6.9 evals | $82 / $60 / 4.9% |

All 34 settings are in `sweep_book.csv` (with each period and each leg), `sweep_ladder.csv` (with and without the
pause) and `sweep_vs_005.csv`.

**Picked without hindsight.** Picking on the tuning years only, the best net and the best daily Sharpe are both 0.06
($80,615, Sharpe 2.24, against 0.05's $80,019 and 2.22). On the held-out years 0.06 then makes $6,260 less than 0.05
($85,330 against $91,590). Averaged with its two neighbours, the tuning pick is 0.06 or 0.07, and neither beats 0.05
held out. 0.08 has a slightly better Sharpe than 0.05 in both periods (2.23 / 1.98 against 2.22 / 1.91) but makes
$2,098 less in tuning and $75 more held out, pays out later (53 days against 47) and does far worse on the ladder.

**Noise** (`sweep_vs_005.csv`: each setting's daily book minus 0.05's; t on monthly differences; 90% range from
resampling whole months). 0.06: tuning +$596 (t 0.20, range -$4,443 to +$5,284), held out -$6,260 (t -1.40).
0.07: -$1,425 / -$2,230 (t -0.24 / -0.39). 0.08: -$2,098 / +$75 (t -0.29 / 0.01). These are ties. 0.15: -$19,590 /
-$31,950 (t -1.64 / -1.99, both ranges below $0) and 0.20: -$24,212 / -$48,664: really worse. 0.00: -$3,761 / -$16,747.
Neighbours move a lot: 0.04 makes $7,931 less than 0.05 in tuning from only 45 changed sessions, so a single setting's
figure is not exact and nothing should be chosen on a few thousand dollars.

**Evals.** The pass rate rises with the setting up to 0.12 (36.8% at 0.05, 41.0% at 0.10, 42.3% at 0.12), because
fewer drive days means fewer pyramids. But the first payout is fastest at 0.05: a median 47 days and 4.5 evals bought
on the way, against 55 days at 0.10, 64 at 0.12 and 70 at 0.15. Passing faster matters less than paying out sooner.

**The ladder** favours 0.05 by a wide margin ($314,428 median with the pause, nobody broke; next best 0.07 at $254,882
and 0.12 at $241,265). Don't read that as proof. The ladder's steps and the pause were chosen at 0.05, so they fit it,
and the ladder swings wildly between neighbours (0.03 $122,859, 0.04 $229,876, 0.05 $314,428, 0.06 $240,324, 0.08
$159,263) because small changes early on compound. A "tuning" ladder start also runs into 2023-25, so the ladder has
no clean held-out split. The book and evals carry the decision; the ladder only shows that 0.05 is not a bad pick for
your plan.

**Checked a second way** (`drive_check.py`, `drive_check.txt`). Separate code, written apart from `engine.py` and
`account.py`, reads the 5-minute bars straight from the parquet in pandas and rebuilds the sessions, ADR, the drive,
half days, the pyramid, the IB, sizing and the day budget; only the overnight leg's trades (which the setting does not
touch) come from the engine. For all 34 settings it gives the same daily P&L as the engine on every session, to the cent,
and the same number of drive days.

**What this can't tell you.** It is one market path from 2019 to 2026; live fills, slippage and missed entries are not
in these figures (see the forecast section), and they hit every setting about equally.

## Your friend's ladder and the pause rule (Nov 30 2026; `prep_fresh.py`, `friend_ladder.py`, `pause_test.py`)

**Run on the rebuild, not your MNQ file** (note added Dec 2 2026). Your original files were not lost: they were
missing only from that session's container, and they are in this one. These Nov 30 results were not rerun on them; the
plan that replaced them is, in *Your original MNQ file (Dec 2 2026)* above.

**The data.** The folder the research ran on was lost with the session that built it, and your original files with it.
You re-exported NQ (the full-size contract; MNQ's prices) and ES in 1-minute bars, Nov 2018 - Nov 27 2026.
`prep_fresh.py` joins the parts (every overlapping minute identical), makes 5-minute bars, cuts NQ to the original MNQ
file's span (492,965 bars and 1,803 sessions against 492,923 and 1,803: the same 153 slow starts from Dec 20 2019) and
back-adjusts ES at its rolls by the gap across the roll session's open, without the S&P CFD (its sources cannot be
downloaded from the container; see the docstring). ES from Nov 2018 covers the score's lookback. On these files the
slow start without a pause ran out in 10 of 153 starts from $1,000 (12 on the originals) and 9 from $3,000 (14), and a
typical start made a little more; every comparison below is on the new files.

**The pause** (`results_pause/pause_slow_start.csv`): from the first payout, no new account and no plan step while the
spare cash made less than T over the last W sessions. Every rule with W of 20 sessions or more cut the run-outs to 0
from both amounts; at W = 10, T = -$1,500 cut none. The cheapest: W = 60 sessions, T = -$1,500, "keep 1" (paused about
9% of sessions): from $1,000 the typical year 1 / 2 / 3 made $1,597 / $12,985 / $93,216 (no pause $1,597 / $11,939 /
$90,146), total after 4 years $275,666 against $298,524; from $3,000, $6,828 / $79,379 / $129,205 (no pause $6,828 /
$89,449 / $128,855), after 4 years $382,917 against $417,238. Tighter rules pause more and
cost far more (T = $0 pauses 14-46% of sessions). Every run-out here came in one of two dry spells: early 2024 for all
10 from $1,000 (starts of Feb-Nov 2022, 15-24 months in), early 2021 and early 2024 for $3,000. So the starts are not
independent tests: any rule that pauses through those two spells "fixes" them, and the best W and T are a fit to them.

**The friend's ladder** (`results_friend_ladder/pause_summary.csv`, `pause_runs.csv`; 205 starts, 36 months, "thin"
reading): typical year 1 / 2 / 3 made $3,688 / $63,437 / $128,834 at 1 eval a month (middle half $835-9,507 /
$20,709-100,847 / $71,249-217,494), $5,664 / $70,379 / $126,387 at 2, $9,468 / $70,794 / $109,803 at 3. Fell back
below -$250 after the first payout, having been back to $0 or more: 19.0%, 15.6%, 18.0% of starts (at 1 a month, 30 of
the 39 in Feb-May 2022; at 2 and 3 a month more spread out, early 2022 and mid-2023 to early 2024 the most). Ran out and had to start over from your pocket at least once (nothing open and less than an eval's
price): 73%, 67%, 65%, usually around month 7, and cheap (paid in before the first payout: typically $252 / $402 / $604,
at most $755 / $1,509 / $2,264). "Reserve first" restarts in almost every start: with $3,000 kept back from the first payout on, the business
cannot buy anything until it has $3,000, so you keep paying in. The pause does not pay on the ladder: the best (60 sessions below $0, 1 a
month) cuts the fall-backs to 10.7% from 19.0%, but the weaker quarter of starts makes less over 3 years ($106,671
against $136,279); the other rules cost more for less.

## Indicator v2.7.4: the opening drive at 0.05 ADR (Dec 1 2026; `ind_k05.py` → `results_ind_k05/`, `report50k.py` → `results_ind_k*_5y`, `results_ind_k*_full`)

**Its figures come from the rebuild** (note added Dec 2 2026). The rule change stands. v2.7.5 quotes the same results
rerun on your files (*Your original MNQ file (Dec 2 2026)* above); every figure below is the rebuild's.

`indicators/onr_book.pine` v2.7.4 changes one rule: the 09:35 opening drive fires when the first 5 minutes move at least
0.05 ADR (was 0.10). That one threshold drives the eval's trigger 2, the funded pyramid and the IB's with-the-drive side,
as `engine.OD_K` does in the backtest. The ORB leg already used 0.05, so it now trades only on drive days, always with
the IB on the drive's side, and copies with and without it always agree. Since the evening of Dec 1 every figure the
indicator quotes and its live alarm bands are rerun at 0.05 (folders `*_k05`, run with `python3 -O` because those scripts
assert reproduction of the 0.10 figures), and `onr_book_addon50.pine` is at 0.05 too. Not rerun, and marked "drive 0.10"
in the tooltips: the eval width and news-skip pass rates. The CFD-input checks of the ORB leg were not rerun.

At 0.05, last 5 years (Nov 15 2021 - Nov 20 2026), S&P 500 futures input, 5 funded + 5 evals, net a year (worst full year):

| Account | 0.10 | 0.05 |
|---|---|---|
| Lucid 50K, 40% rule, close after the 4th payout | $46,408 (+$10,854) | $70,405 (+$47,968) |
| Lucid 50K, add-on | $58,958 (+$37,109) | $67,533 (+$45,974) |
| Lucid 25K / 100K / 150K, 40% rule | $29,606 / $60,454 / $92,763 | $32,826 / $81,992 / $113,724 |
| Lucid 25K / 100K / 150K, add-on | $29,071 / $72,377 / $101,966 | $33,744 / $80,287 / $98,737 |
| Lucid 50K going live (40% / add-on) | $41,702 / $60,898 | $69,595 / $68,079 |
| Topstep 25K Labs, Standard / Consistency | $31,538 / $29,856 | $26,064 / $31,178 |
| Topstep 50K / 100K / 150K, Standard | $71,651 / $101,620 / $155,324 | $83,135 / $110,564 / $182,101 |
| Topstep 50K / 100K / 150K, Consistency | $37,618 / $47,657 / $78,840 | $38,138 / $54,491 / $81,262 |
| Topstep 50K / 150K with the ORB leg | $85.4k / $183.8k | $98,884 / $239,393 |
| Topstep 25K / 100K with the ORB leg | $31.5k / $152.2k | $33,362 / $156,777 |
| Lucid 50K with the ORB leg (40% / add-on) | $52,825 / $56,135 | $63,559 / $59,927 |

Lucid 50K evals: pass rate 42.7% → 38.7% (add-on 42.9% → 37.0%), first payout a median 61 → 46 days (55 → 45). At 0.05
the add-on no longer pays for itself ($2.9k a year less, inside the noise). Alarm bands (one 50K funded account, median /
5th / 1st percentile after 250 sessions): $20,017 / +$2,551 / -$4,352 → $23,477 / +$5,289 / -$1,868.

The indicator's own funded book (one Lucid 50K funded account every session, the ORB leg off, MNQ futures file with the
S&P 500 futures input, $1.00 commission), both thresholds on this container's rebuilt data (the 0.10 run gives 1,783
trades over the last 5 years against the published 1,779):

| Drive | Trades | Win % | Profit factor | Net | Max drawdown | Tuning Dec 2019 - Nov 2022 | Held out Dec 2022 - Nov 2026 |
|---|---|---|---|---|---|---|---|
| 0.10 | 2,455 | 42.3% | 1.34 | $153,051 | $21,928 | $67,487, PF 1.35, DD $5,731 | $85,564, PF 1.33, DD $21,928 |
| 0.05 | 2,621 | 40.0% | 1.36 | $171,609 | $19,311 | $80,019, PF 1.39, DD $8,118 | $91,590, PF 1.33, DD $19,311 |

By year, net at 0.10 → 0.05: 2020 $23,016 → $23,728; 2021 $22,242 → $27,299; 2022 $25,659 → $32,568; 2023 $7,336 →
$11,956; 2024 $28,603 → $29,079; 2025 $17,755 → $17,285; 2026 (to Nov 20) $27,055 → $28,310. The pyramid goes from 739
trades (PF 1.66, $77,150) to 1,108 (PF 1.54, $98,703); the IB from 1,122 ($58,757) to 919 ($55,763); the overnight leg
is unchanged. Evals (50K, add-on consistency, every session since Dec 20 2019): pass rate 41.0% → 36.8%, but a pass
takes a median 6 sessions instead of 8 and the first payout comes a median 47 days after the first eval instead of 55
(4.51 evals bought on the way instead of 4.85).

## His ladder at his pace (Dec 1 2026; `friend_ladder7.py` → `results_friend_ladder7_*`)

**Run on the rebuild, not your MNQ file** (note added Dec 2 2026). Not rerun.

**His numbers, as you passed them on:** since switching the drive to 0.05 ADR, about 1% of starts restart; he buys one
eval every 7 trading days (about 3 a month) for the plan's first 9 months, paid from his own pocket the whole 9 months
whatever the payouts do; his cost to the first payout averages about $500; the business never goes below $0 after it.
"His way": for the first 9 months your pocket buys one Lucid 25K every 7 trading days, the business buys no Lucid eval
(payouts pay only for the ladder's other steps: Topstep, the 50K and 150K steps) and cannot restart; from month 9,
`friend_ladder.py`'s thin ladder as before. A restart is as in `friend_ladder.py`: nothing trading and nothing the
rules can buy. "Broke" counts only the restarts with less than a Lucid 25K's price ($50.30) in the business; the others
had money that the 50K / 150K steps' keep-$3,000 / $5,400 rule would not spend. 205 starts, 36 months, drive at 0.05:

| | Cost to first payout: mean, median (middle half) | Your pocket over 3 years, typical | Business below $0 after the first payout | Restarted: any, broke | Typical year 1 / 2 / 3, 3-year total |
|---|---|---|---|---|---|
| His way | $424, $352 ($201-553) | $1,408 | 4.9% | 30.7%, **2.0%** | $10,777 / $124,918 / $159,914, $338,337 |
| Pocket only to the first payout, then the business, 7 days for 9 months | $424, $352 | $1,006 | 51.7% | 71.7%, 13.7% | $6,978 / $110,146 / $153,404, $330,558 |
| One eval a month (as before) | $242, $201 | $453 | 51.2% | 80.0%, 17.1% | $5,127 / $98,472 / $146,888, $268,402 |

**His numbers hold on his way of paying.** His ~$500 (a mean of $424) and his ~1% (2.0% of starts ever run the
business below one eval's price) both fit. Two things made our earlier 72% look so different. Paying the evals from the
pocket for 9 months leaves every payout in the business, so it rarely goes below $0 (4.9%). And most of the remaining
"restarts" (29% of starts, nearly all at 9-15 months, just after the pocket stops) are the model's rule, not a lack of
money: at the 50K stage the ladder buys only while $3,000 stays on hand, so with nothing open and under $3,098 it
stops, where he would simply buy a 25K. The price of his way is the pocket: about $1,400 over the 9 months (27 evals),
against $350 to the first payout. His way with the drive at 0.10 (`results_friend_ladder7_k10/`): broke 4.9%, below
$0 10.2%, $250,520 in 3 years, so the switch to 0.05 does help him. With his funded accounts skipping the overnight
trade, at 0.05 (`results_friend_ladder7_k05_skipon/`): broke 0.5%, below $0 2.0%, but $303,550 in 3 years.

**His "$300-600" version, with the 50K step fixed** (`--fix25` → `results_friend_ladder7_k05_fix25/`). The fix: at the
50K and 150K steps, when the business is under the $3,000 / $5,400 it keeps on hand, it buys a 25K under the 25K rules
instead of nothing, so a restart there means really out of money. "Payouts pay": as his way, but once the business has
$90 it pays the 7-day Lucid 25K itself and the pocket fills only the gaps. Broke = restarted with under $50.30 and
nothing trading. Drive at 0.05, 205 starts:

| | Pocket over 3 years: median, p90, max | Below $0 after the first payout | Broke restarts | 3-year total, typical |
|---|---|---|---|---|
| His way (pocket pays all 9 months) | $1,408, $1,408, $2,213 | 5.9% | **1.5%** | $343,955 |
| Payouts pay, pocket fills gaps (9 months) | **$453**, $1,107, $2,113 | 14.1% | **5.9%** | $341,960 |
| Pocket to first payout, then the business | $704, $1,740, $2,565 | 53.7% | 13.7% | $333,144 |

**The $300-600 version is not as safe as ~1%.** It does cost what he says (a typical $453 from the pocket), but
letting the early payouts buy the evals drains the business just when it is thinnest: about 6% of starts go broke,
four times his way's 1.5%, and 14% dip below $0. The extra ~$950 from the pocket in his way is what buys the ~1%.

**Pocket pays until the business has $2,000 / $3,000** (`--fix25 --biz-target` → `results_friend_ladder7_k05_biztarget/`).
As his way until the business cash first reaches $2,000 (or $3,000) after the first payout; from then on the business
pays the 7-day Lucid 25K when it has $90, and the pocket fills only the gaps (still the first 9 months only):

| | Pocket over 3 years: median, p90, max | Below $0 after the first payout | Broke restarts | 3-year total, typical |
|---|---|---|---|---|
| Pocket until the business has $2,000 | $855, $1,408, $2,213 | 8.3% | **1.5%** | $342,201 |
| Pocket until the business has $3,000 | $1,056, $1,408, $2,213 | 8.3% | 2.0% | $340,981 |

**$2,000 is the best of the four.** It goes broke as rarely as his way (1.5%) for about $550 less from the pocket in a
typical start, the same worst case ($2,213), and about $1,750 less over 3 years (0.5%). $3,000 costs the pocket more and
is no safer.

## The opening drive at 0.05 ADR (Dec 1 2026; `ONR_OD_K=0.05`, results in the `_k05` folders)

**Run on the rebuild, not your MNQ file** (note added Dec 2 2026). "The indicator still uses 0.10" was true that
afternoon; v2.7.4 moved it to 0.05 the same day. The start-plan figures here were not rerun; the one-account book and
the drive are, in *Your original MNQ file (Dec 2 2026)* above.

**The change.** You asked to replace the opening drive's 0.10 ADR threshold (the 09:30-09:35 move the pyramid needs,
and the IB's with-the-drive side) with 0.05, because 0.10 was chosen with the out-of-sample years in view; 0.05 is
ONR-B's blind choice (round 9). `engine.OD_K` now reads it from the environment variable `ONR_OD_K` (default 0.10, so
every published figure still reproduces; checked on the start plan). Nothing else of ONR-B is taken. At 0.05 the drive
trades on 1,310 of the 1,803 sessions instead of 866. The indicator still uses 0.10.

**Rerun at 0.05** (`ladder_search.py` rounds 1-3 as before, plus round 4, more start money, and round 5, his ladder
with a floor, both added after round 3 found no plan that kept every start in money; `friend_ladder.py --pause`;
`pause_test.py`; the held-out check; `start_money.py`). 205 starts unless noted:

| | Out of money | Typical year 1 / 2 / 3 | 3-year total: median, p25, p10 |
|---|---|---|---|
| His ladder (restarts) at 0.10 | restarted 73% | $3,688 / $63,437 / $128,834 | $205,245, $136,279, $90,080 |
| His ladder (restarts) at 0.05 | restarted 80% | $5,127 / $98,472 / $146,888 | $268,402, $192,289, $122,177 |
| Your start plan ($1,000, careful to $2,000) at 0.10 | 0 | $2,997 / $63,587 / $126,156 | $194,175, $131,883, $5,874 |
| The same at 0.05 | 4 | $3,600 / $31,342 / $118,998 | $177,017, $111,004, $78,586 |
| $1,250, careful to $3,000, floor $500, Topstep at $3,000, at 0.05 | 0 | $3,501 / $49,273 / $123,898 | $183,618, $128,098, $89,039 |
| $2,000, careful to $2,000, same, at 0.05 | 0 | $3,499 / $85,827 / $133,600 | $226,634, $155,229, $93,223 |

- **At 0.05 your $1,000 start plan runs out** in 4 starts (Aug 5 - Aug 26 2020): 19 Lucid 25K evaluations, all $1,000,
  without a payout. No plan of rounds 1-3 kept every start in money. $1,250 is the least that did (round 4): it buys 24;
  the worst start needed 23 ($1,106.60, $143 left), a typical one 6 ($302), first payout at about 1.9 months.
- **His ladder with only a floor still runs out** (round 5: 5-8 of 205 at every start amount from $1,000 to $2,000 and
  floors of $500-$1,000), so the careful start is still what keeps every start in money.
- **Tradeify at $15,000 falls apart on the held-out starts at 0.05** (typical 3-year total about $15,000 for most
  versions), though it led on the tuning starts. Not recommended at 0.05.
- **Held out** (`results_ladder_search_k05/heldout.csv`): every careful plan without Tradeify above ran out 0 times in
  the 52 held-out starts. The tuning starts made more at 0.05 and the held-out starts less (the $1,250 plan $224,690
  against $177,322; at 0.10 the start plan $182,273 against $287,543), which fits 0.10 having been chosen with
  2024-26 in view.
- **The slow start at 0.05** (153 starts, $1,000; `results_pause_k05/`): without a pause 4 ran out (10 at 0.10),
  typical year 1 / 2 / 3 $1,891 / $48,847 / $79,614. The published pause (60 sessions below -$1,500, keep 1) now
  leaves 1 out; 60 sessions below -$500 keeps all in ($1,891 / $54,678 / $64,934, 15% of sessions paused).

## Your plan (Dec 1 2026, evening): his order, your pocket until the business has $2,000 (`friend_ladder8.py` → `results_friend_ladder8_k05/`)

**Run on the rebuild, not your MNQ file** (note added Dec 2 2026). Rerun on your file in *Your original MNQ file (Dec
2 2026)* above: his order with 30% tax makes a typical $248,259 in 3 years there (weakest tenth $131,596, 1.0% broke),
against $334,856 ($194,330, 1.5%) here.

This replaces the $1,000 start plan below. Opening drive 0.05 ADR (indicator v2.7.4), the 50K fix, every account on the
indicator's defaults, 90% of each payout to you, then 30% of that set aside for tax; "made" is what the business's cash
grew by after that. 205 starts every 5 sessions, Dec 2019 - Nov 2023, 36 months each.

1. **Months 0-9: one Lucid 25K eval ($50.30) every 7 trading days.** Your pocket pays for them until the business's
   cash first reaches $2,000 (typically month 5); from then on the business pays, and the pocket only when the
   business is under $90.
2. **His order, with our triggers** ("5 open" = 5 accounts of that firm at its current size, evals and funded together):
   Topstep 25K ($75, at most 5 a month) once Lucid has 5 open (typically month 4.9); Lucid's new evals 50K once Topstep
   has 5 open and the cash is $3,000 (7.4); Topstep 50K once Lucid has 5 open at 50K and $3,000 (9.3); Lucid 150K once
   Topstep has 5 open at 50K and $5,400 (10.8); Topstep 150K once Lucid has 5 open at 150K and $5,400 (12.3). Each firm
   5 funded + 5 evals once Topstep has 5 open; at most 20 accounts at once (10 funded).
3. **Buying rule:** at 25K the business buys when $90 is there (Lucid) or $500 stays after the price (Topstep); at 50K
   $3,000 stays after the price, at 150K $5,400; when that blocks, it buys that firm's 25K instead.
4. **Out of money:** nothing open anywhere and nothing affordable: the pocket starts again (one Lucid 25K every 7
   trading days until the next payout).

| Version | Pocket: typical, p90, max | Broke / any restart | Years 1 / 2 / 3, typical | 3 years: typical, weak tenth |
|---|---|---|---|---|
| His order, 30% tax | $855, $1,408, $2,264 | 1.5% / 6.8% | $8,642 / $125,855 / $159,921 | $334,856, $194,330 |
| + Tradeify from month 12 | $855, $1,408, $2,364 | 3.4% / 16.1% | $8,533 / $161,297 / $220,761 | $436,890, $164,450 |
| His order, 38% tax | $855, $1,408, $2,062 | 2.4% / 9.3% | $6,596 / $102,262 / $135,603 | $271,561, $148,100 |
| + Tradeify from month 12, 38% tax | $956, $1,610, $2,716 | 7.3% / 19.0% | $6,596 / $115,448 / $176,824 | $326,824, $97,665 |

Before tax (30% case): $520,991 over 3 years typically, from $681,779 of payouts; evals cost $102,359.

**Held-out starts** (Dec 2022 - Nov 2023, 52 starts, whose third years run into 2026): his order made a typical
$231,142 (weak tenth $116,557) and 5.8% went broke, against $356,932 and 0% on the 153 earlier starts. With Tradeify:
$296,312, 9.6% broke. Tradeify raises the typical income and makes the bad starts worse: left out of the plan for now.

**Cash in the business** (his order, 30% tax, nothing taken out), months from the start, typical (1 start in 10 later
than): $15,000 at 12.6 (18.8); $30,000 at 15.3 (20.5); $50,000 at 17.2 (25.5); $100,000 at 22.1 (28.4).

**Taking money out once** (X, the first time the cash reaches X + $5,400, so a 150K's cushion stays): broke stays 1.5%
in every case. Taken typically at month 14.1 ($15k), 15.8 ($30k), 18.0 ($50k), 22.3 ($100k). The 3-year business
cash plus what was taken: $301,315 / $288,601 / $328,241 / $328,241, against $334,856 taking nothing; a withdrawal
during the 150K build-up (month 14-16) costs more than one after it.

**Running 20-30 accounts: copier and bot rules** (pages read Dec 1 2026; the firms can change them):
- Lucid: "Automated trading systems and trade copiers are permitted"; you carry any software error. No HFT, no
  hedging across your own or other firms' accounts (ES against NQ counts). 10 accounts per household, at most 5 funded
  (Lucid's own help pages as quoted by two other sites; its terms page didn't load).
- Topstep: a trade copier across your own funded accounts is allowed ("up to $750K buying power"), at most 5 funded.
  Bots are allowed through the TopstepX API ($29 a month), not on live funded accounts, and "All trading activity
  must originate from your personal device. The use of VPS, VPNs, and remote servers is prohibited". Banned: coordinated
  trading with others, hedging across accounts, stacking, "Excessive purchases of Trading Combines or Resets".
- Tradeify (funded trader agreement, Oct 2026): copying your own trades across your own accounts is allowed as far
  as the help center allows (their blog says 5 accounts with Tradovate's Group Trading); bots only if you can prove you
  own them and they aren't HFT; "using it across multiple firms is against Tradeify's policy"; at most 5 funded per
  person and household; no opposing positions across any firm.
- So: one copier per firm, run on your own computer, every account trading the same direction. Sizes differ (25K,
  50K, 150K), so each account needs its own contract multiplier. Tradeify's same-bot-across-firms line is the one
  that clashes with running his order on three firms.

## Pauses, looked at more closely (Dec 1 2026, night; `pauses.py` → `results_pauses_k05/`)

**Run on the rebuild, not your MNQ file** (note added Dec 2 2026). `pauses.py book`, `payouts`, `recent` and `robust`,
and `forecast2.py`'s forecast with every entry on time, with and without the pause, are rerun on your files in *Your
original MNQ file (Dec 2 2026)* above. There the forecast's 3-year median is $89,021 with the pause and $183,183
without it, and the pause is out of the plan. `pauses.py ladder` and `pocket`, `forecast.py`, `levers.py`, the
late-night layer and the Dec 2 additions below (`paths3.py`, `blind3.py`, `blind4.py`) are not rerun.

Signal: the one-account book (the indicator's own trades) is tracked on paper every session. 80 rules on your ladder
("his order", 205 starts): triggers on the last 10/20/60 sessions' paper P&L (with a normal or a fast restart on the
first paper winning day), 3/4/5 losing days in a row, or a fall from the paper peak; and what a pause does: every
account stops, only the funded accounts stop (evaluations keep going), funded accounts trade half size, or either stop
only while Lucid is still at 25K. Worst drop = the business cash's largest fall from its high (after tax and eval costs).

**Pick: funded accounts sit out while the last 60 sessions are below $0 on paper; evaluations keep going.**

| | none | funded accounts pause (60 sessions, $0) |
|---|---|---|
| 3 years, typical, 2019-2022 starts / 2023 starts | $356,932 / $231,142 | $326,523 / $266,232 |
| 3 years, weakest tenth | $225,917 / $116,557 | $189,257 / $219,522 |
| broke, 2023 starts (the 3 named starts) | 5.8% (all 3) | 0% (none) |
| worst drop of the business cash, typical | $25,803 / $23,894 | $19,569 / $13,870 |
| worst month, typical | -$8,192 / -$8,653 | -$7,734 / -$7,505 |

- How it was chosen: the 60-session rule was picked on the 2019-2022 sessions of the one-account test above, before
  any ladder run. The pick rule fixed for this pass (the smallest worst drop on the 2019-2022 starts within 10% of
  their income) chose a 20-session, -$2,000 funded pause instead, and that one failed on the 2023 starts (33% broke,
  $144,538 typical). Faster triggers move the ladder onto a different path every time, so their 2023 results swing
  from far better to far worse; they can't be trusted.
- Its neighbours hold up: funded pauses on 40, 60 or 80 sessions at $0, -$1,000 or -$2,000 left 0% of the 2023 starts
  broke in 7 of 9 versions (`ladder_summary_neighbours.csv`), at 0-8% less on the 2019-2022 starts. Only the $0
  versions also cut the worst drop.
- Half size instead of a stop, losing-day streaks, and pausing only before the 50K step don't help: the 50K-only pause
  saves broke starts but leaves the later drops as they are; streaks cut the 2023 drops but cost income on 2019-2022.
- Costs: the 2019-2022 starts make about 8% less and their weakest tenth about $37,000 less; the funded accounts sit
  out about one session in seven.

Payouts, going broke and each year (`pauses.py payouts` → `payout_summary.csv`; all 205 starts / the 2023 starts;
"before tax" = your 90% share; "after tax" = the business's cash after the set-aside and every eval cost; each year's
median is on its own, so the three don't add up to the 3-year median):

| | none, 30% | pause, 30% | none, 38% | pause, 38% |
|---|---|---|---|---|
| funded accounts that reach a payout | 59% / 53% | 67% / 66% | 59% / 53% | 67% / 66% |
| payouts per funded account | 1.39 / 1.12 | 1.52 / 1.44 | 1.40 / 1.12 | 1.51 / 1.41 |
| broke | 1.5% / 5.8% | 0% / 0% | 2.4% / 5.8% | 0% / 0% |
| year 1, before / after tax | $16,646 / $8,642 | $17,041 / $9,839 | $16,933 / $6,596 | $18,104 / $8,047 |
| year 2, before / after tax | $197,846 / $125,855 | $189,205 / $123,296 | $183,995 / $102,262 | $185,933 / $104,247 |
| year 3, before / after tax | $250,117 / $159,921 | $233,283 / $146,929 | $246,106 / $135,603 | $232,341 / $123,982 |
| 3 years, before / after tax | $520,991 / $334,856 | $486,455 / $314,428 | $504,156 / $271,561 | $481,262 / $265,576 |
| 3 years after tax, weakest tenth | $194,330 | $198,802 | $148,100 | $158,203 |
| 2023 starts: 3 years before / after tax | $371,930 / $231,142 | $417,856 / $266,232 | $362,452 / $190,586 | $387,168 / $210,364 |

A funded account that trades pays out about once a month either way (1.0-1.1 a funded month); the median start
collects about 7 payouts a month across its accounts.

Your pocket only until the first payout (then the payouts fund everything) against until the business has $2,000
(`pauses.py pocket` → `pocket_summary.csv`; 30% tax; all 205 starts / the 2023 starts; pocket = all your own money in,
restarts included):

| | broke | pocket, median / 1 in 10 | 3 years after tax, median / weakest tenth |
|---|---|---|---|
| until $2,000 | 1.5% / 5.8% | $855 / $1,408 | $334,856 / $194,330 |
| until $2,000, pause | 0% / 0% | $805 / $1,408 | $314,428 / $198,802 |
| until the first payout | 7.8% / 26.9% | $402 / $1,056 | $334,132 / $168,497 |
| until the first payout, pause | 3.4% / 9.6% | $352 / $956 | $313,513 / $188,485 |

Stopping at the first payout saves about $450 of pocket money and leaves the business too thin: one losing stretch
right after the first payout and it can't buy the next eval.

**Only the starts from Jan 2023 on, before tax** (`pauses.py recent` → `recent_summary.csv`; 201 starts Jan 2023 - Nov
2026; a year counts only where the data covers it: 152 starts have year 1, 100 year 2, 48 all 3 years; before tax =
the 90% share minus every eval and fee):

| | no pause | pause |
|---|---|---|
| year 1, typical / weakest tenth | $14,733 / $1,598 | $15,860 / $2,620 |
| year 1 under $1,000 | 6.6% | 5.9% |
| year 2 | $160,514 / $66,700 | $183,945 / $154,218 |
| year 3 | $202,858 / $138,584 | $203,124 / $158,234 |
| 3 years (48 starts) | $365,713 / $200,025 | $422,480 / $345,484 |
| broke (152 starts) | 1.3% (Apr, May 2023 starts) | 1.3% (Feb, Mar 2025 starts) |
| funded accounts with a payout | 52.4% | 62.0% |
| $15k / $30k / $50k / $100k, month typical | 14.3 / 16.5 / 17.6 / 21.0 | 13.0 / 14.4 / 16.4 / 17.7 |

These years are not cleanly out of sample: 0.10 was set with them in view (0.05 was a blind choice), and pausing only
the funded accounts was chosen after the 2023 starts' results were seen (the 60-session threshold itself was picked on
2019-2022).

**Sturdier versions of the 60-session pause** (`pauses.py robust` → `robust_summary.csv`; funded accounts only, before
tax; every start Dec 2019 - Nov 2026; 2019-2022 = 153 starts with 3 years, 2023-2026 = 152 with year 1, 48 with 3 years):

| rule | 3 years, 2019-2022: typical / weak tenth | 3 years, 2023-2026 | broke 2023-2026 | worst drop, typical 2019-22 / 2023-26 |
|---|---|---|---|---|
| no pause | $551,441 / $370,853 | $365,713 / $200,025 | 1.3% | $25,803 / $23,894 |
| 60 sessions below $0 | $506,087 / $309,891 | $422,480 / $345,484 | 1.3% | $19,569 / $13,870 |
| 2 of 40/60/80 below $0 | $539,160 / $343,767 | $390,790 / $317,373 | 0.7% | $17,514 / $23,894 |
| average of 40/60/80 below $0 | $543,035 / $351,404 | $399,258 / $314,145 | 0.7% | $14,468 / $23,894 |
| any of 40/60/80 below $0 | $500,113 / $330,727 | $348,376 / $259,199 | 0% | $19,729 / $13,189 |
| all of 40/60/80 below $0 | $554,378 / $367,828 | $377,217 / $273,855 | 0.7% | $14,636 / $23,894 |
| 60, restart above $1,000 | $502,008 / $305,275 | $383,238 / $315,729 | 0.7% | $22,215 / $24,447 |
| 60, restart above $2,000 | $524,342 / $338,162 | $312,808 / $227,945 | 0% | $21,845 / $19,364 |
| 60, restart after 5 sessions above $0 | $490,611 / $125,652 | $202,270 / $145,773 | 2.6% | $22,309 / $24,447 |

No version beats the plain rule on every measure. The vote and the average give up less in 2019-2022 and keep most of
the 2023-2026 gain, and each saves one of the two 2025 broke starts, but they don't cut the 2023-2026 worst drop the
way the plain rule did. Slower restarts are worse. Every row here was tried on the same seven years, so picking the
best-looking one is itself fitting to them.

**A forecast, not a stress test** (`forecast.py` → `results_forecast_k05/`; his order, the funded pause, pocket until
$2,000, starts from Jan 2023, before tax). Each layer that separates live from the backtest is put in:

- **Fills:** 1 tick against you on every market and stop fill, every account, on top of the $1.00 round turn.
- **Late entries:** the 18:10 ET entry within 10 seconds, except on a random 1-25 signal nights a year (a new count
  each calendar year), 1 or 5 minutes late at the real 1-minute MNQ price.
- **Edge shrinking:** a charge on every contract entered of 0%, 30% or 50% (weights 0.2 / 0.5 / 0.3) of the 2023-2026
  average result per contract after costs ($18.22 at 1 MNQ). 30% is the drop McLean and Pontiff (2016) found out of
  sample, 50% the haircut Harvey and Liu (2015) suggest for a searched backtest. The paper results behind the pause
  carry the same charge.
- **Firm rules:** with weight 1/3, eval and monthly prices 25% higher and payout caps 25% lower.

Twelve runs (3 x 2 settings, 2 draws of late nights each) are pooled by weight:

| | most likely (median) | 80% range | mean |
|---|---|---|---|
| year 1 | $4,701 | $0 - $20,373 | $8,273 |
| year 2 | $29,171 | $3,277 - $125,918 | $49,370 |
| year 3 | $67,866 | $782 - $150,434 | $69,875 |
| 3 years | $98,883 | $10,623 - $283,317 | $130,154 |

8.7% of starts go broke at least once (1.3% in the backtest). The years' medians don't add up to the 3 years' median.
One at a time from the middle setting (1 tick, 30% shrink, rules as now; 3 years median $147,432): the backtest is
$422,480; the edge as backtested $257,260, shrinking by 50% $18,890; tighter rules $33,982; 2 ticks a fill $125,346;
never late $141,156 and 25 nights a year 5 minutes late $144,207. The edge is what moves it most, then the firms'
rules; late entries don't move it beyond the noise. The range is narrower than it should be: the 48 three-year starts
overlap on the same four years, and the weights are judgment, not data.

**The forecast taken apart and corrected** (Dec 2 2026; `forecast2.py` → `results_forecast_k05/forecast2_*.csv`,
`levers2_*.csv`, `edge_check2.csv`; every session from Jan 2023 is a start: 242 with 3 years, 758 with a year 1;
before tax). The $98,883 above was too low. What was wrong with it:

- **The edge cut came from the wrong evidence.** 30% (weight 0.5) and 50% (weight 0.3) were taken from studies of
  published return patterns. This strategy has its own record: the blind rebuild (only the 0.05 drive threshold was
  picked blind) made 79-93% of the as-built daily Sharpe in 2024-2026, and as built, 2024-2026 made more a day than the
  years before. That supports a cut of about 15%, not 30-50%. It does not support "no cut": only the drive threshold
  is blind; the overnight threshold and the pyramid are as built. Now: 0%, 15% or 30% with weights 0.25 / 0.5 / 0.25,
  charged on the result per contract before fills ($19.77), so it doesn't hit eval sizes (the old charge did, a small
  extra bias).
- **Firm tightening was mixed in** at weight 1/3 with a size (25%) that had no evidence behind it. It is now a
  separate test, not part of the forecast.
- **Fills were 1 tick; 0.75 is now used** as a middle estimate (there are no live fill records; 0.5 and 1 tick give
  the same answer within noise). Only every 5th start was used; now every one.

Checked and found right: an independent rewrite of the overnight trade matched the engine on all 636 trades at 0 and
1 tick (1 tick costs $0.88 a trade at 1 MNQ, charged once; targets get none; stops are not slipped twice); the before-tax
sum is 0.9 x payouts - every eval and monthly fee + own money, checked on rows; Topstep monthly fees are in. Late
entries cost little: 1 and 5 minutes late, the price had moved 0.78 and 1.14 points in the trade's direction on average over 326 nights,
so away from you, about $2 a contract (corrected Dec 23 2026: this said "your way" and "cost nothing"). The morning trades are different, see round 64.
Not checkable: real fills (there are no live fill records), and whether the edge holds.

Step by step (3-year median):

| step | 3 years | payouts per funded account |
|---|---|---|
| backtest | $421,902 | 1.42 |
| + 0.75 tick fills | $349,082 | 1.21 |
| + late nights (two draws) | $300,068 / $315,822 | 1.13 / 1.22 |
| + 15% edge cut (two draws) | $223,630 / $192,180 | 0.82 / 0.79 |
| instead a 30% edge cut | $28,428 / $32,588 | 0.53 / 0.57 |

The effects compound through payouts per funded account, not through passing: about 0.40 funded per eval in every
row. A smaller edge leaves fewer accounts reaching the payout line, and the ladder buys fewer evals with less cash.
Near-identical runs differ by 10-15% (two late-night draws, or never late at $197,696), so that is the noise;
the five fifths of the starts agree within 2%.

Corrected forecast (the three edge cuts pooled by weight, two late-night draws each):

| | most likely (median) | 80% range | mean |
|---|---|---|---|
| year 1 | $9,787 | $517 - $47,404 | $16,755 |
| year 2 | $61,738 | $11,111 - $152,294 | $76,672 |
| year 3 | $90,619 | $8,556 - $170,266 | $88,820 |
| 3 years | $207,881 | $23,136 - $329,085 | $185,616 |

0.3% of starts go broke. The answer splits by the edge: about $300k if it holds, about $210k at a 15% cut, about $30k
at 30%. The $250-300k from the other estimate is what you get with no edge cut at all ($255,755 at 1 tick, $300-316k at
0.75 tick).

The four levers (each against the matching run above):

- **Bot entry plus limit orders** (a limit at the signal bar's close fills only if the next 5-minute bar trades a tick
  through; a filled entry saves the slip; 51 overnight and 26 drive entries missed): $265,975 / $252,280 / $122,218 at
  a 0 / 15 / 30% cut. It costs a little when the edge holds (the missed entries cost more than the saved slip) and
  helps more the thinner the edge. Pooled: $232,365 (80% range $94,838 - $362,921), year 1 $8,678, year 2 $109,306, year 3
  $120,105; 1.3% broke.
- **Cheaper evals:** Lucid's 30% code is already in the prices. Topstep partner codes run 20% off the first month
  (bigger ones are rare and seasonal). At 20% off: $316,405 / $245,149 / $29,323, inside the noise.
- **All together:** $280,942 / $260,449 / $135,315; pooled $245,392 (80% range $105,998 - $375,257), year 1 $9,379,
  year 2 $114,363, year 3 $126,197; 1.3% broke.
- **A firm tightens** (prices 25% up, payout caps 25% down, 15% cut): only Lucid $210,248 (2.6% broke), only Topstep
  $217,036, both $172,469 (4.4% broke). Moving to Tradeify instead is much worse ($52,254 and $57,904, 46% broke when
  Lucid's slot moves), so keep buying the firm that tightened unless its rules break the ladder outright.
- **An early edge check on paper:** sessions are too noisy ($72 a session on average against a $732 spread). After
  40-60 paper sessions the weights on 0 / 15 / 30% barely move from 0.25 / 0.5 / 0.25, even if paper is flat. After a
  year (250 sessions) flat paper moves them to 0.14 / 0.48 / 0.37 (3 years $124,197). So 2-3 months of paper can't
  confirm or rule out the edge; the 60-session pause is what protects the funded accounts in the meantime.

**One history or several?** (Dec 2 2026; `paths3.py` → `results_forecast_k05/paths3_*.csv`; before tax.) All 242
three-year starts above begin in 2023 (the data ends Nov 2026), so they ride one market path, 2023-2026, and their
80% range is about when in 2023 you start, not about the market. The strategy's own year-to-year results show how much
a path can differ: per contract entered (1 MNQ, $1.00 round turn, no slippage) 2020 $9.86, 2021 $13.60, 2022 $24.11,
2023 $4.95, 2024 $23.32, 2025 $16.99, 2026 $34.86. The same corrected plan (0.75 tick, the funded pause, the edge cut
as a share of each window's own result per contract) on every session of each start year:

| starts in | 3 years at 0% / 15% / 30% cut | pooled (0.25 / 0.5 / 0.25) | first start of the year, 15% cut |
|---|---|---|---|
| 2020 | $570,833 / $408,108 / $347,690 | $412,410 | $289,653 |
| 2021 | $398,971 / $213,244 / $93,426 | $213,246 | $191,255 |
| 2022 | $350,893 / $270,882 / $94,934 | $243,961 | $223,109 |
| 2023 | $300,068 / $223,630 / $28,428 | $222,632 | $104,747 |

The 2023 path (the only one outside the years the strategy was built on) is the weakest of the four, and its first
start (Jan 3 2023, into the weakest year) is the weakest single start. All four paths pooled: year 1 $9,533, year 2
$99,522, year 3 $141,766, 3 years $274,897 (80% range $59,528 - $474,858), 1.8% broke. So the overlapping starts did
not inflate the median; they hid how much the result depends on the path. 2020-2022 are in sample, so the pooled
figure leans high; the 2023 figure ($208k-$223k) stays the central estimate, with a range closer to $60k - $450k.

**The plan on the blind rebuild's own trades** (Dec 2 2026; `blind3.py` → `results_forecast_k05/blind3_*.csv`; before
tax). Instead of as built minus a cut, every funded account trades round 9's honest blind rebuild (settings re-chosen
before 2024, ONR's IB; evaluations as built, as in round 9), with its own paper results driving the pause (350 paused
sessions against 243 as built) and 0.75 tick a fill. Check first: the same account class with the as-built legs and no
slip gives exactly forecast2's backtest ($421,902, year 3 $209,846, 243 paused sessions).

| starts in | year 1 | year 2 | year 3 | 3 years (80% range) | year 3 after 30% |
|---|---|---|---|---|---|
| 2020 | $12,973 | $56,611 | $140,893 | $242,464 ($139,573 - $345,184) | $98,625 |
| 2021 | $8,136 | $93,401 | $11,161 | $111,283 ($27,138 - $224,435) | $7,813 |
| 2022 | $5,737 | $7,542 | $108,410 | $130,917 ($23,093 - $179,972) | $75,887 |
| 2023 | $1,122 | $36,183 | $83,309 | $150,871 ($56,023 - $243,842) | $58,316 |
| all four | $5,447 | $23,786 | $83,954 | $146,052 ($30,023 - $306,085) | $58,768 |

Without slippage the 2023 starts make $209,216. Per contract the blind book is as good as built (1 MNQ a leg, drive
0.05 in both, 2024-26: $63.25 a day at a daily Sharpe of 0.140 against $51.11 and 0.143), and one fresh 50K account a
session made about the same in 2023-26 ($89,635 against $86,630). But its wider stops make its days swing more ($866
a day against $732), so fewer funded accounts reach a payout (44% against 63% as built at 0.75 tick) and the ladder
makes less. The blind rebuild keeping 80-95% of the edge per contract does not carry over to the prop plan.

## Volatility filters, a drawdown pause and a cash buffer (Dec 1 2026, night; `vol_filters.py` → `results_vol_filters_k05/`)

**Run on the rebuild, not your MNQ file** (note added Dec 2 2026). Not rerun.

Asked: can a bad stretch be seen coming and sat out? Every threshold below was picked on the sessions before Dec 2022
only; the Dec 2022 - Nov 2026 sessions (and the 52 ladder starts after Dec 2022, which hold all 3 broke starts) were
looked at once, afterwards. No VIX or VXN file is in the data, so volatility is measured from the NQ futures bars
(ADR against its year median, 10-session realized volatility against its median, last 5 sessions' range against the
last 60, yesterday's range against ADR), each from sessions before the day only.

**Pick: no volatility filter. The one thing that works out of sample is a pause on the strategy's own paper results,
and it is worth it on one account but not across the ladder.**

One 50K funded account (the indicator's book, 0.05), held-out sessions:

| rule (picked on 2019-2022) | net | worst drop | worst month | worst 20 sessions | longest losing days | sessions traded |
|---|---|---|---|---|---|---|
| none | $91,590 | $19,311 | -$5,800 | -$5,926 | 9 | 96% |
| skip when yesterday's range < 0.6 or > 1.75 ADR | $79,982 | $17,124 | -$4,495 | -$5,891 | 8 | 79% |
| half size on the same days | $72,183 | $15,801 | -$4,531 | -$4,966 | 9 | 96% |
| pause: no live trade while the last 60 sessions are down on paper | $80,567 | $9,305 | -$4,406 | -$4,707 | 9 | 83% |

- Volatility does not sort the days: the calmest and the wildest fifth of days were the best in 2019-2022, while in
  2023-2026 the wildest fifth by ADR was one of the worst (`book_quintiles.csv`). A filter fitted to one stretch
  misreads the next.
- The pause holds up: every 40- and 60-session version of it cut the held-out worst drop by 43-69% at about the same
  net (`book_grid.csv`), so it is not one lucky setting. Paper results keep being tracked while paused (the indicator's
  marks still print), and live trading resumes when the last 60 sessions are back above $0.

Your ladder (`friend_ladder8.py` "his order", 30% tax, 205 starts):

| rule | broke, held-out starts | the 3 broke starts | 3-year median, tuning / held-out starts |
|---|---|---|---|
| none | 5.8% | all 3 broke | $356,932 / $231,142 |
| volatility skip (above), no account trades | 17.3% | 1 broke | $207,538 / $162,456 |
| the 60-session pause, no account trades | 1.9% | none | $309,165 / $113,302 |
| no buying while the cash fell over 60 sessions | 0% | none | $260,484 / $62,034 |
| no buying while it fell more than $500 over 60 sessions | 1.9% | 1 broke | $262,730 / $84,818 |
| cash buffer $5k / $8k before the 50K / 150K steps | 5.8% | all 3 broke | $351,306 / $232,000 |
| cash buffer $8k / $12k | 5.8% | all 3 broke | $346,662 / $221,042 |

- The buffer changes nothing for going broke: the 3 broke starts run out at the 25K stage, before any step-up.
- Every rule that saves the 3 broke starts costs far more than they lose: a broke start costs your pocket a restart
  (one Lucid 25K every 7 sessions, $1,408 typical for a held-out start), while the pause or the buying stop delays the
  whole ladder's growth and cuts the held-out 3-year median by $120,000 or more.
- Full grid of buying pauses (W 10/20/40/60 sessions, T $0/-$500/-$1,500) in `ladder_summary.csv`.

## Your start plan (Dec 1 2026; replaced the same evening by the plan above; `ladder_search.py`, `start_money.py`)

**Run on the rebuild, not your MNQ file** (note added Dec 2 2026). Not rerun. It was replaced the same evening by your
plan, which is rerun on your file in *Your original MNQ file (Dec 2 2026)* above.

You chose the plan found in *His income without his restarts* below as your start plan, in place of the slow start.
It was modelled as `friend_ladder.py` models his ladder: every account trades the indicator's defaults, 90% of each
payout to you. The full plan's later steps (the Lucid 50K add-on at $11,000, the Topstep 150K step at $26,000, the ORB
leg) are not in this model, and the indicator's plan tooltips still describe them.

**The $1,000: a pot for the business.** Keep it apart from your own money (a separate bank account or sub-account), so
every rule below can be read off one balance. Nothing else goes in, ever. Only the business's fees come out of it,
and the business's payouts go into it.

1. **Before the first payout it buys one thing: Lucid 25K evaluations (40% rule), $50.30 each,** one-off, with no
   activation or monthly fee in the model. Keep one open at a time. When it fails, buy the next from the pot.
2. **It covers 19 of them** (19 × $50.30 = $955.70). On the 205 starts the first payout came after a typical 6
   evaluations ($302 spent), at about 2.5 months. 90% of starts needed 13 or fewer ($654); the worst needed all 19
   ($955.70, $44 left) and was paid at 9.2 months. So no start ran out, but the worst came within one evaluation.
   If the pot ever falls below $50.30 with nothing open, you are out of money: that is the point where his ladder
   pays in again, and where you decide whether to.
3. **Each payout:** of what reaches you (90% of the payout), put 30% aside for tax somewhere else, and the rest (63%
   of the payout) into the pot. Every cash rule below counts the pot only, never the tax money.
4. **Until the pot reaches $2,000,** keep buying one Lucid 25K at a time, and nothing else.
5. **From $2,000:** up to 5 Lucid accounts (5 funded and 5 evaluations once 5 Topstep accounts are open). Buy only
   while $500 stays in the pot after the price. If every Lucid account has ended, one may still be bought below that.
6. **From $3,000:** Topstep 25K ($75, at most 5 a month) joins, with the same $500 rule. Once Topstep is on and the
   pot is at $3,000, new evaluations are 50K (Lucid $98.20, Topstep $95 a month), bought only while $3,000 stays in
   the pot; from $5,400, 150K (Lucid $226.10 assumed, Topstep $229 a month), while $5,400 stays.

The model never takes money out of the pot: the incomes quoted are what the pot grew by after the tax set-aside.
Taking some out was not tested, and taking it out before the pot is past its steps would slow them.

| 153 starts, Dec 2019 - Nov 2022 | Out of money | Typical year 1 / 2 / 3 | Typical 3-year total |
|---|---|---|---|
| This plan | 0 | $3,272 / $49,910 / $108,059 | $182,273 |
| Slow start, with the pause (60 sessions below -$1,500) | 0 | $1,597 / $12,985 / $93,216 | $109,013 |
| Slow start, no pause | 10 | $1,597 / $11,939 / $90,146 | $99,002 |

## His income without his restarts (Dec 1 2026; `ladder_search.py` → `results_ladder_search/`)

**Run on the rebuild, not your MNQ file** (note added Dec 2 2026). Not rerun.

**The question.** Can a ladder match your friend's income (above, 1 eval a month: typical year 1 / 2 / 3 $3,688 /
$63,437 / $128,834, 3-year total $205,245, restarted from your pocket in 73% of starts) without ever needing more of
your money, using up to three firms (Lucid, Topstep, Tradeify)? Each plan starts with one amount, put in once; "out of
money" is nothing open anywhere and the cash below every 25K price (his restart). 250 plans in three rounds on his 205
starts (36 months each). The plans are compared on the 153 starts of Dec 2019 - Nov 2022 only, then checked on the 52
starts of Dec 2022 - Nov 2023 (`heldout.csv`), which were not used to choose them.

**Tradeify Select** (help.tradeify.co, "Select Evaluation Accounts", read Nov 30 2026; the payout page would not open
from the container, so the Flex payout details are from five rule summaries that agree; see the docstring): one-off
evaluation $109 / $165 / $369 at 25K / 50K / 150K (list prices), target $1,500 at 25K, $1,000 maximum loss on the
end-of-day balance, 40% best-day rule, a payout every 5 winning days, at most $1,250 at 25K, 90% to you. On one account
it is about Lucid's (passes 32% of starts against 36%, typical funded payout $1,084 against $1,238) at twice the price.
Not modelled: its discretionary move to a live account.

**What decides it.**
- Run-outs come from buying too much before the business has a cushion: almost all in months 4-7, when several
  evaluations fail together. Every account trades the same signals, so a bad day hits all of them at once.
- His ladder on a fixed $1,000 ran out in 29 of 205 starts. Floors of $250 / $500 (cash kept back after each purchase)
  cut that to 24 / 22. Adding Tradeify early made it far worse (116-181 out): more accounts that fail together, and
  each firm's "keep one trading" drains the cash.
- The fix is a careful start: one Lucid 25K evaluation open at a time until the first payout lifts the cash to a set
  amount. With 2 or 3 open at once, 32 or more ran out. A $500 start ran out 40 times in every variant: $1,000 is the
  smallest that works.

**The plan chosen on the tuning starts** ("$1000, careful to $2,000, floor $500, Topstep at $3,000"):
1. Put in $1,000 once.
2. One Lucid 25K evaluation at a time until the cash reaches $2,000 after the first payout.
3. Then buy only while $500 stays spare after the price; if every Lucid account has ended, one may still be bought.
4. Topstep 25K joins once the cash reaches $3,000; 50K evaluations from $3,000 (keep $3,000), 150K from $5,400.

| 205 starts, 36 months | Out of money | Year 1 | Year 2 | Year 3 | 3-year total: median, p25, p10 |
|---|---|---|---|---|---|
| His ladder (restarts from your pocket) | restarted 73% | $3,688 | $63,437 | $128,834 | $205,245, $136,279, $90,080 |
| His ladder on $1,000 once | 29 | $4,491 | $73,696 | $117,589 | $231,943, $158,770, -$973 |
| Chosen plan | 0 | $2,997 | $63,587 | $126,156 | $194,175, $131,883, $5,874 |
| Three firms: careful to $3,000, Tradeify at $15,000 | 0 | $2,763 | $44,452 | $143,798 | $255,749, $121,641, $35,130 |

Middle half, chosen plan: $691-4,559 / $4,147-94,426 / $70,067-181,465 (his $835-9,507 / $20,709-100,847 /
$71,249-217,494). The chosen plan's floor does not matter ($250, $500 and $750 all 0 out); "careful to $1,500" with a
$750 floor also had 0 out, but with a $250 floor it ran out 11 times, so it sits on an edge. Tradeify joining at
$6,000 cash made less ($115-149k); Topstep at $4,000 made less than at $3,000.

**Held out** (52 starts, Dec 2022 - Nov 2023): the chosen plan ran out 0 times (his ladder on $1,000 once: 5) and made
a typical $287,543 in 3 years against his ladder's $391,938 on $1,000 once; the three-firm plan 0 out, $446,232. These
starts ran through the strong 2024-2025 market, so every plan made more than on the tuning starts; being careful costs
the most there.

**Caveats.** His restarts are cheap (typically $252 of your money in all), so his ladder's weak starts recover on
fresh money; the chosen plan's weakest tenth made under $6,000 in 3 years. The starts overlap, so the 205 are far
fewer independent tests; the run-outs all came in a few dry spells. Tradeify at list prices; Lucid and Topstep as in
`friend_ladder.py`.

## Real S&P 500 futures: the research rechecked (Nov 28 2026)

Every pool, plan and decision of rounds 7 to 9 was rerun on the S&P 500 futures input (`prep_es.py`, see *Your MNQ file and real S&P 500 futures* above), with nothing else changed: the same scripts, settings, start dates, noise bands (rebuilt on the new input) and pre-registered rules. The sections after this one give each round as it was first published, on the S&P 500 CFD input; their result folders now hold the futures reruns, and the CFD figures are in git history (commit `3297aba`). Every decision below is the same rule applied to both inputs.

| Question (rule) | CFD input | S&P 500 futures input | The indicator |
|---|---|---|---|
| Round 7: the 5-minute ORB as a 4th funded leg, Topstep 50K (rule 5Y) | PASS: $73,075 -> $90,515 (worst full year +$47,523 -> +$43,264; 1 tick $67,891 -> $89,892) | PASS: $71,651 -> $85,410 (worst full year +$39,333 -> +$40,297; 1 tick $70,189 -> $78,423) | on (Auto) |
| Round 7: the 5-minute ORB as a 4th funded leg, Topstep 150K (rule 5Y) | PASS: $136,013 -> $185,383 (worst full year +$41,061 -> +$140,283; 1 tick $135,613 -> $189,889) | PASS: $155,324 -> $183,808 (worst full year +$21,399 -> +$93,461; 1 tick $158,278 -> $162,687) | on (Auto) |
| The same, Topstep 100K | fail: $122,070 -> $141,350 (worst full year +$94,944 -> +$59,366; 1 tick $109,530 -> $129,487) | PASS: $101,620 -> $152,182 (worst full year +$48,521 -> +$69,912; 1 tick $91,133 -> $124,064) | off |
| The same, Topstep 25K | PASS: $32,201 -> $35,782 (worst full year +$10,091 -> +$14,746; 1 tick $31,334 -> $30,559) | fail: $31,538 -> $31,469 (worst full year +$7,104 -> +$12,498; 1 tick $28,836 -> $27,890) | off |
| The same, Lucid 50K, 40% rule | PASS: $55,669 -> $55,223 | fail: $46,408 -> $52,825 | off |
| The same, Lucid 50K, add-on | PASS: $58,262 -> $62,313 | fail: $58,958 -> $56,135 | off |
| Round 7: the change that passes rule 5Y in all three account types | the ORB leg added (F1) only | F8 (volatility breakout) in place of the overnight trade only (withdrawn Nov 30 2026: see the correction at the top) | not adopted (below) |
| v2.7.1: skip the funded overnight trade, 5 + 5 pools (rule 5Y) | fail in all 4 (Topstep 50K $73,075 -> $69,742; Lucid 40% $55,669 -> $57,013; Lucid add-on $58,262 -> $53,831; Topstep 50K with the ORB $90,515 -> $93,065) | fail in all 4 (Topstep 50K $71,651 -> $70,630; Lucid 40% $46,408 -> $54,137; Lucid add-on $58,958 -> $56,295; Topstep 50K with the ORB $85,410 -> $94,366) | off (a switch) |
| Round 8: charge the overnight trade only its actual loss (pre-registered rule) | not adopted: Topstep 50K + ORB fail, Topstep 150K + ORB PASS, Lucid 50K add-on PASS, Lucid 50K 40% fail | not adopted: Topstep 50K + ORB PASS, Topstep 150K + ORB PASS, Lucid 50K add-on fail, Lucid 50K 40% fail | unchanged |
| Round 9: skip the funded overnight trade on the blind rebuild (rule 5Y) | skipping fails in all 3 (Topstep 50K $79,283 -> $79,097; Lucid 50K add-on $59,500 -> $43,593; Lucid 25K $26,793 -> $24,081) | skipping fails in all 3 (Topstep 50K $76,561 -> $79,097; Lucid 50K add-on $57,938 -> $43,515; Lucid 25K $28,108 -> $24,091) | keep it (default) |
| Your plan's steps (each setup's worst fall, rounded up) | Lucid 50K $11,000, Topstep 150K $25,000, the car $51,000 | Lucid 50K $11,000, Topstep 150K $26,000, the car $52,000 | PLAN box at $26,000 |

Round 7's choice for Auto holds: the leg passes at Topstep 50K and 150K on both inputs, and every other size or firm fails on at least one of them. Topstep 100K now passes on futures but failed on the CFD, Topstep 25K and both Lucid pools now fail, so Auto keeps the leg to Topstep 50K and 150K. At 150K its gain at 1 tick of slippage is small on futures ($158,278 -> $162,687 a year). Round 8 is still not adopted and round 9 still keeps the overnight trade. The noise bands, rebuilt from the 8 placebo runs on the new input, are wider for the Lucid pools (40% rule $3,040 -> $9,332 a year; add-on $3,251 -> $6,548).

**Withdrawn Nov 30 2026** (F8's entry was wrong; see the correction at the top). As first run: round 7's F8 (a volatility breakout: stop orders at the open plus and minus 0.2 times Crabel's stretch until 13:00, stop 0.25 ADR) in place of the overnight trade is now the one change that passes in all three account types; on the CFD input it failed with the Lucid add-on (its worst full year fell by $7,183 against a noise band of $3,094). At Topstep 50K it passed on both inputs: $105,242 a year on futures against $71,651 for the book and $85,410 with the ORB leg ($105,534, $73,075 and $90,515 on the CFD), with a worst full year of $34,346 against $39,333. It is not adopted: dropping the overnight trade for F8 is a bigger change than anything round 7 put in the indicator, F8 is not in the indicator, and a verdict that flips with the S&P input needs a test of its own, written down before it is run. Your NQ export of 2017 - Jun 2019, which no decision used, is below.

**Your plan with the ORB leg (v2.7.2's Auto waits for the 150K step).** The full plan, 48 monthly starts, 3 years (typical / worst start):

| Version | CFD input | Futures input |
|---|---|---|
| Without the ORB leg | $259,137 / $167,620 | $276,199 / $151,728 |
| ORB leg from day one | $310,621 / $214,791 | $290,925 / $196,244 |
| ORB leg from the 150K step (v2.7.2) | $313,381 / $223,013 | $297,956 / $161,601 |

The slow start (153 starts every 5 sessions from Dec 2019 to Nov 2022, $1,000 and never more; one Lucid 25K eval at a time, Topstep 1 + 1 at $3,000, 2 + 2 at $5,000, 5 + 5 at $9,000, then the plan's steps): starts that ran out of money, and the typical total after 4 years:

| Version | CFD input | Futures input |
|---|---|---|
| Without the ORB leg | 2 ran out, all between Feb 12 and Feb 14 2024; $285,452 | 12 ran out, all between Feb 12 and Feb 24 2024; $228,327 |
| ORB leg from day one (150K at its own amount) | 21 ran out, all between Feb 12 and Mar 4 2024; $250,207 | 6 ran out, all between Mar 2 and Apr 4 2024; $254,880 |
| ORB leg from day one (the plan's amounts) | 21 ran out, all between Feb 12 and Mar 4 2024; $250,207 | 0 ran out; $238,820 |
| ORB leg from the 150K step (v2.7.2) | 2 ran out, all between Feb 12 and Feb 14 2024; $322,035 | 12 ran out, all between Feb 12 and Feb 24 2024; $264,294 |

On the CFD, the leg from day one ran out of money in 21 slow starts against 2 without it, which is why v2.7.2 waits. On futures it ran out in 6 against 12. Waiting for the 150K step ran out exactly as often as no leg on both inputs (a start that runs out never reaches the step), and made the most for a typical start in the full plan on both, so Auto still waits. A start without the leg now runs out more often (12 of 153 against 2): the starts of Sep 10 2021 - Nov 5 2021 and May 17 2022 - Jun 14 2022, all out of money between Feb 12 and Feb 24 2024.

**Keeping or skipping the funded overnight trade in your plan** (v2.7.2 as built, `plan_v27.py --skip`):

| | CFD input: keep / skip | Futures input: keep / skip |
|---|---|---|
| Full plan, typical 3 years | $313,381 / $263,530 | $297,956 / $281,431 |
| Full plan, worst start | $223,013 / $137,466 | $161,601 / $179,422 |
| Full plan, worst 12 months | $30,567 / $755 | $23,933 / $44,438 |
| Slow start from $1,000: ran out of 153 | 2 / 15 | 12 / 0 |
| Slow start from $1,000: typical after 4 years | $322,035 / $165,418 | $264,294 / $219,566 |
| Slow start from $3,000: ran out of 153 | 3 / 3 | 14 / 3 |
| Slow start from $3,000: typical after 4 years | $455,740 / $326,767 | $359,716 / $343,901 |
| $500, one Lucid 25K eval at a time: ran out within 24 months | 51.2% / 60.0% | 53.2% / 66.8% |
| $1,000, the same | 25.4% / 45.9% | 31.2% / 51.2% |

On the CFD, keeping it was better in every row. On futures the picture is mixed: keeping it makes more for a typical start, and the $500 / $1,000 Lucid 25K starts run out less often with it, but skipping it gave the full plan a better worst start and worst 12 months, and the slow start from $1,000 never ran out without it. The research's rule (rule 5Y in the 5 + 5 pools) fails for skipping on both inputs, so the default stays: the overnight trade is kept, and v2.7.1's switch lets you skip it.

## NQ futures before your MNQ file: Jan 2017 - Jun 2019 (Nov 28 2026; `prep_nq1m.py`, `nq1719.py`)

Your `NASDAQ100_futures_1m_2016-12-21_2019-06-28.parquet`: NQ's front contract in 1-minute bars from 2016-12-20 18:00 to 2019-06-28 16:59 ET (869,140 minutes, 649 sessions), made into 5-minute bars (176,221) with the checks `prep_mnq.py` makes (New York time from UTC, sorted on the grid, every price on the 0.25 tick, high and low around open and close, nothing in the 17:00-18:00 halt; two sessions open late: 2018-04-29 18:30:00, 2019-02-26 22:45:00). MNQ did not trade before May 2019; NQ is the same index, and every leg here is traded as MNQ at $2 a point with $1.00 a round turn, sized as the indicator sizes it. The S&P input of the overnight score is the S&P 500 CFD (your futures file starts in Nov 2019). Nothing was tuned on these years, which the earlier research covered only on the CFD; nothing covers Jul 1 - Nov 29 2019.

**Each funded leg at 1 MNQ** (no account rules; t on each trade's result over its planned risk):

| Leg | 2017 | 2018 | Jan - Jun 2019 | 2017 - Jun 2019: trades, $, $ a trade, t, years up |
|---|---|---|---|---|
| Overnight trade (as built, stop 0.5 ADR) | -$226 (69) | +$42 (96) | -$418 (39) | 204, -$602, -$3, t -1.66, 1 of 3 |
| 09:35 pyramid | +$357 (117) | +$770 (114) | +$753 (52) | 283, +$1,881, +$7, t 1.65, 3 of 3 |
| IB breakout | +$493 (177) | +$640 (210) | +$231 (90) | 477, +$1,364, +$3, t 0.68, 3 of 3 |
| 5-minute ORB (round 7's F1) | +$504 (165) | +$878 (187) | +$238 (93) | 445, +$1,619, +$4, t 1.88, 3 of 3 |
| Volatility breakout (round 7's F8) | +$476 (186) | +$4,120 (191) | +$266 (98) | 475, +$4,862, +$10, t 2.78, 3 of 3 |

**Against the CFD on the same sessions** (`--vs-cfd`: the same functions on NQ futures and on HistData's Nasdaq-100 CFD in 5-minute bars, the same S&P input): the overnight trade 204 trades on futures and 199 on the CFD, 199 the same way and 0 opposite, -$602 against -$565 at 1 MNQ; the ORB 437 and 441 trades, 419 the same way, +0.285R a trade on futures against +0.375R on the CFD (2017: +0.291 / +0.395; 2018: +0.371 / +0.452; Jan - Jun 2019: +0.108 / +0.180). The CFD was a fair stand-in for the overnight trade; it flattered the ORB a little.

**5 funded + 5 evals**, 12 start dates every 5 sessions from Jan 3 2017, run to Jun 28 2019 (net to you a year; the worst full year is 2017 or 2018; with and without the funded overnight trade, and with round 7's F8 in its place; Topstep also with the ORB leg):

| Account | Keep | Skip | Keep + ORB | Skip + ORB | F8 for the overnight trade |
|---|---|---|---|---|---|
| Topstep 50K (Standard, No Activation Fee path) | $32,050 (worst +$22,803) | $26,850 (worst +$21,308) | $35,696 (worst +$35,214) | $43,690 (worst +$31,455) | $60,855 (worst +$29,788) |
| Lucid 50K, add-on, closed after the 4th payout | $38,979 (worst +$38,857) | $39,869 (worst +$43,176) |  |  | $46,099 (worst +$43,632) |
| Lucid 50K, 40% rule, the same | $43,598 (worst +$42,242) | $39,647 (worst +$42,203) |  |  | $52,933 (worst +$45,254) |
| Lucid 25K, 40% rule, the same | $21,772 (worst +$21,960) | $23,207 (worst +$25,717) |  |  | $28,222 (worst +$27,308) |

The overnight trade lost money at 1 MNQ in 2017 and Jan - Jun 2019 on NQ futures, as it did on the CFD, while the 09:35 pyramid, the IB breakout and the ORB leg made money over the window. Every pool's worst full year was positive. Keeping or skipping the overnight trade split by account (Topstep 50K, Lucid 50K 40% made more with it; the Lucid 50K add-on, Lucid 25K without it), and at Topstep with the ORB leg skipping it made +$7,994 a year. These years were not part of any rule or decision, so they change none; over the last 5 years the pre-registered tests decide against skipping (above).

As first run, with the wrong F8 entry (see the correction at the top): F8 alone made +$4,862 at 1 MNQ over 475 trades (t 2.78, 3 of 3 periods up), 85% of it in 2018. In place of the overnight trade it made more in every pool: Topstep 50K $60,855 a year against $32,050 as built; the Lucid 50K add-on $46,099 a year against $38,979 as built; Lucid 50K 40% $52,933 a year against $43,598 as built; Lucid 25K $28,222 a year against $21,772 as built. Its worst full year was better in every pool, and its deepest drop was deeper at Topstep 50K, the Lucid 50K add-on and Lucid 50K 40%. These years agree with the result above; they are one more window, reported and not used for a decision.

## Research round 7 (Nov 27 2026): published strategies on your MNQ file

*As first published, on the S&P 500 CFD input (Nov 27-28 2026). The result folders named here now hold the rerun on your S&P 500 futures, the decisions on both inputs are compared in* Real S&P 500 futures: the research rechecked *above, and this section's own figures are in git history (commit `3297aba`).*

The question: do published strategies, from papers, websites and trading practice, work better than the ONR book or
alongside it, on your MNQ file? Every configuration and indicator mix was tested.

**Files:**
- `PREREG_R7.md`: the plan, committed before any result, with two addenda written before the results they cover.
- `research7.py`: the strategies, the screen and the controls.
- `r7_accounts.py`: the prop-account test.
- `results_r7/`: every number below. `net_adr_1tick.npy` and `all_configs.json` are rebuilt by `research7.py screen`.

### What was tested

- **Strategies:** 13 families, 1,556 configurations, from:
  - academic papers: Zarattini, Aziz & Barbon 2024 (noise area); Zarattini & Aziz 2023 (5-minute ORB on QQQ; VWAP);
    Gao et al. 2018 and Baltussen et al. 2021 (last half-hour momentum); Lucca & Moench 2015 (pre-FOMC);
    Lakonishok & Smidt 1988 and Ariel 1990 (turn of month, pre-holiday); Boyarchenko et al. 2023 (overnight drift);
  - classic trading books: Crabel 1990 (ORB, NR4/NR7, the stretch); Williams (volatility breakout); Connors (RSI(2));
    Pagonidis (IBS);
  - trading practice: gap fades, the Globex range, ICT's Silver Bullet, and 402 configurations of 5-minute indicators
    and mixes of them (EMA, MACD, RSI, Bollinger, Donchian, Supertrend, Keltner, ADX and VWAP filters).
  - A 2026 study of 14 signal families on 5-minute MNQ (Mesfin) and independent replications of the ORB and VWAP
    papers were read to avoid known traps.
- **Execution, stricter than the book's own backtests:**
  - decisions on closed bars, market orders at the next bar's open;
  - $1.00 a round turn plus 1 tick of slippage on every market and stop fill;
  - targets need a 1-tick trade-through, and the stop wins a bar with both;
  - prices across sessions adjusted for the 17 contract rolls.
- **Checks before any result:**
  - in the same harness, the book's three legs reproduce the engine trade for trade;
  - hand-made bars pass through every fill rule;
  - a look-ahead test cut the data mid-session at 7 moments: all 3,679 entries made before each cut were identical.
    This test caught and fixed one bug: a VWAP filter compared adjusted closes with an unadjusted VWAP.
- **Choosing and judging:**
  - Each family's configuration was picked on Dec 2019 - Dec 2022 only.
  - It was judged once on Jan 2023 - Nov 2026 by five tests: t >= 2; at least 3 of 4 years positive; better than 95%
    of 400 random-side (or random-day) copies; still positive at 2 ticks a fill; at least 30 trades.

### The strategies, out of sample (Jan 2023 - Nov 20 2026, 1 MNQ a trade, after all costs)

| | Family (source) | Configuration picked on 2019-2022 | Design t | Trades | t | $ at 1 MNQ | Years + | Verdict |
|---|---|---|---|---|---|---|---|---|
| F1 | ORB, first-candle direction (Zarattini & Aziz) | the first 5 minutes' direction, stop 0.10 ADR, target 10R, a move of at least 0.05 ADR | 3.11 | 742 | 2.20 | $9,238 | 4 of 4 | **passes** |
| F2 | ORB breakout orders (Crabel) | 15-minute range, orders until 11:00, stop at the other side, target 2R, after an NR4 day | 3.26 | 238 | 0.82 | $1,192 | 2 | fails |
| F3 | Noise area (Zarattini, Aziz & Barbon) | 21-day bands x 1.5, checked every 30 minutes, gap-adjusted, flips at the opposite band | 3.12 | 367 | 2.97 | $20,268 | 4 of 4 | **passes** |
| F4 | Last-hour momentum (Gao et al.; Baltussen et al.) | 10:00-15:00 direction traded 15:00-16:00 | 3.05 | 968 | -1.44 | -$5,716 | 1 | fails |
| F5 | VWAP (Zarattini & Aziz) | VWAP trend from 10:00, checked every 30 minutes, 0.1 ADR band | 3.56 | 979 | 0.92 | $5,136 | 3 | fails |
| F6 | Opening gap | fade gaps of 0.1 ADR or more at 09:30, stop 0.25 ADR, out by 11:00 | 1.82 | 804 | 0.52 | $785 | 2 | fails |
| F7 | Overnight (Globex) range | stop orders beyond the overnight high/low until 11:00, stop 0.5 ADR, target 2R | 1.19 | 847 | 1.51 | $11,171 | 4 | fails (t, random sides) |
| F8 | Volatility breakout (Crabel's stretch; Williams) | stop orders at the open +/- 0.2 x stretch until 13:00, stop 0.25 ADR | 3.19 | 775 | 3.45 | $27,261 | 4 of 4 | **passed as first run; withdrawn Nov 30 2026** (corrected entry: t 1.42, and the re-screen's pick fails) |
| F9 | Calendar days | long every Monday 09:30-16:00 | 1.66 | 200 | 3.60 | $14,738 | 4 of 4 | **passes** |
| F10 | Daily mean reversion held overnight (Connors; Pagonidis) | RSI(2) <= 5 long / >= 95 short, 18:10 -> 16:00 | 2.14 | 140 | -0.15 | $2,366 | 2 | fails |
| F11 | 5-minute indicators and mixes | EMA 20/50 cross with VWAP side, 2 ATR stop | 3.26 | 585 | 0.01 | -$682 | 3 | fails |
| F12 | ICT Silver Bullet | 10:00-11:00 window, target 2R | 0.46 | 143 | -0.18 | $282 | 2 | fails |
| F13 | Overnight drift (Boyarchenko et al.) | long 18:10 -> 02:00 every night | 1.38 | 1,006 | 0.98 | $2,880 | 3 | fails |
| | **The book's own legs, same costs** | 09:35 pyramid / IB breakout / overnight trade | 0.98 / 3.00 / 0.78 | 485 / 736 / 321 | 3.36 / 2.19 / 0.98 | $21,398 / $9,319 / $6,221 | 4 / 4 / 3 | |

`results_r7/decisions.csv` has every test, `all_configs.csv` all 1,556 configurations and `walkforward.csv` the
re-picked-every-year record. The t statistics are on trades measured in ADR units and the dollars in points, so the
two can differ in sign when a strategy's results are near zero (F10, F11).

**What survived, and what it means:**
- Three of the four survivors as first run (F1, F3, F8; F8 is withdrawn, see the correction at the top) are intraday momentum after the open: the same edge the book's 09:35
  pyramid and IB breakout trade. Their daily results correlate 0.23-0.41 with the book: F1 and F8 mostly through the pyramid (0.49, 0.44), F3
  through the IB breakout (0.25).
- F9 is a calendar effect, and it is real in this file:
  - Mondays' 09:30-16:00 move averaged +40.8 points in 2023-26 (t 3.7) and +22.4 points in 2020-22;
  - Thursdays averaged -40.3 points in 2023-26;
  - its correlation with the book is 0.10.
- Everything else failed out of sample:
  - last-hour momentum, VWAP trading, gap fades, the Globex range, daily mean reversion, overnight drift;
  - the 5-minute indicators and mixes: the family's pick failed, and only 1 of the 402 configurations reached t 2
    in 2023-26 (median t -0.30);
  - ICT's Silver Bullet, as in the 2011-2026 test that found it negative after costs.
- **Overfitting:**
  - The probability of backtest overfitting across all 1,556 configurations is 7.4% (CSCV, 16 blocks). Per family,
    0.00-0.39 for the four survivors.
  - The deflated Sharpe ratio, counting all 1,556 tries, puts every design-period winner below significance. The
    design period alone proves nothing; the single out-of-sample look is the evidence.
  - Re-picking the best configuration every year gave t 3.91 (F8), 3.39 (F9), 2.60 (F1) and 2.52 (F3) over 2022-2026.

### The survivors in your prop accounts

**Setup:**
- Accounts: Lucid 50K 5 funded + 5 evals (40% rule, and with the add-on; each closed after its 4th payout) and
  Topstep 50K 5 XFAs + 5 Combines. 12 start dates each, the published conventions.
- Three ways a survivor joined:
  - a fourth funded leg in the $1,200 day budget, skipped if it would oppose an open position;
  - an eval trigger on sessions the book's two eval trades leave empty;
  - a replacement for a book leg it beat out of sample.
- With the book's legs alone, the new account classes reproduce the published ones event for event.
- Rule 5Y uses 8 placebo runs as its noise band:
  - Lucid 40%: +/-$3,040 a year (worst year +/-$9,633);
  - Lucid add-on: +/-$3,251 (+/-$3,094);
  - Topstep: +/-$14,308 (+/-$18,872).

**Net a year, last 5 years** (change against the book; PASS = rule 5Y in that account type; the F8 rows are as first run, with the wrong F8 entry: see the correction at the top):

| Variant | Lucid 40% | Lucid add-on | Topstep | 2023-26 only (40% / add-on / Topstep) |
|---|---|---|---|---|
| The book (published) | $55,669 | $58,262 | $73,075 | $60,745 / $58,977 / $76,597 |
| + F1 as a fourth funded leg | $55,223 (-$446, worst year +$16,001) PASS | $62,313 (+$4,051) PASS | $90,515 (+$17,440) PASS | $49,858 / $63,472 / $98,080 |
| + F3 | $62,272 (+$6,603) PASS | $64,617 (+$6,355) PASS | $79,618 (+$6,543) | $54,962 / $59,153 / $81,453 |
| + F8 | $64,179 (+$8,510; worst year -$17,808) | $68,780 (+$10,518; worst -$34,439) | $100,175 (+$27,100; worst -$40,781) | $60,330 / $69,487 / $100,237 |
| + F9 | $63,859 (+$8,190) PASS | $69,719 (+$11,458; worst -$11,257) | $83,331 (+$10,256; worst -$21,206) | $73,987 / $79,101 / $98,789 |
| F8 instead of the overnight trade | $69,285 (+$13,616) PASS | $71,585 (+$13,323; worst -$7,183) | $105,534 (+$32,459) PASS | $66,910 / $73,227 / $118,068 |
| F9 instead of the overnight trade | $75,087 (+$19,419; 2019-21 worse) | $70,380 (+$12,118) PASS | $97,048 (+$23,973) PASS | $82,293 / $74,921 / $115,324 |
| F8 instead of the IB | $59,589 (+$3,920) PASS | $62,838 (+$4,576; worst -$5,249) | $97,838 (+$24,763) PASS | $58,543 / $62,193 / $93,161 |
| F1 / F3 instead of the overnight trade | -$12 / +$9,116 | -$2,753 / +$11,367 | +$19,990 PASS / +$27,494 PASS | |
| F3 / F9 instead of the IB | -$25,848 / -$31,757 | -$16,823 / -$21,907 | -$16,840 / -$41,834 | |
| F8 instead of the pyramid | -$2,968 | -$5,522 | +$8,374 (worst year -$41,609) | |
| Eval triggers F1 / F8 / F9 | +$4,211 / +$9,955 / -$2,128 | +$1,951 / +$7,861 PASS / -$1,688 | +$2,523 / +$4,836 / +$2,336 | |

Every variant, account and window is in `results_r7/accounts.csv`, years in `accounts_years.csv`, and 1-tick stress
results in `accounts_slip1.json`.

**At 1 tick of slippage a fill** (change against the book at 1 tick, last 5 years; 2023-26 in brackets):
- + F1: +$5,722 (-$10,356) / +$4,305 (+$1,333) / +$22,001 (+$26,955).
- + F8: +$3,487 (-$6,247) / +$12,040 (+$9,790) / +$29,853 (+$29,491).
- F8 instead of the overnight trade: +$10,057 (+$1,109) / +$10,378 (+$4,072) / +$36,046 (+$32,240).
- F9 instead of the overnight trade: +$12,465 (+$16,436) / +$8,716 (+$9,932) / +$31,438 (+$38,418).
- F8 instead of the IB: -$1,249 (-$4,231) / +$3,231 (-$1,980) / +$15,213 (+$14,819).

**One funded account trading every session** (no account rules; the change's own effect without the pools' path
noise):
- The book: $21,787 a year over the last 5 years.
- Adding F8: +$14,290 (+$13,682 in 2023-26).
- Adding F1: +$5,671 (+$4,831).
- Adding F3: +$3,667; adding F9: +$1,826.
- F8 instead of the overnight trade: +$14,349; F9 instead of it: +$5,531; F8 instead of the IB: +$8,039.

`results_r7/book_every_session.csv`.

**Topstep 25K** (Labs Static plan of `topstep25k.py`: 5 XFAs + 5 Combines, Standard payouts, at most 5 Combines a
month; checked after the account test, so descriptive; `r7_ts25k.py`, `results_r7/topstep25k.csv`). With the book's
legs alone it reproduces the published $32,201 event for event.

| Topstep 25K, net a year | Book | + F1 | Change |
|---|---|---|---|
| Last 5 years | $32,201 | $35,782 | +$3,581 (worst year $10,091 -> $14,746) |
| 2023-26 | $38,811 | $39,372 | +$561 |
| Last 5 years, 1 tick | $31,334 | $30,559 | -$775 |
| 2023-26, 1 tick | $37,106 | $33,400 | -$3,706 |

At 25K the $500 daily loss limit and the 6-micro cap per leg leave little room for a fourth leg, so F1 adds almost
nothing there; its gain is a 50K result.

### Verdict

- **Only one change passes rule 5Y in all three account types: adding F1**, the 5-minute ORB, as a fourth funded leg.
  The leg:
  - goes in the direction of the first 5 minutes when that move is at least 0.05 ADR;
  - uses a 0.10 ADR stop and a 1 ADR (10R) target;
  - holds to 16:00 at the book's funded size.
  - It is a cousin of the 09:35 pyramid. It reads the same 5 minutes at a lower bar, so on drive days it adds size in
    the same direction and can never point the other way; on weaker opens it trades alone.
  - **In 2023-26 alone it is mixed:** Lucid 40% -$10.9k a year, Lucid add-on +$4.5k, Topstep +$21.5k.
- **F8 is the strongest new leg** (as first run; withdrawn Nov 30 2026) on one account (+$14k a year) but raises drawdowns. In the pools, 2023 fell to
  about $7k-11k against $41k-59k for the book alone, so it fails as an addition.
  - As a replacement for the overnight trade it passes in 2 of 3 account types.
  - So does F9 in place of the overnight trade. In 2023-26 it is the best variant in the Lucid 40% pool and second
    in the other two. But it has no stop: in 8-15 funded accounts per 5-year run a Monday loss went through the
    drawdown floor. That never happens with the book's own legs, whose stops always fit inside the remaining cushion.
- **Indicator v2.7 adds F1** as an optional leg, the only change the pre-registered rule supports (next section). The
  replacements are not in it: they pass in only some of the account types.

### Indicator v2.7: the 5-minute ORB leg (Nov 27 2026; `r7_v27.py` → `results_r7/v27_*.csv`)

- **The leg** (input "FUNDED: 5-minute ORB leg"):
  - at 09:35 ET, if the first 5 minutes moved at least 0.05 ADR, N MNQ in that direction;
  - stop 0.10 ADR, target 1 ADR, exit 16:00;
  - taken after the pyramid, inside the day budget; funded and live accounts only, not on half days.
  - It reads the same 5 minutes as the 09:35 drive at a lower bar, so it always faces the pyramid's way (asserted on
    all 626 drive days of the last 5 years).
- **Auto** (the default) turns it on for Topstep 50K and 150K XFAs only; since v2.7.2, only once the input "PLAN: my
  spare cash has reached $25,000" is ticked (see "Your plan with the ORB leg"). Topstep, 5 XFAs + 5 Combines, Standard
  payouts, 12 start dates, net a year:

| Topstep | Last 5 years: book / + ORB | Worst full year: book / + ORB | Rule 5Y | 1 tick: book / + ORB | 2023-26: book / + ORB |
|---|---|---|---|---|---|
| 25K Static | $32,201 / $35,782 | $10,091 / $14,746 | PASS | $31,334 / $30,559 | $38,811 / $39,372 |
| 50K | $73,075 / $90,515 | $47,523 / $43,264 | PASS (pre-registered) | $67,891 / $89,892 | $76,597 / $98,080 |
| 100K | $122,070 / $141,350 | $94,944 / $59,366 | fail | $109,530 / $129,487 | $126,630 / $151,262 |
| 150K | $136,013 / $185,383 | $41,061 / $140,283 | PASS | $135,613 / $189,889 | $148,311 / $181,647 |

  - 50K is the pre-registered test (`r7_accounts.py`). 25K, 100K and 150K were run afterwards with the same rule and
    their own placebo noise bands, so they are descriptive.
  - Auto leaves 25K off: it loses at 1 tick of slippage and adds $561 a year in 2023-26. It leaves 100K off: its worst
    full year falls by $35,578, beyond the noise band. Lucid stays off: in the Lucid 40% pool the leg made $10.9k a
    year less in 2023-26.
  - The 150K worst full year swings between runs: at 1 tick it is $38,435 for the book and $37,480 with the leg.
- **The IB never trades against an open ORB trade.** On a day without a drive with the ORB trade still open at
  10:30, the IB side against it is held back: placed once that trade closes, or the IB is cancelled for the day if
  the price reaches it first.
  - The backtest lets that held side fill in the same 5-minute bar the ORB trade closes. A trader cannot, because the
    order is not at the broker yet, so the indicator waits for the next bar. That skips 7 IB trades in 5 years, worth
    +$647 in all to one 50K account.
  - Across accounts, a copy with the leg and one without can face opposite ways on a rare day (1 in the last 5
    years). Lucid copies on Auto never run the leg.
- **Live alarm bands** while the leg is on come from the same test with it (`v27_alarm_bands.csv`). With the book's
  legs alone the same code reproduces the published bands exactly.
- **Position size:** one direction can hold 4 N with the leg (pyramid 2 N, ORB N, IB N) instead of 3 N, and the panel
  shows it. Check it against your XFA's Scaling Plan limit.
- **The plan with the leg:** rerun on Nov 28 2026 (`plan_v27.py`; see "Your plan with the ORB leg" below).
- **Checks:**
  - A line-for-line Python copy of the new Pine code ran on every session of the last 5 years. All 938 ORB trades
    equal the backtest's to the cent. On the 280 days without a drive that had both an ORB trade and a backtest IB
    trade, 273 IB outcomes match; the other 7 are the same-bar cases above.
  - Both editions parse with `pynescript`, with no undeclared or twice-declared names.
  - Every figure the indicator quotes comes from `results_r7/accounts.csv` or `results_r7/v27_topstep_sizes.csv`.

### Checked: two proposals for v2.7 from another assistant (Nov 27 2026; indicator v2.7.1)

The user brought two proposals from another assistant:
1. funded and live accounts should skip the 18:10 overnight trade by default (evals keep it);
2. the 5-minute ORB should be tested on 2011-2020 and turned off if it loses there, because "opening-range breakouts
   flipped around 2021".

Both were checked on this research's own engine and account classes (`check_proposals.py`, `check_actual_loss.py`,
`check_orb_cfd5.py`, `r7_skip.py` → `results_r7/proposals*.json`, `orb_cfd5.json`, `skip_*.csv`). The MNQ file starts in
Dec 2019, so 2011-2020 uses the Nasdaq-100 and S&P 500 CFDs of the earlier research (HistData, 1-minute bars).

**Proposal 1, skip the overnight trade in funded accounts: partly right, but it costs money.**
- **Right:** the funded overnight trade (stop 0.5 ADR, no target, out at 09:30) is weak. At 1 MNQ it made about $0.79 a
  trade on the Nasdaq-100 CFD in 2011-2019, and no year was significant. Its good years were 2020 (+$33 a trade on
  the MNQ file), 2024 (+$20), 2025 (+$14) and 2026 (+$59).
- **Right:** its 0.5 ADR risk is held in the day budget all day, so it can crowd out the later legs.
- **Right:** without it, more funded accounts reach a first payout (one account started every 5 sessions):

| Funded accounts alone | Topstep 50K rules: book / no overnight | Lucid 50K rules: book / no overnight |
|---|---|---|
| NQ CFD 2011-2020 | 67.8% / 77.3% reach a payout (1.13 / 1.22 payouts each) | 46.0% / 50.9% (0.80 / 0.83) |
| NQ CFD 2011-2015 | 83.3% / 93.9% | 48.7% / 57.0% |
| NQ CFD 2016-2020 | 59.7% / 69.5% | 42.9% / 51.1% |
| MNQ 2021-2026 | 53.6% / 57.1% (1.71 / 1.47 payouts each) | 54.3% / 57.1% (1.12 / 1.11) |
| MNQ 2024-2026 | 52.8% / 62.4% | 53.6% / 62.4% |

  The proposal's "in 2024-26 skipping did a bit worse (55.7% -> 52.2%)" did not show here.
- **Wrong:** that this makes more money. It failed rule 5Y in every pool (`results_r7/skip_accounts.csv`; 5 funded +
  5 evals, net a year). Over the last 5 years it made less in two pools and at most $2,550 a year more in the other two
  (Lucid 40%, and Topstep with the ORB leg: both gains inside the noise band); in Dec 2019 - Nov 2021 it made less in all
  four, by $8,560 to $39,840 a year. (Corrected Nov 28 2026: this line first said it made less in every pool.)

| | Last 5 years | Worst full year | Dec 2019 - Nov 2021 | 2023-26 |
|---|---|---|---|---|
| Topstep 50K: book / no overnight | $73,075 / $69,742 | $47,523 / $40,239 | $65,030 / $46,203 | $76,597 / $68,987 |
| Lucid 50K 40%: book / no overnight | $55,669 / $57,013 | $29,081 / $32,634 | $57,594 / $37,583 | $60,745 / $57,862 |
| Lucid 50K add-on: book / no overnight | $58,262 / $53,831 | $40,987 / $33,126 | $50,837 / $42,277 | $58,977 / $54,889 |
| Topstep 50K with the ORB leg: with / without the overnight | $90,515 / $93,065 | $43,264 / $48,656 | $112,280 / $72,440 | $98,080 / $106,970 |

  - Topstep 50K, years 1 / 2 / 3 from 48 monthly start dates (Dec 2019 - Nov 2023): book $46,295 / $75,200 / $71,673,
    no overnight $44,558 / $72,471 / $68,128. That is lower in every year. The proposal reported the opposite
    ($44.0k / $54.0k / $31.1k with the trade, $46.7k / $58.7k / $53.9k without).
  - On the NQ CFD, 2011-2020, Topstep 50K: $25,967 a year with it, $21,433 without.
  - More accounts reach a first payout without it, and in most windows they also make a few more payouts each
    (Topstep rules, Nasdaq-100 CFD 2011-2020: 1.13 against 1.22), but not at Topstep on your file over 2021-26 (1.71
    with the trade against 1.47 without). The pools without it made much less in Dec 2019 - Nov 2021, which holds 2020,
    the trade's best full year on your file (+$33 a trade at 1 MNQ). (Corrected Nov 28 2026: this line first said the
    accounts pay out less over their lives, which holds only for that one window.)
- **Its third variant:** keep the trade, but charge the day budget only its actual loss once it closes at 09:30. The
  proposal says this "also fails". On reaching a payout it is no better than the book (CFD 2016-20 58.8%, MNQ 2021-26
  51.8%). On money it is the best of the three: Topstep 50K $80,022 a year over the last 5 years (worst year $61,657),
  $61,731 in Dec 2019 - Nov 2021. Both changes against the book are within the noise, so it fails rule 5Y too. It was
  not pre-registered, so it is a candidate for a later round, not a change.

**Proposal 2, the ORB before 2021: wrong for this rule on NQ.** The proposal's −0.064R (t −2.70) came from a
different ORB rule, as it says itself. The v2.7 rule, in R (result / 0.10 ADR), is below. It matches round 7's F1 leg on
all 1,295 MNQ sessions.

| ORB, 2011-2020 | Mean R | t | Years up |
|---|---|---|---|
| Nasdaq-100 CFD, 1-minute bars | +0.331 | 4.14 | 9 of 10 |
| Nasdaq-100 CFD, 5-minute bars | +0.325 | 4.08 | 9 of 10 |
| Nasdaq-100 CFD, 5-minute bars, 1 tick of slippage on every fill | +0.222 | 2.82 | 7 of 10 |
| S&P 500 CFD, 5-minute bars | +0.057 | 0.69 | 6 of 10 |
| S&P 500 CFD, 5-minute bars, 1 tick | −0.267 | −3.44 | 2 of 10 |

On the MNQ file: 2020 +0.41R; 2021-2026 +0.34R (t 3.56, 6 of 6 years). On NQ it did not flip in 2021. On the S&P 500 it
loses after costs: the proposal's warning holds for ES, which the indicator does not trade.

**What went into the indicator (v2.7.1):**
- A switch "FUNDED / LIVE: skip the overnight trade", **off by default**, with these figures in its tooltip.
  - When it is on, each skipped signal is followed as if traded, and the panel shows what the skipped trades would
    have made: the review the proposal asked for.
  - The followed result equals the engine's funded overnight trade on all 602 signal nights of the MNQ file.
  - Its live alarm bands come from the same tests (`skip_alarm_bands.csv`).
- The ORB leg stays on Auto, with the 2011-2020 results in its tooltip.
- Both editions parse with no undeclared or twice-declared names, and every new figure matches the result files.

## Research round 8 (Nov 28 2026): the overnight trade's charge to the day budget (pre-registered in `PREREG_R8.md`)

*As first published, on the S&P 500 CFD input (Nov 27-28 2026). The result folders named here now hold the rerun on your S&P 500 futures, the decisions on both inputs are compared in* Real S&P 500 futures: the research rechecked *above, and this section's own figures are in git history (commit `3297aba`).*

**Variant AL:** a funded account keeps the overnight trade, but once it closes (stop or 09:30) its charge to the day
budget becomes its actual loss, commission included: nothing for a win, instead of its 0.5 ADR risk held all day.
- The idea came from round 7's checks of another assistant's proposals.
- The rules below were committed before any run (`r8_actual_loss.py` → `results_r7/r8_*.csv`, `r8_decision.json`).
- With AL off, both account classes reproduce their published counterparts event for event, and every baseline
  equals its published figure.

**Verdict: not adopted.** It needed rule 5Y in all three plan accounts and failed Topstep 50K. Nothing in the indicator
changes.

| Account (MNQ file, 12 start dates, net a year) | Last 5 years: book / AL | Worst full year: book / AL | Dec 2019 - Nov 2021: book / AL | 1 tick, last 5 years: book / AL | Rule 5Y |
|---|---|---|---|---|---|
| A1 Topstep 50K, ORB leg on | $90,515 / $96,577 | $43,264 / $50,536 | $112,280 / $106,600 (−$5,680, band $4,909) | $89,892 / $82,167 | **fail** |
| A2 Topstep 150K, ORB leg on | $185,383 / $227,730 | $140,283 / $119,628 | $209,135 / $215,028 | $189,889 / $194,075 | PASS |
| A3 Lucid 50K add-on | $58,262 / $62,982 | $40,987 / $45,581 | $50,837 / $48,079 | $55,231 / $59,116 | PASS |
| A4 Lucid 50K 40% (not decided on) | $55,669 / $60,424 | $29,081 / $36,732 | $57,594 / $49,541 | $53,837 / $58,960 | fail |

- **A1 Topstep 50K:**
  - Over the last 5 years AL added $6,062 a year (band $14,308) and its worst full year rose by $7,272 (band $18,872):
    both within the noise.
  - In Dec 2019 - Nov 2021 it lost $5,680 a year, beyond that window's band of $4,909.
  - At 1 tick of slippage on every fill it lost money: $82,167 against $89,892 a year, and $89,807 against $99,160 in
    2023-26.
- **The holdout (Nasdaq-100 CFD, Feb 2011 - Dec 2019, no ORB leg; no-harm test):**
  - Topstep 50K $21,112 / $20,984 a year (band $2,300), worst full year unchanged;
  - Lucid 50K add-on $28,078 / $31,019 (band $2,134);
  - both pass.
- AL helps the larger accounts, but the rule asks for all of the user's plan accounts, and on Topstep 50K, the account
  the plan starts with, it is not robust.

## Your plan with the ORB leg (Nov 28 2026; `plan_v27.py` → `results_plan_v27/`; indicator v2.7.2)

*As first published, on the S&P 500 CFD input (Nov 27-28 2026). The result folders named here now hold the rerun on your S&P 500 futures, the decisions on both inputs are compared in* Real S&P 500 futures: the research rechecked *above, and this section's own figures are in git history (commit `3297aba`).*

The question: what does your plan make with indicator v2.7's 5-minute ORB leg, which Auto turned on in Topstep 50K and
150K XFAs? `plan_v27.py` reruns `plan_search.py` (the 31 plans and the $500 / $1,000 starts) and the slow start quoted
on Nov 25, with those XFAs on round 7's account class with the leg; everything else is unchanged.

**Checks:**
- With the book's legs only (`--parity`), every output equals `results_plan_search/` byte for byte (the reserves, all
  1,872 plan runs, both rounds, the car table, the steps and the three budget files), and the slow start equals the
  Nov 25 figures on every quantile.
- `--variants` and `--switch-budget` run every variant below through one run function, which first reproduces the
  published plan, the published budget runs (every field of every run) and the plain rerun exactly.
- The plan's step amounts are each setup's worst fall since Dec 20 2019 (5 funded + 5 evaluations, the worst of 12
  start dates, Dec 20 2019 - Mar 10 2020). With the leg they shrink: Topstep 50K $8,265 → $3,705 (reserve $9,000 →
  $4,000), 150K $25,384 → $16,946 ($26,000 → $17,000) (`reserves.json` in results_plan_search/ and
  results_plan_v27/). Those 12 start dates are the leg's best, though: over the 48 monthly starts the plan with the leg
  from day one still needed up to $9,880 of your own money ($10,165 without it; results_site_r8/plan_variants.csv). The
  plan keeps its published amounts.

**The full plan and the slow start, four ways** (`variants_final.csv`, `variants_slow_start.csv`). The full plan: 48
monthly start dates Dec 2019 - Nov 2023, 3 years each, money added whenever needed. The slow start: one Lucid 25K eval
at a time ($50.30, 40% rule), then Topstep 1 + 1 at $3,000 of spare cash, 2 + 2 at $5,000, 5 + 5 at $9,000, Lucid 50K
with the add-on at $11,000 and Topstep 150K by the range rule at the 150K amount; never more money than the start; 153
starts every 5 sessions Dec 20 2019 - Nov 2022, 48 months each. After every fee and the 30% tax set-aside:

| Full plan, 48 starts | Your money in, most | Deepest fall | 3 years: typical | 1 in 10 below | worst | 3rd year, typical | Worst 12 months | Car, typical month |
|---|---|---|---|---|---|---|---|---|
| Published, no ORB leg ($11,000 / $25,000 / $51,000) | $10,165 | -$34,868 | $259,137 | $182,447 | $167,620 | $91,766 | $16,175 | 12.9 |
| Leg from day one, at its own reserves ($11,000 / $17,000 / $43,000) | $10,545 | -$25,775 | $310,621 | $262,443 | $214,791 | $133,070 | $27,520 | 10.5 |
| Leg from day one, at the published amounts | $10,545 | -$25,775 | $296,677 | $260,132 | $215,193 | $131,974 | $27,520 | 11.3 |
| **Leg from $25,000 (v2.7.2)** | $10,165 | -$30,845 | $313,381 | $247,360 | $223,013 | $132,234 | $30,567 | 12.3 |

| Slow start | Ran out of money | After 2 years, typical | After 3 years | After 4 years | Ahead after 4 years |
|---|---|---|---|---|---|
| $1,000: published, no ORB leg | 2 of 153 | $17,066 | $108,728 | $285,452 | 99% |
| $1,000: leg from day one, at its own reserves | 21 of 153 | $8,547 | $90,596 | $250,207 | 86% |
| $1,000: leg from day one, at the published amounts | 21 of 153 | $8,851 | $88,284 | $250,207 | 86% |
| **$1,000: leg from $25,000 (v2.7.2)** | 2 of 153 | $16,919 | $131,934 | $322,035 | 99% |
| $3,000: published, no ORB leg | 3 of 153 | $71,165 | $161,858 | $366,551 | 98% |
| $3,000: leg from day one, at its own reserves | 10 of 153 | $94,982 | $227,967 | $443,123 | 93% |
| $3,000: leg from day one, at the published amounts | 10 of 153 | $94,982 | $225,483 | $443,224 | 93% |
| **$3,000: leg from $25,000 (v2.7.2)** | 3 of 153 | $91,285 | $226,339 | $455,740 | 98% |

No start went below $0 after buying the car in any of the four (lowest spare cash after it: $12,444, $22,269, $25,940
and $31,176). The step months with the leg from $25,000 (`variants_final_steps.csv`): Lucid 5.1 / 10.3 / 13.6 months
(typical / 9 in 10 by / latest) and 150K 9.3 / 13.5 / 15.6, as published, and the car 12.3 / 17.1 / 18.8 (published
12.9 / 17.5 / 20.3).

**Why the leg from day one hurts a slow start:**
- With the leg from day one, every run-out came between Feb 12 and Mar 4 2024 (`slow_variants` in `results_site_r8/`):
  the 21 starts of Oct 1 2021 - May 10 2022 with $1,000 and the 10 of Aug 9 - Nov 22 2022 with $3,000. Each had reached
  the Lucid step but not the 150K one. Without the leg the same stretch ended 2 of the $1,000 starts.
- The leg's XFAs swing more. In round 7's pools Topstep 50K made more with it in Dec 2019 - Nov 2021 ($112,280 a year
  against $65,030), 2025 ($126,000 against $69,285) and 2026 ($135,000 against $85,561), and less in 2022 ($43,264
  against $47,523), 2023 ($56,101 against $59,263) and 2024 ($84,450 against $97,619) (`results_r7/accounts_years.csv`).
  In the Dec 20 2019 start, Topstep 50K alone paid nothing from Sep 15 2023 to Oct 1 2024 with the leg (269 sessions),
  against Sep 29 2023 to Apr 3 2024 without it (130 sessions). A business with a few thousand dollars cannot ride that
  out; one with $25,000 can.

**The $500 / $1,000 starts** (24 months, 205 starts every 5 sessions; `budget_view.csv`, `switch25k/budget_view.csv`):
- With the leg from day one, more starts ran out in 12 of the 16 ways in and fewer in 4, but the starts that kept going
  made much more: one Lucid 25K eval at a time with $1,000 (40% rule) ran out in 26.3% of starts (25.4% without the
  leg), and those that kept going had a typical $170,420 after 2 years ($108,631).
- With the leg from $25,000, every way in ran out in exactly the same starts as without it, start by start, and those
  that kept going made more: that way in, $144,733 after 2 years.
- The website's $500 text quoted two stale figures, now corrected from these files: 145 of 205 starts is 70.7% (not
  70%), and 84 of the 105 25K starts that ran out did so after the first payout (not 78 of 99).
- **Corrected later on Nov 28 2026:** `--switch-budget` had moved the 150K step of the four Standard-path ways in to
  the Standard path's 150K, while the published plan uses the No Activation Fee 150K there. Fixed and rerun: their
  run-outs and first payouts did not change (still the same starts as without the leg); only their money moved, by
  -$60 to +$3,035. Starts that kept going, after 2 years: $500 with Topstep 5 + 5 at once $168,587 → $171,502, one
  Combine at a time $144,907 → $147,679; $1,000 5 + 5 at once $176,244 → $176,631, one at a time $161,248 → $164,283
  (every start: $115,188 → $115,128). No text quoted these four.

**Decision (indicator v2.7.2):** Auto starts the leg in Topstep 50K / 150K XFAs once "PLAN: my spare cash has reached
$25,000" is ticked, the plan's existing 150K step; "On" and "Off" are unchanged. It is the best of the four ways on the
full plan's typical and worst start and on the slow start, with the same run-outs as without the leg. It was chosen
after the rerun showed the problem, and only that one switch point was tested, so it is a practical rule rather than a
pre-registered result: before $25,000 every account trades as v2.6.6 did, and the step was not tuned. Round 7's verdict
on the leg is unchanged. The indicator's plan text, its PLAN and ORB inputs and its panel say so, and every figure they
quote was checked against these files (both editions parse with no undeclared or twice-declared names).

## Research round 9 (Nov 28 2026): the funded overnight trade on a blind rebuild (pre-registered in `PREREG_R9.md`)

*As first published, on the S&P 500 CFD input (Nov 27-28 2026). The result folders named here now hold the rerun on your S&P 500 futures, the decisions on both inputs are compared in* Real S&P 500 futures: the research rechecked *above, and this section's own figures are in git history (commit `3297aba`).*

**The question.** Another assistant (the user's friend's) argues that ONR's settings were chosen with all of history
visible, 2024-26 included. If so, every as-built comparison flatters the parts that were tuned, the funded overnight
trade most of all. It rebuilt the book blind ("ONR-B", every setting re-chosen by a fixed plateau rule on sessions
before 2024). On its own engine, skipping the funded overnight trade wins under ONR-B. It asked for our 5 + 5 pools
with its blind settings, next to the as-built ones ("if the honest version still says to keep the overnight trade,
that would change our view").

**How it was run** (`r9_honest.py` → `results_r9/`, the rules committed before any run):
- **Versions:** as built; ONR-B (a 0.05 ADR drive; pyramid stop 0.50, add +0.10, trail 0.50; a 90-minute IB with orders
  to 14:00; overnight at the 0.80 quantile of the stretch score before 2024, which is 0.8985 on our S&P input, stop
  1.0 ADR capped to the day's budget); and ONR-B with ONR's 60-minute IB, the note's "honest" standard, which decides.
  Each was run with and without the funded overnight trade; evaluations trade as built in every version.
- **Checks:** with the book's legs the new account class makes round 7's events exactly (all three accounts), and as
  built, with and without the trade, it reproduces `results_r7/skip_accounts.csv`. Every ONR-B pyramid trade equals
  `engine.pyramid` to the cent.
- **Noise bands:** 8 placebo runs of the honest version (overnight cutoff 0.8920-0.9050, size reference 340-360).

**Result: skipping fails in all three decision accounts, so nothing changes** (`r9_table.csv`, `r9_decision.json`).
Net to you a year, 5 funded + 5 evaluations, 12 start dates, with → without the funded overnight trade:

| Account | Version | Last 5 years | Worst full year | Dec 2019 - Nov 2021 | 2024 - Nov 2026 | Rule 5Y for skipping |
|---|---|---|---|---|---|---|
| Topstep 50K | honest (ONR-B, ONR's IB) | $79,283 → $79,097 | $38,473 → $45,000 | $91,921 → $67,730 | $87,263 → $91,459 | **fail** (early −$24,191, band $15,069) |
| | ONR-B, 90-minute IB | $70,991 → $72,450 | $32,438 → $45,000 | $88,170 → $66,735 | $79,888 → $80,555 | |
| | as built | $73,075 → $69,742 | $47,523 → $40,239 | $65,030 → $46,203 | $91,752 → $84,926 | |
| Lucid 50K add-on | honest | $59,500 → $43,593 | $34,414 → $16,813 | $63,809 → $55,307 | $69,232 → $51,005 | **fail** (−$15,907, band $3,313) |
| | ONR-B, 90-minute IB | $54,100 → $46,939 | $17,232 → $23,859 | $74,036 → $51,504 | $60,873 → $53,013 | |
| | as built | $58,262 → $53,831 | $40,987 → $33,126 | $50,837 → $42,277 | $69,455 → $65,297 | |
| Lucid 25K, 40% rule | honest | $26,793 → $24,081 | $10,583 → $12,825 | $30,450 → $25,230 | $33,820 → $28,417 | **fail** (−$2,712, band $2,010) |
| | ONR-B, 90-minute IB | $24,452 → $25,183 | $16,483 → $9,330 | $24,252 → $21,584 | $28,318 → $30,215 | |
| | as built | $29,868 → $26,490 | $13,512 → $15,191 | $20,351 → $19,594 | $40,190 → $34,177 | |
| Lucid 50K, 40% rule (reported) | honest | $52,921 → $46,288 | $20,791 → $18,104 | $64,096 → $65,533 | $66,128 → $52,766 | |
| | as built | $55,669 → $57,013 | $29,081 → $32,634 | $57,594 → $37,583 | $73,712 → $67,353 | |

**The note's own design** (25 monthly starts Nov 2021 - Nov 2023, 3 years each, mean total net, with → without; the note's
figures in brackets):

| Account | Honest (ONR-B, ONR's IB) | ONR-B, 90-minute IB | As built |
|---|---|---|---|
| Topstep 50K | $184,421 → $187,515 (note: $135k → $142k) | $157,653 → $180,296 | $207,174 → $208,526 (note: $223k → $202k) |
| Lucid 50K add-on | $151,029 → $121,598 | $132,082 → $130,337 | $169,536 → $157,104 |
| Lucid 50K, 40% rule | $133,329 → $129,780 (note's Lucid 50K: $133k → $147k) | $127,896 → $127,852 | $158,253 → $160,327 (note: $152k → $160k) |
| Lucid 25K, 40% rule | $66,551 → $60,809 (note: $30.2k → $47.2k) | $58,167 → $66,689 | $87,112 → $80,972 (note: $77k → $73k) |

With the honest IB, keeping the trade won in three of the four accounts and lost a little at Topstep 50K. Skipping won
clearly only with ONR-B's 90-minute IB, at Topstep 50K and Lucid 25K.

**The note's headline, 1 MNQ a leg with no account rules** (`unit.json`; daily P&L over all sessions):
- 2024 - Nov 20 2026, with → without the overnight trade:
  - honest: $56.05 → $42.41 a day, daily Sharpe 0.126 → 0.101 (t 3.45 → 2.77);
  - ONR-B with its 90-minute IB: $46.30 → $32.66 (0.108 → 0.082);
  - as built: $48.18 → $38.87 (0.136 → 0.121, t 3.73 → 3.31).
- Dec 2019 - Dec 2023 (in-sample for the blind choice): honest $32.36 → $26.38, as built $19.58 → $17.35.
- So on our data the blind rebuild made 79-93% of as built's daily Sharpe in 2024-26, not about half as the note found
  (0.066 against 0.122). The overnight trade added money in every version and window.

**The note's facts, checked on the Nasdaq-100 CFD 2011-2019/2018** (`facts_cfd.json`; 1 MNQ, $1.00 a round turn, t on trades in R):
- **Overnight as built** (score 0.7187, stop 0.5 ADR): 2011-2019 $0.79 a trade, t 0.29. The note's "about $0 before
  2024" holds for it.
- **Overnight with ONR-B's settings** (score 0.8985, stop 1.0 ADR): $7.67 a trade, t 2.17, 8 of 9 years up. On our
  data the blind overnight leg was positive before 2020.
- **IB, 2011-2018:**
  - both sides every day (the IB as first received): t 1.11, $0.57 a trade. This is the source of this README's
    "2011-18 t = 1.0" (*Edges by leg*).
  - v2.1 onward (the drive's side on drive days, both sides otherwise): t 1.49, $1.53 a trade.
  - the drive's side on drive days only: t 2.08, $4.68 a trade, 7 of 8 years, but t 0.10 in 2019-20.

**Answers to the note's three questions:**
1. **The overnight trade in 2011-19.** It was simulated on HistData's Nasdaq-100 CFD quotes, not the cash index. They
   run around the clock: the median session has 874 of the 920 minutes between 18:10 and 09:30. The trade enters at
   18:10's close, its stop is checked on every 1-minute bar and it exits at 09:30; where both exist, this CFD matched
   real NQ futures trade by trade. The 1.71 → 1.47 payouts per account were MNQ 2021-26 at Topstep 50K. On the CFD
   2011-2020 ours were 1.13 → 1.22, the same direction as the note's 1.35 → 1.49.
2. **The pools with the blind settings:** above. The honest version still says keep.
3. **The IB with t ≈ 1.0:** both sides every day, the IB as first received (v1).

**Where our numbers and the note's differ:**
- **The ORB's dollars:** our 2011-2020 ORB made $4.76 a trade at 1 MNQ ($47.60 per NQ). The note's "$31 a trade per
  MNQ" cannot be per MNQ: a 0.10 ADR stop risked only about $6-60 a micro then.
- **The blind version's level:** the note's blind rebuild is much weaker than ours (its Lucid 25K $30.2k against our
  $66.6k). Its intraday $600 loss limit and its reading of "add every 0.10" may differ from our capped stop and single
  add; we followed the settings as written. See "Round 9 follow-up 2" below: the gap was its IB (the first break on
  either side every day), not either of these.

## Round 9 follow-up (Nov 28 2026): the October 2026 export, other readings of the blind settings, and skipping the overnight trade in your plan

*As first published, on the S&P 500 CFD input (Nov 27-28 2026). The result folders named here now hold the rerun on your S&P 500 futures, the decisions on both inputs are compared in* Real S&P 500 futures: the research rechecked *above, and this section's own figures are in git history (commit `3297aba`).*

**The question.** The other assistant agreed with round 9 on the ORB's units (its "$31 a trade" was in today's dollar
scaling; it now gives $6.04 a trade at 1 MNQ in the dollars of the time, 0.43R, against our $4.76 and 0.33R before
slippage), the IB and the 2011-20 data, and named what is still open. On its engine the blind rebuild with ONR's IB makes a 2024-26 daily Sharpe of 0.066, on ours 0.126, and
its Lucid 25K 3-year design gives $30k → $47k with → without the overnight trade, ours $66,551 → $60,809. It still
advised skipping the funded overnight trade ("both engines say skipping gets more accounts to a first payout") and
asked for every trade of October 2026, blind settings with the 60-minute IB, 1 MNQ a leg, with whether the daily budget
blocked it. Nothing here was pre-registered; none of it changes the indicator.

**The October 2026 export** (`r9_compare.py export` → `results_r9/trades_2026-10_*.csv`, `trades_2026-10_summary.json`):
- One row per trade: date, leg, side, signal, ADR, entry time and price, adds (times and prices), stop and target in
  points, exit time, price and reason, P&L at 1 MNQ a leg after $1.00 a round turn (each repeated add one more MNQ), the
  risk charged to the day budget, and whether a fresh funded account would have taken it ($1,200 budget at 50K, $600 at
  25K; round 9's rule: the overnight trade's risk first, capped to the budget in the blind versions, then each leg in
  entry order if its risk still fits and it does not face an open position).
- Prices and times are the engine's fills on 5-minute bars: market entries at the bar's close, stops at the stop price
  or the bar's open if it gapped through, no slippage. Every P&L is the engine's own (`engine.funded_on`, `pyramid`,
  `ib_breakout`), and the export re-derives it from the exit it finds, to the cent.
- No trade was blocked at $1,200 in any version.

| October 2026, 1 MNQ a leg | Trades | Overnight | Pyramid | IB | Total | Blocked at $600 |
|---|---|---|---|---|---|---|
| Blind, as round 9 read it (`blind60`) | 27 | 1, -$124.00 | 14, +$804.41 | 12, +$1,388.68 | +$2,069.09 | 3 (the IB on Oct 26, 27 and 30) |
| Blind with the readings below (`their_reading`; not the other engine's, see follow-up 2) | 20 | 1, -$124.00 | 14, +$6,730.65 | 5, +$1,380.82 | +$7,987.47 | 2 (the IB on Oct 27 and 30) |
| As built (`asbuilt`) | 26 | 3, +$675.11 | 8, -$804.45 | 15, +$1,908.80 | +$1,779.46 | 1 (the IB on Oct 26) |

On Oct 16 the 09:35 sell made $2,290.05 with one add; read the other way it added 21 times, held 22 MNQ to 16:00 and
made $10,682.38.

**Other readings of the blind settings** (`r9_compare.py readings` → `readings.json`; 1 MNQ a leg, no account rules,
the 748 sessions of 2024 - Nov 20 2026):

| Reading | A day | Daily Sharpe | t |
|---|---|---|---|
| As round 9 read it: one add at +0.10 ADR; IB both sides on days without a drive; overnight stop 1.0 ADR | $56.05 | 0.126 | 3.45 |
| Repeated adds: one more contract at every further 0.10 ADR of open profit | $98.17 | 0.081 | 2.21 |
| No IB on days without a drive | $43.59 | 0.100 | 2.74 |
| Overnight stop capped at $600 a contract (300 points) | $53.15 | 0.122 | 3.33 |
| All three together | $82.81 | 0.069 | 1.88 |
| As round 9 read it, without the overnight trade | $42.41 | 0.101 | 2.77 |

With all three readings our engine gives 0.069, next to the other engine's 0.066, and we took that to be the
explanation. It was not: the other engine adds once, and its gap was its IB (see "Round 9 follow-up 2"); the match was
a coincidence. The repeated adds nearly double the dollars and add far more swing. In Dec 2019 - Dec 2023 the figures
are 0.106 as read and 0.078 with all three.

**The pools with the first two readings** (`r9_honest.py theirs` → `theirs.json`; reported, not decided on): repeated
adds and no IB on days without a drive, the day budget charging the first contract's risk as for any leg, no contract
limit on the adds, and the overnight stop capped to the day's budget as in round 9. Net to you a year, 5 funded + 5
evaluations, 12 start dates, with → without the funded overnight trade:

| Account | Last 5 years | Worst full year | Dec 2019 - Nov 2021 | 2024 - Nov 2026 | 3-year design (25 starts, mean) |
|---|---|---|---|---|---|
| Topstep 50K | $39,260 → $37,396 | $27,000 → $18,000 | $58,009 → $39,333 | $39,216 → $29,773 | $94,949 → $100,031 |
| Lucid 50K add-on | $29,433 → $25,924 | $16,347 → $7,036 | $53,812 → $29,345 | $31,993 → $22,785 | $77,103 → $74,142 |
| Lucid 25K, 40% rule | $14,311 → $9,567 | $4,662 → $3,674 | $19,606 → $15,344 | $12,294 → $6,822 | $35,589 → $24,467 |
| Lucid 50K, 40% rule | $26,920 → $25,039 | $15,318 → $7,925 | $51,450 → $43,930 | $26,798 → $21,836 | $81,243 → $66,984 |

Read that way, keeping the trade made more in every account and window except Topstep 50K's 3-year design. No reading
we tried reproduces the note's Lucid 25K ($30.2k → $47.2k), so the gap between the two engines' accounts is still open;
comparing the two October exports trade by trade is how to find it. (It did: see follow-up 2.)

**Skipping the funded overnight trade in your plan** (`plan_v27.py --skip` → `skip_final.csv`, `skip_slow_start.csv`,
`skip25k/`). Your plan as v2.7.2 runs it (the ORB leg from $25,000), with the trade skipped in every funded account,
Lucid and Topstep, and kept in evaluations, as the advice put it. Checks: the runs with the trade reproduce
`variants_final.csv` and `variants_slow_start.csv`; with every Lucid account on round 7's class (the class the skip
versions use) and the book's legs, the slow start and every field of every $500 / $1,000 run (`switch25k/`) come out
the same.

| Your plan as v2.7.2 runs it | Starts | First payout, typical month: with / without | Ran out of money: with / without | Money made: with / without |
|---|---|---|---|---|
| Full plan, money added when needed: 3 years, typical | 48 | 1.5 / 1.6 | - | $313,381 / $263,530 |
| Full plan: the worst start, 3 years | 48 | | - | $223,013 / $137,466 |
| Started slow with $1,000, never more: 4 years, typical | 153 | 2.3 / 2.6 | 2 / 15 | $322,035 / $165,418 |
| Started slow with $3,000, never more: 4 years, typical | 153 | 2.3 / 2.6 | 3 / 3 | $455,740 / $326,767 |
| $500, one Lucid 25K eval at a time, 40% rule: 2 years, starts that kept going | 205 | 2.2 / 2.5 | 105 / 123 | $132,764 / $131,902 |
| $1,000, the same | 205 | 2.5 / 2.8 | 52 / 94 | $144,733 / $102,253 |
| $1,000, one Lucid 25K eval at a time with the add-on | 205 | 2.2 / 2.5 | 49 / 120 | $137,529 / $97,524 |

- **The advice's premise holds for single funded accounts** (round 7's table above), and partly in your plan: within 2
  years more starts reached a first payout in 10 of the 16 $500 / $1,000 ways in (fewer in 3, the same in 3); with $500
  and one Lucid 25K eval at a time, 195 of 205 against 184.
- **But your plan did worse without the trade on every other measure.** In all 16 ways in more starts ran out of money
  and the starts that kept going made less after 2 years; the typical first payout came later in 15 (the same in 1).
- The full plan without the trade: a typical start had $263,530 after 3 years against $313,381 (1 in 10 below $235,392
  against $247,360, worst $137,466 against $223,013); the car came at a typical 16.0 months against 12.3; its worst 12
  months after the first year made $755 against $30,567. It needed a little less of your own money ($9,639 against
  $10,165 at most) and fell less from a high (-$28,620 against -$30,845).
- So the evidence on your plan says keep the overnight trade in funded accounts, as v2.7.2 does by default.

```bash
python3 -I r9_compare.py export FUT_DATA_DIR results_r9 2026-10   # the October trades, three versions
python3 -I r9_compare.py readings FUT_DATA_DIR results_r9         # readings.json
python3 -I r9_honest.py theirs FUT_DATA_DIR results_r9            # theirs.json
python3 -I plan_v27.py FUT_DATA_DIR results_plan_v27 --skip       # after --variants and --switch-budget
```

## Round 9 follow-up 2 (Nov 28 2026): the other engine's IB, and the day limit

*As first published, on the S&P 500 CFD input (Nov 27-28 2026). The result folders named here now hold the rerun on your S&P 500 futures, the decisions on both inputs are compared in* Real S&P 500 futures: the research rechecked *above, and this section's own figures are in git history (commit `3297aba`).*

**What the October comparison found** (the other assistant's report on its own engine):
- Its engine adds once (at most 2 entries), so the repeated-add reading of follow-up 1 is not its engine.
- Its "honest" runs used an IB that takes the first break on either side every day. With the indicator's IB (the
  drive's side on drive days, either side otherwise) its blind book makes $52.4 a day at a daily Sharpe of 0.111 in
  2024-26, next to our $56.05 and 0.126; it has retired its 0.066.
- Its IB matches ours on all 12 October days, $7-33 lower from its 1 tick of slippage a fill. Its pyramid differs on
  Oct 15 (about -$60 against our -$495.58) and Oct 16 (+$2,065 against +$2,290.05). On Oct 15 its 1-minute bars see the
  breakeven stop hit inside the 5-minute bar of the add; our 5-minute bars cannot, so ours exits at the next bar's open.
- Its overnight cutoff is an expanding quantile, and it took no trade on Oct 26.
- Its account simulation still favoured skipping the funded overnight trade (Lucid 25K over 3 years $64.9k with it,
  $84.7k without; Lucid 50K $131k / $143k; Topstep 50K $168k / $185k). It traced this to its $600 daily limit, which
  counts the day's realized P&L from the 18:00 open, the overnight trade's included, and asked whether our pools give
  the 09:35 legs a fresh $600 after a losing night.

**Our day budget.** They do not, and neither does the indicator:
- The trading day starts at the 18:00 open, and the overnight trade is its first leg.
- Each leg's planned risk (stop x contracts x $2) is held in the day budget until the next 18:00 open, win or lose
  (`usedRisk` in the Pine, reset only at the open).
- In the blind rebuild at Lucid 25K the overnight stop is capped to fit the budget, so whenever it trades it takes the
  whole $600 and no RTH leg trades that day.
- The export's budget_1200 column was a 50K account's budget; our Lucid 25K accounts get $600 (the budget scales with
  the max loss).
- Our Lucid Flex model has no daily loss limit (only the end-of-day max loss); the $600 is the indicator's own rule.
  (Follow-up 3: your 25K accounts have Lucid's $600 soft daily limit on; under the indicator's budget it was reached
  on 2 of 1,694 sessions as built.)

**Its rule in our engine** (`r9_honest.py limits` → `results_r9/limits.json`; reported, not decided on). The round 9
account class takes the day rule as a parameter:
- "risk": the indicator's, which gives round 9's pools and 3-year design exactly (checked);
- "net": its rule. A leg is taken if the open legs' risk plus its own, less the day's realized P&L (the overnight
  trade's included), fits the budget;
- "fresh": the overnight trade not charged to the day's RTH legs.

Checks on October 2026 at 1 MNQ:
- Under "risk" our engine gives the export's $600 column day by day.
- Under "net" without the overnight trade (what its engine traded), it matches its October day by day within $34 (its
  slippage) except Oct 15 and Oct 16. The month is $2,193.10 against its $2,337.40.

Net to you a year, with → without the funded overnight trade (5 funded + 5 evaluations, 12 start dates; 3-year
design: 25 monthly starts from Nov 2021, the total over 3 years, mean):

| Version, day rule | Account | Last 5 years | Dec 2019 - Nov 2021 | 2024 - Nov 2026 | 3-year design |
|---|---|---|---|---|---|
| Blind, the indicator's budget | Topstep 50K | $79,283 → $79,097 | $91,921 → $67,730 | $87,263 → $91,459 | $184,421 → $187,515 |
| | Lucid 50K add-on | $59,500 → $43,593 | $63,809 → $55,307 | $69,232 → $51,005 | $151,029 → $121,598 |
| | Lucid 25K, 40% rule | $26,793 → $24,081 | $30,450 → $25,230 | $33,820 → $28,417 | $66,551 → $60,809 |
| | Lucid 50K, 40% rule | $52,921 → $46,288 | $64,096 → $65,533 | $66,128 → $52,766 | $133,329 → $129,780 |
| Blind, its rule | Topstep 50K | $77,630 → $83,589 | $100,412 → $67,681 | $101,629 → $97,177 | $183,373 → $202,200 |
| | Lucid 50K add-on | $53,329 → $46,912 | $62,095 → $55,516 | $65,396 → $56,019 | $141,335 → $130,607 |
| | Lucid 25K, 40% rule | $28,674 → $27,258 | $30,200 → $26,205 | $38,894 → $30,238 | $74,047 → $66,625 |
| | Lucid 50K, 40% rule | $54,322 → $49,281 | $63,059 → $62,577 | $69,093 → $57,635 | $147,950 → $143,243 |
| As built, the indicator's budget | Topstep 50K | $73,075 → $69,742 | $65,030 → $46,203 | $91,752 → $84,926 | $207,174 → $208,526 |
| | Lucid 50K add-on | $58,262 → $53,831 | $50,837 → $42,277 | $69,455 → $65,297 | $169,536 → $157,104 |
| | Lucid 25K, 40% rule | $29,868 → $26,490 | $20,351 → $19,594 | $40,190 → $34,177 | $87,112 → $80,972 |
| | Lucid 50K, 40% rule | $55,669 → $57,013 | $57,594 → $37,583 | $73,712 → $67,353 | $158,253 → $160,327 |
| As built, its rule | Topstep 50K | $73,336 → $71,143 | $61,334 → $48,948 | $84,785 → $85,119 | $200,157 → $213,278 |
| | Lucid 50K add-on | $59,002 → $51,177 | $48,670 → $44,321 | $67,062 → $62,769 | $168,451 → $151,640 |
| | Lucid 25K, 40% rule | $30,536 → $27,186 | $21,662 → $20,982 | $42,481 → $36,003 | $92,133 → $82,775 |
| | Lucid 50K, 40% rule | $58,933 → $50,531 | $50,453 → $38,820 | $71,069 → $64,805 | $165,191 → $144,058 |

- **Topstep 50K:** under its rule the blind rebuild made more without the overnight trade over the last 5 years
  (+$5,959 a year) and in the 3-year design (+$18,827), as its engine found, but less in Dec 2019 - Nov 2021
  (-$32,731) and 2024-26 (-$4,452).
- **Lucid:** keeping the trade still made more at Lucid 25K (3-year design $74,047 against $66,625; its engine: $64.9k
  against $84.7k) and at both Lucid 50K setups, in every window.
- **So** the day rule explains its Topstep 50K result but not its Lucid 25K one.
- **As built, the book you trade:** keeping made more at Lucid 25K and with the Lucid add-on in every window under
  either rule, and at Topstep 50K over the last 5 years under either rule. Skipping made more in Topstep 50K's 3-year
  design under either rule (+$1,352 and +$13,121).
- **"Fresh":** with the overnight trade not charged to the RTH legs, keeping made more in every account and window,
  blind and as built. That would be a rule change and is not adopted: round 8 tested a close cousin (charging the
  overnight trade only its actual loss) and it failed at Topstep 50K.

**Per unit:** 1 MNQ a leg, a $600 day budget and no other account rule (`limits.json`, per_unit). Dollars a day,
daily Sharpe in brackets, blind rebuild:

| Day rule | 2021-2023: with → without | 2024 - Nov 2026: with → without |
|---|---|---|
| The indicator's budget | $31.74 (0.109) → $27.01 (0.091) | $47.23 (0.120) → $46.92 (0.118) |
| Its rule | $26.78 (0.088) → $27.04 (0.090) | $53.01 (0.127) → $50.68 (0.126) |
| Fresh after the night | $29.54 (0.097) → $27.01 (0.091) | $57.65 (0.138) → $46.92 (0.118) |

How this compares with its own per-unit figures ($60.7 → $66.7 a day in 2021-23, $42.4 → $44.6 in 2024-26):
- Under its rule our 2021-23 is slightly higher without the trade, the direction it reports.
- Its 2021-23 level is more than twice ours and above its own 2024-26 level. At 1 MNQ ours runs the other way, since
  NQ's ranges were larger in 2024-26. So its unit or window probably differs from ours; that needs confirming before
  the two sets of numbers are compared.

**The overnight cutoff** (`r9_compare.py cutoff` → `results_r9/cutoff.json`). The leg alone, 1 MNQ, stop 1.0 ADR, no
budget, round 9's fixed 0.8985 against an expanding cutoff (the 0.80 quantile of every earlier night's |score|, from
Feb 2011 on our S&P input):
- **2024-26:** 134 trades against 133, the same side on all 133 shared nights, $13.20 a session against $13.64.
- **2021-23:** 195 trades against 189, $1.77 a session against $2.53.
- **Oct 26:** our expanding cutoff was 0.8912, below that night's score of 0.9322, so on our scores it would have
  traded. Its engine's cutoff was above 0.9322, so its scores differ from ours, and that is worth checking next.

**What it means for your plan: nothing changes.**
- The indicator's own day budget is the rule you trade under. Under it, keeping the overnight trade made more, as
  built, at Lucid 25K, with the Lucid add-on and at Topstep 50K over the last 5 years.
- Your plan with the trade skipped did worse in every start size (follow-up 1).
- Even under the other engine's day rule, our engine still keeps the trade at both Lucid sizes.
- The open question is its Lucid 25K result. Next: its overnight scores and cutoffs, and its Lucid 25K account rules.

```bash
python3 -I r9_honest.py limits FUT_DATA_DIR results_r9    # keep vs skip under three day rules (limits.json)
python3 -I r9_compare.py cutoff FUT_DATA_DIR results_r9   # fixed vs expanding overnight cutoff (cutoff.json)
```

## Round 9 follow-up 3 (Nov 28 2026): Lucid's daily limit, the other engine's units and missing nights

*As first published, on the S&P 500 CFD input (Nov 27-28 2026). The result folders named here now hold the rerun on your S&P 500 futures, the decisions on both inputs are compared in* Real S&P 500 futures: the research rechecked *above, and this section's own figures are in git history (commit `3297aba`).*

**What the other assistant reported:**
- **Your Lucid 25K accounts** are Flex with the daily loss limit on, the cheapest option. Lucid lists it as a $600 soft
  limit, in evaluations and funded accounts alike. The session runs 18:00-16:45, so an overnight loss counts toward
  that day. Reaching the limit locks you out for the rest of the session but does not fail the account. Its engine
  flattens everything once realized plus open P&L reaches -$600, and asked us to add the limit.
- **Its units:** each day's P&L is scaled by today's NQ price ÷ that day's price (×2.06 on average in 2021-23, ×1.26 in
  2024-26). Its "1 unit" in the account simulation is 1 MNQ in today's-price terms. Its "2021-23" is Mar 2021 - Dec
  2023. At actual prices its 2021-23 without the overnight trade is about $32 a day.
- **Its overnight scores:** its S&P stretch score is missing from Oct 26 2026 on, and in 2024-26 it has 96 overnight
  trades (+$5,416 at actual prices, stop 1.0 ADR capped at $595) against our 133 (+$10,202). It misses about 28% of the
  nights and half the profit, which biases its keep-vs-skip toward skipping. It asked for our nights.
- **Its Lucid 25K model** is otherwise the same as ours: evaluations $1,250 target, $1,000 end-of-day trailing loss,
  40% rule; funded $1,000 trailing loss locking at +$100, payouts after 5 days of $100+ and $1,000 of profit, half
  the profit up to $1,000, at most 4.

**Lucid's daily limit in our model** (`r9_compare.py dll` → `results_r9/dll.json`):
- **Why it cannot bind under the indicator's budget.** The indicator holds at most $600 of planned risk in a session at
  25K, counting the overnight trade, and every leg's loss stops at its stop. Realized plus open P&L can therefore only
  reach -$600 as a stop fills, or by commission or a gap.
- **The evaluation.** It trades once a session with a stop capped at $600, so the same holds there.
- **How it was checked.** Every session of the MNQ file, for a fresh funded 25K account: budget $600, contracts by ADR
  as the pools size them, as built and blind. The check takes the legs the budget takes, then the lowest realized-plus-open value
  inside the session (5-minute bars, open legs at each bar's worst price), in the worst and the best order inside a
  bar.
- **As built, the indicator's rule:** -$600 was reached on 2 of 1,694 sessions with a trade:
  - Mar 16 2020, a limit-down halt night: the overnight trade's exit came after the halt, at -$652.16.
  - One day that ended $2.55 past -$600 at its stops.

  Flattening at -$600 would have added $54.71 in all. Under the other assistant's rule it was never reached (lowest
  -$594.58).
- **Blind:** -$600 was reached on 29 sessions. On 27 of them the overnight trade's stop, capped at the full $600, filled
  there; the day ends at -$601 to -$603 with commission. On the other 2 (Mar 24 and Jun 12 2026) it is reached only if
  the bar's low came after the pyramid's add and the IB's fill, in the same 5-minute bar; in the other order the
  session stays above -$415.
- **So adding the limit leaves the pools as they are:** a few dollars over 7 years, or at most $726 on those 2 blind
  days if the worse order is right.
- **Where its lockouts come from.** In the other engine a bad night locks out the drive because the engine takes legs
  the indicator's budget would not, and then the limit flattens them. In the indicator, a night whose planned risk
  leaves too little room keeps the drive out from the start, win or lose. Our pools already count that.

**Its units in an account simulation.** The account rules are fixed dollars ($600 daily limit, $1,000 max loss, $100
qualifying days, $1,000 before a payout). With P&L scaled by ×2.06 in 2021-23, each of those limits is in effect
about halved in those years: a $291 actual loss shows as $600 and trips the limit. That makes lockouts and failures
far more common in the early years and is likely to bias its keep-vs-skip as well. Price scaling is fine for comparing
edges across years, but not for an account simulation, which needs actual dollars.

**1 MNQ a leg in its window** (`results_r9/unit_mar2021.json`; blind rebuild, Mar 2021 - Dec 2023, actual prices,
dollars a day, with → without the overnight trade):
- no day budget: $31.70 → $30.40;
- the indicator's $600 budget: $32.61 → $29.29;
- its rule: $27.68 → $29.32.

Its "about $32 without" is next to our $30.40 without a budget.

**Our overnight nights for 2024 - Nov 20 2026** (`r9_compare.py nights`):
- `results_r9/overnight_scores_2024_26.csv`: every night's score, 748 nights, none missing.
- `results_r9/overnight_trades_2024_26.csv`: the 133 trades at the fixed 0.8985 (1 MNQ, stop 1.0 ADR, no budget, out
  at 09:30), +$10,201.82. By year: 2024 49 trades, +$377.44; 2025 35, +$3,086.18; 2026 49, +$6,738.21.

```bash
python3 -I r9_compare.py dll FUT_DATA_DIR results_r9      # Lucid's $600 soft daily limit at 25K (dll.json)
python3 -I r9_compare.py nights FUT_DATA_DIR results_r9   # the overnight nights of 2024-26, and 1 MNQ in Mar 2021 - Dec 2023
```

## Round 9 follow-up 4 (Nov 28 2026): the account simulations, and the budget's cushion cap

*As first published, on the S&P 500 CFD input (Nov 27-28 2026). The result folders named here now hold the rerun on your S&P 500 futures, the decisions on both inputs are compared in* Real S&P 500 futures: the research rechecked *above, and this section's own figures are in git history (commit `3297aba`).*

**What the other assistant reported:**
- Its day engine had no planned-risk reservation. It now uses the indicator's budget as it read it: the overnight
  trade reserves its capped stop (up to $595) from 18:00, the drive 0.50 ADR, the IB 0.25 ADR. A leg enters only if
  the risk already used plus its own fits $600, and realized P&L frees nothing.
- **Per unit, the two engines now agree.** Blind, drive-side IB60, 1 MNQ, actual prices, Mar 2021 - Dec 2023, with →
  without the overnight trade, a day:

  | Budget | Its engine | Ours |
  |---|---|---|
  | None | $26.75 → $29.79 | $31.70 → $30.40 |
  | The indicator's | $30.68 → $28.64 | $32.61 → $29.29 |

  Under the budget its $600 limit is never reached, as here.
- **Its account simulation:** 5 funded + 5 evals, max payouts, fees, in actual and today's dollars; 36-month starts
  Nov 2021 - Nov 2023 and 12-month starts 2024 - Nov 2025. Skipping won 11 of 12 cells (Lucid 25K, Lucid 50K, Topstep
  50K). Lucid 25K, keep → skip:

  | Dollars | 36 months | 12 months |
  |---|---|---|
  | Actual | $52.2k → $65.9k | $17.6k → $24.4k |
  | Today's | $69.5k → $79.3k | $20.5k → $34.4k |

  The one exception was Lucid 50K, actual dollars, 36 months ($127k → $119k). Its mechanism: the blind overnight
  trade's stop of about $595 fills the budget, so the drive is refused on 92-221 sessions and the IB on 70-170 a
  window. The trade's single-night swings against a $1,000 trailing max loss cost more paid months than its extra
  $2 a day.
- **Its overnight scores**, rebuilt from ES (its old S&P feed dropped the weeks of the daylight-saving gap):
  - 136 trades at 0.8985 in 2024-26 (121 with its expanding cutoff). 115 nights are shared with ours, all on the same
    side, P&L correlation 0.94.
  - Of our 18 other nights: 6 are after its NQ file ends (Nov 3 2026), and 7 are sessions it marks invalid (holidays,
    and a thin stretch of its NQ feed, Jul 23 - Aug 7 2026). Oct 26 has no score, and 3 are below its cutoff.
  - Its score runs above ours on both signs (Apr 7 2025: +2.99 against our +2.74; May 10 2024: -0.81 against -0.90).

**Its designs in our engine** (`r9_honest.py design` → `results_r9/design.json`). Monthly starts, total net to you a
start (mean), keep → skip, under the indicator's budget. Contracts by ADR are the indicator's: round(350 x size / ADR),
1-10 MNQ at 25K, so 2 on many 2021-23 days and 1 today. The other sizing is its own, 1 MNQ a leg. With contracts by
ADR, 36 months reproduces round 9's 3-year design exactly.

| Version, account, contracts | 36 months from Nov 2021 - Nov 2023 (25 starts) | 12 months from Jan 2024 - Nov 2025 (23 starts) |
|---|---|---|
| Blind, Lucid 25K, by ADR | $66,551 → $60,809 | $28,587 → $24,570 |
| Blind, Lucid 25K, 1 MNQ | $54,682 → $53,853 | $26,264 → $22,614 |
| Blind, Lucid 50K add-on, by ADR | $151,029 → $121,598 | $59,622 → $51,893 |
| Blind, Lucid 50K add-on, 1 MNQ | $66,675 → $67,791 | $36,350 → $30,513 |
| Blind, Lucid 50K 40%, by ADR | $133,329 → $129,780 | $58,589 → $50,110 |
| Blind, Lucid 50K 40%, 1 MNQ | $56,371 → $71,814 | $33,390 → $28,542 |
| Blind, Topstep 50K, by ADR | $184,421 → $187,515 | $69,978 → $71,588 |
| Blind, Topstep 50K, 1 MNQ | $81,588 → $76,686 | $41,976 → $33,126 |
| As built, Lucid 25K, by ADR | $87,112 → $80,972 | $33,074 → $30,325 |
| As built, Lucid 25K, 1 MNQ | $72,145 → $53,558 | $25,876 → $21,802 |
| As built, Lucid 50K add-on, by ADR | $169,536 → $157,104 | $58,365 → $55,868 |
| As built, Lucid 50K 40%, by ADR | $158,253 → $160,327 | $55,305 → $55,125 |
| As built, Topstep 50K, by ADR | $207,174 → $208,526 | $73,883 → $71,747 |

Our refusal counts agree with its mechanism. For a fresh 25K account, on the nights the overnight trade was taken
from Nov 2021 to Nov 2026:
- **Blind:** the budget refused the drive on 203 of the 203 nights with a drive signal (174 at 1 MNQ), and the IB on
  163 of 171 (123 at 1 MNQ).
- **As built:** the drive on 93 of 206, the IB on 131 of 310 (by ADR).

**The cushion cap.** The indicator's day budget is min($600, cushion - $10) at 25K, and below a $200 cushion it takes
no funded trade (`room` in the Pine and in the round 9 account class). So the overnight trade's capped stop shrinks
with the cushion, and one overnight loss cannot take an account through its floor. The other assistant described a
flat $600. Run that way in our engine (blind, Lucid 25K, keep → skip):

| Budget, contracts | 36 months | 12 months |
|---|---|---|
| The indicator's, by ADR | $66,551 → $60,809 | $28,587 → $24,570 |
| The indicator's, 1 MNQ | $54,682 → $53,853 | $26,264 → $22,614 |
| Flat $600, by ADR | $63,766 → $68,941 | $26,603 → $28,073 |
| Flat $600, 1 MNQ | $55,348 → $60,140 | $23,292 → $24,699 |
| Flat $600 and no $200 stop, by ADR | $68,217 → $77,298 | $28,325 → $30,421 |
| Flat $600 and no $200 stop, 1 MNQ | $80,339 → $71,094 | $26,742 → $28,780 |

- With the indicator's budget, keeping won in 4 of 4 cases.
- With a flat $600, skipping won in 7 of 8, as in its engine.
- So the Lucid 25K disagreement left is the budget's cushion cap. Its engine needs the indicator's min($600, cushion
  - $10) and the $200 stop.

**One account day by day** (`r9_honest.py acctlog` → `results_r9/account_log_2024-01-02.csv` and `.json`). A fresh
funded Lucid 25K account from Jan 2 2024: blind, the indicator's budget, 1 MNQ, keep and skip. Every session's legs,
refused legs, P&L, balance, floor, qualifying days and payout, for the other assistant to compare session by
session.
- Both paid out on Jan 19 2024 ($695.67 keeping the trade, $684.42 skipping it; half the profit). That left about
  $590 above the floor, now locked at +$100.
- Three losing sessions (Jan 22-24) took the cushion under $200, and it stopped trading on Jan 25.
- On Jan 24, keeping: the overnight trade lost $230.58 and the drive was refused. Skipping: the drive lost $40.45.

**Its score source.** Our score comes from an S&P 500 CFD:
- the research used HistData's SPXUSD 1-minute bars (gaps filled from Dukascopy), in 30-minute buckets of the
  09:30-16:00 session;
- the indicator reads OANDA:SPX500USD on 30-minute bars.

ES futures can shift it.

**Its units point.** It argues that today's dollars are the right model for the future. Agreed that actual dollars
show what the account would have done then. The indicator sizes funded legs by ADR, so its dollar risk a trade stays
near today's in every year. Actual-dollar runs with that sizing therefore already model today's risk against the
fixed-dollar limits.

**For your plan: nothing changes.** Under the indicator's budget, keeping the overnight trade came out ahead at Lucid
25K in every design, blind or as built, and the funded skip switch stays off by default.

```bash
python3 -I r9_honest.py design FUT_DATA_DIR results_r9            # its account designs, both sizings, flat budgets
python3 -I r9_honest.py acctlog FUT_DATA_DIR results_r9 2024-01-02 # one funded Lucid 25K account, day by day
```

## Exports for the other engine (Nov 29 2026): F8's exact rule, its trades, and the drive + IB per session

*Correction (Nov 30 2026): the F8 here is as first run, with the wrong entry (see the correction at the top). With the entry corrected the
published setting makes $11,344 out of sample (t 1.42), not $27,261, and the F8 rows of the outcome table below become $54,481 / $48,906 / $94,116 a year
(months paid 61.9% / 61.9% / 72.0%) in place of the overnight trade and $33,792 / $41,009 / $68,167 in place of the IB (upper bounds; see the correction at the top). The drive + IB figures
are unaffected.*

`r9_compare.py f8` and `r9_compare.py driveib` (results in `results_r9/`). Every row is checked against the engine:
each F8 trade's P&L equals `r7_accounts.precompute`'s leg (the one the account pools trade), and the screen's totals
are reproduced to the cent (design 593 trades, $13,828.45; out of sample 775 trades, $27,260.72); each drive + IB
leg equals `engine.pyramid` / `engine.ib_breakout`, each day equals `r9_honest.unit_day`, and the mean is the
published $30.40.

**F8, as the account pools trade it** (round 7's selected setting `F8|stretch|k0.2|until13:00|stop_0.25adr`):

- **Stretch X:** for each session, min(RTH high - RTH open, RTH open - RTH low) on the 09:30-16:00 ET 5-minute
  bars; X is its mean over the 10 most recent earlier sessions that have all 78 RTH bars (half days and sessions
  missing a bar are passed over). Prices as recorded.
- **Reference:** the open of the 09:30-09:35 bar.
- **Orders:** a buy stop at open + 0.2 X rounded up to the 0.25 tick and a sell stop at open - 0.2 X rounded down,
  OCO, live on the 5-minute bars from 09:35 through 12:55 (09:35:00-13:00:00). The first touch fills at the level,
  or at the bar's open if it opened beyond it; the other order is cancelled; one trade a day at most; a bar that
  touches both levels before either filled means no trade that day.
- **Stop:** 0.25 ADR from the fill price, not rounded to the tick, live from the fill bar itself (reached inside
  the fill bar: out at the stop there); a later bar that opens beyond it fills at its open. ADR is the mean RTH range
  of the last 14 sessions with all 13 half-hour RTH buckets.
- **Target:** none. **Exit:** the 15:55 bar's close (16:00). The screen used the 16:00 bar's open.
- **Costs:** $1.00 per contract round turn, no slippage in the pools; the screen, and the pools' 1-tick run, add 1
  tick on each fill. Half days are not traded in the pools (the screen traded them).
- **Size:** round(350 x m / ADR) MNQ, at least 1, at most the account's cap: the same contracts as the book's
  other legs that day. m = 2 at 50K (cap 20 at Lucid 50K, 6 at Topstep 50K), m = 1 at Lucid 25K (cap 10; F8 ran at
  25K only in the NQ 2017-19 pools).
- **Day budget:** $600 x m ($1,200 at 50K, $600 at 25K), never more than the cushion above the loss limit less
  $10 x m, set at the session's start. Legs are taken in the order of their entries - in the book the overnight trade
  first (0.5 ADR x $2 x n), then the pyramid at 09:35 (0.35 ADR x $2 x n, the book's pyramid as built), then F8 and
  the IB at their fill bars (the IB first when both fill in one bar) - each only if its planned risk still fits: F8's
  is 0.25 ADR x $2 x n, as is the IB's, held for the rest of the day, win or lose; and only if no taken position is
  open on the other side at its entry.
- **Evaluations:** F8 is not traded in them. In "F8 in place of the overnight trade" the funded accounts trade
  F8, the pyramid and the IB, and the evaluations trade as built. (Round 7 reported F8 as an eval trigger separately.)

**Where F8 was picked:** on the user's MNQ file alone (no S&P input). Design period: from the first session it could
trade (Dec 24 2019) to Dec 30 2022, 593 trades. Of 60 F8 settings (X the prior RTH range, ADR or the stretch; k 0.2
to 0.6; live until 13:00 or 15:30; stop at the open or 0.25 ADR), the one with the highest t of daily net P&L in
ADR units (days without a trade as 0; 1 tick a fill) was chosen: t 3.19, $13,828 at 1 MNQ. Out of sample, looked at
once: Jan 3 2023 - Nov 20 2026, 775 trades, t 3.45 in ADR units, $27,261 at 1 MNQ with 1 tick a fill ($27.10 a
session over 1,006 sessions, daily Sharpe in dollars 0.099), up in all four years; without slippage and out at the
15:55 close, $28,058 ($27.89 a session; $27,992 without the 30 half-day trades, which the pools skip). Two limits on that label: replacing the overnight trade with F8 was allowed
because F8 beat it in that same out-of-sample window (PREREG_R7.md, addendum 2), and the account tests ran over the
last 5 years and since Dec 2019, which include the design period. So F8's setting is out of sample from Jan 3 2023;
the swap is out of sample only on data no decision used, your NQ Jan 2017 - Jun 2019 (above).

`f8_trades.csv`: every F8 trade on the file (1,368, Dec 24 2019 - Nov 20 2026): side, the 09:30 open, X, both
stop levels, fill bar, entry, stop, exit time, price and reason, P&L at 1 MNQ as the pools trade it, its risk, ADR,
half day, and the screen's P&L.

**Drive + IB per session** (`drive_ib_2021-03_2023-12.csv`): Mar 1 2021 - Dec 31 2023, the blind rebuild as round 9
ran it, 1 MNQ a leg, $1.00 a round turn, no slippage, no overnight trade, no budget; one row per session (735, days
without a trade included): date, pyramid $, add filled, IB side, IB entry bar, IB $, the day, then the drive, the
first 5 minutes in ADR, ADR, every price and time, and a note.

- Drive: the 09:30 bar's move (09:35 close - 09:30 open) of at least 0.05 ADR. The pyramid enters at the 09:35
  close, stop 0.50 ADR, one add at +0.10 ADR (at the level, or the bar's open on a gap), the stop to breakeven after
  the add, a trail 0.50 ADR behind the best price, out at the 15:55 close. In each bar the stop is checked first,
  then the best price, the add and the trail.
- IB: the 09:30-10:30 range; stop orders 1 tick beyond it, live on the 10:30-12:55 bars; on drive days the drive's
  side only, otherwise both (first touch); stop 0.25 ADR, target 0.50 ADR filled only on a 1-tick trade-through, a
  stop reached inside the fill bar counts (6 trades), out at 16:00.
- $22,344.56 over 735 sessions, $30.40 a session: the pyramid $12,745.96 on 532 drive days (438 adds), the IB
  $9,598.60 on 434 trades (277 days without a fill, none with both sides in one bar). Half days (22) are not
  traded; trading them would make it $30.19. The CSV's dollars are rounded to the cent row by row (stops and targets
  are not on the tick), so its columns sum to $22,344.58 ($12,745.95 and $9,598.63). The summary json also has
  each month's totals and counts (`by_month`).
- Where engines usually part: stops, targets, adds and trails are not rounded to the tick; the IB target needs a
  trade-through; a stop inside the fill bar counts; gap fills at the open; the ADR (14 full sessions, RTH only).

**The other assistant's Lucid outcome measures on our pools** (`r9_compare.py outcomes` → `results_r9/f8_outcomes.json`;
5 funded + 5 evals, 12 start dates every 5 sessions from Nov 15 2021, each run to Nov 20 2026; they converge to one
path within months). "Months paid" is the share of calendar months in which any account of the pool was paid (the
window's first and last months count, partial as they are). Two dry-spell measures: ours counts gaps of 4 x 30.44
days or more between pool payouts (from the window's start to the first payout, between payouts, and from the last
to the window's end); the other assistant's is the longest run of unpaid calendar months, and the share of 12-month
windows (started monthly) whose longest run is 4 months or more. Each figure is the mean of the 12 starts; `by_start`
in the json gives each start's own.

| Pool | Version | Net a year | Months paid | Gaps >= 4 x 30.44 days | Longest gap (months) | Longest unpaid run (calendar months) | 12-month windows with a run >= 4 | Daily SD of the pool's cash |
|---|---|---|---|---|---|---|---|---|
| Lucid 50K, 40% rule | as built | $46,408 | 60.3% | 2 | 6.4 | 6 | 41.5% | $968 |
|  | without the overnight trade | $54,137 | 63.6% | 0 | 3.6 | 3.25 | 0.5% | $1,170 |
|  | F8 in place of the overnight trade | $66,092 | 68.6% | 1 | 6.7 | 6 | 23.1% | $1,305 |
|  | F8 in place of the IB | $54,933 | 65.3% | 1.17 | 9.1 | 8 | 27.2% | $1,124 |
| Lucid 50K, add-on | as built | $58,958 | 66.8% | 2 | 6.1 | 5 | 36.9% | $1,160 |
|  | without the overnight trade | $56,295 | 70.2% | 0 | 4.0 | 3 | 0.0% | $1,090 |
|  | F8 in place of the overnight trade | $69,231 | 75.3% | 1 | 4.6 | 4 | 19.0% | $1,233 |
|  | F8 in place of the IB | $59,370 | 67.0% | 1.17 | 6.8 | 6 | 23.1% | $1,148 |
| Topstep 50K | as built | $71,651 | 72.0% | 1 | 6.4 | 5 | 20.5% | $1,299 |
|  | without the overnight trade | $70,630 | 68.5% | 0 | 4.0 | 3 | 0.0% | $1,213 |
|  | F8 in place of the overnight trade | $105,242 | 77.0% | 1 | 4.6 | 4 | 19.0% | $1,723 |
|  | F8 in place of the IB | $98,798 | 70.3% | 1.17 | 6.8 | 6 | 23.1% | $1,774 |

Every version has a long dry spell that begins in the second half of 2023. The book as built went without a payout
from Sep 2023 to Mar 27 2024 (6.1 to 6.4 months), and at Lucid it had a second one, from Oct 31 2025 (40% rule, 6.4
months, its longest) or Dec 31 2025 (add-on, 4.4 months) to May 14 2026; neither F8 version has a gap of 4 x 30.44
days there. F8 in place of the overnight trade went without one until Feb 2 2024 (4.6 months; 6.7 at Lucid 40%, from
Jul 13 2023, a little longer than the book's longest there); F8 in place of the IB until Apr 15 2024 (6.8 months; 9.1
at Lucid 40%, from Jul 13 2023); the book without the overnight trade from Sep 20 2023 to Jan 19 2024 with the add-on
and at Topstep, 121 days, less than a day short of 4 x 30.44 (at Lucid 40% its longest was 111 days, Nov 6 2025 to
Feb 25 2026). Against the book as built, F8 in place
of the overnight trade paid in more months in all three pools, with fewer or as many long gaps, unpaid runs no
longer, fewer dry 12-month windows, and a larger daily swing. F8 in place of the IB (the overnight trade kept: the
other assistant's r141 structure, with our F8 rule) was mixed, and its worst dry spell was longer than the book's in
every pool. The calendar measure also counts the wait for the first payout: the 3 starts in November 2021 have none
until Feb 10 or March 2022, and a March payout makes Nov - Feb a run of 4 (at Lucid 40% without the overnight trade,
that version's only one). Our 12-month windows are slices of one continuous path, so only the windows that open at
the start hold that wait; windows that each start fresh would all hold it.

**How F8 shares the day budget** (as first run; `r9_compare.py refusals` → `results_r9/f8_budget.json`; the first start, Nov 15
2021 to Nov 20 2026, counted in the pools' own leg choice, which is checked to give the same pool events). With F8 in
place of the overnight trade, F8 was taken on 96.6% to 98.2% of the times it triggered in a funded account and the
pyramid on 98.3% to 99.0%, but the IB on only 74.5% to 77.6%: 16.5% to 19.3% of its fills found the budget spent
and 5.9% to 6.2% met F8 open on the other side. In the book as built the overnight trade, taken first, leaves the
pyramid refused by the budget 14.6% to 15.9% of the time and the IB 12.7% to 14.4%; without the overnight trade,
2.9% to 3.8%. On drive days F8 adds to the drive: on all 560 sessions of the last 5 years with both
legs (955 F8 trades and 626 drive days, full sessions), F8 filled on the drive's side, and the two legs' P&L
correlate at 0.53 on those days. At a full day budget, session by session (no account path), F8 in place of the
overnight trade costs the IB 18.0% of its fills at Lucid 25K in 2021-23 (12.2% to the budget, 5.8% to F8 open on the
other side; 0.0% without F8) and 24.3% in 2024-26 (17.8% and 6.5%, against 4.2% without F8); 19.5% and
20.1% at Lucid 50K. The three RTH legs' planned risks, 0.85 ADR x $2 x n, overrun $600 at 25K on 45.7% of full
sessions in 2021-23 and 55.5% in 2024-26, but all three trigger on only 175 and 182 of the 534 and 522
sessions with an IB fill; there the IB is refused 37.1% and 46.2% of the time at 25K (`f8_budget.json`, "the three
RTH legs at a full day budget").

**The gap with the other engine** (Mar 2021 - Dec 2023, the same 735 sessions and 22 half days on both sides):
$22,344.56 here against $23,356.07 there. The pyramid: $12,745.96 on 532 drive days and 438 adds
here, $12,580.38 on 529 and 432 there. The IB: $9,598.60 here against $10,775.67, both on 434 trades. By exit:
targets 108 / $25,197.43 against 111 / $25,634.46; stops 208 / -$25,488.83 (6 of them inside the 5-minute fill bar)
against 205 / -$25,150.37; 16:00 exits 118 / $9,890.00 against 118 / $10,291.57. Managed from the next bar
instead, the 6 fill-bar stops make -$161.61 instead of -$460.88: only 2023-03-13 changes, to a target, +$299.27.
That bar opened at 11,886.25, already under the stop level (11,898.62), and its low (11,883.00) was 3.25 points under
the open, so the low most likely came before the rally through the entry (11,948.50); 5-minute bars cannot show the
order. Both engines report the same rules, so we put the other $878 down to the data: ours is the user's MNQ file
(MNQ's front contract as traded, 5-minute bars), the other's NQ in 1-minute bars. A join on the date will show it day
by day (`drive_ib_2021-03_2023-12_fillbar_stops.csv` has the 6 fill bars).

**Day by day with the other engine** (Nov 29 2026; it sent its rows as text for the 11 months whose counts differ and
for 2023-06; they are not in this repo). Of 261 sessions, 244 traded alike, and 229 of those are within $20 on both
legs (the other engine minus ours: -$38.59 on the pyramid, +$2.83 on the IB). The 17 that traded differently: 5
drives within 1 point of the 0.05 ADR line; 4 adds where our 5-minute high or low got 0 to 3 ticks past the add level;
3 IB fills a tick or a few minutes apart with the same outcome; 3 IB days where the two series' IB extremes or the
prints that filled us differ by 2.75 to 6.50 points (2021-04-26, 2021-04-28, 2022-09-29); and 2 open: 2021-04-27,
where our 09:30 move is 5.16 points short of the line, and 2022-06-21, which the other engine did not trade (our half
day is 2022-06-20, Juneteenth observed). Of the 15 days that traded alike but ended more than $20 apart, 14 are the
pyramid's add bar: the breakeven stop the add sets works from the next bar, and in 348 of our 438 adds
(79.5%) the add bar also traded back to the entry, which a 5-minute bar cannot order (the engine counts
the trip as before the add); the 15th is an IB target our lowest low missed by 1.26 points. The other engine's own
5-minute run of the same NQ data reads the pyramid $595.55 (4.7%) above its 1-minute run and the IB $520.54
(4.8%) below it: our 5-minute engine likely flatters the pyramid and understates the IB by about as much, and
drive + IB nets to +$75.01. The counts are in `drive_ib_2021-03_2023-12_summary.json`.

## Data (history: the research's earlier series)

*Everything from here to the end describes the research on its earlier series (the Nasdaq-100 CFD from 2011, the user's earlier NQ export, Yahoo's MNQ bars). Since Nov 23 2026 no published figure comes from them: see* Your MNQ file and real S&P 500 futures *above.*

| Use | Source | Period |
|---|---|---|
| Real MNQ futures check | Yahoo `MNQ=F` 5-min bars (the only free real MNQ minute data; Databento not used) | 2026-09-09 → 2026-11-17 |
| Long history | HistData `NSXUSD` (Nasdaq-100 CFD) 1-min bars, MNQ sizing ($2/pt) | 2010-11 → 2026-11-13 |
| S&P stretch score | HistData `SPXUSD` (S&P 500 CFD) 1-min bars, the research's own source | same |

**HistData timestamp bug (affects the original research too):** from 2019 on, every session inside the US/EU
daylight-saving mismatch weeks (2nd Sunday of March → last Sunday of March, last Sunday of October → 1st Sunday of
November) is labelled one hour early: its "09:30" is really 10:30 New York time. That is 137 S&P and 122 Nasdaq
sessions, about 7% of 2019+ sessions. `prep_data.py` detects each session's open label and shifts those sessions.
After the fix the CFD matches real MNQ futures: correlation of the 18:10→09:30 move 0.98, of the 09:30→09:35 drive
0.9997, of 09:35→16:00 0.9998; replaying the same trades on CFD vs MNQ differs by ~$25 per trade on average.
(The bug did not inflate the research much: overnight-signal t-stat 4.3 on raw vs 4.1 on fixed data.)

**Bad prints (Nov 22 2026):** Yahoo's MNQ=F bar at 15:00 ET on Oct 30 2026 had a false high 1,229 points above the
market, and the user's NQ export one false high on Jan 26 2021. Both are repaired at the source (`clean_prints.py`), and
every ONR Book result was rerun on the repaired data. See *Two bad prints repaired*.

## Results

All runs: Pine fill rules, $1 commission per MNQ round turn, no extra slippage unless stated. "Lifecycle" = one Lucid
Flex 25K at a time: eval → funded → $500 payouts until blown / abandoned (cushion < $200) / 5 payouts → buy the next
eval next session; statistics averaged over start dates every ~2 months. Net $/yr = payouts × $450 (90% split) −
evals × $60.

### Eval pass rate (new eval started on every session)

| | 2011–18 | 2019–26 |
|---|---|---|
| v1 | 43.7% (median 10 sessions) | 47.7% (9) |
| v2.1 | 44.4% (10) | 47.5% (9) |

Coin-flip sides on the same brackets (10 seeds, 2011–20 / 2021–26 split): 30.9% / 36.8% mean, best 33.5% / 41.4%,
vs the strategy's 42.9% / 50.4%. The tight bracket passes 34.1% / 36.1%; the paid 50% consistency add-on 42.0% / 49.0%
(no gain); dropping the news skip 39.8% / 49.3%.

### Lifecycle: payouts and dry spells

| | Payouts / yr | Months with a payout | Net $/yr | Longest dry spell: median / worst |
|---|---|---|---|---|
| v1, 2011–18 | 1.4 | 11.5% | $489 | 26.7 / 36.2 months |
| v1, 2019–26 | 7.4 | 43.4% | $2,742 | 13.1 / 14.5 months |
| **v2.1, 2011–18** | **5.2** | **33.3%** | **$1,552** | **11.9 / 12.4 months** |
| **v2.1, 2019–26** | **9.0** | **53.3%** | **$3,527** | **6.5 / 8.7 months** |

- More accounts that each buy one eval when empty multiply payouts but leave the longest dry spell unchanged, because
  every account trades the same signals; see "Several accounts" for what does help.
- The dry-spell statistic is noisy: changing the sizing reference ADR from 350 to 250 or 450 moves the worst 2019–26
  spell between 8.6 and 14.5 months. Treat any single "longest dry spell" number, including these, as ±5 months.
- Not adopted (tested, no consistent gain in both halves): wider overnight stop (0.75 / 1.0 ADR; it eats the day
  budget and crowds out the pyramid and IB), dropping the funded overnight leg, dropping the IB leg (much worse),
  pyramid-only.

### Robustness of v2.1 (one account: payouts / yr, worst dry spell)

| | 2011–18 | 2019–26 |
|---|---|---|
| base | 5.2, 12.4 months | 9.0, 8.7 months |
| 2× commission + 1 tick slippage per side | 4.0, 25.5 months | 8.1, 7.8 months |
| every entry 1 minute late | 4.8, 12.5 months | 7.0, 7.4 months |

In the calm, small-range 2011–18 market the book is fragile to costs and timing; in 2019–26 it holds.

### Funded book by year ($, full day budget every session, no account resets)

v1 (1 MNQ): positive in 16 of 16 full years, but only +$432 to +$1,613 a year until 2019.
v2.1 (ADR-sized): positive in 16 of 16 full years, from +$1,384 (2017) and +$1,435 (2023) to +$15,834 (2026 to Nov 13).
Daily Sharpe of the v2.1 funded book: 1.17 (2011–18), 1.82 (2019–26).

### Real MNQ futures, 5-min bars, 2026-09-09 → 2026-11-17 (50 sessions; v2.1 at 25K — the final 50K run is below)

- Eval: 40 of 48 rolling starts passed (all 8 failures started Oct 28 – Nov 6).
- Funded legs at 1 MNQ each, no budget: overnight 15 trades +$2,425, pyramid 24 trades +$5,781, IB 43 trades +$1,784.
- Funded book with the day risk budget: v1 69 trades +$8,289; v2.1 66 trades +$8,358 (49% and 50% winners; 1 MNQ
  either way).
- These are on the repaired data (*Two bad prints repaired*, below). Before the repair: legs +$2,325 / +$5,608 (23
  trades) / +$1,623; book v1 68 trades +$7,499, v2.1 65 trades +$7,568.
- 50 sessions in a strongly trending market say little about the future; the 15-year results matter more.

### Several accounts (`portfolio.py`)

Lucid (Nov 2026): at most 5 funded accounts and 10 accounts in total per household; copy trading between your own
accounts is allowed, opposing positions across accounts are not. Net = payouts × 90% − evals × $60; averages over 6
start dates per period.

| v2.1 | Net $ / yr (2011–18 / 2019–26) | Payouts / yr | Months with a payout | Longest dry spell |
|---|---|---|---|---|
| 1 account | $1,755 / $2,980 | 5.6 / 7.9 | 35% / 48% | 12.4 / 8.0 months |
| 5 accounts, each buys an eval when empty | $8,823 / $14,860 | 28 / 39 | 35% / 50% | 12.4 / 8.0 months |
| 5 accounts + 1 reserve eval each | $9,987 / $17,675 | 34 / 49 | 41% / 58% | 11.2 / 6.5 months |
| **5 funded kept full from an eval pool (10 max, ≤ 1 new eval a day)** | **$11,620 / $16,919** | **37 / 48** | **59% / 67%** | **7.6 / 6.5 months** |

- Pool, net by calendar year (started Feb 2011): 2011 $4.6k · 2012 $14.4k · 2013 $7.5k · 2014 $19.2k · 2015 $9.9k ·
  **2016 $0.4k** · 2017 $11.9k · 2018 $18.9k · 2019 $14.5k · 2020 $13.0k · 2021 $17.7k · 2022 $12.4k · **2023 $0.2k** ·
  2024 $30.8k · 2025 $22.0k · 2026 $24.2k (to Nov 13). Worst 12 months: −$6.0k (2011–18) / −$3.5k (2019–26).
- Plain 5 accounts, net by calendar year (same start): 2011 $9.3k · 2012 $12.5k · 2013 $9.9k · 2014 $16.4k ·
  **2015 −$0.9k** · 2016 $5.4k · 2017 $9.9k · 2018 $7.7k · 2019 $9.6k · 2020 $14.4k · 2021 $12.8k · 2022 $8.0k ·
  2023 $4.1k · 2024 $24.9k · 2025 $24.9k · 2026 $18.2k.
- With 2× commission + 1 tick slippage: pool $5.1k / $16.3k a year (longest gap 15.9 / 6.4 months); plain 5 accounts
  $2.9k / $13.8k.
- The pool buys ~80 evals a year (~$4,800 at $60, included above); it assumes a passed eval can wait until a funded
  slot frees up. Five accounts bought on the same day are exact copies of one account (same days, same blow-ups).

### Dry spells: what causes them and what was tried

Gaps of 5 months or more with no payout from any of 5 accounts (staggered a week apart, 2011–2026), with what the
strategy itself made meanwhile (continuous funded book, full budget, no resets; its average is +$654 a month):

| Gap | Strategy P&L during it | Eval pass rate in it | Kind |
|---|---|---|---|
| Jul 2014 → Jul 2015 (12.4 mo) | +$9,106 | 27% | eval bottleneck |
| Aug 2015 → Jun 2016 (10.8 mo) | +$259 | 43% | flat |
| Jul 2012 → Jun 2013 (10.7 mo) | +$3,390 | 39% | eval bottleneck |
| Nov 2017 → Jul 2018 (8.5 mo) | +$2,346 | 64% | slow funded climb |
| Sep 2020 → May 2021 (8.0 mo) | +$3,596 | 18% | eval bottleneck |
| Nov 2016 → Jul 2017 (7.6 mo) | −$4,621 | 37% | strategy drought |
| Mar → Sep 2023 (6.5 mo) | +$5,531 | 28% | eval bottleneck |
| Sep 2023 → Apr 2024 (6.4 mo) | −$7,655 | 30% | strategy drought |
| Dec 2025 → May 2026 (5.0 mo) | +$3,305 | 51% | eval bottleneck |

Tried, pre-registered, chosen on 2011–18 and checked on 2019–26:

- **Eval trades the funded book** (overnight + pyramid + IB at 1× or 2× size) to close the eval bottleneck:
  **rejected**, pass rate 26% / 40% (1×) and 20% / 32% (2×) vs 44% / 48%, twice as slow, far worse with 5 accounts.
  The v1 one-bracket eval is the better eval.
- **More parallel evals (reserve evals, eval pool):** better in both halves → recommended for multi-account use.
- Earlier (one account): wider overnight stop, dropping legs, 50% add-on, more accounts with one eval each: no gain.

What is left are strategy droughts (2016–17, late 2023): no account structure turns a losing stretch into payouts;
only a second, unrelated edge would, and adding one untested would be curve-fitting.

### Final setup: Lucid Flex 50K (indicator default), last 4 years

`report50k.py DATA OUT` produces every figure below; its tables are committed in `results_50k/`. Window Nov 14 2022 →
Nov 13 2026, $1.34 per MNQ round turn, maximum-allowed payouts, eval at $115 list price, Lucid's 10% share removed.

| Figure | Value |
|---|---|
| Eval pass rate (evals started on every session) | 42.9% of 1,034 |
| Sessions to pass: 25th / median / 75th / 90th percentile | 6 / 9 / 14 / 21 |
| Evals per funded account; fees per funded account | 2.33; $268 |
| Funded accounts that reach a payout | 56.9% of 371 (all 5 payouts: 13.5%) |
| Payouts per funded account before it ends: 0 / 1 / 2 / 3 / 4 / 5 | 43.1% / 27.5% / 1.9% / 5.7% / 8.4% / 13.5% |
| Net withdrawn per funded account, average | $2,184 |
| Days from funding to first payout (when one comes): median / 90th pct | 14 / 22 |
| One account slot, first eval to first payout: median | 69 days |
| First payout within 30 / 60 / 90 / 180 / 365 days | 17.1% / 45.0% / 60.9% / 86.4% / 100% |
| 5 funded 50K + eval pool: net a year (10 start dates) | $49,078 median ($48,114 – $54,104) |
| Payouts a year; evals bought a year | 44.2; 90.8 |
| Months with a payout; months net positive after eval fees | 65.9%; 51.3% |
| Monthly net: 10th / 25th / median / 75th / 90th percentile | −$1,725 / −$1,146 / $416 / $7,707 / $13,825 |
| Longest stretch with no payout; worst 12 months | 6.8 months; −$2,726 |
| Full calendar years positive (2023–2025, all 10 start dates) | 100% |
| One account trading every session (no resets): net a year; daily Sharpe | $19,871; 1.84 |
| Traded days positive; days of $150+ (qualifying) | 44.6%; 38.4% |
| 2× commission + 1 tick slippage: 5×50K net a year; worst 12 months | $53,796; −$3,339 (noise exceeds the cost effect) |
| Real MNQ futures Sep 9 – Nov 17 2026: evals passed; one account's trades | 32 of 48; +$19,211 on 73 trades |

The real-MNQ row uses this run's own S&P file, which ends with the Nov 13 session, so its Nov 17 reuses Nov 13's score
and has no overnight signal. `mnq_real50k.py` below uses the extended S&P series: +$18,649 on 73 trades.

By calendar year (5 funded 50K + eval pool from Nov 14 2022; one account's trades split by leg):

| Year | Net, 5 × 50K | Payouts | One account | Overnight | Pyramid | IB | Eval pass |
|---|---|---|---|---|---|---|---|
| 2022 (Nov 14 – Dec 31) | $4,521 | 5 | $4,044 | −$182 | $4,764 | −$538 | 32.4% |
| 2023 | $6,116 | 14 | −$3,204 | −$2,589 | −$2,607 | $1,992 | 24.9% |
| 2024 | $84,081 | 71 | $27,634 | $1,737 | $15,494 | $10,402 | 57.0% |
| 2025 | $24,814 | 32 | $15,355 | $2,252 | $9,951 | $3,152 | 42.3% |
| 2026 (to Nov 13) | $81,838 | 59 | $35,600 | $9,606 | $15,733 | $10,261 | 49.5% |

The 10 start dates converge by 2024 (the pool buys evals every day), so the yearly rows are one historical path, not
a spread of possible futures. Per trade (one 50K account): pyramid 98.6 trades a year, 32.5% winners, profit factor
1.72, +$10,841 a year (t 3.21); IB with the drive 168.9 a year, 43.7%, 1.21, +$6,322 (t 2.17); overnight 72.8 a year,
49.5%, 1.17, +$2,708 (t 1.01). Live alarm bands for one 50K funded account (median / yellow / red): day 20 $1,309 /
−$3,538 / −$5,359; day 60 $4,340 / −$4,383 / −$7,776; day 250 $18,683 / $100 / −$7,284.

#### The final 50K setup on real MNQ futures (`mnq_real50k.py` → `results_50k/real_mnq_50k.txt`)

Yahoo `MNQ=F` 5-minute bars, Sep 9 → 12:45 ET on Nov 17 2026, 50 sessions, same rules and costs. HistData's S&P data
ends with the Nov 13 session; the score of the Nov 16 session comes from Dukascopy's S&P 500 CFD (`prep_spx_ext.py`:
on the four days both sources have, the two scores agree to within 0.002), so every session has its own overnight
signal. These weeks lie inside the research window (through the CFD), so this checks the strategy on real futures
prices; it is not an out-of-sample test.

**Correction (Nov 18 2026).** The first version of this run reused Nov 13's score for Nov 17, which gave no overnight
signal. With Monday Nov 16's own score (+0.885, a buy, as the live indicator showed), Nov 17 has the overnight buy and
the pyramid, and **no** IB breakout, because the day's $1,200 risk budget was already used. The first version showed the
IB instead of the overnight trade and overstated Nov 17 by $612.84. On the repaired data (*Two bad prints repaired*,
below) Nov 17 is the overnight buy +$32.66 at 1 MNQ and the pyramid +$1,560.59; the overnight trade took $597 of the
budget and the pyramid $418, and the IB needed $298 more.

| One funded 50K account, every session | Trades | Winners | Net |
|---|---|---|---|
| Overnight | 16 | 69% | +$4,304 |
| Opening-drive pyramid | 23 | 43% | +$11,496 |
| IB breakout | 34 | 44% | +$2,848 |
| All | 73 | 49% | +$18,649 |

- 47 traded days: 53% positive, 47% qualifying ($150+), best +$7,078 (Sep 21), worst −$914. Without Sep 21 the
  account made about +$11,600. Weeks (Monday start): 9 of 11 positive, worst −$1,495 (week of Sep 28).
- Size: 3 MNQ while the ADR was under 280, 2 MNQ at 286–455, 1 MNQ at 481–597 (Nov 3, then from Nov 6).
- Evals started on every session: 32 of 48 finished passed (67%, median 10 sessions); all 15 started Oct 19 – Nov 6
  failed, then passes resumed. 2 were still open when the data ended.
- One account bought Sep 9: eval passed Sep 30; payouts $1,136 (Oct 16) and $1,280 (Oct 30). Before Nov 5 its
  cushion above the drawdown floor fell below $400 and it was given up; a second eval died Nov 9, a third passed
  Nov 16. Net +$1,829 after 3 evals ($345); the new funded account was open with +$1,593.
- 5 funded 50K + eval pool: 10 payouts ($11,677 gross), 16 evals ($1,840), net +$8,670 in the 50 sessions.
- These figures are on the repaired data (*Two bad prints repaired*, below). Yahoo's bar at 15:00 ET on Oct 30 had a
  false high 1,229 points above the market. It inflated that day's range by 702 points and the ADR by 50 points from
  Nov 2, so the run traded 1 MNQ where it should have traded 2 on Nov 2, 4 and 5. Before the repair this run showed
  +$16,955 on 71 trades for the funded account and +$18,360 for the pool: at the smaller size the account bought Sep 9
  had stayed above the $400 cushion and taken a third payout on Nov 17.

**Eval plan vs funded plan.** The table above is the funded plan, which the indicator draws with Phase = FUNDED: up to
three trades a day, 1 MNQ each at today's range. With Phase = EVAL, the default, the indicator draws the eval plan:
one trade a session, the 18:10 ET overnight trade if there is a signal and otherwise the 09:35 drive. At these days'
range it trades 2 MNQ with a fixed stop (299 points) and target (300 points). `export_charts.py` writes that plan session by session to
`results_charts/real_eval_trades.csv`, and it matches the live chart:

| Session | Eval | Funded |
|---|---|---|
| Nov 16 | 09:35 drive sell, target +$1,197.32 | pyramid sell, trailing stop −$216.84 |
| Nov 17 | overnight buy from Nov 16 18:10 ET, out at 09:30 +$65.32 (the chart showed +$66: TradingView's feed differs by one tick) | overnight +$32.66, pyramid +$1,560.59, IB not placed |
| Nov 18 (entered Nov 17 18:10 ET) | overnight buy, stopped −$1,200.00 | overnight buy at 1 MNQ, stopped about −$630 |

The Nov 18 entry is after the MNQ data ends. Yahoo refused downloads that day, so it was checked on Dukascopy's
Nasdaq-100 CFD ticks instead. The price fell 495 points below the entry, past both stops: 299 points for the eval,
315 points (0.5 ADR, with Nov 17's range from the CFD) for the funded account (340 points before the repair).

### Last 4 years only (Nov 14 2022 → Nov 13 2026): the numbers to rely on

The window treated as reliable: today's NQ (about 28,000, daily range 380–650 points) and the same-day-options era.
About 1,000 sessions, essentially one regime, so per-trade t-stats are smaller; each result is also shown for the two
2-year halves. `research.py DATA recent` reproduces this section. MNQ, $1.34 per round turn for accounts.

| Leg | 4 years | Nov 2022 – Nov 2024 | Nov 2024 – Nov 2026 |
|---|---|---|---|
| Opening-drive pyramid | +0.224R (t 3.4, n 462) | +0.175R (t 1.7) | +0.261R (t 3.0) |
| IB breakout with the 09:35 drive | +0.225R (t 2.6, n 246) | +0.269R (t 2.1) | +0.190R (t 1.7) |
| IB breakout against the drive (removed in v2.1) | −0.291R (t −3.2, n 158) | −0.075R | −0.477R (t −4.3) |
| IB breakout, no drive that day | +0.085R (t 1.6, n 505) | +0.031R | +0.151R |
| Overnight buy signals, no stop | +0.133 ADR (t 3.0, n 140) | +0.039 (t 0.6) | +0.211 (t 3.3) |
| Overnight sell signals, no stop | +0.024 ADR (t 0.8, n 151) | +0.003 | +0.051 |
| Overnight leg with its 0.5 ADR stop | buys +0.122R (t 1.4), sells +0.006R | | |
| Long every night (overnight drift) | +0.031 ADR (t 2.1) | | |
| Last-half-hour momentum / noise area / 5-min ORB | t −0.3 / 1.6 / 1.3 | | |

Eval pass rate (evals started on every session): 25K 53.5%, 50K 42.9%, 150K 38.5% (median 9–10 sessions); 25K with
coin-flip sides 37.2% (best of 10 seeds 44.8%).

| Setup (net of 90% split and list-price evals) | 4 years | First 2 yrs | Last 2 yrs | Longest gap | Worst 12 months |
|---|---|---|---|---|---|
| one 25K, $500 payouts (v2.1) | $3.4k | $2.5k | $3.7k | 7.0 mo | −$0.3k |
| one 25K, max-allowed payouts (v2.2) | $5.2k | $4.1k | $6.4k | 7.3 mo | ~$0 |
| one 50K, max-allowed | $9.4k | $8.7k | $7.6k | 9.3 mo | −$0.8k |
| 5 funded 25K + eval pool, $500 payouts | $19.0k | $12.4k | $23.8k | 6.9 mo | −$4.6k |
| **5 funded 25K + eval pool, max-allowed** | **$32.4k** | $20.6k | $40.3k | 7.2 mo | −$2.6k |
| **5 funded 50K + eval pool, max-allowed** | **$51.1k** | $32.6k | $57.8k | 6.7 mo | −$2.7k |
| 5 funded 100K + eval pool, max-allowed | $61.2k | $36.1k | $73.4k | 6.6 mo | −$20.9k |
| 5 funded 150K + eval pool, max-allowed | $83.5k | $68.6k | $73.6k | 6.5 mo | −$22.3k |

Year by year, 5 funded + eval pool from Nov 14 2022 (2022 = 7 weeks, 2026 = to Nov 13):
- 25K max-allowed: 2022 +$3.7k · **2023 −$1.3k** · 2024 +$49.5k · 2025 +$30.8k · 2026 +$42.9k
- 50K max-allowed: 2022 +$4.5k · 2023 +$6.1k · 2024 +$84.1k · 2025 +$24.8k · 2026 +$81.8k
- 150K max-allowed: 2022 +$9.0k · 2023 +$35.1k · 2024 +$168.5k · 2025 +$54.3k · 2026 +$95.2k

What the 4-year view changes: nothing in the rules. It confirms the v2.1 IB fix (against-drive trades lost heavily),
max-allowed payouts (+70% for 5×25K) and 50K over 25K (+58% with the same worst 12 months). Long-only overnight
stays out (5×50K better, single 25K worse). Run-to-run noise between setups is around ±10% (e.g. 50K with doubled costs
came out slightly ahead of base costs), so don't read small differences. 2023 is the drought year in this window.

### Research round (v2.2): what could make it better

Method: hypotheses fixed in advance from the literature or from Lucid's rules, never from the backtest; a trading change
counts only if it is positive with t >= 2 in BOTH 2011–18 and 2019–26 (and survives 1 tick of slippage); an account
change only if it improves the account results in both halves. `research.py legs|accounts|followup|final` reruns all.

**Literature checked against NQ 2011–2026** (published parameters, nothing tuned):

| Test | 2011–18 | 2019–26 | Verdict |
|---|---|---|---|
| L1 last-half-hour momentum (Gao, Han, Li, Zhou, JFE 2018: prior close → 10:00 predicts 15:30 → 16:00) | −0.008 ADR (t −1.9) | −0.009 ADR (t −2.0) | rejected: slightly reversed on NQ |
| L2 noise-area intraday momentum (Zarattini, Aziz, Barbon 2024; TWAP for VWAP) | +0.016 ADR/day (t 1.8) | +0.020 (t 2.5) | not validated |
| L3 5-minute ORB (Zarattini, Aziz 2023) | +0.03R (t 0.5) | +0.15R (t 2.6) | not validated; the book's 09:35 pyramid: +0.16R (t 3.2) / +0.20R (t 4.4) |
| M2 momentum legs by volatility regime (ADR14 / ADR100 terciles) | pattern flips between halves | | rejected |
| M1 overnight leg, buy signals (overnight-drift literature) | +0.118 ADR (t 4.4) | +0.097 ADR (t 3.2) | real |
| M1 overnight leg, sell signals | −0.029 ADR (t −1.8) | +0.008 ADR (t 0.4) | no edge |

The buy signal beats simply holding long every night (the market's overnight drift, +0.036 / +0.030 ADR) by +0.083 ADR
(t 2.9) / +0.067 ADR (t 2.1). But skipping sell signals did not improve account results in both halves (better 5-account
pool, slightly worse single account; with max payouts a wash), so it is not adopted.

**Lucid products and sizes** (third-party summaries of Lucid's help centre, Nov 2026 — verify before buying):

- Flex is the right product for this book: end-of-day drawdown, news trading allowed, no funded consistency rule.
- LucidDaily (payouts any day above a buffer) does not fit: its funded drawdown is always intraday and high-impact USD
  news is a hard breach (flat 1 minute before to 1 minute after) — the overnight leg holds through 08:30 releases.
  Pro and Direct apply funded consistency rules (40% / 20% per cycle) that big trend days would keep tripping.
- Flex sizes: 50K / 100K / 150K have $2,000 / $3,000 / $4,500 max loss, $3,000 / $6,000 / $9,000 targets, $150 / $200 /
  $250 qualifying days, $2,000 / $2,500 / $3,000 payout caps, list price $115 / $215 / $323 (30% codes are common).

**Account results** at a realistic $1.34 per MNQ round turn (prop schedules quote $1.24–$1.42), net of the 90% split and
evals at list price, averaged over 6 start dates (2011–18 | 2019–26):

| Setup | Net / yr | Longest gap | Worst 12 months |
|---|---|---|---|
| one 25K, $500 payouts (v2.1) | $1.0k \| $2.6k | 16.0 \| 8.0 mo | −$1.0k \| −$0.3k |
| one 25K, max-allowed payouts (v2.2) | $2.0k \| $4.3k | 13.5 \| 8.0 mo | −$1.0k \| +$0.1k |
| one 50K, max-allowed | $4.3k \| $7.2k | 12.0 \| 9.4 mo | −$1.5k \| −$0.8k |
| 5 funded 25K + eval pool, $500 payouts (v2.1) | $8.1k \| $15.1k | 7.6 \| 6.5 mo | −$7.1k \| −$4.0k |
| **5 funded 25K + eval pool, max-allowed (v2.2)** | **$12.3k \| $26.4k** | 7.6 \| 6.4 mo | −$6.9k \| −$2.0k |
| **5 funded 50K + eval pool, max-allowed** | **$21.6k \| $46.7k** | 7.3 \| 6.4 mo | −$12.3k \| −$2.3k |
| 5 funded 150K + eval pool, max-allowed | $23.2k \| $78.4k | 8.0 \| 6.4 mo | −$34.7k \| −$20.1k |

- **Max-allowed payouts** win in both halves for every size: each Flex account pays out at most 5 times and eventually
  ends, so profit left inside it is eventually lost. With $500 payouts a 100K pool loses money in 2011–18 and a 150K
  pool in both halves.
- **50K** roughly doubles 25K's income per slot with moderately deeper drought years; **150K** only pulls ahead in
  strong regimes and can cost ~$35k of evals in a bad year. With 2× commission + 1 tick slippage the 5×50K pool still
  makes $8.0k / $47.6k (25K: $5.5k / $25.5k).
- No setup removes the 6–8 month gaps: they are the strategy's own losing stretches.

**Operations:** Lucid allows automated strategies and trade copiers on eval and funded accounts (no HFT); TradersPost,
CrossTrade and PickMyTrade connect to it. Automating the alerts removes late manual entries, which the backtest shows
matter in calm markets — test any automation on an eval first.

### Research round 3 (pre-registered in `PREREG_R3.md` before testing): nothing beat the current rules

Six changes with a published or structural rationale, tested on Lucid Flex 50K (max-allowed payouts, $1.34) with 12
start dates per period; `research3.py DATA accounts|legs|diag` reruns everything (`results_r3/`). Decision rule: beat
the shipped rules by more than the placebo noise band in BOTH 2011–18 and 2019–26, longest gap at most 1 month worse.

**Noise band.** Four placebo runs (score threshold 0.715 / 0.722, Auto-size reference 345 / 355) moved the 5 × 50K
pool by up to $4.5k (2011–18), $3.8k (2019–26) and $11.3k a year (last 4 years) around the base's $21.5k / $47.1k /
$54.3k. Account-level differences smaller than that are path noise: trivial changes shift which days cross a payout
or drawdown threshold, and the effect compounds.

| ID | Change (source) | 5 × 50K pool vs base: 2011–18 / 2019–26 / last 4y | Other evidence | Verdict |
|---|---|---|---|---|
| A | Funded risk proportional to the cushion (Grossman & Zhou 1993); f = 0.6 chosen | −$2.4k / −$12.0k / −$9.8k | more funded accounts get a payout (51–61% vs 41–56%) but smaller ones; f = 0.4: worst 12 months −$1.7k / −$1.0k / −$0.8k vs −$12.3k / −$2.3k / −$2.7k, for about half the income | rejected |
| B | Day budget 800 × M (all three legs fit) | +$6.0k (gap +1.1 mo) / −$3.2k / −$10.2k | | rejected |
| C | Eval risk per trade × 0.75 (Dubins & Savage timid play) | −$5.9k / −$2.3k / +$1.0k | × 0.5 raises the pass rate (37.2 / 43.3 / 47.7% vs 34.9 / 39.2 / 42.9%) but triples the time to pass (median 33–37 sessions) | rejected |
| D | Eval skips overnight sells (chosen over 09:35-drive only) | −$1.7k / +$1.9k / +$7.0k | pass rate +0.3 / +1.1 / +2.8 points | rejected (inside the noise) |
| E | Second pyramid add at +0.30 ADR | −$4.6k (gap +8.3 mo) / +$13.3k / +$3.3k | per trade +0.017R (t 0.8) / +0.036R (t 1.9) | rejected (works only in the recent regime) |
| F | Overnight exit at 04:00 ET, no eval news skip (Boyarchenko, Larsen & Whelan 2023) | +$0.2k / +$0.9k / −$3.3k | per trade, buys −0.031R / −0.004R | rejected |

As pre-registered, A cut the day budget faster than contract rounding cut the size, so it often crowded out the
pyramid. A version that scales every leg in proportion was not tested; it would be a post-hoc change.

**Diagnostics.**
- **European-open drift.** The 2–3 a.m. ET move, every night, was +0.010 ADR (t 3.3) in 2011–14 and +0.012 (t 3.5) in
  2015–18, then +0.003 (t 0.7) in 2019–22 and +0.001 (t 0.3) in 2023–26. This replicates the NY Fed's *Disappearing
  Overnight Drift* (July 2026) on this data.
- **Overnight buy signal.** It does not depend on that window: +0.140 ADR by 09:30 in 2023–26, 40% of it earned after
  04:00. Sell signals show no edge in any 4-year block.
- **S&P 500 (MES).** The momentum legs are weaker there: pyramid +0.050R (t 1.0) / +0.087R (t 2.0), IB +0.002R /
  +0.073R. Monthly correlation with NQ is 0.50. They were positive in both NQ droughts (+4.5R and +11.5R) but fail
  2011–18, so MES is not added.

### Research round 4 (pre-registered in `PREREG_R4.md` before testing): 1 to 5 accounts, and can the weak years be fixed?

`research4.py DATA results_r4` runs everything (528 simulations, about a minute); `report4.py results_r4 results_r4` writes the tables. Lucid Flex 50K, $1.34 per MNQ round turn, $115 per eval, 90% split, mean of 12 start dates (Feb–May 2011, and from Nov 14 2022 for the last 4 years). The start dates converge within the first year, so each calendar year is effectively one historical path.

**Why some years made little** (one funded account trading every session):

- 2011–2017: NQ at 2,000–6,000 with a 30–55 point range meant 14–20 MNQ per leg, and commission took 32–94% of the gross (2017: $9,275 gross, −$8,721 commission). At today's 1–3 MNQ per leg it is 3–8% (2026: −$919 on $36,519).
- 2023: the strategy lost before any commission (−$1,673 gross).
- 2015 and 2016: eval pass rates of 17.0% and 36.4%, so eval fees ate the payouts (5 funded + evals: $3,497 and −$5,122).

**1 to 5 accounts.** *N accounts in all*: each an eval until it passes, then funded, a new eval when one fails or ends, at most one new eval a day. *N funded + N evals in reserve*: up to 2N accounts, so a passed eval is waiting when a funded account ends. Accounts bought the same day and copy-traded move in lockstep and make exactly N times one account ($5,438 a year each, $9,330 over the last 4 years).

| Setup | Net a year, 2011–26 | Net a year, last 4 years | Worst year | Losing years 2012–25 | Worst 12 months | Longest gap | Eval pass rate | Funded with a payout | Most cash out of pocket |
|---|---|---|---|---|---|---|---|---|---|
| 1 account | $5,202 | $6,676 | −$1,819 | 3 | −$2,070 | 14.7 mo | 36.5% | 47.4% | −$987 |
| 2 accounts | $9,822 | $13,449 | −$2,790 | 3 | −$3,275 | 12.0 mo | 37.4% | 45.5% | −$1,974 |
| 3 accounts | $14,624 | $20,108 | −$2,208 | 2 | −$4,770 | 12.0 mo | 38.4% | 45.8% | −$3,023 |
| 4 accounts | $19,638 | $26,334 | −$2,403 | 2 | −$6,265 | 12.0 mo | 39.4% | 47.1% | −$3,895 |
| 5 accounts | $24,599 | $34,681 | −$2,597 | 3 | −$7,990 | 12.0 mo | 39.7% | 47.6% | −$4,624 |
| 1 funded + 1 eval | $7,129 | $11,037 | −$174 | 3 | −$2,623 | 7.4 mo | 37.0% | 44.3% | −$1,277 |
| 2 funded + 2 evals | $13,659 | $20,118 | −$117 | 1 | −$5,245 | 7.3 mo | 38.6% | 43.5% | −$2,276 |
| 3 funded + 3 evals | $20,724 | $30,221 | −$1,136 | 1 | −$7,408 | 7.3 mo | 40.2% | 42.6% | −$3,707 |
| 4 funded + 4 evals | $27,867 | $41,309 | −$2,499 | 1 | −$9,686 | 7.3 mo | 40.3% | 43.0% | −$4,542 |
| **5 funded + 5 evals (current)** | $34,221 | $50,199 | −$5,122 | 1 | −$12,309 | 7.3 mo | 40.4% | 43.9% | −$6,190 |

Every year for each setup is in `results_r4/accounts_years_wide.csv` (median, lowest and highest of the 12 start dates, eval pass rate, payouts, evals) and on the dashboard.

**Can the weak years be fixed?** Three families aimed at steadier years, with the rule written down first: adopt only if the worst year (or the yearly net) improves by more than the placebo noise band in both 2011–18 and 2019–26 without the other falling by more than its band. 5 funded + evals:

| Setup | 2011–18 net a year | 2011–18 worst year | 2019–26 net a year | 2019–26 worst year | Last 4 years net a year | Last 4 years worst year |
|---|---|---|---|---|---|---|
| **Current rules** | $21,006 | −$5,122 | $47,303 | $11,081 | $50,199 | $4,182 |
| Placebo: size reference 345 | $25,541 | $483 | $47,080 | $11,656 | $54,339 | $4,757 |
| Placebo: size reference 355 | $19,842 | −$750 | $50,947 | $5,647 | $60,480 | $4,182 |
| Placebo: score threshold 0.715 | $21,597 | −$5,122 | $49,499 | $11,081 | $54,641 | $4,182 |
| Placebo: score threshold 0.722 | $21,404 | −$5,122 | $48,918 | $11,081 | $50,199 | $4,182 |
| 0.5× size | $12,835 | −$236 | $24,010 | $3,442 | $26,552 | $1,896 |
| 0.75× size | $20,832 | $4,698 | $37,523 | $8,295 | $46,675 | $405 |
| 1.25× size | $20,888 | $929 | $53,538 | $3,411 | $63,928 | $9,038 |
| 1.5× size | $11,415 | −$1,522 | $9,016 | $0 | $22,925 | $3,044 |
| No new evals after a losing 6 months | $13,490 | −$8,062 | $42,849 | $2,617 | $41,535 | −$4,282 |
| No new evals after a losing 3 months | $14,318 | −$7,006 | $41,201 | $6,671 | $42,875 | $2 |
| 7 accounts in all | $20,373 | −$2,944 | $38,293 | $7,127 | $39,269 | $5,587 |
| 8 accounts in all | $21,775 | −$3,497 | $41,636 | $7,897 | $42,774 | $5,185 |

Noise bands (largest placebo move): 2011–18 net $4,535, worst year $5,605; 2019–26 net $3,644, worst year $5,434. Verdict (`results_r4/decisions.txt`): **none adopted**. The throttle lowered both the income and the worst year in every period. 0.75× size passed 2011–18 on steadiness but failed 2019–26 (less income, no better worst year). 1.25× made more since 2019 but its 2019–26 worst year fell. 7 or 8 accounts made less. The current rules stay.

### The last 5 years first, and research round 5 (pre-registered in `PREREG_R5.md` and its addendum before any result)

`research5.py DATA R5DATA results_r5 accounts` (about 5 minutes) and `report5.py results_r5`. These use Lucid Flex 50K,
$1.34 per MNQ round turn, $115 per eval, a 90% split and the mean of 12 start dates (Nov 15 2021 and every 5 sessions
after it, to Nov 13 2026). The full years are 2022–2025. The start dates converge within months, so each year is
essentially one historical path.

**The current rules over the last 5 years.** Accounts bought the same day and copy-traded make exactly N times one
account: $8,028 a year each.

| Setup | Net a year | Worst full year | Total, 5 years | Deepest drop | Worst 12 months | Longest gap | Months with a payout | Eval pass rate | Payouts | Most cash out |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 account in all | $7,314 | $716 | $35,733 | −$1,840 | −$618 | 9.3 mo | 40.2% | 41.2% | 31.1 | −$527 |
| 2 accounts in all | $13,458 | $1,285 | $65,748 | −$3,105 | −$1,121 | 7.2 mo | 45.2% | 40.5% | 59.1 | −$1,054 |
| 3 accounts in all | $19,521 | $2,165 | $95,370 | −$4,140 | −$701 | 6.8 mo | 48.5% | 40.7% | 87.1 | −$1,572 |
| 4 accounts in all | $25,573 | $3,045 | $124,945 | −$5,060 | −$166 | 6.8 mo | 50.2% | 41.5% | 114.9 | −$2,070 |
| 5 accounts in all | $32,830 | $3,925 | $160,402 | −$5,865 | $1,059 | 6.8 mo | 55.2% | 42.6% | 146.9 | −$2,492 |
| 1 funded + 1 eval | $10,488 | −$67 | $51,237 | −$2,990 | −$2,343 | 7.1 mo | 53.7% | 38.9% | 50.1 | −$1,054 |
| 2 funded + 2 evals | $19,675 | $2,862 | $96,125 | −$3,910 | −$1,690 | 7.0 mo | 53.7% | 41.8% | 95.1 | −$2,070 |
| 3 funded + 3 evals | $29,829 | $6,163 | $145,735 | −$5,520 | −$1,381 | 6.4 mo | 62.1% | 45.0% | 141.1 | −$2,904 |
| 4 funded + 4 evals | $40,407 | $7,594 | $197,417 | −$7,245 | −$1,996 | 6.4 mo | 66.5% | 45.3% | 186.8 | −$3,699 |
| **5 funded + 5 evals (current)** | **$49,103** | **$11,081** | $239,902 | −$8,855 | −$2,266 | 6.4 mo | 67.0% | 46.2% | 230.0 | −$4,284 |

Year by year, 5 funded + 5 evals (median of the 12 start dates): 2021 (from Nov 15) −$1,610 · 2022 $38,691 ·
**2023 $11,081** · 2024 $84,081 · 2025 $24,814 · 2026 (to Nov 13) $81,838. The eval pass rate ran 49.2%, **23.4%**,
50.5%, 52.3% and 49.2% in 2022 to 2026, so 2023 was weak because evals failed. Every year of every setup is in
`results_r5/accounts_5y_years_wide.csv` and on the dashboard.

**Every account-level change of rounds 3 to 5, re-scored on the last 5 years (rule 5Y).**
- **The rule:** a change must beat the current rules over the last 5 years by more than the noise band, either on the
  worst full year or on the net a year without hurting the other by more than its band. In 2011–21 it must not be
  worse than that period's band on either.
- **The noise band:** 8 placebo runs (score threshold 0.712/0.715/0.722/0.725 instead of 0.7187; size reference
  340/345/355/360 instead of 350) give ±$11,596 a year in net and ±$9,884 in the worst year over the last 5 years, and
  ±$2,005 and ±$6,103 in 2011–21.

The size reference 360 alone, a trivial change, moved the last-5-year income by $11,596 a year. One 5-year path cannot
tell smaller differences from luck.

| Setup (5 funded + 5 evals) | Last 5 years: net a year | Last 5 years: worst year | 2011–21: net a year | 2011–21: worst year | Verdict |
|---|---|---|---|---|---|
| Current rules | $49,103 | $11,081 | $27,984 | −$5,122 | in use |
| Pyramid adds again at +0.30 ADR (round 3, E) | $56,201 | $25,108 | $31,499 | −$11,577 | steadier in the last 5 years, worse than the band in 2011–21: rejected |
| 1.25× the size (round 4, R) | $63,006 | $13,958 | $25,918 | $929 | more money in the last 5 years, net a year $61 past the band in 2011–21: rejected |
| Eval skips overnight sells (round 3, D2) | $54,626 | $12,682 | $26,789 | −$5,467 | inside the noise |
| Funded skips overnight sells (round 5, S) | $48,535 | $2,798 | $33,705 | −$1,975 | inside the noise |
| Overnight exit 04:00 ET (round 3, F) | $47,472 | $14,484 | $29,049 | −$1,011 | inside the noise |
| Placebo: size reference 360 | $60,699 | $20,964 | $29,580 | $981 | sets the band |

**A second market (H5-M), the book's pyramid and IB legs unchanged on gold and crude oil.**

| Leg | 2011–18 (R per trade) | t | 2011–21 (R per trade) | t |
|---|---|---|---|---|
| Gold pyramid | −0.012R | −0.3 | −0.015R | −0.4 |
| Gold IB breakout | −0.007R | −0.2 | −0.011R | −0.4 |
| Crude pyramid | +0.017R | 0.4 | +0.004R | 0.1 |
| Crude IB breakout | +0.028R | 0.9 | +0.015R | 0.5 |

`research5.py … legs-early` writes `results_r5/legs_early.txt`. These periods need no data after Nov 2023.
- **Gold** fails both rules, the original (positive with t ≥ 2 in 2011–18) and 5Y (positive in 2011–21), so it gets no
  account test whatever 2023–26 shows.
- **Crude** fails the original rule. Rule 5Y needs crude's last 5 years, and its 2024–26 minute data (Dukascopy) was
  still downloading when this was written.

Data notes:
- HistData's gold and crude files label the sessions of the US/European daylight-saving mismatch weeks an hour
  early, as its index CFDs do. With that fixed, the correlation of 5-minute moves with real gold futures in
  daylight-saving weeks rose from 0.877 to 0.987.
- Both files miss large parts of the day session from February to July 2023. Crude's 113 such days were filled from
  Dukascopy, whose prices match HistData's to the cent on the complete days.

All 18 changes, 9 from round 3, 8 from round 4 and 1 from round 5, are in `results_r5/r5_configs.csv` and
`results_r5/decisions.txt`. **None passed.** Under the original round-4 rule (2011–18 and 2019–26), the funded "skip
overnight sells" change (H5-S) passed 2011–18 on money and failed 2019–26, so it is rejected there too. The rules stay.

### Research round 6 (pre-registered in `PREREG_R6.md`): the strategy without its overnight trade

`research6.py DATA results_r6`. Three ways to drop the 18:10 ET overnight trade, and one replacement: with no overnight trade, an eval that sees no 09:35 drive takes the 10:30 IB breakout instead, with its usual bracket. 5 funded + 5 evals, mean of 12 start dates, rule 5Y with round 5's noise bands. The engine change (`engine.ib_entry`, `EvalAccount(ib_fallback=True)`) is off by default; the current rules reproduce exactly (901 fingerprints, 7,459 50K checks).

| Setup | Last 5 years: net a year | Last 5 years: worst year | Last 5 years: deepest drop | Longest wait | 2011–21: net a year | 2011–21: worst year | 2011–21: deepest drop |
|---|---|---|---|---|---|---|---|
| Current rules | $49,103 | $11,081 | −$8,855 | 6.4 mo | $27,984 | −$5,122 | −$20,490 |
| No overnight trade at all | $46,188 | $9,898 | −$6,210 | 6.4 mo | $27,611 | −$7,819 | −$25,759 |
| Funded accounts skip it | $50,674 | $6,207 | −$7,130 | 6.8 mo | $26,846 | −$2,419 | −$18,059 |
| Evals skip it (round 3's D1) | $48,724 | $12,451 | −$7,820 | 6.4 mo | $26,437 | −$13,334 | −$33,159 |
| No overnight trade; eval takes the 10:30 IB instead | $51,522 | $18,903 | −$4,831 | 2.9 mo | $25,318 | −$8,080 | −$38,208 |

**None passed** (`results_r6/decisions.txt`); under the original rule (2011–18 and 2019–26) neither family passes either.
- Dropping the overnight trade made less ($46,188 against $49,103 a year) with a slightly lower worst year.
- The IB replacement looked steadier over the last 5 years: worst year $18,903, longest wait 2.9 months.
  Those gains are inside the noise band, and in 2011–21 it was worse, with a deepest drop of −$38,208 against −$20,490.

**The overnight trade's own share** (`results_r6/overnight_share.csv`, after commission). Over the last 5 years one funded account trading every session made:
- $9,593 from 402 overnight trades;
- $47,965 from the 09:35 pyramid;
- $41,187 from the IB breakout.

The eval plan's 302 overnight trades made $19,765 (+65 a trade). Its 434 trades at 09:35 made $64,347 (+148 a trade).

### At your eval price: $88.20 instead of $115

A Lucid Flex 50K eval costs $88.20 with the user's discount code. The eval price only changes the bookkeeping (net = 90% of payouts − price × evals bought), never a trade, so every study was run again with `ONR_EVAL_FEE_50K=88.20` into the `*_fee8820` folders.
- Trades, payouts and eval counts are identical at both prices.
- The decisions are unchanged: rounds 4, 5 and 6 adopt nothing at $88.20 either, with their noise bands recomputed at that price.
- The dashboard shows the $88.20 figures. The last 5 years:

| Setup | Net a year | Worst full year | Total, 5 years | Worst 12 months | Most cash out |
|---|---|---|---|---|---|
| 1 account in all | $7,679 | $1,091 | $37,517 | −$162 | −$404 |
| 2 accounts in all | $14,171 | $1,982 | $69,236 | −$237 | −$809 |
| 3 accounts in all | $20,571 | $3,077 | $100,506 | $505 | −$1,205 |
| 4 accounts in all | $26,922 | $4,171 | $131,538 | $1,335 | −$1,588 |
| 5 accounts in all | $34,473 | $5,265 | $168,433 | $2,694 | −$1,911 |
| 1 funded + 1 eval | $11,092 | $603 | $54,192 | −$1,485 | −$809 |
| 2 funded + 2 evals | $20,767 | $3,720 | $101,462 | −$457 | −$1,588 |
| 3 funded + 3 evals | $31,399 | $7,342 | $153,408 | $334 | −$2,227 |
| 4 funded + 4 evals | $42,418 | $9,202 | $207,251 | $282 | −$2,837 |
| **5 funded + 5 evals (current)** | $51,566 | $13,010 | $251,942 | $494 | −$3,285 |

Year by year, 5 funded + 5 evals at $88.20: 2021 (from Nov 15) −$1,235 · 2022 $41,612 · 2023 $13,010 · 2024 $86,466 · 2025 $27,655 · 2026 (to Nov 13) $83,661.

### Final review (Nov 18 2026): the indicator against the backtest, line by line

Every line of `indicators/onr_book.pine` was checked against `engine.py` and `account.py`:
- the S&P score's 14 features and their z constants (equal to 6 decimals);
- the session clock (an event fires on the first bar whose close reaches its minute), the ADR, the IB range and the half days;
- every entry, stop, target and fill: a gap through a stop fills at the open, a target needs a tick through, and the stop wins a tie;
- the pyramid's add (at the open after a gap) and its trail;
- the IB orders: only on the drive's side, and a stop inside the fill bar counts;
- the eval bracket, the funded day budget, the cushion levels, the sizes and the payout rules.

No logic difference was found. The regression checks are unchanged (901 fingerprints, 7,459 50K checks), and the script still parses with no undeclared names. What changed in the indicator (no trade changes):
- **Tooltips at 50K.** Three tooltips quoted 25K pass rates from the first study (the 50% add-on, the bracket width, the news skip). They now give the 50K numbers below (`options50k.py`). The size tooltip now says its figures use list eval prices.
- **Header.** It now says what "5 funded + 5 evals" means (up to 10 accounts in all, one new eval a day) and includes the start-up weeks, Nov 15 – Dec 31 2021 (−$1.2k).
- **Live alarm bands.** These now come from the last 5 years, like every other figure, instead of the last 4. They are slightly tighter, so the alarm turns yellow or red a little sooner.

| Trading days | Typical | Yellow below | Red below | Before (last 4 years): typical / yellow / red |
|---|---|---|---|---|
| 20 | $1,354 | −$3,300 | −$5,202 | $1,309 / −$3,538 / −$5,359 |
| 40 | $2,831 | −$4,055 | −$6,555 | $2,785 / −$4,112 / −$6,883 |
| 60 | $4,190 | −$4,160 | −$7,376 | $4,340 / −$4,383 / −$7,776 |
| 120 | $8,623 | −$3,261 | −$7,956 | $8,760 / −$3,566 / −$8,929 |
| 250 | $18,314 | $923 | −$5,903 | $18,683 / $100 / −$7,284 |

Eval options at 50K, evals started on every session (`results_options_fee8820/options_pass_rates.csv`):

| Option | Last 5 years | 2011–20 | 2021–26 |
|---|---|---|---|
| Default: 40% rule, wide bracket, news skip | 41.3% | 34.8% | 40.9% |
| 50% consistency add-on | 44.2% | 34.4% | 42.8% |
| Medium bracket ×0.75 | 41.5% | 31.0% | 38.0% |
| Tight bracket ×0.5 | 39.5% | 22.1% | 37.0% |
| No news skip | 39.9% | 31.1% | 39.5% |

**New: the paid 50% consistency add-on helps at 50K.** The first study (25K, one account, $500 payouts) found no gain, and that conclusion was carried forward without a retest. At 50K with 5 funded + 5 evals and max-allowed payouts, it is worth having.
- **What it changes:** the eval passes when the best day is at most 50% of the total profit, instead of 40%. The bracket's target cap rises from $1,200 to $1,500, so the same $1,200 stop is spread over slightly more contracts. The indicator already does both when "EVAL: consistency rule you bought" is set to "50% (paid add-on)".
- **How it was scored:** research round 5/6's machinery and rule 5Y, unchanged (12 start dates, 8-placebo noise bands). Its price per eval is not known here, so each price was scored.

| Add-on price per eval | Last 5 years: net a year | Worst full year | 2011–21: net a year | Worst full year | Rule 5Y |
|---|---|---|---|---|---|
| (none: current rules) | $51,566 | $13,010 | $30,816 | −$1,906 | |
| $0 | $63,486 (+$11,920) | $24,179 (+$11,169) | $35,078 (+$4,262) | $2,283 (+$4,189) | passes |
| $10 | $62,545 (+$10,979) | $23,419 (+$10,409) | $33,978 (+$3,163) | $1,023 (+$2,929) | passes |
| $15 | $62,075 (+$10,509) | $23,039 (+$10,029) | $33,429 (+$2,613) | $393 (+$2,299) | passes |
| $20 | $61,604 (+$10,038) | $22,659 (+$9,649) | $32,879 (+$2,063) | −$237 (+$1,669) | inside the noise band |
| $30 | $60,663 (+$9,098) | $21,899 (+$8,889) | $31,779 (+$964) | −$1,497 (+$409) | inside the noise band |
| $40 | $59,723 (+$8,157) | $21,139 (+$8,129) | $30,680 (−$136) | −$2,757 (−$851) | inside the noise band |

Evals at $88.20.
- **Rule 5Y:** it passes up to an add-on price of $16.21 an eval ($15.50 with $115 evals; `results_options/`).
  - Up to about $33 it is still ahead on net and on the worst year in both periods, but by less than the noise band.
  - Above about $39 it makes less than the current rules in 2011–21.
  - Each $10 of add-on price costs about $940 a year (94 evals a year).
- **The price:** Lucid's help centre confirms the rule (50% instead of 40%, evaluation only, chosen at checkout) but does not give a price. Check it at checkout.
- **Caveat:** this check was run after the add-on's first numbers had been seen, so it is a descriptive result, not a pre-registered one.

`options50k.py DATA results_options_fee8820` (with `ONR_EVAL_FEE_50K=88.20`) reproduces both tables.

#### The full backtest with the add-on (`addon50k.py`, `results_addon_fee8820/`; the dashboard's "50% add-on" page)

The same 5-year report with every eval bought with the add-on (`ONR_EVAL_CONS=0.5 report50k.py` → `results_50k_5y_addon_fee8820/`), side by side with the current rules. Evals at $88.20, before the add-on's own price:

| Last 5 years | Current rules (40%) | With the 50% add-on |
|---|---|---|
| Eval pass rate (an eval started on every session) | 41.3% | 44.2% |
| Sessions to pass: median / 90th percentile | 9 / 20 | 8 / 17 |
| Funded accounts that reach a payout | 61.8% | 63.1% |
| Paid to you per funded account, average | $1,946 | $2,112 |
| One account slot: first payout, median / within 90 days | 58 days / 67.5% | 54 days / 71.9% |
| 5 funded + 5 evals: net a year | $51,566 | $63,486 |
| Worst full year / worst 12 months | $13,010 / $494 | $24,179 / $7,229 |
| Longest wait for a payout | 6.4 months | 6.1 months |
| Total, 5 years / most cash out of pocket | $251,942 / −$3,285 | $310,193 / −$2,852 |

By year, 5 funded + 5 evals (median of 12 start dates):

| Year | Current | With the add-on | Difference |
|---|---|---|---|
| 2022 | $41,612 | $48,159 | +$6,547 |
| 2023 | $13,010 | $24,179 | +$11,169 |
| 2024 | $86,466 | $105,224 | +$18,757 |
| 2025 | $27,655 | $41,626 | +$13,971 |
| 2026 (to Nov 13) | $83,661 | $91,796 | +$8,135 |

Since 2011 (start Feb 15 2011), the add-on made more in 12 of 16 years and less in 4: 2012 −$723, 2013 −$3,547, 2018 −$2,803 and 2021 −$2,622.

**Real MNQ futures, Sep 9 – Nov 17 2026: the add-on did worse.** It passed a slightly larger share of evals (32 of 47 against 32 of 48). But one account bought on Sep 9 netted $66 against $1,910, and 5 funded + 5 evals netted $152 against $9,098 (27 evals bought against 16). The reason is timing:
- With the add-on, the Sep 9 eval passed on Sep 28 instead of Sep 30, so its funded account met a different run of days.
- Its first payout on Oct 16 was $563 instead of $1,136. After the payout the cushion was thin, and the Oct 19 loss took it below the $400 abandon level.
- Its next three evals each ran out of cushion before a fifth one passed on Nov 16.
- Under the current rules, the same account was funded two sessions later and survived Oct 19. It took a second payout on Oct 30 ($1,280), fell below the $400 level on Nov 4, and its third eval passed on Nov 16.
- These are the repaired data's figures (*Two bad prints repaired*, below). Before the repair the current rules had kept the Sep 9 account through Nov 17 (3 payouts, net $3,894; pool $18,705 with 10 evals) and the add-on's pool netted $5,479 with 25 evals.

This is one 50-session path; the 5-year figures come from about 1,300 sessions and many start dates. The step-by-step table is `addon_journey.csv`. The current-rules figures equal `export_charts.py`'s checked ones.

`indicators/onr_book_addon50.pine` is the same indicator for an eval bought with the add-on: identical trading logic, with "EVAL: consistency rule you bought" (from v2.4 "LUCID EVAL: ...") defaulting to 50% and the add-on's backtest in its header and panel. Its tooltips for the bracket width and the news skip still quote the 40%-rule pass rates; those options were not re-run with the add-on.

### Real NQ futures: a 5-year 5-minute file (Nov 19 2026)

The user supplied `NQ_5Years_8_11_2024.csv`: NQ futures, 5-minute bars, Aug 11 2019 -> Aug 9 2024, additively back-adjusted (a constant added per contract period, so every move and range in points is intact). `prep_nqfut.py` repairs it and fills the gap to Nov 2026. `NQFUT.npz.json` records every step.

**What was wrong with the file, and the repair**
- **Labels are bar end times.** The busiest bars are labelled 09:35 and 08:35, and sessions run 18:05 -> 17:00. Every label moves back 5 minutes.
- **Mixed clocks.** For most of Aug 2019 - Nov 2022 the file is on Central European time, New York + 6 hours (+5 when the US and Europe change clocks on different dates). Unshifted, its 5-minute moves correlate about 0.0 with the market (0.99 shifted). Each contiguous block of bars gets the whole-hour offset that best matches the CFD; 1,869 of 1,909 blocks align at 0.80 or better. The rest (1,750 bars, 0.5%) are dropped.
- **A missing hour each day.** On those days the export also dropped one New York day-session hour (11:00 or 12:00), apparently while removing what it took for CME's 17:00-18:00 halt. Bars missing inside 09:30-16:00 are filled from the CFD at the futures' price level: 22% of 2019's day-session bars, 21% of 2020's, 27% of 2021's, 24% of 2022's, and none in 2023-24.
- **The result.** After the repair, every month correlates 0.985-0.999 with the CFD, and the futures' day ranges match the CFD's within 0.7% every year.
- **The fill after Aug 9 2024.** The HistData CFD, made into 5-minute bars, through the Sep 9 2026 session; then real MNQ (Yahoo) to 12:40 ET on Nov 17 2026. Every join is at an 18:00 session start.

**A defect in the CFD.** HistData's NSXUSD misses large parts of the day session on 117 days in Feb-Jul 2023 (half its sessions in those months). The futures file is complete there. Every earlier backtest used that CFD, so its 2023, the "drought year", was partly a data artifact.

**Trade by trade, real futures vs the CFD** (`nqfut_check.py` -> `results_nqfut_check/`; Aug 30 2019 -> Aug 9 2024, 1,260 sessions; one funded account trading the whole book every day, and an eval started every session):

| Period | One funded account a year: futures / CFD 5-min / CFD 1-min | Daily P&L correlation (futures vs CFD) | Same trade side | Eval pass, 40%: futures / CFD | Eval pass, add-on: futures / CFD |
|---|---|---|---|---|---|
| All but Feb-Jul 2023 | $17,676 / $18,118 / $18,639 | 0.97 | 97.9% | 37.1% / 36.8% | 39.5% / 39.0% |
| 2023 | $6,308 / -$2,095 / -$3,154 | 0.78 | 90.5% | 32.4% / 25.0% | 41.4% / 32.8% |

So the CFD is a faithful proxy where its data is complete. The 1-minute and 5-minute CFD agree too (daily correlation 0.99).

**The backtest on real futures** (`ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 report50k.py`; evals at $88.20, $1.34 commission, after Lucid's 10%, before the add-on's own price). Median of 10 start dates in the first 6 weeks; by-year figures are the first path.

| | Futures, Sep 2019 - Nov 2026: add-on | 40% | Futures, last 5 years: add-on | 40% | CFD, last 5 years: add-on | 40% |
|---|---|---|---|---|---|---|
| Eval pass rate | 43.5% | 41.1% | 46.1% | 42.5% | 44.2% | 41.3% |
| Sessions to pass, median | 8 | 10 | 8 | 9 | 8 | 9 |
| Funded accounts that reach a payout | 58.9% | 56.1% | 58.8% | 55.7% | 63.1% | 61.8% |
| One account slot: first payout median / within 90 days | 55 d / 71.6% | 64 d / 63.6% | 54 d / 74.8% | 64 d / 64.2% | 54 d / 71.9% | 58 d / 67.5% |
| 5 funded + 5 evals: net a year | $60,338 | $58,479 | $60,959 | $60,610 | $62,635 | $50,785 |
| Worst 12 months | +$31,910 | +$22,242 | +$32,294 | +$22,242 | +$7,229 | +$494 |
| Longest wait for a payout | 7.6 mo | 6.1 mo | 5.9 mo | 5.9 mo | 6.1 mo | 6.4 mo |
| 2x costs + 1 tick: net a year | $54,801 | $52,500 | $56,762 | $52,002 | $58,830 | $52,406 |
| One funded account trading every day, a year | $20,932 | $20,932 | $21,419 | $21,419 | $19,773 | $19,773 |

By year, 5 funded + 5 evals on real futures (add-on / 40%):

| Year | Add-on | 40% |
|---|---|---|
| 2019 (from Sep 3) | $7,763 | $3,840 |
| 2020 | $54,682 | $44,727 |
| 2021 | $68,124 | $68,316 |
| 2022 | $40,612 | $40,832 |
| 2023 | $40,468 | $33,494 |
| 2024 | $94,040 | $100,018 |
| 2025 | $49,650 | $39,022 |
| 2026 (to Nov 17) | $78,596 | $88,273 |

Every full year is positive. On the CFD, 2023 was $24,179 / $13,010.

**What changes**
- **The strategy holds up on real futures.** The last 5 years make about $61k a year with either rule.
- **The add-on.** On real futures its income gain is about +$0.3k a year over the last 5 years (+$1.9k over the full window), inside the noise; on the CFD it was +$11.9k, inflated partly by the CFD's 2023 defect and partly by path noise. Year by year the gap swings from -$9.7k to +$10.6k with small data changes. It still passes more evals (46.1% vs 42.5%), pays the first payout about 10 days sooner (median 54 vs 64 days), and improves the worst 12 months (+$32.3k vs +$22.2k). It is worth buying for those, but not for a promised income gain.
- **Data sources by period:** Sep 2019 - Aug 9 2024 real NQ futures (2019-22 with the CFD-filled hour); Aug 12 2024 - Sep 9 2026 the CFD; Sep 10 - Nov 17 2026 real MNQ.

Reproduce (the CSV is not committed: it is the user's file):

```bash
python3 -I prep_nqfut.py NQ_5Years_8_11_2024.csv ../../data/NSXUSD.npz ../../data/MNQ_5m_60d.npz ../../data_fut/NQFUT.npz
ln -s ../data_live/SPXUSD.npz ../../data_fut/SPXUSD.npz
ONR_EVAL_FEE_50K=88.20 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 ONR_EVAL_CONS=0.5 python3 report50k.py ../../data_fut results_nqfut_addon_fee8820 2019-09-03
ONR_EVAL_FEE_50K=88.20 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 python3 report50k.py ../../data_fut results_nqfut_fee8820 2019-09-03
ONR_EVAL_FEE_50K=88.20 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 ONR_EVAL_CONS=0.5 python3 report50k.py ../../data_fut results_nqfut_5y_addon_fee8820 2021-11-15
ONR_EVAL_FEE_50K=88.20 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 python3 report50k.py ../../data_fut results_nqfut_5y_fee8820 2021-11-15
ONR_EVAL_FEE_50K=88.20 ONR_EVAL_CONS=0.5 python3 report50k.py ../../data results_cfd19_addon_fee8820 2019-09-03
ONR_EVAL_FEE_50K=88.20 python3 report50k.py ../../data results_cfd19_fee8820 2019-09-03
python3 nqfut_check.py ../../data_fut ../../data results_nqfut_check
```

#### The website and the indicator now use real futures (`futures_site.py` -> `results_futsite_fee8820/`)

The dashboard's 5-year pages now run on the futures series instead of the CFD. Research round 5's machinery runs unchanged; only its NQ sessions are swapped for `NQFUT.npz` at 5-minute bars. The pages cover:
- 1-5 funded accounts: 12 start dates, round 4's structures A, B and C;
- the add-on against the 40% rule, with the 8 placebo runs;
- every year;
- the trade-by-trade check;
- a data page.

Mean of the 12 start dates, last 5 years, 5 funded + 5 evals at $88.20:

| | 40% rule | 50% add-on (before its price) |
|---|---|---|
| Net a year | $61,504 | $61,757 |
| Worst full year | $33,494 (2023) | $40,104 |
| Worst 12 months | +$22,242 | +$32,294 |
| Eval pass rate | 42.5% | 46.1% |
| First payout after the first eval, median | 64 days | 54 days |

The add-on's +$253 a year is far inside the noise band of the 8 placebo runs ($4,977), and its worst-year gain (+$6,610) is inside that band too ($8,985). So round 5's rule does not adopt it for income at any price. On the earlier futures years, Aug 30 2019 - Nov 14 2021, the gain was +$5,226 a year. The case for buying it is the pass rate, the sooner first payout and the better worst 12 months.

**The indicator follows.** Its live alarm bands now come from `results_nqfut_5y_fee8820/alarm_bands.csv`: one 50K funded account on real futures, last 5 years, 20,000 block-bootstrap paths.

| Day | Median | Yellow below | Red below |
|---|---|---|---|
| 20 | $1,514 | -$3,171 | -$4,924 |
| 250 | $20,316 | +$2,803 | -$4,018 |

Its panel quotes the futures backtest.

**Chart drawing (Nov 19 2026, both indicator files; no trading logic changed).**
- Each trade is drawn like TradingView's position tool, from its entry bar to its exit bar: a red box from the entry to the stop, a green box from the entry to the target, and a gray entry line.
- A compact BUY / SELL label with the contract count marks each entry. A label with the result in $, commission included, marks each exit. Hovering a label shows the prices.
- The funded overnight trade and the pyramid have no fixed target, so they get only the red box. The pyramid's moving stop stays an orange line, and its add is labelled ADD.
- The old triangles and stop / target lines are gone. Purple lines still show the IB stop orders while they wait to fill.
- A "Show stop / target boxes" input turns the boxes off.

```bash
ONR_EVAL_FEE_50K=88.20 python3 futures_site.py ../../data_fut results_futsite_fee8820
```

### Lucid's move-to-live rule: what the maximum really makes (`live50k.py` → `results_live_fee8820/`)

**The most accounts Lucid allows.** Lucid's help centre ("Maximum Number of Accounts", Aug 26 2026) allows 10 accounts per household across evaluations and funded accounts, at most 5 of them funded, plus up to 5 LucidLive accounts. So 5 funded + 5 evals, the plan's default, is already the maximum.

**What every earlier pool figure assumed.** The accounts cycled for ever: an account that took its 5th payout simply ended, and a passed eval took its slot.

**What Lucid's rules say instead:**
- After its 5th payout a LucidFlex account's trader "will be moved live" ("LucidFlex Payouts", Jul 28 2026).
- When a trader is moved live, every simulated account closes, funded and evals alike (live structure, Oct 4 2026).
- Each funded account with at least one payout becomes a live account. It starts at $0 with a $2,000 end-of-day drawdown, which locks at $100 once live profits reach $2,000.
- Live accounts have no consistency rule and allow daily payouts.
- A one-time Live Bonus ($2,000 at 50K, 90/10) is paid once live profits reach $2,100, the first time a trader goes live.
- After losing a live account, a trader may buy evals again after 2 weeks.

**The model** (`live50k.py`'s docstring; fixed before the runs):
- The pool runs as before (`research4.sim_pool`) until the first 5th payout.
- Then the move: funded accounts with a payout go live; the others close, refunded when at least half their drawdown remains; evals in reserve are lost; unpaid sim profit is lost.
- Live accounts trade the funded plan with `FundedAccount`'s own code. Once locked, they keep a $2,000 cushion and withdraw the rest daily at an 80% split, and close at the plan's $400 abandon level.
- 2 weeks after the last live account is gone, the pool starts again from nothing.

The run checks itself:
- With the rule switched off it gives `sim_pool`'s events exactly.
- It reproduces the website's $61,504.

Last 5 years on real futures, mean of 12 start dates, evals at $88.20:

| 5 funded + 5 evals | 40% rule: net a year | worst full year | worst 12 months | 50% add-on: net a year | worst full year | worst 12 months |
|---|---|---|---|---|---|---|
| Accounts cycle for ever (earlier model; not Lucid's rules) | $61,504 | $33,494 | +$22,242 | $61,757 | $40,104 | +$32,294 |
| **Lucid's rules: moved live at the first 5th payout** (live split 80%) | **$48,292** | $32,287 | +$22,242 | **$47,356** | $37,956 | +$19,059 |
| Same, live split 90% (reported since March 2026) | $48,500 | $32,444 | +$22,242 | $47,630 | $38,100 | +$19,059 |
| Each account closed right after its 4th payout (never moved live) | $58,800 | $33,494 | +$22,242 | $59,494 | $38,612 | +$31,809 |

**What happens under the rule:**
- **When:** the first 5th payout comes after a median 265 days (add-on: 122). Over 5 years you are moved live 5 times.
- **Live accounts:** each move opens up to 5 live accounts, 21 over the 5 years. They are identical copies trading the same plan, so they rise and fall together. They close at the $400 cushion after a median 10 sessions (add-on: 19).
- **Withdrawals:** only 60 of 252 live accounts withdrew anything (add-on: 115 of 259), on average $484 gross ($621).
- **Live Bonus:** never earned with the 40% rule. With the add-on, the first set earned it in 2022: 5 × $1,800.
- **Cost of each move:** the evals in reserve, the unpaid sim profit and the weeks it takes to rebuild: 2 weeks' wait, then new evals, one a day.
- **Restart rule:** letting evals start again beside the remaining live accounts changes nothing, because the live accounts end together.

By year (median of the 12 start dates):

| Year | Lucid's rules | Closed after the 4th payout | Cycling for ever | Times moved live |
|---|---|---|---|---|
| 2022 | $42,243 | $40,576 | $40,832 | 1 |
| 2023 | $33,494 | $33,494 | $33,494 | 0 |
| 2024 | $75,351 | $94,469 | $100,018 | 2 |
| 2025 | $32,287 | $47,852 | $39,022 | 1 |
| 2026 (to Nov 17) | $53,563 | $72,005 | $88,273 | 1 |

Under Lucid's rules, 1 to 5 funded accounts with as many evals make $12,436, $23,010, $30,590, $39,208 and $48,292 a year (`lucid_5y.csv`). Since Aug 2019 (`live_summary.csv`, window "all"), the rule takes 5 funded + 5 evals from $58,364 to $46,820, and closing at the 4th payout gives $54,398.

**What it means:**
- The maximum setup makes about $48k a year under Lucid's stated rules, not $62k.
- Closing each funded account right after its 4th payout keeps the 10 accounts cycling and recovers most of the difference ($58.8k).
  - Lucid's risk team decides who goes live, and can move a trader for other reasons, such as lifetime payouts or sim performance. So this is not guaranteed.
  - It gives up the live accounts and the one-time bonus.
- The add-on still changes income by less than the noise. Under the rule it brings the first move live forward (122 vs 265 days) and makes $0.9k a year less.
- The indicator's trades are unchanged; only how the accounts are run differs.

**The indicator follows this from v2.3 (both editions).** The trades, sizes, stops and targets are unchanged.
- **Payout plan.** A new input, "FUNDED: payout plan", defaults to "Close after the 4th payout".
  - The 4th payout request says it is the last one.
  - Once 4 payouts are entered, the panel says to close the account and refill the slot from an eval.
  - "Take the 5th payout" restores the old behaviour, and the panel then says Lucid moves you live.
- **LIVE phase.** A new Phase, LIVE, trades a LucidLive account with exactly the funded plan.
  - Its drawdown trails the end-of-day P&L from $0 by the size's max loss. It locks at +$100 once live profit reaches it, or at the first live payout.
  - The panel says to withdraw nothing before the lock, then everything above the max loss + $100.
  - It says to stop trading the account below the $400 cushion; once no live account is left, Lucid lets you buy evals again after 2 weeks.
- **Header and panel.** Both now quote these figures (real futures, Lucid's rules).
- **Older tooltips.** The ones that still quote CFD results now say so.

**With the add-on's own price (Nov 19).** The user buys the 50% add-on for $10 extra per eval, so each eval costs $98.20. `ONR_ADDON_FEE_50K=10` charges that $10 on the add-on runs' evals only (`results_live_fee8820_addon10/`). The trades are identical; only the accounting changes.

| 5 funded + 5 evals, each account closed after its 4th payout | 50% add-on ($98.20 an eval) | 40% rule ($88.20) |
|---|---|---|
| Net a year | $58,528 | $58,800 |
| Worst full year | $37,451 | $33,494 |
| Worst 12 months | +$30,614 | +$22,242 |

The website's main view is now this setup: the 50% add-on at $98.20, each account closed after its 4th payout. The table of 1 to 5 accounts and the yearly chart show the same setup.

```bash
ONR_EVAL_FEE_50K=88.20 python3 live50k.py ../../data_fut results_live_fee8820
ONR_EVAL_FEE_50K=88.20 ONR_ADDON_FEE_50K=10 python3 live50k.py ../../data_fut results_live_fee8820_addon10
```

### The whole website on the user's plan (Nov 19 2026; `site_v23.py`, `results_v23_*`)

Every page of the website now uses one plan:
- the 50% consistency add-on on every eval at $98.20 ($88.20 with a discount code plus the add-on's $10);
- each funded account closed right after its 4th payout;
- up to 5 funded accounts and 10 in all, one new eval a day.

The only exception is the Tests page. Its research rounds ran earlier, with the 40% rule, $88.20 evals and accounts that kept cycling, and the page says so. The Details page's study moved from the last 4 years on the CFD to the last 5 years on real futures.

**What changed in the code** (each switch defaults to the old behaviour, so earlier results reproduce):
- `report50k.py`, `export_charts.py` and `mnq_real50k.py` read `ONR_EVAL_CONS` (the eval's consistency rule) and `ONR_MAX_PAY` (payouts before an account is closed).
- `export_charts.py` takes an optional futures data folder and the matching `report50k.py` folder. With them, the study window is the last 5 years on real futures. It is then checked against that report: book by year, first pool path, plan and price.
- `export_charts.py` checks the 60 real-MNQ sessions against `mnq_real50k.py`'s counts for each plan (`REAL_BY_PLAN`).
- `research5.metrics` and `research4.run_metrics` take the eval price per run, so one run can price the add-on at $98.20 and the 40% rule at $88.20.
- `make_kpis.py` also writes the distributions table and labels each year from the report's own window.
- `site_v23.py` makes the account tables and the add-on comparison (structures A, C and B, 1 to 5 accounts, 12 start dates):
  - on real futures over the last 5 years;
  - on the CFD for every year since 2011;
  - the 60 real-MNQ sessions for both plans.

**Checks that passed before anything was published:**
- 5 funded + 5 evals here equals `live50k.py`'s B5-addon-stop4: $58,528 a year, worst full year $37,451. The 40% comparison equals its B5-stop4: $58,800.
- `export_charts.py`'s 5-year study equals `report50k.py`'s run of the same plan, in book by year and in the first pool path ($284,780).
- Both plans' 60 real-MNQ sessions equal `mnq_real50k.py`'s counts. In those 50 sessions no account reached a 4th payout, so the payout plan changes nothing there.
- On the page, every one of the 79 drawings runs and every single figure equals its data cell. No link is broken, and nothing overflows at phone width.

**What the plan makes (last 5 years on real futures, mean of 12 start dates):**

| Accounts | Net a year | Worst full year | Months with a payout |
|---|---|---|---|
| 5 funded + 5 evals | $58,528 | $37,451 | 66.8% |
| 5 accounts in all, one new eval a day | $38,755 | $25,585 | 60.1% |
| 5 accounts bought the same day, copy-traded in lockstep | $37,516 | $26,564 | 49.7% |

- **Accounts bought the same day.** They make about the same a year as accounts bought one a day, but they pay out together. They paid in fewer months, and over every year since 2011 on the CFD their longest wait for a payout was 17.5 months against 8.6.
- **The add-on at $10.** It costs $272 a year against the 40% rule and pays for itself up to $7.19 an eval. Both are inside the $4,970 noise band. It raises the worst full year by $3,957 and the worst 12 months from $22,242 to $30,614.
- **Every year since 2011 on the CFD.** 5 funded + 5 evals made $38,539 a year with no losing full year; the worst was 2016's $1,023.
- **The last 60 days on real MNQ.** The add-on did worse in this one path: −$118 for 5 funded + 5 evals against +$9,098 with the 40% rule. Its evals passed a little more often (68.1% vs 66.7%), and its funded accounts met a worse run of days.
- **Double commission plus a tick of slippage** (the 5-year study, median of 10 start dates): $50,130 a year against $57,711.

```bash
ONR_MAX_PAY=4 ONR_EVAL_FEE_50K=98.20 ONR_EVAL_CONS=0.5 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 python3 report50k.py ../../data_fut results_v23_nqfut_5y_addon 2021-11-15
ONR_MAX_PAY=4 ONR_EVAL_FEE_50K=88.20 ONR_NQ_FILE=NQFUT.npz ONR_NQ_TF=5 python3 report50k.py ../../data_fut results_v23_nqfut_5y 2021-11-15
# the same two from 2019-09-03 (results_v23_nqfut_addon, results_v23_nqfut) and on the CFD (../../data: results_v23_cfd19_addon, results_v23_cfd19)
ONR_EVAL_FEE_50K=98.20 ONR_EVAL_CONS=0.5 ONR_MAX_PAY=4 ONR_ADDON_FEE_50K=10 python3 export_charts.py ../../data_live results_v23_charts ../../data_fut results_v23_nqfut_5y_addon
python3 make_kpis.py results_v23_nqfut_5y_addon results_v23_charts/kpis.csv "Nov 15 2021 - Nov 17 2026" "2022-2025" results_v23_charts
ONR_MAX_PAY=4 python3 site_v23.py ../../data_fut ../../data ../../data_live results_v23_site
ONR_MAX_PAY=4 python3 site_v23.py --fut-tables ../../data_fut results_v23_site
```

### Scaling up: bigger accounts (Nov 20 2026; `scale_sizes.py` → `results_scale_sizes/`)

**The constraint.** Lucid allows at most 5 funded accounts per household ("Different types of funded accounts combined may not exceed 5 accounts total"). So the user's 5 funded + 5 evals is already the most accounts. Within Lucid, the remaining lever is the account size.

**Rules at each size.** Lucid's help centre (read Nov 20 2026) confirms the rules `account.RULES` and the indicator use at every LucidFlex size:

| | 25K | 50K | 100K | 150K |
|---|---|---|---|---|
| Profit target | $1,250 | $3,000 | $6,000 | $9,000 |
| End-of-day max loss | $1,000 | $2,000 | $3,000 | $4,500 |
| Qualifying day | $100 | $150 | $200 | $250 |
| Payout cap | $1,000 | $2,000 | $2,500 | $3,000 |
| Max position | 20 MNQ | 40 MNQ | 60 MNQ | 100 MNQ |

At every size: a $500 minimum payout, a 90% split, and a 5-payout limit.

**The model.** The plan runs unchanged at each size: one new eval a day, each funded account closed after its 4th payout, and every dollar limit scaled by max loss / $1,000.

**Prices and their assumptions** (updated Nov 23 2026). Lucid's list prices were $65 / $115 / $215 / $323 when this study first ran. The help centre gives no prices, and the pricing page refused the fetch.
- The user's own prices, with Lucid's 30% discount code: $50.30 at 25K and $88.20 at 50K, and the 50% add-on $10 more at either size.
- 100K and 150K are not confirmed: 30% off the earlier list prices is assumed ($150.50 / $226.10), with the same $10 add-on. If those sizes went up like 50K ($80.50 to $88.20), they cost more than this.
- Prices change no trade.

5 funded + 5 evals, mean of 12 start dates:

| Size, rule | Eval | Last 5 years (futures): net a year | worst full year | worst 12 months | deepest drop | most cash out | 2011-2026 (CFD): net a year | worst full year |
|---|---|---|---|---|---|---|---|---|
| 25K, add-on | $60.30 | $29,052 | $16,415 | +$11,157 | -$4,583 | -$1,935 | $19,870 | $1,122 |
| **50K, add-on (the plan)** | $98.20 | **$58,528** | $37,451 | +$30,614 | -$7,463 | -$3,212 | **$38,539** | **$1,023** |
| 100K, 40% rule | $150.50 | $65,639 | $31,168 | +$22,234 | -$12,190 | -$6,572 | $37,046 | -$3,815 |
| 100K, add-on | $160.50 | $73,675 | $21,023 | +$8,867 | -$12,038 | -$6,586 | $39,926 | -$10,347 |
| **150K, 40% rule** | $226.10 | **$92,775** | $36,770 | +$20,359 | -$17,636 | -$9,986 | **$49,902** | **-$16,858** |
| 150K, add-on | $236.10 | $93,200 | $28,180 | +$9,462 | -$16,527 | -$8,281 | $56,647 | -$21,786 |

From Aug 30 2019 on futures, 150K with the 40% rule made $79,881 a year, against $55,575 for the plan.

**What it means:**
- **150K is the only size that clearly makes more**, about +$34.2k a year over the last 5 years. It is not better every year: in 2023 it made $36,770 against $39,448.
- **Its swings are about 2.4 times deeper.** It needs about $10k of eval fees before payouts catch up. Over 2011-2026 it had a losing year (2013: -$16,858); the plan's worst year was +$1,023 (2016).
- **At 150K the 40% rule is steadier than the add-on**, and cheaper per eval; the add-on's net is about the same ($93,200 against $92,775).
- **100K adds little** to 50K over the long history, with twice the drop. **25K makes half.**
- 50K with the add-on reproduces the website's $58,528 exactly (checked in the script).

The tables carry the Topstep tables' window ids, configs and year labels, so the website can set the two side by side.

```bash
python3 scale_sizes.py ../../data_fut ../../data results_scale_sizes
```

### Topstep: every configuration (Nov 20 2026; `topstep_sim.py` → `results_topstep/`)

**Topstep's rules** (help.topstep.com, read Nov 20 2026; what changed since then is under *Topstep's new rules*):

| | 50K | 100K | 150K |
|---|---|---|---|
| Combine per month, Standard / No Activation Fee path (a reset costs the same) | $49 / $95 | $99 / $149 | $199 / $229 |
| Target / end-of-day drawdown (locks at the start balance) | $3,000 / $2,000 | $6,000 / $3,000 | $9,000 / $4,500 |
| Combine best-day limit | 55% | 55% | 55% |
| XFA payout cap, Standard path (5 winning days of $150+) | $2,000 | $3,000 | $5,000 |
| XFA payout cap, Consistency path (3 days, best day ≤ 40% of the profit since the last payout) | $3,000 | $4,000 | $6,000 |

At every size:
- **XFA:** starts at $0; its drawdown locks at $0 and is set to $0 after any payout.
- **Fees and payouts:** a $149 activation fee per XFA on the Standard fee path; a $125 minimum payout; a 90% split.
- **Limits:** up to 5 XFAs, and no payout-count limit.

**Code changes.** `account.py` gained optional firm rules: `rules`, `lock`, `pass_cons`, `pay_min`, `pay_path`. The defaults are Lucid's. The pools, evals and funded accounts recorded beforehand are identical after the change.

**The model.** The plan runs as at Lucid: 5 funded + 5 Combines, one new Combine a session, and the indicator's 50% eval setting under Topstep's 55%.
- **Payouts:** requests follow the indicator: once an account is $1,000 up, half the profit up to Topstep's cap. Requesting at Topstep's $125 minimum (from $250 of profit) did worse with Standard payouts everywhere except 150K on futures, where it did slightly better: $75,855 a year at 50K over the last 5 years against $77,107, with a worst full year of $31,415 against $37,288 (`results_topstep_paymin125/`). After any payout an XFA's drawdown is $0, so an early small payout leaves little cushion.
- **No payout limit:** accounts are not closed after a set number of payouts.
- **Costs:** each Combine pays its monthly price at the start and every 30 days it is open; each XFA pays its activation fee.

**Not modelled:**
- **Topstep's call-up to a live account.** It is discretionary and closes every XFA. (Dec 22 2026: since Dec 17 you can choose a
  final payout instead of the live account, and `ts_limits.py` models a call-up after every $40,000.)
- **Smaller items:** the optional Daily Loss Limit, the monthly reset credit, and the Scaling Plan tiers. The tier table could not be read, so funded legs are capped at 6 / 10 / 10 micros (three legs inside the 20 / 30 / 30 micros we believe the tiers start at).

**How often that cap binds** (`topstep_cap.csv`). The indicator trades round(350 × max loss ÷ $1,000 ÷ ADR) MNQ a leg, so the cap binds when NQ's average daily range is below about 108 / 100 / 150 points. Over the last 5 years that happened on 0 / 0 / 6 sessions. It happened on most sessions of 2019 on futures (76 / 71 / 87 of 87) and of every CFD year before 2020 (nearly every session of 2011-2017). Lucid's plan, capped at 20 / 30 / 40, traded more on those sessions, so the windows reaching back there compare unlike sizes.

Last 5 years on real futures, mean of 12 start dates:

| Configuration | Net a year | Worst full year | Worst 12 months | Deepest drop | Most cash out |
|---|---|---|---|---|---|
| 50K, Standard payouts, Standard fees | $77,107 | $37,288 | +$28,898 | -$6,555 | -$1,783 |
| 50K, Standard payouts, No Activation Fee | $78,409 | $38,028 | +$30,466 | -$7,220 | -$3,091 |
| 100K, Standard payouts, Standard fees | $103,326 | $28,749 | +$12,024 | -$10,949 | -$3,573 |
| 150K, Standard payouts, Standard fees | $169,466 | $36,570 | +$25,475 | -$18,552 | -$7,039 |
| 150K, Standard payouts, No Activation Fee | $171,183 | $37,109 | +$26,072 | -$18,091 | -$8,006 |
| 50K / 100K / 150K, Consistency payouts | $54,534 / $55,314 / $95,334 | | +$22,796 / $0 / $0 | | |
| Lucid 50K add-on, closed after the 4th payout (the plan) | $58,528 | $37,451 | +$30,614 | -$7,463 | -$3,212 |
| Lucid 150K, 40% rule | $92,775 | $36,770 | +$20,359 | -$17,636 | -$9,986 |

Every year since 2011 (CFD), Standard payouts, Standard fees:
- 50K made $42,160 a year with a worst year of +$5,372; the Lucid plan made $38,539 with +$1,023.
- 150K made $77,859 a year, with a worst year of -$17,535 and a -$34,832 drop.

**What it means:**
- **Standard payouts made more at every size, in every window.** On the Consistency path the 40% rule traps money in the accounts. Of XFAs started every 10 sessions over the last 5 years and traded alone (`topstep_accounts.csv`), the longest wait for a payout reached 311 sessions at 50K, and 8.7% were still open at the end holding $42,398 each that had not been paid out. At 100K and 150K the pool's worst 12 months netted $0.
- **Topstep beats Lucid on paper.** The rules differ in its favour for this plan. XFAs keep paying until they fail, while Lucid's plan closes each account after its 4th payout to avoid going live. Winning days need only $150 at every size, the caps are higher at 100K and 150K, and Combines cost less.
- **The figures are a best case.** Topstep's discretionary call-up to Live would close all 5 XFAs (modelled on Dec 22 2026 in `ts_limits.py`), and since Dec 16 2026 only 5 Combines a month can be bought without the daily loss limit.
- **Size:** **50K** gives the most per dollar of drop. **150K** makes the most, with Lucid-150K-sized swings. **100K** has the weakest worst 12 months.
- **Fee path:** the two net within $1,717 a year of each other in every configuration and window. Over the last 5 years the Standard fee path needed less cash up front at every size.

**On the website** (v16, the Topstep tab), with Lucid at the same sizes beside it from `results_scale_sizes/`:
- all 36 summary rows and every year of each window;
- one XFA at a time, the $125 test in full, the rules and the cap table;
- how to set the indicator at Topstep.

The page was checked cell by cell, and each claim in its text, against these CSVs.

```bash
python3 topstep_sim.py ../../data_fut ../../data results_topstep
ONR_TS_PAYMIN=125 python3 topstep_sim.py ../../data_fut ../../data results_topstep_paymin125
# the tables again from runs.json (summary, years, one XFA at a time, rules, cap):
python3 topstep_sim.py --tables ../../data_fut ../../data results_topstep
```

**Month by month** (`topstep_months.py` → `results_topstep/topstep_months.csv`, `topstep_month_stats.csv`; website v17, Topstep tab).
- **What it re-runs:** the same 216 pools, keeping every calendar month of every configuration and window.
- **Each month shows:** net to you as the median, lowest and highest of the 12 start dates, then the first start date's month in full: Combines bought, passed and failed; XFAs started and lost; payouts (count, gross, Topstep's 10%); Combine and activation fees; net; running total; and the accounts open at the month's end.
- **Checks:** each run's daily cash equals `topstep_sim.cash_flows`, and its months add up to `runs.json`'s years exactly.

The first start date over the last 5 years:

| Setup | Months up | With a payout | Typical month | Worst month | Best month | Longest losing run |
|---|---|---|---|---|---|---|
| 50K, Standard payouts | 42 of 61 | 43 | $5,399 | -$2,323 (Jan 2024) | $19,800 (Dec 2024) | 5 months |
| 150K, Standard payouts | 38 of 61 | 39 | $11,362 | -$4,873 (Jan 2024) | $67,500 (Aug 2024) | 5 months |
| 50K, Consistency payouts | 23 of 61 (31 flat) | 23 | $0 | -$1,129 | $27,000 | 3 months |

Both rows use Standard fees.

```bash
python3 topstep_months.py ../../data_fut ../../data results_topstep
```

**Why Topstep made more** (`topstep_why.py` → `results_topstep_why/why.csv`). The 50K Lucid plan is turned into the Topstep plan one rule at a time, over the last 5 years (mean of 12 start dates, same trades):

| Step | Net a year | Payouts a year (average) | Fees a year | Evals bought a year |
|---|---|---|---|---|
| A. Lucid plan: add-on, closed after the 4th payout, $98.20 evals | $58,528 | 52.0 ($1,452) | $9,478 | 96.5 |
| B. A without the payout limit | $71,909 | 57.0 ($1,559) | $8,007 | 81.5 |
| C. B with Topstep's fees ($49 a month per Combine, $149 per XFA) | $70,502 | 57.0 ($1,559) | $9,415 | 81.5 |
| D. C with Topstep's account rules = the Topstep plan | $77,107 | 60.0 ($1,589) | $8,746 | 75.5 |

Each change alone from A: Topstep's fees $56,504 (−$2,024); Topstep's account rules $63,433 (+$4,905).

**What it means:**
- **The payout limit** is most of the gap (+$13.4k). Lucid's plan closes a working account after its 4th payout, because a 5th moves you live. That account's later payouts are lost, and an eval must be bought to replace it. That edge is exactly what Topstep's discretionary call-up to live could take away.
- **Topstep's account rules** add $5-7k a year. The max loss locks at $0 instead of +$100, and the Combine passes with a 55% best day instead of 50%.
- **Topstep's fees** cost $1.4-2k a year more than your $98.20 Lucid evals, mostly the $149 activation of each XFA.

**Starting cash** (`startcash.py` → `results_startcash/`). The plan is started on many dates: every 5 sessions on futures prices (271 starts, Aug 30 2019 to Dec 6 2024) and every 10 sessions on the CFD (357 starts, Feb 2011 to Nov 2024). Each start runs 2 years. "Cash out of pocket" is the lowest the running total of payouts minus every fee went.

Topstep 50K, Standard payouts, No Activation Fee path ($95 a month), futures starts:
- **Typical start:** median $2,090; back above $0 after a median 38 sessions.
- **How much was enough:** $5,000 for 80% of starts, $7,500 for 91%, $10,000 for 97%, $12,000 for all of them.
- **Worst start:** Aug 5 2020 needed $11,115. Its first payout came Apr 23 2021, and the running total was back above $0 by May 14 2021.
- **Bad timing since 2011:** starting Sep 2023, just before the Oct 2023 - Feb 2024 slump, needed about $10.3k.
- **After 2 years:** every futures start was ahead (median $132k, worst $74k).

The other setups:
- **$49 path:** median $1,823, worst $10,203.
- **Lucid plan:** median $2,062, worst $11,293.
- **CFD starts since 2011:** $12,000 was enough for every Topstep start. 1 of 357 Topstep starts was behind after 2 years (8 of 357 for the Lucid plan).

**Website v18 (Topstep tab):** what changed on the page:
- **Fee-path finding:** at 50K the No Activation Fee path made more in every window.
- **Two new sections:** "Why Topstep made more" (`topstep_why.py`) and "25K at both firms" (`topstep25k.py`, with each year).
- **Instructions:** "Running the indicator at Topstep" now describes v2.5's Topstep setting.
- **A correction:** Topstep's fees cost more, not less, on the Standard fee path. The $149 activation per XFA outweighs the cheaper Combines.
- **Headers:** the summary tables' headers are now written by the page's drawings.
- **Page size:** the page is stored without indentation or comment-only lines to stay under the 256 KB document limit.

**Checks:**
- Every cell of the 24 Topstep tables and every figure and claim in the text checked against these CSVs: 6,255 checks, 0 failures.
- All 36 month-by-month views are unchanged.
- The page harness found no problems, including at phone width.

**25K at both firms** (`topstep25k.py` → `results_topstep25k/`; Lucid from `results_scale_sizes/`).

Topstep's 25K is the Topstep Labs "$25K Static Trading Combine" (help centre, read Nov 20 2026):
- **Combine:**
  - $75 one time, no resets; expires after 90 days;
  - $2,000 target and a STATIC $1,000 max loss;
  - a mandatory $500 daily loss limit;
  - best day <= 55%;
  - 20 micros;
  - at most 5 bought a month;
  - free activation.
- **XFA:**
  - static $1,000 max loss, $0 after the first payout;
  - a $500 daily loss limit;
  - 20 micros, no scaling;
  - a $4,000 payout cap.
- **Assumed:** the 25K page states no other payout rule, so Topstep's general XFA rules are used: 5 winning days of $150 (Standard) or 3 days at 40% (Consistency), 50% of the balance, 90% split.

`account.py` gained `dll` and `max_days` for evals and `lock_after_pay` for funded accounts. A static max loss is `lock = -mll`. The defaults leave every earlier pool, eval and funded account identical (checked against the reference events saved before the first Topstep change).

The daily loss limit is met by capping each day's planned risk at $500. No Combine or XFA day lost more than $500 in 38,525 account-days.

Last 5 years, 5 funded + 5 evals, mean of 12 start dates:

| 25K | Net a year | Worst full year | Worst 12 months | Deepest drop | Most cash out |
|---|---|---|---|---|---|
| Topstep, Standard payouts ($75 Combines, 5 a month) | $31,661 | $4,747 (2023) | $1,018 | -$2,288 | -$1,981 |
| Topstep, Consistency payouts | $35,527 | $14,309 | $10,589 | -$2,194 | -$2,131 |
| Topstep, Standard, without the 5-a-month limit | $40,362 | $20,654 | $16,117 | -$4,362 | -$3,131 |
| Lucid, add-on ($60.30 evals, your price) | $29,052 | $16,415 | $11,157 | -$4,583 | -$1,935 |
| Lucid, 40% rule ($50.30, your price) | $30,897 | $16,221 | $12,899 | -$3,873 | -$1,811 |

Since 2011 (CFD):
- Topstep: Standard $20,477 (worst year +$243); Consistency $21,495 (worst year -$2,113, 2018).
- Lucid: add-on $19,870 (+$1,122); 40% rule $19,364 (-$547, 2016).

**What it means:**
- **At 25K the firms are about even.** At 50K Topstep led by about $19k a year.
- **The 5-Combines-a-month limit** binds in 68% of months on the Standard path, and it is what made 2023 weak.
- **Topstep 50K** (about $78k a year) makes more than twice as much as either 25K.

**Indicator v2.4 / v2.5: a Topstep mode** (both editions, `indicators/onr_book.pine` and `onr_book_addon50.pine`).

A new first input, "Prop firm" (Topstep or Lucid Flex), defaults to Topstep. A Trading Combine is Phase EVAL, and an XFA is Phase FUNDED. The trades, stops, targets and every $ limit are unchanged: Topstep's profit target and max loss equal Lucid's at 50K / 100K / 150K.

At Topstep the indicator uses exactly the rules of the Topstep backtest (`ek`, `fk` and `TS` in `topstep_sim.py`):
- **Max loss:** stops trailing at the start balance ($0); in an XFA it is $0 after any payout.
- **Combine:**
  - each day's target is capped at 50% of the profit target;
  - the "need" shown is Topstep's pass rule: the target, with the best day at most 55%;
  - at most 50 / 100 / 150 MNQ.
- **XFA payouts:** a new input, "TOPSTEP FUNDED: XFA payout path".
  - Standard: 5 winning days of $150 or more at every size, cap $2,000 / $3,000 / $5,000.
  - Consistency: 3 traded days, the best day since the last payout at most 40% of the profit since then, cap $3,000 / $4,000 / $6,000.
  - Both: the request comes once the XFA is $1,000 up and up since the last payout, for 50% of the balance up to the cap.
- **No payout limit:** "Payouts taken" now goes to 99, and the close-after-the-4th guidance is Lucid only.
- **Funded legs:** at most 6 / 10 / 10 MNQ, the panel showing the cap.
- **Lucid-only items** are labelled: the add-on input, the payout plan, and the LIVE phase. A Topstep live account is flagged as not modelled.

With "Prop firm" on Lucid Flex every formula reduces to v2.3's.

**v2.5 adds Topstep's 25K** (the Labs $25K Static account), exactly as `topstep25k.py`:
- $2,000 profit target;
- a static $1,000 max loss: -$1,000 from the start, and $0 after the first XFA payout;
- each day's risk capped at the $500 daily loss limit: the eval stop with commission included, and the funded day budget;
- at most 20 MNQ, with funded legs at most 6;
- a $4,000 payout cap on either path.

v2.4's "Topstep sells 50K / 100K / 150K" warning is gone.

**Checks:**
- Both editions parse.
- The constants for every firm, size and payout path equal `topstep_sim.py`, `topstep25k.py` and `account.RULES`.
- The 25K bracket, floors and day budget equal the 25K backtest on 120,000 random states.

**Checks:**
- Both editions parse with `pynescript`, with no undeclared identifiers.
- The constants, read from the Pine source for every firm, size and payout path, equal `topstep_sim.TS` / `CAP` and `account.RULES`.
- The Pine Combine bracket equals `account.eval_bracket` with Topstep's rules on 20,000 random states.
- The drawdown floor and the payout readiness and amount equal `EvalAccount` / `FundedAccount` on 200,000 random states.


### The website on your Topstep plan (Nov 20 2026; `topstep_report.py` → `results_topstep_report/`, `topstep_charts.py` → `results_topstep_site/`)

The website (v19) now leads with the user's Topstep plan, with Lucid beside it:
- **The plan:** Topstep 50K, the No Activation Fee path ($95 a Combine for every 30 days it is open), Standard payouts, 5 XFAs with 5 Combines behind them.
- **Overview:** every figure has Lucid's next to it, plus a side-by-side table and 1 to 5 XFAs.
- **Every year, Real futures and Details:** these pages now run on Topstep data.
- **Lucid:** the old Lucid overview and the accounts study are now one page, Lucid. The add-on page is now "Lucid add-on".

Two new scripts make the Topstep data, using the same definitions as the Lucid scripts they mirror.

**`topstep_report.py`** follows `report50k.py`'s definitions, using Topstep's rules (`topstep_sim.ek(50)`, `fk(50, "standard")`) and fees:
- a Combine bought on every session of the last 5 years;
- the XFA of every Combine that passed by May 13 2026;
- one account slot from every session to its first payout;
- 5 XFAs + 5 Combines from 10 start dates;
- the double-cost stress test.

`make_kpis.py`'s code then writes `kpis.csv`, `years.csv`, `monthly.csv` and `distributions.csv` in Topstep's words.

Checks:
- The book equals the Lucid plan's year by year. No contract limit binds at 50K in these 5 years: Combines peaked at 9 MNQ.
- The first pool path equals `topstep_sim.py`'s run to the cent ($382,201).
- The alarm bands are the Lucid plan's.

**`topstep_charts.py`** makes `export_charts.py`'s datasets with Topstep's accounts and fees:
- the 60 sessions of real MNQ;
- the last 5 years' slot;
- every year since Feb 15 2011 with the 6-micro cap per XFA leg;
- the cost table;
- 1 to 5 XFAs (`ts_sizes.csv`).

Each Combine's $95 renewal falls on the first session 30, 60, … days after purchase while it is open, the same rule as `topstep_sim.cash_flows`.

Checks:
- The 60-day and 5-year books equal the Lucid plan's trade by trade, and so does the every-year book from 2021.
- The 5-year pool equals `topstep_report.py`'s first path.
- The CFD pool equals `topstep_sim.py`'s CFD run from the same date ($680,733).
- Every slot's cash equals `topstep_sim.cash_flows` on its own events.
- The 5 + 5 row equals `topstep.csv`'s `5y-50-standard-noact`.

Last 5 years (`topstep_report.py`'s definitions; Lucid from `results_v23_nqfut_5y_addon`):

| | Topstep, your plan | Lucid, add-on |
|---|---|---|
| Combine / eval pass rate (one bought every session) | 46.6% | 46.1% |
| Sessions to pass, median | 8 | 8 |
| First payout after the first Combine / eval, median | 54 days | 54 days |
| Funded accounts that reach a payout | 59.0% | 58.8% |
| Payouts per funded account, average | 1.59 | 1.18 |
| Paid to you per funded account | $2,304 | $1,625 |
| Fees per funded account | $212 | $213 |
| 5 + 5, net a year (median of 10 start dates) | $77,368 | $57,711 |
| The same with 2x commission and 1 tick of slippage | $70,948 | $50,130 |

1 to 5 XFAs, each with a Combine behind it (mean of 12 start dates), against Lucid's N funded + N evals:

| | 1 + 1 | 2 + 2 | 3 + 3 | 4 + 4 | 5 + 5 |
|---|---|---|---|---|---|
| Topstep, net a year | $15,305 | $30,529 | $47,814 | $61,990 | $78,409 |
| Topstep, most cash out of pocket | -$1,077 | -$1,773 | -$2,272 | -$2,747 | -$3,091 |
| Lucid, net a year | $11,878 | $23,990 | $37,643 | $47,569 | $58,528 |

Every year since Feb 15 2011 (CFD), with the 6-micro cap:
- **One XFA trading every session** made $186,388, against $232,257 for a Lucid funded account, whose cap is 20.
  - Before 2020 NQ's range was small, so Topstep's cap held every leg at 6 MNQ. That cut both profit and commission: in 2017 one XFA kept $3,494 of $6,935, while the larger Lucid trades kept $555 of $9,275.
- **5 XFAs + 5 Combines** netted $680,733 ($43,241 a year, every year positive), against $601,804 for Lucid's 5 + 5.
- **One account slot** netted $124,226, against $100,398 at Lucid.

The 60 sessions of real MNQ: the funded accounts took the same trades and requested the same payouts (5, $2,814 gross), and 33 Combines passed against 32 evals. Net for 5 + 5: −$32 at Topstep against −$118 at Lucid; the difference is the fees.

The page's main script is now its own document (`files/app.js`, 90 KB), loaded with `<script src>`. The page document is 207 KB of its 256 KB limit, and the v18 page was 256 KB with the script inside it.

The harness passed on the published version:
- all 102 drawings ran;
- every figure equals its data cell, including figures that name a row by several columns;
- no broken links or duplicate ids;
- the tabs work;
- no sideways scroll at 390 px.

Changes to the datasets:
- **Added:** 17 Topstep datasets (`ts_*`).
- **Retired:** 12 Lucid datasets the page no longer draws: `all_days`, `all_trades`, `slot_all`, `history`, `months_all`, `real_account`, `real_evals`, `real_pool`, `slot_5y`, `years`, `monthly` and `distributions`. Their files stay in `results_v23_charts/` and `results_v23_nqfut_5y_addon/`.

```bash
python3 topstep_report.py ../../data_fut results_v23_nqfut_5y_addon results_topstep_report
python3 topstep_charts.py ../../data_live ../../data_fut results_v23_charts results_topstep_report results_topstep_site
```

### Your plan: how to run and grow the accounts (Nov 21 2026; `plan_search.py` → `results_plan_search/`)

`plan_search.py` asks which way of running and growing the accounts makes the most money for its risk.

**The setup:**
- Every payout stays in the business, and 30% of each payout to you is set aside for tax (an assumption).
- "Spare cash" is business cash minus that set-aside.
- A plan is a starting setup plus steps. Each step is taken the first session the spare cash reaches its amount.
- Those amounts are reserves: each setup's deepest fall since Aug 30 2019 on real futures (5 funded + 5 evaluations, the worst of 12 start dates), rounded up:
  - Topstep 50K $11,000, 150K $24,000;
  - Lucid 50K $12,000 ($11,000 before the Nov 23 prices), 150K $22,000.
  - The plan's steps are these reserves: Lucid at Lucid 50K's, Topstep 150K at Topstep 150K's, and the car once both are covered (`final_at` in the code).
- **The range rule:** a new Topstep Combine is 150K only while NQ's 14-day range is at least 151 points, otherwise 50K. 151 is where a 150K XFA's 10-micro leg cap stops binding. Below it, a 150K account trades no more than a 100K.
- **Start dates:** the first session of every month.
  - Sep 2019 to Nov 2023 on real futures: 51 starts, a market like today's.
  - Mar 2011 to Nov 2023 on the Nasdaq-100 CFD: 153 starts, including the quiet years.

**Checks:**
- The pool code equals `research4.sim_pool` with `topstep_sim.cash_flows` (both fee paths) or Lucid's flat price, session by session, for all 11 account types and two reserve sizes.
- The reserves equal the deepest falls in `topstep_sim.py`'s and `scale_sizes.py`'s runs.
- The earlier scratch runs of rounds 1 and 2, the car variants and the first ladder were reproduced exactly before 36 months was made an exact cut-off. Earlier chat figures had measured some plans at the end of month 36, about 37 months.

**Round 1 (17 plans) and round 2 (14 plans).** Today's market; the money made is after every cost and the tax set-aside, at exactly 36 months:

| Plan | Own money in, worst | Deepest fall | 3 years, typical | 3 years, worst | Quiet years: typical | Quiet years: deepest fall |
|---|---|---|---|---|---|---|
| Topstep 50K 5+5 only | $11,020 | -$11,020 | $133,280 | $93,572 | $71,299 | -$10,165 |
| + Lucid 50K at $23k | $11,020 | -$21,933 | $199,128 | $143,000 | $113,152 | -$23,012 |
| + Lucid, then Topstep 150K always | $11,020 | -$35,010 | $278,046 | $150,067 | $131,245 | -$57,677 |
| + Lucid, then Topstep 150K by the range rule | $11,020 | -$34,167 | $271,414 | $150,201 | $136,540 | -$24,242 |
| + Lucid, then both firms 150K | $11,020 | -$45,011 | $302,645 | $122,624 | $137,508 | -$42,150 |
| Topstep 150K from day one | $31,153 | -$31,153 | $234,796 | $168,553 | $85,814 | -$71,148 |
| **Lucid at $12k, Topstep 150K by range at $24k (the plan)** | **$11,020** | **-$35,181** | **$295,179** | **$167,290** | **$143,246** | **-$24,242** |

What changed little: the Standard fee path, Lucid's 40% rule, and the range rule at 125, 175 or 200 points. What did not help, or helped only with more risk:
- 3 or 7 Combines in reserve. 3 made less ($117,347 in 3 years against $133,280 for Topstep 50K alone). 7 needed more of your own money ($12,635) and fell deeper (-$37,697 against plan B's -$34,167), for about the same in today's market, though it made more in the quiet years ($162,528 against $136,540);
- Lucid 150K by range: more in a typical start ($290,744 against plan B's $271,414), but deeper falls (-$43,273; -$39,500 in the quiet years) and a lower worst start ($146,909 against $150,201);
- every step at once (up to $29,172 of your own money);
- half the reserves without the range rule (quiet years: a deepest fall of -$57,971).

**The car ($15,000).** The plan buys it at $51,000 of spare cash: the $36,000 that covers what is running, plus the car ($50,000 and $35,000 before the Nov 23 prices).
- **When:** a typical 13.8 months after the first Combine; 9 in 10 by 18.9 months, the latest 23.4.
- **Cushion afterwards:** spare cash never fell below $25,643, or $18,229 in the quiet years.

Other timings:
- **At $26,000 before Lucid (the previous answer):** never ran out of money, but once left only $936.
- **At $40,000–45,000 after the steps:** at $45,000 no start went below zero (the lowest was $7,854); at $40,000 one start went to -$8,177.
- **Before 150K (at $37,000):** 3 starts went below zero, the worst to -$9,619.
- **Before Lucid (car first, at $37,000 or $30,000):** 1 or 5 starts went below zero (2 or 8 in the quiet years), the worst to -$2,302 or -$7,093.

**Steps of the plan** (`final_steps.csv`, today's market, typical / 9 in 10 by):
- Lucid at $12k: 5.9 / 10.0 months.
- Topstep 150K by range at $24k: 8.8 / 12.7 months.
- The car at $51k: 13.8 / 18.9 months.

**The first ladder** (1 XFA + 1 Combine, 2 + 2 at the first payout, 5 + 5 at $11k, Lucid at $22k, both firms 150K at $46k, the car at $61k):
- needed at most $3,870;
- made a typical $193,104 in 3 years (worst start $63,498; quiet years $57,906);
- the car came at a typical 23.8 months.

**Starting with only $500 or $1,000** (`budget.csv`; `budget_table.py` → `budget_view.csv`). The plan's steps are unchanged; a start "runs out" when nothing is trading and the spare cash pays for neither a new evaluation nor a waiting activation. The rule: buy only while the spare cash covers the price, one more month of every open Combine and, on Topstep's Standard fee path, the $149 activation. A Lucid way in buys one eval at a time (a one-off price) until the first payout, then starts Topstep 5+5 and follows the plan.

The table uses every 5th session as a start, followed for 24 months (216 starts today's market / 659 quiet years); each cell is the share of starts that ran out:

| Way in | $500 | $1,000 |
|---|---|---|
| Topstep 5+5 at once, No Activation Fee | 71% / 74% | 59% / 60% |
| Topstep 5+5 at once, Standard fee path | 74% / 75% | 59% / 61% |
| One Topstep Combine at a time, No Activation Fee | 69% / 65% | 55% / 48% |
| One Topstep Combine at a time, Standard fee path | 76% / 70% | 51% / 50% |
| One Lucid 50K eval at a time, 40% rule ($88.20) | 64% / 66% | 43% / 42% |
| One Lucid 50K eval at a time, add-on ($98.20) | 73% / 70% | 52% / 55% |
| **One Lucid 25K eval at a time, 40% rule ($50.30)** | **62% / 53%** | **42% / 40%** |
| One Lucid 25K eval at a time, add-on ($60.30) | 67% / 64% | 43% / 47% |

Combines bought on back-to-back days pass and fail together, so a small budget does better spread over time. A one-off eval price with no monthly renewal makes the money last longest.

**Lucid 25K or 50K with $500 (at the Nov 23 prices).** 25K ran out less often than 50K with either rule and ended ahead after 2 years more often (today's market / quiet years):
- 40% rule: 62% / 53% ran out against 64% / 66%; ahead after 2 years 38% / 43% against 36% / 31%.
- With the add-on: 67% / 64% against 73% / 70%; ahead 33% / 32% against 27% / 28%.
- The add-on made both sizes worse with $500. Each eval costs $10 more, so $500 buys 8 tries at 25K instead of 9 (5 at 50K either way).
- 25K got far more starts to a first payout: 25 of 216 had none within 2 years, against 67 at 50K. Most 25K starts that ran out did so after the first payout, once the plan had moved the money into Topstep Combines (109 of 134).
- With $1,000 the two sizes are close with the 40% rule (42% / 40% ran out against 43% / 42%).

With $1,000 and Lucid 25K one eval at a time (40% rule; 50K in brackets):
- the first payout came a median 2.5 months in when it came (2.1);
- 5 Topstep XFAs were open by a median 4.3 months (3.8);
- the car came a median 17.4 months in, for the starts that did not run out (15.9).

**Indicator v2.6** adds the input "PLAN: my spare cash has reached $24,000 (150K step)" and the panel line "Next Topstep Combine".
- Before the step it says 50K.
- After it, 150K while NQ ADR is at least 151 points, otherwise 50K: the same rule as `Pool.pick`.
- No trade, size or rule changes.
- Both editions parse with `pynescript` with no undeclared or twice-declared names.

**Indicator v2.6.1** (review fix): once an eval's profit reaches its target, with the best day inside the firm's rule (Topstep 55%, Lucid the rule bought), it signals no new eval trades. The backtest's evals already stop at the pass; v2.6 kept signalling and showed a negative "need $-X more". The panel now says "profit target reached" and to set Phase to FUNDED once the firm confirms the pass. Topstep's 2-day Combine minimum is always met under its best-day rule (`topstep_sim.py`). Nothing else changes.

```bash
python3 plan_search.py ../../data_fut ../../data results_plan_search     # about 19 minutes on 4 cores
python3 plan_search.py ../../data_fut ../../data results_plan_search --budget-only
python3 budget_table.py results_plan_search                               # the $500 / $1,000 table (budget_view.csv)
```

### A second indicator checked: "W+Z Funded" (Nov 22 2026; `wz_check.py` → `results_wz/`)

The user pasted an indicator for funded accounts: a Williams breakout (OCO at the 09:30 open ± 0.3 × yesterday's RTH range, stop the other level or −$490 per MNQ, out at 15:59) and the Zarattini 5-minute candle (at 09:35 with the first 5 minutes; stop 0.10 ADR, target 1.0 ADR), 2 MNQ each at 50K, a −$1,200 day limit, and the plan "funded 50Ks: 3 run ONR, 2 run this". `wz_check.py` replicates its rules in the indicator's own bar order:
- exactly on the 1-minute CFD (2011–2026);
- on 5-minute bars for the futures file. On the CFD the 5-minute version came within about 4% of the exact one: Zarattini was identical and Williams slightly higher.

Costs are $1.34 per MNQ round turn and 1 tick on stop and market fills, as written. Half days, early closes and days the CME is shut are skipped.

**The two trades, 50K ($ after costs):**

| Period | Williams | Zarattini | Both, per year |
|---|---|---|---|
| 2011–18, CFD | +$7,059 in 8 years (t 1.23) | −$140 (t −0.05) | +$885 |
| 2019–23, CFD / futures | t 1.06 / 0.83 | t 2.42 / 2.23 | +$8,108 / +$7,818 |
| 2024–26, CFD / futures | t 2.15 / 2.25 | t 1.73 / 1.27 | +$20,723 / +$19,575 |

The indicator's "sealed 2024-26 t 2.40" for Zarattini does not reproduce: t 1.73 on the CFD, 1.27 on the futures file and 0.39 on its real-futures sessions alone (202). The 2.42 is 2019–23.

Robustness:
- Zarattini entered 2 or 3 minutes late: t 0.33 / 0.67 in 2019–23.
- 4 ticks of slippage: 2011–18 becomes −$1,984 a year.
- The day limit fired on 2 of 3,903 CFD days, and on 1 of 1,781 futures days.

Overlap with ONR:
- Zarattini trades the same first-5-minute direction as ONR's 09:35 pyramid.
- Daily P&L correlation with ONR's funded book is +0.38 to +0.47, and about +0.5 by month.
- In 2019–26, W+Z also lost in 21 of ONR's 30 losing months.

**Pools of 5 funded + 5 evals** (evals trade ONR), futures file Nov 15 2021 → Nov 17 2026, mean of 12 start dates (`pools.json`):
- Topstep: No Activation Fee Combines, Standard payouts.
- Lucid: $80.50 evals, each account closed after its 4th payout.
- W+Z accounts trade as written, with no cushion check, and the max loss is checked at each day's worst point (both firms enforce it intraday).

| Funded | Topstep $/yr | Lucid $/yr | 3 years, Topstep / Lucid | Worst 12 months | Months with a payout |
|---|---|---|---|---|---|
| 5 ONR | $78,409 | $59,550 | $200,173 / $167,733 | $30,466 / $23,173 | 72% / 65% |
| 3 ONR + 2 W+Z | $75,535 | $57,330 | $187,965 / $151,808 | $22,796 / $15,114 | 79% / 74% |
| 5 W+Z | $58,344 | $39,693 | $131,159 / $100,658 | −$2,592 / −$325 | 52% / 57% |

What each funded account did:
- **Topstep:** a W+Z account paid $2,243 against ONR's $2,615, and 97% of W+Z accounts ended at the max loss.
- **Lucid:** $1,202 against $1,679, and 92% ended at the max loss.

Checked at the close only, the mix would still make less than 5 ONR: $77,946 against $78,409 at Topstep, $58,604 against $59,550 at Lucid.

From Feb 2011 on the CFD, the mix made $38,537 against $43,241 (Topstep) and $33,146 against $36,784 (Lucid). The mixed pool code with no W+Z slot equals `research4.sim_pool` (checked).

**A bad print in the futures file.** `NQFUT.npz` (from Yahoo's MNQ, and its NQ file too) has a 2026-10-30 15:00 ET bar with open = high = 29,562.00 after a 28,234.50 close (low 28,284.00, close 28,307.25). `wz_check.repair` sets its open to the previous close; no other bar matches. It inflated that day's range and the ADR of the next 14 sessions. Effect on published figures:
- Lucid 5 + 5 over the last 5 years: $60,318 → $59,550 a year. Topstep unchanged at $78,409.
- Real MNQ, Sep 9 – Nov 17 2026:
  - one funded account +$16,977 (71 trades) → +$18,671 (73);
  - Lucid evals passed 30 of 46 → 32 of 48, add-on 33 of 47 → 32 of 47, Topstep 33 of 47 unchanged.
- Every other published ONR Book result has since been rerun on data repaired at the source (*Two bad prints repaired*, below).

**Version 2** (pasted later the same day; `results_wz_v2/`) changes one rule: no Williams trade on the session after a weekday holiday, an early close or any other gap. That is about 12 sessions a year: on the CFD, 94 after gaps and 95 after half days since 2011. Its early closes come from a hand-typed list (Nov 2026 – 2027 only); here `holidays.half_day` stands in for every year. Zarattini is unchanged.
- **Williams:** a little better: 2019–23 t 1.10 (futures 0.97), 2024–26 t 2.33 (2.31).
- **W+Z a year:** +$882 in 2011–18 (3 of 8 years lost money), +$8,172 in 2019–23, +$21,769 in 2024–26.

| Funded, version 2 (futures file, 12 starts) | Topstep $/yr | Lucid $/yr | 3 years, Topstep / Lucid | Worst full year | Worst 12 months | Months paid |
|---|---|---|---|---|---|---|
| 5 ONR | $78,409 | $59,550 | $200,173 / $167,733 | $38,028 / $34,341 | $30,466 / $23,173 | 72% / 65% |
| 4 ONR + 1 W+Z | −$575 | +$368 | −$3,123 / −$4,933 | | | +6.7 / +8.4 pts |
| 3 ONR + 2 W+Z | $76,206 | $56,759 | $199,002 / $148,240 | $42,001 / $24,726 | $30,078 / $15,146 | 80% / 75% |
| 5 W+Z | $62,123 | $40,702 | $138,141 / $104,632 | $20,912 / $10,157 | −$805 / −$254 | 57% / 54% |

The 4 + 1 row shows differences from 5 ONR, averaged over the 12 start dates.
- **Topstep 3 + 2:** less a year than 5 ONR in all 12 starts.
- **Lucid 4 + 1:** more a year in all 12 starts, less over 3 years in all 12.
- **From Feb 2011 on the CFD, 3 + 2:** $37,770 against $43,241 (Topstep) and $33,008 against $36,784 (Lucid).
- **Noise:** version 1 → 2 changes about 12 Williams trades a year, yet moved Topstep's 3-year mix by +$11,037. Pool differences of a few thousand dollars are within the noise of which accounts happen to end when.

```bash
python3 -I wz_check.py CFD_DIR FUT_DIR results_wz      # version 1: trades, years, sensitivity, pools
python3 -I wz_check.py CFD_DIR FUT_DIR results_wz_v2 v2
```

### Two bad prints repaired (Nov 22 2026; `clean_prints.py`)

Every price file was searched for single bad prints: one price that jumps out and straight back, more than 0.5% from
the bars around it. Each candidate was checked against the Nasdaq-100 CFD. It counts as a bad print only when the CFD
moved less than 40% as far in the same direction over that bar and the next (`clean_prints.py`'s docstring has the exact
rule). Two bars qualified, and only their outlying prices were replaced, by the CFD's at the futures' price level:

| Bar | File | Bad price | Repaired | Around it |
|---|---|---|---|---|
| 2021-01-26 00:00 ET | the user's NQ export | high 14,959.50 | 14,807.57 | bars of 14,794 – 14,827; the CFD moved 7% as far |
| 2026-10-30 15:00 ET | Yahoo's MNQ=F and NQ=F | open = high = 29,562.00 | open 28,319.99, high 28,333.12 | previous close 28,234.50; the CFD moved 4% as far |

Every other candidate was kept. The CFD or the S&P made the same move (March 2020, the April 2025 tariff days, CPI and
jobs releases), or the CFD had no bars then and the move fell on news (the COVID Sunday open, Amazon and Nvidia
earnings, the March 2023 jobs report). The Nov 5 2026 10:50 drop is real: the CFD made 85% of it.

**What the Oct 30 bar did.** It raised that day's day-session range from 627.25 to 1,329.00 points, so the 14-session
ADR was 50 points too high from Nov 2 to the end of the data (Nov 17). The ADR sets sizes and stops, so on Nov 2, 4
and 5 a 50K funded account traded 1 MNQ instead of 2 and the eval 2 instead of 3. The 2021 bar was overnight, outside
the day session, and changed no trade.

**Where the repair runs.** `prep_nqfut.py` now calls `clean_prints.repair` on the series it builds and records the
repairs in `NQFUT.npz.json` (`bad_prints_repaired`). The 60-day Yahoo file is repaired right after its download
(*Reproduce*): `clean_prints.py` writes the repaired file and a `.json` record of each repair next to it. The CFD files
needed no repair.

**Every published ONR Book result was rerun** on the repaired files. The runs are deterministic: the results that read
only the CFD came out byte-identical. (The W+Z study above was dropped and not rerun; it had already used its own repair
of the Oct 30 bar, which gives the same day range.) What changed:

| Figure (last 5 years on real futures unless noted) | Before | After |
|---|---|---|
| Topstep 50K plan, 5 XFAs + 5 Combines | $78,409 | $78,409 (unchanged) |
| Topstep 150K, Standard payouts: Standard fees / No Activation Fee | $168,547 / $170,264 | $169,466 / $171,183 |
| Lucid 50K plan: add-on at $90.50, each account closed after its 4th payout | $59,716 | $59,272 |
| Lucid 50K, 40% rule, closed after the 4th payout | $60,318 | $59,550 |
| Lucid's move-to-live rule: 40% rule / add-on | $50,096 / $48,924 | $48,975 / $48,068 |
| Eval pass rate: add-on / 40% rule | 46.2% / 42.5% | 46.1% / 42.5% |
| One funded account trading every day, a year | $21,081 | $21,419 |
| Live alarm bands, median at day 20 / day 250 | $1,504 / $20,110 | $1,514 / $20,316 |
| Real MNQ Sep 9 – Nov 17 2026: one funded account | +$16,955 (71 trades) | +$18,649 (73 trades) |
| Real MNQ: evals passed (40% rule) | 30 of 46 | 32 of 48 |
| Real MNQ: 5 funded + 5 evals ($115 evals) | +$18,360 | +$8,670 |

Unchanged: the plan (`plan_search.py`: about $296k in 3 years for a typical start, $169k for the worst), every worst
full year, worst 12 months and longest wait for a payout, and the first-payout medians (54 and 64 days).

**The other errors the audit found, all fixed:**
- `scale_sizes.py` reused its `runs.json` even when the price files had changed, so a rerun would have kept the old
  figures. It now keeps each data folder's sha256 in `runs_data.json` and makes a run again when the files differ. Its
  fresh run on the repaired data, and a second run reusing it, give identical tables.
- `topstep_why.py`, `scale_sizes.py` and `export_charts.py` (`REAL_BY_PLAN`) check themselves against published figures.
  They now pin the repaired values, and every check passes.
- `results_50k/real_mnq_50k.txt` is `mnq_real50k.py`'s output and is regenerated; `results_50k_fee8820/distributions.csv`
  is written by the `make_kpis.py` command in *Reproduce* and is now committed.
- `results_car_timeline/` was left behind when its script was removed (a9e3309) and is deleted.

**The website** (page version 22): 45 of its 71 datasets were replaced by the rerun files. The page text was corrected
where it wrote a figure or a version itself: both trade counts (73 and 1,718), the Topstep-versus-Lucid sentence on the
real-MNQ page (33 Combines passed against 32 Lucid evals now), and three mentions of the indicator version. A Nov 22 note
was added under "Latest". The page harness passed with the new data: all 560 drawings ran, every figure equals its data
cell, no link is broken and nothing overflows at phone width. Every sentence whose numbers changed was reread against
the new values.

**Indicator v2.6.2** (both editions): only texts and the live alarm bands change. The header and tooltips quote the
repaired figures, and the bands are `results_nqfut_5y_fee8820/alarm_bands.csv`. No trade, size or rule changes. Both
editions parse with `pynescript`, with no undeclared or twice-declared names.

### New Lucid prices (Nov 23 2026; `account.USER_EVAL`, `USER_ADDON`)

The user's Lucid prices with the discount code changed: a Flex 50K eval is now $88.20 (it was $80.50) and a 25K eval $50.30, and the 50% consistency add-on is $10 more at either size ($98.20 / $60.30). 100K and 150K are not confirmed: 30% off the earlier list prices is assumed ($150.50 / $226.10, $10 more with the add-on). Prices change no trade: net = 90% of payouts − the price × the evals bought.

**Code.**
- The prices live in one place, `account.py` (`USER_EVAL`, `USER_ADDON`, `USER_TAG`). Every script that prices the user's plan reads them: `site_v23.py`, `scale_sizes.py`, `plan_search.py`, `startcash.py`, `topstep_why.py`, `topstep_sim.py`'s check and `export_v23_xlsx.py`.
- The checks that compared against pinned figures now read them from the result files they cite. `scale_sizes.py` reuses saved runs only at the same prices.
- `plan_search.py` now derives the plan's steps from the reserves (`final_at`), and round 2's labels too. It also tests one Lucid 25K eval at a time as a way in. `budget_table.py` (new) turns its 24-month runs into one row per way in.

**What was rerun.**
- The `*_fee8050` folders are now `*_fee8820` (`ONR_EVAL_FEE_50K=88.20`).
- These folders were rewritten in place: `results_v23_*`, `results_scale_sizes`, `results_plan_search`, `results_topstep_why`, `results_startcash`, `results_v23_charts`, `results_v23_site`, `results_topstep_report` and `results_topstep_site`.
- Topstep's results do not depend on Lucid's prices: `topstep_sim.py` run again gives `results_topstep/` byte for byte.
- The futures folders' `kpis.csv` had not been regenerated after the Nov 22 repair. They are now made from their own `summary.json`.
- The spreadsheet `results_v23_trades_fee8820/ONR_v2.3_backtest.xlsx` was recalculated: 17,155 formulas, no errors.

Last 5 years on real futures, 5 funded + 5 evals, each account closed after its 4th payout (mean of 12 start dates):

| | Before (Nov 22) | Now |
|---|---|---|
| Lucid 50K, add-on (the plan) | $59,272 ($90.50 evals) | $58,528 ($98.20) |
| Lucid 50K, 40% rule | $59,550 ($80.50) | $58,800 ($88.20) |
| Lucid 50K, add-on, moved live at the first 5th payout | $47,143 | $46,431 |
| Lucid 25K, add-on | $29,833 ($51.15, assumed) | $29,052 ($60.30) |
| Lucid 25K, 40% rule | $31,269 ($45.50, assumed) | $30,897 ($50.30) |
| Topstep 50K (the plan) | $77,107 | $77,107 |

- **The add-on at 50K** costs $272 a year against the 40% rule after its own price; it pays for itself up to $7.19 an eval. What it buys is steadiness: more evals pass and the worst 12 months are +$30,614 against +$22,242.
- **The plan.** Lucid 50K's deepest fall since Aug 2019 is now $11,293, so its reserve rounds up to $12,000. The plan's steps are the reserves, so it now adds Lucid at $12,000 of spare cash (was $11,000) and buys the car at $51,000 (was $50,000). A typical start made $295,179 in 3 years (was $296,299), the worst start $167,290 (was $169,028).
- **Starting with $500:** Lucid 25K beat 50K with either rule (see *Starting with only $500 or $1,000* above). The best of the 8 ways in was one 25K eval at a time with the 40% rule.
- **Indicator v2.6.3** (both editions): only texts change. The header, the panel and the tooltips quote the new prices and figures, the add-on's figures now include its own $10, and the plan's Lucid step reads $12,000. No trade, size, rule or alarm band changes.

```bash
# ONR_EVAL_FEE_50K=88.20 for the *_fee8820 folders (commands in each section above); the plan's folders:
python3 scale_sizes.py ../../data_fut ../../data results_scale_sizes
python3 plan_search.py ../../data_fut ../../data results_plan_search && python3 budget_table.py results_plan_search
python3 topstep_why.py ../../data_fut results_topstep_why
python3 startcash.py ../../data_fut ../../data results_startcash
python3 topstep_sim.py ../../data_fut ../../data /tmp/topstep_check   # equals results_topstep/
```

### Edges by leg (1 MNQ, R = initial risk; `overfit.py`)

| Leg | Trades | Mean R | t | Years positive | Real vs random sides |
|---|---|---|---|---|---|
| Overnight (0.5 ADR stop) | 1,303 | +0.029 | 1.2 | 10/16 | random mean −0.033 (best +0.008), opposite −0.101 |
| Opening-drive pyramid | 1,805 | +0.177 | 5.4 | 13/16 | random mean +0.067 (best +0.103), opposite −0.042 |
| IB breakout | 3,591 | +0.065 | 3.1 | 13/16 | 2011–18 t = 1.0, 2019–26 t = 3.3 |

IB breakout by direction vs the 09:35 drive (2011–18 / 2019–26): with the drive +0.090R / +0.180R, against it
+0.024R / −0.087R, no drive that day +0.013R / +0.123R.

Overnight signal with no stop: +0.051 ADR per trade, t = 4.1 (2011–18 t = 2.9, 2019–26 t = 2.8); edge rises smoothly
with the threshold (0.5 → 1.0), barely changes with entry 18:05–20:00 or exit 08:25–10:00. Overnight leg in R by stop
width (2011–18 / 2019–26): 0.35 ADR +0.024 / −0.001, 0.5 ADR +0.028 / +0.030, 0.75 ADR +0.034 / +0.057, 1.0 ADR
+0.030 / +0.047. Pyramid positive in both halves for every threshold (0.05–0.20), stop, add and trail tested; best at
09:35, weaker at 09:33 / 09:40 / 09:45. IB breakout: 2011–18 t ≤ 1.6 for every variant, 10:00 IB negative.

### v1 header claims vs this replication

| v1 claim | Replication |
|---|---|
| Eval pass 48% / 49% (2011–20 / 2021–26) | 42.9% / 50.4% |
| Coin-flip sides pass 35–36% | 30.9% / 36.8% |
| 50% add-on 47% / 52% | 42.0% / 49.0% (no gain over 40%) |
| 8–9 sessions to pass | median 9–10 |
| Longest dry spell 14.0 / 14.2 months | v1: up to 36 months (2011–18), 14.5 (2019–26); depends on the start date |
| $500 payout in ~45–50% of months | v1: 11.5% (2011–18), 43.4% (2019–26); v2.1: 33.3% / 53.3% |
| 16/16 years positive | true for the combined funded book; single legs 10–13 of 16 |
| Holds with 2–3× costs and 1-minute-late entries | true for 2019–26 only; 2011–18 payouts roughly halve |

## Code review findings fixed in v2.1

1. **Funded size fixed at 1 MNQ** regardless of volatility → ADR-normalised `round(350 / ADR)`, 1–10 MNQ (input,
   default Auto; identical to v1 while the range is above ~233 points).
2. **Half days traded:** the panel said "no new trades" on early-close days but the code still fired the 09:35 and
   10:30 entries, and only Thanksgiving Friday / Dec 24 were known. v2 computes all US holiday half-sessions and early
   closes (MLK, Presidents, Memorial, Juneteenth, July 4 observed, Labor Day, Thanksgiving + Friday, Dec 24, July 3)
   and blocks RTH entries on them (backtest effect: neutral within noise; done for the 13:00 halt).
3. **Eval stop ignored commission:** a full stop-out cost `$sl + n x $1`; with 5+ contracts that breached the account
   limit the bracket was sized to respect. Now the stop distance leaves room for commission.
4. **Pyramid add filled at its level even when the bar gapped past it** → fills at the open (stop-order behaviour).
5. **Payout check missed Lucid's "positive net profit since the last payout"** → new input "P&L right after your
   last payout"; the panel also shows the maximum allowed request.
6. Silent skips: funded legs blocked by the day budget or cushion now say why in the panel.
7. 09:30 / 16:00 alerts fired every day even when flat → only when a position is open.
8. No check that the chart shows overnight bars (an RTH-only chart never fires the 18:10 trade) → panel warning.
9. Chart-built ADR fallback counted partial sessions → full sessions only. `peakEod` / `bestDay` can no longer be
   negative. Unused `isON` removed.
10. **Opposite positions:** the IB breakout could go short while the pyramid (or another account's eval) was long →
    on 09:35-drive days only the drive's side is placed. Every position in every account now always points the same
    way, so copy-trading several accounts can't create prohibited hedges.

Static checks (no TradingView compiler here): v1 and v2.1 both parse with `pynescript` (a full Pine grammar), and a
scope-aware check of the syntax tree finds no undeclared or out-of-block identifiers; both checks catch deliberately
injected errors. The holiday calendar's Pine logic matches an independent Python version on every day 2010–2035.

Kept as is (checked): no look-ahead in the ADR and score requests; the score after a half session reuses the last full
session's value (62 of 1,303 overnight trades, average +0.07 ADR, not harmful); news filter heuristic (first Friday
≤ 7th; small effect either way).

## Reproduce

*The earlier series. Your futures files' results: the commands at the end of* Your MNQ file and real S&P 500 futures *above.*

```bash
python3 backtest/onr/fetch_histdata.py data/raw SPXUSD NSXUSD
python3 backtest/onr/prep_data.py histdata data/raw data SPXUSD NSXUSD
curl -s -A "Mozilla/5.0 (X11; Linux x86_64)" -o data/MNQ_5m.json "https://query2.finance.yahoo.com/v8/finance/chart/MNQ=F?interval=5m&range=60d"
python3 backtest/onr/prep_data.py yahoo data/MNQ_5m.json data/MNQ_5m_60d_raw.npz
python3 -I backtest/onr/clean_prints.py data/MNQ_5m_60d_raw.npz data/NSXUSD.npz data/MNQ_5m_60d.npz   # bad prints (Nov 22)
cd backtest/onr && python3 report.py ../../data && python3 overfit.py ../../data && python3 portfolio.py ../../data
python3 research.py ../../data legs && python3 research.py ../../data accounts && python3 research.py ../../data final
python3 research.py ../../data recent
python3 research3.py ../../data all
python3 research4.py ../../data results_r4 && python3 report4.py results_r4 results_r4
python3 research5.py ../../data ../../data results_r5 accounts && python3 report5.py results_r5
python3 fetch_dukascopy.py ../../data/duk_idx USA500IDXUSD 2026-11-09 2026-11-16   # S&P CFD past HistData's end
python3 prep_spx_ext.py ../../data ../../data/duk_idx ../../data_live/SPXUSD.npz   # + NSXUSD.npz, MNQ_5m_60d.npz
python3 mnq_real50k.py ../../data_live && python3 export_charts.py ../../data_live results_charts
python3 research6.py ../../data results_r6
python3 report50k.py ../../data results_50k_5y 2021-11-15 && python3 make_kpis.py results_50k_5y results_50k_5y/kpis.csv "Nov 15 2021 - Nov 13 2026" "2022-2025"
# the same at the $88.20 eval price (the dashboard's figures); the trades are identical
export ONR_EVAL_FEE_50K=88.20
python3 research4.py ../../data results_r4_fee8820 && python3 report4.py results_r4_fee8820 results_r4_fee8820
python3 research5.py ../../data ../../data results_r5_fee8820 accounts && python3 report5.py results_r5_fee8820
python3 research6.py ../../data results_r6_fee8820
python3 report50k.py ../../data results_50k_fee8820 && python3 make_kpis.py results_50k_fee8820 results_50k_fee8820/kpis.csv "Nov 14 2022 - Nov 13 2026" "2023-2025" results_50k_fee8820
python3 report50k.py ../../data results_50k_5y_fee8820 2021-11-15 && python3 make_kpis.py results_50k_5y_fee8820 results_50k_5y_fee8820/kpis.csv "Nov 15 2021 - Nov 13 2026" "2022-2025"
python3 export_charts.py ../../data_live results_charts_fee8820
python3 options50k.py ../../data results_options_fee8820   # the indicator's eval options and the 50% add-on (final review)
ONR_EVAL_CONS=0.5 python3 report50k.py ../../data results_50k_5y_addon_fee8820 2021-11-15   # every eval with the 50% add-on
python3 addon50k.py ../../data_live results_addon_fee8820   # add-on vs current rules, side by side (dashboard page)
unset ONR_EVAL_FEE_50K && python3 options50k.py ../../data results_options
```

Limits: the CFD is a proxy for MNQ before Sep 2026 (validated on the overlap only); TradingView's own fills on 1–5
minute bars can differ slightly from the 1-minute replica; Lucid's rules can change; nothing here is live-tested.

## A second prop strategy beside ONR (Dec 2 2026)

**Not run on your MNQ file** (note added Dec 2 2026): `second_prop.py` and `williams_prop.py` (below) ran on the
full-size NQ 1-minute file, and their separate checks on the rebuild's `NQFUT_V.npz`. Not rerun.

second_prop.py takes round 7's two survivors that are not ONR's own legs, unchanged: F3 (noise area) and F9 (long
every Monday 09:30-16:00), alone and together. Only the prop knobs were picked, on 2019-22 starts: 1-6 MNQ and a daily
stop at 50% of the max loss or none. 2023-26 is not untouched for F3 and F9 (round 7 kept them because they passed it).

| Account | Pick (2019-22) | 2023-25 starts: pass | funded paid | net per eval bought |
|---|---|---|---|---|
| Lucid 25K | F9, 2 MNQ, stop | 48.9% | 91.0% | +$1,225 |
| Lucid 25K add-on | F3+F9, 3 MNQ | 25.4% | 21.5% | +$43 |
| Lucid 50K | F9, 3 MNQ, stop | 64.7% | 70.8% | +$2,315 |
| Lucid 50K add-on | F9, 4 MNQ, stop | 52.1% | 84.1% | +$2,348 |
| Topstep 50K | F3+F9, 6 MNQ | 28.2% | 18.4% | +$279 |
| Topstep 150K | F9, 6 MNQ, stop | 69.0% | 56.8% | +$3,527 |

F9's prop result comes from 2023 and 2025 starts; evals started in 2024 lost their fee almost everywhere (Lucid 25K
passed none). Per MNQ, 2023-Nov 2026: F9 $14,641 (t 2.80), F3 about $20,700; on 2019-22 F9 made only $5,172 (t 1.36).
Neither reaches ONR's book (about $37k a contract a leg over 2023-26 in round 7). Separate check (round 7's own engine on
NQFUT_V): 99.7% of sessions within $5, same side on every shared session. Daily correlation with the book: F3 0.25,
F9 0.20 (0.24 in 2023-26); on 43% of the Mondays both trade, the book's RTH side is short while F9 is long.

### Larry Williams ideas against the Monday trade (Dec 2 2026)

williams_prop.py: his volatility breakout was already tested (round 7's F8, the W+Z indicator) and his seasonal days
were round 7's F9 events, so the new list was Oops (16 variants), Williams %R (24) and the Monday trade filtered by
Friday (3), fixed and committed before any run, picked on 2019-22, run once on 2023-Nov 2026 at 1 MNQ:

| Pick (2019-22 t) | 2023-26 | t | Years + |
|---|---|---|---|
| Oops, long only, buy stop at yesterday's low until 15:30 (0.46) | +$4,008 | 1.28 | 4 of 4 |
| %R(2) <= -80 long, >= -20 short, open to close (2.02) | -$9,646 | -1.09 | 1 of 4 |
| Monday only after Friday's %R(2) <= -50 (1.77) | +$6,818 | 1.61 | 4 of 4 |
| Every Monday, for comparison | +$14,641 | 2.80 | |

On the same prop runs (knobs picked on 2019-22) none beats every Monday on any account: best net per eval bought on
2023-25 starts is +$347 (Monday after a weak Friday, Lucid 50K) against +$2,315 for every Monday. Separate check on
round 7's 5-minute engine: 98.7-100% of sessions within $10. Correlation with the book: 0.11, -0.08, 0.08.

## The funded pause, on and off (Dec 2 2026; `pause_off_orig.py`, `pause_off_blind.py` -> `results_pause_off/`)

**Run on the rebuild, not your MNQ file** (note added Dec 2 2026). On your files the same comparison for the original
settings (the 258 starts in 2023, 0.75 tick a fill, no edge cut, every entry on time; 3-year median before tax of the
242 with 3 years, 80% range; broke of all 258) is $316,726 ($265,738 - $356,553, 0.4% broke) with the pause and
$305,085 ($185,961 - $348,987, 3.5% broke) without it, and 64% of starts make more with it. No start ends 3 years
below $0. These are the 2023 starts of step "1 + fills 0.75 tick" in `results_mnq_dec2/results_forecast_k05/` and
`results_forecast_k05_nopause/`. The blind settings were not rerun.

Same setup as the uncut table: 0.05, the plan, 242 starts in 2023, 0.75 tick a fill + $1, no edge cut, no late nights.
The pause-on runs reproduce forecast2's "1 + fills 0.75 tick" ($349,082) and blind3's "blind, 0.75 tick" ($150,871).
3-year median before tax (80% range), after 30% tax a year, broke = had to refill from your pocket at least once:

| | pause on | pause off |
|---|---|---|
| blind settings | $150,871 ($56,023-$243,842), $105,610 after tax, 1.9% broke | $304,418 ($141,209-$481,501), $213,093 after tax, 9.7% broke |
| original settings | $349,082 ($295,609-$387,650), $244,357 after tax, 0.4% broke | $338,422 ($187,604-$473,878), $236,896 after tax, 2.7% broke |

On the blind trades the pause halves the median (89% of starts make more without it). On the original settings it is
about even on the median (61% of starts make more with it) and narrows the range. No start ends 3 years below $0 in
any of the four. The 60-session window is not clean: it first came out of the Nov 30 slow-start test, whose run-outs
were in the early-2024 dry spell, and on Dec 1 it was kept over the pre-fixed pick rule's choice after that choice
failed on the 2023 starts.


## The plan without the pause, at month 18 (Dec 2 2026; `month18.py` -> `results_m18/`)

**Run on the rebuild, not your MNQ file** (note added Dec 2 2026). The original-settings reading is redone on your
file in *Your original MNQ file (Dec 2 2026)* above: a typical 2023 start has $38,254 after tax at month 18 there, and
55% reach $35,000 (here $46,456 and 67%). The blind settings were not rerun.

The pause is out of the plan (Mirali, Dec 2). It was never in the indicator: the v2.7.4 header's plan figures come
from `friend_ladder8.py`, which has no pause. `friend_ladder8.py` now also records month 18 (`made_18`, `pre_tax_18`,
`own_18` ...); the reruns match `results_pause_off/` start by start at months 12 and 36 (258 of 258, both settings).

Same setup as the pause-off runs: 258 starts in 2023, 0.75 tick + $1, no edge cut, pause off. Month 18 is about June
2028 for a start now. Before tax = 90% of payouts minus every eval and fee, minus what the pocket paid; after tax = 30%
off that when it is above $0. Nothing taken out.

| Month 18 | before tax: median (80% range), reach $35k / $45k | after tax: median (80% range), reach $35k / $45k |
|---|---|---|
| blind settings | $23,257 ($554-$78,201), 36% / 27% | $16,280 ($388-$54,740), 22% / 13% |
| original settings | $66,366 ($2,161-$106,294), 77% / 70% | $46,456 ($1,513-$74,406), 67% / 54% |

Short at month 18: the Jan-Jun 2023 starts (blind: median after tax $1,318 and $3,244 by quarter, 0-6% reach $35k;
original: $31,700 and $29,705). Jul-Dec starts: blind $27,417 / $33,604, original $58,546 / $66,254. By month 24
after tax: blind median $46,966 (69% reach $35k), original $113,257 (91%). The ladder's own set-aside (30% of every
payout before eval costs) is stricter: blind $13,242 at month 18, 16% reach $35k.

## Month 18 rechecked from a cash ledger (Dec 3 2026; `ledger_check.py`, `ledger_sum.py` -> `results_ledger/`)

The blind, no-pause run again, with the ladder writing every payout, eval bought (business or pocket) and monthly fee
by date; `ledger_sum.py` rebuilds the cash by calendar day from that ledger alone. At 547 days it matches month 18
for all 258 starts (largest gap $0.50). Counted: 90% of payouts requested, minus every eval and fee including the
pocket's, 30% tax on the profit; profit left in funded accounts is not cash and is shown apart.

June 30 2028 for a start on Dec 8 2026 is day 570 (18.7 months): before tax $27,255 median ($1,079-$93,591), after
tax $19,079, 23.6% of starts reach $35k and 17.1% reach $45k (month 18: 22.1% / 13.2%). Funded accounts then hold
a median $5,567 not yet paid out; counting all of it as paid: $24,333, 31.0% / 24.8%. Cumulative after-tax median by
month: 12 $530, 15 $2,107, 18 $16,280, 21 $30,316, 24 $46,965. Starts Jan-May 2023: 0% reach $35k by day 570;
Jun-Dec 2023: 15-57%. The yearly figures (`pre_tax_12` etc.) leave out the pocket: year 1 with the pocket taken off is
$651 median (242 starts), not $1,626.
