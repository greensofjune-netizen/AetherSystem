import json
import struct
from pathlib import Path

from aether_engine.design_verification import _stl_statistics, render_and_verify


def cube_stl(path: Path) -> None:
    vertices = [
        (0.0, 0.0, 0.0), (50.0, 0.0, 0.0),
        (50.0, 50.0, 0.0), (0.0, 50.0, 0.0),
        (0.0, 0.0, 600.0), (50.0, 0.0, 600.0),
        (50.0, 50.0, 600.0), (0.0, 50.0, 600.0),
    ]
    faces = [
        (0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7),
        (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5),
        (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7),
    ]
    path.write_bytes(
        b"\0" * 80
        + struct.pack("<I", len(faces))
        + b"".join(
            struct.pack(
                "<12fH",
                0.0, 0.0, 0.0,
                *(component for point in (vertices[a], vertices[b], vertices[c])
                  for component in point),
                0,
            )
            for a, b, c in faces
        )
    )


def test_binary_stl_reports_closed_geometry_and_bounds(tmp_path):
    path = tmp_path / "cube.stl"
    cube_stl(path)

    stats = _stl_statistics(path)

    assert stats["format"] == "binary"
    assert stats["triangle_count"] == 12
    assert stats["degenerate_triangle_count"] == 0
    assert stats["edge_manifold"] is True
    assert stats["bounds_min_mm"] == [0.0, 0.0, 0.0]
    assert stats["bounds_max_mm"] == [50.0, 50.0, 600.0]


def test_openscad_render_reports_hashes_and_geometry(monkeypatch, tmp_path):
    executable = tmp_path / "openscad"
    executable.write_text("#!/bin/sh\n")
    source = tmp_path / "model.scad"
    source.write_text("cube([50,50,600]);")
    specification = tmp_path / "spec.json"
    specification.write_text(json.dumps({
        "project_id": "T-FARM-001",
        "design_targets": {
            "base_width_mm": 50,
            "base_depth_mm": 50,
            "prototype_height_mm": 600,
        },
    }))
    output = tmp_path / "model.stl"
    report_path = tmp_path / "report.json"

    def fake_run(command, **kwargs):
        assert command == [str(executable), "-o", str(output), str(source)]
        cube_stl(output)
        return type("Result", (), {
            "returncode": 0, "stdout": "", "stderr": ""
        })()

    monkeypatch.setattr(
        "aether_engine.design_verification.subprocess.run", fake_run
    )

    report = render_and_verify(
        executable, source, specification, output, report_path
    )

    assert report["verification_status"] == "GEOMETRY_VERIFIED"
    assert report["dimensions_mm"] == [50.0, 50.0, 600.0]
    assert report["dimensions_match"] is True
    assert len(report["source_sha256"]) == 64
    assert len(report["stl_sha256"]) == 64
    assert report["physical_print_verified"] is False
    assert report["machine_profile_verified"] is False
    assert json.loads(report_path.read_text()) == report


def test_t_farm_pilot_protocol_covers_four_steps_without_claiming_proof():
    protocol = json.loads(
        (
            Path(__file__).resolve().parents[1]
            / "robotics/farm/T-FARM-001-pilot-protocol.json"
        ).read_text(encoding="utf-8")
    )

    assert protocol["protocol_status"] == "READY_FOR_HUMAN_REVIEW_NOT_RUN"
    assert protocol["evidence_class"] == "PROTOCOL_ONLY_NO_PHYSICAL_EVIDENCE"
    assert [stage["stage_id"] for stage in protocol["stages"]] == [
        "prototype_baseline",
        "staged_static_load",
        "deflection_and_residual_deformation",
        "watering_exposure",
    ]
    assert protocol["stages"][1]["planned_load_steps_kg"][-1] == 4.0
    assert all(stage["status"] == "NOT_RUN" for stage in protocol["stages"])
    assert protocol["overall_result"]["supports_2_to_4_kg_claim_allowed"] is False
    assert protocol["overall_result"]["uv_resistance_claim_allowed"] is False
    assert protocol["overall_result"]["root_safety_claim_allowed"] is False
    assert protocol["overall_result"]["field_safety_claim_allowed"] is False
    assert protocol["overall_result"]["certification_claim_allowed"] is False
