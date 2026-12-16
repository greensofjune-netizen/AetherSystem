from aether_engine.repair_orchestrator import (
    READ_TOOLS,
    REPAIR_WORKERS,
    TOOL_IDS,
    build_repair_plan,
)


def test_repair_plan_has_named_workers_and_bounded_actions():
    plan = build_repair_plan("The API returns 500 after migration")

    assert plan["status"] == "PROPOSED"
    assert plan["executed"] is False
    assert plan["approvalRequired"] is True
    assert {worker["role"] for worker in plan["workers"]} == {
        "diagnostician",
        "patch_designer",
        "test_verifier",
        "safety_reviewer",
    }
    assert "python_compile" in plan["actions"]
    assert "apply_workspace_patch" in plan["mutationTools"]


def test_repair_tool_catalog_is_explicit():
    assert len(REPAIR_WORKERS) == 4
    assert "git_status" in TOOL_IDS
    assert "apply_workspace_patch" in TOOL_IDS
    assert not any(action.id == "delete_workspace" for action in READ_TOOLS)
