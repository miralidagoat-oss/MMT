#!/usr/bin/env python3
"""Round 55 (PREREG_R55.md): 126 rules driven by non-price information (the options market, CFTC positioning, rates /
credit / the dollar, Bitcoin's weekend move, scheduled flows), on round 40's 1-minute data.

usage: python3 -I r55_nonprice.py NQ_CFD_DIR GOLD_CRUDE_DIR NQ1619_DIR MNQ_DIR CBOE_DIR NONPRICE_DIR OUT_DIR
  CBOE_DIR: VIX_History.csv (round 53's download); NONPRICE_DIR: cboe_VIX3M/VIX9D/VVIX/SKEW.csv, yahoo_TNX/HYG/
  DX-Y.NYB/BTC-USD.json and cot/fut_fin_txt_YYYY.zip, cot/fut_disagg_txt_YYYY.zip (downloaded Dec 14 2026).
"""
import csv
import datetime as dt
import glob
import io
import json
import math
import os
import sys
import zipfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r40_engine as EN  # noqa: E402
import r40_hunt as H  # noqa: E402
from holidays import nth_weekday  # noqa: E402
from r40_hunt import NM, minute  # noqa: E402

DES, TST = ("2011-01-01", "2018-12-31"), ("2019-01-01", "2026-11-13")
HALVES = (("2019-01-01", "2022-12-31"), ("2023-01-01", "2026-11-13"))
MKTS = ("NQ", "ES", "GC", "CL")
S05 = minute("18:05")
DRAWS = 400
EPOCH = dt.date(1970, 1, 1)
FAMN = {"1": "options market", "2": "positioning (CFTC)", "3": "rates, credit, dollar", "4": "Bitcoin weekend",
        "5": "scheduled flows"}


def dnum(d):
    return (d - EPOCH).days


def ddate(n):
    return EPOCH + dt.timedelta(days=int(n))


# ---------------------------------------------------------------- data
def daily_csv(path):
    rows = []
    for r in csv.reader(open(path)):
        if not r or not r[0][:1].isdigit():
            continue
        m_, d_, y_ = (int(x) for x in r[0].split("/"))
        try:
            rows.append((dnum(dt.date(y_, m_, d_)), float(r[-1])))
        except ValueError:
            continue
    rows.sort()
    return np.array([a for a, _ in rows], np.int64), np.array([b for _, b in rows])


def yahoo(path, adj=False):
    r = json.load(open(path))["chart"]["result"][0]
    q = r["indicators"]["adjclose"][0]["adjclose"] if adj else r["indicators"]["quote"][0]["close"]
    out = {}
    for ts, c in zip(r["timestamp"], q):
        if c is not None:
            out[dnum(dt.datetime.fromtimestamp(ts, dt.timezone.utc).date())] = float(c)
    d = np.array(sorted(out), np.int64)
    return d, np.array([out[x] for x in d])


def cot(cot_dir):
    """{code: (report dates, rows)} from the CFTC's futures-only TFF and disaggregated reports"""
    want = {"13874A": "fin", "209742": "fin", "088691": "dis", "067651": "dis"}
    rec = {c: {} for c in want}
    for f in sorted(glob.glob(os.path.join(cot_dir, "*.zip"))):
        kind = "fin" if "fut_fin" in f else "dis"
        z = zipfile.ZipFile(f)
        for r in csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding="latin-1")):
            c = r["CFTC_Contract_Market_Code"].strip()
            if c not in want or want[c] != kind:
                continue
            s = r["As_of_Date_In_Form_YYMMDD"].strip()
            d = dnum(dt.date(2000 + int(s[:2]), int(s[2:4]), int(s[4:6])))
            oi = float(r["Open_Interest_All"])
            if kind == "fin":
                rec[c][d] = dict(lev=(float(r["Lev_Money_Positions_Long_All"]) - float(r["Lev_Money_Positions_Short_All"])) / oi,
                                 am=(float(r["Asset_Mgr_Positions_Long_All"]) - float(r["Asset_Mgr_Positions_Short_All"])) / oi)
            else:
                rec[c][d] = dict(mm=(float(r["M_Money_Positions_Long_All"]) - float(r["M_Money_Positions_Short_All"])) / oi)
    out = {}
    for c, by in rec.items():
        ds = np.array(sorted(by), np.int64)
        out[c] = (ds, [by[d] for d in ds])
    return out


