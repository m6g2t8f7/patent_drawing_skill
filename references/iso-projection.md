# 1:1 Isometric Projection — Math + Drawing Recipes

For mechanical figures (cylinders, spheres, exploded views, half-sections). Uses the technical-drawing convention where unit lengths along the X, Y, Z axes preserve to unit lengths on screen.

The bundled `scripts/iso.py` implements this. Use it directly or copy its constants/helpers.

## The projection

Convention: 3D coordinates `(x, y, z)` with `+z` up, `+x` toward viewer-right, `+y` away into back. SVG y is inverted (positive = down).

```
proj(x, y, z, ox=0, oy=0):
    return (
        ox + (x - y) * cos(30°),
        oy + (x + y) * sin(30°) - z
    )
```

With `cos(30°) ≈ 0.866` and `sin(30°) = 0.5`.

**Key property**: a 3D edge of length 1 along ANY axis (X, Y, Z) maps to a screen length of 1. Verify: `proj(1,0,0)` → `(0.866, 0.5)`, length √(0.75 + 0.25) = 1.

## Circles in the XY plane (cylinder caps, ring features)

A circle of radius R in the XY plane at constant z projects to an ellipse with:
- Semi-major axis (horizontal): `R · √1.5` ≈ `1.225 R`
- Semi-minor axis (vertical): `R · √0.5` ≈ `0.707 R`

In `iso.py`: `ELL_RX = √1.5`, `ELL_RY = √0.5`. Use `ellipse_axes(R)` to get the pair.

```python
from iso import proj, ellipse_axes
cx, cy = proj(0, 0, top_z)         # iso center of circle at top of cylinder
rx, ry = ellipse_axes(R)            # iso semi-axes
# SVG: <ellipse cx={cx} cy={cy} rx={rx} ry={ry}/>
```

## Spheres

A sphere of 3D radius R has a screen silhouette that's a CIRCLE (not ellipse) of radius `R · √1.5` ≈ `1.225 R`.

```python
from iso import proj, sphere_silhouette_radius
sx, sy = proj(0, 0, sphere_z)       # iso center of sphere
sph_r = sphere_silhouette_radius(R)  # = R · √1.5
# SVG: <circle cx={sx} cy={sy} r={sph_r}/>
```

**Why √1.5?** In 1:1 iso, lengths perpendicular to the viewing direction scale by √(3/2). Sphere silhouette radius = the projected horizontal extent of an equatorial circle. Same as `ELL_RX(R)`.

For a 3D effect on a sphere, draw the equator as a faint dashed ellipse inside the silhouette circle:
```python
# Equator is an XY-plane circle of radius R at the sphere's z
# It projects to ellipse with the standard ellipse_axes
out.append(f'<ellipse class="hidden" cx={sx} cy={sy} rx={R*ELL_RX} ry={R*ELL_RY}/>')
```

## Cylinder (vertical, axis along Z)

For a cylinder with center axis at `(cx_3d, cy_3d)`, top at `z=top_z`, bottom at `z=bot_z`, radius R:

```python
from iso import proj, ellipse_axes

ptx, pty = proj(cx_3d, cy_3d, top_z)
pbx, pby = proj(cx_3d, cy_3d, bot_z)
rx, ry = ellipse_axes(R)

# Top cap: full ellipse (visible from above)
ellipse(cx=ptx, cy=pty, rx=rx, ry=ry, stroke="black")

# Bottom cap: front arc visible (solid), back arc hidden (dashed)
# SVG arc: from leftmost to rightmost via bottom (CCW in SVG y-down = sweep flag 0)
path(d=f"M {pbx-rx},{pby} A {rx},{ry} 0 0 0 {pbx+rx},{pby}", stroke="solid")
path(d=f"M {pbx-rx},{pby} A {rx},{ry} 0 0 1 {pbx+rx},{pby}", stroke="dashed")

# Vertical sides (leftmost and rightmost edges)
line(x1=ptx-rx, y1=pty, x2=pbx-rx, y2=pby, stroke="black")
line(x1=ptx+rx, y1=pty, x2=pbx+rx, y2=pby, stroke="black")
```

For a horizontal cylinder (axis along X or Y), the cap circles are in YZ or XZ planes — the projected ellipse axes are different. See `gen_fig2_test.py` in the source project for a worked example, or just rotate your local frame so the cylinder axis aligns with Z.

## Box (axis-aligned rectangular solid)

```python
def box_corners(x0, x1, y0, y1, z0, z1):
    """8 corners of an axis-aligned box."""
    return [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),  # bottom face (CCW from front-left)
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),  # top face
    ]

corners = box_corners(...)
projected = [proj(*c) for c in corners]

# 12 edges of the box
visible_edges = [
    (0, 1), (1, 2), (2, 3),         # bottom front, right, back
    (4, 5), (5, 6), (6, 7), (7, 4), # top
    (0, 4), (1, 5), (2, 6), (3, 7), # vertical edges
]
hidden_edges = [(3, 0)]  # bottom back-left edge hidden behind solid

for (a, b) in visible_edges:
    pa, pb = projected[a], projected[b]
    line(x1=pa[0], y1=pa[1], x2=pb[0], y2=pb[1], stroke="solid")
for (a, b) in hidden_edges:
    pa, pb = projected[a], projected[b]
    line(x1=pa[0], y1=pa[1], x2=pb[0], y2=pb[1], stroke="dashed")
```

## Half-section view (cup with internal cavity)

For a part with an internal cavity (e.g., a chamfered receptacle) that needs to be revealed:

