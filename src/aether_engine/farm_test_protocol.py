"""Create and review T-FARM-001 pilot records without scoring physical safety."""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

MAX_RECORD_BYTES = 1_000_000
PROJECT_ID = "T-FARM-001"
STAGE_IDS = (
    "prototype_baseline",
    "staged_static_load",
    "deflection_and_residual_deformation",
    "watering_exposure",
)
LOAD_STEPS_KG = (0.5, 1.0, 2.0, 3.0, 4.0)
BASELINE_TEXT_FIELDS = (
    "specimen_id",
    "printer_model",
    "firmware",
    "material_product_and_lot",
    "material_datasheet_reference",
    "slicer_and_profile",
    "print_orientation",
    "cooling_setting",
    "starting_condition",
    "measurement_tool_and_resolution",
)
BASELINE_NUMBER_FIELDS = {
    "nozzle_diameter_mm": (0.1, 5.0),
    "layer_height_mm": (0.02, 2.0),
    "bed_temperature_c": (0.0, 150.0),
    "nozzle_temperature_c": (0.0, 350.0),
    "measured_height_mm": (0.1, 1800.0),
    "measured_base_width_mm": (0.1, 500.0),
    "measured_base_depth_mm": (0.1, 500.0),
}
BASELINE_FIELDS = {
    *BASELINE_TEXT_FIELDS,
    "printed_at",
    *BASELINE_NUMBER_FIELDS,
    "evidence_references",
}
LOAD_RECORD_FIELDS = {
    "fixture_description_and_review",
    "secondary_catch_description",
    "steps",
}
LOAD_STEP_FIELDS = {
    "load_step_kg",
    "measured_load_kg",
    "load_measurement_tool",
    "dwell_seconds",
    "observed_damage_or_movement",
    "stage_outcome",
    "evidence_references",
}
DEFLECTION_FIELDS = {
    "measurement_reference_points",
    "measurement_tool_and_resolution",
    "unloaded_baseline_mm",
    "loaded_deflection_by_load_step_mm",
    "unload_observation_delay_seconds",
    "residual_deformation_mm",
    "measurement_uncertainty_mm",
    "evidence_references",
}
WATERING_TEXT_FIELDS = (
    "specimen_id",
    "exposure_sequence",
    "drainage_or_pooling_observation",
    "post_exposure_condition",
)
WATERING_NUMBER_FIELDS = {
    "water_volume_ml": (0.001, 1_000_000.0),
    "application_duration_seconds": (0.001, 86_400.0),
    "water_temperature_c": (-10.0, 100.0),
    "drying_interval_hours": (0.0, 8760.0),
}
WATERING_FIELDS = {
    *WATERING_TEXT_FIELDS,
    *WATERING_NUMBER_FIELDS,
    "repeat_measurements_mm",
    "evidence_references",
}


def default_protocol_path() -> Path:
    source_path = (
        Path(__file__).resolve().parents[2]
        / "robotics"
        / "farm"
        / "T-FARM-001-pilot-protocol.json"
    )
    if source_path.is_file():
        return source_path
    return (
        Path(sys.prefix)
        / "share"
        / "aether-engine"
        / "farm"
        / "T-FARM-001-pilot-protocol.json"
    )


def _read_json(path: Path) -> dict[str, Any]:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Input is missing or is a symlink: {path}")
    if path.stat().st_size > MAX_RECORD_BYTES:
        raise ValueError("Input exceeds the 1 MB size limit.")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError(f"Input could not be read as JSON: {path}") from error
    if not isinstance(value, dict):
        raise ValueError("Input JSON must contain an object.")
    return value


def _write_new_json(path: Path, payload: dict[str, Any]) -> None:
    serialized = (
        json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    )
    path = path.expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(serialized)
            stream.flush()
            os.fsync(stream.fileno())
    except OSError:
        path.unlink(missing_ok=True)
        raise


