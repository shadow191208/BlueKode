"""Tests for M1: 17-table schema, idempotent 3-role seed, registration, dedicated /admin/login, CSRF, RBAC."""

from __future__ import annotations

import re

from fastapi import Depends
from sqlalchemy import inspect, select

from app.models import Contest, Plan, Profile, Skill, Subscription, User
from app.security import require_roles
from scripts.seed import DEMO_PASSWORD, seed_database


def _extract_csrf(html: str) -> str:
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert match, "CSRF token not found in rendered HTML"
    return match.group(1)


def test_all_17_tables_created(db_engine):
    inspector = inspect(db_engine)
    tables = set(inspector.get_table_names())
    expected = {
        "users",
        "profiles",
        "skills",
        "contests",
        "contest_entries",
        "entry_skills",
        "submissions",
        "submission_members",
        "pinned_items",
        "generated_cvs",
        "job_postings",
        "job_posting_skills",
        "applications",
        "plans",
        "subscriptions",
        "payments",
        "unlocks",
    }
    assert expected.issubset(tables)


def test_seed_is_idempotent_and_3_role_model(db_engine, db_session):
    seed_database(db_engine, verbose=False)
    seed_database(db_engine, verbose=False)

    users = db_session.scalars(select(User)).all()
    assert len(users) == 13
    assert sum(1 for u in users if u.role == "admin") == 2
    assert sum(1 for u in users if u.role == "recruiter") == 3
    assert sum(1 for u in users if u.role == "candidate") == 8
    assert sum(1 for u in users if u.role == "organizer") == 0

    profiles = db_session.scalars(select(Profile)).all()
    assert len(profiles) == 8
    assert sum(1 for p in profiles if p.open_to_work) == 5
    assert all(p.bio.strip() for p in profiles)

    skills = db_session.scalars(select(Skill)).all()
    assert len(skills) == 12

    contests = db_session.scalars(select(Contest)).all()
    assert len(contests) == 4
    assert sum(1 for c in contests if not c.allow_public_pin) == 1

    plans = db_session.scalars(select(Plan)).all()
    assert {p.code for p in plans} == {"basic", "pro"}

    subs = db_session.scalars(select(Subscription)).all()
    assert len(subs) == 2


def test_register_login_logout_and_password_policy(client, db_session):
    reg_get = client.get("/register")
    assert reg_get.status_code == 200
    assert "organizer" not in reg_get.text.lower()
    assert "Ban tổ chức" not in reg_get.text
    csrf = _extract_csrf(reg_get.text)

    # Reject short password (< 8 chars)
    bad_pw = client.post(
        "/register",
        data={
            "csrf_token": csrf,
            "role": "candidate",
            "display_name": "Test SV",
            "email": "newsv@example.com",
            "password": "short",
            "bio": "Bio demo",
        },
    )
    assert bad_pw.status_code == 400
    assert "8 ký tự" in bad_pw.text

    # Reject self-registering as admin OR organizer
    for forbidden_role in ("admin", "organizer"):
        bad_role = client.post(
            "/register",
            data={
                "csrf_token": csrf,
                "role": forbidden_role,
                "display_name": f"Fake {forbidden_role}",
                "email": f"fake_{forbidden_role}@example.com",
                "password": "password123",
                "org_name": "Fake Org",
            },
        )
        assert bad_role.status_code == 400

    # Valid candidate registration creates user + profile with bio
    ok_reg = client.post(
        "/register",
        data={
            "csrf_token": csrf,
            "role": "candidate",
            "display_name": "Sinh Viên Mới",
            "email": "newsv@example.com",
            "password": "password123",
            "school": "ĐH Bách khoa",
            "headline": "Backend Developer",
            "bio": "Đam mê Python và giải quyết bài toán thực tế.",
        },
        follow_redirects=False,
    )
    assert ok_reg.status_code == 303
    assert ok_reg.headers["location"] == "/dashboard"

    user = db_session.scalar(select(User).where(User.email == "newsv@example.com"))
    assert user is not None
    assert user.password_hash.startswith("$argon2")
    profile = db_session.get(Profile, user.id)
    assert profile is not None
    assert profile.bio == "Đam mê Python và giải quyết bài toán thực tế."
    assert profile.open_to_work is False

    # Dashboard accessible after registration
    dash = client.get("/dashboard")
    assert dash.status_code == 200
    assert "Sinh Viên Mới" in dash.text

    # Logout with CSRF
    dash_csrf = _extract_csrf(dash.text)
    out = client.post("/logout", data={"csrf_token": dash_csrf}, follow_redirects=False)
    assert out.status_code == 303

    # Accessing dashboard while logged out redirects to /login
    anon_dash = client.get("/dashboard", follow_redirects=False)
    assert anon_dash.status_code == 303
    assert anon_dash.headers["location"].startswith("/login")

    # Login back in
    login_page = client.get("/login")
    login_csrf = _extract_csrf(login_page.text)
    bad_login = client.post(
        "/login",
        data={"csrf_token": login_csrf, "email": "newsv@example.com", "password": "wrongpassword"},
    )
    assert bad_login.status_code == 400

    good_login = client.post(
        "/login",
        data={"csrf_token": login_csrf, "email": "newsv@example.com", "password": "password123"},
        follow_redirects=False,
    )
    assert good_login.status_code == 303
    assert good_login.headers["location"] == "/dashboard"


