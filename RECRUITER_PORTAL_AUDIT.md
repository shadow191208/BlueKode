# RECRUITER_PORTAL_AUDIT.md — Báo Cáo Kiểm Toán Cổng Nhà Tuyển Dụng BlueKode

> **Ngày kiểm toán:** 2026-12-19  
> **Repository:** `BlueKode` (`contestcv/` full-stack app + `hustlyspace-ui/` static prototype)  
> **Định vị sản phẩm:** *"Discover talent through what they've actually built."*

---

## 1. Kiến trúc hiện tại

Kho mã nguồn `BlueKode` gồm 2 phần giao diện/ứng dụng:

1. **`contestcv/` (Ứng dụng Full-Stack chính — nguồn sự thật duy nhất để nâng cấp):**
   - **Backend:** Python 3.11+ · FastAPI · Uvicorn · SQLAlchemy 2.x (`Mapped[]`) · SQLite (`PRAGMA foreign_keys=ON`, tương thích PostgreSQL).
   - **Frontend:** Server-Side Rendering bằng **Jinja2** (`app/templates/`), CSS thuần (`app/static/style.css` — 2.090 dòng, 100% offline, Light & Dark mode), Vanilla JS (`app/static/app.js` — 231 dòng), font đóng gói cục bộ (`Be Vietnam Pro` & `Plus Jakarta Sans`).
   - **Bảo mật & Phân quyền:** Argon2 password hashing, `SessionMiddleware` cookie ký bằng `SECRET_KEY`, CSRF token bắt buộc trên mọi form POST, phân quyền 3 vai trò (`candidate`, `recruiter`, `admin`), kiểm soát quyền riêng tư tập trung tại `app/services/access.py`.
   - **Database hiện tại (17 bảng):**
     - `users`, `profiles`, `skills`
     - `contests`, `contest_entries`, `entry_skills`
     - `submissions`, `submission_members`
     - `pinned_items`, `generated_cvs`
     - `plans`, `subscriptions`, `payments`, `unlocks`
     - `job_postings`, `job_posting_skills`, `applications`
2. **`hustlyspace-ui/` (Prototype HTML/CSS/JS tĩnh):**
   - Bản mockup giao diện ban đầu (`recruiter.html`, `portfolio.html`, `showcase.html`, `project-detail.html`, `index.html`) — chỉ dùng làm tham khảo định hướng thị giác và nội dung, không có backend.

**Kết luận kiến trúc:** Mọi nâng cấp Recruiter Portal phải triển khai trực tiếp trên **`contestcv/`** (FastAPI + SQLAlchemy + Jinja2 + Vanilla CSS/JS), tuyệt đối giữ nguyên kiến trúc SSR offline, không cài thêm frontend framework ngoài và không phá vỡ API/route hay bộ test `pytest` hiện có.

---

## 2. Các màn hình Recruiter Portal hiện có

| Route | Template | Chức năng hiện tại |
| :--- | :--- | :--- |
| `GET /dashboard` | `dashboard.html` | Màn hình chào chung cho cả 3 vai trò; với `recruiter` chỉ có 3 thẻ shortcut tĩnh (chưa có KPI thực tế, chưa có hoạt động gần đây, chưa có usage gói). |
| `GET /buyer/search` | `buyer/search.html` | Tìm kiếm & lọc ứng viên `open_to_work` (có paywall server-side `buyer/upgrade_required.html` nếu chưa có gói). |
| `GET /buyer/unlocked` | `buyer/unlocked_list.html` | Bảng danh sách hồ sơ đã mở khóa (hiển thị tên, tiêu đề, ngày mở khóa, 2 nút xem). |
| `GET /buyer/unlocked/{id}` | `buyer/unlocked_detail.html` | Xem thông tin liên hệ (trường, email, SĐT) và bản CV Markdown mới nhất sau khi mở khóa. |
| `GET /u/{id}` | `public/profile.html` | Trang hồ sơ công khai chung cho mọi vai trò; chưa tách rõ Skill → Project → Evidence và chưa có các hành động Recruiter (Lưu shortlist, Mời phỏng vấn, Ghi chú). |
| `GET /buyer/jobs` | `buyer/jobs.html` | Đăng tin tuyển dụng mới + danh sách tin đã đăng. |
| `GET /buyer/jobs/{id}` | `buyer/job_detail.html` | Xem ứng viên đã ứng tuyển, đổi trạng thái (`submitted`/`viewed`/`accepted`/`rejected`), sửa tin tuyển dụng. |
| `GET /billing` | `billing/index.html` | Xem trạng thái gói, hạn mức mở khóa, đăng ký/nâng cấp/hạ cấp/hủy gói (cổng `FakeProvider`), lịch sử thanh toán. |
| `GET /billing/receipt/{ref}` | `billing/receipt.html` | Biên lai giao dịch giả lập. |

