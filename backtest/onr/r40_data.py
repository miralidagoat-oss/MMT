#!/usr/bin/env python3
"""Round 40 (PREREG_R40.md) data: per-market 1-minute session matrices, 18:00 to 16:40 New York time.

usage: python3 -I r40_data.py check NQ_CFD_DIR GOLD_CRUDE_DIR NQ1619_DIR MNQ_DIR ES_DIR [OUT_DIR]
  NQ_CFD_DIR: NSXUSD.npz and SPXUSD.npz (HistData CFDs, New York wall clock, repaired as in prep_data.py / fill_spx.py)
  GOLD_CRUDE_DIR: XAUUSD.npz and WTIUSD.npz (prep_r5.py: gold x5, crude x50, so one point = $2 per micro)
  NQ1619_DIR: NQFUT_1m.npz (real NQ futures, 1-minute, Dec 2016 - Jun 2019)
  MNQ_DIR: NQFUT_V.npz (your MNQ file, 5-minute, Dec 2019 - Nov 2026); ES_DIR: SPFUT_raw.npz (ES futures, 5-minute)
"""
import os
import sys

import numpy as np

NM = 1360                                 # minutes 18:00 -> 16:39 (out by 16:40; Lucid closes everything at 16:45)
MARKETS = {
    # name: file, $ a point, tick, commission a round turn (Lucid's list), day session (minutes after 18:00)
    "NQ": dict(file="NSXUSD.npz", pv=2.0, tick=0.25, comm=1.00, day=(930, 1320), dirk="cfd"),
    "ES": dict(file="SPXUSD.npz", pv=5.0, tick=0.25, comm=1.00, day=(930, 1320), dirk="cfd"),
    "GC": dict(file="XAUUSD.npz", pv=2.0, tick=0.50, comm=1.60, day=(860, 1170), dirk="gc"),
    "CL": dict(file="WTIUSD.npz", pv=2.0, tick=0.50, comm=1.00, day=(900, 1230), dirk="gc"),
    # stage 2 (r40_fx_prep.py): Lucid's full-size currency futures and micro silver; day = the old pit hours
    "6E": dict(file="6E.npz", pv=125000.0, tick=0.00005, comm=4.80, day=(860, 1260), dirk="fx"),
    "6J": dict(file="6J.npz", pv=12500000.0, tick=0.0000005, comm=4.80, day=(860, 1260), dirk="fx"),
    "6B": dict(file="6B.npz", pv=62500.0, tick=0.0001, comm=4.80, day=(860, 1260), dirk="fx"),
    "6A": dict(file="6A.npz", pv=100000.0, tick=0.00005, comm=4.80, day=(860, 1260), dirk="fx"),
    "6C": dict(file="6C.npz", pv=100000.0, tick=0.00005, comm=4.80, day=(860, 1260), dirk="fx"),
    "6S": dict(file="6S.npz", pv=125000.0, tick=0.00005, comm=4.80, day=(860, 1260), dirk="fx"),
    "SIL": dict(file="SIL.npz", pv=1000.0, tick=0.005, comm=3.20, day=(865, 1165), dirk="fx"),
}
FIRST, LAST = "2010-11-15", "2026-11-13"


def sess_cols(t):
    """Minutes after 18:00 and the session's day number (a bar from 18:00 on belongs to the next calendar day)."""
    t = np.asarray(t, np.int64)
    return ((t % 1440) - 1080) % 1440, (t + 360) // 1440


def mismatch_days():
    """Session day numbers inside the US/EU daylight-saving mismatch weeks (2nd Sunday of March -> last Sunday of
    March; last Sunday of October -> 1st Sunday of November), 2019 on (prep_data.py: before 2019 the labels are right)."""
    import datetime as dt

    def nth_sunday(y, mo, k):
        d = dt.date(y, mo, 1)
        return d + dt.timedelta(days=(6 - d.weekday()) % 7) + dt.timedelta(weeks=k - 1)

    def last_sunday(y, mo):
        d = dt.date(y, mo + 1, 1) - dt.timedelta(days=1)
        return d - dt.timedelta(days=(d.weekday() + 1) % 7)
    out = set()
    for y in range(2019, 2027):
        for a, b in ((nth_sunday(y, 3, 2), last_sunday(y, 3)), (last_sunday(y, 10), nth_sunday(y, 11, 1))):
            d = a
            while d <= b:
                out.add((d - dt.date(1970, 1, 1)).days + 1)       # the session that opens that evening is dated the next day
                d += dt.timedelta(days=1)
    return out


