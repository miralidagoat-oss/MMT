#!/usr/bin/env python3
"""Round 40 (PREREG_R40.md): the broad and deep hunt under Lucid's rules only.

usage: python3 -I r40_hunt.py run NQ_CFD_DIR GOLD_CRUDE_DIR NQ1619_DIR MNQ_DIR OUT_DIR
       python3 -I r40_hunt.py run2 NQ_CFD_DIR GOLD_CRUDE_DIR NQ1619_DIR MNQ_DIR FX_DIR OUT_DIR    # stage 2
       python3 -I r40_hunt.py run3 NQ_CFD_DIR GOLD_CRUDE_DIR NQ1619_DIR MNQ_DIR FX_DIR OUT_DIR    # round 43
Markets: Nasdaq (MNQ), S&P (MES), gold (MGC), crude (MCL) on 1-minute CFD bars (r40_data.py, the Nasdaq CFD repaired in
the daylight-saving mismatch weeks against real futures). Families 1-11 of the pre-registration on every market; design
Jan 2011 - Dec 2018, test Jan 2019 - Nov 2026 once, for the final settings only.
"""
import csv
import datetime as dt
import json
import math
import os
import sys
from multiprocessing import get_context

import warnings

import numpy as np

warnings.filterwarnings("ignore", category=RuntimeWarning)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r40_data as RD  # noqa: E402
import r40_engine as EN  # noqa: E402

NM = RD.NM
DES = ("2011-01-01", "2018-12-31")
TST = ("2019-01-01", "2026-11-13")
MKTS = ("NQ", "ES", "GC", "CL")
MKTS2 = ("6E", "6J", "6B", "6A", "6C", "6S", "SIL")      # stage 2
HERE = os.path.dirname(os.path.abspath(__file__))
G = {}
EMPTY_LOG = np.zeros((0, EN.LOGW))


def minute(hhmm):
    h, m = int(hhmm[:2]), int(hhmm[3:])
    return ((h * 60 + m) - 1080) % 1440


# ------------------------------------------------------------------------------------------------------- inputs
def add_inputs(M):
    """Forward-filled closes inside each session (the last close at or before each minute) and the event calendars."""
    CF = M.C.copy()
    for j in range(1, NM):
        miss = np.isnan(CF[:, j])
        CF[miss, j] = CF[miss, j - 1]
    M.CF = CF
    d = [dt.date(1970, 1, 1) + dt.timedelta(days=int(x)) for x in M.days]
    M.nfp = np.array([x.weekday() == 4 and x.day <= 7 for x in d])
    M.eia = np.array([x.weekday() == 2 for x in d])
    cpi = {ln.strip() for ln in open(os.path.join(HERE, "cpi_dates.txt")) if ln.strip() and not ln.startswith("#")}
    fomc = {ln.strip()[:10] for ln in open(os.path.join(HERE, "fomc_dates.txt")) if ln.strip() and not ln.startswith("#")}
    M.cpi = np.array([s in cpi for s in M.iso])
    M.fomc = np.array([s in fomc for s in M.iso])
    return M


def load_all(dcfd, dgc, dnq, dmnq, dfx=None, markets=MKTS):
    rep = RD.nq_repairs(dcfd, dnq, dmnq)
    dirs = {"cfd": dcfd, "gc": dgc, "fx": dfx}
    out = {}
    for m in markets:
        out[m] = add_inputs(RD.Market(m, dirs[RD.MARKETS[m]["dirk"]], repair=rep if m == "NQ" else None))
    return out


# ------------------------------------------------------------------------------------------------------- configs
FAMS = {1: "opening range breakout", 2: "intraday momentum", 3: "overnight", 4: "opening gap", 5: "mean reversion",
        6: "trend following", 7: "prior-day levels", 8: "scheduled events", 9: "time of day / weekday",
        10: "volatility breakout", 11: "across markets"}
GRID = {
    1: dict(orlen=[1, 5, 15, 30, 60], cut=["+60", "+180", "close-60"], stop=["side", 0.10, 0.25], tgt=[0, 1, 2, 4]),
    2: dict(ref=["pc", "open"], k=[1, 2, 3, 4, 5], q=[0.0, 0.10, 0.25], mode=[1, -1], hold=[30, 60, "close"]),
    3: dict(sig=["move", "loc"], q=[0, 1, 2], mode=[1, -1], exit=["03:00", "open", "16:40"]),
    4: dict(q=[0.10, 0.25, 0.50], mode=[1, -1], exit=[30, 60, 120, "close"], stop=[0, 0.25]),
    5: dict(tf=[1, 5, 15], N=[20, 60], kz=[2.0, 3.0], hold=["half", "all"]),
    6: dict(tf=[5, 15, 30, 60], rule=["ch20", "ch50", "ma"], stop=[0, 1]),
    7: dict(kind=["breakout", "failed"], cut=["13:00", "close"], sd=[0.10, 0.25], tgt=[0, 2]),
    8: dict(event=["nfp", "cpi", "fomc", "eia"], w=[1, 5, 15], mode=[1, -1], exit=[15, 60, "close"]),
    9: dict(win=list(range(22)) + ["wd0", "wd1", "wd2", "wd3", "wd4"], side=[1, -1]),
    10: dict(k=[0.1, 0.2, 0.3, 0.5], cut=["13:00", "close"], stop=["level", 0.25]),
    11: dict(src=list(MKTS), sig=["overnight", "first hour"], mode=[1, -1]),
}
QLOC = {0: 0.0, 1: 0.25, 2: 0.40}          # family 3: close-location thresholds (|place - 0.5|) for q steps 0 / 1 / 2
QMOV = {0: 0.0, 1: 0.25, 2: 0.50}          # family 3: move thresholds in ADR


def cid(fam, mkt, p):
    return f"F{fam}|{mkt}|" + "|".join(f"{k}={p[k]}" for k in GRID[fam] if k in p)


