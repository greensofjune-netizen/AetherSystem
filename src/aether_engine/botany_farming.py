"""Read-only botany telemetry, companion-pair, and nutrient-loop review."""

from __future__ import annotations

import argparse
import json
import math
import sys
from itertools import combinations
from pathlib import Path
from typing import Any, Sequence

from .telemetry import TelemetryLogRecorder

MAX_TOOLSET_BYTES = 1_000_000
SENSOR_BOUNDS = {
    "temp_c": (-30.0, 60.0),
    "moisture_pct": (0.0, 100.0),
    "ph": (0.0, 14.0),
    "ec_ms_cm": (0.0, 100.0),
    "ppfd_umol_m2_s": (0.0, 10_000.0),
    "relative_humidity_pct": (0.0, 100.0),
}
STAGES = {"seedling", "vegetative", "flowering", "fruiting"}


def default_toolset_path() -> Path:
    source_path = Path(__file__).resolve().parents[2] / "botany_farming_toolset.json"
    if source_path.is_file():
        return source_path
    return Path(sys.prefix) / "share" / "aether-engine" / "botany_farming_toolset.json"


def _read_range(value: object, field: str) -> tuple[float, float] | None:
    if value is None:
        return None
    if (
        not isinstance(value, list)
        or len(value) != 2
        or any(
            isinstance(item, bool)
            or not isinstance(item, (int, float))
            or not math.isfinite(item)
            for item in value
        )
        or value[0] > value[1]
    ):
        raise ValueError(f"{field} must be null or a two-number ascending range.")
    return float(value[0]), float(value[1])


def validate_toolset(data: object) -> dict[str, Any]:
    if not isinstance(data, dict) or set(data) != {
        "module_metadata",
        "telemetry_contract",
        "botanical_database",
        "closed_loop_farming_rules",
        "safety_and_scope",
    }:
        raise ValueError("Botany toolset has unexpected or missing top-level fields.")
    metadata = data["module_metadata"]
    if (
        not isinstance(metadata, dict)
        or metadata.get("version") != "1.0.0"
        or metadata.get("schema_type") != "ecological_telemetry_and_cultivation"
        or not isinstance(metadata.get("units"), dict)
    ):
        raise ValueError("Botany module metadata is invalid.")
    contract = data["telemetry_contract"]
    if (
        not isinstance(contract, dict)
        or contract.get("evaluation_mode") != "READ_ONLY_ADVISORY"
        or contract.get("hardware_adapter_configured") is not False
        or contract.get("actuator_adapter_configured") is not False
        or contract.get("automatic_adjustment_allowed") is not False
    ):
        raise ValueError("Botany telemetry safety contract is invalid.")
    safety = data["safety_and_scope"]
    rules = data["closed_loop_farming_rules"]
    if (
        not isinstance(safety, dict)
        or safety.get("physical_actions_performed") is not False
        or safety.get("automatic_microclimate_adjustments") is not False
        or safety.get("automatic_planting_layout_execution") is not False
        or safety.get("graywater_or_aquaponic_advice") is not False
        or not isinstance(rules, dict)
    ):
        raise ValueError("Botany action-safety contract is invalid.")
    triggers = rules.get("automated_alert_triggers")
    if not isinstance(triggers, dict):
        raise ValueError("Botany alert-trigger configuration is invalid.")
    vpd = triggers.get("vpd_vapor_pressure_deficit_kpa")
    moisture = triggers.get("soil_moisture_critical_low")
    if (
        not isinstance(vpd, dict)
        or not isinstance(moisture, dict)
        or vpd.get("high_vpd_response") != "HUMAN_REVIEW_ONLY"
        or vpd.get("low_vpd_response") != "HUMAN_REVIEW_ONLY"
        or moisture.get("response") != "HUMAN_REVIEW_ONLY"
    ):
        raise ValueError("Botany trigger responses must remain human-review-only.")
    for stage in ("seedling", "vegetative", "flowering", "fruiting"):
        range_key = f"{stage}_optimal"
        if range_key in vpd:
            _read_range(vpd[range_key], f"vpd_vapor_pressure_deficit_kpa.{range_key}")
    nutrient_loop = rules.get("nutrient_loop")
    if (
        not isinstance(nutrient_loop, dict)
        or nutrient_loop.get("synthetic_fertilizer_free_claim_allowed") is not False
        or not isinstance(nutrient_loop.get("calculation_requires"), list)
        or not nutrient_loop["calculation_requires"]
    ):
        raise ValueError("Botany nutrient-loop evidence contract is invalid.")
    species_rows = data["botanical_database"]
    if not isinstance(species_rows, list) or not species_rows:
        raise ValueError("Botanical database must be a non-empty list.")
    species: dict[str, dict[str, Any]] = {}
    for row in species_rows:
        if not isinstance(row, dict):
            raise ValueError("Botanical database entries must be objects.")
        species_id = row.get("species_id")
        if (
            not isinstance(species_id, str)
            or not species_id
            or species_id in species
            or not isinstance(row.get("ecological_interactions"), dict)
            or not isinstance(row.get("environmental_thresholds"), dict)
            or not isinstance(row.get("nutrient_profile_npk"), dict)
        ):
            raise ValueError("Botanical database contains an invalid species entry.")
        thresholds = row["environmental_thresholds"]
        for field in (
            "temp_optimal_day_c",
            "temp_optimal_night_c",
            "soil_ph",
            "soil_moisture_percent",
            "water_ph",
            "water_moisture_percent",
            "light_ppfd_target_umol_m2_s",
        ):
            if field in thresholds:
                _read_range(thresholds[field], f"{species_id}.{field}")
        nutrient = row["nutrient_profile_npk"]
        _read_range(
            nutrient.get("target_ec_ms_cm"),
            f"{species_id}.nutrient_profile_npk.target_ec_ms_cm",
        )
        interactions = row["ecological_interactions"]
        for relation in ("companions", "antagonists"):
            values = interactions.get(relation, [])
            if not isinstance(values, list) or any(
                not isinstance(value, str) or not value for value in values
            ):
                raise ValueError(f"{species_id}.{relation} must be a list of IDs.")
        species[species_id] = row
    validated = dict(data)
    validated["_species_index"] = species
    return validated


