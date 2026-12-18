"""Authentication routes (register, login, logout) and role-aware dashboard."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.users import Profile, User
from app.security import (
    REGISTERABLE_ROLES,
    flash,
    get_current_user,
    get_current_user_optional,
    hash_password,
    render_template,
    verify_csrf,
    verify_password,
)

router = APIRouter()


@router.get("/register", response_class=HTMLResponse)
def register_page(
    request: Request,
    current_user: User | None = Depends(get_current_user_optional),
):
    if current_user:
        return RedirectResponse("/dashboard", status_code=303)
    return render_template(
        request,
        "auth/register.html",
        {"page_title": "Đăng ký — ContestCV", "active_nav": "register", "form": {}},
        current_user=None,
    )


@router.post("/register", response_class=HTMLResponse)
def register_submit(
    request: Request,
    db: Session = Depends(get_db),
    csrf_token: str = Form(""),
    email: str = Form(""),
    password: str = Form(""),
    display_name: str = Form(""),
    role: str = Form("candidate"),
    org_name: str = Form(""),
    bio: str = Form(""),
    school: str = Form(""),
    headline: str = Form(""),
):
    verify_csrf(request, csrf_token)

    email_clean = email.strip().lower()
    display_clean = display_name.strip()
    role_clean = role.strip().lower()
    org_clean = org_name.strip() or None
    bio_clean = bio.strip()
    school_clean = school.strip()
    headline_clean = headline.strip()

    form_data = {
        "email": email_clean,
        "display_name": display_clean,
        "role": role_clean,
        "org_name": org_name.strip(),
        "bio": bio_clean,
        "school": school_clean,
        "headline": headline_clean,
    }

    error = None
    if not email_clean or "@" not in email_clean:
        error = "Vui lòng nhập email hợp lệ."
    elif len(password) < 8:
        error = "Mật khẩu phải có ít nhất 8 ký tự."
    elif not display_clean:
        error = "Vui lòng nhập tên hiển thị."
    elif role_clean not in REGISTERABLE_ROLES:
        error = "Vai trò không hợp lệ."
    elif role_clean in {"organizer", "recruiter"} and not org_clean:
        error = "Ban tổ chức và Nhà tuyển dụng cần nhập tên tổ chức / doanh nghiệp."
    else:
        existing = db.scalar(select(User).where(User.email == email_clean))
        if existing:
            error = "Email này đã được đăng ký."

    if error:
        flash(request, error, "error")
        return render_template(
            request,
            "auth/register.html",
            {"page_title": "Đăng ký — ContestCV", "active_nav": "register", "form": form_data},
            status_code=400,
            current_user=None,
        )

    user = User(
        email=email_clean,
        password_hash=hash_password(password),
        role=role_clean,
        display_name=display_clean,
        org_name=org_clean if role_clean in {"organizer", "recruiter"} else None,
    )
    db.add(user)
    db.flush()

    if role_clean == "candidate":
        profile = Profile(
            user_id=user.id,
            bio=bio_clean,
            school=school_clean,
            headline=headline_clean,
            contact_email=email_clean,
            contact_phone="",
            visibility="public",
            open_to_work=False,
        )
        db.add(profile)

    db.commit()

    request.session["user_id"] = user.id
    flash(request, "Đăng ký tài khoản thành công!", "success")
    return RedirectResponse("/dashboard", status_code=303)


@router.get("/login", response_class=HTMLResponse)
def login_page(
    request: Request,
    next: str = "/dashboard",
    current_user: User | None = Depends(get_current_user_optional),
):
    if current_user:
        return RedirectResponse("/dashboard", status_code=303)
    return render_template(
        request,
        "auth/login.html",
        {"page_title": "Đăng nhập — ContestCV", "active_nav": "login", "next_url": next, "email": ""},
        current_user=None,
    )


@router.post("/login", response_class=HTMLResponse)
def login_submit(
    request: Request,
    db: Session = Depends(get_db),
    csrf_token: str = Form(""),
    email: str = Form(""),
    password: str = Form(""),
    next_url: str = Form("/dashboard"),
):
    verify_csrf(request, csrf_token)
    email_clean = email.strip().lower()
    user = db.scalar(select(User).where(User.email == email_clean))
    if not user or not verify_password(user.password_hash, password):
        flash(request, "Email hoặc mật khẩu không chính xác.", "error")
        return render_template(
            request,
            "auth/login.html",
            {
                "page_title": "Đăng nhập — ContestCV",
                "active_nav": "login",
                "next_url": next_url,
                "email": email_clean,
            },
            status_code=400,
            current_user=None,
        )

    request.session["user_id"] = user.id
    flash(request, f"Chào mừng quay lại, {user.display_name}!", "success")
    is_safe_next = (
        next_url.startswith("/")
        and not next_url.startswith("//")
        and "\\" not in next_url
        and "\r" not in next_url
        and "\n" not in next_url
    )
    safe_next = next_url if is_safe_next else "/dashboard"
    return RedirectResponse(safe_next, status_code=303)


@router.post("/logout")
def logout_submit(request: Request, csrf_token: str = Form("")):
    verify_csrf(request, csrf_token)
    request.session.pop("user_id", None)
    flash(request, "Bạn đã đăng xuất.", "info")
    return RedirectResponse("/", status_code=303)


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request, current_user: User = Depends(get_current_user)):
    return render_template(
        request,
        "dashboard.html",
        {"page_title": "Bảng điều khiển — ContestCV", "active_nav": "dashboard"},
        current_user=current_user,
    )
