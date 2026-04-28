# End-to-End Build Pipeline

The full workflow from text/code source to a single submission-ready PDF.

## Pipeline overview

```
Per figure:
  1. Source file (.d2, .mmd, or .py)
  2. Tool render → raw SVG
  3. Cleanup (D2/Mermaid only; Python iso is already compliant) → clean SVG
  4. Compliance check → gate (must pass before PDF)
  5. Inkscape PDF export → vector PDF
  6. rsvg-convert PNG export → 300 DPI preview

Cross-figure:
  7. Numeral audit → gate (must pass before assembly)
  8. pypdf assembly → multi-page patent_drawings.pdf
```

The `assets/build_template.sh` is a working build script template — adapt the figure-specific commands to your project.

## Per-figure commands

### D2 (FIG. 1, 3, 4, 6 typically)

```bash
d2 --layout=elk figures/fig1.d2 figures/out/fig1_raw.svg
python3 scripts/inkscape_cleanup.py \
    figures/out/fig1_raw.svg figures/out/fig1.svg "FIG. 1" "1/N"
python3 scripts/compliance_check.py figures/out/fig1.svg
inkscape --export-type=pdf --export-filename=figures/out/fig1.pdf figures/out/fig1.svg
rsvg-convert -d 300 figures/out/fig1.svg -o figures/out/fig1.png
```

Note: `--layout=elk` is recommended for nested cluster diagrams. Plain `d2 figures/fig1.d2 ...` (no `--layout` flag) uses the default `dagre` engine — fine for simple flowcharts but sprawls for nested layouts.

### Mermaid (sequence diagrams; FIG. 5 typically)

```bash
npx -y @mermaid-js/mermaid-cli \
    -i figures/fig5.mmd -o figures/out/fig5_raw.svg \
    -c assets/mermaid_monochrome_config.json \
    --backgroundColor white
python3 scripts/inkscape_cleanup.py \
    figures/out/fig5_raw.svg figures/out/fig5.svg "FIG. 5" "5/N"
python3 scripts/compliance_check.py figures/out/fig5.svg
inkscape --export-type=pdf --export-filename=figures/out/fig5.pdf figures/out/fig5.svg
rsvg-convert -d 300 figures/out/fig5.svg -o figures/out/fig5.png
```

