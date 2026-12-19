"""SQL-backed skill and contest statistics computed strictly from pinned items."""

from __future__ import annotations

import math

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import (
    Contest,
    ContestEntry,
    EntrySkill,
    PinnedItem,
    Skill,
    Submission,
    SubmissionMember,
)


def get_pinned_entry_stats(db: Session, user_id: int) -> list[dict]:
    """Return stats for each pinned contest entry (only from contests allowing public pins)."""
    pins = db.scalars(
        select(PinnedItem)
        .where(PinnedItem.user_id == user_id, PinnedItem.item_type == "entry")
        .order_by(PinnedItem.position.asc(), PinnedItem.id.asc())
    ).all()
    if not pins:
        return []

    pinned_entry_ids = [p.item_id for p in pins]
    entries = db.scalars(
        select(ContestEntry)
        .join(Contest, Contest.id == ContestEntry.contest_id)
        .where(
            ContestEntry.id.in_(pinned_entry_ids),
            ContestEntry.candidate_id == user_id,
            Contest.allow_public_pin == True,  # noqa: E712
            Contest.status != "draft",
        )
        .options(
            selectinload(ContestEntry.contest).selectinload(Contest.organizer),
            selectinload(ContestEntry.entry_skills).selectinload(EntrySkill.skill),
        )
    ).all()

    entry_by_id = {e.id: e for e in entries}
    contest_ids = sorted({e.contest_id for e in entries})

    totals_map: dict[int, int] = {}
    if contest_ids:
        rows = db.execute(
            select(ContestEntry.contest_id, func.count(ContestEntry.id))
            .where(ContestEntry.contest_id.in_(contest_ids))
            .group_by(ContestEntry.contest_id)
        ).all()
        totals_map = {int(cid): int(cnt) for cid, cnt in rows}

    results: list[dict] = []
    for p in pins:
        entry = entry_by_id.get(p.item_id)
        if not entry:
            continue
        total_participants = totals_map.get(entry.contest_id, 0)
        top_percent: int | None = None
        if entry.rank is not None and total_participants > 0:
            top_percent = math.ceil((entry.rank / total_participants) * 100)

        skill_names = sorted(es.skill.name for es in entry.entry_skills)
        organizer_name = (
            (entry.contest.organizer.org_name or entry.contest.organizer.display_name)
            if entry.contest.organizer
            else "Hustlyspace"
        )
        ach_date = entry.contest.end_date or (
            entry.verified_at.date() if entry.verified_at else entry.created_at.date()
        )
        results.append(
            {
                "entry_id": entry.id,
                "contest_id": entry.contest_id,
                "contest": entry.contest.title,
                "field": entry.contest.field,
                "organizer": organizer_name,
                "achievement_date": ach_date,
                "score": float(entry.score),
                "rank": entry.rank,
                "total_participants": total_participants,
                "top_percent": top_percent,
                "award": entry.award or "",
                "verified": bool(entry.verified),
                "skills": skill_names,
            }
        )
    return results


def get_pinned_skill_stats(db: Session, user_id: int) -> list[dict]:
    """Aggregate MAX skill level and evidence_count across pinned entries via SQL."""
    rows = db.execute(
        select(
            Skill.id,
            Skill.name,
            func.max(EntrySkill.level).label("max_level"),
            func.count(func.distinct(EntrySkill.entry_id)).label("evidence_count"),
        )
        .join(EntrySkill, EntrySkill.skill_id == Skill.id)
        .join(ContestEntry, ContestEntry.id == EntrySkill.entry_id)
        .join(Contest, Contest.id == ContestEntry.contest_id)
        .join(
            PinnedItem,
            (PinnedItem.item_id == ContestEntry.id)
            & (PinnedItem.item_type == "entry")
            & (PinnedItem.user_id == user_id),
        )
        .where(
            ContestEntry.candidate_id == user_id,
            Contest.allow_public_pin == True,  # noqa: E712
            Contest.status != "draft",
        )
        .group_by(Skill.id, Skill.name)
        .order_by(
            func.max(EntrySkill.level).desc(),
            func.count(func.distinct(EntrySkill.entry_id)).desc(),
            Skill.name.asc(),
        )
    ).all()

    return [
        {
            "skill_id": int(row.id),
            "name": row.name,
            "level": int(row.max_level),
            "evidence_count": int(row.evidence_count),
        }
        for row in rows
    ]


