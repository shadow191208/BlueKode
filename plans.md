# Kế Hoạch Thực Hiện (Plans)

- **Tác vụ:** Đọc toàn bộ `hustlyspace-ui` và `tài liệu tìm hiểu`, tạo `README.md` giới thiệu & tóm tắt dự án BlueKode, đồng thời xây dựng hoàn chỉnh nền tảng local **"Cuộc thi → CV → Tuyển dụng"** (`contestcv/`, Python 3.11+ FastAPI + SQLAlchemy 2.x + SQLite + Jinja2) theo đúng đặc tả M0–M7, kèm QA Gate sau mỗi bước và đồng bộ GitHub (`https://github.com/shadow191208/BlueKode.git`).
- **Ngày tạo:** 2026-12-18
- **Trạng thái tổng thể:** Hoàn thành

## Danh Sách Các Bước

### Bước 1: Khởi tạo Git, `.gitignore` & `README.md` giới thiệu dự án BlueKode
- **Trạng thái:** [x]
- **Mục tiêu:** Thiết lập kho Git trỏ đúng `origin` (`https://github.com/shadow191208/BlueKode.git`), tạo `.gitignore` ngăn rò rỉ file nhạy cảm/phụ thuộc nặng, và viết `d:\BlueKode\README.md` tổng hợp đầy đủ từ `hustlyspace-ui`, bộ `tài liệu tìm hiểu` và kiến trúc nền tảng `contestcv/`.
- **Phạm vi file:** `.gitignore`, `README.md`, `plans.md`, `process.md`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] `README.md` tại gốc workspace giới thiệu rõ bối cảnh Team BlueKode / Hack@Hustly 2026, tóm tắt chính xác nội dung `hustlyspace-ui` và toàn bộ tài liệu trong `tài liệu tìm hiểu` (Phương án 02 Expand, phân tích Devpost, Founder memo, ý tưởng quảng bá, ảnh chụp & video mẫu), cùng tổng quan nền tảng `contestcv/`.
  - [x] `.gitignore` chặn đầy đủ `.env`, `.venv/`, `__pycache__/`, `.pytest_cache/`, `contestcv/data/*.db*`, `node_modules/`, file log tạm.
  - [x] Git repo khởi tạo trên nhánh `main`, `origin` trỏ đúng `https://github.com/shadow191208/BlueKode.git`.

### Bước 2: M0 — Khung dự án `contestcv/`, cấu hình, DB, script chạy & trang chủ
- **Trạng thái:** [x]
- **Mục tiêu:** Dựng bộ khung chạy được của `contestcv/` (FastAPI + SQLAlchemy 2.x + SQLite `PRAGMA foreign_keys=ON` + Jinja2 + CSS/JS tự viết offline), tạo `requirements.txt`, `.env.example`, `run.bat`, `run.sh`, cài môi trường venv cục bộ và chạy thử trang chủ.
- **Phạm vi file:** `contestcv/requirements.txt`, `contestcv/.env.example`, `contestcv/run.bat`, `contestcv/run.sh`, `contestcv/app/config.py`, `contestcv/app/db.py`, `contestcv/app/main.py`, `contestcv/app/routers/public.py`, `contestcv/app/templates/base.html`, `contestcv/app/templates/home.html`, `contestcv/app/static/style.css`, `contestcv/app/static/app.js`, `contestcv/tests/conftest.py`, `contestcv/tests/test_smoke.py`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] Không dùng CDN hay gọi tài nguyên từ mạng trong HTML/CSS/JS.
  - [x] `PRAGMA foreign_keys=ON` bật cho mọi kết nối SQLite; cấu hình đọc từ `.env` và cho phép đổi `DATABASE_URL` sang PostgreSQL sau này.
  - [x] `pytest` smoke test pass và khởi động server thực tế trả HTTP 200 tại `http://127.0.0.1:8000/`.

### Bước 3: M1 — Mô hình dữ liệu đầy đủ, `seed.py`, Auth, Phân quyền & CSRF
- **Trạng thái:** [x]
- **Mục tiêu:** Triển khai toàn bộ 17 bảng SQLAlchemy 2.x (`Mapped[]`) kèm index/unique/partial unique index, hệ thống băm mật khẩu Argon2 (>= 8 ký tự), session cookie ký bằng `SECRET_KEY`, CSRF bảo vệ mọi form POST, phân quyền theo 4 vai trò (`candidate`/`organizer`/`recruiter`/`admin`), trang đăng ký/đăng nhập/dashboard và script `scripts/seed.py` chạy lại được.
- **Phạm vi file:** `contestcv/app/models/*`, `contestcv/app/security.py`, `contestcv/app/routers/auth.py`, `contestcv/scripts/seed.py`, `contestcv/app/templates/auth/*`, `contestcv/app/templates/dashboard.html`, `contestcv/tests/test_auth.py`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] Đủ 17 bảng đúng mục 5 đặc tả, có index cho khóa ngoại và cột hay lọc, partial unique index cho 1 active subscription/buyer.
  - [x] `scripts/seed.py` chạy lại được (xóa & tạo lại DB) với đủ số lượng tài khoản, kỹ năng, cuộc thi (1 cái `allow_public_pin=False`), entry, submission (có bài nhóm), pin, CV, tin tuyển dụng, gói Basic/Pro, subscription và payment mẫu; in bảng tài khoản demo (`demo1234`).
  - [x] Test pass: đăng ký (candidate có bio), đăng nhập, mật khẩu < 8 ký tự bị từ chối, CSRF chặn POST thiếu/sai token, phân quyền chặn sai vai trò.

