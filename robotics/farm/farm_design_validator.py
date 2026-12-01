"""Validate bounded farm support design inputs without actuating equipment."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any


def validate_spec(path: str | Path) -> dict[str, Any]:
    source = Path(path).expanduser()
    if source.is_symlink() or not source.is_file():
        raise ValueError("Farm specification is missing or is a symlink.")
    try:
        spec = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError("Farm specification could not be read.") from error
    if (
        not isinstance(spec, dict)
        or spec.get("project_id") != "T-FARM-001"
        or spec.get("status") != "PARAMETRIC_DRAFT_NOT_LOAD_RATED"
        or spec.get("physical_actions")
        != "BLOCKED_PENDING_MACHINE_PROFILE_SIMULATION_AND_APPROVAL"
    ):
        raise ValueError("Farm specification status or scope is invalid.")
    targets = spec.get("design_targets")
    if not isinstance(targets, dict):
        raise ValueError("Farm design targets are missing.")
    checks = {
        "load_target_kg": (0.1, 4.0),
        "vertical_support_interval_mm": (100.0, 600.0),
        "base_width_mm": (30.0, 100.0),
        "base_depth_mm": (30.0, 100.0),
        "prototype_height_mm": (150.0, 1800.0),
    }
    for name, bounds in checks.items():
        value = targets.get(name)
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or not bounds[0] <= value <= bounds[1]
        ):
            raise ValueError(f"{name} is outside the prototype limits.")
    gates = spec.get("validation_gates")
    blocked = spec.get("blocked_claims")
    required = spec.get("required_machine_profile_fields")
    if (
        not isinstance(gates, list)
        or len(gates) < 8
        or not isinstance(blocked, list)
        or "supports 2-4 kg" not in blocked
        or not isinstance(required, list)
        or "printer_model" not in required
        or "firmware" not in required
    ):
        raise ValueError("Farm validation gates or blocked claims are incomplete.")
    selected_material = spec.get("selected_material")
    readiness = spec.get("printer_readiness")
    if (
        not isinstance(selected_material, dict)
        or selected_material.get("candidate") != "PETG"
        or selected_material.get("use_scope")
        != "INDOOR_DIMENSIONAL_FIT_AND_SLICER_REVIEW_ONLY"
        or not isinstance(readiness, dict)
        or readiness.get("printer_model") != "Felix Single"
        or readiness.get("gcode_export_allowed") is not False
    ):
        raise ValueError("Selected material or printer readiness is invalid.")
    return spec


def progress_report(path: str | Path) -> dict[str, object]:
    spec = validate_spec(path)
    return {
        "project_id": spec["project_id"],
        "status": spec["status"],
        "design_source_present": True,
        "load_rating_proven": False,
        "machine_profile_proven": False,
        "slicer_preview_proven": False,
        "physical_print_proven": False,
        "field_result_proven": False,
        "selected_material": spec["selected_material"]["candidate"],
        "gcode_export_allowed": False,
        "next_required_gate": "Render OpenSCAD and provide the exact printer/material profile.",
    }
