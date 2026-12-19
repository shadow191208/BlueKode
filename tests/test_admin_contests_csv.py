"""Tests for Hustlyspace Admin contest management: contests, entries, verify, submissions, CSV."""

from __future__ import annotations

import re

from sqlalchemy import select

from app.models import Contest, ContestEntry, EntrySkill, Submission, SubmissionMember, User
from scripts.seed import DEMO_PASSWORD, seed_database


def _csrf(html: str) -> str:
    m = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert m
    return m.group(1)


def _login_user(client, email: str, password: str = DEMO_PASSWORD) -> str:
    page = client.get("/login")
    token = _csrf(page.text)
    resp = client.post(
        "/login",
        data={"csrf_token": token, "email": email, "password": password},
        follow_redirects=False,
    )
    assert resp.status_code == 303
    dash = client.get("/dashboard")
    return _csrf(dash.text)


def _login_admin(client, email: str = "admin@hustlyspace.local", password: str = DEMO_PASSWORD) -> str:
    page = client.get("/admin/login")
    token = _csrf(page.text)
    resp = client.post(
        "/admin/login",
        data={"csrf_token": token, "email": email, "password": password},
        follow_redirects=False,
    )
    assert resp.status_code == 303
    admin_page = client.get("/admin")
    return _csrf(admin_page.text)


def test_admin_create_contest_entry_verify_and_submission(client, db_engine, db_session):
    seed_database(db_engine, verbose=False)
    csrf = _login_admin(client, "admin@hustlyspace.local")

    # Create contest
    r_create = client.post(
        "/admin/contests",
        data={
            "csrf_token": csrf,
            "title": "AI Builder Cup 2026",
            "field": "AI",
            "description": "Cuộc thi xây dựng trợ lý AI.",
            "status": "open",
            "allow_public_pin": "1",
        },
        follow_redirects=False,
    )
    assert r_create.status_code == 303
    contest_url = r_create.headers["location"]
    contest_id = int(contest_url.rsplit("/", 1)[-1])

    # Add manual entry with skills
    r_entry = client.post(
        f"/admin/contests/{contest_id}/entries",
        data={
            "csrf_token": csrf,
            "candidate_email": "sv1@hustlyspace.local",
            "score": "91.5",
            "rank": "1",
            "award": "Quán quân",
            "skills_text": "Python:93;FastAPI:87",
        },
        follow_redirects=False,
    )
    assert r_entry.status_code == 303

    entry = db_session.scalar(
        select(ContestEntry).where(ContestEntry.contest_id == contest_id)
    )
    assert entry is not None
    assert entry.score == 91.5
    assert entry.rank == 1
    assert entry.verified is False
    es = db_session.scalars(select(EntrySkill).where(EntrySkill.entry_id == entry.id)).all()
    assert len(es) == 2

    # Verify entry
    r_ver = client.post(
        f"/admin/contests/{contest_id}/entries/{entry.id}/verify",
        data={"csrf_token": csrf},
        follow_redirects=False,
    )
    assert r_ver.status_code == 303
    db_session.refresh(entry)
    assert entry.verified is True
    assert entry.verified_at is not None

    # Reject unsafe javascript: URL on submission
    r_bad_sub = client.post(
        f"/admin/contests/{contest_id}/submissions",
        data={
            "csrf_token": csrf,
            "entry_id": str(entry.id),
            "title": "XSS Project",
            "url": "javascript:alert(1)",
            "kind": "code",
        },
        follow_redirects=False,
    )
    assert r_bad_sub.status_code == 303
    assert db_session.scalar(select(Submission).where(Submission.title == "XSS Project")) is None

    # Create valid team submission
    r_good_sub = client.post(
        f"/admin/contests/{contest_id}/submissions",
        data={
            "csrf_token": csrf,
            "entry_id": str(entry.id),
            "title": "SmartGrader AI",
            "description": "Chấm bài tự động bằng Python.",
            "url": "https://github.com/demo/smartgrader",
            "kind": "code",
            "role_text": "Leader",
            "member_emails": "sv2@hustlyspace.local, sv3@hustlyspace.local",
        },
        follow_redirects=False,
    )
    assert r_good_sub.status_code == 303
    sub = db_session.scalar(select(Submission).where(Submission.title == "SmartGrader AI"))
    assert sub is not None
    members = db_session.scalars(
        select(SubmissionMember).where(SubmissionMember.submission_id == sub.id)
    ).all()
    assert len(members) == 3

    # Public contest page renders entry & verified badge without leaking emails
    pub = client.get(f"/contests/{contest_id}")
    assert pub.status_code == 200
    assert "AI Builder Cup 2026" in pub.text
    assert "Đã xác thực bởi Hustlyspace" in pub.text
    assert "sv1@hustlyspace.local" not in pub.text


def test_csv_import_valid_invalid_rows_and_non_admin_blocked(client, db_engine, db_session):
    seed_database(db_engine, verbose=False)

    contest = db_session.scalar(select(Contest).order_by(Contest.id.asc()))
    assert contest is not None

    csrf = _login_admin(client, "ops@hustlyspace.local")

    csv_payload = (
        "candidate_email,score,rank,award,skills\n"
        "sv7@hustlyspace.local,89.5,2,Giải Nhì,Python:90;SQL:80\n"
        "sv8@hustlyspace.local,82.0,3,,UI/UX:85\n"
        "unknown@example.com,99,1,Fake,Python:99\n"
        "sv6@hustlyspace.local,not-a-number,4,,Python:80\n"
        "sv5@hustlyspace.local,70,5,,Python:150\n"
    )

    resp = client.post(
        f"/admin/contests/{contest.id}/import-csv",
        data={"csrf_token": csrf},
        files={"csv_file": ("results.csv", csv_payload.encode("utf-8"), "text/csv")},
    )
    assert resp.status_code == 200
    assert "Báo cáo Import CSV" in resp.text
    assert "unknown@example.com" in resp.text
    assert "not-a-number" in resp.text
    assert "0–100" in resp.text

    sv7 = db_session.scalar(select(User).where(User.email == "sv7@hustlyspace.local"))
    sv8 = db_session.scalar(select(User).where(User.email == "sv8@hustlyspace.local"))
    e7 = db_session.scalar(
        select(ContestEntry).where(
            ContestEntry.contest_id == contest.id, ContestEntry.candidate_id == sv7.id
        )
    )
    e8 = db_session.scalar(
        select(ContestEntry).where(
            ContestEntry.contest_id == contest.id, ContestEntry.candidate_id == sv8.id
        )
    )
    assert e7 is not None and e7.score == 89.5 and e7.award == "Giải Nhì"
    assert e8 is not None and e8.score == 82.0


def test_non_admin_blocked_and_old_organizer_routes_removed(client, db_engine):
    seed_database(db_engine, verbose=False)

    # Legacy organizer route must no longer exist
    assert client.get("/organizer/contests").status_code == 404

    # Unauthenticated access to /admin/contests redirects to dedicated /admin/login
    r_anon = client.get("/admin/contests", follow_redirects=False)
    assert r_anon.status_code == 303
    assert r_anon.headers["location"].startswith("/admin/login")

    # Candidate & Recruiter are blocked with 403
    csrf_sv = _login_user(client, "sv1@hustlyspace.local")
    assert client.get("/admin/contests").status_code == 403
    client.post("/logout", data={"csrf_token": csrf_sv})

    _login_user(client, "recruiter@hustlyspace.local")
    assert client.get("/admin/contests").status_code == 403
