"""Tests for M6: skill matching formula, job postings CRUD, applications, and contact privacy."""

from __future__ import annotations

import re

from sqlalchemy import func, select

from app.models import Application, JobPosting, Skill, User
from app.services import matching
from scripts.seed import DEMO_PASSWORD, seed_database


def _csrf(html: str) -> str:
    m = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert m
    return m.group(1)


def _login(client, email: str) -> str:
    token = _csrf(client.get("/login").text)
    resp = client.post(
        "/login",
        data={"csrf_token": token, "email": email, "password": DEMO_PASSWORD},
        follow_redirects=False,
    )
    assert resp.status_code == 303
    return _csrf(client.get("/dashboard").text)


def test_matching_formula_exact_examples():
    # Example 1: Python 90/80 -> 1.0, SQL 40/80 -> 0.5, Rust missing -> 0.0 => avg = 1.5/3 = 50.0%
    res = matching.calculate_match(
        candidate_skills={"Python": 90, "SQL": 40},
        required_skills=[("Python", 80), ("SQL", 80), ("Rust", 60)],
    )
    assert res["score_percent"] == 50.0
    missing_names = [m["name"] for m in res["missing_skills"]]
    assert missing_names == ["SQL", "Rust"]
    assert [m["name"] for m in res["matched_skills"]] == ["Python"]

    # Example 2: All skills exceed min_level -> capped at 100.0%
    res_full = matching.calculate_match(
        candidate_skills={"Python": 100, "SQL": 95},
        required_skills=[("Python", 80), ("SQL", 70)],
    )
    assert res_full["score_percent"] == 100.0
    assert res_full["missing_skills"] == []

    # Example 3: No candidate skills -> 0.0%
    res_zero = matching.calculate_match(
        candidate_skills={},
        required_skills=[("Python", 80), ("SQL", 70)],
    )
    assert res_zero["score_percent"] == 0.0
    assert len(res_zero["missing_skills"]) == 2


def test_job_posting_apply_once_status_update_and_contact_privacy(client, db_engine, db_session):
    seed_database(db_engine, verbose=False)
    py = db_session.scalar(select(Skill).where(Skill.name == "Python"))
    sql = db_session.scalar(select(Skill).where(Skill.name == "SQL"))
    sv2 = db_session.scalar(select(User).where(User.email == "sv2@hustlyspace.local"))
    assert py and sql and sv2

    # 1. Recruiter creates a new job posting
    csrf_rec = _login(client, "recruiter@hustlyspace.local")
    r_create = client.post(
        "/buyer/jobs",
        data={
            "csrf_token": csrf_rec,
            "title": "Data Platform Intern",
            "location": "Hà Nội",
            "description": "Xây dựng ETL bằng Python & SQL.",
            "status": "open",
            "skill_ids": [str(py.id), str(sql.id)],
            f"min_level_{py.id}": "85",
            f"min_level_{sql.id}": "80",
        },
        follow_redirects=False,
    )
    assert r_create.status_code == 303
    posting_id = int(r_create.headers["location"].rsplit("/", 1)[-1])

    # 2. Candidate sv2 (NOT unlocked by recruiter) sees ranked jobs and applies once
    client.post("/logout", data={"csrf_token": csrf_rec})
    csrf_sv2 = _login(client, "sv2@hustlyspace.local")

    jobs_page = client.get("/me/jobs")
    assert jobs_page.status_code == 200
    assert "Data Platform Intern" in jobs_page.text
    # sv2 has UI/UX + Figma + Product Strategy -> Product Designer Intern should rank ahead of Data Platform Intern
    assert jobs_page.text.index("Product Designer Intern") < jobs_page.text.index("Data Platform Intern")

    r_apply1 = client.post(
        f"/me/jobs/{posting_id}/apply", data={"csrf_token": csrf_sv2}, follow_redirects=False
    )
    assert r_apply1.status_code == 303

    # Applying a second time does not create duplicate row
    r_apply2 = client.post(
        f"/me/jobs/{posting_id}/apply", data={"csrf_token": csrf_sv2}, follow_redirects=False
    )
    assert r_apply2.status_code == 303
    app_count = db_session.scalar(
        select(func.count(Application.id)).where(
            Application.posting_id == posting_id, Application.candidate_id == sv2.id
        )
    )
    assert app_count == 1

    # 3. Recruiter views applicants: sees sv2, updates status, but CANNOT see sv2's contact before unlock!
    client.post("/logout", data={"csrf_token": csrf_sv2})
    csrf_rec2 = _login(client, "recruiter@hustlyspace.local")

    job_detail = client.get(f"/buyer/jobs/{posting_id}")
    assert job_detail.status_code == 200
    assert "Trần Lan Anh" in job_detail.text
    assert "Chưa mở khóa liên hệ" in job_detail.text
    assert "sv2@hustlyspace.local" not in job_detail.text
    assert "0901000102" not in job_detail.text

    app_row = db_session.scalar(
        select(Application).where(
            Application.posting_id == posting_id, Application.candidate_id == sv2.id
        )
    )
    r_status = client.post(
        f"/buyer/jobs/{posting_id}/applications/{app_row.id}/status",
        data={"csrf_token": csrf_rec2, "status": "accepted"},
        follow_redirects=False,
    )
    assert r_status.status_code == 303
    db_session.refresh(app_row)
    assert app_row.status == "accepted"

    # 4. Another enterprise buyer (NexGen) cannot edit or view recruiter's job posting -> 403
    client.post("/logout", data={"csrf_token": csrf_rec2})
    _login(client, "talent@nexgen.local")
    assert client.get(f"/buyer/jobs/{posting_id}").status_code == 403
