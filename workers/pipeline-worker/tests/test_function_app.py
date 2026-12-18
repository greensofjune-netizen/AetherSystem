import hashlib
import hmac
import importlib.util
import io
import json
import os
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import MagicMock, patch

function_path = Path(__file__).resolve().parents[1] / "function_app.py"
function_spec = importlib.util.spec_from_file_location("function_app", function_path)
if function_spec is None or function_spec.loader is None:
    raise ImportError("Functions app module could not be loaded.")
function_app = importlib.util.module_from_spec(function_spec)
function_spec.loader.exec_module(function_app)

executor_path = Path(__file__).resolve().parents[1] / "validation-runner" / "bosley_executor.py"
executor_spec = importlib.util.spec_from_file_location("bosley_executor", executor_path)
if executor_spec is None or executor_spec.loader is None:
    raise ImportError("Bosley executor module could not be loaded.")
bosley_executor = importlib.util.module_from_spec(executor_spec)
executor_spec.loader.exec_module(bosley_executor)


class QueueMessage:
    def __init__(self, payload: dict[str, str]) -> None:
        self.payload = json.dumps(payload).encode("utf-8")

    def get_body(self) -> bytes:
        return self.payload


class BosleyExecutorTests(unittest.TestCase):
    def test_valid_job_uses_normalized_checks_and_returns_bounded_result(self) -> None:
        request = {
            "files": {"sample.py": "pass"},
            "runtime": "Python 3.15",
            "checks": ["lint", "tests", "test"],
        }
        with patch.object(bosley_executor, "run_workspace_checks", return_value=(True, "x" * 1200)) as run_checks:
            result = bosley_executor.execute_request(io.BytesIO(json.dumps(request).encode("utf-8")))
        run_checks.assert_called_once_with({"sample.py": "pass"}, "Python 3.15", ["lint", "test"])
        self.assertEqual(result, {"success": True, "summary": "x" * 1000})

    def test_invalid_or_oversized_jobs_do_not_execute(self) -> None:
        requests = (
            b"not json",
            b'{}',
            b'{"files":{"../outside":"x"},"runtime":"Python 3.15","checks":["test"]}',
            b'x' * (bosley_executor.MAX_REQUEST_BYTES + 1),
        )
        with patch.object(bosley_executor, "run_workspace_checks") as run_checks:
            for request in requests:
                with self.subTest(length=len(request)):
                    result = bosley_executor.execute_request(io.BytesIO(request))
                    self.assertFalse(result["success"])
        run_checks.assert_not_called()


class WorkerApiCallbackTests(unittest.TestCase):
    def test_service_token_is_sent_with_job_token_to_https_endpoint(self) -> None:
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'{"status":"ok"}'
        opener = MagicMock()
        opener.open.return_value = response
        settings = {
            "AETHER_API_INTERNAL_URL": "https://workspace.example.com",
            "AETHER_CF_ACCESS_CLIENT_ID": "service-id",
            "AETHER_CF_ACCESS_CLIENT_SECRET": "service-secret",
        }
        with patch.dict(function_app.os.environ, settings), patch.object(
            function_app.urllib.request, "build_opener", return_value=opener
        ) as build_opener:
            self.assertEqual(function_app._api_request("/api/internal/test", "job-token"), {"status": "ok"})

        request = opener.open.call_args.args[0]
        self.assertEqual(request.get_header("Cf-access-client-id"), "service-id")
        self.assertEqual(request.get_header("Cf-access-client-secret"), "service-secret")
        self.assertEqual(request.get_header("X-aether-preview-token"), "job-token")
        self.assertIsInstance(build_opener.call_args.args[0], function_app._RejectRedirects)


