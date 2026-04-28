#!/usr/bin/env bash
# Template build script for USPTO patent figures.
# Adapt the per-figure sections to match your actual figure list.
#
# Run from project root: ./figures/build.sh
#
# Assumes:
#   - figures/<source files>: .d2, .mmd, .py
#   - figures/numerals.json: canonical reference numeral table
#   - figures/compliance_check.py, inkscape_cleanup.py, pdf_assemble.py: copied from
#     the patent-drawings skill scripts/
#   - figures/numeral_audit.py: generated from template in references/pipeline.md
#   - Inkscape installed at /Applications/Inkscape.app
#   - d2, npx (with mermaid-cli), rsvg-convert installed
#   - python3 + pypdf

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
mkdir -p figures/out

INKSCAPE=/Applications/Inkscape.app/Contents/MacOS/inkscape
export PYTHONPATH="$ROOT"

# Adjust N to your actual figure count
NUM_FIGURES=6

echo "[1/${NUM_FIGURES}] FIG. 1 (D2 system block diagram, ELK layout)"
d2 --layout=elk figures/fig1.d2 figures/out/fig1_raw.svg
python3 -m figures.inkscape_cleanup figures/out/fig1_raw.svg figures/out/fig1.svg "FIG. 1" "1/${NUM_FIGURES}"
python3 -m figures.compliance_check figures/out/fig1.svg
"$INKSCAPE" --export-type=pdf --export-filename=figures/out/fig1.pdf figures/out/fig1.svg
rsvg-convert -d 300 figures/out/fig1.svg -o figures/out/fig1.png

echo "[2/${NUM_FIGURES}] FIG. 2 (Python isometric exploded view — mechanical)"
python3 figures/gen_fig2.py
python3 -m figures.compliance_check figures/out/fig2.svg
"$INKSCAPE" --export-type=pdf --export-filename=figures/out/fig2.pdf figures/out/fig2.svg
rsvg-convert -d 300 figures/out/fig2.svg -o figures/out/fig2.png

echo "[3/${NUM_FIGURES}] FIG. 3 (D2 flowchart)"
d2 figures/fig3.d2 figures/out/fig3_raw.svg
python3 -m figures.inkscape_cleanup figures/out/fig3_raw.svg figures/out/fig3.svg "FIG. 3" "3/${NUM_FIGURES}"
python3 -m figures.compliance_check figures/out/fig3.svg
"$INKSCAPE" --export-type=pdf --export-filename=figures/out/fig3.pdf figures/out/fig3.svg
rsvg-convert -d 300 figures/out/fig3.svg -o figures/out/fig3.png

echo "[4/${NUM_FIGURES}] FIG. 4 (D2 electrical block diagram, ELK layout, direction:right)"
d2 --layout=elk figures/fig4.d2 figures/out/fig4_raw.svg
python3 -m figures.inkscape_cleanup figures/out/fig4_raw.svg figures/out/fig4.svg "FIG. 4" "4/${NUM_FIGURES}"
python3 -m figures.compliance_check figures/out/fig4.svg
"$INKSCAPE" --export-type=pdf --export-filename=figures/out/fig4.pdf figures/out/fig4.svg
rsvg-convert -d 300 figures/out/fig4.svg -o figures/out/fig4.png

echo "[5/${NUM_FIGURES}] FIG. 5 (Mermaid sequence diagram)"
npx -y @mermaid-js/mermaid-cli -i figures/fig5.mmd -o figures/out/fig5_raw.svg \
    -c figures/fig5_mermaid_config.json --backgroundColor white
python3 -m figures.inkscape_cleanup figures/out/fig5_raw.svg figures/out/fig5.svg "FIG. 5" "5/${NUM_FIGURES}"
python3 -m figures.compliance_check figures/out/fig5.svg
"$INKSCAPE" --export-type=pdf --export-filename=figures/out/fig5.pdf figures/out/fig5.svg
rsvg-convert -d 300 figures/out/fig5.svg -o figures/out/fig5.png

echo "[6/${NUM_FIGURES}] FIG. 6 (D2 layered data-flow, ELK layout, direction:down)"
d2 --layout=elk figures/fig6.d2 figures/out/fig6_raw.svg
python3 -m figures.inkscape_cleanup figures/out/fig6_raw.svg figures/out/fig6.svg "FIG. 6" "6/${NUM_FIGURES}"
python3 -m figures.compliance_check figures/out/fig6.svg
"$INKSCAPE" --export-type=pdf --export-filename=figures/out/fig6.pdf figures/out/fig6.svg
rsvg-convert -d 300 figures/out/fig6.svg -o figures/out/fig6.png

echo "Running numeral audit..."
python3 figures/numeral_audit.py

echo "Assembling combined PDF..."
python3 figures/pdf_assemble.py figures/out/patent_drawings.pdf \
  figures/out/fig1.pdf figures/out/fig2.pdf figures/out/fig3.pdf \
  figures/out/fig4.pdf figures/out/fig5.pdf figures/out/fig6.pdf

echo "Done. Output: figures/out/patent_drawings.pdf"
