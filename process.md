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

- **Cập nhật GitHub (Bước 3):**
  - Branch: `main`
  - Commit: `96d4527` — `feat(step-3): M1 17-table SQLAlchemy models, idempotent seed, Argon2 auth, CSRF and RBAC`
  - Trạng thái push: `Thành công` (`e10450b..96d4527 main -> main`).

---

## [2026-12-18 21:57] Bước 4: M2 — Cuộc thi, Entry, Submission, Import CSV & Xác thực (Organizer) (Lần 1)
- **Trạng thái thực hiện:** Đã hoàn tất code — Chờ QA kiểm tra
- **Những gì đã làm:**
  - Áp dụng 2 gợi ý nhỏ từ QA M1: chặn `\`, `\r`, `\n` trong `safe_next` (`app/routers/auth.py`) và thêm `index=True` cho `pending_plan_id` (`app/models/billing.py`).
  - Xây dựng danh sách & chi tiết cuộc thi công khai (`/contests`, `/contests/{id}`) trong `app/routers/public.py`, lọc theo từ khóa/lĩnh vực/trạng thái, ẩn bài draft với người ngoài, ẩn email cá nhân, hiển thị huy hiệu "Đã xác thực bởi BTC".
  - Xây dựng toàn bộ luồng Organizer trong `app/routers/organizer.py` kèm kiểm tra vai trò và quyền sở hữu (`contest.organizer_id == current_user.id`):
    - Tạo & sửa cuộc thi (`status`, `allow_public_pin`, ngày bắt đầu/kết thúc).
    - Nhập/cập nhật kết quả thủ công kèm kỹ năng `Python:90;SQL:80` (validate 0–100).
    - Xác thực / hủy xác thực bài thi (`verified`, `verified_at`).
    - Thêm sản phẩm thi (hỗ trợ nhóm nhiều thành viên qua `submission_members`, kiểm tra URL chỉ cho phép `http://`/`https://`).
    - Import CSV (`candidate_email,score,rank,award,skills`) qua upload file hoặc dán văn bản, hỗ trợ UTF-8 BOM, bỏ qua email chưa tồn tại và xuất báo cáo dòng thành công + danh sách lỗi chi tiết; chặn nhập vào cuộc thi của organizer khác (403).
  - Xây dựng templates `contests/list.html`, `contests/detail.html`, `organizer/contests.html`, `organizer/contest_detail.html`, cập nhật `home.html`.
  - Bổ sung bộ test `tests/test_organizer_csv.py`.
- **File đã tạo/sửa:**
  - `contestcv/app/routers/organizer.py` (tạo mới)
  - `contestcv/app/routers/public.py`, `contestcv/app/routers/auth.py`, `contestcv/app/main.py`, `contestcv/app/models/billing.py` (chỉnh sửa)
  - `contestcv/app/templates/contests/list.html`, `detail.html` (tạo mới)
  - `contestcv/app/templates/organizer/contests.html`, `contest_detail.html` (tạo mới)
  - `contestcv/app/templates/home.html` (chỉnh sửa)
  - `contestcv/tests/test_organizer_csv.py` (tạo mới)
- **Kiểm chứng kỹ thuật:**
  - Lệnh: `.\.venv\Scripts\python.exe -m pytest -v` → Kết quả: `12 passed in 5.07s`.
- **Ghi chú / Phát sinh:** Không có.

### Kết Quả QA — Bước 4 (Lần 1)
- **Trạng thái QA:** `PASS` (Subagent `qa-reviewer`)
- **Chi tiết kiểm tra:**
  - [x] Tạo/sửa cuộc thi, nhập điểm thủ công, kỹ năng `Python:90;SQL:80`, xác thực/hủy xác thực bài thi
  - [x] Submission bài nhóm + chặn URL không phải `http://`/`https://`
  - [x] Import CSV (UTF-8 BOM, báo cáo lỗi từng dòng, chặn cross-organizer 403)
  - [x] Trang công khai ẩn draft, ẩn email/SĐT, không CDN
  - [x] `pytest -v`: `12 passed`, kiểm chứng edge cases `ALL_QA_EDGE_CHECKS_PASSED`
- **Ghi chú:** Ghi nhận gợi ý của QA kiểm tra `math.isfinite(score_val)` và dùng `delete(EntrySkill)` chuẩn 2.x ở Bước 5.
- **Hành động tiếp theo:** Commit & Push Bước 4 (M2) lên GitHub, chuyển sang Bước 5 (M3).

