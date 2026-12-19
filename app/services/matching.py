"""Skill-based job matching service for ranking open postings for candidates."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Application, JobPosting, JobPostingSkill
from app.services import skill_stats


def calculate_match(
    candidate_skills: dict[str, int],
    required_skills: list[tuple[str, int]],
) -> dict:
    """Compute percentage match = avg(min(candidate_level / min_level, 1)) * 100.

    Missing skills contribute 0. Returns score_percent, missing_skills, and matched_skills.
    """
    if not required_skills:
        return {"score_percent": 100.0, "missing_skills": [], "matched_skills": []}

    ratios: list[float] = []
    missing: list[dict] = []
    matched: list[dict] = []

    for skill_name, min_level in required_skills:
        current = int(candidate_skills.get(skill_name, 0))
        if min_level <= 0:
            ratio = 1.0 if skill_name in candidate_skills else 0.0
        else:
            ratio = min(current / min_level, 1.0)
        ratios.append(ratio)

        if current >= min_level and (min_level > 0 or skill_name in candidate_skills):
            matched.append({"name": skill_name, "required": min_level, "current": current})
        else:
            missing.append({"name": skill_name, "required": min_level, "current": current})

    avg_pct = round((sum(ratios) / len(ratios)) * 100.0, 1)
    return {
        "score_percent": avg_pct,
        "missing_skills": missing,
        "matched_skills": matched,
    }


def rank_jobs_for_candidate(db: Session, candidate_id: int) -> list[dict]:
    """Rank all open job postings for a candidate by match percentage descending."""
    pinned_skills = skill_stats.get_pinned_skill_stats(db, candidate_id)
    cand_skill_map = {s["name"]: int(s["level"]) for s in pinned_skills}

    postings = db.scalars(
        select(JobPosting)
        .where(JobPosting.status == "open")
        .options(
            selectinload(JobPosting.poster),
            selectinload(JobPosting.required_skills).selectinload(JobPostingSkill.skill),
        )
        .order_by(JobPosting.created_at.desc())
    ).all()

    apps = db.scalars(
        select(Application).where(Application.candidate_id == candidate_id)
    ).all()
    app_by_posting = {a.posting_id: a for a in apps}

    ranked: list[dict] = []
    for p in postings:
        req_pairs = [(rs.skill.name, int(rs.min_level)) for rs in p.required_skills]
        match_info = calculate_match(cand_skill_map, req_pairs)
        ranked.append(
            {
                "posting": p,
                "score_percent": match_info["score_percent"],
                "missing_skills": match_info["missing_skills"],
                "matched_skills": match_info["matched_skills"],
                "application": app_by_posting.get(p.id),
            }
        )

    ranked.sort(key=lambda item: (item["score_percent"], item["posting"].created_at), reverse=True)
    return ranked
