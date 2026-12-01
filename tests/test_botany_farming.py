import json

import pytest

from aether_engine.botany_farming import (
    assess_nutrient_loop,
    default_toolset_path,
    evaluate_sensor_inputs,
    load_toolset,
    main,
    propose_companion_pairs,
    record_sensor_assessment,
    validate_toolset,
)
from aether_engine.telemetry import TelemetryLogRecorder


def test_toolset_json_loads_and_preserves_missing_thresholds():
    data = load_toolset()

    assert default_toolset_path().name == "botany_farming_toolset.json"
    assert len(data["_species_index"]) == 4
    assert (
        data["_species_index"]["solanum_lycopersicum"]["environmental_thresholds"][
            "temp_optimal_day_c"
        ]
        is None
    )
    assert data["telemetry_contract"]["automatic_adjustment_allowed"] is False


def test_sensor_values_are_compared_to_configured_ranges_only():
    report = evaluate_sensor_inputs(
        "solanum_lycopersicum",
        {
            "temp_c": 24,
            "moisture_pct": 45,
            "ph": 7.1,
            "ec_ms_cm": 2.4,
            "ppfd_umol_m2_s": 500,
        },
        growth_stage="flowering",
    )

    assert report["sensor_source"] == "CALLER_SUPPLIED_NOT_HARDWARE_VERIFIED"
    assert report["sensor_results"]["ph"]["status"] == "ABOVE_RANGE"
    assert report["sensor_results"]["ec_ms_cm"]["status"] == "IN_RANGE"
    assert report["sensor_results"]["temp_c"]["status"] == "NOT_CONFIGURED"
    assert report["sensor_results"]["moisture_pct"]["status"] == "NOT_CONFIGURED"
    assert report["sensor_results"]["ppfd_umol_m2_s"]["status"] == "NOT_CONFIGURED"
    assert report["alerts"] == [
        {"sensor": "ph", "status": "ABOVE_RANGE", "action": "HUMAN_REVIEW_ONLY"}
    ]
    assert report["automatic_adjustment_allowed"] is False
    assert report["actuation_performed"] is False


def test_vpd_is_assessed_only_when_temperature_and_humidity_are_supplied():
    report = evaluate_sensor_inputs(
        "solanum_lycopersicum",
        {"temp_c": 25, "relative_humidity_pct": 50},
        growth_stage="flowering",
    )

    assert report["vpd"]["value_kpa"] == pytest.approx(1.584, abs=0.001)
    assert report["vpd"]["status"] == "IN_RANGE"


def test_vpd_is_not_provided_without_both_required_measurements():
    report = evaluate_sensor_inputs(
        "solanum_lycopersicum",
        {"temp_c": 25},
        growth_stage="flowering",
    )

    assert report["vpd"]["value_kpa"] is None
    assert report["vpd"]["status"] == "NOT_PROVIDED"


@pytest.mark.parametrize(
    "readings",
    [
        {"temp_c": float("nan")},
        {"ph": 14.1},
        {"moisture_pct": True},
        {"sensor_voltage": 1.2},
        [],
    ],
)
def test_sensor_input_parser_rejects_invalid_or_unrecognized_values(readings):
    with pytest.raises(ValueError):
        evaluate_sensor_inputs(
            "solanum_lycopersicum",
            readings,
            growth_stage="vegetative",
        )


def test_azolla_maps_ph_to_water_threshold_and_moisture_remains_unconfigured():
    report = evaluate_sensor_inputs(
        "azolla_filiculoides",
        {"ph": 7.2, "moisture_pct": 80, "ec_ms_cm": 0.7},
        growth_stage="vegetative",
    )

    assert report["sensor_results"]["ph"]["status"] == "ABOVE_RANGE"
    assert report["sensor_results"]["moisture_pct"]["status"] == "NOT_CONFIGURED"
    assert report["sensor_results"]["ec_ms_cm"]["status"] == "IN_RANGE"


