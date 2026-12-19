"""CV generation (deterministic offline template + optional LLM), numeric validator, safe Markdown."""

from __future__ import annotations

import html
import json
import logging
import re
from collections.abc import Callable
from typing import Any

from markupsafe import Markup
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import GeneratedCV
from app.security import is_safe_http_url
from app.services import cv_payload

logger = logging.getLogger(__name__)

_NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")
_LIST_ORDINAL_LINE_RE = re.compile(r"^(\s*(?:#{1,3}\s+)?)\d+\.\s+", re.MULTILINE)
_BOLD_RE = re.compile(r"\*\*([^*]+)\*\*")
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\((https?://[^\s)]+)\)")

LLM_SYSTEM_PROMPT = (
    "Bạn là trợ lý biên tập CV tiếng Việt. "
    "CHỈ được sử dụng dữ liệu có trong JSON đầu vào. "
    "TUYỆT ĐỐI KHÔNG thêm bất kỳ thành tích, kỹ năng, mốc thời gian, hay con số nào không xuất hiện trong JSON đầu vào. "
    "Giữ nguyên ý nghĩa phần bio của sinh viên, chỉ biên tập văn phong mạch lạc. "
    "Xuất kết quả bằng Markdown tiếng Việt gồm các mục: Giới thiệu, Kỹ năng, Thành tích cuộc thi, Sản phẩm, Tổng quan."
)


def _normalize_number(token: str) -> str:
    """Normalize numeric strings so 92.0 and 92 compare equal."""
    if "." in token:
        try:
            f = float(token)
            if f.is_integer():
                return str(int(f))
            return f"{f:g}"
        except ValueError:
            return token
    try:
        return str(int(token))
    except ValueError:
        return token


def _extract_payload_numbers(obj: Any) -> set[str]:
    """Collect every numeric token present anywhere in the structured CV payload."""
    nums: set[str] = set()
    if isinstance(obj, bool) or obj is None:
        return nums
    if isinstance(obj, (int, float)):
        nums.add(_normalize_number(str(obj)))
        return nums
    if isinstance(obj, str):
        for match in _NUMBER_RE.findall(obj):
            nums.add(_normalize_number(match))
        return nums
    if isinstance(obj, dict):
        for val in obj.values():
            nums.update(_extract_payload_numbers(val))
        return nums
    if isinstance(obj, (list, tuple, set)):
        for item in obj:
            nums.update(_extract_payload_numbers(item))
        return nums
    return nums


def validate_cv_numbers(cv_md: str, payload: dict) -> tuple[bool, list[str]]:
    """Verify every number in generated CV text exists in the source payload (or narrow whitelist)."""
    allowed = _extract_payload_numbers(payload)

    # Strip whitelisted structural markers before scanning numbers:
    # 1) Leading Markdown ordered list / numbered heading indices ("1. ", "## 2. ")
    scrubbed = _LIST_ORDINAL_LINE_RE.sub(r"\1", cv_md)
    # 2) Explicit skill scale denominator "/100" when skills exist
    if payload.get("skills"):
        scrubbed = scrubbed.replace("/100", "/SCALE")

    unexpected: list[str] = []
    for raw_num in _NUMBER_RE.findall(scrubbed):
        norm = _normalize_number(raw_num)
        if norm not in allowed:
            unexpected.append(raw_num)

    return (len(unexpected) == 0), unexpected


def _fmt_score(score: float) -> str:
    return str(int(score)) if float(score).is_integer() else f"{score:g}"


def render_template_cv(payload: dict) -> str:
    """Render deterministic Vietnamese Markdown CV completely offline."""
    cand = payload.get("candidate", {})
    name = cand.get("display_name") or "Ứng viên"
    full_custom = " ".join(p for p in [cand.get("last_name") or "", cand.get("first_name") or ""] if p).strip()
    if full_custom and not cand.get("display_name"):
        name = full_custom
    headline = cand.get("headline") or ""
    school = cand.get("school") or ""
    bio = (payload.get("bio") or "").strip()
    links = payload.get("links") or {}
    expertise = payload.get("expertise") or {}

    lines: list[str] = [f"# CV — {name}"]
    meta_parts = [p for p in [headline, school, cand.get("province") or "", f"Tribe {cand['tribe']}" if cand.get("tribe") else ""] if p]
    if meta_parts:
        lines.append(" · ".join(meta_parts))
    personal_bits = [
        f"Ngày sinh: {cand['date_of_birth']}" if cand.get("date_of_birth") else "",
        f"Giới tính: {cand['gender']}" if cand.get("gender") else "",
        f"Khu vực: {cand['province']}" if cand.get("province") else "",
    ]
    personal_bits = [b for b in personal_bits if b]
    if personal_bits:
        lines.append(" | ".join(personal_bits))
    link_bits = [
        f"[LinkedIn]({links['linkedin']})" if links.get("linkedin") else "",
        f"[Facebook]({links['facebook']})" if links.get("facebook") else "",
        f"[Instagram]({links['instagram']})" if links.get("instagram") else "",
        f"[CV đính kèm]({links['cv_url']})" if links.get("cv_url") else "",
    ]
    link_bits = [b for b in link_bits if b]
    if link_bits:
        lines.append(" · ".join(link_bits))
    if links.get("cv_file_name"):
        lines.append(f"Tệp CV đã tải lên: {links['cv_file_name']}")
    lines.append("")

    # 1. Giới thiệu (giữ nguyên bio của sinh viên)
    lines.append("## Giới thiệu")
    lines.append(bio if bio else "Chưa cập nhật phần giới thiệu cá nhân.")
    lines.append("")

    # 1b. Chuyên môn & Lĩnh vực
    primary_field = expertise.get("primary_field") or ""
    sub_fields = expertise.get("sub_fields") or []
    selected_skills = expertise.get("selected_skills") or []
    if primary_field or sub_fields or selected_skills:
        lines.append("## Chuyên môn")
        if primary_field:
            lines.append(f"- **Lĩnh vực chính:** {primary_field}")
        if sub_fields:
            lines.append(f"- **Chuyên ngành / Hướng phát triển:** {', '.join(sub_fields)}")
        if selected_skills:
            lines.append(f"- **Kỹ năng nổi bật tự chọn:** {', '.join(selected_skills)}")
        lines.append("")

    # 2. Kỹ năng (từ bài thi đã ghim)
    lines.append("## Kỹ năng")
    skills = payload.get("skills") or []
    if skills:
        for sk in skills:
            lines.append(
                f"- **{sk['name']}**: {sk['level']}/100 ({sk['evidence_count']} minh chứng từ bài thi đã ghim)"
            )
    else:
        lines.append("- Chưa có kỹ năng nào được ghim từ cuộc thi.")
    lines.append("")

    # 3. Thành tích cuộc thi
    lines.append("## Thành tích cuộc thi")
    entries = payload.get("entries") or []
    self_contests = payload.get("self_contests") or []
    if entries:
        for e in entries:
            parts = [f"Điểm {_fmt_score(e['score'])}"]
            if e.get("rank") is not None and e.get("total"):
                parts.append(f"Hạng {e['rank']}/{e['total']}")
                if e.get("top_percent") is not None:
                    parts.append(f"Top {e['top_percent']}%")
            elif e.get("rank") is not None:
                parts.append(f"Hạng {e['rank']}")
            if e.get("award"):
                parts.append(f"Giải thưởng: {e['award']}")
            if e.get("verified"):
                parts.append("Đã xác thực bởi Hustlyspace")
            skills_str = f" — Kỹ năng: {', '.join(e['skills'])}" if e.get("skills") else ""
            lines.append(f"- **{e['contest']}** ({e['field']}): {', '.join(parts)}{skills_str}")
    if self_contests:
        for sc in self_contests:
            role_label = "Tổ chức" if sc.get("role_type") == "organizer" else "Tham gia"
            extra = [role_label]
            if sc.get("field"):
                extra.append(sc["field"])
            if sc.get("year"):
                extra.append(sc["year"])
            if sc.get("award"):
                extra.append(f"Giải thưởng: {sc['award']}")
            desc_part = f" — {sc['description']}" if sc.get("description") else ""
            lines.append(f"- **{sc['title']}** ({', '.join(extra)}, tự khai báo){desc_part}")
    if not entries and not self_contests:
        lines.append("- Chưa ghim kết quả cuộc thi nào.")
    lines.append("")

    # 4. Sản phẩm & Dự án
    lines.append("## Sản phẩm")
    submissions = payload.get("submissions") or []
    self_projects = payload.get("self_projects") or []
    if submissions:
        for sub in submissions:
            role_part = f" — Vai trò: {sub['role']}" if sub.get("role") else ""
            desc_part = f": {sub['description']}" if sub.get("description") else ""
            url_part = f" ({sub['url']})" if sub.get("url") else ""
            lines.append(f"- **{sub['title']}** [{sub['kind']}]{role_part}{desc_part}{url_part}")
    if self_projects:
        for sp in self_projects:
            role_part = f" — Vai trò: {sp['role']}" if sp.get("role") else ""
            tech_part = f" [{sp['tech_stack']}]" if sp.get("tech_stack") else ""
            desc_part = f": {sp['description']}" if sp.get("description") else ""
            url_part = f" ({sp['url']})" if sp.get("url") else ""
            lines.append(f"- **{sp['title']}** (tự khai báo){tech_part}{role_part}{desc_part}{url_part}")
    if not submissions and not self_projects:
        lines.append("- Chưa ghim sản phẩm dự thi nào.")
    lines.append("")

    # 5. Tổng quan
    totals = payload.get("totals") or {}
    lines.append("## Tổng quan")
    lines.append(f"- Số cuộc thi đã ghim: {totals.get('contests', 0)}")
    lines.append(f"- Số giải thưởng: {totals.get('awards', 0)}")
    lines.append(f"- Số bài thi đã xác thực bởi Hustlyspace: {totals.get('verified_entries', 0)}")

    return "\n".join(lines).strip() + "\n"


def _call_anthropic_llm(payload: dict, *, api_key: str, model: str, timeout: float = 20.0) -> str:
    """Optional Anthropic LLM provider, imported lazily only when enabled."""
    import anthropic  # type: ignore[import-not-found]

    client = anthropic.Anthropic(api_key=api_key, timeout=timeout)
    response = client.messages.create(
        model=model,
        max_tokens=1500,
        system=LLM_SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": (
                    "Hãy biên tập bản CV Markdown tiếng Việt từ dữ liệu JSON dưới đây:\n\n"
                    + json.dumps(payload, ensure_ascii=False, indent=2)
                ),
            }
        ],
    )
    chunks: list[str] = []
    for block in getattr(response, "content", []):
        text_val = getattr(block, "text", None)
        if text_val:
            chunks.append(text_val)
    return "\n".join(chunks).strip()