### Bước 4: M2 — Cuộc thi, Entry, Submission, Import CSV & Xác thực (Organizer)
- **Trạng thái:** [x]
- **Mục tiêu:** Xây dựng danh sách & chi tiết cuộc thi công khai, cùng luồng đầy đủ cho Organizer: tạo/sửa cuộc thi, nhập kết quả thủ công kèm kỹ năng (`entry_skills`), thêm sản phẩm thi & thành viên nhóm (`submissions`, `submission_members`, kiểm tra URL `http://`/`https://`), xác thực entry (`verified`), và import CSV kèm báo cáo lỗi từng dòng.
- **Phạm vi file:** `contestcv/app/routers/organizer.py`, `contestcv/app/routers/public.py`, `contestcv/app/templates/contests/*`, `contestcv/app/templates/organizer/*`, `contestcv/tests/test_organizer_csv.py`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] Organizer tạo/sửa cuộc thi, nhập kết quả, xác thực bài thi và thêm submission (có bài nhóm, chặn URL không phải `http://`/`https://`).
  - [x] Import CSV hỗ trợ cột `candidate_email, score, rank, award, skills` (`Python:90;SQL:80`), bỏ qua email chưa tồn tại và báo rõ dòng lỗi; chặn nhập vào cuộc thi của organizer khác.
  - [x] Toàn bộ test M0–M2 pass và server render trang cuộc thi không lỗi.

### Bước 5: M3 — Kho thành tích, Ghim, Trang cá nhân công khai & `services/access.py`
- **Trạng thái:** [x]
- **Mục tiêu:** Xây dựng nguồn sự thật duy nhất về quyền truy cập (`app/services/access.py`), trang kho thành tích của sinh viên (tự động tổng hợp `contest_entries`, `submissions` qua `submission_members`, và cuộc thi đã tham gia), chức năng ghim/bỏ ghim/sắp xếp lên-xuống, cập nhật hồ sơ (`bio`, `school`, `headline`, `contact_*`, `visibility`, `open_to_work`), đánh dấu `is_stale` cho CV, và trang cá nhân công khai `/u/{id}`.
- **Phạm vi file:** `contestcv/app/services/access.py`, `contestcv/app/routers/candidate.py`, `contestcv/app/routers/public.py`, `contestcv/app/templates/candidate/*`, `contestcv/app/templates/public/profile.html`, `contestcv/tests/test_pins_and_access.py`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] Không ghim được mục không thuộc về mình; không ghim được mục thuộc cuộc thi có `allow_public_pin=False` (báo lỗi tiếng Việt rõ ràng).
  - [x] Đổi bio hoặc thay đổi mục ghim đánh dấu mọi `generated_cvs` của sinh viên thành `is_stale=True`.
  - [x] `/u/{id}` chỉ hiển thị mục đã ghim theo `position`, huy hiệu "Đã xác thực bởi BTC", không lộ email/SĐT/school khi chưa mở khóa, và trả 404 với người khác khi `visibility=private`.
  - [x] Toàn bộ test M0–M3 pass.

### Bước 6: M4 — `skill_stats`, `cv_payload`, `cv_generator` (template + llm + kiểm tra) & Trang CV
- **Trạng thái:** [x]
- **Mục tiêu:** Triển khai thống kê kỹ năng bằng SQL/Python chỉ trên mục đã ghim, dựng JSON payload CV, bộ sinh CV `template` (offline mặc định) + `llm` (tùy chọn `CV_PROVIDER=llm` + `ANTHROPIC_API_KEY` + fallback), trình kiểm tra số liệu đầu ra ngăn LLM bịa số, bộ render Markdown an toàn (chống XSS), và giao diện `/me/cv` kèm lịch sử phiên bản.
- **Phạm vi file:** `contestcv/app/services/skill_stats.py`, `contestcv/app/services/cv_payload.py`, `contestcv/app/services/cv_generator.py`, `contestcv/app/routers/candidate.py`, `contestcv/app/templates/candidate/cv.html`, `contestcv/tests/test_cv_and_stats.py`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] `skill_stats` tính đúng `top_percent = ceil(rank/total*100)`, `level = MAX`, `evidence_count` chỉ trên mục đã ghim.
  - [x] `cv_payload` chỉ chứa mục đã ghim; mục chưa ghim tuyệt đối không xuất hiện.
  - [x] `cv_generator`: provider `template` tạo Markdown tiếng Việt đầy đủ; validator phát hiện số lạ từ provider giả lập và fallback về `template`; version tăng dần, lưu `source_snapshot`, đặt `is_stale=False`.
  - [x] Render Markdown an toàn (escape HTML); không log nội dung CV đầy đủ.
  - [x] Toàn bộ test M0–M4 pass.

