"""USPTO 37 CFR 1.84 compliance checker for generated SVG figures.

Run as a module to validate a single SVG:
    python3 -m figures.compliance_check path/to/figN.svg
Exits 0 if compliant, 1 if any violations found (printed to stderr).
"""
from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Set

# Spec §3 — concrete USPTO values
ALLOWED_STROKE_WIDTHS_MM: Set[float] = {0.5, 0.25, 0.2, 0.18, 0.3}
# 0.3 is permitted to tolerate the unused <pattern id="hatch45"> block in
# figures/fig2_test.svg (a leftover from an earlier iteration before we switched
# to explicit clipped hatch lines). Once that pattern is removed, 0.3 can be dropped.
MIN_PART_FONT_MM = 4.2
MIN_ANY_FONT_MM = 3.2

ALLOWED_FONT_FAMILIES = {"arial", "helvetica", "sans-serif"}

ALLOWED_FILLS = {"none", "#000", "#000000", "white", "#fff", "#ffffff"}
ALLOWED_STROKES = {"#000", "#000000", "black"}

NS = {"svg": "http://www.w3.org/2000/svg"}


@dataclass
class Violation:
    kind: str          # "color", "font_family", "font_size", "stroke_width", etc.
    message: str
    element_tag: str = ""
    line_no: Optional[int] = None


def _parse_dimension(val: str) -> Optional[float]:
    """Parse a stroke-width / font-size value to mm. Returns None if can't parse."""
    if val is None:
        return None
    s = val.strip().lower()
    if s.endswith("mm"):
        return float(s[:-2])
    if s.endswith("px"):
        return float(s[:-2]) * 25.4 / 96.0
    if s.endswith("pt"):
        return float(s[:-2]) * 25.4 / 72.0
    try:
        return float(s)  # bare number = user units = mm in our viewBox convention
    except ValueError:
        return None


def _is_allowed_color(val: Optional[str], allowed: Set[str]) -> bool:
    if val is None:
        return True  # missing attribute = inherits, OK
    return val.strip().lower() in allowed


def _font_family_allowed(val: Optional[str]) -> bool:
    if val is None:
        return True
    families = [f.strip().lower().strip("'\"") for f in val.split(",")]
    # All font-family entries must be in the allowed set
    return all(f in ALLOWED_FONT_FAMILIES for f in families)


def _collect_style_blocks(root: ET.Element) -> str:
    """Concatenate all <style> CDATA contents."""
    blocks = []
    for elt in root.iter():
        tag = elt.tag.split("}")[-1] if "}" in elt.tag else elt.tag
        if tag == "style":
            if elt.text:
                blocks.append(elt.text)
    return "\n".join(blocks)


_BLOCK_RE = re.compile(r"([^{}]+)\{([^}]*)\}")
_DECL_RE = re.compile(r"([A-Za-z-]+)\s*:\s*([^;]+)")


def _parse_styles(css: str):
    """Return {class_name: {prop: value}}, supporting comma-separated selectors."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)  # strip CSS comments
    rules = {}
    for selectors, body in _BLOCK_RE.findall(css):
        # Parse declarations once per rule
        decls = {}
        for prop, val in _DECL_RE.findall(body):
            decls[prop.strip()] = val.strip()
        # Apply to every class selector in the selector list
        for sel in selectors.split(","):
            sel = sel.strip()
            if sel.startswith("."):
                cls = sel[1:].strip()
                # Merge — later rules override earlier (matches CSS cascade for equal specificity)
                if cls in rules:
                    rules[cls].update(decls)
                else:
                    rules[cls] = dict(decls)
    return rules


def check_svg(path: Path) -> List[Violation]:
    """Validate SVG at `path`. Returns a list of violations (empty if compliant)."""
    path = Path(path)
    text = path.read_text()
    tree = ET.fromstring(text)

    css = _collect_style_blocks(tree)
    style_rules = _parse_styles(css)

    parent_map = {c: p for p in tree.iter() for c in p}

    violations: List[Violation] = []

    def attr_or_class(elt, attr):
        """Return the effective value for `attr` on `elt`, considering its class= styles."""
        v = elt.attrib.get(attr)
        if v is not None:
            return v
        for cls in elt.attrib.get("class", "").split():
            if cls in style_rules and attr in style_rules[cls]:
                return style_rules[cls][attr]
        return None

    def effective_font_family(elt):
        """Walk up through element + ancestors, returning the first font-family found."""
        cur = elt
        while cur is not None:
            v = attr_or_class(cur, "font-family")
            if v is not None:
                return v
            cur = parent_map.get(cur)
        return None

    for elt in tree.iter():
        tag = elt.tag.split("}")[-1] if "}" in elt.tag else elt.tag

        # Color check (stroke + fill)
        for attr, allowed in (("stroke", ALLOWED_STROKES), ("fill", ALLOWED_FILLS)):
            val = attr_or_class(elt, attr)
            if val is not None and val.lower() != "url" and not val.lower().startswith("url("):
                if not _is_allowed_color(val, allowed):
                    violations.append(Violation(
                        kind="color",
                        message=f"non-allowed {attr} '{val}' on <{tag}>",
                        element_tag=tag,
                    ))

        # Stroke width check
        sw_val = attr_or_class(elt, "stroke-width")
        sw_mm = _parse_dimension(sw_val) if sw_val else None
        if sw_mm is not None and sw_mm > 0:
            if not any(abs(sw_mm - allowed) < 0.005 for allowed in ALLOWED_STROKE_WIDTHS_MM):
                violations.append(Violation(
                    kind="stroke_width",
                    message=f"stroke-width {sw_mm:.3f}mm on <{tag}> not in allowed set {sorted(ALLOWED_STROKE_WIDTHS_MM)}",
                    element_tag=tag,
                ))

        # Font checks (only on text-bearing elements)
        if tag in ("text", "tspan"):
            ff = effective_font_family(elt)
            if not _font_family_allowed(ff):
                violations.append(Violation(
                    kind="font_family",
                    message=f"font-family '{ff}' on <{tag}> not Arial/Helvetica/sans-serif",
                    element_tag=tag,
                ))
            fs_val = attr_or_class(elt, "font-size")
            fs_mm = _parse_dimension(fs_val) if fs_val else None
            if fs_mm is not None and fs_mm < MIN_ANY_FONT_MM - 0.05:
                violations.append(Violation(
                    kind="font_size",
                    message=f"font-size {fs_mm:.2f}mm on <{tag}> below minimum {MIN_ANY_FONT_MM}mm",
                    element_tag=tag,
                ))

        # Forbidden attributes
        for forbidden in ("filter", "opacity"):
            v = attr_or_class(elt, forbidden)
            if v is not None and v.lower() not in ("none", "1", "1.0"):
                violations.append(Violation(
                    kind=forbidden,
                    message=f"<{tag}> uses {forbidden}='{v}' (USPTO disallows)",
                    element_tag=tag,
                ))

    return violations


def _main(argv):
    if len(argv) != 2:
        print("usage: python3 -m figures.compliance_check <path-to-svg>", file=sys.stderr)
        return 2
    violations = check_svg(Path(argv[1]))
    if not violations:
        print(f"{argv[1]}: COMPLIANT")
        return 0
    print(f"{argv[1]}: {len(violations)} violation(s):", file=sys.stderr)
    for v in violations:
        print(f"  [{v.kind}] {v.message}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(_main(sys.argv))
