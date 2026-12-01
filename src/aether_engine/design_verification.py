"""Bounded OpenSCAD render and STL evidence verification for Darma."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

MAX_STL_BYTES = 128 * 1024 * 1024


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _bounded_file(path: Path, label: str) -> None:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"{label} must be an existing non-symlink file.")
    if path.stat().st_size > MAX_STL_BYTES:
        raise ValueError(f"{label} exceeds the 128 MiB limit.")


def _stl_statistics(path: Path) -> dict[str, object]:
    _bounded_file(path, "STL output")
    data = path.read_bytes()
    if len(data) >= 84:
        declared = struct.unpack_from("<I", data, 80)[0]
        expected = 84 + declared * 50
        if expected == len(data):
            vertices: list[tuple[float, float, float]] = []
            degenerate = 0
            offset = 84
            edge_counts: dict[
                tuple[
                    tuple[float, float, float],
                    tuple[float, float, float],
                ],
                int,
            ] = {}
            for _ in range(declared):
                normal = struct.unpack_from("<3f", data, offset)
                triangle = [
                    struct.unpack_from("<3f", data, offset + 12 + index * 12)
                    for index in range(3)
                ]
                if (
                    any(not math.isfinite(value) for value in normal)
                    or any(
                        not math.isfinite(value)
                        for vertex in triangle
                        for value in vertex
                    )
                ):
                    raise ValueError("STL contains non-finite coordinates.")
                if len(set(tuple(vertex) for vertex in triangle)) != 3:
                    degenerate += 1
                for left, right in (
                    (triangle[0], triangle[1]),
                    (triangle[1], triangle[2]),
                    (triangle[2], triangle[0]),
                ):
                    edge = tuple(sorted((tuple(left), tuple(right))))
                    edge_counts[edge] = edge_counts.get(edge, 0) + 1
                vertices.extend(triangle)
                offset += 50
            if not vertices:
                raise ValueError("STL contains no vertices.")
            return {
                "format": "binary",
                "triangle_count": declared,
                "degenerate_triangle_count": degenerate,
                "edge_manifold": all(count == 2 for count in edge_counts.values()),
                "bounds_min_mm": [
                    min(vertex[index] for vertex in vertices) for index in range(3)
                ],
                "bounds_max_mm": [
                    max(vertex[index] for vertex in vertices) for index in range(3)
                ],
            }
    try:
        text = data.decode("ascii")
    except UnicodeDecodeError as error:
        raise ValueError("STL is neither supported binary nor ASCII text.") from error
    vertices = []
    for line in text.splitlines():
        parts = line.strip().split()
        if parts and parts[0].casefold() == "vertex" and len(parts) == 4:
            try:
                vertex = tuple(float(value) for value in parts[1:])
            except ValueError as error:
                raise ValueError("ASCII STL vertex is invalid.") from error
            if any(not math.isfinite(value) for value in vertex):
                raise ValueError("ASCII STL contains non-finite coordinates.")
            vertices.append(vertex)
    if not vertices or len(vertices) % 3:
        raise ValueError("ASCII STL vertices are incomplete.")
    return {
        "format": "ascii",
        "triangle_count": len(vertices) // 3,
        "degenerate_triangle_count": sum(
            len(set(vertices[offset : offset + 3])) != 3
            for offset in range(0, len(vertices), 3)
        ),
        "edge_manifold": False,
        "bounds_min_mm": [
            min(vertex[index] for vertex in vertices) for index in range(3)
        ],
        "bounds_max_mm": [
            max(vertex[index] for vertex in vertices) for index in range(3)
        ],
    }


def render_and_verify(
    openscad: str | Path,
    source: str | Path,
    specification: str | Path,
    output: str | Path,
    report: str | Path,
) -> dict[str, Any]:
    executable = Path(openscad).expanduser()
    source_path = Path(source).expanduser()
    spec_path = Path(specification).expanduser()
    stl_path = Path(output).expanduser()
    report_path = Path(report).expanduser()
    if not executable.is_file() or executable.is_symlink():
        raise ValueError("OpenSCAD executable is missing or is a symlink.")
    _bounded_file(source_path, "OpenSCAD source")
    _bounded_file(spec_path, "Specification")
    for destination in (stl_path, report_path):
        if destination.exists() or destination.is_symlink():
            raise FileExistsError(
                f"Refusing to overwrite verification output: {destination}"
            )
    stl_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError("Specification JSON is invalid.") from error
    try:
        result = subprocess.run(
            [str(executable), "-o", str(stl_path), str(source_path)],
            check=False,
            capture_output=True,
            text=True,
            timeout=180,
        )
    except OSError as error:
        if getattr(error, "errno", None) == 86:
            raise RuntimeError(
                "OpenSCAD executable architecture is incompatible with this host. "
                "Use an Apple-silicon-compatible build on arm64 macOS."
            ) from error
        raise
    if result.returncode != 0 or not stl_path.is_file():
        stl_path.unlink(missing_ok=True)
        raise RuntimeError(
            "OpenSCAD render failed: "
            + (result.stderr or result.stdout)[-2000:].strip()
        )
    mesh = _stl_statistics(stl_path)
    targets = spec.get("design_targets")
    if not isinstance(targets, dict):
        stl_path.unlink(missing_ok=True)
        raise ValueError("Specification design targets are missing.")
    dimensions = [
        maximum - minimum
        for minimum, maximum in zip(
            mesh["bounds_min_mm"], mesh["bounds_max_mm"], strict=True
        )
    ]
    expected = (
        float(targets["base_width_mm"]),
        float(targets["base_depth_mm"]),
        float(targets["prototype_height_mm"]),
    )
    tolerance = 1e-2
    ordered_dimensions = sorted(dimensions[:2])
    ordered_expected = sorted(expected[:2])
    dimensions_match = (
        all(
            abs(actual - wanted) <= tolerance
            for actual, wanted in zip(
                ordered_dimensions, ordered_expected, strict=True
            )
        )
        and abs(dimensions[2] - expected[2]) <= tolerance
    )
    report_payload = {
        "scope": "OPENSCAD_GEOMETRY_VERIFICATION_NOT_PHYSICAL_PROOF",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "project_id": spec.get("project_id"),
        "source_path": str(source_path),
        "source_sha256": _sha256(source_path),
        "stl_path": str(stl_path),
        "stl_sha256": _sha256(stl_path),
        "spec_sha256": _sha256(spec_path),
        "mesh": mesh,
        "dimensions_mm": dimensions,
        "expected_dimensions_mm": list(expected),
        "dimensions_match": dimensions_match,
        "mesh_closed_claim": mesh["edge_manifold"],
        "verification_status": (
            "GEOMETRY_VERIFIED"
            if dimensions_match
            and mesh["degenerate_triangle_count"] == 0
            and mesh["triangle_count"] > 0
            and mesh["edge_manifold"]
            else "GEOMETRY_NOT_VERIFIED"
        ),
        "physical_print_verified": False,
        "machine_profile_verified": False,
        "limitations": [
            "Geometry verification does not establish slicer compatibility or printability.",
            "No load, UV, root, material, controller, or field result is measured.",
            "OpenSCAD output is not a printer start or upload command.",
        ],
    }
    report_path.write_text(
        json.dumps(report_payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    report_path.chmod(0o600)
    return report_payload


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Render and verify an OpenSCAD farm prototype."
    )
    parser.add_argument("--openscad", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--specification", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        report = render_and_verify(
            args.openscad,
            args.source,
            args.specification,
            args.output,
            args.report,
        )
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"Design verification failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
