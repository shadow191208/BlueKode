"""Smoke tests for M0 skeleton, offline assets, and SQLite PRAGMA."""

from __future__ import annotations

from sqlalchemy import text


def test_home_page_renders_offline(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "hustlyspace" in resp.text.lower()
    assert "http://cdn" not in resp.text
    assert "https://cdn" not in resp.text
    assert "fonts.googleapis.com" not in resp.text
    # Light/Dark theme: toggle button + pre-paint script honouring the OS preference
    assert 'id="themeToggle"' in resp.text
    assert "prefers-color-scheme: dark" in resp.text
    assert "/static/fonts/fonts.css" in resp.text


def test_static_assets_served(client):
    css_resp = client.get("/static/style.css")
    assert css_resp.status_code == 200
    # Hustlyspace tokens for both themes
    assert ":root" in css_resp.text
    assert "html.dark" in css_resp.text
    assert "--home-wash" in css_resp.text
    assert "fonts.googleapis.com" not in css_resp.text

    js_resp = client.get("/static/app.js")
    assert js_resp.status_code == 200
    assert "prefers-color-scheme" in js_resp.text
    assert "localStorage" in js_resp.text


def test_bundled_fonts_and_logo_are_local(client):
    fonts_css = client.get("/static/fonts/fonts.css")
    assert fonts_css.status_code == 200
    assert "https://" not in fonts_css.text
    assert "Be Vietnam Pro" in fonts_css.text
    assert "Plus Jakarta Sans" in fonts_css.text
    assert client.get("/static/fonts/be-vietnam-pro-vietnamese-400.woff2").status_code == 200
    assert client.get("/static/img/logo-icon.svg").status_code == 200
    assert client.get("/static/img/favicon.ico").status_code == 200


def test_sqlite_foreign_keys_pragma_enabled(db_session):
    result = db_session.execute(text("PRAGMA foreign_keys")).scalar()
    assert result == 1


def test_test_client_does_not_touch_default_db(monkeypatch, db_engine):
    import app.main as app_main
    from fastapi.testclient import TestClient

    called = []
    monkeypatch.setattr(app_main, "init_db", lambda *a, **kw: called.append((a, kw)))
    app = app_main.create_app(db_engine=db_engine, init_database=False)
    with TestClient(app) as c:
        assert c.get("/").status_code == 200
    assert called == []
