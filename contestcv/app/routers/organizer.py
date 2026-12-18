"""Organizer routes: create/edit contests, manual entries, submissions, verify, CSV import."""

from __future__ import annotations

import csv
import io
import math
from datetime import date

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, selectinload

from app.db import get_db
from app.models import (
    Contest,
    ContestEntry,
    EntrySkill,
    Skill,
    Submission,
    SubmissionMember,
    User,
    utcnow,
)
from app.security import flash, is_safe_http_url, render_template, require_roles, verify_csrf

router = APIRouter(prefix="/organizer")

VALID_CONTEST_STATUSES = {"draft", "open", "closed"}
VALID_SUBMISSION_KINDS = {"code", "design", "report", "other"}


def _parse_date(raw: str | None) -> date | None:
    cleaned = (raw or "").strip()
    if not cleaned:
        return None
    return date.fromisoformat(cleaned)


def _get_or_create_skill(db: Session, name: str) -> Skill:
    clean_name = name.strip()
    existing = db.scalar(select(Skill).where(func.lower(Skill.name) == clean_name.lower()))
    if existing:
        return existing
    skill = Skill(name=clean_name)
    db.add(skill)
    db.flush()
    return skill


def parse_skills_string(skills_str: str) -> tuple[list[tuple[str, int]], list[str]]:
    """Parse 'Python:90;SQL:80' into [(name, level)] and a list of validation errors."""
    items: list[tuple[str, int]] = []
    errors: list[str] = []
    raw = (skills_str or "").strip()
    if not raw:
        return items, errors

    seen: dict[str, int] = {}
    for token in raw.split(";"):
        part = token.strip()
        if not part:
            continue
        if ":" not in part:
            errors.append(f"Định dạng kỹ năng '{part}' sai (cần dạng Tên:Điểm, ví dụ Python:90).")
            continue
        name_part, level_part = part.split(":", 1)
        skill_name = name_part.strip()
        if not skill_name:
            errors.append("Tên kỹ năng không được để trống.")
            continue
        try:
            level = int(level_part.strip())
        except ValueError:
            errors.append(f"Mức kỹ năng '{level_part.strip()}' của '{skill_name}' phải là số nguyên 0–100.")
            continue
        if level < 0 or level > 100:
            errors.append(f"Mức kỹ năng của '{skill_name}' phải nằm trong khoảng 0–100.")
            continue
        seen[skill_name.lower()] = len(items)
        items.append((skill_name, level))

    # Deduplicate case-insensitively keeping the latest specified level
    deduped: list[tuple[str, int]] = []
    for idx, pair in enumerate(items):
        if seen[pair[0].lower()] == idx:
            deduped.append(pair)
    return deduped, errors


def _upsert_entry(
    db: Session,
    contest: Contest,
    candidate: User,
    score: float,
    rank: int | None,
    award: str | None,
    skill_pairs: list[tuple[str, int]],
) -> ContestEntry:
    entry = db.scalar(
        select(ContestEntry).where(
            ContestEntry.contest_id == contest.id,
            ContestEntry.candidate_id == candidate.id,
        )
    )
    if entry is None:
        entry = ContestEntry(
            contest_id=contest.id,
            candidate_id=candidate.id,
            score=score,
            rank=rank,
            award=award or None,
        )
        db.add(entry)
        db.flush()
    else:
        entry.score = score
        entry.rank = rank
        entry.award = award or None
        db.execute(delete(EntrySkill).where(EntrySkill.entry_id == entry.id))
        db.flush()

    for skill_name, level in skill_pairs:
        sk = _get_or_create_skill(db, skill_name)
        db.add(EntrySkill(entry_id=entry.id, skill_id=sk.id, level=level))
    return entry


def _get_owned_contest(db: Session, contest_id: int, organizer: User) -> Contest:
    contest = db.get(Contest, contest_id)
    if not contest:
        raise HTTPException(status_code=404, detail="Không tìm thấy cuộc thi.")
    if contest.organizer_id != organizer.id:
        raise HTTPException(status_code=403, detail="Bạn chỉ có thể quản lý cuộc thi của chính mình.")
    return contest


def _render_contest_manage(
    request: Request,
    db: Session,
    contest: Contest,
    current_user: User,
    import_report: dict | None = None,
    status_code: int = 200,
) -> HTMLResponse:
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
    if entry_ids:
        submissions = db.scalars(
            select(Submission)
            .where(Submission.entry_id.in_(entry_ids))
            .options(selectinload(Submission.members).selectinload(SubmissionMember.user))
            .order_by(Submission.created_at.desc())
        ).all()

    return render_template(
        request,
        "organizer/contest_detail.html",
        {
            "page_title": f"Quản lý: {contest.title} — ContestCV",
            "active_nav": "org_contests",
            "contest": contest,
            "entries": entries,
            "submissions": submissions,
            "import_report": import_report,
        },
        status_code=status_code,
        current_user=current_user,
    )


