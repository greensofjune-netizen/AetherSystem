import importlib
import json
import sys
import urllib.error
from pathlib import Path

import pytest

PIPELINE_WORKER = Path(__file__).resolve().parents[1] / "workers" / "pipeline-worker"
if str(PIPELINE_WORKER) not in sys.path:
    sys.path.insert(0, str(PIPELINE_WORKER))

function_app = importlib.import_module("function_app")


def test_worker_callback_failure_is_not_mislabeled_as_preview(monkeypatch):
    def fail(_request, timeout):
        raise urllib.error.URLError("offline")

    monkeypatch.setattr(function_app.urllib.request, "urlopen", fail)
    with pytest.raises(RuntimeError, match="The worker API callback failed"):
        function_app._api_request("/api/internal/validation-runs/run-1/claim", "token")


class QueueMessage:
    def __init__(self, value):
        self.value = value

    def get_body(self):
        return json.dumps(self.value).encode("utf-8")


def test_preview_worker_claims_snapshot_delegates_and_reports(monkeypatch):
    calls = []
    runner_calls = []
    replies = iter([
        {"jobId": "job-1", "status": "running", "snapshot": {"index.html": "<h1>safe</h1>"}},
        {"jobId": "job-1", "status": "completed"},
    ])

    def fake_request(path, token, body=None):
        calls.append((path, token, body))
        return next(replies)

    def fake_runner(path, body):
        runner_calls.append((path, body))
        return {"success": True, "summary": "Static HTML checks passed."}

    monkeypatch.setattr(function_app, "_api_request", fake_request)
    monkeypatch.setattr(function_app, "_validation_runner_request", fake_runner)

    function_app.preview_preflight(QueueMessage({"jobId": "job-1", "token": "secret-once"}))

    assert runner_calls == [
        ("/preview", {"snapshot": {"index.html": "<h1>safe</h1>"}}),
    ]
    assert calls[0][0] == "/api/internal/preview-jobs/job-1/snapshot"
    assert calls[0][1] == "secret-once"
    assert calls[1] == (
        "/api/internal/preview-jobs/job-1/result",
        "secret-once",
        {"success": True, "summary": "Static HTML checks passed."},
    )


def test_preview_worker_is_idempotent_for_terminal_jobs(monkeypatch):
    calls = []
    monkeypatch.setattr(
        function_app,
        "_api_request",
        lambda path, token, body=None: calls.append((path, body)) or {"status": "completed"},
    )
    monkeypatch.setattr(
        function_app,
        "_validation_runner_request",
        lambda *_args: pytest.fail("completed jobs must not rerun"),
    )

    function_app.preview_preflight(QueueMessage({"jobId": "job-1", "token": "secret-once"}))

    assert len(calls) == 1


def test_preview_worker_reports_sandbox_failures_without_raw_output(monkeypatch):
    calls = []
    runner_calls = []
    replies = iter([
        {"jobId": "job-1", "status": "running", "snapshot": {"index.html": "unsafe"}},
        {"jobId": "job-1", "status": "failed"},
    ])
    monkeypatch.setattr(function_app, "_api_request", lambda path, token, body=None: calls.append((path, body)) or next(replies))
    monkeypatch.setattr(
        function_app,
        "_validation_runner_request",
        lambda path, body: runner_calls.append((path, body)) or {
            "success": False,
            "summary": "Preview snapshot has too many files.",
        },
    )

    function_app.preview_preflight(QueueMessage({"jobId": "job-1", "token": "secret-once"}))

    assert runner_calls == [
        ("/preview", {"snapshot": {"index.html": "unsafe"}}),
    ]
    assert calls[1][1] == {
        "success": False,
        "summary": "Preview snapshot has too many files.",
    }


def test_validation_worker_fails_closed_without_running_project_code(monkeypatch):
    calls = []
    monkeypatch.delenv("AETHER_VALIDATION_RUNNER_URL", raising=False)
    monkeypatch.delenv("AETHER_VALIDATION_RUNNER_SECRET", raising=False)

    def fake_request(path, token, body=None):
        calls.append((path, token, body))
        return {"runId": "run-1", "status": "running", "checks": ["lint", "test"]}

    monkeypatch.setattr(function_app, "_api_request", fake_request)

    function_app.validation_preflight(
        QueueMessage({"runId": "run-1", "token": "secret-once"})
    )

    assert calls == [
        ("/api/internal/validation-runs/run-1/claim", "secret-once", None),
        (
            "/api/internal/validation-runs/run-1/result",
            "secret-once",
            {
                "success": False,
                "summary": "The isolated validation runner is not configured.",
            },
        ),
    ]