def pct_flags(vals, look, q):
    """for each report: +1 if its value is at or above the (100-q)th percentile of the previous `look` values, -1 if at
    or below the qth, else 0"""
    out = np.zeros(len(vals), np.int64)
    for k in range(look, len(vals)):
        prev = vals[k - look:k]
        if vals[k] >= np.percentile(prev, 100 - q):
            out[k] = 1
        elif vals[k] <= np.percentile(prev, q):
            out[k] = -1
    return out


# ---------------------------------------------------------------- calendar
def third_friday(y, m):
    return nth_weekday(y, m, 4, 3)


def cal_flags(days):
    n = len(days)
    f = {k: np.zeros(n, bool) for k in ("opex", "after", "triple", "roll", "vixexp")}
    for i, x in enumerate(days):
        d = ddate(x)
        tf = third_friday(d.year, d.month)
        f["opex"][i] = tf - dt.timedelta(days=4) <= d <= tf
        f["after"][i] = tf + dt.timedelta(days=3) <= d <= tf + dt.timedelta(days=7)
        f["triple"][i] = f["opex"][i] and d.month in (3, 6, 9, 12)
        for m in (3, 6, 9, 12):
            qt = third_friday(d.year, m)
            if qt - dt.timedelta(days=11) <= d <= qt - dt.timedelta(days=7):
                f["roll"][i] = True
        ny, nm_ = (d.year + 1, 1) if d.month == 12 else (d.year, d.month + 1)
        for (yy, mm) in ((d.year, d.month), (ny, nm_)):
            if third_friday(yy, mm) - dt.timedelta(days=30) == d:
                f["vixexp"][i] = True
    return f


# ---------------------------------------------------------------- rules
def last_before(dates, vals, d):
    j = int(np.searchsorted(dates, d)) - 1
    return (vals[j], j) if j >= 0 else (np.nan, -1)