---

## 3. Các component có thể tái sử dụng

Từ `app/static/style.css`, `app/static/app.js` và `app/templates/base.html`:
- **Layout:** `.container`, `.two-col-left`, `.two-col-right`, `.grid-2`, `.grid-3`, `.kpi-grid`, `.stack`, `.flex-between`, `.flex-row`.
- **Surfaces & Cards:** `.card`, `.card-hover`, `.card-nested`, `.hero-banner`, `.talent-hero`, `.profile-shell`, `.profile-stat-grid`.
- **Navigation & Tabs:** `.navbar`, `.tabs`, `.talent-tabs`, `.tab-btn`, `.breadcrumb`, `.pagination`.
- **Controls & Inputs:** `.btn`, `.btn-primary`, `.btn-outline`, `.btn-ai`, `.btn-contrast`, `.btn-sm`, `.btn-pill`, `.form-group`, `.checkbox-row`, `.filter-panel`, `.filter-group`, `.filter-skill-item`.
- **Data Display:** `.badge` (`badge-active`, `badge-open`, `badge-pending`, `badge-winner`, `badge-openwork`, `badge-danger`, `badge-closed`, `badge-jade`), `.chip`, `.chip-ai`, `.avatar` (`avatar-sm`/`md`/`lg`/`xl` + 4 màu), `.skill-bar`, `.table-wrap`, `.empty-state`.
- **Feedback & Overlays:** `.alert` (flash stack), `.toast` (`window.showToast`), `.drawer-backdrop` / `.drawer`, `[data-copy-url]`, `[data-href]`.

---

## 4. Design tokens hiện có

Đã định nghĩa đầy đủ trong `app/static/style.css` cho cả **Light (`:root`)** và **Dark (`html.dark`)**:
- **Brand:** `--brand: #2563EB` (`#3B82F6` dark), `--brand-hover`, `--brand-soft`, `--brand-soft-border`, `--brand-ring`.
- **Neutrals:** `--background: #F8FAFC` (`#0D1017` dark), `--card: #FFFFFF` (`#141821` dark), `--heading: #0F172A` (`#FFFFFF` dark), `--foreground: #334155` (`#E5E7EB` dark), `--muted`, `--muted-foreground`, `--border`, `--input`, `--chip`, `--band`.
- **Semantic Status:** `--status-active` (green), `--status-open` (blue), `--status-pending` (amber), `--status-member` (violet), `--status-closed` (slate), `--status-danger` (red), `--winner-bg/fg/border`, `--ai-chip-bg/fg/border`.
- **Typography:** `'Plus Jakarta Sans'` cho heading/KPI + `'Be Vietnam Pro'` cho body (đã đóng gói 18 file `.woff2` offline).
- **Shape & Elevation:** `--radius-sm: 8px`, `--radius-md: 12px`, `--radius-lg: 16px`, `--radius-full: 9999px`; `--shadow-sm`, `--shadow-md`, `--shadow-lg`.

---

## 5. Các tính năng đã hoạt động (Real Backend)

- **Paywall server-side (`access.can_search_candidates`):** Chặn hoàn toàn `/buyer/search` và trả 0 dữ liệu ứng viên khi recruiter chưa có gói còn hạn (hoặc gói vừa hết hạn — lazy expiry).
- **Tìm kiếm & lọc cơ bản (`/buyer/search`):** Tìm theo từ khóa công khai (`display_name`, `headline`, `skills`, `contest.title`, `contest.field`), lọc nhiều kỹ năng (`AND`/`OR` + `min_level`), lĩnh vực cuộc thi, số cuộc thi tối thiểu, chỉ lấy đã xác thực Hustlyspace (`verified_only`), giải thưởng (`award_filter`), sắp xếp (`skill_level`, `top_percent`, `updated`), phân trang (`PAGE_SIZE=6`).
- **Mở khóa hồ sơ idempotent (`billing.unlock_candidate`):** Kiểm tra `open_to_work`, gói còn hạn, quota trong kỳ, ghi nhận bảng `unlocks` trong 1 transaction; mở lại cùng ứng viên không trừ lượt.
- **Bảo vệ quyền riêng tư (`access.can_view_contact`):** Email, SĐT và tên trường đại học (`school`) **chỉ hiển thị** sau khi đã mở khóa (và ứng viên vẫn bật `open_to_work`).
- **Quản lý tin tuyển dụng & So khớp kỹ năng (`/buyer/jobs`, `matching.py`):** CRUD tin tuyển dụng, xem ứng viên ứng tuyển, đổi trạng thái ứng tuyển.
- **Quản lý gói dịch vụ (`/billing`):** Đăng ký, nâng cấp ngay, hạ cấp kỳ sau, gia hạn, hủy cuối kỳ, lịch sử thanh toán (dùng `FakeProvider` — thanh toán giả lập cho demo, không thu thẻ thật).

