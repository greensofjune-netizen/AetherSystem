from __future__ import annotations

import sys
from types import ModuleType
from unittest.mock import Mock, patch

from aether_api import db, preview_queue, queue_clients, validation_queue
from aether_api.api import live


def test_local_queue_client_uses_the_development_connection_string(monkeypatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("STORAGE_CONNECTION_STRING", "UseDevelopmentStorage=true")
    monkeypatch.delenv("STORAGE_QUEUE_SERVICE_URI", raising=False)
    queue = Mock()

    with patch.object(queue_clients.QueueClient, "from_connection_string", return_value=queue) as create:
        result = queue_clients.create_queue_client("preview-jobs")

    assert result is queue
    create.assert_called_once()
    assert create.call_args.args[0] == "UseDevelopmentStorage=true"
    assert create.call_args.kwargs["queue_name"] == "preview-jobs"


def test_production_queue_client_uses_managed_identity(monkeypatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("STORAGE_CONNECTION_STRING", "must-not-be-used")
    monkeypatch.setenv("STORAGE_QUEUE_SERVICE_URI", "https://storage.example/queues")
    credential = object()
    identity_module = ModuleType("azure.identity")
    identity_module.ManagedIdentityCredential = Mock(return_value=credential)
    queue = Mock()

    with (
        patch.dict(sys.modules, {"azure.identity": identity_module}),
        patch.object(queue_clients, "QueueClient", return_value=queue) as create,
        patch.object(queue_clients.QueueClient, "from_connection_string") as from_connection_string,
    ):
        result = queue_clients.create_queue_client("validation-runs")

    assert result is queue
    identity_module.ManagedIdentityCredential.assert_called_once_with()
    create.assert_called_once()
    assert create.call_args.args == ("https://storage.example/queues", "validation-runs")
    assert create.call_args.kwargs["credential"] is credential
    from_connection_string.assert_not_called()


def test_production_queue_client_requires_a_service_uri(monkeypatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "Production")
    monkeypatch.delenv("STORAGE_QUEUE_SERVICE_URI", raising=False)
    with patch.dict(sys.modules, {"azure.identity": None}), patch.object(
        queue_clients.QueueClient, "from_connection_string"
    ) as from_connection_string:
        try:
            queue_clients.create_queue_client("preview-jobs")
        except ValueError as error:
            assert "service URI" in str(error)
        else:
            raise AssertionError("Expected missing queue service URI to fail closed")
    from_connection_string.assert_not_called()


def test_preview_queue_dispatches_through_shared_client() -> None:
    queue = Mock()
    with patch.object(queue_clients, "create_queue_client", return_value=queue) as create:
        preview_queue.enqueue_preview_job("job-1", "token")

    create.assert_called_once_with("preview-jobs")
    queue.create_queue.assert_called_once_with()
    queue.send_message.assert_called_once_with(
        '{"jobId": "job-1", "token": "token"}', visibility_timeout=5
    )
    queue.close.assert_called_once_with()


def test_validation_queue_dispatches_through_shared_client() -> None:
    queue = Mock()
    with patch.object(queue_clients, "create_queue_client", return_value=queue) as create:
        validation_queue.enqueue_validation_run("run-1", "token")

    create.assert_called_once_with("validation-runs")
    queue.create_queue.assert_called_once_with()
    queue.send_message.assert_called_once_with(
        '{"runId": "run-1", "token": "token"}', visibility_timeout=5
    )
    queue.close.assert_called_once_with()


def test_cors_origins_are_configurable_and_normalized(monkeypatch) -> None:
    monkeypatch.setenv(
        "AETHER_CORS_ORIGINS",
        " https://aether-web.example,https://aether-web.example/ , https://second.example ",
    )

    assert live._configured_cors_origins() == [
        "https://aether-web.example",
        "https://second.example",
    ]


def test_local_sqlite_engine_keeps_foreign_key_enforcement(monkeypatch, tmp_path) -> None:
    monkeypatch.delenv("AZURE_POSTGRESQL_USE_MANAGED_IDENTITY", raising=False)
    database_engine = db.create_database_engine(f"sqlite:///{tmp_path / 'identity.db'}")
    try:
        with database_engine.connect() as connection:
            assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1
    finally:
        database_engine.dispose()


def test_postgres_engine_injects_managed_identity_token(monkeypatch) -> None:
    monkeypatch.setenv("AZURE_POSTGRESQL_USE_MANAGED_IDENTITY", "true")
    credential = Mock()
    credential.get_token.return_value.token = "managed-identity-token"
    identity_module = ModuleType("azure.identity")
    identity_module.DefaultAzureCredential = Mock(return_value=credential)

    with patch.dict(sys.modules, {"azure.identity": identity_module}):
        database_engine = db.create_database_engine(
            "postgresql+psycopg://aether-api@postgres.example/aether?sslmode=require"
        )

    try:
        listeners = list(database_engine.dialect.dispatch.do_connect)
        assert len(listeners) == 1
        parameters = {"user": "aether-api"}
        listeners[0](database_engine.dialect, None, [], parameters)
        assert parameters["password"] == "managed-identity-token"
        credential.get_token.assert_called_once_with(db.POSTGRES_TOKEN_SCOPE)
    finally:
        database_engine.dispose()