"""Bounded task sequencing and numeric recalibration protocol."""

from __future__ import annotations

import re
from collections.abc import Mapping
from decimal import Decimal, InvalidOperation
from typing import Any, cast

from .engine_core import EngineCapability, EngineOrchestrator

MAX_SEQUENCE_STEPS = 32
MAX_RECALIBRATIONS = 2
_STEP_ID = re.compile(r"^[a-z][a-z0-9._-]{0,63}$")


def _text(value: object, field: str, maximum: int) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f"{field} must be non-empty text of at most {maximum} characters.")
    return value.strip()


def plan_task_sequence(tasks: object) -> dict[str, Any]:
    """Validate and topologically order an advisory sequence without executing it."""
    if not isinstance(tasks, list) or not 1 <= len(tasks) <= MAX_SEQUENCE_STEPS:
        raise ValueError(f"A sequence must contain 1 to {MAX_SEQUENCE_STEPS} tasks.")
    normalized: dict[str, dict[str, Any]] = {}
    for item in tasks:
        if not isinstance(item, Mapping):
            raise ValueError("Every sequence task must be an object.")
        allowed = {"id", "title", "depends_on", "acceptance", "required_inputs", "assumptions", "unit_checks", "calculation_method", "verification_method"}
        if set(item) - allowed:
            raise ValueError("Sequence task contains unsupported fields.")
        identifier = _text(item.get("id"), "Task id", 64)
        if not _STEP_ID.fullmatch(identifier) or identifier in normalized:
            raise ValueError("Task ids must be unique lowercase identifiers.")
        dependencies = item.get("depends_on", [])
        if not isinstance(dependencies, list) or any(not isinstance(value, str) for value in dependencies):
            raise ValueError(f"Dependencies for {identifier} must be a list of task ids.")
        if len(set(dependencies)) != len(dependencies) or identifier in dependencies:
            raise ValueError(f"Dependencies for {identifier} contain duplicates or a self-reference.")
        normalized[identifier] = {
            "id": identifier,
            "title": _text(item.get("title"), "Task title", 200),
            "depends_on": list(dependencies),
            "acceptance": _text(item.get("acceptance"), "Acceptance criteria", 500),
            "required_inputs": _string_list(item.get("required_inputs", []), "required_inputs"),
            "assumptions": _string_list(item.get("assumptions", []), "assumptions"),
            "unit_checks": _string_list(item.get("unit_checks", []), "unit_checks"),
            "calculation_method": _optional_text(item.get("calculation_method"), 300),
            "verification_method": _optional_text(item.get("verification_method"), 300),
        }
    for identifier, task in normalized.items():
        missing = set(task["depends_on"]) - normalized.keys()
        if missing:
            raise ValueError(f"Task {identifier} depends on unknown task(s): {', '.join(sorted(missing))}.")

    ready = [identifier for identifier, task in normalized.items() if not task["depends_on"]]
    ordered: list[dict[str, Any]] = []
    completed: set[str] = set()
    while ready:
        identifier = ready.pop(0)
        if identifier in completed:
            continue
        completed.add(identifier)
        task = normalized[identifier]
        ordered.append({**task, "status": "PENDING", "calculation_status": "NOT_RUN"})
        for candidate, value in normalized.items():
            if candidate not in completed and candidate not in ready and set(value["depends_on"]) <= completed:
                ready.append(candidate)
    if len(ordered) != len(normalized):
        raise ValueError("Task dependencies contain a cycle.")
    return {
        "protocol": "AETHER_SEQUENCE_V1",
        "status": "PLANNED",
        "steps": ordered,
        "maximum_recalibrations": MAX_RECALIBRATIONS,
        "completion_mark": "UNCHECKED",
        "events": ["sequence.planned"],
        "actions_executed": False,
        "self_modification": False,
        "completion_rule": "Every step must meet acceptance criteria and pass numeric checks within tolerance.",
    }


def _string_list(value: object, field: str) -> list[str]:
    if not isinstance(value, list) or any(not isinstance(item, str) or not item.strip() or len(item) > 300 for item in value):
        raise ValueError(f"{field} must be a list of non-empty strings up to 300 characters each.")
    return [item.strip() for item in value]


def _optional_text(value: object, maximum: int) -> str | None:
    if value is None:
        return None
    return _text(value, "Calculation method", maximum)


def _decimal(value: object, field: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (str, int, float, Decimal)):
        raise ValueError(f"{field} must be a finite numeric value.")
    if len(str(value)) > 128:
        raise ValueError(f"{field} is too long.")
    try:
        result = Decimal(str(value))
    except InvalidOperation as error:
        raise ValueError(f"{field} must be a finite numeric value.") from error
    if not result.is_finite():
        raise ValueError(f"{field} must be a finite numeric value.")
    return result


