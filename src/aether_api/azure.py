from __future__ import annotations

from typing import Protocol

from aether_api.config import load_config


class QueueClientProvider(Protocol):
    def validate(self) -> None: ...


class DevelopmentQueueClientProvider:
    def validate(self) -> None:
        config = load_config()
        if not config.storage_connection_string:
            raise ValueError("STORAGE_CONNECTION_STRING is required for the local queue emulator")


class ManagedIdentityQueueClientProvider:
    def validate(self) -> None:
        config = load_config()
        if not config.azure_storage_account:
            raise ValueError("AZURE_STORAGE_ACCOUNT is required outside Development")


def create_queue_client_provider() -> QueueClientProvider:
    config = load_config()
    if config.environment.lower() == "development":
        return DevelopmentQueueClientProvider()
    return ManagedIdentityQueueClientProvider()
