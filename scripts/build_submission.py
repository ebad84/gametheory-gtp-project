#!/usr/bin/env python3
"""Build and validate the final course submission ZIP.

Output (next to this repo unless --output is given):
    GTP_Ebadollah_40323115132.zip
        GTP_Ebadollah_40323115132/
        ├── code/      common.py, phase1.py, phase2.py
        ├── outputs/   graph.png, graph_neighbors.txt, payoff_matrix.csv,
        │              game_output.json, ... (main model outputs)
        └── video.mp4  (recorded by the student; required)

Usage:
    python scripts/build_submission.py
    python scripts/build_submission.py --allow-missing-video --output preview.zip
    python scripts/build_submission.py --check-only
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import py_compile
import sys
import zipfile
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

STUDENT = "محمدرضا عباداله"
STUDENT_ID = "40323115132"
ZIP_STEM = f"GTP_Ebadollah_{STUDENT_ID}"

CODE_FILES = ["common.py", "phase1.py", "phase2.py", "game_tree.py"]

OUTPUT_FILES = [
    # --- required by the project statement ---
    "graph.png",
    "graph_neighbors.txt",
    "payoff_matrix.csv",
    "game_output.json",
    # --- Phase 1 supporting outputs ---
    "graph_impaired.png",
    "graph_neighbors_impaired.txt",
    "graph_edges.csv",
    "graph_stats.json",
    "node_atrophy.csv",
    # --- Phase 2 (Stag Hunt) supporting outputs ---
    "payoff_matrix_limbic4.csv",
    "equilibria_summary.csv",
    "node_coalition.csv",
    "coalition_sweep.csv",
    "stag_hunt_summary.png",
    "game_tree.png",
    "game_tree_limbic4.png",
    "game_tree_output.json",
]

REQUIRED_OUTPUTS = {"graph.png", "graph_neighbors.txt", "payoff_matrix.csv", "game_output.json"}


def fail(msg: str) -> None:
    print(f"[FAIL] {msg}")
    raise SystemExit(1)


def ok(msg: str) -> None:
    print(f"[ OK ] {msg}")


def check_project(root: Path) -> None:
    print(f"Project: {root}")
    print(f"Student: {STUDENT} - {STUDENT_ID}")
    print("-" * 62)

    for name in CODE_FILES:
        path = root / "code" / name
        if not path.is_file() or path.stat().st_size == 0:
            fail(f"missing/empty code file: code/{name}")
        try:
            py_compile.compile(str(path), doraise=True)
        except py_compile.PyCompileError as exc:
            fail(f"syntax error in code/{name}: {exc}")
        ok(f"code/{name} ({path.stat().st_size:,} bytes, syntax ok)")

    missing = [n for n in OUTPUT_FILES if not (root / "outputs" / n).is_file() or (root / "outputs" / n).stat().st_size == 0]
    if missing:
        fail("missing/empty output files: " + ", ".join(missing))
    for name in OUTPUT_FILES:
        path = root / "outputs" / name
        tag = "required" if name in REQUIRED_OUTPUTS else "supporting"
        ok(f"outputs/{name} [{tag}] ({path.stat().st_size:,} bytes)")

    # graph_neighbors.txt sanity
    nb_lines = (root / "outputs" / "graph_neighbors.txt").read_text(encoding="utf-8").splitlines()
    if len(nb_lines) != 168:
        fail(f"graph_neighbors.txt should have 168 node lines, found {len(nb_lines)}")
    if not all(":" in line for line in nb_lines):
        fail("malformed line in graph_neighbors.txt (expected 'Node: neighbors')")
    ok(f"graph_neighbors.txt: {len(nb_lines)} nodes, format valid")

    # payoff_matrix.csv sanity
    with open(root / "outputs" / "payoff_matrix.csv", newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    expected_cols = {"group", "player1", "player2", "s1", "s2", "u1", "u2", "is_pure_NE"}
    if not rows or not expected_cols.issubset(rows[0].keys()):
        fail("payoff_matrix.csv columns are not as expected")
    if len(rows) != 8:
        fail(f"payoff_matrix.csv should have 8 rows (2 groups x 4 profiles), found {len(rows)}")
    ok("payoff_matrix.csv: 8 rows, columns valid")

    # game_output.json sanity
    try:
        game = json.loads((root / "outputs" / "game_output.json").read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        fail(f"game_output.json is not valid JSON: {exc}")
    for key in ("game_definition", "verification", "focal_pair_hippocampi", "focal_limbic4", "network", "permutation_test", "caveats"):
        if key not in game:
            fail(f"game_output.json missing key: {key}")
    if game["game_definition"]["players"]["n_players"] != 168:
        fail("game_output.json: expected 168 players")
    ok("game_output.json: valid JSON with all expected sections (168 players)")

    # game_tree_output.json sanity
    try:
        gt = json.loads((root / "outputs" / "game_tree_output.json").read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        fail(f"game_tree_output.json is not valid JSON: {exc}")
    if "two_player_hippocampi" not in gt or "four_player_limbic" not in gt:
        fail("game_tree_output.json missing required sections")
    ok("game_tree_output.json: valid JSON (2P + 4P extensive-form trees & SPE)")

    # video
    video = root / "video.mp4"
    if video.is_file() and video.stat().st_size > 0:
        ok(f"video.mp4 ({video.stat().st_size:,} bytes)")
    else:
        print("[WARN] video.mp4 is missing at project root (required for the real submission).")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_zip(root: Path, output: Path, allow_missing_video: bool) -> None:
    video = root / "video.mp4"
    if not video.is_file() and not allow_missing_video:
        fail("video.mp4 not found at project root. Record the video first, or pass --allow-missing-video to build a preview.")

    files: list[tuple[Path, str]] = []
    for name in CODE_FILES:
        files.append((root / "code" / name, f"code/{name}"))
    for name in OUTPUT_FILES:
        files.append((root / "outputs" / name, f"outputs/{name}"))
    if video.is_file():
        files.append((video, "video.mp4"))
    else:
        print("[WARN] building preview WITHOUT video.mp4")

    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        output.unlink()

    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for src, arc in files:
            zf.write(src, arcname=f"{ZIP_STEM}/{arc}")

    print("-" * 62)
    print(f"Built: {output} ({output.stat().st_size:,} bytes, {len(files)} files)")
    with zipfile.ZipFile(output) as zf:
        for info in zf.infolist():
            print(f"  {info.filename}  ({info.file_size:,} bytes)")
    print(f"SHA256: {sha256(output)}")
    print("Review the archive structure before uploading.")


def main() -> None:
    default_root = Path(__file__).resolve().parents[1]
    ap = argparse.ArgumentParser(description="Validate and build the final GTP submission ZIP.")
    ap.add_argument("--root", default=str(default_root), help="project root (default: repo root)")
    ap.add_argument("--output", default=None, help=f"output zip path (default: <root>/{ZIP_STEM}.zip)")
    ap.add_argument("--allow-missing-video", action="store_true", help="build a preview zip without video.mp4")
    ap.add_argument("--check-only", action="store_true", help="only validate project files; do not create a zip")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    check_project(root)
    if args.check_only:
        print("-" * 62)
        print("Check-only mode: no archive was written.")
        return
    out = Path(args.output).resolve() if args.output else root / f"{ZIP_STEM}.zip"
    build_zip(root, out, args.allow_missing_video)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        print(f"[ERROR] {exc}", file=sys.stderr)
        raise
