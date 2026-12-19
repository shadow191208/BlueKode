"""Submission and SubmissionMember models."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models.contests import ContestEntry
from app.models.users import User, utcnow


class Submission(Base):
    __tablename__ = "submissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entry_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("contest_entries.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    kind: Mapped[str] = mapped_column(String(24), default="code", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    entry: Mapped[ContestEntry] = relationship()
    members: Mapped[list[SubmissionMember]] = relationship(
        back_populates="submission", cascade="all, delete-orphan"
    )


class SubmissionMember(Base):
    __tablename__ = "submission_members"

    submission_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("submissions.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    role_text: Mapped[str] = mapped_column(String(120), default="", nullable=False)

    submission: Mapped[Submission] = relationship(back_populates="members")
    user: Mapped[User] = relationship()