- **Cập nhật GitHub (Bước 4):**
  - Branch: `main`
  - Commit: `cc65faa` — `feat(step-4): M2 public contests, organizer management, submissions, verification and CSV import`
  - Trạng thái push: `Thành công` (`96d4527..cc65faa main -> main`).

---

## [2026-12-18 22:05] Bước 5: M3 — Kho thành tích, Ghim, Trang cá nhân công khai & `services/access.py` (Lần 1)
- **Trạng thái thực hiện:** Đã hoàn tất code — Chờ QA kiểm tra
- **Những gì đã làm:**
  - Áp dụng 2 gợi ý nhỏ từ QA M2 trong `app/routers/organizer.py` (`math.isfinite(score_val)` và dùng `delete(EntrySkill)` chuẩn SQLAlchemy 2.x).
  - Xây dựng `app/services/access.py` làm nguồn sự thật duy nhất kiểm soát quyền riêng tư, xem hồ sơ công khai, xem thông tin liên hệ/CV, paywall tìm hồ sơ (`can_search_candidates`), mở khóa, hết hạn lazy (`get_active_subscription`) và đánh dấu `mark_candidate_cvs_stale`.
  - Xây dựng `app/routers/candidate.py` (`/me/vault`, `/me/profile`, `/me/pins`, `/me/pins/{id}/delete`, `/me/pins/{id}/move`): tự động liệt kê toàn bộ entries, submissions (qua `submission_members` gồm cả bài nhóm) và contests đã tham gia; kiểm tra quyền sở hữu trước khi ghim (403); chặn ghim cuộc thi có `allow_public_pin=False` (400 + thông báo tiếng Việt rõ ràng); sắp xếp lên/xuống; đổi bio hoặc thay đổi ghim tự động đánh dấu `generated_cvs.is_stale = True`.
  - Cập nhật `app/routers/public.py` bổ sung `/u/{candidate_id}`: chỉ hiển thị mục đã ghim theo `position`, huy hiệu "Đã xác thực bởi BTC", ẩn email/SĐT/school nếu chưa mở khóa, trả 404 với người khác khi `visibility=private`, escape hoàn toàn HTML trong bio.
  - Tạo giao diện `candidate/vault.html`, `public/profile.html` và bộ test `tests/test_pins_and_access.py`.
- **File đã tạo/sửa:**
  - `contestcv/app/services/access.py` (tạo mới)
  - `contestcv/app/routers/candidate.py` (tạo mới)
  - `contestcv/app/routers/public.py`, `contestcv/app/routers/organizer.py`, `contestcv/app/main.py` (chỉnh sửa)
  - `contestcv/app/templates/candidate/vault.html`, `contestcv/app/templates/public/profile.html` (tạo mới)
  - `contestcv/tests/test_pins_and_access.py` (tạo mới)
- **Kiểm chứng kỹ thuật:**
  - Lệnh: `.\.venv\Scripts\python.exe -m pytest -v` → Kết quả: `15 passed in 14.59s`.
- **Ghi chú / Phát sinh:** Không có.

### Kết Quả QA — Bước 5 (Lần 1)
- **Trạng thái QA:** `PASS` (Subagent `qa-reviewer`)
- **Chi tiết kiểm tra:**
  - [x] `services/access.py` là nguồn sự thật duy nhất, không rò rỉ contact/school/CV cho bất kỳ ai chưa mở khóa (kể cả `admin` và buyer chưa mở khóa)
  - [x] Chặn ghim mục của người khác (403) và mục thuộc cuộc thi `allow_public_pin=False` (400 + thông báo tiếng Việt)
  - [x] Đổi bio/ghim/bỏ ghim/di chuyển đánh dấu `is_stale=True` toàn bộ CV; đồng đội ghim sản phẩm nhóm hoạt động đúng
  - [x] `/u/{id}` trả 404 khi `visibility=private`, escape HTML hoàn toàn, offline 100%
  - [x] `pytest -v`: `15 passed`, kiểm chứng edge cases `ALL_M3_QA_EDGE_CHECKS_PASSED`
- **Ghi chú:** Ghi nhận 2 góp ý nhỏ của QA (`move_pin` chỉ đánh dấu stale khi vị trí đổi và tiêu đề khối liên hệ cho chính chủ trên `profile.html`) để cập nhật ở Bước 6.
- **Hành động tiếp theo:** Commit & Push Bước 5 (M3) lên GitHub, chuyển sang Bước 6 (M4).

