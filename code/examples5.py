#!/usr/bin/env python3
"""Five example games on the OASIS brain graphs, all different from the instructor's coordination example.
A anti-coordination (negative edge) | B threshold contagion | C continuous-effort network game (Bonacich)
D zero-sum attacker/defender over lobes | E cooperative game (Shapley values)"""
import itertools, json, math
from pathlib import Path
import numpy as np, pandas as pd
from scipy.optimize import linprog
from phase1 import residualize, design, pairwise_corr
from baseline_levels import load_W, support_enumeration

root = Path(__file__).resolve().parents[1] / "outputs"
edges = pd.read_csv(root / "graph_edges.csv"); atr = pd.read_csv(root / "node_atrophy.csv")
nodes = list(atr.node); ix = {n: i for i, n in enumerate(nodes)}
Wc, Wi = load_W(edges, "control", nodes), load_W(edges, "impaired", nodes)
tgt = np.abs(Wc).sum(1).mean(); Wi_n = Wi * tgt / np.abs(Wi).sum(1).mean()
out = {}

# ---------- A: anti-coordination on the most negative edge ----------
neg = edges[(edges.group == "control") & (edges.r < 0)].sort_values("r").iloc[0]
w = abs(neg.r); a_, g_ = 1.0, 6.0          # u_i = a*s_i - g*|w|*s_i*s_j , s in {0 Low,1 High}
u = lambda si, sj: a_ * si - g_ * w * si * sj
A = np.array([[u(i, j) for j in (0, 1)] for i in (0, 1)]); B = A.T.copy()
ne = support_enumeration(A, B)
out["A"] = {"players": [neg.u, neg.v], "r": round(float(neg.r), 3), "payoff_P1": A.round(3).tolist(),
            "NE": [{"p1": x.tolist(), "p2": y.tolist(), "u1": round(u1, 3), "u2": round(u2, 3)} for x, y, u1, u2 in ne]}

# ---------- B: threshold contagion (monotone game, fixed points = NE) ----------
def cascade(W, seeds, theta):
    Wp = np.clip(W, 0, None); th = theta * Wp.sum(1)
    s = np.zeros(len(nodes), int); s[seeds] = 1
    while True:
        new = ((Wp @ s >= th) | (s == 1)).astype(int)
        new[seeds] = 1
        if (new == s).all(): break
        s = new
    # verify NE: non-seed node plays 1 iff weighted affected-neighbour mass >= threshold
    ok = all((s[i] == 1) == (Wp[i] @ s >= th[i]) for i in range(len(nodes)) if i not in seeds)
    return s, ok
seeds = [ix["Left-Hippocampus"], ix["Right-Hippocampus"]]
curve = []
for th in (0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50):
    sc, ok1 = cascade(Wc, seeds, th); si, ok2 = cascade(Wi_n, seeds, th)
    curve.append({"theta": th, "affected_control": int(sc.sum()), "affected_impaired": int(si.sum()), "NE_verified": bool(ok1 and ok2)})
out["B"] = {"seeds": ["Left-Hippocampus", "Right-Hippocampus"], "curve": curve}

# ---------- C: continuous effort game u_i = alpha_i x_i - x_i^2/2 + delta*sum_j w_ij x_i x_j ----------
def rho_of(W): return max(abs(np.linalg.eigvals(np.clip(W, 0, None))))
DELTA = 0.8 / max(rho_of(Wc), rho_of(Wi_n))      # same coupling for both groups -> fair comparison
def effort(W, alpha):
    Wp = np.clip(W, 0, None); delta = DELTA
    x = np.linalg.solve(np.eye(len(nodes)) - delta * Wp, alpha)
    grad = alpha - x + delta * Wp @ x        # first-order condition (must be 0)
    return x, delta, float(np.abs(grad).max())