def load_toolset(path: str | Path | None = None) -> dict[str, Any]:
    source = Path(path).expanduser() if path is not None else default_toolset_path()
    if source.is_symlink() or not source.is_file():
        raise ValueError("Botany toolset is missing or is a symlink.")
    if source.stat().st_size > MAX_TOOLSET_BYTES:
        raise ValueError("Botany toolset exceeds the 1 MB size limit.")
    try:
        raw = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError("Botany toolset could not be read as valid JSON.") from error
    return validate_toolset(raw)


def _unmodeled_relationships(data: dict[str, Any]) -> list[str]:
    known = data["_species_index"]
    referenced = {
        related_id
        for row in known.values()
        for relation in ("companions", "antagonists")
        for related_id in row["ecological_interactions"].get(relation, [])
    }
    return sorted(referenced - known.keys())


def _sensor_readings(readings: object) -> dict[str, float]:
    if not isinstance(readings, dict):
        raise ValueError("Sensor readings must be a JSON object.")
    if any(not isinstance(field, str) for field in readings):
        raise ValueError("Sensor field names must be text.")
    unknown = set(readings) - SENSOR_BOUNDS.keys()
    if unknown:
        raise ValueError(f"Unsupported sensor field(s): {', '.join(sorted(unknown))}.")
    checked: dict[str, float] = {}
    for field, value in readings.items():
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or not SENSOR_BOUNDS[field][0] <= value <= SENSOR_BOUNDS[field][1]
        ):
            raise ValueError(f"{field} is not a finite value within sensor bounds.")
        checked[field] = float(value)
    return checked


