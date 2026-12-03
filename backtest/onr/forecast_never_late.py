#!/usr/bin/env python3
"""forecast2.py's forecast with every entry on time (Dec 2 2026, the rerun on your original MNQ file).

usage: python3 -I forecast_never_late.py ONR_DIR FUT_DATA_DIR OUT_DIR [--no-pause]
  ONR_DIR       this folder (backtest/onr), so forecast2.py and its imports are found
  FUT_DATA_DIR  NQFUT.npz (your MNQ file) and SPXUSD.npz (the S&P 500 futures input), as in the README's Reproduce
  OUT_DIR       forecast2_summary.csv and forecast2_runs.csv
  --no-pause    the funded pause switched off (no session paused), everything else the same

forecast2.py's late-night layer moves 1-25 signal nights a year 1 or 5 minutes late at the real 1-minute NQ price; it
needs NQ_1M_PARQUET, which was not available for the Dec 2 rerun. Here no night is late: F.one_minute and
F.late_nights are replaced, so the "late nights" rows repeat the fills row. Everything else is forecast2.py's: the drive
at 0.05 ADR, 0.75 tick a fill, the 0 / 15 / 30% edge cut at weights 0.25 / 0.5 / 0.25 (charged on every contract and on
the pause's paper book), every session from Jan 2023 a start.
"""
import os
import sys

onr, fd, out = sys.argv[1:4]
no_pause = "--no-pause" in sys.argv[4:]
os.environ["ONR_OD_K"] = "0.05"
sys.argv = ["forecast2.py", fd, "unused-1-minute-file", out, "forecast"]
sys.path.insert(0, os.path.abspath(onr))
import forecast2  # noqa: E402

F = forecast2.F
F.one_minute = lambda path: {}                  # never read: no late nights below
F.late_nights = lambda S, rng, *a, **kw: {}      # every overnight entry on time
if no_pause:
    F.paper_mask = lambda R, bdays, charge: frozenset()   # no session paused
forecast2.main(fd, "unused-1-minute-file", out, "forecast")
