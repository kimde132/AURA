"""STEP 파일들의 bounding box 추출 + 조합 외형 계산.

Usage:
    python tools/scripts/extract_step_dims.py <step_dir>
    python tools/scripts/extract_step_dims.py onpremise/embedded/docs/Plotter/모델

각 STEP 파일을 trimesh+cascadio로 읽어 bbox 산출.
파일별 W/D/H + 모든 파일 union의 외곽 bbox 출력.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cascadio
import numpy as np
import trimesh


def load_step(path: Path) -> trimesh.Trimesh | trimesh.Scene:
    # cascadio는 STEP -> GLB 변환만 제공. tempfile로 GLB 저장 후 trimesh.load.
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".glb", delete=False) as tmp:
        glb_path = Path(tmp.name)
    try:
        cascadio.step_to_glb(str(path), str(glb_path))
        mesh = trimesh.load(glb_path, force='scene')
        return mesh
    finally:
        try:
            glb_path.unlink()
        except OSError:
            pass


def bbox(mesh) -> tuple[np.ndarray, np.ndarray]:
    if isinstance(mesh, trimesh.Scene):
        if not mesh.geometry:
            return np.zeros(3), np.zeros(3)
        b = mesh.bounds
        return b[0], b[1]
    b = mesh.bounds
    return b[0], b[1]


PARENT_DIR = "edge/docs/Plotter"  # Phase 2 재편 후 위치. Korean child(모델/)는 os.listdir로 resolve.


def find_step_dir() -> Path:
    """Korean child dir resolution — listdir + utf-8 match."""
    import os
    for name in os.listdir(PARENT_DIR):
        if name.endswith("모델"):
            return Path(PARENT_DIR) / name
    raise FileNotFoundError(f"no '모델' subdir under {PARENT_DIR}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("step_dir", type=Path, nargs="?", default=None)
    args = parser.parse_args()

    step_dir = args.step_dir or find_step_dir()
    if not step_dir.exists():
        print(f"directory not found: {step_dir}", file=sys.stderr)
        return 1

    step_files = sorted(step_dir.glob("*.step")) + sorted(step_dir.glob("*.stp"))
    if not step_files:
        print(f"no .step/.stp files in {args.step_dir}", file=sys.stderr)
        return 1

    overall_min = np.array([np.inf, np.inf, np.inf])
    overall_max = np.array([-np.inf, -np.inf, -np.inf])

    # cascadio가 GLB로 변환 시 m 단위로 내보냄. 출력은 mm로 변환.
    M_TO_MM = 1000.0

    print(f"{'file':<40} {'W(mm)':>10} {'D(mm)':>10} {'H(mm)':>10}")
    print("-" * 72)
    for p in step_files:
        try:
            mesh = load_step(p)
            mn, mx = bbox(mesh)
            size_mm = (mx - mn) * M_TO_MM
            print(f"{p.name:<40} {size_mm[0]:>10.1f} {size_mm[1]:>10.1f} {size_mm[2]:>10.1f}")
            overall_min = np.minimum(overall_min, mn)
            overall_max = np.maximum(overall_max, mx)
        except Exception as e:
            print(f"{p.name:<40} ERROR: {e}", file=sys.stderr)

    print("-" * 72)
    if np.all(np.isfinite(overall_min)) and np.all(np.isfinite(overall_max)):
        union_size_mm = (overall_max - overall_min) * M_TO_MM
        print(f"{'UNION (all parts overlapped at origin)':<40} {union_size_mm[0]:>10.1f} {union_size_mm[1]:>10.1f} {union_size_mm[2]:>10.1f}")
        print()
        print("NOTE: STEP 파일이 부품 단위라 각자 local origin 기준. assembly 위치 정보가 없어")
        print("      UNION은 부품들을 같은 origin에 겹친 bbox일 뿐 — 플로터 전체 외형 아님.")
        print("      플로터 외형(W=430 / H=620)은 sections.yaml shelf 기준 별도 확인.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