### Bước 7: M5 — Gói theo tháng, Thanh toán giả, Paywall, Tìm/Lọc hồ sơ, Mở khóa & "Ai đã mở khóa tôi"
- **Trạng thái:** [x]
- **Mục tiêu:** Triển khai `PaymentProvider`/`FakeProvider` (`FAKE_PAYMENT_FAIL=1`), dịch vụ `billing.py` (đăng ký, gia hạn, lazy expiry, hủy cuối kỳ, đổi gói, idempotent `provider_ref`, mở khóa trong 1 transaction), trang gói & thanh toán, paywall server-side (`access.can_search_candidates`), tìm/lọc/sắp xếp/phân trang hồ sơ `open_to_work`, xem hồ sơ đã mở khóa (kể cả sau khi hết hạn gói), và trang sinh viên `/me/unlocks`.
- **Phạm vi file:** `contestcv/app/services/payments.py`, `contestcv/app/services/billing.py`, `contestcv/app/routers/billing.py`, `contestcv/app/routers/buyer.py`, `contestcv/app/routers/candidate.py`, `contestcv/app/templates/billing/*`, `contestcv/app/templates/buyer/*`, `contestcv/app/templates/candidate/unlocks.html`, `contestcv/tests/test_billing_and_unlocks.py`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] Paywall chặn `/buyer/search` (kể cả query string / endpoint khác) khi không có gói còn hạn, không rò dữ liệu hồ sơ nào.
  - [x] Mở khóa: từ chối khi không có gói còn hạn / hết hạn mức kỳ hiện tại / candidate không `open_to_work`; gọi lại cùng candidate chỉ tính 1 lượt; hồ sơ đã mở vẫn xem được contact + CV sau khi gói hết hạn; hiển thị cảnh báo nếu CV `is_stale`.
  - [x] Thanh toán & đăng ký: đúng kỳ 30 ngày, confirm 2 lần không tạo 2 kỳ, gia hạn nối tiếp đúng ngày, hủy cuối kỳ, nâng cấp hiệu lực ngay, `FAKE_PAYMENT_FAIL=1` không kích hoạt gói.
  - [x] Sinh viên xem được danh sách tổ chức & ngày đã mở khóa hồ sơ của mình.
  - [x] Toàn bộ test M0–M5 pass.

### Bước 8: M6 — Tin tuyển dụng, So khớp kỹ năng (`matching.py`) & Ứng tuyển
- **Trạng thái:** [x]
- **Mục tiêu:** Triển khai tạo/sửa/đóng tin tuyển dụng cho Organizer & Recruiter kèm kỹ năng yêu cầu và `min_level`, hàm so khớp `matching.py` tính % phù hợp & kỹ năng còn thiếu, trang gợi ý việc làm `/me/jobs` và ứng tuyển (1 lần/tin) cho sinh viên, cùng trang xem danh sách ứng viên & đổi trạng thái (ẩn liên hệ nếu chưa mở khóa).
- **Phạm vi file:** `contestcv/app/services/matching.py`, `contestcv/app/routers/buyer.py`, `contestcv/app/routers/candidate.py`, `contestcv/app/templates/buyer/jobs*.html`, `contestcv/app/templates/candidate/jobs.html`, `contestcv/tests/test_jobs_and_matching.py`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] `matching.py` tính chính xác trung bình `min(level / min_level, 1)` theo %, thiếu kỹ năng tính 0, trả danh sách kỹ năng còn thiếu.
  - [x] `/me/jobs` xếp theo độ phù hợp giảm dần, ứng tuyển 1 lần/tin (không trùng lặp).
  - [x] Bên đăng tin xem ứng viên & đổi trạng thái (`submitted`/`viewed`/`rejected`/`accepted`); không lộ thông tin liên hệ khi chưa mở khóa.
  - [x] Toàn bộ test M0–M6 pass.

### Bước 9: M7 — Admin, Hoàn thiện UI, `contestcv/README.md`, `contestcv/DECISIONS.md` & QA Tổng Thể
- **Trạng thái:** [x]
- **Mục tiêu:** Xây dựng khu vực Admin (tổng quan, doanh thu theo tháng, đăng ký đang hoạt động theo gói, đăng ký hết hạn trong 7 ngày tới, quản lý gói giá/hạn mức), rà soát hoàn thiện giao diện tiếng Việt sáng/tối & responsive, hoàn thiện `contestcv/README.md` và `contestcv/DECISIONS.md`, cập nhật `README.md` gốc nếu cần, chạy QA tổng thể end-to-end toàn hệ thống và push bản cuối lên GitHub.
- **Phạm vi file:** `contestcv/app/routers/admin.py`, `contestcv/app/templates/admin/*`, `contestcv/app/static/style.css`, `contestcv/app/static/app.js`, `contestcv/README.md`, `contestcv/DECISIONS.md`, `README.md`, `contestcv/tests/test_admin_and_e2e.py`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] Admin xem đúng doanh thu theo tháng, số đăng ký active theo gói, đăng ký sắp hết hạn 7 ngày, và sửa được gói Basic/Pro.
  - [x] `run.bat` / `run.sh` chạy sạch, tự tạo venv/seed/chạy server tại `http://127.0.0.1:8000`.
  - [x] Toàn bộ bộ test `pytest` (đủ 9+ nhóm test bắt buộc mục 10 + admin + e2e) pass 100%, không đụng `data/app.db`.
  - [x] Kiểm thử end-to-end luồng sống trên server thực: tham gia → ghim → tạo CV → đăng ký gói → tìm & lọc → mở khóa → xem CV & liên hệ → ứng tuyển → admin.
  - [x] `contestcv/README.md` và `contestcv/DECISIONS.md` đầy đủ theo yêu cầu; QA tổng thể `PASS`; đẩy bản cuối lên `https://github.com/shadow191208/BlueKode.git`.


