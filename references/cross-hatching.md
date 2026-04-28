# Cross-Hatching for Cut Surfaces

USPTO 37 CFR 1.84(m) requires cross-hatching on cut surfaces in section views. This file documents how to do it portably.

## TL;DR

**Use SVG `<clipPath>` + explicit `<line>` elements. NOT `<pattern>` fills.**

Example — for a polygon defined by `points_str` (an SVG points attribute):

```python
out.append(f'  <defs><clipPath id="cutFaceClip">'
           f'<polygon points="{points_str}"/></clipPath></defs>')
out.append(f'  <g clip-path="url(#cutFaceClip)">')
xs = [pt[0] for pt in cut_pts]
ys = [pt[1] for pt in cut_pts]
xmin, xmax, ymin, ymax = min(xs), max(xs), min(ys), max(ys)
# 45-deg hatch: lines y = -x + c, perpendicular spacing 1.0 mm
c_step = 1.0 * math.sqrt(2)
c = xmin + ymin
margin = 4
while c <= xmax + ymax:
    x1, y1 = xmin - margin, c - (xmin - margin)
    x2, y2 = xmax + margin, c - (xmax + margin)
    out.append(f'    <line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
               f'stroke="#000" stroke-width="0.25"/>')
    c += c_step
out.append(f'  </g>')
# Polygon outline (no fill — the hatching is provided by the clipped lines above)
out.append(f'  <polygon fill="none" stroke="#000" stroke-width="0.5" '
           f'points="{points_str}"/>')
```

The math: 45° lines satisfy `y = -x + c` (in SVG y-down coords). Iterate `c` from `xmin + ymin` to `xmax + ymax` in steps of `1.0 * √2` ≈ `1.414` (perpendicular distance between adjacent lines = `c_step / √2` = 1.0 mm).

## Why NOT use SVG `<pattern>` fills

The "obvious" SVG approach is:

```xml
<defs>
  <pattern id="hatch45" patternUnits="userSpaceOnUse" width="1.5" height="1.5"
           patternTransform="rotate(45)">
    <line x1="0" y1="0" x2="0" y2="1.5" stroke="#000" stroke-width="0.3"/>
  </pattern>
</defs>
<polygon fill="url(#hatch45)" stroke="#000" points="..."/>
```

This **renders correctly in some viewers and silently produces an EMPTY polygon in others**. Specifically observed:

| Renderer | Pattern fill rendering |
|---|---|
| `rsvg-convert` PNG | ✅ Renders pattern |
| `inkscape --export-type=png` | ❌ Silently drops pattern |
| `inkscape --export-type=pdf` | ❌ Silently drops pattern |
| `rsvg-convert -f pdf` | ⚠️ PDF contains pattern but macOS Quick Look doesn't render it |
| macOS Preview.app | ❌ Doesn't render pattern in PDF |
| Adobe Reader | ✅ Usually renders pattern |

So the pattern approach LOOKS fine in some tooling but FAILS in the most common review path on Mac (Quick Look + Preview). The cleaned cut face appears as plain white in the PDF.

The compliance checker doesn't catch this because `none` is a valid fill for shapes — there's no way to know the hatching was supposed to be there.

The clip-path + explicit lines approach renders identically in all tested viewers.

## When to use cross-hatching

USPTO rules: ONLY on cut surfaces in section views. Not as decoration. Not for surface differentiation. Not for shading.

Practical examples:
- Half-section of a cup showing internal cavity → hatch the wall material on the cut face
- Quarter cutaway of a chassis showing internal components → hatch the three exposed cut faces
- Cross-section through a layered component → hatch each layer (use different angles for adjacent layers per 37 CFR 1.84(m))

## Using different angles for adjacent materials

If a section view shows two different materials touching (e.g., a steel bushing inside an aluminum housing), hatch them at different angles to distinguish:

```python
# Material 1 (e.g., outer aluminum): 45°
#   Lines satisfy y = -x + c
# Material 2 (e.g., inner steel): 135°
#   Lines satisfy y = +x + c
```

For 135° lines, change the line equation to `y = x + c` and iterate `c` from `xmin - ymax` to `xmax - ymin`:

```python
# 135-deg hatch: lines y = +x + c
c = xmin - ymax
while c <= xmax - ymin:
    x1, y1 = xmin - margin, x1 + c
    x2, y2 = xmax + margin, x2 + c
    line(x1, y1, x2, y2, stroke="#000", stroke-width="0.25")
    c += 1.0 * sqrt(2)
```

## Density choices

The bundled implementation uses:
- 1.0 mm perpendicular spacing
- 0.25 mm line weight

This produces a moderate, professionally-readable hatch. If the cut area is very small (< 5 mm × 5 mm), increase spacing to 1.5 mm so individual lines are distinguishable. If the area is very large (> 100 mm × 100 mm), reduce spacing to 0.7 mm so the surface still reads as hatched at small print sizes.

## Verification

After generating, ALWAYS visually verify the hatching:

```bash
# Render to PNG and inspect
rsvg-convert -d 300 figures/out/figN.svg -o /tmp/figN.png
open /tmp/figN.png

# Render to PDF and inspect via the same renderer the USPTO will use
inkscape --export-type=pdf --export-filename=/tmp/figN.pdf figures/out/figN.svg
open /tmp/figN.pdf  # opens in Preview.app — verify hatching visible
```

If hatching is missing in the PDF preview but visible in the PNG, you've hit the pattern-fill bug. Switch to clip-path + explicit lines.

## Outline + hatch ordering

Always draw the outline AFTER the hatching (or above it in z-order):

```python
# 1. Define clip path
defs(clipPath(id="cutFaceClip", child=polygon(points=points_str)))
# 2. Draw hatch lines (clipped to polygon)
g(clip-path="url(#cutFaceClip)", children=[line(...) for line in hatch_lines])
# 3. Draw polygon outline (above the hatch)
polygon(fill="none", stroke="#000", stroke-width="0.5", points=points_str)
```

The outline ensures the cut face has a clean black border even if the hatch lines clip slightly past the polygon edge (which they often do because of the `margin` extension).
