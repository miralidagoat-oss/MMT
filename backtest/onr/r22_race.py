#!/usr/bin/env python3
"""Round 22 (PREREG_R22.md): a race-optimal evaluation.

usage: ONR_OD_K=0.05 python3 -I r22_race.py screen MNQ_DIR NQ1719_DIR OUT_DIR
       ONR_OD_K=0.05 python3 -I r22_race.py plan MNQ_DIR OUT_DIR I     (race-optimal policy I in your plan)

Builds the model of the Lucid 25K race (40% rule) from half A's sessions, solves the 25 race-optimal policies (each
maximizes P(pass) - lambda x sessions, lambda = 0.01 x 1.15^i) by policy iteration, checks the solver (a Monte Carlo of
the model for every policy; a separately written value iteration on a synthetic race; the grid's moves against
Lucid's rules in $), runs the 25 policies, the 4 Grossman-Zhou rules and as-now on the real order of sessions in half A,
half B and the NQ years (as-now checked against account.run_eval on every start), applies rules 1-2 and, for a pick,
recomputes its half-B trades on the raw bars. Writes to OUT_DIR: models.csv (every policy in the model), policies.txt
(what each policy does in five states of the race), candidates.csv (every candidate in every period), decision.txt.
"""
import csv
import math
import os
import sys
from multiprocessing import get_context

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import account as A  # noqa: E402
import be_test as BT  # noqa: E402
import engine as E  # noqa: E402
import r7_accounts as X  # noqa: E402
import research4 as R4  # noqa: E402

SPLIT = "2022-12-01"
SLIP = 0.75 * 0.25
COMM = A.COMM_RT
LAMBDAS = [0.01 * 1.15 ** i for i in range(25)]
GZ_K = (0.4, 0.5, 0.6, 0.8)
STOP_UNITS = np.arange(1, 40)                              # stop = $25 x m x unit: $25 - $975 at 25K
TSHARES = np.round(np.arange(0.10, 1.0001, 0.05), 2)       # target = share x 40% of the profit target: $50 - $500
LEGS = ("O", "W", "S")                                     # overnight; drive 0.05-0.10 ADR; drive >= 0.10 ADR
G = {}


# ------------------------------------------------------------------------------------------------ the race on a grid
class Grid:
    """Balance index i (balance = (i - I0) x u) and high index p (high = p x u), or p = PL once the floor has stopped at
    +lock. Alive: cushion >= 50 x m and balance under the target."""

    def __init__(self, mll, target, lock, u, m, stops, targets):
        self.mll, self.target, self.lock, self.u, self.m = mll, target, lock, u, m
        self.I0 = int(round(mll / u))
        self.IP = self.I0 + int(round(target / u))
        self.PL = int(round((mll + lock) / u))
        self.FL = self.I0 + int(round(lock / u))
        st = [(p, i) for p in range(self.PL) for i in range(p + 2, min(p + self.I0, self.IP - 1) + 1)]
        st += [(self.PL, i) for i in range(self.FL + 2, self.IP)]
        self.states, self.index, self.n = st, {s: k for k, s in enumerate(st)}, len(st)
        self.floor = np.array([self.FL if p == self.PL else p for p, _ in st])
        self.cushion = np.array([(i - f) * u for (_, i), f in zip(st, self.floor)], dtype=float)
        self.bal = np.array([(i - self.I0) * u for _, i in st], dtype=float)
        self.stops, self.targets = np.asarray(stops, float), np.asarray(targets, float)
        self.menu = [(float(s), float(t)) for s in self.stops for t in self.targets]
        self.NA = len(self.menu)
        mst = np.array([a[0] for a in self.menu])
        self.feas = mst[None, :] <= self.cushion[:, None] - 5.0 * m + 1e-9
        self.omin = -int(math.ceil(self.cushion.max() / u)) - 2
        self.omax = int(math.ceil(self.targets.max() / u)) + 1
        self.noff = self.omax - self.omin + 1
        self.fresh = self.index[(0, self.I0)]
        self.nxt = np.array([[self.step(p, i, o) for o in range(self.omin, self.omax + 1)] for p, i in st], dtype=np.int64)

    def step(self, p, i, o):
        """Next state index, or n (fail) / n + 1 (pass), after a session moving the balance by o steps."""
        f = self.FL if p == self.PL else p
        j = i + o
        if j <= f:
            return self.n
        if j >= self.IP:
            return self.n + 1
        q = p if p == self.PL else max(p, j - self.I0)
        q = self.PL if q >= self.PL else q
        if j - (self.FL if q == self.PL else q) < 2:
            return self.n                       # abandoned before the next session: a fail, that session not used
        return self.index[(q, j)]

    def state_of(self, pnl, peak):
        locked = peak >= self.mll + self.lock
        p = self.PL if locked else min(int(round(peak / self.u)), self.PL - 1)
        f = self.FL if locked else p
        hi = self.IP - 1 if locked else min(p + self.I0, self.IP - 1)
        return self.index[(p, min(max(int(round(pnl / self.u)) + self.I0, f + 2), hi))]