def nq_repairs(cfd_dir, nq1619_dir, mnq_dir):
    """The Nasdaq CFD's sessions in the mismatch weeks, 2019 on, compared with real futures (NQ 1-minute to Jun 2019,
    your MNQ file after): each session keeps its labels or moves +60 minutes, whichever matches the futures' 5-minute
    day-session moves (correlation >= 0.9); a session matching neither, or with under 30 bars to compare, is dropped.
    Returns ({day: shift}, set of dropped days, rows for the record)."""
    zc = np.load(os.path.join(cfd_dir, "NSXUSD.npz"))
    refs = [np.load(os.path.join(nq1619_dir, "NQFUT_1m.npz")), np.load(os.path.join(mnq_dir, "NQFUT_V.npz"))]
    t, c = zc["t"].astype(np.int64), zc["c"]
    _, day = sess_cols(t)
    shift, drop, rows = {}, set(), []
    fut = [(_five(r["t"], r["c"]), int(r["t"][0]), int(r["t"][-1])) for r in refs]
    for d in sorted(mismatch_days()):
        sel = day == d
        if not sel.any():
            continue
        best = None
        for sh in (0, 60):
            a = _five(t[sel] + sh, c[sel])
            for b, lo, hi in fut:
                keys = sorted(k for k in a if k in b)
                ra, rb = [], []
                for k0, k1 in zip(keys[:-1], keys[1:]):
                    m = ((k1 % 1440) - 1080) % 1440
                    if k1 - k0 == 5 and 930 < m <= 1320:
                        ra.append(np.log(a[k1] / a[k0]))
                        rb.append(np.log(b[k1] / b[k0]))
                if len(ra) >= 30:
                    r = float(np.corrcoef(ra, rb)[0, 1])
                    if best is None or r > best[1]:
                        best = (sh, r, len(ra))
        iso = str(np.datetime64(int(d), "D"))
        if best is None or best[1] < 0.9:
            drop.add(d)
            rows.append((iso, "dropped", "" if best is None else f"{best[1]:.3f}"))
        else:
            if best[0]:
                shift[d] = best[0]
            rows.append((iso, f"+{best[0]} min", f"{best[1]:.3f}"))
    return shift, drop, rows


class Market:
    def __init__(self, name, dd, repair=None):
        m = MARKETS[name]
        self.name, self.pv, self.tick, self.comm = name, m["pv"], m["tick"], m["comm"]
        self.d0, self.d1 = m["day"]
        z = np.load(os.path.join(dd, m["file"]))
        t, o, h, l, c = (z[k] for k in ("t", "o", "h", "l", "c"))
        t = t.astype(np.int64)
        self.dropped = set()
        if repair is not None:                                            # (shift by session day, dropped days)
            _, day0 = sess_cols(t)
            add = np.array([repair[0].get(int(x), 0) for x in day0], np.int64)
            t = t + add
            order = np.argsort(t, kind="stable")
            t, o, h, l, c = (a[order] for a in (t, o, h, l, c))
            self.dropped = set(repair[1])
        s, day = sess_cols(t)
        keep = s < NM
        t, o, h, l, c, s, day = (a[keep] for a in (t, o, h, l, c, s, day))
        lo = np.datetime64(FIRST, "D").astype(np.int64)
        hi = np.datetime64(LAST, "D").astype(np.int64)
        keep = (day >= lo) & (day <= hi)
        t, o, h, l, c, s, day = (a[keep] for a in (t, o, h, l, c, s, day))
        ids = np.unique(day)
        si = np.searchsorted(ids, day)
        n = len(ids)
        cnt = np.zeros((n, NM), np.int32)
        np.add.at(cnt, (si, s), 1)
        assert cnt.max() == 1, f"{name}: two bars on one minute"
        self.O, self.H, self.L, self.C = (np.full((n, NM), np.nan, np.float64) for _ in range(4))
        for M, a in ((self.O, o), (self.H, h), (self.L, l), (self.C, c)):
            M[si, s] = a
        self.days = ids.astype(np.int64)
        self.n = n
        self.iso = np.array([str(np.datetime64(int(d), "D")) for d in ids])
        self.year = np.array([int(x[:4]) for x in self.iso])
        self.wday = (self.days + 3) % 7                                   # 0 = Monday
        dayok = np.isfinite(self.C[:, self.d0:self.d1])
        self.full = dayok.mean(axis=1) >= 0.80                            # day session at least 80% complete
        self.dopen = np.full(n, np.nan)
        self.dclose = np.full(n, np.nan)
        self.dhigh = np.full(n, np.nan)
        self.dlow = np.full(n, np.nan)
        for i in np.flatnonzero(self.full):
            js = np.flatnonzero(dayok[i]) + self.d0
            self.dopen[i], self.dclose[i] = self.O[i, js[0]], self.C[i, js[-1]]
            self.dhigh[i], self.dlow[i] = np.nanmax(self.H[i, js]), np.nanmin(self.L[i, js])
        rng = self.dhigh - self.dlow
        self.adr = np.full(n, np.nan)                                      # mean day range of the 14 previous full sessions
        self.prev = np.full(n, -1, np.int64)                               # the previous full session
        hist, last = [], -1
        for i in range(n):
            self.prev[i] = last
            if len(hist) >= 14:
                self.adr[i] = float(np.mean(hist[-14:]))
            if self.full[i]:
                hist.append(rng[i])
                last = i
        self.pc = np.array([self.dclose[p] if p >= 0 else np.nan for p in self.prev])
        self.ph = np.array([self.dhigh[p] if p >= 0 else np.nan for p in self.prev])
        self.pl = np.array([self.dlow[p] if p >= 0 else np.nan for p in self.prev])
        self.ok = self.full & np.isfinite(self.adr) & (self.prev >= 0)   # sessions a strategy may trade
        if self.dropped:
            self.ok &= ~np.isin(self.days, np.array(sorted(self.dropped), np.int64))


