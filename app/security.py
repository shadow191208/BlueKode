"""Password hashing (Argon2), session auth, CSRF protection, and role guards."""

from __future__ import annotations

import secrets
from typing import Any
from urllib.parse import urlparse

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.users import User

_ph = PasswordHasher()

VALID_ROLES = {"candidate", "recruiter", "admin"}
REGISTERABLE_ROLES = {"candidate", "recruiter"}


class AuthRequiredError(Exception):
    """Raised when an unauthenticated user accesses a protected route."""

    def __init__(self, next_url: str = "/dashboard", login_path: str = "/login") -> None:
        self.next_url = next_url
        self.login_path = login_path


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _ph.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """Verify a plaintext password against an Argon2 hash."""
    try:
        return _ph.verify(password_hash, password)
    except VerifyMismatchError:
        return False
    except Exception:
        return False


def get_csrf_token(request: Request) -> str:
    """Return or initialize the per-session CSRF token."""
    token = request.session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        request.session["csrf_token"] = token
    return token


def verify_csrf(request: Request, csrf_token: str | None) -> None:
    """Validate a submitted CSRF token against the session token."""
    expected = request.session.get("csrf_token")
    if not expected or not csrf_token or not secrets.compare_digest(expected, csrf_token):
        raise HTTPException(status_code=403, detail="Mã bảo mật CSRF không hợp lệ. Vui lòng tải lại trang.")


def flash(request: Request, text: str, level: str = "info") -> None:
    """Queue a one-time notification message in the session."""
    messages = list(request.session.get("flash_messages", []))
    messages.append({"text": text, "level": level})
    request.session["flash_messages"] = messages


def pop_flashes(request: Request) -> list[dict[str, str]]:
    """Consume and return queued flash messages."""
    messages = list(request.session.get("flash_messages", []))
    if messages:
        request.session["flash_messages"] = []
    return messages


def is_safe_http_url(url: str) -> bool:
    """Allow only empty strings or valid http:// / https:// URLs."""
    cleaned = (url or "").strip()
    if not cleaned:
        return True
    parsed = urlparse(cleaned)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def get_current_user_optional(
    request: Request, db: Session = Depends(get_db)
) -> User | None:
    """Return the logged-in User or None."""
    user_id = request.session.get("user_id")
    if not user_id:
        return None
    user = db.get(User, int(user_id))
    if not user:
        request.session.pop("user_id", None)
        return None
    return user


def get_current_user(
    request: Request, user: User | None = Depends(get_current_user_optional)
) -> User:
    """Require an authenticated user; redirect /admin* to /admin/login and others to /login."""
    if not user:
        path = str(request.url.path)
        login_path = "/admin/login" if path == "/admin" or path.startswith("/admin/") else "/login"
        raise AuthRequiredError(next_url=path, login_path=login_path)
    return user


def require_roles(*allowed_roles: str):
    """Dependency factory enforcing that the logged-in user holds one of allowed_roles."""

    def _dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=403,
                detail="Bạn không có quyền truy cập chức năng này.",
            )
        return user

    return _dependency


def render_template(
    request: Request,
    template_name: str,
    context: dict[str, Any] | None = None,
    *,
    status_code: int = 200,
    current_user: User | None = None,
) -> HTMLResponse:
    """Render a Jinja2 template with common session context (user, CSRF, flashes)."""
    templates = request.app.state.templates
    ctx: dict[str, Any] = {
        "current_user": current_user,
        "csrf_token": get_csrf_token(request),
        "flash_messages": pop_flashes(request),
    }
    if context:
        ctx.update(context)
    return templates.TemplateResponse(request, template_name, ctx, status_code=status_code)
