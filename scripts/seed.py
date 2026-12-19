"""Idempotent demo seed script (drops and recreates all tables with 3-role Hustlyspace demo data)."""

from __future__ import annotations

import os
from datetime import date, timedelta

os.environ.setdefault("SQLALCHEMY_DISABLE_CYEXTENSION", "1")

from sqlalchemy import Engine
from sqlalchemy.orm import sessionmaker

from app.db import Base, engine as default_engine
from app.models import (
    Application,
    Contest,
    ContestEntry,
    EntrySkill,
    GeneratedCV,
    InterviewInvitation,
    JobPosting,
    JobPostingSkill,
    Payment,
    PinnedItem,
    Plan,
    Profile,
    ShortlistEntry,
    Skill,
    Submission,
    SubmissionMember,
    Subscription,
    Unlock,
    User,
    utcnow,
)
from app.security import hash_password

DEMO_PASSWORD = "demo1234"


def seed_database(target_engine: Engine | None = None, *, verbose: bool = True) -> dict[str, int]:
    """Reset the database and populate complete 3-role Hustlyspace demo data."""
    eng = target_engine or default_engine
    Base.metadata.drop_all(bind=eng)
    Base.metadata.create_all(bind=eng)

    SessionMaker = sessionmaker(bind=eng, autoflush=False, autocommit=False, expire_on_commit=False)
    now = utcnow()
    pw_hash = hash_password(DEMO_PASSWORD)

    with SessionMaker() as db:
        # 1. Users (3 roles ONLY):
        #    - 2 Hustlyspace Admin members (role="admin")
        #    - 3 Enterprises / Doanh nghiệp (role="recruiter")
        #    - 8 Students / Sinh viên (role="candidate")
        admin_core = User(
            email="admin@hustlyspace.local",
            password_hash=pw_hash,
            role="admin",
            display_name="Hustlyspace Admin",
            org_name="Hustlyspace Core Team",
        )
        admin_ops = User(
            email="ops@hustlyspace.local",
            password_hash=pw_hash,
            role="admin",
            display_name="Hustlyspace Operations",
            org_name="Hustlyspace Contest Ops",
        )
        recruiter_pro = User(
            email="recruiter@hustlyspace.local",
            password_hash=pw_hash,
            role="recruiter",
            display_name="Lê Minh Tuấn",
            org_name="TechCorp Vietnam",
        )
        recruiter_basic = User(
            email="hr@finnova.local",
            password_hash=pw_hash,
            role="recruiter",
            display_name="Nguyễn Hoàng Nam",
            org_name="FinNova Labs",
        )
        recruiter_free = User(
            email="talent@nexgen.local",
            password_hash=pw_hash,
            role="recruiter",
            display_name="Trần Thu Hà",
            org_name="NexGen Studio",
        )

        candidate_specs = [
            (
                "sv1@hustlyspace.local",
                "Nguyễn Minh Nhật",
                "ĐH Bách khoa Hà Nội",
                "Sinh viên Khoa học Máy tính · Backend & AI",
                "Tôi yêu thích xây dựng hệ thống AI ứng dụng thực tế trong Fintech và giáo dục, từng tham gia nhiều hackathon sinh viên.",
                "0901000101",
                True,
            ),
            (
                "sv2@hustlyspace.local",
                "Trần Lan Anh",
                "ĐH Ngoại thương",
                "Product & UI/UX Designer · Nghiên cứu người dùng",
                "Tôi tập trung vào thiết kế trải nghiệm số dễ tiếp cận và chiến lược sản phẩm dựa trên dữ liệu thực tế.",
                "0901000102",
                True,
            ),
            (
                "sv3@hustlyspace.local",
                "Lê Quang Huy",
                "ĐH Công nghệ — ĐHQGHN",
                "Full-stack & Data Engineering",
                "Sinh viên năm cuối định hướng kỹ sư dữ liệu và phát triển web tốc độ cao bằng Python và SQL.",
                "0901000103",
                True,
            ),
            (
                "sv4@hustlyspace.local",
                "Phạm Thảo Vy",
                "ĐH Kinh tế Quốc dân",
                "Business Analyst & Financial Modeling",
                "Đam mê phân tích dữ liệu tài chính, định giá thị trường và giải quyết bài toán tăng trưởng cho SME.",
                "0901000104",
                True,
            ),
            (
                "sv5@hustlyspace.local",
                "Đỗ Đức Anh",
                "Học viện Công nghệ Bưu chính Viễn thông",
                "Machine Learning & NLP Enthusiast",
                "Tìm kiếm vị trí thực tập sinh Machine Learning để phát triển mô hình dự báo và xử lý ngôn ngữ tự nhiên tiếng Việt.",
                "0901000105",
                True,
            ),
            (
                "sv6@hustlyspace.local",
                "Vũ Khánh Linh",
                "ĐH Khoa học Tự nhiên",
                "Sinh viên Khoa học Dữ liệu",
                "Đang nghiên cứu chuyên sâu về thống kê ứng dụng và khai phá dữ liệu học thuật.",
                "0901000106",
                False,
            ),
            (
                "sv7@hustlyspace.local",
                "Bùi Gia Bảo",
                "ĐH Bách khoa TP.HCM",
                "Web & Systems Developer",
                "Thích tham gia các cuộc thi lập trình và tối ưu hiệu năng backend.",
                "0901000107",
                False,
            ),
            (
                "sv8@hustlyspace.local",
                "Hoàng Mai Chi",
                "ĐH FPT Hà Nội",
                "UX Researcher & Content Strategist",
                "Quan tâm tới thiết kế giao diện thân thiện cho người cao tuổi và dịch vụ công.",
                "0901000108",
                False,
            ),
        ]

        candidates: list[User] = []
        db.add_all([admin_core, admin_ops, recruiter_pro, recruiter_basic, recruiter_free])
        db.flush()

        for email, name, school, headline, bio, phone, open_to_work in candidate_specs:
            u = User(
                email=email,
                password_hash=pw_hash,
                role="candidate",
                display_name=name,
                org_name=None,
            )
            db.add(u)
            db.flush()
            db.add(
                Profile(
                    user_id=u.id,
                    bio=bio,
                    school=school,
                    headline=headline,
                    contact_email=email,
                    contact_phone=phone,
                    visibility="public",
                    open_to_work=open_to_work,
                    updated_at=now,
                )
            )
            candidates.append(u)

        # 2. 12 Skills
        skill_names = [
            "Python",
            "SQL",
            "JavaScript",
            "Machine Learning",
            "UI/UX",
            "Data Analysis",
            "FastAPI",
            "Financial Modeling",
            "Market Sizing",
            "Figma",
            "Product Strategy",
            "Pitching",
        ]
        skills: dict[str, Skill] = {}
        for s_name in skill_names:
            sk = Skill(name=s_name)
            db.add(sk)
            skills[s_name] = sk
        db.flush()

        # 3. 4 Contests managed by Hustlyspace Admin (1 with allow_public_pin=False)
        c1 = Contest(
            organizer_id=admin_core.id,
            title="HACK@HUSTLY 2026 — Product & AI Challenge",
            field="Công nghệ & AI",
            description="Thử thách xây dựng sản phẩm AI giải quyết bài toán giáo dục và tuyển dụng sinh viên trong 48 giờ do Hustlyspace điều phối.",
            start_date=date(2026, 11, 1),
            end_date=date(2026, 12, 20),
            status="open",
            allow_public_pin=True,
        )
        c2 = Contest(
            organizer_id=admin_core.id,
            title="Vietnam Fintech Challenge 2026",
            field="Fintech",
            description="Cuộc thi xây dựng mô hình chấm điểm tín dụng và giải pháp tài chính số cho hộ kinh doanh nhỏ.",
            start_date=date(2026, 9, 10),
            end_date=date(2026, 10, 25),
            status="closed",
            allow_public_pin=True,
        )
        c3 = Contest(
            organizer_id=admin_ops.id,
            title="Designathon 2026 — Healthcare UX",
            field="Thiết kế & UI/UX",
            description="48 giờ nghiên cứu người dùng và thiết kế lại trải nghiệm đặt lịch khám y tế cho người cao tuổi.",
            start_date=date(2026, 8, 5),
            end_date=date(2026, 8, 20),
            status="closed",
            allow_public_pin=True,
        )
        c4 = Contest(
            organizer_id=admin_ops.id,
            title="Internal AI Security Cup 2026 (Nội bộ)",
            field="An ninh mạng & AI",
            description="Cuộc thi đánh giá bảo mật mô hình nội bộ. Hustlyspace tạm tắt quyền ghim kết quả công khai theo quy định bảo mật.",
            start_date=date(2026, 7, 1),
            end_date=date(2026, 7, 15),
            status="closed",
            allow_public_pin=False,
        )
        db.add_all([c1, c2, c3, c4])
        db.flush()

        def _add_entry(
            contest: Contest,
            cand_idx: int,
            score: float,
            rank: int | None,
            award: str | None,
            verified: bool,
            skill_levels: list[tuple[str, int]],
        ) -> ContestEntry:
            entry = ContestEntry(
                contest_id=contest.id,
                candidate_id=candidates[cand_idx].id,
                score=score,
                rank=rank,
                award=award,
                verified=verified,
                verified_at=now - timedelta(days=5) if verified else None,
            )
            db.add(entry)
            db.flush()
            for s_name, lvl in skill_levels:
                db.add(EntrySkill(entry_id=entry.id, skill_id=skills[s_name].id, level=lvl))
            return entry

        # Entries for Contest 1 (7 entries)
        e_c1_0 = _add_entry(c1, 0, 94.5, 1, "Giải Nhất", True, [("Python", 92), ("FastAPI", 88), ("Machine Learning", 85)])
        e_c1_1 = _add_entry(c1, 1, 91.0, 2, "Giải Nhì", True, [("Product Strategy", 90), ("UI/UX", 86), ("Pitching", 88)])
        e_c1_2 = _add_entry(c1, 2, 88.5, 3, "Giải Ba", True, [("Python", 86), ("SQL", 90), ("JavaScript", 80)])
        e_c1_3 = _add_entry(c1, 3, 84.0, 4, None, True, [("Market Sizing", 85), ("Data Analysis", 82)])
        e_c1_4 = _add_entry(c1, 4, 82.0, 5, None, False, [("Machine Learning", 88), ("Python", 80)])
        e_c1_5 = _add_entry(c1, 5, 78.5, 6, None, False, [("Data Analysis", 84), ("SQL", 78)])
        e_c1_6 = _add_entry(c1, 6, 75.0, 7, None, False, [("JavaScript", 82), ("FastAPI", 75)])

        # Entries for Contest 2 (6 entries)
        e_c2_0 = _add_entry(c2, 0, 93.0, 1, "Quán quân Fintech", True, [("Python", 90), ("SQL", 86), ("Financial Modeling", 80)])
        e_c2_1 = _add_entry(c2, 3, 90.0, 2, "Á quân Fintech", True, [("Financial Modeling", 92), ("Market Sizing", 88), ("Data Analysis", 86)])
        e_c2_2 = _add_entry(c2, 2, 86.0, 3, "Giải Ba", True, [("SQL", 88), ("Python", 84), ("Data Analysis", 82)])
        e_c2_3 = _add_entry(c2, 4, 81.5, 4, None, True, [("Machine Learning", 84), ("Data Analysis", 80)])
        e_c2_4 = _add_entry(c2, 5, 79.0, 5, None, True, [("Data Analysis", 85), ("Python", 76)])
        e_c2_5 = _add_entry(c2, 6, 74.0, 6, None, False, [("JavaScript", 79), ("SQL", 72)])

        # Entries for Contest 3 (5 entries)
        e_c3_0 = _add_entry(c3, 1, 95.0, 1, "Best UX Award", True, [("UI/UX", 94), ("Figma", 92), ("Product Strategy", 85)])
        e_c3_1 = _add_entry(c3, 7, 89.0, 2, "Giải Nhì UX", True, [("UI/UX", 88), ("Figma", 85), ("Pitching", 82)])
        e_c3_2 = _add_entry(c3, 0, 84.5, 3, "Giải Ba UX", True, [("UI/UX", 78), ("JavaScript", 82)])
        e_c3_3 = _add_entry(c3, 2, 80.0, 4, None, False, [("JavaScript", 84), ("UI/UX", 74)])
        e_c3_4 = _add_entry(c3, 3, 77.5, 5, None, False, [("Product Strategy", 80), ("Pitching", 78)])

        # Entries for Contest 4 (5 entries, allow_public_pin=False)
        e_c4_0 = _add_entry(c4, 0, 91.0, 1, "Top 1 Nội bộ", True, [("Python", 95), ("Machine Learning", 90)])
        e_c4_1 = _add_entry(c4, 4, 87.0, 2, None, True, [("Machine Learning", 89), ("Python", 85)])
        e_c4_2 = _add_entry(c4, 2, 83.0, 3, None, True, [("SQL", 82), ("Python", 81)])
        e_c4_3 = _add_entry(c4, 6, 79.5, 4, None, False, [("JavaScript", 78), ("FastAPI", 76)])
        e_c4_4 = _add_entry(c4, 5, 76.0, 5, None, False, [("Data Analysis", 79)])

        # 4. Submissions (including team submissions)
        sub1 = Submission(
            entry_id=e_c2_0.id,
            title="FinPulse AI — Chấm điểm tín dụng SME",
            description="Mô hình đánh giá dòng tiền POS và hóa đơn điện tử hỗ trợ thẩm định khoản vay nhỏ bằng Python và SQL.",
            url="https://github.com/bluekode-demo/finpulse-ai",
            kind="code",
        )
        sub2 = Submission(
            entry_id=e_c1_0.id,
            title="Hustly Showcase & Talent Prototype",
            description="Nền tảng biến bài dự thi thành CV xác thực và cổng tìm kiếm ứng viên cho doanh nghiệp.",
            url="https://github.com/bluekode-demo/hustly-showcase",
            kind="code",
        )
        sub3 = Submission(
            entry_id=e_c3_0.id,
            title="CareFlow UX — Đặt lịch khám 3 chạm",
            description="Prototype Figma tái thiết kế quy trình đặt lịch khám cho người cao tuổi, kiểm thử thực tế với 24 người dùng.",
            url="https://example.com/careflow-figma",
            kind="design",
        )
        sub4 = Submission(
            entry_id=e_c1_4.id,
            title="VietNLP Resume Classifier",
            description="Báo cáo và mã nguồn phân loại kỹ năng từ mô tả dự án sinh viên tiếng Việt.",
            url="https://github.com/bluekode-demo/vietnlp-classifier",
            kind="report",
        )
        db.add_all([sub1, sub2, sub3, sub4])
        db.flush()

        db.add_all(
            [
                SubmissionMember(submission_id=sub1.id, user_id=candidates[0].id, role_text="Team Lead & ML Engineer"),
                SubmissionMember(submission_id=sub1.id, user_id=candidates[2].id, role_text="Data & SQL Engineer"),
                SubmissionMember(submission_id=sub1.id, user_id=candidates[3].id, role_text="Financial Analyst"),
                SubmissionMember(submission_id=sub2.id, user_id=candidates[0].id, role_text="Backend Architect"),
                SubmissionMember(submission_id=sub2.id, user_id=candidates[1].id, role_text="Product & UX Lead"),
                SubmissionMember(submission_id=sub3.id, user_id=candidates[1].id, role_text="Lead UX Designer"),
                SubmissionMember(submission_id=sub3.id, user_id=candidates[7].id, role_text="UX Researcher"),
                SubmissionMember(submission_id=sub4.id, user_id=candidates[4].id, role_text="Tác giả chính"),
            ]
        )
        db.flush()

        # 5. Pinned items (only from allow_public_pin=True contests)
        pins = [
            PinnedItem(user_id=candidates[0].id, item_type="entry", item_id=e_c1_0.id, position=1),
            PinnedItem(user_id=candidates[0].id, item_type="entry", item_id=e_c2_0.id, position=2),
            PinnedItem(user_id=candidates[0].id, item_type="submission", item_id=sub1.id, position=3),
            PinnedItem(user_id=candidates[0].id, item_type="submission", item_id=sub2.id, position=4),
            PinnedItem(user_id=candidates[0].id, item_type="contest", item_id=c1.id, position=5),
            PinnedItem(user_id=candidates[1].id, item_type="entry", item_id=e_c3_0.id, position=1),
            PinnedItem(user_id=candidates[1].id, item_type="entry", item_id=e_c1_1.id, position=2),
            PinnedItem(user_id=candidates[1].id, item_type="submission", item_id=sub3.id, position=3),
            PinnedItem(user_id=candidates[1].id, item_type="submission", item_id=sub2.id, position=4),
            PinnedItem(user_id=candidates[2].id, item_type="entry", item_id=e_c1_2.id, position=1),
            PinnedItem(user_id=candidates[2].id, item_type="entry", item_id=e_c2_2.id, position=2),
            PinnedItem(user_id=candidates[2].id, item_type="submission", item_id=sub1.id, position=3),
            PinnedItem(user_id=candidates[3].id, item_type="entry", item_id=e_c2_1.id, position=1),
            PinnedItem(user_id=candidates[3].id, item_type="entry", item_id=e_c1_3.id, position=2),
            PinnedItem(user_id=candidates[3].id, item_type="submission", item_id=sub1.id, position=3),
            PinnedItem(user_id=candidates[4].id, item_type="entry", item_id=e_c1_4.id, position=1),
            PinnedItem(user_id=candidates[4].id, item_type="entry", item_id=e_c2_3.id, position=2),
            PinnedItem(user_id=candidates[4].id, item_type="submission", item_id=sub4.id, position=3),
        ]
        db.add_all(pins)
        db.flush()

        # 6. Initial generated CVs for sv1, sv2, sv3
        db.add_all(
            [
                GeneratedCV(
                    candidate_id=candidates[0].id,
                    version=1,
                    content_md=(
                        "# CV — Nguyễn Minh Nhật\n\n"
                        "## Giới thiệu\n\n"
                        "Tôi yêu thích xây dựng hệ thống AI ứng dụng thực tế trong Fintech và giáo dục, từng tham gia nhiều hackathon sinh viên.\n\n"
                        "## Kỹ năng\n\n"
                        "- Python: 92/100 (2 minh chứng)\n"
                        "- FastAPI: 88/100 (1 minh chứng)\n"
                        "- SQL: 86/100 (1 minh chứng)\n"
                        "- Machine Learning: 85/100 (1 minh chứng)\n"
                        "- Financial Modeling: 80/100 (1 minh chứng)\n\n"
                        "## Thành tích cuộc thi\n\n"
                        "- HACK@HUSTLY 2026 — Product & AI Challenge (Công nghệ & AI): Điểm 94.5, Hạng 1/7 (Top 15%), Giải Nhất [Đã xác thực bởi Hustlyspace]\n"
                        "- Vietnam Fintech Challenge 2026 (Fintech): Điểm 93.0, Hạng 1/6 (Top 17%), Quán quân Fintech [Đã xác thực bởi Hustlyspace]\n\n"
                        "## Sản phẩm\n\n"
                        "- FinPulse AI — Chấm điểm tín dụng SME (code) — Vai trò: Team Lead & ML Engineer\n"
                        "- Hustly Showcase & Talent Prototype (code) — Vai trò: Backend Architect\n\n"
                        "## Tổng quan\n\n"
                        "- Số cuộc thi đã ghim: 2\n"
                        "- Số giải thưởng: 2\n"
                        "- Số bài thi đã xác thực bởi Hustlyspace: 2\n"
                    ),
                    source_snapshot={"seed": True, "candidate_id": candidates[0].id},
                    provider="template",
                    is_stale=False,
                    created_at=now - timedelta(days=2),
                ),
                GeneratedCV(
                    candidate_id=candidates[1].id,
                    version=1,
                    content_md=(
                        "# CV — Trần Lan Anh\n\n"
                        "## Giới thiệu\n\n"
                        "Tôi tập trung vào thiết kế trải nghiệm số dễ tiếp cận và chiến lược sản phẩm dựa trên dữ liệu thực tế.\n\n"
                        "## Kỹ năng\n\n"
                        "- UI/UX: 94/100 (2 minh chứng)\n"
                        "- Figma: 92/100 (1 minh chứng)\n"
                        "- Product Strategy: 90/100 (2 minh chứng)\n"
                        "- Pitching: 88/100 (1 minh chứng)\n\n"
                        "## Tổng quan\n\n"
                        "- Số cuộc thi đã ghim: 2\n"
                        "- Số giải thưởng: 2\n"
                        "- Số bài thi đã xác thực bởi Hustlyspace: 2\n"
                    ),
                    source_snapshot={"seed": True, "candidate_id": candidates[1].id},
                    provider="template",
                    is_stale=False,
                    created_at=now - timedelta(days=1),
                ),
                GeneratedCV(
                    candidate_id=candidates[2].id,
                    version=1,
                    content_md=(
                        "# CV — Lê Quang Huy\n\n"
                        "## Giới thiệu\n\n"
                        "Sinh viên năm cuối định hướng kỹ sư dữ liệu và phát triển web tốc độ cao bằng Python và SQL.\n\n"
                        "## Kỹ năng\n\n"
                        "- SQL: 90/100 (2 minh chứng)\n"
                        "- Python: 86/100 (2 minh chứng)\n"
                        "- Data Analysis: 82/100 (1 minh chứng)\n"
                        "- JavaScript: 80/100 (1 minh chứng)\n"
                    ),
                    source_snapshot={"seed": True, "candidate_id": candidates[2].id},
                    provider="template",
                    is_stale=False,
                    created_at=now - timedelta(days=1),
                ),
            ]
        )

        # 7. 4 Job Postings posted by Enterprises (recruiter)
        j1 = JobPosting(
            poster_id=recruiter_pro.id,
            title="Thực tập sinh Backend Python & FastAPI",
            description="Tham gia phát triển API hiệu năng cao và pipeline xử lý dữ liệu tuyển dụng.",
            location="Hà Nội (Hybrid)",
            status="open",
        )
        j2 = JobPosting(
            poster_id=recruiter_pro.id,
            title="Product Designer Intern (UI/UX & Figma)",
            description="Thiết kế giao diện ứng dụng B2B SaaS và thực hiện kiểm thử người dùng định kỳ.",
            location="Hà Nội / Remote",
            status="open",
        )
        j3 = JobPosting(
            poster_id=recruiter_basic.id,
            title="Fintech Data & Financial Analyst Intern",
            description="Phân tích dòng tiền SME, xây dựng mô hình chấm điểm tín dụng và báo cáo thị trường.",
            location="Hà Nội",
            status="open",
        )
        j4 = JobPosting(
            poster_id=recruiter_basic.id,
            title="AI / Machine Learning Research Intern",
            description="Nghiên cứu và triển khai mô hình phân loại văn bản và chấm điểm thông minh.",
            location="TP.HCM / Remote",
            status="open",
        )
        db.add_all([j1, j2, j3, j4])
        db.flush()

        db.add_all(
            [
                JobPostingSkill(posting_id=j1.id, skill_id=skills["Python"].id, min_level=80),
                JobPostingSkill(posting_id=j1.id, skill_id=skills["SQL"].id, min_level=75),
                JobPostingSkill(posting_id=j1.id, skill_id=skills["FastAPI"].id, min_level=70),
                JobPostingSkill(posting_id=j2.id, skill_id=skills["UI/UX"].id, min_level=80),
                JobPostingSkill(posting_id=j2.id, skill_id=skills["Figma"].id, min_level=80),
                JobPostingSkill(posting_id=j2.id, skill_id=skills["Product Strategy"].id, min_level=70),
                JobPostingSkill(posting_id=j3.id, skill_id=skills["Financial Modeling"].id, min_level=80),
                JobPostingSkill(posting_id=j3.id, skill_id=skills["Data Analysis"].id, min_level=75),
                JobPostingSkill(posting_id=j3.id, skill_id=skills["SQL"].id, min_level=70),
                JobPostingSkill(posting_id=j4.id, skill_id=skills["Python"].id, min_level=80),
                JobPostingSkill(posting_id=j4.id, skill_id=skills["Machine Learning"].id, min_level=80),
                JobPostingSkill(posting_id=j4.id, skill_id=skills["Data Analysis"].id, min_level=70),
            ]
        )

        # Sample application
        db.add(Application(posting_id=j1.id, candidate_id=candidates[0].id, status="submitted"))

        # 8. Plans: Basic & Pro
        plan_basic = Plan(
            code="basic",
            name="Basic",
            price_vnd=299_000,
            period_days=30,
            unlock_quota=20,
            is_active=True,
        )
        plan_pro = Plan(
            code="pro",
            name="Pro",
            price_vnd=799_000,
            period_days=30,
            unlock_quota=100,
            is_active=True,
        )
        db.add_all([plan_basic, plan_pro])
        db.flush()

        # 9. Subscriptions & Payments (Enterprises only)
        sub_pro = Subscription(
            buyer_id=recruiter_pro.id,
            plan_id=plan_pro.id,
            status="active",
            current_period_start=now - timedelta(days=5),
            current_period_end=now + timedelta(days=25),
            cancel_at_period_end=False,
        )
        # FinNova Labs: active Basic expiring in 3 days (appears in 7-day expiring admin list)
        sub_basic = Subscription(
            buyer_id=recruiter_basic.id,
            plan_id=plan_basic.id,
            status="active",
            current_period_start=now - timedelta(days=27),
            current_period_end=now + timedelta(days=3),
            cancel_at_period_end=False,
        )
        # NexGen Studio: NO subscription (to demo upgrade paywall)
        db.add_all([sub_pro, sub_basic])
        db.flush()

        db.add_all(
            [
                Payment(
                    buyer_id=recruiter_pro.id,
                    subscription_id=sub_pro.id,
                    plan_code="pro",
                    amount_vnd=799_000,
                    status="paid",
                    provider="fake",
                    provider_ref="seed-pay-recruiter-prev",
                    created_at=now - timedelta(days=35),
                    paid_at=now - timedelta(days=35),
                ),
                Payment(
                    buyer_id=recruiter_pro.id,
                    subscription_id=sub_pro.id,
                    plan_code="pro",
                    amount_vnd=799_000,
                    status="paid",
                    provider="fake",
                    provider_ref="seed-pay-recruiter-curr",
                    created_at=now - timedelta(days=5),
                    paid_at=now - timedelta(days=5),
                ),
                Payment(
                    buyer_id=recruiter_basic.id,
                    subscription_id=sub_basic.id,
                    plan_code="basic",
                    amount_vnd=299_000,
                    status="paid",
                    provider="fake",
                    provider_ref="seed-pay-finnova-curr",
                    created_at=now - timedelta(days=27),
                    paid_at=now - timedelta(days=27),
                ),
            ]
        )

        # Sample unlock: TechCorp Vietnam unlocked sv1
        db.add(
            Unlock(
                buyer_id=recruiter_pro.id,
                candidate_id=candidates[0].id,
                subscription_id=sub_pro.id,
                created_at=now - timedelta(days=2),
            )
        )

        # Sample shortlist entries & interview invitations for TechCorp Vietnam (demo workflow)
        db.add_all(
            [
                ShortlistEntry(
                    recruiter_id=recruiter_pro.id,
                    candidate_id=candidates[0].id,
                    job_posting_id=j1.id,
                    role_label="Backend Python & AI Intern",
                    status="interviewing",
                    notes="Giải Nhất HACK@HUSTLY & Quán quân Fintech. Repo FinPulse AI sạch, đã mở khóa liên hệ.",
                    created_at=now - timedelta(days=3),
                    updated_at=now - timedelta(days=1),
                ),
                ShortlistEntry(
                    recruiter_id=recruiter_pro.id,
                    candidate_id=candidates[1].id,
                    job_posting_id=j2.id,
                    role_label="Product Designer Intern",
                    status="shortlisted",
                    notes="Best UX Award với CareFlow UX, kiểm thử 24 người dùng thực tế.",
                    created_at=now - timedelta(days=2),
                    updated_at=now - timedelta(days=2),
                ),
                ShortlistEntry(
                    recruiter_id=recruiter_pro.id,
                    candidate_id=candidates[2].id,
                    job_posting_id=j1.id,
                    role_label="Backend Python & AI Intern",
                    status="discovered",
                    notes="Mạnh SQL (90) và Python (86), đồng tác giả FinPulse AI.",
                    created_at=now - timedelta(days=1),
                    updated_at=now - timedelta(days=1),
                ),
            ]
        )

        db.add_all(
            [
                InterviewInvitation(
                    recruiter_id=recruiter_pro.id,
                    candidate_id=candidates[0].id,
                    job_posting_id=j1.id,
                    job_position="Thực tập sinh Backend Python & FastAPI",
                    message="Chào Nhật, đội ngũ kỹ thuật TechCorp Vietnam rất ấn tượng với dự án FinPulse AI và thành tích Giải Nhất HACK@HUSTLY của bạn. Mời bạn trao đổi 30 phút về vị trí Thực tập sinh Backend.",
                    proposed_date=(now + timedelta(days=3)).strftime("%Y-%m-%d 10:00"),
                    status="pending",
                    created_at=now - timedelta(days=1),
                    updated_at=now - timedelta(days=1),
                ),
                InterviewInvitation(
                    recruiter_id=recruiter_pro.id,
                    candidate_id=candidates[1].id,
                    job_posting_id=j2.id,
                    job_position="Product Designer Intern (UI/UX & Figma)",
                    message="Chào Lan Anh, chúng tôi đánh giá cao case study CareFlow UX và muốn mời bạn tham gia vòng phỏng vấn portfolio cùng Product Lead.",
                    proposed_date=(now + timedelta(days=5)).strftime("%Y-%m-%d 14:30"),
                    status="accepted",
                    created_at=now - timedelta(days=2),
                    updated_at=now - timedelta(hours=12),
                ),
            ]
        )

        db.commit()

        summary = {
            "users": 13,
            "admins": 2,
            "recruiters": 3,
            "candidates": len(candidates),
            "skills": len(skills),
            "contests": 4,
            "plans": 2,
            "jobs": 4,
        }

    if verbose:
        print("\n=== DANH SACH TAI KHOAN DEMO HUSTLYSPACE (Mat khau chung: demo1234) ===")
        print(f"{'Email':<30} {'Vai tro':<12} {'Cong dang nhap':<14} {'Ghi chu'}")
        print("-" * 96)
        rows = [
            ("admin@hustlyspace.local", "admin", "/admin/login", "Thanh vien Hustlyspace — Quan tri he thong & cuoc thi"),
            ("ops@hustlyspace.local", "admin", "/admin/login", "Thanh vien Hustlyspace — Dieu phoi & xac thuc cuoc thi"),
            ("recruiter@hustlyspace.local", "recruiter", "/login", "TechCorp Vietnam — Doanh nghiep goi Pro"),
            ("hr@finnova.local", "recruiter", "/login", "FinNova Labs — Doanh nghiep goi Basic (sap het han 3 ngay)"),
            ("talent@nexgen.local", "recruiter", "/login", "NexGen Studio — Doanh nghiep chua mua goi (Paywall)"),
            ("sv1@hustlyspace.local", "candidate", "/login", "Nguyen Minh Nhat — open_to_work, da ghim & co CV"),
            ("sv2@hustlyspace.local", "candidate", "/login", "Tran Lan Anh — open_to_work, da ghim & co CV"),
            ("sv3@hustlyspace.local", "candidate", "/login", "Le Quang Huy — open_to_work, da ghim & co CV"),
            ("sv4@hustlyspace.local", "candidate", "/login", "Pham Thao Vy — open_to_work, da ghim"),
            ("sv5@hustlyspace.local", "candidate", "/login", "Do Duc Anh — open_to_work, da ghim"),
            ("sv6@hustlyspace.local", "candidate", "/login", "Vu Khanh Linh — khong open_to_work"),
            ("sv7@hustlyspace.local", "candidate", "/login", "Bui Gia Bao — khong open_to_work"),
            ("sv8@hustlyspace.local", "candidate", "/login", "Hoang Mai Chi — khong open_to_work"),
        ]
        for email, role, portal, note in rows:
            print(f"{email:<30} {role:<12} {portal:<14} {note}")
        print()

    return summary


if __name__ == "__main__":
    seed_database()
