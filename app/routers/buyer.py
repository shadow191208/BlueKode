"""Enterprise buyer routes (recruiter): overview, paywalled talent discovery, evidence viewer,
shortlist & comparison, interview management, unlocks, and job postings."""

from __future__ import annotations

import math
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, selectinload

from app.db import get_db
from app.models import (
    INTERVIEW_STATUSES,
    SHORTLIST_STATUSES,
    Application,
    Contest,
    GeneratedCV,
    InterviewInvitation,
    JobPosting,
    JobPostingSkill,
    Plan,
    Profile,
    ShortlistEntry,
    Skill,
    Unlock,
    User,
    utcnow,
)
from app.security import flash, render_template, require_roles, verify_csrf
from app.services import access, billing as billing_service, matching, skill_stats

router = APIRouter(prefix="/buyer")

PAGE_SIZE = 6
VALID_JOB_STATUSES = {"open", "closed"}
VALID_APPLICATION_STATUSES = {"submitted", "viewed", "rejected", "accepted"}
VALID_SHORTLIST_STATUSES = set(SHORTLIST_STATUSES)
VALID_INTERVIEW_STATUSES = set(INTERVIEW_STATUSES)

SHORTLIST_STATUS_LABELS = {
    "discovered": "Đã phát hiện",
    "shortlisted": "Shortlist",
    "contacted": "Đã liên hệ",
    "interviewing": "Đang phỏng vấn",
    "hired": "Đã tuyển",
    "rejected": "Loại",
}

INTERVIEW_STATUS_LABELS = {
    "pending": "Chờ phản hồi",
    "accepted": "Đã chấp nhận",
    "declined": "Từ chối",
    "cancelled": "Đã hủy",
}


def get_recruiter_nav_context(db: Session, current_user: User) -> dict:
    """Return shared sidebar counts and subscription usage for all Recruiter Portal pages."""
    quota = billing_service.get_buyer_quota_summary(db, current_user)
    shortlist_count = (
        db.scalar(
            select(func.count(ShortlistEntry.id)).where(
                ShortlistEntry.recruiter_id == current_user.id
            )
        )
        or 0
    )
    unlocked_count = (
        db.scalar(select(func.count(Unlock.id)).where(Unlock.buyer_id == current_user.id)) or 0
    )
    pending_interviews_count = (
        db.scalar(
            select(func.count(InterviewInvitation.id)).where(
                InterviewInvitation.recruiter_id == current_user.id,
                InterviewInvitation.status == "pending",
            )
        )
        or 0
    )
    total_interviews_count = (
        db.scalar(
            select(func.count(InterviewInvitation.id)).where(
                InterviewInvitation.recruiter_id == current_user.id
            )
        )
        or 0
    )
    open_jobs_count = (
        db.scalar(
            select(func.count(JobPosting.id)).where(
                JobPosting.poster_id == current_user.id,
                JobPosting.status == "open",
            )
        )
        or 0
    )
    usage_pct = 0
    if quota["active"] and quota["quota"] > 0:
        usage_pct = min(100, round((quota["used"] / quota["quota"]) * 100))
    return {
        "quota": quota,
        "usage_pct": usage_pct,
        "nav_counts": {
            "shortlist": int(shortlist_count),
            "unlocked": int(unlocked_count),
            "pending_interviews": int(pending_interviews_count),
            "interviews": int(total_interviews_count),
            "open_jobs": int(open_jobs_count),
        },
        "shortlist_status_labels": SHORTLIST_STATUS_LABELS,
        "interview_status_labels": INTERVIEW_STATUS_LABELS,
    }


def build_recruiter_overview_context(db: Session, current_user: User) -> dict:
    """Compute real overview KPIs, recent discoveries (paywalled), shortlist, and interviews."""
    shared = get_recruiter_nav_context(db, current_user)
    can_search = access.can_search_candidates(db, current_user)

    open_to_work_total = (
        db.scalar(
            select(func.count(User.id))
            .join(Profile, Profile.user_id == User.id)
            .where(User.role == "candidate", Profile.open_to_work == True)  # noqa: E712
        )
        or 0
    )

    shortlist_entries = db.scalars(
        select(ShortlistEntry)
        .where(ShortlistEntry.recruiter_id == current_user.id)
        .options(
            selectinload(ShortlistEntry.candidate).selectinload(User.profile),
            selectinload(ShortlistEntry.job_posting),
        )
        .order_by(ShortlistEntry.updated_at.desc())
        .limit(5)
    ).all()

    pending_invitations = db.scalars(
        select(InterviewInvitation)
        .where(
            InterviewInvitation.recruiter_id == current_user.id,
            InterviewInvitation.status == "pending",
        )
        .options(selectinload(InterviewInvitation.candidate))
        .order_by(InterviewInvitation.created_at.desc())
        .limit(5)
    ).all()

    recent_jobs = db.scalars(
        select(JobPosting)
        .where(JobPosting.poster_id == current_user.id)
        .options(selectinload(JobPosting.applications))
        .order_by(JobPosting.created_at.desc())
        .limit(4)
    ).all()

    # Recent candidate discoveries — strictly gated by paywall so zero candidate data leaks
    recent_discoveries: list[dict] = []
    if can_search:
        cands = db.scalars(
            select(User)
            .join(Profile, Profile.user_id == User.id)
            .where(User.role == "candidate", Profile.open_to_work == True)  # noqa: E712
            .options(selectinload(User.profile))
            .order_by(Profile.updated_at.desc())
            .limit(4)
        ).all()
        unlocked_ids = set(
            db.scalars(select(Unlock.candidate_id).where(Unlock.buyer_id == current_user.id)).all()
        )
        shortlisted_ids = set(
            db.scalars(
                select(ShortlistEntry.candidate_id).where(
                    ShortlistEntry.recruiter_id == current_user.id
                )
            ).all()
        )
        for cand in cands:
            c_skills = skill_stats.get_pinned_skill_stats(db, cand.id)
            c_totals = skill_stats.get_pinned_totals(db, cand.id)
            c_subs = skill_stats.get_pinned_submissions(db, cand.id)
            recent_discoveries.append(
                {
                    "id": cand.id,
                    "display_name": cand.display_name,
                    "headline": cand.profile.headline if cand.profile else "",
                    "skills": c_skills[:3],
                    "totals": c_totals,
                    "projects_count": len(c_subs),
                    "featured_project": c_subs[0] if c_subs else None,
                    "unlocked": cand.id in unlocked_ids,
                    "shortlisted": cand.id in shortlisted_ids,
                }
            )

    kpis = {
        "discovered": int(open_to_work_total),
        "shortlisted": shared["nav_counts"]["shortlist"],
        "contacted": shared["nav_counts"]["unlocked"],
        "interviews": shared["nav_counts"]["interviews"],
        "pending_interviews": shared["nav_counts"]["pending_interviews"],
    }

    return {
        **shared,
        "page_title": "Tổng quan Nhà tuyển dụng — BlueKode Recruiter Portal",
        "active_nav": "dashboard",
        "portal_section": "overview",
        "can_search": can_search,
        "kpis": kpis,
        "shortlist_entries": shortlist_entries,
        "pending_invitations": pending_invitations,
        "recent_discoveries": recent_discoveries,
        "recent_jobs": recent_jobs,
    }