def configs(markets=MKTS, srcs=None, fams=None, src_filter=None):
    """Every setting of the grid on `markets`; family 11 takes its signal from `srcs` (default: the same markets).
    src_filter(traded, source) can restrict family 11's pairs."""
    out = []
    for fam, gr in GRID.items():
        if fams is not None and fam not in fams:
            continue
        gr = dict(gr)
        if fam == 11:
            gr["src"] = list(srcs if srcs is not None else markets)
        keys = list(gr)
        for mkt in markets:
            def rec(i, p):
                if i == len(keys):
                    if fam == 8 and ((p["event"] == "eia") != (mkt == "CL")):
                        return
                    if fam == 11 and (p["src"] == mkt or (src_filter is not None and not src_filter(mkt, p["src"]))):
                        return
                    out.append(dict(fam=fam, mkt=mkt, p=dict(p), id=cid(fam, mkt, p)))
                    return
                for v in gr[keys[i]]:
                    p[keys[i]] = v
                    rec(i + 1, p)
            rec(0, {})
    return out


def configs_stage2():
    """Stage 2: families 1-10 on the currencies and silver; family 11 for every ordered pair with a stage-2 market on
    either side (the stage-1 pairs were run in stage 1). Family 11 settings on stage-1 markets are marked 'F11new'."""
    allm = MKTS + MKTS2
    out = configs(MKTS2, srcs=allm)
    for c in configs(MKTS, srcs=MKTS2, fams=(11,)):
        c = dict(c, group="F11new")
        out.append(c)
    return out


# ------------------------------------------------------------------------------------------------------- specs
def _spec(n):
    return dict(etype=np.full(n, -1, np.int64), side=np.zeros(n, np.int64), ja=np.zeros(n, np.int64),
                jb=np.zeros(n, np.int64), up=np.full(n, np.nan), dn=np.full(n, np.nan), sd=np.full(n, np.nan),
                s_lo=np.full(n, np.nan), s_hi=np.full(n, np.nan), jx=np.full(n, NM, np.int64))


def _sgn(x):
    return np.where(x > 0, 1, np.where(x < 0, -1, 0)).astype(np.int64)


def run_config(MK, c, slip_ticks=1.0, log_n=0):
    """(pts, trades, log, k) for config c on its market, slippage in ticks."""
    M = MK[c["mkt"]]
    fam, p = c["fam"], c["p"]
    slip = slip_ticks * M.tick
    log = np.zeros((log_n, EN.LOGW)) if log_n else EMPTY_LOG
    n, d0, d1, tick = M.n, M.d0, M.d1, M.tick
    ok = M.ok
    if fam == 5:
        Cb = RD.bars(M, p["tf"])[3]
        hold = p["N"] // 2 if p["hold"] == "half" else p["N"]
        pts, ntr, k = EN.k_meanrev(M.O, M.H, M.L, M.C, Cb, ok, M.adr, p["tf"], p["N"], p["kz"], hold, d0, d1, slip, tick, log)
        return pts, ntr, log, k
    if fam == 6:
        _, Hb, Lb, Cb = RD.bars(M, p["tf"])
        rule = 1 if p["rule"] == "ma" else 0
        N = 50 if p["rule"] == "ch50" else 20
        pts, ntr, k = EN.k_trend(M.O, M.H, M.L, M.C, Hb, Lb, Cb, ok, M.adr, p["tf"], rule, N, p["stop"], d0, d1, slip, tick, log)
        return pts, ntr, log, k
    if fam == 7 and p["kind"] == "failed":
        _, Hb, Lb, Cb = RD.bars(M, 5)
        up = np.where(M.dopen < M.ph, M.ph, np.nan)
        dn = np.where(M.dopen > M.pl, M.pl, np.nan)
        cut = minute("13:00") if p["cut"] == "13:00" else d1
        pts, ntr, k = EN.k_failed(M.O, M.H, M.L, M.C, Hb, Lb, Cb, ok, up, dn, d0, cut, d1, p["sd"] * M.adr,
                                  float(p["tgt"]), slip, tick, log)
        return pts, ntr, log, k
    S = _spec(n)
    smode, tgt_r = 0, 0.0
    if fam == 1:
        L_ = p["orlen"]
        with np.errstate(all="ignore"):
            rh = np.nanmax(M.H[:, d0:d0 + L_], axis=1)
            rl = np.nanmin(M.L[:, d0:d0 + L_], axis=1)
        ja = d0 + L_
        jb = {"+60": ja + 60, "+180": ja + 180, "close-60": d1 - 60}[p["cut"]]
        good = np.isfinite(rh) & np.isfinite(rl)
        S["etype"][good] = 1
        S["up"], S["dn"] = rh + tick, rl - tick
        S["ja"][:], S["jb"][:], S["jx"][:] = ja, jb, d1
        if p["stop"] == "side":
            smode, S["s_lo"], S["s_hi"] = 2, rl, rh
        else:
            smode, S["sd"] = 1, p["stop"] * M.adr
        tgt_r = float(p["tgt"])
    elif fam == 2:
        T = d0 + 60 * p["k"]
        ref = M.pc if p["ref"] == "pc" else M.dopen
        mv = M.CF[:, T - 1] - ref
        side = _sgn(mv) * p["mode"]
        good = np.isfinite(mv) & (np.abs(mv) >= p["q"] * M.adr) & (side != 0)
        S["etype"][good] = 0
        S["side"] = side
        S["ja"][:], S["jb"][:] = T, T + 5
        S["jx"][:] = d1 if p["hold"] == "close" else min(T + p["hold"], NM)
    elif fam == 3:
        pv = np.maximum(M.prev, 0)
        if p["sig"] == "move":
            x = M.pc - M.dopen[pv]
            good = np.abs(x) >= QMOV[p["q"]] * M.adr
        else:
            with np.errstate(all="ignore"):
                x = (M.pc - M.pl) / (M.ph - M.pl) - 0.5
            good = np.abs(x) >= QLOC[p["q"]]
        side = _sgn(x) * p["mode"]
        good &= np.isfinite(x) & (side != 0) & (M.prev >= 0)
        S["etype"][good] = 0
        S["side"] = side
        S["ja"][:], S["jb"][:] = 5, 65
        S["jx"][:] = {"03:00": minute("03:00"), "open": d0, "16:40": NM}[p["exit"]]
    elif fam == 4:
        gap = M.dopen - M.pc
        side = _sgn(gap) * p["mode"]
        good = np.isfinite(gap) & (np.abs(gap) >= p["q"] * M.adr) & (side != 0)
        S["etype"][good] = 0
        S["side"] = side
        S["ja"][:], S["jb"][:] = d0, d0 + 5
        S["jx"][:] = d1 if p["exit"] == "close" else d0 + p["exit"]
        if p["stop"]:
            smode, S["sd"] = 1, p["stop"] * M.adr
    elif fam == 7:                                            # breakout of the prior day's high / low
        S["up"] = np.where(M.dopen < M.ph, M.ph + tick, np.nan)
        S["dn"] = np.where(M.dopen > M.pl, M.pl - tick, np.nan)
        good = np.isfinite(S["up"]) | np.isfinite(S["dn"])
        S["etype"][good] = 1
        S["ja"][:] = d0
        S["jb"][:] = minute("13:00") if p["cut"] == "13:00" else d1
        S["jx"][:] = d1
        smode, S["sd"] = 1, p["sd"] * M.adr
        tgt_r = float(p["tgt"])
    elif fam == 8:
        ev = {"nfp": (M.nfp, "08:30"), "cpi": (M.cpi, "08:30"), "fomc": (M.fomc, "14:00"), "eia": (M.eia, "10:30")}[p["event"]]
        e, w = minute(ev[1]), p["w"]
        mv = M.CF[:, e + w - 1] - M.CF[:, e - 1]
        side = _sgn(mv) * p["mode"]
        good = ev[0] & np.isfinite(mv) & (side != 0)
        S["etype"][good] = 0
        S["side"] = side
        S["ja"][:], S["jb"][:] = e + w, e + w + 5
        S["jx"][:] = (d1 if d1 > e + w else NM) if p["exit"] == "close" else e + w + p["exit"]
    elif fam == 9:
        if isinstance(p["win"], int):
            a = 60 * p["win"]
            S["etype"][:] = 0
            S["ja"][:], S["jb"][:], S["jx"][:] = a, a + 5, a + 60
        else:
            wd = int(p["win"][2])
            S["etype"][M.wday == wd] = 0
            S["ja"][:], S["jb"][:], S["jx"][:] = d0, d0 + 5, d1
        S["side"][:] = p["side"]
    elif fam == 10:
        R = M.ph - M.pl
        S["up"], S["dn"] = M.dopen + p["k"] * R, M.dopen - p["k"] * R
        good = np.isfinite(R) & np.isfinite(M.dopen)
        S["etype"][good] = 1
        S["ja"][:] = d0
        S["jb"][:] = minute("13:00") if p["cut"] == "13:00" else d1
        S["jx"][:] = d1
        if p["stop"] == "level":
            smode, S["s_lo"], S["s_hi"] = 2, S["dn"], S["up"]
        else:
            smode, S["sd"] = 1, p["stop"] * M.adr
    elif fam == 11:
        X = MK[p["src"]]
        pos = {int(d): k for k, d in enumerate(X.days)}
        ix = np.array([pos.get(int(d), -1) for d in M.days])
        has = ix >= 0
        ixs = np.maximum(ix, 0)
        if p["sig"] == "overnight":
            mv = X.CF[ixs, d0 - 1] - X.pc[ixs]
            ent = np.full(n, d0)
        else:
            mv = X.CF[ixs, X.d0 + 59] - X.dopen[ixs]
            ent = np.full(n, max(X.d0 + 60, d0))
        side = _sgn(mv) * p["mode"]
        good = has & X.ok[ixs] & np.isfinite(mv) & (side != 0) & (ent < d1 - 30)
        S["etype"][good] = 0
        S["side"] = side
        S["ja"][:], S["jb"][:], S["jx"][:] = ent, ent + 5, d1
    pts, ntr, k = EN.k_single(M.O, M.H, M.L, M.C, ok, S["etype"], S["side"], S["ja"], S["jb"], S["up"], S["dn"],
                              smode, S["sd"], S["s_lo"], S["s_hi"], tgt_r, S["jx"], slip, tick, log)
    return pts, ntr, log, k


