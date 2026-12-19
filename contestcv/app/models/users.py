"""User, Profile, and Skill models."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utcnow() -> datetime:
    """Return a timezone-naive UTC datetime compatible with SQLite and PostgreSQL."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    org_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    profile: Mapped[Profile | None] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )


class Profile(Base):
    __tablename__ = "profiles"

    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    first_name: Mapped[str] = mapped_column(String(50), default="", nullable=False)
    last_name: Mapped[str] = mapped_column(String(50), default="", nullable=False)
    bio: Mapped[str] = mapped_column(Text, default="", nullable=False)
    school: Mapped[str] = mapped_column(String(180), default="", nullable=False)
    headline: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    tribe: Mapped[str] = mapped_column(String(20), default="", nullable=False)
    instagram_url: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    facebook_url: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    linkedin_url: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    date_of_birth: Mapped[str] = mapped_column(String(20), default="", nullable=False)
    gender: Mapped[str] = mapped_column(String(32), default="", nullable=False)
    province: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    cv_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    cv_file_path: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    cv_file_name: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    primary_field: Mapped[str] = mapped_column(String(80), default="Công nghệ", nullable=False)
    sub_fields: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    selected_skills: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    contact_email: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    contact_phone: Mapped[str] = mapped_column(String(40), default="", nullable=False)
    visibility: Mapped[str] = mapped_column(String(20), default="public", nullable=False, index=True)
    open_to_work: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow, nullable=False, index=True
    )

    user: Mapped[User] = relationship(back_populates="profile")


class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
