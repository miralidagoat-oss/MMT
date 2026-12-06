# Round 11 pre-registration: the volatility envelope (written Dec 6 2026, before any result below)

## Why

The user proposed a framework (Dec 5 2026): "options implied volatility as a forward looking measure of market
uncertainty, a time dependent variance profile to distribute that uncertainty across the session and net drift to
represent the estimated directional component of price change. The framework produces a time conditioned expected
movement envelope and a standardised measure of how far observed price has moved relative to that envelope. Its
purpose is to contextualise price displacement, not to generate a guaranteed target or deterministic forecast." Then:
"go ahead and test it". This round tests each part, and whether it improves the indicator.

## Data

- **NQ:** the user's original MNQ file (`NQFUT_V.npz`, with `NQFUT.npz` and the S&P 500 futures input `SPXUSD.npz`),
  5-minute bars, sessions Dec 2 2019 – Nov 20 2026 (1,803 sessions). Same files as round 10.
- **Implied volatility:** Cboe's VXN (Nasdaq-100 30-day implied volatility), daily closes Sep 14 2009 – Dec 4 2026,
  downloaded Dec 5 2026 from `https://cdn.cboe.com/api/global/us_indices/daily_prices/VXN_History.csv`. Not committed.
  A session opens at 18:00 the evening before its date, so it uses the last VXN close dated before its date (VXN closes
  at 16:15). Nothing later is used.
- **Halves:** A (tuning) is every session before Dec 1 2022; B (hold-out) is Dec 1 2022 – Nov 20 2026. Every constant
  below (scales, the profile, thresholds) is fitted on half A alone.
- **Already seen:** before this file, on Dec 5, I computed on all sessions: the time-of-day variance profile; VXN's fit
  to the next 21 sessions' realized volatility (R² 45%, against 34% for the last 21 sessions'); realized volatility at
  about 0.8 x VXN. That touches H1 and H2, so their hold-out is not blind. Nothing in H3-H5 was computed. Earlier
  rounds tested volatility filters built on the ADR (`vol_filters.py`), never on VXN.

## The framework, as built

