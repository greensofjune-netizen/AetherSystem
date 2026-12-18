import hashlib
import hmac
import json
import os
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request

import azure.functions as func

_RUNNER_RESPONSE_LIMIT = 4_096
_RUNNER_TIMEOUT_SECONDS = 840


app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)


class WorkerApiResourceNotFound(Exception):
    pass


class _RejectRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        return None


@app.function_name(name="health")
@app.route(route="health", methods=["GET"])
def health(req: func.HttpRequest) -> func.HttpResponse:
    return func.HttpResponse('{"status":"healthy"}', mimetype="application/json", status_code=200)


def _api_request(path: str, token: str, body: dict[str, object] | None = None) -> dict[str, object]:
    encoded = None if body is None else json.dumps(body).encode("utf-8")
    base_url = os.environ.get("AETHER_API_INTERNAL_URL", "http://127.0.0.1:8000").rstrip("/")
    client_id = os.environ.get("AETHER_CF_ACCESS_CLIENT_ID", "").strip()
    client_secret = os.environ.get("AETHER_CF_ACCESS_CLIENT_SECRET", "").strip()
    if bool(client_id) != bool(client_secret):
        raise RuntimeError("Both Cloudflare Access service token settings are required.")
    if client_id:
        parsed_url = urllib.parse.urlsplit(base_url)
        if (
            parsed_url.scheme != "https"
            or not parsed_url.hostname
            or parsed_url.username is not None
            or parsed_url.password is not None
            or parsed_url.query
            or parsed_url.fragment
        ):
            raise RuntimeError("Cloudflare Access service tokens require an HTTPS API URL.")
    request = urllib.request.Request(
        f"{base_url}{path}",
        data=encoded,
        headers={
            "Accept": "application/json",
            "X-Aether-Preview-Token": token,
            **({"CF-Access-Client-Id": client_id, "CF-Access-Client-Secret": client_secret} if client_id else {}),
            **({"Content-Type": "application/json"} if encoded is not None else {}),
        },
        method="GET" if encoded is None else "POST",
    )
    try:
        with urllib.request.build_opener(_RejectRedirects()).open(
            request, timeout=15
        ) as response:
            payload = json.loads(response.read(1_048_577))
    except urllib.error.HTTPError as error:
        try:
            if error.code == 404:
                raise WorkerApiResourceNotFound from error
            raise RuntimeError("The worker API callback failed.") from error
        finally:
            error.close()
    except (OSError, urllib.error.URLError, json.JSONDecodeError) as error:
        raise RuntimeError("The worker API callback failed.") from error
    if not isinstance(payload, dict):
        raise RuntimeError("The worker API returned an invalid response.")
    return payload


