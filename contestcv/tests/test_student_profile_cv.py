"""Tests for extended student profile editor, self-declared projects/contests, CV upload, and CV integration."""

from __future__ import annotations

import json
import re

from sqlalchemy import select

from app.models import GeneratedCV, Profile, ProfileContest, ProfileProject, User
from scripts.seed import DEMO_PASSWORD, seed_database


def _csrf(html: str) -> str:
    m = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert m, "CSRF token not found"
    return m.group(1)


def _login(client, email: str) -> str:
    token = _csrf(client.get("/login").text)
    resp = client.post(
        "/login",
        data={"csrf_token": token, "email": email, "password": DEMO_PASSWORD},
        follow_redirects=False,
    )
    assert resp.status_code == 303
    return _csrf(client.get("/me/vault").text)


def test_extended_profile_save_validation_and_cv_generation(client, db_engine, db_session):
    seed_database(db_engine, verbose=False)
    sv1 = db_session.scalar(select(User).where(User.email == "sv1@hustlyspace.local"))
    assert sv1 is not None

    csrf = _login(client, "sv1@hustlyspace.local")

    # 1. Vault editor renders new UI elements (Tribe, sub-fields, skill search, modals)
    vault_html = client.get("/me/vault").text
    assert "Tribe của bạn" in vault_html
    assert "Ferno" in vault_html and "Ocea" in vault_html and "Jade" in vault_html and "Aura" in vault_html
    assert "CHUYÊN MÔN" in vault_html
    assert "Phát triển phần mềm" in vault_html
    assert "Leadership" in vault_html
    assert "+ Thêm dự án" in vault_html
    assert "+ Thêm cuộc thi" in vault_html

    # 2. Reject more than 5 skills
    r_too_many = client.post(
        "/me/profile",
        data={
            "csrf_token": csrf,
            "first_name": "Bảo Nam",
            "last_name": "K",
            "bio": "I think i need more power",
            "tribe": "jade",
            "selected_skills_json": json.dumps(
                ["Leadership", "Teamwork", "Research", "Problem Solving", "Creativity", "Pitching"]
            ),
            "visibility": "public",
            "open_to_work": "1",
        },
        follow_redirects=True,
    )
    assert "tối đa 5 kỹ năng" in r_too_many.text

    # 3. Valid extended profile update
    sub_fields = ["Phát triển phần mềm", "Frontend Development", "Full Stack Development"]
    selected_skills = ["Leadership", "Teamwork", "Research", "Problem Solving"]
    r_save = client.post(
        "/me/profile",
        data={
            "csrf_token": csrf,
            "first_name": "Bảo Nam",
            "last_name": "K",
            "headline": "Full-Stack & AI Student",
            "bio": "I think i need more power",
            "tribe": "jade",
            "instagram_url": "https://www.instagram.com/the.lonely08/",
            "facebook_url": "https://www.facebook.com/Ng.Bao.Nam191208/",
            "linkedin_url": "https://www.linkedin.com/in/baonam-dev/",
            "date_of_birth": "2008-12-19",
            "gender": "Nam",
            "province": "Hưng Yên",
            "school": "Trường Đại học Công nghệ, ĐHQGHN",
            "cv_url": "https://example.com/cv-baonam.pdf",
            "primary_field": "Công nghệ",
            "sub_fields_json": json.dumps(sub_fields, ensure_ascii=False),
            "selected_skills_json": json.dumps(selected_skills, ensure_ascii=False),
            "contact_email": "sv1@hustlyspace.local",
            "contact_phone": "0901234567",
            "visibility": "public",
            "open_to_work": "1",
        },
        follow_redirects=False,
    )
    assert r_save.status_code == 303

    db_session.expire_all()
    prof = db_session.get(Profile, sv1.id)
    assert prof is not None
    assert prof.first_name == "Bảo Nam"
    assert prof.last_name == "K"
    assert prof.tribe == "jade"
    assert prof.date_of_birth == "2008-12-19"
    assert prof.gender == "Nam"
    assert prof.province == "Hưng Yên"
    assert prof.cv_url == "https://example.com/cv-baonam.pdf"
    assert json.loads(prof.sub_fields) == sub_fields
    assert json.loads(prof.selected_skills) == selected_skills

    # Existing CV should be marked stale
    cv_before = db_session.scalar(
        select(GeneratedCV).where(GeneratedCV.candidate_id == sv1.id).order_by(GeneratedCV.version.desc())
    )
    assert cv_before is not None and cv_before.is_stale is True

    # 4. Add self-declared project & contest
    r_proj = client.post(
        "/me/projects",
        data={
            "csrf_token": csrf,
            "title": "BlueKode Portfolio Platform",
            "role_text": "Full Stack Dev",
            "tech_stack": "FastAPI, SQLite",
            "description": "Xây dựng cổng kết nối sinh viên và nhà tuyển dụng",
            "url": "https://github.com/shadow191208/BlueKode",
        },
        follow_redirects=False,
    )
    assert r_proj.status_code == 303

    r_ct = client.post(
        "/me/contests",
        data={
            "csrf_token": csrf,
            "title": "Hack@Hustly 2026",
            "role_type": "organizer",
            "field": "Công nghệ",
            "award": "Ban tổ chức",
            "year": "2026",
            "description": "Điều phối kỹ thuật cuộc thi hackathon sinh viên",
        },
        follow_redirects=False,
    )
    assert r_ct.status_code == 303

    # 5. Generate CV and confirm all new info appears
    r_gen = client.post("/me/cv/generate", data={"csrf_token": csrf}, follow_redirects=False)
    assert r_gen.status_code == 303
    db_session.expire_all()
    latest_cv = db_session.scalar(
        select(GeneratedCV).where(GeneratedCV.candidate_id == sv1.id).order_by(GeneratedCV.version.desc())
    )
    assert latest_cv is not None and latest_cv.is_stale is False
    md = latest_cv.content_md
    assert "Tribe Jade" in md
    assert "2008-12-19" in md
    assert "Hưng Yên" in md
    assert "Frontend Development" in md
    assert "Leadership, Teamwork, Research, Problem Solving" in md
    assert "BlueKode Portfolio Platform" in md
    assert "Hack@Hustly 2026" in md
    assert "https://www.instagram.com/the.lonely08/" in md

    # 6. Delete self-declared items
    proj = db_session.scalar(select(ProfileProject).where(ProfileProject.user_id == sv1.id))
    ct = db_session.scalar(select(ProfileContest).where(ProfileContest.user_id == sv1.id))
    assert proj is not None and ct is not None
    assert client.post(f"/me/projects/{proj.id}/delete", data={"csrf_token": csrf}, follow_redirects=False).status_code == 303
    assert client.post(f"/me/contests/{ct.id}/delete", data={"csrf_token": csrf}, follow_redirects=False).status_code == 303


