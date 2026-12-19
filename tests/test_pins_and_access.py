"""Tests for M3: pinning rules, stale CV flag, public profile privacy, and access.py."""

from __future__ import annotations

import re

from sqlalchemy import select

from app.models import Contest, ContestEntry, GeneratedCV, PinnedItem, Profile, User
from app.services.access import can_view_contact, can_view_cv, can_view_public_profile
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


def test_pin_ownership_disallow_public_pin_and_stale_cv(client, db_engine, db_session):
    seed_database(db_engine, verbose=False)
    sv1 = db_session.scalar(select(User).where(User.email == "sv1@hustlyspace.local"))
    sv2 = db_session.scalar(select(User).where(User.email == "sv2@hustlyspace.local"))
    disallowed_contest = db_session.scalar(select(Contest).where(Contest.allow_public_pin == False))  # noqa: E712
    assert sv1 and sv2 and disallowed_contest

    sv2_entry = db_session.scalar(
        select(ContestEntry).where(ContestEntry.candidate_id == sv2.id)
    )
    sv1_disallowed_entry = db_session.scalar(
        select(ContestEntry).where(
            ContestEntry.candidate_id == sv1.id,
            ContestEntry.contest_id == disallowed_contest.id,
        )
    )
    sv1_allowed_unpinned_entry = db_session.scalar(
        select(ContestEntry)
        .join(Contest, Contest.id == ContestEntry.contest_id)
        .where(
            ContestEntry.candidate_id == sv1.id,
            Contest.allow_public_pin == True,  # noqa: E712
            ~ContestEntry.id.in_(
                select(PinnedItem.item_id).where(
                    PinnedItem.user_id == sv1.id, PinnedItem.item_type == "entry"
                )
            ),
        )
    )
    assert sv2_entry and sv1_disallowed_entry and sv1_allowed_unpinned_entry

    # Confirm sv1 initial CV is not stale
    cv = db_session.scalar(select(GeneratedCV).where(GeneratedCV.candidate_id == sv1.id))
    assert cv is not None and cv.is_stale is False

    csrf = _login(client, "sv1@hustlyspace.local")

    # 1. Cannot pin another student's entry
    r_other = client.post(
        "/me/pins",
        data={"csrf_token": csrf, "item_type": "entry", "item_id": str(sv2_entry.id)},
    )
    assert r_other.status_code == 403

    # 2. Cannot pin from a contest with allow_public_pin=False
    r_forbid = client.post(
        "/me/pins",
        data={"csrf_token": csrf, "item_type": "entry", "item_id": str(sv1_disallowed_entry.id)},
    )
    assert r_forbid.status_code == 400
    assert "tắt quyền ghim công khai" in r_forbid.text

    # 3. Pinning own allowed entry succeeds and marks existing CV stale
    r_ok = client.post(
        "/me/pins",
        data={"csrf_token": csrf, "item_type": "entry", "item_id": str(sv1_allowed_unpinned_entry.id)},
        follow_redirects=False,
    )
    assert r_ok.status_code == 303
    db_session.refresh(cv)
    assert cv.is_stale is True

    # Reset stale flag and verify updating bio marks CV stale again
    cv.is_stale = False
    db_session.commit()

    r_bio = client.post(
        "/me/profile",
        data={
            "csrf_token": csrf,
            "bio": "Bio mới đã cập nhật sau cuộc thi.",
            "school": "ĐH Bách khoa Hà Nội",
            "headline": "Backend & AI",
            "contact_email": "sv1@hustlyspace.local",
            "contact_phone": "0901000101",
            "visibility": "public",
            "open_to_work": "1",
        },
        follow_redirects=False,
    )
    assert r_bio.status_code == 303
    db_session.refresh(cv)
    assert cv.is_stale is True


