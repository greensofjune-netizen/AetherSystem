"""Local manual-observation and synthetic-data tools for the T-FARM-001 pilot."""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

SCHEMA_VERSION = 1
PROJECT_ID = "T-FARM-001"
PILOT_SCOPE = "ONE_BED_MANUAL_OBSERVATION_AND_SYNTHETIC_SIMULATION"
MAX_DATASET_BYTES = 1_000_000
OBSERVATION_FIELDS = {
    "observation_id",
    "observed_at",
    "source",
    "plot_id",
    "plant_id",
    "growth_stage",
    "plant_height_cm",
    "max_support_gap_cm",
    "soil_moisture_pct",
    "air_temperature_c",
    "sunlight_hours",
    "visible_observations",
}
GROWTH_STAGES = {"seedling", "vegetative", "flowering", "fruiting", "unknown"}
OBSERVATION_TAGS = {
    "leaf_discoloration",
    "wilting_appearance",
    "visible_tissue_damage",
    "insect_seen",
    "none_observed",
    "not_assessed",
}
NUMERIC_BOUNDS = {
    "plant_height_cm": (0.0, 500.0),
    "max_support_gap_cm": (0.0, 200.0),
    "soil_moisture_pct": (0.0, 100.0),
    "air_temperature_c": (-30.0, 60.0),
    "sunlight_hours": (0.0, 24.0),
}
SUPPORT_INTERVAL_CM = 60.0
SIMULATED_OBSERVATIONS = (
    {
        "observation_id": "SIM-001",
        "observed_at": "2026-06-01T08:00:00+00:00",
        "source": "SIMULATED",
        "plot_id": "DEMO-BED",
        "plant_id": "DEMO-01",
        "growth_stage": "vegetative",
        "plant_height_cm": 42.0,
        "max_support_gap_cm": None,
        "soil_moisture_pct": 38.0,
        "air_temperature_c": 21.0,
        "sunlight_hours": 6.0,
        "visible_observations": ["none_observed"],
    },
    {
        "observation_id": "SIM-002",
        "observed_at": "2026-06-01T08:05:00+00:00",
        "source": "SIMULATED",
        "plot_id": "DEMO-BED",
        "plant_id": "DEMO-02",
        "growth_stage": "flowering",
        "plant_height_cm": 88.0,
        "max_support_gap_cm": 72.0,
        "soil_moisture_pct": 44.0,
        "air_temperature_c": 21.0,
        "sunlight_hours": 6.0,
        "visible_observations": ["leaf_discoloration"],
    },
    {
        "observation_id": "SIM-003",
        "observed_at": "2026-06-01T08:10:00+00:00",
        "source": "SIMULATED",
        "plot_id": "DEMO-BED",
        "plant_id": "DEMO-03",
        "growth_stage": "fruiting",
        "plant_height_cm": 124.0,
        "max_support_gap_cm": 55.0,
        "soil_moisture_pct": 51.0,
        "air_temperature_c": 22.0,
        "sunlight_hours": 7.0,
        "visible_observations": ["none_observed"],
    },
    {
        "observation_id": "SIM-004",
        "observed_at": "2026-06-01T08:15:00+00:00",
        "source": "SIMULATED",
        "plot_id": "DEMO-BED",
        "plant_id": "DEMO-04",
        "growth_stage": "unknown",
        "plant_height_cm": 66.0,
        "max_support_gap_cm": None,
        "soil_moisture_pct": None,
        "air_temperature_c": None,
        "sunlight_hours": None,
        "visible_observations": ["not_assessed"],
    },
)


def empty_dataset() -> dict[str, Any]:
    """Return a valid, empty dataset ready for manually entered observations."""
    return {
        "schema_version": SCHEMA_VERSION,
        "project_id": PROJECT_ID,
        "pilot_scope": PILOT_SCOPE,
        "observations": [],
    }


