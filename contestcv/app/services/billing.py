"""Subscription lifecycle, idempotent payment confirmation, and transactional profile unlocks."""

from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models import Payment, Plan, Profile, Subscription, Unlock, User, utcnow
from app.services.access import (
    BUYER_ROLES,
    get_active_subscription,
    get_period_unlock_usage,
    has_unlocked_candidate,
)
from app.services.payments import PaymentProvider, get_payment_provider


def create_pending_payment(
    db: Session,
    buyer: User,
    plan_code: str,
    *,
    provider: PaymentProvider | None = None,
    provider_ref: str | None = None,
    now: datetime | None = None,
) -> Payment:
    """Create a pending Payment row snapshotting plan code and price."""
    if buyer.role not in BUYER_ROLES:
        raise ValueError("Chỉ Ban tổ chức hoặc Nhà tuyển dụng mới được đăng ký gói.")

    plan = db.scalar(select(Plan).where(Plan.code == plan_code, Plan.is_active == True))  # noqa: E712
    if not plan:
        raise ValueError("Gói dịch vụ không tồn tại hoặc đã ngừng cung cấp.")

    active_sub = get_active_subscription(db, buyer, now=now)
    if active_sub is not None and plan.price_vnd < active_sub.plan.price_vnd:
        raise ValueError(
            "Không thể hạ cấp ngay trong kỳ hiện tại. Vui lòng chọn 'Hạ cấp từ kỳ sau' để giữ nguyên quyền lợi đến hết kỳ."
        )

    if provider_ref:
        existing = db.scalar(select(Payment).where(Payment.provider_ref == provider_ref))
        if existing:
            return existing

    gateway = provider or get_payment_provider()
    charge = gateway.create_charge(
        amount_vnd=plan.price_vnd,
        plan_code=plan.code,
        buyer_id=buyer.id,
        provider_ref=provider_ref,
    )

    payment = Payment(
        buyer_id=buyer.id,
        subscription_id=None,
        plan_code=plan.code,
        amount_vnd=plan.price_vnd,
        status="pending",
        provider=charge.provider,
        provider_ref=charge.provider_ref,
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)
    return payment


def confirm_payment(
    db: Session,
    provider_ref: str,
    *,
    provider: PaymentProvider | None = None,
    now: datetime | None = None,
) -> tuple[Payment, Subscription | None, str]:
    """Idempotently confirm a payment and activate/extend/upgrade the buyer's subscription."""
    payment = db.scalar(
        select(Payment)
        .where(Payment.provider_ref == provider_ref)
        .options(selectinload(Payment.subscription))
    )
    if not payment:
        raise ValueError("Không tìm thấy giao dịch thanh toán.")

    # Idempotent: already paid -> return existing subscription without creating a second period
    if payment.status == "paid":
        return payment, payment.subscription, "Giao dịch đã được xác nhận trước đó."

    if payment.status == "failed":
        return payment, None, "Giao dịch này đã thất bại trước đó."

    gateway = provider or get_payment_provider()
    result = gateway.confirm(payment.provider_ref)
    current_time = now or utcnow()

    if not result.ok:
        payment.status = "failed"
        db.commit()
        db.refresh(payment)
        return payment, None, result.message

    buyer = db.get(User, payment.buyer_id)
    plan = db.scalar(select(Plan).where(Plan.code == payment.plan_code))
    if not buyer or not plan:
        payment.status = "failed"
        db.commit()
        return payment, None, "Không tìm thấy người mua hoặc gói tương ứng."

    active_sub = get_active_subscription(db, buyer, now=current_time)
    period_delta = timedelta(days=plan.period_days)

    if active_sub is None:
        # New subscription starting now
        new_sub = Subscription(
            buyer_id=buyer.id,
            plan_id=plan.id,
            status="active",
            current_period_start=current_time,
            current_period_end=current_time + period_delta,
            cancel_at_period_end=False,
            pending_plan_id=None,
        )
        db.add(new_sub)
        db.flush()
        target_sub = new_sub
    elif plan.id == active_sub.plan_id:
        # Seamless renewal of the same plan: extend from current_period_end
        active_sub.current_period_end = active_sub.current_period_end + period_delta
        active_sub.cancel_at_period_end = False
        active_sub.pending_plan_id = None
        target_sub = active_sub
    elif plan.price_vnd > active_sub.plan.price_vnd:
        # Immediate upgrade: old sub canceled, new period starts now (no proration/refund)
        active_sub.status = "canceled"
        db.flush()
        upgraded = Subscription(
            buyer_id=buyer.id,
            plan_id=plan.id,
            status="active",
            current_period_start=current_time,
            current_period_end=current_time + period_delta,
            cancel_at_period_end=False,
            pending_plan_id=None,
        )
        db.add(upgraded)
        db.flush()
        target_sub = upgraded
    else:
        # Defense-in-depth: never downgrade an active higher-tier plan mid-period
        payment.status = "failed"
        db.commit()
        db.refresh(payment)
        return (
            payment,
            None,
            "Không thể hạ cấp ngay trong kỳ hiện tại. Vui lòng dùng chức năng hạ cấp từ kỳ sau.",
        )

    payment.status = "paid"
    payment.paid_at = current_time
    payment.subscription_id = target_sub.id
    db.commit()
    db.refresh(payment)
    db.refresh(target_sub)
    return payment, target_sub, f"Thanh toán thành công! Gói {plan.name} đã được kích hoạt."


