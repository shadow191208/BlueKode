"""Public routes: home page, contests, and public profiles."""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
def home(request: Request):
    templates = request.app.state.templates
    return templates.TemplateResponse(
        request,
        "home.html",
        {
            "page_title": "ContestCV — Cuộc thi → CV → Tuyển dụng",
            "active_nav": "home",
        },
    )