---

# Kế Hoạch Thực Hiện (Plans) — Tác vụ 2: Giao diện Hustlyspace Sáng/Tối

- **Tác vụ:** Sửa lại toàn bộ giao diện web `contestcv/` giống các file HTML trong `hustlyspace-ui/` và tham khảo y hệt giao diện của Ban tổ chức (https://www.hustlyspace.com/), có đủ 2 chế độ **Sáng/Tối** (theo design token thật của hustlyspace.com: `:root` + `.dark`).
- **Ngày tạo:** 2026-12-18
- **Trạng thái tổng thể:** Hoàn thành

## Danh Sách Các Bước

### Bước 1: Design system Hustlyspace (token sáng/tối, font offline, logo) & layout chung `base.html`
- **Trạng thái:** [x]
- **Mục tiêu:** Viết lại `style.css` theo design system của hustlyspace.com (màu `--brand`, `--home-wash`, `--hero-wash`, chip/badge/status, radius, shadow; font `Be Vietnam Pro` + `Plus Jakarta Sans` đóng gói cục bộ), bổ sung bộ token `.dark` lấy từ CSS gốc của hustlyspace.com; navbar/footer giống `hustlyspace-ui` (logo + wordmark, nav-link pill, nút hành động); nút chuyển Sáng/Tối lưu `localStorage`, mặc định theo hệ điều hành, không nháy (no-flash).
- **Phạm vi file:** `contestcv/app/static/style.css`, `contestcv/app/static/app.js`, `contestcv/app/static/fonts/*`, `contestcv/app/static/img/*`, `contestcv/app/templates/base.html`, `contestcv/tests/test_smoke.py`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] Không có tài nguyên tải từ mạng (font/ảnh/CSS/JS đều ở `/static`), test `test_smoke` vẫn pass.
  - [x] Có đủ token sáng (`:root`) và tối (`html.dark`), nút chuyển theme hoạt động, ghi nhớ lựa chọn, tôn trọng `prefers-color-scheme` khi chưa chọn.
  - [x] Navbar/footer/brand giống `hustlyspace-ui`; tất cả class cũ (`card`, `btn-*`, `badge-*`, `chip`, `alert-*`, `form-group`, `table`, `grid-*`, `kpi-*`, `hero`, `section-header`...) được tạo kiểu lại, hiển thị đúng ở cả 2 chế độ.

### Bước 2: Áp bố cục Hustlyspace cho các trang chính & trang con
- **Trạng thái:** [x]
- **Mục tiêu:** Trang chủ theo `hustlyspace-ui/index.html` + `hustlyspace.com` (hero-banner, thanh tìm kiếm toàn chiều ngang, bố cục 3 cột: bộ lọc có số lượng thật · danh sách `comp-card` kèm ngăn kéo xem nhanh · rail "Đang thịnh hành"/"Hạn nộp sắp tới" có badge đếm ngược), trang `/contests` có sidebar bộ lọc + `comp-card` + drawer, `/contests/{id}` có banner + 3 tab (Bảng kết quả / Sản phẩm Showcase có đổi chế độ xem), `/dashboard` dạng banner + KPI/card-hover, `/login` & `/register` chia 2 cột kèm chip tài khoản demo nhanh, và đồng bộ toàn bộ trang con (`/u/{id}`, `/me/*`, `/buyer/*`, `/billing/*`, `/organizer/*`, `/admin`) theo cùng hệ thiết kế Hustlyspace sáng/tối.
- **Phạm vi file:** `contestcv/app/routers/public.py`, `contestcv/app/templates/home.html`, `contestcv/app/templates/contests/*.html`, `contestcv/app/templates/dashboard.html`, `contestcv/app/templates/auth/*.html`, `contestcv/app/templates/public/profile.html`, `contestcv/app/templates/candidate/*.html`, `contestcv/app/templates/buyer/*.html`, `contestcv/app/templates/billing/*.html`, `contestcv/app/templates/organizer/*.html`, `contestcv/app/templates/admin/index.html`, `contestcv/app/static/style.css`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] Bố cục, khoảng cách, màu sắc tương đồng `hustlyspace-ui` ở chế độ sáng và tương đồng hustlyspace.com ở chế độ tối.
  - [x] Không thay đổi logic/quyền/dữ liệu backend; bộ lọc GET `/contests` vẫn hoạt động (`q`, `field`, `status`), không lộ dữ liệu riêng tư.
  - [x] Toàn bộ `pytest` pass; responsive ở màn hình hẹp (≤ 820px) & không chồng lấn navbar ở 1280px/1366px.