def simulated_dataset() -> dict[str, Any]:
    """Return clearly labeled example data; values are not field measurements."""
    return {
        **empty_dataset(),
        "observations": [
            {**row, "visible_observations": list(row["visible_observations"])}
            for row in SIMULATED_OBSERVATIONS
        ],
    }


def _validate_text(value: object, field: str, *, max_length: int = 80) -> str:
    if (
        not isinstance(value, str)
        or not value.strip()
        or len(value.strip()) > max_length
        or any(ord(char) < 32 for char in value)
    ):
        raise ValueError(
            f"{field} must be non-empty plain text of at most {max_length} characters."
        )
    return value.strip()


def validate_dataset(dataset: object) -> dict[str, Any]:
    """Validate the dataset shape and bounds without changing its evidence class."""
    if not isinstance(dataset, dict) or set(dataset) != {
        "schema_version",
        "project_id",
        "pilot_scope",
        "observations",
    }:
        raise ValueError(
            "Farm dataset must contain exactly the required top-level fields."
        )
    if (
        isinstance(dataset["schema_version"], bool)
        or not isinstance(dataset["schema_version"], int)
        or dataset["schema_version"] != SCHEMA_VERSION
        or dataset["project_id"] != PROJECT_ID
        or dataset["pilot_scope"] != PILOT_SCOPE
    ):
        raise ValueError("Farm dataset version, project, or pilot scope is invalid.")
    observations = dataset["observations"]
    if not isinstance(observations, list) or len(observations) > 10_000:
        raise ValueError("Farm observations must be a list of at most 10,000 rows.")

    seen_ids: set[str] = set()
    for row in observations:
        if not isinstance(row, dict) or set(row) != OBSERVATION_FIELDS:
            raise ValueError(
                "Each observation must contain exactly the documented fields."
            )
        observation_id = _validate_text(row["observation_id"], "observation_id")
        if observation_id in seen_ids:
            raise ValueError("observation_id values must be unique.")
        seen_ids.add(observation_id)
        if not isinstance(row["source"], str) or row["source"] not in {
            "MANUAL",
            "SIMULATED",
        }:
            raise ValueError("Observation source must be MANUAL or SIMULATED.")
        _validate_text(row["plot_id"], "plot_id")
        _validate_text(row["plant_id"], "plant_id")
        if (
            not isinstance(row["growth_stage"], str)
            or row["growth_stage"] not in GROWTH_STAGES
        ):
            raise ValueError("growth_stage is not a supported observation category.")
        observed_at = _validate_text(row["observed_at"], "observed_at", max_length=64)
        try:
            timestamp = datetime.fromisoformat(observed_at)
        except ValueError as error:
            raise ValueError("observed_at must be an ISO 8601 timestamp.") from error
        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise ValueError("observed_at must include a timezone offset.")
        for field, (minimum, maximum) in NUMERIC_BOUNDS.items():
            value = row[field]
            if value is not None and (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or not minimum <= value <= maximum
            ):
                raise ValueError(f"{field} is outside the pilot's documented bounds.")
        tags = row["visible_observations"]
        if (
            not isinstance(tags, list)
            or any(
                not isinstance(tag, str) or tag not in OBSERVATION_TAGS for tag in tags
            )
            or len(tags) != len(set(tags))
        ):
            raise ValueError(
                "visible_observations contains an unsupported or duplicate tag."
            )
    return dataset