def test_public_profile_hides_contact_and_private_returns_404(client, db_engine, db_session):
    seed_database(db_engine, verbose=False)
    sv1 = db_session.scalar(select(User).where(User.email == "sv1@hustlyspace.local"))
    sv2 = db_session.scalar(select(User).where(User.email == "sv2@hustlyspace.local"))
    recruiter = db_session.scalar(select(User).where(User.email == "recruiter@hustlyspace.local"))
    nexgen = db_session.scalar(select(User).where(User.email == "talent@nexgen.local"))
    assert sv1 and sv2 and recruiter and nexgen

    # Anonymous viewer on /u/sv1: sees display name, bio, verified badge, pinned items — NO email/phone/school
    anon = client.get(f"/u/{sv1.id}")
    assert anon.status_code == 200
    assert sv1.display_name in anon.text
    assert "Đã xác thực bởi Hustlyspace" in anon.text
    assert "sv1@hustlyspace.local" not in anon.text
    assert "0901000101" not in anon.text
    assert "ĐH Bách khoa Hà Nội" not in anon.text
    # Disallowed/unpinned contest should not leak
    assert "Internal AI Security Cup" not in anon.text

    # Access helper checks: recruiter unlocked sv1 in seed, NOT sv2; nexgen unlocked nobody
    assert can_view_contact(db_session, None, sv1) is False
    assert can_view_contact(db_session, nexgen, sv1) is False
    assert can_view_contact(db_session, recruiter, sv1) is True
    assert can_view_cv(db_session, recruiter, sv1) is True
    assert can_view_contact(db_session, recruiter, sv2) is False

    # Private profile returns 404 to others, 200 to owner
    p2 = db_session.get(Profile, sv2.id)
    p2.visibility = "private"
    db_session.commit()

    assert can_view_public_profile(db_session, None, sv2) is False
    assert client.get(f"/u/{sv2.id}").status_code == 404

    _login(client, "sv2@hustlyspace.local")
    assert client.get(f"/u/{sv2.id}").status_code == 200


def test_bio_html_is_escaped_not_rendered(client, db_engine, db_session):
    seed_database(db_engine, verbose=False)
    sv1 = db_session.scalar(select(User).where(User.email == "sv1@hustlyspace.local"))
    p1 = db_session.get(Profile, sv1.id)
    p1.bio = "<script>alert('xss')</script>Xin chào"
    db_session.commit()

    resp = client.get(f"/u/{sv1.id}")
    assert resp.status_code == 200
    assert "<script>alert('xss')</script>" not in resp.text
    assert "&lt;script&gt;alert(&#39;xss&#39;)&lt;/script&gt;" in resp.text


def test_draft_contest_and_private_fields_never_leak_in_profile_or_search_q(
    client, db_engine, db_session
):
    from app.models import EntrySkill, Skill

    seed_database(db_engine, verbose=False)
    admin = db_session.scalar(select(User).where(User.email == "admin@hustlyspace.local"))
    sv1 = db_session.scalar(select(User).where(User.email == "sv1@hustlyspace.local"))
    assert admin and sv1

    draft_skill = Skill(name="SecretDraftSkill")
    draft_contest = Contest(
        organizer_id=admin.id,
        title="SecretDraftContest2099",
        field="TopSecretField",
        description="Draft only",
        status="draft",
        allow_public_pin=True,
    )
    db_session.add_all([draft_skill, draft_contest])
    db_session.flush()

    draft_entry = ContestEntry(
        contest_id=draft_contest.id,
        candidate_id=sv1.id,
        score=99.0,
        rank=1,
        award="SecretDraftAward",
        verified=True,
    )
    db_session.add(draft_entry)
    db_session.flush()
    db_session.add(EntrySkill(entry_id=draft_entry.id, skill_id=draft_skill.id, level=99))
    db_session.add(PinnedItem(user_id=sv1.id, item_type="entry", item_id=draft_entry.id, position=99))
    db_session.commit()

    # 1. Public profile /u/{id} MUST NOT leak draft contest or draft skill
    pub = client.get(f"/u/{sv1.id}")
    assert pub.status_code == 200
    assert "SecretDraftSkill" not in pub.text
    assert "SecretDraftContest2099" not in pub.text
    assert "SecretDraftAward" not in pub.text

    # 2. Enterprise /buyer/search?q=... MUST NOT match/leak draft contest, draft skill, school, email, phone, or non-open_to_work
    _login(client, "recruiter@hustlyspace.local")
    for forbidden_q in (
        "SecretDraftContest2099",
        "SecretDraftSkill",
        "ĐH Bách khoa Hà Nội",
        "sv1@hustlyspace.local",
        "0901000101",
        "Vũ Khánh Linh",  # sv6 open_to_work=False
    ):
        res = client.get("/buyer/search", params={"q": forbidden_q})
        assert res.status_code == 200
        assert "Không có ứng viên nào khớp bộ lọc hiện tại." in res.text
        assert "talent-card" not in res.text
        assert "TopSecretField" not in res.text
        assert "#SecretDraftSkill" not in res.text

    # Unfiltered /buyer/search also MUST NOT show draft skill/field on sv1's card
    unfiltered = client.get("/buyer/search")
    assert unfiltered.status_code == 200
    assert "Nguyễn Minh Nhật" in unfiltered.text
    assert "#SecretDraftSkill" not in unfiltered.text
    assert "TopSecretField" not in unfiltered.text

