import json
from pathlib import Path

import pytest

from aether_engine.farm_pilot import (
    analyze_dataset,
    empty_dataset,
    main,
    simulated_dataset,
    validate_dataset,
)

ROOT = Path(__file__).resolve().parents[1]


def observation(**overrides):
    row = {
        "observation_id": "MANUAL-001",
        "observed_at": "2026-06-01T08:00:00-07:00",
        "source": "MANUAL",
        "plot_id": "BED-A",
        "plant_id": "TOMATO-01",
        "growth_stage": "flowering",
        "plant_height_cm": 88.0,
        "max_support_gap_cm": 72.0,
        "soil_moisture_pct": 44.0,
        "air_temperature_c": 21.0,
        "sunlight_hours": 6.0,
        "visible_observations": ["leaf_discoloration"],
    }
    row.update(overrides)
    return row


def test_simulation_is_explicitly_not_field_evidence():
    report = analyze_dataset(simulated_dataset())

    assert report["evidence_status"] == "SYNTHETIC_ONLY_NOT_FIELD_EVIDENCE"
    assert report["observation_count"] == 4
    assert report["source_counts"] == {"MANUAL": 0, "SIMULATED": 4}
    assert report["physical_actions_performed"] is False
    assert report["agronomic_diagnosis_performed"] is False
    assert report["recommendation_status"] == "ADVISORY_INSPECTION_PROMPTS_ONLY"
    assert any("60 cm" in prompt for prompt in report["inspection_prompts"])
    assert any("does not diagnose" in prompt for prompt in report["inspection_prompts"])


def test_manual_observation_is_summarized_as_observer_reported():
    dataset = empty_dataset()
    dataset["observations"].append(observation())
    report = analyze_dataset(dataset)

    assert report["evidence_status"] == "MANUAL_OBSERVATIONS_PRESENT"
    assert report["source_counts"] == {"MANUAL": 1, "SIMULATED": 0}
    assert report["numeric_summaries"]["plant_height_cm"] == {
        "count": 1,
        "min": 88.0,
        "max": 88.0,
        "mean": 88.0,
    }
    assert any("observer-reported" in item for item in report["limitations"])
    assert report["physical_actions_performed"] is False


def test_empty_template_does_not_claim_to_have_field_data():
    report = analyze_dataset(empty_dataset())

    assert report["evidence_status"] == "NO_OBSERVATIONS"
    assert report["observation_count"] == 0
    assert report["inspection_prompts"] == [
        "Record a dated manual observation before drawing field conclusions."
    ]


@pytest.mark.parametrize(
    "changes, message",
    [
        ({"plant_height_cm": float("nan")}, "plant_height_cm"),
        ({"soil_moisture_pct": 101}, "soil_moisture_pct"),
        ({"observed_at": "2026-06-01T08:00:00"}, "timezone offset"),
        ({"source": ["MANUAL"]}, "source"),
        ({"growth_stage": ["flowering"]}, "growth_stage"),
        ({"visible_observations": ["diagnosed_disease"]}, "unsupported"),
    ],
)
def test_invalid_observation_values_are_rejected(changes, message):
    dataset = empty_dataset()
    dataset["observations"].append(observation(**changes))

    with pytest.raises(ValueError, match=message):
        validate_dataset(dataset)


def test_duplicate_ids_and_unsupported_dataset_fields_are_rejected():
    row = observation()
    duplicate = empty_dataset()
    duplicate["observations"] = [row, dict(row)]
    with pytest.raises(ValueError, match="unique"):
        validate_dataset(duplicate)

    extra_field = empty_dataset()
    extra_field["notes"] = "unreviewed data"
    with pytest.raises(ValueError, match="top-level fields"):
        validate_dataset(extra_field)


def test_manual_and_simulated_rows_remain_distinguishable():
    dataset = simulated_dataset()
    dataset["observations"].append(observation())

    report = analyze_dataset(dataset)

    assert report["evidence_status"] == "MIXED_MANUAL_AND_SIMULATED"
    assert report["source_counts"] == {"MANUAL": 1, "SIMULATED": 4}


def test_cli_template_simulation_and_analysis_write_new_files_only(tmp_path, capsys):
    template = tmp_path / "manual.json"
    simulation = tmp_path / "simulation.json"

    assert main(["template", "--output", str(template)]) == 0
    assert json.loads(template.read_text()) == empty_dataset()
    assert main(["simulate", "--output", str(simulation)]) == 0
    assert analyze_dataset(json.loads(simulation.read_text()))["evidence_status"] == (
        "SYNTHETIC_ONLY_NOT_FIELD_EVIDENCE"
    )
    assert main(["analyze", str(simulation)]) == 0
    cli_report = json.loads(capsys.readouterr().out)
    assert cli_report["evidence_status"] == "SYNTHETIC_ONLY_NOT_FIELD_EVIDENCE"

    with pytest.raises(SystemExit, match="2"):
        main(["simulate", "--output", str(simulation)])
    assert analyze_dataset(json.loads(simulation.read_text()))["observation_count"] == 4


def test_support_spacing_threshold_matches_design_spec():
    spec = json.loads((ROOT / "robotics/farm/T-FARM-001.spec.json").read_text())

    assert spec["design_targets"]["vertical_support_interval_mm"] / 10 == 60
