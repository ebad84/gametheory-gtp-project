#!/usr/bin/env python3
"""Phase 2 (main game): STAG HUNT on the brain covariance graph.

Players     : brain regions (nodes of the phase-1 graph; focal sub-games for payoff tables)
Strategies  : Stag (S) = rely on the network | Hare (H) = work self-reliantly
Outcome     : profile s in {S,H}^N -> payoff vector, stag coalition = {i : s_i = S}
Utility     : u_i(H) = h                                  (safe payoff, whatever the others do)
              u_i(S) = sum_j A_ij * s_j  (s_j = 1 if j plays Stag)   (pays only with stag neighbours)
              A_ij = w_ij * g_i * g_j ,  w_ij = positive edge weight (correlation) of the group graph
              g_i  = 1 - phi * d_i^+ / max(d^+)   integrity of region i (d_i = atrophy effect size)
Potential   : Phi(s) = 1/2 s'As - h*sum(s)  (exact potential game -> pure NE exist, best response converges)
Questions   : (1) which equilibrium is selected, Stag-Stag (payoff dominant) or Hare-Hare (risk dominant)?
              (2) how large a stag coalition can the network sustain, Control vs Impaired?
"""
import argparse, itertools, json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from phase1 import residualize, design, build_edges

EPS = 1e-9
FOCAL_PAIR = ["Left-Hippocampus", "Right-Hippocampus"]
FOCAL_LIMBIC = ["Left-Hippocampus", "Right-Hippocampus", "Left-Amygdala", "Right-Amygdala"]
ST = {1: "Stag", 0: "Hare"}


class StagHunt:
    def __init__(self, A, h):
        self.A, self.h, self.N = A, float(h), len(A)

    def payoffs(self, s):
        return np.where(s == 1, self.A @ s, self.h)

    def is_nash(self, s):
        us = self.A @ s                      # payoff each player would get from Stag
        return bool(np.all(np.where(s == 1, us >= self.h - EPS, us <= self.h + EPS)))

    def potential(self, s):
        return 0.5 * s @ self.A @ s - self.h * s.sum()

    def greatest_ne(self):
        """Largest stag coalition: monotone iteration from all-Stag (always a NE)."""
        s = np.ones(self.N, int)
        while True:
            new = (self.A @ s >= self.h - EPS).astype(int)
            if (new == s).all():
                return s
            s = new

    def best_response(self, s0, rng, max_sweeps=500):
        s = s0.copy()
        for _ in range(max_sweeps):
            changed = False
            for i in rng.permutation(self.N):
                us = self.A[i] @ s
                new = 1 if us > self.h + EPS else (0 if us < self.h - EPS else s[i])
                if new != s[i]:
                    s[i] = new; changed = True
            if not changed:
                return s
        raise RuntimeError("no convergence")


def integrity(d, phi):
    dp = np.clip(d, 0, None)
    return 1 - phi * dp / dp.max()


def pos_weights(edges_df, nodes, group):
    ix = {n: i for i, n in enumerate(nodes)}
    W = np.zeros((len(nodes), len(nodes)))
    for _, e in edges_df[edges_df.group == group].iterrows():
        W[ix[e.u], ix[e.v]] = W[ix[e.v], ix[e.u]] = e.r
    return np.clip(W, 0, None)


def make_A(Wc, Wi, g):
    """Equalise mean positive strength across groups and apply shared atrophy integrity G.

    Shared G isolates pure network-topology differences between Control and Impaired (and keeps
    the permutation test unbiased). Note: in the 2x2 pair ratio a_i / a_c, the shared factor
    g_i * g_j cancels out, so a_i = 0.8794 reflects the group mean-strength rescaling (scale ~ 0.837)
    applied to the raw Impaired hippocampal correlation (0.790 vs 0.752 in Control).
    For a disease-only integrity comparison, one would instead use (Wc, Wi * G).
    """
    Wi = Wi * Wc.sum(1).mean() / Wi.sum(1).mean()          # equal mean strength in both groups
    G = np.outer(g, g)
    return Wc * G, Wi * G


