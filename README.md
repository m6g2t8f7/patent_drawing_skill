# patent-drawings

A Claude Code skill for generating USPTO 37 CFR 1.84–compliant patent figures in-house on macOS, distilled from a real provisional filing.

Produces vector PDFs that pass USPTO drawing rules on submission — no CAD software, no professional draftsperson required for diagram-heavy figures.

---

## What's included

```
patent-drawings/
├── SKILL.md                        # Main skill: tool matrix, compliance rules,
│                                   # iso math, pipeline, 21 gotchas
├── scripts/
│   ├── compliance_check.py         # USPTO 37 CFR 1.84 SVG validator (CLI)
│   ├── inkscape_cleanup.py         # D2/Mermaid SVG normalizer (CLI)
│   ├── iso.py                      # 1:1 isometric projection helpers
│   └── pdf_assemble.py             # Multi-page PDF assembler (pypdf)
├── assets/
│   ├── build_template.sh           # Full build pipeline template
│   └── mermaid_monochrome_config.json  # Mermaid B&W theme
└── references/
    ├── quality-rubric.md           # Session rubric: automated + human checks,
    │                               # cold-reader test, filing gate, feedback log
    ├── uspto-spec.md               # Full 37 CFR 1.84 specification with examples
    ├── iso-projection.md           # Isometric math + drawing recipes
    ├── cross-hatching.md           # clip-path technique (pattern fills silently
    │                               #   drop in macOS PDF renderers — use this instead)
    ├── d2-gotchas.md               # D2 issue list with workarounds
    └── pipeline.md                 # End-to-end build flow + numeral audit template
```

---

## Installation

```bash
# Claude Code looks for skills in ~/.claude/skills/
cp -r patent-drawings ~/.claude/skills/
```

Once installed, Claude will load the skill automatically when you mention patent figures, USPTO drawings, FIG. N, or 37 CFR 1.84.

### Tool dependencies (macOS)

```bash
brew install d2 librsvg          # D2 layout engine + rsvg-convert
pip install --user pypdf         # PDF assembly
# Inkscape: download from inkscape.org (CLI at /Applications/Inkscape.app/Contents/MacOS/inkscape)
# Mermaid: npx -y @mermaid-js/mermaid-cli (no install needed — runs via npx)
```

---

## Quick start for a new patent project

**1. Copy the generic scripts into your project:**

```bash
cp scripts/*.py your-project/figures/
```

**2. Create your numeral table** (`figures/numerals.json`):

```json
{
  "102": {"name": "Mobile Robot", "figures": ["FIG. 1"], "spec_section": "I"},
  "104": {"name": "Sensor Suite", "figures": ["FIG. 1"], "spec_section": "I"}
}
```

Single source of truth — generators read from this, never use inline literals.

**3. Pick a tool per figure** (see tool matrix in `SKILL.md`):

| Figure type | Start with | Switch to Python if... |
|---|---|---|
| System block diagram | D2 + ELK | nested containers + inter-layer edges |
| Mechanical exploded view | Python (always) | — |
| Flowchart | D2 | any node has 2+ lines or numeral lists |
| Electrical block diagram | D2 + ELK | precise column widths needed |
| Sequence diagram | Mermaid | ≥5 participants |
| Layered data-flow | D2 + ELK | routing corridors or precise sizing needed |

> **Note:** In practice, complex patent figures hit the "switch to Python" condition for most figure types. See the gotchas note in `SKILL.md` for why that filing ended up using Python generators for all 6 figures.

**4. Build pipeline:**

```bash
# Adapt assets/build_template.sh to your figure set, then:
bash figures/build.sh
```

**5. Run the compliance check before assembling the PDF:**

```bash
python3 scripts/compliance_check.py figures/out/figN.svg
```

---

## Quality rubric

`references/quality-rubric.md` is a structured review checklist covering:

- **Section A** — automated checks (SVG existence, compliance, numeral audit, PDF page count)
- **Section B** — numeral and spec alignment (including B7: terminology consistency across prose sections)
- **Section C** — per-figure visual quality (fill in after opening the PDF at 100% zoom)
- **Section D** — cold-reader test: close the spec, answer questions from figures alone
- **Section E** — filing readiness gate (provisional vs. non-provisional requirements)
- **Section F** — skill feedback log (captures new gotchas and tool matrix deviations)

**Section D questions and Section C per-figure checks are templates — write your own from your spec.** The rubric ships with blank answer columns for this reason.

---

## What is NOT included

- **Figure generators** (`gen_fig*.py`) — these embed invention-specific geometry, numeral values, and layout. They are held until after the provisional is filed. The file layout in `SKILL.md` shows the expected structure; write your own generators following that pattern.
- **`numerals.json`** — per-project, write from your spec.
- **Test battery** (`figures/tests/`) — the test structure is generic (SVG existence, compliance, numeral audit) but the per-figure assertions are invention-specific. Clone the pattern from `references/pipeline.md`.

---

## Key things to know before starting

1. **Read the gotchas section in `SKILL.md` first.** 21 failure modes documented from a real filing. The cross-hatching and D2 font-bump gotchas alone save hours.

2. **Establish your numeral table before drawing anything.** The same numeral must mean the same part in every figure it appears in.

3. **Provisionals are lenient; non-provisionals enforce 37 CFR 1.84 strictly.** Many filers draft to non-provisional standard up-front to avoid rework.

4. **The mechanical exploded view (if you have one) is the hardest figure.** Cap iteration at 4 hours; outsourcing to Fiverr (~$100) is a legitimate escape hatch.

---

## License

Scripts and references are released for reuse. Attribution appreciated but not required.
