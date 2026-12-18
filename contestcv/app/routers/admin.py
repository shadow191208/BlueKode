"""Admin routes: system overview, monthly revenue, active/expiring subscriptions, plan management."""

from __future__ import annotations

from collections import defaultdict
from datetime import timedelta

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, selectinload

from app.db import get_db
from app.models import (
    Contest,
    ContestEntry,
    GeneratedCV,
    JobPosting,
    Payment,
    Plan,
    Subscription,
    Unlock,
    User,
    utcnow,
)
from app.security import flash, render_template, require_roles, verify_csrf

router = APIRouter(prefix="/admin")


@router.get("", response_class=HTMLResponse)
def admin_dashboard(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    now = utcnow()
    # Lazily expire overdue active subscriptions before computing stats
    db.execute(
        update(Subscription)
        .where(Subscription.status == "active", Subscription.current_period_end <= now)
        .values(status="expired")
    )
    db.commit()

    # System counts
    role_rows = db.execute(
        select(User.role, func.count(User.id)).group_by(User.role)
    ).all()
    role_counts = {str(r): int(c) for r, c in role_rows}

    overview = {
        "candidates": role_counts.get("candidate", 0),
        "organizers": role_counts.get("organizer", 0),
        "recruiters": role_counts.get("recruiter", 0),
        "contests": int(db.scalar(select(func.count(Contest.id))) or 0),
        "entries": int(db.scalar(select(func.count(ContestEntry.id))) or 0),
        "cvs": int(db.scalar(select(func.count(GeneratedCV.id))) or 0),
        "open_jobs": int(
            db.scalar(select(func.count(JobPosting.id)).where(JobPosting.status == "open")) or 0
        ),
        "unlocks": int(db.scalar(select(func.count(Unlock.id))) or 0),
    }

    # Monthly revenue from paid payments (portable across SQLite & PostgreSQL)
    paid_payments = db.scalars(
        select(Payment).where(Payment.status == "paid").order_by(Payment.paid_at.desc())
    ).all()
    monthly_totals: dict[str, dict] = defaultdict(lambda: {"amount_vnd": 0, "count": 0})
    total_revenue_vnd = 0
    for pay in paid_payments:
        dt = pay.paid_at or pay.created_at
        ym = dt.strftime("%Y-%m")
        monthly_totals[ym]["amount_vnd"] += int(pay.amount_vnd)
        monthly_totals[ym]["count"] += 1
        total_revenue_vnd += int(pay.amount_vnd)

    monthly_revenue = [
        {"month": ym, "amount_vnd": info["amount_vnd"], "count": info["count"]}
        for ym, info in sorted(monthly_totals.items(), reverse=True)
    ]

    # Active subscriptions by plan
    active_by_plan_rows = db.execute(
        select(Plan.code, Plan.name, func.count(Subscription.id))
        .outerjoin(
            Subscription,
            (Subscription.plan_id == Plan.id)
            & (Subscription.status == "active")
            & (Subscription.current_period_end > now),
        )
        .group_by(Plan.id, Plan.code, Plan.name)
        .order_by(Plan.price_vnd.asc())
    ).all()
    active_by_plan = [
        {"code": code, "name": name, "active_count": int(cnt)}
        for code, name, cnt in active_by_plan_rows
    ]

    # Active subscriptions expiring within the next 7 days
    expiring_cutoff = now + timedelta(days=7)
    expiring_soon = db.scalars(
        select(Subscription)
        .where(
            Subscription.status == "active",
            Subscription.current_period_end > now,
            Subscription.current_period_end <= expiring_cutoff,
        )
        .options(selectinload(Subscription.buyer), selectinload(Subscription.plan))
        .order_by(Subscription.current_period_end.asc())
    ).all()

    plans = db.scalars(select(Plan).order_by(Plan.price_vnd.asc())).all()
    subscriptions = db.scalars(
        select(Subscription)
        .options(
            selectinload(Subscription.buyer),
            selectinload(Subscription.plan),
            selectinload(Subscription.pending_plan),
        )
        .order_by(Subscription.created_at.desc())
        .limit(30)
    ).all()

    return render_template(
        request,
        "admin/index.html",
        {
            "page_title": "Quản trị hệ thống — ContestCV",
            "active_nav": "admin",
            "overview": overview,
            "total_revenue_vnd": total_revenue_vnd,
            "monthly_revenue": monthly_revenue,
            "active_by_plan": active_by_plan,
            "expiring_soon": expiring_soon,
            "plans": plans,
            "subscriptions": subscriptions,
        },
        current_user=current_user,
    )


@router.post("/plans/{plan_id}")
def update_plan(
    plan_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
    csrf_token: str = Form(""),
    name: str = Form(""),
    price_vnd: str = Form("0"),
    period_days: str = Form("30"),
    unlock_quota: str = Form("0"),
    is_active: str | None = Form(None),
):
    verify_csrf(request, csrf_token)
    plan = db.get(Plan, plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Không tìm thấy gói dịch vụ.")

    name_clean = name.strip()
    if not name_clean:
        flash(request, "Tên gói không được để trống.", "error")
        return RedirectResponse("/admin", status_code=303)

    try:
        price_val = int(price_vnd.strip())
        days_val = int(period_days.strip())
        quota_val = int(unlock_quota.strip())
        if price_val < 0 or days_val < 1 or quota_val < 0:
            raise ValueError
    except ValueError:
        flash(request, "Giá VND, số ngày kỳ và hạn mức mở khóa phải là số nguyên hợp lệ.", "error")
        return RedirectResponse("/admin", status_code=303)

    plan.name = name_clean
    plan.price_vnd = price_val
    plan.period_days = days_val
    plan.unlock_quota = quota_val
    plan.is_active = is_active == "1"
    db.commit()

    flash(request, f"Đã cập nhật cấu hình gói {plan.name}.", "success")
    return RedirectResponse("/admin", status_code=303)
