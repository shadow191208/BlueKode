"""Tests for M5: subscriptions, FakeProvider, paywall, search/filters, and transactional unlocks."""

from __future__ import annotations

import re
from datetime import timedelta

from sqlalchemy import func, select

from app.models import GeneratedCV, Payment, Plan, Profile, Subscription, Unlock, User, utcnow
from app.services import billing as billing_service
from app.services.payments import FakeProvider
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


def test_subscription_lifecycle_idempotency_renew_cancel_upgrade_and_failure(
    db_engine, db_session, monkeypatch
):
    seed_database(db_engine, verbose=False)
    buyer_free = db_session.scalar(select(User).where(User.email == "talent@nexgen.local"))
    assert buyer_free is not None

    t0 = utcnow()

    # 1. Failed payment does NOT activate subscription
    p_fail, sub_fail, _ = billing_service.subscribe_or_upgrade(
        db_session, buyer_free, "basic", provider=FakeProvider(force_fail=True), now=t0
    )
    assert p_fail.status == "failed"
    assert sub_fail is None
    assert (
        db_session.scalar(
            select(Subscription).where(Subscription.buyer_id == buyer_free.id, Subscription.status == "active")
        )
        is None
    )

    # 2. Successful subscribe creates exact 30-day period
    p1 = billing_service.create_pending_payment(
        db_session, buyer_free, "basic", provider=FakeProvider(force_fail=False), provider_ref="idem-ref-1"
    )
    p1_conf, sub1, _ = billing_service.confirm_payment(
        db_session, "idem-ref-1", provider=FakeProvider(force_fail=False), now=t0
    )
    assert p1_conf.status == "paid"
    assert sub1 is not None
    assert sub1.current_period_start == t0
    assert sub1.current_period_end == t0 + timedelta(days=30)

    # 3. Confirming the same payment twice is idempotent (no second period!)
    p1_again, sub1_again, _ = billing_service.confirm_payment(
        db_session, "idem-ref-1", provider=FakeProvider(force_fail=False), now=t0 + timedelta(days=1)
    )
    assert p1_again.id == p1.id
    assert sub1_again.id == sub1.id
    assert sub1_again.current_period_end == t0 + timedelta(days=30)

    # 4. Manual renewal while active extends seamlessly from current_period_end (+30 days -> +60 days)
    p_ren, sub_ren, _ = billing_service.renew_subscription(
        db_session, buyer_free, provider=FakeProvider(force_fail=False), now=t0 + timedelta(days=10)
    )
    assert p_ren.status == "paid"
    assert sub_ren is not None
    assert sub_ren.current_period_end == t0 + timedelta(days=60)

    # 5. Immediate upgrade to Pro starts new 30-day period at now
    t_up = t0 + timedelta(days=15)
    p_up, sub_pro, _ = billing_service.subscribe_or_upgrade(
        db_session, buyer_free, "pro", provider=FakeProvider(force_fail=False), now=t_up
    )
    assert p_up.status == "paid"
    assert sub_pro is not None
    assert sub_pro.plan.code == "pro"
    assert sub_pro.current_period_start == t_up
    assert sub_pro.current_period_end == t_up + timedelta(days=30)

    # 6. Cancel at period end keeps subscription active until end of period
    sub_canceled = billing_service.cancel_subscription(db_session, buyer_free, now=t_up + timedelta(days=1))
    assert sub_canceled.cancel_at_period_end is True
    assert sub_canceled.status == "active"

    # 7. FAKE_PAYMENT_FAIL=1 env var makes default FakeProvider fail
    monkeypatch.setenv("FAKE_PAYMENT_FAIL", "1")
    p_env_fail, sub_env_fail, _ = billing_service.subscribe_or_upgrade(
        db_session, buyer_free, "pro", now=t_up + timedelta(days=2)
    )
    assert p_env_fail.status == "failed"
    assert sub_env_fail is None


