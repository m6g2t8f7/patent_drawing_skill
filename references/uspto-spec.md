# USPTO 37 CFR 1.84 — Drawing Specification

The full text of 37 CFR 1.84 is at https://www.law.cornell.edu/cfr/text/37/1.84. This file extracts the practical specs that drive figure generation choices.

## Color and shading (1.84(a), 1.84(b))

- **Black and white only.** No color, no grayscale.
- Color drawings allowed only by petition under 1.84(a)(2), with $200 fee per application — almost never worth it.
- **Shading**: surface shading allowed sparingly to indicate spherical/cylindrical surfaces. Cross-hatching allowed only on cut faces in section views. Solid black areas allowed for bar graphs only.
- **Photographs**: not permitted in utility/design except by petition.

**Practical rule:** generate everything as pure black-on-white line art. The `compliance_check.py` script enforces this — only `#000`, `black`, `#fff`, `white`, and `none` are allowed for fill/stroke values.

## Drawing format (1.84(d), 1.84(f))

- **Sheet size:** A4 (21.0 × 29.7 cm) or US letter (21.6 × 27.9 cm). Same size used throughout.
- **Margins:** ≥ 2.5 cm top, ≥ 1.5 cm right, ≥ 1.0 cm bottom, ≥ 2.5 cm left. (Some attorneys use 1.5"/3.8 cm left as a safer margin.)
- **Sheet numbering:** consecutive Arabic numerals "1/N", "2/N" centered top of each sheet, between margins, larger than the reference numerals.
- **Figure numbering:** "FIG. 1" (with the period), in capital letters, centered above or below each figure.

## Lines (1.84(l))

- Lines must be "well-defined", "uniformly thick and well-defined".
- "The weight of all lines and letters must be heavy enough to permit adequate reproduction."

**Practical stroke widths** (in mm):

| Use | Width |
|---|---|
| Major outlines (visible edges of objects) | 0.5 mm |
| Hidden lines (dashed; features behind solid material) | 0.25 mm |
| Leader lines (numeral → part) | 0.2 mm |
| Dimension lines, flow arrows | 0.2 mm |
| Centerlines (axis of symmetry) | 0.18 mm |
| Cross-hatching (on cut surfaces) | 0.25 mm |

The `compliance_check.py` allowed set: `{0.5, 0.25, 0.2, 0.18, 0.3}` — the 0.3 is a tolerance for legacy hatch pattern blocks; new output should snap to one of the four primary widths.

## Hatching (1.84(m))

- Hatching used only on **cut surfaces in section views**.
- 45° angle (regular oblique line spacing).
- Lines "spaced sufficiently apart to enable the lines to be distinguished without difficulty."
- **Different objects in the same section view should use different hatching directions** (e.g. some at 45°, others at 135°). Patent drafters use this to distinguish materials.

**Practical:** 1.0 mm perpendicular line spacing at 45°, 0.25 mm line weight. See `cross-hatching.md` for the implementation that works portably across PDF renderers.

## Lettering (1.84(p))

- "All numbers, letters, and reference characters must be at least 0.32 cm (1/8 inch) in height."
- "Sans serif" preferred. Arial/Helvetica are universally accepted.
- Numbers and letters must not appear within hatched/shaded surfaces — leave them outside the figure with leader lines.

**Practical:** 4.2 mm (≈ 12 pt) for reference numerals; 3.2 mm (≈ 1/8") absolute minimum for any text. The `compliance_check.py` enforces this minimum; the cleanup script bumps anything below to 4.2 mm.

## Reference numerals (1.84(p)(5), 1.84(p)(4))

- "The same part of an invention appearing in more than one view of the drawings must always be designated by the same reference character."
- "Reference characters not mentioned in the description shall not appear in the drawings, and **vice versa**."
- 3-digit numerals are universally used in modern practice.

**Practical implications:**
- Maintain a single canonical numeral table (JSON or similar). Generators read from it; never inline literals.
- After all figures are generated, run a cross-figure audit script (template in `pipeline.md`) that:
  - Verifies every numeral appearing in any figure is in the table
  - Verifies the table's `figures` list matches reality
- If the spec mentions a numeral, verify it appears in at least one figure
- If a figure shows a numeral, verify it's discussed in the spec

## Leader lines (1.84(q))

- "Leader lines are required for each reference character except for those which indicate the surface or cross section on which they are placed."
- Leader lines must be "as short as possible".
- "May be straight or curved", but should be "as few breaks as possible" — i.e., minimize zigzags.
- Arrowheads at the part end (small filled triangle).

**Practical:** keep leaders to one straight line or one kinked line (max one bend). Stagger kink x-positions across multiple leaders so they don't all align (looks "auto-generated").

## File format (modern e-filing)

- USPTO accepts PDF for e-filing.
- Resolution: vector PDF preferred. If raster, 300 DPI minimum.
- File size: under 25 MB per file.
- One PDF can contain multiple sheets (the multi-page assembly approach in `pipeline.md`).

## Other practical conventions (not all in 1.84 verbatim)

- **No watermarks, no diagonal text, no decorative elements.**
- **No unnecessary text inside figures.** Anything that should be explained goes in the spec; figures only get reference numerals + minimal labels (e.g., "FIG. 3", flow numbers like "F1", short callouts like "±1.5 mm").
- **Centerlines** (dash-dot-dash pattern) for axes of symmetry, especially in mechanical figures.
- **Section indicator lines** (cutting plane lines) when showing where a section view was taken.

## Common rejection reasons (informal — from drafter forums)

The most common reasons figures get bounced:
1. **Color slipped in** (often invisible to the eye but present in SVG/PDF metadata)
2. **Text too small** to reproduce reliably
3. **Lines too thin** — they wash out in copies
4. **Numeral on the wrong part** in one figure (mismatch between figures)
5. **Missing figure label** ("FIG. 3" not present)
6. **Sheet number wrong format** (spaces, "Page 1 of 6" instead of "1/6")
7. **Margin violation** (something extends into the 2.5 cm zone)

The `compliance_check.py` catches #1, #3 (partially), and #5/#6 (if cleanup_svg is used to add labels). #2 is enforced by the font-size minimum. #4 is caught by the cross-figure numeral audit. #7 needs visual review.

## Provisional vs. non-provisional differences

Provisionals are evaluated for adequate disclosure, not strict figure compliance. Many filers:
- Use rougher figures in the provisional (sketches, hand-drawn, etc.)
- Redraw to non-provisional standard within the 12-month conversion window

But many DIY filers also draft to non-provisional standard up front to avoid rework. This skill assumes you want non-provisional-grade figures regardless of which application type you're filing.
