#!/usr/bin/env python3
"""Extensive-Form Game Tree (درخت بازی) & Backward Induction (SPE) for Phase 2 Stag Hunt.

Reads:
  outputs/payoff_matrix.csv          (2-player focal hippocampus subgame)
  outputs/payoff_matrix_limbic4.csv  (4-player focal limbic subgame, 16 profiles)

Writes:
  outputs/game_tree.png              (2-player extensive-form tree: Information Set + Backward Induction)
  outputs/game_tree_limbic4.png      (4-player 16-leaf limbic game tree with Backward Induction)
  outputs/game_tree_output.json      (formal tree structure, information sets, subgame decisions & SPE)
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Ellipse, Circle
import pandas as pd


C_EMERALD = "#0A2620"
C_TEAL = "#0F766E"
C_TEAL_BG = "#EBF5F2"
C_GOLD = "#C89B2B"
C_GOLD_INK = "#6F4E06"
C_GOLD_BG = "#FEF9E7"
C_CRIMSON = "#B42318"
C_CRIMSON_BG = "#FDF2F2"
C_INK = "#0E2420"
C_MUTED = "#5E756F"
C_EDGE = "#8FA39D"
C_BG = "#FFFFFF"


def solve_2p_backward_induction(pm_df: pd.DataFrame) -> dict:
    """Exact backward induction for Left-Hippocampus (P1) -> Right-Hippocampus (P2)."""
    res = {}
    for grp in ("control", "impaired"):
        sub = pm_df[pm_df["group"] == grp]
        pay = {(r.s1, r.s2): (float(r.u1), float(r.u2)) for _, r in sub.iterrows()}
        pure_ne = [[r.s1, r.s2] for _, r in sub.iterrows() if bool(r.is_pure_NE)]

        p2_after_stag = "Stag" if pay[("Stag", "Stag")][1] >= pay[("Stag", "Hare")][1] else "Hare"
        p2_after_hare = "Stag" if pay[("Hare", "Stag")][1] >= pay[("Hare", "Hare")][1] else "Hare"
        u_after_stag = pay[("Stag", p2_after_stag)]
        u_after_hare = pay[("Hare", p2_after_hare)]

        p1_choice = "Stag" if u_after_stag[0] >= u_after_hare[0] else "Hare"
        spe_outcome = [p1_choice, p2_after_stag if p1_choice == "Stag" else p2_after_hare]
        spe_payoffs = list(pay[tuple(spe_outcome)])

        res[grp] = {
            "players": ["Left-Hippocampus", "Right-Hippocampus"],
            "payoffs": {f"{k[0]}-{k[1]}": list(v) for k, v in pay.items()},
            "simultaneous_pure_NE": pure_ne,
            "information_set_P2": ["after_Stag", "after_Hare"],
            "sequential_backward_induction": {
                "P2_given_Stag": p2_after_stag,
                "P2_given_Hare": p2_after_hare,
                "P1_root": p1_choice,
                "SPE_strategy_profile": {
                    "Left-Hippocampus": p1_choice,
                    "Right-Hippocampus": f"({p2_after_stag} if Stag, {p2_after_hare} if Hare)",
                },
                "SPE_outcome_path": spe_outcome,
                "SPE_payoffs": spe_payoffs,
            },
        }
    return res


def solve_4p_backward_induction(lim_df: pd.DataFrame) -> dict:
    """Exact backward induction for sequential 4-player limbic tree: LH -> RH -> LA -> RA."""
    players = ["Left-Hippocampus", "Right-Hippocampus", "Left-Amygdala", "Right-Amygdala"]
    res = {}
    for grp in ("control", "impaired"):
        sub = lim_df[lim_df["group"] == grp]
        pay, pot, pure_ne = {}, {}, []
        for _, r in sub.iterrows():
            p = str(r["profile"])
            pay[p] = [
                float(r["u_Left-Hippocampus"]),
                float(r["u_Right-Hippocampus"]),
                float(r["u_Left-Amygdala"]),
                float(r["u_Right-Amygdala"]),
            ]
            pot[p] = float(r["potential"])
            if bool(r["is_pure_NE"]):
                pure_ne.append(p)

        dec, val = {}, {}
        for lvl in (3, 2, 1, 0):
            prefixes = sorted({k[:lvl] for k in pay}) if lvl > 0 else [""]
            for pref in prefixes:
                uS = pay[pref + "S"] if lvl == 3 else val[pref + "S"]
                uH = pay[pref + "H"] if lvl == 3 else val[pref + "H"]
                ch = "S" if uS[lvl] >= uH[lvl] else "H"
                dec[pref] = ch
                val[pref] = uS if ch == "S" else uH

        cur = ""
        for _ in range(4):
            cur += dec[cur]

        res[grp] = {
            "players_order": players,
            "simultaneous_pure_NE": pure_ne,
            "decisions_by_history": dec,
            "SPE_outcome_path": cur,
            "SPE_payoffs": [round(x, 4) for x in val[""]],
            "SPE_potential": round(pot[cur], 4),
            "all_leaves": {
                k: {"payoffs": [round(x, 4) for x in v], "potential": round(pot[k], 4), "is_pure_NE": k in pure_ne}
                for k, v in pay.items()
            },
        }
    return res


def draw_2p_game_tree(res2: dict, out_path: Path) -> None:
    """Publication-grade 2-panel extensive-form game tree for Left x Right Hippocampus."""
    fig, axes = plt.subplots(1, 2, figsize=(16.5, 7.8), dpi=200)
    fig.patch.set_facecolor(C_BG)

    c_pay = res2["control"]["payoffs"]
    i_pay = res2["impaired"]["payoffs"]

    leaves_order = [
        ("Stag-Stag", "Stag", "Stag", True, True),
        ("Stag-Hare", "Stag", "Hare", False, False),
        ("Hare-Stag", "Hare", "Stag", False, False),
        ("Hare-Hare", "Hare", "Hare", True, False),
    ]

    for panel_idx, ax in enumerate(axes):
        is_seq = (panel_idx == 1)
        ax.set_facecolor(C_BG)
        ax.set_xlim(0.0, 10.0)
        ax.set_ylim(0.0, 10.0)
        ax.axis("off")

        title = (
            "A. Extensive Form with Information Set (Simultaneous Game)"
            if not is_seq
            else "B. Perfect-Information Extensive Form & Backward Induction (SPE)"
        )
        subtitle = (
            "Dashed oval = P2 does not observe P1's move  |  2 Pure NE: (Stag, Stag) & (Hare, Hare)"
            if not is_seq
            else "Bold teal path = Backward Induction best responses  |  Unique SPE: (Stag, Stag)"
        )
        ax.text(5.0, 9.68, title, ha="center", va="top", fontsize=12.4, fontweight="bold", color=C_EMERALD)
        ax.text(5.0, 9.18, subtitle, ha="center", va="top", fontsize=9.0, color=C_MUTED)

        root = (5.0, 7.80)
        n_stag = (2.6, 5.15)
        n_hare = (7.4, 5.15)
        leaf_xs = [1.35, 3.85, 6.15, 8.65]
        leaf_y = 2.38

        for target, lbl, is_spe_edge in ((n_stag, "Stag (S)", True), (n_hare, "Hare (H)", False)):
            lw = 3.6 if (is_seq and is_spe_edge) else 1.8
            col = C_TEAL if (is_seq and is_spe_edge) else C_EDGE
            ax.plot([root[0], target[0]], [root[1], target[1]], color=col, lw=lw, zorder=1)
            if is_seq and is_spe_edge:
                mx, my = 0.52 * root[0] + 0.48 * target[0], 0.52 * root[1] + 0.48 * target[1]
                ax.annotate(
                    "", xy=(mx - 0.16, my - 0.18), xytext=(mx + 0.08, my + 0.09),
                    arrowprops=dict(arrowstyle="-|>", color=C_TEAL, lw=2.6, mutation_scale=16), zorder=4
                )
            lx = 0.5 * (root[0] + target[0]) + (-0.56 if target == n_stag else 0.56)
            ly = 0.5 * (root[1] + target[1]) + 0.18
            ax.text(
                lx, ly, lbl, ha="center", va="center", fontsize=10.2,
                fontweight="bold" if (is_seq and is_spe_edge) else "semibold",
                color=C_TEAL if (is_seq and is_spe_edge) else C_INK,
                bbox=dict(boxstyle="round,pad=0.25", fc=C_TEAL_BG if (is_seq and is_spe_edge) else "#F6F8F7", ec="none"),
                zorder=5,
            )

        if not is_seq:
            oval = Ellipse(
                xy=(5.0, 5.15), width=6.15, height=1.24,
                facecolor=C_GOLD_BG, edgecolor=C_GOLD, lw=2.0, ls="--", alpha=0.58, zorder=2
            )
            ax.add_patch(oval)
            ax.text(
                5.0, 5.15, "Information Set (P2)\nRight-Hippocampus\n(unobserved P1 action)",
                ha="center", va="center", fontsize=8.6, fontweight="bold", color=C_GOLD_INK, zorder=5
            )

        p2_nodes = [n_stag, n_stag, n_hare, n_hare]
        p2_actions = ["Stag (S)", "Hare (H)", "Stag (S)", "Hare (H)"]
        p2_optimal = [True, False, False, True]
        on_spe_path = [True, False, False, False]

        for idx in range(4):
            src = p2_nodes[idx]
            dst = (leaf_xs[idx], leaf_y)
            opt = p2_optimal[idx]
            spe = on_spe_path[idx]
            if is_seq and spe:
                col, lw = C_TEAL, 3.6
            elif is_seq and opt:
                col, lw = C_GOLD, 2.8
            else:
                col, lw = C_EDGE, 1.6
            ax.plot([src[0], dst[0]], [src[1], dst[1]], color=col, lw=lw, zorder=1)
            if is_seq and opt:
                dx = dst[0] - src[0]
                dy = dst[1] - src[1]
                mx, my = src[0] + 0.56 * dx, src[1] + 0.56 * dy
                ax.annotate(
                    "", xy=(mx + 0.08 * dx, my + 0.08 * dy), xytext=(mx - 0.05 * dx, my - 0.05 * dy),
                    arrowprops=dict(arrowstyle="-|>", color=col, lw=2.3, mutation_scale=15), zorder=4
                )
            side = -0.44 if idx in (0, 2) else 0.44
            lx = 0.5 * (src[0] + dst[0]) + side
            ly = 0.5 * (src[1] + dst[1]) + 0.10
            ax.text(
                lx, ly, p2_actions[idx], ha="center", va="center", fontsize=9.5,
                fontweight="bold" if (is_seq and opt) else "normal",
                color=C_TEAL if (is_seq and spe) else (C_GOLD_INK if (is_seq and opt) else C_INK),
                bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.88),
                zorder=5,
            )

        ax.add_patch(Circle(root, radius=0.34, facecolor=C_EMERALD, edgecolor=C_GOLD, lw=2.4, zorder=6))
        ax.text(root[0], root[1], "P1", ha="center", va="center", fontsize=11, fontweight="bold", color="white", zorder=7)
        ax.text(
            root[0], root[1] + 0.52, "Player 1: Left-Hippocampus",
            ha="center", va="bottom", fontsize=10.4, fontweight="bold", color=C_EMERALD, zorder=7
        )

        for p2_pos, tag in ((n_stag, "P2"), (n_hare, "P2")):
            ax.add_patch(Circle(p2_pos, radius=0.30, facecolor=C_TEAL, edgecolor="white", lw=2.0, zorder=6))
            ax.text(p2_pos[0], p2_pos[1], tag, ha="center", va="center", fontsize=10, fontweight="bold", color="white", zorder=7)
        if is_seq:
            ax.text(n_stag[0] - 0.46, n_stag[1] + 0.36, "P2: Right-Hipp\n(sees Stag)", ha="right", va="center", fontsize=8.6, fontweight="bold", color=C_TEAL)
            ax.text(n_hare[0] + 0.46, n_hare[1] + 0.36, "P2: Right-Hipp\n(sees Hare)", ha="left", va="center", fontsize=8.6, fontweight="bold", color=C_TEAL)

        for idx, (key, s1, s2, is_ne, is_spe) in enumerate(leaves_order):
            lx = leaf_xs[idx]
            cu1, cu2 = c_pay[key]
            iu1, iu2 = i_pay[key]

            ax.add_patch(Circle((lx, leaf_y), radius=0.11, facecolor=C_TEAL if is_spe else (C_GOLD if is_ne else C_EDGE), edgecolor="white", lw=1.2, zorder=6))

            if is_spe:
                fc, ec, lw_b = C_TEAL_BG, C_TEAL, 2.2
            elif is_ne and not is_seq:
                fc, ec, lw_b = C_GOLD_BG, C_GOLD, 1.9
            elif is_ne and is_seq:
                fc, ec, lw_b = "#FAF8F2", C_GOLD, 1.4
            else:
                fc, ec, lw_b = "#F8FAF9", "#CBD6D2", 1.1

            box = FancyBboxPatch(
                (lx - 1.08, 0.32), 2.16, 1.76,
                boxstyle="round,pad=0.06,rounding_size=0.16",
                facecolor=fc, edgecolor=ec, lw=lw_b, zorder=5
            )
            ax.add_patch(box)

            ax.text(lx, 1.88, f"({s1[0]}, {s2[0]})", ha="center", va="center", fontsize=9.8, fontweight="bold", color=C_EMERALD, zorder=6)
            ax.text(lx, 1.45, f"Ctrl: ({cu1:.3f}, {cu2:.3f})", ha="center", va="center", fontsize=8.2, family="monospace", fontweight="bold", color=C_TEAL, zorder=6)
            ax.text(lx, 1.04, f"Imp:  ({iu1:.3f}, {iu2:.3f})", ha="center", va="center", fontsize=8.2, family="monospace", fontweight="bold", color=C_CRIMSON, zorder=6)

            if is_spe:
                badge = "Unique SPE & NE" if is_seq else "Pure NE (Payoff/Risk Dom.)"
                bcol = C_TEAL
            elif is_ne:
                badge = "Subgame BR (not SPE)" if is_seq else "Pure NE (Safe)"
                bcol = C_GOLD_INK
            else:
                badge = "Not equilibrium"
                bcol = C_MUTED
            ax.text(lx, 0.58, badge, ha="center", va="center", fontsize=7.5, fontweight="bold" if is_ne else "normal", color=bcol, zorder=6)

        frame = FancyBboxPatch(
            (0.08, 0.10), 9.84, 9.78,
            boxstyle="round,pad=0.04,rounding_size=0.22",
            facecolor="none", edgecolor="#D8E1DD", lw=1.3, zorder=0
        )
        ax.add_patch(frame)

    fig.suptitle(
        "Extensive-Form Game Tree: Hippocampus Stag Hunt (OASIS, eta = 0.40, phi = 0.50)",
        fontsize=15.0, fontweight="bold", color=C_EMERALD, y=0.985
    )
    fig.text(
        0.5, 0.012,
        "Payoff vector = (u_Left-Hippocampus, u_Right-Hippocampus). In Impaired, (Stag, Stag) remains SPE for eta <= 0.8794 and flips to (Hare, Hare) for eta > 0.8794.",
        ha="center", va="bottom", fontsize=9.2, color=C_MUTED
    )
    plt.tight_layout(rect=[0.0, 0.032, 1.0, 0.955])
    fig.savefig(out_path, dpi=200, facecolor=C_BG)
    plt.close(fig)


def draw_4p_limbic_tree(res4: dict, out_path: Path) -> None:
    """Clean horizontal 16-leaf extensive-form game tree for 4-player limbic subgame."""
    fig, ax = plt.subplots(figsize=(16.5, 10.8), dpi=200)
    fig.patch.set_facecolor(C_BG)
    ax.set_facecolor(C_BG)
    ax.set_xlim(0.0, 16.5)
    ax.set_ylim(-0.75, 16.95)
    ax.axis("off")

    ctrl = res4["control"]
    imp = res4["impaired"]
    dec_c = ctrl["decisions_by_history"]
    leaves_c = ctrl["all_leaves"]
    leaves_i = imp["all_leaves"]

    profiles = [
        f"{a}{b}{c}{d}"
        for a in ("S", "H")
        for b in ("S", "H")
        for c in ("S", "H")
        for d in ("S", "H")
    ]
    y_leaf = {p: 15.3 - i * 0.98 for i, p in enumerate(profiles)}

    xs = [0.95, 2.95, 4.95, 6.95, 8.95]
    level_labels = [
        "P1: Left-Hipp\n(Root)",
        "P2: Right-Hipp",
        "P3: Left-Amyg",
        "P4: Right-Amyg",
        "16 Terminal Outcomes\n(Profile | Control / Impaired Payoffs | Phi)",
    ]
    for lx, lbl in zip(xs, level_labels):
        ha = "left" if lx == xs[-1] else "center"
        x_txt = lx + 0.18 if lx == xs[-1] else lx
        ax.text(x_txt, 16.45, lbl, ha=ha, va="center", fontsize=10.2, fontweight="bold", color=C_EMERALD)

    node_pos = {}
    for p in profiles:
        node_pos[p] = (xs[4], y_leaf[p])
    for lvl in (3, 2, 1, 0):
        prefixes = sorted({p[:lvl] for p in profiles}) if lvl > 0 else [""]
        for pref in prefixes:
            yc = 0.5 * (node_pos[pref + "S"][1] + node_pos[pref + "H"][1])
            node_pos[pref] = (xs[lvl], yc)

    spe_path = ctrl["SPE_outcome_path"]
    spe_edges = {(spe_path[:k], spe_path[: k + 1]) for k in range(4)}

    for lvl in range(4):
        prefixes = sorted({p[:lvl] for p in profiles}) if lvl > 0 else [""]
        for pref in prefixes:
            x0, y0 = node_pos[pref]
            for act in ("S", "H"):
                child = pref + act
                x1, y1 = node_pos[child]
                is_spe = (pref, child) in spe_edges
                is_br = (dec_c[pref] == act)
                if is_spe:
                    col, lw = C_TEAL, 3.2
                elif is_br:
                    col, lw = C_GOLD, 2.0
                else:
                    col, lw = "#C3D0CC", 1.2
                ax.plot([x0, x1], [y0, y1], color=col, lw=lw, zorder=1)
                mx = 0.42 * x0 + 0.58 * x1
                my = 0.42 * y0 + 0.58 * y1 + (0.14 if act == "S" else -0.16)
                ax.text(
                    mx, my, act, ha="center", va="center",
                    fontsize=8.2 if lvl < 3 else 7.4,
                    fontweight="bold" if (is_spe or is_br) else "normal",
                    color=C_TEAL if is_spe else (C_GOLD_INK if is_br else C_MUTED),
                    bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.85),
                    zorder=4,
                )

    node_cols = [C_EMERALD, C_TEAL, "#155E75", "#6F4E06"]
    for lvl in range(4):
        prefixes = sorted({p[:lvl] for p in profiles}) if lvl > 0 else [""]
        for pref in prefixes:
            x, y = node_pos[pref]
            rad = 0.24 if lvl == 0 else (0.20 if lvl < 3 else 0.16)
            ax.add_patch(Circle((x, y), radius=rad, facecolor=node_cols[lvl], edgecolor="white", lw=1.5, zorder=5))
            ax.text(x, y, f"P{lvl+1}", ha="center", va="center", fontsize=8.0 if lvl < 3 else 6.8, fontweight="bold", color="white", zorder=6)

    for p in profiles:
        x, y = node_pos[p]
        lc = leaves_c[p]
        li = leaves_i[p]
        is_spe = (p == spe_path)
        is_ne = lc["is_pure_NE"]

        ax.add_patch(Circle((x, y), radius=0.09, facecolor=C_TEAL if is_spe else (C_GOLD if is_ne else "#9FB2AC"), edgecolor="white", lw=1.0, zorder=5))

        if is_spe:
            fc, ec, lw_b = C_TEAL_BG, C_TEAL, 1.8
        elif is_ne:
            fc, ec, lw_b = C_GOLD_BG, C_GOLD, 1.6
        else:
            fc, ec, lw_b = "#FAFBFB", "#E2E9E6", 0.8

        ax.add_patch(FancyBboxPatch(
            (x + 0.18, y - 0.37), 7.22, 0.74,
            boxstyle="round,pad=0.02,rounding_size=0.10",
            facecolor=fc, edgecolor=ec, lw=lw_b, zorder=3
        ))

        uc_str = "(" + ", ".join(f"{v:.2f}" for v in lc["payoffs"]) + ")"
        ui_str = "(" + ", ".join(f"{v:.2f}" for v in li["payoffs"]) + ")"
        tag = "SPE + NE (Max Phi)" if is_spe else ("Pure NE (Safe)" if is_ne else "")

        ax.text(x + 0.32, y, p, ha="left", va="center", fontsize=9.2, family="monospace", fontweight="bold", color=C_EMERALD if is_ne else C_INK, zorder=4)
        ax.text(x + 1.05, y + 0.15, f"Ctrl: {uc_str}  Phi={lc['potential']:+.3f}", ha="left", va="center", fontsize=7.6, family="monospace", color=C_TEAL if is_ne else C_INK, zorder=4)
        ax.text(x + 1.05, y - 0.16, f"Imp:  {ui_str}  Phi={li['potential']:+.3f}", ha="left", va="center", fontsize=7.6, family="monospace", color=C_CRIMSON if is_ne else C_MUTED, zorder=4)
        if tag:
            ax.text(x + 7.28, y, tag, ha="right", va="center", fontsize=8.0, fontweight="bold", color=C_TEAL if is_spe else C_GOLD_INK, zorder=4)

    ax.text(
        8.25, -0.45,
        "Teal bold path = Unique Subgame Perfect Equilibrium (SSSS) in both Control & Impaired  |  Gold branches = Backward-Induction best responses at off-path subgames  |  S = Stag, H = Hare (h = 0.40)",
        ha="center", va="center", fontsize=8.8, color=C_MUTED,
        bbox=dict(boxstyle="round,pad=0.35", fc="#F6F8F7", ec="#D8E1DD")
    )

    fig.suptitle(
        "4-Player Limbic Extensive-Form Game Tree (16 Profiles): Left/Right Hippocampus & Amygdala",
        fontsize=14.8, fontweight="bold", color=C_EMERALD, y=0.985
    )
    plt.tight_layout(rect=[0.0, 0.01, 1.0, 0.96])
    fig.savefig(out_path, dpi=200, facecolor=C_BG)
    plt.close(fig)


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    ap = argparse.ArgumentParser(description="Build extensive-form game trees and solve backward induction (SPE).")
    ap.add_argument("--out-dir", default=str(root / "outputs"))
    args = ap.parse_args()
    out = Path(args.out_dir)

    pm = pd.read_csv(out / "payoff_matrix.csv")
    lim4 = pd.read_csv(out / "payoff_matrix_limbic4.csv")

    res2 = solve_2p_backward_induction(pm)
    res4 = solve_4p_backward_induction(lim4)

    draw_2p_game_tree(res2, out / "game_tree.png")
    draw_4p_limbic_tree(res4, out / "game_tree_limbic4.png")

    payload = {
        "description": "Extensive-form game trees (simultaneous with information set & sequential with backward induction SPE) derived from Phase-2 Stag Hunt payoffs.",
        "two_player_hippocampi": res2,
        "four_player_limbic": res4,
        "files": ["game_tree.png", "game_tree_limbic4.png", "game_tree_output.json"],
    }
    (out / "game_tree_output.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    print("Saved:", out / "game_tree.png")
    print("Saved:", out / "game_tree_limbic4.png")
    print("Saved:", out / "game_tree_output.json")
    for grp in ("control", "impaired"):
        s2 = res2[grp]["sequential_backward_induction"]
        s4 = res4[grp]
        print(f"  [{grp}] 2P SPE={s2['SPE_outcome_path']} payoffs={s2['SPE_payoffs']} | 4P SPE={s4['SPE_outcome_path']} payoffs={s4['SPE_payoffs']}")


if __name__ == "__main__":
    main()