@router.get("/overview", response_class=HTMLResponse)
def recruiter_overview(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
):
    ctx = build_recruiter_overview_context(db, current_user)
    return render_template(request, "buyer/overview.html", ctx, current_user=current_user)


@router.get("/search", response_class=HTMLResponse)
def search_candidates(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
    q: str = "",
    skill_mode: str = "and",
    field: str = "",
    min_contests: str = "",
    verified_only: str = "",
    award_filter: str = "",
    has_github: str = "",
    has_project: str = "",
    has_demo: str = "",
    job_id: str = "",
    sort: str = "skill_level",
    page: int = 1,
):
    shared = get_recruiter_nav_context(db, current_user)

    # Strict server-side paywall: return ZERO candidate data without active subscription
    if not access.can_search_candidates(db, current_user):
        plans = db.scalars(
            select(Plan).where(Plan.is_active == True).order_by(Plan.price_vnd.asc())  # noqa: E712
        ).all()
        return render_template(
            request,
            "buyer/upgrade_required.html",
            {
                **shared,
                "page_title": "Nâng cấp để tìm hồ sơ — hustlyspace",
                "active_nav": "buyer_search",
                "portal_section": "discover",
                "plans": plans,
            },
            current_user=current_user,
        )

    # Parse multi-select skill_ids and per-skill min levels from query params
    raw_skill_ids = request.query_params.getlist("skill_ids")
    selected_skill_ids: list[int] = []
    skill_min_levels: dict[int, int] = {}
    for raw_sid in raw_skill_ids:
        try:
            sid = int(raw_sid)
        except ValueError:
            continue
        if sid not in selected_skill_ids:
            selected_skill_ids.append(sid)
        raw_min = request.query_params.get(f"min_level_{sid}", "").strip()
        try:
            min_lvl = max(0, min(100, int(raw_min))) if raw_min else 0
        except ValueError:
            min_lvl = 0
        skill_min_levels[sid] = min_lvl

    mode = "or" if skill_mode.strip().lower() == "or" else "and"
    q_clean = q.strip()
    q_lower = q_clean.lower()
    field_clean = field.strip()
    try:
        min_contests_val = max(0, int(min_contests.strip())) if min_contests.strip() else 0
    except ValueError:
        min_contests_val = 0
    verified_flag = verified_only == "1"
    award_clean = award_filter.strip().lower()
    has_github_flag = has_github == "1"
    has_project_flag = has_project == "1"
    has_demo_flag = has_demo == "1"

    # Optional real job-matching reference (only recruiter's own job postings)
    own_jobs = db.scalars(
        select(JobPosting)
        .where(JobPosting.poster_id == current_user.id)
        .options(selectinload(JobPosting.required_skills).selectinload(JobPostingSkill.skill))
        .order_by(JobPosting.created_at.desc())
    ).all()
    selected_job: JobPosting | None = None
    selected_job_id_int: int | None = None
    if job_id.strip():
        try:
            jid = int(job_id.strip())
            selected_job = next((j for j in own_jobs if j.id == jid), None)
            if selected_job:
                selected_job_id_int = selected_job.id
        except ValueError:
            pass
    job_req_pairs = (
        [(rs.skill.name, int(rs.min_level)) for rs in selected_job.required_skills]
        if selected_job
        else []
    )

    # Always filter strictly to open_to_work candidates
    candidates = db.scalars(
        select(User)
        .join(Profile, Profile.user_id == User.id)
        .where(User.role == "candidate", Profile.open_to_work == True)  # noqa: E712
        .options(selectinload(User.profile))
    ).all()

    unlocked_ids = set(
        db.scalars(select(Unlock.candidate_id).where(Unlock.buyer_id == current_user.id)).all()
    )
    shortlist_rows = db.scalars(
        select(ShortlistEntry).where(ShortlistEntry.recruiter_id == current_user.id)
    ).all()
    shortlist_by_cand = {s.candidate_id: s for s in shortlist_rows}

    matched_rows: list[dict] = []
    for cand in candidates:
        c_entries = skill_stats.get_pinned_entry_stats(db, cand.id)
        c_skills = skill_stats.get_pinned_skill_stats(db, cand.id)
        c_totals = skill_stats.get_pinned_totals(db, cand.id)
        c_subs = skill_stats.get_pinned_submissions(db, cand.id)

        skill_level_map = {s["skill_id"]: s["level"] for s in c_skills}
        skill_name_map = {s["name"]: int(s["level"]) for s in c_skills}
        cand_has_github = any(s["is_github"] for s in c_subs)
        cand_has_demo = any(s["has_demo"] for s in c_subs)
        cand_has_project = len(c_subs) > 0

        # Filter by public keyword (display_name, headline, skills, contests, pinned submissions)
        if q_lower:
            haystack_parts = [
                cand.display_name.lower(),
                (cand.profile.headline if cand.profile else "").lower(),
                " ".join(s["name"].lower() for s in c_skills),
                " ".join(f"{e['contest'].lower()} {e['field'].lower()}" for e in c_entries),
                " ".join(f"{sub['title'].lower()} {sub['description'].lower()}" for sub in c_subs),
            ]
            if not any(q_lower in part for part in haystack_parts):
                continue

        # Filter by skills (AND / OR) + per-skill min_level
        if selected_skill_ids:
            checks = [
                skill_level_map.get(sid, -1) >= skill_min_levels.get(sid, 0)
                for sid in selected_skill_ids
            ]
            if mode == "and" and not all(checks):
                continue
            if mode == "or" and not any(checks):
                continue

        # Filter by contest field
        if field_clean:
            if not any(e["field"].lower() == field_clean.lower() for e in c_entries):
                continue

        # Filter by minimum pinned contests
        if min_contests_val > 0 and c_totals["contests"] < min_contests_val:
            continue

        # Filter by verified pinned entries
        if verified_flag and c_totals["verified_entries"] == 0:
            continue

        # Filter by awards
        if award_clean == "yes" and c_totals["awards"] == 0:
            continue
        if award_clean == "no" and c_totals["awards"] > 0:
            continue

        # Filter by evidence indicators
        if has_github_flag and not cand_has_github:
            continue
        if has_project_flag and not cand_has_project:
            continue
        if has_demo_flag and not cand_has_demo:
            continue

        best_top_percent = min(
            (e["top_percent"] for e in c_entries if e["top_percent"] is not None),
            default=999,
        )
        if selected_skill_ids:
            relevant_levels = [skill_level_map.get(sid, 0) for sid in selected_skill_ids]
            sort_skill_score = sum(relevant_levels) / len(relevant_levels)
        else:
            sort_skill_score = max((s["level"] for s in c_skills), default=0)

        # Real match score ONLY when a job posting is selected
        match_score: float | None = None
        if selected_job and job_req_pairs:
            match_score = matching.calculate_match(skill_name_map, job_req_pairs)["score_percent"]

        top_award = next((e["award"] for e in c_entries if e["award"]), "")
        sl = shortlist_by_cand.get(cand.id)

        # Public data ONLY — never include contact_email, contact_phone, or school here
        matched_rows.append(
            {
                "id": cand.id,
                "display_name": cand.display_name,
                "headline": cand.profile.headline if cand.profile else "",
                "updated_at": cand.profile.updated_at if cand.profile else cand.created_at,
                "skills": c_skills,
                "totals": c_totals,
                "projects_count": len(c_subs),
                "featured_project": c_subs[0] if c_subs else None,
                "has_github": cand_has_github,
                "has_demo": cand_has_demo,
                "top_award": top_award,
                "best_top_percent": best_top_percent if best_top_percent < 999 else None,
                "sort_skill_score": sort_skill_score,
                "match_score": match_score,
                "unlocked": cand.id in unlocked_ids,
                "shortlist": sl,
            }
        )

    # Sort
    sort_clean = sort.strip().lower()
    if sort_clean == "match_score" and selected_job:
        matched_rows.sort(
            key=lambda r: (
                r["match_score"] if r["match_score"] is not None else -1,
                r["sort_skill_score"],
            ),
            reverse=True,
        )
    elif sort_clean == "top_percent":
        matched_rows.sort(
            key=lambda r: (
                r["best_top_percent"] if r["best_top_percent"] is not None else 999,
                -r["sort_skill_score"],
            )
        )
    elif sort_clean == "projects":
        matched_rows.sort(
            key=lambda r: (r["projects_count"], r["totals"]["verified_entries"], r["sort_skill_score"]),
            reverse=True,
        )
    elif sort_clean == "updated":
        matched_rows.sort(key=lambda r: r["updated_at"], reverse=True)
    else:
        sort_clean = "skill_level"
        matched_rows.sort(
            key=lambda r: (
                r["sort_skill_score"],
                r["totals"]["verified_entries"],
                r["totals"]["contests"],
            ),
            reverse=True,
        )

    total_count = len(matched_rows)
    total_pages = max(1, math.ceil(total_count / PAGE_SIZE))
    current_page = max(1, min(page, total_pages))
    start = (current_page - 1) * PAGE_SIZE
    page_items = matched_rows[start : start + PAGE_SIZE]

    all_skills = db.scalars(select(Skill).order_by(Skill.name.asc())).all()
    all_fields = sorted(
        {
            f
            for f in db.scalars(
                select(Contest.field).where(Contest.status != "draft").distinct()
            ).all()
            if f
        }
    )

    def _build_page_url(page_num: int) -> str:
        pairs: list[tuple[str, str]] = [
            ("q", q_clean),
            ("skill_mode", mode),
            ("field", field_clean),
            ("min_contests", min_contests),
            ("verified_only", "1" if verified_flag else ""),
            ("award_filter", award_clean),
            ("has_github", "1" if has_github_flag else ""),
            ("has_project", "1" if has_project_flag else ""),
            ("has_demo", "1" if has_demo_flag else ""),
            ("job_id", str(selected_job_id_int) if selected_job_id_int else ""),
            ("sort", sort_clean),
            ("page", str(page_num)),
        ]
        for sid in selected_skill_ids:
            pairs.append(("skill_ids", str(sid)))
            pairs.append((f"min_level_{sid}", str(skill_min_levels.get(sid, ""))))
        return "/buyer/search?" + urlencode(pairs)

    page_urls = {p: _build_page_url(p) for p in range(1, total_pages + 1)}

    active_filter_count = sum(
        [
            bool(q_clean),
            bool(selected_skill_ids),
            bool(field_clean),
            min_contests_val > 0,
            verified_flag,
            bool(award_clean),
            has_github_flag,
            has_project_flag,
            has_demo_flag,
            selected_job is not None,
        ]
    )

    return render_template(
        request,
        "buyer/search.html",
        {
            **shared,
            "page_title": "Khám phá nhân tài — BlueKode Recruiter Portal",
            "active_nav": "buyer_search",
            "portal_section": "discover",
            "q": q_clean,
            "unlocked_count": len(unlocked_ids),
            "results": page_items,
            "total_count": total_count,
            "page": current_page,
            "total_pages": total_pages,
            "page_urls": page_urls,
            "all_skills": all_skills,
            "all_fields": all_fields,
            "own_jobs": own_jobs,
            "selected_job": selected_job,
            "selected_job_id": selected_job_id_int,
            "selected_skill_ids": set(selected_skill_ids),
            "skill_min_levels": skill_min_levels,
            "skill_mode": mode,
            "selected_field": field_clean,
            "min_contests": min_contests,
            "verified_only": verified_flag,
            "award_filter": award_clean,
            "has_github": has_github_flag,
            "has_project": has_project_flag,
            "has_demo": has_demo_flag,
            "active_filter_count": active_filter_count,
            "sort": sort_clean,
        },
        current_user=current_user,
    )


