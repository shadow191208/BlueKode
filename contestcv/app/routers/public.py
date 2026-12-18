"""Public routes: home page, contests list/detail, and public profiles."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db import get_db
from app.models import (
    Contest,
    ContestEntry,
    EntrySkill,
    GeneratedCV,
    PinnedItem,
    Profile,
    Submission,
    SubmissionMember,
    User,
)
from app.security import get_current_user_optional, render_template
from app.services.access import (
    can_view_contact,
    can_view_cv,
    can_view_public_profile,
    has_unlocked_candidate,
)

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
def home(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    featured_contests = db.scalars(
        select(Contest)
        .where(Contest.status != "draft")
        .options(selectinload(Contest.organizer), selectinload(Contest.entries))
        .order_by(Contest.created_at.desc())
        .limit(4)
    ).all()
    return render_template(
        request,
        "home.html",
        {
            "page_title": "ContestCV — Cuộc thi → CV → Tuyển dụng",
            "active_nav": "home",
            "featured_contests": featured_contests,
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
    stmt = (
        select(Contest)
        .where(Contest.status != "draft")
        .options(selectinload(Contest.organizer), selectinload(Contest.entries))
    )
    if field.strip():
        stmt = stmt.where(Contest.field == field.strip())
    if status.strip() in {"open", "closed"}:
        stmt = stmt.where(Contest.status == status.strip())

    contests = db.scalars(stmt.order_by(Contest.created_at.desc())).all()
    if q.strip():
        needle = q.strip().lower()
        contests = [
            c
            for c in contests
            if needle in c.title.lower()
            or needle in c.field.lower()
            or needle in (c.description or "").lower()
        ]

    all_fields = sorted(
        {
            f
            for f in db.scalars(
                select(Contest.field).where(Contest.status != "draft").distinct()
            ).all()
            if f
        }
    )

    return render_template(
        request,
        "contests/list.html",
        {
            "page_title": "Danh sách cuộc thi — ContestCV",
            "active_nav": "contests",
            "contests": contests,
            "all_fields": all_fields,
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
            "page_title": f"{contest.title} — ContestCV",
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
            if entry and entry.contest.allow_public_pin:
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
            if sub and sub.entry.contest.allow_public_pin:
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
            if contest and contest.allow_public_pin:
                pinned_items.append({"type": "contest", "pin": p, "item": contest})

    latest_cv = None
    if show_cv:
        latest_cv = db.scalar(
            select(GeneratedCV)
            .where(GeneratedCV.candidate_id == candidate.id)
            .order_by(GeneratedCV.version.desc())
            .limit(1)
        )

    is_buyer = bool(current_user and current_user.role in {"organizer", "recruiter"})
    already_unlocked = bool(
        is_buyer and has_unlocked_candidate(db, current_user.id, candidate.id)
    )

    return render_template(
        request,
        "public/profile.html",
        {
            "page_title": f"{candidate.display_name} — Hồ sơ công khai — ContestCV",
            "active_nav": "profile",
            "candidate": candidate,
            "profile": profile,
            "pinned_items": pinned_items,
            "show_contact": show_contact,
            "show_cv": show_cv,
            "latest_cv": latest_cv,
            "is_buyer": is_buyer,
            "already_unlocked": already_unlocked,
        },
        current_user=current_user,
    )
