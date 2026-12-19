"""Student self-declared profile projects and contests (distinct from organizer-verified entries)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.users import utcnow


class ProfileProject(Base):
    __tablename__ = "profile_projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    role_text: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    tech_stack: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class ProfileContest(Base):
    __tablename__ = "profile_contests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    role_type: Mapped[str] = mapped_column(String(32), default="participant", nullable=False)  # participant | organizer
    field: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    award: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    year: Mapped[str] = mapped_column(String(10), default="", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