def grid_for(size):
    R = A.RULES[size]
    m = R["mll"] / 1000.0
    return Grid(R["mll"], R["target"], 100.0, 25.0 * m, m, 25.0 * m * STOP_UNITS, 0.4 * R["target"] * TSHARES)


# ------------------------------------------------------------------------------------------------ trades and signals
def signal_of(S, d):
    """(overnight side or 0, drive side or 0, drive kind 'W' / 'S' / None), with the evaluation's rules: no overnight
    trade into Thursday / first-Friday news, no drive on half days, the drive at 0.05 ADR."""
    r = S.S[d]
    if np.isnan(r["adr"]):
        return 0, 0, None
    so = S.on_side(d)
    so = so if (so != 0 and not A.news_night(d)) else 0
    sd = 0 if A.is_half(d) else S.od_side(d, 0.05)
    return so, sd, (None if sd == 0 else ("S" if S.od_side(d, 0.10) != 0 else "W"))


def trade(S, d, leg, side, sl, tp, R, slip=SLIP, comm=COMM):
    """The evaluation's bracket trade with stop sl and target tp in $ (account.eval_bracket's contracts and commission,
    account.EvalAccount's entry and exit): net $."""
    r = S.S[d]
    n = int(max(1.0, min(float(R["evalmax"]), math.floor((sl + tp) / (1.0 * r["adr"] * A.PV) + 0.5))))
    G["last_n"] = n
    sl = sl - n * comm
    E0 = r[leg]["E"] + side * slip
    px, _ = A.bracket_exit(r[leg]["w"], side, E0, sl / (n * A.PV), tp / (n * A.PV), slip)
    return (px - E0) * side * n * A.PV - n * comm


class PolicyEval:
    """account.EvalAccount (Lucid, improved, one bracket a session) with the bracket and the choice to trade or skip
    taken from policy(acct, leg, cushion) -> (stop $, target $) or None; the stop never above the cushion less 5 x m."""

    def __init__(self, S, policy, size=25, slip=SLIP, comm=COMM, cons=0.4, lock=100.0, **_):
        self.S, self.policy, self.slip, self.comm, self.cons, self.lock = S, policy, slip, comm, cons, lock
        self.R = A.RULES[size]
        self.m = self.R["mll"] / 1000.0
        self.pnl = self.peak = self.best = 0.0
        self.trades = 0

    def step(self, d):
        S, r, R, m = self.S, self.S.S[d], self.R, self.m
        fl = self.lock if self.peak >= R["mll"] + self.lock else self.peak - R["mll"]
        cushion = self.pnl - fl
        if cushion < 50.0 * m:
            return "dead"
        day, traded = 0.0, False
        if not np.isnan(r["adr"]):
            so, sd, kind = signal_of(S, d)
            if so != 0:
                act = self.policy(self, "O", cushion)
                if act is not None:
                    day = trade(S, d, "on", so, min(act[0], cushion - 5.0 * m), act[1], R, self.slip, self.comm)
                    traded = True
            if not traded and sd != 0:
                act = self.policy(self, kind, cushion)
                if act is not None:
                    day = trade(S, d, "od", sd, min(act[0], cushion - 5.0 * m), act[1], R, self.slip, self.comm)
                    traded = True
        self.trades += traded
        self.pnl += day
        if traded:
            self.best = max(self.best, day)
        if self.pnl <= fl:
            return "fail"
        self.peak = max(self.peak, self.pnl)
        if self.pnl >= max(R["target"], self.best / self.cons):
            return "pass"
        return None


def asnow_policy(acct, leg, cushion):
    """Today's bracket (account.eval_bracket): stop cap $600 x m, target min(40% of the target, still needed + $15 x m)."""
    R, m = acct.R, acct.m
    need = max(R["target"], acct.best / acct.cons)
    return 600.0 * m * 1.0, max(20.0 * m, min(R["target"] * acct.cons * 1.0, max(need - acct.pnl, 0.0) + 15.0 * m))


class GZPolicy:
    """Grossman-Zhou: stop = k x (cushion - $5 x m); target and signals as now."""

    def __init__(self, k):
        self.k = k

    def __call__(self, acct, leg, cushion):
        return self.k * (cushion - 5.0 * acct.m), asnow_policy(acct, leg, cushion)[1]


class DPPolicy:
    def __init__(self, grid, pol):
        self.grid, self.pol = grid, pol

    def __call__(self, acct, leg, cushion):
        a = self.pol[leg][self.grid.state_of(acct.pnl, acct.peak)]
        return None if a < 0 else self.grid.menu[a]