The bundled `assets/mermaid_monochrome_config.json` produces pure B&W output (overrides Mermaid's default colored theme).

### Python iso (mechanical figures; FIG. 2 typically)

```bash
PYTHONPATH=. python3 figures/gen_fig2.py    # writes figures/out/fig2.svg directly
python3 scripts/compliance_check.py figures/out/fig2.svg
inkscape --export-type=pdf --export-filename=figures/out/fig2.pdf figures/out/fig2.svg
rsvg-convert -d 300 figures/out/fig2.svg -o figures/out/fig2.png
```

No cleanup needed — Python-generated SVG is compliant by construction (we control every attribute).

## Cross-figure numeral audit

After all per-figure outputs exist, verify reference numeral consistency. Template script:

```python
#!/usr/bin/env python3
"""Cross-figure numeral audit. Validates:
  1. Every 3-digit numeral appearing in any figure is in numerals.json
  2. Every numerals.json entry's `figures` list matches reality
"""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

# Load canonical table
TABLE_PATH = Path("figures/numerals.json")
table = json.loads(TABLE_PATH.read_text())  # {"102": {"name": "...", "figures": [...]}}

# Extract numerals from each rendered SVG
SVG_NUMERAL_RE = re.compile(r"<(?:text|tspan)[^>]*>([^<]*?)</(?:text|tspan)>")
NUMERAL_PATTERN = re.compile(r"\b(\d{3})\b")

OUT_DIR = Path("figures/out")
figures_to_check = [
    ("FIG. 1", OUT_DIR / "fig1.svg"),
    ("FIG. 2", OUT_DIR / "fig2.svg"),
    ("FIG. 3", OUT_DIR / "fig3.svg"),
    ("FIG. 4", OUT_DIR / "fig4.svg"),
    ("FIG. 5", OUT_DIR / "fig5.svg"),
    ("FIG. 6", OUT_DIR / "fig6.svg"),
]

actual = {}  # numeral_int -> set of figure labels
for label, path in figures_to_check:
    if not path.exists():
        continue
    text = path.read_text()
    for m in SVG_NUMERAL_RE.finditer(text):
        for n_match in NUMERAL_PATTERN.finditer(m.group(1)):
            n = int(n_match.group(1))
            actual.setdefault(n, set()).add(label)

errors = []

# Check 1: every actual numeral is in the table
for n, where in sorted(actual.items()):
    if str(n) not in table:
        errors.append(f"numeral {n} appears in {sorted(where)} but is not in numerals.json")

# Check 2: table's `figures` matches reality
for n_str, record in sorted(table.items()):
    n = int(n_str)
    claimed = set(record["figures"])
    actually = actual.get(n, set())
    missing = actually - claimed
    if missing:
        errors.append(
            f"numeral {n} ({record['name']}) drawn in {sorted(actually)} "
            f"but table only claims {sorted(claimed)}"
        )

if errors:
    print(f"NUMERAL AUDIT FAILED ({len(errors)} issues):", file=sys.stderr)
    for e in errors:
        print(f"  - {e}", file=sys.stderr)
    sys.exit(1)

print(f"NUMERAL AUDIT PASSED — {len(actual)} numerals used across all figures, all consistent.")
```

Save as `figures/numeral_audit.py`. Run as `python3 figures/numeral_audit.py`.

## Multi-page PDF assembly

Combine the 6 single-page PDFs into one submission file:

```bash
python3 scripts/pdf_assemble.py figures/out/patent_drawings.pdf \
    figures/out/fig1.pdf figures/out/fig2.pdf figures/out/fig3.pdf \
    figures/out/fig4.pdf figures/out/fig5.pdf figures/out/fig6.pdf
```

The bundled `pdf_assemble.py` uses `pypdf` (pip-installable: `pip install --user pypdf`). It works without `pdfunite` (poppler), which can be hard to install on macOS without Homebrew permissions.

Result: `figures/out/patent_drawings.pdf` — a single PDF with N pages, ready for USPTO e-filing.

## Acceptance criteria

Before submitting, verify:

1. **All N figures render** as vector PDFs. `ls -la figures/out/fig*.pdf`
2. **build.sh runs in <30s.** Clock with `time ./figures/build.sh`. (If it's much slower, profile — usually one of npx mermaid or Inkscape PDF export is the bottleneck.)
3. **Visual review at print scale.** Open `figures/out/patent_drawings.pdf` in Preview at 100% zoom.
4. **Combined PDF page count matches figure count.** `python3 -c "from pypdf import PdfReader; print(len(PdfReader('figures/out/patent_drawings.pdf').pages))"`
5. **Numeral audit passes.** `python3 figures/numeral_audit.py`
6. **Spot-check stroke widths** in the cleaned SVGs — they should all be in `{0.18, 0.20, 0.25, 0.30, 0.50}` mm. `grep -oE 'stroke-width="[^"]+"' figures/out/figN.svg | sort -u`

## Suggested project file layout

```
project_root/
├── figures/
│   ├── iso.py                   # ← from skill scripts/
│   ├── numerals.json            # canonical numeral table
│   ├── compliance_check.py      # ← from skill scripts/
│   ├── inkscape_cleanup.py      # ← from skill scripts/
│   ├── pdf_assemble.py          # ← from skill scripts/
│   ├── numeral_audit.py         # generated from template above
│   ├── build.sh                 # ← adapted from skill assets/build_template.sh
│   ├── gen_fig2.py              # Python generator for mechanical figure
│   ├── fig1.d2                  # D2 source for system block diagram
│   ├── fig3.d2                  # D2 source for flowchart
│   ├── fig4.d2                  # D2 source for electrical block
│   ├── fig5.mmd                 # Mermaid source for sequence diagram
│   ├── fig6.d2                  # D2 source for layered data flow
│   └── out/
│       ├── figN.svg, figN.pdf, figN.png  (N=1..6)
│       └── patent_drawings.pdf  # multi-page submission file
└── ...
```

## Build script template usage

Copy `assets/build_template.sh` to `figures/build.sh` in your project. Edit the per-figure sections to match your actual figure list and source files. Keep the cleanup → compliance → PDF → PNG sequence intact.

```bash
chmod +x figures/build.sh
./figures/build.sh
```

Expected output: prints `[1/N]` through `[N/N]` and `Done. Output: figures/out/patent_drawings.pdf`. If any compliance check fails, the script aborts (because of `set -euo pipefail`) — fix the source figure and re-run.
