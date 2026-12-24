#!/usr/bin/env python3
"""Worked 3-player example with REAL numbers from the OASIS Control graph (different from the instructor's example).
Players: Left-Hippocampus (HL), Right-Hippocampus (HR), Left-Putamen (P). Strategies Low/Mid/High (0/1/2).
Brute-force enumeration of all 27 profiles + independent checks (potential, best-response dynamics)."""
import itertools, json
from pathlib import Path
import numpy as np
import pandas as pd
from phase1 import residualize, design, pairwise_corr
from baseline_levels import Game, K, LEVELS

root = Path(__file__).resolve().parents[1] / "outputs"
df = pd.read_csv(root / "feature_table.csv", index_col=0)
atr = pd.read_csv(root / "node_atrophy.csv").set_index("node")
nodes = [c for c in df.columns if c not in ("Sex", "Age", "eTIV", "CDR", "MMSE")]
ctrl = df[df.CDR == 0]
R = residualize(ctrl[nodes].values.astype(float), design(ctrl))
r, _ = pairwise_corr(R)
players = ["Left-Hippocampus", "Right-Hippocampus", "Left-Putamen"]
ix = [nodes.index(p) for p in players]
W = r[np.ix_(ix, ix)].copy(); np.fill_diagonal(W, 0)
d = atr.loc[players, "cohen_d_atrophy"].values
b, c0, alpha, lam = 1.0, 0.15, 0.6, 6.0   # lam large on purpose: only 2 neighbours per player in this toy
c = c0 + alpha * np.clip(d, 0, None)
g = Game(W, c, lam, b)

rows, ne = [], []
for prof in itertools.product(range(3), repeat=3):
    s = np.array(prof); u = g.payoffs(s)
    rows.append({"profile": "".join(LEVELS[k][0] for k in prof), "uHL": round(u[0], 3), "uHR": round(u[1], 3), "uP": round(u[2], 3),
                 "potential": round(g.potential(s), 3), "NE": g.is_nash(s)})
    if g.is_nash(s):
        ne.append(prof)
tab = pd.DataFrame(rows)
# independent check 1: NE by explicit unilateral-deviation search (no vectorisation)
def u_i(i, s):
    return sum(lam * W[i, j] * (1 - (s[i] - s[j]) ** 2 / 4) for j in range(3) if j != i) + b * s[i] - c[i] * s[i] ** 2
ne2 = [p for p in itertools.product(range(3), repeat=3)
       if all(u_i(i, p) >= max(u_i(i, p[:i] + (a,) + p[i + 1:]) for a in range(3)) - 1e-12 for i in range(3))]
assert set(ne) == set(ne2)
# independent check 2: best-response dynamics from all 27 starts lands only on NE
rng = np.random.default_rng(0)
ends = {tuple(g.best_response_dynamics(np.array(s0), rng)) for s0 in itertools.product(range(3), repeat=3)}
assert ends <= set(ne)
res = {"W": W.round(3).tolist(), "d": d.round(3).tolist(), "c": c.round(3).tolist(),
       "own_best_level_alone": [LEVELS[k] for k in g.own.argmax(1)],
       "NE": ["".join(LEVELS[k][0] for k in p) for p in ne], "best_response_ends": sorted("".join(LEVELS[k][0] for k in e) for e in ends),
       "potential_max_profile": tab.loc[tab.potential.idxmax(), "profile"]}
print(json.dumps(res, ensure_ascii=False)); print(tab[tab.NE].to_string()); print(tab.sort_values("potential", ascending=False).head(4).to_string())
# basin of attraction: where best-response dynamics ends from every start (several update orders)
from collections import Counter
cnt = Counter()
for s0 in itertools.product(range(3), repeat=3):
    for seed in range(20):
        e = g.best_response_dynamics(np.array(s0), np.random.default_rng(seed))
        cnt["".join(LEVELS[k][0] for k in e)] += 1
print("basins (of 540 runs):", dict(cnt))
# 2-player induced game HL x HR with Putamen fixed at High
M = np.zeros((3, 3, 2))
for a in range(3):
    for bb in range(3):
        s = np.array([a, bb, 2]); M[a, bb] = g.payoffs(s)[:2]
print("payoff grid HL(rows) x HR(cols), P=High"); print(M.round(3).tolist())
sub_ne = [(LEVELS[a], LEVELS[bb]) for a in range(3) for bb in range(3)
          if M[a, bb, 0] >= M[:, bb, 0].max() - 1e-9 and M[a, bb, 1] >= M[a, :, 1].max() - 1e-9]
print("pure NE of induced 2-player game:", sub_ne)
for name, gg in (("lam=0 (no network)", Game(W, c, 0.0, b)), ("uniform cost c0", Game(W, np.full(3, c0), lam, b))):
    print(name, "NE:", ["".join(LEVELS[k][0] for k in p) for p in itertools.product(range(3), repeat=3) if gg.is_nash(np.array(p))])
tab.to_csv(root / "toy_example_profiles.csv", index=False)
