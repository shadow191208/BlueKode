"""Canonical options and JSON parsing helpers for the student profile editor."""

from __future__ import annotations

import json

TRIBES: list[dict[str, str]] = [
    {"key": "ferno", "label": "Ferno", "color": "#f97316", "tagline": "Nhiệt huyết & Tiên phong"},
    {"key": "ocea", "label": "Ocea", "color": "#38bdf8", "tagline": "Sâu sắc & Linh hoạt"},
    {"key": "jade", "label": "Jade", "color": "#22c55e", "tagline": "Cân bằng & Phát triển"},
    {"key": "aura", "label": "Aura", "color": "#eab308", "tagline": "Sáng tạo & Tỏa sáng"},
]

VALID_TRIBES = {t["key"] for t in TRIBES}
TRIBE_BY_KEY = {t["key"]: t for t in TRIBES}

GENDERS: list[str] = ["Nam", "Nữ", "Khác", "Không muốn tiết lộ"]
VALID_GENDERS = set(GENDERS)

PROVINCES: list[str] = [
    "Hà Nội",
    "TP. Hồ Chí Minh",
    "Đà Nẵng",
    "Hải Phòng",
    "Cần Thơ",
    "Hưng Yên",
    "Bắc Ninh",
    "Hải Dương",
    "Quảng Ninh",
    "Thái Nguyên",
    "Nam Định",
    "Thái Bình",
    "Ninh Bình",
    "Thanh Hóa",
    "Nghệ An",
    "Thừa Thiên Huế",
    "Quảng Nam",
    "Khánh Hòa",
    "Lâm Đồng",
    "Bình Dương",
    "Đồng Nai",
    "Bà Rịa - Vũng Tàu",
    "An Giang",
    "Khác",
]

UNIVERSITIES: list[str] = [
    "Trường Đại học Công nghệ, ĐHQGHN",
    "Đại học Bách khoa Hà Nội",
    "Trường Đại học Kinh tế Quốc dân",
    "Trường Đại học Ngoại thương",
    "Học viện Công nghệ Bưu chính Viễn thông",
    "Trường Đại học FPT",
    "Trường Đại học Khoa học Tự nhiên, ĐHQGHN",
    "Trường Đại học Bách khoa, ĐHQG-HCM",
    "Trường Đại học Công nghệ Thông tin, ĐHQG-HCM",
    "Trường Đại học Khoa học Tự nhiên, ĐHQG-HCM",
    "Trường Đại học Kinh tế TP.HCM (UEH)",
    "Trường Đại học Bách khoa, ĐH Đà Nẵng",
    "Đại học RMIT Việt Nam",
    "Đại học VinUni",
]

FIELDS_AND_SUBFIELDS: dict[str, list[str]] = {
    "Công nghệ": [
        "Phát triển phần mềm",
        "Web Development",
        "Frontend Development",
        "Backend Development",
        "Full Stack Development",
        "Mobile Development",
        "Artificial Intelligence",
        "Machine Learning",
        "Deep Learning",
        "Natural Language Processing",
        "Computer Vision",
        "Khoa học dữ liệu",
        "Data Analytics",
        "Data Engineering",
        "An ninh mạng",
        "Cloud Computing",
        "DevOps",
        "Blockchain",
        "IoT",
        "Automation",
        "Robotics Software",
        "Information Systems",
        "Enterprise Systems",
        "UI/UX Tech",
        "AR/VR",
        "Quantum Computing",
        "Human-Computer Interaction",
        "Digital Transformation",
    ],
    "Kinh doanh": [
        "Business Strategy",
        "Product Management",
        "Entrepreneurship",
        "Finance & Banking",
        "Accounting",
        "Supply Chain",
        "Operations",
        "Sales & BD",
        "Consulting",
        "E-commerce",
    ],
    "Thiết kế": [
        "UI/UX Design",
        "Product Design",
        "Graphic Design",
        "Brand Identity",
        "Motion Graphics",
        "3D Design",
        "Illustration",
    ],
    "Truyền thông & Marketing": [
        "Digital Marketing",
        "Content Strategy",
        "Social Media",
        "SEO/SEM",
        "Public Relations",
        "Event Management",
        "Growth Marketing",
    ],
    "Khoa học & Kỹ thuật": [
        "Cơ khí",
        "Điện - Điện tử",
        "Tự động hóa",
        "Vật liệu mới",
        "Sinh học",
        "Môi trường",
    ],
}

MAX_SELECTED_SKILLS = 5

POPULAR_SKILLS: list[str] = [
    "Leadership",
    "Teamwork",
    "Communication",
    "Negotiation",
    "Presentation",
    "Pitching",
    "Storytelling",
    "Research",
    "Validation",
    "Strategic Thinking",
    "Problem Solving",
    "Creativity",
]

ALL_SUGGESTED_SKILLS: list[str] = POPULAR_SKILLS + [
    "Critical Thinking",
    "Project Management",
    "Time Management",
    "Public Speaking",
    "Python",
    "JavaScript",
    "TypeScript",
    "React",
    "Next.js",
    "FastAPI",
    "SQL",
    "Git",
    "Docker",
    "Data Analysis",
    "Machine Learning",
    "UI/UX Design",
    "Figma",
    "Product Sense",
]

ALL_VALID_SUBFIELDS: set[str] = {
    sf for subs in FIELDS_AND_SUBFIELDS.values() for sf in subs
}


def parse_json_list(raw: str | None) -> list[str]:
    """Safely parse a JSON array of strings from a Text DB column."""
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
    except (TypeError, ValueError):
        return []
    if not isinstance(parsed, list):
        return []
    seen: set[str] = set()
    result: list[str] = []
    for item in parsed:
        val = str(item).strip()
        if val and val not in seen:
            seen.add(val)
            result.append(val)
    return result


def dump_json_list(items: list[str]) -> str:
    """Serialize a deduplicated list of strings as compact UTF-8 JSON."""
    seen: set[str] = set()
    clean: list[str] = []
    for item in items:
        val = str(item).strip()
        if val and val not in seen:
            seen.add(val)
            clean.append(val)
    return json.dumps(clean, ensure_ascii=False)
