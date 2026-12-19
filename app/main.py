"""FastAPI application factory, middleware, templates, and router wiring."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import Engine
from starlette.middleware.sessions import SessionMiddleware

from app.config import settings
from app.db import init_db
from app.routers import admin, admin_contests, auth, billing, buyer, candidate, public
from app.security import AuthRequiredError, flash
from app.services.cv_generator import render_safe_markdown

APP_DIR = Path(__file__).resolve().parent


def format_vnd(amount: int | None) -> str:
    """Format an integer VND value with dot thousand separators."""
    if amount is None:
        return "0 VND"
    return f"{int(amount):,}".replace(",", ".") + " VND"


def create_app(db_engine: Engine | None = None, init_database: bool = True) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        if init_database:
            init_db(db_engine)
        yield

    application = FastAPI(
        title="hustlyspace — Cuộc thi · Portfolio · Tuyển dụng",
        lifespan=lifespan,
    )

    application.add_middleware(
        SessionMiddleware,
        secret_key=settings.secret_key,
        session_cookie="contestcv_session",
        same_site="lax",
        https_only=False,
    )

    @application.exception_handler(AuthRequiredError)
    async def _auth_required_handler(request: Request, exc: AuthRequiredError):
        if exc.login_path == "/admin/login":
            flash(request, "Vui lòng đăng nhập bằng tài khoản thành viên Hustlyspace để tiếp tục.", "warning")
            default_next = "/admin"
        else:
            flash(request, "Vui lòng đăng nhập để tiếp tục.", "warning")
            default_next = "/dashboard"
        next_q = quote(exc.next_url or default_next, safe="/")
        return RedirectResponse(f"{exc.login_path}?next={next_q}", status_code=303)

    application.mount("/static", StaticFiles(directory=str(APP_DIR / "static")), name="static")

    templates = Jinja2Templates(directory=str(APP_DIR / "templates"))
    templates.env.autoescape = True
    templates.env.filters["vnd"] = format_vnd
    templates.env.filters["safe_md"] = render_safe_markdown
    application.state.templates = templates

    application.include_router(public.router)
    application.include_router(auth.router)
    application.include_router(candidate.router)
    application.include_router(billing.router)
    application.include_router(buyer.router)
    application.include_router(admin.router)
    application.include_router(admin_contests.router)
    return application


app = create_app()