def create_run_record(output_path: str | Path) -> dict[str, str]:
    """Create an independent run record, refusing to overwrite an existing path."""
    protocol = _read_json(default_protocol_path())
    if (
        protocol.get("project_id") != PROJECT_ID
        or isinstance(protocol.get("protocol_version"), bool)
        or protocol.get("protocol_version") != 1
        or protocol.get("evidence_class") != "PROTOCOL_ONLY_NO_PHYSICAL_EVIDENCE"
        or protocol.get("protocol_status") != "READY_FOR_HUMAN_REVIEW_NOT_RUN"
        or not isinstance(protocol.get("stages"), list)
        or tuple(stage.get("stage_id") for stage in protocol["stages"]) != STAGE_IDS
    ):
        raise ValueError("The T-FARM-001 protocol template is invalid or unsupported.")

    record = json.loads(json.dumps(protocol))
    now = datetime.now(timezone.utc)
    created_at = now.isoformat(timespec="seconds")
    test_id = f"{PROJECT_ID}-PILOT-{now:%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:8].upper()}"
    record["test_id"] = test_id
    record["protocol_status"] = "RUN_RECORD_TEMPLATE_NOT_RUN"
    record["evidence_class"] = "NO_PHYSICAL_EVIDENCE_RECORDED"
    record["run_record_created_at_utc"] = created_at
    _write_new_json(Path(output_path), record)
    return {
        "result": "CREATED_NEW_RUN_RECORD",
        "test_id": test_id,
        "path": str(Path(output_path).expanduser()),
        "physical_testing_performed": "false",
    }


def _filled(value: object) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, dict)):
        return bool(value)
    return True


def _validate_text(value: object, field: str, *, maximum: int = 500) -> None:
    if value is None:
        return
    if (
        not isinstance(value, str)
        or len(value) > maximum
        or any(ord(char) < 32 and char not in "\n\t" for char in value)
    ):
        raise ValueError(f"{field} must be plain text of at most {maximum} characters.")


def _validate_number(
    value: object,
    field: str,
    *,
    minimum: float,
    maximum: float,
    allow_none: bool = True,
) -> None:
    if value is None and allow_none:
        return
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or not minimum <= value <= maximum
    ):
        raise ValueError(
            f"{field} must be a finite value in the range {minimum:g} to {maximum:g}."
        )


def _validate_timestamp(value: object, field: str) -> None:
    _validate_text(value, field, maximum=64)
    if value is None:
        return
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as error:
        raise ValueError(f"{field} must be an ISO 8601 timestamp.") from error
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a timezone offset.")


def _validate_references(value: object, field: str) -> None:
    if not isinstance(value, list) or len(value) > 100:
        raise ValueError(f"{field} must be a list of at most 100 references.")
    for index, reference in enumerate(value):
        if (
            not isinstance(reference, str)
            or not reference.strip()
            or len(reference) > 1000
        ):
            raise ValueError(
                f"{field}[{index}] must be non-empty text of at most 1000 characters."
            )


def _stage_status(has_data: bool, complete: bool) -> str:
    if complete:
        return "RECORDED"
    return "INCOMPLETE" if has_data else "NOT_STARTED"


def _review_baseline(record: object) -> dict[str, Any]:
    if not isinstance(record, dict) or set(record) != BASELINE_FIELDS:
        raise ValueError("prototype_baseline record has unexpected or missing fields.")
    for field in BASELINE_TEXT_FIELDS:
        _validate_text(record[field], f"prototype_baseline.{field}")
    _validate_timestamp(record["printed_at"], "prototype_baseline.printed_at")
    for field, (minimum, maximum) in BASELINE_NUMBER_FIELDS.items():
        _validate_number(
            record[field],
            f"prototype_baseline.{field}",
            minimum=minimum,
            maximum=maximum,
        )
    _validate_references(
        record["evidence_references"], "prototype_baseline.evidence_references"
    )

    required = BASELINE_FIELDS
    has_data = any(_filled(record[field]) for field in required)
    complete = all(_filled(record[field]) for field in required)
    missing = sorted(field for field in required if not _filled(record[field]))
    return {
        "status": _stage_status(has_data, complete),
        "missing_fields": missing,
        "evidence_references_present": bool(record["evidence_references"]),
    }


def _step_has_data(step: dict[str, Any]) -> bool:
    return (
        any(
            _filled(step[field])
            for field in (
                "measured_load_kg",
                "load_measurement_tool",
                "dwell_seconds",
                "observed_damage_or_movement",
            )
        )
        or step["stage_outcome"] != "NOT_RUN"
        or bool(step["evidence_references"])
    )


