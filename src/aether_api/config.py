from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class AppConfig:
    environment: str
    database_url: str
    storage_connection_string: str | None
    azure_storage_account: str | None
    redis_url: str | None
    container_app_job_endpoint: str | None
    acr_login_server: str | None
    azure_key_vault_url: str | None
    azure_monitor_connection_string: str | None


def load_config() -> AppConfig:
    return AppConfig(
        environment=os.getenv("ENVIRONMENT", "Production"),
        database_url=os.getenv("DATABASE_URL", "sqlite:///./aether-dev.db"),
        storage_connection_string=os.getenv("STORAGE_CONNECTION_STRING"),
        azure_storage_account=os.getenv("AZURE_STORAGE_ACCOUNT"),
        redis_url=os.getenv("REDIS_URL"),
        container_app_job_endpoint=os.getenv("CONTAINER_APP_JOB_ENDPOINT"),
        acr_login_server=os.getenv("ACR_LOGIN_SERVER"),
        azure_key_vault_url=os.getenv("AZURE_KEY_VAULT_URL"),
        azure_monitor_connection_string=os.getenv("AZURE_MONITOR_CONNECTION_STRING"),
    )
