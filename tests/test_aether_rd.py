from aether_engine.aether_rd import (
    CAPABILITIES,
    RoadmapSnapshot,
    build_daily_review,
    detect_synchronicities,
    investigate_root_cause,
    problem_solving_plan,
    resolve_command,
    synthesize_tasks,
)
from aether_engine.recovery_drills import (
    build_recovery_drill_plan,
    recovery_drill_catalog,
    validate_drill_evidence,
)


def test_rd_command_and_planning_are_bounded():
    command = resolve_command("brief me on unfinished work")
    assert command["action"] == "workspace_brief"
    assert command["executed"] is False

    destructive = resolve_command("suspend the workspace")
    assert destructive["action"] == "suspend_workspace"
    assert destructive["confirmationRequired"] is True


def test_problem_solving_modes_are_advisory():
    for request, expected_action in (
        ("debug a failing API", "root_cause"),
        ("research competing evidence", "research_review"),
        ("plan the next steps", "task_synthesis"),
    ):
        result = resolve_command(request)
        assert result["action"] == expected_action
        assert result["executed"] is False
        assert result["confirmationRequired"] is False


def test_rd_snapshot_drives_proof_and_root_cause():
    snapshot = RoadmapSnapshot(
        running_workspaces=1,
        suspended_workspaces=1,
        failed_validations=2,
        running_validations=1,
        failed_previews=1,
        pending_previews=1,
        chat_messages=3,
    )

    tasks = synthesize_tasks("finish the workspace", snapshot)
    assert tasks[0]["title"] == "Resolve validation failures"

    report = investigate_root_cause(snapshot)
    assert report["modelOutputControlsEvidence"] is True
    assert detect_synchronicities(snapshot)

    review = build_daily_review(snapshot)
    assert review["proofStatus"] == "attention_required"
    assert len(CAPABILITIES) == 18
    assert {item["id"] for item in CAPABILITIES} >= {
        "recovery-drill-planner",
        "task-sequence-planner",
        "calculation-recalibration",
        "life-preservation-policy",
        "semantic-comprehension",
    }


def test_problem_solving_plans_are_suggestions_not_completed_work():
    snapshot = RoadmapSnapshot(1, 0, 2, 0, 1, 0, 0)
    for mode in ("debugging", "research", "planning"):
        plan = problem_solving_plan(mode, "Investigate the issue", snapshot)
        assert plan["mode"] == mode
        assert len(plan["steps"]) == 3
        assert plan["workspaceSignals"]["failedValidations"] == 2
        assert plan["actionsExecuted"] is False
        assert plan["limitations"]


def test_recovery_drill_protocols_are_ordered_and_never_precomplete():
    catalog = recovery_drill_catalog()
    assert [item["level"] for item in catalog] == [1, 2, 3, 4]
    assert all(item["tasks"] and item["expectedEvents"] and item["behaviors"] for item in catalog)

    plan = build_recovery_drill_plan("restart-continuity", "Aether operator")
    assert plan["status"] == "ASSIGNED"
    assert plan["completionMark"] == "UNCHECKED"
    assert plan["actionsExecuted"] is False
    assert plan["taskRecordsCreated"] is False
    assert plan["eventsRecorded"] is False
    assert plan["approvalRequiredForExecution"] is True
    assert "not independent verification" in plan["completionMeaning"]


def test_recovery_drill_evidence_requires_every_step_and_preserves_order():
    protocol = recovery_drill_catalog()[0]
    check_ids = [
        *(f"task:{step['id']}" for step in protocol["tasks"]),
        *(f"behavior:{item['id']}" for item in protocol["behaviors"]),
    ]
    evidence = [
        {"checkId": check_id, "outcome": "passed", "evidence": f"Verified {check_id} in isolated local test."}
        for check_id in check_ids
    ]
    assert validate_drill_evidence(protocol["id"], evidence) == evidence

    try:
        validate_drill_evidence(protocol["id"], evidence[:-1])
    except ValueError as error:
        assert "every protocol step" in str(error)
    else:
        raise AssertionError("Incomplete recovery drill evidence was accepted.")

    try:
        build_recovery_drill_plan("restart-continuity", " ")
    except ValueError as error:
        assert "assignee" in str(error)
    else:
        raise AssertionError("An unassigned recovery drill was accepted.")