def build_rules(MK, D):
    """[(family, market, name, side array, window)]; window 'day' or 'session'"""
    rules = []
    wins = ("day", "session")
    vix, vix3m, vix9d, vvix, skew = D["VIX"], D["VIX3M"], D["VIX9D"], D["VVIX"], D["SKEW"]
    for mk in ("ES", "NQ"):
        M = MK[mk]
        n = M.n
        r3, r9, vv, sk_hi, sk_lo = (np.full(n, np.nan) for _ in range(5))
        for i, d in enumerate(M.days):
            a, _ = last_before(*vix, d)
            b, _ = last_before(*vix3m, d)
            c9, _ = last_before(*vix9d, d)
            r3[i] = a / b if b == b and b > 0 else np.nan
            r9[i] = c9 / a if a == a and a > 0 else np.nan
            v, j = last_before(*vvix, d)
            if j >= 1:
                vv[i] = v / vvix[1][j - 1] - 1.0
            s, j = last_before(*skew, d)
            if j >= 252:
                prev = skew[1][j - 252:j]
                sk_hi[i] = float(s > np.percentile(prev, 90))
                sk_lo[i] = float(s < np.percentile(prev, 10))
        for c in (0.80, 0.85, 0.90):
            rules += [("1", mk, f"1a VIX/VIX3M < {c} long {mk} {w}", np.where(r3 < c, 1, 0), w) for w in wins]
        for c in (1.00, 1.05):
            rules += [("1", mk, f"1b VIX/VIX3M > {c} long {mk} {w}", np.where(r3 > c, 1, 0), w) for w in wins]
        for c in (1.00, 1.10):
            rules += [("1", mk, f"1c VIX9D/VIX > {c} long {mk} {w}", np.where(r9 > c, 1, 0), w) for w in wins]
        for c in (0.10, 0.15):
            rules += [("1", mk, f"1d VVIX up {c:.0%} long {mk} {w}", np.where(vv >= c, 1, 0), w) for w in wins]
        rules += [("1", mk, f"1e SKEW > p90 short {mk} {w}", np.where(sk_hi == 1, -1, 0), w) for w in wins]
        rules += [("1", mk, f"1e SKEW < p10 long {mk} {w}", np.where(sk_lo == 1, 1, 0), w) for w in wins]
    # positioning
    C = D["COT"]
    for mk, code, key, look, fam_id, contrarian in (("ES", "13874A", "lev", 156, "2a", True), ("NQ", "209742", "lev", 156, "2a", True),
                                                      ("ES", "13874A", "amchg", 52, "2b", False), ("NQ", "209742", "amchg", 52, "2b", False),
                                                      ("GC", "088691", "mm", 156, "2c", True), ("CL", "067651", "mm", 156, "2c", True)):
        M = MK[mk]
        ds, rows = C[code]
        if key == "amchg":
            vals = np.array([np.nan] + [rows[k]["am"] - rows[k - 1]["am"] for k in range(1, len(rows))])
            vals[0] = 0.0
        else:
            vals = np.array([r_[key] for r_ in rows])
        for q in ((10, 20) if fam_id != "2b" else (20, 10)):
            fl = pct_flags(vals, look, q)
            side = np.zeros(M.n, np.int64)
            for i, d in enumerate(M.days):
                j = int(np.searchsorted(ds, d - 6, side="right")) - 1
                if j >= 0:
                    side[i] = -fl[j] if contrarian else fl[j]
            rules += [("2", mk, f"{fam_id} {key} {q}% {'contrarian' if contrarian else 'with the flow'} {mk} {w}", side, w) for w in wins]
    # rates, credit, dollar
    tnx, hyg, dxy = D["TNX"], D["HYG"], D["DXY"]
    scale = 10.0 if np.median(tnx[1]) > 15 else 1.0
    for mk in ("ES", "NQ", "GC"):
        M = MK[mk]
        ch = np.full(M.n, np.nan)
        for i, d in enumerate(M.days):
            v, j = last_before(*tnx, d)
            if j >= 1:
                ch[i] = (v - tnx[1][j - 1]) / scale * 100.0          # basis points
        for c in (5, 8):
            side = np.where(ch <= -c, 1, np.where(ch >= c, -1, 0))
            rules += [("3", mk, f"3a 10y yield move {c}bp {mk} {w}", side, w) for w in wins]
    for mk in ("ES", "NQ"):
        M = MK[mk]
        rr = np.full(M.n, np.nan)
        for i, d in enumerate(M.days):
            v, j = last_before(*hyg, d)
            if j >= 1:
                rr[i] = v / hyg[1][j - 1] - 1.0
        for c in (0.005, 0.010):
            side = np.where(rr <= -c, -1, np.where(rr >= c, 1, 0))
            rules += [("3", mk, f"3b HYG move {c:.1%} {mk} {w}", side, w) for w in wins]
    for mk in ("GC", "CL"):
        M = MK[mk]
        rr = np.full(M.n, np.nan)
        for i, d in enumerate(M.days):
            v, j = last_before(*dxy, d)
            if j >= 1:
                rr[i] = v / dxy[1][j - 1] - 1.0
        for c in (0.004, 0.007):
            side = np.where(rr >= c, -1, np.where(rr <= -c, 1, 0))
            rules += [("3", mk, f"3c dollar move {c:.1%} {mk} {w}", side, w) for w in wins]
    # Bitcoin's weekend
    bd, bc = D["BTC"]
    bmap = dict(zip(bd.tolist(), bc.tolist()))
    for mk in ("ES", "NQ"):
        M = MK[mk]
        wk = np.full(M.n, np.nan)
        for i, d in enumerate(M.days):
            if ddate(d).weekday() == 0 and (d - 3) in bmap and (d - 1) in bmap:
                wk[i] = bmap[d - 1] / bmap[d - 3] - 1.0
        for c in (0.0, 0.02, 0.04):
            side = np.where((wk > 0) & (wk >= c), 1, np.where((wk < 0) & (wk <= -c), -1, 0))
            rules.append(("4", mk, f"4 Bitcoin weekend {c:.0%} {mk} day", side, "day"))
    # scheduled flows
    for mk in ("ES", "NQ"):
        M = MK[mk]
        f = cal_flags(M.days)
        month = np.array([s[:7] for s in M.iso])
        qend = np.zeros(M.n, bool)
        full_idx = np.flatnonzero(M.full & M.ok)
        for mo in sorted(set(month[full_idx])):
            if int(mo[5:]) in (3, 6, 9, 12):
                ii = full_idx[month[full_idx] == mo]
                qend[ii[-2:]] = True
        for nm, fl, sd in (("5a options-expiration week long", f["opex"], 1), ("5b week after expiration short", f["after"], -1),
                           ("5c triple-witching week long", f["triple"], 1), ("5d roll week long", f["roll"], 1),
                           ("5e VIX expiration day long", f["vixexp"], 1), ("5f quarter-end long", qend, 1)):
            rules += [("5", mk, f"{nm} {mk} {w}", np.where(fl, sd, 0), w) for w in wins]
    return rules