# ------------------------------------------------------------------------------------------------------- stats
def per_session(M, pts, ntr):
    usd = pts * M.pv - ntr * M.comm
    with np.errstate(all="ignore"):
        unit = usd / (M.adr * M.pv)
    return usd, np.where(M.ok, unit, 0.0)


def tstat(x):
    x = np.asarray(x, float)
    if len(x) < 3 or x.std(ddof=1) == 0:
        return 0.0
    return float(x.mean() / x.std(ddof=1) * math.sqrt(len(x)))


def period_mask(M, per):
    return M.ok & (M.iso >= per[0]) & (M.iso <= per[1])


def summarize(MK, c, per, slip_ticks=1.0):
    M = MK[c["mkt"]]
    pts, ntr, _, _ = run_config(MK, c, slip_ticks)
    usd, unit = per_session(M, pts, ntr)
    m = period_mask(M, per)
    yrs = sorted(set(M.year[m]))
    by = {int(y): float(unit[m & (M.year == y)].sum()) for y in yrs}
    return dict(t=tstat(unit[m]), trades=int(ntr[m].sum()), usd=float(usd[m].sum()), sessions=int(m.sum()),
                usd_trade=float(usd[m].sum() / max(1, ntr[m].sum())), mean_unit=float(unit[m].mean()),
                years_pos=sum(v > 0 for v in by.values()), years=len(by), by_year=by), unit[m]


def summarize_full(MK, c, per, slip_ticks=1.0):
    M = MK[c["mkt"]]
    pts, ntr, _, _ = run_config(MK, c, slip_ticks)
    usd, unit = per_session(M, pts, ntr)
    m = period_mask(M, per)
    yrs = sorted(set(M.year[m]))
    by = {int(y): float(unit[m & (M.year == y)].sum()) for y in yrs}
    s = dict(t=tstat(unit[m]), trades=int(ntr[m].sum()), usd=float(usd[m].sum()), sessions=int(m.sum()),
             usd_trade=float(usd[m].sum() / max(1, ntr[m].sum())), mean_unit=float(unit[m].mean()),
             years_pos=sum(v > 0 for v in by.values()), years=len(by), by_year=by)
    return s, unit[m].astype(np.float32), ntr[m].astype(np.int16)


