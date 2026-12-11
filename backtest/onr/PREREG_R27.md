# Round 27, pre-registered: LucidPro in your plan (Dec 11 2026)

Round 26's rule 3, written and committed before any result of this round. Round 26 confirmed one pick: at Lucid 25K, a
LucidPro evaluation traded with the book's own logic and the bracket's target cap at the whole profit target ("P0"):
45.5% / 41.1% passed against 43.6% / 40.1% for your LucidFlex evaluation, at 1.8x / 1.7x the passes per slot session
(half B / NQ 2017-19). At 50K it failed confirmation (half B pass rate 0.7 points under).

## What changes in the plan (`startbig.py`'s ladder, 205 starts, 36 months, 0.75 tick, everything else as it is)

Amended before any result, after your message "we arent switching accounts, though. staying with flex until the first
payout, unless the other ones are a lot better than we can with flex":
- **Variant C (decides rule 3): your way.** LucidFlex as now until the first payout; from that session on, every Lucid
  25K evaluation bought (pocket, business, or the 25K rule) is a LucidPro 25K: P0 evaluations (`account.EvalAccount`
  with cons 1.0 and no consistency check at the pass), LucidPro funded accounts, Pro's price. Flex accounts already
  open stay Flex. Lucid 50K / 150K stay LucidFlex.
- **Variant A: Pro at 25K from the first purchase.** Replaces C only if it is a lot better than C: more than C in at
  least 60% of the starts and a median start-by-start difference of +$10,000 or more over 3 years, broke no more than
  0.5 points above as now.
- **Information only:** Variant B (Pro at 25K, 50K and 150K from the start) and Variant C-all (Flex until the first
  payout, then Pro at every Lucid size); A and C with Pro 15% dearer.
- **LucidPro funded payouts** (Lucid help center, LucidPro payouts / consistency articles): a payout cycle needs profit
  since the last payout of at least $250 / $500 / $1,000 (25K / 50K / 150K) with the largest day of the cycle at most
  40% of it; payouts come only from the balance above the initial max loss + $100 ($1,100 / $2,100 / $4,600 of profit),
  at least $500, at most $1,000 / $2,000 / $3,000 the first time and $1,500 / $2,500 / $3,500 after; the plan requests
  the most allowed, splits 90/10 as now and closes the account after its 4th payout as it does with Flex. The book,
  its sizing, the max loss (trailing end of day, fixed at +$100) and the day budget are as in Flex. The optional daily
  loss limit is taken (the cheaper price); the book's $600 x m day budget keeps inside it, so it is not modelled.
- **Prices:** Lucid's own pricing page refused automated reading. Main case: your Flex price times the Pro / Flex list
  ratio of the one source with every size (Phidias, read Oct 27 2026, daily loss limit on): 25K $50.30 x 108/65 =
  $83.58; 50K $88.20 x 172/115 = $131.92; 150K $226.10 x 365/323 = $255.50. Also reported with Pro 15% dearer.

## Rule 3 (fixed in round 26)

Variant C against the plan as now: more in at least half of the 205 starts, a median start-by-start difference of $0
or more over 3 years, broke no more than 0.5 points above. Then Variant A's bar above. Only then does anything change
(the indicator would get a "LucidPro: no consistency" evaluation option).

## Checks

The plan as now reproduces `startbig.py`'s ladder in every column; the Pro funded payouts are re-derived from each
account's daily $ by a separately written ledger on sample runs; P0 is `account.EvalAccount` itself.
