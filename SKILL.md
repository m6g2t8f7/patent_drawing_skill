---
name: patent-drawings
description: Generate USPTO 37 CFR 1.84 compliant patent figures (FIG. 1, FIG. 2, etc.) for provisional or non-provisional applications. Use this skill whenever the user mentions patent figures, patent drawings, USPTO drawings, patent illustration, FIG. N, technical illustration for IP filings, or 37 CFR 1.84 — even when they don't explicitly ask for the skill by name. Covers tool selection per figure type (block diagrams, flowcharts, sequence diagrams, mechanical exploded views, electrical schematics), USPTO compliance specs (line widths, fonts, B&W rules), the 1:1 isometric projection math for mechanical figures, the half-section + cross-hatching technique, the SVG cleanup pipeline that normalizes D2/Mermaid output, reference numeral discipline, and the specific gotchas that cost real time to discover (SVG pattern fills silently dropped by some PDF viewers; D2's `label:` reserved keyword; Mermaid's inline style shorthand; text fill="none" rendering invisible).
---

# Patent Drawings (USPTO 37 CFR 1.84)

This skill packages a proven pipeline for generating USPTO-compliant patent figures in-house on macOS, distilled from a real provisional filing. The figures it produces are vector PDFs that pass USPTO drawing rules on submission.

## When to use

- User is filing a USPTO provisional or non-provisional patent application and needs FIG. 1–N
- User mentions "patent figure", "patent drawing", "USPTO drawing", "37 CFR 1.84", "FIG. N"
- User has reference numerals (102, 116, 134, etc.) that need to appear in figures
- User wants to regenerate figures after spec/claims amendments (deterministic from text/code source)
- User asks "how do I draw a patent figure of X" or similar

## When NOT to use

- The figures need photorealistic rendering — patents disallow color/shading; this skill only produces line art
- The user wants a quick mockup — patent drafting requires precision; mockup tools (Excalidraw, Figma) are wrong here
- The drawings are for marketing/explainer use — they need different aesthetics

## The 4 critical decisions

Before drafting any figure, get answers to these:

### 1. DIY end-to-end, or attorney/draftsperson polishes?

- **DIY**: figures must be USPTO-compliant on submission — strict line widths, fonts, format. Use this skill end-to-end.
- **Draftsperson polishes**: produce clear concept sketches; let the professional ($30–200/figure on Fiverr/Upwork) redraw to USPTO standard. This skill still helps for the diagram-heavy figures you'll do in-house.

Even committed DIY filers commonly outsource the **mechanical exploded view** (the hardest single figure) to Fiverr — recognize this as a valid escape hatch, not a failure.

### 2. Provisional or non-provisional?

Provisionals are far more lenient on figure quality — they just need to disclose the invention adequately. Non-provisionals enforce 37 CFR 1.84 strictly. Many filers draft to non-provisional standard up-front to avoid rework when the non-provisional follows within 12 months.

### 3. Per-figure tool selection (see matrix below)

### 4. Reference numeral allocation

Establish the canonical mapping (numeral → part name → figure(s) it appears in → spec section) BEFORE drawing anything. The same numeral must mean the same part in every figure it appears in. Single source of truth — no inline literals in the generators.

## Tool selection matrix

| Figure type | Recommended source tool | Why | Cleanup needed |
|---|---|---|---|
| System block diagram (top-level architecture) | **D2** with `--layout=elk` — **unless** the diagram has nested containers AND inter-container edges; then use **Python SVG generator** (see gotcha 12) | ELK handles flat graphs well; breaks with mixed nesting + edges | D2: yes — `inkscape_cleanup.py`; Python: none (compliant by construction) |
| Mechanical exploded view (parts, isometric) | **Python script generating SVG** (1:1 iso projection) | Procedural — regenerable, no CAD needed for simple geometric assemblies | None (compliant by construction) |
| Flowchart (with decision diamonds, loops) | **D2** (default dagre is fine for flowcharts) — **unless** any node has 2+ lines or includes reference numerals in parentheses; then use **Python SVG generator** (see gotcha 18) | D2 sizes nodes at its own font metrics; inkscape_cleanup bumps fonts post-layout, overflowing all shapes | D2: yes — `inkscape_cleanup.py`; Python: none |
| Electrical block diagram (functional, not transistor-level) | **D2** with `--layout=elk` and `direction: right` — **unless** precise column widths/positions matter or ≥3 other figures already use Python; then use **Python SVG generator** (see gotcha 12) | D2 can't constrain column widths; font bump overflows child rows in multi-column layouts | D2: yes; Python: none |
| UML sequence diagram (lifelines, messages) | **Mermaid** — **unless** ≥5 participants with long labels; then use **Python SVG generator** (see gotcha 15) | Font bump scales inversely with participant count; overflows participant boxes at scale | D2: yes; Python: none |
| Layered cross-referenced data-flow | **D2** with `--layout=elk` and `direction: down` — **unless** routing corridors or precise box sizing are needed; then use **Python SVG generator** (see gotchas 12, 14) | ELK can't reserve routing corridors; inter-layer arrow labels overflow narrow gaps | D2: yes; Python: none |

