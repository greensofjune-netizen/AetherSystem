"""Serve approved static previews on isolated per-job localhost origins."""

from __future__ import annotations

import asyncio
import logging
import mimetypes
import re
from contextlib import asynccontextmanager, suppress
from datetime import datetime, timezone
from pathlib import PurePosixPath
from urllib.parse import urlsplit
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from aether_api.db import SessionLocal, get_db
from aether_api.db_models import PreviewJobRecord
from aether_api.preview_links import preview_base_url_template, verify_preview_token

LOGGER = logging.getLogger(__name__)
_EXPIRY_SWEEP_SECONDS = 30
_JOB_ID_PATTERN = re.compile(r"^[0-9a-fA-F-]{36}$")


def expire_stale_preview_snapshots(
    db: Session,
    now: datetime | None = None,
) -> int:
    current_time = now or datetime.now(timezone.utc)
    jobs = db.scalars(select(PreviewJobRecord).where(
        PreviewJobRecord.status == "completed",
        PreviewJobRecord.snapshot.is_not(None),
    )).all()
    expired_count = 0
    for job in jobs:
        expires_at = job.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at <= current_time:
            job.status = "expired"
            job.snapshot = None
            expired_count += 1
    if expired_count:
        db.commit()
    return expired_count


async def _expiry_sweeper() -> None:
    while True:
        await asyncio.sleep(_EXPIRY_SWEEP_SECONDS)
        try:
            with SessionLocal() as db:
                expire_stale_preview_snapshots(db)
        except SQLAlchemyError:
            LOGGER.exception("Unable to remove expired preview snapshots.")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    sweeper = asyncio.create_task(_expiry_sweeper())
    try:
        yield
    finally:
        sweeper.cancel()
        with suppress(asyncio.CancelledError):
            await sweeper


app = FastAPI(
    title="Aether Local Preview Host",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
    lifespan=lifespan,
)


def _job_id_from_host(request: Request) -> str:
    template = urlsplit(preview_base_url_template().format(job_id="job-id"))
    host = request.url.hostname or ""
    template_host = template.hostname or ""
    suffix = template_host.removeprefix("job-id")
    if not suffix or not host.endswith(suffix):
        raise HTTPException(404, "Preview not found.")
    job_id = host[:-len(suffix)]
    if not _JOB_ID_PATTERN.fullmatch(job_id):
        raise HTTPException(404, "Preview not found.")
    try:
        UUID(job_id)
    except ValueError as error:
        raise HTTPException(404, "Preview not found.") from error
    return job_id


def _not_found() -> HTTPException:
    return HTTPException(404, "Preview not found or expired.")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy"}


def _serve_file(asset_path: str, token: str, request: Request, db: Session) -> Response:
    job_id = _job_id_from_host(request)
    job = db.get(PreviewJobRecord, job_id)
    now = datetime.now(timezone.utc)
    if job is None:
        raise _not_found()
    expires_at = job.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= now:
        expire_stale_preview_snapshots(db, now)
        raise _not_found()
    if (
        job.status != "completed"
        or job.snapshot is None
        or not verify_preview_token(job.id, token, expires_at)
    ):
        raise _not_found()

    relative_path = asset_path or "index.html"
    if "\\" in relative_path:
        raise _not_found()
    path = PurePosixPath(relative_path)
    if path.is_absolute() or ".." in path.parts or str(path) != relative_path:
        raise _not_found()
    content = job.snapshot.get(relative_path)
    if content is None:
        raise _not_found()

    media_type = mimetypes.guess_type(relative_path)[0] or "application/octet-stream"
    return Response(
        content=content,
        media_type=media_type,
        headers={
            "Cache-Control": "no-store",
            "Content-Security-Policy": (
                "default-src 'self' data: blob:; script-src 'self'; "
                "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
                "font-src 'self' data:; media-src 'self' blob:; connect-src 'self'; "
                "object-src 'none'; base-uri 'none'; form-action 'none'; "
                "frame-ancestors 'self' http://localhost:5173 http://localhost:5174 "
                "http://127.0.0.1:5173 http://127.0.0.1:5174"
            ),
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
        },
    )


@app.get("/{token}")
@app.get("/{token}/")
@app.get("/{token}/{asset_path:path}")
def serve_preview(
    token: str,
    request: Request,
    asset_path: str = "",
    db: Session = Depends(get_db),
) -> Response:
    return _serve_file(asset_path, token, request, db)
