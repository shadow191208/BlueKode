"""Shared pytest fixtures using an isolated temporary SQLite database."""

from __future__ import annotations

import os

os.environ.setdefault("SQLALCHEMY_DISABLE_CYEXTENSION", "1")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.db import Base, create_db_engine, get_db
from app.main import create_app


@pytest.fixture()
def db_engine(tmp_path):
    db_file = tmp_path / "test_app.db"
    eng = create_db_engine(f"sqlite:///{db_file.as_posix()}")
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=eng)
    yield eng
    eng.dispose()


@pytest.fixture()
def db_session(db_engine):
    SessionTesting = sessionmaker(bind=db_engine, autoflush=False, autocommit=False, expire_on_commit=False)
    session = SessionTesting()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db_engine):
    SessionTesting = sessionmaker(bind=db_engine, autoflush=False, autocommit=False, expire_on_commit=False)
    app = create_app(db_engine=db_engine, init_database=False)

    def _override_get_db():
        db = SessionTesting()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
