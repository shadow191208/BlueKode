"""Assemble the structured JSON payload for CV generation from pinned items + bio."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import (
    Contest,
    ContestEntry,
    PinnedItem,
    Profile,
    Submission,
    SubmissionMember,
    User,
)
from app.services.skill_stats import (
    get_pinned_entry_stats,
    get_pinned_skill_stats,
    get_pinned_totals,
)


def build(db: Session, user_id: int) -> dict:
    """Build the canonical CV payload strictly from the candidate's bio and pinned items."""
    user = db.get(User, user_id)
    if not user:
        raise ValueError(f"User {user_id} not found")
    profile = db.get(Profile, user_id)

    entry_stats = get_pinned_entry_stats(db, user_id)
    entries_payload = [
        {
            "contest": item["contest"],
            "field": item["field"],
            "rank": item["rank"],
            "total": item["total_participants"],
            "top_percent": item["top_percent"],
            "score": item["score"],
            "award": item["award"],
            "verified": item["verified"],
            "skills": item["skills"],
        }
        for item in entry_stats
    ]

    # Pinned submissions only (must be member + contest allows public pin)
    sub_pins = db.scalars(
        select(PinnedItem)
        .where(PinnedItem.user_id == user_id, PinnedItem.item_type == "submission")
        .order_by(PinnedItem.position.asc(), PinnedItem.id.asc())
    ).all()
    submissions_payload: list[dict] = []
    if sub_pins:
        sub_ids = [p.item_id for p in sub_pins]
        subs = db.scalars(
            select(Submission)
            .join(SubmissionMember, SubmissionMember.submission_id == Submission.id)
            .join(ContestEntry, ContestEntry.id == Submission.entry_id)
            .join(Contest, Contest.id == ContestEntry.contest_id)
            .where(
                Submission.id.in_(sub_ids),
                SubmissionMember.user_id == user_id,
                Contest.allow_public_pin == True,  # noqa: E712
                Contest.status != "draft",
            )
            .options(selectinload(Submission.members))
        ).all()
        sub_by_id = {s.id: s for s in subs}
        for p in sub_pins:
            s = sub_by_id.get(p.item_id)
            if not s:
                continue
            role_text = next((m.role_text for m in s.members if m.user_id == user_id), "")
            submissions_payload.append(
                {
                    "title": s.title,
                    "description": s.description,
                    "url": s.url,
                    "kind": s.kind,
                    "role": role_text,
                }
            )

    skill_stats = get_pinned_skill_stats(db, user_id)
    skills_payload = [
        {
            "name": s["name"],
            "level": s["level"],
            "evidence_count": s["evidence_count"],
        }
        for s in skill_stats
    ]

    totals = get_pinned_totals(db, user_id)

    return {
        "candidate": {
            "display_name": user.display_name,
            "headline": profile.headline if profile else "",
            "school": profile.school if profile else "",
        },
        "bio": profile.bio if profile else "",
        "entries": entries_payload,
        "submissions": submissions_payload,
        "skills": skills_payload,
        "totals": totals,
    }