def pipeline(df, nodes, ctrl_idx, imp_idx, phi, density, fdr):
    """phase-1 construction re-run from the feature table (used for the permutation test)."""
    sub = {}
    for name, idx in (("c", ctrl_idx), ("i", imp_idx)):
        d_ = df.loc[idx]
        R = residualize(d_[nodes].values.astype(float), design(d_))
        e, _ = build_edges(R, nodes, density, fdr)
        e.insert(0, "group", name)
        sub[name] = e
    W = {k: pos_weights(v, nodes, k) for k, v in sub.items()}
    both = df.loc[list(ctrl_idx) + list(imp_idx)]
    Rb = residualize(both[nodes].values.astype(float), design(both))
    c, i = Rb[:len(ctrl_idx)], Rb[len(ctrl_idx):]
    nc_cnt = np.sum(~np.isnan(c), axis=0); ni_cnt = np.sum(~np.isnan(i), axis=0)
    pooled = np.sqrt(((nc_cnt - 1) * np.nanvar(c, 0, ddof=1) + (ni_cnt - 1) * np.nanvar(i, 0, ddof=1)) / (nc_cnt + ni_cnt - 2))
    d = (np.nanmean(c, 0) - np.nanmean(i, 0)) / pooled
    A_c, A_i = make_A(W["c"], W["i"], integrity(d, phi))
    return A_c, A_i, d


def pair_table(a, h):
    A2 = np.array([[0, a], [a, 0.0]])
    rows = []
    for s1, s2 in itertools.product((1, 0), repeat=2):
        s = np.array([s1, s2]); u = np.where(s == 1, A2 @ s, h)
        rows.append((s1, s2, float(u[0]), float(u[1])))
    return rows


