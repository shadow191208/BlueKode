# Nhật Ký Tiến Trình (Process Log)

- **Tác vụ:** Đọc toàn bộ `hustlyspace-ui` & `tài liệu tìm hiểu`, viết `README.md` giới thiệu dự án BlueKode, và xây dựng hoàn chỉnh nền tảng local **"Cuộc thi → CV → Tuyển dụng"** (`contestcv/`).
- **Repository:** https://github.com/shadow191208/BlueKode.git

---

## [2026-12-18 21:38] Bước 1: Khởi tạo Git, `.gitignore` & `README.md` giới thiệu dự án BlueKode (Lần 1)
- **Trạng thái thực hiện:** Đã hoàn tất — Chờ QA kiểm tra
- **Những gì đã làm:**
  - Đọc toàn bộ mã nguồn và tài sản trong `hustlyspace-ui/` (`README.md`, `index.html`, `showcase.html`, `project-detail.html`, `portfolio.html`, `recruiter.html`, `css/styles.css`, `js/app.js`).
  - Đọc toàn bộ bộ tài liệu trong `tài liệu tìm hiểu/` (`02_Expand_Hustlyspace_v2.pdf`, `thamkhaongoai.pdf`, `d.huy/Founder memo.docx`, `d.huy/Ý tưởng quảng bá và tính năng cần thêm_.docx`, danh sách `screenshots/` và `video mẫu/`).
  - Tạo `plans.md` phân rã chi tiết 9 bước (Bước 1–9 tương ứng thiết lập + M0–M7).
  - Tạo `.gitignore` chặn `.env`, `.venv/`, `__pycache__/`, `.pytest_cache/`, `contestcv/data/*.db*`, `node_modules/`, logs.
  - Viết `README.md` gốc workspace tổng hợp bối cảnh, vấn đề, giải pháp Hustly Showcase & Talent, cấu trúc thư mục `hustlyspace-ui/`, `tài liệu tìm hiểu/` và ứng dụng `contestcv/`.
  - Khởi tạo Git trên nhánh `main`, gắn remote `origin` = `https://github.com/shadow191208/BlueKode.git`, cấu hình `user.name`.
- **File đã tạo/sửa:**
  - `plans.md` (tạo mới)
  - `process.md` (tạo mới)
  - `.gitignore` (tạo mới)
  - `README.md` (tạo mới)
- **Kiểm chứng kỹ thuật:**
  - Lệnh: `git -C "d:\BlueKode" remote -v` → Kết quả: `origin https://github.com/shadow191208/BlueKode.git` (fetch & push).
  - Lệnh: `git -C "d:\BlueKode" status --short` → Kết quả: không có file nhạy cảm hay thư mục build nào trong danh sách untracked.
- **Ghi chú / Phát sinh:** Không có.

### Kết Quả QA — Bước 1 (Lần 1)
- **Trạng thái QA:** `PASS` (Subagent `qa-reviewer`)
- **Chi tiết kiểm tra:**
  - [x] Đúng yêu cầu & tiêu chí trong `plans.md`
  - [x] `README.md` khớp 100% nội dung thực tế của `hustlyspace-ui/` và `tài liệu tìm hiểu/`
  - [x] `.gitignore` chặn đầy đủ 13 mẫu nhạy cảm/build artifacts
  - [x] Git nhánh `main` trỏ đúng `https://github.com/shadow191208/BlueKode.git`
- **Hành động tiếp theo:** Commit & Push Bước 1 lên GitHub, chuyển sang Bước 2 (M0).

- **Cập nhật GitHub (Bước 1):**
  - Branch: `main`
  - Commit: `ee5399f` — `feat(step-1): init git, .gitignore, workspace README, rules and plans`
  - Trạng thái push: Đang đẩy các file media đầu tiên lên `origin/main` (sẽ xác nhận hoàn tất trước khi push Bước 2).

---