@router.get("/contests", response_class=HTMLResponse)
def organizer_contests_page(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("organizer")),
):
    contests = db.scalars(
        select(Contest)
        .where(Contest.organizer_id == current_user.id)
        .options(selectinload(Contest.entries))
        .order_by(Contest.created_at.desc())
    ).all()

    return render_template(
        request,
        "organizer/contests.html",
        {
            "page_title": "Quản lý cuộc thi — ContestCV",
            "active_nav": "org_contests",
            "contests": contests,
        },
        current_user=current_user,
    )


@router.post("/contests", response_class=HTMLResponse)
def create_contest(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("organizer")),
    csrf_token: str = Form(""),
    title: str = Form(""),
    field: str = Form(""),
    description: str = Form(""),
    start_date: str = Form(""),
    end_date: str = Form(""),
    status: str = Form("open"),
    allow_public_pin: str | None = Form(None),
):
    verify_csrf(request, csrf_token)
    title_clean = title.strip()
    field_clean = field.strip()
    status_clean = status.strip().lower()

    if not title_clean or not field_clean:
        flash(request, "Vui lòng nhập đầy đủ tên cuộc thi và lĩnh vực.", "error")
        return RedirectResponse("/organizer/contests", status_code=303)
    if status_clean not in VALID_CONTEST_STATUSES:
        flash(request, "Trạng thái cuộc thi không hợp lệ.", "error")
        return RedirectResponse("/organizer/contests", status_code=303)

    try:
        sd = _parse_date(start_date)
        ed = _parse_date(end_date)
    except ValueError:
        flash(request, "Định dạng ngày không hợp lệ (cần YYYY-MM-DD).", "error")
        return RedirectResponse("/organizer/contests", status_code=303)

    contest = Contest(
        organizer_id=current_user.id,
        title=title_clean,
        field=field_clean,
        description=description.strip(),
        start_date=sd,
        end_date=ed,
        status=status_clean,
        allow_public_pin=allow_public_pin == "1",
    )
    db.add(contest)
    db.commit()

    flash(request, f"Đã tạo cuộc thi '{contest.title}'.", "success")
    return RedirectResponse(f"/organizer/contests/{contest.id}", status_code=303)


@router.get("/contests/{contest_id}", response_class=HTMLResponse)
def organizer_contest_detail(
    contest_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("organizer")),
):
    contest = _get_owned_contest(db, contest_id, current_user)
    return _render_contest_manage(request, db, contest, current_user)


@router.post("/contests/{contest_id}/edit")
def edit_contest(
    contest_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("organizer")),
    csrf_token: str = Form(""),
    title: str = Form(""),
    field: str = Form(""),
    description: str = Form(""),
    start_date: str = Form(""),
    end_date: str = Form(""),
    status: str = Form("open"),
    allow_public_pin: str | None = Form(None),
):
    verify_csrf(request, csrf_token)
    contest = _get_owned_contest(db, contest_id, current_user)

    title_clean = title.strip()
    field_clean = field.strip()
    status_clean = status.strip().lower()
    if not title_clean or not field_clean or status_clean not in VALID_CONTEST_STATUSES:
        flash(request, "Thông tin cập nhật cuộc thi không hợp lệ.", "error")
        return RedirectResponse(f"/organizer/contests/{contest_id}", status_code=303)

    try:
        contest.start_date = _parse_date(start_date)
        contest.end_date = _parse_date(end_date)
    except ValueError:
        flash(request, "Định dạng ngày không hợp lệ.", "error")
        return RedirectResponse(f"/organizer/contests/{contest_id}", status_code=303)

    contest.title = title_clean
    contest.field = field_clean
    contest.description = description.strip()
    contest.status = status_clean
    contest.allow_public_pin = allow_public_pin == "1"
    db.commit()

    flash(request, "Đã cập nhật thông tin cuộc thi.", "success")
    return RedirectResponse(f"/organizer/contests/{contest_id}", status_code=303)


