"""Bounded software fabrication: STL solids and G-code, verified in closed form.

The engine generates parametric STL meshes, parses and audits binary STL, and
emits perimeter G-code -- all as pure mathematics verified against exact
closed forms (a box's volume is width*depth*height; an n-segment cylinder
mesh's volume is the exact prism-polygon formula; every extruded millimetre
of G-code is re-parsed and checked against the geometry that produced it).
Nothing in this module opens a printer connection, serial port, or network
socket: emitting motion to hardware is PHYSICAL_ACTUATION under the autonomy
policy and remains gated behind explicit human approval and verified
interlocks (see ROBOTICS_INTERLOCK.md).
"""

from __future__ import annotations

import re
import struct
from collections.abc import Sequence
from math import cos, isfinite, pi, sin, sqrt
from typing import Any

MAX_STL_BYTES = 8_000_000
MAX_TRIANGLES = 100_000
FILAMENT_DIAMETER_MM = 1.75

FABRICATION_NOTE = (
    "Software fabrication only: files and mathematics, never a printer "
    "connection. Physical printing is a gated physical action."
)


def _require_dimension(name: str, value: object, low: float, high: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number.")
    number = float(value)
    if not isfinite(number) or not low <= number <= high:
        raise ValueError(f"{name} must be between {low} and {high}.")
    return number


def _pack_triangles(
    triangles: Sequence[tuple[tuple[float, float, float], ...]],
) -> bytes:
    header = b"Aether software fabrication; no printer connection.".ljust(80)
    chunks = [header[:80], struct.pack("<I", len(triangles))]
    for vertices in triangles:
        edge_a = tuple(vertices[1][i] - vertices[0][i] for i in range(3))
        edge_b = tuple(vertices[2][i] - vertices[0][i] for i in range(3))
        normal = (
            edge_a[1] * edge_b[2] - edge_a[2] * edge_b[1],
            edge_a[2] * edge_b[0] - edge_a[0] * edge_b[2],
            edge_a[0] * edge_b[1] - edge_a[1] * edge_b[0],
        )
        length = sqrt(sum(component**2 for component in normal)) or 1.0
        chunks.append(
            struct.pack(
                "<12fH",
                *(component / length for component in normal),
                *vertices[0], *vertices[1], *vertices[2],
                0,
            )
        )
    return b"".join(chunks)


def generate_box_stl(
    width_mm: float, depth_mm: float, height_mm: float
) -> dict[str, Any]:
    """Generate a watertight box mesh and verify it against exact geometry."""
    w = _require_dimension("width_mm", width_mm, 0.1, 1000.0)
    d = _require_dimension("depth_mm", depth_mm, 0.1, 1000.0)
    h = _require_dimension("height_mm", height_mm, 0.1, 1000.0)

    corners = [
        (x, y, z)
        for z in (0.0, h)
        for y in (0.0, d)
        for x in (0.0, w)
    ]
    quads = (
        (0, 2, 3, 1), (4, 5, 7, 6),  # bottom (down), top (up)
        (0, 1, 5, 4), (2, 6, 7, 3),  # front, back
        (0, 4, 6, 2), (1, 3, 7, 5),  # left, right
    )
    triangles = []
    for a, b, c, e in quads:
        triangles.append((corners[a], corners[b], corners[c]))
        triangles.append((corners[a], corners[c], corners[e]))
    payload = _pack_triangles(triangles)

    audit = parse_stl(payload)
    expected_volume = w * d * h
    expected_area = 2 * (w * d + w * h + d * h)
    volume_error = abs(audit["volume_mm3"] - expected_volume) / expected_volume
    area_error = abs(audit["surface_area_mm2"] - expected_area) / expected_area

    return {
        "solid": "box",
        "width_mm": w,
        "depth_mm": d,
        "height_mm": h,
        "stl_size_bytes": len(payload),
        "stl_bytes": payload,
        "audit": audit,
        "verification": {
            "analytic_reference": "Exact box volume and surface area",
            "volume_error_fraction": volume_error,
            "surface_area_error_fraction": area_error,
            "watertight": audit["watertight"],
            "passed": volume_error < 1e-9
            and area_error < 1e-9
            and audit["watertight"],
        },
        "note": FABRICATION_NOTE,
    }


def generate_cylinder_stl(
    radius_mm: float, height_mm: float, segments: int = 64
) -> dict[str, Any]:
    """Generate a cylinder mesh and verify the exact prism-polygon volume.

    The n-segment mesh encloses exactly (n/2) * r^2 * sin(2*pi/n) * height,
    which converges to pi*r^2*height; both the exact mesh value and the
    convergence gap are reported.
    """
    r = _require_dimension("radius_mm", radius_mm, 0.1, 500.0)
    h = _require_dimension("height_mm", height_mm, 0.1, 1000.0)
    if type(segments) is not int or not 8 <= segments <= 512:
        raise ValueError("segments must be an integer between 8 and 512.")

    ring = [
        (r * cos(2 * pi * step / segments), r * sin(2 * pi * step / segments))
        for step in range(segments)
    ]
    bottom = [(x, y, 0.0) for x, y in ring]
    top = [(x, y, h) for x, y in ring]
    center_bottom, center_top = (0.0, 0.0, 0.0), (0.0, 0.0, h)
    triangles = []
    for step in range(segments):
        nxt = (step + 1) % segments
        triangles.append((center_bottom, bottom[nxt], bottom[step]))
        triangles.append((center_top, top[step], top[nxt]))
        triangles.append((bottom[step], bottom[nxt], top[nxt]))
        triangles.append((bottom[step], top[nxt], top[step]))
    payload = _pack_triangles(triangles)

    audit = parse_stl(payload)
    mesh_volume_exact = 0.5 * segments * r * r * sin(2 * pi / segments) * h
    smooth_volume = pi * r * r * h
    volume_error = abs(audit["volume_mm3"] - mesh_volume_exact) / mesh_volume_exact

    return {
        "solid": "cylinder",
        "radius_mm": r,
        "height_mm": h,
        "segments": segments,
        "stl_size_bytes": len(payload),
        "stl_bytes": payload,
        "audit": audit,
        "verification": {
            "analytic_reference": (
                "Exact prism-polygon volume (n/2)r^2 sin(2*pi/n)h for the mesh; "
                "pi r^2 h is its smooth limit."
            ),
            "mesh_volume_exact_mm3": mesh_volume_exact,
            "smooth_volume_mm3": smooth_volume,
            "volume_error_fraction": volume_error,
            "smooth_gap_fraction": (smooth_volume - mesh_volume_exact)
            / smooth_volume,
            "watertight": audit["watertight"],
            # STL stores float32 vertices, so trigonometric coordinates carry
            # ~1e-7 relative rounding; the tolerance states that honestly.
            "passed": volume_error < 1e-5 and audit["watertight"],
        },
        "note": FABRICATION_NOTE,
    }


def parse_stl(payload: bytes) -> dict[str, Any]:
    """Parse binary STL and audit it: counts, bounds, volume, area, watertight."""
    if not isinstance(payload, (bytes, bytearray)):
        raise ValueError("STL payload must be bytes.")
    if len(payload) > MAX_STL_BYTES:
        raise ValueError(f"STL exceeds {MAX_STL_BYTES} bytes.")
    if len(payload) < 84:
        raise ValueError("STL is too small to contain a binary header.")
    (count,) = struct.unpack_from("<I", payload, 80)
    if count > MAX_TRIANGLES:
        raise ValueError(f"STL exceeds {MAX_TRIANGLES} triangles.")
    if len(payload) != 84 + count * 50:
        raise ValueError("STL length does not match its triangle count.")

    volume_sum = 0.0
    area_sum = 0.0
    bounds = [float("inf")] * 3 + [float("-inf")] * 3
    edges: dict[tuple[tuple[float, ...], tuple[float, ...]], int] = {}
    for index in range(count):
        values = struct.unpack_from("<12f", payload, 84 + index * 50)
        v0, v1, v2 = values[3:6], values[6:9], values[9:12]
        for vertex in (v0, v1, v2):
            for axis in range(3):
                bounds[axis] = min(bounds[axis], vertex[axis])
                bounds[3 + axis] = max(bounds[3 + axis], vertex[axis])
        cross = (
            (v1[1] - v0[1]) * (v2[2] - v0[2]) - (v1[2] - v0[2]) * (v2[1] - v0[1]),
            (v1[2] - v0[2]) * (v2[0] - v0[0]) - (v1[0] - v0[0]) * (v2[2] - v0[2]),
            (v1[0] - v0[0]) * (v2[1] - v0[1]) - (v1[1] - v0[1]) * (v2[0] - v0[0]),
        )
        area_sum += 0.5 * sqrt(sum(component**2 for component in cross))
        volume_sum += (
            v0[0] * (v1[1] * v2[2] - v1[2] * v2[1])
            - v0[1] * (v1[0] * v2[2] - v1[2] * v2[0])
            + v0[2] * (v1[0] * v2[1] - v1[1] * v2[0])
        ) / 6.0
        rounded = [tuple(round(c, 6) for c in vertex) for vertex in (v0, v1, v2)]
        for start, end in ((0, 1), (1, 2), (2, 0)):
            first, second = sorted((rounded[start], rounded[end]))
            edge = (first, second)
            edges[edge] = edges.get(edge, 0) + 1

    watertight = count > 0 and all(uses == 2 for uses in edges.values())
    return {
        "triangle_count": count,
        "volume_mm3": abs(volume_sum),
        "surface_area_mm2": area_sum,
        "bounding_box_mm": {
            "min": bounds[:3],
            "max": bounds[3:],
        },
        "watertight": watertight,
        "note": FABRICATION_NOTE,
    }


_GCODE_MOVE = re.compile(
    r"^G1 X(?P<x>-?\d+\.\d+) Y(?P<y>-?\d+\.\d+) E(?P<e>-?\d+\.\d+)$"
)


def generate_box_gcode(
    width_mm: float,
    depth_mm: float,
    height_mm: float,
    *,
    layer_height_mm: float = 0.2,
    line_width_mm: float = 0.4,
) -> dict[str, Any]:
    """Emit perimeter G-code for a box and verify it against exact totals.

    Every emitted move is parsed back out of the generated G-code and the
    recovered path length and extrusion are compared with the closed-form
    totals. The file ends without any start-print or temperature commands:
    it is geometry, not an instruction to hardware.
    """
    w = _require_dimension("width_mm", width_mm, 1.0, 300.0)
    d = _require_dimension("depth_mm", depth_mm, 1.0, 300.0)
    h = _require_dimension("height_mm", height_mm, 0.2, 300.0)
    layer = _require_dimension("layer_height_mm", layer_height_mm, 0.05, 1.0)
    line = _require_dimension("line_width_mm", line_width_mm, 0.1, 1.2)
    layers = round(h / layer)
    if layers < 1 or abs(layers * layer - h) > 1e-9:
        raise ValueError("height_mm must be an exact multiple of layer_height_mm.")

    filament_area = pi * (FILAMENT_DIAMETER_MM / 2) ** 2
    extrusion_per_mm = line * layer / filament_area
    lines = [
        "; Aether software fabrication output",
        "; Perimeter path only; no temperatures, homing, or start commands.",
        "; Review before any physical use; printing is a gated physical action.",
        "G90 ; absolute coordinates",
        "G92 E0 ; zero extruder",
    ]
    extrusion = 0.0
    for index in range(layers):
        z = (index + 1) * layer
        lines.append(f"G0 X0.000 Y0.000 Z{z:.3f}")
        for x, y, segment in (
            (w, 0.0, w), (w, d, d), (0.0, d, w), (0.0, 0.0, d)
        ):
            extrusion += segment * extrusion_per_mm
            lines.append(f"G1 X{x:.3f} Y{y:.3f} E{extrusion:.5f}")
    gcode = "\n".join(lines) + "\n"

    recovered_length = 0.0
    previous = (0.0, 0.0)
    recovered_extrusion = 0.0
    for row in gcode.splitlines():
        match = _GCODE_MOVE.match(row)
        if match:
            x, y = float(match["x"]), float(match["y"])
            recovered_length += sqrt(
                (x - previous[0]) ** 2 + (y - previous[1]) ** 2
            )
            recovered_extrusion = float(match["e"])
            previous = (x, y)
        elif row.startswith("G0 "):
            previous = (0.0, 0.0)

    expected_length = layers * 2 * (w + d)
    expected_extrusion = expected_length * extrusion_per_mm
    length_error = abs(recovered_length - expected_length) / expected_length
    extrusion_error = abs(recovered_extrusion - expected_extrusion) / expected_extrusion

    return {
        "solid": "box perimeter",
        "layers": layers,
        "gcode": gcode,
        "path_length_mm": expected_length,
        "filament_extrusion_mm": expected_extrusion,
        "verification": {
            "analytic_reference": (
                "Closed-form perimeter totals: layers * 2(w+d) path length and "
                "its extrusion at line_width * layer_height / filament area."
            ),
            "recovered_path_length_mm": recovered_length,
            "path_length_error_fraction": length_error,
            "extrusion_error_fraction": extrusion_error,
            "passed": length_error < 1e-6 and extrusion_error < 1e-4,
        },
        "note": FABRICATION_NOTE,
    }