def run_rule(M, side, win, log_n=0):
    S = H._spec(M.n)
    side = np.asarray(side).astype(np.int64)
    msk = (side != 0) & M.ok
    S["etype"][msk] = 0
    S["side"][msk] = side[msk]
    if win == "day":
        S["ja"][:], S["jb"][:], S["jx"][:] = M.d0, M.d0 + 5, M.d1
    else:
        S["ja"][:], S["jb"][:], S["jx"][:] = S05, S05 + 25, NM
    log = np.zeros((log_n, EN.LOGW)) if log_n else H.EMPTY_LOG
    pts, ntr, k = EN.k_single(M.O, M.H, M.L, M.C, M.ok, S["etype"], S["side"], S["ja"], S["jb"], S["up"], S["dn"], 0,
                              S["sd"], S["s_lo"], S["s_hi"], 0.0, S["jx"], M.tick, M.tick, log)
    return pts, ntr, log, k


def plain_checks(MK, D, rules, rng, lines):
    """the signals looked up again with plain loops on 50 random sessions per market"""
    by = {(r[2]): r for r in rules}
    n_chk = 0
    for mk in MKTS:
        M = MK[mk]
        for i in rng.choice(np.flatnonzero(M.ok), 50, replace=False):
            d = int(M.days[i])

            def prev_close(series):
                ds, vs = series
                best = None
                for k in range(len(ds)):
                    if ds[k] < d:
                        best = k
                return best
            if mk in ("ES", "NQ"):
                a, b = prev_close(D["VIX"]), prev_close(D["VIX3M"])
                if a is not None and b is not None:
                    r3 = D["VIX"][1][a] / D["VIX3M"][1][b]
                    want = 1 if r3 < 0.85 else 0
                    got = by[f"1a VIX/VIX3M < 0.85 long {mk} day"][3][i]
                    assert want == got, (mk, d, "1a", want, got)
                    n_chk += 1
                ds, rows = D["COT"]["13874A" if mk == "ES" else "209742"]
                k = None
                for kk in range(len(ds)):
                    if ds[kk] <= d - 6:
                        k = kk
                if k is not None and k >= 156:
                    vals = [r_["lev"] for r_ in rows]
                    prev = sorted(vals[k - 156:k])
                    top = vals[k] >= np.percentile(prev, 80)
                    bot = vals[k] <= np.percentile(prev, 20)
                    want = -1 if top else (1 if bot else 0)
                    got = by[f"2a lev 20% contrarian {mk} day"][3][i]
                    assert want == got, (mk, d, "2a", want, got)
                    n_chk += 1
                t = prev_close(D["TNX"])
                if t is not None and t >= 1:
                    scale = 10.0 if np.median(D["TNX"][1]) > 15 else 1.0
                    bp = (D["TNX"][1][t] - D["TNX"][1][t - 1]) / scale * 100
                    want = 1 if bp <= -5 else (-1 if bp >= 5 else 0)
                    assert want == by[f"3a 10y yield move 5bp {mk} day"][3][i], (mk, d, "3a")
                    n_chk += 1
                dd = ddate(d)
                tf = [x for x in (dt.date(dd.year, dd.month, k_) for k_ in range(1, 29)) if x.weekday() == 4][2]
                want = 1 if (tf - dt.timedelta(days=4)) <= dd <= tf else 0
                assert want == by[f"5a options-expiration week long {mk} day"][3][i], (mk, d, "5a")
                n_chk += 1
                if dd.weekday() == 0:
                    bm = dict(zip(D["BTC"][0].tolist(), D["BTC"][1].tolist()))
                    if (d - 3) in bm and (d - 1) in bm:
                        w_ = bm[d - 1] / bm[d - 3] - 1
                        want = 1 if w_ >= 0.02 else (-1 if w_ <= -0.02 else 0)
                        assert want == by[f"4 Bitcoin weekend 2% {mk} day"][3][i], (mk, d, "4")
                        n_chk += 1
            else:
                x = prev_close(D["DXY"])
                if x is not None and x >= 1:
                    r_ = D["DXY"][1][x] / D["DXY"][1][x - 1] - 1
                    want = -1 if r_ >= 0.004 else (1 if r_ <= -0.004 else 0)
                    assert want == by[f"3c dollar move 0.4% {mk} day"][3][i], (mk, d, "3c")
                    n_chk += 1
    lines.append(f"check: the signals looked up again with plain loops agree on {n_chk} random session-rule pairs (Cboe "
                 f"ratio, COT rank, yield move, dollar move, Bitcoin weekend, expiration week)")


