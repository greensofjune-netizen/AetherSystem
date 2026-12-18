from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

import pytest

from aether_api.preview_links import (
    PreviewLinkConfigurationError,
    create_preview_url,
    verify_preview_token,
)

SECRET = "local-preview-link-signing-secret-32-bytes"


def test_preview_link_is_per_job_and_expires(monkeypatch) -> None:
    monkeypatch.setenv("AETHER_PREVIEW_LINK_SECRET", SECRET)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=1)

    url = create_preview_url("job-123", expires_at)
    parsed = urlsplit(url)
    token = parsed.path.strip("/").split("/", maxsplit=1)[0]

    assert parsed.scheme == "http"
    assert parsed.hostname == "job-123.localhost"
    assert parsed.port == 8091
    assert verify_preview_token("job-123", token, expires_at)
    assert not verify_preview_token("job-456", token, expires_at)
    assert not verify_preview_token("job-123", f"{token}0", expires_at)


def test_preview_link_rejects_expired_tokens(monkeypatch) -> None:
    monkeypatch.setenv("AETHER_PREVIEW_LINK_SECRET", SECRET)
    expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    url = create_preview_url("job-expired", expires_at)
    token = urlsplit(url).path.strip("/").split("/", maxsplit=1)[0]

    assert not verify_preview_token("job-expired", token, expires_at)


def test_preview_link_requires_a_strong_secret(monkeypatch) -> None:
    monkeypatch.setenv("AETHER_PREVIEW_LINK_SECRET", "too-short")

    with pytest.raises(PreviewLinkConfigurationError, match="at least 32 bytes"):
        create_preview_url("job-123", datetime.now(timezone.utc) + timedelta(hours=1))


def test_preview_link_requires_job_scoped_https_outside_localhost(monkeypatch) -> None:
    monkeypatch.setenv("AETHER_PREVIEW_LINK_SECRET", SECRET)
    monkeypatch.setenv("AETHER_PREVIEW_BASE_URL", "http://{job_id}.preview.example.com")

    with pytest.raises(PreviewLinkConfigurationError, match="must be HTTPS"):
        create_preview_url("job-123", datetime.now(timezone.utc) + timedelta(hours=1))
