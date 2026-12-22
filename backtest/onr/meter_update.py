#!/usr/bin/env python3
"""Carry the broken-meter (MONITOR.md, broken_monitor.py) on from its last saved session with a rebuilt data folder.

usage: ONR_OD_K=0.05 python3 -I meter_update.py DATA_DIR OUT_DIR [PROVISIONAL_FROM]
  DATA_DIR  rebuild_1m.py's folder (NQ and ES 1-minute exports, Yahoo's bars after them)
  OUT_DIR   results_monitor: meter.csv is extended in place, the new rows are added to monitor.txt
Nothing is re-estimated: the average day, the spread and the stop line are the ones fixed on your original MNQ file
(monitor.txt, Dec 14). The sessions already in meter.csv are kept and compared with the rebuilt data.
"""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r44_lit as L  # noqa: E402

START, END = "2019-12-01", "2026-11-20"


def main(dd, out, prov=""):
    assert E.OD_K == 0.05
    here = os.path.dirname(os.path.abspath(__file__))
    rows = [r for r in csv.DictReader(open(os.path.join(here, "results_mnq_dec2/results_r47/daily_series.csv")))
            if r["period"].startswith("MNQ") and START <= r["session"] <= END]
    x = np.array([float(r["all_three"]) for r in rows])
    mu, sd = float(x.mean()), float(x.std(ddof=1))
    assert len(x) == 1789 and round(mu, 4) == 0.0652 and round(sd, 4) == 0.5556, (len(x), mu, sd)
    path = os.path.join(out, "meter.csv")
    old = list(csv.DictReader(open(path)))
    line = float(old[0]["stop_line"])
    cur = {str(np.datetime64(int(d), "D")): float(v) for d, v in L.book_legs(dd)["book: all three"].items()}
    gap = max(abs(cur[r["session"]] - float(r["book_adr_units"])) for r in old)
    c = 0.0
    for r in old:                                             # the saved meter, recomputed with the fixed constants
        c = max(0.0, c + (mu / sd ** 2) * (mu / 2.0 - float(r["book_adr_units"])))
        assert abs(c - float(r["meter"])) < 1e-4, r
    c = float(old[-1]["meter"])
    new = [s for s in sorted(cur) if s > old[-1]["session"]]
    add = []
    for s in new:
        c = max(0.0, c + (mu / sd ** 2) * (mu / 2.0 - cur[s]))
        add.append((s, cur[s], c))
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["session", "book_adr_units", "meter", "stop_line"])
        for r in old:
            w.writerow([r["session"], r["book_adr_units"], r["meter"], r["stop_line"]])
        for s, v, m in add:
            w.writerow([s, f"{v:.5f}", f"{m:.5f}", old[0]["stop_line"]])
    tot = sum(float(r["book_adr_units"]) for r in old) + sum(v for _, v, _ in add)
    T = ["", f"Update through {new[-1]} (meter_update.py on the rebuilt data; constants and stop line unchanged; the {len(old)} saved "
             f"sessions agree with the rebuilt data to {gap:.4f} units)"]
    T += [f"  {s}  {v:+7.3f}   meter {m:6.3f}" + ("   provisional (Yahoo's bars)" if prov and s >= prov else "") for s, v, m in add]
    T.append(f"since {old[0]['session']}: {len(old) + len(add)} sessions, {tot:+.2f} ADR units ({tot / (len(old) + len(add)):+.3f} a session "
             f"against {mu:+.3f}); meter now {c:.3f} against the stop line {line:.3f} -> "
             + ("STOP: the line is reached" if c >= line else "keep going"))
    with open(os.path.join(out, "monitor.txt"), "a") as fh:
        fh.write("\n".join(T) + "\n")
    print("\n".join(T))


if __name__ == "__main__":
    main(*sys.argv[1:4])