---

## 6. Các tính năng còn thiếu so với Master Prompt

### A. Thiếu hoàn toàn trong Backend & DB Schema (cần bổ sung model + route + UI)
1. **Recruiter Overview Dashboard (`/buyer` hoặc nâng cấp `/dashboard` cho recruiter):**
   - Hiện tại `/dashboard` chỉ có 3 thẻ link chung chung, không có KPI thực tế (Candidates discovered/open_to_work, Shortlisted, Unlocked/Contacted, Interviews scheduled, Monthly unlock usage), không có tóm tắt doanh nghiệp, ứng viên nổi bật gần đây, shortlist gần đây, hay lời mời phỏng vấn đang chờ.
2. **Shortlist & Pipeline Management (`/buyer/shortlist`):**
   - Chưa có bảng lưu ứng viên quan tâm (`recruiter_shortlists`): chưa lưu/bỏ lưu, chưa phân nhóm theo vị trí tuyển dụng (`job_posting_id` hoặc `role_tag`), chưa có ghi chú nội bộ (`notes`), chưa có trạng thái pipeline (`discovered`, `shortlisted`, `contacted`, `interviewing`, `hired`, `rejected`), chưa có **so sánh ứng viên (Candidate Comparison)** cạnh nhau.
3. **Interview Management (`/buyer/interviews`):**
   - Chưa có bảng `interview_invitations` (candidate, job_position/posting, message, proposed_date, status: `pending`/`accepted`/`declined`/`cancelled`, created_at).
   - Chưa có giao diện danh sách lời mời, lọc theo trạng thái, modal gửi lời mời phỏng vấn, và thao tác hủy/cập nhật.
4. **Candidate Profile / Evidence Viewer dành riêng cho Recruiter (`/buyer/candidates/{id}` hoặc nâng cấp `/u/{id}`):**
   - Hiện tại `public/profile.html` chỉ liệt kê riêng dự án và cuộc thi; **chưa thể hiện trực quan mối liên hệ `Skill → Contest/Project → Evidence`** và **chưa phân biệt rõ mức xác thực** (`Organizer-verified` / Đã xác thực bởi Hustlyspace vs `Evidence-backed` / Có bài nộp & liên kết nguồn).
   - Thiếu thanh hành động Recruiter tích hợp (Lưu Shortlist, Mở khóa có modal xác nhận rõ ràng, Mời phỏng vấn, Sao chép link hồ sơ).
5. **Discover Talent nâng cao (`/buyer/search`):**
   - Chưa tìm kiếm theo **tên dự án / mô tả sản phẩm** (`submissions.title`, `submissions.description`).
   - Chưa có bộ lọc **Evidence**: `has_github` (có repo GitHub), `has_project` (có sản phẩm/dự án đã ghim), `has_demo` (có link demo/thiết kế ngoài).
   - Chưa có **Match Score thực tế** khi Recruiter chọn so khớp nhanh theo một tin tuyển dụng (`job_id`) đang mở của chính họ (tái sử dụng thuật toán thật trong `services/matching.py`).
   - Candidate Card chưa hiển thị số lượng dự án (`projects_count`), chỉ báo GitHub/Demo, nút **Save / Shortlist** nhanh, và **modal xác nhận mở khóa** (hiện tại bấm nút là POST ngay không có xác nhận).

### B. Trường dữ liệu KHÔNG có trong DB hiện tại (ghi nhận rõ, không giả lập)
- `graduation_year` (năm tốt nghiệp), `location` (địa điểm ứng viên), `availability_type` (Internship / Full-time / Part-time — hiện chỉ có boolean `open_to_work`), `university` công khai trước khi mở khóa (lưu ý: `Profile.school` hiện được bảo vệ theo cơ chế privacy của `contestcv`, chỉ hiển thị sau khi mở khóa theo `access.can_view_contact` và được test bảo vệ chặt trong `tests/test_pins_and_access.py`).
- **Quyết định tuân thủ quy tắc dữ liệu:** Không tạo bộ lọc giả cho các trường chưa có trong schema và **tuyệt đối không làm lộ `school`, `contact_email`, `contact_phone`** trước khi mở khóa để giữ nguyên cam kết bảo mật và pass 100% test bảo mật hiện có.