### Bước 3: QA tổng thể giao diện (chụp ảnh sáng/tối các trang) & cập nhật tài liệu
- **Trạng thái:** [x]
- **Mục tiêu:** Chạy server thực, chụp ảnh màn hình các trang chính ở cả 2 chế độ để kiểm tra trực quan, sửa lỗi hiển thị còn sót, cập nhật `contestcv/README.md` (mục giao diện), push bản cuối.
- **Phạm vi file:** `contestcv/README.md`, `contestcv/app/templates/contests/list.html`, `contestcv/app/static/app.js`, `plans.md`, `process.md`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] Ảnh chụp sáng/tối các trang: `/`, `/contests`, `/contests/1`, `/login`, `/register`, `/u/<id>`, `/dashboard`, `/me/vault`, `/me/cv`, `/me/jobs`, `/buyer/search`, `/billing`, `/organizer/contests`, `/admin` không vỡ bố cục, chữ đủ tương phản, không overlap navbar, `overflow: 0`.
  - [x] `pytest` pass 100% (`28 passed`); QA tổng thể `PASS` (Subagent `QA Reviewer` Lần 2); đã push lên `https://github.com/shadow191208/BlueKode.git`.


---

# Kế Hoạch Thực Hiện (Plans) — Tác vụ 3: 3 Vai Trò (Sinh viên · Doanh nghiệp · Admin Hustlyspace), Cổng Đăng Nhập Nội Bộ `/admin/login` & Đồng Nhất Giao Diện Theo 3 Ảnh Mẫu

- **Tác vụ:** Bỏ vai trò Ban tổ chức (chỉ còn 3 vai trò: **Sinh viên**, **Doanh nghiệp**, **Admin là Hustlyspace**), xây dựng cổng đăng nhập riêng `/admin/login` dành cho các thành viên Hustlyspace (admin), chuyển quản lý cuộc thi về Admin Hustlyspace (`/admin/contests*`), và làm giao diện web rõ ràng, đồng nhất trực tiếp với 3 ảnh mẫu của người dùng ở cả chế độ Sáng & Tối.
- **Ngày tạo:** 2026-12-18
- **Trạng thái tổng thể:** Hoàn thành

## Danh Sách Các Bước

### Bước 1: Bỏ vai trò Ban tổ chức (chỉ còn 3 vai trò) & Xây dựng cổng đăng nhập riêng `/admin/login` cho thành viên Hustlyspace
- **Trạng thái:** [x]
- **Mục tiêu:** Loại bỏ hoàn toàn vai trò `organizer` (Ban tổ chức) khỏi toàn hệ thống (backend, phân quyền, seed, templates, tests); chuyển quản lý cuộc thi/kết quả/CSV/xác thực/sản phẩm sang Admin Hustlyspace (`/admin/contests*`); xây dựng cổng đăng nhập riêng `/admin/login` chỉ cho `role == "admin"` (thành viên Hustlyspace), tách biệt khỏi `/login` (Sinh viên & Doanh nghiệp).
- **Phạm vi file:** `contestcv/app/security.py`, `contestcv/app/main.py`, `contestcv/app/services/access.py`, `contestcv/app/services/billing.py`, `contestcv/app/services/cv_generator.py`, `contestcv/app/routers/auth.py`, `contestcv/app/routers/admin.py`, `contestcv/app/routers/organizer.py`, `contestcv/app/routers/buyer.py`, `contestcv/app/routers/billing.py`, `contestcv/app/routers/public.py`, `contestcv/app/routers/candidate.py`, `contestcv/scripts/seed.py`, `contestcv/app/templates/auth/*.html`, `contestcv/app/templates/admin/*.html`, `contestcv/tests/*.py`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] Chỉ còn 3 vai trò hợp lệ: `candidate` (Sinh viên), `recruiter` (Doanh nghiệp), `admin` (Admin · Hustlyspace). Đăng ký `organizer` bị từ chối (`400`), đường dẫn cũ `/organizer/contests` trả `404`.
  - [x] Cổng đăng nhập riêng `/admin/login` hoạt động đầy đủ: chỉ thành viên Hustlyspace (`role == "admin"`) đăng nhập được; tài khoản `candidate`/`recruiter` bị từ chối rõ ràng; tài khoản `admin` thử đăng nhập qua `/login` công khai bị chặn và hướng dẫn sang `/admin/login`; truy cập `/admin*` khi chưa đăng nhập chuyển hướng tới `/admin/login?next=...`.
  - [x] Admin Hustlyspace quản lý cuộc thi, nhập kết quả, import CSV, xác thực (`Đã xác thực bởi Hustlyspace`), thêm sản phẩm nhóm tại `/admin/contests*`; vai trò khác nhận `403`.
  - [x] `seed.py` chạy lặp lại sạch (2 admin Hustlyspace, 3 doanh nghiệp thử đủ Pro / Basic sắp hết hạn / Paywall, 8 sinh viên) và toàn bộ `pytest` pass 100%.