def _job_design(c):
    s, u, t = summarize_full(G["MK"], c, DES)
    return c["id"], (s, u, t)


# ------------------------------------------------------------------------------------------------------- deep grid
def _num_neighbours(vals, v):
    """The value, one step either side in the grid and the midpoints (numeric grids only)."""
    if not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in vals):
        return [v]
    i = vals.index(v)
    out = {v}
    for j in (i - 1, i + 1):
        if 0 <= j < len(vals):
            out.add(vals[j])
            mid = (vals[j] + v) / 2
            if all(isinstance(x, int) for x in vals):
                mid = int(round(mid))
            out.add(mid)
    return sorted(out)


DEEP_SKIP = {3: ("q",), 9: ("win",), 11: ("src",), 8: ()}      # categorical steps (no midpoints)
DEEP_SKIP_ALL = ("mode", "side")                               # directions are never interpolated


def deep_grid(c):
    fam, p = c["fam"], c["p"]
    axes = {}
    for k, vals in GRID[fam].items():
        if k in DEEP_SKIP.get(fam, ()) or k in DEEP_SKIP_ALL:
            axes[k] = [p[k]]
        else:
            axes[k] = _num_neighbours(vals, p[k])
    keys = list(axes)
    out = []

    def rec(i, q):
        if i == len(keys):
            out.append(dict(fam=fam, mkt=c["mkt"], p=dict(q), id=cid(fam, c["mkt"], q)))
            return
        for v in axes[keys[i]]:
            q[keys[i]] = v
            rec(i + 1, q)
    rec(0, {})
    return out, axes


def neighbours_in(cands, axes, c):
    """Configs in cands that differ from c in exactly one parameter by one position on its deep axis."""
    out = []
    for d in cands:
        diff = [k for k in axes if d["p"][k] != c["p"][k]]
        if len(diff) == 1:
            k = diff[0]
            ax = axes[k]
            if abs(ax.index(d["p"][k]) - ax.index(c["p"][k])) == 1:
                out.append(d)
    return out


# ------------------------------------------------------------------------------------------------------- the run
def main(dcfd, dgc, dnq, dmnq, out):
    os.makedirs(out, exist_ok=True)
    MK = load_all(dcfd, dgc, dnq, dmnq)
    G["MK"] = MK
    lines = []
    allc = configs()
    lines.append(f"configurations: {len(allc)} (" + ", ".join(f"F{f} {sum(1 for c in allc if c['fam'] == f)}" for f in FAMS) + ")")
    # checks first
    lines += run_checks(MK, allc)
    print("\n".join(lines), flush=True)
    with get_context("fork").Pool(4) as pool:
        full = dict(pool.map(_job_design, allc, chunksize=8))
    res = {k: v[0] for k, v in full.items()}
    G["units"] = {k: v[1] for k, v in full.items()}
    G["trs"] = {k: v[2] for k, v in full.items()}
    with open(os.path.join(out, "design_all.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["id", "family", "market", "design_t", "design_trades", "design_usd", "usd_trade", "years_pos"])
        for c in allc:
            s = res[c["id"]]
            w.writerow([c["id"], c["fam"], c["mkt"], round(s["t"], 3), s["trades"], round(s["usd"], 2), round(s["usd_trade"], 2),
                        f"{s['years_pos']}/{s['years']}"])
    # broad picks and the guard
    rng = np.random.default_rng(40)
    picks = []
    for fam in FAMS:
        for mkt in MKTS:
            cs = [c for c in allc if c["fam"] == fam and c["mkt"] == mkt and res[c["id"]]["trades"] >= 150]
            if not cs:
                lines.append(f"F{fam} {FAMS[fam]}, {mkt}: no setting with 150 design trades")
                continue
            best = max(cs, key=lambda c: res[c["id"]]["t"])
            X = np.array([G["units"][c["id"]] for c in cs], dtype=float)
            n = X.shape[1]
            S = rng.choice((-1.0, 1.0), size=(n, 400))
            M1 = X @ S / n
            SS = (X ** 2).sum(axis=1)[:, None]
            with np.errstate(all="ignore"):
                T = M1 / np.sqrt(np.maximum(SS - n * M1 ** 2, 1e-300) / (n - 1)) * math.sqrt(n)
            crit = float(np.percentile(T.max(axis=0), 95))
            tb = res[best["id"]]["t"]
            passed = tb >= 3.0 and tb > crit
            picks.append(dict(c=best, t=tb, crit=crit, passed=passed, nset=len(cs)))
            lines.append(f"F{fam} {FAMS[fam]}, {mkt}: pick {best['id']} design t {tb:.2f} ({res[best['id']]['trades']} trades); "
                         f"family guard {crit:.2f} over {len(cs)} settings -> {'GUARDED' if passed else 'fails the guard'}")
    print("\n".join(lines[-len(picks):]), flush=True)
    # deep stage on guarded picks
    finals = []
    for pk in [p for p in picks if p["passed"]]:
        cands, axes = deep_grid(pk["c"])
        with get_context("fork").Pool(4) as pool:
            dres = {k: v[0] for k, v in pool.map(_job_design, cands, chunksize=4)}
        elig = [c for c in cands if dres[c["id"]]["trades"] >= 150]
        def robust(c):
            ts = [dres[c["id"]]["t"]] + [dres[d["id"]]["t"] for d in neighbours_in(elig, axes, c)]
            return float(np.median(ts))
        final = max(elig, key=robust)
        wf = walk_forward(MK, [c for c in allc if c["fam"] == pk["c"]["fam"] and c["mkt"] == pk["c"]["mkt"]])
        finals.append(dict(pick=pk, final=final, design=dres[final["id"]], robust=robust(final), deep_n=len(cands), wf=wf))
        lines.append(f"deep F{pk['c']['fam']} {pk['c']['mkt']}: {len(cands)} settings around the pick; final {final['id']} "
                     f"(design t {dres[final['id']]['t']:.2f}, neighbourhood median {robust(final):.2f}); walk-forward on "
                     f"the design years t {wf:.2f}")
    # the test, once, for the finals only
    surv = []
    for f in finals:
        s, unit = summarize(MK, f["final"], TST)
        s2, _ = summarize(MK, f["final"], TST, slip_ticks=2.0)
        ok = s["t"] >= 2.0 and s["years_pos"] >= 5 and s2["mean_unit"] > 0 and s["trades"] >= 100
        f["test"], f["test2"], f["survivor"] = s, s2, ok
        lines.append(f"TEST {f['final']['id']}: t {s['t']:.2f}, {s['trades']} trades, ${s['usd']:,.0f} at 1 micro "
                     f"(${s['usd_trade']:.2f} a trade), years positive {s['years_pos']}/{s['years']}, at 2 ticks mean "
                     f"{s2['mean_unit']:+.4f} ADR -> {'SURVIVOR' if ok else 'fails'}")
        if ok:
            surv.append(f)
    lines.append(f"survivors: {len(surv)}" + (": " + ", ".join(f["final"]["id"] for f in surv) if surv else ""))
    json.dump([dict(pick=f["pick"]["c"]["id"], final=f["final"]["id"], design=f["design"], test=f["test"], test2=f["test2"],
                    survivor=f["survivor"], robust=f["robust"], wf=f["wf"]) for f in finals],
              open(os.path.join(out, "finals.json"), "w"), indent=1, default=float)
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines[-(len(finals) * 2 + 1):]), flush=True)