---

## 7. Những vấn đề UX/UI hiện tại

1. **Thiếu cấu trúc Workspace B2B SaaS đồng nhất:** Các trang Recruiter (`/dashboard`, `/buyer/search`, `/buyer/unlocked`, `/buyer/jobs`, `/billing`) đang nằm rời rạc trên thanh tab ngang, chưa có **Recruiter Sidebar Navigation** chuẩn B2B SaaS (Overview · Discover Talent · Shortlist · Unlocked · Interviews · Jobs · Subscription & Usage) có thể thu gọn trên Tablet/Mobile.
2. **Mật độ thông tin trên Candidate Card chưa tối ưu cho quy tắc "5 giây":** Chưa thấy rõ ứng viên đã làm **sản phẩm gì**, có GitHub/Demo hay không, mức xác thực đến đâu, và trạng thái đã lưu Shortlist chưa.
3. **Thiếu Confirmation Modal & Inline Feedback:** Thao tác tốn hạn mức như **Mở khóa hồ sơ** bấm 1 phát là trừ lượt ngay, không có modal xác nhận hiển thị số lượt còn lại.
4. **Hồ sơ ứng viên thiếu Evidence Graph (Skill → Project/Contest → Evidence):** Nhà tuyển dụng phải tự đối chiếu bằng mắt xem kỹ năng `#Python 92` đến từ cuộc thi/sản phẩm nào.
5. **Trang Billing chưa có thanh tiến trình trực quan cho Monthly Unlock Usage** và chưa ghi chú nổi bật đây là môi trường mô phỏng thanh toán (`FakeProvider` — Demo mode, không tính phí thật).
6. **Mobile Filter UX:** Trên màn hình nhỏ, khối bộ lọc dài đẩy toàn bộ kết quả ứng viên xuống rất sâu dưới màn hình; cần nút bật/tắt **Filter Drawer** gọn gàng cho mobile.

---

## 8. Các rủi ro khi thay đổi source & Biện pháp kiểm soát

| Rủi ro | Ảnh hưởng | Biện pháp phòng tránh |
| :--- | :--- | :--- |
| **Lộ dữ liệu riêng tư (`school`, `contact_email`, `contact_phone`)** trên `/buyer/search`, `/buyer/shortlist`, `/u/{id}` | Vi phạm nguyên tắc opt-in & làm fail `test_pins_and_access.py`, `test_jobs_and_matching.py` | Mọi truy xuất thông tin nhạy cảm bắt buộc đi qua `access.can_view_contact()`. |
| **Lộ dữ liệu ứng viên qua paywall** khi recruiter chưa có gói | Làm fail `test_billing_and_unlocks.py` | Giữ nguyên guard `access.can_search_candidates()` trên `/buyer/search` và mọi endpoint tìm kiếm/so sánh mới. |
| **Phá vỡ tương thích URL / form / CSRF hiện tại** | Làm hỏng các route cũ hoặc fail bộ test `pytest` hiện có | Giữ nguyên 100% route cũ (`/buyer/search`, `/buyer/unlock/{id}`, `/buyer/unlocked*`, `/buyer/jobs*`, `/billing*`), chỉ mở rộng thêm route mới (`/buyer/overview`, `/buyer/shortlist*`, `/buyer/interviews*`, `/buyer/compare`, `/buyer/candidates/{id}`). |
| **Thiếu bảng mới trên DB SQLite đang tồn tại (`data/app.db`)** | Lỗi `no such table` khi khởi động mà không seed lại | `init_db()` gọi `Base.metadata.create_all()` lúc startup; đồng thời cập nhật `scripts/seed.py` với dữ liệu demo mẫu cho Shortlist & Interview Invitations. |
| **Horizontal overflow hoặc lỗi Dark Mode** khi thêm layout sidebar/table | Giảm chất lượng hiển thị trên tablet/mobile và chế độ tối | Dùng 100% CSS variables hiện có (`--card`, `--border`, `--heading`...), kiểm tra cả Light/Dark và viewport Desktop/Tablet/Mobile. |