### Bước 2: Làm rõ ràng & đồng nhất toàn bộ giao diện web (Sáng & Tối) theo 3 ảnh mẫu
- **Trạng thái:** [x]
- **Mục tiêu:** Nâng cấp hệ thống giao diện `style.css`, `app.js`, `base.html` và tất cả templates để đạt độ rõ ràng, tương phản cao và đồng nhất trực tiếp với 3 ảnh mẫu:
  - **Ảnh 1 (Dark Home / Cuộc thi):** Navbar `hustlyspace` gọn gàng (active underline ở Dark, active blue pill ở Light), thanh tìm kiếm toàn chiều ngang ngay đầu trang, bố cục 3 cột (Bộ lọc trái có checkbox + count pill; giữa là thẻ cuộc thi thumbnail gọn + tiêu đề đậm + badge `Đang mở` góc phải trên + pill đếm ngược + hàng tag sạch; phải là `Đang thịnh hành`, `Hạn nộp sắp tới`, và thẻ hoàn thiện hồ sơ / vai trò).
  - **Ảnh 2 (Profile `/u/{id}`):** Cover banner rộng + avatar tròn chồng mép có viền xanh lá, tên đậm + badge + nút hành động pill phải, bio ngắn, hàng 4 thẻ chỉ số ngang, và bố cục 2 cột (trái Dự án/Cuộc thi đã ghim + CV nếu mở khóa; phải thẻ `GIỚI THIỆU`).
  - **Ảnh 3 (Light Talent B2B `/buyer/search`):** Hero pastel tím-xanh kèm badge gói vàng góc phải, thanh tìm kiếm/lọc nhanh + gợi ý kỹ năng, thanh tab gạch chân (`Ứng viên Open to Work` · `Hồ sơ đã mở khóa` · `Tin tuyển dụng`), bộ lọc trái có `TIÊU CHÍ XÁC THỰC`, thẻ ứng viên avatar tròn pastel + badge vàng/xanh + hashtag kỹ năng tím + 2 nút gọn `Xem Portfolio` & `Mở khóa hồ sơ`.
- **Phạm vi file:** `contestcv/app/static/style.css`, `contestcv/app/static/app.js`, `contestcv/app/templates/**/*.html`, `contestcv/app/routers/public.py`, `contestcv/app/routers/buyer.py`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] Ảnh chụp thực tế (Playwright/Chrome CDP) ở cả Sáng & Tối cho `/`, `/contests`, `/u/<id>`, `/buyer/search`, `/login`, `/register`, `/admin/login`, `/admin`, `/admin/contests` khớp bố cục, hệ màu, độ rõ ràng và tính đồng nhất với 3 ảnh mẫu.
  - [x] Không lỗi console/network, 100% offline không gọi CDN, không overlap navbar, `overflow: 0` ở 1366px, 1280px và 390px.
  - [x] Toàn bộ `pytest` pass 100%.

### Bước 3: QA tổng thể (đối chiếu trực quan 3 ảnh mẫu), cập nhật tài liệu & đồng bộ GitHub
- **Trạng thái:** [x]
- **Mục tiêu:** Chạy kiểm định QA độc lập (subagent `QA Reviewer`) rà soát toàn bộ logic 3 vai trò, cổng `/admin/login`, kiểm thử trực quan đối chiếu 3 ảnh mẫu, cập nhật `contestcv/README.md`, `contestcv/DECISIONS.md` và `README.md`, ghi nhật ký đầy đủ và push bản cuối lên GitHub.
- **Phạm vi file:** `contestcv/README.md`, `contestcv/DECISIONS.md`, `README.md`, `plans.md`, `process.md`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] Subagent `QA Reviewer` độc lập kết luận `PASS` cho cả backend (3 vai trò, `/admin/login`, quyền riêng tư, CSRF, paywall, CSV, CV) và giao diện (so sánh trực quan với 3 ảnh mẫu).
  - [x] Tài liệu cập nhật khớp 100% với mô hình 3 vai trò và cổng `/admin/login`.
  - [x] Toàn bộ thay đổi (kèm `plans.md`, `process.md`) đã được commit & push lên `https://github.com/shadow191208/BlueKode.git`.


---

# Kế Hoạch Nâng Cấp — BlueKode Recruiter Portal (Verified Talent Intelligence)

- **Tác vụ:** Nâng cấp toàn diện **Recruiter Portal** trực tiếp trên `contestcv/` theo Master Prompt ("Discover talent through what they've actually built"), giữ nguyên kiến trúc FastAPI + SQLAlchemy 2.x + SQLite + Jinja2 + CSS/JS offline và bản sắc BlueKode / Hustlyspace.
- **Ngày tạo:** 2026-12-19
- **Trạng thái tổng thể:** Hoàn thành

## Danh Sách Các Bước

### Bước 1: Audit toàn bộ repository & tạo `RECRUITER_PORTAL_AUDIT.md`
- **Trạng thái:** [x]
- **Mục tiêu:** Đọc toàn bộ kiến trúc, routes, models, services, templates, design tokens và tests hiện có; xác định rõ tính năng hoạt động vs còn thiếu và xuất `RECRUITER_PORTAL_AUDIT.md`.
- **Phạm vi file:** `RECRUITER_PORTAL_AUDIT.md`, `plans.md`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] `RECRUITER_PORTAL_AUDIT.md` đủ 8 mục bắt buộc.
  - [x] Baseline `pytest` hiện tại pass 100%.

### Bước 2: Schema Shortlist & Interview, Evidence Service & Seed Demo Data
- **Trạng thái:** [x]
- **Mục tiêu:** Thêm 2 bảng SQLAlchemy (`recruiter_shortlists`, `interview_invitations`), mở rộng `skill_stats.py` để truy xuất `Skill → Contest/Project → Evidence` (phân biệt `organizer_verified` vs `evidence_backed`) cùng chỉ số dự án/GitHub/Demo cho từng ứng viên, và cập nhật `scripts/seed.py`.
- **Phạm vi file:** `contestcv/app/models/recruiter.py`, `contestcv/app/models/__init__.py`, `contestcv/app/services/skill_stats.py`, `contestcv/scripts/seed.py`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] Hai bảng mới có đầy đủ khóa ngoại, index, unique constraint và tự tạo sạch qua `Base.metadata.create_all()`.
  - [x] `skill_stats.py` chỉ dùng dữ liệu đã ghim từ cuộc thi `allow_public_pin=True` và `status != 'draft'`, không rò rỉ dữ liệu chưa ghim hay thông tin liên hệ.
  - [x] `scripts/seed.py` chạy lặp lại sạch và bổ sung dữ liệu mẫu cho Shortlist & Interview Invitations.