def _review_load(record: object) -> dict[str, Any]:
    if not isinstance(record, dict) or set(record) != LOAD_RECORD_FIELDS:
        raise ValueError("staged_static_load record has unexpected or missing fields.")
    for field in ("fixture_description_and_review", "secondary_catch_description"):
        _validate_text(record[field], f"staged_static_load.{field}")
    steps = record["steps"]
    if not isinstance(steps, list) or len(steps) != len(LOAD_STEPS_KG):
        raise ValueError(
            "staged_static_load.steps must contain the five planned steps."
        )

    reports = []
    stopped = False
    previous_measured_load = 0.0
    for index, (step, planned_load) in enumerate(zip(steps, LOAD_STEPS_KG)):
        if not isinstance(step, dict) or set(step) != LOAD_STEP_FIELDS:
            raise ValueError(f"staged_static_load.steps[{index}] has invalid fields.")
        _validate_number(
            step["load_step_kg"],
            f"staged_static_load.steps[{index}].load_step_kg",
            minimum=0.5,
            maximum=4.0,
            allow_none=False,
        )
        if step["load_step_kg"] != planned_load:
            raise ValueError(
                "Load steps must match the protocol's ordered kg increments."
            )
        for field in ("load_measurement_tool", "observed_damage_or_movement"):
            _validate_text(step[field], f"staged_static_load.steps[{index}].{field}")
        _validate_text(
            step["stage_outcome"],
            f"staged_static_load.steps[{index}].stage_outcome",
            maximum=40,
        )
        _validate_number(
            step["measured_load_kg"],
            f"staged_static_load.steps[{index}].measured_load_kg",
            minimum=0.001,
            maximum=4.0,
        )
        _validate_number(
            step["dwell_seconds"],
            f"staged_static_load.steps[{index}].dwell_seconds",
            minimum=0.001,
            maximum=86_400.0,
        )
        _validate_references(
            step["evidence_references"],
            f"staged_static_load.steps[{index}].evidence_references",
        )
        outcome = step["stage_outcome"]
        if outcome not in {"NOT_RUN", "OBSERVATION_RECORDED", "STOPPED_FOR_REVIEW"}:
            raise ValueError(
                f"staged_static_load.steps[{index}].stage_outcome is unsupported."
            )
        has_data = _step_has_data(step)
        if stopped and has_data:
            raise ValueError("No load step may be recorded after STOPPED_FOR_REVIEW.")
        complete = (
            outcome in {"OBSERVATION_RECORDED", "STOPPED_FOR_REVIEW"}
            and _filled(step["measured_load_kg"])
            and _filled(step["load_measurement_tool"])
            and _filled(step["dwell_seconds"])
            and _filled(step["observed_damage_or_movement"])
            and bool(step["evidence_references"])
        )
        if outcome == "NOT_RUN" and has_data:
            complete = False
        if outcome != "NOT_RUN" and not complete:
            complete = False
        if complete:
            measured_load = float(step["measured_load_kg"])
            if measured_load < previous_measured_load:
                raise ValueError(
                    "Measured static loads must not decrease between steps."
                )
            previous_measured_load = measured_load
        if outcome == "STOPPED_FOR_REVIEW":
            stopped = True
        reports.append(
            {
                "load_step_kg": planned_load,
                "status": _stage_status(has_data, complete),
                "missing_fields": [
                    field
                    for field in (
                        "measured_load_kg",
                        "load_measurement_tool",
                        "dwell_seconds",
                        "observed_damage_or_movement",
                        "evidence_references",
                    )
                    if not _filled(step[field])
                ]
                + (["stage_outcome"] if outcome == "NOT_RUN" else []),
            }
        )

    fixture_complete = all(
        _filled(record[field])
        for field in ("fixture_description_and_review", "secondary_catch_description")
    )
    ordered = True
    encountered_unrecorded = False
    for report in reports:
        if report["status"] != "RECORDED":
            encountered_unrecorded = True
        elif encountered_unrecorded:
            ordered = False
    terminated_by_stop = any(
        step["stage_outcome"] == "STOPPED_FOR_REVIEW" for step in steps
    )
    steps_complete = all(report["status"] == "RECORDED" for report in reports) or (
        terminated_by_stop and ordered
    )
    has_data = (
        _filled(record["fixture_description_and_review"])
        or _filled(record["secondary_catch_description"])
        or any(_step_has_data(step) for step in steps)
    )
    complete = fixture_complete and steps_complete and ordered
    missing = []
    if not _filled(record["fixture_description_and_review"]):
        missing.append("fixture_description_and_review")
    if not _filled(record["secondary_catch_description"]):
        missing.append("secondary_catch_description")
    stop_index = next(
        (
            index
            for index, step in enumerate(steps)
            if step["stage_outcome"] == "STOPPED_FOR_REVIEW"
        ),
        None,
    )
    missing.extend(
        f"steps[{index}]"
        for index, report in enumerate(reports)
        if report["status"] != "RECORDED"
        and not (stop_index is not None and index > stop_index)
    )
    return {
        "status": _stage_status(has_data, complete),
        "missing_fields": missing,
        "steps": reports,
        "stopped_early": terminated_by_stop,
        "fixture_and_catch_descriptions_present": fixture_complete,
    }