def test_cv_file_upload_and_public_privacy_boundary(client, db_engine, db_session):
    seed_database(db_engine, verbose=False)
    sv2 = db_session.scalar(select(User).where(User.email == "sv2@hustlyspace.local"))
    assert sv2 is not None

    csrf = _login(client, "sv2@hustlyspace.local")

    # Reject disallowed extension
    r_bad = client.post(
        "/me/cv/upload",
        data={"csrf_token": csrf},
        files={"cv_file": ("virus.exe", b"MZbad", "application/octet-stream")},
        follow_redirects=True,
    )
    assert ".pdf" in r_bad.text

    # Accept valid PDF upload
    r_ok = client.post(
        "/me/cv/upload",
        data={"csrf_token": csrf},
        files={"cv_file": ("my_resume.pdf", b"%PDF-1.4 fake resume content", "application/pdf")},
        follow_redirects=False,
    )
    assert r_ok.status_code == 303

    r_dl = client.get("/me/cv/file")
    assert r_dl.status_code == 200
    assert r_dl.content.startswith(b"%PDF-1.4")

    # Save sensitive + public fields
    client.post(
        "/me/profile",
        data={
            "csrf_token": csrf,
            "tribe": "aura",
            "date_of_birth": "2005-07-04",
            "gender": "Nữ",
            "province": "Hà Nội",
            "school": "Secret University Name",
            "cv_url": "https://example.com/private-cv.pdf",
            "primary_field": "Công nghệ",
            "sub_fields_json": json.dumps(["Machine Learning"]),
            "selected_skills_json": json.dumps(["Creativity"]),
            "contact_email": "secret-email@example.com",
            "contact_phone": "0999888777",
            "visibility": "public",
            "open_to_work": "1",
        },
        follow_redirects=False,
    )

    # Logout and check public profile privacy
    client.post("/logout", data={"csrf_token": csrf}, follow_redirects=False)
    pub_html = client.get(f"/u/{sv2.id}").text
    assert "Aura" in pub_html
    assert "Machine Learning" in pub_html
    assert "Creativity" in pub_html
    assert "Secret University Name" not in pub_html
    assert "2005-07-04" not in pub_html
    assert "secret-email@example.com" not in pub_html
    assert "0999888777" not in pub_html
    assert "https://example.com/private-cv.pdf" not in pub_html