def test_downgrade_applies_next_period_only_and_search_pagination_preserves_ampersand_field(
    client, db_engine, db_session
):
    import html as html_lib
    import pytest
    from app.models import Contest, ContestEntry, EntrySkill, PinnedItem, Skill
    from app.security import hash_password

    seed_database(db_engine, verbose=False)
    recruiter = db_session.scalar(select(User).where(User.email == "recruiter@hustlyspace.local"))
    assert recruiter is not None

    # 1. Schedule downgrade Pro -> Basic: Pro remains active until period_end
    sub = billing_service.schedule_downgrade(db_session, recruiter, "basic")
    assert sub.plan.code == "pro"
    assert sub.pending_plan is not None and sub.pending_plan.code == "basic"

    # Premature subscribe to Basic or premature renew while Pro active MUST be blocked
    with pytest.raises(ValueError):
        billing_service.subscribe_or_upgrade(db_session, recruiter, "basic")
    with pytest.raises(ValueError):
        billing_service.renew_subscription(db_session, recruiter)

    # Expire the Pro subscription -> /billing shows "Gia hạn lại gói Basic" -> renew activates Basic 30 days from now
    sub.current_period_end = utcnow() - timedelta(minutes=10)
    db_session.commit()

    csrf = _login(client, "recruiter@hustlyspace.local")
    billing_page = client.get("/billing")
    assert billing_page.status_code == 200
    assert "Gia hạn lại gói Basic" in billing_page.text

    t_ren = utcnow()
    p_ren, new_basic_sub, _ = billing_service.renew_subscription(
        db_session, recruiter, provider=FakeProvider(force_fail=False), now=t_ren
    )
    assert p_ren.status == "paid"
    assert new_basic_sub is not None
    assert new_basic_sub.plan.code == "basic"
    assert new_basic_sub.current_period_start == t_ren
    assert new_basic_sub.current_period_end == t_ren + timedelta(days=30)

    # 2. Pagination with field="Công nghệ & AI" (contains '&') + AND/OR skill filters
    contest_ai = db_session.scalar(select(Contest).where(Contest.field == "Công nghệ & AI"))
    py_skill = db_session.scalar(select(Skill).where(Skill.name == "Python"))
    sql_skill = db_session.scalar(select(Skill).where(Skill.name == "SQL"))
    assert contest_ai and py_skill and sql_skill

    # Add 4 extra open_to_work candidates pinned in "Công nghệ & AI" so total > PAGE_SIZE (6)
    pw = hash_password("password123")
    for idx in range(4):
        u = User(
            email=f"extra{idx}@t.local",
            password_hash=pw,
            role="candidate",
            display_name=f"Extra AI SV {idx}",
        )
        db_session.add(u)
        db_session.flush()
        db_session.add(Profile(user_id=u.id, bio="Extra", open_to_work=True))
        e = ContestEntry(contest_id=contest_ai.id, candidate_id=u.id, score=80.0 + idx, rank=10 + idx, verified=True)
        db_session.add(e)
        db_session.flush()
        db_session.add(EntrySkill(entry_id=e.id, skill_id=py_skill.id, level=85))
        db_session.add(PinnedItem(user_id=u.id, item_type="entry", item_id=e.id, position=1))
    db_session.commit()

    page1 = client.get("/buyer/search", params={"field": "Công nghệ & AI", "page": 1})
    assert page1.status_code == 200
    assert "Trang 2" in page1.text

    # Extract actual Page 2 href rendered in HTML and follow it
    m = re.search(r'href="([^"]*page=2[^"]*)"', page1.text)
    assert m, "Page 2 link not found"
    page2_url = html_lib.unescape(m.group(1))
    assert "%26" in page2_url
    page2 = client.get(page2_url)
    assert page2.status_code == 200
    assert "Không có ứng viên nào khớp" not in page2.text

    # AND vs OR skill filtering with min_level
    r_and = client.get(
        "/buyer/search",
        params=[
            ("skill_mode", "and"),
            ("skill_ids", str(py_skill.id)),
            (f"min_level_{py_skill.id}", "90"),
            ("skill_ids", str(sql_skill.id)),
            (f"min_level_{sql_skill.id}", "85"),
        ],
    )
    assert r_and.status_code == 200
    assert "Nguyễn Minh Nhật" in r_and.text
    assert "Extra AI SV 0" not in r_and.text

    r_or = client.get(
        "/buyer/search",
        params=[
            ("skill_mode", "or"),
            ("skill_ids", str(py_skill.id)),
            (f"min_level_{py_skill.id}", "90"),
            ("skill_ids", str(sql_skill.id)),
            (f"min_level_{sql_skill.id}", "88"),
        ],
    )
    assert r_or.status_code == 200
    assert "Nguyễn Minh Nhật" in r_or.text
    assert "Lê Quang Huy" in r_or.text


def test_paywall_blocks_search_without_active_subscription_or_when_expired(
    client, db_engine, db_session
):
    seed_database(db_engine, verbose=False)

    # talent@nexgen.local has NO subscription -> /buyer/search shows upgrade page and ZERO candidate data
    _login(client, "talent@nexgen.local")
    r_no_sub = client.get("/buyer/search?skill_mode=or&page=1")
    assert r_no_sub.status_code == 200
    assert "Nâng cấp để tìm" in r_no_sub.text
    assert "Nguyễn Minh Nhật" not in r_no_sub.text
    assert "Trần Lan Anh" not in r_no_sub.text

    # Expire hr@finnova.local's subscription -> lazy expiry blocks /buyer/search with zero candidate leak
    finnova = db_session.scalar(select(User).where(User.email == "hr@finnova.local"))
    sub_finnova = db_session.scalar(
        select(Subscription).where(Subscription.buyer_id == finnova.id, Subscription.status == "active")
    )
    sub_finnova.current_period_end = utcnow() - timedelta(hours=1)
    db_session.commit()

    csrf = _csrf(client.get("/dashboard").text)
    client.post("/logout", data={"csrf_token": csrf})
    _login(client, "hr@finnova.local")

    r_exp = client.get("/buyer/search?sort=skill_level")
    assert r_exp.status_code == 200
    assert "Nâng cấp để tìm" in r_exp.text
    assert "Nguyễn Minh Nhật" not in r_exp.text
    db_session.refresh(sub_finnova)
    assert sub_finnova.status == "expired"


