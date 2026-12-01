import json
from pathlib import Path

import pytest

from aether_engine.farm_test_protocol import (
    create_run_record,
    review_run_record,
)

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = ROOT / "robotics/farm/T-FARM-001-pilot-protocol.json"


def new_record(tmp_path):
    output = tmp_path / "run.json"
    result = create_run_record(output)
    return output, json.loads(output.read_text(encoding="utf-8")), result


def fill_baseline(record):
    baseline = record["stages"][0]["record"]
    baseline.update(
        {
            "specimen_id": "SPECIMEN-01",
            "printed_at": "2026-11-29T10:00:00-08:00",
            "printer_model": "Example printer",
            "firmware": "Recorded firmware version",
            "nozzle_diameter_mm": 0.4,
            "material_product_and_lot": "PETG, product and lot recorded",
            "material_datasheet_reference": "Supplier datasheet reference",
            "slicer_and_profile": "Slicer and profile recorded",
            "layer_height_mm": 0.2,
            "print_orientation": "Vertical",
            "bed_temperature_c": 80,
            "nozzle_temperature_c": 240,
            "cooling_setting": "Recorded setting",
            "measured_height_mm": 600,
            "measured_base_width_mm": 50,
            "measured_base_depth_mm": 50,
            "starting_condition": "Visual baseline recorded",
            "measurement_tool_and_resolution": "Caliper, 0.1 mm resolution",
            "evidence_references": ["notebook:baseline-1"],
        }
    )


def fill_load(record):
    load = record["stages"][1]["record"]
    load["fixture_description_and_review"] = "Fixture reviewed by competent person"
    load["secondary_catch_description"] = "Stable catch close to floor"
    for step in load["steps"]:
        step.update(
            {
                "measured_load_kg": step["load_step_kg"],
                "load_measurement_tool": "Calibrated scale",
                "dwell_seconds": 30,
                "observed_damage_or_movement": "Observer description recorded",
                "stage_outcome": "OBSERVATION_RECORDED",
                "evidence_references": [f"notebook:load-{step['load_step_kg']}"],
            }
        )


def fill_deflection(record):
    deflection = record["stages"][2]["record"]
    deflection.update(
        {
            "measurement_reference_points": "Base and marked post point",
            "measurement_tool_and_resolution": "Dial indicator, 0.1 mm",
            "unloaded_baseline_mm": 0.0,
            "loaded_deflection_by_load_step_mm": [
                {"load_step_kg": load, "deflection_mm": load / 10}
                for load in (0.5, 1.0, 2.0, 3.0, 4.0)
            ],
            "unload_observation_delay_seconds": 60,
            "residual_deformation_mm": 0.0,
            "measurement_uncertainty_mm": 0.1,
            "evidence_references": ["notebook:deflection-1"],
        }
    )


def fill_watering(record):
    record["stages"][3]["record"].update(
        {
            "specimen_id": "SPECIMEN-01",
            "exposure_sequence": "After static load stage",
            "water_volume_ml": 250,
            "application_duration_seconds": 30,
            "water_temperature_c": 20,
            "drainage_or_pooling_observation": "Observer description recorded",
            "drying_interval_hours": 24,
            "post_exposure_condition": "Visual condition recorded",
            "repeat_measurements_mm": {"height": 600.0},
            "evidence_references": ["notebook:watering-1"],
        }
    )


def test_init_creates_new_independent_run_record_and_preserves_protocol(
    tmp_path,
):
    original = PROTOCOL_PATH.read_bytes()
    output, record, result = new_record(tmp_path)

    report = review_run_record(record)

    assert output.is_file()
    assert PROTOCOL_PATH.read_bytes() == original
    assert record["test_id"].startswith("T-FARM-001-PILOT-")
    assert record["run_record_created_at_utc"].endswith("+00:00")
    assert result["physical_testing_performed"] == "false"
    assert report["run_status"] == "NOT_STARTED"
    assert all(
        stage["status"] == "NOT_STARTED" for stage in report["stage_reports"].values()
    )
    assert report["supports_2_to_4_kg_claim_allowed"] is False


def test_init_refuses_to_overwrite_a_run_record(tmp_path):
    output, _, _ = new_record(tmp_path)
    original = output.read_bytes()

    with pytest.raises(FileExistsError):
        create_run_record(output)

    assert output.read_bytes() == original


def test_partial_entries_are_incomplete_not_a_pass(tmp_path):
    _, record, _ = new_record(tmp_path)
    record["stages"][0]["record"]["specimen_id"] = "SPECIMEN-01"
    record["stages"][1]["record"]["fixture_description_and_review"] = (
        "Text entered; fixture not independently assessed"
    )

    report = review_run_record(record)

    assert report["run_status"] == "INCOMPLETE"
    assert report["stage_reports"]["prototype_baseline"]["status"] == "INCOMPLETE"
    assert report["stage_reports"]["staged_static_load"]["status"] == "INCOMPLETE"
    assert (
        "completed_prototype_baseline"
        in report["stage_reports"]["staged_static_load"]["missing_fields"]
    )
    assert report["supports_2_to_4_kg_claim_allowed"] is False


def test_all_four_stages_can_be_documented_without_claiming_safety(tmp_path):
    _, record, _ = new_record(tmp_path)
    fill_baseline(record)
    fill_load(record)
    fill_deflection(record)
    fill_watering(record)

    report = review_run_record(record)

    assert report["run_status"] == "RECORD_COMPLETE_NOT_A_SAFETY_PASS"
    assert all(
        stage["status"] == "RECORDED" for stage in report["stage_reports"].values()
    )
    assert report["recorded_evidence_is_independently_verified"] is False
    assert report["supports_2_to_4_kg_claim_allowed"] is False
    assert report["uv_resistance_claim_allowed"] is False
    assert report["root_safety_claim_allowed"] is False
    assert report["field_safety_claim_allowed"] is False
    assert report["certification_claim_allowed"] is False


def test_load_beyond_target_is_rejected(tmp_path):
    _, record, _ = new_record(tmp_path)
    load = record["stages"][1]["record"]["steps"][0]
    load["measured_load_kg"] = 4.1

    with pytest.raises(ValueError, match="measured_load_kg"):
        review_run_record(record)


def test_recording_after_a_stop_for_review_is_rejected(tmp_path):
    _, record, _ = new_record(tmp_path)
    fill_load(record)
    record["stages"][1]["record"]["steps"][0]["stage_outcome"] = "STOPPED_FOR_REVIEW"

    with pytest.raises(ValueError, match="after STOPPED_FOR_REVIEW"):
        review_run_record(record)


def test_deflection_values_must_correspond_to_recorded_load_steps(tmp_path):
    _, record, _ = new_record(tmp_path)
    record["stages"][2]["record"]["loaded_deflection_by_load_step_mm"] = [
        {"load_step_kg": 4.0, "deflection_mm": 3.1}
    ]

    report = review_run_record(record)

    assert (
        report["stage_reports"]["deflection_and_residual_deformation"]["status"]
        == "INCOMPLETE"
    )
    assert report["run_status"] == "INCOMPLETE"


def test_protocol_claim_flags_cannot_be_enabled_by_editing_run_json(tmp_path):
    _, record, _ = new_record(tmp_path)
    record["overall_result"]["supports_2_to_4_kg_claim_allowed"] = True

    with pytest.raises(ValueError, match="must not enable"):
        review_run_record(record)


def test_protocol_safety_gates_cannot_be_removed_from_run_json(tmp_path):
    _, record, _ = new_record(tmp_path)
    record["safety_gates"].pop()

    with pytest.raises(ValueError, match="protocol field safety_gates"):
        review_run_record(record)