def test_dedicated_hustlyspace_admin_login_portal(client, db_engine):
    seed_database(db_engine, verbose=False)

    # /hustly/login URL-encodes next parameter safely (preserves query strings)
    alias = client.get("/hustly/login", params={"next": "/admin/contests?a=1&b=2"}, follow_redirects=False)
    assert alias.status_code == 303
    assert alias.headers["location"] == "/admin/login?next=/admin/contests%3Fa%3D1%26b%3D2"

    # Control chars / scheme-based next_url fall back safely to /admin
    alias_ctrl = client.get("/hustly/login", params={"next": "/\t/evil.com"}, follow_redirects=False)
    assert alias_ctrl.status_code == 303
    assert alias_ctrl.headers["location"] == "/admin/login?next=/admin"

    # Unauthenticated /admin redirects to /admin/login (not /login)
    r_anon = client.get("/admin", follow_redirects=False)
    assert r_anon.status_code == 303
    assert r_anon.headers["location"].startswith("/admin/login")

    # Admin CANNOT log in via public /login -> blocked 403 and guided to /admin/login
    pub_csrf = _extract_csrf(client.get("/login").text)
    r_pub_admin = client.post(
        "/login",
        data={"csrf_token": pub_csrf, "email": "admin@hustlyspace.local", "password": DEMO_PASSWORD},
        follow_redirects=False,
    )
    assert r_pub_admin.status_code == 403
    assert "/admin/login" in r_pub_admin.text

    # Non-admin (candidate / recruiter) CANNOT log in via /admin/login -> blocked 403
    admin_login_page = client.get("/admin/login")
    assert admin_login_page.status_code == 200
    admin_csrf = _extract_csrf(admin_login_page.text)

    for non_admin_email in ("sv1@hustlyspace.local", "recruiter@hustlyspace.local"):
        r_blocked = client.post(
            "/admin/login",
            data={"csrf_token": admin_csrf, "email": non_admin_email, "password": DEMO_PASSWORD},
            follow_redirects=False,
        )
        assert r_blocked.status_code == 403

    # Logged-in non-admin submitting invalid/non-admin creds to /admin/login preserves current_user banner
    sv_login_csrf = _extract_csrf(client.get("/login").text)
    client.post(
        "/login",
        data={"csrf_token": sv_login_csrf, "email": "sv1@hustlyspace.local", "password": DEMO_PASSWORD},
        follow_redirects=False,
    )
    sv_admin_csrf = _extract_csrf(client.get("/admin/login").text)
    r_sv_fail = client.post(
        "/admin/login",
        data={"csrf_token": sv_admin_csrf, "email": "sv1@hustlyspace.local", "password": DEMO_PASSWORD},
        follow_redirects=False,
    )
    assert r_sv_fail.status_code == 403
    assert "Nguyễn Minh Nhật" in r_sv_fail.text
    assert "chuyển sang phiên làm việc Quản trị Hustlyspace" in r_sv_fail.text

    # Valid Hustlyspace admin succeeds via /admin/login, rotates CSRF token, and honors safe next_url
    r_ok = client.post(
        "/admin/login",
        data={
            "csrf_token": sv_admin_csrf,
            "email": "admin@hustlyspace.local",
            "password": DEMO_PASSWORD,
            "next_url": "/\t/evil.com",
        },
        follow_redirects=False,
    )
    assert r_ok.status_code == 303
    assert r_ok.headers["location"] == "/admin"
    admin_html = client.get("/admin").text
    assert _extract_csrf(admin_html) != sv_admin_csrf

    # Already-logged-in admin visiting GET /admin/login?next=/admin/contests redirects to safe next
    r_already = client.get("/admin/login", params={"next": "/admin/contests"}, follow_redirects=False)
    assert r_already.status_code == 303
    assert r_already.headers["location"] == "/admin/contests"


def test_csrf_protection_blocks_missing_or_wrong_token(client):
    client.get("/login")
    resp = client.post("/login", data={"email": "a@b.com", "password": "password123"})
    assert resp.status_code == 403

    resp_wrong = client.post(
        "/login",
        data={"csrf_token": "tampered-token", "email": "a@b.com", "password": "password123"},
    )
    assert resp_wrong.status_code == 403

    client.get("/admin/login")
    resp_admin = client.post("/admin/login", data={"email": "admin@hustlyspace.local", "password": "password123"})
    assert resp_admin.status_code == 403


def test_role_based_access_control(client, db_engine):
    seed_database(db_engine, verbose=False)

    @client.app.get("/_test_recruiter_only")
    def _rec_only(_user: User = Depends(require_roles("recruiter"))):
        return {"ok": True}

    # Unauthenticated -> redirect to /login
    r_anon = client.get("/_test_recruiter_only", follow_redirects=False)
    assert r_anon.status_code == 303
    assert r_anon.headers["location"].startswith("/login")

    # Login as candidate -> forbidden (403)
    csrf = _extract_csrf(client.get("/login").text)
    client.post(
        "/login",
        data={"csrf_token": csrf, "email": "sv1@hustlyspace.local", "password": DEMO_PASSWORD},
    )
    r_cand = client.get("/_test_recruiter_only")
    assert r_cand.status_code == 403

    # Logout and login as recruiter -> allowed (200)
    csrf2 = _extract_csrf(client.get("/dashboard").text)
    client.post("/logout", data={"csrf_token": csrf2})
    csrf3 = _extract_csrf(client.get("/login").text)
    client.post(
        "/login",
        data={"csrf_token": csrf3, "email": "recruiter@hustlyspace.local", "password": DEMO_PASSWORD},
    )
    r_rec = client.get("/_test_recruiter_only")
    assert r_rec.status_code == 200
    assert r_rec.json() == {"ok": True}
