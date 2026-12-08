# Round 17 pre-registration: new sleeve components (written Dec 8 2026, before any result below)

## Why

After round 16 the user asked to "continue hunting": more sleeves, chosen separately for the evaluations and the
funded accounts, judged in the prop pools. Round 16 searched every set of the components already in hand (the book's,
round 7's F1 and F3, the Monday trade, the user's sigma break); only one funded set passed, at Topstep 150K, and it did
not carry through the plan. This round adds components that have not been tested on this data, each with ONE setting
fixed here (no parameter search), and searches only the sets that contain at least one of them, so round 16's sets
are not searched again.

Nothing here is blind. Every session has been looked at in rounds 1-16, and this is the second search of sleeve sets on
the same years: the placebo band does not correct for the number of rounds. A pass is a candidate for paper trading,
not for the indicator.

## Data, costs, halves

As round 16: `prep_fresh.py`'s rebuild until the user's MNQ and S&P files are in the container (then everything is
rerun unchanged and the decision taken there), 5-minute bars, drive 0.05, $1.00 a round turn, 0 and 1 tick per fill,
halves A = before Dec 1 2022, B = Dec 1 2022 - Nov 20 2026. ES (`SPXUSD.npz`, the S&P 500 futures in the rebuild) is
placed on the same 5-minute session grid as NQ.

## The new components (fills: decision on a closed bar, market entry at the next bar's open, time exit at the open of
## the 15:55 bar, stop at the level or the gapped open; 1 tick on every market and stop fill)

| Name | Rule | Funded leg (risk charged) | Evaluation trigger |
|---|---|---|---|
| SMT | NQ / ES divergence at the day's extreme (the user trades SMT divergence). On a bar closing 10:05 - 15:00: NQ's high makes a new RTH high (above every RTH bar before it) while ES's high does not, -> short; NQ's low makes a new RTH low while ES's does not -> long. The first signal of the day only. Stop 0.10 ADR beyond NQ's new extreme. | entry to stop | the first signal, entry at the next bar's open |
| PDL | the prior RTH session's high / low, followed: a bar closing 09:35 - 15:00 above the prior high -> long, below the prior low -> short. One trade per side, two a day, never two at once (as B1). Stop 0.25 ADR. Not traded on the sessions dated 3 and 2 days before a March / June / September / December expiration Friday (NQ's roll can fall on either, and the prior day's levels are then the old contract's). | 0.25 ADR | the first break, entry at the next bar's open |
| MID | the midday range: high and low of the bars 11:30 - 13:25. A bar closing 13:35 - 15:00 above the range -> long, below -> short; the first only. Stop at the range's midpoint. | entry to midpoint | the first break |
| x2 (evaluations only) | two brackets a day: after the overnight trade (if it traded and the account has neither passed nor fallen under $50 x m of room), also take the day's first RTH trigger of the set, with a bracket sized on the account as it stands after the overnight trade. Only in sets that hold `on` and at least one RTH trigger. | - | - |

The evaluation's bracket for every trigger is the book's (`account.eval_bracket`, held to 16:00), ties broken in the
order on, od, F9s, B1, F3, SMT, PDL, MID. In a funded account the legs are taken in entry order under the day budget
and the opposite-side rule (`r7_accounts.Funded7`, unchanged); no leg trades on half days (except `on`, as built).

## The search (stages E, F, P exactly as PREREG_R16.md, on these sets)

- **Evaluation sets:** subsets of {on, od, F9s, B1, F3, SMT, PDL, MID, x2} holding at least one of SMT, PDL, MID, x2,
  with x2 only where `on` and an RTH trigger are present. The book's {on, od} is the reference.
- **Funded sets:** subsets of {on, pyr, ib, F1, F3, F9s, B1, SMT, PDL, MID} holding at least one of SMT, PDL, MID
  (896). The book's {on, pyr, ib} is the reference.
- Account types: Lucid 25K and 50K (40% rule, 4 payouts, $50.30 / $88.20), Topstep 50K and 150K (No Activation Fee).
- Stage E pick: most passes per 100 sessions at 0 tick in half A among sets with a pass rate at least the book's.
  Stage F pick: highest net per funded account at 0 tick in half A among sets with a share blown no higher than the
  book's plus 2 points. Stage P: book / evaluation pick / funded pick / both; 8 placebos set the band; **adopt** only if
  in both halves the net a year is above the book's by more than the band at 0 tick and above it at 1 tick, and the
  worst 12 months are not below the book's by more than the band.
- Also reported, not judged: each new component alone as a per-contract strategy (trades, win rate, $ a trade, by
  half), and its correlation with the book's daily $.
- If a variant is adopted, the user's plan (friend_ladder8, "his order" with and without Tradeify) is rerun with it,
  descriptively, as round 16 did.

## Checks (asserted before any result is written)

1. With the book's sets the round 17 accounts give round 16's (and so the published classes') events exactly in every
   account type; with x2 off, every evaluation is round 16's.
2. SMT, PDL and MID per contract are rebuilt by a separately written loop over the engine's own session bars (NQ from
   `NQFUT.npz`, ES from `SPXUSD.npz`, prior-day levels from `engine.rth_sessions`) and agree on every session to $0.01.
3. Every stage E outcome is recomputed from its daily $ by the separately written firm rules (round 16's).
4. Every stage P net a year is recomputed from the pool's events by round 16's separate cash code, within $1.
