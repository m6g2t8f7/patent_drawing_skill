"""1:1 technical isometric projection helpers.

Convention: 3D coordinates (x, y, z) with +z up, +x toward viewer-right,
+y away into back. Projection preserves unit lengths along all three
axes (so a 1mm 3D edge maps to 1mm screen length).

  proj(x, y, z) = ( OX + (x - y) * cos30,
                    OY + (x + y) * sin30 - z )

Where (OX, OY) is the canvas origin and SVG y is inverted (positive = down).
"""
from __future__ import annotations

import math
from typing import Tuple

COS30 = math.cos(math.radians(30))   # 0.8660254...
SIN30 = 0.5

# A circle of radius R in the XY plane projects to an ellipse with
# semi-axes (R * sqrt(1.5), R * sqrt(0.5)) — horizontal larger, vertical smaller.
ELL_RX = math.sqrt(1.5)              # 1.2247...
ELL_RY = math.sqrt(0.5)              # 0.7071...

# Sphere silhouette radius factor: matches horizontal extent of equatorial ellipse.
SPH_K = math.sqrt(1.5)


def proj(x: float, y: float, z: float, ox: float = 0.0, oy: float = 0.0) -> Tuple[float, float]:
    """Project a 3D point to 2D SVG coordinates (mm). SVG y is positive-downward."""
    return (ox + (x - y) * COS30, oy + (x + y) * SIN30 - z)


def ellipse_axes(radius: float) -> Tuple[float, float]:
    """Semi-axes (rx, ry) of the iso projection of a circle of given radius
    lying in the XY plane (constant z)."""
    return (radius * ELL_RX, radius * ELL_RY)


def sphere_silhouette_radius(radius: float) -> float:
    """Screen-space radius of the silhouette of a sphere of given 3D radius."""
    return radius * SPH_K