@router.get("/candidates/{candidate_id}", response_class=HTMLResponse)
def candidate_evidence_viewer(
    candidate_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
):
    """Recruiter Candidate Profile & Evidence Viewer (Skill -> Project/Contest -> Evidence)."""
    candidate = db.get(User, candidate_id)
    if not access.can_view_public_profile(db, current_user, candidate):
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ ứng viên.")

    profile = db.get(Profile, candidate.id)
    show_contact = access.can_view_contact(db, current_user, candidate)
    show_cv = access.can_view_cv(db, current_user, candidate)
    already_unlocked = access.has_unlocked_candidate(db, current_user.id, candidate.id)

    entries = skill_stats.get_pinned_entry_stats(db, candidate.id)
    submissions = skill_stats.get_pinned_submissions(db, candidate.id)
    skill_evidences = skill_stats.get_pinned_skill_evidence(db, candidate.id)
    totals = skill_stats.get_pinned_totals(db, candidate.id)

    latest_cv = None
    if show_cv:
        latest_cv = db.scalar(
            select(GeneratedCV)
            .where(GeneratedCV.candidate_id == candidate.id)
            .order_by(GeneratedCV.version.desc())
            .limit(1)
        )

    shortlist_entry = db.scalar(
        select(ShortlistEntry)
        .where(
            ShortlistEntry.recruiter_id == current_user.id,
            ShortlistEntry.candidate_id == candidate.id,
        )
        .options(selectinload(ShortlistEntry.job_posting))
    )
    invitations = db.scalars(
        select(InterviewInvitation)
        .where(
            InterviewInvitation.recruiter_id == current_user.id,
            InterviewInvitation.candidate_id == candidate.id,
        )
        .order_by(InterviewInvitation.created_at.desc())
    ).all()
    own_jobs = db.scalars(
        select(JobPosting)
        .where(JobPosting.poster_id == current_user.id)
        .order_by(JobPosting.created_at.desc())
    ).all()

    shared = get_recruiter_nav_context(db, current_user)
    return render_template(
        request,
        "buyer/candidate_detail.html",
        {
            **shared,
            "page_title": f"{candidate.display_name} — Evidence Viewer · BlueKode",
            "active_nav": "buyer_search",
            "portal_section": "discover",
            "candidate": candidate,
            "profile": profile,
            "entries": entries,
            "submissions": submissions,
            "skill_evidences": skill_evidences,
            "totals": totals,
            "show_contact": show_contact,
            "show_cv": show_cv,
            "already_unlocked": already_unlocked,
            "latest_cv": latest_cv,
            "shortlist_entry": shortlist_entry,
            "invitations": invitations,
            "own_jobs": own_jobs,
            "shortlist_statuses": SHORTLIST_STATUSES,
        },
        current_user=current_user,
    )


