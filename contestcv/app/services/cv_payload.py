"""Assemble the structured JSON payload for CV generation from pinned items + bio."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import (
    Contest,
    ContestEntry,
    PinnedItem,
    Profile,
    ProfileContest,
    ProfileProject,
    Submission,
    SubmissionMember,
    User,
)
from app.services.profile_options import TRIBE_BY_KEY, parse_json_list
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

    sub_fields = parse_json_list(profile.sub_fields) if profile else []
    selected_skills = parse_json_list(profile.selected_skills) if profile else []
    tribe_key = (profile.tribe or "").strip().lower() if profile else ""
    tribe_label = TRIBE_BY_KEY[tribe_key]["label"] if tribe_key in TRIBE_BY_KEY else ""

    self_projects = db.scalars(
        select(ProfileProject)
        .where(ProfileProject.user_id == user_id)
        .order_by(ProfileProject.created_at.desc(), ProfileProject.id.desc())
    ).all()
    self_contests = db.scalars(
        select(ProfileContest)
        .where(ProfileContest.user_id == user_id)
        .order_by(ProfileContest.created_at.desc(), ProfileContest.id.desc())
    ).all()

    return {
        "candidate": {
            "display_name": user.display_name,
            "first_name": profile.first_name if profile else "",
            "last_name": profile.last_name if profile else "",
            "headline": profile.headline if profile else "",
            "school": profile.school if profile else "",
            "date_of_birth": profile.date_of_birth if profile else "",
            "gender": profile.gender if profile else "",
            "province": profile.province if profile else "",
            "tribe": tribe_label,
        },
        "links": {
            "instagram": profile.instagram_url if profile else "",
            "facebook": profile.facebook_url if profile else "",
            "linkedin": profile.linkedin_url if profile else "",
            "cv_url": profile.cv_url if profile else "",
            "cv_file_name": profile.cv_file_name if profile else "",
        },
        "expertise": {
            "primary_field": profile.primary_field if profile else "",
            "sub_fields": sub_fields,
            "selected_skills": selected_skills,
        },
        "bio": profile.bio if profile else "",
        "entries": entries_payload,
        "submissions": submissions_payload,
        "self_projects": [
            {
                "title": p.title,
                "role": p.role_text,
                "tech_stack": p.tech_stack,
                "description": p.description,
                "url": p.url,
            }
            for p in self_projects
        ],
        "self_contests": [
            {
                "title": c.title,
                "role_type": c.role_type,
                "field": c.field,
                "award": c.award,
                "year": c.year,
                "description": c.description,
            }
            for c in self_contests
        ],
        "skills": skills_payload,
        "totals": totals,
    }