def _threshold_status(value: float | None, allowed: object) -> str:
    if value is None:
        return "NOT_PROVIDED"
    bounds = _read_range(allowed, "threshold")
    if bounds is None:
        return "NOT_CONFIGURED"
    if value < bounds[0]:
        return "BELOW_RANGE"
    if value > bounds[1]:
        return "ABOVE_RANGE"
    return "IN_RANGE"


def _reported_temperature_threshold(thresholds: dict[str, Any], period: str) -> object:
    if not isinstance(period, str):
        raise ValueError("time_of_day must be 'day' or 'night'.")
    if period not in {"day", "night"}:
        raise ValueError("time_of_day must be 'day' or 'night'.")
    return thresholds.get(f"temp_optimal_{period}_c")


def evaluate_sensor_inputs(
    species_id: str,
    readings: object,
    *,
    growth_stage: str,
    time_of_day: str = "day",
    toolset_path: str | Path | None = None,
) -> dict[str, Any]:
    """Compare caller-supplied sensor values to configured ranges; never actuates."""
    data = load_toolset(toolset_path)
    if not isinstance(species_id, str):
        raise ValueError("species_id must be text.")
    species = data["_species_index"].get(species_id)
    if species is None:
        raise ValueError(f"Unknown species_id: {species_id}.")
    if not isinstance(growth_stage, str) or growth_stage not in STAGES:
        raise ValueError("growth_stage is not supported.")
    values = _sensor_readings(readings)
    thresholds = species["environmental_thresholds"]
    ec_range = species["nutrient_profile_npk"].get("target_ec_ms_cm")
    ph_range = thresholds.get(
        "water_ph" if species_id == "azolla_filiculoides" else "soil_ph"
    )
    moisture_range = thresholds.get(
        "water_moisture_percent"
        if species_id == "azolla_filiculoides"
        else "soil_moisture_percent"
    )
    ppfd_range = thresholds.get("light_ppfd_target_umol_m2_s")
    temperature_range = _reported_temperature_threshold(thresholds, time_of_day)
    evaluated = {
        "temp_c": {
            "value": values.get("temp_c"),
            "threshold": temperature_range,
            "status": _threshold_status(values.get("temp_c"), temperature_range),
        },
        "moisture_pct": {
            "value": values.get("moisture_pct"),
            "threshold": moisture_range,
            "status": _threshold_status(values.get("moisture_pct"), moisture_range),
        },
        "ph": {
            "value": values.get("ph"),
            "threshold": ph_range,
            "status": _threshold_status(values.get("ph"), ph_range),
        },
        "ec_ms_cm": {
            "value": values.get("ec_ms_cm"),
            "threshold": ec_range,
            "status": _threshold_status(values.get("ec_ms_cm"), ec_range),
        },
        "ppfd_umol_m2_s": {
            "value": values.get("ppfd_umol_m2_s"),
            "threshold": ppfd_range,
            "status": _threshold_status(values.get("ppfd_umol_m2_s"), ppfd_range),
        },
    }

    vpd: dict[str, Any] = {
        "value_kpa": None,
        "threshold": None,
        "status": "NOT_PROVIDED",
    }
    temperature = values.get("temp_c")
    humidity = values.get("relative_humidity_pct")
    if temperature is not None and humidity is not None:
        saturation_vapor_pressure = 0.6108 * math.exp(
            17.27 * temperature / (temperature + 237.3)
        )
        vpd_value = saturation_vapor_pressure * (1 - humidity / 100)
        vpd_threshold = data["closed_loop_farming_rules"]["automated_alert_triggers"][
            "vpd_vapor_pressure_deficit_kpa"
        ].get(f"{growth_stage}_optimal")
        vpd = {
            "value_kpa": round(vpd_value, 4),
            "threshold": vpd_threshold,
            "status": _threshold_status(vpd_value, vpd_threshold),
        }

    alerts = []
    for field, result in evaluated.items():
        if result["status"] in {"BELOW_RANGE", "ABOVE_RANGE"}:
            alerts.append(
                {
                    "sensor": field,
                    "status": result["status"],
                    "action": "HUMAN_REVIEW_ONLY",
                }
            )
    if vpd["status"] in {"BELOW_RANGE", "ABOVE_RANGE"}:
        alerts.append(
            {
                "sensor": "vpd_kpa",
                "status": vpd["status"],
                "action": "HUMAN_REVIEW_ONLY",
            }
        )
    return {
        "species_id": species_id,
        "growth_stage": growth_stage,
        "time_of_day": time_of_day,
        "sensor_source": "CALLER_SUPPLIED_NOT_HARDWARE_VERIFIED",
        "sensor_results": evaluated,
        "vpd": vpd,
        "alerts": alerts,
        "threshold_source_status": "USER_PROVIDED_UNVERIFIED",
        "recommendation_status": "READ_ONLY_ADVISORY",
        "automatic_adjustment_allowed": False,
        "actuation_performed": False,
        "limitations": [
            "A range comparison is not an agronomic diagnosis or treatment recommendation.",
            "Missing/null thresholds are reported as unconfigured, never guessed.",
            "Sensor calibration, location, sampling interval, and hardware identity are not verified.",
        ],
    }