@router.get("/shortlist", response_class=HTMLResponse)
def shortlist_page(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
    status: str = "",
    job_id: str = "",
    q: str = "",
):
    shared = get_recruiter_nav_context(db, current_user)
    status_clean = status.strip().lower()
    q_clean = q.strip()
    q_lower = q_clean.lower()

    all_entries = db.scalars(
        select(ShortlistEntry)
        .where(ShortlistEntry.recruiter_id == current_user.id)
        .options(
            selectinload(ShortlistEntry.candidate).selectinload(User.profile),
            selectinload(ShortlistEntry.job_posting),
        )
        .order_by(ShortlistEntry.updated_at.desc())
    ).all()

    status_counts = {st: 0 for st in SHORTLIST_STATUSES}
    for e in all_entries:
        if e.status in status_counts:
            status_counts[e.status] += 1

    unlocked_ids = set(
        db.scalars(select(Unlock.candidate_id).where(Unlock.buyer_id == current_user.id)).all()
    )
    own_jobs = db.scalars(
        select(JobPosting)
        .where(JobPosting.poster_id == current_user.id)
        .order_by(JobPosting.created_at.desc())
    ).all()

    selected_job_id_int: int | None = None
    if job_id.strip():
        try:
            selected_job_id_int = int(job_id.strip())
        except ValueError:
            pass

    items: list[dict] = []
    for entry in all_entries:
        if status_clean in VALID_SHORTLIST_STATUSES and entry.status != status_clean:
            continue
        if selected_job_id_int is not None and entry.job_posting_id != selected_job_id_int:
            continue
        cand = entry.candidate
        if q_lower:
            hay = " ".join(
                [
                    cand.display_name.lower(),
                    (cand.profile.headline if cand.profile else "").lower(),
                    entry.role_label.lower(),
                    entry.notes.lower(),
                ]
            )
            if q_lower not in hay:
                continue

        c_skills = skill_stats.get_pinned_skill_stats(db, cand.id)
        c_totals = skill_stats.get_pinned_totals(db, cand.id)
        c_subs = skill_stats.get_pinned_submissions(db, cand.id)
        items.append(
            {
                "entry": entry,
                "candidate": cand,
                "profile": cand.profile,
                "skills": c_skills[:4],
                "totals": c_totals,
                "projects_count": len(c_subs),
                "has_github": any(s["is_github"] for s in c_subs),
                "unlocked": cand.id in unlocked_ids,
            }
        )

    return render_template(
        request,
        "buyer/shortlist.html",
        {
            **shared,
            "page_title": "Quản lý Shortlist — BlueKode Recruiter Portal",
            "active_nav": "buyer_shortlist",
            "portal_section": "shortlist",
            "items": items,
            "total_saved": len(all_entries),
            "status_counts": status_counts,
            "selected_status": status_clean,
            "selected_job_id": selected_job_id_int,
            "q": q_clean,
            "own_jobs": own_jobs,
            "shortlist_statuses": SHORTLIST_STATUSES,
        },
        current_user=current_user,
    )