# ------------------------------------------------------------------------------------------------ the model and solver
class Model:
    """Half A's sessions as equally likely draws: P(overnight signal), P(drive kind | overnight signal or not), and per
    kind and menu bracket the distribution of the session's $ result in grid steps."""

    def __init__(self, grid, info, xo, xd):
        so = np.array([s[0] != 0 for s in info])
        kind = np.array([s[2] or "-" for s in info])
        self.pO = float(so.mean())
        self.q1 = {t: float(np.mean(kind[so] == t)) for t in ("-", "W", "S")}
        self.q0 = {t: float(np.mean(kind[~so] == t)) for t in ("-", "W", "S")}
        self.H, self.off = {}, {}
        for leg, x in (("O", xo[so]), ("W", xd[kind == "W"]), ("S", xd[kind == "S"])):
            o = np.clip(np.rint(x / grid.u).astype(np.int64), grid.omin, grid.omax) - grid.omin
            self.off[leg] = o
            self.H[leg] = np.stack([np.bincount(o[:, a], minlength=grid.noff) for a in range(grid.NA)]) / len(o)


def tables(S, ks, grid, R):
    info = [signal_of(S, S.days[k]) for k in ks]
    xo = np.full((len(ks), grid.NA), np.nan)
    xd = np.full((len(ks), grid.NA), np.nan)
    for j, (k, (so, sd, _)) in enumerate(zip(ks, info)):
        d = S.days[k]
        for a, (sl, tp) in enumerate(grid.menu):
            if so != 0:
                xo[j, a] = trade(S, d, "on", so, sl, tp, R)
            if sd != 0:
                xd[j, a] = trade(S, d, "od", sd, sl, tp, R)
    return info, xo, xd


def evaluate(grid, mdl, pol):
    """P(pass) and E[sessions] from every state under policy pol (exact linear solve)."""
    n, rows = grid.n, np.arange(grid.n)
    P = np.zeros((n, n + 2))
    take_o = pol["O"] >= 0
    w = {t: (1 - mdl.pO) * mdl.q0[t] + np.where(take_o, 0.0, mdl.pO * mdl.q1[t]) for t in ("-", "W", "S")}
    stay = w["-"].copy()

    def add(weight, leg, acts):
        on = (acts >= 0) & (weight > 0)
        r = rows[on]
        np.add.at(P, (np.repeat(r, grid.noff), grid.nxt[r].ravel()), (mdl.H[leg][acts[on]] * weight[on, None]).ravel())
    add(np.where(take_o, mdl.pO, 0.0), "O", pol["O"])
    for t in ("W", "S"):
        add(w[t], t, pol[t])
        stay += np.where(pol[t] >= 0, 0.0, w[t])
    P[rows, rows] += stay
    assert np.allclose(P.sum(axis=1), 1.0, atol=1e-12)
    sol = np.linalg.solve(np.eye(n) - P[:, :n], np.column_stack([P[:, n + 1], np.ones(n)]))
    return sol[:, 0], sol[:, 1]


def improve(grid, mdl, V, pol):
    n, rows = grid.n, np.arange(grid.n)
    M = np.concatenate([V, [0.0, 1.0]])[grid.nxt]
    Q = {}
    for leg in LEGS:
        q = M @ mdl.H[leg].T
        q[~grid.feas] = -np.inf
        Q[leg] = q
    new, ds = {}, {}

    def choose(q, cur):
        c = np.where(cur >= 0, cur, q.shape[1] - 1)
        best, arg = q.max(axis=1), q.argmax(axis=1)
        ch = np.where(q[rows, c] >= best - 1e-12, c, arg)       # keep the current choice on a tie
        return np.where(ch == q.shape[1] - 1, -1, ch), q[rows, ch]
    for t in ("W", "S"):
        new[t], ds[t] = choose(np.column_stack([Q[t], V]), pol[t])
    skip_o = mdl.q1["-"] * V + mdl.q1["W"] * ds["W"] + mdl.q1["S"] * ds["S"]
    new["O"], _ = choose(np.column_stack([Q["O"], skip_o]), pol["O"])
    return new


def asnow_grid(grid):
    """Today's bracket on the grid (the menu stop at or under it, the menu target at or over it): the solver's start."""
    m = grid.m
    sl = np.minimum(600.0 * m, grid.cushion - 5.0 * m)
    tp = np.maximum(20.0 * m, np.minimum(0.4 * grid.target, np.maximum(grid.target - grid.bal, 0.0) + 15.0 * m))
    si = np.searchsorted(grid.stops, sl + 1e-9, side="right") - 1
    ti = np.minimum(np.searchsorted(grid.targets, tp - 1e-9, side="left"), len(grid.targets) - 1)
    a = si * len(grid.targets) + ti
    return {leg: a.copy() for leg in LEGS}


def solve(grid, mdl, lam, pol0):
    pol = {k: v.copy() for k, v in pol0.items()}
    for it in range(1, 300):
        pp, et = evaluate(grid, mdl, pol)
        new = improve(grid, mdl, pp - lam * et, pol)
        if all(np.array_equal(new[k], pol[k]) for k in LEGS):
            return pol, pp, et, it
        pol = new
    raise RuntimeError("policy iteration did not converge")


