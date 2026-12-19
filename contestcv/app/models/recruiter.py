"""Recruiter workflow models: ShortlistEntry and InterviewInvitation."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models.jobs import JobPosting
from app.models.users import User, utcnow

SHORTLIST_STATUSES = (
    "discovered",
    "shortlisted",
    "contacted",
    "interviewing",
    "hired",
    "rejected",
)

INTERVIEW_STATUSES = (
    "pending",
    "accepted",
    "declined",
    "cancelled",
)


class ShortlistEntry(Base):
    __tablename__ = "recruiter_shortlists"
    __table_args__ = (
        UniqueConstraint("recruiter_id", "candidate_id", name="uq_shortlist_recruiter_candidate"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    recruiter_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    candidate_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_posting_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("job_postings.id", ondelete="SET NULL"), nullable=True, index=True
    )
    role_label: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="shortlisted", nullable=False, index=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False, index=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow, nullable=False
    )

    recruiter: Mapped[User] = relationship(foreign_keys=[recruiter_id])
    candidate: Mapped[User] = relationship(foreign_keys=[candidate_id])
    job_posting: Mapped[JobPosting | None] = relationship()


class InterviewInvitation(Base):
    __tablename__ = "interview_invitations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    recruiter_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    candidate_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_posting_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("job_postings.id", ondelete="SET NULL"), nullable=True, index=True
    )
    job_position: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, default="", nullable=False)
    proposed_date: Mapped[str] = mapped_column(String(60), default="", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="pending", nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False, index=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow, nullable=False
    )

    recruiter: Mapped[User] = relationship(foreign_keys=[recruiter_id])
    candidate: Mapped[User] = relationship(foreign_keys=[candidate_id])
    job_posting: Mapped[JobPosting | None] = relationship()
