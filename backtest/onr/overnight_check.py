"""A second calculation of the funded overnight leg, written from the indicator's rules without engine.py or account.py
(Dec 2 2026). drive_check.py checks the pyramid and the IB the same way but takes the overnight trades from the engine;
this closes that gap, so every leg of the funded book has an independent calculation.

usage: python3 -I overnight_check.py FUT_DATA_DIR BOOK_JSON
  FUT_DATA_DIR  NQFUT.npz (your MNQ file) and SPXUSD.npz (the S&P 500 futures input); times are minutes since 1970 in
                New York time, as prep_mnq.py and prep_es.py write them
  BOOK_JSON     drive_sweep.py's book_k*.json, whose "on_trades" are the engine's overnight trades [day, "on", side, $]

Rebuilt here from the bars alone: sessions (18:00 ET opens), the 09:30-16:00 day session, the S&P stretch score (14
features of the last 70 full S&P day sessions, each standardised, averaged), its cutoff 0.7187 (long at or above, short
at or below minus), ADR (the last 14 full NQ day sessions' mean range), size round(700 / ADR) MNQ (1 to 20, skipped when
the stop's risk at that size is over $1,200), the entry at the close of the first bar ending at or after 18:10, the
stop 0.5 ADR away (filled at the bar's open when it gaps through), the exit at the close of the first bar ending at or
after 09:30 (or the session's last bar when it halts before), $2 a point a contract and $1.00 a round turn. Prints the
trades only one side has, every night where the dollars differ by a cent or more, and both nets by year.
"""
import json
import sys

import numpy as np

THR = 0.7187


def load(p):
    z = np.load(p)
    return z["t"].astype(np.int64), z["o"], z["h"], z["l"], z["c"]