def walk_forward(MK, cs):
    """Each design year from 2013 on: the best setting (150+ trades pro rata) on the years before it, traded that year;
    t of the stitched series (information)."""
    M = MK[cs[0]["mkt"]]
    yr = M.year[period_mask(M, DES)]
    units = {c["id"]: G["units"][c["id"]] for c in cs}
    trs = {c["id"]: G["trs"][c["id"]] for c in cs}
    out = []
    for y in range(2013, 2019):
        tr = yr < y
        te = yr == y
        need = 150 * (y - 2011) / 8
        el = [c for c in cs if trs[c["id"]][tr].sum() >= need]
        if not el:
            continue
        b = max(el, key=lambda c: tstat(units[c["id"]][tr]))
        out.append(units[b["id"]][te])
    return tstat(np.concatenate(out)) if out else 0.0


# ------------------------------------------------------------------------------------------------------- checks
def run_checks(MK, allc, markets=MKTS, ind_mkts=("NQ", "GC")):
    lines = []
    rng = np.random.default_rng(7)
    ntr_checked = 0
    for fam in FAMS:
        for mkt in markets:
            cs = [c for c in allc if c["fam"] == fam and c["mkt"] == mkt]
            if not cs:
                continue
            for c in [cs[q] for q in rng.choice(len(cs), size=min(2, len(cs)), replace=False)]:
                pts, ntr, log, k = run_config(MK, c, log_n=200000)
                assert k <= log.shape[0]
                ntr_checked += EN.check_log(MK[mkt], log, k, MK[mkt].tick)
                # the logged trades add up to the kernel's points
                tot = np.zeros(MK[mkt].n)
                for r in log[:k]:
                    tot[int(r[0])] += (r[9] - r[5]) * r[1]
                assert np.allclose(tot, pts, atol=1e-6), c["id"]
    lines.append(f"check: {ntr_checked:,} trades of 2 sampled settings per family and market re-walked by the plain-Python "
                 f"exit rule, every fill checked against the raw bars, and the trades add up to the kernels' results")
    lines.append(check_independent(MK, ind_mkts))
    lines.append(check_lookahead(MK, allc, markets))
    return lines


