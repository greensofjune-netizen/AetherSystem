from __future__ import annotations

from typing import Protocol


class WorkspaceStore(Protocol):
    async def health(self) -> bool: ...


class InMemoryWorkspaceStore:
    async def health(self) -> bool:
        return True


class AetherServices:
    def __init__(self) -> None:
        self.workspace_store: WorkspaceStore = InMemoryWorkspaceStore()


_services: AetherServices | None = None


def initialize_services() -> AetherServices:
    global _services
    if _services is None:
        _services = AetherServices()
    return _services


def get_services() -> AetherServices:
    global _services
    if _services is None:
        _services = AetherServices()
    return _services


def configure_services(services: AetherServices) -> None:
    global _services
    _services = services


def clear_services() -> None:
    global _services
    _services = None
