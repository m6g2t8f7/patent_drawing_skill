"""Normalize raw D2 / Mermaid SVG output for USPTO compliance.

Run as module:
    python3 -m figures.inkscape_cleanup raw.svg cleaned.svg "FIG. 1" "1/6"

Performs (per spec §9):
    1. Strip non-allowed fills (replace with "none").
    2. Force all strokes to #000.
    3. Normalize stroke-widths to nearest allowed value.
    4. Replace font-family with Arial.
    5. Bump font-size to MIN_ANY_FONT_MM if below.
    6. Strip filter / opacity / gradient attributes (and inline style equivalents).
    7. Strip <style> CSS blocks and class= attributes (so removed CSS can't haunt us).
    8. Add figure label + sheet number text overlays.
"""
from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List

# Local import: assumes compliance_check.py is in the same directory as this
# file (or that the scripts directory is on PYTHONPATH).
from compliance_check import (
    ALLOWED_STROKE_WIDTHS_MM,
    MIN_ANY_FONT_MM,
    _parse_dimension,
)


SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)

# Stroke widths we consider "USPTO compliant" for width snapping. Keep this
# narrow even though compliance_check tolerates 0.3mm — that tolerance is a
# legacy pattern-block escape hatch, not a target for new output.
_SNAP_STROKE_WIDTHS_MM = sorted(ALLOWED_STROKE_WIDTHS_MM - {0.3})

_ALLOWED_FILL_LITERALS = {"none", "white", "#fff", "#ffffff", "#000", "#000000", "black"}


def _nearest_allowed_stroke(width_mm: float) -> float:
    return min(_SNAP_STROKE_WIDTHS_MM, key=lambda w: abs(w - width_mm))


def _local_tag(elt: ET.Element) -> str:
    return elt.tag.split("}")[-1] if "}" in elt.tag else elt.tag


def _parse_inline_style(style: str) -> Dict[str, str]:
    """Parse an SVG `style="prop: val; prop2: val2"` attribute into a dict.

    Limitation: splits on `;` naively. Values containing literal semicolons
    (e.g. quoted font names like `font-family: "weird;name"`) will be
    truncated. D2/Mermaid output does not exercise this case in practice;
    the failure is documented rather than handled.
    """
    result: Dict[str, str] = {}
    for decl in style.split(";"):
        if ":" not in decl:
            continue
        k, _, v = decl.partition(":")
        k = k.strip()
        v = v.strip()
        if k:
            result[k] = v
    return result


def _format_inline_style(props: Dict[str, str]) -> str:
    return "; ".join(f"{k}: {v}" for k, v in props.items())


def _normalize_color_value(attr: str, value: str) -> str:
    """Return the normalized fill/stroke replacement for a raw value.

    For `stroke`: "none" is a valid SVG value but the compliance checker rejects
    it (only #000/black/#000000 are listed); callers should remove rather than
    write `stroke="none"`. For convenience this fn keeps the input intact when
    it sees "none" — _strip_inline_color drops the attribute itself.
    """
    v = value.strip().lower()
    if v.startswith("url("):
        return value  # leave gradient/pattern refs untouched
    if v == "none":
        return "none"
    if attr == "fill":
        if v in _ALLOWED_FILL_LITERALS:
            if v in ("white", "#fff", "#ffffff"):
                return "#fff"
            if v in ("black", "#000", "#000000"):
                return "#000"
            return value
        return "none"
    # stroke
    if v in ("#000", "#000000", "black"):
        return "#000"
    return "#000"


def _normalize_stroke_width_value(value: str) -> str:
    mm = _parse_dimension(value)
    if mm is None or mm <= 0:
        return value
    return f"{_nearest_allowed_stroke(mm):.3f}"


def _normalize_font_size_value(value: str) -> str:
    mm = _parse_dimension(value)
    if mm is None:
        return value
    if mm < MIN_ANY_FONT_MM:
        return f"{MIN_ANY_FONT_MM}"
    # Strip px/pt suffix in favor of bare-mm so compliance check sees consistent units
    return f"{mm:.3f}"


def _scrub_inline_style(elt: ET.Element) -> None:
    """Apply the same normalization rules to props inside a `style=` attribute."""
    if "style" not in elt.attrib:
        return
    props = _parse_inline_style(elt.attrib["style"])
    if not props:
        del elt.attrib["style"]
        return

    tag = elt.tag.split("}")[-1] if "}" in elt.tag else elt.tag
    is_text = tag in ("text", "tspan")

    # Drop forbidden visual props outright
    for forbidden in ("filter", "opacity", "mix-blend-mode"):
        props.pop(forbidden, None)

    if "fill" in props:
        if is_text:
            # Text must render visibly black; force any non-black fill to #000
            v = props["fill"].strip().lower()
            if v not in ("#000", "#000000", "black"):
                props["fill"] = "#000"
            else:
                props["fill"] = _normalize_color_value("fill", props["fill"])
        else:
            props["fill"] = _normalize_color_value("fill", props["fill"])
    elif is_text:
        # Text element with no fill in inline style — force visible black
        props["fill"] = "#000"
    if "stroke" in props:
        new = _normalize_color_value("stroke", props["stroke"])
        if new == "none":
            del props["stroke"]
        else:
            props["stroke"] = new
    if "stroke-width" in props:
        props["stroke-width"] = _normalize_stroke_width_value(props["stroke-width"])
    if "font-family" in props:
        props["font-family"] = "Arial, Helvetica, sans-serif"
    if "font-size" in props:
        props["font-size"] = _normalize_font_size_value(props["font-size"])

    if props:
        elt.attrib["style"] = _format_inline_style(props)
    else:
        del elt.attrib["style"]