def subscribe_or_upgrade(
    db: Session,
    buyer: User,
    plan_code: str,
    *,
    provider: PaymentProvider | None = None,
    provider_ref: str | None = None,
    now: datetime | None = None,
) -> tuple[Payment, Subscription | None, str]:
    """Create a pending payment and immediately confirm it with the configured PaymentProvider."""
    payment = create_pending_payment(
        db, buyer, plan_code, provider=provider, provider_ref=provider_ref, now=now
    )
    return confirm_payment(db, payment.provider_ref, provider=provider, now=now)


def renew_subscription(
    db: Session,
    buyer: User,
    *,
    provider: PaymentProvider | None = None,
    now: datetime | None = None,
) -> tuple[Payment, Subscription | None, str]:
    """Manually renew an active (extending from period_end) or expired (starting from now) subscription."""
    current_time = now or utcnow()
    active_sub = get_active_subscription(db, buyer, now=current_time)

    if active_sub is not None:
        if active_sub.cancel_at_period_end:
            raise ValueError(
                "Gói hiện tại đang được đánh dấu hủy cuối kỳ. Hãy đăng ký lại sau khi hết hạn hoặc chọn gói mới."
            )
        if active_sub.pending_plan_id is not None:
            raise ValueError(
                "Bạn đã đặt hạ cấp gói cho kỳ sau. Gói mới sẽ áp dụng sau khi kỳ hiện tại kết thúc."
            )
        target_plan = active_sub.plan
    else:
        last_sub = db.scalar(
            select(Subscription)
            .where(Subscription.buyer_id == buyer.id)
            .options(selectinload(Subscription.plan), selectinload(Subscription.pending_plan))
            .order_by(Subscription.current_period_end.desc())
            .limit(1)
        )
        if not last_sub:
            raise ValueError("Bạn chưa từng đăng ký gói nào để gia hạn.")
        target_plan = last_sub.pending_plan or last_sub.plan

    return subscribe_or_upgrade(db, buyer, target_plan.code, provider=provider, now=current_time)


def cancel_subscription(
    db: Session, buyer: User, *, now: datetime | None = None
) -> Subscription:
    """Schedule cancellation at the end of the current billing period."""
    sub = get_active_subscription(db, buyer, now=now)
    if not sub:
        raise ValueError("Bạn hiện không có gói nào đang hoạt động.")
    sub.cancel_at_period_end = True
    db.commit()
    db.refresh(sub)
    return sub


