"""Public routes: home page, contests, and public profiles."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse

from app.models.users import User
from app.security import get_current_user_optional, render_template

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
def home(
    request: Request,
    current_user: User | None = Depends(get_current_user_optional),
):
    return render_template(
        request,
        "home.html",
        {
            "page_title": "ContestCV — Cuộc thi → CV → Tuyển dụng",
            "active_nav": "home",
        },
        current_user=current_user,
    )