@router.post("/contests/{contest_id}/entries")
def add_or_update_entry(
    contest_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("organizer")),
    csrf_token: str = Form(""),
    candidate_email: str = Form(""),
    score: str = Form("0"),
    rank: str = Form(""),
    award: str = Form(""),
    skills_text: str = Form(""),
):
    verify_csrf(request, csrf_token)
    contest = _get_owned_contest(db, contest_id, current_user)

    email_clean = candidate_email.strip().lower()
    candidate = db.scalar(
        select(User).where(User.email == email_clean, User.role == "candidate")
    )
    if not candidate:
        flash(request, f"Không tìm thấy tài khoản sinh viên với email '{email_clean}'.", "error")
        return RedirectResponse(f"/organizer/contests/{contest_id}", status_code=303)

    try:
        score_val = float(score.strip())
        if not math.isfinite(score_val):
            raise ValueError
    except ValueError:
        flash(request, "Điểm số phải là số hợp lệ.", "error")
        return RedirectResponse(f"/organizer/contests/{contest_id}", status_code=303)

    rank_val: int | None = None
    if rank.strip():
        try:
            rank_val = int(rank.strip())
            if rank_val <= 0:
                raise ValueError
        except ValueError:
            flash(request, "Thứ hạng phải là số nguyên dương.", "error")
            return RedirectResponse(f"/organizer/contests/{contest_id}", status_code=303)

    skill_pairs, skill_errors = parse_skills_string(skills_text)
    if skill_errors:
        flash(request, " ".join(skill_errors), "error")
        return RedirectResponse(f"/organizer/contests/{contest_id}", status_code=303)

    _upsert_entry(db, contest, candidate, score_val, rank_val, award.strip() or None, skill_pairs)
    db.commit()
    flash(request, f"Đã lưu kết quả cho thí sinh {candidate.display_name}.", "success")
    return RedirectResponse(f"/organizer/contests/{contest_id}", status_code=303)


@router.post("/contests/{contest_id}/entries/{entry_id}/verify")
def toggle_verify_entry(
    contest_id: int,
    entry_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("organizer")),
    csrf_token: str = Form(""),
):
    verify_csrf(request, csrf_token)
    _get_owned_contest(db, contest_id, current_user)

    entry = db.scalar(
        select(ContestEntry).where(
            ContestEntry.id == entry_id, ContestEntry.contest_id == contest_id
        )
    )
    if not entry:
        raise HTTPException(status_code=404, detail="Không tìm thấy kết quả bài thi.")

    entry.verified = not entry.verified
    entry.verified_at = utcnow() if entry.verified else None
    db.commit()

    msg = "Đã xác thực kết quả bài thi." if entry.verified else "Đã hủy trạng thái xác thực bài thi."
    flash(request, msg, "success")
    return RedirectResponse(f"/organizer/contests/{contest_id}", status_code=303)


@router.post("/contests/{contest_id}/submissions")
def create_submission(
    contest_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("organizer")),
    csrf_token: str = Form(""),
    entry_id: int = Form(...),
    title: str = Form(""),
    description: str = Form(""),
    url: str = Form(""),
    kind: str = Form("code"),
    role_text: str = Form("Thành viên"),
    member_emails: str = Form(""),
):
    verify_csrf(request, csrf_token)
    _get_owned_contest(db, contest_id, current_user)

    entry = db.scalar(
        select(ContestEntry).where(
            ContestEntry.id == entry_id, ContestEntry.contest_id == contest_id
        )
    )
    if not entry:
        flash(request, "Kết quả bài thi không thuộc cuộc thi này.", "error")
        return RedirectResponse(f"/organizer/contests/{contest_id}", status_code=303)

    title_clean = title.strip()
    url_clean = url.strip()
    kind_clean = kind.strip().lower()
    if not title_clean:
        flash(request, "Vui lòng nhập tên sản phẩm thi.", "error")
        return RedirectResponse(f"/organizer/contests/{contest_id}", status_code=303)
    if kind_clean not in VALID_SUBMISSION_KINDS:
        flash(request, "Loại sản phẩm không hợp lệ.", "error")
        return RedirectResponse(f"/organizer/contests/{contest_id}", status_code=303)
    if not is_safe_http_url(url_clean):
        flash(request, "Đường dẫn sản phẩm chỉ chấp nhận giao thức http:// hoặc https://.", "error")
        return RedirectResponse(f"/organizer/contests/{contest_id}", status_code=303)

    sub = Submission(
        entry_id=entry.id,
        title=title_clean,
        description=description.strip(),
        url=url_clean,
        kind=kind_clean,
    )
    db.add(sub)
    db.flush()

    member_ids_added: set[int] = set()
    # Always attach the primary candidate of the entry
    db.add(
        SubmissionMember(
            submission_id=sub.id,
            user_id=entry.candidate_id,
            role_text=role_text.strip() or "Tác giả",
        )
    )
    member_ids_added.add(entry.candidate_id)

    missing_members: list[str] = []
    if member_emails.strip():
        for raw_m in member_emails.split(","):
            em = raw_m.strip().lower()
            if not em:
                continue
            member_user = db.scalar(
                select(User).where(User.email == em, User.role == "candidate")
            )
            if not member_user:
                missing_members.append(em)
                continue
            if member_user.id not in member_ids_added:
                db.add(
                    SubmissionMember(
                        submission_id=sub.id,
                        user_id=member_user.id,
                        role_text="Thành viên nhóm",
                    )
                )
                member_ids_added.add(member_user.id)

    db.commit()
    if missing_members:
        flash(
            request,
            f"Đã thêm sản phẩm '{sub.title}', nhưng bỏ qua email không tồn tại: {', '.join(missing_members)}.",
            "warning",
        )
    else:
        flash(request, f"Đã thêm sản phẩm '{sub.title}'.", "success")
    return RedirectResponse(f"/organizer/contests/{contest_id}", status_code=303)


