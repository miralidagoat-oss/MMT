#!/usr/bin/env python3
"""Round 45 diagnostic (information): one funded account of each Lucid type opened every 5 sessions Dec 2019 - Nov 2023,
run to its end, as the plan has it now and under the 0.998-discount policy: payouts to you, share blown or abandoned,
sessions used.

usage: ONR_OD_K=0.05 python3 -I r45_diag.py MNQ_DIR OUT_DIR
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r45_dp as R  # noqa: E402
import r7_accounts as X  # noqa: E402


def main(fd, out):
    SB, F8 = R.SB, R.F8
    SB.PO.X.init(fd, R.SLIP)
    F8.PS._init("fut", fd)
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    SB.PO.G["slip"] = R.SLIP
    SB.PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    SB.PO.set_variant(SB.BASE)
    S = F8.PS._S["S"]
    days = [int(d) for d in S.days if R.DES[0] <= str(np.datetime64(int(d), "D")) <= R.DES[1]]
    iso = [str(np.datetime64(int(d), "D")) for d in S.days]
    starts = [k for k in range(len(S.days)) if "2019-12-01" <= iso[k] <= "2023-11-30"][::5]
    lines = []
    for c in ("L25f", "L50f", "L150f"):
        fk = dict(F8.CFG[c]["fk"])
        legs = fk.pop("r7legs")
        fa0 = X.Funded7(S, r7legs=legs, **fk)
        spec = R.Spec(fa0)
        xs = np.array([R.day_result(fa0, d, 1.0) for d in days])
        u, cnt = np.unique(np.round(xs / spec.g), return_counts=True)
        _, _, Ppre, Ppost = R.solve(spec, u.astype(float), cnt / cnt.sum(), 0.998, 0)
        for lab, mk in (("as now", lambda: X.Funded7(S, r7legs=legs, **fk)),
                        ("policy 0.998", lambda: R.Funded45(S, policy=(spec, Ppre, Ppost, 0), r7legs=legs, **fk))):
            pays, ends, used = [], [], []
            for k0 in starts:
                a = mk()
                tot, end = 0.0, "open"
                for k in range(k0, len(S.days)):
                    ev, amt = a.step(S.days[k])
                    tot += 0.9 * amt
                    if ev in ("blown", "dead", "done"):
                        end = ev
                        break
                pays.append(tot)
                ends.append(end)
                used.append(k - k0 + 1)
            ends = np.array(ends)
            lines.append(f"{c} {lab}: payouts to you ${np.mean(pays):,.0f} an account (median ${np.median(pays):,.0f}); blown "
                         f"{np.mean(ends == 'blown'):.0%}, abandoned {np.mean(ends == 'dead'):.0%}, all payouts taken "
                         f"{np.mean(ends == 'done'):.0%}; sessions used {np.mean(used):.0f}")
    open(os.path.join(out, "diagnostic.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