def record_sensor_assessment(
    species_id: str,
    readings: object,
    *,
    growth_stage: str,
    recorder: TelemetryLogRecorder,
    time_of_day: str = "day",
    toolset_path: str | Path | None = None,
) -> dict[str, Any]:
    """Explicitly append a local read-only assessment to engine telemetry."""
    report = evaluate_sensor_inputs(
        species_id,
        readings,
        growth_stage=growth_stage,
        time_of_day=time_of_day,
        toolset_path=toolset_path,
    )
    recorder.record_execution_event(
        "BOTANY_SENSOR_ASSESSED",
        "ADVISORY_ONLY",
        report,
    )
    return report


def propose_companion_pairs(
    species_ids: Sequence[str], *, toolset_path: str | Path | None = None
) -> dict[str, Any]:
    """Return candidate pairings only when both supplied profiles agree."""
    data = load_toolset(toolset_path)
    if (
        isinstance(species_ids, (str, bytes))
        or not isinstance(species_ids, Sequence)
        or not species_ids
        or len(species_ids) > 100
        or any(not isinstance(item, str) for item in species_ids)
    ):
        raise ValueError("species_ids must be a non-empty list of at most 100 IDs.")
    if len(set(species_ids)) != len(species_ids):
        raise ValueError("species_ids must not contain duplicates.")
    species = data["_species_index"]
    unknown = sorted(set(species_ids) - species.keys())
    if unknown:
        raise ValueError(f"Unknown species_id(s): {', '.join(unknown)}.")
    candidate_pairs = []
    excluded_pairs = []
    unresolved_pairs = []
    for left_id, right_id in combinations(species_ids, 2):
        left = species[left_id]["ecological_interactions"]
        right = species[right_id]["ecological_interactions"]
        antagonistic = right_id in left.get("antagonists", []) or left_id in right.get(
            "antagonists", []
        )
        if antagonistic:
            excluded_pairs.append(
                {"species_ids": [left_id, right_id], "status": "CONFLICT_IN_USER_DATA"}
            )
        elif right_id in left.get("companions", []) and left_id in right.get(
            "companions", []
        ):
            candidate_pairs.append(
                {"species_ids": [left_id, right_id], "status": "UNVERIFIED_CANDIDATE"}
            )
        else:
            unresolved_pairs.append(
                {"species_ids": [left_id, right_id], "status": "NO_RECIPROCAL_DATA"}
            )
    return {
        "selected_species": list(species_ids),
        "candidate_pairs": candidate_pairs,
        "excluded_pairs": excluded_pairs,
        "unresolved_pairs": unresolved_pairs,
        "source_status": "USER_PROVIDED_UNVERIFIED",
        "layout_status": "PAIR_FILTER_ONLY_NO_SPATIAL_LAYOUT",
        "manual_review_required": True,
        "planting_or_layout_executed": False,
        "limitations": [
            "Pair filtering does not account for cultivar, climate, soil, pests, competition, or local ecology.",
            "No coordinates, planting density, schedule, or physical placement plan is generated.",
        ],
    }


