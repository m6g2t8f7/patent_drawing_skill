#!/usr/bin/env python3
"""Combine N single-page PDFs into a single multi-page PDF using pypdf.

Usage: python3 figures/pdf_assemble.py <out.pdf> <in1.pdf> [<in2.pdf> ...]
"""
from __future__ import annotations

import sys
from pathlib import Path

from pypdf import PdfWriter


def assemble(out_path: Path, in_paths: list[Path]) -> int:
    writer = PdfWriter()
    for p in in_paths:
        if not p.exists():
            print(f"input not found: {p}", file=sys.stderr)
            return 1
        writer.append(str(p))
    with open(out_path, "wb") as f:
        writer.write(f)
    print(f"Wrote {out_path} ({len(in_paths)} pages)")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("usage: pdf_assemble.py <out.pdf> <in1.pdf> [<in2.pdf> ...]", file=sys.stderr)
        sys.exit(2)
    out = Path(sys.argv[1])
    ins = [Path(p) for p in sys.argv[2:]]
    sys.exit(assemble(out, ins))