def _review_deflection(record: object, load_report: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(record, dict) or set(record) != DEFLECTION_FIELDS:
        raise ValueError(
            "deflection_and_residual_deformation record has unexpected or missing fields."
        )
    for field in ("measurement_reference_points", "measurement_tool_and_resolution"):
        _validate_text(record[field], f"deflection_and_residual_deformation.{field}")
    for field in (
        "unloaded_baseline_mm",
        "unload_observation_delay_seconds",
        "residual_deformation_mm",
        "measurement_uncertainty_mm",
    ):
        _validate_number(
            record[field],
            f"deflection_and_residual_deformation.{field}",
            minimum=0.0,
            maximum=100_000.0,
        )
    references = record["evidence_references"]
    _validate_references(
        references, "deflection_and_residual_deformation.evidence_references"
    )
    measurements = record["loaded_deflection_by_load_step_mm"]
    if not isinstance(measurements, list) or len(measurements) > len(LOAD_STEPS_KG):
        raise ValueError("loaded_deflection_by_load_step_mm must be a bounded list.")
    seen_steps: set[float] = set()
    for index, measurement in enumerate(measurements):
        if not isinstance(measurement, dict) or set(measurement) != {
            "load_step_kg",
            "deflection_mm",
        }:
            raise ValueError(f"Deflection measurement {index} has invalid fields.")
        step_value = measurement["load_step_kg"]
        if step_value not in LOAD_STEPS_KG or step_value in seen_steps:
            raise ValueError(
                "Deflection measurements must use unique planned load steps."
            )
        seen_steps.add(step_value)
        _validate_number(
            measurement["deflection_mm"],
            f"loaded_deflection_by_load_step_mm[{index}].deflection_mm",
            minimum=0.0,
            maximum=100_000.0,
        )

    required = {
        "measurement_reference_points": record["measurement_reference_points"],
        "measurement_tool_and_resolution": record["measurement_tool_and_resolution"],
        "unloaded_baseline_mm": record["unloaded_baseline_mm"],
        "unload_observation_delay_seconds": record["unload_observation_delay_seconds"],
        "residual_deformation_mm": record["residual_deformation_mm"],
        "measurement_uncertainty_mm": record["measurement_uncertainty_mm"],
        "evidence_references": references,
        "loaded_deflection_by_load_step_mm": measurements,
    }
    has_data = any(_filled(value) for value in required.values())
    required_load_steps = {
        report["load_step_kg"]
        for report in load_report["steps"]
        if report["status"] == "RECORDED"
    }
    missing = sorted(field for field, value in required.items() if not _filled(value))
    missing.extend(
        f"deflection_for_{step:g}_kg"
        for step in sorted(required_load_steps - seen_steps)
    )
    complete = (
        all(_filled(value) for value in required.values())
        and required_load_steps == seen_steps
        and load_report["status"] == "RECORDED"
    )
    return {
        "status": _stage_status(has_data, complete),
        "missing_fields": missing,
        "measurement_count": len(measurements),
        "evidence_references_present": bool(references),
    }


def _review_watering(record: object) -> dict[str, Any]:
    if not isinstance(record, dict) or set(record) != WATERING_FIELDS:
        raise ValueError("watering_exposure record has unexpected or missing fields.")
    for field in WATERING_TEXT_FIELDS:
        _validate_text(record[field], f"watering_exposure.{field}")
    for field, (minimum, maximum) in WATERING_NUMBER_FIELDS.items():
        _validate_number(
            record[field],
            f"watering_exposure.{field}",
            minimum=minimum,
            maximum=maximum,
        )
    measurements = record["repeat_measurements_mm"]
    if not isinstance(measurements, dict) or len(measurements) > 50:
        raise ValueError(
            "repeat_measurements_mm must be an object with at most 50 entries."
        )
    for name, value in measurements.items():
        _validate_text(name, "repeat_measurements_mm key", maximum=80)
        _validate_number(
            value,
            f"repeat_measurements_mm.{name}",
            minimum=0.0,
            maximum=100_000.0,
            allow_none=False,
        )
    references = record["evidence_references"]
    _validate_references(references, "watering_exposure.evidence_references")

    required = {
        **{field: record[field] for field in WATERING_TEXT_FIELDS},
        **{field: record[field] for field in WATERING_NUMBER_FIELDS},
        "repeat_measurements_mm": measurements,
        "evidence_references": references,
    }
    has_data = any(_filled(value) for value in required.values())
    missing = sorted(field for field, value in required.items() if not _filled(value))
    return {
        "status": _stage_status(has_data, not missing),
        "missing_fields": missing,
        "evidence_references_present": bool(references),
    }


def review_run_record(record: object) -> dict[str, Any]:
    """Report record completeness and consistency; never assert a physical pass."""
    if not isinstance(record, dict) or record.get("project_id") != PROJECT_ID:
        raise ValueError("Run record project_id must be T-FARM-001.")
    _validate_text(record.get("test_id"), "test_id", maximum=100)
    if (
        isinstance(record.get("protocol_version"), bool)
        or record.get("protocol_version") != 1
        or record.get("protocol_status") != "RUN_RECORD_TEMPLATE_NOT_RUN"
        or record.get("evidence_class") != "NO_PHYSICAL_EVIDENCE_RECORDED"
        or not isinstance(record.get("test_id"), str)
        or not record["test_id"].startswith(f"{PROJECT_ID}-PILOT-")
    ):
        raise ValueError("Run record identity, version, or evidence status is invalid.")
    _validate_timestamp(
        record.get("run_record_created_at_utc"), "run_record_created_at_utc"
    )
    expected_top_level = {
        "protocol_version",
        "project_id",
        "test_id",
        "protocol_status",
        "evidence_class",
        "purpose",
        "scope_limits",
        "safety_gates",
        "stages",
        "overall_result",
        "run_record_created_at_utc",
    }
    if set(record) != expected_top_level:
        raise ValueError("Run record contains unexpected or missing top-level fields.")
    scope = record["scope_limits"]
    if (
        not isinstance(scope, dict)
        or set(scope)
        != {
            "maximum_static_load_kg",
            "impact_or_side_load_tested",
            "uv_or_long_term_weather_tested",
            "root_safety_tested",
            "field_use_authorized",
            "printer_gcode_authorized",
            "automatic_physical_actions",
        }
        or scope.get("maximum_static_load_kg") != 4.0
        or any(
            scope.get(field) is not False
            for field in (
                "impact_or_side_load_tested",
                "uv_or_long_term_weather_tested",
                "root_safety_tested",
                "field_use_authorized",
                "printer_gcode_authorized",
                "automatic_physical_actions",
            )
        )
    ):
        raise ValueError("Run record scope limits are invalid or unsafe.")
    if not isinstance(record["safety_gates"], list) or not record["safety_gates"]:
        raise ValueError("Run record safety gates are missing.")
    overall = record["overall_result"]
    if (
        not isinstance(overall, dict)
        or set(overall)
        != {
            "status",
            "human_reviewed",
            "supports_2_to_4_kg_claim_allowed",
            "uv_resistance_claim_allowed",
            "root_safety_claim_allowed",
            "field_safety_claim_allowed",
            "certification_claim_allowed",
            "notes",
        }
        or overall.get("status") != "NOT_RUN"
        or overall.get("human_reviewed") is not False
        or any(
            overall.get(field) is not False
            for field in (
                "supports_2_to_4_kg_claim_allowed",
                "uv_resistance_claim_allowed",
                "root_safety_claim_allowed",
                "field_safety_claim_allowed",
                "certification_claim_allowed",
            )
        )
    ):
        raise ValueError("Run record must not enable a result or safety claim.")
    stages = record["stages"]
    if (
        not isinstance(stages, list)
        or tuple(
            stage.get("stage_id") if isinstance(stage, dict) else None
            for stage in stages
        )
        != STAGE_IDS
    ):
        raise ValueError("Run record stages are missing or out of protocol order.")
    expected_stage_fields = {
        "prototype_baseline": {
            "stage_id",
            "suggestion",
            "status",
            "record_fields",
            "record",
        },
        "staged_static_load": {
            "stage_id",
            "suggestion",
            "status",
            "planned_load_steps_kg",
            "record_fields",
            "record",
        },
        "deflection_and_residual_deformation": {
            "stage_id",
            "suggestion",
            "status",
            "record_fields",
            "record",
        },
        "watering_exposure": {
            "stage_id",
            "suggestion",
            "status",
            "interpretation_limit",
            "record_fields",
            "record",
        },
    }
    for stage in stages:
        if set(stage) != expected_stage_fields[stage["stage_id"]]:
            raise ValueError(f"{stage['stage_id']} protocol definition was changed.")
        if stage["status"] != "NOT_RUN":
            raise ValueError(
                f"{stage['stage_id']} template status must remain NOT_RUN."
            )
    if stages[1]["planned_load_steps_kg"] != list(LOAD_STEPS_KG):
        raise ValueError("Run record load steps do not match the reviewed protocol.")
    canonical = _read_json(default_protocol_path())
    for field in ("purpose", "scope_limits", "safety_gates"):
        if record[field] != canonical[field]:
            raise ValueError(f"Run record protocol field {field} was changed.")
    for stage, template_stage in zip(stages, canonical["stages"]):
        stage_definition = {
            key: value for key, value in stage.items() if key != "record"
        }
        canonical_definition = {
            key: value for key, value in template_stage.items() if key != "record"
        }
        if stage_definition != canonical_definition:
            raise ValueError(f"{stage['stage_id']} protocol definition was changed.")
    baseline = _review_baseline(stages[0]["record"])
    load = _review_load(stages[1]["record"])
    deflection = _review_deflection(stages[2]["record"], load)
    watering = _review_watering(stages[3]["record"])

    baseline_record = stages[0]["record"]
    watering_record = stages[3]["record"]
    if (
        _filled(baseline_record["specimen_id"])
        and _filled(watering_record["specimen_id"])
        and baseline_record["specimen_id"] != watering_record["specimen_id"]
    ):
        raise ValueError(
            "Watering record specimen_id does not match the baseline specimen."
        )
    if load["status"] != "NOT_STARTED" and baseline["status"] != "RECORDED":
        load["status"] = "INCOMPLETE"
        load["missing_fields"].append("completed_prototype_baseline")
    if deflection["status"] != "NOT_STARTED" and load["status"] != "RECORDED":
        deflection["status"] = "INCOMPLETE"
        deflection["missing_fields"].append("completed_static_load_record")
    if watering["status"] != "NOT_STARTED" and baseline["status"] != "RECORDED":
        watering["status"] = "INCOMPLETE"
        watering["missing_fields"].append("completed_prototype_baseline")

    stage_reports = {
        stage_id: report
        for stage_id, report in zip(STAGE_IDS, (baseline, load, deflection, watering))
    }
    any_data = any(
        report["status"] != "NOT_STARTED" for report in stage_reports.values()
    )
    all_recorded = all(
        report["status"] == "RECORDED" for report in stage_reports.values()
    )
    run_status = (
        "NOT_STARTED"
        if not any_data
        else "RECORD_COMPLETE_NOT_A_SAFETY_PASS"
        if all_recorded
        else "INCOMPLETE"
    )
    return {
        "project_id": PROJECT_ID,
        "test_id": record["test_id"],
        "run_status": run_status,
        "evidence_class": "USER_ENTERED_NOT_INDEPENDENTLY_VERIFIED",
        "stage_reports": stage_reports,
        "recorded_evidence_is_independently_verified": False,
        "supports_2_to_4_kg_claim_allowed": False,
        "uv_resistance_claim_allowed": False,
        "root_safety_claim_allowed": False,
        "field_safety_claim_allowed": False,
        "certification_claim_allowed": False,
        "interpretation": (
            "This report checks record completeness and basic value consistency only. "
            "It does not verify the physical setup, observer, instruments, evidence "
            "references, prototype behavior, or safety."
        ),
    }


def _read_run_record(path: Path) -> dict[str, Any]:
    return _read_json(path)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    initialize = commands.add_parser(
        "init", help="create a fresh run record without overwriting existing files"
    )
    initialize.add_argument("--output", type=Path, required=True)
    review = commands.add_parser(
        "review", help="report missing fields and consistency; never score safety"
    )
    review.add_argument("input", type=Path)
    review.add_argument("--output", type=Path)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            payload = create_run_record(args.output)
        else:
            payload = review_run_record(_read_run_record(args.input))
            if args.output is not None:
                payload["report_written_to"] = str(args.output.expanduser())
                _write_new_json(args.output, payload)
        print(json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