### Bước 3: Nâng cấp Recruiter Portal (Navigation, Overview, Discover Talent, Evidence Viewer, Shortlist, Comparison, Interviews, Billing)
- **Trạng thái:** [x]
- **Mục tiêu:** Xây dựng Recruiter Workspace Layout chuẩn B2B SaaS (Sidebar navigation + collapsible tablet/mobile nav + reusable modals/toasts/badges) và triển khai đầy đủ 6 phân hệ chính (Overview, Discover Talent, Candidate Profile / Evidence Viewer, Shortlist & Comparison, Interview Management, Subscription & Usage) trực tiếp trên `contestcv/`.
- **Phạm vi file:** `contestcv/app/routers/buyer.py`, `contestcv/app/routers/auth.py`, `contestcv/app/routers/public.py`, `contestcv/app/routers/billing.py`, `contestcv/app/templates/buyer/*.html`, `contestcv/app/templates/billing/index.html`, `contestcv/app/templates/public/profile.html`, `contestcv/app/templates/base.html`, `contestcv/app/static/style.css`, `contestcv/app/static/app.js`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] Toàn bộ route Recruiter hoạt động với CSRF, authorization phía backend (`require_roles("recruiter")`), paywall server-side (`can_search_candidates`) và bảo vệ quyền riêng tư (`can_view_contact`).
  - [x] Mọi tương tác chính (search, clear, filters, sort, match by job, save/unsave shortlist, pipeline status & notes, compare candidates, unlock confirmation modal, send/cancel interview invitation, copy profile link) hoạt động thực tế không dùng `alert()`.
  - [x] Giao diện Light & Dark sắc nét, không horizontal overflow ở Desktop/Tablet/Mobile.

### Bước 4: Kiểm thử toàn diện (pytest + live server), QA Gate & `RECRUITER_PORTAL_CHANGELOG.md`
- **Trạng thái:** [x]
- **Mục tiêu:** Bổ sung bộ test mới cho Recruiter Portal (`tests/test_recruiter_portal.py`), chạy toàn bộ `pytest`, kiểm thử ứng dụng sống trên server thật (routes, interactions, responsive, console), viết `RECRUITER_PORTAL_CHANGELOG.md` và cập nhật `process.md`.
- **Phạm vi file:** `contestcv/tests/test_recruiter_portal.py`, `RECRUITER_PORTAL_CHANGELOG.md`, `plans.md`, `process.md`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] 100% test cũ và test mới pass không lỗi.
  - [x] Server chạy thật trả HTTP 200 trên toàn bộ route Recruiter, không lỗi console, không lộ contact trước khi mở khóa.
  - [x] Hoàn thiện `RECRUITER_PORTAL_CHANGELOG.md` và đầy đủ 8 deliverables.


---

# Kế Hoạch Thực Hiện (Plans) — Tác vụ 5: Cập Nhật Hồ Sơ Sinh Viên & Tích Hợp CV Theo Mẫu Mới

- **Tác vụ:** Cập nhật toàn diện trang chỉnh sửa hồ sơ sinh viên (`/me/vault`), mô hình dữ liệu `Profile` (+ dự án/cuộc thi tự thêm), trang công khai `/u/{id}` và luồng tạo CV (`/me/cv`) để hỗ trợ đầy đủ các trường mới: Tên/Họ (giới hạn 50 ký tự), Bio (750 ký tự), Tribe (`Ferno`, `Ocea`, `Jade`, `Aura`), Mạng xã hội (`Instagram`, `Facebook`, `LinkedIn`), Ngày sinh, Giới tính, Tỉnh/Thành phố, Trường đại học, Tải/Dán link CV, Chuyên môn (`Lĩnh vực` + multi-select chip `sub_fields` theo mẫu `Công nghệ`), Kỹ năng nổi bật (tìm kiếm + tối đa 5/5 kỹ năng từ danh sách phổ biến), cùng `+ Thêm dự án` và `+ Thêm cuộc thi`.
- **Ngày tạo:** 2026-12-19
- **Trạng thái tổng thể:** Hoàn thành

## Danh Sách Các Bước

