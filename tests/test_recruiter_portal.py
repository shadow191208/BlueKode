"""Tests for the upgraded BlueKode Recruiter Portal: Overview, Discover Talent evidence filters,
Evidence Viewer, Shortlist pipeline, Candidate Comparison, Interview Management, and privacy."""

from __future__ import annotations

import re

from sqlalchemy import select

from app.models import InterviewInvitation, JobPosting, ShortlistEntry, User
from scripts.seed import DEMO_PASSWORD, seed_database


def _csrf(html: str) -> str:
    m = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert m, "CSRF token not found in HTML"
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


def test_recruiter_overview_and_paywall_privacy(client, db_engine):
    seed_database(db_engine, verbose=False)

    # 1. Pro recruiter sees real KPIs, recent discoveries, shortlist, and pending interviews
    _login(client, "recruiter@hustlyspace.local")
    r_dash = client.get("/dashboard")
    assert r_dash.status_code == 200
    assert "BlueKode · Verified Talent Intelligence" in r_dash.text
    assert "TechCorp Vietnam" in r_dash.text
    assert "Nguyễn Minh Nhật" in r_dash.text

    r_over = client.get("/buyer/overview")
    assert r_over.status_code == 200
    assert "Lời mời phỏng vấn đang chờ" in r_over.text

    # 2. Free recruiter (no subscription) does NOT see candidate discoveries on Overview
    csrf_pro = _csrf(r_over.text)
    client.post("/logout", data={"csrf_token": csrf_pro})
    _login(client, "talent@nexgen.local")
    r_free = client.get("/buyer/overview")
    assert r_free.status_code == 200
    assert "Cần gói dịch vụ còn hạn để khám phá ứng viên" in r_free.text
    assert "Nguyễn Minh Nhật" not in r_free.text
    assert "Trần Lan Anh" not in r_free.text


def test_discover_talent_evidence_filters_project_search_and_job_match(
    client, db_engine, db_session
):
    seed_database(db_engine, verbose=False)
    _login(client, "recruiter@hustlyspace.local")

    # Search by pinned project title ("FinPulse")
    r_proj = client.get("/buyer/search", params={"q": "FinPulse"})
    assert r_proj.status_code == 200
    assert "Nguyễn Minh Nhật" in r_proj.text
    assert "FinPulse AI" in r_proj.text

    # Filter by has_github=1 & has_project=1
    r_gh = client.get("/buyer/search", params={"has_github": "1", "has_project": "1"})
    assert r_gh.status_code == 200
    assert "Nguyễn Minh Nhật" in r_gh.text
    assert "GitHub" in r_gh.text
    # Never leaks private contact or school on search cards
    assert "sv1@hustlyspace.local" not in r_gh.text
    assert "0901000101" not in r_gh.text

    # Match score by own job posting
    job = db_session.scalar(
        select(JobPosting).where(JobPosting.title.contains("Backend Python"))
    )
    assert job is not None
    r_match = client.get(
        "/buyer/search", params={"job_id": str(job.id), "sort": "match_score"}
    )
    assert r_match.status_code == 200
    assert "Phù hợp" in r_match.text
    assert "%" in r_match.text


def test_candidate_evidence_viewer_and_privacy_boundary(client, db_engine, db_session):
    seed_database(db_engine, verbose=False)
    sv1 = db_session.scalar(select(User).where(User.email == "sv1@hustlyspace.local"))
    sv2 = db_session.scalar(select(User).where(User.email == "sv2@hustlyspace.local"))
    assert sv1 and sv2

    _login(client, "recruiter@hustlyspace.local")

    # sv1 IS unlocked by recruiter_pro -> sees contact & school + Skill -> Project -> Evidence
    r_sv1 = client.get(f"/buyer/candidates/{sv1.id}")
    assert r_sv1.status_code == 200
    assert "Skill → Project → Evidence" in r_sv1.text
    assert "Organizer-verified" in r_sv1.text
    assert "FinPulse AI" in r_sv1.text
    assert "sv1@hustlyspace.local" in r_sv1.text
    assert "ĐH Bách khoa Hà Nội" in r_sv1.text

    # sv2 is NOT unlocked -> sees public evidence, NEVER sees email, phone, or school!
    r_sv2 = client.get(f"/buyer/candidates/{sv2.id}")
    assert r_sv2.status_code == 200
    assert "CareFlow UX" in r_sv2.text
    assert "Organizer-verified" in r_sv2.text
    assert "sv2@hustlyspace.local" not in r_sv2.text
    assert "0901000102" not in r_sv2.text
    assert "ĐH Ngoại thương" not in r_sv2.text