def generate(
    payload: dict,
    *,
    provider: str | None = None,
    llm_callable: Callable[[dict], str] | None = None,
) -> tuple[str, str]:
    """Generate CV Markdown and validate numeric grounding; return (content_md, actual_provider)."""
    cfg = get_settings()
    chosen = (provider or cfg.cv_provider or "template").strip().lower()

    if chosen == "llm":
        try:
            if llm_callable is not None:
                llm_md = llm_callable(payload)
            elif cfg.anthropic_api_key:
                llm_md = _call_anthropic_llm(
                    payload, api_key=cfg.anthropic_api_key, model=cfg.cv_model
                )
            else:
                logger.warning("CV_PROVIDER=llm requested without ANTHROPIC_API_KEY; falling back to template.")
                llm_md = ""

            if llm_md and llm_md.strip():
                ok, unexpected = validate_cv_numbers(llm_md, payload)
                if ok:
                    return llm_md.strip() + "\n", "llm"
                logger.warning(
                    "LLM CV output rejected due to ungrounded numbers (%d unexpected); falling back to template.",
                    len(unexpected),
                )
        except Exception as exc:
            logger.warning("LLM CV generation failed (%s); falling back to template.", type(exc).__name__)

    template_md = render_template_cv(payload)
    ok, unexpected = validate_cv_numbers(template_md, payload)
    if not ok:
        logger.warning("Template CV numeric check reported unexpected tokens: %s", unexpected)
    return template_md, "template"