### Bước 1: Mở rộng Schema DB, Auto-migration SQLite & Taxonomy Chuyên môn/Kỹ năng
- **Trạng thái:** [x]
- **Mục tiêu:** Thêm các cột mới cho bảng `profiles`, tạo 2 bảng `profile_projects` và `profile_contests` cho dự án/cuộc thi sinh viên tự thêm, bổ sung migration nhẹ idempotent trong `app/db.py` để tự nâng cấp `data/app.db` hiện có mà không mất dữ liệu, và tạo `app/services/profile_options.py` chứa đầy đủ danh sách Tribe, Tỉnh/Thành phố, Trường đại học, Lĩnh vực/Sub-fields (đủ 28 tag Công nghệ theo ảnh) và Kỹ năng phổ biến.
- **Phạm vi file:** `contestcv/app/models/users.py`, `contestcv/app/models/profile_extras.py`, `contestcv/app/models/__init__.py`, `contestcv/app/db.py`, `contestcv/app/services/profile_options.py`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] Model mới có đầy đủ cột, kiểu dữ liệu, khóa ngoại và index.
  - [x] `init_db()` tự động thêm các cột mới cho bảng `profiles` trên SQLite cũ mà không gây lỗi hoặc mất dữ liệu.
  - [x] `profile_options.py` có đủ 4 Tribe, danh sách Tỉnh/TP, Trường ĐH, Lĩnh vực + 28 sub-fields Công nghệ và danh sách kỹ năng phổ biến khớp 2 ảnh mẫu.

### Bước 2: Cập nhật Route Sinh viên, Tải CV, Dự án/Cuộc thi tự thêm & Tích hợp CV Generator
- **Trạng thái:** [x]
- **Mục tiêu:** Cập nhật `POST /me/profile`, thêm upload file CV (`POST /me/cv/upload`, `GET /me/cv/file`), thêm CRUD `+ Thêm dự án` (`POST /me/projects`, xóa) và `+ Thêm cuộc thi` (`POST /me/contests`, xóa), đồng thời đưa toàn bộ thông tin mới vào `cv_payload.py` và `cv_generator.py` (template CV tiếng Việt + `validate_cv_numbers` + đánh dấu `is_stale`).
- **Phạm vi file:** `contestcv/app/routers/candidate.py`, `contestcv/app/services/cv_payload.py`, `contestcv/app/services/cv_generator.py`, `contestcv/app/routers/public.py`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] Validate đầy đủ giới hạn ký tự (`50`, `50`, `750`), tối đa 5 kỹ năng, whitelist Tribe/Giới tính, URL `http://`/`https://` an toàn, file CV `.pdf`/`.doc`/`.docx` <= 5MB.
  - [x] Đổi thông tin hồ sơ, upload CV hoặc thêm/xóa dự án/cuộc thi đều đánh dấu CV cũ `is_stale=True`.
  - [x] `cv_payload` & `render_template_cv()` hiển thị đầy đủ các trường mới, phân biệt rõ mục tự khai báo vs xác thực từ cuộc thi; `validate_cv_numbers()` pass 100%.
  - [x] Giữ nguyên ranh giới riêng tư trên `/u/{id}`: không lộ email, SĐT, trường học, ngày sinh và file CV cho người chưa mở khóa.

### Bước 3: Giao diện Chỉnh sửa Hồ sơ Sinh viên theo mẫu 2 ảnh (Light/Dark + Responsive)
- **Trạng thái:** [x]
- **Mục tiêu:** Thiết kế lại khu vực chỉnh sửa hồ sơ trong `candidate/vault.html` khớp bố cục 2 ảnh (Cover/Avatar, Tên/Họ kèm counter `X/50`, Bio `X/750`, chọn Tribe 4 thẻ, 3 ô MXH Instagram/Facebook/LinkedIn, khối Dự án + `+ Thêm dự án` modal, khối Cuộc thi + `+ Thêm cuộc thi` modal, cột phải `GIỚI THIỆU` + `CHUYÊN MÔN` với dropdown lĩnh vực, multi-select sub-field chips, tìm kiếm & chọn tối đa `X/5` kỹ năng, tải CV lên/dán link), và cập nhật hiển thị phù hợp trên `public/profile.html`.
- **Phạm vi file:** `contestcv/app/templates/candidate/vault.html`, `contestcv/app/templates/public/profile.html`, `contestcv/app/static/style.css`, `contestcv/app/static/app.js`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] Đầy đủ mọi thành phần giao diện theo đúng 2 ảnh mẫu, hỗ trợ mượt mà cả Light & Dark mode, không CDN ngoài.
  - [x] Tương tác JS: đếm ký tự live, chọn Tribe, toggle/xóa chip sub-field, tìm kiếm & chọn tối đa 5 kỹ năng (khóa khi đạt 5/5), mở/đóng modal Thêm dự án & Thêm cuộc thi, hiển thị tên file CV khi chọn upload.

### Bước 4: Kiểm thử Tự động, QA Gate Tổng Thể & Đồng bộ GitHub
- **Trạng thái:** [x]
- **Mục tiêu:** Bổ sung bộ test `tests/test_student_profile_cv.py` kiểm chứng toàn bộ trường mới, giới hạn 5 kỹ năng, upload CV, CRUD dự án/cuộc thi tự thêm, tích hợp CV & ranh giới riêng tư; chạy toàn bộ `pytest` (đảm bảo tất cả test cũ + mới PASS); kiểm tra trực tiếp trên server Uvicorn sống; ghi `process.md` và commit/push lên GitHub.
- **Phạm vi file:** `contestcv/tests/test_student_profile_cv.py`, `plans.md`, `process.md`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] Toàn bộ test cũ và mới (`pytest -v`) pass 100%.
  - [x] Server sống trả HTTP 200 trên `/me/vault`, `/me/cv`, `/u/{id}`, migration `data/app.db` sạch không lỗi.
  - [x] Đã cập nhật `process.md`, đánh dấu `[x]` toàn bộ `plans.md` và push lên `origin/main`.