def monte_carlo(grid, mdl, pol, n_ev=200000, seed=22):
    """The model simulated: P(pass), E[sessions] from the fresh state and their standard errors."""
    rng = np.random.default_rng(seed)
    s = np.full(n_ev, grid.fresh)
    T = np.zeros(n_ev)
    res = np.full(n_ev, -1)
    alive = np.ones(n_ev, bool)
    c1 = np.cumsum([mdl.q1["-"], mdl.q1["W"], mdl.q1["S"]])
    c0 = np.cumsum([mdl.q0["-"], mdl.q0["W"], mdl.q0["S"]])
    while alive.any():
        idx = np.flatnonzero(alive)
        k, st = len(idx), s[idx]
        T[idx] += 1
        oav = rng.random(k) < mdl.pO
        u = rng.random(k)
        kind = np.minimum(np.where(oav, np.searchsorted(c1, u, side="right"), np.searchsorted(c0, u, side="right")), 2)
        off = np.full(k, -1)
        a = pol["O"][st]
        take = oav & (a >= 0)
        j = rng.integers(0, mdl.off["O"].shape[0], k)
        off[take] = mdl.off["O"][j[take], a[take]]
        for kk, leg in ((1, "W"), (2, "S")):
            a = pol[leg][st]
            on = ~take & (kind == kk) & (a >= 0)
            j = rng.integers(0, mdl.off[leg].shape[0], k)
            off[on] = mdl.off[leg][j[on], a[on]]
        nx = np.where(off >= 0, grid.nxt[st, np.maximum(off, 0)], st)
        done = nx >= grid.n
        res[idx[done]] = (nx[done] == grid.n + 1).astype(int)
        alive[idx[done]] = False
        s[idx[~done]] = nx[~done]
    p = res.mean()
    return p, T.mean(), math.sqrt(p * (1 - p) / n_ev), T.std() / math.sqrt(n_ev)


# ------------------------------------------------------------------------------------------------ solver checks
def synthetic_check():
    """A small random race solved by the solver and by a value iteration written separately with plain loops."""
    rng = np.random.default_rng(7)
    g = Grid(200.0, 250.0, 100.0, 25.0, 1.0, [25.0, 50.0, 100.0], [25.0, 75.0])

    class Mdl:
        pass
    mdl = Mdl()
    mdl.pO, mdl.q1, mdl.q0 = 0.6, {"-": 0.3, "W": 0.4, "S": 0.3}, {"-": 0.2, "W": 0.5, "S": 0.3}
    mdl.H = {}
    for leg in LEGS:
        h = rng.random((g.NA, g.noff)) ** 3
        mdl.H[leg] = h / h.sum(axis=1, keepdims=True)
    lam = 0.03
    pol, pp, et, _ = solve(g, mdl, lam, asnow_grid(g))
    v_solver = pp - lam * et

    def after(p, i, o):                       # Lucid's rules on the grid, written again
        locked = p == g.PL
        fl = g.FL if locked else p
        j = i + o
        if j <= fl:
            return "fail"
        if j >= g.IP:
            return "pass"
        q = p if locked else max(p, j - g.I0)
        if not locked and q >= g.PL:
            q = g.PL
        if j - (g.FL if q == g.PL else q) < 2:
            return "fail"
        return (q, j)
    V = {s: 0.0 for s in g.states}
    offs = list(range(g.omin, g.omax + 1))
    for _ in range(100000):
        delta, V2 = 0.0, {}
        for (p, i) in g.states:
            cush = (i - (g.FL if p == g.PL else p)) * 25.0

            def val(leg, a):
                tot = 0.0
                for c, o in enumerate(offs):
                    nx = after(p, i, o)
                    tot += mdl.H[leg][a][c] * (0.0 if nx == "fail" else 1.0 if nx == "pass" else V[nx])
                return tot
            acts = [a for a, (sl, _) in enumerate(g.menu) if sl <= cush - 5.0 + 1e-9]
            d = {t: max([V[(p, i)]] + [val(t, a) for a in acts]) for t in ("W", "S")}
            skip = mdl.q1["-"] * V[(p, i)] + mdl.q1["W"] * d["W"] + mdl.q1["S"] * d["S"]
            o_best = max([skip] + [val("O", a) for a in acts])
            v = -lam + mdl.pO * o_best + (1 - mdl.pO) * (mdl.q0["-"] * V[(p, i)] + mdl.q0["W"] * d["W"] + mdl.q0["S"] * d["S"])
            delta = max(delta, abs(v - V[(p, i)]))
            V2[(p, i)] = v
        V = V2
        if delta < 1e-14:
            break
    diff = max(abs(V[s] - v_solver[k]) for k, s in enumerate(g.states))
    assert diff < 1e-9, diff
    return f"check: on a synthetic race ({g.n} states) the solver's optimal values agree with a separately written value iteration (largest difference {diff:.1e})"


