#!/usr/bin/env python3
"""Round 11 (PREREG_R11.md): the volatility envelope, tested as pre-registered.

The user's framework: implied volatility (Cboe's VXN) for the size of the day's move, a time-of-day variance profile to
spread it over the session, and a drift for direction; together an envelope for any window of the session and a
standardized displacement z = (ln(P_b / P_a) - drift) / envelope.

usage: ONR_OD_K=0.05 python3 -I env_test.py DATA_DIR VXN_CSV OUT_DIR
  DATA_DIR holds NQFUT_V.npz, NQFUT.npz and SPXUSD.npz (the user's original MNQ file, README "Your original MNQ file").
  VXN_CSV is Cboe's VXN_History.csv (https://cdn.cboe.com/api/global/us_indices/daily_prices/VXN_History.csv).

Halves: A (tuning) every session before Dec 1 2022; B (hold-out) Dec 1 2022 - Nov 20 2026. Every constant is fitted on A.
  H1 scale    VXN against the indicator's ADR and the last 21 sessions' realized variance, as forecasts of each window's
              realized variance (QLIKE, Diebold-Mariano with Newey-West 10 lags)
  H2 profile  the time-of-day profile against a flat one: RMS of z at 10:00 ... 15:30 from 09:30
  H3 drift    a constant, the last 20 sessions' mean, the indicator's own call: squared standardized error
  H4 context  z over the night, 09:30-10:00 and 09:30-12:00 against the standardized rest of the session (White SE)
  H5 trading  (a) the drive trigger on the envelope, frequency-matched on A; (b) VXN as the scale everywhere (every
              rule's ADR replaced by k x sigma_day x the last close, level-matched on A). Measures: the evaluation trade
              at a fresh Lucid 25K bracket; Lucid 25K and 50K evaluations (40% rule) from every session, passes per 100
              sessions of one slot; a fresh Lucid Flex 25K / 50K funded account's day on every session
Writes profile.csv, h1_scale.csv, h2_profile.csv, h3_drift.csv, h4_context.csv, h4_buckets.csv, h5_trading.csv and
h5_drive_days.csv to OUT_DIR. Every check below is asserted before anything is written."""
import csv
import datetime as dt
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import account as A  # noqa: E402
import engine as E  # noqa: E402
import research4 as R4  # noqa: E402
import research7 as R7  # noqa: E402
import topstep_sim as T  # noqa: E402
from holidays import half_day  # noqa: E402

FD, VXN_CSV, OUT = sys.argv[1:4]
assert E.OD_K == 0.05, "run with ONR_OD_K=0.05 (the indicator's drive setting)"
SPLIT = dt.date(2022, 12, 1)
NWL = 10
EPOCH = dt.date(1970, 1, 1)
erfc_p = lambda t: math.erfc(abs(t) / math.sqrt(2.0))  # noqa: E731  two-sided normal p


def slot(hhmm):
    """5-minute slot of the bar that STARTS at ET hhmm (slot 0 = 18:00)."""
    h, m = divmod(hhmm, 100)
    return ((h * 60 + m - 1080) % 1440) // 5


def clock(sl):
    m = (sl * 5 + 1080) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


print("loading", flush=True)
D = R7.load(FD)
S = D.S
n, NS = D.n, R7.NS
days = D.days.astype(np.int64)
date = list(D.date)
hB = np.array([d >= SPLIT for d in date])
hA = ~hB
idx = {int(d): i for i, d in enumerate(days)}
assert set(S.S) == set(idx)
C = D.C
LC = np.log(C)
full13 = np.array([S.rth.get(int(d), {}).get("nb", 0) >= 13 for d in days])

# ------------------------------------------------------------------ VXN: the last close dated before the session
vd, vc = [], []
with open(VXN_CSV) as f:
    for row in csv.DictReader(f):
        mo, da, yr = map(int, row["DATE"].split("/"))
        vd.append((dt.date(yr, mo, da) - EPOCH).days)
        vc.append(float(row["CLOSE"]))
vd, vc = np.array(vd), np.array(vc)
o_ = np.argsort(vd)
vd, vc = vd[o_], vc[o_]
assert np.all(np.diff(vd) > 0) and np.all(vc > 0)
jv = np.searchsorted(vd, days, "left") - 1
assert np.all(jv >= 0)
vx = vc[jv]
vxdate = vd[jv]
sig2 = (vx / 100.0) ** 2 / 252.0                    # sigma_day^2, log-return units

# ------------------------------------------------------------------ closes, close-to-close variance, the profile
lastc = np.array([C[i][np.isfinite(C[i])][-1] if np.isfinite(C[i]).any() else np.nan for i in range(n)])
P = np.r_[np.nan, lastc[:-1]]                       # the last close before the session
R2 = np.full((n, NS), np.nan)
for i in range(1, n):
    js = np.flatnonzero(np.isfinite(C[i]))
    if len(js) == 0 or not np.isfinite(P[i]):
        continue
    lc = LC[i, js]
    R2[i, js] = (lc - np.r_[math.log(P[i]), lc[:-1]]) ** 2
has = np.isfinite(R2).any(axis=1)
rvcc = np.where(has, np.nansum(np.where(np.isfinite(R2), R2, 0.0), axis=1), np.nan)
ccr = np.log(lastc / P)                             # close-to-close log return


def profile(mask):
    m = mask & has
    num = np.nansum(np.where(np.isfinite(R2[m]), R2[m], 0.0), axis=0)
    return num / num.sum()


w = profile(hA)                                     # half A: the profile every test uses
wB = profile(hB)                                    # reported
W = np.r_[0.0, np.cumsum(w)]                        # W[j] = share before slot j


