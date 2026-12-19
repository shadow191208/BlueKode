"""Tests for M4: skill_stats, cv_payload (pinned-only), cv_generator, numeric validator, safe Markdown."""

from __future__ import annotations

import re

from sqlalchemy import select

from app.models import (
    Contest,
    ContestEntry,
    EntrySkill,
    GeneratedCV,
    PinnedItem,
    Profile,
    Skill,
    Submission,
    SubmissionMember,
    User,
)
from app.security import hash_password
from app.services import cv_generator, cv_payload, skill_stats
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


def test_skill_stats_exact_calculations_on_pinned_only(db_session):
    pw = hash_password("password123")
    admin_user = User(email="a@t.local", password_hash=pw, role="admin", display_name="Hustly Admin", org_name="Hustlyspace")
    u1 = User(email="u1@t.local", password_hash=pw, role="candidate", display_name="SV A")
    u2 = User(email="u2@t.local", password_hash=pw, role="candidate", display_name="SV B")
    u3 = User(email="u3@t.local", password_hash=pw, role="candidate", display_name="SV C")
    db_session.add_all([admin_user, u1, u2, u3])
    db_session.flush()
    db_session.add(Profile(user_id=u1.id, bio="Bio A", school="HUST", headline="Dev"))

    py = Skill(name="Python")
    sql = Skill(name="SQL")
    rust = Skill(name="Rust")
    db_session.add_all([py, sql, rust])
    db_session.flush()

    c1 = Contest(organizer_id=admin_user.id, title="Contest 1", field="AI", status="closed", allow_public_pin=True)
    c2 = Contest(organizer_id=admin_user.id, title="Contest 2", field="Data", status="closed", allow_public_pin=True)
    c3 = Contest(organizer_id=admin_user.id, title="Unpinned Contest", field="Web", status="closed", allow_public_pin=True)
    db_session.add_all([c1, c2, c3])
    db_session.flush()

    # Contest 1 has 3 participants; u1 is rank 1 -> ceil(1/3*100) = 34
    e1 = ContestEntry(contest_id=c1.id, candidate_id=u1.id, score=95.0, rank=1, award="Gold", verified=True)
    e1_b = ContestEntry(contest_id=c1.id, candidate_id=u2.id, score=85.0, rank=2, verified=True)
    e1_c = ContestEntry(contest_id=c1.id, candidate_id=u3.id, score=75.0, rank=3, verified=False)
    # Contest 2 has 2 participants; u1 is rank 2 -> ceil(2/2*100) = 100
    e2 = ContestEntry(contest_id=c2.id, candidate_id=u1.id, score=80.0, rank=2, award=None, verified=False)
    e2_b = ContestEntry(contest_id=c2.id, candidate_id=u2.id, score=90.0, rank=1, verified=True)
    # Contest 3 is NOT pinned by u1 -> must be completely excluded
    e3 = ContestEntry(contest_id=c3.id, candidate_id=u1.id, score=99.0, rank=1, award="Hidden Award", verified=True)
    db_session.add_all([e1, e1_b, e1_c, e2, e2_b, e3])
    db_session.flush()

    db_session.add_all(
        [
            EntrySkill(entry_id=e1.id, skill_id=py.id, level=82),
            EntrySkill(entry_id=e1.id, skill_id=sql.id, level=70),
            EntrySkill(entry_id=e2.id, skill_id=py.id, level=91),
            EntrySkill(entry_id=e3.id, skill_id=rust.id, level=99),
        ]
    )
    db_session.add_all(
        [
            PinnedItem(user_id=u1.id, item_type="entry", item_id=e1.id, position=1),
            PinnedItem(user_id=u1.id, item_type="entry", item_id=e2.id, position=2),
        ]
    )
    db_session.commit()

    entries = skill_stats.get_pinned_entry_stats(db_session, u1.id)
    assert len(entries) == 2
    assert entries[0]["total_participants"] == 3
    assert entries[0]["top_percent"] == 34
    assert entries[1]["total_participants"] == 2
    assert entries[1]["top_percent"] == 100

    skills = skill_stats.get_pinned_skill_stats(db_session, u1.id)
    by_name = {s["name"]: s for s in skills}
    assert set(by_name.keys()) == {"Python", "SQL"}
    assert "Rust" not in by_name
    assert by_name["Python"]["level"] == 91
    assert by_name["Python"]["evidence_count"] == 2
    assert by_name["SQL"]["level"] == 70
    assert by_name["SQL"]["evidence_count"] == 1

    totals = skill_stats.get_pinned_totals(db_session, u1.id)
    assert totals == {"contests": 2, "awards": 1, "verified_entries": 1}


