#!/usr/bin/env python3
"""اجرای یکپارچه کل پایپ‌لاین پروژه (فاز ۱، فاز ۲ و درخت بازی).

استفاده:
  python run_all.py                  # اگر پوشه data/ موجود باشد فاز ۱ را هم اجرا می‌کند؛ در غیر این صورت فاز ۲ و درخت بازی را روی outputs/ اجرا می‌کند
  python run_all.py --skip-phase1    # اجرای مستقیم فاز ۲ و درخت بازی روی خروجی‌های ذخیره‌شده
  python run_all.py --permutations 0 # اجرای سریع بدون آزمون جایگشت ۱۵۰ باره
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description="Run full GTP pipeline (Phase 1, Phase 2, Game Tree).")
    ap.add_argument("--data-dir", default=str(root / "data"), help="Path to OASIS data folder")
    ap.add_argument("--out-dir", default=str(root / "outputs"), help="Path to outputs folder")
    ap.add_argument("--skip-phase1", action="store_true", help="Skip Phase 1 and run Phase 2 + Game Tree directly")
    ap.add_argument("--permutations", type=int, default=150, help="Number of permutations for Phase 2")
    args = ap.parse_args()

    data_dir = Path(args.data_dir)
    if not args.skip_phase1 and (data_dir / "oasis_cross-sectional.csv").exists():
        print("[1/3] Running Phase 1 (graph construction & atrophy)...")
        subprocess.run(
            [sys.executable, str(root / "code" / "phase1.py"), "--data-dir", str(data_dir), "--out-dir", args.out_dir],
            check=True,
        )
    else:
        print("[1/3] Skipping Phase 1 (raw OASIS folder not provided or --skip-phase1 set); using saved outputs/.")

    print("[2/3] Running Phase 2 (network Stag Hunt, exact potential & permutation test)...")
    subprocess.run(
        [sys.executable, str(root / "code" / "phase2.py"), "--out-dir", args.out_dir, "--permutations", str(args.permutations)],
        check=True,
    )

    print("[3/3] Generating extensive-form game trees (2P + 4P limbic + SPE)...")
    subprocess.run(
        [sys.executable, str(root / "code" / "game_tree.py"), "--out-dir", args.out_dir],
        check=True,
    )
    print(f"\n[DONE] All outputs generated in: {args.out_dir}")


if __name__ == "__main__":
    main()
