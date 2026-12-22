#!/usr/bin/env python3
"""Round 59: loading the stored runs, the tests' units and the statistics shared by the design and the test stage."""
import json
import os

import numpy as np

from r59_engine import MARKETS, dn

PARTS = ("sys", "yt", "book", "daily", "ml")
END_DESIGN = "2022-12-31"
SEGS = (("2011-01-01", "2014-12-31"), ("2015-01-01", "2018-12-31"), ("2019-01-01", "2022-12-31"))
MIN_ACTIVE = 50
D0, D1 = dn("2010-11-15"), dn("2026-12-31")                     # calendar span, one random sign a day for every market


class Runs:
    """one market's stored runs between two dates (inclusive): excess and net results per session, versions x sessions"""

    def __init__(self, out, mk, a, b):
        d = os.path.join(out, mk)
        z = np.load(os.path.join(d, "days.npz"))
        i, j = np.searchsorted(z["days"], dn(a)), np.searchsorted(z["days"], dn(b) + 1)
        ok = z["ok"][i:j]
        self.days, self.cost, self.mk = z["days"][i:j][ok], float(z["cost"]), mk
        self.keys, G, B, N = [], [], [], []
        for p in PARTS:
            f = os.path.join(d, f"{p}_keys.json")
            if not os.path.exists(f):
                continue
            k = json.load(open(f))
            self.keys += [(p, *x) for x in k]
            for L, c in ((G, "g"), (B, "b"), (N, "t")):
                L.append(np.load(os.path.join(d, f"{p}_{c}.npy"), mmap_mode="r")[:, i:j][:, ok].astype(np.float32))
        self.g, self.b, self.t = np.concatenate(G), np.concatenate(B), np.concatenate(N)
        self.active = (self.t > 0).sum(axis=1)

    def net(self, side):
        """side +1: as published, -1: the exact opposite; both pay the costs"""
        return side * self.g - self.cost * self.t

    def exc(self, side):
        return self.net(side) - side * self.b


def tstat(x, axis=-1):
    n = x.shape[axis]
    m, s = x.mean(axis=axis, dtype=np.float64), x.std(axis=axis, ddof=1, dtype=np.float64)
    return np.where(s > 0, m / np.where(s > 0, s, 1) * np.sqrt(n), 0.0)


def signs(draws, seed=59):
    return np.random.default_rng(seed).choice(np.array([-1.0, 1.0], np.float32), (draws, D1 - D0 + 1))


def t_signed(x, s):
    """t statistics of the rows of x under the sign draws s (draws x sessions): draws x rows"""
    n = x.shape[1]
    S = s @ x.T.astype(np.float32)
    Q = (x.astype(np.float64) ** 2).sum(axis=1)[None, :]
    v = (Q - S.astype(np.float64) ** 2 / n) / (n - 1)
    return np.where(v > 0, S / np.sqrt(np.maximum(v, 1e-30) * n), 0.0)


def style(k):
    """exit style of a version, for pooling one strategy over markets and time frames"""
    p, name, fam, var = k
    if p == "sys":
        return "own exit" if var.endswith("flip") else "bracket"
    if p == "daily" and var.startswith("daily ") and fam != "calendar":
        return "daily bars"
    return "as described"


def years(days):
    return np.array([int(str(np.datetime64(int(d), "D"))[:4]) for d in days])


ALL = tuple(MARKETS)
