# Round 65: the strategy at every other futures prop firm (written Dec 23 2026, before any result)

The user: "look at how the strategy does on all other prop firms check for the best ones and come back with all the results". So far only Lucid, Topstep
and Tradeify have been tested. This round puts the same trades through the published rules of every firm whose rules could be read.

## What stays the same
- The trades: the ONR Book as it is. Evaluation: one trade a day (overnight 18:10-09:30 ET, else the 09:35 drive; no overnight trade into Thursdays and first
  Fridays). Funded: overnight, drive with its second contract, first-hour breakout. Same fills, costs ($1 a contract round turn and the slippage of `r42_funded.SLIP`),
  today's contract size (Nasdaq 28,200).
- Size: M = the account's maximum loss in $1,000. Evaluation stop 600 M a trade or what is left less 5 M; funded budget 600 M a day or what is left less 10 M, one contract a leg
  per 350 M of average range (at least one). With a daily loss limit, stop and budget stay inside it (10 M inside a hard one). An account is given up as before.
- Data: sessions Dec 2 2019 - Nov 20 2026. Histories are blocks of 20 real sessions in a row; **design** = drawn from Dec 2019 - Nov 2022, **confirmation** = from Dec 2022 - Nov 2026.

## The firms' rules
- From the web on Dec 22-23 2026 (firms' own pages where they can be read, else comparison sites; sources in the README). Price = the lowest public price found now, codes included.
- Every plan and size whose rules are complete is entered in `r65_firms.py`; what is not known is not guessed: the plan is left out and named.
- Where sources disagree or a rule is unclear, the reading that is worse for the trader is the main one; the other one is run as a sensitivity.
- An account ends at the stated number of payouts (nothing is counted for a live account after it). Lucid Flex: four payouts, as in the plan, and five for comparison.
- Rules new to the simulator: trailing maximum loss on open profit (the bar's best price first, then its worst: the careful order), activation fees, minimum days (missing days are
  filled with token trades), consistency in funded accounts, buffers that must stay, caps by payout number, waiting times, qualifying days of any number and size, hard daily limits,
  access that runs out, two-stage accounts, and forced exits before CPI, jobs report and FOMC (out at the 08:25 or 13:55 ET close that day; no new entry after it).

## What the trader may choose (the same small menu everywhere, picked on the design histories only)
- Evaluations without a consistency rule: one trade may make the whole target, or half of it.
- Payouts: as soon as allowed; or only as much as leaves half of the maximum loss above the floor; or all of the maximum loss.

## One account (step 1)
6,000 histories a part. For every type: pass rate, sessions to pass, chance that a bought evaluation ever pays, money to you per funded account, and
- **per $1**: net money made by a bought evaluation / its fees (what counts while your own $1,000 pays);
- **per slot day**: net money / sessions the slot is used (what counts once money is there and places are short).
The ranking is by the confirmation part with the menu picked on the design part; both parts are shown. Then the same with a quarter and half of the edge gone.

## In your $1,000 plan (step 2)
The plan as it is (Lucid 25K every 7 trading days, payouts first, $1,000 at most, Topstep second, Topstep's call-up), 36 months, 2,000 histories a part, after 30% tax, own money subtracted, the full edge
and a quarter of it gone.
- **A, a third firm:** joins from month 14 on when the business has $15,000 (round 64's rule), with its own ladder (its best starting size per $1, then about 50K, then about 150K), at most
  its own number of funded accounts and never more than 5. Candidates: the 8 plans with the highest design value per slot day at their largest size up to 150K.
- **B, another firm first:** your own money buys the other firm's starting account instead of Lucid's, Topstep second, Lucid third by A's rule; compared with Lucid first and that firm third.
  Candidates: the 8 starting accounts with the highest design value per $1.
- Better = round 63's rule (the average not lower, the share that ends with a loss at most 0.5 points higher, and an average 3% higher or a loss share 2 points lower), at both edges, on the
  design histories; those that qualify are opened on the confirmation histories and must be better there at both edges too.

## Checks
- With neutral settings the new account code must give the old code's result on every history for Lucid 25K/50K/150K, Topstep 25K/50K/150K and Tradeify 25K/50K/150K.
- A second version in plain Python, written from this text, must agree on every history of a sample for every account type.
- Sensitivities: list prices, the generous reading of unclear rules, the bar's worst price first for trailing on open profit.

Nothing here enters the forward test, the indicator or the trading instructions; the user decides.

## Addendum (written Dec 23 2026, after the one-account table and before any plan test that is judged)

Seen before this text: the one-account table (first 282 types, then all 424), a trial of the plan code with 400 histories and a speed test with four plans on 1,000 design histories.

**More firms.** After the first table 17 firms were added from their own pages (Blueberry, Funded Family One, FundedHero, FunderPro, Futureify, FuturesElite, Lvlup, OneUp, Papaya, Phoenix, PropEd, Rev One,
Savius, Shark, TX3, UProfit, Winbance), and rules were corrected where a firm's own page said something else: Aqua and Goat keep 3% of every payout, The Trading Pit's 30 days and its news rule, Alpha's news rule and
its monthly price once funded, BluSky's stricter pass rule and no fee in its second stage, Legends' live account after two payouts, Top One's own prices. New rules in the simulator: only new profit can be paid, a cap on
the first 30 days, the best day against the amount asked for, a share that grows with each payout, no payout after giving back too much, a balance that must stay. The table was run again.

**What the plan tests use.** One starting account per plan: its best size per $1 on the design half (sizes up to 150K). Ladders go up only, by the plan's own rule (five accounts open and the cash that must stay).
"Other firms" = not Lucid, not Topstep. Accounts open at once: 5, and the firm's own number of funded accounts + 5 after the reserve step, as in the plan. The funded Lucid 25K of today is there from the first day.

**A and B:** many plans are versions of one another, so to the 8 plans of each list the best plan of further firms is added until 8 different firms are in it (same ranking, design half only).

**B2, another firm first, every size:** every size up to 150K of every plan as the first purchase (Topstep second, Lucid third) on the design histories with the full edge; the size with the highest average is the plan's.
Those that beat "Lucid first, this firm third" by the better rule at both edges on the design histories are opened on the confirmation histories and must be better there at both edges too.

**How many payouts an account gives** decides much and is not stated by many firms. So a plan of a firm that states no limit counts as better only if it is also better (same rule, same four settings) when each of its
accounts ends after five payouts. Shown as well: a call-up like Topstep's (at $40,000 paid in all every account there closes, new ones after 14 days).

**For information, not judged:** every plan as the third firm, and every firm alone (your $1,000, nothing funded at the start, 36 months); the 205 real starts for the plans that pass.

**The firm itself** is not in any of these numbers: whether it accepts people in the United States, allows a bot, and pays is looked up for the plans that pass and stands next to them.

**A2 (written after A's result on the design histories; A's confirmation histories were not opened, because no plan qualified).** In A every candidate raised the average and every candidate also raised the share
that ends with a loss (by 1.3 to 13.7 points), so none was better by the rule. One reason is visible in the plan's own rules: a 50K account is bought only when $3,000 stays in the business, a 100K or 150K only
when $5,400 stays, but a third firm's *first* accounts were bought without any reserve, and most candidates start with a 150K account for $250-690. A2 = A with the plan's own reserves by account size from the third
firm's first purchase on (25K none, 50K $3,000, larger $5,400). Same candidates, same rule, same two steps (design, then confirmation), same five-payout condition.

**A3 (written after A2's result on the design histories; the confirmation histories are still closed for A, A2 and A3).** A2: with reserves the loss share is only 0.2 to 1.2 points higher with the full edge, but 1.1
to 2.7 points higher with a quarter of it gone: again nothing is better by the rule. A3 is the last variation and the simplest rule: the third firm is paid only from money above the $15,000 that it needs to
join (an account there is bought only when $15,000 stays in the business). Same candidates, same rule, same steps, same five-payout condition. Whatever comes out, A3 is the end of it.

**B and B2 (not run yet)** use A3's rule for whichever firm is third, in both setups that are compared: Lucid as the third firm behind another first firm, and that firm as the third behind Lucid.

**Correction after B2's first run (Dec 23 2026).** In B2's first run one plan was better at both edges on both halves: BluSky Launch 50K as the first purchase (average +10%, loss share 5 to 6 points lower).
Before believing it I read the firm's own help pages, and the comparison site's table that stood in the code was out of date. The half price is only for a new customer's first account (after it $59 a month); accounts
bought since Dec 18 2026 may be paid $1,200 in the first 7 days, one step more each week up to $5,000 (not $2,500 from the start); the review comes at $10,000 of total *profit* (not of payouts), and with it every
funded account there closes and what is unpaid goes into a "Bonus Vault". In the trader's favour: one day may make 55% of the evaluation's profit (not 50%) and a payout needs $250 of new profit (not $500). All
plans of that firm now follow its own pages; what is unpaid at the review counts as lost (the careful reading). No other firm's rules, no test and no threshold was changed. The one-account table, B2 and the information
runs are run again; A, A2, A3 and B have no BluSky plan among their candidates and stay as they are, provided their candidate lists come out the same from the new table. List prices were added as sensitivities for
Lvlup, FTMO, Aqua, Goat and Funded Family One.

**Second correction (written Dec 23 2026, before the final runs).** BluSky showed that a comparison site can be out of date. So before believing any other number I read every firm's own current rules and price pages
(where they can be read) against the code. Differences turned up at 21 of the 42 other firms. All of them are corrected; no test, no threshold and no way of choosing candidates was changed, and every run is repeated
from the start with candidate lists drawn again by the same rule. Seen before this text: every result up to here, including the confirmation half of the one-account table, of A3 for one plan (TX3 Core 50K) and of B2's
first run for one plan (BluSky Launch 50K, with its old rules).
- **Codes that cover only the first month** (the list price is charged from the second month on): FTMO (and only its 50K accounts), Lvlup's monthly account, Elite Trader Funding, UProfit, Papaya, Top One's Elite Daily,
  Legends' Apprentice, Funded Family One's monthly plans.
- **Prices:** FundedNext (the price from the third purchase on; the first two are cheaper), Legends (offers of Dec 21-22), TradersLaunch (30% off).
- **Rules:** Goat (at least half of a payout must be new profit); Aqua (its daily limit ends the account; the floor stands at +$100 only after the first payout); The Trading Pit (positions may be held through news); Phidias
  (the evaluation's floor never stops, the funded one stops at +$100; Premium: one day, and a share that grows from 75% to 100%); E8 (only new profit is paid; Signature: a daily limit only when funded, no winning days
  before the first payout); DayTraders (the profit a payout needs and the buffers); Legends (new profit between payouts, three payouts and then live, no Apprentice trades around the news when funded); Funded Futures
  Network (a day counts in the evaluation only with a profit of $100-250, smaller funded contract limits, MAX: the best day never starts again); Elite Trader Funding (contract limits, the funded daily limit ends when the
  floor stops); FTMO (funded contract limits); MyFundedFutures Signature (a cap on a funded day's profit); TradersLaunch (60 days to pass); number of accounts and bots at Alpha, TradeDay and TradersLaunch.
- **Plans added because their rules are complete on the firms' own pages:** Alpha Daily and Static, Goat's GOAT Daily and Static, Earn2Trade Gauntlet Mini 50K, TradersLaunch Static and Rapid (these two with sizes and
  prices partly from a comparison site).
- **New in both versions of the simulator:** a discount on the first month only, days that count only with a profit, five steps of the share, a cap on a funded day's profit (the careful reading: the day counts at most the
  cap), a funded daily limit that ends when the floor stops, the best day of all against the profit since the last payout.

**Third correction (written Dec 23 2026, after all runs and before their repetition).** While I looked up how the best firms behave, I read their own help articles once more, sentence by sentence, and found rules
that were missing or wrong in the code at five of them. Seen before this text: every result up to here (the one-account table with both halves, A, A2, A3, B, B2, every firm alone, every plan as the third firm), and
of the confirmation histories only A3 for TX3 Core 50K. No test, no threshold and no way of choosing candidates is changed; the candidate lists are drawn again by the same rule, and everything is run again.
- **Shark, "lucky shot":** one trade that makes more than half of the profit needed to pass or to get paid can cost the payout or the account. In the evaluation a trade may now make at most half of the target; funded, each
  trade's profit is taken at the firm's line (LITE $750 / 1,250 / 1,750 / 2,250, FLASH $550 / 1,050 / 1,550 / 2,300, PACE $750 / 1,500 / 2,000 / 2,500, there also at most half of the profit since the last payout, here
  measured by the best day). A trade's profit is taken when a bar goes $1 a contract beyond the line; in the bar that hits the stop the stop comes first. Reading: without this rule.
- **Funded Family One:** RAW's floor goes up to the starting balance with the first payout request; the floor of Prime and Premier+ stops at the starting balance (not never) and Premier+'s goes there with the first
  payout; Prime needs $500 (50K) or $750 (100K) of profit since the last payout; Premier+ has a 40% best-day rule when funded; Velocity's 40% are of all profit.
- **IQ Capital** (its own help center; so far only a comparison site): the caps grow with the payouts (Core 50K $1,500 to $2,500, 100K $2,000 to $3,000; Rapid other steps), at least half of a Rapid payout must be new
  profit. The United States are not on its list of refused countries; so far a comparison site was the source.
- **TX3:** the funded daily limit is 2.5% of the account ($1,250 / 2,500 / 3,750; the evaluation's $1,000 / 1,500 / 2,000 stood there). Its other plan, Prestige, was missing and is added.
- **FTMO** forbids "any strategy that relies on or benefits from overnight market exposure", while its trading day runs from 18:00 to 16:10 ET. The main reading stays (the overnight trade opens and closes inside one
  trading day); new reading: the same account without the overnight trade, also for TX3 Core ("overnight holding: not allowed", explained there as closed before the market closes).
- **New in both versions of the simulator:** a cap on a funded trade's profit, and an account without the overnight trade.

**Fourth correction (written Dec 23 2026, before its runs).** Seen before this text: every result up to here, and the copy test below (with Boxcar's old prices).
- **Boxcar:** its prices were not on the pages I had read, so Lucid's stood in the code. The firm publishes a data file with all its prices and rules (revision of Dec 21 2026). It takes people in the United States. Every plan of it
  that has an evaluation is entered in its cheaper version with the daily limit: Flex 40% and 50%, Prime, and Payout in six versions (36 account types instead of 8). Without the daily limit the same plans cost more and give the
  same trades here, because the limit equals the book's own daily risk; they are not entered.
- **A test of the test.** An exact copy of Lucid Flex went through test B as if it were another firm. It must tie with Lucid. It did not: average 5% lower, loss share 3.6 points higher. The cause: every other firm's first accounts
  were traded with the payout choice that is best for one account per $1 (often: leave the whole maximum loss in the account), while Lucid and Topstep are paid as soon as their rules allow, which is better when $1,000 has to last.
  Paid as soon as allowed, the copy ties (average -1%, loss share -0.2 points). So in every plan test each plan now runs with both payout habits: **own** (its best choice for one account) and **soon** (as soon as the firm allows).
  It passes if one of the two habits passes everything. In the information tables the habit with the higher average on the design half is shown. "Lucid first, that firm third" is run with both habits of that firm, and a plan must beat
  both. This gives the other firms more chances than before, not fewer.
- **B2** judges every size and habit that is better with the full edge (before: only the size with the highest average).
- **A4, every plan as the third firm.** The copy also passes A3 as the third firm. So one reason that A3 found nothing is its list of candidates: the plans with the most money per place at their largest size, which start with
  expensive accounts. A4 = A3's rule for every plan with both habits: same reserve, same thresholds, both edges, same five-payout condition, design first, then confirmation. The information run (every plan as the third firm with the
  full edge, both halves) had been seen before this text, so a plan that passes A4 is a lead and weaker evidence than a pass of A3 would have been.
- No threshold and no other rule changes. Everything is run again, and the checks with it. New mode `copy` of `r65_run.py`: the copy of Lucid Flex, and Boxcar's Flex with four payouts (as in the plan at Lucid) and five.

Two notes on runs that are for information only: in `unclear` a reading whose menu lacks the main type's evaluation choice tries all evaluation choices with the main type's payout choices; `safer` (first purchases that end with a
loss at least 2 points less often than Lucid first) was added after B2's last run.

**Three more runs or changes for information only (written Dec 23 2026, before their runs).** Seen before this text: every result up to here, among them the `copy` run, in which Boxcar's Flex 25K as the first purchase
was better than Lucid's at both edges on both halves.
- `alone` (every firm alone) starts with every size, not only with the size that is best per $1, and with both payout habits. Two starts of every firm are shown, both picked on the design half: the **safest** (among those
  that end with a loss at most 0.5 points more often than Lucid's 25K the one with the highest average; if there is none, the one that ends with a loss least often) and the one with the **highest average**.
- `whatif`: what buying at Boxcar first depends on: its price, the payouts an account gives, an early call-up to a live account, and a refused payout (the first payout there is refused, everything there is closed, and
  from the next day on Lucid is the first firm again with what is left of the $1,000); and what Lucid's price is worth. Nothing is judged by it.
- An account whose price and activation fee together cost more than $1,000 (one type, Lvlup's one-time 150K) is no first purchase: it was never bought and therefore seemed never to lose. It is left out of B2, `alone` and `safer`.

**One more run for information only (written Dec 23 2026, after every plan test and `whatif` had been read; a trial of this run with 200 histories had been seen).** `later`: the advice "keep buying at Lucid for now and look at
Boxcar again later" is only good if waiting costs little. So: Lucid first as in the plan, and from session 46, 91 or 131 on (two, four, six months) Boxcar's Flex 25K as the first purchase, if it pays; the accounts that are open at
Lucid go on there. Compared with Boxcar from the first day and with Lucid all the way. The same case is written a second time in plain Python (`r65_check.py later`). Nothing is judged by it.
