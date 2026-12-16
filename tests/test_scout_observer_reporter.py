from aether_engine.scout_observer_reporter import (
    approval_matrix,
    build_report,
    observe_state,
    scout_workspace,
)


def test_scout_observer_reporter_are_read_only(tmp_path):
    report = build_report("Baseline evidence", [observe_state({"api": "healthy"})])

    assert report["status"] == "UNVERIFIED"
    assert report["actionsExecuted"] is False
    assert report["reportSha256"]


def test_scout_scope_is_allowlisted(tmp_path):
    import pytest

    with pytest.raises(ValueError):
        scout_workspace(str(tmp_path), "arbitrary-command")


def test_approval_matrix_names_mutation_boundaries():
    matrix = approval_matrix()
    actions = {item["action"] for item in matrix["humanApprovalRequired"]}

    assert "workspace_mutation" in actions
    assert "external_write" in actions
    assert "cloud_deployment" in actions
    assert "credential_change" in actions
    assert "delete_or_restore" in actions
    assert "independent_review" in actions