def grid_check(grid):
    """Every grid move against Lucid's rules in $ (fail at or under the floor, pass at the target, abandon under $50)."""
    R, n = grid, 0
    for k, (p, i) in enumerate(grid.states):
        peak = R.mll + R.lock if p == R.PL else p * R.u
        pnl = (i - R.I0) * R.u
        for c, o in enumerate(range(grid.omin, grid.omax + 1)):
            fl = R.lock if peak >= R.mll + R.lock else peak - R.mll
            pnl2 = pnl + o * R.u
            if pnl2 <= fl:
                want = grid.n
            elif pnl2 >= R.target:
                want = grid.n + 1
            else:
                peak2 = max(peak, pnl2)
                fl2 = R.lock if peak2 >= R.mll + R.lock else peak2 - R.mll
                want = grid.n if pnl2 - fl2 < 50.0 * R.m else grid.state_of(pnl2, peak2)
            assert grid.nxt[k, c] == want, (p, i, o, grid.nxt[k, c], want)
            n += 1
    return f"check: all {n} moves of the Lucid 25K grid agree with Lucid's rules worked in $"


# ------------------------------------------------------------------------------------------------ the real sessions
def run_one(S, k0, policy):
    acct = PolicyEval(S, policy)
    for k in range(k0, len(S.days)):
        res = acct.step(S.days[k])
        if res == "dead":
            return "fail", k - 1, k - k0
        if res is not None:
            return res, k, k - k0 + 1
    return "open", len(S.days) - 1, len(S.days) - k0


def period_ks(S, period):
    days = [str(np.datetime64(int(d), "D")) for d in S.days]
    k0 = G[period + "_k0"]
    if period == "A":
        return [k for k in range(k0, len(days)) if days[k] < SPLIT]
    if period == "B":
        return [k for k in range(k0, len(days)) if days[k] >= SPLIT]
    return list(range(k0, len(days)))


def cand_name(c):
    return "as now" if c[0] == "now" else (f"race-optimal lambda {LAMBDAS[c[1]]:.4f}" if c[0] == "dp" else f"Grossman-Zhou k {c[1]}")


def job(a):
    period, ci = a
    S, cand = G[period + "_S"], G["cands"][ci]
    ks_ = period_ks(S, period)
    res = {k: run_one(S, k, G["policy"][ci]) for k in ks_}
    if cand[0] == "now":
        for k in ks_:
            r = A.run_eval(S, k, **dict(R4.E_KW, size=25, slip=SLIP))
            assert (r["result"], r["k_end"]) == res[k][:2], (period, k, r, res[k])
    fin = [v for v in res.values() if v[0] != "open"]
    pas = [v[2] for v in fin if v[0] == "pass"]
    fai = [v[2] for v in fin if v[0] == "fail"]
    tp = ts = 0
    for off in range(20):
        s = start = ks_[0] + off
        last, p = None, 0
        while s in res and res[s][0] != "open":
            p += res[s][0] == "pass"
            last = res[s][1]
            s = res[s][1] + 1
        if last is not None:
            tp, ts = tp + p, ts + last - start + 1
    med = lambda v: float(np.median(v)) if v else float("nan")  # noqa: E731
    return dict(period=period, candidate=cand_name(cand), kind=cand[0], param=cand[1], started=len(fin), passed=len(pas),
                pass_pct=round(100 * len(pas) / len(fin), 2), chain_passes=tp, chain_sessions=ts,
                throughput=round(100 * tp / ts, 3), sessions_to_pass=med(pas), sessions_to_fail=med(fai),
                over_within_5_pct=round(100 * np.mean([v[2] <= 5 for v in fin]), 1))


def pr(r):
    return 100.0 * r["passed"] / r["started"]


def th(r):
    return 100.0 * r["chain_passes"] / r["chain_sessions"]


def describe(grid, pol):
    """What the policy does in five states of the race (grid states nearest the named balance and high)."""
    out = []
    for name, pnl, peak in (("start", 0, 0), ("after a $500 win", 500, 500), ("after a $600 loss", -600, 0),
                            ("after two wins", 1000, 1000), ("after a win and a loss", -100, 500)):
        s = grid.state_of(pnl, peak)
        acts = []
        for leg, lab in (("O", "overnight"), ("W", "drive 0.05-0.10"), ("S", "drive >= 0.10")):
            a = pol[leg][s]
            acts.append(f"{lab}: " + ("skip" if a < 0 else f"stop ${grid.menu[a][0]:.0f} / target ${grid.menu[a][1]:.0f}"))
        out.append(f"{name}: " + "; ".join(acts))
    return out


def lucid25_by_hand(day_pnl, traded, n_sessions):
    """Lucid 25K (40% rule) written out separately (as r21_evals.py)."""
    pnl = peak = best = 0.0
    for j in range(n_sessions):
        floor = 100.0 if peak >= 1100.0 else peak - 1000.0
        if pnl - floor < 50.0:
            return "fail", j - 1
        pnl += day_pnl.get(j, 0.0)
        if j in traded:
            best = max(best, day_pnl[j])
        if pnl <= floor:
            return "fail", j
        peak = max(peak, pnl)
        if pnl >= max(1250.0, best / 0.4):
            return "pass", j
    return "open", n_sessions - 1