## [2026-12-18 21:44] Bước 2: M0 — Khung dự án `contestcv/`, cấu hình, DB, script chạy & trang chủ (Lần 1)
- **Trạng thái thực hiện:** Đã hoàn tất code — Chờ QA kiểm tra
- **Những gì đã làm:**
  - Tạo cấu trúc thư mục `contestcv/` (`app/`, `app/models/`, `app/routers/`, `app/services/`, `app/templates/`, `app/static/`, `data/`, `tests/`).
  - Tạo `requirements.txt`, `.env.example`, `run.bat`, `run.sh`.
  - Xây dựng `app/config.py` (tự đọc `.env`, resolve đường dẫn SQLite tương đối, cảnh báo khi dùng `SECRET_KEY` mặc định dev), `app/db.py` (SQLAlchemy 2.x, `PRAGMA foreign_keys=ON` cho mọi kết nối SQLite, sẵn sàng chuyển PostgreSQL qua `DATABASE_URL`), `app/main.py` (`SessionMiddleware`, `Jinja2Templates` autoescape=True, filter `vnd`).
  - Xây dựng giao diện nền offline `app/templates/base.html`, `app/templates/home.html`, `app/static/style.css` (responsive + chế độ sáng/tối `prefers-color-scheme`, không CDN) và `app/static/app.js`.
  - Tạo bộ test M0 (`tests/conftest.py` dùng SQLite tạm theo `tmp_path`, `tests/test_smoke.py`).
- **File đã tạo/sửa:**
  - `contestcv/requirements.txt`, `contestcv/.env.example`, `contestcv/run.bat`, `contestcv/run.sh`, `contestcv/data/.gitkeep`
  - `contestcv/app/__init__.py`, `contestcv/app/config.py`, `contestcv/app/db.py`, `contestcv/app/main.py`
  - `contestcv/app/models/__init__.py`, `contestcv/app/routers/__init__.py`, `contestcv/app/routers/public.py`, `contestcv/app/services/__init__.py`
  - `contestcv/app/templates/base.html`, `contestcv/app/templates/home.html`, `contestcv/app/static/style.css`, `contestcv/app/static/app.js`
  - `contestcv/tests/__init__.py`, `contestcv/tests/conftest.py`, `contestcv/tests/test_smoke.py`
- **Kiểm chứng kỹ thuật:**
  - Lệnh: `.\.venv\Scripts\python.exe -m pytest -v` → Kết quả: `3 passed` (`test_home_page_renders_offline`, `test_static_assets_served`, `test_sqlite_foreign_keys_pragma_enabled`).
  - Lệnh: khởi động `uvicorn app.main:app --host 127.0.0.1 --port 8000` và gọi `httpx.get('http://127.0.0.1:8000/')` → Kết quả: `LIVE_STATUS: 200 LEN: 2754`.
  - Kiểm tra Argon2 (`PasswordHasher().hash/verify`) → `ARGON2_OK`.
- **Ghi chú / Phát sinh:**
  - Windows Application Control chặn file `.pyd` Cython (`_util_cy`) của SQLAlchemy trong `.venv`. Đã khắc phục bằng biến môi trường chuẩn của SQLAlchemy `SQLALCHEMY_DISABLE_CYEXTENSION=1` (thiết lập mặc định trong `app/__init__.py`, `tests/conftest.py`, `run.bat`, `run.sh`; sẽ ghi nhận vào `DECISIONS.md`).
  - Sửa `Jinja2Templates(directory=...)` + `templates.env.autoescape = True` cho tương thích Starlette mới.

### Kết Quả QA — Bước 2 (Lần 1)
- **Trạng thái QA:** `FAIL` (Subagent `qa-reviewer`)
- **Chi tiết kiểm tra:**
  - [x] Offline 100%, không CDN/URL ngoài mạng
  - [x] SQLite `PRAGMA foreign_keys=ON` & tương thích PostgreSQL
  - [x] Đọc `.env`, `run.bat`/`run.sh`, live server HTTP 200, `.gitignore` sạch
  - [ ] Cô lập DB khi chạy test (`TestClient` chạy `lifespan` gọi `init_db()` lên `data/app.db` thật)
