# Patent Drawings Quality Rubric

## Purpose

This rubric defines "good" at three levels — automated compliance, human visual/alignment review, and cold-reader communication — and tracks skill quality across sessions. Fill in a copy after each figure generation session or before each filing milestone.

**Rating key**
- `✓` Pass — no action needed
- `~` Minor fix needed — does not block filing
- `✗` Fail — blocks filing or skill update required
- `N/A` Not applicable to this session

---

## Header (fill in first)

| Field | Value |
|---|---|
| Date | |
| Filing type | Provisional / Non-provisional |
| Figures regenerated this session | |
| Triggered by | Spec change / Claims change / Visual fix / New figure / Routine |
| Reviewer | |

---

## Section A — Automated checks

Run these before any manual review. A failure here stops the review.

| # | Check | Command | Result |
|---|---|---|---|
| A1 | All 6 SVGs exist in `figures/out/` | `ls figures/out/fig*.svg` | |
| A2 | All figures pass compliance_check.py | `for f in figures/out/fig*.svg; do python3 -m figures.compliance_check $f; done` | |
| A3 | Numeral audit passes (no orphan or missing numerals) | `python3 -m figures.numeral_audit` | |
| A4 | patent_drawings.pdf assembles cleanly (correct page count) | `python3 figures/pdf_assemble.py ...` | |

**If any A-check fails, stop. Fix before proceeding.**

---

## Section B — Numeral and spec alignment

Cross-reference `specification.md`, `claims.md`, and `numerals.json` against the actual SVGs.

| # | Check | How | Result | Notes |
|---|---|---|---|---|
| B1 | Every numeral in `numerals.json` appears in at least one figure listed in its `"figures"` array | `python3 -m figures.numeral_audit` | | |
| B2 | Every numeral cited in spec body appears in `numerals.json` | Grep spec for 3-digit sequences; cross-check table | | |
| B3 | Every numeral cited in claims appears in `numerals.json` | Grep claims for 3-digit sequences; cross-check table | | |
| B4 | Each figure's description in "Brief Description of Drawings" matches what is actually drawn | Read spec §"Brief Description" side-by-side with PDF | | |
| B5 | No figure description references a numeral absent from that figure | Check each FIG. N entry in spec against SVG content | | |
| B6 | FIG. 6 grouped numerals (200–600 series) are noted as distinct from FIG. 1–5 numerals in spec | Check spec FIG. 6 description for disclaimer sentence | | |
| B7 | Key claim terms consistent across all prose sections — same word used in Summary, Brief Description of Drawings, and Detailed Description (e.g., "hat receptacle" not "payload hat" in one section) | Grep each key term across all sections | | |

---

## Section C — Visual quality (per figure)

Open `patent_drawings.pdf` at 100% zoom in a PDF viewer. Review each page.

### C1 — All figures (structural)

| # | Check | FIG.1 | FIG.2 | FIG.3 | FIG.4 | FIG.5 | FIG.6 |
|---|---|---|---|---|---|---|---|
| C1a | Sheet number (N/6) visible, top-center, clear of drawing | | | | | | |
| C1b | "FIG. N" label bold, below sheet number, clear gap to drawing | | | | | | |
| C1c | No drawing content overlaps header text | | | | | | |
| C1d | All text legible at 100% zoom (no blurry, invisible, or clipped text) | | | | | | |
| C1e | All reference numerals have leader lines pointing to correct part | | | | | | |
| C1f | No two numeral labels overlap each other | | | | | | |
| C1g | No leader line crosses another leader in a confusing way | | | | | | |
| C1h | Left margin clear of drawing content (≥25 mm) | | | | | | |
| C1i | Right, top, bottom margins clear (≥15 mm R, ≥25 mm T, ≥10 mm B) | | | | | | |

### C2 — FIG. 2 specific (mechanical iso)

| # | Check | Result | Notes |
|---|---|---|---|
| C2a | All cut surfaces (and only cut surfaces) are cross-hatched | | |
| C2b | Exploded gap between payload frame and coupling assembly is readable | | |
| C2c | Spherical tip geometry distinguishable from pole and hat receptacle | | |
| C2d | Tolerance callouts (230, 232, 234) legible and not overlapping drawing | | |
| C2e | Retention hook (212) shape clearly reads as a hook | | |

### C3 — FIG. 3 specific (flowchart)

| # | Check | Result | Notes |
|---|---|---|---|
| C3a | All decision diamonds contain their label without overflow | | |
| C3b | All process boxes contain their label without overflow | | |
| C3c | Loop-back arrow does not cross any node | | |
| C3d | "≥10 Hz" annotation visible on align→check arrow | | |
| C3e | "yes/no" branch labels present on all decision exits | | |