def generate_and_save_cv(
    db: Session,
    candidate_id: int,
    *,
    provider: str | None = None,
    llm_callable: Callable[[dict], str] | None = None,
) -> GeneratedCV:
    """Build payload from pinned items, generate CV, validate, and persist next version."""
    payload = cv_payload.build(db, candidate_id)
    content_md, actual_provider = generate(payload, provider=provider, llm_callable=llm_callable)

    max_ver = db.scalar(
        select(func.coalesce(func.max(GeneratedCV.version), 0)).where(
            GeneratedCV.candidate_id == candidate_id
        )
    )
    next_version = int(max_ver or 0) + 1

    cv = GeneratedCV(
        candidate_id=candidate_id,
        version=next_version,
        content_md=content_md,
        source_snapshot=payload,
        provider=actual_provider,
        is_stale=False,
    )
    db.add(cv)
    db.commit()
    db.refresh(cv)
    return cv


def _format_inline_safe(escaped_text: str) -> str:
    """Apply safe bold and http(s) link formatting to already HTML-escaped text."""
    # Preserve link tags with placeholders so bold regex never mutates href attributes.
    anchors: list[str] = []

    def _link_repl(match: re.Match[str]) -> str:
        label = match.group(1)
        url = match.group(2)
        if not is_safe_http_url(url):
            return label
        token = f"\x00ANCHOR{len(anchors)}\x00"
        anchors.append(f'<a href="{url}" target="_blank" rel="noopener noreferrer">{label}</a>')
        return token

    text = _MD_LINK_RE.sub(_link_repl, escaped_text)
    text = _BOLD_RE.sub(r"<strong>\1</strong>", text)
    for idx, anchor_html in enumerate(anchors):
        text = text.replace(f"\x00ANCHOR{idx}\x00", anchor_html)
    return text


def render_safe_markdown(md_text: str | None) -> Markup:
    """Safely render a limited Markdown subset (headings, lists, paragraphs, bold) after HTML-escaping."""
    if not md_text:
        return Markup("")

    out: list[str] = []
    in_list = False

    def _close_list() -> None:
        nonlocal in_list
        if in_list:
            out.append("</ul>")
            in_list = False

    for raw_line in md_text.splitlines():
        line = raw_line.strip()
        if not line:
            _close_list()
            continue

        escaped = html.escape(line)
        if escaped.startswith("### "):
            _close_list()
            out.append(f"<h3>{_format_inline_safe(escaped[4:])}</h3>")
        elif escaped.startswith("## "):
            _close_list()
            out.append(f"<h2>{_format_inline_safe(escaped[3:])}</h2>")
        elif escaped.startswith("# "):
            _close_list()
            out.append(f"<h1>{_format_inline_safe(escaped[2:])}</h1>")
        elif escaped.startswith("- ") or escaped.startswith("* "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{_format_inline_safe(escaped[2:])}</li>")
        else:
            _close_list()
            out.append(f"<p>{_format_inline_safe(escaped)}</p>")

    _close_list()
    return Markup("\n".join(out))