- **Cập nhật GitHub (Bước 5):**
  - Branch: `main`
  - Commit: `3ec4024` — `feat(step-5): M3 access control, candidate vault, pinning, stale CVs and public profile`
  - Trạng thái push: `Thành công` (`cc65faa..3ec4024 main -> main`).

---

## [2026-12-18 22:12] Bước 6: M4 — `skill_stats`, `cv_payload`, `cv_generator` (template + llm + kiểm tra) & Trang CV (Lần 1)
- **Trạng thái thực hiện:** Đã hoàn tất code — Chờ QA kiểm tra
- **Những gì đã làm:**
  - Áp dụng 2 góp ý nhỏ từ QA M3 (`move_pin` chỉ đánh dấu stale khi vị trí thực sự đổi; tiêu đề khối liên hệ thân thiện với chính chủ trên `public/profile.html`).
  - Xây dựng `app/services/skill_stats.py`: các hàm riêng biệt trả dict thuần (`get_pinned_entry_stats`, `get_pinned_skill_stats`, `get_pinned_totals`) chỉ tính trên các mục đã ghim từ cuộc thi cho phép ghim công khai, tính chính xác `top_percent = ceil(rank / total * 100)`, `level = MAX`, `evidence_count`.
  - Xây dựng `app/services/cv_payload.py`: `build(db, user_id)` dựng gói JSON đúng lược đồ mục 6.3 chỉ từ bio và mục đã ghim.
  - Xây dựng `app/services/cv_generator.py`:
    - Provider `template` (mặc định, offline, Markdown tiếng Việt đầy đủ 5 phần, giữ nguyên bio sinh viên).
    - Provider `llm` tùy chọn (`CV_PROVIDER=llm`, `ANTHROPIC_API_KEY`, `CV_MODEL`, import lazy `anthropic`, có timeout và fallback về `template` khi lỗi).
    - `validate_cv_numbers`: trích và đối chiếu mọi số trong văn bản CV với payload nguồn, tự động hủy và fallback sang `template` nếu provider `llm` bịa số. Không log nội dung CV đầy đủ.
    - `render_safe_markdown`: escape HTML trước khi render tiêu đề, danh sách, đoạn văn, chữ đậm, link `http(s)://` an toàn (đăng ký filter `safe_md` trong `app/main.py`).
  - Bổ sung routes `/me/cv` và `/me/cv/generate` trong `app/routers/candidate.py`, tạo template `app/templates/candidate/cv.html`, cập nhật `public/profile.html` dùng `safe_md`.
  - Bổ sung bộ test `tests/test_cv_and_stats.py`.
- **File đã tạo/sửa:**
  - `contestcv/app/services/skill_stats.py`, `cv_payload.py`, `cv_generator.py` (tạo mới)
  - `contestcv/app/main.py`, `contestcv/app/routers/candidate.py`, `contestcv/app/templates/public/profile.html` (chỉnh sửa)
  - `contestcv/app/templates/candidate/cv.html` (tạo mới)
  - `contestcv/tests/test_cv_and_stats.py` (tạo mới)
- **Kiểm chứng kỹ thuật:**
  - Lệnh: `.\.venv\Scripts\python.exe -m pytest -v` → Kết quả: `19 passed in 29.02s`.
- **Ghi chú / Phát sinh:** Không có.

### Kết Quả QA — Bước 6 (Lần 1)
- **Trạng thái QA:** `PASS` (Subagent `qa-reviewer`)
- **Chi tiết kiểm tra:**
  - [x] `skill_stats` tính đúng bằng SQL/Python chỉ trên mục đã ghim và `allow_public_pin=True`
  - [x] `cv_payload.build` khớp đúng schema mục 6.3, tuyệt đối không chứa mục chưa ghim hay contact
  - [x] `cv_generator`: template offline pass validator, LLM import lazy + timeout + fallback khi lỗi hoặc bịa số, không log nội dung CV
  - [x] `render_safe_markdown` chống XSS qua 9 payload kiểm thử
  - [x] `pytest -v`: `19 passed`, kiểm chứng edge cases `ALL_M4_QA_EDGE_CHECKS_PASSED`
- **Ghi chú:** Ghi nhận 2 góp ý nhỏ của QA (`cv.html` nhãn "Mới nhất"/"Đồng bộ" và tránh `_BOLD_RE` biến đổi URL trong `render_safe_markdown`) để hoàn thiện ở Bước 7.
- **Hành động tiếp theo:** Commit & Push Bước 6 (M4) lên GitHub, chuyển sang Bước 7 (M5).