### C4 — FIG. 4 specific (electrical block diagram)

| # | Check | Result | Notes |
|---|---|---|---|
| C4a | All sub-box titles fit within their box (no overflow) | | |
| C4b | All child-row labels fit within their box | | |
| C4c | Arrow path labels (P1–P5) legible and not overlapping boxes | | |
| C4d | Three columns clearly separated by visible gaps | | |

### C5 — FIG. 5 specific (sequence diagram)

| # | Check | Result | Notes |
|---|---|---|---|
| C5a | All participant labels fit within their boxes | | |
| C5b | No message label overlaps a lifeline | | |
| C5c | Step numbers sequential and legible | | |
| C5d | Activation bars (if present) aligned to correct lifeline | | |

### C6 — FIG. 6 specific (layered data-flow)

| # | Check | Result | Notes |
|---|---|---|---|
| C6a | Three layers visually distinct (dashed borders or shading) | | |
| C6b | 200/300/400/500/600-series numerals correctly placed within their subsystem | | |
| C6c | No 200-series numeral appears in a non-robot-docking subsystem box | | |
| C6d | Audit/fallback flow paths distinguishable from primary control flows | | |
| C6e | All flow labels clearly anchored to their own arrow — no label overlaps an adjacent arrow line or box border | | |

---

## Section D — Invention communication (cold-reader test)

Close the spec. Open only `patent_drawings.pdf`. Answer each question using figures alone. A "yes" means the figure communicates without the spec.

| # | Question | Answer | Notes |
|---|---|---|---|
| D1 | From FIG. 1 alone: can you identify the 5 top-level subsystems and their connections? | Yes / No | |
| D2 | From FIG. 2 alone: can you identify which part is the robot chassis, the sphere tip, the hat receptacle, and the retention hook? | Yes / No | |
| D3 | From FIG. 3 alone: can you trace the happy path AND the retry path without reading any spec text? | Yes / No | |
| D4 | From FIG. 4 alone: can you identify which components handle power, which handle signal, and which handle communication? | Yes / No | |
| D5 | From FIG. 5 alone: can you identify the delivery start, docking event, elevator transit, and compartment unlock events in sequence? | Yes / No | |
| D6 | From FIG. 6 alone: can you distinguish primary control flows from audit/fallback flows? | Yes / No | |

**Target: all D-checks Yes before non-provisional filing. For provisional: D2 and D3 minimum.**

---

## Section E — Filing readiness gate

| # | Check | Provisional | Non-provisional | Result |
|---|---|---|---|---|
| E1 | All A-checks pass | Required | Required | |
| E2 | All B-checks pass | Required | Required | |
| E3 | C1a–C1d pass for all figures | Required | Required | |
| E4 | All C-checks pass | Recommended | Required | |
| E5 | D2 and D3 pass | Required | Required | |
| E6 | All D-checks pass | Recommended | Required | |
| E7 | Attorney / agent has reviewed at least one figure | Recommended | Required | |
| E8 | Abstract drafted (≤150 words, third person, covers all claim families) and saved to specification.md | Recommended | Required | |

---

## Section F — Skill quality tracking

Fill in after each session. This is the primary feedback input to the skill.

| # | Metric | Value |
|---|---|---|
| F1 | Total iterations to pass all A-checks | |
| F2 | New gotcha discovered (not covered by skill at session start) | Yes / No |
| F3 | If yes: brief description of gotcha | |
| F4 | Tool used matched skill matrix recommendation for each figure | Yes / No / Partial |
| F5 | If no/partial: which figure deviated and why | |
| F6 | Manual visual fix needed that compliance_check.py did not catch | Yes / No |
| F7 | If yes: description | |
| F8 | Cold-reader D-check failures that required a figure regeneration | |
| F9 | D6 check: did human cold-reader find label-anchoring or corridor-overlap issues that automated checks missed? (Note: these are invisible to compliance_check.py and numeral_audit — only visual review catches them) | Yes (describe) / No |

### Feedback action

Based on this session, what should change?

| Action | Target | Done |
|---|---|---|
| Add new gotcha to SKILL.md | Gotcha #: | ☐ |
| Update tool matrix row | Figure type: | ☐ |
| Add test scenario to test battery | Scenario: | ☐ |
| Update numeral table | Numeral(s): | ☐ |
| Update spec/claims | Section: | ☐ |
| No changes needed | | ☐ |

---

## Summary

| | Result |
|---|---|
| **Filing ready (provisional)?** | Yes / No / Conditional |
| **Filing ready (non-provisional)?** | Yes / No / Conditional |
| **Blockers** | |
| **Skill update needed?** | Yes / No |
| **Notes for next session** | |
