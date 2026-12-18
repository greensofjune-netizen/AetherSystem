from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import time
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from workers.isolated_validation_runner import __main__ as runner_entrypoint
from workers.isolated_validation_runner import app as runner_service

TEST_SECRET = "runner-secret-for-tests-with-at-least-32-bytes"
client = TestClient(runner_service.app)


def test_runner_requires_tls_outside_local_development(monkeypatch) -> None:
    monkeypatch.delenv("AETHER_VALIDATION_RUNNER_CERT", raising=False)
    monkeypatch.delenv("AETHER_VALIDATION_RUNNER_KEY", raising=False)
    monkeypatch.setenv("AETHER_VALIDATION_RUNNER_ENVIRONMENT", "production")
    monkeypatch.setenv("AETHER_VALIDATION_RUNNER_ALLOW_HTTP", "true")

    with pytest.raises(RuntimeError, match="Runner TLS is required"):
        runner_entrypoint.main()


def test_runner_allows_http_only_when_local_development_is_explicit(monkeypatch) -> None:
    monkeypatch.delenv("AETHER_VALIDATION_RUNNER_CERT", raising=False)
    monkeypatch.delenv("AETHER_VALIDATION_RUNNER_KEY", raising=False)
    monkeypatch.setenv("AETHER_VALIDATION_RUNNER_ENVIRONMENT", "development")
    monkeypatch.setenv("AETHER_VALIDATION_RUNNER_ALLOW_HTTP", "true")

    with patch.object(runner_entrypoint.uvicorn, "run") as run:
        runner_entrypoint.main()

    run.assert_called_once_with(
        "runner.app:app",
        host="0.0.0.0",
        port=8090,
        ssl_certfile=None,
        ssl_keyfile=None,
    )


def test_cloudflare_tunnel_runner_binds_only_to_loopback(monkeypatch) -> None:
    monkeypatch.delenv("AETHER_VALIDATION_RUNNER_CERT", raising=False)
    monkeypatch.delenv("AETHER_VALIDATION_RUNNER_KEY", raising=False)
    monkeypatch.setenv("AETHER_VALIDATION_RUNNER_ENVIRONMENT", "cloudflare-tunnel")
    monkeypatch.setenv("AETHER_VALIDATION_RUNNER_ALLOW_HTTP", "true")

    with patch.object(runner_entrypoint.uvicorn, "run") as run:
        runner_entrypoint.main()

    assert run.call_args.kwargs["host"] == "127.0.0.1"


def _signed_request(path: str, payload: dict[str, object], secret: str = TEST_SECRET):
    body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    timestamp = str(int(time.time()))
    nonce = secrets.token_urlsafe(24)
    digest = hashlib.sha256(body).hexdigest()
    signed_value = f"{timestamp}.{nonce}.{path}.{digest}".encode("ascii")
    signature = hmac.new(secret.encode("utf-8"), signed_value, hashlib.sha256).hexdigest()
    return client.post(
        path,
        content=body,
        headers={
            "Content-Type": "application/json",
            "X-Aether-Runner-Timestamp": timestamp,
            "X-Aether-Runner-Nonce": nonce,
            "X-Aether-Runner-Signature": signature,
        },
    )


def test_validation_requires_a_valid_signature_and_delegates(monkeypatch) -> None:
    monkeypatch.setenv("AETHER_VALIDATION_RUNNER_SECRET", TEST_SECRET)
    payload = {"files": {"sample.py": "pass"}, "runtime": "Python 3.15", "checks": ["test"]}
    with patch.object(runner_service, "run_workspace_checks", return_value=(True, "tests passed")) as run_checks:
        response = _signed_request("/validation", payload)

    assert response.status_code == 200
    assert response.json() == {"success": True, "summary": "tests passed"}
    run_checks.assert_called_once_with(payload["files"], payload["runtime"], payload["checks"])