def raw_check(fd, policy):
    """The policy's trades in every evaluation started in half B recomputed on the raw bars (mae_test.ref_eval_exit) and
    every result re-derived from them with Lucid's rules written out separately."""
    import mae_test as M
    M.init(fd)
    S, orig = M.G["S"], M.G["orig_bx"]
    log = []

    def exit_logged(w, side, E0, sd, td, slip=0.0):
        px, why = orig(w, side, E0, sd, td, slip)
        log.append((M.G["win"][id(w)], side, E0, sd, td, slip, px, G["last_n"]))
        return px, why
    A.bracket_exit = exit_logged
    k0 = BT.live_mask(M.G["D"])[1]
    days = [str(np.datetime64(int(d), "D")) for d in S.days]
    pos = {int(d): k for k, d in enumerate(S.days)}
    n_tr = n_ev = 0
    for k in [k for k in range(k0, len(S.days)) if days[k] >= SPLIT]:
        del log[:]
        res, k_end, _ = run_one(S, k, policy)
        day_pnl, traded = {}, set()
        for (lg, d), side, E0, sd, td, sl, px, n in log:
            r = M.ref_eval_exit(d, lg, side, sd, td, sl)
            assert abs(r[0] - E0) < 1e-9 and abs(r[1] - px) < 1e-9, (days[k], lg, r, E0, px)
            j = pos[d] - k
            assert j not in traded
            day_pnl[j] = (r[1] - E0) * side * n * 2.0 - n * 1.0
            traded.add(j)
            n_tr += 1
        assert lucid25_by_hand(day_pnl, traded, len(S.days) - k) == (res, k_end - k), (days[k], res)
        n_ev += 1
    A.bracket_exit = orig
    return (f"raw bars: the pick's {n_tr} trades in the {n_ev} evaluations started in half B recomputed on the raw bars "
            f"agree (entry and exit); all {n_ev} results re-derived from them with Lucid's rules written out separately agree")