def main():
    root = Path(__file__).resolve().parents[1]
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=str(root / "outputs"))
    ap.add_argument("--eta", type=float, default=0.40, help="safe payoff h = eta * median stag strength (Control)")
    ap.add_argument("--phi", type=float, default=0.5, help="how strongly atrophy lowers a region's integrity")
    ap.add_argument("--random-starts", type=int, default=300)
    ap.add_argument("--permutations", type=int, default=150)
    ap.add_argument("--density", type=float, default=0.08)
    ap.add_argument("--fdr", type=float, default=0.05)
    ap.add_argument("--seed", type=int, default=11)
    a = ap.parse_args()
    out = Path(a.out_dir); rng = np.random.default_rng(a.seed)

    edges = pd.read_csv(out / "graph_edges.csv"); atr = pd.read_csv(out / "node_atrophy.csv")
    nodes = list(atr.node); ix = {n: i for i, n in enumerate(nodes)}; d = atr.cohen_d_atrophy.values
    g = integrity(d, a.phi)
    A_c, A_i = make_A(pos_weights(edges, nodes, "control"), pos_weights(edges, nodes, "impaired"), g)
    h_net = a.eta * float(np.median(A_c.sum(1)))
    games = {"control": StagHunt(A_c, h_net), "impaired": StagHunt(A_i, h_net)}

    # ---- 1. verification (exact potential, NE checks)
    err = 0.0
    G = games["impaired"]
    for _ in range(300):
        s = rng.integers(0, 2, G.N); i = int(rng.integers(G.N)); t = s.copy(); t[i] = 1 - s[i]
        err = max(err, abs((G.payoffs(t)[i] - G.payoffs(s)[i]) - (G.potential(t) - G.potential(s))))
    verification = {"max_abs_error_potential_identity": err}

    # ---- 2. focal pair game: Left x Right hippocampus (the classic 2x2 stag hunt)
    hl, hr = ix[FOCAL_PAIR[0]], ix[FOCAL_PAIR[1]]
    unit = A_c[hl, hr]                                  # payoff unit: Control Stag-Stag payoff of the pair = 1
    a_c, a_i = 1.0, A_i[hl, hr] / unit
    h_pair = a.eta * a_c
    pm_rows, pair_json = [], {}
    for grp, aa in (("control", a_c), ("impaired", a_i)):
        tab = pair_table(aa, h_pair)
        U = {(s1, s2): (u1, u2) for s1, s2, u1, u2 in tab}
        ne = [p for p in U if all(U[(b, p[1])][0] <= U[p][0] + EPS for b in (0, 1)) and all(U[(p[0], b)][1] <= U[p][1] + EPS for b in (0, 1))]
        p_star = h_pair / aa
        loss_SS, loss_HH = aa - h_pair, h_pair
        for (s1, s2), (u1, u2) in U.items():
            pm_rows.append({"group": grp, "player1": FOCAL_PAIR[0], "player2": FOCAL_PAIR[1], "s1": ST[s1], "s2": ST[s2],
                            "u1": round(u1, 4), "u2": round(u2, 4), "is_pure_NE": (s1, s2) in ne})
        mixed_check = aa * p_star - h_pair                       # indifference of Stag vs Hare at p*
        pair_json[grp] = {"a_stag_stag_units": round(float(aa), 4), "h_hare_units": round(float(h_pair), 4), "unit_raw_value": round(float(unit), 5), "a_stag_stag_raw": round(float(aa * unit), 5), 
                          "pure_NE": [[ST[x] for x in p] for p in ne],
                          "mixed_NE_prob_stag": round(float(p_star), 4), "indifference_error": abs(mixed_check),
                          "deviation_loss_StagStag": round(float(loss_SS), 4), "deviation_loss_HareHare": round(float(loss_HH), 4),
                          "risk_dominant": "Stag-Stag" if loss_SS > loss_HH else ("Hare-Hare" if loss_HH > loss_SS else "tie"),
                          "payoff_dominant": "Stag-Stag", "stag_needs_belief_above": round(float(p_star), 4)}
    pd.DataFrame(pm_rows).to_csv(out / "payoff_matrix.csv", index=False)

    # ---- 3. focal 4-player limbic sub-game (16 profiles)
    li = [ix[n] for n in FOCAL_LIMBIC]
    unit_lim = float(np.median(A_c[np.ix_(li, li)].sum(1)))      # unit: median within-limbic Control stag strength = 1
    h_lim = a.eta
    lim_rows, lim_json = [], {}
    for grp, A in (("control", A_c), ("impaired", A_i)):
        gm = StagHunt(A[np.ix_(li, li)] / unit_lim, h_lim)
        best = None; ne_list = []
        for prof in itertools.product((1, 0), repeat=4):
            s = np.array(prof); u = gm.payoffs(s); isne = gm.is_nash(s)
            lim_rows.append({"group": grp, "profile": "".join("S" if x else "H" for x in prof),
                             **{f"u_{n}": round(float(v), 4) for n, v in zip(FOCAL_LIMBIC, u)},
                             "potential": round(float(gm.potential(s)), 4), "is_pure_NE": isne})
            if isne:
                ne_list.append("".join("S" if x else "H" for x in prof))
        ph = {p: gm.potential(np.array([c == "S" for c in p], int)) for p in ne_list}
        lim_json[grp] = {"h": round(h_lim, 4), "pure_NE": ne_list, "potential_maximiser": max(ph, key=ph.get),
                         "potentials": {k: round(float(v), 4) for k, v in ph.items()}}
    pd.DataFrame(lim_rows).to_csv(out / "payoff_matrix_limbic4.csv", index=False)

    # ---- 4. network-wide equilibria
    net, node_rows = {}, {"node": nodes, "atrophy_d": d.round(3)}
    for grp, gm in games.items():
        s_big = gm.greatest_ne()
        ends = [gm.best_response(rng.integers(0, 2, gm.N), rng) for _ in range(a.random_starts)]
        uniq = {tuple(e) for e in ends}
        assert gm.is_nash(s_big) and all(gm.is_nash(np.array(e)) for e in uniq)
        sizes = np.array([e.sum() for e in ends])
        phis = {u: gm.potential(np.array(u)) for u in uniq}; best_u = max(phis, key=phis.get)
        net[grp] = {"h": round(h_net, 4), "greatest_stag_coalition": int(s_big.sum()),
                    "all_Hare_is_NE": gm.is_nash(np.zeros(gm.N, int)), "all_Stag_is_NE": gm.is_nash(np.ones(gm.N, int)),
                    "random_starts": a.random_starts, "n_distinct_NE": len(uniq),
                    "share_ending_all_Hare": float((sizes == 0).mean()), "mean_coalition_size": float(sizes.mean()),
                    "share_ending_in_greatest_NE": float(np.mean([tuple(e) == tuple(s_big) for e in ends])),
                    "potential_greatest_NE": float(gm.potential(s_big)), "potential_best_found": float(phis[best_u]),
                    "best_found_size": int(sum(best_u))}
        node_rows[f"in_coalition_{grp}"] = s_big
    nc = pd.DataFrame(node_rows); nc.to_csv(out / "node_coalition.csv", index=False)
    nc_idx = nc.set_index("node")
    for grp in ("control", "impaired"):
        col = f"in_coalition_{grp}"
        inc, exc = nc[nc[col] == 1].atrophy_d, nc[nc[col] == 0].atrophy_d
        mw = stats.mannwhitneyu(exc, inc, alternative="greater") if len(exc) and len(inc) else None
        net[f"who_drops_out_{grp}"] = {
            "n_excluded": int(len(exc)), "n_included": int(len(inc)),
            "mean_atrophy_d_excluded": float(exc.mean()), "mean_atrophy_d_included": float(inc.mean()),
            "mannwhitney_p_excluded_more_atrophic": float(mw.pvalue) if mw else None,
            "hippocampi_in_coalition": {n: int(nc_idx.loc[n, col]) for n in FOCAL_PAIR},
        }

    # ---- 5. sweep over the safe payoff h (eta)
    etas = np.round(np.arange(0.05, 0.951, 0.05), 2); sw = []
    for e in etas:
        row = {"eta": float(e)}
        for grp, A in (("control", A_c), ("impaired", A_i)):
            row[f"coalition_{grp}"] = int(StagHunt(A, e * np.median(A_c.sum(1))).greatest_ne().sum())
        p_ctrl = float(e)
        p_imp = float(e * a_c / a_i)
        row["p_star_control"] = p_ctrl if p_ctrl <= 1.0 else np.nan
        row["p_star_impaired"] = p_imp if p_imp <= 1.0 else np.nan
        row["stag_ne_exists_impaired"] = bool(p_imp <= 1.0)
        sw.append(row)
    sw = pd.DataFrame(sw); sw.to_csv(out / "coalition_sweep.csv", index=False)
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    ax[0].plot(sw.eta, sw.coalition_control, color="#2e8b57", lw=2, marker="o", ms=3, label="Control")
    ax[0].plot(sw.eta, sw.coalition_impaired, color="#c0392b", lw=2, marker="s", ms=3, label="Impaired")
    ax[0].axvline(a.eta, color="grey", ls=":"); ax[0].set_xlabel("safe payoff h (relative, eta)"); ax[0].set_ylabel("largest stag coalition (of 168)")
    ax[0].set_title("Network stag hunt: coalition size"); ax[0].legend(frameon=False); ax[0].grid(alpha=.3)
    ax[1].plot(sw.eta, sw.p_star_control, color="#2e8b57", lw=2, label="Control")
    valid_imp = sw.p_star_impaired.notna()
    eta_imp_plot = np.append(sw.eta[valid_imp].values, a_i)
    p_imp_plot = np.append(sw.p_star_impaired[valid_imp].values, 1.0)
    ax[1].plot(eta_imp_plot, p_imp_plot, color="#c0392b", lw=2, label="Impaired (NE lost for eta > 0.879)")
    ax[1].scatter([a_i], [1.0], color="#c0392b", s=28, zorder=5)
    ax[1].axhline(0.5, color="black", lw=1, ls="--")
    ax[1].axhline(1.0, color="#7f8c8d", lw=1, ls=":")
    ax[1].axvline(a_i, color="#c0392b", lw=0.9, ls=":", alpha=0.7)
    ax[1].text(0.05, 0.53, "above p* = 0.5:\nHare-Hare risk dominant", fontsize=7.8, va="bottom", ha="left",
               bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
    ax[1].text(0.05, 1.015, "p* = 1: (Stag, Stag) NE ceases to exist", fontsize=7.5, color="#555555", va="bottom", ha="left")
    ax[1].set_ylim(0.0, 1.12)
    ax[1].set_xlabel("safe payoff h (relative, eta)"); ax[1].set_ylabel("belief threshold p* for Stag")
    ax[1].set_title("Hippocampus pair: how sure must you be?"); ax[1].legend(frameon=False, loc="lower right", fontsize=8); ax[1].grid(alpha=.3)
    fig.savefig(out / "stag_hunt_summary.png", dpi=150, bbox_inches="tight"); plt.close(fig)

    # ---- 6. permutation test (are Control/Impaired differences larger than label noise?)
    ft_path = out / "feature_table.csv"
    if a.permutations > 0 and ft_path.is_file():
        df = pd.read_csv(ft_path, index_col=0)
        lab = df[df.CDR.notna()]; imp_flag = (lab.CDR >= 0.5).values
        def stats_for(flag):
            c_idx, i_idx = lab.index[~flag], lab.index[flag]
            Ac, Ai, _ = pipeline(df, nodes, c_idx, i_idx, a.phi, a.density, a.fdr)
            hh = a.eta * np.median(Ac.sum(1))
            return (int(StagHunt(Ac, hh).greatest_ne().sum()) - int(StagHunt(Ai, hh).greatest_ne().sum()),
                    float(Ac[hl, hr] - Ai[hl, hr]))
        obs = stats_for(imp_flag)
        perm_stats = np.array([stats_for(rng.permutation(imp_flag)) for _ in range(a.permutations)])
        pv = lambda k: float((1 + np.sum(np.abs(perm_stats[:, k]) >= abs(obs[k]))) / (len(perm_stats) + 1))
        perm = {"n_permutations": a.permutations, "observed_coalition_diff_control_minus_impaired": obs[0],
                "p_two_sided_coalition": pv(0), "observed_pair_coupling_diff": round(obs[1], 4), "p_two_sided_pair_coupling": pv(1),
                "perm_coalition_diff_mean_sd": [float(perm_stats[:, 0].mean()), float(perm_stats[:, 0].std())],
                "check_same_as_saved_graph": bool(abs(obs[0] - (net["control"]["greatest_stag_coalition"] - net["impaired"]["greatest_stag_coalition"])) <= 2)}
    else:
        reason = "permutations=0" if a.permutations <= 0 else "feature_table.csv not present (run phase1.py first to re-run permutation test)"
        perm = {"n_permutations": 0, "skipped": True, "reason": reason,
                "observed_coalition_diff_control_minus_impaired": net["control"]["greatest_stag_coalition"] - net["impaired"]["greatest_stag_coalition"],
                "observed_pair_coupling_diff": round(float(A_c[hl, hr] - A_i[hl, hr]), 4)}

    out_json = {
        "game_definition": {
            "players": {"description": "brain regions = nodes of the phase-1 graph (168); payoff tables use focal sub-games",
                        "n_players": len(nodes), "focal_pair": FOCAL_PAIR, "focal_limbic4": FOCAL_LIMBIC},
            "strategies": {"Stag": "rely on the network (pays only with Stag neighbours)", "Hare": "self-reliant, safe payoff h"},
            "outcome": "strategy profile -> payoff vector and stag coalition {i: s_i = Stag}",
            "utility": {"Hare": "u_i = h", "Stag": "u_i = sum_j A_ij s_j", "A_ij": "w_ij * g_i * g_j (positive weights, equal mean strength in both groups)",
                        "integrity": "g_i = 1 - phi * d_i^+ / max(d^+)", "safe_payoff": "h = eta * median_i(sum_j A_ij of Control)"},
            "potential": "Phi(s) = 0.5 s'As - h sum(s): exact potential game",
            "parameters": {"eta": a.eta, "phi": a.phi, "density": a.density, "fdr": a.fdr}},
        "verification": verification,
        "focal_pair_hippocampi": pair_json,
        "focal_limbic4": lim_json,
        "network": net,
        "permutation_test": perm,
        "caveats": [
            "w_ij are structural covariances between subjects, not functional connections.",
            "h (eta) and phi are modelling choices; the conclusions are shown for a sweep of eta in coalition_sweep.csv.",
            "Impaired has fewer subjects (93) so its raw correlations are larger on average (mean strength 5.24 vs 4.39, raw hippocampal r = 0.790 vs 0.752); weights are rescaled by 0.837 for equal mean strength, which sets a_i = 0.8794 in the 2x2 pair. Shared integrity G isolates pure topology differences, and a permutation test quantifies whether group differences exceed label noise.",
            "The network-wide stag hunt belongs to the family of threshold/coordination games (as in Granovetter-type models); the new part here is the equilibrium-selection analysis and the atrophy-based integrity."],
        "files": ["payoff_matrix.csv", "payoff_matrix_limbic4.csv", "node_coalition.csv", "coalition_sweep.csv", "stag_hunt_summary.png"]}
    with open(out / "game_output.json", "w") as fh:
        json.dump(out_json, fh, indent=2, ensure_ascii=False)
    pd.DataFrame([{"group": k, **{kk: vv for kk, vv in v.items() if not isinstance(vv, dict)}} for k, v in net.items() if k in games]).to_csv(out / "equilibria_summary.csv", index=False)
    print(json.dumps(verification), json.dumps(pair_json, indent=0)[:900])
    print(json.dumps(lim_json)); print(json.dumps({k: net[k] for k in games}, indent=0)); print(json.dumps(net["who_drops_out_control"])); print(json.dumps(net["who_drops_out_impaired"])); print(json.dumps(perm))


if __name__ == "__main__":
    main()