def analyze_dataset(dataset: object) -> dict[str, Any]:
    """Summarize collected values and emit cautious inspection prompts only."""
    valid = validate_dataset(dataset)
    rows = valid["observations"]
    source_counts = {
        source: sum(row["source"] == source for row in rows)
        for source in ("MANUAL", "SIMULATED")
    }
    if not rows:
        evidence_status = "NO_OBSERVATIONS"
    elif source_counts["MANUAL"] and source_counts["SIMULATED"]:
        evidence_status = "MIXED_MANUAL_AND_SIMULATED"
    elif source_counts["MANUAL"]:
        evidence_status = "MANUAL_OBSERVATIONS_PRESENT"
    else:
        evidence_status = "SYNTHETIC_ONLY_NOT_FIELD_EVIDENCE"

    ranges: dict[str, dict[str, float | int] | None] = {}
    for field in NUMERIC_BOUNDS:
        values = [float(row[field]) for row in rows if row[field] is not None]
        ranges[field] = (
            {
                "count": len(values),
                "min": min(values),
                "max": max(values),
                "mean": sum(values) / len(values),
            }
            if values
            else None
        )

    prompts = []
    gaps = [
        row
        for row in rows
        if row["max_support_gap_cm"] is not None
        and row["max_support_gap_cm"] > SUPPORT_INTERVAL_CM
    ]
    if gaps:
        prompts.append(
            "Human review: compare the recorded support gap(s) with the draft's "
            f"{SUPPORT_INTERVAL_CM:g} cm spacing target; this comparison does not "
            "establish support adequacy or safety."
        )
    if rows and not any(row["max_support_gap_cm"] is not None for row in rows):
        prompts.append(
            "If supports are present, measure the largest vertical gap between "
            "adjacent tie points before comparing it with the draft target."
        )
    observed_tags = {
        tag
        for row in rows
        for tag in row["visible_observations"]
        if tag not in {"none_observed", "not_assessed"}
    }
    if observed_tags:
        prompts.append(
            "Human review: repeat and document the visible observation(s) "
            f"{', '.join(sorted(observed_tags))}; this tool does not diagnose plant health."
        )
    missing_soil_readings = sum(row["soil_moisture_pct"] is None for row in rows)
    if rows and missing_soil_readings:
        prompts.append(
            f"{missing_soil_readings} observation(s) have no soil-moisture probe "
            "reading; leave missing values blank rather than estimating a percentage."
        )
    if not rows:
        prompts.append(
            "Record a dated manual observation before drawing field conclusions."
        )

    return {
        "project_id": PROJECT_ID,
        "pilot_scope": PILOT_SCOPE,
        "evidence_status": evidence_status,
        "observation_count": len(rows),
        "source_counts": source_counts,
        "numeric_summaries": ranges,
        "inspection_prompts": prompts,
        "recommendation_status": "ADVISORY_INSPECTION_PROMPTS_ONLY",
        "physical_actions_performed": False,
        "agronomic_diagnosis_performed": False,
        "limitations": [
            "Synthetic rows are examples and are not field measurements.",
            "Manual values are observer-reported, not independently instrument-verified.",
            "No crop diagnosis, treatment, yield, structural-load, UV, root-safety, or field-safety claim is made.",
            "No printer, robot, network, or other physical equipment is controlled.",
        ],
    }


def _read_dataset(path: Path) -> dict[str, Any]:
    if path.is_symlink() or not path.is_file():
        raise ValueError("Input dataset is missing or is a symlink.")
    if path.stat().st_size > MAX_DATASET_BYTES:
        raise ValueError("Input dataset exceeds the 1 MB size limit.")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError("Input dataset could not be read as JSON.") from error
    return validate_dataset(data)


def _emit_json(payload: dict[str, Any], output: Path | None) -> None:
    serialized = (
        json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    )
    if output is None:
        sys.stdout.write(serialized)
        return
    output = output.expanduser()
    output.parent.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(serialized)
            stream.flush()
            os.fsync(stream.fileno())
    except OSError:
        output.unlink(missing_ok=True)
        raise


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("template", "simulate"):
        command = commands.add_parser(name)
        command.add_argument(
            "--output",
            type=Path,
            help="new JSON output path; refuses to overwrite an existing file",
        )
    analyze = commands.add_parser("analyze")
    analyze.add_argument("input", type=Path)
    analyze.add_argument("--output", type=Path)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "template":
            payload = empty_dataset()
        elif args.command == "simulate":
            payload = simulated_dataset()
        else:
            payload = analyze_dataset(_read_dataset(args.input))
        _emit_json(payload, args.output)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