def check_calculation(
    expected: object,
    actual: object,
    tolerance: object,
    *,
    attempt: int = 1,
) -> dict[str, object]:
    """Compare decimal values and request bounded recalibration on mismatch."""
    if type(attempt) is not int or not 1 <= attempt <= MAX_RECALIBRATIONS + 1:
        raise ValueError(f"attempt must be an integer from 1 to {MAX_RECALIBRATIONS + 1}.")
    expected_value = _decimal(expected, "expected")
    actual_value = _decimal(actual, "actual")
    tolerance_value = _decimal(tolerance, "tolerance")
    if tolerance_value < 0:
        raise ValueError("tolerance cannot be negative.")
    error = abs(expected_value - actual_value)
    passed = error <= tolerance_value
    status = "VERIFIED" if passed else (
        "RECALIBRATION_REQUIRED" if attempt <= MAX_RECALIBRATIONS else "BLOCKED_RECALIBRATION_LIMIT"
    )
    events = ["calculation.verified"] if passed else ["calculation.miscalculation_detected"]
    if status == "RECALIBRATION_REQUIRED":
        events.append("calculation.recalibration_required")
    elif status == "BLOCKED_RECALIBRATION_LIMIT":
        events.append("calculation.recalibration_limit_reached")
    return {
        "status": status,
        "expected": str(expected_value),
        "actual": str(actual_value),
        "absolute_error": str(error),
        "tolerance": str(tolerance_value),
        "attempt": attempt,
        "recalibrations_remaining": max(0, MAX_RECALIBRATIONS - attempt + 1) if not passed else MAX_RECALIBRATIONS,
        "events": events,
        "completion_mark": "CHECKED" if passed else "UNCHECKED",
        "result_replaced_silently": False,
    }


def assess_sequence_completion(
    plan: Mapping[str, Any],
    outcomes: Mapping[str, str],
    evidence: Mapping[str, str],
) -> dict[str, object]:
    """Mark a plan complete only when every step is verified with evidence."""
    steps = plan.get("steps")
    if not isinstance(steps, list) or not steps:
        raise ValueError("A valid planned sequence is required.")
    required = {item.get("id") for item in steps if isinstance(item, Mapping)}
    if len(required) != len(steps) or set(outcomes) != required or set(evidence) != required:
        raise ValueError("An outcome and evidence note are required for every planned step and no others.")
    if any(value not in {"VERIFIED", "RECALIBRATION_REQUIRED", "BLOCKED_RECALIBRATION_LIMIT", "ERROR_DETECTED"} for value in outcomes.values()):
        raise ValueError("Unknown sequence outcome.")
    dependency_map = {
        str(step["id"]): set(step.get("depends_on", []))
        for step in steps
        if isinstance(step, Mapping)
    }
    for identifier, dependencies in dependency_map.items():
        if outcomes[identifier] == "VERIFIED" and any(
            outcomes[dependency] != "VERIFIED" for dependency in dependencies
        ):
            raise ValueError(
                f"Task {identifier} cannot be verified before its dependencies pass."
            )
    if any(not isinstance(note, str) or len(note.strip()) < 12 or len(note) > 2000 for note in evidence.values()):
        raise ValueError("Each sequence step requires an evidence note of 12 to 2000 characters.")
    complete = all(value == "VERIFIED" for value in outcomes.values())
    errors_detected = any(value == "ERROR_DETECTED" for value in outcomes.values())
    return {
        "status": "RECORDED_COMPLETE" if complete else "INCOMPLETE",
        "completion_mark": "CHECKED" if complete else "UNCHECKED",
        "outcomes": dict(outcomes),
        "evidence_recorded": {identifier: True for identifier in required},
        "events": (
            ["sequence.completed"]
            if complete
            else (["sequence.error_detected", "sequence.incomplete"] if errors_detected else ["sequence.incomplete"])
        ),
        "error_detected": errors_detected,
        "downstream_completion_allowed": not errors_detected and complete,
        "actions_executed": False,
        "independent_verification": False,
    }


_SEQUENCE_ENGINE = EngineOrchestrator()
_SEQUENCE_CAPABILITY = EngineCapability("planning.task-sequence", plan_task_sequence)
_SEQUENCE_ENGINE.register(_SEQUENCE_CAPABILITY)


def _handle_calculation_check(request: Mapping[str, object]) -> dict[str, object]:
    attempt = cast(int, request.get("attempt", 1))
    return check_calculation(
        request.get("expected"),
        request.get("actual"),
        request.get("tolerance"),
        attempt=attempt,
    )


_NUMERIC_CHECK_CAPABILITY = EngineCapability(
    "calculation.recalibration-check", _handle_calculation_check
)
_SEQUENCE_ENGINE.register(_NUMERIC_CHECK_CAPABILITY)


def execute_sequence_plan(tasks: object) -> dict[str, Any]:
    return _SEQUENCE_ENGINE.execute(_SEQUENCE_CAPABILITY, tasks)


def execute_calculation_check(
    expected: object, actual: object, tolerance: object, *, attempt: int = 1
) -> dict[str, object]:
    return _SEQUENCE_ENGINE.execute(
        _NUMERIC_CHECK_CAPABILITY,
        {"expected": expected, "actual": actual, "tolerance": tolerance, "attempt": attempt},
    )