def _strip_inline_color(elt: ET.Element) -> None:
    """Replace any non-black/non-white fill or stroke with allowed values.

    `stroke="none"` becomes attribute removal — compliance checker only allows
    #000/#000000/black for strokes, but a missing attribute inherits and is OK.

    Text elements (`<text>`/`<tspan>`) are special-cased: their fill must be
    visible black (`#000`), never `none`, otherwise labels render invisibly.
    """
    tag = elt.tag.split("}")[-1] if "}" in elt.tag else elt.tag
    is_text = tag in ("text", "tspan")
    if "fill" in elt.attrib:
        v = elt.attrib["fill"].strip().lower()
        if is_text:
            # Text must render visibly black; force any non-black fill to #000
            if v not in ("#000", "#000000", "black"):
                elt.attrib["fill"] = "#000"
        else:
            if v not in ("none", "white", "#fff", "#ffffff"):
                elt.attrib["fill"] = "none"
    elif is_text:
        # Text elements with NO fill attribute — set explicit black so the renderer
        # doesn't fall back to a parent's fill="none" via class/style inheritance
        elt.attrib["fill"] = "#000"
    if "stroke" in elt.attrib:
        new = _normalize_color_value("stroke", elt.attrib["stroke"])
        if new == "none":
            del elt.attrib["stroke"]
        else:
            elt.attrib["stroke"] = new


def _normalize_stroke_width(elt: ET.Element) -> None:
    if "stroke-width" in elt.attrib:
        elt.attrib["stroke-width"] = _normalize_stroke_width_value(elt.attrib["stroke-width"])


def _normalize_font(elt: ET.Element) -> None:
    if "font-family" in elt.attrib:
        elt.attrib["font-family"] = "Arial, Helvetica, sans-serif"
    if "font-size" in elt.attrib:
        elt.attrib["font-size"] = _normalize_font_size_value(elt.attrib["font-size"])


def _strip_disallowed(elt: ET.Element) -> None:
    for forbidden in ("filter", "opacity", "mix-blend-mode"):
        if forbidden in elt.attrib:
            del elt.attrib[forbidden]


def _strip_class_attribute(elt: ET.Element) -> None:
    """Remove `class=` so any leftover CSS rule (or one we didn't see) can't apply."""
    if "class" in elt.attrib:
        del elt.attrib["class"]


def _strip_style_blocks(root: ET.Element) -> None:
    """Remove every <style> element in the tree.

    D2/Mermaid stuff CSS into <style> blocks (sometimes inside <defs>). After
    we strip them, every remaining element must carry its own inline attributes,
    which we've already normalized. <defs> itself is preserved because it may
    hold <symbol>, <marker>, and <pattern> definitions that the rendered
    output depends on.
    """
    # Build a parent map so we can mutate during iteration
    parent_map = {child: parent for parent in root.iter() for child in parent}

    # Snapshot the iteration list so removals don't perturb it
    for elt in list(root.iter()):
        tag = _local_tag(elt)
        if tag == "style":
            parent = parent_map.get(elt)
            if parent is not None:
                parent.remove(elt)


def _add_figure_label(root: ET.Element, label: str, sheet: str) -> None:
    """Append figure label and sheet number text overlays at standard positions."""
    vb_attr = root.attrib.get("viewBox", "0 0 200 260")
    parts = re.split(r"[ ,]+", vb_attr.strip())
    try:
        vb_x, vb_y, vb_w, vb_h = (float(v) for v in parts[:4])
    except (ValueError, IndexError):
        vb_x, vb_y, vb_w, vb_h = 0.0, 0.0, 200.0, 260.0

    # Sheet number: top-center
    t1 = ET.SubElement(root, f"{{{SVG_NS}}}text")
    t1.attrib.update({
        "x": f"{vb_x + vb_w / 2:.2f}", "y": f"{vb_y + 8:.2f}",
        "text-anchor": "middle",
        "font-family": "Arial, Helvetica, sans-serif",
        "font-size": "4.2",
        "fill": "#000",
    })
    t1.text = sheet

    # Figure label: top-center, below sheet number
    t2 = ET.SubElement(root, f"{{{SVG_NS}}}text")
    t2.attrib.update({
        "x": f"{vb_x + vb_w / 2:.2f}", "y": f"{vb_y + 16:.2f}",
        "text-anchor": "middle",
        "font-family": "Arial, Helvetica, sans-serif",
        "font-size": "5.5",
        "font-weight": "bold",
        "fill": "#000",
    })
    t2.text = label


def cleanup_svg(src: Path, dst: Path, figure_label: str, sheet: str) -> None:
    """Read raw SVG at `src`, normalize, and write USPTO-compliant SVG to `dst`."""
    src = Path(src)
    dst = Path(dst)
    tree = ET.parse(src)
    root = tree.getroot()

    _strip_style_blocks(root)
    for elt in root.iter():
        _strip_inline_color(elt)
        _normalize_stroke_width(elt)
        _normalize_font(elt)
        _scrub_inline_style(elt)
        _strip_disallowed(elt)
        _strip_class_attribute(elt)

    _add_figure_label(root, figure_label, sheet)

    tree.write(dst, encoding="utf-8", xml_declaration=True)


def _main(argv: List[str]) -> int:
    if len(argv) != 5:
        print("usage: python3 -m figures.inkscape_cleanup <src.svg> <dst.svg> '<FIG. N>' '<N/M>'",
              file=sys.stderr)
        return 2
    cleanup_svg(Path(argv[1]), Path(argv[2]), argv[3], argv[4])
    return 0


if __name__ == "__main__":
    sys.exit(_main(sys.argv))