def schedule_downgrade(
    db: Session, buyer: User, target_plan_code: str, *, now: datetime | None = None
) -> Subscription:
    """Schedule a downgrade to take effect at the next billing cycle."""
    sub = get_active_subscription(db, buyer, now=now)
    if not sub:
        raise ValueError("Bạn hiện không có gói nào đang hoạt động để hạ cấp.")

    target_plan = db.scalar(
        select(Plan).where(Plan.code == target_plan_code, Plan.is_active == True)  # noqa: E712
    )
    if not target_plan:
        raise ValueError("Gói mục tiêu không tồn tại.")
    if target_plan.price_vnd >= sub.plan.price_vnd:
        raise ValueError("Hạ cấp chỉ áp dụng cho gói có mức giá thấp hơn gói hiện tại.")

    sub.pending_plan_id = target_plan.id
    sub.cancel_at_period_end = False
    db.commit()
    db.refresh(sub)
    return sub


def unlock_candidate(
    db: Session,
    buyer: User,
    candidate_id: int,
    *,
    now: datetime | None = None,
) -> tuple[bool, str, Unlock | None]:
    """Validate subscription/quota/open_to_work and record unlock in one transaction (idempotent)."""
    if buyer.role not in BUYER_ROLES:
        return False, "Chỉ Ban tổ chức hoặc Nhà tuyển dụng mới được mở khóa hồ sơ.", None

    candidate = db.get(User, candidate_id)
    if not candidate or candidate.role != "candidate":
        return False, "Không tìm thấy hồ sơ sinh viên.", None

    profile = db.get(Profile, candidate.id)
    if not profile or not profile.open_to_work:
        return False, "Sinh viên hiện không bật trạng thái Open to Work nên không thể mở khóa.", None

    # Idempotent: already unlocked -> return without consuming quota
    existing = db.scalar(
        select(Unlock).where(Unlock.buyer_id == buyer.id, Unlock.candidate_id == candidate.id)
    )
    if existing:
        return True, "Hồ sơ này đã được bạn mở khóa trước đó (không trừ thêm lượt).", existing

    current_time = now or utcnow()
    sub = get_active_subscription(db, buyer, now=current_time)
    if not sub:
        return False, "Bạn cần có gói dịch vụ còn hạn để mở khóa hồ sơ mới.", None

    used = get_period_unlock_usage(db, buyer.id, sub)
    if used >= sub.plan.unlock_quota:
        return (
            False,
            f"Bạn đã sử dụng hết hạn mức mở khóa trong kỳ này ({used}/{sub.plan.unlock_quota}).",
            None,
        )

    unlock = Unlock(
        buyer_id=buyer.id,
        candidate_id=candidate.id,
        subscription_id=sub.id,
        created_at=current_time,
    )
    db.add(unlock)
    try:
        db.commit()
        db.refresh(unlock)
    except IntegrityError:
        db.rollback()
        existing = db.scalar(
            select(Unlock).where(Unlock.buyer_id == buyer.id, Unlock.candidate_id == candidate.id)
        )
        return True, "Hồ sơ này đã được bạn mở khóa trước đó.", existing

    return True, f"Đã mở khóa hồ sơ của {candidate.display_name} thành công!", unlock


def get_buyer_quota_summary(
    db: Session, buyer: User, *, now: datetime | None = None
) -> dict:
    """Return active subscription and remaining unlock quota for display."""
    sub = get_active_subscription(db, buyer, now=now)
    if not sub:
        return {
            "active": False,
            "subscription": None,
            "used": 0,
            "quota": 0,
            "remaining": 0,
        }
    used = get_period_unlock_usage(db, buyer.id, sub)
    quota = sub.plan.unlock_quota
    return {
        "active": True,
        "subscription": sub,
        "used": used,
        "quota": quota,
        "remaining": max(quota - used, 0),
    }
