#!/usr/bin/env python3
"""BASELINE model (kept for comparison): networked 3-level coordination game with metabolic cost on the brain covariance graphs.

Game
  players    : every graph node (168 brain regions); focal sub-games for payoff matrices
  strategies : integrity/activity level s_i in {0 Low, 1 Mid, 2 High}
  outcome    : profile s=(s_1..s_N) -> per-region payoffs, potential, #regions per level
  utility    : u_i(s) = lam * sum_j w_ij * kappa(s_i, s_j) + b*s_i - c_i*s_i^2
               kappa(a,b) = 1 - (a-b)^2/4  (similarity in [0,1]); w_ij = signed correlation (edge weight)
               c_i = c0 (uniform)  or  c0 + alpha*max(d_i,0)  (d_i = atrophy effect size, Control-Impaired)
Because kappa and w are symmetric the game is an exact potential game
  Phi(s) = lam * sum_{i<j} w_ij kappa(s_i,s_j) + sum_i (b s_i - c_i s_i^2)
so pure Nash equilibria exist and best-response dynamics converge.
"""
import argparse, itertools, json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

LEVELS = ["Low", "Mid", "High"]
K = np.array([[1 - (a - b) ** 2 / 4 for b in range(3)] for a in range(3)])  # kappa(a,b)
EPS = 1e-12


class Game:
    def __init__(self, W, c, lam, b):
        self.W, self.c, self.lam, self.b = W, np.asarray(c, float), lam, b
        self.N = W.shape[0]
        lv = np.arange(3)
        self.own = b * lv[None, :] - self.c[:, None] * lv[None, :] ** 2   # N x 3

    def mass(self, s):
        H = np.eye(3)[s]
        return self.W @ H                                                  # N x 3

    def util_all(self, s):
        """U[i,a] = utility of i when playing a, others fixed at s."""
        return self.lam * self.mass(s) @ K.T + self.own

    def payoffs(self, s):
        return self.util_all(s)[np.arange(self.N), s]

    def potential(self, s):
        pair = 0.5 * np.sum(self.W * K[s][:, s])
        return self.lam * pair + self.own[np.arange(self.N), s].sum()

    def is_nash(self, s):
        U = self.util_all(s)
        return bool(np.all(U[np.arange(self.N), s] >= U.max(axis=1) - 1e-9))

    def best_response_dynamics(self, s0, rng, max_sweeps=500):
        s = s0.copy()
        M = self.mass(s)
        for _ in range(max_sweeps):
            changed = False
            for i in rng.permutation(self.N):
                u = self.lam * K @ M[i] + self.own[i]       # lam * sum_k M[i,k] K[a,k]
                a = int(np.argmax(u))
                if u[a] > u[s[i]] + EPS:
                    M[:, s[i]] -= self.W[:, i]; M[:, a] += self.W[:, i]
                    s[i] = a; changed = True
            if not changed:
                return s
        raise RuntimeError("no convergence")


def load_W(edges, group, nodes):
    idx = {n: i for i, n in enumerate(nodes)}
    W = np.zeros((len(nodes), len(nodes)))
    for _, e in edges[edges.group == group].iterrows():
        W[idx[e.u], idx[e.v]] = W[idx[e.v], idx[e.u]] = e.r
    return W


def induced_payoffs(game, s_ctx, players):
    """Payoff table of the sub-game in which only `players` choose, others fixed at s_ctx."""
    rows = []
    for prof in itertools.product(range(3), repeat=len(players)):
        s = s_ctx.copy()
        for p, a in zip(players, prof):
            s[p] = a
        u = game.payoffs(s)[players]
        rows.append((prof, u))
    return rows


def pure_nash_of_table(rows, k):
    table = {prof: u for prof, u in rows}
    ne = []
    for prof, u in rows:
        ok = True
        for p in range(k):
            for a in range(3):
                alt = list(prof); alt[p] = a
                if table[tuple(alt)][p] > u[p] + 1e-9:
                    ok = False
        if ok:
            ne.append(prof)
    return ne


