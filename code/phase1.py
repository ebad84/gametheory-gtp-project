#!/usr/bin/env python3
"""Phase 1: build brain-region correlation graphs (Control vs Impaired) from OASIS FreeSurfer stats.

Pipeline
  1. parse aseg.stats + a2005s cortical stats of every subject
  2. drop repeat scans (MR2), merge clinical labels, define groups from CDR
  3. residualise every region volume on Age, Age^2, Sex, eTIV (inside each group)
  4. pairwise Pearson correlation, FDR (BH) and density-based thresholding -> signed weighted graph
  5. write graph.png, graph_neighbors.txt, edges/stats tables and per-region atrophy effect sizes
"""
import argparse, json, math
from pathlib import Path
import numpy as np
import pandas as pd
import networkx as nx
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from common import load_features, load_labels, lobe_of, hemi_of, LOBES

LOBE_COLORS = {"frontal": "#1f77b4", "sensorimotor": "#ff7f0e", "parietal": "#2ca02c",
               "temporal": "#d62728", "occipital": "#9467bd", "cingulate": "#8c564b",
               "insula": "#e377c2", "subcortical": "#111111", "other": "#999999"}


def residualize(vals, cov):
    """Regress every column of vals on cov (n x k design) and return residuals (NaN kept)."""
    out = np.full(vals.shape, np.nan)
    for j in range(vals.shape[1]):
        y = vals[:, j]
        m = ~np.isnan(y)
        beta, *_ = np.linalg.lstsq(cov[m], y[m], rcond=None)
        out[m, j] = y[m] - cov[m] @ beta
    return out


def design(df):
    z = lambda x: (x - x.mean()) / x.std(ddof=0)
    age = z(df["Age"].values.astype(float))
    return np.column_stack([np.ones(len(df)), age, age ** 2,
                            (df["Sex"] == "M").astype(float).values, z(df["eTIV"].values.astype(float))])


def pairwise_corr(R):
    p = R.shape[1]
    mask = ~np.isnan(R)
    r = np.eye(p)
    n = np.full((p, p), mask.shape[0])
    for i in range(p):
        for j in range(i + 1, p):
            m = mask[:, i] & mask[:, j]
            r[i, j] = r[j, i] = np.corrcoef(R[m, i], R[m, j])[0, 1]
            n[i, j] = n[j, i] = m.sum()
    return r, n


def bh_fdr(pvals):
    p = np.asarray(pvals)
    order = np.argsort(p)
    ranked = p[order] * len(p) / (np.arange(len(p)) + 1)
    q = np.minimum.accumulate(ranked[::-1])[::-1]
    out = np.empty_like(q)
    out[order] = np.minimum(q, 1)
    return out


def build_edges(R, nodes, density, fdr):
    r, n = pairwise_corr(R)
    iu = np.triu_indices(len(nodes), 1)
    rv, nv = r[iu], n[iu]
    t = rv * np.sqrt((nv - 2) / (1 - rv ** 2))
    pv = 2 * stats.t.sf(np.abs(t), nv - 2)
    qv = bh_fdr(pv)
    k = int(round(density * len(rv)))
    sig = np.where(qv < fdr)[0]
    keep = sig[np.argsort(-np.abs(rv[sig]))][:k]
    tau = float(np.abs(rv[keep]).min()) if len(keep) else float("nan")
    edges = pd.DataFrame({"u": [nodes[i] for i in iu[0][keep]], "v": [nodes[j] for j in iu[1][keep]],
                          "r": rv[keep], "q": qv[keep], "n": nv[keep]})
    info = {"n_pairs": int(len(rv)), "n_fdr_significant": int(len(sig)), "tau_abs_r": tau,
            "n_edges": int(len(keep))}
    return edges, info


def make_graph(nodes, edges):
    G = nx.Graph()
    G.add_nodes_from(nodes)
    for _, e in edges.iterrows():
        G.add_edge(e.u, e.v, weight=float(e.r))
    return G


def write_neighbors(G, nodes, path):
    with open(path, "w") as fh:
        for v in nodes:
            nb = sorted(G.neighbors(v))
            fh.write(f"{v}: {', '.join(nb) if nb else 'no neighbor'}\n")


