"""PDF 페이지를 PNG로 렌더한다.

Usage:
    python tools/scripts/render_pdf.py <pdf_path> <out_dir> [--dpi 200]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import fitz


def render(pdf_path: Path, out_dir: Path, dpi: int) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(pdf_path)
    zoom = dpi / 72.0
    matrix = fitz.Matrix(zoom, zoom)
    written: list[Path] = []
    for i, page in enumerate(doc, start=1):
        pix = page.get_pixmap(matrix=matrix, alpha=False)
        out = out_dir / f"page_{i:03d}.png"
        pix.save(out)
        written.append(out)
    doc.close()
    return written


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf", type=Path)
    parser.add_argument("out_dir", type=Path)
    parser.add_argument("--dpi", type=int, default=200)
    args = parser.parse_args()

    if not args.pdf.exists():
        print(f"PDF not found: {args.pdf}", file=sys.stderr)
        return 1

    written = render(args.pdf, args.out_dir, args.dpi)
    print(f"Rendered {len(written)} pages @ {args.dpi} DPI -> {args.out_dir}")
    for p in written:
        print(f"  {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
