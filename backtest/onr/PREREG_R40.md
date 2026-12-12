# Round 40, pre-registered: a broad and deep hunt under Lucid's rules only (Dec 12 2026)

Written and committed before any result. You set the only limits as Lucid's rules (help center, read Dec 12 2026):
approved CME products only (no Treasuries, VIX, crypto or micro FX); flat by 4:45 PM ET every day (here: out by 16:40);
news trading, bots and trade copiers allowed; no high-frequency trading, no microscalping (over half the profit from
trades held 5 seconds or less), no hedging across accounts; size limits by account. Any market, any timeframe, any style
inside those. Testing stays honest: rules fixed first, picked on one stretch of years and tested once on another.

## Markets and data (1-minute bars; any bar size is built from them)

| Market (Lucid contract) | Data | $ a point | Tick | Commission (round turn, Lucid's list) |
|---|---|---|---|---|
| Nasdaq-100 (MNQ) | HistData NSXUSD CFD | $2 | 0.25 | $1.00 |
| S&P 500 (MES) | HistData SPXUSD CFD | $5 | 0.25 | $1.00 |
| Gold (MGC) | HistData XAUUSD CFD | $10 a $1 | $0.10 | $1.60 |
| Crude oil (MCL) | HistData WTIUSD + Dukascopy CFD | $100 a $1 | $0.01 | $1.00 |

Second stage, same rules, if the data downloads cleanly: the currencies Lucid lists as full-size contracts (6E, 6J, 6B,
6A, 6C, 6S from HistData's EURUSD, USDJPY, GBPUSD, AUDUSD, USDCAD, USDCHF) and silver (SIL from XAGUSD).

Each market's day session: Nasdaq and S&P 09:30-16:00, gold 08:20-13:30, crude 09:00-14:30 (the pit hours); sessions
whose day session is under 80% complete (holidays, early closes) are skipped. ADR = the mean day-session range of the
14 previous sessions. Bar sizes 1, 5, 15, 30 and 60 minutes are built from the 1-minute bars; every decision uses closed
bars only, and every order is filled on the 1-minute bars after the decision.

## Fills and costs

Market orders at the next 1-minute bar's open + 1 tick; stop orders at the level or the gapped open + 1 tick; limit
orders only when a bar trades 1 tick through, no slippage; stops checked before targets inside a bar; time exits at the
1-minute open of the exit time - 1 tick; everything out by 16:40. Lucid's commissions above. One micro contract per
trade for dollars; t statistics on each session's result in ADR units, so every year counts the same.

## Broad: the families (fixed now; each run on every market)

1. **Opening range breakout** at each market's day open: range 1 / 5 / 15 / 30 / 60 minutes; stop orders at the range,
   until +60 minutes / +180 minutes / 60 minutes before the day close; stop at the range's other side / 0.10 / 0.25 ADR;
   target none / 1R / 2R / 4R; out at the day close.
2. **Intraday momentum** (Gao et al. 2018; Baltussen et al. 2021): the move from the prior day close / the day open to
   a decision time (5 per market, hourly through the day session) of at least 0 / 0.10 / 0.25 ADR, followed or faded,
   held 30 / 60 minutes or to the day close.
3. **Overnight**: the day session's move (or its close's place in the day's range) followed or faded from 18:05 to
   03:00 / the next day open / 16:40, with a move of at least 0 / 0.25 / 0.50 ADR.
4. **Opening gap** (day open against the prior day close) of at least 0.10 / 0.25 / 0.50 ADR, followed or faded, out
   after 30 / 60 / 120 minutes or at the day close, with no stop / a 0.25 ADR stop.
5. **Mean reversion** on 1 / 5 / 15-minute bars: the close at least 2 / 3 standard deviations from its 20 / 60-bar mean,
   faded; out at the mean or after half / all of the lookback; 0.25 ADR stop; up to 3 trades a day in the day session.
6. **Trend following** on 5 / 15 / 30 / 60-minute bars: 20 / 50-bar channel breakout or a 10/30-bar moving-average
   cross; out on the opposite signal or at the day close; with or without a 0.5 ADR stop.
7. **Prior-day levels**: breakout (stop orders at the prior day's high / low) or failed breakout (a close back inside,
   faded); until 13:00 / the day close; stop 0.10 / 0.25 ADR; target none / 2R.
8. **Scheduled events**: CPI (`cpi_dates.txt`), payrolls (the first Friday) and FOMC (`fomc_dates.txt`, 14:00) for
   the indices and gold; the crude inventory report (Wednesdays 10:30) for crude: the direction of the first 1 / 5 / 15
   minutes after the release, followed or faded, out after 15 / 60 minutes or at the day close.
9. **Time of day and day of week**: each 1-hour window from 18:00 to 16:00, long or short; each weekday's day session,
   long or short.
10. **Volatility breakout** (Crabel; Williams): stop orders at the day open +/- 0.1 / 0.2 / 0.3 / 0.5 x the prior day's
    range, until 13:00 / the day close, stop at the other level / 0.25 ADR.
11. **Across markets**: one market's overnight move or first day-session hour, followed or faded in another market for
    the rest of its day session (every ordered pair).

## Selection (fixed now)

- **Design** Jan 2011 - Dec 2018; **test** Jan 2019 - Nov 2026, run once.
- **Broad pick:** in each family and market, the setting with the best design t among those with at least 150 trades.
- **Guard:** the pick's design t must be at least 3.0 and above the 95th percentile of the family's best t when every
  session's result takes a random sign (400 draws), so the family's size is paid for.
- **Deep:** each guarded pick gets a finer grid around it (every parameter one step either side and the midpoints),
  still on design years only; the final setting is the one whose own t and its neighbours' have the best median (a
  robust choice, not the single best), and a year-by-year walk-forward re-pick on the design years is reported.
- **Test (2019-26), once, all of:** t >= 2.0; at least 5 of the 8 years positive; still positive at 2 ticks a fill;
  at least 100 trades. Those are survivors.
- **Deep checks on survivors:** results by year and by volatility regime; Nasdaq and S&P survivors re-run on the real
  futures bars (MNQ 2019-26 5-minute, ES 2019-26 5-minute) where their timeframe allows; random-entry controls.
- Survivors then go into your evaluation race and your plan (evaluations and funded accounts) in round 41, under
  Lucid's rules and your prices.

## Checks

Every bar on its own slot; the CFD files against real futures (5-minute return correlations where both exist); a
separately written plain-Python trade simulator equals the fast kernels on a sample of settings over every session; a
look-ahead test with the data cut at decision times on sample sessions.
