"""Candidate routes: achievement vault, pinning, profile settings, CV, unlocks, jobs."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.config import BASE_DIR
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
    ProfileContest,
    ProfileProject,
    Submission,
    SubmissionMember,
    Unlock,
    User,
    utcnow,
)
from app.security import flash, is_safe_http_url, render_template, require_roles, verify_csrf
from app.services.access import mark_candidate_cvs_stale
from app.services.cv_generator import generate_and_save_cv
from app.services import matching as matching_service
from app.services.profile_options import (
    ALL_SUGGESTED_SKILLS,
    FIELDS_AND_SUBFIELDS,
    GENDERS,
    MAX_SELECTED_SKILLS,
    POPULAR_SKILLS,
    PROVINCES,
    TRIBES,
    UNIVERSITIES,
    VALID_GENDERS,
    VALID_TRIBES,
    dump_json_list,
    parse_json_list,
)
from app.services.skill_stats import (
    get_pinned_entry_stats,
    get_pinned_skill_stats,
    get_pinned_totals,
)

router = APIRouter(prefix="/me")

VALID_PIN_TYPES = {"entry", "submission", "contest"}
VALID_VISIBILITIES = {"public", "private"}
VALID_CV_EXTENSIONS = {".pdf", ".doc", ".docx"}
MAX_CV_UPLOAD_BYTES = 5 * 1024 * 1024
CV_UPLOAD_DIR = BASE_DIR / "data" / "uploads" / "cv"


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

    self_projects = db.scalars(
        select(ProfileProject)
        .where(ProfileProject.user_id == user.id)
        .order_by(ProfileProject.created_at.desc(), ProfileProject.id.desc())
    ).all()
    self_contests = db.scalars(
        select(ProfileContest)
        .where(ProfileContest.user_id == user.id)
        .order_by(ProfileContest.created_at.desc(), ProfileContest.id.desc())
    ).all()

    return {
        "profile": profile,
        "entries": entries,
        "submissions": submissions,
        "contests": contests,
        "pinned_lookup": pinned_lookup,
        "pinned_resolved": pinned_resolved,
        "self_projects": self_projects,
        "self_contests": self_contests,
        "profile_sub_fields": parse_json_list(profile.sub_fields),
        "profile_selected_skills": parse_json_list(profile.selected_skills),
        "tribes": TRIBES,
        "genders": GENDERS,
        "provinces": PROVINCES,
        "universities": UNIVERSITIES,
        "fields_and_subfields": FIELDS_AND_SUBFIELDS,
        "popular_skills": POPULAR_SKILLS,
        "all_suggested_skills": ALL_SUGGESTED_SKILLS,
        "max_selected_skills": MAX_SELECTED_SKILLS,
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


def _clean_optional_url(raw: str, label: str) -> tuple[str, str | None]:
    val = (raw or "").strip()
    if not val:
        return "", None
    if len(val) > 500 or not is_safe_http_url(val):
        return "", f"Liên kết {label} phải bắt đầu bằng http:// hoặc https://."
    return val, None


@router.post("/profile")
def update_profile(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("candidate")),
    csrf_token: str = Form(""),
    first_name: str = Form(""),
    last_name: str = Form(""),
    bio: str = Form(""),
    school: str = Form(""),
    headline: str = Form(""),
    tribe: str = Form(""),
    instagram_url: str = Form(""),
    facebook_url: str = Form(""),
    linkedin_url: str = Form(""),
    date_of_birth: str = Form(""),
    gender: str = Form(""),
    province: str = Form(""),
    cv_url: str = Form(""),
    primary_field: str = Form("Công nghệ"),
    sub_fields_json: str = Form("[]"),
    selected_skills_json: str = Form("[]"),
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

    fn_clean = first_name.strip()[:50]
    ln_clean = last_name.strip()[:50]
    new_bio = bio.strip()
    if len(new_bio) > 750:
        flash(request, "Phần giới thiệu bản thân tối đa 750 ký tự.", "error")
        return RedirectResponse("/me/vault", status_code=303)

    tribe_clean = tribe.strip().lower()
    if tribe_clean and tribe_clean not in VALID_TRIBES:
        flash(request, "Tribe không hợp lệ.", "error")
        return RedirectResponse("/me/vault", status_code=303)

    gender_clean = gender.strip()
    if gender_clean and gender_clean not in VALID_GENDERS:
        flash(request, "Giới tính không hợp lệ.", "error")
        return RedirectResponse("/me/vault", status_code=303)

    ig_clean, err = _clean_optional_url(instagram_url, "Instagram")
    if err:
        flash(request, err, "error")
        return RedirectResponse("/me/vault", status_code=303)
    fb_clean, err = _clean_optional_url(facebook_url, "Facebook")
    if err:
        flash(request, err, "error")
        return RedirectResponse("/me/vault", status_code=303)
    li_clean, err = _clean_optional_url(linkedin_url, "LinkedIn")
    if err:
        flash(request, err, "error")
        return RedirectResponse("/me/vault", status_code=303)
    cv_link_clean, err = _clean_optional_url(cv_url, "CV")
    if err:
        flash(request, err, "error")
        return RedirectResponse("/me/vault", status_code=303)

    primary_field_clean = primary_field.strip()[:80] or "Công nghệ"
    if primary_field_clean not in FIELDS_AND_SUBFIELDS:
        primary_field_clean = "Công nghệ"

    sub_fields_list = parse_json_list(sub_fields_json)[:30]
    selected_skills_list = parse_json_list(selected_skills_json)
    if len(selected_skills_list) > MAX_SELECTED_SKILLS:
        flash(request, f"Bạn chỉ được chọn tối đa {MAX_SELECTED_SKILLS} kỹ năng.", "error")
        return RedirectResponse("/me/vault", status_code=303)

    new_sub_fields_raw = dump_json_list(sub_fields_list)
    new_skills_raw = dump_json_list(selected_skills_list)
    dob_clean = date_of_birth.strip()[:20]
    province_clean = province.strip()[:80]
    school_clean = school.strip()[:180]
    headline_clean = headline.strip()[:200]

    cv_affecting_changed = any(
        [
            new_bio != (profile.bio or ""),
            fn_clean != (profile.first_name or ""),
            ln_clean != (profile.last_name or ""),
            school_clean != (profile.school or ""),
            headline_clean != (profile.headline or ""),
            tribe_clean != (profile.tribe or ""),
            ig_clean != (profile.instagram_url or ""),
            fb_clean != (profile.facebook_url or ""),
            li_clean != (profile.linkedin_url or ""),
            dob_clean != (profile.date_of_birth or ""),
            gender_clean != (profile.gender or ""),
            province_clean != (profile.province or ""),
            cv_link_clean != (profile.cv_url or ""),
            primary_field_clean != (profile.primary_field or ""),
            new_sub_fields_raw != (profile.sub_fields or "[]"),
            new_skills_raw != (profile.selected_skills or "[]"),
        ]
    )

    profile.first_name = fn_clean
    profile.last_name = ln_clean
    profile.bio = new_bio
    profile.school = school_clean
    profile.headline = headline_clean
    profile.tribe = tribe_clean
    profile.instagram_url = ig_clean
    profile.facebook_url = fb_clean
    profile.linkedin_url = li_clean
    profile.date_of_birth = dob_clean
    profile.gender = gender_clean
    profile.province = province_clean
    profile.cv_url = cv_link_clean
    profile.primary_field = primary_field_clean
    profile.sub_fields = new_sub_fields_raw
    profile.selected_skills = new_skills_raw
    profile.contact_email = contact_email.strip()
    profile.contact_phone = contact_phone.strip()
    profile.visibility = vis_clean
    profile.open_to_work = open_to_work == "1"
    profile.updated_at = utcnow()

    if cv_affecting_changed:
        mark_candidate_cvs_stale(db, current_user.id)

    db.commit()
    flash(request, "Đã cập nhật hồ sơ cá nhân.", "success")
    return RedirectResponse("/me/vault", status_code=303)


@router.post("/cv/upload")
async def upload_cv_file(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("candidate")),
    csrf_token: str = Form(""),
    cv_file: UploadFile = File(...),
):
    verify_csrf(request, csrf_token)
    original_name = Path(cv_file.filename or "").name
    ext = Path(original_name).suffix.lower()
    if ext not in VALID_CV_EXTENSIONS:
        flash(request, "Chỉ hỗ trợ tệp CV định dạng .pdf, .doc hoặc .docx.", "error")
        return RedirectResponse("/me/vault", status_code=303)

    content = await cv_file.read()
    if not content:
        flash(request, "Tệp CV rỗng.", "error")
        return RedirectResponse("/me/vault", status_code=303)
    if len(content) > MAX_CV_UPLOAD_BYTES:
        flash(request, "Tệp CV vượt quá dung lượng tối đa 5 MB.", "error")
        return RedirectResponse("/me/vault", status_code=303)

    CV_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    stored_name = f"cv_{current_user.id}_{uuid4().hex[:12]}{ext}"
    dest = CV_UPLOAD_DIR / stored_name
    dest.write_bytes(content)

    profile = _get_or_create_profile(db, current_user)
    if profile.cv_file_path:
        old_path = CV_UPLOAD_DIR / Path(profile.cv_file_path).name
        if old_path.is_file():
            old_path.unlink(missing_ok=True)

    profile.cv_file_path = stored_name
    profile.cv_file_name = original_name[:200]
    profile.updated_at = utcnow()
    mark_candidate_cvs_stale(db, current_user.id)
    db.commit()

    flash(request, f"Đã tải lên tệp CV: {profile.cv_file_name}", "success")
    return RedirectResponse("/me/vault", status_code=303)


@router.get("/cv/file")
def download_own_cv_file(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("candidate")),
):
    profile = db.get(Profile, current_user.id)
    if not profile or not profile.cv_file_path:
        raise HTTPException(status_code=404, detail="Chưa có tệp CV nào được tải lên.")
    file_path = CV_UPLOAD_DIR / Path(profile.cv_file_path).name
    if not file_path.is_file():
        raise HTTPException(status_code=404, detail="Không tìm thấy tệp CV.")
    return FileResponse(
        path=str(file_path),
        filename=profile.cv_file_name or file_path.name,
    )


@router.post("/projects")
def add_profile_project(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("candidate")),
    csrf_token: str = Form(""),
    title: str = Form(""),
    role_text: str = Form(""),
    tech_stack: str = Form(""),
    description: str = Form(""),
    url: str = Form(""),
):
    verify_csrf(request, csrf_token)
    title_clean = title.strip()[:160]
    if not title_clean:
        flash(request, "Vui lòng nhập tên dự án.", "error")
        return RedirectResponse("/me/vault", status_code=303)
    url_clean, err = _clean_optional_url(url, "dự án")
    if err:
        flash(request, err, "error")
        return RedirectResponse("/me/vault", status_code=303)

    db.add(
        ProfileProject(
            user_id=current_user.id,
            title=title_clean,
            role_text=role_text.strip()[:120],
            tech_stack=tech_stack.strip()[:255],
            description=description.strip()[:1000],
            url=url_clean,
        )
    )
    mark_candidate_cvs_stale(db, current_user.id)
    db.commit()
    flash(request, "Đã thêm dự án vào hồ sơ.", "success")
    return RedirectResponse("/me/vault", status_code=303)


@router.post("/projects/{project_id}/delete")
def delete_profile_project(
    project_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("candidate")),
    csrf_token: str = Form(""),
):
    verify_csrf(request, csrf_token)
    proj = db.get(ProfileProject, project_id)
    if not proj or proj.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Không tìm thấy dự án.")
    db.delete(proj)
    mark_candidate_cvs_stale(db, current_user.id)
    db.commit()
    flash(request, "Đã xóa dự án khỏi hồ sơ.", "success")
    return RedirectResponse("/me/vault", status_code=303)


@router.post("/contests")
def add_profile_contest(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("candidate")),
    csrf_token: str = Form(""),
    title: str = Form(""),
    role_type: str = Form("participant"),
    field: str = Form(""),
    award: str = Form(""),
    year: str = Form(""),
    description: str = Form(""),
):
    verify_csrf(request, csrf_token)
    title_clean = title.strip()[:180]
    if not title_clean:
        flash(request, "Vui lòng nhập tên cuộc thi.", "error")
        return RedirectResponse("/me/vault", status_code=303)
    role_clean = role_type.strip().lower()
    if role_clean not in {"participant", "organizer"}:
        role_clean = "participant"

    db.add(
        ProfileContest(
            user_id=current_user.id,
            title=title_clean,
            role_type=role_clean,
            field=field.strip()[:80],
            award=award.strip()[:160],
            year=year.strip()[:10],
            description=description.strip()[:1000],
        )
    )
    mark_candidate_cvs_stale(db, current_user.id)
    db.commit()
    flash(request, "Đã thêm cuộc thi vào hồ sơ.", "success")
    return RedirectResponse("/me/vault", status_code=303)


@router.post("/contests/{contest_id}/delete")
def delete_profile_contest(
    contest_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("candidate")),
    csrf_token: str = Form(""),
):
    verify_csrf(request, csrf_token)
    item = db.get(ProfileContest, contest_id)
    if not item or item.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Không tìm thấy cuộc thi.")
    db.delete(item)
    mark_candidate_cvs_stale(db, current_user.id)
    db.commit()
    flash(request, "Đã xóa cuộc thi khỏi hồ sơ.", "success")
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