@router.post("/contests/{contest_id}/import-csv", response_class=HTMLResponse)
async def import_csv_entries(
    contest_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("organizer")),
    csrf_token: str = Form(""),
    csv_file: UploadFile | None = File(None),
    csv_text: str = Form(""),
):
    verify_csrf(request, csrf_token)
    contest = _get_owned_contest(db, contest_id, current_user)

    raw_content = ""
    if csv_file is not None and csv_file.filename:
        data_bytes = await csv_file.read()
        raw_content = data_bytes.decode("utf-8-sig", errors="replace")
    elif csv_text.strip():
        raw_content = csv_text.lstrip("\ufeff")

    if not raw_content.strip():
        flash(request, "Vui lòng chọn file CSV hoặc dán nội dung CSV.", "error")
        return RedirectResponse(f"/organizer/contests/{contest_id}", status_code=303)

    reader = csv.DictReader(io.StringIO(raw_content))
    if not reader.fieldnames:
        flash(request, "File CSV trống hoặc không có dòng tiêu đề.", "error")
        return RedirectResponse(f"/organizer/contests/{contest_id}", status_code=303)

    # Normalize fieldnames to strip whitespace
    reader.fieldnames = [f.strip().lower() for f in reader.fieldnames]
    required_cols = {"candidate_email", "score"}
    if not required_cols.issubset(set(reader.fieldnames)):
        flash(
            request,
            "CSV cần có tối thiểu các cột: candidate_email, score (tùy chọn: rank, award, skills).",
            "error",
        )
        return RedirectResponse(f"/organizer/contests/{contest_id}", status_code=303)

    success_count = 0
    errors: list[str] = []

    for row_num, row in enumerate(reader, start=2):
        email_clean = (row.get("candidate_email") or "").strip().lower()
        if not email_clean:
            errors.append(f"Dòng {row_num}: Thiếu candidate_email.")
            continue

        candidate = db.scalar(
            select(User).where(User.email == email_clean, User.role == "candidate")
        )
        if not candidate:
            errors.append(f"Dòng {row_num}: Email '{email_clean}' chưa có tài khoản sinh viên.")
            continue

        score_raw = (row.get("score") or "").strip()
        try:
            score_val = float(score_raw)
            if not math.isfinite(score_val):
                raise ValueError
        except ValueError:
            errors.append(f"Dòng {row_num} ({email_clean}): Điểm '{score_raw}' không hợp lệ.")
            continue

        rank_raw = (row.get("rank") or "").strip()
        rank_val: int | None = None
        if rank_raw:
            try:
                rank_val = int(rank_raw)
                if rank_val <= 0:
                    raise ValueError
            except ValueError:
                errors.append(f"Dòng {row_num} ({email_clean}): Thứ hạng '{rank_raw}' phải là số nguyên dương.")
                continue

        award_val = (row.get("award") or "").strip() or None
        skills_raw = (row.get("skills") or "").strip()
        skill_pairs, skill_errs = parse_skills_string(skills_raw)
        if skill_errs:
            errors.append(f"Dòng {row_num} ({email_clean}): {' '.join(skill_errs)}")
            continue

        _upsert_entry(db, contest, candidate, score_val, rank_val, award_val, skill_pairs)
        success_count += 1

    db.commit()

    report = {"success_count": success_count, "errors": errors}
    if errors:
        flash(
            request,
            f"Import CSV hoàn tất: {success_count} dòng thành công, {len(errors)} dòng lỗi.",
            "warning",
        )
    else:
        flash(request, f"Import CSV thành công {success_count} dòng.", "success")

    return _render_contest_manage(request, db, contest, current_user, import_report=report)