def check_independent(MK, mkts=("NQ", "GC")):
    """Families 1, 2, 4, 9 and 10 written again in plain Python on two markets, 2 settings each, every session."""
    import r40_engine as E2
    cnt = 0
    for mkt in mkts:
        M = MK[mkt]
        O, H, L, C = M.O, M.H, M.L, M.C
        slip, tick = M.tick, M.tick
        for c in ({"fam": 1, "p": dict(orlen=15, cut="+180", stop="side", tgt=2)}, {"fam": 1, "p": dict(orlen=5, cut="close-60", stop=0.25, tgt=0)},
                  {"fam": 2, "p": dict(ref="pc", k=2, q=0.10, mode=1, hold=60)}, {"fam": 2, "p": dict(ref="open", k=5, q=0.0, mode=-1, hold="close")},
                  {"fam": 4, "p": dict(q=0.25, mode=-1, exit=60, stop=0.25)}, {"fam": 4, "p": dict(q=0.10, mode=1, exit="close", stop=0)},
                  {"fam": 9, "p": dict(win=16, side=1)}, {"fam": 9, "p": dict(win="wd0", side=1)},
                  {"fam": 10, "p": dict(k=0.3, cut="close", stop="level")}, {"fam": 10, "p": dict(k=0.2, cut="13:00", stop=0.25)}):
            c = dict(c, mkt=mkt, id="check")
            pts, ntr, _, _ = run_config(MK, c)
            mine = np.zeros(M.n)
            fam, p = c["fam"], c["p"]
            for i in range(M.n):
                if not M.ok[i]:
                    continue
                bars = [j for j in range(NM) if not math.isnan(O[i, j])]
                if fam == 1:
                    L_ = p["orlen"]
                    rb = [j for j in bars if M.d0 <= j < M.d0 + L_]
                    if not rb:
                        continue
                    rh, rl = max(H[i, j] for j in rb), min(L[i, j] for j in rb)
                    ja = M.d0 + L_
                    jb = {"+60": ja + 60, "+180": ja + 180, "close-60": M.d1 - 60}[p["cut"]]
                    fill = None
                    for j in [j for j in bars if ja <= j < jb]:
                        u, d_ = H[i, j] >= rh + tick, L[i, j] <= rl - tick
                        if u and d_:
                            break
                        if u or d_:
                            s = 1 if u else -1
                            fill = (s, j, max(rh + tick, O[i, j]) if u else min(rl - tick, O[i, j]))
                            break
                    if fill is None:
                        continue
                    s, j, raw = fill
                    E = raw + s * slip
                    stop = (rl if s > 0 else rh) if p["stop"] == "side" else E - s * p["stop"] * M.adr[i]
                    tgt = E + s * p["tgt"] * abs(E - stop) if p["tgt"] else float("nan")
                    px = E2.py_manage(O, H, L, C, i, s, E, stop, tgt, j, M.d1, 1, slip, tick)[0]
                elif fam == 2:
                    T = M.d0 + 60 * p["k"]
                    lb = [j for j in bars if j < T]
                    if not lb:
                        continue
                    ref = M.pc[i] if p["ref"] == "pc" else M.dopen[i]
                    mv = C[i, lb[-1]] - ref
                    if mv == 0 or abs(mv) < p["q"] * M.adr[i] or math.isnan(mv):
                        continue
                    s = (1 if mv > 0 else -1) * p["mode"]
                    eb = [j for j in bars if T <= j < T + 5]
                    if not eb:
                        continue
                    j = eb[0]
                    E = O[i, j] + s * slip
                    jx = M.d1 if p["hold"] == "close" else T + p["hold"]
                    px = E2.py_manage(O, H, L, C, i, s, E, float("nan"), float("nan"), j, jx, 0, slip, tick)[0]
                elif fam == 4:
                    gap = M.dopen[i] - M.pc[i]
                    if math.isnan(gap) or gap == 0 or abs(gap) < p["q"] * M.adr[i]:
                        continue
                    s = (1 if gap > 0 else -1) * p["mode"]
                    eb = [j for j in bars if M.d0 <= j < M.d0 + 5]
                    if not eb:
                        continue
                    j = eb[0]
                    E = O[i, j] + s * slip
                    stop = E - s * p["stop"] * M.adr[i] if p["stop"] else float("nan")
                    jx = M.d1 if p["exit"] == "close" else M.d0 + p["exit"]
                    px = E2.py_manage(O, H, L, C, i, s, E, stop, float("nan"), j, jx, 0, slip, tick)[0]
                elif fam == 9:
                    if isinstance(p["win"], int):
                        a, b = 60 * p["win"], 60 * p["win"] + 60
                    else:
                        if M.wday[i] != int(p["win"][2]):
                            continue
                        a, b = M.d0, M.d1
                    eb = [j for j in bars if a <= j < a + 5]
                    if not eb:
                        continue
                    s, j = p["side"], eb[0]
                    E = O[i, j] + s * slip
                    px = E2.py_manage(O, H, L, C, i, s, E, float("nan"), float("nan"), j, b, 0, slip, tick)[0]
                else:
                    R = M.ph[i] - M.pl[i]
                    if math.isnan(R) or math.isnan(M.dopen[i]):
                        continue
                    up, dn = M.dopen[i] + p["k"] * R, M.dopen[i] - p["k"] * R
                    jb = minute("13:00") if p["cut"] == "13:00" else M.d1
                    fill = None
                    for j in [j for j in bars if M.d0 <= j < jb]:
                        u, d_ = H[i, j] >= up, L[i, j] <= dn
                        if u and d_:
                            break
                        if u or d_:
                            s = 1 if u else -1
                            fill = (s, j, max(up, O[i, j]) if u else min(dn, O[i, j]))
                            break
                    if fill is None:
                        continue
                    s, j, raw = fill
                    E = raw + s * slip
                    stop = (dn if s > 0 else up) if p["stop"] == "level" else E - s * p["stop"] * M.adr[i]
                    px = E2.py_manage(O, H, L, C, i, s, E, stop, float("nan"), j, M.d1, 1, slip, tick)[0]
                mine[i] = (px - E) * s
            assert np.allclose(mine, pts, atol=1e-6), (mkt, c["fam"], c["p"], np.flatnonzero(~np.isclose(mine, pts))[:5])
            cnt += 1
    return f"check: families 1, 2, 4, 9 and 10 written again in plain Python equal the kernels on every session ({cnt} settings, {' and '.join(mkts)})"


def check_lookahead(MK, allc, markets=MKTS):
    """Sample trades of every family: with every bar after the entry minute removed from that session (and from the
    signal market's session for family 11), the kernel takes the same entry."""
    import copy
    rng = np.random.default_rng(11)
    nchk = 0
    for fam in FAMS:
        for mkt in markets:
            cs = [c for c in allc if c["fam"] == fam and c["mkt"] == mkt]
            if not cs:
                continue
            c = cs[int(rng.integers(len(cs)))]
            pts, ntr, log, k = run_config(MK, c, log_n=200000)
            if k == 0:
                continue
            rows = log[rng.choice(k, size=min(6, k), replace=False)]
            for r in rows:
                i, j = int(r[0]), int(r[3])
                MK2 = {}
                for nm, M in MK.items():
                    M2 = copy.copy(M)
                    if nm == mkt or (fam == 11 and nm == c["p"]["src"]):
                        if nm == mkt:
                            ii = i
                        else:
                            pos = {int(d): q for q, d in enumerate(M.days)}
                            ii = pos[int(MK[mkt].days[i])]
                        M2.O, M2.H, M2.L, M2.C, M2.CF = (A.copy() for A in (M.O, M.H, M.L, M.C, M.CF))
                        for A in (M2.O, M2.H, M2.L, M2.C):
                            A[ii, j + 1:] = np.nan
                        if nm != mkt:                          # the signal market: nothing at or after the entry minute
                            for A in (M2.O, M2.H, M2.L, M2.C):
                                A[ii, j:] = np.nan
                        cf = M2.C[ii].copy()
                        for q in range(1, NM):
                            if math.isnan(cf[q]):
                                cf[q] = cf[q - 1]
                        M2.CF[ii] = cf
                    MK2[nm] = M2
                _, _, log2, k2 = run_config(MK2, c, log_n=200000)
                same = [q for q in log2[:k2] if int(q[0]) == i and int(q[3]) == j]
                assert same and int(same[0][1]) == int(r[1]) and abs(same[0][4] - r[4]) < 1e-9, (c["id"], i, j)
                nchk += 1
    return f"check: look-ahead: {nchk} sampled entries of every family and market are unchanged with the bars after the entry removed"