def main(dcfd, dgc, dnq, dmnq, dcboe, dnp, out):
    os.makedirs(out, exist_ok=True)
    MK = H.load_all(dcfd, dgc, dnq, dmnq, markets=MKTS)
    D = dict(VIX=daily_csv(os.path.join(dcboe, "VIX_History.csv")),
             VIX3M=daily_csv(os.path.join(dnp, "cboe_VIX3M.csv")), VIX9D=daily_csv(os.path.join(dnp, "cboe_VIX9D.csv")),
             VVIX=daily_csv(os.path.join(dnp, "cboe_VVIX.csv")), SKEW=daily_csv(os.path.join(dnp, "cboe_SKEW.csv")),
             TNX=yahoo(os.path.join(dnp, "yahoo_TNX.json")), HYG=yahoo(os.path.join(dnp, "yahoo_HYG.json"), adj=True),
             DXY=yahoo(os.path.join(dnp, "yahoo_DX-Y.NYB.json")), BTC=yahoo(os.path.join(dnp, "yahoo_BTC-USD.json")),
             COT=cot(os.path.join(dnp, "cot")))
    lines = ["Round 55 (PREREG_R55.md)", ""]
    for c, (ds, rows) in D["COT"].items():
        gaps = np.diff(ds)
        assert len(ds) > 700 and gaps.max() <= 21 and gaps.min() >= 1, (c, len(ds), gaps.max())
    lines.append("check: COT reports parsed, " + ", ".join(f"{c} {len(ds)} weeks {str(ddate(ds[0]))}-{str(ddate(ds[-1]))}"
                                                             for c, (ds, _) in D["COT"].items()) + "; no gap over 21 days")
    lines.append("check: daily series " + ", ".join(f"{k} {len(v[0])} ({str(ddate(v[0][0]))}-{str(ddate(v[0][-1]))})"
                                                    for k, v in D.items() if k != "COT") +
                 f"; ^TNX read as {'yield x 10' if np.median(D['TNX'][1]) > 15 else 'yield in percent'}")
    rules = build_rules(MK, D)
    assert len(rules) == 126, len(rules)
    rng = np.random.default_rng(55)
    plain_checks(MK, D, rules, rng, lines)
    allday = sorted(set().union(*[set(MK[m].days.tolist()) for m in MKTS]))
    dpos = {d: i for i, d in enumerate(allday)}
    iso = np.array([str(ddate(d)) for d in allday])
    V, MS = np.zeros((len(rules), len(allday))), np.zeros((len(rules), len(allday)), bool)
    for k_, (fam, mk, nm, side, win) in enumerate(rules):
        M = MK[mk]
        pts, ntr, _, _ = run_rule(M, side, win)
        u = H.per_session(M, pts, ntr)[1]
        idx = np.array([dpos[int(d)] for d in M.days])
        V[k_, idx[M.ok]] = u[M.ok]
        MS[k_, idx[M.ok]] = True

    def trow(mask):
        n = mask.sum(axis=1)
        s1 = (V * mask).sum(axis=1)
        s2 = (V * V * mask).sum(axis=1)
        var = (s2 - s1 * s1 / n) / (n - 1)
        return np.where(var > 1e-18, (s1 / n) / np.sqrt(np.maximum(var, 1e-300)) * np.sqrt(n), 0.0)
    dm = (iso >= DES[0]) & (iso <= DES[1])
    MD = MS & dm[None, :]
    tD = trow(MD)
    for k_ in range(len(rules)):
        assert abs(H.tstat(V[k_][MD[k_]]) - tD[k_]) < 1e-6, rules[k_][2]
    Vd = V * MD
    s2 = (Vd * Vd).sum(axis=1)
    n_ = MD.sum(axis=1)
    SG = rng.choice([-1.0, 1.0], size=(len(allday), DRAWS))
    S1 = Vd @ SG
    var = (s2[:, None] - S1 * S1 / n_[:, None]) / (n_[:, None] - 1)
    tmax = np.max(np.where(var > 1e-18, (S1 / n_[:, None]) / np.sqrt(np.maximum(var, 1e-300)) * np.sqrt(n_[:, None]), 0.0), axis=0)
    guard = max(3.0, float(np.percentile(tmax, 95)))
    lines.append(f"luck filter: t >= 3.0 and above the random-sign maximum's 95th percentile ({np.percentile(tmax, 95):.2f}) "
                 f"-> {guard:.2f}; {len(rules)} rules; design t >= 2: {int((tD >= 2).sum())}, best {tD.max():+.2f}")
    masks = {p: MS & ((iso >= p[0]) & (iso <= p[1]))[None, :] for p in (TST,) + HALVES}
    tT = trow(masks[TST])
    sH = {p: (V * masks[p]).sum(axis=1) for p in HALVES}
    lines.append("")
    lines.append("Each family's three best design rules (design t; test t; 2019-22 / 2023-26 sums in ADR units) - information:")
    best_of = set()
    for fam in "12345":
        ks = sorted([k_ for k_ in range(len(rules)) if rules[k_][0] == fam], key=lambda k_: -tD[k_])
        best_of.add(ks[0])
        lines.append(f"  {fam}. {FAMN[fam]} ({len(ks)} rules):")
        for k_ in ks[:3]:
            lines.append(f"     {rules[k_][2]}: {tD[k_]:+.2f}; {tT[k_]:+.2f}; {sH[HALVES[0]][k_]:+.1f} / {sH[HALVES[1]][k_]:+.1f}")
    surv = [k_ for k_ in np.argsort(-tD) if tD[k_] >= guard]
    nchk = 0
    for k_ in set(int(z) for z in surv) | best_of:
        fam, mk, nm, side, win = rules[k_]
        M = MK[mk]
        pts, ntr, log, kk = run_rule(M, side, win, log_n=200000)
        assert kk < log.shape[0]
        nchk += EN.check_log(M, log, kk, M.tick)
    lines.append(f"check: {nchk:,} trades of each family's best rule and every survivor walked again by round 40's exit rule")
    lines.append("")
    if not surv:
        lines.append("decision: no rule passes the luck filter on 2011-18 -> nothing is tested; the round ends")
    else:
        passed = []
        lines.append(f"{len(surv)} rule(s) pass the luck filter; the test, once:")
        for k_ in surv:
            ok = tT[k_] >= 2.0 and sH[HALVES[0]][k_] > 0 and sH[HALVES[1]][k_] > 0
            passed += [rules[k_][2]] if ok else []
            lines.append(f"  {rules[k_][2]}: design {tD[k_]:+.2f}; test {tT[k_]:+.2f}; halves {sH[HALVES[0]][k_]:+.1f} / "
                         f"{sH[HALVES[1]][k_]:+.1f} -> {'PASSES' if ok else 'fails'}")
        lines.append("decision: " + ("PASS: " + "; ".join(passed) + " -> step 2 in a new round" if passed else "none passes the test"))
    with open(os.path.join(out, "rules.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["family", "market", "rule", "design_t", "test_t", "sum_2019_22", "sum_2023_26", "design_sessions_traded"])
        for k_ in np.argsort(-tD):
            fam, mk, nm, side, win = rules[k_]
            w.writerow([FAMN[fam], mk, nm, f"{tD[k_]:.3f}", f"{tT[k_]:.3f}", f"{sH[HALVES[0]][k_]:.2f}", f"{sH[HALVES[1]][k_]:.2f}",
                        int(((V[k_] != 0) & MD[k_]).sum())])
    txt = "\n".join(lines) + "\n"
    open(os.path.join(out, "decision.txt"), "w").write(txt)
    print(txt, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:8])
