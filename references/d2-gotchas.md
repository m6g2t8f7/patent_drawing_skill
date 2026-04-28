# D2 Gotchas (and Workarounds)

Issues encountered using D2 (https://d2lang.com) for patent block diagrams. Each cost real time to discover.

## 1. `label:` is a reserved keyword

When used as a child name inside a container, it sets the CONTAINER'S display label, hijacking the container's own intended title.

**Symptom:** A nested figure's parent container appears with the wrong title — it shows the value of the `label:` line instead of the container's own name.

**Example bug:**
```d2
payload: Portable Locker Payload 116 {
  label: Visual Label 118    # ← BUG: this hijacks the container title
  hats: Hat Receptacles 120
}
```
Result: the container is titled "Visual Label 118" instead of "Portable Locker Payload 116", and 116 doesn't appear anywhere.

**Fix:** Rename the child key to anything that isn't `label`:
```d2
payload: Portable Locker Payload 116 {
  vlabel: Visual Label 118    # ← FIXED
  hats: Hat Receptacles 120
}
```

D2 has other reserved keywords too (`shape`, `style`, `direction`, `near`, etc.). Don't use any of them as child node names. When in doubt, prefix with a project-specific letter (`vlabel`, `pname`, etc.).

## 2. Bare node names in edges create phantom nodes

D2 edges can reference nested nodes via dotted paths. If you reference a nested node by its bare name, D2 creates a NEW top-level node with that name — it doesn't traverse into containers to find it.

**Symptom:** Phantom small boxes appear at the root of the diagram, disconnected from the real subsystems they were supposed to reference. The intended edges don't appear between the real subsystems.

**Example bug:**
```d2
building: {
  robot: Mobile Robot 102
  bms: Building Management System 146
}

robot -> bms: A: docking status   # ← BUG: creates phantom "robot" and "bms" top-level nodes
```

**Fix:** Always use fully qualified paths in edges:
```d2
building.robot -> building.bms: A: docking status   # ← FIXED
```

## 3. Default `dagre` layout sprawls for nested graphs

D2's default layout engine is `dagre`. It works fine for simple flowcharts but produces extremely wide, sparse layouts for nested cluster graphs (like patent system block diagrams with many containers).

**Symptom:** The figure is much wider than tall, with vast empty space between subsystem boxes. Doesn't fit on a portrait patent page.

**Fix:** Use the bundled ELK layout engine:
```bash
d2 --layout=elk figures/figN.d2 figures/out/figN_raw.svg
```

ELK (Eclipse Layout Kernel — Layered algorithm) is denser for nested graphs and generally more aesthetically pleasing for hierarchical layouts.

## 4. `direction:` interacts with the layout engine in non-obvious ways

D2's `direction:` declaration tells the layout engine the preferred flow direction. The interaction with ELK varies by figure type:

| Figure type | Best combination | Why |
|---|---|---|
| Hierarchical system block (containers nested) | `direction: down` + `--layout=elk` | Stacks containers vertically; portrait-friendly |
| Left-to-right signal flow (input → process → output) | `direction: right` + `--layout=elk` | Reads naturally as horizontal flow |
| 3-layer cross-referenced data flow | `direction: down` + `--layout=elk` | Layers stack vertically as intended |
| Vertical flowchart (start → decision → end) | (default — no `direction:` line needed) + dagre | dagre is fine here |

If your first attempt produces a bad aspect ratio, try the other direction combination before deeper changes.

## 5. Chained edges duplicate labels

D2 syntax `A -> B -> C: my label` creates TWO edges, both with the label "my label". Surprising if you expected a single edge or the label only on the first/last hop.

**Symptom:** A label like "P5 (BMS link)" appears twice on adjacent edges.

**Fix options:**
- Accept the duplication if it's not visually offensive (often acceptable for patent figures)
- Split into separate edges and label only one:
  ```d2
  A -> B
  B -> C: P5 (BMS link)
  ```
- Use D2's per-edge syntax:
  ```d2
  (A -> B)[0]: P5 hop 1
  (B -> C)[0]: P5 hop 2
  ```

## 6. D2's text font isn't Arial by default

D2 uses its own bundled fonts in raw SVG output. After cleanup (which forces font-family to Arial), most renderers fall back gracefully. But if you skip cleanup, D2's text won't be USPTO-compliant.

**Fix:** Always run D2 output through `inkscape_cleanup.py`. The cleanup forces Arial on all text elements.

## 7. D2's default styling has rounded corners and gray fills

Patent figures need sharp corners and no fills (line art only). D2's defaults add subtle rounding and gray shape backgrounds — neither is USPTO-compliant.

**Fix:** The cleanup script strips both. The `_strip_style_blocks` removes D2's CSS classes; per-element fills are normalized to `none` (for shapes) or `#000` (for text).

## 8. Self-loops (A -> A) for "internal policy" arrows

For showing that a node enforces its own internal logic (e.g., "Robot Local Policy" in a system diagram), use a self-loop:

```d2
robot -> robot: F9 local policy {style.stroke-dash: 4}
```

ELK renders these as small loops attached to the node — visually distinct from cross-node edges. Useful for showing that a subsystem has "always-on" internal behavior.

## 9. `style.stroke-dash: 4` makes a dashed edge

To distinguish primary control flows from policy/fallback flows from audit/analytics flows, use different dash patterns:

```d2
A -> B: primary flow                              # solid (default)
A -> B: policy flow {style.stroke-dash: 4}        # dashed (4-unit dash)
A -> B: audit flow {style.stroke-dash: 2}         # dotted (2-unit dash)
```

D2 may collapse adjacent dash widths into the same visual class at SVG output. If two source dash widths render identically, they were close enough that D2 considered them equivalent — usually fine.

## 10. Comments in D2 use `#`

```d2
# This is a comment
direction: down

# Subsystems
foo: bar
```

Useful for documenting the render command at the top of each .d2 file:
```d2
# Render with: d2 --layout=elk figures/fig1.d2 figures/out/fig1_raw.svg
# ELK + direction:down produces denser, more portrait-friendly layouts than dagre.
direction: down
...
```

## Verification command

After generating any D2 figure, verify the rendered SVG contains all expected reference numerals:

```bash
for n in 100 102 104 106 108 110 ...; do
  grep -q "${n}" figures/out/figN.svg && echo "  ${n}: present" || echo "  ${n}: MISSING"
done
```

If any are MISSING, check the D2 source for keyword collisions (issue #1) or unqualified edge references (issue #2).
