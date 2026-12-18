from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from aether_api import preview_host
from aether_api.db import get_db
from aether_api.db_models import AccountRecord, Base, PreviewJobRecord, WorkspaceRecord
from aether_api.preview_links import create_preview_url

SECRET = "local-preview-link-signing-secret-32-bytes"


def _client(tmp_path, monkeypatch, *, expired: bool = False):
    monkeypatch.setenv("AETHER_PREVIEW_LINK_SECRET", SECRET)
    job_id = str(uuid4())
    account_id = str(uuid4())
    workspace_id = str(uuid4())
    expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
    if expired:
        expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    engine = create_engine(
        f"sqlite:///{tmp_path / (job_id + '.db')}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    with sessions() as session:
        session.add(AccountRecord(
            id=account_id,
            name="Preview owner",
            email=f"{job_id}@example.test",
            password_hash="not-used",
        ))
        session.add(WorkspaceRecord(
            id=workspace_id,
            account_id=account_id,
            repository="preview-test",
            branch="main",
            runtime="Python 3.15",
            status="running",
        ))
        session.add(PreviewJobRecord(
            id=job_id,
            workspace_id=workspace_id,
            commit_sha="test",
            url="",
            snapshot={
                "index.html": "<!doctype html><h1>verified preview</h1>",
                "assets/site.css": "body { color: green; }",
            },
            status="completed",
            expires_at=expires_at,
        ))
        session.commit()

    def override_db():
        with sessions() as session:
            yield session

    preview_host.app.dependency_overrides[get_db] = override_db
    client = TestClient(
        preview_host.app,
        base_url=f"http://{job_id}.localhost:8091",
    )
    url = create_preview_url(job_id, expires_at)
    token = urlsplit(url).path.strip("/").split("/", maxsplit=1)[0]
    return client, engine, sessions, job_id, token


def test_preview_host_serves_completed_snapshot_with_security_headers(tmp_path, monkeypatch) -> None:
    client, engine, _sessions, _job_id, token = _client(tmp_path, monkeypatch)
    try:
        response = client.get(f"/{token}/")
        assert response.status_code == 200
        assert "verified preview" in response.text
        assert response.headers["cache-control"] == "no-store"
        assert "connect-src 'self'" in response.headers["content-security-policy"]
        assert response.headers["x-content-type-options"] == "nosniff"

        asset = client.get(f"/{token}/assets/site.css")
        assert asset.status_code == 200
        assert asset.text == "body { color: green; }"
    finally:
        preview_host.app.dependency_overrides.clear()
        engine.dispose()


def test_preview_host_rejects_bad_token_and_wrong_job_host(tmp_path, monkeypatch) -> None:
    client, engine, _sessions, _job_id, token = _client(tmp_path, monkeypatch)
    try:
        assert client.get(f"/{token}0/").status_code == 404
        wrong_host = TestClient(
            preview_host.app,
            base_url="http://00000000-0000-0000-0000-000000000000.localhost:8091",
        )
        assert wrong_host.get(f"/{token}/").status_code == 404
    finally:
        preview_host.app.dependency_overrides.clear()
        engine.dispose()


def test_preview_host_expires_and_clears_snapshot(tmp_path, monkeypatch) -> None:
    client, engine, sessions, job_id, token = _client(tmp_path, monkeypatch, expired=True)
    try:
        assert client.get(f"/{token}/").status_code == 404
        with sessions() as session:
            job = session.get(PreviewJobRecord, job_id)
            assert job is not None
            assert job.status == "expired"
            assert job.snapshot is None
    finally:
        preview_host.app.dependency_overrides.clear()
        engine.dispose()