def assess_nutrient_loop(
    species_ids: Sequence[str], *, toolset_path: str | Path | None = None
) -> dict[str, Any]:
    """Report evidence gaps; supplied records have no validated N mass balance."""
    data = load_toolset(toolset_path)
    if (
        isinstance(species_ids, (str, bytes))
        or not isinstance(species_ids, Sequence)
        or len(species_ids) > 100
        or any(not isinstance(item, str) for item in species_ids)
    ):
        raise ValueError("species_ids must be a sequence of species IDs.")
    if len(set(species_ids)) != len(species_ids):
        raise ValueError("species_ids must not contain duplicates.")
    species = data["_species_index"]
    unknown = sorted(set(species_ids) - species.keys())
    if unknown:
        raise ValueError(f"Unknown species_id(s): {', '.join(unknown)}.")
    nitrogen_species = [
        item
        for item in ("phaseolus_vulgaris", "azolla_filiculoides")
        if item in species_ids
    ]
    required = data["closed_loop_farming_rules"]["nutrient_loop"][
        "calculation_requires"
    ]
    return {
        "species_reviewed": list(species_ids),
        "nitrogen_related_species_present": nitrogen_species,
        "status": "NOT_CALCULABLE_NO_VALIDATED_MASS_BALANCE",
        "missing_evidence": list(required),
        "nitrogen_input_estimate_mg": None,
        "self_sustaining_claim_allowed": False,
        "synthetic_fertilizer_free_claim_allowed": False,
        "graywater_or_aquaponic_advice": False,
        "physical_action_performed": False,
        "limitations": [
            "Species labels or nitrogen-fixation descriptions do not quantify nitrogen available to crops.",
            "No system transfer coefficients, water-quality testing, or measured nutrient balance were supplied.",
            "Graywater reuse and animal-feed suitability require separate local regulatory, pathogen, and contaminant review.",
        ],
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--toolset", type=Path, help="override the default JSON toolset"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("validate")
    sensor = commands.add_parser("analyze")
    sensor.add_argument("--species", required=True)
    sensor.add_argument("--stage", choices=sorted(STAGES), required=True)
    sensor.add_argument("--time-of-day", choices=("day", "night"), default="day")
    sensor.add_argument(
        "--readings", required=True, help="sensor readings as a JSON object"
    )
    guild = commands.add_parser("guild")
    guild.add_argument("--species", nargs="+", required=True)
    nutrient = commands.add_parser("nutrient-loop")
    nutrient.add_argument("--species", nargs="*", default=[])
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "validate":
            data = load_toolset(args.toolset)
            payload = {
                "status": "VALID",
                "version": data["module_metadata"]["version"],
                "species_ids": list(data["_species_index"]),
                "unmodeled_relationship_species": _unmodeled_relationships(data),
                "thresholds_unconfigured": [
                    f"{species_id}.{name}"
                    for species_id, row in data["_species_index"].items()
                    for name, value in row["environmental_thresholds"].items()
                    if value is None
                ],
                "automatic_adjustment_allowed": False,
            }
        elif args.command == "analyze":
            payload = evaluate_sensor_inputs(
                args.species,
                json.loads(args.readings),
                growth_stage=args.stage,
                time_of_day=args.time_of_day,
                toolset_path=args.toolset,
            )
        elif args.command == "guild":
            payload = propose_companion_pairs(args.species, toolset_path=args.toolset)
        else:
            payload = assess_nutrient_loop(args.species, toolset_path=args.toolset)
        print(json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False))
    except (OSError, ValueError, json.JSONDecodeError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
