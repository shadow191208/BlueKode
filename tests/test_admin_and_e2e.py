"""Tests for M7: Admin dashboard/revenue/expiring/plans and full End-to-End platform journey."""

from __future__ import annotations

import re
from datetime import timedelta

from sqlalchemy import select

from app.models import Payment, Plan, Subscription, User, utcnow
from scripts.seed import DEMO_PASSWORD, seed_database


def _csrf(html: str) -> str:
    m = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert m
    return m.group(1)


def _login(client, email: str, password: str = DEMO_PASSWORD) -> str:
    token = _csrf(client.get("/login").text)
    resp = client.post(
        "/login",
        data={"csrf_token": token, "email": email, "password": password},
        follow_redirects=False,
    )
    assert resp.status_code == 303
    return _csrf(client.get("/dashboard").text)


def _login_admin(client, email: str = "admin@hustlyspace.local", password: str = DEMO_PASSWORD) -> str:
    token = _csrf(client.get("/admin/login").text)
    resp = client.post(
        "/admin/login",
        data={"csrf_token": token, "email": email, "password": password},
        follow_redirects=False,
    )
    assert resp.status_code == 303
    return _csrf(client.get("/admin").text)


def _logout(client, csrf: str) -> None:
    resp = client.post("/logout", data={"csrf_token": csrf}, follow_redirects=False)
    assert resp.status_code == 303


def test_admin_rbac_revenue_expiring_and_plan_update(client, db_engine, db_session):
    seed_database(db_engine, verbose=False)

    # Non-admin roles are blocked from /admin (403)
    for email in ["sv1@hustlyspace.local", "recruiter@hustlyspace.local", "hr@finnova.local"]:
        csrf = _login(client, email)
        assert client.get("/admin").status_code == 403
        _logout(client, csrf)

    # Add a failed payment -> must NOT be counted in revenue
    free_buyer = db_session.scalar(select(User).where(User.email == "talent@nexgen.local"))
    db_session.add(
        Payment(
            buyer_id=free_buyer.id,
            plan_code="pro",
            amount_vnd=799_000,
            status="failed",
            provider="fake",
            provider_ref="failed-ref-admin-test",
        )
    )
    db_session.commit()

    # Login as Hustlyspace admin via dedicated /admin/login
    csrf_admin = _login_admin(client, "admin@hustlyspace.local")
    page = client.get("/admin")
    assert page.status_code == 200
    # Seed paid payments: 799k + 799k + 299k = 1.897.000 VND (failed 799k excluded!)
    assert "1.897.000 VND" in page.text
    # FinNova Labs Basic expires in 3 days -> appears in 7-day expiring list
    assert "FinNova Labs" in page.text

    # Update Basic plan price & unlock quota
    basic = db_session.scalar(select(Plan).where(Plan.code == "basic"))
    r_upd = client.post(
        f"/admin/plans/{basic.id}",
        data={
            "csrf_token": csrf_admin,
            "name": "Basic Plus",
            "price_vnd": "349000",
            "period_days": "30",
            "unlock_quota": "25",
            "is_active": "1",
        },
        follow_redirects=False,
    )
    assert r_upd.status_code == 303
    db_session.refresh(basic)
    assert basic.name == "Basic Plus"
    assert basic.price_vnd == 349_000
    assert basic.unlock_quota == 25