- **Lỗi cần sửa:**
  1. `[contestcv/app/main.py:27-31]` & `[contestcv/tests/conftest.py:39-52]` — `create_app()` luôn gọi `init_db()` không tham số trên `app.db.engine` thật. Cần thêm tham số `db_engine` và `init_database` cho `create_app`, và truyền `db_engine=db_engine, init_database=False` trong `conftest.py`.
- **Hành động tiếp theo:** Sửa lỗi cô lập DB và nộp lại QA kiểm tra Lần 2.

## [2026-12-18 21:46] Bước 2: M0 — Khung dự án `contestcv/`, cấu hình, DB, script chạy & trang chủ (Lần 2 — Khắc phục lỗi QA)
- **Trạng thái thực hiện:** Đã sửa lỗi cô lập DB test — Chờ QA kiểm tra lại
- **Những gì đã làm:**
  - Cập nhật `create_app(db_engine: Engine | None = None, init_database: bool = True)` trong `contestcv/app/main.py` để chỉ gọi `init_db(db_engine)` khi `init_database=True`.
  - Cập nhật fixture `client` trong `contestcv/tests/conftest.py` gọi `create_app(db_engine=db_engine, init_database=False)` đảm bảo `pytest` không chạm `data/app.db` thật.
  - Bổ sung test `test_test_client_does_not_touch_default_db` trong `contestcv/tests/test_smoke.py`.
- **File đã tạo/sửa:**
  - `contestcv/app/main.py` (chỉnh sửa)
  - `contestcv/tests/conftest.py` (chỉnh sửa)
  - `contestcv/tests/test_smoke.py` (chỉnh sửa)
- **Kiểm chứng kỹ thuật:**
  - Lệnh: `.\.venv\Scripts\python.exe -m pytest -v` → Kết quả: `4 passed in 0.38s`.

### Kết Quả QA — Bước 2 (Lần 2)
- **Trạng thái QA:** `PASS` (Subagent `qa-reviewer`)
- **Chi tiết kiểm tra:**
  - [x] Khắc phục triệt để lỗi cô lập DB khi chạy test (`create_app` nhận `db_engine` và `init_database=False`)
  - [x] Offline 100%, không CDN/URL ngoài mạng
  - [x] `PRAGMA foreign_keys=ON` & tương thích PostgreSQL
  - [x] `pytest -v`: `4 passed in 0.34s`; live server HTTP 200 tại `/`
  - [x] `.gitignore` chặn sạch `.venv/`, `data/app.db`, `__pycache__/`, `.pytest_cache/`
- **Ghi chú:** Ghi nhận gợi ý của QA về `monkeypatch.setattr(app_main, "init_db", ...)` để hoàn thiện ở Bước 3 (M1).
- **Hành động tiếp theo:** Commit & Push Bước 2 (M0) lên GitHub, chuyển sang Bước 3 (M1).

- **Cập nhật GitHub (Bước 2):**
  - Branch: `main`
  - Commit: `e10450b` — `feat(step-2): M0 contestcv skeleton, config, SQLite PRAGMA, offline UI and smoke tests`
  - Trạng thái push: `Thành công` (`ee5399f..e10450b main -> main`).

---