def test_validation_rejects_an_invalid_signature(monkeypatch) -> None:
    monkeypatch.setenv("AETHER_VALIDATION_RUNNER_SECRET", TEST_SECRET)
    response = client.post(
        "/validation",
        content=b'{"files":{},"runtime":"Python 3.15","checks":["test"]}',
        headers={
            "Content-Type": "application/json",
            "X-Aether-Runner-Timestamp": str(int(time.time())),
            "X-Aether-Runner-Nonce": secrets.token_urlsafe(24),
            "X-Aether-Runner-Signature": "invalid",
        },
    )

    assert response.status_code == 401


def test_runner_rejects_replayed_nonce(monkeypatch) -> None:
    monkeypatch.setenv("AETHER_VALIDATION_RUNNER_SECRET", TEST_SECRET)
    payload = {"files": {"sample.py": "pass"}, "runtime": "Python 3.15", "checks": ["test"]}
    body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    timestamp = str(int(time.time()))
    nonce = secrets.token_urlsafe(24)
    digest = hashlib.sha256(body).hexdigest()
    signed_value = f"{timestamp}.{nonce}./validation.{digest}".encode("ascii")
    signature = hmac.new(TEST_SECRET.encode("utf-8"), signed_value, hashlib.sha256).hexdigest()
    headers = {
        "Content-Type": "application/json",
        "X-Aether-Runner-Timestamp": timestamp,
        "X-Aether-Runner-Nonce": nonce,
        "X-Aether-Runner-Signature": signature,
    }
    with patch.object(runner_service, "run_workspace_checks", return_value=(True, "tests passed")):
        first = client.post("/validation", content=body, headers=headers)
        replay = client.post("/validation", content=body, headers=headers)

    assert first.status_code == 200
    assert replay.status_code == 401


def test_runner_retains_nonce_for_entire_future_timestamp_window(monkeypatch) -> None:
    monkeypatch.setenv("AETHER_VALIDATION_RUNNER_SECRET", TEST_SECRET)
    now = [1_000.0]
    monkeypatch.setattr(runner_service.time, "time", lambda: now[0])
    payload = {"files": {"sample.py": "pass"}, "runtime": "Python 3.15", "checks": ["test"]}
    body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    timestamp = str(int(now[0] + 30))
    nonce = secrets.token_urlsafe(24)
    digest = hashlib.sha256(body).hexdigest()
    signed_value = f"{timestamp}.{nonce}./validation.{digest}".encode("ascii")
    signature = hmac.new(TEST_SECRET.encode("utf-8"), signed_value, hashlib.sha256).hexdigest()
    headers = {
        "Content-Type": "application/json",
        "X-Aether-Runner-Timestamp": timestamp,
        "X-Aether-Runner-Nonce": nonce,
        "X-Aether-Runner-Signature": signature,
    }

    with patch.object(runner_service, "run_workspace_checks", return_value=(True, "tests passed")):
        first = client.post("/validation", content=body, headers=headers)
        now[0] = 1_301.0
        replay = client.post("/validation", content=body, headers=headers)

    assert first.status_code == 200
    assert replay.status_code == 401


def test_runner_fails_closed_when_secret_is_missing(monkeypatch) -> None:
    monkeypatch.delenv("AETHER_VALIDATION_RUNNER_SECRET", raising=False)
    response = _signed_request("/validation", {"files": {}, "runtime": "Python 3.15", "checks": ["test"]})

    assert response.status_code == 503


def test_runner_rejects_oversized_requests(monkeypatch) -> None:
    monkeypatch.setenv("AETHER_VALIDATION_RUNNER_SECRET", TEST_SECRET)
    response = client.post(
        "/validation",
        content=b"x" * (runner_service.MAX_REQUEST_BYTES + 1),
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 413


def test_preview_validation_runs_in_the_isolated_runner(monkeypatch) -> None:
    monkeypatch.setenv("AETHER_VALIDATION_RUNNER_SECRET", TEST_SECRET)
    snapshot = {"index.html": "<html><body>safe</body></html>"}
    with patch.object(runner_service, "validate_static_preview") as validate_preview:
        response = _signed_request("/preview", {"snapshot": snapshot})

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "summary": "Static HTML checks passed.",
    }
    validate_preview.assert_called_once_with(snapshot)