@router.post("/shortlist/toggle/{candidate_id}")
def toggle_shortlist(
    candidate_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
    csrf_token: str = Form(""),
    next_url: str = Form("/buyer/search"),
):
    verify_csrf(request, csrf_token)
    candidate = db.get(User, candidate_id)
    if not candidate or candidate.role != "candidate":
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ ứng viên.")

    existing = db.scalar(
        select(ShortlistEntry).where(
            ShortlistEntry.recruiter_id == current_user.id,
            ShortlistEntry.candidate_id == candidate.id,
        )
    )
    if existing:
        db.delete(existing)
        db.commit()
        flash(request, f"Đã bỏ lưu {candidate.display_name} khỏi Shortlist.", "info")
    else:
        db.add(
            ShortlistEntry(
                recruiter_id=current_user.id,
                candidate_id=candidate.id,
                status="shortlisted",
            )
        )
        db.commit()
        flash(request, f"Đã lưu {candidate.display_name} vào Shortlist.", "success")

    safe_target = next_url if next_url.startswith("/") and not next_url.startswith("//") else "/buyer/shortlist"
    return RedirectResponse(safe_target, status_code=303)


@router.post("/shortlist/save/{candidate_id}")
def save_shortlist_details(
    candidate_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
    csrf_token: str = Form(""),
    status: str = Form("shortlisted"),
    job_posting_id: str = Form(""),
    role_label: str = Form(""),
    notes: str = Form(""),
    next_url: str = Form("/buyer/shortlist"),
):
    verify_csrf(request, csrf_token)
    candidate = db.get(User, candidate_id)
    if not candidate or candidate.role != "candidate":
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ ứng viên.")

    status_clean = status.strip().lower()
    if status_clean not in VALID_SHORTLIST_STATUSES:
        flash(request, "Trạng thái pipeline không hợp lệ.", "error")
        return RedirectResponse("/buyer/shortlist", status_code=303)

    jp_id: int | None = None
    if job_posting_id.strip():
        try:
            jid = int(job_posting_id.strip())
            jp = db.scalar(
                select(JobPosting).where(
                    JobPosting.id == jid, JobPosting.poster_id == current_user.id
                )
            )
            if jp:
                jp_id = jp.id
        except ValueError:
            pass

    entry = db.scalar(
        select(ShortlistEntry).where(
            ShortlistEntry.recruiter_id == current_user.id,
            ShortlistEntry.candidate_id == candidate.id,
        )
    )
    if not entry:
        entry = ShortlistEntry(
            recruiter_id=current_user.id,
            candidate_id=candidate.id,
        )
        db.add(entry)

    entry.status = status_clean
    entry.job_posting_id = jp_id
    entry.role_label = role_label.strip()[:120]
    entry.notes = notes.strip()
    entry.updated_at = utcnow()
    db.commit()

    flash(
        request,
        f"Đã cập nhật Shortlist cho {candidate.display_name} ({SHORTLIST_STATUS_LABELS[status_clean]}).",
        "success",
    )
    safe_target = next_url if next_url.startswith("/") and not next_url.startswith("//") else "/buyer/shortlist"
    return RedirectResponse(safe_target, status_code=303)


@router.post("/shortlist/{entry_id}/remove")
def remove_shortlist_entry(
    entry_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
    csrf_token: str = Form(""),
):
    verify_csrf(request, csrf_token)
    entry = db.scalar(
        select(ShortlistEntry).where(
            ShortlistEntry.id == entry_id,
            ShortlistEntry.recruiter_id == current_user.id,
        )
    )
    if not entry:
        raise HTTPException(status_code=404, detail="Không tìm thấy mục Shortlist.")
    db.delete(entry)
    db.commit()
    flash(request, "Đã xóa ứng viên khỏi Shortlist.", "info")
    return RedirectResponse("/buyer/shortlist", status_code=303)


@router.get("/compare", response_class=HTMLResponse)
def compare_candidates(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
):
    shared = get_recruiter_nav_context(db, current_user)
    raw_ids = request.query_params.getlist("ids")
    candidate_ids: list[int] = []
    for raw in raw_ids:
        try:
            cid = int(raw)
        except ValueError:
            continue
        if cid not in candidate_ids:
            candidate_ids.append(cid)
        if len(candidate_ids) >= 4:
            break

    # Fallback: if no ids passed, take up to 3 from recruiter's shortlist
    if not candidate_ids:
        candidate_ids = list(
            db.scalars(
                select(ShortlistEntry.candidate_id)
                .where(ShortlistEntry.recruiter_id == current_user.id)
                .order_by(ShortlistEntry.updated_at.desc())
                .limit(3)
            ).all()
        )

    unlocked_ids = set(
        db.scalars(select(Unlock.candidate_id).where(Unlock.buyer_id == current_user.id)).all()
    )
    sl_map = {
        s.candidate_id: s
        for s in db.scalars(
            select(ShortlistEntry).where(ShortlistEntry.recruiter_id == current_user.id)
        ).all()
    }

    compared: list[dict] = []
    all_skill_names: set[str] = set()
    for cid in candidate_ids:
        cand = db.get(User, cid)
        if not access.can_view_public_profile(db, current_user, cand):
            continue
        profile = db.get(Profile, cand.id)
        c_skills = skill_stats.get_pinned_skill_stats(db, cand.id)
        c_entries = skill_stats.get_pinned_entry_stats(db, cand.id)
        c_totals = skill_stats.get_pinned_totals(db, cand.id)
        c_subs = skill_stats.get_pinned_submissions(db, cand.id)
        skill_map = {s["name"]: s["level"] for s in c_skills}
        all_skill_names.update(skill_map.keys())
        best_top = min(
            (e["top_percent"] for e in c_entries if e["top_percent"] is not None),
            default=None,
        )
        can_see = access.can_view_contact(db, current_user, cand)
        compared.append(
            {
                "id": cand.id,
                "display_name": cand.display_name,
                "headline": profile.headline if profile else "",
                "open_to_work": bool(profile and profile.open_to_work),
                "school": profile.school if (can_see and profile) else None,
                "unlocked": cand.id in unlocked_ids,
                "shortlist": sl_map.get(cand.id),
                "totals": c_totals,
                "projects_count": len(c_subs),
                "has_github": any(s["is_github"] for s in c_subs),
                "has_demo": any(s["has_demo"] for s in c_subs),
                "best_top_percent": best_top,
                "skill_map": skill_map,
                "submissions": c_subs[:2],
            }
        )

    sorted_skills = sorted(all_skill_names)
    skill_max: dict[str, int] = {}
    for sk_name in sorted_skills:
        skill_max[sk_name] = max((c["skill_map"].get(sk_name, 0) for c in compared), default=0)

    return render_template(
        request,
        "buyer/compare.html",
        {
            **shared,
            "page_title": "So sánh ứng viên — BlueKode Recruiter Portal",
            "active_nav": "buyer_shortlist",
            "portal_section": "shortlist",
            "compared": compared,
            "sorted_skills": sorted_skills,
            "skill_max": skill_max,
        },
        current_user=current_user,
    )


