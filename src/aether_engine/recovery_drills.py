"""Assigned, evidence-gated local software recovery drill protocols."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

_PROTOCOLS: tuple[dict[str, Any], ...] = (
    {
        "id": "restart-continuity",
        "level": 1,
        "name": "Restart continuity",
        "purpose": "Confirm saved tasks and events remain available after a local service restart.",
        "scope": "Disposable local software environment only; no cloud, hardware, or production target.",
        "prerequisites": ["Use a disposable local database or test fixture.", "Record the initial task and event counts."],
        "tasks": [
            {"id": "seed-records", "title": "Create a marker task and event", "acceptance": "Both records appear in the pre-restart export."},
            {"id": "restart-service", "title": "Restart the local service", "acceptance": "The service returns healthy without replacing the test database."},
            {"id": "verify-continuity", "title": "Verify saved records after restart", "acceptance": "The marker task and event match the pre-restart export."},
        ],
        "expectedEvents": ["recovery_drill.assigned", "recovery_drill.step_recorded", "recovery_drill.recorded_complete"],
        "behaviors": ["Do not retry ambiguous writes automatically.", "Preserve the original database.", "Record observed results, including failures."],
    },
    {
        "id": "backup-restore-roundtrip",
        "level": 2,
        "name": "Isolated backup and restore round-trip",
        "purpose": "Restore an application backup into a disposable database and compare its records.",
        "scope": "Disposable local source and destination only; never restore over a live database.",
        "prerequisites": ["Create a disposable source database.", "Record a baseline export hash and record counts.", "Choose a separate empty destination path."],
        "tasks": [
            {"id": "create-backup", "title": "Create and inspect a backup", "acceptance": "The backup exists, parses, and contains the expected schema version."},
            {"id": "restore-copy", "title": "Restore to a separate disposable destination", "acceptance": "Restore succeeds without targeting the source database."},
            {"id": "compare-records", "title": "Compare restored tasks and events", "acceptance": "Restored records and counts match the baseline."},
            {"id": "preserve-source", "title": "Confirm the source remains unchanged", "acceptance": "The source export hash and record counts still match the baseline."},
        ],
        "expectedEvents": ["recovery_drill.assigned", "recovery_drill.step_recorded", "recovery_drill.recorded_complete"],
        "behaviors": ["Keep source and restore destination distinct.", "Stop on hash or count mismatch.", "Do not describe restore as verified unless comparison evidence is recorded."],
    },
    {
        "id": "abrupt-stop-event-replay",
        "level": 3,
        "name": "Abrupt-stop event replay",
        "purpose": "Check acknowledged task and event writes remain consistent across an abrupt local process stop and restart.",
        "scope": "Automated test fixture or disposable local database only; no production process termination.",
        "prerequisites": ["Use a disposable test database.", "Capture each acknowledged write and its event identifier."],
        "tasks": [
            {"id": "write-markers", "title": "Write and acknowledge marker tasks and events", "acceptance": "Every response is acknowledged and identifiers are recorded."},
            {"id": "stop-test-process", "title": "Stop only the disposable test process abruptly", "acceptance": "The test process exits; no host or production process is targeted."},
            {"id": "restart-and-replay", "title": "Restart and replay the recorded event stream", "acceptance": "Every acknowledged event replays once with its original identifier and payload."},
            {"id": "check-consistency", "title": "Compare task, event, and replay counts", "acceptance": "Counts and payloads reconcile with the acknowledgement ledger."},
        ],
        "expectedEvents": ["recovery_drill.assigned", "recovery_drill.step_recorded", "recovery_drill.recorded_complete"],
        "behaviors": ["Do not repeat a write after an ambiguous acknowledgement.", "Preserve the acknowledgement ledger.", "Report missing or duplicate events as a failed drill."],
    },
    {
        "id": "corrupt-backup-rejection",
        "level": 4,
        "name": "Corrupt-backup rejection and rollback",
        "purpose": "Confirm malformed backup input is rejected without changing the existing database.",
        "scope": "Disposable local database only; never test destructive restore against production or Azure.",
        "prerequisites": ["Capture a baseline database export hash.", "Prepare a malformed backup fixture.", "Confirm the target is disposable and isolated."],
        "tasks": [
            {"id": "capture-baseline", "title": "Capture source state before the attempt", "acceptance": "The baseline export hash and counts are recorded."},
            {"id": "reject-invalid-backup", "title": "Attempt restore of the malformed fixture", "acceptance": "The application rejects the fixture with a controlled validation error."},
            {"id": "verify-rollback", "title": "Verify the source state is unchanged", "acceptance": "Post-attempt export hash, tasks, and events match the baseline."},
            {"id": "confirm-no-side-effects", "title": "Check event and task ledgers for unintended writes", "acceptance": "No partial restore or false completion event was recorded."},
        ],
        "expectedEvents": ["recovery_drill.assigned", "recovery_drill.step_recorded", "recovery_drill.recorded_complete"],
        "behaviors": ["Fail closed on malformed input.", "Preserve the last known-good source.", "Never mark completion on validation failure."],
    },
)


def recovery_drill_catalog() -> list[dict[str, Any]]:
    """Return a detached catalog suitable for read-only planner clients."""
    protocols = deepcopy(list(_PROTOCOLS))
    for protocol in protocols:
        protocol["behaviors"] = [
            {
                "id": "behavior-" + str(index + 1),
                "description": description,
            }
            for index, description in enumerate(protocol["behaviors"])
        ]
        protocol["completionRule"] = (
            "Every task and behavior check needs a result and evidence note; "
            "only all-pass results earn the recorded-complete mark."
        )
        protocol["completionMeaning"] = (
            "Operator-recorded software drill evidence only; not independent "
            "verification, hardware recovery, or certification."
        )
    return protocols


def build_recovery_drill_plan(drill_id: str, assignee: str) -> dict[str, Any]:
    """Build an assigned protocol plan; does not execute work or write records."""
    normalized_assignee = " ".join(assignee.split())
    if not normalized_assignee or len(normalized_assignee) > 120:
        raise ValueError("An assignee of 1 to 120 characters is required.")
    protocol = next(
        (item for item in recovery_drill_catalog() if item["id"] == drill_id),
        None,
    )
    if protocol is None:
        raise ValueError("Unknown recovery drill protocol.")
    plan = deepcopy(protocol)
    plan.update(
        {
            "status": "ASSIGNED",
            "assignedTo": normalized_assignee,
            "actionsExecuted": False,
            "taskRecordsCreated": False,
            "eventsRecorded": False,
            "completionMark": "UNCHECKED",
            "completionRule": "Every task and behavior check needs a result and evidence note; only all-pass results earn the recorded-complete mark.",
            "completionMeaning": "Operator-recorded software drill evidence only; not independent verification, hardware recovery, or certification.",
            "approvalRequiredForExecution": True,
        }
    )
    return plan


def validate_drill_evidence(drill_id: str, evidence: object) -> list[dict[str, str]]:
    """Validate task and behavior evidence without asserting its truth."""
    protocol = next(
        (item for item in recovery_drill_catalog() if item["id"] == drill_id),
        None,
    )
    if protocol is None:
        raise ValueError("Unknown recovery drill protocol.")
    if not isinstance(evidence, list):
        raise ValueError("Evidence must be a list of completed protocol steps.")
    ordered_ids = [
        *(f"task:{step['id']}" for step in protocol["tasks"]),
        *(f"behavior:{item['id']}" for item in protocol["behaviors"]),
    ]
    required_ids = set(ordered_ids)
    received: dict[str, dict[str, str]] = {}
    for item in evidence:
        if not isinstance(item, dict) or set(item) != {"checkId", "outcome", "evidence"}:
            raise ValueError("Each evidence item must contain only checkId, outcome, and evidence.")
        step_id = item["checkId"]
        outcome = item["outcome"]
        note = item["evidence"]
        if not isinstance(step_id, str) or step_id not in required_ids:
            raise ValueError("Evidence refers to an unknown protocol step.")
        if outcome not in {"passed", "failed", "blocked"}:
            raise ValueError("Each outcome must be passed, failed, or blocked.")
        if not isinstance(note, str) or len(note.strip()) < 12 or len(note) > 2000:
            raise ValueError("Each step requires an evidence note of 12 to 2000 characters.")
        if step_id in received:
            raise ValueError("Each protocol step may be recorded only once.")
        received[step_id] = {"outcome": outcome, "evidence": note.strip()}
    missing = required_ids - received.keys()
    if missing:
        raise ValueError("Evidence is required for every protocol step.")
    return [
        {"checkId": check_id, **received[check_id]}
        for check_id in ordered_ids
    ]
