"""Short-lived signed URLs for isolated local preview origins."""

from __future__ import annotations

import hashlib
import hmac
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit


class PreviewLinkConfigurationError(RuntimeError):
    """Raised when preview-link signing or origin settings are unsafe."""


def _setting(name: str, default: str = "") -> str:
    value = os.environ.get(name)
    if value:
        return value
    if not Path(".env.preview").is_file():
        return default
    try:
        from dotenv import dotenv_values
    except ImportError:
        return default
    local_values = dotenv_values(".env.preview")
    local_value = local_values.get(name)
    return local_value if isinstance(local_value, str) else default


def preview_base_url_template() -> str:
    return _setting(
        "AETHER_PREVIEW_BASE_URL", "http://{job_id}.localhost:8091"
    ).strip()


def _signing_key() -> bytes:
    value = _setting("AETHER_PREVIEW_LINK_SECRET")
    key = value.encode("utf-8")
    if len(key) < 32:
        raise PreviewLinkConfigurationError(
            "A preview-link signing secret of at least 32 bytes is required."
        )
    return key


def _expiry_timestamp(expires_at: datetime) -> int:
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    return int(expires_at.timestamp())


def _signature(job_id: str, expires_at: int, key: bytes) -> str:
    message = f"{job_id}.{expires_at}".encode("utf-8")
    return hmac.new(key, message, hashlib.sha256).hexdigest()


def create_preview_url(job_id: str, expires_at: datetime) -> str:
    key = _signing_key()
    template = preview_base_url_template()
    if "{job_id}" not in template:
        raise PreviewLinkConfigurationError(
            "Preview base URL must include the {job_id} host placeholder."
        )

    base_url = template.format(job_id=job_id).rstrip("/")
    parsed = urlsplit(base_url)
    local_http = parsed.scheme == "http" and bool(parsed.hostname) and parsed.hostname.endswith(".localhost")
    if (
        (parsed.scheme != "https" and not local_http)
        or parsed.hostname is None
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path
        or parsed.query
        or parsed.fragment
    ):
        raise PreviewLinkConfigurationError(
            "Preview base URL must be HTTPS, except for a per-job localhost origin."
        )

    expiry = _expiry_timestamp(expires_at)
    token = f"{expiry}.{_signature(job_id, expiry, key)}"
    return f"{base_url}/{token}/"


def verify_preview_token(job_id: str, token: str, expires_at: datetime) -> bool:
    try:
        expiry_text, supplied_signature = token.split(".", maxsplit=1)
        expiry = int(expiry_text)
        expected_expiry = _expiry_timestamp(expires_at)
        key = _signing_key()
    except (ValueError, PreviewLinkConfigurationError):
        return False

    if expiry != expected_expiry or expiry <= int(datetime.now(timezone.utc).timestamp()):
        return False
    return hmac.compare_digest(
        supplied_signature,
        _signature(job_id, expiry, key),
    )