# ------------------------------------------------------------------------------------------------ screen
def screen(fd, fd_nq, out):
    assert E.OD_K == 0.05 and COMM == 1.0, "run with ONR_OD_K=0.05 and $1.00 commission"
    os.makedirs(out, exist_ok=True)
    for period, dd in (("A", fd), ("B", fd), ("NQ", fd_nq)):
        D = X.R7.load(dd)
        G[period + "_S"], G[period + "_k0"] = D.S, BT.live_mask(D)[1]
    lines = [synthetic_check()]
    grid = grid_for(25)
    lines.append(grid_check(grid))
    S = G["A_S"]
    info, xo, xd = tables(S, period_ks(S, "A"), grid, A.RULES[25])
    mdl = Model(grid, info, xo, xd)
    lines.append(f"model: {len(info)} sessions of half A; overnight signal on {100 * mdl.pO:.1f}%; drive kinds given an "
                 f"overnight signal (none/0.05-0.10/>=0.10) {mdl.q1['-']:.3f}/{mdl.q1['W']:.3f}/{mdl.q1['S']:.3f}, without "
                 f"{mdl.q0['-']:.3f}/{mdl.q0['W']:.3f}/{mdl.q0['S']:.3f}; {grid.n} states, {grid.NA} brackets per signal")
    p0 = asnow_grid(grid)
    pp, et = evaluate(grid, mdl, p0)
    mrows = [dict(policy="as now (on the grid)", lam="", p_pass=round(pp[grid.fresh], 5), sessions=round(et[grid.fresh], 3),
                  per_100=round(100 * pp[grid.fresh] / et[grid.fresh], 3), iterations="", mc_p_pass="", mc_sessions="")]
    pols, desc = [], []
    for li, lam in enumerate(LAMBDAS):
        pol, pp, et, it = solve(grid, mdl, lam, p0)
        mp, mt, sp, stt = monte_carlo(grid, mdl, pol)
        assert abs(mp - pp[grid.fresh]) <= 4 * sp and abs(mt - et[grid.fresh]) <= 4 * stt, (lam, mp, pp[grid.fresh], mt, et[grid.fresh])
        pols.append(pol)
        mrows.append(dict(policy=f"race-optimal {li}", lam=round(lam, 5), p_pass=round(pp[grid.fresh], 5),
                          sessions=round(et[grid.fresh], 3), per_100=round(100 * pp[grid.fresh] / et[grid.fresh], 3),
                          iterations=it, mc_p_pass=round(mp, 5), mc_sessions=round(mt, 3)))
        desc += [f"race-optimal {li} (lambda {lam:.4f}; model: pass {100 * pp[grid.fresh]:.1f}%, "
                 f"{et[grid.fresh]:.1f} sessions)"] + ["  " + x for x in describe(grid, pol)]
        print(mrows[-1], flush=True)
    lines.append("check: every race-optimal policy's pass rate and length from the linear solve agree with a Monte Carlo "
                 "of the model (200,000 evaluations) within 4 standard errors")
    with open(os.path.join(out, "models.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(mrows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(mrows)
    open(os.path.join(out, "policies.txt"), "w").write("\n".join(desc) + "\n")
    G["cands"] = [("now", None)] + [("dp", i) for i in range(len(LAMBDAS))] + [("gz", k) for k in GZ_K]
    G["policy"] = [asnow_policy] + [DPPolicy(grid, p) for p in pols] + [GZPolicy(k) for k in GZ_K]
    with get_context("fork").Pool(4) as p:
        rows = p.map(job, [(per, ci) for per in ("A", "B", "NQ") for ci in range(len(G["cands"]))], chunksize=1)
    with open(os.path.join(out, "candidates.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    lines.append("check: as-now (the policy-driven evaluation with today's bracket) equals account.run_eval on every start "
                 "of half A, half B and the NQ years")
    by = {(r["period"], r["candidate"]): r for r in rows}
    now = {per: by[(per, "as now")] for per in ("A", "B", "NQ")}
    for per in ("A", "B", "NQ"):
        r = now[per]
        lines.append(f"as now, {per}: {r['passed']} of {r['started']} passed ({pr(r):.2f}%), {th(r):.3f} passes per 100 slot "
                     f"sessions, sessions to pass {r['sessions_to_pass']:g} / fail {r['sessions_to_fail']:g}, over within 5 "
                     f"sessions {r['over_within_5_pct']}%")
    A_rows = [r for r in rows if r["period"] == "A" and r["candidate"] != "as now"]
    for r in sorted(A_rows, key=lambda r: -pr(r)):
        b, q = by[("B", r["candidate"])], by[("NQ", r["candidate"])]
        lines.append(f"  {r['candidate']}: A {pr(r):.2f}% / {th(r):.3f}; B {pr(b):.2f}% / {th(b):.3f}; NQ {pr(q):.2f}% / {th(q):.3f}")
    cand = [r for r in A_rows if th(r) >= th(now["A"]) and pr(r) >= pr(now["A"]) + 2.0]
    lines.append(f"rule 1 (half A): {len(cand)} of {len(A_rows)} candidates keep the throughput and pass 2+ points more")
    if cand:
        best = sorted(cand, key=lambda r: (-pr(r), -th(r)))[0]
        ok = True
        for per in ("B", "NQ"):
            r = by[(per, best["candidate"])]
            c1, c2 = pr(r) >= pr(now[per]) + 2.0, th(r) >= 0.95 * th(now[per])
            ok &= c1 and c2
            lines.append(f"rule 2, {per}: {best['candidate']} passed {pr(r):.2f}% against {pr(now[per]):.2f}% "
                         f"({'holds' if c1 else 'fails'}), throughput {th(r):.3f} against {th(now[per]):.3f} ({'holds' if c2 else 'fails'})")
        lines.append(f"pick: {best['candidate']}; rules 1-2: " + ("the pick goes to the plan (rule 3)" if ok else "it fails confirmation: no change"))
        ci = [cand_name(c) for c in G["cands"]].index(best["candidate"])
        lines.append(raw_check(fd, G["policy"][ci]))
    else:
        lines.append("rule 1 fails: no candidate qualifies on half A; the round ends with no better evaluation found")
    open(os.path.join(out, "decision.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


# ------------------------------------------------------------------------------------------------ the plan
def _pjob(a):
    import startbig as SB
    mode, k = a
    SB.PO.set_variant(SB.BASE)
    if mode == "lucid":
        for c, size in (("L25f", 25), ("L50f", 50), ("L150f", 150)):
            SB.F8.CFG[c]["ek"] = dict(SB.F8.CFG[c]["ek"], r22policy=G["plan_pols"][size])
    SB.G.update(size=25, cash=0.0)
    row = SB.F8.run_big(("his order", k))
    row.update(way="ladder (your plan now)", start_size=25, start_cash=0.0, variant=SB.BASE, mode=mode)
    return row


def make_eval(S, **kw):
    pol = kw.pop("r22policy", None)
    return A.EvalAccount(S, **kw) if pol is None else PolicyEval(S, pol, **kw)


def plan(fd, out, li):
    """Your plan (startbig.py's ladder, 205 starts, 36 months, 0.75 tick) with race-optimal policy li on Lucid's
    evaluations at every size (the same lambda; each size's model rebuilt from half A with its rules); Topstep as now.
    Writes OUT_DIR/plan_dp{li}.csv.gz and appends to OUT_DIR/decision.txt."""
    import gzip
    import io
    import startbig as SB
    F8 = SB.F8
    lam = LAMBDAS[li]
    dec = os.path.join(out, "decision.txt")
    info_only = "the pick goes to the plan (rule 3)" not in open(dec).read()
    lines = [f"plan, race-optimal lambda {lam:.4f} on Lucid's evaluations"
             + (" (for information only: no pick passed rules 1-2, so rule 3 decides nothing)" if info_only else " (rule 3)")]
    D = X.R7.load(fd)
    G["A_k0"] = BT.live_mask(D)[1]
    ks = period_ks(D.S, "A")
    pols = {}
    for size in (25, 50, 150):
        grid = grid_for(size)
        info, xo, xd = tables(D.S, ks, grid, A.RULES[size])
        mdl = Model(grid, info, xo, xd)
        pol, pp, et, it = solve(grid, mdl, lam, asnow_grid(grid))
        p0, e0 = evaluate(grid, mdl, asnow_grid(grid))
        pols[size] = DPPolicy(grid, pol)
        lines.append(f"  Lucid {size}K in the model: pass {100 * pp[grid.fresh]:.1f}% in {et[grid.fresh]:.1f} sessions "
                     f"(as now on the grid {100 * p0[grid.fresh]:.1f}% in {e0[grid.fresh]:.1f}); "
                     + "; ".join(describe(grid, pol)[:1]))
    G["plan_pols"] = pols
    SB.PO.X.init(fd, SLIP)
    F8.PS._init("fut", fd)
    F8.FundedAccount = SB.PO.FA
    F8.CONFIGS = tuple(F8.CONFIGS) + ("L50f",)
    SB.PO.G["slip"] = SLIP
    SB.PO.G["base_fk"] = {c: dict(F8.CFG[c]["fk"]) for c in SB.PO.FUNDED}
    SB.PO.G["base_ek"] = {c: dict(F8.CFG[c]["ek"]) for c in SB.PO.FUNDED}
    F8.EvalAccount = make_eval
    S = F8.PS._S["S"]
    starts = F8.PS.starts(S, F8.PS.FUT_FIRST, "2023-11", every=5)
    with get_context("fork").Pool(4) as p:
        rows = p.map(_pjob, [(m, k) for m in ("now", "lucid") for k in starts], chunksize=4)
    here = os.path.dirname(os.path.abspath(__file__))
    ref = {r["start"]: r for r in csv.DictReader(gzip.open(os.path.join(
        here, "results_mnq_dec2", "results_startbig", "runs_slip0.75.csv.gz"), "rt")) if r["way"] == "ladder (your plan now)"}
    bad = 0
    for r in rows:
        if r["mode"] == "now":
            for c, vb in ref[r["start"]].items():
                va = r.get(c, "")
                if not ((str(va) == vb) or (vb != "" and va != "" and abs(float(va) - float(vb)) < 1e-6)):
                    bad += 1
    assert bad == 0, f"{bad} cells differ from startbig.py"
    lines.append("check: the plan as now (205 runs) equals startbig.py's ladder in every column")
    f = lambda R, c: np.array([float(r[c]) for r in R])  # noqa: E731
    R0 = sorted([r for r in rows if r["mode"] == "now"], key=lambda r: r["start"])
    R1 = sorted([r for r in rows if r["mode"] == "lucid"], key=lambda r: r["start"])
    m0, m1 = f(R0, "made_36") - f(R0, "own_36"), f(R1, "made_36") - f(R1, "own_36")
    y0, y1 = f(R0, "made_12") - f(R0, "own_12"), f(R1, "made_12") - f(R1, "own_12")
    d = m1 - m0
    b0, b1 = 100 * np.mean(f(R0, "broke_restarts") > 0), 100 * np.mean(f(R1, "broke_restarts") > 0)
    ok3 = (d > 0).mean() >= 0.5 and np.median(d) >= 0 and b1 <= b0 + 0.5
    lines.append(f"  3 years typical ${np.median(m1):,.0f} (as now ${np.median(m0):,.0f}); more in {int((d > 0).sum())} of {len(d)}, "
                 f"median difference {np.median(d):+,.0f}, average {d.mean():+,.0f}; broke {b1:.1f}% (as now {b0:.1f}%); "
                 f"year 1 typical ${np.median(y1):,.0f} (as now ${np.median(y0):,.0f}); first payout month "
                 f"{np.median(f(R1, 'first_payout_month')):.1f} (as now {np.median(f(R0, 'first_payout_month')):.1f}); evaluations and "
                 f"fees the business paid in 3 years ${np.median(f(R1, 'evals_36') - f(R1, 'own_36')):,.0f} typical (as now "
                 f"${np.median(f(R0, 'evals_36') - f(R0, 'own_36')):,.0f})"
                 + (f" -> rule 3's test would {'hold' if ok3 else 'fail'}" if info_only else f" -> rule 3 {'holds' if ok3 else 'fails'}"))
    cols = list(rows[0])
    for r in rows:
        cols += [c for c in r if c not in cols]
    with gzip.GzipFile(os.path.join(out, f"plan_dp{li}.csv.gz"), "wb", mtime=0) as gz:
        tx = io.TextIOWrapper(gz, newline="")
        w = csv.DictWriter(tx, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        tx.flush()
        tx.detach()
    with open(dec, "a") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "screen":
        screen(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        plan(sys.argv[2], sys.argv[3], int(sys.argv[4]))
