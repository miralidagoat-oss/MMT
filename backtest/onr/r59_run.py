#!/usr/bin/env python3
"""Round 59: runs every rule on every market once and stores gross, benchmark and trades per session (ADR units). It prints
counts only, no result. Usage: R59_EXT=folder r59_run.py DATA_DIR OUT_DIR
Files per market: g.npy, b.npy (float32) and t.npy (uint16), versions x sessions; keys.json = [strategy, family, variant]."""
import json
import os
import sys
import time
import warnings
from multiprocessing import Pool

import numpy as np

warnings.filterwarnings("ignore")
np.seterr(all="ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r59_book  # noqa: E402
import r59_daily  # noqa: E402
import r59_engine as E  # noqa: E402
import r59_more  # noqa: E402  (adds its rules to r59_sys and r59_book)
import r59_sys  # noqa: E402
import r59_yt  # noqa: E402

DD, OUT = sys.argv[1], sys.argv[2]


def slim(rows):
    """per-session arrays in the small types they are stored in"""
    return [(*r[:3], np.nan_to_num(r[3]).astype(np.float32), np.nan_to_num(r[4]).astype(np.float32), np.asarray(r[5]).astype(np.uint16)) for r in rows]


def save(mk, part, rows, M):
    d = os.path.join(OUT, mk)
    os.makedirs(d, exist_ok=True)
    for k, j, ty in (("g", 3, np.float32), ("b", 4, np.float32), ("t", 5, np.uint16)):
        np.save(os.path.join(d, f"{part}_{k}.npy"), np.array([np.nan_to_num(r[j]) for r in rows]).astype(ty))
    json.dump([list(r[:3]) for r in rows], open(os.path.join(d, f"{part}_keys.json"), "w"))
    np.savez(os.path.join(d, "days.npz"), days=M.days, ok=M.ok, cost=M.cost, adr=M.adr)


def intraday(mk):
    t = time.time()
    M = E.Market(mk, DD)
    r59_more.OTHER[r59_more.PAIR[mk]] = E.Market(r59_more.PAIR[mk], DD)
    out = []
    for part, mod in (("sys", r59_sys), ("yt", r59_yt), ("book", r59_book)):
        rows = slim(mod.runs(M))
        save(mk, part, rows, M)
        out.append(f"{part} {len(rows)}")
    return f"{mk}: {', '.join(out)} versions, {M.n} sessions ({M.iso[0]} to {M.iso[-1]}), {time.time() - t:.0f} s"


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    todo = [m for m in E.MARKETS if not os.path.exists(os.path.join(OUT, m, "book_keys.json"))]
    with Pool(2, maxtasksperchild=1) as p:                      # two at a time: each needs about 3 GB
        for s in p.imap_unordered(intraday, todo):
            print(s, flush=True)
    r59_daily.OTHER.update({m: E.Market(m, DD) for m in E.MARKETS})
    for mk in E.MARKETS:
        M = r59_daily.OTHER[mk]
        rows = list(r59_daily.runs(M))
        save(mk, "daily", rows, M)
        print(f"{mk}: daily {len(rows)} versions", flush=True)