d_pos = np.clip(atr.set_index("node").loc[nodes, "cohen_d_atrophy"].values, 0, None)
alpha = 1.0 - 0.5 * d_pos / d_pos.max()      # atrophic regions have lower stand-alone effort
xc, dc, ec = effort(Wc, alpha); xi, di, ei = effort(Wi_n, alpha)
top = pd.Series(xc, index=nodes).sort_values(ascending=False).head(5).round(3).to_dict()
out["C"] = {"delta_control": round(dc, 4), "max_FOC_error": max(ec, ei), "total_effort_control": round(float(xc.sum()), 2),
            "total_effort_impaired": round(float(xi.sum()), 2), "alone_total": round(float(alpha.sum()), 2),
            "top5_control": top, "mean_effort_hippocampi_control": round(float(xc[[ix['Left-Hippocampus'], ix['Right-Hippocampus']]].mean()), 3),
            "mean_effort_hippocampi_impaired": round(float(xi[[ix['Left-Hippocampus'], ix['Right-Hippocampus']]].mean()), 3),
            "alone_hippocampi": round(float(alpha[[ix['Left-Hippocampus'], ix['Right-Hippocampus']]].mean()), 3)}

# ---------- D: zero-sum attacker (disease) vs defender over lobes ----------
lobes = ["subcortical", "temporal", "parietal", "frontal"]
D = atr.assign(dpos=np.clip(atr.cohen_d_atrophy, 0, None)).groupby("lobe").dpos.mean().loc[lobes].values
Apay = np.array([[D[a] * (1 - 0.6 * (a == p)) for p in range(4)] for a in range(4)])   # attacker payoff
def solve_zs(M):
    m, n = M.shape
    c = np.r_[np.zeros(m), -1]; Aub = np.c_[-M.T, np.ones(n)]; r = linprog(c, A_ub=Aub, b_ub=np.zeros(n), A_eq=[np.r_[np.ones(m), 0]], b_eq=[1], bounds=[(0, None)] * m + [(None, None)])
    return r.x[:m], r.x[m]
x, val = solve_zs(Apay); y, val2 = solve_zs(-Apay.T)
sup = [o for o in support_enumeration(Apay, -Apay)]
out["D"] = {"lobes": lobes, "mean_atrophy_d": D.round(3).tolist(), "attacker_payoff": Apay.round(3).tolist(),
            "attacker_mix": x.round(3).tolist(), "defender_mix": y.round(3).tolist(), "value": round(float(val), 4), "value_check_defender": round(float(-val2), 4),
            "n_NE_support_enumeration": len(sup)}

# ---------- E: cooperative game, Shapley values of a 6-region memory network ----------
team = ["Left-Hippocampus", "Right-Hippocampus", "Left-Amygdala", "Right-Amygdala", "rh_G_occipit-temp_med-Parahippocampal_part", "lh_G_precuneus"]
df = pd.read_csv(root / "feature_table.csv", index_col=0)
shap = {}
for gname, sub in (("control", df[df.CDR == 0]), ("impaired", df[df.CDR >= 0.5])):
    R = residualize(sub[nodes].values.astype(float), design(sub)); r, _ = pairwise_corr(R)
    ti = [ix[t] for t in team]; rr = np.clip(r[np.ix_(ti, ti)], 0, None); np.fill_diagonal(rr, 0)
    v = lambda S: sum(rr[i, j] for i, j in itertools.combinations(S, 2))
    n = len(team); phi = np.zeros(n)
    for i in range(n):
        others = [k for k in range(n) if k != i]
        for k in range(n):
            for S in itertools.combinations(others, k):
                phi[i] += math.factorial(k) * math.factorial(n - k - 1) / math.factorial(n) * (v(S + (i,)) - v(S))
    shap[gname] = {"phi": dict(zip(team, phi.round(3))), "v_grand": round(v(tuple(range(n))), 3), "sum_phi": round(float(phi.sum()), 3)}
out["E"] = shap
json.dump(out, open(root / "examples5.json", "w"), indent=1, ensure_ascii=False, default=float)
print(json.dumps(out, indent=1, ensure_ascii=False, default=float))
