import asyncio
import json
import socket
from unittest.mock import Mock

import httpx
import pytest
from fastapi import HTTPException

from aether_engine.aristotle import execute_matrix_tools, matrix_agent_tools
from aether_engine.autonomy_policy import authorize_agent_capability
from aether_engine.connection_diagnostics import (
    ConnectionTarget,
    check_connection,
    configured_targets,
)
from aether_engine.galileo import ConversationStore, create_app
from aether_engine.model_providers import ChatResult, ToolCall


def test_configuration_is_optional_and_validated(monkeypatch):
    monkeypatch.delenv("AETHER_CONNECTION_TARGETS", raising=False)
    assert configured_targets() == {}
    assert "check_connection" not in [tool.name for tool in matrix_agent_tools(False)]
    for raw in (
        "", "{}", "[]", '{"target":{"address":"example.com","port":22}}',
        '{"target":{"address":"127.0.0.1","port":true}}',
        '{"target":{"address":"0.0.0.0","port":22}}',
        '{"target":{"address":"127.0.0.1","port":22,"extra":1}}',
    ):
        monkeypatch.setenv("AETHER_CONNECTION_TARGETS", raw)
        with pytest.raises(ValueError):
            configured_targets()
    monkeypatch.setenv(
        "AETHER_CONNECTION_TARGETS",
        '{"archimedes":{"address":"192.168.1.109","port":22}}',
    )
    assert configured_targets() == {"archimedes": ConnectionTarget("192.168.1.109", 22)}
    assert not authorize_agent_capability("check_connection").allowed
    assert authorize_agent_capability("check_connection", source_configured=True).allowed


def test_local_tcp_listener_and_refused_port():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        port = listener.getsockname()[1]
        result = check_connection("test", ConnectionTarget("127.0.0.1", port))
        assert result["status"] == "connected"
        assert result["port"] == port
        assert "no login or service identity verified" in result["notice"]
    result = check_connection("test", ConnectionTarget("127.0.0.1", port))
    assert result["status"] == "refused"


@pytest.mark.parametrize(
    ("error", "status"),
    [(TimeoutError("timeout"), "timeout"), (OSError("network error"), "error")],
)
def test_connection_failures_are_reported(monkeypatch, error, status):
    def fail(*args, **kwargs):
        raise error

    monkeypatch.setattr(socket, "create_connection", fail)
    result = check_connection("test", ConnectionTarget("127.0.0.1", 22))
    assert result["status"] == status
    if status == "error":
        assert "network error" in result["error"]


def test_invalid_batch_cannot_make_network_requests(tmp_path, monkeypatch):
    target = {"allowed": ConnectionTarget("127.0.0.1", 22)}
    probe = Mock()
    monkeypatch.setattr("aether_engine.aristotle.check_connection", probe)
    for calls in (
        (ToolCall("check_connection", {"target": "other"}),),
        (ToolCall("check_connection", {"target": "allowed", "port": 80}),),
        (ToolCall("check_connection", {"target": "allowed"}), ToolCall("delete_files", {})),
        (ToolCall("check_connection", {"target": "allowed"}),) * 2,
    ):
        with pytest.raises(HTTPException):
            execute_matrix_tools(
                tmp_path, calls, include_history=False, connection_targets=target
            )
    probe.assert_not_called()


def test_chat_uses_configured_target_and_displays_measured_result(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "AETHER_CONNECTION_TARGETS",
        '{"archimedes":{"address":"127.0.0.1","port":22}}',
    )
    monkeypatch.delenv("AETHER_HISTORIAN_LOG_FILE", raising=False)
    probe = Mock(return_value={
        "target": "archimedes", "address": "127.0.0.1", "port": 22,
        "status": "refused", "observed_at": "test",
        "notice": "TCP check only; no login or service identity verified.",
    })
    monkeypatch.setattr("aether_engine.aristotle.check_connection", probe)
    provider = Mock()
    provider.chat.side_effect = [
        ChatResult("test", "", tool_calls=(ToolCall("check_connection", {
            "target": "archimedes",
        }),)),
        ChatResult("test", "The connection was refused."),
    ]
    app = create_app(
        tmp_path / "data", token="test", aristotle_project=tmp_path,
        model_provider=provider,
    )
    conversation = ConversationStore(tmp_path / "data").create("Test")

    async def check():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app, client=("127.0.0.1", 1)),
            base_url="http://127.0.0.1",
        ) as client:
            await client.get("/?token=test")
            response = await client.post(
                f"/api/conversations/{conversation['id']}/messages",
                json={"message": "Check the Archimedes connection", "model": "test"},
            )
            assert response.status_code == 200
            assert "archimedes (127.0.0.1:22) — refused" in response.json()["response"]
            assert "login and service identity not verified" in response.json()["response"]
            first, second = [call.args[0] for call in provider.chat.call_args_list]
            tool = next(tool for tool in first.tools if tool.name == "check_connection")
            assert tool.parameters["properties"]["target"]["enum"] == ["archimedes"]
            assert '"status": "refused"' in second.messages[0].content
            assert "tools have already executed" in second.messages[0].content
            assert "real network observation, not a simulation" in second.messages[0].content
            assert second.tools == ()

    try:
        asyncio.run(check())
    finally:
        app.state.engine_runtime.stop()
    probe.assert_called_once_with("archimedes", ConnectionTarget("127.0.0.1", 22))


def test_bad_configuration_does_not_call_model(tmp_path, monkeypatch):
    monkeypatch.setenv("AETHER_CONNECTION_TARGETS", json.dumps({"bad": {"address": "x"}}))
    provider = Mock()
    app = create_app(
        tmp_path / "data", token="test", aristotle_project=tmp_path,
        model_provider=provider,
    )
    conversation = ConversationStore(tmp_path / "data").create("Test")

    async def check():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app, client=("127.0.0.1", 1)),
            base_url="http://127.0.0.1",
        ) as client:
            await client.get("/?token=test")
            response = await client.post(
                f"/api/conversations/{conversation['id']}/messages",
                json={"message": "Check connection", "model": "test"},
            )
            assert response.status_code == 503
            assert "Invalid connection target configuration" in response.json()["detail"]

    try:
        asyncio.run(check())
    finally:
        app.state.engine_runtime.stop()
    provider.chat.assert_not_called()