@router.get("/interviews", response_class=HTMLResponse)
def interviews_page(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
    status: str = "",
):
    shared = get_recruiter_nav_context(db, current_user)
    status_clean = status.strip().lower()

    all_invitations = db.scalars(
        select(InterviewInvitation)
        .where(InterviewInvitation.recruiter_id == current_user.id)
        .options(
            selectinload(InterviewInvitation.candidate).selectinload(User.profile),
            selectinload(InterviewInvitation.job_posting),
        )
        .order_by(InterviewInvitation.created_at.desc())
    ).all()

    status_counts = {st: 0 for st in INTERVIEW_STATUSES}
    for inv in all_invitations:
        if inv.status in status_counts:
            status_counts[inv.status] += 1

    filtered = [
        inv
        for inv in all_invitations
        if (not status_clean or status_clean not in VALID_INTERVIEW_STATUSES or inv.status == status_clean)
    ]

    # Candidates selectable in Send Invitation modal: shortlisted + unlocked (respecting paywall!)
    eligible_ids = set(
        db.scalars(
            select(ShortlistEntry.candidate_id).where(
                ShortlistEntry.recruiter_id == current_user.id
            )
        ).all()
    ) | set(
        db.scalars(select(Unlock.candidate_id).where(Unlock.buyer_id == current_user.id)).all()
    )
    if access.can_search_candidates(db, current_user):
        eligible_ids |= set(
            db.scalars(
                select(User.id)
                .join(Profile, Profile.user_id == User.id)
                .where(User.role == "candidate", Profile.open_to_work == True)  # noqa: E712
            ).all()
        )
    selectable_candidates = (
        db.scalars(
            select(User)
            .where(User.id.in_(eligible_ids), User.role == "candidate")
            .order_by(User.display_name.asc())
        ).all()
        if eligible_ids
        else []
    )
    own_jobs = db.scalars(
        select(JobPosting)
        .where(JobPosting.poster_id == current_user.id)
        .order_by(JobPosting.created_at.desc())
    ).all()

    return render_template(
        request,
        "buyer/interviews.html",
        {
            **shared,
            "page_title": "Quản lý phỏng vấn — BlueKode Recruiter Portal",
            "active_nav": "buyer_interviews",
            "portal_section": "interviews",
            "invitations": filtered,
            "total_invitations": len(all_invitations),
            "status_counts": status_counts,
            "selected_status": status_clean,
            "selectable_candidates": selectable_candidates,
            "own_jobs": own_jobs,
            "interview_statuses": INTERVIEW_STATUSES,
        },
        current_user=current_user,
    )


@router.post("/interviews")
def create_interview_invitation(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
    csrf_token: str = Form(""),
    candidate_id: int = Form(...),
    job_posting_id: str = Form(""),
    job_position: str = Form(""),
    proposed_date: str = Form(""),
    message: str = Form(""),
    next_url: str = Form("/buyer/interviews"),
):
    verify_csrf(request, csrf_token)
    candidate = db.get(User, candidate_id)
    if not candidate or candidate.role != "candidate":
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ ứng viên.")

    profile = db.get(Profile, candidate.id)
    if not profile or not profile.open_to_work:
        flash(
            request,
            "Không thể gửi lời mời vì ứng viên hiện chưa bật trạng thái Open to Work.",
            "error",
        )
        return RedirectResponse("/buyer/interviews", status_code=303)

    jp_id: int | None = None
    pos_clean = job_position.strip()
    if job_posting_id.strip():
        try:
            jid = int(job_posting_id.strip())
            jp = db.scalar(
                select(JobPosting).where(
                    JobPosting.id == jid, JobPosting.poster_id == current_user.id
                )
            )
            if jp:
                jp_id = jp.id
                if not pos_clean:
                    pos_clean = jp.title
        except ValueError:
            pass

    if not pos_clean:
        flash(request, "Vui lòng nhập hoặc chọn vị trí phỏng vấn.", "error")
        return RedirectResponse("/buyer/interviews", status_code=303)

    inv = InterviewInvitation(
        recruiter_id=current_user.id,
        candidate_id=candidate.id,
        job_posting_id=jp_id,
        job_position=pos_clean[:200],
        proposed_date=proposed_date.strip()[:60],
        message=message.strip(),
        status="pending",
    )
    db.add(inv)

    # Also ensure candidate is tracked in recruiter's shortlist as 'interviewing' if already saved
    sl = db.scalar(
        select(ShortlistEntry).where(
            ShortlistEntry.recruiter_id == current_user.id,
            ShortlistEntry.candidate_id == candidate.id,
        )
    )
    if sl and sl.status in {"discovered", "shortlisted", "contacted"}:
        sl.status = "interviewing"
        sl.updated_at = utcnow()

    db.commit()
    flash(request, f"Đã gửi lời mời phỏng vấn tới {candidate.display_name}.", "success")
    safe_target = next_url if next_url.startswith("/") and not next_url.startswith("//") else "/buyer/interviews"
    return RedirectResponse(safe_target, status_code=303)


