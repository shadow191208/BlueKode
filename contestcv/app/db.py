"""SQLAlchemy 2.x engine, session factory, and SQLite PRAGMA setup."""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import settings


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def create_db_engine(database_url: str | None = None) -> Engine:
    """Create a SQLAlchemy engine compatible with both SQLite and PostgreSQL."""
    url = database_url or settings.database_url
    is_sqlite = url.startswith("sqlite")

    kwargs: dict = {"future": True}
    if is_sqlite:
        kwargs["connect_args"] = {"check_same_thread": False}
        if ":memory:" in url:
            kwargs["poolclass"] = StaticPool

    eng = create_engine(url, **kwargs)

    if is_sqlite:
        @event.listens_for(eng, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return eng


engine = create_db_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def _ensure_profile_columns(target_engine: Engine) -> None:
    """Idempotently add newly introduced columns on `profiles` for existing SQLite databases."""
    if not str(target_engine.url).startswith("sqlite"):
        return
    desired_columns = {
        "first_name": "VARCHAR(50) NOT NULL DEFAULT ''",
        "last_name": "VARCHAR(50) NOT NULL DEFAULT ''",
        "tribe": "VARCHAR(20) NOT NULL DEFAULT ''",
        "instagram_url": "VARCHAR(255) NOT NULL DEFAULT ''",
        "facebook_url": "VARCHAR(255) NOT NULL DEFAULT ''",
        "linkedin_url": "VARCHAR(255) NOT NULL DEFAULT ''",
        "date_of_birth": "VARCHAR(20) NOT NULL DEFAULT ''",
        "gender": "VARCHAR(32) NOT NULL DEFAULT ''",
        "province": "VARCHAR(80) NOT NULL DEFAULT ''",
        "cv_url": "VARCHAR(500) NOT NULL DEFAULT ''",
        "cv_file_path": "VARCHAR(255) NOT NULL DEFAULT ''",
        "cv_file_name": "VARCHAR(255) NOT NULL DEFAULT ''",
        "primary_field": "VARCHAR(80) NOT NULL DEFAULT 'Công nghệ'",
        "sub_fields": "TEXT NOT NULL DEFAULT '[]'",
        "selected_skills": "TEXT NOT NULL DEFAULT '[]'",
    }
    with target_engine.begin() as conn:
        rows = conn.exec_driver_sql("PRAGMA table_info(profiles)").fetchall()
        if not rows:
            return
        existing = {row[1] for row in rows}
        for col_name, col_def in desired_columns.items():
            if col_name not in existing:
                conn.exec_driver_sql(f"ALTER TABLE profiles ADD COLUMN {col_name} {col_def}")


def init_db(target_engine: Engine | None = None) -> None:
    """Create all tables for demo mode (production uses Alembic migrations)."""
    import app.models  # noqa: F401 - ensure all model metadata is registered

    eng = target_engine or engine
    Base.metadata.create_all(bind=eng)
    _ensure_profile_columns(eng)


def get_db() -> Generator[Session, None, None]:
    """Yield a request-scoped database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