def main2(dcfd, dgc, dnq, dmnq, dfx, out):
    """Stage 2 (currencies and silver), the same rules: checks, design screen, guard, deep stage, the test once."""
    os.makedirs(out, exist_ok=True)
    MK = load_all(dcfd, dgc, dnq, dmnq, dfx, markets=MKTS + MKTS2)
    G["MK"] = MK
    allc = configs_stage2()
    lines = [f"stage 2 configurations: {len(allc)}"]
    lines += run_checks(MK, [c for c in allc if c.get("group") != "F11new"], markets=MKTS2, ind_mkts=("6E", "SIL"))
    print("\n".join(lines), flush=True)
    with get_context("fork").Pool(4) as pool:
        full = dict(pool.map(_job_design, allc, chunksize=8))
    res = {k: v[0] for k, v in full.items()}
    G["units"] = {k: v[1] for k, v in full.items()}
    G["trs"] = {k: v[2] for k, v in full.items()}
    with open(os.path.join(out, "design_all_stage2.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["id", "family", "market", "design_t", "design_trades", "design_usd", "usd_trade", "years_pos"])
        for c in allc:
            s_ = res[c["id"]]
            w.writerow([c["id"], c["fam"], c["mkt"], round(s_["t"], 3), s_["trades"], round(s_["usd"], 2), round(s_["usd_trade"], 2),
                        f"{s_['years_pos']}/{s_['years']}"])
    rng = np.random.default_rng(41)
    groups = [(f"F{f} {FAMS[f]}, {m}", f, m, None) for f in FAMS for m in MKTS2] + \
             [(f"F11 across markets (stage-2 sources), {m}", 11, m, "F11new") for m in MKTS]
    picks = []
    for lab, fam, mkt, grp in groups:
        cs = [c for c in allc if c["fam"] == fam and c["mkt"] == mkt and c.get("group") == grp and res[c["id"]]["trades"] >= 150]
        if not cs:
            lines.append(f"{lab}: no setting with 150 design trades")
            continue
        best = max(cs, key=lambda c: res[c["id"]]["t"])
        X = np.array([G["units"][c["id"]] for c in cs], dtype=float)
        n = X.shape[1]
        S = rng.choice((-1.0, 1.0), size=(n, 400))
        M1 = X @ S / n
        SS = (X ** 2).sum(axis=1)[:, None]
        T = M1 / np.sqrt(np.maximum(SS - n * M1 ** 2, 1e-300) / (n - 1)) * math.sqrt(n)
        crit = float(np.percentile(T.max(axis=0), 95))
        tb = res[best["id"]]["t"]
        passed = tb >= 3.0 and tb > crit
        picks.append(dict(c=best, t=tb, crit=crit, passed=passed, nset=len(cs), grp=grp))
        lines.append(f"{lab}: pick {best['id']} design t {tb:.2f} ({res[best['id']]['trades']} trades); family guard {crit:.2f} "
                     f"over {len(cs)} settings -> {'GUARDED' if passed else 'fails the guard'}")
    print("\n".join(lines[-len(picks):]), flush=True)
    finals = []
    for pk in [p for p in picks if p["passed"]]:
        cands, axes = deep_grid(pk["c"])
        if pk["grp"]:
            cands = [dict(c, group=pk["grp"]) for c in cands]
        with get_context("fork").Pool(4) as pool:
            dres = {k: v[0] for k, v in pool.map(_job_design, cands, chunksize=4)}
        elig = [c for c in cands if dres[c["id"]]["trades"] >= 150]

        def robust(c):
            ts = [dres[c["id"]]["t"]] + [dres[d["id"]]["t"] for d in neighbours_in(elig, axes, c)]
            return float(np.median(ts))
        final = max(elig, key=robust)
        wf = walk_forward(MK, [c for c in allc if c["fam"] == pk["c"]["fam"] and c["mkt"] == pk["c"]["mkt"]
                                and c.get("group") == pk["grp"]])
        finals.append(dict(pick=pk, final=final, design=dres[final["id"]], robust=robust(final), deep_n=len(cands), wf=wf))
        lines.append(f"deep F{pk['c']['fam']} {pk['c']['mkt']}: {len(cands)} settings around the pick; final {final['id']} "
                     f"(design t {dres[final['id']]['t']:.2f}, neighbourhood median {robust(final):.2f}); walk-forward on "
                     f"the design years t {wf:.2f}")
    surv = []
    for f in finals:
        s_, _ = summarize(MK, f["final"], TST)
        s2, _ = summarize(MK, f["final"], TST, slip_ticks=2.0)
        ok = s_["t"] >= 2.0 and s_["years_pos"] >= 5 and s2["mean_unit"] > 0 and s_["trades"] >= 100
        f["test"], f["test2"], f["survivor"] = s_, s2, ok
        lines.append(f"TEST {f['final']['id']}: t {s_['t']:.2f}, {s_['trades']} trades, ${s_['usd']:,.0f} at 1 contract "
                     f"(${s_['usd_trade']:.2f} a trade), years positive {s_['years_pos']}/{s_['years']}, at 2 ticks mean "
                     f"{s2['mean_unit']:+.4f} ADR -> {'SURVIVOR' if ok else 'fails'}")
        if ok:
            surv.append(f)
    lines.append(f"stage 2 survivors: {len(surv)}" + (": " + ", ".join(f["final"]["id"] for f in surv) if surv else ""))
    json.dump([dict(pick=f["pick"]["c"]["id"], final=f["final"]["id"], design=f["design"], test=f["test"], test2=f["test2"],
                    survivor=f["survivor"], robust=f["robust"], wf=f["wf"]) for f in finals],
              open(os.path.join(out, "finals_stage2.json"), "w"), indent=1, default=float)
    open(os.path.join(out, "decision_stage2.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines[-(len(finals) * 2 + 1):]), flush=True)


def walk_forward3(MK, cs):
    """Round 43: each design year from 2021 on, the best setting (150+ trades pro rata) on the years before it."""
    M = MK[cs[0]["mkt"]]
    yr = M.year[period_mask(M, DES)]
    out = []
    for y in (2021, 2022):
        tr, te = yr < y, yr == y
        need = 150 * (y - 2019) / 4
        el = [c for c in cs if G["trs"][c["id"]][tr].sum() >= need]
        if el:
            b = max(el, key=lambda c: tstat(G["units"][c["id"]][tr]))
            out.append(G["units"][b["id"]][te])
    return tstat(np.concatenate(out)) if out else 0.0


def main3(dcfd, dgc, dnq, dmnq, dfx, out):
    """Round 43 (PREREG_R43.md): today's market. Design 2019-22, test 2023-26 once; all 11 markets and every pair."""
    global DES, TST
    DES, TST = ("2019-01-01", "2022-12-31"), ("2023-01-01", "2026-11-13")
    os.makedirs(out, exist_ok=True)
    allm = MKTS + MKTS2
    MK = load_all(dcfd, dgc, dnq, dmnq, dfx, markets=allm)
    G["MK"] = MK
    allc = configs(allm, srcs=allm)
    lines = [f"round 43 configurations: {len(allc)} on {len(allm)} markets; design {DES[0]} - {DES[1]}, test {TST[0]} - {TST[1]}"]
    lines += run_checks(MK, allc, markets=allm, ind_mkts=("ES", "6B"))
    print("\n".join(lines), flush=True)
    with get_context("fork").Pool(4) as pool:
        full = dict(pool.map(_job_design, allc, chunksize=8))
    res = {k: v[0] for k, v in full.items()}
    G["units"] = {k: v[1] for k, v in full.items()}
    G["trs"] = {k: v[2] for k, v in full.items()}
    with open(os.path.join(out, "design_all.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["id", "family", "market", "design_t", "design_trades", "design_usd", "usd_trade", "years_pos"])
        for c in allc:
            s_ = res[c["id"]]
            w.writerow([c["id"], c["fam"], c["mkt"], round(s_["t"], 3), s_["trades"], round(s_["usd"], 2), round(s_["usd_trade"], 2),
                        f"{s_['years_pos']}/{s_['years']}"])
    rng = np.random.default_rng(43)
    picks = []
    for fam in FAMS:
        for mkt in allm:
            lab = f"F{fam} {FAMS[fam]}, {mkt}"
            cs = [c for c in allc if c["fam"] == fam and c["mkt"] == mkt and res[c["id"]]["trades"] >= 150]
            if not cs:
                lines.append(f"{lab}: no setting with 150 design trades")
                continue
            best = max(cs, key=lambda c: res[c["id"]]["t"])
            X = np.array([G["units"][c["id"]] for c in cs], dtype=float)
            n = X.shape[1]
            S = rng.choice((-1.0, 1.0), size=(n, 400))
            M1 = X @ S / n
            SS = (X ** 2).sum(axis=1)[:, None]
            T = M1 / np.sqrt(np.maximum(SS - n * M1 ** 2, 1e-300) / (n - 1)) * math.sqrt(n)
            crit = float(np.percentile(T.max(axis=0), 95))
            tb = res[best["id"]]["t"]
            passed = tb >= 3.0 and tb > crit
            picks.append(dict(c=best, t=tb, crit=crit, passed=passed, nset=len(cs)))
            lines.append(f"{lab}: pick {best['id']} design t {tb:.2f} ({res[best['id']]['trades']} trades); family guard "
                         f"{crit:.2f} over {len(cs)} settings -> {'GUARDED' if passed else 'fails the guard'}")
    print("\n".join(lines[-len(picks):]), flush=True)
    finals = []
    for pk in [p for p in picks if p["passed"]]:
        cands, axes = deep_grid(pk["c"])
        with get_context("fork").Pool(4) as pool:
            dres = {k: v[0] for k, v in pool.map(_job_design, cands, chunksize=4)}
        elig = [c for c in cands if dres[c["id"]]["trades"] >= 150]

        def robust(c):
            ts = [dres[c["id"]]["t"]] + [dres[d["id"]]["t"] for d in neighbours_in(elig, axes, c)]
            return float(np.median(ts))
        final = max(elig, key=robust)
        wf = walk_forward3(MK, [c for c in allc if c["fam"] == pk["c"]["fam"] and c["mkt"] == pk["c"]["mkt"]])
        finals.append(dict(pick=pk, final=final, design=dres[final["id"]], robust=robust(final), deep_n=len(cands), wf=wf))
        lines.append(f"deep F{pk['c']['fam']} {pk['c']['mkt']}: {len(cands)} settings around the pick; final {final['id']} "
                     f"(design t {dres[final['id']]['t']:.2f}, neighbourhood median {robust(final):.2f}); walk-forward t {wf:.2f}")
    surv = []
    for f in finals:
        s_, _ = summarize(MK, f["final"], TST)
        s2, _ = summarize(MK, f["final"], TST, slip_ticks=2.0)
        ok = s_["t"] >= 2.0 and s_["years_pos"] >= 3 and s2["mean_unit"] > 0 and s_["trades"] >= 100
        f["test"], f["test2"], f["survivor"] = s_, s2, ok
        lines.append(f"TEST {f['final']['id']}: t {s_['t']:.2f}, {s_['trades']} trades, ${s_['usd']:,.0f} at 1 contract "
                     f"(${s_['usd_trade']:.2f} a trade), years positive {s_['years_pos']}/{s_['years']}, at 2 ticks mean "
                     f"{s2['mean_unit']:+.4f} ADR -> {'SURVIVOR' if ok else 'fails'}")
        if ok:
            surv.append(f)
    lines.append(f"round 43 survivors: {len(surv)}" + (": " + ", ".join(f["final"]["id"] for f in surv) if surv else ""))
    json.dump([dict(pick=f["pick"]["c"]["id"], final=f["final"]["id"], design=f["design"], test=f["test"], test2=f["test2"],
                    survivor=f["survivor"], robust=f["robust"], wf=f["wf"]) for f in finals],
              open(os.path.join(out, "finals.json"), "w"), indent=1, default=float)
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines[-(len(finals) * 2 + 1):]), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "run":
        main(*sys.argv[2:7])
    elif sys.argv[1] == "run2":
        main2(*sys.argv[2:8])
    elif sys.argv[1] == "run3":
        main3(*sys.argv[2:8])