@router.post("/interviews/{invitation_id}/status")
def update_interview_status(
    invitation_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
    csrf_token: str = Form(""),
    status: str = Form("cancelled"),
):
    verify_csrf(request, csrf_token)
    inv = db.scalar(
        select(InterviewInvitation).where(
            InterviewInvitation.id == invitation_id,
            InterviewInvitation.recruiter_id == current_user.id,
        )
    )
    if not inv:
        raise HTTPException(status_code=404, detail="Không tìm thấy lời mời phỏng vấn.")

    status_clean = status.strip().lower()
    if status_clean not in VALID_INTERVIEW_STATUSES:
        flash(request, "Trạng thái lời mời không hợp lệ.", "error")
        return RedirectResponse("/buyer/interviews", status_code=303)

    inv.status = status_clean
    inv.updated_at = utcnow()
    db.commit()
    flash(
        request,
        f"Đã cập nhật lời mời phỏng vấn thành '{INTERVIEW_STATUS_LABELS[status_clean]}'.",
        "success",
    )
    return RedirectResponse("/buyer/interviews", status_code=303)


@router.post("/unlock/{candidate_id}", response_class=HTMLResponse)
def unlock_candidate_route(
    candidate_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
    csrf_token: str = Form(""),
):
    verify_csrf(request, csrf_token)
    ok, msg, _unlock = billing_service.unlock_candidate(db, current_user, candidate_id)
    if not ok:
        flash(request, msg, "error")
        plans = db.scalars(
            select(Plan).where(Plan.is_active == True).order_by(Plan.price_vnd.asc())  # noqa: E712
        ).all()
        shared = get_recruiter_nav_context(db, current_user)
        return render_template(
            request,
            "buyer/upgrade_required.html",
            {
                **shared,
                "page_title": "Không thể mở khóa hồ sơ — hustlyspace",
                "active_nav": "buyer_search",
                "portal_section": "discover",
                "plans": plans,
                "error_reason": msg,
            },
            status_code=403,
            current_user=current_user,
        )

    # Update shortlist status to contacted if currently discovered/shortlisted
    sl = db.scalar(
        select(ShortlistEntry).where(
            ShortlistEntry.recruiter_id == current_user.id,
            ShortlistEntry.candidate_id == candidate_id,
        )
    )
    if sl and sl.status in {"discovered", "shortlisted"}:
        sl.status = "contacted"
        sl.updated_at = utcnow()
        db.commit()

    flash(request, msg, "success")
    return RedirectResponse(f"/buyer/unlocked/{candidate_id}", status_code=303)


@router.get("/unlocked", response_class=HTMLResponse)
def unlocked_list(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
):
    unlocks = db.scalars(
        select(Unlock)
        .where(Unlock.buyer_id == current_user.id)
        .options(selectinload(Unlock.candidate).selectinload(User.profile))
        .order_by(Unlock.created_at.desc())
    ).all()
    shared = get_recruiter_nav_context(db, current_user)
    return render_template(
        request,
        "buyer/unlocked_list.html",
        {
            **shared,
            "page_title": "Hồ sơ đã mở khóa — BlueKode Recruiter Portal",
            "active_nav": "buyer_unlocked",
            "portal_section": "unlocked",
            "unlocks": unlocks,
        },
        current_user=current_user,
    )


@router.get("/unlocked/{candidate_id}", response_class=HTMLResponse)
def unlocked_detail(
    candidate_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
):
    candidate = db.get(User, candidate_id)
    if not candidate or candidate.role != "candidate":
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ sinh viên.")

    if not access.can_view_contact(db, current_user, candidate):
        raise HTTPException(
            status_code=403,
            detail="Bạn chưa mở khóa hồ sơ này hoặc ứng viên đã tắt trạng thái Open to Work.",
        )

    profile = db.get(Profile, candidate.id)
    latest_cv = db.scalar(
        select(GeneratedCV)
        .where(GeneratedCV.candidate_id == candidate.id)
        .order_by(GeneratedCV.version.desc())
        .limit(1)
    )
    unlock_row = db.scalar(
        select(Unlock).where(
            Unlock.buyer_id == current_user.id, Unlock.candidate_id == candidate.id
        )
    )
    own_jobs = db.scalars(
        select(JobPosting)
        .where(JobPosting.poster_id == current_user.id)
        .order_by(JobPosting.created_at.desc())
    ).all()
    shared = get_recruiter_nav_context(db, current_user)

    return render_template(
        request,
        "buyer/unlocked_detail.html",
        {
            **shared,
            "page_title": f"Hồ sơ đã mở khóa: {candidate.display_name} — BlueKode",
            "active_nav": "buyer_unlocked",
            "portal_section": "unlocked",
            "candidate": candidate,
            "profile": profile,
            "latest_cv": latest_cv,
            "unlock_row": unlock_row,
            "own_jobs": own_jobs,
        },
        current_user=current_user,
    )


def _extract_job_skill_requirements(request_form) -> list[tuple[int, int]]:
    """Extract (skill_id, min_level) pairs from submitted job posting form data."""
    raw_ids = request_form.getlist("skill_ids")
    seen: set[int] = set()
    pairs: list[tuple[int, int]] = []
    for raw_id in raw_ids:
        try:
            sid = int(raw_id)
        except ValueError:
            continue
        if sid in seen:
            continue
        seen.add(sid)
        raw_lvl = str(request_form.get(f"min_level_{sid}", "50")).strip()
        try:
            lvl = max(1, min(100, int(raw_lvl))) if raw_lvl else 50
        except ValueError:
            lvl = 50
        pairs.append((sid, lvl))
    return pairs


def _get_owned_job(db: Session, posting_id: int, buyer: User) -> JobPosting:
    posting = db.scalar(
        select(JobPosting)
        .where(JobPosting.id == posting_id)
        .options(
            selectinload(JobPosting.required_skills).selectinload(JobPostingSkill.skill),
            selectinload(JobPosting.applications).selectinload(Application.candidate).selectinload(User.profile),
        )
    )
    if not posting:
        raise HTTPException(status_code=404, detail="Không tìm thấy tin tuyển dụng.")
    if posting.poster_id != buyer.id:
        raise HTTPException(status_code=403, detail="Bạn chỉ có thể quản lý tin tuyển dụng của chính mình.")
    return posting