1. Define the part's full geometry (outer cylinder + chamfer + inner socket)
2. Cut along a vertical plane (the YZ plane, x=0)
3. Keep the BACK half (y > 0)
4. Show the cut face cross-hatched (cross-hatching reference: `cross-hatching.md`)
5. Show the back-half exterior outline (back arcs of top/bottom + back-left silhouette ridge)

The cut face polygon traces the wall material in 2D (in the y=0 plane), going around the outer rectangle then through chamfer slopes to the inner cavity rectangle:

```python
# Cup with: outer R=R_out from z=bot to z=top
# chamfer cone: from R_out at z=bot inward+up to R_in at z=chamfer_top
# inner socket: R_in from z=chamfer_top to z=socket_top (closed top above)
cut_3d = [
    (-R_out, 0, bot),         # outer rim left
    (-R_out, 0, top),         # outer top left
    ( R_out, 0, top),         # outer top right
    ( R_out, 0, bot),         # outer rim right
    ( R_in,  0, chamfer_top), # chamfer right (slope inward+up)
    ( R_in,  0, socket_top),  # inner socket top right
    (-R_in,  0, socket_top),  # inner socket top left
    (-R_in,  0, chamfer_top), # chamfer left (slope back to outer)
    # closes back to first vertex
]
cut_pts = [proj(x, y, z) for (x, y, z) in cut_3d]
# Use even-odd fill rule so the polygon's "n"-shape correctly fills the wall material
# (outer rectangle minus inner cavity rectangle, with chamfer slopes as bridges)
polygon(points=cut_pts, fill="url(#hatch)" or use clip-path technique, fill-rule="evenodd", stroke="black")
```

For the back-half exterior:
```python
# Back arc of top cap: from cut-face top-right to top-left, via the BACK of the iso ellipse
# (which appears as the LOWER-LEFT portion of the projected ellipse — verified by tracing
# the (R, 0, top) → (0, R, top) → (-R, 0, top) path through iso projection)
top_r = proj( R_out, 0, top)
top_l = proj(-R_out, 0, top)
# SVG arc with sweep=1 (CW in SVG y-down) traces lower-left from top_r to top_l
path(d=f"M {top_r[0]},{top_r[1]} A {rx},{ry} 0 0 1 {top_l[0]},{top_l[1]}", stroke="solid")

# Same for bottom rim
bot_r = proj( R_out, 0, bot)
bot_l = proj(-R_out, 0, bot)
path(d=f"M {bot_r[0]},{bot_r[1]} A {rx},{ry} 0 0 1 {bot_l[0]},{bot_l[1]}", stroke="solid")

# Back-left silhouette ridge (vertical, joining leftmost iso points of both arcs)
ridge_x = OX - R_out * ELL_RX   # leftmost iso point of any XY-plane circle
line(x1=ridge_x, y1=top_iso_y, x2=ridge_x, y2=bot_iso_y, stroke="solid")
```

## Exploded views

Lift parts along the Z axis (or any single axis) by an arbitrary amount to "explode" them. Then add a centerline (dash-dot-dash pattern) running through all the parts to show their alignment:

```python
# Centerline through the whole exploded assembly
ct = proj(0, 0, top_of_assembly + 8)
cb = proj(0, 0, bottom_of_assembly - 8)
line(x1=ct[0], y1=ct[1], x2=cb[0], y2=cb[1],
     stroke="black", stroke-width=0.18, stroke-dasharray="3,1.2,0.6,1.2")
```

## Leader lines + reference numerals

```python
def leader(part_x, part_y, label_x, label_y, numeral, kink_x):
    """Draw leader from part anchor to label, with one optional kink at (kink_x, label_y)."""
    d = f"M {part_x},{part_y} L {kink_x},{label_y} L {label_x-1},{label_y}"
    path(d=d, stroke="black", stroke-width=0.2, marker-start="url(#arrow)")
    text(x=label_x, y=label_y+1.5, content=str(numeral), font="Arial", size=4.2)
```

**Stagger kink_x values** across multiple leaders so they don't all align at the same x — looks "auto-generated" otherwise. Vary by 4-8 mm between leaders.

## Tolerance callouts (off-axis)

For dimensional callouts like "±1.5 mm lateral":
- Place the LABEL well off the figure axis (e.g., 60 mm to the left of the part)
- Draw a leader from the label to the part
- For text width estimation, use ~2.2 mm/char (Arial at 4.2 mm font) — `1.2 mm/char` underestimates and the leader starts inside the text

```python
# anchor the leader OUTSIDE the text bounding box
leader_start_x = label_x + len(label) * 2.2
line(x1=leader_start_x, y1=label_y, x2=anchor_x, y2=anchor_y,
     marker-end="url(#arrow)")
```

## Common gotchas

1. **Sphere silhouette is `R · √1.5`, not `R`.** Easy to miss. The bare 3D radius R looks too small in iso.
2. **SVG sweep flag direction is opposite to math convention.** SVG y-down means CCW in math = CW visually = sweep flag 1. Easy to draw the back arc on the wrong side. Test by rendering and visually verifying.
3. **The cut face polygon needs even-odd fill rule** if you trace it as a single path with the inner cavity as a "bridge" (vs. specifying outer + inner subpaths). The bundled examples use even-odd.
4. **Centerline pattern matters.** `stroke-dasharray="3,1.2,0.6,1.2"` produces a dash-dot-dash that reads as "axis of symmetry". Plain dashed (no dot) reads as "hidden line", which is wrong for centerlines.