def circular_pos(nodes):
    """Ring layout: left hemisphere grouped by lobe, right hemisphere mirrored."""
    order = {l: i for i, l in enumerate(LOBES)}
    key = lambda v: (order.get(lobe_of(v), 99), v)
    left = sorted([v for v in nodes if hemi_of(v) == "L"], key=key)
    right = sorted([v for v in nodes if hemi_of(v) == "R"], key=key, reverse=True)
    ring = left + right
    ang = np.linspace(0, 2 * np.pi, len(ring), endpoint=False) + np.pi / 2
    return {v: (math.cos(a), math.sin(a)) for v, a in zip(ring, ang)}


def draw_graph(G, nodes, title, path):
    pos = circular_pos(nodes)
    fig, ax = plt.subplots(figsize=(13, 13))
    pos_e = [(u, v) for u, v, d in G.edges(data=True) if d["weight"] > 0]
    neg_e = [(u, v) for u, v, d in G.edges(data=True) if d["weight"] < 0]
    w = lambda es: [0.4 + 2.5 * abs(G[u][v]["weight"]) for u, v in es]
    nx.draw_networkx_edges(G, pos, edgelist=pos_e, width=w(pos_e), edge_color="#2e8b57", alpha=0.45, ax=ax)
    nx.draw_networkx_edges(G, pos, edgelist=neg_e, width=w(neg_e), edge_color="#c0392b", alpha=0.6, ax=ax)
    deg = dict(G.degree())
    nx.draw_networkx_nodes(G, pos, node_color=[LOBE_COLORS[lobe_of(v)] for v in nodes], nodelist=nodes,
                           node_size=[30 + 25 * deg[v] for v in nodes], edgecolors="white", linewidths=0.6, ax=ax)
    top_lbl = sorted(nodes, key=lambda x: -deg[x])[:14]
    for side in (-1, 1):
        side_nodes = [v for v in top_lbl if (pos[v][0] >= 0) == (side == 1)]
        side_nodes.sort(key=lambda v: pos[v][1])
        ys = [1.09 * pos[v][1] for v in side_nodes]
        min_gap = 0.085
        for _ in range(12):
            for k in range(1, len(ys)):
                if ys[k] - ys[k - 1] < min_gap:
                    mid = 0.5 * (ys[k] + ys[k - 1])
                    ys[k - 1] = mid - 0.5 * min_gap
                    ys[k] = mid + 0.5 * min_gap
        for v, ly in zip(side_nodes, ys):
            x, y = pos[v]
            lx = 1.09 * x
            if abs(ly - 1.09 * y) > 0.025:
                lx = 1.13 * x + (0.03 if side == 1 else -0.03)
                ax.plot([1.03 * x, lx * 0.98], [1.03 * y, ly], color="#7f8c8d", lw=0.6, alpha=0.7)
            ax.text(lx, ly, v, fontsize=7.2, ha="left" if side == 1 else "right", va="center")
    handles = [Line2D([0], [0], marker="o", ls="", color=LOBE_COLORS[l], label=l) for l in LOBES]
    handles += [Line2D([0], [0], color="#2e8b57", lw=2, label="r > 0 (co-vary)"),
                Line2D([0], [0], color="#c0392b", lw=2, label="r < 0 (trade-off)")]
    ax.legend(handles=handles, loc="lower center", ncol=5, fontsize=8, frameon=False, bbox_to_anchor=(0.5, -0.04))
    ax.set_title(f"{title}\n{G.number_of_nodes()} nodes, {G.number_of_edges()} edges, "
                 f"{sum(1 for v in nodes if deg[v]==0)} isolated", fontsize=13)
    ax.set_xlim(-1.52, 1.52); ax.set_ylim(-1.34, 1.34); ax.axis("off")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def graph_summary(G, nodes):
    deg = dict(G.degree())
    comps = sorted((len(c) for c in nx.connected_components(G)), reverse=True)
    pos = sum(1 for *_, d in G.edges(data=True) if d["weight"] > 0)
    return {"n_nodes": G.number_of_nodes(), "n_edges": G.number_of_edges(),
            "density": round(nx.density(G), 4), "positive_edges": pos,
            "negative_edges": G.number_of_edges() - pos,
            "isolated_nodes": [v for v in nodes if deg[v] == 0],
            "largest_components": comps[:5],
            "mean_degree": round(float(np.mean(list(deg.values()))), 3),
            "clustering": round(nx.average_clustering(G), 4),
            "top_degree": sorted(deg.items(), key=lambda kv: -kv[1])[:10]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=str(Path(__file__).resolve().parents[1] / "data"))
    ap.add_argument("--out-dir", default=str(Path(__file__).resolve().parents[1] / "outputs"))
    ap.add_argument("--density", type=float, default=0.08, help="target edge density per group")
    ap.add_argument("--fdr", type=float, default=0.05)
    a = ap.parse_args()
    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)

    vol, thick = load_features(a.data_dir)
    lab = load_labels(a.data_dir)
    n0 = len(vol)
    repeat = [s for s in vol.index if s.endswith("MR2") and s.replace("MR2", "MR1") in vol.index]
    vol, thick = vol.drop(index=repeat), thick.drop(index=repeat)
    df = vol.join(lab[["Sex", "Age", "eTIV", "CDR", "MMSE"]], how="left")
    nodes = list(vol.columns)
    df.to_csv(out / "feature_table.csv")

    groups = {"control": df[df.CDR == 0], "impaired": df[df.CDR >= 0.5]}
    report = {"subjects_total": n0, "repeat_scans_dropped": len(repeat), "n_nodes": len(nodes),
              "no_cdr_label_excluded": int(df.CDR.isna().sum()), "params": {"density": a.density, "fdr": a.fdr}}
    all_edges, graphs = [], {}
    for g, sub in groups.items():
        R = residualize(sub[nodes].values.astype(float), design(sub))
        edges, info = build_edges(R, nodes, a.density, a.fdr)
        edges.insert(0, "group", g)
        G = make_graph(nodes, edges)
        graphs[g] = G
        all_edges.append(edges)
        report[g] = {"n_subjects": len(sub), **info, **graph_summary(G, nodes)}
        suffix = "" if g == "control" else "_impaired"
        write_neighbors(G, nodes, out / f"graph_neighbors{suffix}.txt")
        draw_graph(G, nodes, f"Brain covariance network - {g} (CDR {'= 0' if g=='control' else '>= 0.5'}, n={len(sub)})",
                   out / f"graph{suffix}.png")
    pd.concat(all_edges).to_csv(out / "graph_edges.csv", index=False)

    ec = {frozenset(e) for e in graphs["control"].edges}
    ei = {frozenset(e) for e in graphs["impaired"].edges}
    report["edge_overlap"] = {"shared": len(ec & ei), "control_only": len(ec - ei), "impaired_only": len(ei - ec),
                              "jaccard": round(len(ec & ei) / len(ec | ei), 4)}

    # regional atrophy effect size (Cohen's d, control - impaired) on covariate-adjusted volumes
    both = pd.concat([groups["control"], groups["impaired"]])
    Rb = pd.DataFrame(residualize(both[nodes].values.astype(float), design(both)), index=both.index, columns=nodes)
    c, i = Rb.loc[groups["control"].index], Rb.loc[groups["impaired"].index]
    nc, ni = c.count(), i.count()
    pooled = np.sqrt(((nc - 1) * c.var() + (ni - 1) * i.var()) / (nc + ni - 2))
    d = (c.mean() - i.mean()) / pooled
    pd.DataFrame({"node": nodes, "lobe": [lobe_of(v) for v in nodes], "hemi": [hemi_of(v) for v in nodes],
                  "cohen_d_atrophy": d.values}).to_csv(out / "node_atrophy.csv", index=False)
    report["top_atrophy_nodes"] = d.sort_values(ascending=False).head(8).round(3).to_dict()

    with open(out / "graph_stats.json", "w") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False, default=str)
    print(json.dumps({k: report[k] for k in ("subjects_total", "repeat_scans_dropped", "n_nodes", "edge_overlap")}, indent=1))
    for g in groups:
        r = report[g]
        print(g, "n=", r["n_subjects"], "edges=", r["n_edges"], "tau=", round(r["tau_abs_r"], 3),
              "sig=", r["n_fdr_significant"], "isolated=", len(r["isolated_nodes"]), "comps=", r["largest_components"])
    print("top atrophy:", report["top_atrophy_nodes"])


if __name__ == "__main__":
    main()
