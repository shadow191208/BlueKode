"""SQL-backed skill and contest statistics computed strictly from pinned items."""

from __future__ import annotations

import math

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Contest, ContestEntry, EntrySkill, PinnedItem, Skill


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
            selectinload(ContestEntry.contest),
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
        results.append(
            {
                "entry_id": entry.id,
                "contest_id": entry.contest_id,
                "contest": entry.contest.title,
                "field": entry.contest.field,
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
