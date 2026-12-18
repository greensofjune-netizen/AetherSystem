"""Aether R&D roadmap engine: planning, evidence, learning, and bounded control."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from .recovery_drills import build_recovery_drill_plan, recovery_drill_catalog
from .sequence_protocol import (
    assess_sequence_completion,
    execute_calculation_check,
    execute_sequence_plan,
)


@dataclass(frozen=True)
class RoadmapSnapshot:
    running_workspaces: int
    suspended_workspaces: int
    failed_validations: int
    running_validations: int
    failed_previews: int
    pending_previews: int
    chat_messages: int


CAPABILITIES = (
    {"id": "life-preservation-policy", "name": "Life-preservation invariant", "mode": "shared-policy-contract", "status": "available"},
    {"id": "command-bar", "name": "Workspace command bar", "mode": "approval-aware", "status": "available"},
    {"id": "health-timeline", "name": "System health timeline", "mode": "read-only", "status": "available"},
    {"id": "root-cause", "name": "Root-cause investigation", "mode": "advisory", "status": "available"},
    {"id": "task-synthesis", "name": "Task synthesis", "mode": "approval-aware", "status": "available"},
    {"id": "synchronicity", "name": "Synchronicity detector", "mode": "advisory", "status": "available"},
    {"id": "behavior-learning", "name": "Behavior learning", "mode": "opt-in", "status": "available"},
    {"id": "provenance-memory", "name": "Provenance memory", "mode": "auditable", "status": "available"},
    {"id": "proof-engine", "name": "Continuous proof engine", "mode": "read-only", "status": "available"},
    {"id": "daily-review", "name": "Daily Aether review", "mode": "advisory", "status": "available"},
    {"id": "cross-workspace", "name": "Cross-workspace coordination", "mode": "read-only", "status": "available"},
    {"id": "multimodal", "name": "Voice and screenshot inspection", "mode": "explicit", "status": "available"},
    {"id": "execution-sandbox", "name": "Execution sandbox", "mode": "approval-required", "status": "available"},
    {"id": "correction-loop", "name": "Human correction learning", "mode": "opt-in", "status": "available"},
    {"id": "recovery-drill-planner", "name": "Recovery drill protocols", "mode": "assigned-and-evidence-gated", "status": "available"},
    {"id": "task-sequence-planner", "name": "Dependency-aware task cascades", "mode": "bounded-advisory", "status": "available"},
    {"id": "calculation-recalibration", "name": "Numeric tolerance and recalibration check", "mode": "deterministic-bounded", "status": "available"},
    {"id": "semantic-comprehension", "name": "Ambiguity and counterfactual comparison", "mode": "caller-supplied-advisory", "status": "available"},
)


def resolve_command(message: str) -> dict[str, object]:
    text = " ".join(message.lower().split())
    if any(word in text for word in ("brief", "status", "attention", "unfinished")):
        action = "workspace_brief"
        intent = "Get a live workspace briefing"
    elif any(word in text for word in ("research", "compare evidence", "investigate evidence")):
        action = "research_review"
        intent = "Compare evidence and identify uncertainty"
    elif any(word in text for word in ("debug", "troubleshoot", "root cause")):
        action = "root_cause"
        intent = "Investigate likely root causes"
    elif any(word in text for word in ("test", "verify", "proof", "validate")):
        action = "run_validation"
        intent = "Prepare or review validation proof"
    elif any(word in text for word in ("health", "timeline", "events")):
        action = "health_timeline"
        intent = "Inspect system health events"
    elif any(word in text for word in ("cause", "failure", "error", "why")):
        action = "root_cause"
        intent = "Investigate likely root causes"
    elif any(word in text for word in ("create task", "todo", "plan", "break down")):
        action = "task_synthesis"
        intent = "Convert the request into testable tasks"
    elif any(word in text for word in ("pause", "suspend")):
        action = "suspend_workspace"
        intent = "Suspend the selected workspace"
    else:
        action = "clarify"
        intent = "Ask a focused clarification"
    return {
        "intent": intent,
        "action": action,
        "executed": False,
        "risk": "irreversible" if action in {"delete_workspace", "deploy_production"} else "bounded",
        "confirmationRequired": action not in {"workspace_brief", "health_timeline", "root_cause", "research_review", "task_synthesis", "clarify"},
    }


def synthesize_tasks(message: str, snapshot: RoadmapSnapshot) -> list[dict[str, object]]:
    tasks: list[dict[str, object]] = []
    if snapshot.failed_validations:
        tasks.append({"priority": 1, "title": "Resolve validation failures", "acceptance": "Focused failing checks pass and evidence is recorded.", "source": "live snapshot"})
    if snapshot.failed_previews:
        tasks.append({"priority": 2, "title": "Diagnose failed preview jobs", "acceptance": "Preview preflight passes or a root cause is recorded.", "source": "live snapshot"})
    if snapshot.pending_previews:
        tasks.append({"priority": 3, "title": "Review pending preview approvals", "acceptance": "Each approval has an explicit human decision.", "source": "live snapshot"})
    if snapshot.suspended_workspaces:
        tasks.append({"priority": 4, "title": "Resume or archive suspended workspaces", "acceptance": "A workspace owner chooses resume or archive.", "source": "live snapshot"})
    if not tasks:
        tasks.append({"priority": 10, "title": "Verify the requested outcome", "acceptance": "The requested behavior passes focused tests and appears in the proof record.", "source": message[:300]})
    return tasks


def recovery_drill_toolbox() -> dict[str, object]:
    return {
        "capability": "recovery-drill-planner",
        "protocolVersion": 1,
        "protocols": recovery_drill_catalog(),
        "executionAvailable": False,
        "assignmentRequiresConfirmation": True,
    }


def plan_recovery_drill(drill_id: str, assignee: str) -> dict[str, object]:
    return build_recovery_drill_plan(drill_id, assignee)


def plan_task_sequence(tasks: object) -> dict[str, object]:
    return execute_sequence_plan(tasks)


def verify_sequence_calculation(
    expected: object,
    actual: object,
    tolerance: object,
    *,
    attempt: int = 1,
) -> dict[str, object]:
    return execute_calculation_check(expected, actual, tolerance, attempt=attempt)


def assess_task_sequence_completion(
    plan: dict[str, object],
    outcomes: dict[str, str],
    evidence: dict[str, str],
) -> dict[str, object]:
    return assess_sequence_completion(plan, outcomes, evidence)


def problem_solving_plan(mode: str, question: str, snapshot: RoadmapSnapshot) -> dict[str, object]:
    question = question.strip()
    if not question or len(question) > 2000:
        raise ValueError("A question of at most 2000 characters is required.")
    steps = {
        "debugging": [
            "Reproduce the reported behavior and record the exact error.",
            "Compare a likely cause against the smallest available check.",
            "Review a proposed change and rerun the failing check after approval.",
        ],
        "research": [
            "Define the question and distinguish claims from available evidence.",
            "Compare attributable sources and plausible counterarguments.",
            "Record uncertainty and seek independent review before conclusions.",
        ],
        "planning": [
            "Define the desired outcome and acceptance criteria.",
            "Identify dependencies, risks, and the next actionable steps.",
            "Assign owners and verify each completed step against evidence.",
        ],
    }
    if mode not in steps:
        raise ValueError("Unknown problem-solving mode.")
    return {
        "mode": mode,
        "question": question,
        "steps": steps[mode],
        "workspaceSignals": {
            "failedValidations": snapshot.failed_validations,
            "failedPreviews": snapshot.failed_previews,
            "pendingApprovals": snapshot.pending_previews,
        },
        "limitations": ["Steps are suggestions; sources and checks have not been independently verified."],
        "actionsExecuted": False,
    }


def investigate_root_cause(snapshot: RoadmapSnapshot) -> dict[str, object]:
    hypotheses: list[dict[str, object]] = []
    if snapshot.failed_validations:
        hypotheses.append({"confidence": "high", "hypothesis": "A workspace change is inconsistent with validation checks.", "nextCheck": "Run the narrow failing validation and inspect its summary."})
    if snapshot.failed_previews:
        hypotheses.append({"confidence": "medium", "hypothesis": "Preview static preflight or snapshot content is failing.", "nextCheck": "Review the failed preview result summary and approval snapshot."})
    if snapshot.running_validations:
        hypotheses.append({"confidence": "low", "hypothesis": "Completion is temporarily blocked by active validation.", "nextCheck": "Wait for the worker result before adding duplicate runs."})
    if not hypotheses:
        hypotheses.append({"confidence": "high", "hypothesis": "No active failure signal is visible.", "nextCheck": "Check the health endpoint and latest proof record."})
    return {"hypotheses": hypotheses, "modelOutputControlsEvidence": True}


def detect_synchronicities(snapshot: RoadmapSnapshot) -> list[str]:
    signals: list[str] = []
    if snapshot.failed_validations and snapshot.failed_previews:
        signals.append("Validation and preview failures overlap: investigate one workspace change as a cluster.")
    if snapshot.running_validations and snapshot.chat_messages:
        signals.append("Active validation overlaps chat activity: preserve the latest user context as evidence.")
    if snapshot.pending_previews and snapshot.running_workspaces:
        signals.append("Preview approvals overlap runnable workspaces: completion may require a human decision.")
    if not signals:
        signals.append("No strong cross-signal synchronicity is currently visible.")
    return signals


def build_daily_review(snapshot: RoadmapSnapshot) -> dict[str, object]:
    return {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "runningWorkspaces": snapshot.running_workspaces,
            "suspendedWorkspaces": snapshot.suspended_workspaces,
            "failedValidations": snapshot.failed_validations,
            "runningValidations": snapshot.running_validations,
            "failedPreviews": snapshot.failed_previews,
            "pendingPreviews": snapshot.pending_previews,
        },
        "topTasks": synthesize_tasks("Generate a daily completion plan", snapshot),
        "synchronicities": detect_synchronicities(snapshot),
        "proofStatus": "ready" if not (snapshot.failed_validations or snapshot.failed_previews) else "attention_required",
    }
