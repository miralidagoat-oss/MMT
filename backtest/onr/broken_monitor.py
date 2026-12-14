#!/usr/bin/env python3
"""The broken-meter (MONITOR.md): a daily CUSUM on the book's result from Nov 23 2026.

usage: ONR_OD_K=0.05 python3 -I broken_monitor.py RESEARCH_DIR DATA_DIR OUT_DIR
  RESEARCH_DIR  data_es (your MNQ file to Nov 20 2026): the "working" average day, the spread and the resampling
  DATA_DIR      the same file with the sessions after Nov 20 appended (e.g. data_dec14), rerun after each new session
Writes OUT_DIR/monitor.txt and OUT_DIR/meter.csv (every new session: the book's result and the meter).
"""
import csv
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r44_lit as L  # noqa: E402

START, END, FIRST = "2019-12-01", "2026-11-20", "2026-11-23"
ARL0 = 1260          # a working strategy trips the line once every 5 years on average
BLOCK, PATHS, LEN = 20, 2000, 12000


def dint(s):
    return int(np.datetime64(s, "D").astype(np.int64))


def book(dd):
    return L.book_legs(dd)["book: all three"]


def inc(x, mu, sd):
    """log of (likelihood under "broken", mean 0) / (likelihood under "working", mean mu), normal, spread sd"""
    return (mu / sd ** 2) * (mu / 2.0 - x)


def run_max(paths, mu, sd):
    """the running maximum of the meter along each path (rows)"""
    c = np.zeros(paths.shape[0])
    m = np.zeros(paths.shape)
    best = np.zeros(paths.shape[0])
    for t in range(paths.shape[1]):
        c = np.maximum(0.0, c + inc(paths[:, t], mu, sd))
        best = np.maximum(best, c)
        m[:, t] = best
    return m


def first_pass(m, h):
    """sessions until the meter first reaches h on each path (LEN + 1 if never)"""
    hit = m >= h
    t = np.argmax(hit, axis=1) + 1
    t[~hit.any(axis=1)] = m.shape[1] + 1
    return t


def paths_from(x, shift, rng, n):
    nb = LEN // BLOCK
    starts = rng.integers(0, len(x), size=(n, nb))
    idx = (starts[:, :, None] + np.arange(BLOCK)[None, None, :]) % len(x)      # circular blocks
    return x[idx.reshape(n, nb * BLOCK)] - shift


def main(dres, dd, out):
    assert E.OD_K == 0.05
    os.makedirs(out, exist_ok=True)
    hist = book(dres)
    cur = book(dd)
    lo, end, first = dint(START), dint(END), dint(FIRST)
    same = [d for d in hist if lo <= d <= end]
    assert all(d in cur and cur[d] == hist[d] for d in same), "the book on DATA_DIR differs from the research data"
    x = np.array([hist[d] for d in sorted(same)])
    mu, sd = float(x.mean()), float(x.std(ddof=1))
    rng = np.random.default_rng(14)
    L_ = [f"check: the book's daily results on {os.path.basename(dd.rstrip('/'))} equal the research data's on all "
          f"{len(same):,} sessions from {START} to {END}",
          f"working = the backtest's average day {mu:+.4f} ADR units (spread {sd:.4f}, {len(x):,} sessions); broken = 0"]
    # the stop line: a working strategy trips it once every ARL0 sessions on average
    mw = np.concatenate([run_max(paths_from(x, 0.0, rng, 250), mu, sd) for _ in range(PATHS // 250)])
    lo_h, hi_h = 0.5, 20.0
    for _ in range(40):
        h = 0.5 * (lo_h + hi_h)
        if first_pass(mw, h).mean() < ARL0:
            lo_h = h
        else:
            hi_h = h
    h = 0.5 * (lo_h + hi_h)
    tw = first_pass(mw, h)
    cens = 100.0 * np.mean(tw > LEN)
    L_.append(f"stop line {h:.3f}: a working strategy trips it after {tw.mean():,.0f} sessions on average (resampling "
              f"error {tw.std(ddof=1) / math.sqrt(len(tw)):,.0f}; {cens:.1f}% of paths never trip in {LEN:,}); "
              f"{100 * np.mean(tw <= 252):.1f}% trip within a year")
    del mw
    for lab, shift in (("if the edge is gone (every day lower by the average day)", mu),
                       ("if it has turned into a loser (every day lower by twice the average day)", 2 * mu)):
        mb = np.concatenate([run_max(paths_from(x, shift, rng, 250), mu, sd) for _ in range(PATHS // 250)])
        tb = np.sort(first_pass(mb, h))
        n = len(tb)
        k = int(1.96 * math.sqrt(n) / 2)
        L_.append(f"  {lab}: the line is reached in a median {np.median(tb):.0f} sessions (95% range of that median "
                  f"{tb[n // 2 - k]:.0f}-{tb[n // 2 + k]:.0f}); in 90% of cases within {np.percentile(tb, 90):.0f}")
        del mb
    # the meter on the new sessions
    new = sorted(d for d in cur if d >= first)
    xs = np.array([cur[d] for d in new])
    meter, c = [], 0.0
    for v in xs:
        c = max(0.0, c + inc(v, mu, sd))
        meter.append(c)
    c2, plain = 0.0, []                     # the meter again, written out with plain arithmetic
    for v in xs.tolist():
        step = (mu / (sd * sd)) * (mu / 2.0 - v)
        c2 = c2 + step if c2 + step > 0.0 else 0.0
        plain.append(c2)
    assert all(abs(a - b) < 1e-12 for a, b in zip(meter, plain))
    L_.append("check: the meter computed again with plain arithmetic agrees on every new session")
    L_.append("")
    L_.append(f"New sessions from {FIRST} to {np.datetime64(int(new[-1]), 'D')} ({len(new)}): the book's result "
              f"{xs.sum():+.2f} ADR units in all ({xs.sum() / max(len(new), 1):+.3f} a session against {mu:+.3f})")
    for d, v, m in zip(new, xs, meter):
        L_.append(f"  {np.datetime64(int(d), 'D')}  {v:+7.3f}   meter {m:6.3f}")
    L_.append(f"meter now {meter[-1]:.3f} against the stop line {h:.3f} ({100 * meter[-1] / h:.0f}% of the way) -> "
              + ("STOP: the line is reached; stop buying evaluations and recheck everything" if meter[-1] >= h else
                 "keep going"))
    txt = "\n".join(L_) + "\n"
    open(os.path.join(out, "monitor.txt"), "w").write(txt)
    with open(os.path.join(out, "meter.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["session", "book_adr_units", "meter", "stop_line"])
        for d, v, m in zip(new, xs, meter):
            w.writerow([str(np.datetime64(int(d), "D")), f"{v:.5f}", f"{m:.5f}", f"{h:.4f}"])
    print(txt, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
