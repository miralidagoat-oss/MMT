#!/usr/bin/env python3
"""What a funded Lucid 25K does under its rules since v2.9 (no overnight trade, the closer stop, traded down to a cushion of $50) against the day before
(no overnight trade, a trade that doesn't fit is skipped, given up below $200). Dec 30 2026, information.

usage: ONR_OD_K=0.05 python3 -I funded_day_closer.py R59_DATA_DIR OUT_DIR      -> funded_day_closer.txt
One fresh funded account from every session of Jan 2 2020 - May 29 2026 (funded_day.py's 1,657 starts), 1-minute bars, the prices of the day, 0.75 tick lost on every market and stop
fill, $1.00 a contract; the simulator is r69_closer.fund, the smallest stop the indicator's 19 points. Check: the same accounts of every 25th start with r69_check.py's plain Python."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pine_check as K  # noqa: E402
import r61_gold as G  # noqa: E402
import r68_simple as R  # noqa: E402
import r69_check as Z  # noqa: E402
import r69_closer as C  # noqa: E402

FIRST, LAST = "2020-01-02", "2026-05-29"
WAYS = (("before", (0, 200, 10, 0)), ("now", (1, 50, K.MINSTOP, 0)))


def main(gd, out):
    S = C.sessions(gd, 1)
    D, X = R.prep(S, now=False)
    cost, path = C.cost_of(D, 0.0), np.zeros(1500)
    adr, half, od, w, has, ib = X[0], X[1], X[4], X[5], X[8], X[16]
    fills = np.array([0 if np.isnan(adr[r]) or np.isnan(ib[r, 0]) else C.first_hour(X, r, od[r], 1e9, 0.5 * adr[r], 1.0, np.zeros(1500))[0] for r in range(D.K)])
    starts = np.flatnonzero((D.day >= G.dn(FIRST)) & (D.day <= G.dn(LAST)))
    lines, keep = [f"One fresh funded Lucid 25K from each of {len(starts):,} sessions ({FIRST} to {LAST}), 1-minute bars, prices of the day; the smallest stop {K.MINSTOP:g} points", ""], {}
    for nm, W in WAYS:
        W, days, acc = np.array(W, float), [], []                  # a day: range, trades, result, closer stops
        for r0 in starts:
            st, paid, r = np.zeros(5), 0.0, r0
            while True:
                a, n_tr, closer, before = adr[r], 0, 0, st[0]
                cushion = st[0] - (100.0 if st[2] > 0 or st[1] >= 1100.0 else st[1] - 1000.0)
                if cushion >= W[1] and not np.isnan(a) and not half[r] and w[r, 3] > w[r, 2]:
                    n, room = max(1.0, min(10.0, np.floor(350.0 / a + 0.5))), min(600.0, cushion - 10.0)
                    for q, k in ((1, 0.35), (2, 0.25)):
                        if (od[r] == 0 or not has[r, 1]) if q == 1 else np.isnan(ib[r, 0]):
                            continue
                        sd = k * a
                        if 2 * n * sd > room:
                            sd = (room - n) / (2 * n)
                            if W[0] == 0 or sd < W[2]:
                                continue
                            closer += 1 if q == 1 else fills[r]
                        n_tr += 1 if q == 1 else fills[r]
                        room -= 2 * n * sd
                gone = cushion < W[1]
                x, amt = C.fund(X, st, r, W, cost, path)
                paid += amt
                if not gone:                                       # a day on which the account is given up is no trading day
                    days.append((a, n_tr, (st[0] + amt - before) if x != -1 else -cushion, closer))
                r += 1
                if x != 0 or r == D.K:
                    acc.append((x, st[2] if x != 1 else 4, paid, r - r0 - gone, r0))
                    break
        d, z = np.array(days), np.array(acc)
        keep[nm] = z
        over = z[z[:, 0] != 0]
        b = d[(d[:, 0] >= 500) & (d[:, 0] < 600)]
        lines += [f"{nm}: {'no overnight trade, the closer stop, down to a cushion of $50' if W[0] else 'no overnight trade, a trade that does not fit is skipped, given up below $200'}",
                  f"  all: {len(d):,} account-days; {d[:, 1].mean():.2f} trades a day; {100 * (d[:, 3] > 0).mean():.0f}% of the days with a closer stop; {d[:, 2].mean():+.1f} $ a day; {100 * (d[:, 2] <= -300).mean():.0f}% of the days lose $300 or more, worst day {d[:, 2].min():.0f} $",
                  f"  ADR 500-600: {len(b):,} account-days; {b[:, 1].mean():.2f} trades a day; {100 * (b[:, 3] > 0).mean():.0f}% with a closer stop; {b[:, 2].mean():+.1f} $ a day; {100 * (b[:, 2] <= -300).mean():.0f}% of the days lose $300 or more, {100 * (b[:, 2] <= -450).mean():.0f}% $450 or more, worst day {b[:, 2].min():.0f} $",
                  f"  the rule: {len(over):,} finished accounts ({len(z) - len(over)} still open); no payout {100 * (over[:, 1] == 0).mean():.1f}%, at least one {100 * (over[:, 1] > 0).mean():.1f}%, all four {100 * (over[:, 1] == 4).mean():.1f}%; "
                  f"{over[:, 1].mean():.2f} payouts, ${over[:, 2].mean():.0f} an account before the split (${0.9 * over[:, 2].mean():.0f} your 90%); median life {np.median(over[:, 3]):.0f} sessions", ""]
    # the plain copy
    Z.HALFTICKS = C.SLIP
    made, n, bad = {}, 0, 0
    for nm, W in WAYS:
        for z in keep[nm][::25]:
            f, r, paid = Z.Funded(), int(z[4]), 0.0
            while True:
                if r not in made:
                    made[r] = Z.Session(S, D, r, 1)
                over, amt = f.day(made[r], 0.0, W[0] == 1, W[1], W[2])
                paid += amt
                r += 1
                if over or r == D.K:
                    break
            n += 1
            bad += abs(paid - z[2]) > 0.01 or f.paid != z[1]
    lines.append(f"check: {n} of these accounts with the plain Python of r69_check.py: {bad} differ in payouts or money")
    assert bad == 0, bad
    open(os.path.join(out, "funded_day_closer.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:3])