def sessions(t, o, h, l, c):
    """Per session (id = the calendar day 6 hours after its 18:00 open): RTH open/high/low/close (09:30-16:00 bars),
    the low before 09:30, the 30-minute RTH buckets that have a bar, and the session's bars (for trading)."""
    sid = (t + 360) // 1440
    s = ((t % 1440) - 1080) % 1440            # minutes since 18:00
    out = {}
    cut = np.flatnonzero(np.diff(sid)) + 1
    for a, b in zip(np.r_[0, cut], np.r_[cut, len(t)]):
        ss = s[a:b]
        r = (ss >= 930) & (ss < 1320)
        pre = ss < 930
        d = dict(a=a, b=b)
        if r.any():
            i = np.flatnonzero(r)
            d.update(ro=o[a + i[0]], rh=h[a:b][r].max(), rl=l[a:b][r].min(), rc=c[a + i[-1]],
                     buckets=len(set(((ss[r] - 930) // 30).tolist())))
        else:
            d.update(buckets=0)
        d["onl"] = l[a:b][pre].min() if pre.any() else np.nan
        out[int(sid[a])] = d
    return out


def score_by_session(S):
    """The stretch score in force for each session's evening: built from full S&P RTH sessions before it."""
    ids = sorted(k for k, v in S.items() if v["buckets"] >= 13)
    C = np.array([S[k]["rc"] for k in ids]); H = np.array([S[k]["rh"] for k in ids])
    L = np.array([S[k]["rl"] for k in ids]); O = np.array([S[k]["ro"] for k in ids])
    N = np.array([S[k]["onl"] for k in ids])
    sc = {}
    for j in range(len(ids)):
        lo = max(0, j - 69)                     # the last 70 full sessions, ending with session j
        c, hh, ll, oo, nn = C[lo:j + 1], H[lo:j + 1], L[lo:j + 1], O[lo:j + 1], N[lo:j + 1]
        n = len(c)
        if n < 61:
            continue
        a = (hh[n - 14:] - ll[n - 14:]).mean()
        c0 = c[-1]
        rg = hh - ll
        clv = np.where(rg > 0, (c - ll) / np.where(rg > 0, rg, 1), 0.5)
        up = sum(c[i] > c[i - 1] for i in range(n - 5, n))
        z = (-(c0 - c[n - 5:].mean()) / a + 0.144803) / 0.992304
        z += (-(c0 - c[n - 10:].mean()) / a + 0.366907) / 1.472484
        z += (-(c0 - c[n - 20:].mean()) / a + 0.866958) / 2.110144
        z += (-(c0 - c[n - 4]) / (a * np.sqrt(3.0)) + 0.126071) / 0.907152
        z += (-(c0 - c[n - 6]) / (a * np.sqrt(5.0)) + 0.176010) / 0.876653
        z += (-(c0 - c[n - 11]) / (a * np.sqrt(10.0)) + 0.283615) / 0.855161
        z += (-(c0 - c[n - 10:].max()) / a - 1.168381) / 1.361280
        z += (-(c0 - c[n - 20:].max()) / a - 1.551989) / 1.655467
        z += (-(c0 - c[n - 60:].max()) / a - 2.324757) / 2.348382
        z += (-(clv[n - 3:].mean() - 0.5) + 0.054304) / 0.178694
        z += (-(clv[n - 5:].mean() - 0.5) + 0.054296) / 0.137704
        z += (-(up / 5.0 - 0.5) + 0.045908) / 0.216550
        z += (-(oo[n - 1] - c[n - 2]) / a + 0.064120) / 0.675399
        z += ((1.0 if nn[n - 1] < ll[n - 2] else 0.0) - 0.355450) / 0.478650
        sc[ids[j]] = z / 14.0
    return ids, sc


def main(dd, book_json):
    t, o, h, l, c = load(f"{dd}/NQFUT.npz")
    NQ = sessions(t, o, h, l, c)
    SP = sessions(*load(f"{dd}/SPXUSD.npz"))
    sp_ids, sc = score_by_session(SP)
    full = sorted(k for k, v in NQ.items() if v["buckets"] >= 13)
    rng = {k: NQ[k]["rh"] - NQ[k]["rl"] for k in full}
    s_all = ((t % 1440) - 1080) % 1440
    mine = {}
    for d in sorted(NQ):
        prev_full = [k for k in full if k < d][-14:]
        if len(prev_full) < 14:
            continue
        adr = np.mean([rng[k] for k in prev_full])
        prev_sp = [k for k in sp_ids if k < d and k in sc]
        if not prev_sp:
            continue
        z = sc[prev_sp[-1]]
        side = 1 if z >= THR else (-1 if z <= -THR else 0)
        if side == 0:
            continue
        a, b = NQ[d]["a"], NQ[d]["b"]
        ss = s_all[a:b]
        ent_i = next((i for i in range(len(ss)) if ss[i] + 5 >= 10), None)   # first bar ending at or after 18:10
        if ent_i is None:
            continue
        n = int(max(1, min(20, np.floor(700.0 / adr + 0.5))))
        if 0.5 * adr * 2.0 * n > 1200.0:
            continue
        ent = c[a + ent_i]
        stp = ent - side * 0.5 * adr
        px = None
        for i in range(ent_i + 1, len(ss)):
            k = a + i
            if (side == 1 and l[k] <= stp) or (side == -1 and h[k] >= stp):
                px = o[k] if ((side == 1 and o[k] <= stp) or (side == -1 and o[k] >= stp)) else stp
                break
            if ss[i] + 5 >= 930:                 # the bar ending at or after 09:30: out at its close
                px = c[k]
                break
        if px is None:                          # the session ended before 09:30: flat at its last price
            px = c[b - 1]
        mine[d] = (side, ((px - ent) * side * 2.0 - 1.0) * n)
    eng = {}
    for d, g, sd, v in json.load(open(book_json))["on_trades"]:
        eng[int(d)] = (int(sd), float(v))
    both = sorted(set(mine) & set(eng))
    same_side = sum(mine[d][0] == eng[d][0] for d in both)
    same_usd = sum(abs(mine[d][1] - eng[d][1]) < 0.005 for d in both)
    print(f"overnight trades: mine {len(mine)}, engine {len(eng)}, both {len(both)}, same side {same_side}, "
          f"same $ to the cent {same_usd}")
    print("only mine:", [str(np.datetime64(d, 'D')) for d in sorted(set(mine) - set(eng))][:20])
    print("only engine:", [str(np.datetime64(d, 'D')) for d in sorted(set(eng) - set(mine))][:20])
    diff = [(str(np.datetime64(d, 'D')), mine[d], eng[d]) for d in both if abs(mine[d][1] - eng[d][1]) >= 0.005]
    print("differ:", diff[:20])
    tot_m = sum(v for _, v in mine.values())
    tot_e = sum(v for _, v in eng.values())
    print(f"net: mine {tot_m:,.2f} engine {tot_e:,.2f}")
    for y in range(2019, 2027):
        ym = sum(v for d, (_, v) in mine.items() if str(np.datetime64(d, 'D'))[:4] == str(y))
        ye = sum(v for d, (_, v) in eng.items() if str(np.datetime64(d, 'D'))[:4] == str(y))
        print(f"  {y}: mine {ym:10,.2f}  engine {ye:10,.2f}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