def test_cv_payload_contains_only_pinned_items(db_engine, db_session):
    seed_database(db_engine, verbose=False)
    sv1 = db_session.scalar(select(User).where(User.email == "sv1@hustlyspace.local"))
    assert sv1 is not None

    # sv1 participated in Designathon (not pinned) and Internal AI Security Cup (disallowed & not pinned)
    payload = cv_payload.build(db_session, sv1.id)
    contest_names = [e["contest"] for e in payload["entries"]]
    assert "HACK@HUSTLY 2026 — Product & AI Challenge" in contest_names
    assert "Vietnam Fintech Challenge 2026" in contest_names
    assert "Designathon 2026 — Healthcare UX" not in contest_names
    assert "Internal AI Security Cup 2026 (Nội bộ)" not in contest_names
    assert payload["bio"]
    assert payload["totals"]["contests"] == 2


def test_cv_generator_template_and_hallucinated_number_rejected(db_engine, db_session):
    seed_database(db_engine, verbose=False)
    sv1 = db_session.scalar(select(User).where(User.email == "sv1@hustlyspace.local"))
    payload = cv_payload.build(db_session, sv1.id)

    # 1. Default template provider works offline and passes numeric grounding
    md, actual_provider = cv_generator.generate(payload, provider="template")
    assert actual_provider == "template"
    assert "## Giới thiệu" in md
    assert payload["bio"] in md
    assert "## Kỹ năng" in md
    assert "## Thành tích cuộc thi" in md
    assert "## Sản phẩm" in md
    assert "## Tổng quan" in md
    ok, unexpected = cv_generator.validate_cv_numbers(md, payload)
    assert ok, f"Template CV failed numeric grounding: {unexpected}"

    # 2. Simulated LLM returning an ungrounded number (e.g., 999 or GPA 3.95) MUST be rejected & fallback to template
    def _hallucinating_llm(_p: dict) -> str:
        return "# CV — Nguyễn Minh Nhật\n\n## Giới thiệu\nGPA 3.95 và đạt 999 giải thưởng quốc tế.\n"

    fallback_md, fallback_provider = cv_generator.generate(
        payload, provider="llm", llm_callable=_hallucinating_llm
    )
    assert fallback_provider == "template"
    assert "999" not in fallback_md
    assert "3.95" not in fallback_md

    # 3. Simulated grounded LLM output using only payload numbers is accepted as 'llm'
    def _grounded_llm(p: dict) -> str:
        return (
            f"# CV — {p['candidate']['display_name']}\n\n"
            f"## Giới thiệu\n{p['bio']}\n\n"
            f"## Tổng quan\n- Cuộc thi: {p['totals']['contests']}\n"
        )

    llm_md, llm_provider = cv_generator.generate(
        payload, provider="llm", llm_callable=_grounded_llm
    )
    assert llm_provider == "llm"
    p_name = payload["candidate"]["display_name"]
    assert p_name in llm_md


def test_cv_route_generates_incrementing_versions_and_safe_markdown(client, db_engine, db_session):
    seed_database(db_engine, verbose=False)
    sv1 = db_session.scalar(select(User).where(User.email == "sv1@hustlyspace.local"))
    p1 = db_session.get(Profile, sv1.id)
    p1.bio = "Tôi là sinh viên <script>alert(1)</script> yêu thích Python."
    db_session.commit()

    csrf = _login(client, "sv1@hustlyspace.local")
    r_gen = client.post("/me/cv/generate", data={"csrf_token": csrf}, follow_redirects=False)
    assert r_gen.status_code == 303
    assert "version=2" in r_gen.headers["location"]

    page = client.get("/me/cv?version=2")
    assert page.status_code == 200
    assert "Phiên bản v2" in page.text
    assert "<script>alert(1)</script>" not in page.text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page.text

    cv2 = db_session.scalar(
        select(GeneratedCV).where(GeneratedCV.candidate_id == sv1.id, GeneratedCV.version == 2)
    )
    assert cv2 is not None
    assert cv2.is_stale is False
    assert cv2.provider == "template"
    assert cv2.source_snapshot["candidate"]["display_name"] == sv1.display_name