def support_enumeration(A, B):
    """All Nash equilibria (pure+mixed, non-degenerate) of a bimatrix game by support enumeration."""
    m, n = A.shape
    out = []
    for k in range(1, min(m, n) + 1):
        for I in itertools.combinations(range(m), k):
            for J in itertools.combinations(range(n), k):
                AI = A[np.ix_(I, J)]; BI = B[np.ix_(I, J)]
                # y on J: AI y = v 1 ; x on I: x^T BI = u 1
                My = np.block([[AI, -np.ones((k, 1))], [np.ones((1, k)), np.zeros((1, 1))]])
                Mx = np.block([[BI.T, -np.ones((k, 1))], [np.ones((1, k)), np.zeros((1, 1))]])
                rhs = np.r_[np.zeros(k), 1.0]
                try:
                    sy = np.linalg.solve(My, rhs); sx = np.linalg.solve(Mx, rhs)
                except np.linalg.LinAlgError:
                    continue
                y, v, x, u = sy[:k], sy[k], sx[:k], sx[k]
                if (y < -1e-9).any() or (x < -1e-9).any():
                    continue
                X = np.zeros(m); Y = np.zeros(n); X[list(I)] = x; Y[list(J)] = y
                if (A @ Y).max() > v + 1e-9 or (X @ B).max() > u + 1e-9:
                    continue
                out.append((X.round(6), Y.round(6), float(X @ A @ Y), float(X @ B @ Y)))
    uniq = []
    for o in out:
        if not any(np.allclose(o[0], q[0]) and np.allclose(o[1], q[1]) for q in uniq):
            uniq.append(o)
    return uniq


def scenario_games(edges, nodes, atrophy, p):
    d = atrophy.set_index("node").loc[nodes, "cohen_d_atrophy"].values
    c_uni = np.full(len(nodes), p["c0"])
    c_atr = p["c0"] + p["alpha"] * np.clip(d, 0, None)
    sc = {}
    Ws = {g: load_W(edges, g, nodes) for g in ("control", "impaired")}
    if p.get("normalize", True):
        # equal mean |strength| in both groups: removes the (noise-driven) global difference in |r|
        # between the smaller Impaired sample and Control so that only topology/sign differs
        target = np.abs(Ws["control"]).sum(1).mean()
        Ws = {g: W * target / np.abs(W).sum(1).mean() for g, W in Ws.items()}
    for g, tag in (("control", "C"), ("impaired", "I")):
        W = Ws[g]
        sc[f"{tag}_uniform"] = Game(W, c_uni, p["lam"], p["b"])
        sc[f"{tag}_atrophy"] = Game(W, c_atr, p["lam"], p["b"])
    return sc


def contagion(W, seeds, theta):
    """Threshold game: node plays 1 (affected) iff weighted share of affected neighbours >= theta.
    Monotone game -> iterate from seeds to the smallest fixed point; fixed points are pure Nash equilibria."""
    Wp = np.clip(W, 0, None); th = theta * Wp.sum(1)
    s = np.zeros(len(W), int); s[seeds] = 1
    while True:
        new = ((Wp @ s >= th) | (s == 1)).astype(int); new[seeds] = 1
        if (new == s).all():
            break
        s = new
    ok = all((s[i] == 1) == (Wp[i] @ s >= th[i]) for i in range(len(W)) if i not in set(seeds))
    return s, ok


def cascade(game, rng, n_orders=20):
    """Start from the healthy all-High state, relax by best-response (random update orders)."""
    res = []
    for _ in range(n_orders):
        s = game.best_response_dynamics(np.full(game.N, 2), rng)
        res.append(s)
    fr = np.array([[(s == k).mean() for k in range(3)] for s in res])
    return res, fr


