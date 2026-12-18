"""Single source of truth for privacy, profile access, paywall, and unlock permissions."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, selectinload

from app.models import GeneratedCV, Profile, Subscription, Unlock, User, utcnow

BUYER_ROLES = {"organizer", "recruiter"}


def get_active_subscription(
    db: Session,
    buyer: User | None,
    *,
    now: datetime | None = None,
) -> Subscription | None:
    """Return buyer's active non-expired subscription, performing lazy expiration if overdue."""
    if not buyer or buyer.role not in BUYER_ROLES:
        return None

    current_time = now or utcnow()
    sub = db.scalar(
        select(Subscription)
        .where(Subscription.buyer_id == buyer.id, Subscription.status == "active")
        .options(selectinload(Subscription.plan), selectinload(Subscription.pending_plan))
    )
    if not sub:
        return None

    if current_time >= sub.current_period_end:
        sub.status = "expired"
        db.commit()
        return None

    return sub


def has_active_subscription(
    db: Session,
    buyer: User | None,
    *,
    now: datetime | None = None,
) -> bool:
    """True iff buyer holds an active, non-expired subscription."""
    return get_active_subscription(db, buyer, now=now) is not None


def get_period_unlock_usage(db: Session, buyer_id: int, subscription: Subscription) -> int:
    """Count unlocks consumed by buyer within the current subscription period."""
    count = db.scalar(
        select(func.count(Unlock.id)).where(
            Unlock.buyer_id == buyer_id,
            Unlock.created_at >= subscription.current_period_start,
        )
    )
    return int(count or 0)


def has_unlocked_candidate(db: Session, buyer_id: int, candidate_id: int) -> bool:
    """True iff buyer has previously unlocked candidate (persists even after subscription expiry)."""
    unlock_id = db.scalar(
        select(Unlock.id).where(
            Unlock.buyer_id == buyer_id,
            Unlock.candidate_id == candidate_id,
        )
    )
    return unlock_id is not None


def can_search_candidates(
    db: Session,
    user: User | None,
    *,
    now: datetime | None = None,
) -> bool:
    """Server-side paywall guard for candidate search and filtering."""
    if not user or user.role not in BUYER_ROLES:
        return False
    return has_active_subscription(db, user, now=now)


def can_view_public_profile(db: Session, viewer: User | None, candidate: User | None) -> bool:
    """True iff viewer is allowed to open /u/{candidate_id}."""
    if not candidate or candidate.role != "candidate":
        return False
    profile = db.get(Profile, candidate.id)
    if not profile:
        return False
    if viewer and (viewer.id == candidate.id or viewer.role == "admin"):
        return True
    return profile.visibility == "public"


def can_view_contact(db: Session, viewer: User | None, candidate: User | None) -> bool:
    """True iff viewer may view candidate contact_email, contact_phone, and school."""
    if not viewer or not candidate or candidate.role != "candidate":
        return False
    if viewer.id == candidate.id:
        return True
    if viewer.role not in BUYER_ROLES:
        return False
    profile = db.get(Profile, candidate.id)
    if not profile or not profile.open_to_work:
        return False
    return has_unlocked_candidate(db, viewer.id, candidate.id)


def can_view_cv(db: Session, viewer: User | None, candidate: User | None) -> bool:
    """True iff viewer may read the full generated CV of candidate."""
    return can_view_contact(db, viewer, candidate)


def can_unlock_candidate(
    db: Session,
    buyer: User | None,
    candidate: User | None,
    *,
    now: datetime | None = None,
) -> tuple[bool, str]:
    """Check whether buyer can unlock candidate; returns (allowed, vietnamese_reason)."""
    if not buyer or buyer.role not in BUYER_ROLES:
        return False, "Chỉ Ban tổ chức hoặc Nhà tuyển dụng mới có thể mở khóa hồ sơ."
    if not candidate or candidate.role != "candidate":
        return False, "Không tìm thấy hồ sơ sinh viên."

    profile = db.get(Profile, candidate.id)
    if not profile or not profile.open_to_work:
        return False, "Sinh viên hiện chưa bật trạng thái sẵn sàng tìm việc (open_to_work)."

    if has_unlocked_candidate(db, buyer.id, candidate.id):
        return True, "Hồ sơ đã được mở khóa trước đó."

    sub = get_active_subscription(db, buyer, now=now)
    if not sub:
        return False, "Bạn cần có gói dịch vụ còn hạn để mở khóa hồ sơ mới."

    used = get_period_unlock_usage(db, buyer.id, sub)
    if used >= sub.plan.unlock_quota:
        return (
            False,
            f"Bạn đã sử dụng hết hạn mức mở khóa trong kỳ này ({used}/{sub.plan.unlock_quota}).",
        )

    return True, "Hợp lệ để mở khóa."


def mark_candidate_cvs_stale(db: Session, candidate_id: int) -> None:
    """Flag all generated CVs of candidate as stale after bio or pin changes."""
    db.execute(
        update(GeneratedCV)
        .where(GeneratedCV.candidate_id == candidate_id)
        .values(is_stale=True)
    )
