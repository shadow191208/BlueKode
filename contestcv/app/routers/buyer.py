"""Enterprise buyer routes (recruiter): paywalled candidate search, unlocks, unlocked profiles, jobs."""

from __future__ import annotations

import math
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from app.db import get_db
from app.models import (
    Application,
    Contest,
    GeneratedCV,
    JobPosting,
    JobPostingSkill,
    Plan,
    Profile,
    Skill,
    Unlock,
    User,
)
from app.security import flash, render_template, require_roles, verify_csrf
from app.services import access, billing as billing_service, skill_stats

router = APIRouter(prefix="/buyer")

PAGE_SIZE = 6
VALID_JOB_STATUSES = {"open", "closed"}
VALID_APPLICATION_STATUSES = {"submitted", "viewed", "rejected", "accepted"}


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
    sort: str = "skill_level",
    page: int = 1,
):
    # Strict server-side paywall: return ZERO candidate data without active subscription
    if not access.can_search_candidates(db, current_user):
        plans = db.scalars(
            select(Plan).where(Plan.is_active == True).order_by(Plan.price_vnd.asc())  # noqa: E712
        ).all()
        return render_template(
            request,
            "buyer/upgrade_required.html",
            {
                "page_title": "Nâng cấp để tìm hồ sơ — hustlyspace",
                "active_nav": "buyer_search",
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

    matched_rows: list[dict] = []
    for cand in candidates:
        c_entries = skill_stats.get_pinned_entry_stats(db, cand.id)
        c_skills = skill_stats.get_pinned_skill_stats(db, cand.id)
        c_totals = skill_stats.get_pinned_totals(db, cand.id)

        skill_level_map = {s["skill_id"]: s["level"] for s in c_skills}

        # Filter by public keyword (display_name, headline, skill names, pinned contest titles/fields)
        if q_lower:
            haystack_parts = [
                cand.display_name.lower(),
                (cand.profile.headline if cand.profile else "").lower(),
                " ".join(s["name"].lower() for s in c_skills),
                " ".join(f"{e['contest'].lower()} {e['field'].lower()}" for e in c_entries),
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

        best_top_percent = min(
            (e["top_percent"] for e in c_entries if e["top_percent"] is not None),
            default=999,
        )
        if selected_skill_ids:
            relevant_levels = [skill_level_map.get(sid, 0) for sid in selected_skill_ids]
            sort_skill_score = sum(relevant_levels) / len(relevant_levels)
        else:
            sort_skill_score = max((s["level"] for s in c_skills), default=0)

        # Public data ONLY — never include contact_email, contact_phone, or school here
        matched_rows.append(
            {
                "id": cand.id,
                "display_name": cand.display_name,
                "headline": cand.profile.headline if cand.profile else "",
                "updated_at": cand.profile.updated_at if cand.profile else cand.created_at,
                "skills": c_skills,
                "totals": c_totals,
                "best_top_percent": best_top_percent if best_top_percent < 999 else None,
                "sort_skill_score": sort_skill_score,
                "unlocked": cand.id in unlocked_ids,
            }
        )

    # Sort
    sort_clean = sort.strip().lower()
    if sort_clean == "top_percent":
        matched_rows.sort(
            key=lambda r: (
                r["best_top_percent"] if r["best_top_percent"] is not None else 999,
                -r["sort_skill_score"],
            )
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
    quota = billing_service.get_buyer_quota_summary(db, current_user)

    def _build_page_url(page_num: int) -> str:
        pairs: list[tuple[str, str]] = [
            ("q", q_clean),
            ("skill_mode", mode),
            ("field", field_clean),
            ("min_contests", min_contests),
            ("verified_only", "1" if verified_flag else ""),
            ("award_filter", award_clean),
            ("sort", sort_clean),
            ("page", str(page_num)),
        ]
        for sid in selected_skill_ids:
            pairs.append(("skill_ids", str(sid)))
            pairs.append((f"min_level_{sid}", str(skill_min_levels.get(sid, ""))))
        return "/buyer/search?" + urlencode(pairs)

    page_urls = {p: _build_page_url(p) for p in range(1, total_pages + 1)}

    return render_template(
        request,
        "buyer/search.html",
        {
            "page_title": "Hustly Talent (B2B) — Tìm & Lọc hồ sơ ứng viên",
            "active_nav": "buyer_search",
            "q": q_clean,
            "unlocked_count": len(unlocked_ids),
            "results": page_items,
            "total_count": total_count,
            "page": current_page,
            "total_pages": total_pages,
            "page_urls": page_urls,
            "all_skills": all_skills,
            "all_fields": all_fields,
            "selected_skill_ids": set(selected_skill_ids),
            "skill_min_levels": skill_min_levels,
            "skill_mode": mode,
            "selected_field": field_clean,
            "min_contests": min_contests,
            "verified_only": verified_flag,
            "award_filter": award_clean,
            "sort": sort_clean,
            "quota": quota,
        },
        current_user=current_user,
    )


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
        return render_template(
            request,
            "buyer/upgrade_required.html",
            {
                "page_title": "Không thể mở khóa hồ sơ — hustlyspace",
                "active_nav": "buyer_search",
                "plans": plans,
                "error_reason": msg,
            },
            status_code=403,
            current_user=current_user,
        )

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
    quota = billing_service.get_buyer_quota_summary(db, current_user)
    return render_template(
        request,
        "buyer/unlocked_list.html",
        {
            "page_title": "Hồ sơ đã mở khóa — hustlyspace",
            "active_nav": "buyer_search",
            "unlocks": unlocks,
            "quota": quota,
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

    return render_template(
        request,
        "buyer/unlocked_detail.html",
        {
            "page_title": f"Hồ sơ đã mở khóa: {candidate.display_name} — hustlyspace",
            "active_nav": "buyer_search",
            "candidate": candidate,
            "profile": profile,
            "latest_cv": latest_cv,
            "unlock_row": unlock_row,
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
    return render_template(
        request,
        "buyer/jobs.html",
        {
            "page_title": "Quản lý tin tuyển dụng — hustlyspace",
            "active_nav": "buyer_jobs",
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
            "page_title": f"Quản lý tin: {posting.title} — hustlyspace",
            "active_nav": "buyer_jobs",
            "posting": posting,
            "all_skills": all_skills,
            "req_map": req_map,
            "applicants": applicants_view,
            "quota": billing_service.get_buyer_quota_summary(db, current_user),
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
