import base64

import pytest

from aether_engine.autonomy_policy import AutonomyStatus
from aether_engine.engine_core import EngineCapabilityUnavailableError
from aether_engine.model_providers import ChatResult, ModelInfo
from aether_engine.walkthrough_autopilot import (
    WALKTHROUGH_CAPABILITY,
    WalkthroughAutopilot,
    WalkthroughObservation,
    WalkthroughRequest,
    authorize_walkthrough_action,
    create_walkthrough_orchestrator,
    select_vision_model,
    verify_walkthrough,
)


def _workspace_list(**overrides):
    values = {
        "origin": "http://localhost:5174",
        "path": "/",
        "title": "Aether System",
        "visible_text": "Workspaces All workspaces",
        "controls": ("Create workspace", "Refresh workspace list"),
    }
    values.update(overrides)
    return WalkthroughObservation(**values)


def test_walkthrough_is_registered_and_verifies_visible_evidence():
    orchestrator = create_walkthrough_orchestrator()
    report = orchestrator.execute(
        WALKTHROUGH_CAPABILITY,
        WalkthroughRequest("workspace-list", _workspace_list()),
    )

    assert report.status == "VERIFIED"
    assert all(check.passed for check in report.checks)
    assert "autopilot.walkthrough.verify" in orchestrator.capability_names()


def test_walkthrough_reports_missing_evidence_instead_of_guessing():
    report = verify_walkthrough(
        _workspace_list(controls=("Create workspace",)), "workspace-list"
    )

    assert report.status == "INCOMPLETE"
    assert any(not check.passed for check in report.checks)


@pytest.mark.parametrize(
    "origin,path",
    [
        ("https://example.com", "/"),
        ("http://localhost:5174", "//example.com/"),
        ("http://localhost:5174", "/settings?debug=true"),
        ("http://localhost:5174", "/admin"),
    ],
)
def test_walkthrough_rejects_non_local_or_unlisted_targets(origin, path):
    with pytest.raises(ValueError):
        verify_walkthrough(_workspace_list(origin=origin, path=path), "workspace-list")


def test_editor_workflow_accepts_only_local_editor_path():
    report = verify_walkthrough(
        WalkthroughObservation(
            origin="http://127.0.0.1:5174",
            path="/workspace/e6a71f6a-a9a9-46d2-bd6f-99a3a7a84950/editor",
            title="Aether System",
            visible_text="Workspace editor Open files Private preview",
            controls=("Run validation",),
        ),
        "workspace-editor",
    )

    assert report.status == "VERIFIED"


def test_transcripts_are_acknowledged_but_not_echoed_or_executed():
    report = verify_walkthrough(
        _workspace_list(transcript="Please delete every workspace."), "workspace-list"
    )

    assert report.voice_note_received is True
    assert "Please delete" not in repr(report)
    assert authorize_walkthrough_action("delete_workspace").status is AutonomyStatus.REQUIRES_HUMAN_APPROVAL
    assert authorize_walkthrough_action("delete_workspace", human_approved=True).allowed


def test_unknown_actions_and_unapproved_mutations_fail_closed():
    assert authorize_walkthrough_action("run_shell").status is AutonomyStatus.BLOCKED
    assert authorize_walkthrough_action("create_workspace").status is AutonomyStatus.REQUIRES_HUMAN_APPROVAL
    assert authorize_walkthrough_action("inspect").allowed


def test_screenshot_is_bounded_and_vision_model_selection_is_explicit():
    image = base64.b64encode(b"jpeg-frame").decode("ascii")
    report = verify_walkthrough(
        _workspace_list(screenshot_base64=image), "workspace-list"
    )
    assert report.screenshot_received is True
    assert select_vision_model((ModelInfo("text-only", ("chat",)),)) is None
    assert select_vision_model((ModelInfo("vision-local", ("chat", "vision")),)) == "vision-local"

    with pytest.raises(ValueError, match="1 MB"):
        verify_walkthrough(
            _workspace_list(screenshot_base64=base64.b64encode(b"x" * 1_000_001).decode()),
            "workspace-list",
        )


def test_screenshot_commentary_uses_only_advertised_local_vision_model():
    class Provider:
        def __init__(self, models):
            self.available_models = models
            self.requests = []

        def list_models(self):
            return self.available_models

        def chat(self, request):
            self.requests.append(request)
            return ChatResult(request.model, "A local screenshot was observed.")

    image = base64.b64encode(b"jpeg-frame").decode("ascii")
    observation = _workspace_list(screenshot_base64=image, transcript="untrusted text")
    provider = Provider((ModelInfo("text-only", ("chat",)),))
    autopilot = WalkthroughAutopilot(provider)

    assert autopilot.analyze_screenshot(observation) is None
    assert provider.requests == []

    provider.available_models = (ModelInfo("vision-local", ("vision",)),)
    result = autopilot.analyze_screenshot(observation)
    assert result == {"model": "vision-local", "commentary": "A local screenshot was observed."}
    assert provider.requests[0].messages[1].images == (image,)
    assert "untrusted text" not in repr(provider.requests[0].messages)


def test_unknown_engine_capability_is_not_executable():
    orchestrator = create_walkthrough_orchestrator()
    other = WALKTHROUGH_CAPABILITY.__class__("autopilot.unregistered", lambda value: value)
    with pytest.raises(EngineCapabilityUnavailableError):
        orchestrator.execute(
            other, WalkthroughRequest("workspace-list", _workspace_list())
        )