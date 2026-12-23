#!/usr/bin/env python3
"""Round 67's check (PREREG_R67.md): every account type with its payout rule, and every setup, a second time in plain Python.

usage: ONR_OD_K=0.05 python3 -I r67_check.py accounts DATA_DIR R59_DATA_DIR OUT_DIR ACCOUNTS
       ONR_OD_K=0.05 python3 -I r67_check.py plans DATA_DIR R59_DATA_DIR OUT_DIR HISTORIES FIRST STEP"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402
import r60_scale as R  # noqa: E402
import r60_sim as M  # noqa: E402
import r65_check as K  # noqa: E402
import r65_firms as F  # noqa: E402
import r65_sim as A  # noqa: E402
import r66_check as K6  # noqa: E402
import r66_run as Q  # noqa: E402
import r67_payouts as P7  # noqa: E402

V, J, G = Q.V, Q.J, K.G


def accounts(dd, gd, out, B):
    """one funded account at a time: the fast version against the one written from the rules' text"""
    P7.prepare(dd, gd, out, 60)
    D = G.load(dd, gd)
    X, P = A.Data(D), K.Tape(D)
    todo = []
    for n in ("Lucid | Flex | 25K", "Lucid | Flex | 50K", "Lucid | Flex | 150K", *("Topstep | static (Labs) | " + s for s in ("25K", "100K", "150K"))):
        g = next(g for g, (ns, _) in P7.LEAST.items() if n in ns)
        cap = F.TYPES[n]["caps"][0] if isinstance(F.TYPES[n]["caps"], (list, tuple)) else F.TYPES[n]["caps"]
        todo += [(n, k, m) for k in (0.0, *P7.KEEP) for m in (500.0, *(x * cap for x in P7.LEAST[g][1]))]
    bad, seen, pays, least = [], 0, 0, np.inf
    for no, (n, k, m) in enumerate(todo):
        kw = dict(F.TYPES[n], minpay=m)
        T, _ = V.rows(kw, (None, k))
        q = K.names(dict(kw, keepc=k))
        for part in R.PARTS:
            H = R.hist(D, part, B, 1500, 6700 + no)
            b = A.account(X, T, H)
            for i in range(B):
                K.plain_fund.n = 0
                u = K.plain_fund(P, q, H[i], D.day, 0)
                seen, pays = seen + 1, pays + u[1]
                if u[1]:
                    least = min(least, u[0] / u[1])
                if abs(u[0] - b[i, 0]) > 1e-6 or u[1] != b[i, 1] or u[2] != b[i, 2]:
                    bad.append((n, k, m, part, i, u, b[i].tolist()))
    s = f"plain Python against the fast version, funded accounts with round 67's payout rules: {len(todo)} rules, {seen:,} accounts, {pays:,} payouts, {len(bad)} differ"
    print(s, *bad[:12], sep="\n", flush=True)
    open(os.path.join(out, "check_accounts.txt"), "w").write(s + "\n")
    assert not bad


def cases(out):
    """every setup of T1, T2 and the road map"""
    c, h = json.load(open(os.path.join(out, "choice.json")))["choice"], json.load(open(os.path.join(out, "least.json")))["choice"]
    todo = [("the new plan", P7.firms())] + [(P7.name(w, k), P7.firms(w, k)) for w in P7.WHO for k in P7.KEEP]
    start = P7.firms(*c)
    todo += [(f"least {g} {x}", P7.with_least(start, {g: x})) for g, (_, xs) in P7.LEAST.items() for x in xs]
    todo += [(f"the choice, histories {i}", P7.with_least(start, h)) for i in range(6)]
    return [(n, f, "Lucid", None, None, V.THIRD) for n, f in todo]


def plans(dd, gd, out, n, first=0, step=1):
    """the whole business: money, own money, payouts and fees of every month and the day of every step"""
    K6.cases, q66 = lambda _: cases(out), P7.R66
    inner = Q.prepare
    Q.prepare = lambda dd, gd, _, *a, **k: inner(dd, gd, q66, *a, **k)
    business = K.plain_business
    K.plain_business = lambda X, houses, start, *a, **k: business(X, houses, houses[0].steps[0], *a, **k)      # today's funded account follows its size's payout rule too (V.setup does the same)
    K6.plans(dd, gd, out, n, first, step)


if __name__ == "__main__":
    assert E.OD_K == 0.05
    dict(accounts=accounts, plans=plans)[sys.argv[1]](*sys.argv[2:5], *[int(v) for v in sys.argv[5:]])
