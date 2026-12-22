#!/usr/bin/env python3
"""Round 59, part 6: machine learning. Every January a model is trained on all the years before (from 2011) and trades the new
year untouched: 15-minute bars of the day session and the hours before it, 40 features known at the bar's close, target = the
next 60 minutes' move in ADR units. Models: ridge regression, logistic regression, random forest, gradient-boosted trees,
a small neural network, k nearest neighbours; per market, and one model over all seven markets. A trade is taken when the
prediction is among the strongest 10% (2%) of the training years', and held for 60 minutes, one position at a time.
Usage: r59_ml.py DATA_DIR OUT_DIR   (needs scikit-learn)"""
import os
import sys
import time
import warnings
from multiprocessing import Pool

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):           # one thread each: four markets run side by side
    os.environ.setdefault(_v, "1")
import numpy as np  # noqa: E402

warnings.filterwarnings("ignore")
np.seterr(all="ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r59_engine as E  # noqa: E402
import r59_more  # noqa: E402
import r59_ta as T  # noqa: E402
from r59_book import C as Ctx  # noqa: E402
from r59_sys import L_  # noqa: E402

TF, HOLD = 15, 60


def features(M):
    c = Ctx(M)
    x = c.X(TF)
    B = x.B
    a = B.s(c.adr)
    F, N = [], []

    def add(n, v):
        N.append(n)
        F.append(np.nan_to_num(np.clip(np.asarray(v, float), -20, 20), nan=0.0))
    for k in (1, 2, 4, 8, 16, 32, 64, 91):
        add(f"move {k}", (x.c - L_(x.c, k)) / a)
    for n in (9, 21, 50, 200):
        add(f"ema {n}", (x.c - x.ema(n)) / a)
    add("ema 9-21", (x.ema(9) - x.ema(21)) / a)
    for n in (2, 5, 14):
        add(f"rsi {n}", x.rsi(n) / 50 - 1)
    add("stoch", x.stoch()[0] / 50 - 1)
    add("%b", (x.c - x.sma(20)) / np.maximum(2 * x.std(20), 1e-12))
    add("macd", x.macd()[2] / a * 5)
    add("atr", x.atr(14) / a * 5)
    add("adx", x.dmi()[2] / 50)
    r = np.maximum(x.h - x.l, 1e-12)
    add("close in bar", (x.c - x.l) / r - 0.5)
    add("body", (x.c - x.o) / a * 5)
    add("volume", np.log(np.maximum(x.v, 1e-12) / np.maximum(T.sma(x.v, 20), 1e-12)))
    add("vwap", (x.c - x.vwap(0)) / a)
    lo, hi = low_run_all(x)
    add("in session range", (x.c - lo) / np.maximum(hi - lo, 1e-12) - 0.5)
    add("range used", (hi - lo) / a)
    add("since session open", (x.c - B.s(M.fo)) / a)
    do = np.where(B.t1 > c.d0, B.s(M.do), x.c)
    add("since day open", (x.c - do) / a)
    pc, ph, pl = c.p(M.dc), c.p(M.dh), c.p(M.dl)
    add("from yesterday's close", (x.c - B.s(pc)) / a)
    add("from yesterday's high", (x.c - B.s(ph)) / a)
    add("from yesterday's low", (x.c - B.s(pl)) / a)
    add("yesterday", B.s(c.p(M.dc - M.do)) / a)
    for k in (5, 20):
        add(f"{k} days", B.s(pc - c.p(M.dc, k + 1)) / a / np.sqrt(k))
    add("adr change", B.s(np.log(c.adr / np.maximum(c.p(c.adr, 20), 1e-12))))
    t = B.t1 / 1440 * 2 * np.pi
    add("sin", np.sin(t))
    add("cos", np.cos(t))
    add("day session", (B.t1 >= c.d0) * 1.0)
    for d in (0, 4):
        add(f"weekday {d}", B.s(M.wday == d))
    x2, h, l, e, sa = r59_more.sis(c, TF)
    for k in (1, 4, 16):
        add(f"sister move {k}", (e - L_(e, k)) / sa)
    X = np.array(F, np.float32).T
    j0, j1 = B.t1, np.minimum(B.t1 + HOLD, M.end[B.I] - 1)
    ok = M.ok[B.I] & (B.t1 >= 360) & (B.t1 <= E.minute("15:15")) & (j1 > j0) & (B.t1 < M.end[B.I]) & (np.arange(x.n) > 300)
    y = np.where(ok, (M.O[B.I, np.minimum(j1, E.NM - 1)] - M.O[B.I, np.minimum(j0, E.NM - 1)]) / a, 0.0)
    return X, y.astype(np.float32), ok, B, N


def low_run_all(x):
    return x.B.cummin(x.l, 0, E.NM), x.B.cummax(x.h, 0, E.NM)


def models():
    from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
    from sklearn.linear_model import LogisticRegression, Ridge
    from sklearn.neighbors import KNeighborsRegressor
    from sklearn.neural_network import MLPRegressor
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    return {
        "ridge regression": (lambda: make_pipeline(StandardScaler(), Ridge(alpha=300.0)), 0),
        "logistic regression": (lambda: make_pipeline(StandardScaler(), LogisticRegression(C=0.01, max_iter=300)), 0),
        "random forest": (lambda: RandomForestRegressor(200, max_depth=7, min_samples_leaf=200, max_features=0.3, max_samples=0.3, n_jobs=1, random_state=59), 60000),
        "gradient-boosted trees": (lambda: HistGradientBoostingRegressor(max_iter=150, learning_rate=0.03, max_leaf_nodes=15, min_samples_leaf=300, l2_regularization=10, random_state=59), 0),
        "neural network": (lambda: make_pipeline(StandardScaler(), MLPRegressor(hidden_layer_sizes=(32, 16), alpha=1.0, learning_rate_init=1e-3, max_iter=15, early_stopping=True, random_state=59)), 0),
        "50 nearest neighbours": (lambda: make_pipeline(StandardScaler(), KNeighborsRegressor(50)), 40000),
    }


def fit_predict(name, X, y, tr, te):
    mk, cap = models()[name]
    i = np.flatnonzero(tr)
    if cap and len(i) > cap:
        i = np.random.default_rng(59).choice(i, cap, replace=False)
    m = mk()
    if name == "logistic regression":
        m.fit(X[i], y[i] > 0)
        f = lambda Z: m.predict_proba(Z)[:, 1] - 0.5
    else:
        m.fit(X[i], np.clip(y[i], -1.5, 1.5))
        f = lambda Z: m.predict(Z)
    k = i if len(i) <= 30000 else np.random.default_rng(1).choice(i, 30000, replace=False)
    p0 = np.abs(f(X[k]))
    return f(X[te]), np.quantile(p0, 0.90), np.quantile(p0, 0.98)


def trade(M, B, sig):
    return E.run(B, sig > 0, sig < 0, mh=HOLD, w=(360, E.minute("15:20")), jx="16:35")


def one(a):
    mk, dd = a
    t = time.time()
    M = E.Market(mk, dd)
    r59_more.OTHER[r59_more.PAIR[mk]] = E.Market(r59_more.PAIR[mk], dd)
    X, y, ok, B, N = features(M)
    yr = M.year[B.I]
    rows = []
    for name in models():
        s10, s2 = np.zeros(len(y)), np.zeros(len(y))
        for Y in range(2013, 2027):
            te = ok & (yr == Y)
            if not te.any():
                continue
            # the training years end a session before the new year: their targets are finished
            p, q10, q2 = fit_predict(name, X, y, ok & (yr < Y), te)
            s10[te], s2[te] = np.where(np.abs(p) > q10, np.sign(p), 0), np.where(np.abs(p) > q2, np.sign(p), 0)
        for lab, s in (("strongest 10%", s10), ("strongest 2%", s2)):
            rows.append((name + ", walk-forward", "machine learning, walk-forward", lab) + trade(M, B, s))
    np.savez(os.path.join(sys.argv[2], f"ml_{mk}.npz"), X=X, y=y, ok=ok, yr=yr)
    return mk, rows, time.time() - t


def pooled(dd, out):
    """one model for all seven markets"""
    Z = {mk: np.load(os.path.join(out, f"ml_{mk}.npz")) for mk in E.MARKETS}
    rows = {mk: [] for mk in E.MARKETS}
    for name in ("ridge regression", "gradient-boosted trees"):
        sig = {mk: [np.zeros(len(z["y"])), np.zeros(len(z["y"]))] for mk, z in Z.items()}
        for Y in range(2013, 2027):
            X = np.concatenate([z["X"][z["ok"] & (z["yr"] < Y)] for z in Z.values()])
            y = np.concatenate([z["y"][z["ok"] & (z["yr"] < Y)] for z in Z.values()])
            Xt = [z["X"][z["ok"] & (z["yr"] == Y)] for z in Z.values()]
            A = np.concatenate([X] + Xt)
            tr, te = np.arange(len(A)) < len(X), np.arange(len(A)) >= len(X)
            p, q10, q2 = fit_predict(name, A, np.r_[y, np.zeros(len(A) - len(X), np.float32)], tr, te)
            k = 0
            for (mk, z), xt in zip(Z.items(), Xt):
                i = np.flatnonzero(z["ok"] & (z["yr"] == Y))
                v = p[k: k + len(xt)]
                k += len(xt)
                sig[mk][0][i], sig[mk][1][i] = np.where(np.abs(v) > q10, np.sign(v), 0), np.where(np.abs(v) > q2, np.sign(v), 0)
        for mk in E.MARKETS:
            M = E.Market(mk, dd)
            for lab, s in zip(("strongest 10%", "strongest 2%"), sig[mk]):
                rows[mk].append((name + ", one model for seven markets", "machine learning, walk-forward", lab) + trade(M, M.bars(TF), s))
    return rows


if __name__ == "__main__":
    dd, out = sys.argv[1:3]
    from r59_run import save
    os.makedirs(out, exist_ok=True)
    keep = {}
    with Pool(4) as p:
        for mk, rows, s in p.imap_unordered(one, [(m, dd) for m in E.MARKETS]):
            keep[mk] = rows
            print(f"{mk}: {len(rows)} versions, {s:.0f} s", flush=True)
    more = pooled(dd, out)
    for mk in E.MARKETS:
        save(mk, "ml", keep[mk] + more[mk], E.Market(mk, dd))
    print("machine learning:", sum(len(keep[m]) + len(more[m]) for m in keep), "versions stored")