- **Daily scale:** σ_day = VXN / 100 / √252, in log-return units.
- **Variance profile:** each 5-minute slot's share of a session's close-to-close variance (the session's first bar
  measured from the previous session's last close), pooled over half A: Σ r²(slot) / Σ r²(all slots). W(t) is the
  cumulative share.
- **Envelope for a window a → b:** σ(a→b) = k · σ_day · √(W(b) − W(a)). k is fitted on half A for each window.
- **Displacement:** z = (ln(P_b / P_a) − μ) / σ(a→b), with drift μ = 0 unless H3 says otherwise.
- **Prices and windows:** the price at time t is the close of the last bar that starts before t (09:30 = the 09:25
  bar's close). Realized variance (RV) is the sum of the window's squared 5-minute log returns. A session missing an
  endpoint bar is skipped for that window. Windows ending at 16:00 use full sessions only (13 half-hours).
  - ON: 18:10 → 09:30 (the overnight trade)
  - OPEN: 09:30 → 10:00
  - DRIVE: 09:35 → 16:00 (the drive trade)
  - RTH: 09:30 → 16:00 (reported)

## Hypotheses

**H1, scale: VXN forecasts each window's variance better than the indicator's own scale.**
- Predictors, each times its own constant fitted on half A for each window:
  - IV: σ_day²;
  - ADR: (ADR / P)², where ADR is the indicator's 14-session average RTH range and P the last close before the session;
  - RV21: the mean close-to-close RV of the last 21 sessions.
- Loss: QLIKE, L = x / h + ln h, where h is the forecast and x the window's RV (a check uses the squared window
  return). The constant that minimizes it on half A is the mean of x / (predictor).
- Test: Diebold-Mariano on half B: the mean of L(ADR) − L(IV), with a Newey-West standard error (10 lags) and a
  two-sided normal p.
- **Passes** if IV's loss is lower than ADR's in half B with p < 0.05 in all three of ON, OPEN and DRIVE (RV as x).
- Reported: IV against RV21; the squared-return check; RTH; half A.

**H2, profile: the time-of-day profile puts the envelope in the right place through the session.**
- Anchor 09:30. Checkpoints 10:00, 10:30, ..., 15:30 (12).
- z at each checkpoint with the profile, and with a flat profile (variance in proportion to clock time inside
  09:30-16:00). Both use the RTH window's constant, so they agree at 16:00.
- Calibration error: the mean over checkpoints of |ln RMS(z)| in half B. A calibrated envelope has RMS(z) = 1 at every
  checkpoint.
- **Passes** if the profile's error is below the flat profile's.
- Reported: the share of sessions inside ±1 and ±2 at each checkpoint; overnight checkpoints; the profile refitted on
  half B against half A's.

**H3, drift: an estimate of direction improves the forecast.** Windows ON and DRIVE. Candidates:
1. A constant: half A's mean log return for the window.
2. Trailing: the mean close-to-close log return of the last 20 sessions, times the window's share W(b) − W(a).
3. The indicator's own call: the overnight side (ON) or the drive side (DRIVE), times c · σ(a→b), with c fitted on
   half A by least squares.
- Loss: (r − μ)² / σ² against r² / σ² (μ = 0), with Diebold-Mariano as in H1.
- **Passes** (each candidate and window) if its loss is lower in half A and in half B, with p < 0.05 in half B.
- Note: the indicator's calls were designed on other data before this round, so half A is not a clean tuning half for
  candidate 3.

**H4, context: the displacement predicts the rest of the session.** All use μ = 0 and the IV envelope.
1. z over ON predicts y, the standardized move 09:30 → 16:00.
2. z over 09:30 → 10:00 predicts y over 10:00 → 16:00.
3. z over 09:30 → 12:00 predicts y over 12:00 → 16:00.
- Test: y = a + b · z by least squares, with White standard errors. b > 0 means continuation, b < 0 reversal.
- **Passes** (each) if p < 0.01 in half A and, with the same sign, p < 0.05 in half B.
- Reported:
  - y's mean by z bucket (below −2, −2 to −1, −1 to 1, 1 to 2, above 2);
  - |z| against the rest of the session's RV over its envelope (volatility clustering).
- A trading rule built on a passing H4 would be a new round, pre-registered on its own.

**H5, trading: the framework improves the indicator's trades.** Two candidates:
- **(a) Drive trigger by envelope:** z5 = ln(E / rOpen) / σ(09:30 → 09:35), where E is the 09:35 price (the first RTH
  bar's close) and rOpen the 09:30 open. The drive is traded if |z5| ≥ k_z, on the side of z5. k_z is set on half A
  so that as many half A sessions trade as with the indicator's rule (|E − rOpen| ≥ 0.05 ADR). Nothing else changes.
- **(b) VXN as the scale everywhere:** every rule's ADR is replaced by ADR_IV = k_lvl · σ_day · P. That covers the
  drive trigger, evaluation brackets and sizes, and funded stops, targets and sizes. k_lvl is the median of
  ADR / (σ_day · P) over half A, so the typical level stays the same and only the day-to-day pattern changes.
- Settings: drive 0.05, $1.00 a round turn, no slippage (1 tick reported).
- Measures, in half A and half B:
  1. The evaluation trade: each session's trade at a fresh Lucid 25K evaluation's bracket (the overnight trade, else
     the drive), net $.
  2. A Lucid 25K evaluation (40% rule) started on every session and traded to its pass or fail. Measured: passes per
     100 sessions of one evaluation slot. An evaluation still open at the end of the data counts its sessions, not a
     pass. The pass rate and sessions per evaluation are reported.
  3. The same for a Lucid 50K evaluation (40% rule).
  4. A fresh funded account's day on every session, net $: Lucid Flex 25K and 50K, with the plan's funded settings
     (overnight, pyramid, IB with the drive).

## Decision

- **H1-H4:** pass or fail as stated. They answer whether the framework describes the market. On their own they do not
  change the indicator.
- **H5:** a candidate passes only if measures 1, 2, 3 and 4 (both sizes) all rise in half A and in half B. Then:
  1. **Shuffle control:** 20 runs with VXN's daily values shuffled in blocks of 21 sessions (constants refitted the
     same way). The real VXN must beat at least 19 of them on measures 1 and 2 in half B.
  2. **The plan:** the plan with the indicator's defaults (round 10's "Lucid 50K 40% + ORB on Auto", 205 starts,
     36 months, 30% tax). The typical 3 years after tax must rise in all 205 starts and in the 52 held-out starts, and
     the broke share must not rise. The user's current plan (a Lucid 25K every 7 sessions, then his order) is run and
     reported too.
- The indicator changes only if a candidate passes all of that. If none does, the answer is no: keep the ADR. Every
  result is reported either way.

## Checks before any result

- Window returns and RV are computed a second way (pandas on the raw bars, found by their timestamps). Both ways agree
  on every session and window.
- The profile is computed a second way and agrees.
- No look-ahead: each session's VXN date is before the session's date, and ADR_IV uses only the last close before the
  session.
- With the candidates off, the patched runs reproduce the unpatched engine exactly (every account's result).
- Evaluations and funded accounts are re-derived with Lucid's rules written out separately, and agree on every
  account.
- Every evaluation trade a candidate changes is rebuilt bar by bar from the raw bars by a separate loop, and agrees.
- The Diebold-Mariano and White statistics are computed two ways (vectorized and a plain loop), and agree.
