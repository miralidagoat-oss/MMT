#!/usr/bin/env python3
"""Round 59: look-ahead test of every rule. Prices and volume are replaced by random ones from minute j of session k on; every
entry up to that minute must stay exactly the same. Usage: r59_ahead.py DATA_DIR MODULE [MODULE ...]"""
import importlib
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r59_engine as E  # noqa: E402
import r59_more  # noqa: E402  (adds its rules to r59_sys and r59_book)

np.seterr(all="ignore")


def entries(mod, M):
    out = {}
    E.LOGS = []
    for r in mod.runs(M):
        k = r[:3]
        out[k] = np.concatenate(E.LOGS) if E.LOGS else np.zeros((0, 4))
        E.LOGS.clear()
    E.LOGS = None
    return out


if __name__ == "__main__":
    dd = sys.argv[1]
    rng = np.random.default_rng(59)
    for name in sys.argv[2:]:
        mod = importlib.import_module(name)
        bad, tested, seen = {}, 0, {}
        other = mod.OTHER if hasattr(mod, "OTHER") else (r59_more.OTHER if name == "r59_book" else None)
        full = {m: E.Market(m, dd) for m in E.MARKETS}

        def others(M, day=None, j=0):
            """the other markets, cut to the same dates and made random from the same minute on"""
            if other is None:
                return
            for m, F in full.items():
                p, q = np.searchsorted(F.days, M.days[0] - 500), np.searchsorted(F.days, M.days[-1] + 1)
                k = None if day is None else np.searchsorted(F.days, day) - p
                other[m] = E.cut(F, p, q, scramble=None if k is None else (k, j), rng=rng)
        for mk, a, b in (("NQ", 1500, 1900), ("GC", 700, 1100)):
            M0 = full[mk]
            M1 = E.cut(M0, a, b)
            others(M1)
            base = entries(mod, M1)
            for k, j in ((150, 0), (260, 700), (330, 1000), (380, 1115), (395, 940)):
                M2 = E.cut(M0, a, b, scramble=(k, j), rng=rng)
                others(M1, M1.days[k], j)
                new = entries(mod, M2)
                for key, x in base.items():
                    y = new[key]
                    t = lambda z: z[(z[:, 0] < k) | ((z[:, 0] == k) & (z[:, 2] <= j))]
                    p, q = t(x), t(y)
                    tested += 1
                    seen[key] = seen.get(key, 0) + len(p)
                    if p.shape != q.shape or not np.allclose(p, q, rtol=1e-9, atol=1e-12):
                        bad.setdefault(key, []).append((mk, k, j, len(p), len(q)))
        print(f"{name}: {len(seen)} rule versions, {tested} comparisons, {sum(seen.values()):,} entries compared, {len(bad)} versions look ahead")
        for key, v in list(bad.items())[:60]:
            print("  LOOKS AHEAD", key, v[:3])
        z = [k for k, v in seen.items() if v == 0]
        print(f"  never traded in the samples: {len(z)}", z[:40])
