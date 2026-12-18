"""Candidate routes: achievement vault, pinning, profile settings, CV, unlocks, jobs."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.db import get_db
from app.models import (
    Application,
    Contest,
    ContestEntry,
    EntrySkill,
    GeneratedCV,
    JobPosting,
    PinnedItem,
    Profile,
    Submission,
    SubmissionMember,
    Unlock,
    User,
    utcnow,
)
from app.security import flash, render_template, require_roles, verify_csrf
from app.services.access import mark_candidate_cvs_stale
from app.services.cv_generator import generate_and_save_cv
from app.services import matching as matching_service
from app.services.skill_stats import (
    get_pinned_entry_stats,
    get_pinned_skill_stats,
    get_pinned_totals,
)

router = APIRouter(prefix="/me")

VALID_PIN_TYPES = {"entry", "submission", "contest"}
VALID_VISIBILITIES = {"public", "private"}


def _get_or_create_profile(db: Session, user: User) -> Profile:
    profile = db.get(Profile, user.id)
    if not profile:
        profile = Profile(
            user_id=user.id,
            bio="",
            school="",
            headline="",
            contact_email=user.email,
            contact_phone="",
            visibility="public",
            open_to_work=False,
        )
        db.add(profile)
        db.flush()
    return profile


def _normalize_pin_positions(db: Session, user_id: int) -> None:
    pins = db.scalars(
        select(PinnedItem)
        .where(PinnedItem.user_id == user_id)
        .order_by(PinnedItem.position.asc(), PinnedItem.id.asc())
    ).all()
    for idx, pin in enumerate(pins, start=1):
        pin.position = idx


def _load_vault_context(db: Session, user: User) -> dict:
    profile = _get_or_create_profile(db, user)

    entries = db.scalars(
        select(ContestEntry)
        .where(ContestEntry.candidate_id == user.id)
        .options(
            selectinload(ContestEntry.contest),
            selectinload(ContestEntry.entry_skills).selectinload(EntrySkill.skill),
        )
        .order_by(ContestEntry.created_at.desc())
    ).all()

    submissions = db.scalars(
        select(Submission)
        .join(SubmissionMember, SubmissionMember.submission_id == Submission.id)
        .where(SubmissionMember.user_id == user.id)
        .options(
            selectinload(Submission.entry).selectinload(ContestEntry.contest),
            selectinload(Submission.members).selectinload(SubmissionMember.user),
        )
        .order_by(Submission.created_at.desc())
    ).all()

    contests_map: dict[int, Contest] = {}
    for e in entries:
        contests_map[e.contest.id] = e.contest
    contests = list(contests_map.values())

    pins = db.scalars(
        select(PinnedItem)
        .where(PinnedItem.user_id == user.id)
        .order_by(PinnedItem.position.asc(), PinnedItem.id.asc())
    ).all()

    entry_map = {e.id: e for e in entries}
    sub_map = {s.id: s for s in submissions}

    pinned_lookup: dict[tuple[str, int], PinnedItem] = {}
    pinned_resolved: list[dict] = []
    for p in pins:
        pinned_lookup[(p.item_type, p.item_id)] = p
        if p.item_type == "entry" and p.item_id in entry_map:
            pinned_resolved.append({"pin": p, "kind": "entry", "obj": entry_map[p.item_id]})
        elif p.item_type == "submission" and p.item_id in sub_map:
            pinned_resolved.append({"pin": p, "kind": "submission", "obj": sub_map[p.item_id]})
        elif p.item_type == "contest" and p.item_id in contests_map:
            pinned_resolved.append({"pin": p, "kind": "contest", "obj": contests_map[p.item_id]})

    return {
        "profile": profile,
        "entries": entries,
        "submissions": submissions,
        "contests": contests,
        "pinned_lookup": pinned_lookup,
        "pinned_resolved": pinned_resolved,
    }


@router.get("/vault", response_class=HTMLResponse)
def vault_page(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("candidate")),
):
    ctx = _load_vault_context(db, current_user)
    ctx.update(
        {
            "page_title": "Kho thành tích & Ghim — ContestCV",
            "active_nav": "vault",
        }
    )
    return render_template(request, "candidate/vault.html", ctx, current_user=current_user)


@router.post("/profile")
def update_profile(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("candidate")),
    csrf_token: str = Form(""),
    bio: str = Form(""),
    school: str = Form(""),
    headline: str = Form(""),
    contact_email: str = Form(""),
    contact_phone: str = Form(""),
    visibility: str = Form("public"),
    open_to_work: str | None = Form(None),
):
    verify_csrf(request, csrf_token)
    profile = _get_or_create_profile(db, current_user)

    vis_clean = visibility.strip().lower()
    if vis_clean not in VALID_VISIBILITIES:
        flash(request, "Chế độ hiển thị không hợp lệ.", "error")
        return RedirectResponse("/me/vault", status_code=303)

    new_bio = bio.strip()
    bio_changed = new_bio != (profile.bio or "")

    profile.bio = new_bio
    profile.school = school.strip()
    profile.headline = headline.strip()
    profile.contact_email = contact_email.strip()
    profile.contact_phone = contact_phone.strip()
    profile.visibility = vis_clean
    profile.open_to_work = open_to_work == "1"
    profile.updated_at = utcnow()

    if bio_changed:
        mark_candidate_cvs_stale(db, current_user.id)

    db.commit()
    flash(request, "Đã cập nhật hồ sơ cá nhân.", "success")
    return RedirectResponse("/me/vault", status_code=303)


@router.post("/pins", response_class=HTMLResponse)
def pin_item(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("candidate")),
    csrf_token: str = Form(""),
    item_type: str = Form(""),
    item_id: int = Form(...),
):
    verify_csrf(request, csrf_token)
    kind = item_type.strip().lower()
    if kind not in VALID_PIN_TYPES:
        raise HTTPException(status_code=400, detail="Loại mục ghim không hợp lệ.")

    # Verify item ownership and contest allow_public_pin
    allow_pin = True
    if kind == "entry":
        entry = db.scalar(
            select(ContestEntry)
            .where(ContestEntry.id == item_id)
            .options(selectinload(ContestEntry.contest))
        )
        if not entry or entry.candidate_id != current_user.id:
            raise HTTPException(status_code=403, detail="Bạn không thể ghim kết quả thi không thuộc về mình.")
        allow_pin = entry.contest.allow_public_pin
    elif kind == "submission":
        member = db.scalar(
            select(SubmissionMember).where(
                SubmissionMember.submission_id == item_id,
                SubmissionMember.user_id == current_user.id,
            )
        )
        if not member:
            raise HTTPException(status_code=403, detail="Bạn không thể ghim sản phẩm mà bạn không phải thành viên.")
        sub = db.scalar(
            select(Submission)
            .where(Submission.id == item_id)
            .options(selectinload(Submission.entry).selectinload(ContestEntry.contest))
        )
        if not sub:
            raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm.")
        allow_pin = sub.entry.contest.allow_public_pin
    elif kind == "contest":
        entry = db.scalar(
            select(ContestEntry)
            .where(ContestEntry.contest_id == item_id, ContestEntry.candidate_id == current_user.id)
            .options(selectinload(ContestEntry.contest))
        )
        if not entry:
            raise HTTPException(status_code=403, detail="Bạn chỉ có thể ghim cuộc thi mà bạn đã tham gia.")
        allow_pin = entry.contest.allow_public_pin

    if not allow_pin:
        flash(
            request,
            "Không thể ghim mục này vì Hustlyspace đã tắt quyền ghim công khai cho cuộc thi này.",
            "error",
        )
        ctx = _load_vault_context(db, current_user)
        ctx.update({"page_title": "Kho thành tích & Ghim — ContestCV", "active_nav": "vault"})
        return render_template(
            request, "candidate/vault.html", ctx, status_code=400, current_user=current_user
        )

    existing = db.scalar(
        select(PinnedItem).where(
            PinnedItem.user_id == current_user.id,
            PinnedItem.item_type == kind,
            PinnedItem.item_id == item_id,
        )
    )
    if existing:
        flash(request, "Mục này đã được ghim trước đó.", "info")
        return RedirectResponse("/me/vault", status_code=303)

    max_pos = db.scalar(
        select(func.coalesce(func.max(PinnedItem.position), 0)).where(
            PinnedItem.user_id == current_user.id
        )
    )
    pin = PinnedItem(
        user_id=current_user.id,
        item_type=kind,
        item_id=item_id,
        position=int(max_pos or 0) + 1,
    )
    db.add(pin)
    mark_candidate_cvs_stale(db, current_user.id)
    db.commit()

    flash(request, "Đã ghim mục lên trang cá nhân công khai.", "success")
    return RedirectResponse("/me/vault", status_code=303)


@router.post("/pins/{pin_id}/delete")
def unpin_item(
    pin_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("candidate")),
    csrf_token: str = Form(""),
):
    verify_csrf(request, csrf_token)
    pin = db.get(PinnedItem, pin_id)
    if not pin:
        raise HTTPException(status_code=404, detail="Không tìm thấy mục đã ghim.")
    if pin.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Bạn không có quyền bỏ ghim mục của người khác.")

    db.delete(pin)
    db.flush()
    _normalize_pin_positions(db, current_user.id)
    mark_candidate_cvs_stale(db, current_user.id)
    db.commit()

    flash(request, "Đã bỏ ghim mục khỏi trang cá nhân.", "info")
    return RedirectResponse("/me/vault", status_code=303)


@router.post("/pins/{pin_id}/move")
def move_pin(
    pin_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("candidate")),
    csrf_token: str = Form(""),
    direction: str = Form("up"),
):
    verify_csrf(request, csrf_token)
    pin = db.get(PinnedItem, pin_id)
    if not pin:
        raise HTTPException(status_code=404, detail="Không tìm thấy mục đã ghim.")
    if pin.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Bạn không có quyền sắp xếp mục của người khác.")

    pins = db.scalars(
        select(PinnedItem)
        .where(PinnedItem.user_id == current_user.id)
        .order_by(PinnedItem.position.asc(), PinnedItem.id.asc())
    ).all()

    idx = next((i for i, p in enumerate(pins) if p.id == pin.id), None)
    moved = False
    if idx is not None:
        if direction == "up" and idx > 0:
            pins[idx], pins[idx - 1] = pins[idx - 1], pins[idx]
            moved = True
        elif direction == "down" and idx < len(pins) - 1:
            pins[idx], pins[idx + 1] = pins[idx + 1], pins[idx]
            moved = True
        if moved:
            for new_pos, item in enumerate(pins, start=1):
                item.position = new_pos
            mark_candidate_cvs_stale(db, current_user.id)
            db.commit()

    return RedirectResponse("/me/vault", status_code=303)


@router.get("/cv", response_class=HTMLResponse)
def my_cv_page(
    request: Request,
    version: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("candidate")),
):
    cvs = db.scalars(
        select(GeneratedCV)
        .where(GeneratedCV.candidate_id == current_user.id)
        .order_by(GeneratedCV.version.desc())
    ).all()

    selected_cv = None
    if cvs:
        if version is not None:
            selected_cv = next((c for c in cvs if c.version == version), cvs[0])
        else:
            selected_cv = cvs[0]

    skill_stats = get_pinned_skill_stats(db, current_user.id)
    entry_stats = get_pinned_entry_stats(db, current_user.id)
    totals = get_pinned_totals(db, current_user.id)

    return render_template(
        request,
        "candidate/cv.html",
        {
            "page_title": "CV của tôi — ContestCV",
            "active_nav": "cv",
            "cvs": cvs,
            "selected_cv": selected_cv,
            "skill_stats": skill_stats,
            "entry_stats": entry_stats,
            "totals": totals,
        },
        current_user=current_user,
    )


@router.post("/cv/generate")
def generate_cv_action(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("candidate")),
    csrf_token: str = Form(""),
):
    verify_csrf(request, csrf_token)
    cv = generate_and_save_cv(db, current_user.id)
    flash(
        request,
        f"Đã tạo thành công CV phiên bản v{cv.version} (provider: {cv.provider}).",
        "success",
    )
    return RedirectResponse(f"/me/cv?version={cv.version}", status_code=303)


@router.get("/unlocks", response_class=HTMLResponse)
def who_unlocked_me(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("candidate")),
):
    unlocks = db.scalars(
        select(Unlock)
        .where(Unlock.candidate_id == current_user.id)
        .options(selectinload(Unlock.buyer))
        .order_by(Unlock.created_at.desc())
    ).all()

    return render_template(
        request,
        "candidate/unlocks.html",
        {
            "page_title": "Ai đã mở khóa hồ sơ của tôi — ContestCV",
            "active_nav": "vault",
            "unlocks": unlocks,
        },
        current_user=current_user,
    )


@router.get("/jobs", response_class=HTMLResponse)
def candidate_jobs_page(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("candidate")),
):
    ranked_jobs = matching_service.rank_jobs_for_candidate(db, current_user.id)
    return render_template(
        request,
        "candidate/jobs.html",
        {
            "page_title": "Gợi ý việc làm phù hợp — ContestCV",
            "active_nav": "jobs",
            "ranked_jobs": ranked_jobs,
        },
        current_user=current_user,
    )


@router.post("/jobs/{posting_id}/apply")
def apply_to_job(
    posting_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("candidate")),
    csrf_token: str = Form(""),
):
    verify_csrf(request, csrf_token)
    posting = db.get(JobPosting, posting_id)
    if not posting or posting.status != "open":
        flash(request, "Tin tuyển dụng không tồn tại hoặc đã đóng.", "error")
        return RedirectResponse("/me/jobs", status_code=303)

    existing = db.scalar(
        select(Application).where(
            Application.posting_id == posting.id,
            Application.candidate_id == current_user.id,
        )
    )
    if existing:
        flash(request, "Bạn đã ứng tuyển vào tin tuyển dụng này trước đó.", "info")
        return RedirectResponse("/me/jobs", status_code=303)

    app_row = Application(
        posting_id=posting.id,
        candidate_id=current_user.id,
        status="submitted",
    )
    db.add(app_row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        flash(request, "Bạn đã ứng tuyển vào tin tuyển dụng này trước đó.", "info")
        return RedirectResponse("/me/jobs", status_code=303)

    flash(request, f"Đã gửi hồ sơ ứng tuyển cho vị trí '{posting.title}'!", "success")
    return RedirectResponse("/me/jobs", status_code=303)