def dW(a, b):
    return W[b] - W[a]


# ------------------------------------------------------------------ windows (bars a .. b-1; P_a = close of bar a-1)
WIN = dict(ON=(slot(1810), slot(930), False), OPEN=(slot(930), slot(1000), False),
           DRIVE=(slot(935), slot(1600), True), RTH=(slot(930), slot(1600), True),
           REST10=(slot(1000), slot(1600), True), AM=(slot(930), slot(1200), True), PM=(slot(1200), slot(1600), True))


def window(a, b, full):
    r, rv = np.full(n, np.nan), np.full(n, np.nan)
    for i in range(n):
        if full and not full13[i]:
            continue
        if not (np.isfinite(C[i, a - 1]) and np.isfinite(C[i, b - 1])):
            continue
        seg = LC[i, a - 1:b]
        seg = seg[np.isfinite(seg)]
        r[i] = seg[-1] - seg[0]
        rv[i] = np.sum(np.diff(seg) ** 2)
    return r, rv


RW = {k: window(*v) for k, v in WIN.items()}

# ------------------------------------------------------------------ checks 1-3: a second way on the raw bars; look-ahead
print("check: windows, close-to-close variance and the profile a second way (pandas on the raw bars)", flush=True)
z = np.load(os.path.join(FD, "NQFUT_V.npz"))
bars = pd.DataFrame({"t": z["t"].astype(np.int64), "c": z["c"].astype(float)}).sort_values("t").reset_index(drop=True)
bars["sid"] = (bars.t + 360) // 1440
bars["s"] = ((bars.t % 1440) - 1080) % 1440
bars["lc"] = np.log(bars.c)
rth_b = bars[(bars.s >= 930) & (bars.s < 1320)]
nb = rth_b.groupby("sid")["t"].apply(lambda x: (x // 30).nunique())
full_pd = {int(k): v >= 13 for k, v in nb.items()}
for name, (a, b, full) in WIN.items():
    a_m, b_m = a * 5, b * 5
    sel = bars[(bars.s >= a_m - 5) & (bars.s < b_m)].copy()
    g = sel.groupby("sid")
    ok = (g.s.min() == a_m - 5) & (g.s.max() == b_m - 5)
    sel["dl"] = g.lc.diff()
    rv2 = sel.groupby("sid").dl.apply(lambda x: float(np.sum(x.dropna() ** 2)))
    r2 = g.lc.last() - g.lc.first()
    r_ref, rv_ref = np.full(n, np.nan), np.full(n, np.nan)
    for sid in ok.index[ok.values]:
        i = idx.get(int(sid))
        if i is None or (full and not full_pd.get(int(sid), False)):
            continue
        r_ref[i], rv_ref[i] = r2[sid], rv2[sid]
    r, rv = RW[name]
    assert np.array_equal(np.isfinite(r), np.isfinite(r_ref)), name
    f_ = np.isfinite(r)
    assert np.allclose(r[f_], r_ref[f_], rtol=0, atol=1e-12) and np.allclose(rv[f_], rv_ref[f_], rtol=1e-10, atol=1e-15), name
    print(f"   {name:6s} {clock(a - 1)} -> {clock(b - 1)} close: {f_.sum()} sessions agree", flush=True)
bars["r2"] = bars.lc.diff() ** 2                    # each bar from the bar before it: close to close across sessions
bars["i"] = bars.sid.map(idx)
cc_ref = bars[bars.i >= 1].groupby("i").r2.sum()
f_ = np.isfinite(rvcc)
assert set(np.flatnonzero(f_)) == set(cc_ref.index) and np.allclose(rvcc[cc_ref.index.values], cc_ref.values, rtol=1e-10)
for lab, mk, ww in (("A", hA, w), ("B", hB, wB)):
    sub = bars[(bars.i >= 1).values & mk[bars.i.values.astype(int)]]
    sh = sub.groupby(sub.s // 5).r2.sum()
    ref = np.zeros(NS)
    ref[sh.index.values.astype(int)] = sh.values
    assert np.allclose(ref / ref.sum(), ww, rtol=1e-9, atol=1e-15), lab
print(f"   close-to-close variance: {f_.sum()} sessions agree; the profile (half A and half B) agrees", flush=True)
assert np.all(vxdate < days), "a VXN close dated on or after its session"
t_raw = D.raw[0]
sid_raw = (t_raw + 360) // 1440
for i in range(1, n):                               # P comes from bars before the session's first bar
    assert t_raw[sid_raw == days[i - 1]].max() < t_raw[sid_raw == days[i]].min()
print(f"   no look-ahead: every session's VXN close is dated before it (latest gap {int((days - vxdate).max())} days); "
      "the last close is the previous session's", flush=True)


# ------------------------------------------------------------------ statistics, two ways
def nw_se(d, L=NWL):
    e = d - d.mean()
    T_ = len(e)
    v = e @ e / T_ + 2 * sum((1 - l / (L + 1)) * (e[l:] @ e[:-l]) / T_ for l in range(1, L + 1))
    return math.sqrt(v / T_)


def nw_se_loop(d, L=NWL):
    T_ = len(d)
    mu = sum(d) / T_
    e = [x - mu for x in d]
    v = sum(x * x for x in e) / T_
    for l in range(1, L + 1):
        g = 0.0
        for t in range(l, T_):
            g += e[t] * e[t - l]
        v += 2 * (1 - l / (L + 1)) * g / T_
    return math.sqrt(v / T_)


def dm(d):
    m, se = d.mean(), nw_se(d)
    assert abs(se - nw_se_loop(list(d))) <= 1e-9 * se
    return m, m / se, erfc_p(m / se)


def ols_white(x, y):
    xm = x - x.mean()
    sxx = xm @ xm
    b = xm @ (y - y.mean()) / sxx
    a = y.mean() - b * x.mean()
    e = y - a - b * x
    se = math.sqrt(np.sum(xm ** 2 * e ** 2) / sxx ** 2)
    # the same by plain loops
    N_ = len(x)
    mx, my = sum(x) / N_, sum(y) / N_
    sxx2 = sum((xi - mx) ** 2 for xi in x)
    b2 = sum((xi - mx) * (yi - my) for xi, yi in zip(x, y)) / sxx2
    a2 = my - b2 * mx
    se2 = math.sqrt(sum(((xi - mx) * (yi - a2 - b2 * xi)) ** 2 for xi, yi in zip(x, y)) / sxx2 ** 2)
    assert abs(b - b2) <= 1e-9 * max(1, abs(b)) and abs(se - se2) <= 1e-9 * se
    return b, b / se, erfc_p(b / se), a


# ------------------------------------------------------------------ predictors and the IV envelope per window
adr = D.adr
rv21 = np.full(n, np.nan)
m20 = np.full(n, np.nan)
for i in range(21, n):
    x = rvcc[i - 21:i]
    if np.all(np.isfinite(x)):
        rv21[i] = x.mean()
for i in range(20, n):
    x = ccr[i - 20:i]
    if np.all(np.isfinite(x)):
        m20[i] = x.mean()
base_ok = np.isfinite(sig2) & np.isfinite(adr) & np.isfinite(rv21) & np.isfinite(P)
PRED = {"IV": None, "ADR": (adr / P) ** 2, "RV21": rv21}
KIV = {}                                            # QLIKE constant of the IV envelope per window (half A, RV proxy)
for name, (a, b, _) in WIN.items():
    r, rv = RW[name]
    m = base_ok & np.isfinite(rv) & hA
    KIV[name] = np.mean(rv[m] / (sig2[m] * dW(a, b)))


def sigma(name):
    a, b, _ = WIN[name]
    return np.sqrt(KIV[name] * sig2 * dW(a, b))


rows_h1 = []
print("\nH1 scale: QLIKE (lower is better) and Diebold-Mariano, ADR or RV21 minus IV", flush=True)
for name in ("ON", "OPEN", "DRIVE", "RTH"):
    a, b, _ = WIN[name]
    r, rv = RW[name]
    for proxy, x in (("RV", rv), ("r2", r ** 2)):
        m = base_ok & np.isfinite(x)
        L = {}
        for pn in PRED:
            bb = sig2 * dW(a, b) if pn == "IV" else PRED[pn]
            k = np.mean(x[m & hA] / bb[m & hA])
            h = k * bb
            L[pn] = (x / h + np.log(h), k)
        for half, hm in (("A", hA), ("B", hB)):
            mm = m & hm
            row = dict(window=name, proxy=proxy, half=half, n=int(mm.sum()),
                       **{f"loss_{pn}": float(np.mean(L[pn][0][mm])) for pn in PRED},
                       **{f"k_{pn}": float(L[pn][1]) for pn in PRED})
            for pn in ("ADR", "RV21"):
                mu, t, p = dm(L[pn][0][mm] - L["IV"][0][mm])
                row.update({f"dm_{pn}_minus_IV": float(mu), f"t_{pn}": float(t), f"p_{pn}": float(p)})
            rows_h1.append(row)
            print(f"   {name:5s} {proxy:2s} half {half} n={row['n']:4d} | IV {row['loss_IV']:.4f} ADR "
                  f"{row['loss_ADR']:.4f} RV21 {row['loss_RV21']:.4f} | ADR-IV {row['dm_ADR_minus_IV']:+.4f} "
                  f"(t {row['t_ADR']:+.2f}, p {row['p_ADR']:.4f}) | RV21-IV {row['dm_RV21_minus_IV']:+.4f} "
                  f"(t {row['t_RV21']:+.2f}, p {row['p_RV21']:.4f})", flush=True)
h1 = {(r_["window"], r_["proxy"], r_["half"]): r_ for r_ in rows_h1}
H1 = all(h1[(wn, "RV", "B")]["dm_ADR_minus_IV"] > 0 and h1[(wn, "RV", "B")]["p_ADR"] < 0.05
         for wn in ("ON", "OPEN", "DRIVE"))
print(f"   H1 {'PASSES' if H1 else 'FAILS'}: IV below ADR in half B with p < 0.05 in ON, OPEN and DRIVE", flush=True)

# ------------------------------------------------------------------ H2 the profile through the session
a0 = slot(930)
cps = [slot(t) for t in (1000, 1030, 1100, 1130, 1200, 1230, 1300, 1330, 1400, 1430, 1500, 1530)]
k_rth = KIV["RTH"]
okp = full13 & np.isfinite(sig2) & np.isfinite(C[:, a0 - 1])
for c_ in cps:
    okp &= np.isfinite(C[:, c_ - 1])
rows_h2 = []
err = {}
print("\nH2 profile: RMS of z (1 = calibrated) at each checkpoint from 09:30, half B; profile / flat", flush=True)
for half, hm in (("A", hA), ("B", hB)):
    m = okp & hm
    e_p, e_f = [], []
    for c_ in cps:
        rr = LC[m, c_ - 1] - LC[m, a0 - 1]
        sp = np.sqrt(k_rth * sig2[m] * (W[c_] - W[a0]))
        sf = np.sqrt(k_rth * sig2[m] * (W[slot(1600)] - W[a0]) * (c_ - a0) / (slot(1600) - a0))
        zp, zf = rr / sp, rr / sf
        rp, rf = math.sqrt(np.mean(zp ** 2)), math.sqrt(np.mean(zf ** 2))
        e_p.append(abs(math.log(rp)))
        e_f.append(abs(math.log(rf)))
        rows_h2.append(dict(half=half, checkpoint=clock(c_), n=int(m.sum()), rms_profile=rp, rms_flat=rf,
                            in1_profile=float(np.mean(np.abs(zp) <= 1)), in2_profile=float(np.mean(np.abs(zp) <= 2)),
                            in1_flat=float(np.mean(np.abs(zf) <= 1)), in2_flat=float(np.mean(np.abs(zf) <= 2))))
    err[half] = (float(np.mean(e_p)), float(np.mean(e_f)))
    print("   half " + half + ": " + " ".join(f"{r_['checkpoint']} {r_['rms_profile']:.2f}/{r_['rms_flat']:.2f}"
                                          for r_ in rows_h2 if r_["half"] == half), flush=True)
    print(f"   half {half}: calibration error profile {err[half][0]:.3f}, flat {err[half][1]:.3f}", flush=True)
H2 = err["B"][0] < err["B"][1]
print(f"   H2 {'PASSES' if H2 else 'FAILS'}: the profile's error below the flat profile's in half B", flush=True)
on_a = slot(1810)
k_on = KIV["ON"]
on_cps = [slot(t) for t in (2000, 2200, 0, 200, 400, 600, 800, 830, 900)]
okn = np.isfinite(sig2) & np.isfinite(C[:, on_a - 1]) & hB
for c_ in on_cps:
    okn &= np.isfinite(C[:, c_ - 1])
on_rows = []
for c_ in on_cps:
    rr = LC[okn, c_ - 1] - LC[okn, on_a - 1]
    sp = np.sqrt(k_on * sig2[okn] * (W[c_] - W[on_a]))
    sf = np.sqrt(k_on * sig2[okn] * (W[slot(930)] - W[on_a]) * (c_ - on_a) / (slot(930) - on_a))
    on_rows.append((clock(c_), math.sqrt(np.mean((rr / sp) ** 2)), math.sqrt(np.mean((rr / sf) ** 2))))
    rows_h2.append(dict(half="B", checkpoint="night " + clock(c_), n=int(okn.sum()), rms_profile=on_rows[-1][1],
                        rms_flat=on_rows[-1][2]))
print("   reported, the night from 18:10, half B, profile / flat: " +
      " ".join(f"{a_} {b_:.2f}/{c2:.2f}" for a_, b_, c2 in on_rows), flush=True)
print("   reported, the envelope (1 sd) at the latest VXN close in the file "
      f"({vc[-1]:.2f}, {EPOCH + dt.timedelta(days=int(vd[-1]))}): " +
      ", ".join(f"{nm} {100 * math.sqrt(KIV[nm] * (vc[-1] / 100) ** 2 / 252 * dW(*WIN[nm][:2])):.2f}%"
                for nm in ("ON", "OPEN", "DRIVE", "RTH")) +
      " | constants k: " + ", ".join(f"{nm} {KIV[nm]:.3f}" for nm in WIN), flush=True)
WB = np.r_[0.0, np.cumsum(wB)]
print(f"   reported: the profile refitted on half B against half A: largest gap in the cumulative share "
      f"{np.max(np.abs(WB - W)):.3f}; correlation of the 5-minute shares {np.corrcoef(w, wB)[0, 1]:.3f}", flush=True)

# ------------------------------------------------------------------ H3 drift
on_side = np.array([S.on_side(int(d)) for d in days], float)
od_side = np.array([S.od_side(int(d)) for d in days], float)
rows_h3 = []
H3 = {}
print("\nH3 drift: mean of r^2/s^2 - (r - mu)^2/s^2 (positive = the drift helps), Diebold-Mariano", flush=True)
for name, side in (("ON", on_side), ("DRIVE", od_side)):
    a, b, _ = WIN[name]
    r, rv = RW[name]
    s_ = sigma(name)
    m = base_ok & np.isfinite(r) & np.isfinite(m20)
    zz = r / s_
    cands = {}
    cands["constant"] = np.full(n, np.mean(r[m & hA]))
    cands["trailing20"] = m20 * dW(a, b)
    c_fit = np.sum(side[m & hA] * zz[m & hA]) / np.sum(side[m & hA] ** 2)
    cands["indicator call"] = c_fit * side * s_
    for cn, mu in cands.items():
        d_ = zz ** 2 - ((r - mu) / s_) ** 2
        res = {}
        for half, hm in (("A", hA), ("B", hB)):
            mu_, t, p = dm(d_[m & hm])
            res[half] = (mu_, t, p)
            rows_h3.append(dict(window=name, candidate=cn, half=half, n=int((m & hm).sum()), gain=float(mu_),
                                t=float(t), p=float(p), c=float(c_fit) if cn == "indicator call" else np.nan))
        H3[(name, cn)] = res["A"][0] > 0 and res["B"][0] > 0 and res["B"][2] < 0.05
        print(f"   {name:5s} {cn:15s} half A {res['A'][0]:+.4f} (t {res['A'][1]:+.2f}) | half B {res['B'][0]:+.4f} "
              f"(t {res['B'][1]:+.2f}, p {res['B'][2]:.3f}) -> {'PASSES' if H3[(name, cn)] else 'fails'}"
              + (f" | c = {c_fit:+.3f}" if cn == "indicator call" else ""), flush=True)

# ------------------------------------------------------------------ H4 context
rows_h4, rows_b = [], []
H4 = {}
print("\nH4 context: y = a + b z, White SE (b > 0 continuation, b < 0 reversal)", flush=True)
for lab, xw, yw in (("night -> 09:30-16:00", "ON", "RTH"), ("09:30-10:00 -> 10:00-16:00", "OPEN", "REST10"),
                    ("09:30-12:00 -> 12:00-16:00", "AM", "PM")):
    zx = RW[xw][0] / sigma(xw)
    zy = RW[yw][0] / sigma(yw)
    ay, by, _ = WIN[yw]
    vr = RW[yw][1] / (KIV[yw] * sig2 * dW(ay, by))   # rest-of-session RV over its envelope
    m = np.isfinite(zx) & np.isfinite(zy) & np.isfinite(sig2)
    res = {}
    for half, hm in (("A", hA), ("B", hB)):
        mm = m & hm
        b_, t, p, a_ = ols_white(zx[mm], zy[mm])
        res[half] = (b_, t, p)
        absx = np.abs(zx[mm])
        clus = [float(np.mean(vr[mm][(absx >= lo) & (absx < hi)])) for lo, hi in ((0, 1), (1, 2), (2, np.inf))]
        rows_h4.append(dict(test=lab, half=half, n=int(mm.sum()), b=float(b_), t=float(t), p=float(p), a=float(a_),
                            rest_var_ratio_absz_lt1=clus[0], rest_var_ratio_absz_1to2=clus[1],
                            rest_var_ratio_absz_ge2=clus[2]))
        for blo, bhi, bl in ((-np.inf, -2, "below -2"), (-2, -1, "-2 to -1"), (-1, 1, "-1 to 1"), (1, 2, "1 to 2"),
                             (2, np.inf, "above 2")):
            bm = (zx[mm] >= blo) & (zx[mm] < bhi)
            rows_b.append(dict(test=lab, half=half, bucket=bl, n=int(bm.sum()),
                               mean_y=float(np.mean(zy[mm][bm])) if bm.any() else np.nan,
                               share_y_same_sign=float(np.mean(np.sign(zy[mm][bm]) == np.sign(zx[mm][bm])))
                               if bm.any() else np.nan))
        print(f"   {lab:27s} half {half} n={int(mm.sum()):4d}: b {b_:+.4f} (t {t:+.2f}, p {p:.4f}) | rest-of-session "
              f"variance / envelope by |z| <1, 1-2, >=2: {clus[0]:.2f}, {clus[1]:.2f}, {clus[2]:.2f}", flush=True)
    H4[lab] = res["A"][2] < 0.01 and np.sign(res["B"][0]) == np.sign(res["A"][0]) and res["B"][2] < 0.05
    print(f"   -> {'PASSES' if H4[lab] else 'fails'}", flush=True)
print("   buckets, half B (mean y; share of sessions where the rest moved the same way):", flush=True)
for lab in H4:
    print(f"   {lab:27s} " + " | ".join(f"{r_['bucket']} n={r_['n']} {r_['mean_y']:+.2f} {100 * r_['share_y_same_sign']:.0f}%"
                                         for r_ in rows_b if r_["test"] == lab and r_["half"] == "B"), flush=True)

# ------------------------------------------------------------------ H5 trading
k0 = T.first_tradable(S)
ORIG_OD = type(S).od_side
ADR0 = {d: S.S[d]["adr"] for d in S.S}
w5 = w[slot(930)]                                   # the first RTH bar's share (09:30-09:35)
SIG5 = {int(d): math.sqrt(sig2[i] * w5) for i, d in enumerate(days)}
trade_rng = np.arange(n) >= k0


def z5_of(d):
    r = S.S[d]
    return math.log(r["od"]["E"] / r["rOpen"]) / SIG5[d]


# (a) k_z: as many half A sessions trade the drive as with the indicator's 0.05 ADR rule
zs, n_adr = [], 0
for i in np.flatnonzero(trade_rng & hA):
    d = int(days[i])
    r = S.S[d]
    if "od" not in r or np.isnan(r["adr"]):
        continue
    n_adr += ORIG_OD(S, d) != 0
    zs.append(abs(z5_of(d)))
zs = np.sort(np.array(zs))[::-1]
KZ = float(zs[n_adr - 1])
assert np.sum(zs >= KZ) == n_adr
# (b) ADR_IV = k_lvl x sigma_day x the last close; k_lvl = median ADR / (sigma_day x P) over half A
ratio = adr / (np.sqrt(sig2) * P)
K_LVL = float(np.median(ratio[hA & np.isfinite(ratio)]))
ADR_IV = {int(d): K_LVL * math.sqrt(sig2[i]) * P[i] if np.isfinite(P[i]) else np.nan for i, d in enumerate(days)}
print(f"\nH5 trading: k_z = {KZ:.4f} (drive traded on {n_adr} half A sessions either way); k_lvl = {K_LVL:.3f} "
      f"(ADR_IV = k_lvl x sigma_day x last close)", flush=True)


def od_side_z(d, k=None):
    r = S.S[d]
    if "od" not in r or np.isnan(r["adr"]):
        return 0
    zv = z5_of(d)
    return (1 if zv > 0 else -1) if abs(zv) >= KZ else 0


def set_variant(v):
    S.__dict__.pop("od_side", None)
    for d in S.S:
        S.S[d]["adr"] = ADR0[d]
    if v == "a":
        S.od_side = od_side_z
    elif v == "b":
        for d in S.S:
            S.S[d]["adr"] = ADR_IV[d]
    elif v == "identity":                            # the patch machinery with nothing changed
        S.od_side = lambda d, k=None: ORIG_OD(S, d, k)
        for d in S.S:
            S.S[d]["adr"] = float(ADR0[d])


EK = {25: dict(R4.E_KW, size=25), 50: dict(R4.E_KW, size=50)}
FK = {25: dict(R4.F_KW, size=25, max_pay=4), 50: dict(R4.F_KW, size=50)}
RULE = {25: (1250.0, 1000.0), 50: (3000.0, 2000.0)}


def run_measures(slip):
    out = {}
    et = np.zeros(n)
    trd = np.zeros(n, bool)
    for k in np.flatnonzero(trade_rng):
        e = A.EvalAccount(S, slip=slip, **EK[25])
        e.step(int(days[k]))
        et[k], trd[k] = e.pnl, e.trades > 0
    out["et"], out["trd"] = et, trd
    for size in (25, 50):
        ev = []
        for k in np.flatnonzero(trade_rng):
            e = A.EvalAccount(S, slip=slip, **EK[size])
            res, xs = None, []
            for j in range(k, n):
                p0 = e.pnl
                res = e.step(int(days[j]))
                xs.append(e.pnl - p0)
                if res is not None:
                    break
            ev.append((k, res, j - k + 1, xs))
        out[f"ev{size}"] = ev
        fu = np.zeros(n)
        evs = []
        for k in np.flatnonzero(trade_rng):
            rec = []
            f = A.FundedAccount(S, slip=slip, record=rec, **FK[size])
            evn, amt = f.step(int(days[k]))
            fu[k] = f.pnl + amt
            evs.append((k, evn, amt, rec))
        out[f"fu{size}"], out[f"fuev{size}"] = fu, evs
    return out


def lucid_eval(xs, size):
    """Lucid's evaluation rules written out again: trailing max loss on the end-of-day balance, locked at +$100 once
    the peak reaches max loss + $100; abandoned below $50 x m of cushion; pass at the target with the best day at most
    40% of the profit."""
    tgt, mll = RULE[size]
    m = mll / 1000.0
    bal = high = best = 0.0
    for i, x in enumerate(xs):
        floor = 100.0 if high >= mll + 100.0 else high - mll
        if bal - floor < 50.0 * m:
            return "dead", i
        bal += x
        best = max(best, x)
        if bal <= floor:
            return "fail", i
        high = max(high, bal)
        if bal >= tgt and best <= 0.4 * bal:
            return "pass", i
    return None, len(xs) - 1


def check_accounts(o):
    bad = 0
    for size in (25, 50):
        for k, res, nses, xs in o[f"ev{size}"]:
            c_ = lucid_eval(xs, size)
            bad += c_[0] != res or c_[1] != len(xs) - 1
        mll = RULE[size][1]
        for k, evn, amt, rec in o[f"fuev{size}"]:
            day = sum(p for *_, p in rec)
            bad += abs(day - o[f"fu{size}"][k]) > 1e-9 or amt != 0.0 or (evn == "blown") != (day <= -mll) \
                or evn not in (None, "blown")
    return bad


def summarize(o, lab, slip):
    rows = []
    for half, hm in (("A", hA), ("B", hB)):
        m = trade_rng & hm
        row = dict(variant=lab, slip_ticks=slip / 0.25, half=half, sessions=int(m.sum()),
                   evaltrade_net=float(o["et"][m].sum()), evaltrade_trades=int(o["trd"][m].sum()),
                   evaltrade_per_trade=float(o["et"][m].sum() / max(1, o["trd"][m].sum())))
        for size in (25, 50):
            ev = [x for x in o[f"ev{size}"] if hm[x[0]]]
            npass = sum(x[1] == "pass" for x in ev)
            nses = sum(x[2] for x in ev)
            row.update({f"ev{size}_started": len(ev), f"ev{size}_passed": npass,
                        f"ev{size}_pass_rate": npass / len(ev), f"ev{size}_sessions_each": nses / len(ev),
                        f"ev{size}_passes_per100": 100.0 * npass / nses,
                        f"funded{size}_net": float(o[f"fu{size}"][m].sum())})
        rows.append(row)
    return rows


print("check: the patch machinery with nothing changed reproduces the engine; Lucid's rules written out again", flush=True)
set_variant(None)
base = run_measures(0.0)
set_variant("identity")
ident = run_measures(0.0)
set_variant(None)
same = np.array_equal(base["et"], ident["et"]) and all(
    [x[:3] for x in base[f"ev{s}"]] == [x[:3] for x in ident[f"ev{s}"]] and np.array_equal(base[f"fu{s}"], ident[f"fu{s}"])
    for s in (25, 50))
assert same, "the identity patch changed a result"
bad = check_accounts(base)
assert bad == 0, f"{bad} accounts disagree with Lucid's rules written out again"
print(f"   identical: the evaluation trade on {int(trade_rng.sum())} sessions, {len(base['ev25'])} + {len(base['ev50'])} evaluations, "
      f"{2 * int(trade_rng.sum())} funded days; Lucid's rules agree on every account", flush=True)

runs = {"as built": base}
for v, lab in (("a", "(a) drive trigger on the envelope"), ("b", "(b) VXN as the scale everywhere")):
    set_variant(v)
    o = run_measures(0.0)
    bad = check_accounts(o)
    assert bad == 0, f"{lab}: {bad} accounts disagree with Lucid's rules"
    runs[lab] = o
set_variant(None)


# ------------------------------------------------------------------ check: every changed evaluation trade, bar by bar
def news_night(d):
    x = EPOCH + dt.timedelta(days=int(d))
    return x.weekday() == 3 or (x.weekday() == 4 and x.day <= 7)


RAW_T, RAW_O, RAW_H, RAW_L, RAW_C = (np.asarray(a) for a in D.raw)
SID = (RAW_T + 360) // 1440
SMIN = ((RAW_T % 1440) - 1080) % 1440


def rebuild(d, v):
    """The fresh Lucid 25K evaluation's trade on session d under variant v, from the raw bars by their timestamps."""
    i = idx[d]
    js = np.flatnonzero(SID == d)
    sm = SMIN[js]
    a_ = ADR_IV[d] if v == "b" else ADR0[d]
    if not np.isfinite(a_):
        return 0.0
    leg = None
    sc = S.S[d]["score"]
    side = 0 if np.isnan(sc) else (1 if sc >= E.THR else (-1 if sc <= -E.THR else 0))
    e_on = js[sm >= 5]
    if side != 0 and len(e_on) and SMIN[e_on[0]] < 930 and not news_night(d):
        ent = e_on[0]
        x_on = js[sm >= 925]
        last = x_on[0] if len(x_on) else js[-1]
        leg = (side, ent, last)
    if leg is None and not half_day(EPOCH + dt.timedelta(days=int(d))):
        rth = js[(sm >= 930) & (sm < 1320)]
        ent = js[sm >= 930]
        if len(rth) and len(ent) and SMIN[ent[0]] < 1320 and rth[0] <= ent[0]:
            E0, ro = RAW_C[ent[0]], RAW_O[rth[0]]
            if v == "a":
                zv = math.log(E0 / ro) / math.sqrt(sig2[i] * w5)
                side = (1 if zv > 0 else -1) if abs(zv) >= KZ else 0
            else:
                d5 = (E0 - ro) / a_
                side = (1 if d5 > 0 else -1) if abs(d5) >= E.OD_K else 0
            x_e = js[sm >= 1315]
            if side != 0:
                leg = (side, ent[0], x_e[0] if len(x_e) else js[-1])
    if leg is None:
        return 0.0
    side, ent, last = leg
    sl, tp = 600.0 - 0.0, 0.4 * 1250.0              # a fresh 25K evaluation: $600 stop cap, 40% of the target
    nn = int(max(1, min(20, math.floor((sl + tp) / (a_ * 2.0) + 0.5))))
    sd, td = (sl - nn * 1.0) / (nn * 2.0), tp / (nn * 2.0)
    E0 = RAW_C[ent]
    px = RAW_C[last]
    for j in range(ent + 1, last + 1):
        stop = E0 - side * sd
        if (side == 1 and RAW_L[j] <= stop) or (side == -1 and RAW_H[j] >= stop):
            op = RAW_O[j]
            px = op if (side == 1 and op <= stop) or (side == -1 and op >= stop) else stop
            break
        if (side == 1 and RAW_H[j] >= E0 + td + 0.25) or (side == -1 and RAW_L[j] <= E0 - td - 0.25):
            px = E0 + side * td
            break
    return (px - E0) * side * nn * 2.0 - nn * 1.0


rng = np.random.default_rng(11)
for v, lab in (("a", "(a) drive trigger on the envelope"), ("b", "(b) VXN as the scale everywhere")):
    o = runs[lab]
    ch = np.flatnonzero(trade_rng & ((o["et"] != base["et"]) | (o["trd"] != base["trd"])))
    same_ = np.flatnonzero(trade_rng & (o["et"] == base["et"]) & (o["trd"] == base["trd"]))
    pick = np.r_[ch, rng.choice(same_, 200, replace=False)]
    for k in pick:
        d = int(days[k])
        assert abs(rebuild(d, v) - o["et"][k]) < 1e-6, (lab, d, rebuild(d, v), o["et"][k])
    for k in rng.choice(np.flatnonzero(trade_rng), 200, replace=False):
        assert abs(rebuild(int(days[k]), None) - base["et"][k]) < 1e-6
    print(f"check: {lab}: the {len(ch)} evaluation trades it changes, 200 it doesn't and 200 as built rebuilt bar by "
          "bar from the raw bars: all agree", flush=True)


def rebuild_funded_on(d, side, a_, size):
    """A funded account's overnight trade from the raw bars: size round(350 x m / ADR) (1 to the firm's cap), stop
    0.5 x ADR from the 18:10 entry, no target, out at 09:30."""
    m = RULE[size][1] / 1000.0
    nn = int(max(1, min(A.RULES[size]["fundmax"], math.floor(350.0 * m / a_ + 0.5))))
    js = np.flatnonzero(SID == d)
    sm = SMIN[js]
    ent = js[sm >= 5][0]
    x_on = js[sm >= 925]
    last = x_on[0] if len(x_on) else js[-1]
    E0 = RAW_C[ent]
    stop = E0 - side * 0.5 * a_
    px = RAW_C[last]
    for j in range(ent + 1, last + 1):
        if (side == 1 and RAW_L[j] <= stop) or (side == -1 and RAW_H[j] >= stop):
            op = RAW_O[j]
            px = op if (side == 1 and op <= stop) or (side == -1 and op >= stop) else stop
            break
    return ((px - E0) * side * 2.0 - 1.0) * nn


for lab, v in (("as built", None), ("(b) VXN as the scale everywhere", "b")):
    cnt = 0
    for size in (25, 50):
        for k, evn, amt, rec in runs[lab][f"fuev{size}"]:
            d = int(days[k])
            for dd_, leg, side, p in rec:
                if leg == "on":
                    a_ = ADR_IV[d] if v == "b" else ADR0[d]
                    assert abs(rebuild_funded_on(d, side, a_, size) - p) < 1e-6, (lab, size, d)
                    cnt += 1
    print(f"check: {lab}: the funded overnight trade (25K and 50K, {cnt} trades) rebuilt bar by bar with its stop and "
          "size from the rule's ADR: all agree", flush=True)

# ------------------------------------------------------------------ results
rows_h5 = []
for lab, o in runs.items():
    rows_h5 += summarize(o, lab, 0.0)
for v, lab in ((None, "as built"), ("a", "(a) drive trigger on the envelope"), ("b", "(b) VXN as the scale everywhere")):
    set_variant(v)
    rows_h5 += summarize(run_measures(0.25), lab, 0.25)
set_variant(None)
H5 = {}
get = {(r_["variant"], r_["slip_ticks"], r_["half"]): r_ for r_ in rows_h5}
print("\nH5 results (no slippage), half A | half B:", flush=True)
keys = (("evaltrade_net", "evaluation trade net $"), ("ev25_passes_per100", "Lucid 25K passes / 100 slot-sessions"),
        ("ev50_passes_per100", "Lucid 50K passes / 100 slot-sessions"), ("funded25_net", "funded 25K day net $"),
        ("funded50_net", "funded 50K day net $"))
for lab in runs:
    print(f"   {lab}", flush=True)
    for kk, kl in keys + (("evaltrade_trades", "evaluation trades"), ("evaltrade_per_trade", "evaluation $ a trade"),
                          ("ev25_pass_rate", "Lucid 25K pass rate"), ("ev50_pass_rate", "Lucid 50K pass rate"),
                          ("ev25_sessions_each", "Lucid 25K sessions each")):
        a_, b_ = get[(lab, 0.0, "A")][kk], get[(lab, 0.0, "B")][kk]
        print(f"      {kl:38s} {a_:12,.3f} | {b_:12,.3f}", flush=True)
for lab in list(runs)[1:]:
    ok = all(get[(lab, 0.0, h)][kk] > get[("as built", 0.0, h)][kk] for h in ("A", "B") for kk, _ in keys)
    H5[lab] = ok
    print(f"   {lab}: {'PASSES' if ok else 'fails'} measures 1-4 in both halves", flush=True)
print("   1 tick of slippage (reported), half A / half B:", flush=True)
SHORT = ("eval trade $", "25K passes/100", "50K passes/100", "funded 25K $", "funded 50K $")
for lab in runs:
    print(f"      {lab:36s} " + " | ".join(f"{sl_} {get[(lab, 1.0, 'A')][kk]:,.2f} / {get[(lab, 1.0, 'B')][kk]:,.2f}"
                                           for (kk, _), sl_ in zip(keys, SHORT)), flush=True)

# which sessions the drive trigger changes
dd_rows = []
for i in np.flatnonzero(trade_rng):
    d = int(days[i])
    r = S.S[d]
    if "od" not in r or np.isnan(ADR0[d]):
        continue
    s0 = ORIG_OD(S, d)
    sa = od_side_z(d)
    d5b = (r["od"]["E"] - r["rOpen"]) / ADR_IV[d] if np.isfinite(ADR_IV[d]) else np.nan
    sb = 0 if not np.isfinite(d5b) else ((1 if d5b > 0 else -1) if abs(d5b) >= E.OD_K else 0)
    dd_rows.append(dict(date=str(date[i]), half="B" if hB[i] else "A", adr=ADR0[d], adr_iv=ADR_IV[d],
                        d5=(r["od"]["E"] - r["rOpen"]) / ADR0[d], z5=z5_of(d), side_built=s0, side_a=sa, side_b=sb))
ddf = pd.DataFrame(dd_rows)
for col, lab in (("side_a", "(a)"), ("side_b", "(b)")):
    for half in ("A", "B"):
        x = ddf[ddf.half == half]
        print(f"   drive days, half {half}, {lab}: traded {int((x[col] != 0).sum())} against {int((x.side_built != 0).sum())}"
              f" as built; {int(((x[col] != 0) & (x.side_built == 0)).sum())} added, "
              f"{int(((x[col] == 0) & (x.side_built != 0)).sum())} dropped", flush=True)

# ------------------------------------------------------------------ write
os.makedirs(OUT, exist_ok=True)
pd.DataFrame(dict(slot=np.arange(NS), bar_starts=[clock(s_) for s_ in range(NS)], share_A=w, share_B=wB,
                  cum_A_before=W[:-1])).to_csv(os.path.join(OUT, "profile.csv"), index=False)
pd.DataFrame(rows_h1).to_csv(os.path.join(OUT, "h1_scale.csv"), index=False)
pd.DataFrame(rows_h2).to_csv(os.path.join(OUT, "h2_profile.csv"), index=False)
pd.DataFrame(rows_h3).to_csv(os.path.join(OUT, "h3_drift.csv"), index=False)
pd.DataFrame(rows_h4).to_csv(os.path.join(OUT, "h4_context.csv"), index=False)
pd.DataFrame(rows_b).to_csv(os.path.join(OUT, "h4_buckets.csv"), index=False)
pd.DataFrame(rows_h5).to_csv(os.path.join(OUT, "h5_trading.csv"), index=False)
ddf.to_csv(os.path.join(OUT, "h5_drive_days.csv"), index=False)
print(f"\nverdict: H1 {'pass' if H1 else 'fail'} | H2 {'pass' if H2 else 'fail'} | H3 "
      f"{', '.join(f'{a_} {b_}' for (a_, b_), v in H3.items() if v) or 'none passes'} | H4 "
      f"{', '.join(k for k, v in H4.items() if v) or 'none passes'} | H5 "
      f"{', '.join(k for k, v in H5.items() if v) or 'none passes'}", flush=True)
print(f"wrote {OUT}", flush=True)