@router.get("/jobs", response_class=HTMLResponse)
def buyer_jobs_page(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
):
    postings = db.scalars(
        select(JobPosting)
        .where(JobPosting.poster_id == current_user.id)
        .options(
            selectinload(JobPosting.required_skills).selectinload(JobPostingSkill.skill),
            selectinload(JobPosting.applications),
        )
        .order_by(JobPosting.created_at.desc())
    ).all()
    all_skills = db.scalars(select(Skill).order_by(Skill.name.asc())).all()
    shared = get_recruiter_nav_context(db, current_user)
    return render_template(
        request,
        "buyer/jobs.html",
        {
            **shared,
            "page_title": "Quản lý tin tuyển dụng — BlueKode Recruiter Portal",
            "active_nav": "buyer_jobs",
            "portal_section": "jobs",
            "postings": postings,
            "all_skills": all_skills,
        },
        current_user=current_user,
    )


@router.post("/jobs")
async def create_job_posting(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
):
    form = await request.form()
    verify_csrf(request, str(form.get("csrf_token", "")))

    title = str(form.get("title", "")).strip()
    description = str(form.get("description", "")).strip()
    location = str(form.get("location", "")).strip()
    status = str(form.get("status", "open")).strip().lower()

    if not title:
        flash(request, "Vui lòng nhập tiêu đề tin tuyển dụng.", "error")
        return RedirectResponse("/buyer/jobs", status_code=303)
    if status not in VALID_JOB_STATUSES:
        status = "open"

    posting = JobPosting(
        poster_id=current_user.id,
        title=title,
        description=description,
        location=location,
        status=status,
    )
    db.add(posting)
    db.flush()

    valid_skill_ids = set(db.scalars(select(Skill.id)).all())
    for sid, min_lvl in _extract_job_skill_requirements(form):
        if sid in valid_skill_ids:
            db.add(JobPostingSkill(posting_id=posting.id, skill_id=sid, min_level=min_lvl))

    db.commit()
    flash(request, f"Đã đăng tin tuyển dụng '{posting.title}'.", "success")
    return RedirectResponse(f"/buyer/jobs/{posting.id}", status_code=303)


@router.get("/jobs/{posting_id}", response_class=HTMLResponse)
def buyer_job_detail(
    posting_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
):
    posting = _get_owned_job(db, posting_id, current_user)
    all_skills = db.scalars(select(Skill).order_by(Skill.name.asc())).all()
    req_map = {rs.skill_id: rs.min_level for rs in posting.required_skills}
    shared = get_recruiter_nav_context(db, current_user)

    applicants_view: list[dict] = []
    for app_row in sorted(posting.applications, key=lambda a: a.created_at, reverse=True):
        cand = app_row.candidate
        can_see = access.can_view_contact(db, current_user, cand)
        applicants_view.append(
            {
                "application": app_row,
                "candidate": cand,
                "can_view_contact": can_see,
                "contact_email": cand.profile.contact_email if (can_see and cand.profile) else None,
                "contact_phone": cand.profile.contact_phone if (can_see and cand.profile) else None,
                "school": cand.profile.school if (can_see and cand.profile) else None,
            }
        )

    return render_template(
        request,
        "buyer/job_detail.html",
        {
            **shared,
            "page_title": f"Quản lý tin: {posting.title} — BlueKode",
            "active_nav": "buyer_jobs",
            "portal_section": "jobs",
            "posting": posting,
            "all_skills": all_skills,
            "req_map": req_map,
            "applicants": applicants_view,
        },
        current_user=current_user,
    )


@router.post("/jobs/{posting_id}/edit")
async def edit_job_posting(
    posting_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
):
    form = await request.form()
    verify_csrf(request, str(form.get("csrf_token", "")))
    posting = _get_owned_job(db, posting_id, current_user)

    title = str(form.get("title", "")).strip()
    description = str(form.get("description", "")).strip()
    location = str(form.get("location", "")).strip()
    status = str(form.get("status", "open")).strip().lower()

    if not title or status not in VALID_JOB_STATUSES:
        flash(request, "Thông tin cập nhật tin tuyển dụng không hợp lệ.", "error")
        return RedirectResponse(f"/buyer/jobs/{posting_id}", status_code=303)

    posting.title = title
    posting.description = description
    posting.location = location
    posting.status = status

    db.execute(delete(JobPostingSkill).where(JobPostingSkill.posting_id == posting.id))
    db.flush()
    valid_skill_ids = set(db.scalars(select(Skill.id)).all())
    for sid, min_lvl in _extract_job_skill_requirements(form):
        if sid in valid_skill_ids:
            db.add(JobPostingSkill(posting_id=posting.id, skill_id=sid, min_level=min_lvl))

    db.commit()
    flash(request, "Đã cập nhật tin tuyển dụng.", "success")
    return RedirectResponse(f"/buyer/jobs/{posting_id}", status_code=303)


@router.post("/jobs/{posting_id}/applications/{app_id}/status")
def update_application_status(
    posting_id: int,
    app_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("recruiter")),
    csrf_token: str = Form(""),
    status: str = Form("viewed"),
):
    verify_csrf(request, csrf_token)
    _get_owned_job(db, posting_id, current_user)

    status_clean = status.strip().lower()
    if status_clean not in VALID_APPLICATION_STATUSES:
        flash(request, "Trạng thái ứng tuyển không hợp lệ.", "error")
        return RedirectResponse(f"/buyer/jobs/{posting_id}", status_code=303)

    app_row = db.scalar(
        select(Application).where(
            Application.id == app_id, Application.posting_id == posting_id
        )
    )
    if not app_row:
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ ứng tuyển.")

    app_row.status = status_clean
    db.commit()
    flash(request, f"Đã cập nhật trạng thái ứng viên thành '{status_clean}'.", "success")
    return RedirectResponse(f"/buyer/jobs/{posting_id}", status_code=303)