def test_shortlist_crud_comparison_and_interviews_workflow(client, db_engine, db_session):
    seed_database(db_engine, verbose=False)
    sv4 = db_session.scalar(select(User).where(User.email == "sv4@hustlyspace.local"))
    sv2 = db_session.scalar(select(User).where(User.email == "sv2@hustlyspace.local"))
    rec = db_session.scalar(select(User).where(User.email == "recruiter@hustlyspace.local"))
    assert sv4 and sv2 and rec

    csrf = _login(client, "recruiter@hustlyspace.local")

    # 1. Toggle save sv4 to shortlist
    r_toggle = client.post(
        f"/buyer/shortlist/toggle/{sv4.id}",
        data={"csrf_token": csrf, "next_url": "/buyer/shortlist"},
        follow_redirects=False,
    )
    assert r_toggle.status_code == 303
    entry = db_session.scalar(
        select(ShortlistEntry).where(
            ShortlistEntry.recruiter_id == rec.id,
            ShortlistEntry.candidate_id == sv4.id,
        )
    )
    assert entry is not None
    assert entry.status == "shortlisted"

    # 2. Update shortlist status + notes
    r_save = client.post(
        f"/buyer/shortlist/save/{sv4.id}",
        data={
            "csrf_token": csrf,
            "status": "contacted",
            "role_label": "Fintech Analyst",
            "notes": "Á quân Fintech, điểm Financial Modeling 92.",
            "next_url": "/buyer/shortlist",
        },
        follow_redirects=False,
    )
    assert r_save.status_code == 303
    db_session.refresh(entry)
    assert entry.status == "contacted"
    assert "Financial Modeling 92" in entry.notes

    # 3. Candidate Comparison page (sv2 & sv4, neither unlocked -> school stays hidden)
    r_cmp = client.get("/buyer/compare", params=[("ids", str(sv2.id)), ("ids", str(sv4.id))])
    assert r_cmp.status_code == 200
    assert "Trần Lan Anh" in r_cmp.text
    assert "Phạm Thảo Vy" in r_cmp.text
    assert "ĐH Ngoại thương" not in r_cmp.text
    assert "ĐH Kinh tế Quốc dân" not in r_cmp.text

    # 4. Send interview invitation to sv4 and cancel it
    r_inv = client.post(
        "/buyer/interviews",
        data={
            "csrf_token": csrf,
            "candidate_id": str(sv4.id),
            "job_position": "Fintech Analyst Intern",
            "proposed_date": "2026-12-28 09:30",
            "message": "Mời bạn trao đổi 30 phút về mô hình chấm điểm tín dụng.",
            "next_url": "/buyer/interviews",
        },
        follow_redirects=False,
    )
    assert r_inv.status_code == 303
    inv = db_session.scalar(
        select(InterviewInvitation).where(
            InterviewInvitation.recruiter_id == rec.id,
            InterviewInvitation.candidate_id == sv4.id,
        )
    )
    assert inv is not None
    assert inv.status == "pending"

    r_cancel = client.post(
        f"/buyer/interviews/{inv.id}/status",
        data={"csrf_token": csrf, "status": "cancelled"},
        follow_redirects=False,
    )
    assert r_cancel.status_code == 303
    db_session.refresh(inv)
    assert inv.status == "cancelled"

    # 5. Another recruiter cannot modify TechCorp's shortlist or interview invitation -> 404
    client.post("/logout", data={"csrf_token": csrf})
    csrf_other = _login(client, "hr@finnova.local")
    assert (
        client.post(
            f"/buyer/shortlist/{entry.id}/remove", data={"csrf_token": csrf_other}
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/buyer/interviews/{inv.id}/status",
            data={"csrf_token": csrf_other, "status": "accepted"},
        ).status_code
        == 404
    )

    # 6. Candidate role is blocked (403) from all new recruiter routes
    client.post("/logout", data={"csrf_token": csrf_other})
    _login(client, "sv1@hustlyspace.local")
    for path in ["/buyer/overview", "/buyer/shortlist", "/buyer/compare", "/buyer/interviews"]:
        assert client.get(path).status_code == 403