def test_unlock_rules_quota_idempotency_open_to_work_and_post_expiry_access(
    client, db_engine, db_session
):
    seed_database(db_engine, verbose=False)
    nexgen = db_session.scalar(select(User).where(User.email == "talent@nexgen.local"))
    sv1 = db_session.scalar(select(User).where(User.email == "sv1@hustlyspace.local"))
    sv2 = db_session.scalar(select(User).where(User.email == "sv2@hustlyspace.local"))
    sv3 = db_session.scalar(select(User).where(User.email == "sv3@hustlyspace.local"))
    sv6 = db_session.scalar(select(User).where(User.email == "sv6@hustlyspace.local"))  # open_to_work=False
    assert nexgen and sv1 and sv2 and sv3 and sv6

    # 1. Unlock without active subscription is rejected
    csrf = _login(client, "talent@nexgen.local")
    r_denied = client.post(f"/buyer/unlock/{sv1.id}", data={"csrf_token": csrf})
    assert r_denied.status_code == 403
    assert client.get(f"/buyer/unlocked/{sv1.id}").status_code == 403

    # 2. Reduce Basic plan quota to 1 for quota limit test, then nexgen subscribes to Basic
    basic = db_session.scalar(select(Plan).where(Plan.code == "basic"))
    basic.unlock_quota = 1
    db_session.commit()

    r_sub = client.post(
        "/billing/subscribe",
        data={"csrf_token": csrf, "plan_code": "basic"},
        follow_redirects=False,
    )
    assert r_sub.status_code == 303

    # 3. Search works now, lists only open_to_work (sv6 excluded), hides contacts
    r_search = client.get("/buyer/search")
    assert r_search.status_code == 200
    assert "Nguyễn Minh Nhật" in r_search.text
    assert "Vũ Khánh Linh" not in r_search.text  # sv6 not open_to_work
    assert "sv1@hustlyspace.local" not in r_search.text
    assert "0901000101" not in r_search.text

    # 4. Cannot unlock candidate who is NOT open_to_work (sv6)
    r_not_otw = client.post(f"/buyer/unlock/{sv6.id}", data={"csrf_token": csrf})
    assert r_not_otw.status_code == 403

    # 5. Unlock sv1 succeeds (consumes 1/1 quota)
    r_u1 = client.post(f"/buyer/unlock/{sv1.id}", data={"csrf_token": csrf}, follow_redirects=False)
    assert r_u1.status_code == 303
    assert r_u1.headers["location"] == f"/buyer/unlocked/{sv1.id}"

    # Calling unlock on sv1 a second time is idempotent -> still 1 unlock row
    r_u1_again = client.post(
        f"/buyer/unlock/{sv1.id}", data={"csrf_token": csrf}, follow_redirects=False
    )
    assert r_u1_again.status_code == 303
    cnt = db_session.scalar(select(func.count(Unlock.id)).where(Unlock.buyer_id == nexgen.id))
    assert cnt == 1

    # 6. Unlock sv2 fails because quota (1/1) is exhausted
    r_quota_exceeded = client.post(f"/buyer/unlock/{sv2.id}", data={"csrf_token": csrf})
    assert r_quota_exceeded.status_code == 403
    assert "hết hạn mức" in r_quota_exceeded.text

    # 7. Mark sv1's CV stale -> buyer sees stale warning + contact info
    cv1 = db_session.scalar(select(GeneratedCV).where(GeneratedCV.candidate_id == sv1.id))
    cv1.is_stale = True
    db_session.commit()

    r_detail = client.get(f"/buyer/unlocked/{sv1.id}")
    assert r_detail.status_code == 200
    assert "sv1@hustlyspace.local" in r_detail.text
    assert "0901000101" in r_detail.text
    assert "ĐH Bách khoa Hà Nội" in r_detail.text
    assert "Hồ sơ đã thay đổi sau lần tạo CV này" in r_detail.text

    # 8. Expire nexgen's subscription -> previously unlocked sv1 STILL viewable, new unlock (sv3) blocked!
    sub_nexgen = db_session.scalar(
        select(Subscription).where(Subscription.buyer_id == nexgen.id, Subscription.status == "active")
    )
    sub_nexgen.current_period_end = utcnow() - timedelta(minutes=5)
    db_session.commit()

    r_still_viewable = client.get(f"/buyer/unlocked/{sv1.id}")
    assert r_still_viewable.status_code == 200
    assert "sv1@hustlyspace.local" in r_still_viewable.text

    r_new_blocked = client.post(f"/buyer/unlock/{sv3.id}", data={"csrf_token": csrf})
    assert r_new_blocked.status_code == 403

    # 9. Candidate sees who unlocked them at /me/unlocks
    client.post("/logout", data={"csrf_token": csrf})
    _login(client, "sv1@hustlyspace.local")
    r_who = client.get("/me/unlocks")
    assert r_who.status_code == 200
    assert "NexGen Studio" in r_who.text
    assert "TechCorp Vietnam" in r_who.text
