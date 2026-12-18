"""Smoke tests for M0 skeleton, offline assets, and SQLite PRAGMA."""

from __future__ import annotations

from sqlalchemy import text


def test_home_page_renders_offline(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "ContestCV" in resp.text
    assert "http://cdn" not in resp.text
    assert "https://cdn" not in resp.text
    assert "fonts.googleapis.com" not in resp.text


def test_static_assets_served(client):
    css_resp = client.get("/static/style.css")
    assert css_resp.status_code == 200
    assert "prefers-color-scheme" in css_resp.text
    assert "fonts.googleapis.com" not in css_resp.text

    js_resp = client.get("/static/app.js")
    assert js_resp.status_code == 200


def test_sqlite_foreign_keys_pragma_enabled(db_session):
    result = db_session.execute(text("PRAGMA foreign_keys")).scalar()
    assert result == 1


def test_test_client_does_not_touch_default_db(monkeypatch, db_engine):
    import app.db as app_db
    from fastapi.testclient import TestClient
    from app.main import create_app

    called = []
    monkeypatch.setattr(app_db, "init_db", lambda *a, **kw: called.append((a, kw)))
    app = create_app(db_engine=db_engine, init_database=False)
    with TestClient(app) as c:
        assert c.get("/").status_code == 200
    assert called == []