## [2026-12-18 21:50] Bước 3: M1 — Mô hình dữ liệu đầy đủ, `seed.py`, Auth, Phân quyền & CSRF (Lần 1)
- **Trạng thái thực hiện:** Đã hoàn tất code — Chờ QA kiểm tra
- **Những gì đã làm:**
  - Xây dựng đủ 17 bảng SQLAlchemy 2.x (`Mapped[]`) kèm khóa ngoại, index, unique constraints và partial unique index cho 1 active subscription/buyer (`users`, `profiles`, `skills`, `contests`, `contest_entries`, `entry_skills`, `submissions`, `submission_members`, `pinned_items`, `generated_cvs`, `job_postings`, `job_posting_skills`, `applications`, `plans`, `subscriptions`, `payments`, `unlocks`).
  - Xây dựng `app/security.py`: băm mật khẩu Argon2, session auth, CSRF verification cho mọi form POST, flash message, kiểm tra URL `http://`/`https://`, dependency `require_roles`.
  - Xây dựng `app/routers/auth.py` (`/register`, `/login`, `/logout`, `/dashboard`) cùng các trang HTML tiếng Việt (`auth/login.html`, `auth/register.html`, `dashboard.html`).
  - Xây dựng `scripts/seed.py` chạy lại được (xóa & tạo lại DB) với 1 admin, 2 organizer (1 gói Basic sắp hết hạn, 1 chưa đăng ký gói), 1 recruiter (gói Pro), 8 candidate (5 `open_to_work`), 12 kỹ năng, 4 cuộc thi (1 cái `allow_public_pin=False`), 5–7 entries/cuộc thi, submissions có bài nhóm, pins, CV mẫu, 4 tin tuyển dụng, 2 gói Basic/Pro và payments mẫu; in bảng tài khoản demo (`demo1234`).
  - Bổ sung bộ test M1 (`tests/test_auth.py`) và cập nhật `tests/test_smoke.py` theo góp ý QA Bước 2.
- **File đã tạo/sửa:**
  - `contestcv/app/models/users.py`, `contests.py`, `submissions.py`, `pins.py`, `cvs.py`, `jobs.py`, `billing.py`, `__init__.py` (tạo mới / cập nhật)
  - `contestcv/app/security.py` (tạo mới)
  - `contestcv/app/routers/auth.py` (tạo mới)
  - `contestcv/app/main.py`, `contestcv/app/routers/public.py` (chỉnh sửa)
  - `contestcv/app/templates/auth/login.html`, `register.html`, `contestcv/app/templates/dashboard.html` (tạo mới)
  - `contestcv/scripts/__init__.py`, `contestcv/scripts/seed.py` (tạo mới)
  - `contestcv/tests/test_auth.py` (tạo mới), `contestcv/tests/test_smoke.py` (chỉnh sửa)
- **Kiểm chứng kỹ thuật:**
  - Lệnh: `.\.venv\Scripts\python.exe -m pytest -v` → Kết quả: `9 passed in 7.83s`.
  - Lệnh: `.\.venv\Scripts\python.exe -m scripts.seed` → Kết quả: tạo `data/app.db` thành công và in đủ 12 tài khoản demo.
- **Ghi chú / Phát sinh:** Không có.

### Kết Quả QA — Bước 3 (Lần 1)
- **Trạng thái QA:** `PASS` (Subagent `qa-reviewer`)
- **Chi tiết kiểm tra:**
  - [x] Đủ 17 bảng, khóa ngoại, index, unique constraints và partial unique index biên dịch tốt trên cả SQLite và PostgreSQL
  - [x] `scripts/seed.py` idempotent, đủ số lượng dữ liệu mẫu mục 9, in bảng 12 tài khoản demo
  - [x] Bảo mật Argon2id, CSRF cho mọi POST, chặn tự đăng ký `admin`, `require_roles` hoạt động chính xác, không log mật khẩu, offline 100%
  - [x] `pytest -v`: `9 passed in 6.79s`; live HTTP `/`, `/login`, `/register`, `/dashboard` pass
- **Ghi chú:** Ghi nhận 2 gợi ý nhỏ của QA (`safe_next` chặn `\`/`\r`/`\n` và `index=True` cho `pending_plan_id`) để bổ sung ngay ở Bước 4.
- **Hành động tiếp theo:** Commit & Push Bước 3 (M1) lên GitHub, chuyển sang Bước 4 (M2).
