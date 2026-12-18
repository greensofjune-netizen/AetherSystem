from __future__ import annotations

from typing import Protocol


class WorkspaceProvider(Protocol):
    def create(self, repository: str, branch: str, runtime: str) -> dict[str, object]: ...
    def get(self, workspace_id: str) -> dict[str, object] | None: ...
    def suspend(self, workspace_id: str) -> dict[str, object] | None: ...
    def delete(self, workspace_id: str) -> bool: ...


class InMemoryWorkspaceProvider:
    def __init__(self) -> None:
        self.workspaces: dict[str, dict[str, object]] = {}

    def create(self, repository: str, branch: str, runtime: str) -> dict[str, object]:
        workspace_id = f"ws-{len(self.workspaces) + 1}"
        item = {"workspaceId": workspace_id, "status": "running", "repository": repository, "branch": branch, "runtime": runtime, "resources": {"cpu": "1", "memory": "2Gi"}, "retention": "24 hours"}
        self.workspaces[workspace_id] = item
        return item

    def get(self, workspace_id: str) -> dict[str, object] | None:
        return self.workspaces.get(workspace_id)

    def suspend(self, workspace_id: str) -> dict[str, object] | None:
        item = self.workspaces.get(workspace_id)
        if item:
            item["status"] = "suspended"
        return item

    def delete(self, workspace_id: str) -> bool:
        return self.workspaces.pop(workspace_id, None) is not None


_provider: InMemoryWorkspaceProvider | None = None


def initialize_workspace_provider() -> WorkspaceProvider:
    global _provider
    if _provider is None:
        _provider = InMemoryWorkspaceProvider()
    return _provider


def configure_workspace_provider(provider: WorkspaceProvider) -> None:
    global _provider
    _provider = provider  # type: ignore[assignment]


def clear_workspace_provider() -> None:
    global _provider
    _provider = None


def get_workspace_provider() -> WorkspaceProvider:
    return initialize_workspace_provider()
