"""Application configuration loaded from environment variables and optional .env file."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DEV_DEFAULT_SECRET_KEY = "contestcv-dev-insecure-secret-key-do-not-use-in-prod"


def _load_dotenv(env_path: Path) -> None:
    """Populate os.environ from a local .env file without overriding existing vars."""
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv(BASE_DIR / ".env")


def _resolve_database_url(raw_url: str) -> str:
    """Resolve relative SQLite file paths against BASE_DIR so scripts work from any CWD."""
    if raw_url.startswith("sqlite:///") and not raw_url.startswith("sqlite:///:memory:"):
        rel_path = raw_url[len("sqlite:///") :]
        path_obj = Path(rel_path)
        if not path_obj.is_absolute():
            abs_path = (BASE_DIR / path_obj).resolve()
            abs_path.parent.mkdir(parents=True, exist_ok=True)
            return f"sqlite:///{abs_path.as_posix()}"
        path_obj.parent.mkdir(parents=True, exist_ok=True)
    return raw_url


@dataclass(frozen=True)
class Settings:
    database_url: str
    secret_key: str
    using_dev_secret: bool
    cv_provider: str
    cv_model: str
    anthropic_api_key: str
    fake_payment_fail: bool


def get_settings() -> Settings:
    raw_db = os.getenv("DATABASE_URL", "sqlite:///data/app.db").strip()
    database_url = _resolve_database_url(raw_db)

    raw_secret = os.getenv("SECRET_KEY", "").strip()
    using_dev_secret = False
    if not raw_secret or raw_secret == "dev-secret-change-me":
        secret_key = DEV_DEFAULT_SECRET_KEY
        using_dev_secret = True
        logger.warning(
            "SECRET_KEY is not set; using development fallback key. Set SECRET_KEY in .env for production."
        )
    else:
        secret_key = raw_secret

    cv_provider = os.getenv("CV_PROVIDER", "template").strip().lower() or "template"
    cv_model = os.getenv("CV_MODEL", "claude-3-5-haiku-latest").strip() or "claude-3-5-haiku-latest"
    anthropic_api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    fake_payment_fail = os.getenv("FAKE_PAYMENT_FAIL", "0").strip() in {"1", "true", "True", "yes"}

    return Settings(
        database_url=database_url,
        secret_key=secret_key,
        using_dev_secret=using_dev_secret,
        cv_provider=cv_provider,
        cv_model=cv_model,
        anthropic_api_key=anthropic_api_key,
        fake_payment_fail=fake_payment_fail,
    )


settings = get_settings()