def get_pinned_totals(db: Session, user_id: int) -> dict[str, int]:
    """Compute pinned contests count, awards count, and verified entries count."""
    entry_rows = db.execute(
        select(
            ContestEntry.contest_id,
            ContestEntry.award,
            ContestEntry.verified,
        )
        .join(Contest, Contest.id == ContestEntry.contest_id)
        .join(
            PinnedItem,
            (PinnedItem.item_id == ContestEntry.id)
            & (PinnedItem.item_type == "entry")
            & (PinnedItem.user_id == user_id),
        )
        .where(
            ContestEntry.candidate_id == user_id,
            Contest.allow_public_pin == True,  # noqa: E712
            Contest.status != "draft",
        )
    ).all()

    pinned_contest_ids = {int(r.contest_id) for r in entry_rows}

    # Include directly pinned contests that the user participated in and allow public pin
    direct_contest_rows = db.scalars(
        select(Contest.id)
        .join(
            PinnedItem,
            (PinnedItem.item_id == Contest.id)
            & (PinnedItem.item_type == "contest")
            & (PinnedItem.user_id == user_id),
        )
        .join(
            ContestEntry,
            (ContestEntry.contest_id == Contest.id)
            & (ContestEntry.candidate_id == user_id),
        )
        .where(
            Contest.allow_public_pin == True,  # noqa: E712
            Contest.status != "draft",
        )
        .distinct()
    ).all()
    pinned_contest_ids.update(int(cid) for cid in direct_contest_rows)

    awards = sum(1 for r in entry_rows if (r.award or "").strip())
    verified_entries = sum(1 for r in entry_rows if r.verified)

    return {
        "contests": len(pinned_contest_ids),
        "awards": awards,
        "verified_entries": verified_entries,
    }


def get_pinned_submissions(db: Session, user_id: int) -> list[dict]:
    """Return pinned submissions (only from contests allowing public pins and not draft)."""
    pins = db.scalars(
        select(PinnedItem)
        .where(PinnedItem.user_id == user_id, PinnedItem.item_type == "submission")
        .order_by(PinnedItem.position.asc(), PinnedItem.id.asc())
    ).all()
    if not pins:
        return []

    sub_ids = [p.item_id for p in pins]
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
        .options(
            selectinload(Submission.entry).selectinload(ContestEntry.contest),
            selectinload(Submission.entry)
            .selectinload(ContestEntry.entry_skills)
            .selectinload(EntrySkill.skill),
            selectinload(Submission.members).selectinload(SubmissionMember.user),
        )
    ).all()

    sub_by_id = {s.id: s for s in subs}
    results: list[dict] = []
    for p in pins:
        sub = sub_by_id.get(p.item_id)
        if not sub:
            continue
        url = (sub.url or "").strip()
        url_lower = url.lower()
        is_github = "github.com" in url_lower
        has_demo = bool(url) and (not is_github or sub.kind in {"demo", "design"})
        my_role = next((m.role_text for m in sub.members if m.user_id == user_id), "")
        skills = sorted({es.skill.name for es in sub.entry.entry_skills})
        results.append(
            {
                "id": sub.id,
                "entry_id": sub.entry_id,
                "title": sub.title,
                "description": sub.description,
                "url": url,
                "kind": sub.kind,
                "role_text": my_role,
                "team_size": len(sub.members),
                "contest_id": sub.entry.contest_id,
                "contest_title": sub.entry.contest.title,
                "contest_field": sub.entry.contest.field,
                "verified": bool(sub.entry.verified),
                "is_github": is_github,
                "has_demo": has_demo,
                "skills": skills,
            }
        )
    return results


def get_pinned_skill_evidence(db: Session, user_id: int) -> list[dict]:
    """Build Skill -> Contest/Project -> Evidence chain strictly from pinned public items."""
    base_skills = get_pinned_skill_stats(db, user_id)
    if not base_skills:
        return []

    entries = get_pinned_entry_stats(db, user_id)
    submissions = get_pinned_submissions(db, user_id)

    subs_by_entry: dict[int, list[dict]] = {}
    for s in submissions:
        subs_by_entry.setdefault(s["entry_id"], []).append(s)

    # Fetch exact per-(entry_id, skill_id) levels for pinned entries
    entry_ids = [e["entry_id"] for e in entries]
    level_rows = (
        db.execute(
            select(EntrySkill.entry_id, EntrySkill.skill_id, EntrySkill.level).where(
                EntrySkill.entry_id.in_(entry_ids)
            )
        ).all()
        if entry_ids
        else []
    )
    entry_skill_level: dict[tuple[int, int], int] = {
        (int(r.entry_id), int(r.skill_id)): int(r.level) for r in level_rows
    }

    evidence_list: list[dict] = []
    for sk in base_skills:
        sid = sk["skill_id"]
        items: list[dict] = []
        any_verified = False
        for e in entries:
            lvl = entry_skill_level.get((e["entry_id"], sid))
            if lvl is None:
                continue
            if e["verified"]:
                any_verified = True
            linked_subs = subs_by_entry.get(e["entry_id"], [])
            items.append(
                {
                    "contest_id": e["contest_id"],
                    "contest_title": e["contest"],
                    "contest_field": e["field"],
                    "organizer": e["organizer"],
                    "award": e["award"],
                    "rank": e["rank"],
                    "score": e["score"],
                    "level": lvl,
                    "verified": e["verified"],
                    "submissions": linked_subs,
                }
            )
        evidence_list.append(
            {
                "skill_id": sid,
                "name": sk["name"],
                "level": sk["level"],
                "evidence_count": sk["evidence_count"],
                "verification_tier": "organizer_verified" if any_verified else "evidence_backed",
                "evidences": items,
            }
        )
    return evidence_list
