from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import os
import re
import threading
import time
from typing import Any

from fastapi import FastAPI, HTTPException, Request

from aether_api.preview_worker import PreviewSandboxError, validate_static_preview
from aether_api.validation_sandbox import run_workspace_checks

MAX_REQUEST_BYTES = 1_048_576
MAX_CLOCK_SKEW_SECONDS = 300
_NONCE_PATTERN = re.compile(r"^[A-Za-z0-9_-]{32}$")
_SEEN_NONCES: dict[str, float] = {}
_NONCE_LOCK = threading.Lock()

app = FastAPI(
    title="Aether Isolated Validation Runner",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


async def _read_request_body(request: Request) -> bytes:
    if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/json":
        raise HTTPException(status_code=415, detail="JSON requests required.")

    content_length = request.headers.get("content-length")
    if content_length is not None:
        try:
            if int(content_length) > MAX_REQUEST_BYTES:
                raise HTTPException(status_code=413, detail="Request exceeds the size limit.")
        except ValueError as error:
            raise HTTPException(status_code=400, detail="Invalid content length.") from error

    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_REQUEST_BYTES:
            raise HTTPException(status_code=413, detail="Request exceeds the size limit.")
        body.extend(chunk)
    return bytes(body)


def _verify_request(request: Request, body: bytes) -> None:
    secret = os.environ.get("AETHER_VALIDATION_RUNNER_SECRET", "")
    if len(secret.encode("utf-8")) < 32:
        raise HTTPException(status_code=503, detail="Runner authentication is not configured.")

    timestamp = request.headers.get("x-aether-runner-timestamp", "")
    nonce = request.headers.get("x-aether-runner-nonce", "")
    signature = request.headers.get("x-aether-runner-signature", "")
    try:
        issued_at = int(timestamp)
    except ValueError as error:
        raise HTTPException(status_code=401, detail="Runner request is not authorized.") from error
    if abs(int(time.time()) - issued_at) > MAX_CLOCK_SKEW_SECONDS:
        raise HTTPException(status_code=401, detail="Runner request is not authorized.")
    if not _NONCE_PATTERN.fullmatch(nonce):
        raise HTTPException(status_code=401, detail="Runner request is not authorized.")

    digest = hashlib.sha256(body).hexdigest()
    signed_value = f"{timestamp}.{nonce}.{request.url.path}.{digest}".encode("ascii")
    expected = hmac.new(secret.encode("utf-8"), signed_value, hashlib.sha256).hexdigest()
    if not signature or not hmac.compare_digest(signature, expected):
        raise HTTPException(status_code=401, detail="Runner request is not authorized.")

    now = time.time()
    with _NONCE_LOCK:
        expired_nonces = [key for key, expires_at in _SEEN_NONCES.items() if expires_at <= now]
        for key in expired_nonces:
            del _SEEN_NONCES[key]
        if nonce in _SEEN_NONCES:
            raise HTTPException(status_code=401, detail="Runner request is not authorized.")
        _SEEN_NONCES[nonce] = now + 2 * MAX_CLOCK_SKEW_SECONDS + 1


async def _read_authorized_payload(request: Request) -> Any:
    body = await _read_request_body(request)
    _verify_request(request, body)
    try:
        return json.loads(body)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise HTTPException(status_code=400, detail="Invalid JSON request.") from error


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "healthy"}


@app.post("/validation")
async def validate_workspace(request: Request) -> dict[str, object]:
    payload = await _read_authorized_payload(request)
    if not isinstance(payload, dict) or set(payload) != {"files", "runtime", "checks"}:
        raise HTTPException(status_code=422, detail="Invalid validation request.")

    success, summary = await asyncio.to_thread(
        run_workspace_checks,
        payload["files"],
        payload["runtime"],
        payload["checks"],
    )
    return {"success": success, "summary": summary[:1000]}


@app.post("/preview")
async def validate_preview(request: Request) -> dict[str, object]:
    payload = await _read_authorized_payload(request)
    if not isinstance(payload, dict) or set(payload) != {"snapshot"}:
        raise HTTPException(status_code=422, detail="Invalid preview request.")

    try:
        await asyncio.to_thread(validate_static_preview, payload["snapshot"])
    except PreviewSandboxError as error:
        return {"success": False, "summary": str(error)[:1000]}
    return {
        "success": True,
        "summary": "Static HTML checks passed.",
    }