**Pipeline consistency rule:** If ≥3 figures in your set already use Python generators, default all remaining figures to Python. Maintaining D2/Mermaid alongside Python for one or two figures adds toolchain complexity for no benefit — the Python pattern is already established.

**Tool installation (macOS):**
- D2: `brew install d2` (verified ELK layout bundled)
- Mermaid: `npx -y @mermaid-js/mermaid-cli` (no install — runs via npx; needs Node.js)
- Inkscape: download .app from inkscape.org (CLI at `/Applications/Inkscape.app/Contents/MacOS/inkscape`)
- rsvg-convert: `brew install librsvg`
- pypdf: `pip install --user pypdf` (PDF assembly — replaces pdfunite if poppler isn't installable)
- Python 3.9+ stdlib only — no other deps needed for the bundled scripts

## USPTO compliance summary

Drop-in spec values (full reference: `references/uspto-spec.md`):

| Requirement | Concrete value |
|---|---|
| Color | None. Black ink only on white. No grayscale. |
| Stroke widths | 0.5 mm major outlines; 0.25 mm hidden (dashed) lines; 0.2 mm leaders / dimensions / flow arrows; 0.18 mm centerlines |
| Cross-hatching | 0.25 mm line weight, 1.0 mm perpendicular spacing, 45° angle. **Only** on cut surfaces. |
| Fonts | Arial / Helvetica sans-serif. Reference numerals ≥ 4.2 mm (≈ 12 pt). Minimum 3.2 mm (≈ 1/8") for any text. |
| File format | Vector PDF preferred; 300 DPI TIFF acceptable |
| Margins | Top ≥ 25 mm, left ≥ 25 mm, right ≥ 15 mm, bottom ≥ 10 mm |
| Sheet numbering | "1/N", "2/N", ... centered near the top within the sight area, below the top margin |
| Figure label | "FIG. 1", "FIG. 2", ... centered below the sheet number and outside the 25 mm top margin |
| Reference numerals | 3-digit, no leading zeros. Same numeral = same part across **all** figures |
| Leader lines | Straight from numeral to part. Small arrowhead at part end. May kink at most once. |

## The proven pipeline

```
Per figure:
  Source (.py / .d2 / .mmd)
     ↓ tool render
  Raw SVG
     ↓ scripts/inkscape_cleanup.py (only for D2/Mermaid output; Python iso is already compliant)
  Cleaned SVG
     ↓ scripts/compliance_check.py (gate — must pass before PDF)
  Compliant SVG
     ↓ inkscape --export-type=pdf
  Vector PDF (one per figure)

All figures:
  scripts/numeral_audit.py (cross-figure consistency check)
     ↓ if pass:
  scripts/pdf_assemble.py (combine into single multi-page PDF)
     ↓
  patent_drawings.pdf (submission-ready)
```

A `build.sh` template that drives this pipeline is in `assets/build_template.sh` — adapt the figure-specific steps to your project.

## 1:1 isometric projection (for mechanical figures)

The `scripts/iso.py` module provides:
- `proj(x, y, z, ox=0, oy=0)` — project 3D point to 2D SVG coordinates
- `ellipse_axes(R)` — semi-axes of XY-plane circle: `(R·√1.5, R·√0.5)` ≈ `(1.225R, 0.707R)`
- `sphere_silhouette_radius(R)` — `R·√1.5` (matches horizontal extent of equatorial ellipse)
- Constants `COS30`, `SIN30`, `ELL_RX`, `ELL_RY`, `SPH_K`

Convention: `+x` toward viewer-right, `+y` away into back, `+z` up. SVG y is inverted (positive = down).

Detailed math + drawing recipes for cylinders, spheres, cups, exploded boxes, and chassis cutaways: `references/iso-projection.md`.

## Cross-hatching (for cut surfaces in section views)

**Critical:** Use SVG `<clipPath>` + explicit `<line>` elements, NOT `<pattern>` fills.

**Why**: Pattern fills are silently dropped by macOS Quick Look's PDF renderer and by macOS Preview. Compliance check passes (no violation), but the cut face appears as plain white in the PDF. This will get bounced by anyone reviewing the figures on a Mac.

The `scripts/inkscape_cleanup.py` doesn't fix this — it's a generator-side concern. The recipe and example code are in `references/cross-hatching.md`.

## Half-section convention

For a cup/cavity that needs to show internal features (like a chamfered receptacle), draw a half-section:
- Cut the part with a vertical plane through its axis
- Show the BACK half (y > 0)
- Cut face faces the viewer; cross-hatched
- Back-half exterior visible behind the cut face (back arcs of top/bottom rims + back-left silhouette ridge)

Full geometric construction in `references/iso-projection.md` (search "half-section").

## SVG cleanup pipeline

D2 and Mermaid produce SVG that is NOT USPTO-compliant out of the box (gray fills, default fonts, `<style>` blocks with rounded corners, etc.). The `scripts/inkscape_cleanup.py` post-processor normalizes:

1. Strips all `<style>` and `class=` attributes (so removed CSS can't haunt us)
2. Forces all strokes to `#000`; strips `stroke="none"` (compliance checker disallows it)
3. Snaps stroke widths to nearest allowed value (0.18 / 0.2 / 0.25 / 0.5 mm)
4. **Forces text fill to `#000`** — this is critical; otherwise text inherits `fill="none"` from D2/Mermaid `<style>` blocks and renders invisible
5. Replaces font-family with Arial; bumps font-size to 4.2 mm minimum
6. Strips `filter` / `opacity` / `mix-blend-mode` (both attribute and inline-style forms)
7. Adds figure label + sheet number text overlays at top of viewBox

**Mermaid-specific:** uses inline `style="..."` shorthand on nearly every shape. The cleanup parses, normalizes, and re-serializes the inline style dict — per-attribute normalizers alone wouldn't catch it.

Run as:
```
python3 scripts/inkscape_cleanup.py raw.svg cleaned.svg "FIG. 1" "1/6"
```

## USPTO compliance validator

`scripts/compliance_check.py` validates SVG against 37 CFR 1.84 rules. Run as:
```
python3 scripts/compliance_check.py path/to/figN.svg
```
Exits 0 if compliant, 1 with violations printed to stderr. Catches:
- Non-allowed colors (anything but #000/#fff)
- Stroke widths outside the allowed set
- Non-Arial font families
- Font sizes below 3.2 mm minimum
- `filter` / `opacity` attributes

**Limitation:** the checker treats `fill="none"` on text as "valid" (it IS in the allowed-fills set — for shapes). It can't detect invisible text. The cleanup script forces text fill to `#000` to compensate.

## Reference numeral discipline

Maintain a single canonical JSON file:
```json
{
  "102": {"name": "Mobile Robot", "figures": ["FIG. 1", "FIG. 5"], "spec_section": "I"},
  ...
}
```

Generators read from this; never use inline numeral literals. After all figures are generated, run a cross-figure audit (template in `references/pipeline.md`) that checks:
1. Every 3-digit numeral appearing in any figure is in the table
2. Every table entry's `figures` list matches reality (no claim that 102 appears in FIG. 7 if it doesn't)

This catches drift early — much cheaper than a USPTO examiner objection.

## The gotchas (highest-yield section)

These are mistakes that cost real time to discover. Read `references/d2-gotchas.md` and `references/cross-hatching.md` for full details.

**Note on tool progression:** The tool matrix recommends D2/Mermaid as starting points with Python as escape hatches. In practice, a smart-building robotics provisional filing encountered the escape-hatch conditions for all 6 figures (gotchas 12, 15, 18 plus the pipeline consistency rule) and ended up using Python SVG generators exclusively. If your figure set is at all complex — multi-line labels, nested containers with inter-layer edges, ≥5 sequence participants — expect to land on Python. The matrix escape-hatch conditions are not edge cases; they are common.

### D2 specifically

1. **`label:` is a reserved keyword.** Using `label: Visual Label 118` as a child name inside a container hijacks the container's display label. Rename to `vlabel` or anything else.
2. **Bare node names in edges create phantom nodes.** `robot -> bms` doesn't reference the nested `building.robot` — it creates a new top-level `robot` node. Always use fully qualified paths: `building.robot -> building.bms`.
3. **Default `dagre` layout sprawls for nested graphs.** Add `--layout=elk` for denser, more portrait-friendly rendering of nested clusters.
4. **`direction:` interacts with layout engine.** ELK + `direction: right` is right for FIG. 4 (electrical block, left-to-right signal flow). FIG. 6 (3 horizontal layers) needs ELK + `direction: down` to stack layers vertically. FIG. 1 (system block) was moved to a Python generator — see gotcha 12.
5. **Chained edges duplicate labels.** `A -> B -> C: my label` creates two edges, both labeled "my label". Acceptable for some figures; surprising if you didn't expect it.

### SVG / cleanup specifically

6. **`<pattern>` fills are silently dropped by some PDF renderers.** Use clip-path + explicit lines instead. (See cross-hatching reference.)
7. **`<text>` with `fill="none"` renders invisible.** Compliance checker won't catch this. Cleanup script forces text fill to `#000`.
8. **`stroke="none"` violates the compliance checker** (only #000/black/#000000 are in the allowed set). Cleanup deletes the attribute instead — SVG default for `stroke` is `none`, so visual is unchanged.
9. **Mermaid uses inline `style="..."` shorthand**. Per-attribute normalizers miss this. Cleanup parses the style dict, normalizes, re-serializes.

### Tooling environment

10. **PlantUML needs Java.** If Java isn't available (and brew install fails), substitute Mermaid for sequence diagrams. Same expressiveness, different syntax.
11. **`pdfunite` needs poppler.** If brew install fails, use `pypdf` (Python, pip-installable) for multi-page PDF assembly. The `scripts/pdf_assemble.py` does this.

### D2 + ELK limits (system block diagrams)

12. **D2+ELK cannot handle nested containers WITH inter-container edges.** `direction: down` inside containers does not control disconnected leaf node arrangement — ELK crams children into a horizontal row regardless. `grid-columns: 1` on inner containers is incompatible with inter-container edges (D2 grid layout does not support edges). After ~45 min of iteration these approaches all fail. **Escape hatch: write a Python SVG generator** (see `gen_fig2.py` as the pattern). Direct SVG gives total layout control, is compliant by construction (no cleanup script needed), and is deterministic/regenerable. The rule: if your system block diagram has ≥2 levels of nesting AND arrows between top-level containers, skip D2 entirely.

13. **`stroke="none"` on SVG elements fails the compliance checker in Python generators.** The checker's allowed set is `{#000, black, #000000}` — `none` is not in it. Omit the `stroke` attribute entirely (SVG default is `none`, so visual is unchanged). Affects arrowhead `<polygon>` elements most often.

14. **Arrow labels spanning a narrow column gap cause overlap.** A horizontal arrow label centered in an 8mm inter-column gap extends ±13mm into both adjacent boxes. Fix options: (a) widen the gap until gap ≥ label width; (b) route the arrow through a row gap (between rows, not within a row) and place the label there; (c) for arrows that must cross mid-row, anchor the label at the bottom of the source box's empty space below its last child — not at the arrow's geometric midpoint.

15. **Mermaid sequence diagrams: do not use for ≥5 participants with long labels in a USPTO figure.** The cleanup script bumps all fonts to the 4.2mm target; bump ratio = TARGET / (s × original_font). With many participants s is width-limited and small (e.g. 0.136), making the bumped font ~2× wider than the Mermaid-sized boxes, causing participant label overflow. **Escape hatch: Python SVG generator** (see `gen_fig5.py`). Generate directly at physical mm scale so font-size IS the physical size — no bump needed. Use `text-anchor='start'` anchored at the leftmost lifeline so labels never extend past the left margin.

16. **Centering diagram vertically leaves large blank gap above sequence diagrams.** The cleanup script used to center-align diagrams in the content area: `ty = MARGIN_TOP + (CONTENT_H − used_h) / 2`. For wide/landscape diagrams (sequence diagrams, wide block diagrams), the diagram is height-limited by width, giving used_h ≪ CONTENT_H and a large gap above the content. Fix: top-align with `ty = MARGIN_TOP − vb_y × s`. Diagrams read naturally from top (sheet number → figure label → diagram content).

19. **Iso origin (`OY`) shift is zero-sum: fixing header overlap worsens bottom margin.** In a Python iso generator, increasing `OY` moves the entire drawing down (clearing the header) but also pushes the bottom-most corner closer to the page edge. If the drawing's SVG height = `z_top + |z_bottom| + max_lateral_contribution` exceeds `canvas_H − header_clearance − bottom_margin`, you cannot fix one side without breaking the other by adjusting `OY` alone. **Fix:** trim a z-extent in the geometry (e.g., reduce `CHASSIS_Z0` by 2–3 mm) to shrink the drawing height, then dial `OY` so the top clears the header and the bottom has ≥10 mm. Note: the compliance checker enforces **10 mm** bottom margin, slightly more conservative than the 9.5 mm (3/8") literal in 37 CFR 1.84(g).

20. **Bold sub-box titles overflow narrower than regular text.** Bold Arial is ~0.65× char-width per font-size (vs ~0.55× regular). In a 41 mm inner box at `FS_TITLE=3.8 mm` bold, only ~16 chars fit safely; at `FS_TITLE=3.5 mm` bold, ~18 chars. Long titles like `'Processing Core 426 (140)'` (26 chars) or `'Communication I/F 436'` (21 chars) will overflow regardless of how the box is sized. **Fix:** drop `FS_TITLE` to `3.5` mm (still above the 3.2 mm USPTO minimum) and shorten titles to ≤18 chars — drop cross-refs in parentheses (e.g., `(140)`) and abbreviate (`Comm.`, `Acq.`, `I/F`).

21. **Multi-arrow corridor label clearance.** In layered data-flow figures with multiple parallel vertical arrows, a label drawn at `x + offset` with `anchor='start'` extends rightward into the next arrow's line if the x-gap between arrows is less than `offset + label_width`. At 3.2 mm font, a two-character label like `F11` is ~6 mm wide — adjacent arrows therefore need ≥8 mm separation to avoid the label overlapping the next line. Separately: horizontal flow labels (e.g., F14, F15) anchored at a nested box's right edge (e.g., `AUD_X2 + 1.5`) straddle the outer enclosing box border (e.g., `BMS_X2`) when `AUD_X2 ≈ BMS_X2`; the label renders half inside, half outside, making it unreadable. **Fix:** anchor all such labels at `outer_box_X2 + N` (N ≥ 3 mm) so the full label sits in the open gap to the right of the outer box. Compliance checkers and the numeral audit do not catch either of these — only human visual review (Section D6 cold-reader test) reveals them.

18. **D2 flowchart + inkscape_cleanup font bump causes label overflow in every shape.** D2 sizes nodes (boxes, diamonds, ovals) at its own internal font metrics (~12pt default). `inkscape_cleanup.py` then bumps all font sizes to the 4.2mm USPTO target after layout — text spills outside every shape. This is the same root cause as gotcha 12 for system block diagrams but harder to spot because flowcharts look geometrically correct until you zoom in. **Signal:** any flowchart node that has 2 lines, OR whose label includes reference numerals in parentheses (e.g. `(306, 308, 310, 312)`). **Escape hatch:** Python SVG generator — size every node explicitly in mm to hold its label at the target font size. See `gen_fig3.py` as the pattern.

17. **SVG `clipPath` coordinates use the clip HOST's coordinate space, not the viewport.** A `clip-path` attribute on a `<g transform="scale/translate">` is interpreted in that group's local coordinate system, not in SVG viewport mm. So `clipRect height=254mm` gets scaled by the group transform and clips at a completely different location. Fix: use two groups — outer `<g clip-path="url(#...)">` (no transform, clip in viewport mm) wrapping an inner `<g transform="...">` (the scale/translate). This is the two-group clip pattern used in `inkscape_cleanup.py` to stop Mermaid lifelines from exceeding the bottom margin.

## Recommended file layout

For a new patent project:

```
project_root/
├── figures/
│   ├── gen_fig1.py              # Python generator — system block diagram
│   ├── gen_fig2.py              # Python generator — mechanical exploded view
│   ├── gen_fig3.py              # Python generator — flowchart (D2 replaced: multi-line labels overflow after font bump; see gotcha 18)
│   ├── gen_fig4.py              # Python generator — electrical block diagram
│   ├── gen_fig5.py              # Python generator — sequence diagram (Mermaid replaced: font bump overflows participant boxes at ≥5 participants; see gotcha 15)
│   ├── gen_fig6.py              # Python generator — layered data-flow
│   ├── iso.py                   # ← copy from this skill's scripts/
│   ├── numerals.json            # canonical numeral table
│   ├── numerals.py              # loader (4 functions: load, get, figures_using)
│   ├── compliance_check.py     # ← copy from this skill's scripts/
│   ├── inkscape_cleanup.py     # ← copy from this skill's scripts/ (needed only if using D2/Mermaid)
│   ├── pdf_assemble.py         # ← copy from this skill's scripts/
│   ├── numeral_audit.py        # cross-figure consistency check
│   ├── build.sh                # ← adapt from this skill's assets/build_template.sh
│   └── out/
│       ├── figN.svg, figN.pdf, figN.png  (N=1..6)
│       └── patent_drawings.pdf  # multi-page submission file
└── ...
```

## Workflow recommendation

1. **Establish numeral table first.** Cross-reference the spec; produce `numerals.json` before drawing.
2. **Build a test piece, not the full figure.** For mechanical figures especially, start with one assembly (e.g., a single pole + sphere + receptacle in iso). Render. Visually verify the style works. THEN scale up. This calibrates expectations early — if iso projection style isn't acceptable, you find out at hour 0.5, not hour 4.
3. **Cross-hatching first, then complexity.** If you need a half-section anywhere in the figure, render a tiny test with cross-hatching first — make sure the technique works in your renderer pipeline before building the rest.
4. **Capacity gate for FIG. 2 (mechanical).** Cap iteration at 4 hours. If the figure isn't converging by then, fall back to Fiverr ($30–100 for one figure). The other 5 figures stay in-house regardless.
5. **Visual review every render.** Render to PNG at 300 DPI via `rsvg-convert` (faster than Inkscape PNG and renders SVG features more reliably). Open in Preview at 100% zoom — that's submission scale.

## Reference files

For deeper material, see:
- [`references/future-loops.md`](references/future-loops.md) — design brief for the two unbuilt quality loops (AI cold-reader test and skill effectiveness scenarios); pick up here for the next phase of the feedback system
- [`references/quality-rubric.md`](references/quality-rubric.md) — **fill in after every session**: automated checks, spec/numeral alignment, per-figure visual review, cold-reader test, filing gate, and skill feedback capture
- [`references/uspto-spec.md`](references/uspto-spec.md) — full 37 CFR 1.84 specification with examples
- [`references/iso-projection.md`](references/iso-projection.md) — math + drawing recipes for cylinders, spheres, cups, half-sections, exploded boxes
- [`references/cross-hatching.md`](references/cross-hatching.md) — the clip-path technique with example SVG
- [`references/d2-gotchas.md`](references/d2-gotchas.md) — full D2 issue list with workarounds
- [`references/pipeline.md`](references/pipeline.md) — end-to-end build flow + numeral audit script template

## Bundled scripts

Standalone (no project dependencies) — copy to your project's `figures/` directory:

- `scripts/iso.py` — 1:1 isometric projection helpers
- `scripts/compliance_check.py` — USPTO 37 CFR 1.84 SVG validator (CLI)
- `scripts/inkscape_cleanup.py` — D2/Mermaid SVG normalizer (CLI; imports from compliance_check.py in same dir)
- `scripts/pdf_assemble.py` — pypdf-based multi-page PDF assembler

## Bundled assets

- `assets/mermaid_monochrome_config.json` — Mermaid theme config that produces pure B&W output (use with `npx mmdc -c <this file>`)
