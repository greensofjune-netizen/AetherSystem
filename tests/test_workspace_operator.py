from aether_engine.workspace_operator import (
    LEDGER_KINDS,
    WorkspaceObservation,
    build_synchronicity_hint,
)


def test_workspace_operator_requirements_are_ranked_and_complete():
    blocked = WorkspaceObservation(
        workspace_id="workspace-1",
        workspace_status="suspended",
        validation_failed=2,
        validation_running=1,
        preview_failed=1,
        preview_pending=1,
        chat_count=3,
    )
    requirements = blocked.to_requirements()

    assert [item["priority"] for item in requirements] == [1, 2, 3, 4, 5]
    assert requirements[0]["action"] == "resume_workspace"
    assert "root-cause cluster" in build_synchronicity_hint(blocked)


def test_workspace_operator_reports_completion_only_when_clear():
    clear = WorkspaceObservation(
        workspace_id="workspace-1",
        workspace_status="running",
        validation_failed=0,
        validation_running=0,
        preview_failed=0,
        preview_pending=0,
        chat_count=0,
    )

    assert clear.to_requirements() == [
        {"priority": 10, "action": "complete", "reason": "No blocking requirements are currently detected."}
    ]
    assert LEDGER_KINDS == frozenset({"task", "event", "behavior", "synchronicity"})