class IsolatedRunnerCallbackTests(unittest.TestCase):
    def test_request_is_signed_and_redirects_are_rejected(self) -> None:
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'{"success":true,"summary":"passed"}'
        opener = MagicMock()
        opener.open.return_value = response
        secret = "runner-secret-for-tests-with-at-least-32-bytes"
        settings = {
            "AETHER_VALIDATION_RUNNER_URL": "https://runner.internal",
            "AETHER_VALIDATION_RUNNER_SECRET": secret,
            "AZURE_FUNCTIONS_ENVIRONMENT": "Production",
            "AETHER_CF_ACCESS_CLIENT_ID": "service-id",
            "AETHER_CF_ACCESS_CLIENT_SECRET": "service-secret",
        }
        payload = {"files": {"sample.py": "pass"}, "runtime": "Python 3.15", "checks": ["test"]}

        with patch.dict(os.environ, settings), patch.object(
            function_app.urllib.request, "build_opener", return_value=opener
        ) as build_opener:
            result = function_app._validation_runner_request("/validation", payload)

        self.assertEqual(result, {"success": True, "summary": "passed"})
        request = opener.open.call_args.args[0]
        body = request.data
        timestamp = request.get_header("X-aether-runner-timestamp")
        nonce = request.get_header("X-aether-runner-nonce")
        digest = hashlib.sha256(body).hexdigest()
        signed_value = f"{timestamp}.{nonce}./validation.{digest}".encode("ascii")
        expected = hmac.new(secret.encode("utf-8"), signed_value, hashlib.sha256).hexdigest()
        self.assertEqual(request.get_header("X-aether-runner-signature"), expected)
        self.assertEqual(request.get_header("Cf-access-client-id"), "service-id")
        self.assertEqual(request.get_header("Cf-access-client-secret"), "service-secret")
        self.assertIsInstance(build_opener.call_args.args[0], function_app._RejectRedirects)

    def test_request_requires_private_https_configuration(self) -> None:
        payload = {"snapshot": {"index.html": "<html></html>"}}
        with patch.dict(os.environ, {
            "AZURE_FUNCTIONS_ENVIRONMENT": "Development",
            "AETHER_VALIDATION_RUNNER_URL": "http://runner.example.com",
            "AETHER_VALIDATION_RUNNER_SECRET": "runner-secret-for-tests-with-at-least-32-bytes",
        }), self.assertRaisesRegex(RuntimeError, "URL is invalid"):
            function_app._validation_runner_request("/preview", payload)

    def test_request_requires_a_configured_secret(self) -> None:
        with patch.dict(os.environ, {
            "AZURE_FUNCTIONS_ENVIRONMENT": "Development",
            "AETHER_VALIDATION_RUNNER_URL": "https://runner.internal",
        }, clear=True), self.assertRaisesRegex(RuntimeError, "not configured"):
            function_app._validation_runner_request("/preview", {"snapshot": {}})

    def test_production_runner_requires_both_access_service_token_settings(self) -> None:
        settings = {
            "AZURE_FUNCTIONS_ENVIRONMENT": "Production",
            "AETHER_VALIDATION_RUNNER_URL": "https://runner.internal",
            "AETHER_VALIDATION_RUNNER_SECRET": "runner-secret-for-tests-with-at-least-32-bytes",
            "AETHER_CF_ACCESS_CLIENT_ID": "service-id",
            "AETHER_CF_ACCESS_CLIENT_SECRET": "",
        }
        with patch.dict(os.environ, settings), self.assertRaisesRegex(
            RuntimeError, "Both Cloudflare Access service token settings"
        ):
            function_app._validation_runner_request("/preview", {"snapshot": {}})

    def test_service_token_requires_both_settings(self) -> None:
        settings = {
            "AETHER_API_INTERNAL_URL": "https://workspace.example.com",
            "AETHER_CF_ACCESS_CLIENT_ID": "service-id",
            "AETHER_CF_ACCESS_CLIENT_SECRET": "",
        }
        with patch.dict(function_app.os.environ, settings), self.assertRaisesRegex(
            RuntimeError, "Both Cloudflare Access"
        ):
            function_app._api_request("/api/internal/test", "job-token")

    def test_service_token_rejects_non_https_endpoint(self) -> None:
        settings = {
            "AETHER_API_INTERNAL_URL": "http://workspace.example.com",
            "AETHER_CF_ACCESS_CLIENT_ID": "service-id",
            "AETHER_CF_ACCESS_CLIENT_SECRET": "service-secret",
        }
        with patch.dict(function_app.os.environ, settings), self.assertRaisesRegex(
            RuntimeError, "require an HTTPS"
        ):
            function_app._api_request("/api/internal/test", "job-token")

    def test_service_token_redirects_are_rejected(self) -> None:
        handler = function_app._RejectRedirects()
        self.assertIsNone(handler.redirect_request(None, None, 302, "Found", {}, "https://other.example.com"))

    def test_api_404_is_classified_as_stale_work(self) -> None:
        error = urllib.error.HTTPError("http://localhost/missing", 404, "Not Found", {}, None)
        opener = MagicMock()
        opener.open.side_effect = error
        with patch.object(function_app.urllib.request, "build_opener", return_value=opener):
            with self.assertRaises(function_app.WorkerApiResourceNotFound):
                function_app._api_request("/missing", "token")

    def test_api_server_errors_remain_retryable(self) -> None:
        error = urllib.error.HTTPError("http://localhost/error", 503, "Unavailable", {}, None)
        opener = MagicMock()
        opener.open.side_effect = error
        with patch.object(function_app.urllib.request, "build_opener", return_value=opener):
            with self.assertRaisesRegex(RuntimeError, "worker API callback failed"):
                function_app._api_request("/error", "token")

    def test_validation_trigger_acknowledges_stale_run(self) -> None:
        message = QueueMessage({"runId": "missing-run", "token": "test-token"})
        with patch.object(
            function_app,
            "_api_request",
            side_effect=function_app.WorkerApiResourceNotFound,
        ):
            self.assertIsNone(function_app.validation_preflight(message))

    def test_validation_trigger_runs_snapshot_and_reports_sandbox_result(self) -> None:
        files = {"src/main.py": "print('hello')"}
        message = QueueMessage({"runId": "run-1", "token": "test-token"})
        with (
            patch.object(function_app, "_api_request", side_effect=[
                {
                    "runId": "run-1",
                    "status": "running",
                    "runtime": "Python 3.15",
                    "checks": ["lint", "test"],
                    "files": files,
                },
                {"runId": "run-1", "status": "completed"},
            ]) as api_request,
            patch.object(
                function_app,
                "_validation_runner_request",
                return_value={"success": True, "summary": "lint passed; test passed"},
            ) as runner_request,
        ):
            self.assertIsNone(function_app.validation_preflight(message))

        runner_request.assert_called_once_with(
            "/validation",
            {"files": files, "runtime": "Python 3.15", "checks": ["lint", "test"]},
        )
        self.assertEqual(
            api_request.call_args_list[1].args[2],
            {"success": True, "summary": "lint passed; test passed"},
        )

    def test_validation_trigger_reports_terminal_runner_failure(self) -> None:
        files = {"src/main.py": "print('hello')"}
        message = QueueMessage({"runId": "run-1", "token": "test-token"})
        with (
            patch.object(function_app, "_api_request", side_effect=[
                {
                    "runId": "run-1",
                    "status": "running",
                    "runtime": "Python 3.15",
                    "checks": ["lint", "test"],
                    "files": files,
                },
                {"runId": "run-1", "status": "failed"},
            ]) as api_request,
            patch.object(
                function_app,
                "_validation_runner_request",
                side_effect=RuntimeError("isolated runner unavailable"),
            ),
        ):
            self.assertIsNone(function_app.validation_preflight(message))

        self.assertEqual(api_request.call_args_list[1].args[2], {
            "success": False,
            "summary": "isolated runner unavailable",
        })

    def test_preview_trigger_runs_snapshot_in_isolated_runner(self) -> None:
        snapshot = {"index.html": "<html><body>ok</body></html>"}
        message = QueueMessage({"jobId": "job-1", "token": "test-token"})
        with (
            patch.object(function_app, "_api_request", side_effect=[
                {"jobId": "job-1", "status": "running", "snapshot": snapshot},
                {"jobId": "job-1", "status": "completed"},
            ]) as api_request,
            patch.object(
                function_app,
                "_validation_runner_request",
                return_value={"success": True, "summary": "Static HTML checks passed."},
            ) as runner_request,
        ):
            self.assertIsNone(function_app.preview_preflight(message))

        runner_request.assert_called_once_with("/preview", {"snapshot": snapshot})
        self.assertEqual(
            api_request.call_args_list[1].args[2],
            {"success": True, "summary": "Static HTML checks passed."},
        )

    def test_preview_trigger_acknowledges_stale_job(self) -> None:
        message = QueueMessage({"jobId": "missing-job", "token": "test-token"})
        with patch.object(
            function_app,
            "_api_request",
            side_effect=function_app.WorkerApiResourceNotFound,
        ):
            self.assertIsNone(function_app.preview_preflight(message))


if __name__ == "__main__":
    unittest.main()