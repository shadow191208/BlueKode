"""Public routes: home page, contests list/detail, and public profiles."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db import get_db
from app.models import (
    Contest,
    ContestEntry,
    EntrySkill,
    GeneratedCV,
    PinnedItem,
    Profile,
    ProfileContest,
    ProfileProject,
    Skill,
    Submission,
    SubmissionMember,
    User,
)
from app.security import get_current_user_optional, render_template
from app.services.profile_options import TRIBE_BY_KEY, parse_json_list
from app.services.skill_stats import get_pinned_skill_evidence, get_pinned_skill_stats
from app.services.access import (
    can_view_contact,
    can_view_cv,
    can_view_public_profile,
    has_unlocked_candidate,
)

router = APIRouter()


def _contest_display_helpers(contests: list[Contest]) -> tuple[dict[str, int], list[tuple[str, int]], dict[int, int]]:
    """Compute real status counts, field counts, and days-left map for display."""
    status_counts = {"all": len(contests), "open": 0, "closed": 0}
    field_map: dict[str, int] = {}
    days_left_map: dict[int, int] = {}
    today = date.today()
    for c in contests:
        if c.status == "open":
            status_counts["open"] += 1
        elif c.status == "closed":
            status_counts["closed"] += 1
        if c.field:
            field_map[c.field] = field_map.get(c.field, 0) + 1
        if c.end_date is not None:
            days_left_map[c.id] = (c.end_date - today).days
    field_counts = sorted(field_map.items(), key=lambda kv: (-kv[1], kv[0]))
    return status_counts, field_counts, days_left_map


@router.get("/", response_class=HTMLResponse)
def home(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    all_contests = list(
        db.scalars(
            select(Contest)
            .where(Contest.status != "draft")
            .options(selectinload(Contest.organizer), selectinload(Contest.entries))
            .order_by(Contest.created_at.desc())
        ).all()
    )
    status_counts, field_counts, days_left_map = _contest_display_helpers(all_contests)
    featured_contests = all_contests[:6]
    trending_contests = sorted(
        all_contests, key=lambda c: (-len(c.entries), c.id)
    )[:3]
    upcoming_contests = sorted(
        [c for c in all_contests if c.status == "open"],
        key=lambda c: (c.end_date is None, c.end_date or date.max),
    )[:4]

    popular_skills = db.execute(
        select(Skill.name, func.count(EntrySkill.entry_id).label("cnt"))
        .join(EntrySkill, EntrySkill.skill_id == Skill.id)
        .join(ContestEntry, ContestEntry.id == EntrySkill.entry_id)
        .join(Contest, Contest.id == ContestEntry.contest_id)
        .where(Contest.status != "draft", Contest.allow_public_pin.is_(True))
        .group_by(Skill.id, Skill.name)
        .order_by(func.count(EntrySkill.entry_id).desc(), Skill.name.asc())
        .limit(6)
    ).all()

    total_entries = sum(len(c.entries) for c in all_contests)
    total_submissions = db.scalar(
        select(func.count(Submission.id))
        .join(ContestEntry, ContestEntry.id == Submission.entry_id)
        .join(Contest, Contest.id == ContestEntry.contest_id)
        .where(Contest.status != "draft", Contest.allow_public_pin.is_(True))
    ) or 0
    total_candidates = db.scalar(
        select(func.count(User.id)).where(User.role == "candidate")
    ) or 0

    return render_template(
        request,
        "home.html",
        {
            "page_title": "hustlyspace — Cuộc thi · Portfolio · Tuyển dụng",
            "active_nav": "home",
            "featured_contests": featured_contests,
            "trending_contests": trending_contests,
            "upcoming_contests": upcoming_contests,
            "status_counts": status_counts,
            "field_counts": field_counts,
            "days_left_map": days_left_map,
            "popular_skills": [row[0] for row in popular_skills],
            "stats": {
                "contests": len(all_contests),
                "entries": total_entries,
                "submissions": total_submissions,
                "candidates": total_candidates,
            },
        },
        current_user=current_user,
    )


@router.get("/contests", response_class=HTMLResponse)
def contests_list(
    request: Request,
    q: str = "",
    field: str = "",
    status: str = "",
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    all_published = list(
        db.scalars(
            select(Contest)
            .where(Contest.status != "draft")
            .options(selectinload(Contest.organizer), selectinload(Contest.entries))
            .order_by(Contest.created_at.desc())
        ).all()
    )
    status_counts, field_counts, days_left_map = _contest_display_helpers(all_published)

    contests = all_published
    if field.strip():
        contests = [c for c in contests if c.field == field.strip()]
    if status.strip() in {"open", "closed"}:
        contests = [c for c in contests if c.status == status.strip()]
    if q.strip():
        needle = q.strip().lower()
        contests = [
            c
            for c in contests
            if needle in c.title.lower()
            or needle in c.field.lower()
            or needle in (c.description or "").lower()
        ]

    all_fields = sorted({c.field for c in all_published if c.field})

    return render_template(
        request,
        "contests/list.html",
        {
            "page_title": "Danh sách cuộc thi — hustlyspace",
            "active_nav": "contests",
            "contests": contests,
            "all_fields": all_fields,
            "status_counts": status_counts,
            "field_counts": field_counts,
            "days_left_map": days_left_map,
            "q": q,
            "selected_field": field,
            "selected_status": status,
        },
        current_user=current_user,
    )


@router.get("/contests/{contest_id}", response_class=HTMLResponse)
def contest_detail(
    contest_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    contest = db.scalar(
        select(Contest)
        .where(Contest.id == contest_id)
        .options(selectinload(Contest.organizer))
    )
    if not contest:
        raise HTTPException(status_code=404, detail="Không tìm thấy cuộc thi.")
    if contest.status == "draft":
        is_owner = current_user and (
            current_user.id == contest.organizer_id or current_user.role == "admin"
        )
        if not is_owner:
            raise HTTPException(status_code=404, detail="Không tìm thấy cuộc thi.")

    entries = db.scalars(
        select(ContestEntry)
        .where(ContestEntry.contest_id == contest.id)
        .options(
            selectinload(ContestEntry.candidate),
            selectinload(ContestEntry.entry_skills).selectinload(EntrySkill.skill),
        )
        .order_by(ContestEntry.rank.asc().nullslast(), ContestEntry.score.desc())
    ).all()

    entry_ids = [e.id for e in entries]
    submissions: list[Submission] = []
    if entry_ids and contest.allow_public_pin:
        submissions = db.scalars(
            select(Submission)
            .where(Submission.entry_id.in_(entry_ids))
            .options(selectinload(Submission.members).selectinload(SubmissionMember.user))
            .order_by(Submission.created_at.desc())
        ).all()

    return render_template(
        request,
        "contests/detail.html",
        {
            "page_title": f"{contest.title} — hustlyspace",
            "active_nav": "contests",
            "contest": contest,
            "entries": entries,
            "submissions": submissions,
        },
        current_user=current_user,
    )


@router.get("/u/{candidate_id}", response_class=HTMLResponse)
def public_profile(
    candidate_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    candidate = db.get(User, candidate_id)
    if not can_view_public_profile(db, current_user, candidate):
        raise HTTPException(status_code=404, detail="Không tìm thấy trang cá nhân.")

    profile = db.get(Profile, candidate.id)
    show_contact = can_view_contact(db, current_user, candidate)
    show_cv = can_view_cv(db, current_user, candidate)

    pins = db.scalars(
        select(PinnedItem)
        .where(PinnedItem.user_id == candidate.id)
        .order_by(PinnedItem.position.asc(), PinnedItem.id.asc())
    ).all()

    pinned_items: list[dict] = []
    for p in pins:
        if p.item_type == "entry":
            entry = db.scalar(
                select(ContestEntry)
                .where(ContestEntry.id == p.item_id, ContestEntry.candidate_id == candidate.id)
                .options(
                    selectinload(ContestEntry.contest),
                    selectinload(ContestEntry.entry_skills).selectinload(EntrySkill.skill),
                )
            )
            if entry and entry.contest.allow_public_pin and entry.contest.status != "draft":
                pinned_items.append({"type": "entry", "pin": p, "item": entry})
        elif p.item_type == "submission":
            sub = db.scalar(
                select(Submission)
                .join(SubmissionMember, SubmissionMember.submission_id == Submission.id)
                .where(Submission.id == p.item_id, SubmissionMember.user_id == candidate.id)
                .options(
                    selectinload(Submission.entry).selectinload(ContestEntry.contest),
                    selectinload(Submission.members).selectinload(SubmissionMember.user),
                )
            )
            if sub and sub.entry.contest.allow_public_pin and sub.entry.contest.status != "draft":
                my_role = next(
                    (m.role_text for m in sub.members if m.user_id == candidate.id), ""
                )
                pinned_items.append({"type": "submission", "pin": p, "item": sub, "role_text": my_role})
        elif p.item_type == "contest":
            entry_exists = db.scalar(
                select(ContestEntry.id).where(
                    ContestEntry.contest_id == p.item_id,
                    ContestEntry.candidate_id == candidate.id,
                )
            )
            contest = db.get(Contest, p.item_id) if entry_exists else None
            if contest and contest.allow_public_pin and contest.status != "draft":
                pinned_items.append({"type": "contest", "pin": p, "item": contest})

    latest_cv = None
    if show_cv:
        latest_cv = db.scalar(
            select(GeneratedCV)
            .where(GeneratedCV.candidate_id == candidate.id)
            .order_by(GeneratedCV.version.desc())
            .limit(1)
        )

    is_buyer = bool(current_user and current_user.role == "recruiter")
    already_unlocked = bool(
        is_buyer and has_unlocked_candidate(db, current_user.id, candidate.id)
    )

    pinned_entries = [p for p in pinned_items if p["type"] == "entry"]
    pinned_submissions = [p for p in pinned_items if p["type"] == "submission"]
    pinned_contests = [p for p in pinned_items if p["type"] == "contest"]
    verified_count = sum(1 for p in pinned_entries if p["item"].verified)
    unique_contest_ids = {p["item"].contest_id for p in pinned_entries} | {
        p["item"].id for p in pinned_contests
    }
    top_skills = get_pinned_skill_stats(db, candidate.id)[:6]
    skill_evidences = get_pinned_skill_evidence(db, candidate.id)
    tribe_info = TRIBE_BY_KEY.get((profile.tribe or "").strip().lower()) if profile else None
    sub_fields = parse_json_list(profile.sub_fields) if profile else []
    selected_skills = parse_json_list(profile.selected_skills) if profile else []
    self_projects = db.scalars(
        select(ProfileProject)
        .where(ProfileProject.user_id == candidate.id)
        .order_by(ProfileProject.created_at.desc(), ProfileProject.id.desc())
    ).all()
    self_contests = db.scalars(
        select(ProfileContest)
        .where(ProfileContest.user_id == candidate.id)
        .order_by(ProfileContest.created_at.desc(), ProfileContest.id.desc())
    ).all()

    return render_template(
        request,
        "public/profile.html",
        {
            "page_title": f"{candidate.display_name} — Hồ sơ hustlyspace",
            "active_nav": "profile",
            "candidate": candidate,
            "profile": profile,
            "tribe_info": tribe_info,
            "sub_fields": sub_fields,
            "selected_skills": selected_skills,
            "self_projects": self_projects,
            "self_contests": self_contests,
            "pinned_items": pinned_items,
            "pinned_entries": pinned_entries,
            "pinned_submissions": pinned_submissions,
            "pinned_contests": pinned_contests,
            "profile_stats": {
                "verified_count": verified_count,
                "submission_count": len(pinned_submissions),
                "contest_count": len(unique_contest_ids),
            },
            "top_skills": top_skills,
            "skill_evidences": skill_evidences,
            "show_contact": show_contact,
            "show_cv": show_cv,
            "latest_cv": latest_cv,
            "is_buyer": is_buyer,
            "already_unlocked": already_unlocked,
        },
        current_user=current_user,
    )