def test_full_end_to_end_journey(client, db_engine, db_session):
    """End-to-end flow: participate -> pin -> generate CV -> subscribe -> search -> unlock -> view CV/contact -> apply -> admin."""
    seed_database(db_engine, verbose=False)

    # 1. Register a brand-new candidate with bio
    reg_csrf = _csrf(client.get("/register").text)
    r_reg = client.post(
        "/register",
        data={
            "csrf_token": reg_csrf,
            "role": "candidate",
            "display_name": "E2E Sinh Viên",
            "email": "e2esv@contestcv.local",
            "password": "password123",
            "school": "ĐH Bách khoa E2E",
            "headline": "AI & Python Builder",
            "bio": "Sinh viên E2E đam mê xây dựng hệ thống Python thực chiến.",
        },
        follow_redirects=False,
    )
    assert r_reg.status_code == 303
    csrf_sv = _csrf(client.get("/dashboard").text)
    # Turn on open_to_work + add phone
    client.post(
        "/me/profile",
        data={
            "csrf_token": csrf_sv,
            "bio": "Sinh viên E2E đam mê xây dựng hệ thống Python thực chiến.",
            "school": "ĐH Bách khoa E2E",
            "headline": "AI & Python Builder",
            "contact_email": "e2esv@contestcv.local",
            "contact_phone": "0988777666",
            "visibility": "public",
            "open_to_work": "1",
        },
        follow_redirects=False,
    )
    e2e_sv = db_session.scalar(select(User).where(User.email == "e2esv@contestcv.local"))
    assert e2e_sv is not None
    _logout(client, csrf_sv)

    # 2. Hustlyspace Admin creates contest, imports CSV result for e2esv, verifies it
    csrf_admin = _login_admin(client, "admin@hustlyspace.local")
    r_c = client.post(
        "/admin/contests",
        data={
            "csrf_token": csrf_admin,
            "title": "E2E National Hackathon 2026",
            "field": "AI",
            "description": "Cuộc thi kiểm thử E2E.",
            "status": "closed",
            "allow_public_pin": "1",
        },
        follow_redirects=False,
    )
    contest_id = int(r_c.headers["location"].rsplit("/", 1)[-1])
    csv_body = "candidate_email,score,rank,award,skills\ne2esv@contestcv.local,96,1,Quán quân E2E,Python:95;SQL:88\n"
    r_imp = client.post(
        f"/admin/contests/{contest_id}/import-csv",
        data={"csrf_token": csrf_admin, "csv_text": csv_body},
    )
    assert r_imp.status_code == 200
    from app.models import ContestEntry

    entry = db_session.scalar(
        select(ContestEntry).where(
            ContestEntry.contest_id == contest_id, ContestEntry.candidate_id == e2e_sv.id
        )
    )
    assert entry is not None
    client.post(
        f"/admin/contests/{contest_id}/entries/{entry.id}/verify",
        data={"csrf_token": csrf_admin},
    )
    _logout(client, csrf_admin)

    # 3. Candidate pins the entry & generates CV v1
    csrf_sv = _login(client, "e2esv@contestcv.local", "password123")
    client.post(
        "/me/pins",
        data={"csrf_token": csrf_sv, "item_type": "entry", "item_id": str(entry.id)},
        follow_redirects=False,
    )
    r_cv = client.post("/me/cv/generate", data={"csrf_token": csrf_sv}, follow_redirects=False)
    assert r_cv.status_code == 303
    cv_page = client.get("/me/cv")
    assert "Quán quân E2E" in cv_page.text
    assert "Python" in cv_page.text

    # Candidate sees matching jobs & applies to the top open job
    jobs_page = client.get("/me/jobs")
    assert jobs_page.status_code == 200
    m_apply = re.search(r'action="/me/jobs/(\d+)/apply"', jobs_page.text)
    assert m_apply
    applied_job_id = int(m_apply.group(1))
    client.post(f"/me/jobs/{applied_job_id}/apply", data={"csrf_token": csrf_sv})
    _logout(client, csrf_sv)

    # 4. Enterprise buyer NexGen (no plan) hits paywall -> subscribes to Basic -> searches -> unlocks e2esv -> views CV & contact
    csrf_buyer = _login(client, "talent@nexgen.local")
    blocked = client.get("/buyer/search")
    assert "Nâng cấp để tìm" in blocked.text
    assert "E2E Sinh Viên" not in blocked.text

    client.post(
        "/billing/subscribe",
        data={"csrf_token": csrf_buyer, "plan_code": "basic"},
        follow_redirects=False,
    )
    search_ok = client.get("/buyer/search", params={"field": "AI", "verified_only": "1"})
    assert "E2E Sinh Viên" in search_ok.text
    assert "0988777666" not in search_ok.text  # still hidden before unlock!

    r_unlock = client.post(
        f"/buyer/unlock/{e2e_sv.id}", data={"csrf_token": csrf_buyer}, follow_redirects=False
    )
    assert r_unlock.status_code == 303
    unlocked_page = client.get(f"/buyer/unlocked/{e2e_sv.id}")
    assert unlocked_page.status_code == 200
    assert "e2esv@contestcv.local" in unlocked_page.text
    assert "0988777666" in unlocked_page.text
    assert "ĐH Bách khoa E2E" in unlocked_page.text
    assert "Quán quân E2E" in unlocked_page.text
    _logout(client, csrf_buyer)

    # 5. Hustlyspace Admin sees updated revenue (1.897.000 + 299.000 = 2.196.000 VND)
    _login_admin(client, "admin@hustlyspace.local")
    admin_page = client.get("/admin")
    assert admin_page.status_code == 200
    assert "2.196.000 VND" in admin_page.text