def bars(M, tf):
    """tf-minute bars built from the 1-minute matrices: (O, H, L, C) of shape (n, NM // tf), each bar from the 1-minute
    bars it holds (NaN when it holds none). Bar k covers minutes k*tf .. k*tf + tf - 1."""
    n, k = M.n, NM // tf
    sh = (n, k, tf)
    O = M.O[:, :k * tf].reshape(sh)
    H = M.H[:, :k * tf].reshape(sh)
    L = M.L[:, :k * tf].reshape(sh)
    C = M.C[:, :k * tf].reshape(sh)
    have = np.isfinite(C)
    anyb = have.any(axis=2)
    first = np.argmax(have, axis=2)
    last = tf - 1 - np.argmax(have[:, :, ::-1], axis=2)
    ii, jj = np.indices((n, k))
    Ob = np.where(anyb, O[ii, jj, first], np.nan)
    Cb = np.where(anyb, C[ii, jj, last], np.nan)
    with np.errstate(all="ignore"):
        Hb = np.where(anyb, np.nanmax(np.where(have, H, -np.inf), axis=2), np.nan)
        Lb = np.where(anyb, np.nanmin(np.where(have, L, np.inf), axis=2), np.nan)
    return Ob, Hb, Lb, Cb


def _five(t, c):
    """5-minute closes keyed by the bar's end minute (minutes since 1970, New York wall clock)."""
    b = (np.asarray(t, np.int64) // 5) * 5
    idx = np.flatnonzero(np.r_[b[1:] != b[:-1], True])
    return dict(zip((b[idx] + 5).tolist(), np.asarray(c)[idx].tolist()))


def corr_check(cfd_t, cfd_c, fut_t, fut_c, lo, hi, d0, d1):
    """Correlation of 5-minute returns inside the day session where both files have both bars."""
    a, b = _five(cfd_t, cfd_c), _five(fut_t, fut_c)
    keys = sorted(k for k in a if k in b and lo <= k < hi)
    ra, rb = [], []
    for k0, k1 in zip(keys[:-1], keys[1:]):
        m = ((k1 % 1440) - 1080) % 1440
        if k1 - k0 == 5 and d0 < m <= d1:
            ra.append(np.log(a[k1] / a[k0]))
            rb.append(np.log(b[k1] / b[k0]))
    ra, rb = np.array(ra), np.array(rb)
    return float(np.corrcoef(ra, rb)[0, 1]), len(ra)


def check(dcfd, dgc, dnq, dmnq, des, out_dir=None):
    dirs = {"cfd": dcfd, "gc": dgc}
    out = []
    rep = nq_repairs(dcfd, dnq, dmnq)
    nsh = sum(1 for r in rep[2] if r[1] == "+60 min")
    out.append(f"repair (Nasdaq CFD, mismatch weeks 2019-26): {len(rep[2])} sessions compared with real futures; {nsh} moved "
               f"+60 minutes, {len(rep[1])} dropped, the rest kept as labelled")
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "nq_cfd_repairs.csv"), "w") as fh:
            fh.write("session,action,correlation\n" + "".join(f"{a},{b},{c}\n" for a, b, c in rep[2]))
    for name in MARKETS:
        M = Market(name, dirs[MARKETS[name]["dirk"]], repair=rep if name == "NQ" else None)
        des_ = M.iso[M.ok]
        out.append(f"{name}: {M.n} sessions {M.iso[0]} to {M.iso[-1]}, {int(M.full.sum())} with a full day session, "
                   f"{int(M.ok.sum())} tradable ({des_[0]} on); median ADR {np.nanmedian(M.adr):.2f} points "
                   f"(${np.nanmedian(M.adr) * M.pv:,.0f} a micro); every bar on its own minute")
        # the bar builder against a plain loop on 3 sessions
        for tf in (5, 60):
            Ob, Hb, Lb, Cb = bars(M, tf)
            for i in np.flatnonzero(M.ok)[[0, len(np.flatnonzero(M.ok)) // 2, -1]]:
                for k in range(NM // tf):
                    seg = range(k * tf, k * tf + tf)
                    js = [j for j in seg if M.C[i, j] == M.C[i, j]]
                    if not js:
                        assert Ob[i, k] != Ob[i, k]
                        continue
                    assert Ob[i, k] == M.O[i, js[0]] and Cb[i, k] == M.C[i, js[-1]]
                    assert Hb[i, k] == max(M.H[i, j] for j in js) and Lb[i, k] == min(M.L[i, j] for j in js)
    zc = np.load(os.path.join(dcfd, "NSXUSD.npz"))
    zs = np.load(os.path.join(dcfd, "SPXUSD.npz"))
    z1 = np.load(os.path.join(dnq, "NQFUT_1m.npz"))
    zm = np.load(os.path.join(dmnq, "NQFUT_V.npz"))
    ze = np.load(os.path.join(des, "SPFUT_raw.npz"))
    d = lambda s: int(np.datetime64(s, "m").astype(np.int64))  # noqa: E731
    for lab, (a, b, lo, hi) in {"NQ CFD vs NQ futures (1-minute file), 2017-19": (zc, z1, d("2017-01-03T00:00"), d("2019-06-28T00:00")),
                                "NQ CFD vs your MNQ file, 2019-26": (zc, zm, d("2019-12-02T00:00"), d("2026-11-13T00:00")),
                                "S&P CFD vs ES futures, 2019-26": (zs, ze, d("2019-12-02T00:00"), d("2026-11-13T00:00"))}.items():
        r, k = corr_check(a["t"], a["c"], b["t"], b["c"], lo, hi, 930, 1320)
        out.append(f"check: {lab}: 5-minute returns in the day session correlate {r:.4f} over {k:,} bars")
    # the repaired Nasdaq CFD against your MNQ file, by year
    t2 = zc["t"].astype(np.int64)
    _, day0 = sess_cols(t2)
    t2 = t2 + np.array([rep[0].get(int(x), 0) for x in day0], np.int64)
    keep = ~np.isin(day0, np.array(sorted(rep[1]), np.int64))
    o2 = np.argsort(t2[keep], kind="stable")
    tt, cc = t2[keep][o2], zc["c"][keep][o2]
    yr = []
    for y in range(2020, 2027):
        r, k = corr_check(tt, cc, zm["t"], zm["c"], d(f"{y}-01-01T00:00"), d(f"{y + 1}-01-01T00:00"), 930, 1320)
        yr.append(f"{y} {r:.4f}")
    out.append("check: the repaired Nasdaq CFD vs your MNQ file by year: " + ", ".join(yr))
    print("\n".join(out), flush=True)
    if out_dir:
        open(os.path.join(out_dir, "data_checks.txt"), "w").write("\n".join(out) + "\n")
    return out


if __name__ == "__main__":
    if sys.argv[1] == "check":
        check(*sys.argv[2:8])
