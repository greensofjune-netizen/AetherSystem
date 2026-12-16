from __future__ import annotations

import os

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from aether_api.config import load_config

POSTGRES_TOKEN_SCOPE = "https://ossrdbms-aad.database.windows.net/.default"


def _normalize_database_url(url: str) -> str:
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


def create_database_engine(database_url: str | None = None):
    url = _normalize_database_url(database_url or load_config().database_url)
    is_sqlite = url.startswith("sqlite")
    use_managed_identity = os.environ.get("AZURE_POSTGRESQL_USE_MANAGED_IDENTITY", "").strip().lower() == "true"
    if use_managed_identity and not url.startswith("postgresql+psycopg://"):
        raise ValueError("Managed identity database authentication requires PostgreSQL.")

    database_engine = create_engine(
        url,
        pool_pre_ping=True,
        connect_args={"check_same_thread": False} if is_sqlite else {},
    )

    if is_sqlite:
        @event.listens_for(database_engine, "connect")
        def enable_sqlite_foreign_keys(connection, _record) -> None:
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    if use_managed_identity:
        from azure.identity import DefaultAzureCredential

        credential = DefaultAzureCredential()

        @event.listens_for(database_engine, "do_connect")
        def inject_postgres_token(_dialect, _record, _args, parameters) -> None:
            parameters["password"] = credential.get_token(POSTGRES_TOKEN_SCOPE).token

    return database_engine


engine = create_database_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db():
    session: Session = SessionLocal()
    try:
        yield session
    finally:
        session.close()