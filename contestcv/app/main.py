"""FastAPI application factory, middleware, templates, and router wiring."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import Engine
from starlette.middleware.sessions import SessionMiddleware

from app.config import settings
from app.db import init_db
from app.routers import public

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
        title="ContestCV — Cuộc thi → CV → Tuyển dụng",
        lifespan=lifespan,
    )

    application.add_middleware(
        SessionMiddleware,
        secret_key=settings.secret_key,
        session_cookie="contestcv_session",
        same_site="lax",
        https_only=False,
    )

    application.mount("/static", StaticFiles(directory=str(APP_DIR / "static")), name="static")

    templates = Jinja2Templates(directory=str(APP_DIR / "templates"))
    templates.env.autoescape = True
    templates.env.filters["vnd"] = format_vnd
    application.state.templates = templates

    application.include_router(public.router)
    return application


app = create_app()