def test_guild_proposal_only_returns_mutual_candidate_pairs():
    report = propose_companion_pairs(
        ["solanum_lycopersicum", "ocimum_basilicum", "phaseolus_vulgaris"]
    )

    assert report["candidate_pairs"] == [
        {
            "species_ids": ["solanum_lycopersicum", "ocimum_basilicum"],
            "status": "UNVERIFIED_CANDIDATE",
        }
    ]
    assert report["layout_status"] == "PAIR_FILTER_ONLY_NO_SPATIAL_LAYOUT"
    assert report["manual_review_required"] is True
    assert report["planting_or_layout_executed"] is False
    assert len(report["unresolved_pairs"]) == 2


def test_unresolved_pair_and_unknown_species_fail_closed():
    report = propose_companion_pairs(["phaseolus_vulgaris", "ocimum_basilicum"])
    assert report["unresolved_pairs"][0]["status"] == "NO_RECIPROCAL_DATA"
    with pytest.raises(ValueError, match="Unknown species"):
        propose_companion_pairs(["solanum_lycopersicum", "unknown_species"])


def test_nutrient_loop_does_not_infer_self_sufficiency_or_nitrogen_amounts():
    report = assess_nutrient_loop(["phaseolus_vulgaris", "azolla_filiculoides"])

    assert report["nitrogen_related_species_present"] == [
        "phaseolus_vulgaris",
        "azolla_filiculoides",
    ]
    assert report["status"] == "NOT_CALCULABLE_NO_VALIDATED_MASS_BALANCE"
    assert report["nitrogen_input_estimate_mg"] is None
    assert len(report["missing_evidence"]) >= 8
    assert report["self_sustaining_claim_allowed"] is False
    assert report["graywater_or_aquaponic_advice"] is False


def test_explicit_telemetry_recording_uses_shared_local_event_recorder(tmp_path):
    path = tmp_path / "botany-events.jsonl"
    report = record_sensor_assessment(
        "solanum_lycopersicum",
        {"ph": 6.4},
        growth_stage="vegetative",
        recorder=TelemetryLogRecorder(path),
    )

    event = json.loads(path.read_text().splitlines()[0])
    assert report["actuation_performed"] is False
    assert event["event"] == "BOTANY_SENSOR_ASSESSED"
    assert event["status"] == "ADVISORY_ONLY"
    assert event["telemetry_data"]["sensor_source"] == (
        "CALLER_SUPPLIED_NOT_HARDWARE_VERIFIED"
    )


def test_toolset_fails_closed_if_automatic_adjustment_is_enabled():
    data = json.loads(default_toolset_path().read_text())
    data["telemetry_contract"]["automatic_adjustment_allowed"] = True

    with pytest.raises(ValueError, match="safety contract"):
        validate_toolset(data)

    data = json.loads(default_toolset_path().read_text())
    data["closed_loop_farming_rules"]["automated_alert_triggers"][
        "vpd_vapor_pressure_deficit_kpa"
    ]["high_vpd_response"] = "TURN_ON_MISTER"
    with pytest.raises(ValueError, match="human-review-only"):
        validate_toolset(data)


def test_toolset_validation_does_not_mutate_source_object():
    data = json.loads(default_toolset_path().read_text())

    validate_toolset(data)

    assert "_species_index" not in data


def test_cli_validates_toolset_and_analyzes_readings(capsys):
    assert main(["validate"]) == 0
    validation = json.loads(capsys.readouterr().out)
    assert validation["status"] == "VALID"
    assert "solanum_lycopersicum" in validation["species_ids"]

    assert (
        main(
            [
                "analyze",
                "--species",
                "solanum_lycopersicum",
                "--stage",
                "flowering",
                "--readings",
                '{"ph": 6.4}',
            ]
        )
        == 0
    )
    report = json.loads(capsys.readouterr().out)
    assert report["sensor_results"]["ph"]["status"] == "IN_RANGE"
    assert report["actuation_performed"] is False