def _validation_runner_request(path: str, body: dict[str, object]) -> dict[str, object]:
    if path not in {"/preview", "/validation"}:
        raise ValueError("Unsupported isolated runner operation.")

    base_url = os.environ.get("AETHER_VALIDATION_RUNNER_URL", "").strip().rstrip("/")
    secret = os.environ.get("AETHER_VALIDATION_RUNNER_SECRET", "")
    if not base_url or len(secret.encode("utf-8")) < 32:
        raise RuntimeError("The isolated validation runner is not configured.")

    environment = os.environ.get("AZURE_FUNCTIONS_ENVIRONMENT", "production").strip().lower()
    client_id = os.environ.get("AETHER_CF_ACCESS_CLIENT_ID", "").strip()
    client_secret = os.environ.get("AETHER_CF_ACCESS_CLIENT_SECRET", "").strip()
    if bool(client_id) != bool(client_secret):
        raise RuntimeError("Both Cloudflare Access service token settings are required.")
    if environment != "development" and not client_id:
        raise RuntimeError("Cloudflare Access service tokens are required for the isolated runner.")

    parsed_url = urllib.parse.urlsplit(base_url)
    local_development = (
        environment == "development"
        and parsed_url.hostname in {"localhost", "127.0.0.1", "::1"}
    )
    if (
        parsed_url.hostname is None
        or parsed_url.username is not None
        or parsed_url.password is not None
        or parsed_url.path not in {"", "/"}
        or parsed_url.query
        or parsed_url.fragment
        or (parsed_url.scheme != "https" and not (parsed_url.scheme == "http" and local_development))
    ):
        raise RuntimeError("The isolated validation runner URL is invalid.")

    encoded = json.dumps(body, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    timestamp = str(int(time.time()))
    nonce = secrets.token_urlsafe(24)
    digest = hashlib.sha256(encoded).hexdigest()
    signed_value = f"{timestamp}.{nonce}.{path}.{digest}".encode("ascii")
    signature = hmac.new(secret.encode("utf-8"), signed_value, hashlib.sha256).hexdigest()
    request = urllib.request.Request(
        f"{base_url}{path}",
        data=encoded,
        headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
            "X-Aether-Runner-Timestamp": timestamp,
            "X-Aether-Runner-Nonce": nonce,
            "X-Aether-Runner-Signature": signature,
            **(
                {
                    "CF-Access-Client-Id": client_id,
                    "CF-Access-Client-Secret": client_secret,
                }
                if client_id
                else {}
            ),
        },
        method="POST",
    )
    try:
        with urllib.request.build_opener(_RejectRedirects()).open(
            request, timeout=_RUNNER_TIMEOUT_SECONDS
        ) as response:
            raw_payload = response.read(_RUNNER_RESPONSE_LIMIT + 1)
        if len(raw_payload) > _RUNNER_RESPONSE_LIMIT:
            raise RuntimeError("The isolated validation runner returned an invalid response.")
        result = json.loads(raw_payload)
    except (OSError, urllib.error.URLError, json.JSONDecodeError) as error:
        raise RuntimeError("The isolated validation runner request failed.") from error

    if (
        not isinstance(result, dict)
        or not isinstance(result.get("success"), bool)
        or not isinstance(result.get("summary"), str)
    ):
        raise RuntimeError("The isolated validation runner returned an invalid response.")
    return {"success": result["success"], "summary": result["summary"][:1000]}


@app.function_name(name="preview_preflight")
@app.queue_trigger(arg_name="message", queue_name="preview-jobs", connection="STORAGE_CONNECTION_STRING")
def preview_preflight(message: func.QueueMessage) -> None:
    try:
        envelope = json.loads(message.get_body().decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("Invalid preview queue envelope.") from error
    if (
        not isinstance(envelope, dict)
        or not isinstance(envelope.get("jobId"), str)
        or not isinstance(envelope.get("token"), str)
    ):
        raise ValueError("Invalid preview queue envelope.")

    job_id = envelope["jobId"]
    token = envelope["token"]
    try:
        snapshot_response = _api_request(
            f"/api/internal/preview-jobs/{job_id}/snapshot", token
        )
        if snapshot_response.get("status") in {"completed", "failed"}:
            return
        snapshot = snapshot_response.get("snapshot")
        if not isinstance(snapshot, dict):
            raise RuntimeError("The preview snapshot is unavailable.")

        try:
            result = _validation_runner_request("/preview", {"snapshot": snapshot})
        except RuntimeError as error:
            result = {"success": False, "summary": str(error)[:1000]}

        _api_request(f"/api/internal/preview-jobs/{job_id}/result", token, result)
    except WorkerApiResourceNotFound:
        return


@app.function_name(name="validation_preflight")
@app.queue_trigger(arg_name="message", queue_name="validation-runs", connection="STORAGE_CONNECTION_STRING")
def validation_preflight(message: func.QueueMessage) -> None:
    try:
        envelope = json.loads(message.get_body().decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("Invalid validation queue envelope.") from error
    if (
        not isinstance(envelope, dict)
        or not isinstance(envelope.get("runId"), str)
        or not isinstance(envelope.get("token"), str)
    ):
        raise ValueError("Invalid validation queue envelope.")

    run_id = envelope["runId"]
    token = envelope["token"]
    try:
        run = _api_request(f"/api/internal/validation-runs/{run_id}/claim", token)
        if run.get("status") in {"completed", "failed"}:
            return
        try:
            result = _validation_runner_request(
                "/validation",
                {
                    "files": run.get("files"),
                    "runtime": run.get("runtime"),
                    "checks": run.get("checks"),
                },
            )
        except RuntimeError as error:
            result = {"success": False, "summary": str(error)[:1000]}
        _api_request(
            f"/api/internal/validation-runs/{run_id}/result",
            token,
            result,
        )
    except WorkerApiResourceNotFound:
        return
