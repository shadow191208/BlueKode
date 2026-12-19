"""Billing routes: view plans, subscribe/upgrade/downgrade/renew/cancel, fake payment receipt."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db import get_db
from app.models import Payment, Plan, Subscription, User
from app.security import flash, render_template, require_roles, verify_csrf
from app.services import billing as billing_service

router = APIRouter(prefix="/billing")


@router.get("", response_class=HTMLResponse)
def billing_page(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
):
    quota = billing_service.get_buyer_quota_summary(db, current_user)
    plans = db.scalars(
        select(Plan).where(Plan.is_active == True).order_by(Plan.price_vnd.asc())  # noqa: E712
    ).all()
    payments = db.scalars(
        select(Payment)
        .where(Payment.buyer_id == current_user.id)
        .order_by(Payment.created_at.desc())
    ).all()
    last_sub = db.scalar(
        select(Subscription)
        .where(Subscription.buyer_id == current_user.id)
        .options(selectinload(Subscription.plan), selectinload(Subscription.pending_plan))
        .order_by(Subscription.current_period_end.desc())
        .limit(1)
    )

    from app.routers.buyer import get_recruiter_nav_context

    shared = get_recruiter_nav_context(db, current_user)

    return render_template(
        request,
        "billing/index.html",
        {
            **shared,
            "page_title": "Gói dịch vụ & Hạn mức — BlueKode Recruiter Portal",
            "active_nav": "billing",
            "portal_section": "billing",
            "plans": plans,
            "payments": payments,
            "last_sub": last_sub,
        },
        current_user=current_user,
    )


@router.post("/subscribe")
def subscribe_plan(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
    csrf_token: str = Form(""),
    plan_code: str = Form(""),
):
    verify_csrf(request, csrf_token)
    try:
        payment, _sub, msg = billing_service.subscribe_or_upgrade(
            db, current_user, plan_code.strip().lower()
        )
    except ValueError as exc:
        flash(request, str(exc), "error")
        return RedirectResponse("/billing", status_code=303)

    level = "success" if payment.status == "paid" else "error"
    flash(request, msg, level)
    return RedirectResponse(f"/billing/receipt/{payment.provider_ref}", status_code=303)


@router.get("/receipt/{provider_ref}", response_class=HTMLResponse)
def payment_receipt(
    provider_ref: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
):
    payment = db.scalar(
        select(Payment)
        .where(Payment.provider_ref == provider_ref)
        .options(selectinload(Payment.subscription).selectinload(Subscription.plan))
    )
    if not payment or payment.buyer_id != current_user.id:
        raise HTTPException(status_code=404, detail="Không tìm thấy biên lai thanh toán.")

    return render_template(
        request,
        "billing/receipt.html",
        {
            "page_title": "Kết quả thanh toán — ContestCV",
            "active_nav": "billing",
            "payment": payment,
        },
        current_user=current_user,
    )


@router.post("/renew")
def renew_plan(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
    csrf_token: str = Form(""),
):
    verify_csrf(request, csrf_token)
    try:
        payment, _sub, msg = billing_service.renew_subscription(db, current_user)
    except ValueError as exc:
        flash(request, str(exc), "error")
        return RedirectResponse("/billing", status_code=303)

    level = "success" if payment.status == "paid" else "error"
    flash(request, msg, level)
    return RedirectResponse(f"/billing/receipt/{payment.provider_ref}", status_code=303)


@router.post("/cancel")
def cancel_plan(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
    csrf_token: str = Form(""),
):
    verify_csrf(request, csrf_token)
    try:
        sub = billing_service.cancel_subscription(db, current_user)
    except ValueError as exc:
        flash(request, str(exc), "error")
        return RedirectResponse("/billing", status_code=303)

    flash(
        request,
        f"Đã đặt hủy gói vào cuối kỳ ({sub.current_period_end.strftime('%Y-%m-%d')}). Bạn vẫn có thể sử dụng đến hết kỳ này.",
        "info",
    )
    return RedirectResponse("/billing", status_code=303)


@router.post("/downgrade")
def downgrade_plan(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
    csrf_token: str = Form(""),
    plan_code: str = Form(""),
):
    verify_csrf(request, csrf_token)
    try:
        billing_service.schedule_downgrade(db, current_user, plan_code.strip().lower())
    except ValueError as exc:
        flash(request, str(exc), "error")
        return RedirectResponse("/billing", status_code=303)

    flash(request, "Đã đăng ký hạ cấp gói. Thay đổi sẽ có hiệu lực từ kỳ gia hạn tiếp theo.", "info")
    return RedirectResponse("/billing", status_code=303)
