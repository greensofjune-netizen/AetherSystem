"""Workspace observation, task planning, and bounded interactive control."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

LEDGER_KINDS = frozenset({"task", "event", "behavior", "synchronicity"})


@dataclass(frozen=True)
class WorkspaceObservation:
    workspace_id: str
    workspace_status: str
    validation_failed: int
    validation_running: int
    preview_failed: int
    preview_pending: int
    chat_count: int

    def to_requirements(self) -> list[dict[str, object]]:
        requirements: list[dict[str, object]] = []
        if self.workspace_status == "suspended":
            requirements.append({"priority": 1, "action": "resume_workspace", "reason": "The workspace is suspended."})
        if self.validation_failed:
            requirements.append({"priority": 2, "action": "run_validation", "reason": f"{self.validation_failed} validation run(s) failed."})
        if self.preview_failed:
            requirements.append({"priority": 3, "action": "review_preview", "reason": f"{self.preview_failed} preview job(s) failed."})
        if self.validation_running:
            requirements.append({"priority": 4, "action": "monitor_validation", "reason": f"{self.validation_running} validation run(s) are running."})
        if self.preview_pending:
            requirements.append({"priority": 5, "action": "review_preview_approvals", "reason": f"{self.preview_pending} preview approval(s) are pending."})
        if not requirements:
            requirements.append({"priority": 10, "action": "complete", "reason": "No blocking requirements are currently detected."})
        return requirements


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def build_synchronicity_hint(observation: WorkspaceObservation) -> str:
    if observation.validation_failed and observation.preview_failed:
        return "Validation failures and preview failures overlap; inspect the same workspace change as one root-cause cluster."
    if observation.validation_running and observation.chat_count:
        return "Interactive work and validation overlap; the completion plan should account for concurrent feedback."
    return "No strong cross-signal synchronicity was detected."