def main():
    ap = argparse.ArgumentParser()
    root = Path(__file__).resolve().parents[1]
    ap.add_argument("--out-dir", default=str(root / "outputs"))
    ap.add_argument("--lam", type=float, default=0.30)
    ap.add_argument("--b", type=float, default=1.0)
    ap.add_argument("--c0", type=float, default=0.15)
    ap.add_argument("--alpha", type=float, default=0.60)
    ap.add_argument("--random-starts", type=int, default=300)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--no-normalize", action="store_true", help="keep raw correlation weights")
    a = ap.parse_args()
    out = Path(a.out_dir)
    rng = np.random.default_rng(a.seed)
    p = {"lam": a.lam, "b": a.b, "c0": a.c0, "alpha": a.alpha, "normalize": not a.no_normalize}

    edges = pd.read_csv(out / "graph_edges.csv")
    atrophy = pd.read_csv(out / "node_atrophy.csv")
    nodes = list(atrophy.node)
    idx = {n: i for i, n in enumerate(nodes)}
    games = scenario_games(edges, nodes, atrophy, p)

    # ---- 1. verification: exact potential property + NE check on random profiles
    g0 = games["I_atrophy"]
    worst = 0.0
    for _ in range(300):
        s = rng.integers(0, 3, g0.N); i = rng.integers(g0.N); a2 = rng.integers(0, 3)
        t = s.copy(); t[i] = a2
        du = g0.payoffs(t)[i] - g0.payoffs(s)[i]
        worst = max(worst, abs(du - (g0.potential(t) - g0.potential(s))))
    verification = {"max_abs_error_potential_identity": worst}

    # ---- 2. equilibria per scenario
    scen_out, node_eq = {}, {"node": nodes}
    for name, g in games.items():
        cas, fr = cascade(g, rng)
        eqs = {}
        for _ in range(a.random_starts):
            s = g.best_response_dynamics(rng.integers(0, 3, g.N), rng)
            eqs[tuple(s)] = eqs.get(tuple(s), 0) + 1
        ne = [np.array(k) for k in eqs]
        assert all(g.is_nash(s) for s in ne) and all(g.is_nash(s) for s in cas)
        phis = np.array([g.potential(s) for s in ne])
        best = ne[int(np.argmax(phis))]
        cas_phi = [g.potential(s) for s in cas]
        scen_out[name] = {
            "cascade_from_all_High": {"frac_low_mean": float(fr[:, 0].mean()), "frac_mid_mean": float(fr[:, 1].mean()),
                                      "frac_high_mean": float(fr[:, 2].mean()), "frac_high_sd": float(fr[:, 2].std()),
                                      "n_distinct_equilibria_reached": len({tuple(s) for s in cas})},
            "random_starts": {"n_starts": a.random_starts, "n_distinct_pure_NE": len(ne),
                              "potential_min": float(phis.min()), "potential_max": float(phis.max()),
                              "best_NE_frac_high": float((best == 2).mean()),
                              "mean_frac_high_over_NE": float(np.mean([(s == 2).mean() for s in ne]))},
            "potential_of_cascade_NE_mean": float(np.mean(cas_phi)),
        }
        intr = g.own.argmax(1) < 2                      # regions that alone would not choose High
        coll = np.mean([s_ < 2 for s_ in cas], axis=0) > 0.5
        scen_out[name]["buffering"] = {"n_intrinsically_vulnerable": int(intr.sum()),
                                       "n_collapsed": int(coll.sum()),
                                       "n_rescued_by_neighbours": int((intr & ~coll).sum()),
                                       "n_spillover_collapse": int((~intr & coll).sum())}
        rep = cas[0]
        node_eq[f"level_{name}"] = rep
        g._rep = rep
    pd.DataFrame(node_eq).to_csv(out / "baseline_node_equilibrium.csv", index=False)

    # ---- 3. which regions collapse? (disease scenario vs healthy)
    dis = games["I_atrophy"]
    # most frequent collapsed regions over orders
    cas, _ = cascade(dis, rng, 40)
    low_freq = pd.Series(np.mean([s < 2 for s in cas], axis=0), index=nodes)
    collapsed = low_freq[low_freq > 0.5].sort_values(ascending=False)

    # ---- 4. focal sub-games
    focal2 = ["Left-Hippocampus", "Right-Hippocampus"]
    focal3 = focal2 + ["lh_G_occipit-temp_med-Parahippocampal_part"]
    pm_rows, focal_json = [], {}
    for name in ("C_uniform", "I_atrophy"):
        g = games[name]
        ctx = np.full(g.N, 2)                       # rest of brain held at healthy High state
        rows2 = induced_payoffs(g, ctx, [idx[n] for n in focal2])
        A = np.array([[dict((pr, u) for pr, u in rows2)[(i, j)][0] for j in range(3)] for i in range(3)])
        B = np.array([[dict((pr, u) for pr, u in rows2)[(i, j)][1] for j in range(3)] for i in range(3)])
        ne2 = pure_nash_of_table(rows2, 2)
        allne = support_enumeration(A, B)
        for (i, j), u in rows2:
            pm_rows.append({"scenario": name, "player1": focal2[0], "player2": focal2[1], "s1": LEVELS[i], "s2": LEVELS[j],
                            "u1": round(float(u[0]), 4), "u2": round(float(u[1]), 4), "is_pure_NE": (i, j) in ne2})
        rows3 = induced_payoffs(g, ctx, [idx[n] for n in focal3])
        ne3 = pure_nash_of_table(rows3, 3)
        focal_json[name] = {
            "players": focal2,
            "payoff_grid_row=player1_col=player2": [[[round(float(A[i, j]), 4), round(float(B[i, j]), 4)] for j in range(3)] for i in range(3)],
            "pure_NE": [[LEVELS[i], LEVELS[j]] for i, j in ne2],
            "all_NE_incl_mixed": [{"p1": x.tolist(), "p2": y.tolist(), "u1": round(u1, 4), "u2": round(u2, 4)} for x, y, u1, u2 in allne],
            "three_player_subgame": {"players": focal3, "n_profiles": 27,
                                     "pure_NE": [[LEVELS[k] for k in pr] for pr in ne3]},
        }
    pd.DataFrame(pm_rows).to_csv(out / "baseline_payoff_matrix.csv", index=False)

    # ---- 5. coupling sweep (resilience curve)
    lams = np.round(np.arange(0.05, 1.01, 0.05), 2)
    sweep = []
    for lam in lams:
        for name, g in games.items():
            gg = Game(g.W, g.c, float(lam), g.b)
            _, fr = cascade(gg, rng, 10)
            sweep.append({"lam": float(lam), "scenario": name, "frac_high": fr[:, 2].mean(), "frac_mid": fr[:, 1].mean(), "frac_low": fr[:, 0].mean()})
    sw = pd.DataFrame(sweep); sw.to_csv(out / "baseline_equilibria_sweep.csv", index=False)
    tip = {}
    for name in games:                      # smallest coupling at which >=75% of regions stay High
        d_ = sw[(sw.scenario == name) & (sw.frac_high >= 0.75)]
        tip[name] = float(d_.lam.min()) if len(d_) else None
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    sty = {"C_uniform": ("#2e8b57", "-"), "C_atrophy": ("#2e8b57", "--"), "I_uniform": ("#c0392b", "-"), "I_atrophy": ("#c0392b", "--")}
    for name, (col, ls) in sty.items():
        d_ = sw[sw.scenario == name]
        ax.plot(d_.lam, d_.frac_high, color=col, ls=ls, lw=2, label=name)
    ax.axvline(a.lam, color="grey", lw=1, ls=":")
    ax.set_xlabel("coupling strength lambda"); ax.set_ylabel("fraction of regions staying High")
    ax.set_title("Resilience of the High state (cascade from all-High)"); ax.legend(frameon=False); ax.grid(alpha=.3)
    fig.savefig(out / "baseline_resilience_curve.png", dpi=150, bbox_inches="tight"); plt.close(fig)

    # ---- 6. comparison model: threshold contagion seeded at both hippocampi ----
    seeds = [idx["Left-Hippocampus"], idx["Right-Hippocampus"]]
    thetas = np.round(np.arange(0.05, 0.501, 0.025), 3)
    rows = []
    for th in thetas:
        r_ = {"theta": float(th)}
        for tag, gname in (("control", "C_uniform"), ("impaired", "I_uniform")):
            sv, ok = contagion(games[gname].W, seeds, float(th))
            r_[f"affected_{tag}"] = int(sv.sum()); r_[f"NE_ok_{tag}"] = bool(ok)
        rows.append(r_)
    ct = pd.DataFrame(rows); ct.to_csv(out / "baseline_contagion_comparison.csv", index=False)
    tip_c = {t: float(ct[ct[f"affected_{t}"] < 0.5 * len(nodes)].theta.min()) for t in ("control", "impaired")}
    s_ex, _ = contagion(games["C_uniform"].W, seeds, 0.20)
    fig, ax = plt.subplots(figsize=(7.5, 4.4))
    ax.plot(ct.theta, ct.affected_control, color="#2e8b57", lw=2, marker="o", ms=3, label="Control")
    ax.plot(ct.theta, ct.affected_impaired, color="#c0392b", lw=2, marker="s", ms=3, label="Impaired")
    ax.set_xlabel("activation threshold theta"); ax.set_ylabel("number of affected regions (of 168)")
    ax.set_title("Threshold contagion seeded at both hippocampi"); ax.legend(frameon=False); ax.grid(alpha=.3)
    fig.savefig(out / "baseline_contagion_curve.png", dpi=150, bbox_inches="tight"); plt.close(fig)
    contagion_json = {"seeds": ["Left-Hippocampus", "Right-Hippocampus"],
                      "rule": "node affected iff sum_j w_ij s_j >= theta * sum_j w_ij (positive weights, equal-strength normalised)",
                      "all_fixed_points_are_NE": bool(ct.NE_ok_control.all() and ct.NE_ok_impaired.all()),
                      "first_theta_where_spread_below_half": tip_c,
                      "affected_at_theta_0.20_control": [nodes[i] for i in np.where(s_ex == 1)[0]],
                      "curve_file": "baseline_contagion_comparison.csv"}

    summary = pd.DataFrame([{"scenario": k, **v["cascade_from_all_High"], **{f"rs_{kk}": vv for kk, vv in v["random_starts"].items()}} for k, v in scen_out.items()])
    summary.to_csv(out / "baseline_equilibria_summary.csv", index=False)

    game_json = {
        "game_definition": {
            "players": {"description": "each of the 168 graph nodes (brain regions) is a player; neighbours = graph edges",
                        "n_players": len(nodes), "focal_players_for_payoff_matrix": focal2},
            "strategies": {"set_per_player": LEVELS, "encoding": {"Low": 0, "Mid": 1, "High": 2}},
            "outcome": "strategy profile s -> payoff vector u(s), potential Phi(s) and level fractions",
            "utility": "u_i(s) = lam * sum_j w_ij * kappa(s_i,s_j) + b*s_i - c_i*s_i^2 ; kappa(a,b)=1-(a-b)^2/4",
            "potential": "Phi(s) = lam * sum_{i<j} w_ij kappa(s_i,s_j) + sum_i (b s_i - c_i s_i^2)  (exact potential game)",
            "cost": {"uniform": "c_i = c0", "atrophy": "c_i = c0 + alpha*max(d_i,0), d_i = Cohen's d (Control - Impaired, covariate-adjusted volume)"},
            "parameters": p,
        },
        "verification": verification,
        "tipping_coupling_lambda_75pct_High": tip,
        "comparison_threshold_contagion": contagion_json,
        "interpretation_and_caveats": [
            "Exact potential game: pure Nash equilibria exist; every equilibrium found was verified by unilateral-deviation check.",
            "Uniform-cost scenarios have a single trivial equilibrium (all High); the cost scenarios (atrophy) create the interesting equilibria.",
            "Regions with large atrophy effect size (hippocampus, amygdala, parahippocampal...) are intrinsically vulnerable; neighbours can rescue some of them (n_rescued_by_neighbours).",
            "Control vs Impaired difference is sensitive to the coupling lambda (curves cross, see equilibria_sweep.csv) and to weight normalisation: with raw weights the smaller Impaired sample has larger |r| and looks MORE resilient. Treat the comparison as a modelling illustration, not clinical evidence.",
        ],
        "scenarios": scen_out,
        "focal_subgames": focal_json,
        "collapsed_regions_in_disease_scenario(I_atrophy)": {k: round(float(v), 3) for k, v in collapsed.head(25).items()},
        "n_collapsed_regions_in_disease_scenario": int(len(collapsed)),
        "files": ["baseline_payoff_matrix.csv", "baseline_equilibria_summary.csv", "baseline_equilibria_sweep.csv", "baseline_node_equilibrium.csv", "baseline_resilience_curve.png", "baseline_contagion_comparison.csv", "baseline_contagion_curve.png"],
    }
    with open(out / "baseline_game_output.json", "w") as fh:
        json.dump(game_json, fh, indent=2, ensure_ascii=False)
    print(json.dumps(verification), "tipping lambda:", tip)
    print({k: v["buffering"] for k, v in scen_out.items()})
    print(summary[["scenario", "frac_low_mean", "frac_mid_mean", "frac_high_mean", "rs_n_distinct_pure_NE", "rs_best_NE_frac_high"]].round(3).to_string())
    print("collapsed (I_atrophy):", list(collapsed.index)[:15], len(collapsed))
    for k, v in focal_json.items():
        print(k, v["pure_NE"], "3p:", v["three_player_subgame"]["pure_NE"])


if __name__ == "__main__":
    main()
